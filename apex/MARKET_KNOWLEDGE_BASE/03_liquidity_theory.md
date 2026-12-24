# 03 · Liquidity Theory and the Draw-on-Liquidity Engine

Role: R2 · Liquidity engineering and DOL. Spec coverage: §4 in full (4.1-4.8), with the testing and honesty rules of §20-§25 applied throughout. Phase 3 research document; it changes no production code.

**Provenance markers used in this document**

| Marker | Meaning |
|---|---|
| [study:key §x] | A number from a combined study report (`scratchpad/brief/study/<key>.final.md`, or `x1_*.md` for the gap lenses). That report states the dataset, the sample and whether the source was re-verified. I opened every report cited here in this session. |
| [E3-prelim] | A number I read in this session (2026-11-28, 06:08-06:12 UTC) from the output files of the team's pre-registered experiment E3 (`apex/validation/python/experiments/E3_dol_hypotheses/out/`: `h1_results.txt`, `h2_results.txt`, `models_log_1h.txt`, `models_log_5m.txt`, `transfer_results.txt`). The run was still in progress and has **not** been red-teamed. Treat these as preliminary. Their pre-registration is `apex/research/experiments/E3_dol_hypotheses.md`. *R10 (2026-11-30): E3 is now complete (Part B) and R10-verified (2026-11-28). Every E3 number quoted here was re-checked against Part B and `out/models_results_*.txt`; all match, except where a correction is marked "R10".* |
| [E3-R10] | A correction from the R10 red-team section of `E3_dol_hypotheses.md` (R10.2, R10.4) or its outputs in `out/r10/` (opened 2026-11-30). |
| [E6-prelim] | A number from `apex/research/experiments/E6_sweep_lifecycle.md` (Summary, Part B, Part D), read 2026-11-30 at about 10:00 UTC. Its status line says COMPLETE, but the file was still being written minutes before the read and has **not** been red-teamed. Treat as preliminary. |
| [v2:Lnnn] | A line in the frozen baseline `scratchpad/brief/baseline_v2.pine` (2,448 lines), read in this session. |
| [docs] | The Pine v6 documentation mirrors in `scratchpad/docsrc/`, read in this session. |
| unverified | Nobody in this project opened the primary source. |

**Classes:** E = established mechanics or exchange documentation; A = academic or statistical evidence; D = discretionary practitioner theory; C = contested or unsupported by tests. **Grades:** strong, moderate, weak, none. A grade measures how strong the evidence is. Whether that evidence supports the claim, is null on it, or contradicts it is stated separately.

**Headline: what the evidence says**

1. **Distance and volatility decide which liquidity is reached.** Engine-faithful pools 0.25-4 ATR away are reached exactly as often as a distance-matched random level: +0.1 ± 0.4 pp on 1H (7 datasets, n 52,762) and +0.8 ± 0.6 pp on 5m (5 CME futures, n 30,887) [study:ict_liq §0.1]. In E3, a baseline of distance, volatility regime and side gives a Brier skill of +17.3% over climatology on 1H (OOS n 119,317). Each of 11 candidate ranking factors (source kind, age, freshness, touches, prior sweeps, opposing FVGs, stack, lvr², session, momentum, HTF alignment) then adds between −0.09% and +0.08% on 1H, and all of them together add −0.06% [E3-prelim, H6]. *R10 caveats:* the pooled 1H rows are about 76-78% BTC; the volatility-regime (lvr) gain is confirmed OOS on 5m and on BTC 1H but not on CME 1H (+16.3e-4 Brier, CI [−33.9, +57.2]e-4) [E3-R10].
2. **Labels add about zero.**
   - Equal highs/lows: +0.3 ± 1.8 pp on 1H [study:ict_liq §1.2]. One sibling disagrees (see F05).
   - Test counts: no monotone effect.
   - Source hierarchy: −0.04% Brier skill [E3-prelim].
   - HTF alignment: ΔBrier +0.26e-4, CI [−0.79, +1.31]e-4 [E3-prelim, H3].
   - FVGs as targets: within ±2 pp of random.
3. **A rejected sweep is not a reversal edge.**
   - After REJECT (close back inside), continuation leans +1.5 ± 0.7 pp on 1H (n 5,899) [study:ict_liq §1.8].
   - A confirmed sweep-and-reclaim (first close back inside within 3 bars) moves the reversal rate by +1.20 pp OOS on 1H [+0.16, +2.31] (n 5,495) but by −0.98 pp OOS on 5m [−1.86, −0.16] (n 7,511). The sign flips, so it fails its pre-registered pass rule [E3-prelim, H2].
4. **The one path effect with support is small, and its generality is contested.** Each untouched opposing FVG between price and a pool lowers reach within 30 bars by about 2-3 pp: −2.8 ± 0.8 pp on 1H (n 4,757) and −2.1 ± 1.0 pp on 5m (n 3,387), negative in 11 of 12 datasets [study:ict_liq §1.7; exploratory]. In the pre-registered E3 the pooled 1H coefficient is −0.10 logit (p 0.001) and stays negative with a touched-FVG control, and its OOS Brier gain is not significant [E3-prelim, H4b]. *R10:* that pooled coefficient comes from BTC alone. CME-only 1H is +0.053 (p 0.36), and 5m is −0.028 (p 0.32), so E3 does not replicate the effect on CME futures [E3-R10].
5. **Repeated touches neither strengthen nor weaken a level on bars.** Bounce memory exists at 45-90 s and decays within minutes to hours. The raw rise in "held more often" seen on bars is survivorship [study:academic_sr §0.1].

**Design consequence.** The APEX DOL is a calibrated geometry backbone. Its inputs are distance in a volatility unit, the horizon, the intraday volatility clock and zero drift. Every liquidity label is a modifier that starts neutral and must earn weight on the user's chart. The opposing-imbalance path cost is reported separately, as path resistance (APEX ∞ §7.6). It changes the reach estimate by default only on crypto charts of 1H and above, where both studies agree; everywhere else it starts neutral like every other label (R10 change, F23). Destination (which pool is reached) and reaction (what happens after it is reached) are two separate statistical processes.

---

## 1. Scope and role in APEX

### 1.1 Modules fed

| APEX module | What this document supplies | Spec |
|---|---|---|
| **LIQ.MAP** · liquidity map | Buy-side, sell-side and internal sources, each with a confirmation rule; the normalised-tolerance cluster object with identifiable constituents; the external registry | §4.1-4.4 |
| **LIQ.LIFE** · lifecycle | The 10-state machine with exact transitions and double-count prevention | §4.5 |
| **LIQ.SWEEP** · sweep layer | The 7-class sweep taxonomy, sweep events (one per side per bar) and context features | §4.6 |
| **DOL.RANK** · destination ranking | The best buy-side and best sell-side target, each with price, direction, ticks, ATR, Draw Score, reason codes and state; side selection by a zero-drift finite-horizon race; PoT only behind the calibration gate | §4.7, §13 C/D |
| **DOL.REACT** · post-target reaction | A separate race model for continuation vs reversal after a sweep, learned per chart and gated | §4.8 |
| **LEDGER** · candidate (shadow) ledger | Feature bits on every candidate, graded against a distance-matched baseline, so each claim earns or loses weight per chart | §13.2, §15, §20 |

**Interfaces to other roles:**
- R1 structure: pivots, dealing range `[protected, weak]`, BOS/CHoCH/MSS events, each with the bar on which it becomes knowable.
- R3 zones: FVG, OB and breaker definitions.
- R6 volatility: ATR, the blended unit √(ATR14·ATR100), the volatility state and the intraday clock.
- R8 calibration: the gate that allows a probability label.
- Spec §13 B (Directional Bias), §13 E (Setup Quality), §18 alerts and §17 display.

### 1.2 What this document decides
- Which liquidity concepts are sources (candidate generators), which are modifiers (they change a candidate's reach estimate), which are labels (reason codes and display only) and which are excluded.
- The exact formulas, defaults and confirmation bars, so that nothing is backdated.
- How each claim is validated (Phase 6 experiments LIQ-E1 to LIQ-E18).

### 1.3 Starting point: DOL Engine v2
- v2 is a strong base:
  - correct first-passage maths [v2:L408-482];
  - an empirical excursion surface [v2:L1265-1300];
  - a distance-matched ledger baseline `f_potBase` [v2:L1314-1322];
  - exact anchoring [v2:L1141-1209];
  - an external registry with re-entry [v2:L1813-1852];
  - strict trade-through for pools [v2:L623-624].
- Its scoring layer is not supported by the evidence:
  - a draw vector with coin-flip skill and a wrong-sign raid mapping [v2:L1580-1582, 1891-1898];
  - density rewards for EQ, tests, stacks and prominence [v2:L682];
  - inner-pool ×0.70 [v2:L684-685];
  - drift in every probability [v2:L917];
  - one-sided EQ merging [v2:L1111-1131].
- §7.1 lists what to preserve, rework and drop.

### 1.4 Notation used in §3
- Bars are indexed by t. Every state change happens at the close of the named bar (`barstate.isconfirmed`). Live (intrabar) values are display-only and labelled provisional.
- Symbols:

  | Symbol | Definition |
  |---|---|
  | τ | `syminfo.mintick` |
  | A_t | ATR(14), Wilder, chart TF |
  | A\*_t | A_{t−1}: the unit for an event on bar t, known at that bar's open, so the event bar's own range cannot inflate it |
  | U_t | √(ATR14_t · ATR100_t), the blended reach unit [study:quant_regime REG-1] |
  | lvr_t | ln(ATR14_t / ATR100_t) |

- A level has a side s: +1 = buy-side (above price), −1 = sell-side (below price). It has a reference price P, the outermost constituent, and a near edge e. For a pool e = P; for a zone e is its edge facing price.
- Distance: d_t = s·(e − C_t)/A_t in ATR, and n_t = round(s·(e − C_t)/τ) in ticks.
- **Trade-through** (strict, on the tick grid): TT_t ⇔ (s = +1 ? H_t ≥ P + τ : L_t ≤ P − τ). Implement it as `high > P + 0.5*τ` to avoid float equality.
- **Touch** (zones): (s = +1 ? H_t ≥ e : L_t ≤ e).
- Penetration pen_t = s·(ext_t − P)/A\*_t, where ext = H for buy-side and L for sell-side. Close location cl_t = s·(C_t − P)/A\*_t.
- Wick-to-body ratio WB_t = (s = +1 ? H − max(O, C) : min(O, C) − L) / max(|C − O|, τ).
- S_{s,b}(u; H) = the chart's empirical frequency with which a level u blended units away on side s is traded through within H bars, from all completed H-bar windows. It is keyed by side and time-of-day block b and partial-pooled. This is v2's `sUp/sDn` surface [v2:L1058-1062], re-keyed.

---

## 2. Classification table

| # | Concept | Class | Evidence grade (direction) | Objectively calculable? | Note |
|---|---|---|---|---|---|
| 1 | Previous day high/low | E definition; C as a magnet | moderate (null beyond geometry) | yes | At least one side is taken on 79-91% of days. That rate is distance in ADR plus time left [study:session_stats §2.1] |
| 2 | Previous week high/low | E; C as a magnet | moderate (null) | yes | Opposite side after the first PW break is 1-4 SE below a null |
| 3 | Previous month high/low | E; C | weak (prior-month extremes at baseline on daily bars) | yes | Not tested at intraday horizons |
| 4 | Previous session (RTH / overnight) high/low | D | weak (RTH breaks at least one ON extreme slightly more than random, ES/NQ) | yes | Needs a session schedule |
| 5 | Asia high/low | D | moderate (null, ±3 pp vs a day-bootstrap null, 7 markets plus an OOS EURUSD year) | yes | |
| 6 | London high/low | D | moderate (null) | yes | |
| 7 | New York (AM/PM) highs/lows | D | moderate (null). Small one-sided-afternoon lean, 8 of 8 datasets | yes | v2's bar-open membership is wrong on 76% of 1H days [study:ict_time §0] |
| 8 | Confirmed swing highs/lows | A (indirect) mechanism; C as a magnet | moderate and indirect for stop placement (S/R locates limit depth, Kavajecz & Odders-White; published S/R interrupts trends, Osler 2000; no study measures stops beyond swing extremes directly [study:orderflow_micro §0.1]); moderate null for reach | yes | Pools are where stops plausibly are, not attractors. *R10: was "strong"; ict_liq says strong, orderflow_micro corrected it to moderate/indirect* |
| 9 | Equal highs/lows (exact) | D | weak (conflicting: null in ict_liq; +0.29 logit on 1H in calib_ml) | yes | Conflict resolved by LIQ-E3 |
| 10 | Relative equal highs/lows | D | weak (null) | yes (tolerance) | v2 merges only "left ≥ right" pairs |
| 11 | Clustered highs/lows (≥ 3 constituents) | D | none (not tested separately) | yes | |
| 12 | Range highs/lows | D | moderate (null: "failed breakout goes to the other side" is geometry) | yes (definition-dependent) | |
| 13 | Opening range high/low | D concept; A as a volatility unit | weak | yes | |
| 14 | Major historical reference highs/lows (52-week, prior quarter/year, ATH, 20/40/60-day) | A (anchoring at daily-monthly horizons); C at DOL horizons | moderate (null at DOL horizons) | yes (ATH = loaded history only) | A volatility barrier, not a magnet |
| 15 | Round-number grid | E/A for order placement; C as a magnet | strong (placement); moderate (no magnet; wicks stop short) | yes | |
| 16 | Internal swing points | D | moderate (null at leg scale: −0.8 to −2.6 pp) | yes | |
| 17 | Minor pivot clusters | D | none | yes | |
| 18 | Short-term equal highs/lows | D | weak (null) | yes | |
| 19 | Internal range boundaries (IRL) | D | weak (null: IRL↔ERL alternation not supported) | proxy (needs R1's dealing range) | |
| 20 | Retracement liquidity / inducement | D | none (definitions disputed) | proxy | |
| 21 | FVG boundaries as targets | D | moderate (null: +0.4 / −0.6 / −1.6 pp) | yes | |
| 22 | Imbalance boundaries (voids, BPR) | D | none | yes | |
| 23 | Untouched opposing FVGs in the path | A (small) | weak-moderate, conflicting (ict_liq −2 to −3 pp per zone in 11 of 12 datasets, exploratory; pre-registered E3: BTC 1H only, CME 1H +0.05 and 5m −0.03 logit, no OOS skill [E3-R10]) | yes | The only ICT path claim with any support; its generality is contested |
| 24 | Previous displacement origins (OB-like) | D | moderate (null as targets: −1.8 to +2.4 pp) | yes | |
| 25 | Fresh sweep-wick extreme | D (stops beyond the new wick: plausible); A for the short-lived re-take excess, which is the post-sweep burst (row 38) | moderate for the 3-bar excess (+4.3 ± 1.0 pp); null at 30 bars. The raw 60.8% re-take within 5 bars is mostly geometry | yes | v2 never offers it. Only 38% ever become pivots |
| 26 | Normalised-tolerance clustering | E (measurement design) | n/a | yes | |
| 27 | "Repeated touches strengthen a level" | C | moderate-strong (null: no monotone effect on bars) | yes | |
| 28 | Age / staleness | A | weak, conflicting: academic_sr finds pools older than about 1-3 trading days reached 8-14 pp less on intraday charts (exploratory); E3's log-age is null; the pre-registered E6 finds no age effect once the baseline is matched on hour of day [E6-prelim] | yes | *R10: was "moderate"* |
| 29 | Stacked pools / path crowding | C | moderate (heterogeneous: sign differs by market and timeframe) | yes | |
| 30 | Prior sweeps at a price area | D | weak (null: E3 +0.08% Brier skill, not significant) | yes | |
| 31 | 10-state lifecycle | E (definition) | n/a | yes | |
| 32 | Wick probe | D label | null for direction | yes | |
| 33 | Sweep and reclaim | D | strong null for reversal | yes | |
| 34 | Breakout and acceptance | D | moderate null (E3 ACC: reversal 15.2% vs 16.9% geometry; E6: acceptance Youden J at real levels equals placebo J, −0.029 to +0.023 [E6-prelim]) | yes | |
| 35 | Failed breakout | D | weak (reversal lean −1.5 ± 0.7 pp, sign-unstable; HOLD against the HTF trend 56% reversal, n 381; E6: failure rates after acceptance at real levels equal matched placebos [E6-prelim]) | yes | |
| 36 | Sweep then continuation / then reversal | E (outcome labels) | n/a | yes | |
| 37 | Unconfirmed sweep | E (real-time state) | n/a | yes (live only) | |
| 38 | Post-sweep two-sided volatility burst | A | moderate-strong (next-3-bar range +15-23% after volatility matching, 6 intraday series) | yes | Absent on daily equities |
| 39 | Stop cascades after crossing | A | strong (Osler 2005: 15 min-2 h) | proxy | |
| 40 | "Stop hunting" intent | E (documented in FCA final notices) | n/a | **no** (cannot be identified from bars) | |
| 41 | Distance + volatility geometry (first passage) | A | strong | yes | |
| 42 | Intraday volatility clock | A | strong on 5m/15m (E3 5m +2.6% Brier skill, holds on NQL and CME separately); weak on 1H (+0.05%); the robust clock fails on GC 1H (−9.8% Brier) | yes | *R10: was "strong" without the TF split* |
| 43 | Horizon-conditioned two-barrier race | A | strong | yes | |
| 44 | Expected reach d·PoT(d) | A | moderate | yes | |
| 45 | Target hierarchy / source tier | C | moderate (null) | yes | |
| 46 | HTF relevance / alignment | C | moderate (null) | yes | |
| 47 | Session-specific affinity ("London raids Asia") | C | moderate (null: macro windows +0.6 ± 0.5 pp, about 61k windows) | yes | |
| 48 | Confluence with reference levels | C | moderate (never positive; opens at a pool −6.25 pp) | yes | |
| 49 | Momentum toward the target | C | moderate (null) | yes | |
| 50 | Approach behaviour (tests, approach speed) | C | weak (null) | yes | |
| 51 | Supply/demand or OB barriers in the path | D | none (untested) | yes | |
| 52 | Crypto-perp funding crowding | A | weak-moderate (+5.2 ± 2.1 pp, one market) | yes (premium index request) | |
| 53 | Dealer-gamma regime | A | moderate (a volatility-state variable, upside reach only) | proxy (VIX term structure) | |
| 54 | Destination and reversal as separate processes | E logic; A evidence | strong | yes | |

---

## 3. Features

### F01 · Prior-period extremes (PDH/PDL, PWH/PWL, PMH/PML)
- **Classification:** E (definition); C as a magnet; evidence grade moderate (null beyond geometry).
- **Definition:** The high and low of the last completed trading day, week or month. The period follows the symbol's session as TradingView defines it: the CME Globex day 18:00-17:00 ET, FX 17:00 ET, crypto 00:00 UTC.
- **Market mechanism:**
  - These are widely watched reference prices. Protective stops of positions opened during the period, and breakout orders, plausibly rest just beyond them. That stop-placement evidence is indirect: Osler measured it for round numbers and published S/R, and Kavajecz & Odders-White for limit-order depth [study:ict_liq §2.1].
  - The other side: breakout buyers and stop-loss buyers above, versus faders and liquidity providers who sell into them.
- **Mathematical implementation:**
  - A running tracker resets on `timeframe.change(Π)`: `hi = max(hi, high)`, `lo = min(lo, low)` [v2:L807-833].
  - On the first bar of period k it emits (H_{k−1}, L_{k−1}) and the bars that printed them.
  - **Confirmation bar:** the close of the first bar of period k. The value is known at that bar's open.
  - **Partial-period guard:** emit only when the tracker saw the first bar of period k−1. That excludes the first loaded period (v2's partial-first-PWH defect).
  - **Chart-TF gating:** PD only if chart TF < D; PW only if < W; PM only if < M. This fixes v2's "every daily candle becomes a PDH pool".
  - **Gap guard:** if s·(O_k − P) > 0, the level is born SWEPT with class GAP and never becomes a target. v2 already requires `high ≤ px` [v2:L1212].
  - **Supersession:** when a new period starts, an unswept older level keeps its price, but its tag changes to an aged key (for example "PDH−2"). It is never shown as "PDH" again. This is the SESS-2 fix for stale key labels [study:session_stats §0.8].
  - Display distance also in ADR units: d_ADR = s·(P − C)/ADR14, with ADR14 from `request.security(..., "D", ta.sma(high − low, 14)[1], lookahead = barmerge.lookahead_on)`. Use σ_day ≈ ADR/1.55 [study:session_stats §1.7].
- **Required data:** OHLC, the symbol session, the tick size.
- **Pine v6 availability:** `timeframe.change("D"/"W"/"M")` [docs]. Intraday needs no `request.*`; one optional daily request for ADR. Feasible, negligible cost.
- **Proxy limitations:**
  - The "day" is TradingView's session for the symbol. It differs from the ICT midnight day and from RTH-only definitions.
  - RTH-only equity charts produce RTH extremes.
  - Continuous futures differ between back-adjusted and unadjusted series.
  - Nothing here observes the stops themselves.
- **Useful when:** they serve as candidate destinations and as anchors for a "today" horizon. An untaken PDH 0.2-0.35 ADR away is taken by day end 64% of the time if the forecast is made in Asia, falling to 19% if made in NY PM (index futures) [study:session_stats §0.4].
- **Fails when:**
  - they are treated as magnets beyond distance;
  - the chart TF equals the period;
  - after gaps;
  - stale labels are shown as current;
  - on 1-5m charts the PDH lies outside a fixed-ATR radius while still having a 17-29% chance today [study:session_stats §0.4].
- **Validation experiment:** LIQ-E1.
  - H1: PD/PW/PM pools are traded through within H more often than a distance-matched random level.
  - Outcome: strict trade-through within H = 60 bars.
  - Sample: decision bars every 4th (1H) or 12th (5m) bar; pools 0.25-6 ATR away; at least 6 futures plus FX and crypto, chronological 60/40 split with purge and embargo.
  - Baseline: the IS RaceSurface S(d).
  - Metric: OOS reach edge (pp) with a day-block bootstrap CI.
  - Pass: the CI excludes 0 with the same sign IS and OOS on both TFs, Holm over kinds.
  - Secondary: Brier and reliability of a day-end "Today %" for key levels (SESS-1).
- **Existing evidence:**
  - P(PDH next day) is within ±3 pp of a day-bootstrap null on 7 markets (n ≈ 200-250 days each), e.g. ES 0.588 vs 0.570 and NQ 0.596 vs 0.571, and again on EURUSD 2022-23 out of period [study:session_stats §2.1].
  - Nearer side first: 76-81%.
  - E3 H1c single-level reach edge: IS −3.23 pp [−4.22, −2.14] (n 4,446) vs OOS +1.47 pp [+0.19, +2.70] (n 2,952). The sign flips between splits [E3-prelim].
  - E3 H1a: nearer extreme first, OOS 1H +0.85 pp [−1.31, +2.97] vs the RaceSurface (n 1,476) [E3-prelim].
  - E3 H1b: direction toward the nearer extreme 50.2% [47.7, 52.8] (n 1,476) [E3-prelim].
  - calib_ml: external family −0.27 logit on 1H (Holm p 0.07) [study:calib_ml §B(b)].
- **APEX recommendation:** **INCLUDE-CORE** as sources with zero intrinsic reach weight.
  - Tier means importance (label, tie-break), not probability.
  - Redundancy: often the same print as a swing or session extreme, so it merges into one cluster (F14). The key tag is a reason code, never extra confluence.
- **Sources:** study session_stats.final §0-2.5; bias_dol.final §2.1-2.2; classic_levels.final §1.9; calib_ml.final §B(b); E3-prelim `h1_results.txt`; v2:L807-833, 945-961, 1211-1223, 1790-1809.

### F02 · Session extremes (Asia, London, New York AM/PM, previous RTH and overnight session)
- **Classification:** D; evidence grade moderate (null beyond geometry and the volatility clock).
- **Definition:** The high and low of a fixed clock window in an IANA time zone.
  - Defaults (America/New_York, kept from v2 so v2 users see the same levels): Asia 20:00-00:00, London 02:00-05:00, NY AM 09:30-12:00. NY PM 13:30-16:00 is added.
  - Previous RTH session: `session.isfirstbar_regular` to the last regular bar.
  - Overnight (ETH): 18:00-09:30.
- **Market mechanism:** Session participants place stops beyond the session's extremes. Later sessions with more volume trade through them (practitioner reading). The counterparties are the same as F01.
- **Mathematical implementation:**
  - **Interval membership**, not bar-open membership. A bar [t_o, t_c) belongs to window [w0, w1) if t_o < w1 and t_c > w0.
  - Use `time(timeframe.period, sess, tz)` only as the open test. Combine it with `time_close` for the end test [docs].
  - Windows that wrap midnight are split into two segments.
  - **Confirmation bar:** the close of the *first* bar with t_c ≥ w1, i.e. the last bar that overlaps the window. *(R10: "the last bar with t_c ≥ w1" was ambiguous.)*
  - Available only if the chart TF ≤ (w1 − w0)/2. Otherwise the pool is unavailable rather than approximate.
  - **R10 correction: overlap membership is still approximate when a window boundary is not on the chart's bar grid.** A straddling bar adds prices from outside the window. On 1H futures charts overlap membership cuts v2's NY AM error from 76% of days to 35% of days, by 6-7% of the day range when wrong [study:ict_time E19, TIME-1(a)]. It is exact only when w0 and w1 fall on bar boundaries.
    - Exact bounds on charts above 30m: read 30-minute intrabars with `request.security_lower_tf(syminfo.tickerid, "30", [time, open, high, low])` and test membership per intrabar [study:ict_time TIME-1(b); docs: `request.security_lower_tf` returns arrays of all intrabars, up to 200,000 per call depending on the plan].
    - Otherwise flag the pool "approximate" in its reason code.
  - Tags: ASIA H/L, LDN H/L, NY H/L, RTH H/L, ON H/L. Supersession as in F01: a session level's tag lasts until the same session's next instance confirms.
- **Required data:** OHLC, bar open and close times, an IANA time zone input.
- **Pine v6 availability:** `time()`, `time_close`, `session.isfirstbar_regular`, `input.session` [docs]. Feasible on charts of 1H and below.
- **Proxy limitations:**
  - A session is a clock convention, not an observed participant group.
  - Crypto and FX session labels are borrowed from equity hours.
  - 24/7 markets have no true session open.
- **Useful when:** as candidate sources on intraday charts, and as reason codes ("ASIA H").
- **Fails when:**
  - membership is tested on the bar open on coarse bars: v2's NY AM pool is wrong on 76% of 1H days, off by 14-16% of the day range [study:ict_time §0];
  - fixed session affinities are applied (no support).
- **Validation experiment:** LIQ-E2.
  - (a) Interval vs bar-open membership: the share of days on which the session high/low differs, and by how much (ADR), on 1H and 15m.
  - (b) Session pools' reach edge vs S(d), as LIQ-E1.
  - (c) NY AM one-sided-afternoon lean vs the day-bootstrap null, pooled with day clustering.
  - Pass for (c): the pooled z with day clustering ≥ 2.5 and the same sign in ≥ 6 of 8 datasets. Otherwise no session-specific term.
- **Existing evidence:**
  - Asia and London ranges are taken later the same day at null rates ±3 pp [study:session_stats §2.3].
  - NY AM 10:00-12:00 single-side +3 to +10 pp and both-sides −1 to −6 pp vs null, 8 of 8 datasets (small).
  - After-break residuals: Asia +4.2 pp (day-clustered z 2.0 among 5 ranges tested); London +1.7 (z 0.8); NY AM −2.5 (z −1.5); PD −0.5 (z −0.3) [study:session_stats §2.4]. Graded weak by that study.
  - Killzone or macro windows: +0.6 ± 0.5 pp, about 61k windows [study:ict_time, via WORKSPACE_INSPECTION X05].
  - Fixed affinities `f_kzAff` [v2:L597-602] are unsupported.
- **APEX recommendation:** **INCLUDE-CORE** as sources on charts of 1H and below, with interval membership, plus 30-minute intrabars where a window boundary is off the bar grid (R10). Session affinity weights are EXCLUDED (F25). Redundancy: merges with swing pools at the same print.
- **Sources:** study session_stats.final §1.3-2.5; ict_time.final §0, G3, E19; [docs] concepts/sessions.md, reference/time.md; v2:L835-863, 971-976.

### F03 · Opening-range high/low
- **Classification:** D (as a level); A as a volatility unit; evidence grade weak.
- **Definition:** The high and low of the first m minutes after the regular session open. Default m = 30 for symbols with a regular session (index futures RTH 09:30 ET, equities, ETFs). For 24/7 symbols there is no default; 00:00 UTC + 60 min is optional.
- **Market mechanism:** Opening-auction price discovery. Breakout traders place stops at the OR extremes (Crabel). The other side is responsive participants fading the open.
- **Mathematical implementation:**
  - OR window [t_open, t_open + m) with interval membership as in F02.
  - Requires chart TF ≤ m/2, so the window holds at least 2 bars.
  - **Confirmation bar:** the close of the bar that completes the window.
  - Tag ORH/ORL. The stretch (the median of min(H − O, O − L) over 10 days) is reported only as a unit (0.17-0.20 ADR on CME [study:session_stats §1.9]).
- **Required data:** OHLC, session open time.
- **Pine v6 availability:** `session.isfirstbar_regular`, `time()`, `time_close` [docs]. Feasible.
- **Proxy limitations:** On 24-hour futures charts the RTH open is not a chart boundary. Overnight activity precedes it.
- **Useful when:** as nearby intraday reference pools and as a unit.
- **Fails when:** treated as a signal (ORB). OHLCV intraday momentum on MNQ passed in 0 of 14 families; ORB long T 0.88 [study:bias_dol X9].
- **Validation experiment:** LIQ-E2(b) extended with ORH/ORL.
  - H: OR extremes are reached within H more than S(d).
  - Sample: US index futures and ETFs 1-5m, at least 250 sessions.
  - Pass: as LIQ-E1.
- **Existing evidence:** First-hour HOD/LOD: 70.5% vs a random baseline of 68.5% (885 S&P days; snippet-level source, weak) [study:session_stats §2.2]. No controlled reach test of OR extremes was found.
- **APEX recommendation:** **INCLUDE-OPTIONAL** (off by default), zero weight. When enabled it merges into clusters.
- **Sources:** study session_stats.final §1.9, §2.10; bias_dol.final X9; WORKSPACE_INSPECTION R24.

### F04 · Confirmed swing highs/lows (chart, STF, HTF; internal vs external)
- **Classification:** A (indirect) for the stop-placement mechanism; C as a magnet. Evidence grade: moderate and indirect for the mechanism, moderate null for reach. *R10: was "E ... strong". No study measures stop orders beyond swing extremes directly. The evidence is S/R ↔ limit-order depth (Kavajecz & Odders-White) and published-S/R trend interruption (Osler 2000) [study:orderflow_micro §0.1, which corrected ict_liq's "strong"]. Only round-number stop clustering is strong (F08).*
- **Definition:**
  - A swing high at bar p: H_p > max(H_{p−L..p−1}) (strict on the left) and H_p ≥ max(H_{p+1..p+R}) (non-strict on the right). Mirror for lows.
  - Default L = R = 5 on the chart (v2 and every study replication). STF and HTF swings come from R1's confirmed HTF structure.
  - **External** = the swings that bound R1's current dealing range [protected, weak]. **Internal** = every other swing inside it (F09).
- **Market mechanism:**
  - Protective stops of counter-trend positions and breakout orders sit beyond obvious extremes. Book depth locates at S/R [study:ict_liq E3].
  - Published S/R interrupts trends: 60.8% vs 56.2% for arbitrary levels (Osler 2000, via academic_sr).
  - The counterparties are stop-triggered market orders versus resting limits and faders.
- **Mathematical implementation:**
  - **Confirmation bar:** p + R. The pivot is never drawn or used before then.
  - TradingView's documentation does not state how `ta.pivothigh` breaks ties [docs reference/ta.md]. APEX therefore uses its own explicit test (R1). An equal right-side print becomes an exact-EQ constituent (F05).
    - *R10 note:* smc_impl E12 established the native behaviour from two independent Pine-runtime re-implementations: the **newest** equal bar wins (an equal bar on the right disqualifies; one on the left does not). Evidence moderate; not in the official docs [study:smc_impl §0.5, E12]. The rule above (strict left, non-strict right) is the opposite (leftmost wins). Under it the second equal top is never a pivot, so the engine must add it as a constituent explicitly, as stated.
  - Prominence prom = (P − min(L_{p..p+R}))/A_p is recorded as an attribute.
  - HTF swings arrive through `request.security(..., f_swing()[1], lookahead = barmerge.lookahead_on)`, never from a timeframe below the chart (`f_tfSafe`) [v2:L564, 923-925].
- **Required data:** OHLC; HTF via request.
- **Pine v6 availability:** Built-in pivots or a manual loop; `request.security` for STF/HTF, at most 3 calls, shared with R1. Feasible.
- **Proxy limitations:**
  - "Obvious" depends on the viewer's pivot length. A pivot-5 pool set misses wick extremes that never become pivots (F13).
  - No stop data.
- **Useful when:** as the main candidate set, for invalidation placement and for the NEXT race.
- **Fails when:**
  - treated as attractors;
  - prominence or ITH/LTH order is assumed to raise reach: high-prominence pools are reached less on 1H (−1.4 ± 0.7 vs +1.7 ± 0.7 pp, high vs low tercile) [study:ict_liq §1.3];
  - pivot ties are ignored (12% of pivots on ES 5m, 41% on 6E 1m [study:smc_impl, via WORKSPACE_INSPECTION R01]).
- **Validation experiment:** Covered by LIQ-E1 (kind = SW) and LIQ-E13. Additionally, prominence as a predictor of run size after the take, as a separate outcome: the mean excursion beyond the level over 10 bars after the sweep, vs placebo. Pass: Δ ≥ 0.10 ATR with CI excluding 0 on both TFs.
- **Existing evidence:**
  - Reach +0.1 ± 0.4 pp (1H, n 52,762) and +0.8 ± 0.6 pp (5m, n 30,887) vs S(d) [study:ict_liq §0.1].
  - At leg scale: −0.8 to −2.6 pp in 4 of 6 distance bins [study:price_action §0.5].
  - E3: chart-swing reference rows OOS +2.63 pp [+0.65, +4.32] on 1H and −0.00 pp on 5m [E3-prelim, H4a].
  - Prominence predicts a larger run after the take: +0.15 to +0.21 ATR [study:orderflow_micro §0.4].
- **APEX recommendation:** **INCLUDE-CORE** as sources. Prominence is an attribute (a run-size readout candidate), not a reach weight.
- **Sources:** study ict_liq.final §1.1, §1.3, E1-E3; price_action.final §0.5; orderflow_micro.final §0.4; [docs] reference/ta.md; v2:L878-879, 1753-1776.

### F05 · Equal, relative-equal and clustered highs/lows
- **Classification:** D; evidence grade weak (conflicting).
- **Definition:**
  - Two or more same-side prints form one cluster when they lie within the tolerance tol (F14). Exact EQ: |p1 − p2| ≤ max(τ, 0.02·A). Relative EQ: ≤ tol. Clustered: 3 or more constituents.
  - **Primed:** the later print is inside the earlier one (ICT 2024).
  - **RH (right-higher):** the later print pokes beyond the earlier one by ≤ tol.
- **Market mechanism:** Several prints at one price make the level obvious, so it plausibly concentrates stops ("smooth edges like to be made jagged"). The counterparties are as F04.
- **Mathematical implementation:**
  - Clustering is F14. The **two-sided fix:** with strict trade-through, an RH second print sweeps the first pool before its own pivot confirms R bars later. v2 then books a raid and creates a fresh single pool, so the outer-merge branch is effectively dead [study:ict_liq §1.2; v2:L1116-1126].
  - APEX handles RH through lineage. The swept parent goes SWEPT (consumed, ledger hit). The sweep-wick successor (F13), or the later pivot within tol of the parent, inherits the parent's constituents and sets RH = true.
  - **Confirmation bar:** that of the constituent that completes the pattern.
  - Attributes: nEQ, primed, RH, member prices and bars.
- **Required data:** OHLC.
- **Pine v6 availability:** UDT with arrays (members capped at 8). Feasible, O(n) per new level.
- **Proxy limitations:** "Equal" is resolution-dependent. Two 5m prints equal within 0.1 ATR are not equal on a 1m chart.
- **Useful when:** as labels ("EQ×3") and as the first feature bit to test per chart.
- **Fails when:** given a fixed density reward (v2 `0.9·eqCount` [v2:L682]).
- **Validation experiment:** LIQ-E3 (conflict resolution).
  - H: EQ clusters are reached within H more than single swings at matched distance.
  - Two pre-declared analyses on the same rows: (i) the reach edge vs S(d) by class; (ii) an offset-logistic lift with dataset intercepts and cluster-robust SEs, as in calib_ml.
  - Data: the E3 datasets plus BTC/EURUSD, 1H and 5m. H = 30 and 60.
  - Pass: the EQ lift > 0 with Holm-adjusted p < 0.05 on both TFs OOS, and the same sign in at least 5 of 7 datasets. Otherwise the EQ bit stays neutral.
- **Existing evidence:**
  - ict_liq B2, 1H: EQ +0.3 ± 1.8 pp (n 2,230); primed +0.1 ± 2.1; exact +0.7 ± 3.4; RH −1.6 ± 2.1. 5m: EQ −0.1 ± 2.1 (n 1,350); priming flips sign [study:ict_liq §1.2].
  - **Conflicting:** calib_ml pooled lift, EQ on 1H +0.291 logit (t +3.6; n 22,135, 633 clusters; Holm p 0.007); 5m +0.082 (t 0.7) [study:calib_ml §B(b)].
  - The two use different baselines and samples (candidate-ledger probes vs 30-bar reach from checkpoints). Both are null on 5m.
  - Era test: EQ pools were swept *less* deeply after 2021 on BTC (1.18 → 0.76 ATR; n 85 → 63, z −1.5, not significant) [study:x1_behavioral §0.1].
- **APEX recommendation:** **INCLUDE-CORE** as detection and labels (part of the cluster object). The reach weight is 0 by default; EQ is ledger bit 0 and the first bit expected to earn weight. Redundancy: the same family as tests, constituents and "obviousness". One bit family, never several terms.
- **Sources:** study ict_liq.final §1.2, ICT-11; calib_ml.final §B(b); x1_behavioral.md §0, §1.6; orderflow_micro.final §1.14; v2:L1090-1131.

### F06 · Range highs/lows (dealing-range extremes and consolidation boxes)
- **Classification:** D; evidence grade moderate (null).
- **Definition:**
  - (a) **Dealing-range extremes:** R1's [protected, weak] leg range. Its extremes are external liquidity (ERL).
  - (b) **Consolidation box:** the Donchian high/low over W = 20 bars, accepted as a "range" when its height h ∈ [2, 8]·A and the overlap ratio Σ(H − L)/h ≥ 3. That matches the definition used in the price_action test and v2's coil measure.
- **Market mechanism:** Range traders' stops sit beyond the edges; breakout orders too. The other side is breakout traders versus responsive faders.
- **Mathematical implementation:**
  - (a) Becomes knowable when R1 confirms the leg.
  - (b) The box's extremes must be at least 3 bars old. **Confirmation bar:** the first bar on which both conditions hold.
  - Both are tags (ERL / RANGE) on existing clusters. A new pool object is created only if no constituent exists within tol.
- **Required data:** OHLC; R1 structure.
- **Pine v6 availability:** `ta.highest` / `ta.lowest`; R1 outputs. Feasible.
- **Proxy limitations:** A range is definition-dependent. Different W and height rules give different boxes.
- **Useful when:** as labels and for the failed-breakout context in REACT.
- **Fails when:** "failed breakout goes to the other side" is assumed. That is geometry: +1.8 ± 0.8 pp on 1H (null +0.2) and −1.7 ± 0.8 on 5m (null −1.3) [study:price_action §0.9].
- **Validation experiment:** Inside LIQ-E10 (REACT with a RANGE-edge context cell).
  - H: after a sweep of a range edge, the opposite edge is reached first more than geometry.
  - Pass: excess ≥ 2 pp with Holm p < 0.05 OOS on both TFs.
- **Existing evidence:**
  - Close-based breakouts of a 20-bar range return inside within 5 bars 53-62% of the time (null 48-53%) [study:price_action §0.9].
  - Opposite side after the first break: no robust effect [study:session_stats §2.4].
- **APEX recommendation:** **INCLUDE-CORE** as tags on clusters (cheap; spec §4.1), zero weight. Redundancy: almost always coincides with F04 swings.
- **Sources:** study price_action.final §0.9; session_stats.final §2.4; ict_struct (ICTS-4) via ict_liq §1.4.

### F07 · Major historical reference highs/lows (52-week, prior quarter/year, loaded-history high, 20/40/60-day)
- **Classification:** A (anchoring at daily to monthly horizons); C at DOL horizons; evidence grade moderate (null at DOL horizons).
- **Definition:** The 52-week high/low (the extreme over 252 daily sessions), the prior quarter and year extremes, the highest high and lowest low in the loaded history, and the 20/40/60-day extremes (IPDA).
- **Market mechanism:**
  - Investors anchor on 52-week highs: nearness to the high predicts continuation (George & Hwang 2004, via academic_sr).
  - Implied volatility falls approaching a 52-week extreme. Return variance is +19% the day after a high break and +43% after a low break (Driessen, Lin & Van Hemert 2013, working-paper figures via classic_levels).
- **Mathematical implementation:**
  - One request: `request.security(syminfo.tickerid, "D", [ta.highest(high, 252)[1], ta.lowest(low, 252)[1], ta.highest(high, 20)[1], …], lookahead = barmerge.lookahead_on)`. It returns yesterday's completed values, so it does not repaint [docs; v2 pattern P01].
  - Quarter and year extremes use `timeframe.change("3M"/"12M")` with the partial-period guard.
  - **Confirmation bar:** the first bar of the new day or period.
  - They live in the registry (dormant CONFIRMED) and enter ACTIVE only within the reach radius.
  - Label "loaded-history high", not "ATH". TradingView loads limited history, so a true all-time high cannot be verified.
  - **Insufficient history (R10):** `ta.highest(high, 252)` is `na` until the daily context holds 252 bars. Whether the requested daily context reaches back before the first chart bar is not stated in the docs mirror (unverified). Treat `na` as "unavailable" (no pool, no label), never as 0, and show the 52-week level only once it is defined.
- **Required data:** Daily OHLC history (at least 252 sessions for the 52-week value).
- **Pine v6 availability:** 1 `request.security` call. Feasible.
- **Proxy limitations:**
  - Continuous futures back-adjustment shifts old extremes.
  - Equities need split and dividend adjustment (TradingView's adjustment setting).
- **Useful when:** in Swing mode; as volatility context after a break (R6).
- **Fails when:** treated as intraday magnets.
- **Validation experiment:** LIQ-E19 (in the §8 list).
  - (a) Reach edge at H = 10 daily bars vs S(d) on 10 or more index, ETF and crypto daily series.
  - (b) Next-5-day realised range after a 52-week break vs matched non-break days.
  - Pass for (b): ratio ≥ 1.10 with CI excluding 1. If it passes, it becomes a volatility input, not a target weight.
- **Existing evidence:** 20/60-day and prior period extremes are reached at baseline on daily bars, ±0.8 pp [study:classic_levels §0.1; ict_pd C7]. Monthly and quarterly opens are reached *less* (−1.9 to −3.2 pp).
- **APEX recommendation:** **INCLUDE-CORE** as registry sources (one request; spec §4.1), zero weight. A post-break volatility effect stays RESEARCH-ONLY until LIQ-E19.
- **Sources:** study classic_levels.final §1.9, §0.1; academic_sr.final §0.8; ict_pd.final C7.

### F08 · Round-number grid (geometry role only)
- **Classification:** E/A for order placement; C as a magnet. Evidence grade: strong (placement), moderate (no magnet).
- **Definition:** A price grid with step S, the smallest {1, 5}×10^k at or above one daily ATR, plus the half-step, recomputed once per day (OF-4) [study:orderflow_micro OF-4].
- **Market mechanism:**
  - Take-profits cluster exactly at "00": 9.3% vs about 1% uniform.
  - Stop-buys sit just above a round: 14.4% at 01-10 vs 7.4% at 90-99 (p = 0.029). These are RBS order data, about 9,700 orders (Osler 2003, re-verified by ict_liq and skeptic).
  - Liquidity demanders undercut round-number limits by a penny (Bhattacharya, Holden & Jacobsen 2012).
- **Mathematical implementation:**
  - (i) **Zone cap:** the stop band drawn beyond a pool, [P, P + s·δ], is capped at the first grid level R beyond P when P < R < P + δ (for s = +1).
  - (ii) **Invalidation snap:** a stop is moved just past a round inside the stop band.
  - (iii) RN bit: the target lies within 0.35 ATR inside a grid level.
  - No target or confluence role.
  - **Confirmation:** the grid is known at the day's open (`timeframe.change("D")` at global scope).
- **Required data:** Daily ATR (one request, shared with F01's ADR).
- **Pine v6 availability:** Arithmetic only. Feasible.
- **Proxy limitations:** The grid is a guess at what participants see as round. It differs by instrument culture (for example FX pips vs index points).
- **Useful when:** shaping zones and stops.
- **Fails when:** used as a magnet or positive confluence. A pool within 0.35 ATR of a round is swept −1.0 to −1.4 pp less often [study:classic_levels §1.6].
- **Validation experiment:** LIQ-E18 (in the §8 list).
  - H: sweep wicks stop short of a round just beyond a pool.
  - Outcome: P(wick crosses R | it reached P) vs a shifted-grid placebo.
  - Pass: −2 pp or more with CI excluding 0 on both TFs. That would replicate OF-4.
- **Existing evidence:**
  - Wicks stop short: −4.2 pp (about 3σ). Half grid −3.7 ± 0.9; BTC −4.1 to −7.4 pp.
  - Once at a coarse round, price passes it +3.3 pp more often.
  - Not magnets [study:orderflow_micro §0.8].
  - BTC: over 10% of prices end in 00, with no return pattern (Urquhart 2017, via classic_levels).
- **APEX recommendation:** **INCLUDE-CORE** for the geometry role (zone cap, invalidation, RN bit). As a target or confluence it is EXCLUDED.
- **Sources:** study orderflow_micro.final §0.1, §0.8, OF-4; classic_levels.final §1.6; ict_liq.final E1, E14; x1_behavioral.md §1.6.

### F09 · Internal swing points, minor pivot clusters, short-term equal highs/lows
- **Classification:** D; evidence grade moderate (null).
- **Definition:** Pivots with a short strength (L = R = 2) inside R1's dealing range; their clusters (F14); and short-term EQ (F05 at internal strength).
- **Market mechanism:** Short-term traders' stops: the "low-hanging fruit" of ICT.
- **Mathematical implementation:** As F04 with L = R = 2, so the confirmation bar is p + 2. They are stored in a separate internal list, capped at 20 per side.
- **Required data:** OHLC.
- **Pine v6 availability:** Feasible.
- **Proxy limitations:** Very dense, and sensitive to timeframe and noise.
- **Useful when:**
  - for the NEXT race (which pool is touched next, always the nearest above or below by path continuity [study:bias_dol §1.1]);
  - for invalidation placement;
  - for the scalping horizon.
- **Fails when:** they flood the target list. They add no reach information.
- **Validation experiment:** LIQ-E13's league table includes a "NEAREST internal" selector as a baseline.
- **Existing evidence:**
  - Leg-scale pools −0.8 to −2.6 pp [study:price_action §0.5].
  - IRL↔ERL alternation not supported: after liquidity is taken, IRL first is +1.7 ± 0.9 pp on 1H but −2.6 ± 1.1 on 5m [study:ict_liq §1.4].
- **APEX recommendation:** **INCLUDE-OPTIONAL** as ranked targets (off by default). They are always computed for the NEXT readout and for invalidation.
- **Sources:** study price_action.final §0.5; ict_liq.final §1.4, §1.6; bias_dol.final §1.1.

### F10 · Internal range boundaries and retracement liquidity (IRL, inducement)
- **Classification:** D; evidence grade none to weak (null).
- **Definition:**
  - IRL: liquidity inside the current dealing range. ERL: liquidity beyond it.
  - Retracement liquidity: the most recent internal swing extreme formed after the last external swing on the leg's side. It is SMC's "inducement", whose definitions disagree.
- **Market mechanism:** In ICT's delivery cycle, ERL taken leads to a draw to IRL, then to the next ERL. Practitioner theory.
- **Mathematical implementation:**
  - `ERL(lv) = s·(P − weak) ≥ −0.1·A`, using R1's weak extreme. Otherwise IRL.
  - Phase state: 1 = ERL taken (≤ H bars ago), 2 = IRL tagged.
  - **Confirmation:** when R1 confirms the leg; when the internal pivot confirms.
- **Required data:** R1's dealing range.
- **Pine v6 availability:** Feasible.
- **Proxy limitations:** The ICT leg is discretionary. The proxy depends on R1's swing definition.
- **Useful when:** as a vocabulary readout for ICT users.
- **Fails when:** used as a multiplier. The alternation is null and sign-unstable.
- **Validation experiment:** Ledger bits ERL / PHASE in LIQ-E13. H: P(IRL first | ERL just taken) − geometry ≠ 0. Pass: |excess| ≥ 2 pp, Holm p < 0.05 OOS on both TFs.
- **Existing evidence:**
  - Phase effects of 1-2 pp flip sign between 1H and 5m [study:ict_liq §1.4].
  - Premium/discount: a REJECT on ICT's reversal side *continued* +1.7 ± 1.4 pp (1H, n 1,369) and +5.1 ± 1.9 pp (5m, n 770). That contradicts ICT [study:ict_liq §1.5].
- **APEX recommendation:** **RESEARCH-ONLY** (ledger bits and an optional tag; no score effect).
- **Sources:** study ict_liq.final §1.4, §1.5, §1.11, ICT-4; ict_pd.final §0.5.

### F11 · FVG and imbalance boundaries as targets
- **Classification:** D; evidence grade moderate (null: reached at random-level rates).
- **Definition:** R3 defines the zones. Here a bullish FVG below price is a sell-side target with near edge = its top. A bearish FVG above price is a buy-side target with near edge = its bottom. Liquidity voids are chains of FVGs; a BPR is the overlap of opposing FVGs.
- **Market mechanism:** In ICT's account, algorithms "rebalance" inefficient prices. The academic counterpart is weak: Barot (about 40,000 FVGs) reports a reaction about 5 pp above a matched random level, with no tradeable edge (via ict_liq E11).
- **Mathematical implementation:**
  - Reached on a touch (≥), unlike pools.
  - **Origin lockout:** a zone becomes ACTIVE only after ≥ 3 bars and after price has moved ≥ 1 ATR away (v2 P22). It applies to every zone, HTF included; that fixes v2's src = 0-only lockout [study:ict_pd §0.8].
  - Partial delivery crops the zone (v2 CE delivery).
  - **Confirmation bar:** the close of the third candle.
- **Required data:** OHLC; HTF via request (R3).
- **Pine v6 availability:** Feasible (v2 already does it).
- **Proxy limitations:** None beyond the definition. The "imbalance" is a price gap, not observed order imbalance.
- **Useful when:** as equal-footing candidates. The user's reference look ("Target: BEFVG") targets an FVG.
- **Fails when:** given a quality bonus. Rejected low-quality FVGs beat the baseline by +7.0 pp (z 3.3) on CME 1H while accepted ones sit at −1.8 pp [study:ict_pd §0.2]. *R10: that +7.0 is one dataset. The same rejected group is −0.3 (CME 5m), −2.1 (BTC 1H) and −3.3 pp (daily), so the honest reading is "quality does not predict reach", not "low quality is better".*
- **Validation experiment:** E3 H4a (pre-registered).
  - H: isolated FVGs are reached more than S(d).
  - Pass: the isolated edge > 0 with CI excluding 0 on both TFs.
  - Result so far fails (below).
- **Existing evidence:**
  - FVG near-edge reach: +0.4 pp (z 0.3, n 1,756) on CME 1H; −0.6 (n 4,950) on 5m; −1.6 (z −1.8, n 3,337) on BTC 1H [study:ict_pd §0.1].
  - E3 OOS: FVG all +1.15 pp [−0.79, +3.12] (1H, n 19,519) and −1.62 pp [−3.26, −0.11] (5m, n 19,462); isolated +1.36 (1H) and −1.69 (5m) [E3-prelim].
  - Breakers once price has left them: −4.9 to −8.3 pp on 1H [study:ict_pd §0.3].
- **APEX recommendation:** **INCLUDE-CORE** as candidate targets with zero intrinsic weight. Including them is no worse than pools (both are geometry) and it keeps the user's signature look. Breakers get a weight below 1, owned by R3. Redundancy: an FVG that overlaps a pool within tol is a tag on that cluster, not a second target.
- **Sources:** study ict_pd.final §0.1-0.3, §0.8; ict_liq.final E11; E3-prelim `models_log_1h.txt`, `models_log_5m.txt`; v2:L905-910, 1566-1577.

### F12 · Previous displacement origins (order-block-like levels)
- **Classification:** D; evidence grade moderate (null as targets).
- **Definition:** The last opposite-colour candle (or its range) before a displacement leg. R3 defines displacement as body ≥ 1.2·A\* and body/range ≥ 0.6, or a two-bar leg [v2:L895-901].
- **Market mechanism:** In SMC, "unfilled institutional orders" sit at the origin. That claim is unverifiable from OHLCV.
- **Mathematical implementation:** R3's definition. Here: near edge, lockout as F11, touch rule. **Confirmation:** when R3 confirms the block (after the displacement completes).
- **Required data:** OHLC.
- **Pine v6 availability:** Feasible.
- **Proxy limitations:** Institutional intent is not observable. The block is a price range, not an order record.
- **Useful when:** as optional targets for SMC users.
- **Fails when:** treated as a better destination than any level at the same distance.
- **Validation experiment:** LIQ-E13 (OB family row in the ledger). H: the OB edge vs S(d). Pass: as LIQ-E1.
- **Existing evidence:** OB reach −1.8 to +2.4 pp [study:ict_pd §0.1]. Nordman OB 73.7% vs 73.7% random (vendor; not re-fetched; unverified, and not used for any decision).
- **APEX recommendation:** **INCLUDE-OPTIONAL** (off by default), zero weight.
- **Sources:** study ict_pd.final §0.1-0.3; skeptic.final §0.1.

### F13 · Fresh sweep-wick extreme (successor pool)
- **Classification:** D for "stops sit beyond the new wick" (plausible, not measured); A for the short-lived re-take excess, which is the post-sweep burst (F20). Evidence grade: moderate for the 3-bar excess, null for reach at 30 bars. *R10: was "A; moderate". The 60.8% raw re-take rate is mostly geometry, because the wick sits very close to price.*
- **Definition:** When a pool is swept and the post-sweep class is REJECTED or RECLAIMED (F18), the event extreme X_e becomes a new pool at once (OF-1). For buy-side, X_e = max H over ts..t_c.
- **Market mechanism:** Faders place stops just beyond the new wick. Breakout buyers who were trapped exit below the old level. 60.8% of REJECT wicks are re-taken within 5 bars, but only 38.3% ever become pivot-5 pivots [study:orderflow_micro §1.7].
- **Mathematical implementation:**
  - Create the pool at the **close of t_c** (the classification bar). Everything is known then. State CONFIRMED, tag WICK.
  - **Lineage:** parentId = the swept pool, nEQ = parent.nEQ + 1 if |X_e − P_parent| ≤ tol (sets RH, F05), priorSweeps = parent.priorSweeps + 1.
  - Eligible as a ranked target only if the user enables "wick pools as targets", because of the burst caveat below. Always used for invalidation ("beyond the sweep high") and for the NEXT race.
  - If a pivot later confirms at the same price and bar, it is the same print (samePx and inBar rule [v2:L1111-1114]), not an extra EQ.
- **Required data:** OHLC.
- **Pine v6 availability:** Feasible.
- **Proxy limitations:** The wick is one feed's extreme. Other venues may differ, especially in crypto.
- **Useful when:** for stops and the next-pool readout.
- **Fails when:**
  - ranked as a destination without a burst-aware baseline. Its +4.3 ± 1.0 pp edge at 3 bars is a two-sided volatility burst and is about 0 at 30 bars [study:orderflow_micro §1.7];
  - when the bar gaps (no wick context).
- **Validation experiment:** LIQ-E4.
  - H: wick successors are reached within 5 and within 30 bars more than a matched placebo level at the same distance, created on a sweep bar (so the burst is controlled).
  - Sample: all REJECT/RECLAIM events on the E3/E6 datasets.
  - Pass: the 30-bar edge vs placebo > 0 with CI excluding 0 on both TFs. Only then may it be a default target.
- **Existing evidence:** Above. BTC 1H 54.3% re-taken within 5 bars; next bar 27-30% [study:orderflow_micro §1.7].
- **APEX recommendation:** **INCLUDE-CORE** as a pool for invalidation, the NEXT race and RH lineage. Target ranking is off by default (eligibility flag). Redundancy: it is the RH constituent of F05; it never inherits score credit.
- **Sources:** study orderflow_micro.final §1.7, OF-1; ict_liq.final §1.13, ICT-11.

### F14 · Normalised-tolerance clustering (the liquidity pool object)
- **Classification:** E (measurement design); evidence grade n/a (design). Its parameters come from penetration and practitioner tolerances.
- **Definition:** A **cluster** is one liquidity pool made of identifiable constituents: same-side levels from any source whose prices lie within a normalised tolerance, under a bounded span.
- **Market mechanism:** Stops beyond nearby prints behave as one band. Osler's stops sit in a band beyond the level, and sweep penetration has a median of 0.23-0.28 ATR [study:ict_liq §1.8]. Counting each name separately would count one price region several times (spec §5: "do not count multiple overlapping names for the same price region as independent confluence").
- **Mathematical implementation:**
  - **Tolerance:**

    `tol_t = max( n_τ·τ , min( k_A·Ã_t , k_%·|C_t| ) )`, with `Ã_t = √(ATR14_t · medTR20_t)`

    - medTR20 is the median true range of the last 20 bars: local volatility, robust to one spike.
    - n_τ = 2 (the tick floor: a tolerance below 2 ticks is noise on the price grid).
    - k_A = 0.10: v2's `eqTol`; practitioner settings are 0.10-0.15 ATR (LuxAlgo-style 0.1·ATR); it equals the q25 of REJECT penetration (0.11-0.12 ATR), so a second print inside it is within micro-poke noise [study:ict_liq §1.8, B10].
    - k_% = 0.5%: a sanity cap that binds only when the ATR is distorted by a gap, a roll or a data error. Percent normalisation alone would be wrong, because penetration medians span ×20 in % of price but only ×2.2 in ATR across 11 datasets [study:orderflow_micro §0.3].
    - **Edge cases (R10):** ATR14 is `na` for the first 14 bars and medTR20 for the first 20. An `na` argument propagates through the arithmetic (the reference does not state what `math.max` returns for `na`; the docs' own examples guard `na` before calling it [docs faq/indicators.md, reference/ta.md]), so guard it: Ã = nz(√(ATR14·medTR20), nz(ATR14, high − low)), and tol = 2τ when both are `na`. Every tolerance term is in price units, so the formula is dimensionally consistent.
    - *R10 note:* E3 and E6 used 0.10·ATR14, not 0.10·Ã. The Ã variant is untested; LIQ-E18b should include both.
  - **Membership** of a new level x on side s, at its confirmation bar:
    - for each live cluster c of side s in state S2-S4, δx = 0 if lo_c ≤ x ≤ hi_c, else the distance to the nearer of lo_c and hi_c;
    - x is eligible if δx ≤ tol_t and the new span max(hi_c, x) − min(lo_c, x) ≤ 2·tol_t (bounded span, no chain drift; Liquidity Flow Pro P14);
    - choose the smallest δx; ties go to the higher importance;
    - otherwise create a new cluster.
  - **Same print:** a level at the same price (within τ/2) printed by the same bar, or by the HTF/STF bar containing it, upgrades the cluster's tags but is not a new constituent [v2:L1111-1114].
  - **Cluster attributes** (spec §4.4):

    | Attribute | Definition |
    |---|---|
    | price P | The outermost constituent (hi for buy-side, lo for sell-side). This is the trade-through trigger |
    | boundaries | The member band [lo, hi] and the stop band [P, P + s·δ], with δ = the learned same-bar REJECT median penetration (prior 0.25·A; measured 0.22-0.23 ATR in E6 [E6-prelim] and 0.23-0.28 in ict_liq), capped at the round (F08). *R10: this is not F19's wick-probe depth p (median max penetration of reclaims, about 0.33 ATR); the two are different quantities* |
    | constituents | Arrays of member price, bar and source code (cap 8); a source-tag bitmask |
    | meaningful touches | Count, last 8 touch bars and median time between touches (F15) |
    | age | Trading time since the first constituent's confirmation. Not bar count: bar-count decay means 10 h on 1m and 25 days on 1H [study:academic_sr §0.3] |
    | freshness | Bars and trading time since the last interaction (a touch or a constituent added) |
    | previous sweeps | Inner-member penetrations (a trade-through of an inner constituent but not of P) and the lineage depth (F13) |
    | reactions | Per touch, the maximum excursion away within 10 bars (ATR); the mean and last values |
    | acceptance beyond | The post-sweep closes-beyond count and the acceptance flag (meaningful only after SWEPT) |
    | current status | The lifecycle state (F18), the state bar and the sweep class |

  - **Moving P outward** (a merge from the registry or an HTF print beyond P) never moves an open ledger probe's edge. A probe keeps the edge it was opened with, so the event it grades does not change mid-trial. That differs from v2 [v2:L1123-1125].
- **Required data:** OHLC, tick size, ATR.
- **Pine v6 availability:**
  - UDT `Pool` with array fields (docs: fields may hold collection references [study:bias_dol §4, docs type_system.md]).
  - `var array<Pool>`, capped at 60 live plus the registry.
  - O(n) per new level and O(n) per bar. Feasible.
- **Proxy limitations:** A cluster is a geometric grouping. It cannot know whether the constituents' stops are distinct orders or the same orders seen twice.
- **Useful when:** always. It is the unit of everything else.
- **Fails when:**
  - tolerance is too wide (unrelated levels merge and the outermost becomes the trigger);
  - too narrow (EQ never forms);
  - on illiquid symbols with coarse ticks, where the 2-tick floor dominates.
- **Validation experiment:** LIQ-E18b (tolerance sensitivity).
  - k_A ∈ {0.05, 0.10, 0.15, 0.20}.
  - Outcomes: (i) the share of clusters with ≥ 2 constituents; (ii) the reach edge vs S(d) of the cluster trigger; (iii) the stability of Draw Score rankings (the share of bars on which the best target changes).
  - Pass: the reach edge is invariant across k_A within ±1 pp. Choose the k_A with the most stable ranking.
- **Existing evidence:** E6 pre-registered the 0.10·A merge [apex/research/experiments/E6 §A.2]. No direct test of alternative tolerances exists yet. At 0.10·ATR14, 40 / 39 / 23% of new level candidates (1h / 15m / 5m) fall within tolerance of a live level and merge at creation. E6 did not calibrate the tolerance [E6-prelim, Part D].
- **APEX recommendation:** **INCLUDE-CORE**. Redundancy: absorbs EQ, multi-source tags and range or session coincidences into one object.
- **Sources:** study ict_liq.final §1.2, §1.8; orderflow_micro.final §0.3; academic_sr.final §0.3; WORKSPACE_INSPECTION P14, R06; apex/legacy/liquidity-flow-pro.pine `f_addLevel` (bounded span, same-point dedupe; read in this session); v2:L1090-1131.

### F15 · Repeated touches: do they strengthen or weaken a level? (by level type)
- **Classification:** C; evidence grade moderate-strong (null: no monotone effect on bars).
- **Definition:** A **meaningful touch** is an episode that starts on a bar whose extreme comes within [P − tolT, P] of the level, exact touches included, without trading through. tolT = max(2τ, 0.10·A). Between episodes there must be at least 3 bars and an excursion away of at least 0.5·A. Otherwise it is one continuous test. This fixes v2's invisible exact touch (`gap > 0` [v2:L654]).
- **Market mechanism:**
  - Two competing stories: more resting orders accumulate (strengthen), or limit depth is consumed by each test (weaken).
  - High-frequency bounce memory is real but decays fast: significant at 45-90 s, not at 180 s (Garzarelli et al. 2014). A one-bounce level decays to 0.5 at about a 350-minute window (Chung & Bellotti 2021, EURUSD) [study:ict_liq E4, E5].
- **Mathematical implementation:**
  - The touch count k, the time between touches Δt_k, the reaction size per touch and the age at each touch are recorded (F14).
  - **Weight = 0 by default.** Bits TESTED (k ≥ 1) and TESTED3 (k ≥ 3) go in the ledger.
  - **Confirmation:** a touch is known at the close of its bar.
- **Required data:** OHLC.
- **Pine v6 availability:** Feasible.
- **Proxy limitations:** Bars cannot see the order book. A "touch" at bar resolution merges many micro-tests.
- **Evidence by level type:**

  | Level type | Evidence | Verdict |
  |---|---|---|
  | Chart swing pools | 1m: 0 / 1 / 2 / ≥ 3 tests −2.0 / −1.9 / −2.1 / −7.3 ± 3.6 pp (n 81,209) [study:academic_sr §2.3]. 1H: 1 test +0.8 ± 0.9, ≥ 3 +2.4 ± 4.6. 5m: +2.8 ± 1.2 / −2.4 ± 4.5 [study:ict_liq §1.16]. E3 H5: touch dummies ΔBrier −0.16e-4 [−0.41, +0.08] (1H) and −0.27e-4 [−1.03, +0.56] (5m). Break within 12 bars after the k-th touch, IS 1H: k = 1 0.770 (n 3,761), k = 2 0.730 (n 204), k ≥ 3 0.750 (n 20) [E3-prelim] | No monotone effect. ≥ 3 tests is noisy, with negative point estimates on 1m |
  | "Tested ≥ 2" (pooled candidates) | 1H −0.428 logit (t −2.5, Holm p 0.19); 5m +0.028 [study:calib_ml §B(b)] | Unsupported |
  | Raw "held more often" | Rises about 14 pp from 1 to 5+ prior bounces **even in a memoryless null** (survivorship). Two thirds of the 1m effect was volatility clustering [study:academic_sr §0.1] | Selection artefact |
  | EQ clusters (repeated prints) | See F05: null in one study, +0.29 logit on 1H in another | Conflicting |
  | Key levels (PD/PW/session) | Not tested separately. E3 H5 pooled SW/PD/PW/SES | Unknown → LIQ-E5 |
  | Round numbers | Once a coarse round is reached it is passed +3.3 pp more often [study:orderflow_micro §0.8] | A reached round weakens slightly |
  | FVG / iFVG | First-touch race 50.0% (CME 1H, n 4,283); iFVG first retest holds 49.1-50.2% (n ≈ 25,000) [study:ict_pd §0.4] | No strengthening |
  | 52-week extremes | Approaching: IV falls; after breakthrough, variance rises [study:classic_levels §1.9] | A volatility barrier |
  | Failed-breakout ("trap") levels on return | Stall vs empty space: EURUSD −6.8 ± 3.7 pp, BTC +2.4 ± 1.3 pp [study:x1_behavioral §0.4] | Market-specific |

- **Useful when:** as an information label ("T2") and a ledger bit.
- **Fails when:** given a monotone reward (v2 `0.35·min(tests, 6)` [v2:L682]).
- **Validation experiment:** LIQ-E5.
  - H (two-sided): break-within-12-bars after the k-th touch differs between k ≥ 3 and k = 1, per level kind (SW, EQ, PD/PW, SES, FVG).
  - Model: logistic break ~ k dummies + log age + lvr + kind × k + dataset.
  - Data: E3 datasets plus BTC/EURUSD, 1H and 5m, chronological 60/40.
  - Pass: the k ≥ 3 vs k = 1 coefficient is significant after Holm, with the same sign IS and OOS on both TFs, for a given kind. Otherwise the touch weight stays 0 for that kind.
- **Existing evidence:** In the table above.
- **APEX recommendation:** **EXCLUDE** as a strength input (spec §4.4: "repeated touches must not automatically increase strength"). Tracking is kept as an attribute (F14) and ledger bit.
- **Sources:** study academic_sr.final §0.1, §0.5, §2.3; ict_liq.final §1.16, E4, E5; calib_ml.final §B(b); orderflow_micro.final §0.8; ict_pd.final §0.4; classic_levels.final §1.9; x1_behavioral.md §0.4; E3-prelim `models_log_*.txt`.

### F16 · Age, freshness and staleness (expiry)
- **Classification:** A; evidence grade weak and conflicting. academic_sr (exploratory) finds that staleness lowers reach; E3's log-age is null; the pre-registered E6 finds no age effect once the baseline is matched on hour of day [E6-prelim]. *R10: was "moderate ... with one conflicting E3 null".*
- **Definition:**
  - age = trading time since confirmation;
  - freshness = time since the last interaction;
  - stale = age beyond a source-specific horizon.
- **Market mechanism:**
  - Survivorship: a level that has resisted for days sits against hour-to-day trend persistence (Safari & Schmidhuber 2025, via academic_sr).
  - Stops are placed a median 0.43% from the market and live a median 0.46 days (Osler 2005, via orderflow_micro).
- **Mathematical implementation:**
  - **Trading time** = the number of bars × chart seconds, excluding session breaks. Use bar count × `timeframe.in_seconds()`, which skips closed hours automatically on bar data.
  - **Staleness ratio prior** r(age) (multiplicative on reach). It is applied only as a learned ledger bit STALE (age > 24 h intraday, > 72 h on 1H) with a neutral default.
    - The measured priors, if the user enables them:
      - 1m: 0.98 / 0.96 / 0.94 / 0.85 / 0.78 / 0.83 for < 1 h / 1-4 h / 4-12 h / 12-24 h / 24-72 h / > 72 h;
      - 5m: 0.97 / 1.02 / 1.01 / 0.97 / 0.79 / 0.70;
      - 1H: about 1.0 to 72 h, then 0.85-0.91 [study:academic_sr §2.3].
  - **Expiry** (lifecycle S1-S4 → S10, F18):
    - chart swings: age > max(10 trading days, 2,000 bars);
    - session tags: superseded after one instance, then the price lives on as an aged key for 2 trading days unless it is also a swing;
    - PD/PW/PM: superseded tag at the next period;
    - registry eviction at capacity by tier × freshness decay in trading time.
  - **No maturation ramp.** v2's ramp is about 10× too strong [study:academic_sr §0.3].
  - **Confirmation:** age is updated at every confirmed close.
- **Required data:** Bar time, chart TF seconds.
- **Pine v6 availability:** `timeframe.in_seconds()`, `time` [docs]. Feasible.
- **Proxy limitations:** Trading time from bars miscounts holidays and half days. Crypto has no session breaks.
- **Useful when:** for the expiry rule (spec §5: "a zone must not remain active indefinitely without justification") and the STALE reason code.
- **Fails when:** decay is set in bars (time-frame-dependent), or a ramp rewards middle-aged pools.
- **Validation experiment:** LIQ-E6.
  - H: pools older than 24 h (1-5m) or 72 h (1H) are reached less than S(d) at matched distance and trend tercile.
  - Data: 1m/5m/1H CME and BTC, **without** a short-life cap (E3 capped swing life at 500 bars, which removed old pools).
  - Pass: the reach ratio < 0.95 with CI below 1 in both IS and OOS on at least 2 of 3 TFs. Then the STALE prior is applied by default with shrinkage weight m = 200 probes.
  - *R10 addition:* the baseline must also be matched on the hour of day of the sample bar, because E6 showed that unmatched age buckets pick up the intraday volatility clock.
- **Existing evidence:**
  - Stale pools: −6.9 pp (12-24 h) and −10.4 pp (24-72 h) on 1m; −9.9 / −13.6 pp beyond 24 / 72 h on 5m; −9.4 pp beyond 72 h on CME 1H; −4.6 pp on NQ/GC/EUR 1H. 6 of 6 symbols negative at 1m [study:academic_sr §0.3, §2.3].
  - Conflicting: log-age OOS ΔBrier −1.19e-4 on 1H (worse) and +1.23e-4 on 5m (n.s.) [E3-prelim, H6]. E3's universe limited swing life to 500 bars and PD to one day, so the regime differs.
  - calib_ml: log age +0.145 (5m) vs −0.260 (1H). Opposite signs, both Holm-significant [study:calib_ml §B(b)].
  - **E6 (pre-registered, 21 dataset × TF series, pools 0.25-4 ATR, hit within 20 bars):** no age bucket (0 to ≥ 10 trading days; 0 to 2,000 bars) meets the pre-registered both-splits rule on any TF. The one hit, 15m at age 1 day (−5.6 IS / −3.5 OOS pp), vanishes against an hour-of-day-matched baseline (+0.4 / +1.6; exploratory). It was clock-time composition, not ageing. The only age effect is in *reaction*: levels 0-1 trading days old close back inside on the sweep bar 2-3 pp more often than placebos (5m and 15m IS; not significant OOS). E6 recommends expiry as a resource rule and no stale-level penalty [E6-prelim, B.6, Part E.4].
  - *R10 reading:* the academic_sr deficits were measured against a distance-and-trend-matched baseline without clock matching, which is the confound E6 identified. The conflict is not resolved; LIQ-E6 must match on hour of day.
- **APEX recommendation:** **INCLUDE-CORE** for the expiry rule (as a resource rule: object budget and age cap) and the age/freshness attributes. The reach ratio is a learned ledger bit (neutral default) until LIQ-E6 passes. *R10:* the optional user-enabled staleness priors above should stay off by default, and the input tooltip must say that the evidence conflicts.
- **Sources:** study academic_sr.final §0.3, §2.3, ACAD-2; calib_ml.final §B(b); orderflow_micro.final §0.1; E3-prelim `models_log_*.txt`; v2:L668-673, 1814-1823.

### F17 · Stacked pools and path crowding (low-hanging fruit vs "outermost is the draw")
- **Classification:** C; evidence grade moderate (heterogeneous sign).
- **Definition:** nIn = the number of unswept same-side pools between price and a target. A stack is a set of same-side clusters within a window (v2 0.75 ATR).
- **Market mechanism:**
  - Cascades through inner stops can accelerate price into the outer pool (Osler 2005). That pushes the effect positive.
  - Book depth at each inner level can absorb the move (Kavajecz). That pushes it negative.
- **Mathematical implementation:**
  - nIn is counted per target. STACKED and INNER bits go in the ledger.
  - **No fixed multiplier.** v2's inner ×0.70 and `+0.45·stack` are removed.
  - **Logical note:** for "which liquidity is reached *next*", the inner pool is the only candidate, because the outer cannot be reached first. The outer pool is a *destination*, not the next pool [study:ict_liq §1.6].
  - **Confirmation:** recomputed every confirmed bar.
- **Required data:** The pool list.
- **Pine v6 availability:** Sort indices per side, O(n log n) (v2 `f_stackSide`). Feasible.
- **Proxy limitations:** Inner pools are proxies for depth that is never observed.
- **Useful when:** as a reason code ("behind 2 pools") and a per-chart learned bit.
- **Fails when:** hard-coded in either direction.
- **Validation experiment:** LIQ-E7.
  - H: the nIn effect on reach is heterogeneous across markets.
  - Method: per dataset, the edge vs S(d) by nIn ∈ {0, 1, 2, ≥ 3} with targets 1-4 ATR away and no opposing FVG; random-effects meta-analysis.
  - Pass for a *universal* default: the heterogeneity I² < 25% and the pooled effect CI excludes 0. Otherwise the default stays neutral and per-chart learning applies.
  - Scale-matched phantom control required: phantom pools with the same nIn geometry [study:classic_levels §1.11].
- **Existing evidence:**
  - nIn 0 / 1 / 2 / ≥ 3, edge in pp: NQ 1H −0.1 / −3.0 / −8.5 / −8.6; GC 1H +1.3 / −0.9 / −4.7 / −2.9; BTC 1H +0.0 / +2.2 / +4.9 / +8.0; 5m pooled +0.7 / +4.0 / +4.3 / +5.1 [study:ict_liq §1.6].
  - A sibling's −6 / −10 / −29 pp was contaminated by a corrupted GC file.
  - With the 15-ATR ejection, the 1m/5m effect almost vanishes. Young pools (< 4 h) show positive crowding [study:academic_sr §0.4].
  - E3 H6: stack +0.10% BSS on 5m (CI excludes 0) but −0.09% on 1H [E3-prelim].
- **APEX recommendation:** **RESEARCH-ONLY** (ledger bits; reason code). The "Far objective" ranking preference in F22 serves traders who want the outermost pool.
- **Sources:** study ict_liq.final §1.6, ICT-10; academic_sr.final §0.4, §2.4; classic_levels.final §1.11; E3-prelim `models_log_*.txt`; v2:L682-685, 1230-1251, 1912-1927.

### F18 · The 10-state liquidity lifecycle (exact transition rules and double-count prevention)
- **Classification:** E (definition); evidence grade n/a. The thresholds are data-derived and are calibrated by E6.
- **Definition:** Every cluster (F14) and zone (F11/F12) carries exactly one state:

  | Code | State | Meaning |
  |---|---|---|
  | S1 | CANDIDATE | Provisional, not yet knowable as a confirmed level (developing pivot, running session or period range, forming OR). Display-only, never ranked, never alerted |
  | S2 | CONFIRMED | Known and unswept, but not eligible as a target (dormant: outside the reach radius, origin lockout, chart-TF gated, or a wick pool with targeting off) |
  | S3 | ACTIVE | An eligible destination candidate. Ranked by DOL.RANK |
  | S4 | APPROACHING | ACTIVE and imminent: the chart's empirical frequency of a level this far being traded through within H_a = 3 bars is ≥ 0.50 |
  | S5 | SWEPT | Traded through (consumed as a destination), with the post-sweep class still pending |
  | S6 | RECLAIMED | Closed beyond, then closed back inside: either before acceptance (multi-bar reclaim) or after acceptance (failed breakout) |
  | S7 | REJECTED | The sweep bar itself closed back inside |
  | S8 | ACCEPTED BEYOND | K consecutive closes beyond the level, starting at the sweep bar |
  | S9 | MITIGATED | Terminal "consumed and closed": a swept pool whose post-sweep reaction window has ended, or a zone delivered to its configured depth |
  | S10 | EXPIRED | Terminal, removed without ever being swept |

- **Market mechanism:** A pool is a set of resting orders that exists until price trades through it. After that, the orders that were there are filled. What remains is a new configuration (wick stops, trapped breakout traders), which is a new pool, not the old one.
- **Mathematical implementation:** All conditions are evaluated at the close of bar t. ts = the first trade-through bar; c_k = cl_{ts+k} (F-notation §1.4); pmax_k = max_{j≤k} pen_{ts+j}.

  | # | From → To | Exact condition at close of t | Side effects |
  |---|---|---|---|
  | T1 | ∅ → S1 | A source-specific provisional extreme exists: a pivot with its left side satisfied and fewer than R right bars; a running session, period or OR range | Display only, flagged provisional |
  | T1x | S1 → deleted | Invalidated before confirmation (a right-side bar exceeds the pivot; the window is still running) | No record. It was never assertable |
  | T2 | S1 → S2 | The source's confirmation rule holds (F01-F13: pivot p + R; first bar of the next period; last bar overlapping the session; third FVG candle; close of the sweep classification bar for wick pools) **and** no trade-through of P since the print | Cluster merge (F14). A new id, or constituents added to an existing cluster. *R10 edge case:* PD/PW/PM levels (and registry re-entries) are known at the open of their confirmation bar, which is outside the period that printed them, so that bar can itself trade through P. Then apply T2 and T7 on the same close: the level is recorded as born and swept (class by F19; GAP if it opened beyond P). It is never silently dropped. Pivots and session extremes cannot hit this case: their confirmation bar is inside the printing window or bounded by it |
  | T3 | S2 → S3 | Eligible: 0 < d ≤ d_max(H); zone lockout satisfied (≥ 3 bars and ≥ 1 ATR away); source enabled; chart-TF gate passed; wick-target flag on (wick pools only) | Opens a candidate-ledger probe (one per H window) |
  | T4 | S3 → S2 | Eligibility lost without a trade-through: d > 1.1·d_max(H) (hysteresis), or the source is disabled | Pending probes run to their end. No new probes while dormant |
  | T5 | S3 → S4 | S_{s,b}(u; H_a = 3) ≥ 0.50 (empirical; fallback d ≤ 0.33·H_a^0.57 ≈ 0.62 ATR, from E6's universal d50(H) [E6-prelim]). *R10: the original analytic fallback 2Φ(−d·κ/√3) with κ = 1.5 puts the 0.50 point at 0.78 ATR, about 25% beyond E6's measured d50(3) of 0.60-0.64 ATR (1h/15m/5m), because E6 rejects the √H scaling at short horizons (β 0.55-0.58)* | Optional "approaching" alert. The DOL incumbent is frozen against swaps while S4 (fixes v2's swap-just-before-hit) |
  | T6 | S4 → S3 | S_{s,b}(u; 3) < 0.35 (hysteresis) | — |
  | T7 | S2/S3/S4 → S5 | TT_t (strict, tick grid). If s·(O_t − P) > 0 the sweep class is GAP | **Removed from the destination set permanently.** Open probes on its edge resolve as hits. One sweep event per side per bar (rule D2). Successor wick pool spawned after classification (F13) |
  | T8 | S5 → S7 | c_0 ≤ 0 (closed back inside on ts) | Class WP or SR0 by depth (F19). REACT record opened at t_c = ts |
  | T9 | S5 → S6 | c_0 > 0 and the first close back inside at k ∈ [1, N−1] before acceptance | Class SR_k. REACT record at t_c = ts + k |
  | T10 | S5 → S8 | c_0, …, c_{K−1} > 0 (K consecutive closes beyond from ts). Optional distance variant: c_{K−1} ≥ 0.10 | Class BA. REACT record at t_c = ts + K − 1 |
  | T11 | S8 → S6 | A close back inside (c ≤ 0) within M bars after the acceptance bar | Subclass FB (failed breakout). REACT record re-keyed to class FB at that bar |
  | T12 | S6/S7/S8 → S9 | The REACT race resolved (CONT/REV) or H_r bars elapsed since t_c. For S8 also: M bars without failure (class AH), then wait for REACT | Pool archived (ghost on the visual record if it was ever the active DOL, with its time to hit) |
  | T12z | S5(zone) → S9 | Zones: a touch sets "reached" (destination hit); delivery to the configured depth (CE default, R3) sets MITIGATED. A full close through hands the zone to R3's inversion logic | — |
  | T13 | S1-S4 → S10 | Any of: (a) age > the source horizon (F16); (b) dormant in the registry and evicted at capacity; (c) a data segment break crosses its life (a bar gap > 3× the expected spacing on 24/7 symbols, > 80 h on CME; or a roll jump-and-back); (d) label superseded and no other source supports the price; (e) the user disabled the source | Probes are cancelled (not booked) if (c). Otherwise booked to their end. A ghost if it was ever the active DOL |

  - **Defaults with justification** (calibration by E6 §A.4 supersedes them). *R10: E6 has now reported [E6-prelim, B.3 and Part D.1]; the defaults below are updated to its adopted values, with the author's original values in brackets.*

    | Parameter | Default | Justification |
    |---|---|---|
    | N (reclaim window) | 3 (unchanged) | Multi-bar reclaims beyond bar 3 are rare: RECLAIM at +1 / +2 / +3 is 12-15 / 4.5-9.7 / 2.4-6.3% of sweeps [study:orderflow_micro §1.8]; E3 used N = 3. E6: N = 3 closes including the sweep bar, stable and universal on 1h/15m/5m (80-83% of reclaims within 20 bars happen by the 3rd close) |
    | K (acceptance) | **3** (was 2) | E6's pre-registered Youden-J estimand is not identified (argmax at the grid edge, 6). On a target aligned to each rule's decision bar (exploratory) J is flat from k ≈ 3, and E6 adopts K = 3 = N. *R10 logic fix:* with the old K = 2 < N = 3 a close beyond on ts and ts+1 triggers acceptance at ts+1, so SR_2 (a reclaim at k = 2) could never occur and the +2 reclaims the N row cites would have been labelled FB. K = N removes both that dead class and any unresolved state |
    | M (failed-breakout window) | **11** (was 5) | E6: q80 of failure time after a K = 3 acceptance, + 1 = 11 bars on every TF (OOS 11-12). The failure hazard equals the matched-placebo hazard, so M is bookkeeping, not behaviour. (Author's rationale: close-based breakouts return inside within 5 bars 53-62% of the time, null 48-53% [study:price_action §0.9]) |
    | H_r (reaction horizon) | 60 bars | Same as E3/E6 and the spec's default forecast horizon |
    | H_a (approach horizon) | 3 bars | The post-sweep burst scale. E6 measured d50(3) = 0.60-0.64 ATR and d80(3) ≈ 0.18 ATR; d50(H) ≈ 0.33·H^0.57 ATR, universal across 5m-1h. E6's own state table defines APPROACHING at the forecast horizon H instead (≈ 1.22 ATR at H = 10). APEX's S4 means "imminent", so H_a = 3 is kept, but the freeze-against-swaps rule must not be applied at the forecast H, where most targets would qualify |
    | d_max(H) | The distance where S_{s,b}(·; H) falls to 0.02; capped at the ejection distance (v2 15 × atrE) | Fallback 2.326·√H/κ ATR (= 12.0 ATR at H = 60, κ = 1.5; R10 recomputed), close to v2's 10/15 ATR. *R10:* E6 rejects √H scaling (reach distance grows about as H^0.55-0.6), so this analytic fallback is only a cap, not a calibrated quantile |
    | p (wick-probe depth, F19) | **0.33 ATR** (was a 0.25 prior) | E6: median max penetration of reclaims within N = 0.319 / 0.333 / 0.343 ATR (1h / 15m / 5m); per TF, not universal. WP and SR behave identically, so p is a display boundary only |

  - **Double-count prevention**, the "D-rules":
    - **D1, consumed once.** A pool is a destination only in S3/S4. After T7 it can never re-enter ranking, even if price returns. A later level at the same price is a **new** cluster (new id, lineage → parentId, priorSweeps + 1). It inherits no score credit.
    - **D2, one event per side per bar.** If one bar trades through several same-side clusters, all go to S5. The event layer emits **one** sweep event, keyed to the outermost swept cluster (the highest tier on ties). The others are listed as co-swept. This fixes v2's per-pool `±tier` summation into `liqEvt` [v2:L1580-1582]. E6 §A.5 measures v2's over-count ratio.
    - **D3, one object per price region.** Overlapping names (PDH + swing + session high + EQ within tol) are one cluster with a tag bitmask. Tags are reason codes, never additive confluence.
    - **D4, one store per level.** A level lives in either the pool or the registry. Re-entry merges into an existing cluster within tol (v2 behaviour [v2:L1825-1852]).
    - **D5, ledger hygiene.** At most one probe per cluster per H window. A swept cluster's probes resolve and close. A probe's edge never moves (F14).
    - **D6, destination and reaction are not double-counted.** The sweep event feeds DOL.REACT only. The swept pool's Draw Score has ended (D1). Nothing in DOL.RANK reads the sweep class (F22, F28).
    - **D7, partial penetration is not a sweep.** A trade-through of an inner constituent that does not take P increments `previous sweeps` but leaves the state unchanged.
    - **D8, exact touch is a test.** H = P is a touch (F15), not a sweep.
  - **Unconfirmed sweep:** a trade-through on the live bar sets the live flag `SWEEPING` (display only). The confirmed state changes only at the close (T7).
- **Required data:** OHLC, tick size, the chart's empirical reach surface.
- **Pine v6 availability:**
  - An int state field on the UDT; transitions inside `if barstate.isconfirmed`.
  - The live flag is computed outside the confirmed block, display-only.
  - O(n) per bar. Feasible.
- **Proxy limitations:**
  - States describe price relative to a level. They do not observe order fills.
  - "Consumed" is an assumption about stops, consistent with ICT's and v2's decision history.
- **Useful when:** always. It makes alerts, ghosts and the ledger consistent.
- **Fails when:**
  - thresholds are mis-set (E6 calibrates them);
  - data gaps (rule T13c);
  - continuous-contract rolls create false trade-throughs (the GC interleaving in the study data: 742 bars with |Δ| > 1.5% [study:ict_liq App. A]).
- **Validation experiment:** LIQ-E8 (= E6 §A.4, pre-registered) and LIQ-E9 (= E6 §A.5).
  - E6 estimates p, N, K, M, the approaching band and the expiry age on IS, with a stability check OOS. Stable if the OOS point lies inside the IS 95% CI.
  - LIQ-E9 replays v2's `liqEvt` with per-pool summation vs D2 de-duplication. Reported: the over-count ratio, single-bar sign flips and the induced D change.
  - Pass for D2: none needed (correctness). The report quantifies the defect.
- **Existing evidence:** Shares of sweep classes: same-bar REJECT 36-50%; still beyond after 3 bars 27-37% [study:orderflow_micro §1.8]. The v2 defects are documented in [study:ict_liq §0.8b-c].
  - **E6 (pre-registered; 21 dataset × TF series, 84,578 first trade-throughs, 126,852 matched placebos; GC excluded)** [E6-prelim]:
    - pooled 1h / 15m / 5m shares: gap-through 1.2 / 1.3 / 1.1%; WP 35.0 / 34.7 / 34.7%; SR 35.5 / 34.7 / 34.8%; unresolved after 3 closes 28.3 / 29.4 / 29.4%; 48.5-50.9% close back inside on the sweep bar;
    - LIQ-E9 is answered: 23.9 / 19.5 / 16.6% of raid bars sweep ≥ 2 pools. v2's summed `liqEvt` over-counts raw increments by 1.15 / 1.10 / 1.10×, differs from one-event-per-side on 14-23% of raid bars, and flips sign on about 25% of raid bars either way. This supports D2 and the zero raid → D weight (§7.1);
    - 0 of 42 subtype × TF × split real-minus-placebo tests pass; no transition carries directional information.
- **Mapping to the APEX ∞ §7.4 state list (R10 completeness check).** APEX ∞ names 14 states. The 10 states here cover them as follows: Discovered + Provisional = S1; Touched = D8 (an attribute and reason code, not a state); Partially consumed = D7 (an inner constituent traded through, P not); Consumed = S9; Invalidated = T1x (before confirmation) or T13c (data break). E6 Part D gives a 14-state table built on the same thresholds. The architect should choose one list and keep both mappings in the specification.
- **APEX recommendation:** **INCLUDE-CORE**.
- **Sources:** spec §4.5; study ict_liq.final §0.8, §1.13; orderflow_micro.final §1.7-1.8; price_action.final §0.9; skeptic.final §0.11 (ghosts); apex/research/experiments/E6_sweep_lifecycle.md (pre-registration, read in this session); apex/legacy/liquidity-flow-pro.pine sweep/taken/test commit (read in this session); v2:L1554-1596.

### F19 · Sweep taxonomy (7 classes) with formal rules
- **Classification:** D (labels); evidence grade strong that no class carries a reliable reversal edge; weak for a failed-breakout lean against the HTF trend.
- **Definition:** Classes of a sweep event, buy-side shown (mirror for sell-side), with P, ts and A\* = A_{ts−1}.

  | Class | Rule | Classification bar | Lifecycle state |
  |---|---|---|---|
  | **UNC** · unconfirmed sweep | A trade-through on the live bar, not yet closed | live | (live flag only) |
  | **GAP** · gap-through | O_ts > P | ts | S5 → S9 (excluded from the taxonomy statistics) |
  | **WP** · wick probe | First close ≤ P at k ≤ N−1 **and** pmax < p | that close | S7 if k = 0, else S6 |
  | **SR** · sweep and reclaim | First close ≤ P at k ≤ N−1 **and** pmax ≥ p | that close | S7 (SR0) or S6 (SR_k) |
  | **BA** · breakout and acceptance | c_0, …, c_{K−1} > 0 | ts + K − 1 | S8 |
  | **FB** · failed breakout | BA, then a close ≤ P within M bars of acceptance | the failure bar | S8 → S6 |
  | **CONT / REV** · sweep followed by continuation / reversal | The outcome of the REACT race from the classification bar (F28): continuation barrier U = X_e + x·A\* first (CONT) vs reversal barrier O first (REV) | the resolution bar | S6/S7/S8 → S9 |

  - p = the wick-probe depth: the chart's learned median penetration of reclaimed sweeps, `p̂ = (n·med + 30·p₀)/(n + 30)` from the last 300 events. These follow E6's pre-registered WP/SR definitions so that Phase 6 measures exactly what the engine labels. *R10:* the prior is p₀ = 0.33 ATR, E6's measured value (0.319 / 0.333 / 0.343 on 1h / 15m / 5m) [E6-prelim]; the author's 0.25 was a REJECT-median figure, a different quantity. E6 found WP and SR behave identically, so p is a display boundary only.
- **Market mechanism:**
  - A trade-through triggers whatever stops rested there. Whether price then continues depends on whether the triggered flow and new initiative exceed resting liquidity.
  - **A candle never proves that institutions hunted stops.** Stop hunting by G10 FX dealers is documented in the UK FCA's 2014-15 final notices (via orderflow_micro), but its frequency is unknown. Bars cannot identify who traded.
- **Mathematical implementation:** Context features recorded at the classification bar. None of them changes the class; all are REACT ledger cells (F28):
  - level penetration pmax;
  - close location c;
  - wick-to-body WB_ts;
  - volatility expansion TR_ts/A\*;
  - displacement (R3 rule);
  - a subsequent BOS or CHoCH within 12 bars (R1 event, stamped with its knowable bar);
  - follow-through c_3;
  - relative volume v_ts/median(v, 20), **only if** volume quality passes (non-zero, non-constant over 50 bars);
  - HTF alignment of the raided side (R7, confirmed HTF);
  - session block.
  - Naming in the UI: "Sweep · REJECT" means price traded beyond and closed back inside. Tooltips say: "resting stops, if any, would have been triggered; this does not identify who traded."
- **Required data:** OHLC; optional volume; R1/R3/R7 events.
- **Pine v6 availability:** Feasible. One record per side per bar (D2), capped at 96 open records.
- **Proxy limitations:**
  - Volume on FX is tick volume.
  - The candle-sign delta proxy agrees with true aggressor delta only 60-66% of the time [study:orderflow_micro §0.9].
  - "Absorption" (68.6% of rejected sweeps on BTC with true taker data) leans continuation, not reversal.
- **Useful when:** as alerts, labels and REACT cells. Classes are honest descriptions.
- **Fails when:** used as reversal signals; when the HOLD threshold depends on a display input (v2 `lv.top` [v2:L1762]); when 1-tick pokes count as full REJECTs.
- **Validation experiment:** LIQ-E10 = E3 H2 (pre-registered; final run pending) plus E6's placebo comparison.
  - H: R3 (confirmed sweep-and-reclaim) improves reversal over the RaceSurface.
  - Pass (pre-registered): the R3 edge > 0 with CI excluding 0 pooled on both TFs, **and** R3 − W > 0 on at least one TF with the same sign on the other.
  - E6: a subtype "carries directional information" only if its CONT excess vs a matched placebo has |Δ| ≥ 2 pp with Holm p < 0.05 OOS, the same sign IS, on at least one TF.
- **Existing evidence:**
  - E3 H2, reversal-rate edge vs the RaceSurface, OOS (1H / 5m) [E3-prelim]:
    - W (all events): +0.65 [−0.09, +1.46] (n 6,931) / −0.89 [−1.47, −0.33] (n 9,514);
    - R0: +0.55 / −1.23;
    - **R3: +1.20 [+0.16, +2.31] (n 5,495) / −0.98 [−1.86, −0.16] (n 7,511): fails the pass rule;**
    - R3M (reclaim + MSS): reversal rate 66.9% vs geometry 68.7% (1H, edge −1.79 [−4.48, +1.00], n 1,349);
    - ACC: 15.2% vs 16.9% (−1.78 [−3.53, +0.01]).
  - **R3M shows why raw rates mislead.** 67% "reversal" looks strong but is geometry: after the MSS the opposite pool sits a median 1.28 ATR away against 3.30 ATR to the new extreme (OOS 1H). *R10: the original 1.25 / 3.19 were the IS medians, quoted next to OOS rates.*
  - **E6 (pre-registered, placebo design):** every subtype's P(continuation first) equals the driftless race geometry of its classification bar and the same subtype at a matched random price. 0 of 42 subtype × TF × split tests pass (smallest family Holm p 0.084) [E6-prelim].
  - ict_liq: REJECT +1.5 ± 0.7 pp continuation (1H, n 5,899); 5m +0.6 ± 0.9; HOLD with the 100-bar trend +2.3 ± 1.1; HOLD against −2.3 ± 1.6 [study:ict_liq §1.8].
  - ict_struct: REJECT → continuation 52.6% (n 1,402); HOLD against the HTF swing → reversal 56% (n 381).
  - orderflow_micro: any RECLAIM −1.5 ± 0.7 pp reversal lean (n 4,253, 9 datasets, signs mixed); depth buckets within ±2.6 pp.
  - Practitioner tests: Mesfin (MNQ 2021-25, 6,442 Asia "liquidity grabs"): fading and following both lose after friction; gross content 0.2-0.8 points [study:session_stats §2.4].
  - x1_behavioral: the REJECT share moved in opposite directions by market after 2021 (BTC 41.5% → 46-50%; EURUSD 50.0% → 36.8%).
- **APEX recommendation:** **INCLUDE-CORE** as labels, events, alerts and REACT cells, with **no** forecast weight. Optional static prior, off by default: HOLD/BA against the HTF trend → λ = −0.10 logit on P(CONT) (about −2.5 pp), as in F28, gated by REACT. *R10: the original "−0.5 continuation lean" copied ICT-9's event weight into v2's `liqEvt`/D vector, which is not a logit or a pp lean; E6 found no level-specific effect for accepted or failed breakouts either.*
- **Sources:** spec §4.6; study ict_liq.final §1.8, ICT-9; orderflow_micro.final §0.5, §0.9, §1.8, OF-2; ict_struct via ict_liq X2; session_stats.final §2.4; x1_behavioral.md §0.1; E3-prelim `h2_results.txt`; apex/research/experiments/E3_dol_hypotheses.md §A.2 and E6 §A.3.

### F20 · Post-sweep two-sided volatility burst
- **Classification:** A; evidence grade moderate-strong.
- **Definition:** For a few bars after any pool trade-through, excursions in both directions exceed what the current volatility predicts.
- **Market mechanism:** Stop cascades (Osler 2005: 15 min-2 h). In crypto, liquidation cascades (88% of forced selling within 30 minutes of onset, Oct 2025, via academic_sr).
- **Mathematical implementation:**
  - A variance multiplier on the forward-variance path used by DOL.RANK, the race and ETA:

    σ²_{t+j} ← σ²_{t+j}·(1 + b·e^{−(j + Δ)/τ_b})

    - Δ = bars since the last sweep event; τ_b = 5 bars;
    - **b prior 0.60** (R10 correction; was 0.40). A next-3-bar range ratio of 1.15-1.23 means a 3-bar variance ratio of 1.32-1.51 (range scales with √variance). But the multiplier decays inside those 3 bars: its mean over j = 1..3 is 1 + b·0.679 (at Δ = 0, τ_b = 5). Matching 1.32-1.51 needs b = 0.48-0.75. b = 0.40 gives only 1.27, i.e. a range ratio of 1.13, below every measured series. With b = 0.60 the implied range ratios are 1.19 / 1.11 / 1.04 at 3 / 10 / 30 bars, against the measured 1.15-1.23 / 1.08-1.15 / 1.04-1.10 [study:orderflow_micro §1.9]. R10 recomputed these numbers;
    - b is learned per chart as the ratio of realised to predicted two-sided range on sweep bars, shrunk with weight 50 events;
    - b = 0 on daily and higher charts of equities (no burst measured).
  - Applied to **both** the model and the ledger baseline (fairness: on BTC the unconditional baseline flatters EDGE by 2-3 pp after sweeps [study:orderflow_micro §1.9]).
  - **Confirmation:** at the close of the sweep bar.
- **Required data:** OHLC.
- **Pine v6 availability:** Feasible (scalar state).
- **Proxy limitations:** It measures range, not direction or order flow.
- **Useful when:** for PoT, ETA and race readouts within about 10 bars of a sweep, and for ledger fairness.
- **Fails when:** applied as a direction signal; on daily equities.
- **Validation experiment:** LIQ-E11.
  - H: adding the burst term improves log-loss of the touch probability within H = 10 for levels 0.5-3 ATR away, on bars within 5 bars after a sweep.
  - Baseline: the same model without the term.
  - Pass: ΔLL > 0 with a day-block CI excluding 0 on at least 4 of 6 intraday datasets, and no dataset worse by > 1%.
- **Existing evidence:**
  - Next-3-bar range on sweep bars ÷ all bars within ATR5/ATR50 deciles: 1.15-1.23 on six intraday series (EURUSD, NQ, GC, BTC); 1.04-1.10 at 30 bars; 0.96-0.99 on daily equities [study:orderflow_micro §1.9].
  - Re-take +4.1 ± 0.6 pp and throwback +3.2 ± 0.6 pp at 3 bars.
- **APEX recommendation:** **INCLUDE-CORE** as a variance input (learned amplitude). Redundancy: part of the single variance model with the clock and the volatility unit (§4). Never a separate Draw Score term.
- **Sources:** study orderflow_micro.final §0.6, §1.9, OF-6; academic_sr.final §0.6; quant_pot.final §1.8-1.9.

### F21 · Reach backbone: distance, volatility unit, horizon and the intraday clock (the PoT model)
- **Classification:** A; evidence grade strong.
- **Definition:** For each candidate, the probability that a level at this distance is traded through within H bars on this chart. It is estimated as a random-level frequency, independent of the level's label.
- **Market mechanism:**
  - First passage of a continuous price path. The reflection identity P(touch within H) = 2 × P(finish beyond at H) holds on real bars (ratio 1.99-2.02 at 0.5-4 ATR, CME 5m and 1H) [study:quant_pot §0.4].
  - Variance is seasonal: ES 5m variance at 09:30 ET is 4.67× the day mean, and 0.20× at 23:30 [study:quant_pot §2.2].
- **Mathematical implementation:**
  1. u_i = s·(e_i − C_t)/U_t (blended unit). Display d_i in ATR and n_i in ticks.
  2. **Empirical surface:**
     - S_{s,b}(u; H) from all completed H-bar windows (v2 step 0 [v2:L1526-1532]);
     - rows = side × time-of-day block b (8 × 3-hour blocks in `tz`, TIME-2);
     - partial pooling `p_cell = (nE·p̂_cell + 30·p_pooled)/(nE + 30)`, with nE = n/(0.6·H) for overlap [study:quant_pot §1.12-1.13].
  3. **Analytic prior**, driftless: `pA = 2Φ(−s·(e − C)/√V_H)`, with V_H = Σ_{j=1..H} σ²_{t+j} the forward variance from R6's clock plus F20.
     - Future bar times come from `time(timeframe.period, bars_back = −j)`, valid for −1…−500 [docs reference/time.md]. *R10:* the docs say only that this returns the "expected" timestamp of the bar N bars ahead. They do not say whether weekends, the daily halt or holidays are skipped (unverified), and on non-time-based charts the value is unreliable [docs concepts/time.md]. Test it on CME, FX and crypto charts before the clock depends on it.
     - Fallback: σ = A/κ with κ = 1.5 (measured 1.39-1.54 on clean CME [study:skeptic §0.2]).
     - **No drift.** Drift costs 3.66% log-loss, CI +2.99 to +4.32% [study:quant_pot §0.2].
  4. **Blend:** `p0 = (nEff·pE + 30·pA)/(nEff + 30)` (v2 `f_potModel` form [v2:L1303-1311]). No 95% cap inside the maths (display only).
  5. **Warm-up prior** (before n ≥ max(150, 20·H) windows): the universal compact curve `logit p = a + b1·ln d + b2·(ln d)² + c·lvr + e·s`.
     - Fitted in E3 at H = 60: 1H a = 1.494, b1 = −1.019, b2 = −0.259, c = −1.341, e = +0.110; 5m a = 1.548, b1 = −1.053, b2 = −0.174, c = −0.573, e = −0.007.
     - Leave-one-instrument-out Brier is within about ±0.01 of each instrument's own fit (range −0.015 to +0.009) [E3-prelim, transfer; exploratory].
     - Interpolate the coefficients in log(TF seconds) between 5m and 1H. Outside that range, use the analytic prior only.
     - **R10 limits on this prior:**
       - d is in **ATR14** units, as fitted, not in the blended unit U of step 1.
       - It was fitted at **H = 60 only**. At any other H, use the analytic prior.
       - **Ranking transfers; level does not.** On 1H the leave-one-out curve missed each CME instrument's level by 5-10 pp (calibration-in-the-large −0.066 to −0.105). On 5m it was within ±4.3 pp. The 1H fit is about 76% BTC 2016-21 [E3 B.7].
       - So the warm-up output is a ranking input. It needs an online intercept correction from the chart's own resolved candidates before any value is shown as a level, and it is never labelled a probability (R8 gate).
  6. **Reach classes** (available travel distance): CORE if d ≤ r50, EXTENDED if ≤ r80, STRETCH beyond. r_q = the empirical q-quantile of the H-bar excursion on side s (v2 `f_reachD` [v2:L1325-1338]).
  - **Confirmation:** computed at each confirmed close. The live value is anchored to the bar-close value. Live PoT moves a median 10.9 pp inside one 1H bar [study:x1_behavioral §0.5].
- **Required data:** OHLC history (at least max(150, 20·H) windows), bar times, `tz`.
- **Pine v6 availability:** `var array<int>` survival counts (v2), `time(…, bars_back = −j)`, `math.*`. O(NB) per lookup. Feasible.
- **Proxy limitations:** It is a random-level frequency. It knows nothing about who is positioned where. Holidays are unknown to the future-bar calendar.
- **Useful when:** always. It is the backbone of the Draw Score and of any PoT label.
- **Fails when:**
  - history is short (use the prior);
  - after regime breaks;
  - the clock fails on some charts (GC 1H −9.8% Brier with the robust clock [study:quant_pot §0.6]). The clock must therefore pass a per-chart scorecard to become the displayed PoT (R8);
  - (R10) the base rate drifts between eras: E3's BASE under-predicted every OOS decile on 1H by 1-6 pp (OOS base rate 57.8% vs 53.9% IS; ECE 0.035) [E3 B.6];
  - (R10) the analytic prior assumes √H scaling, which E6 rejects at short horizons (β 0.55-0.6): at H = 3 it puts d50 about 25% too far (0.78 vs 0.60-0.64 ATR) [E6-prelim]. Prefer the empirical surface wherever it is warm.
- **Validation experiment:** LIQ-E15 + R8's calibration gate.
  - (a) Transfer: the universal curve on held-out instruments and timeframes (15m, 4H) vs each instrument's own surface. Pass: Brier difference CI includes 0 or favours the prior; calibration-in-the-large within ±0.03.
  - (b) Per chart: prequential Brier skill of the displayed PoT vs S(d) > 0, slope in [0.8, 1.2], n ≥ 200 probes before a probability label is shown.
- **Existing evidence:**
  - E3 H6 BASE (spline log d + lvr + side + dataset): +17.3% Brier skill vs climatology; +2.86% vs distance-only on 1H (OOS n 119,317); +14.5% / +1.46% on 5m (n 64,590) [E3-prelim]. *R10:* the gain over distance-only is the lvr term. Within data groups it is significant OOS on NQL 5m, CME 5m and BTC 1H, but not on CME 1H (+16.3e-4 [−33.9, +57.2]); treat the CME 1H lvr weight as provisional [E3-R10].
  - Time of day adds +2.62% Brier skill on 5m (CI excludes 0) and +0.05% on 1H [E3-prelim].
  - Volatility-state split +1.79% LL (all 6 symbols) [study:quant_pot §0.5].
  - Blended unit with time-of-day rows: best of 13 surface designs (Brier −3.04% on 5m and −5.82% on 15m; lower is better) [study:quant_regime §0].
- **APEX recommendation:** **INCLUDE-CORE**. Redundancy: the single home for distance, volatility, clock, burst and horizon (§4). No other module adds them again.
- **Sources:** study quant_pot.final §0-1.17; quant_regime.final REG-1; skeptic.final §0.2; ict_time.final TIME-2/3; x1_behavioral.md §0.5; [docs] reference/time.md; E3-prelim `models_log_*.txt`, `transfer_results.txt`; v2:L408-482, 1265-1338.

### F22 · Draw Score, best buy-side and sell-side targets, and side selection (DOL.RANK)
- **Classification:** A for the backbone and the race; D for the ranking preference; evidence grade strong for geometry, moderate for expected reach.
- **Definition:** The Buy-Side Draw Score and Sell-Side Draw Score (spec §13 C/D) rank eligible destinations on each side. The engine outputs the best target per side and a primary side, or "two-sided" when there is none.
- **Market mechanism:**
  - Which pool is touched next is the nearest-above vs nearest-below race (path continuity) [study:bias_dol §1.1].
  - A destination is useful when it is both likely and far enough to matter. Expected reach d·PoT(d) is maximised at z = d/(σ√H) ≈ 0.75, where PoT ≈ 45% [study:quant_pot §1.17].
- **Mathematical implementation:**
  1. Candidates are clusters and zones in S3/S4 with d > 0.
  2. **Modifier logit:** `β_i = Σ_b w_b·x_{ib}`, with feature bits x (§4 table). Every w_b = 0 until the ledger gate passes: |z_b| ≥ 2, n_b ≥ 100, shrinkage n/(n + 60) [study:ict_liq ICT-1].
     - Exception: OPP (F23) with prior w = −0.10 per untouched opposing FVG, at most 2, **only on crypto charts of 1H and above** (R10; elsewhere w = 0 until the gate passes, and OPP×n is shown as a separate path-resistance readout).
     - Bound |β_i| ≤ 0.30.
     - *R10 multiple-testing note:* with 16 bits each gated at |z| ≥ 2 (two-sided α ≈ 0.046), a chart with **no** real effects shows at least one "earned" bit with probability 1 − 0.954^16 ≈ 0.52 at a single fixed look (0.73 false bits expected), and more under continuous monitoring (skeptic: v2's verdict printed a false "✓ EDGE" on 13.5% of real null paths because of peeking [study:skeptic, gap table]). The bound limits the damage but not the label. Use an anytime-valid or Holm/BH-adjusted gate across bits (SKEP-2), and show "earned" only for bits that pass it.
     - `p̃_i = σ(logit p0_i + β_i)`.
  3. **Expected reach objective:** `ER_i = d_i^γ · p̃_i`. γ is an input "Target preference":
     - Likely, γ = 0: favours near targets;
     - **Balanced, γ = 1 (default):** expected reach;
     - Far objective, γ = 2: favours outer pools (ICT's "objective").
  4. **Normalisation:** `ER*_s = max_{d ∈ grid} d^γ·S_{s,b}(d; H)`, the best a random level on that side could do now. **Draw Score** `DS_i = 100·min(1, ER_i/ER*_s)`.
     - *R10 worked example (recomputed):* H = 60, γ = 1, analytic S with κ = 1.5. ER* = 1.755 ATR at d* = 3.9 ATR (z = dκ/√H = 0.752, S = 0.452). A target 2 ATR away with p̃ = 0.660 (the E3 1H compact curve at lvr = 0) has ER = 1.320 and DS = 75.2.
     - *R10 honesty note:* with γ = 0, ER*_s is S at the smallest grid distance (≈ 1), so DS ≈ 100·p̃ and reads like a percentage. It must still be labelled "Draw Score" (never "%") until the R8 gate passes. ER_i uses p̃ (blended model) while ER*_s uses the empirical S, so DS can saturate at 100 when the model runs above the surface; log how often the `min(1, ·)` binds.
     - *R10 edge cases:* if ER*_s is 0 or `na` (surface empty or not warm), DS = `na` and that side shows "no target". If S has no window yet at a cell, use the pooled row, then the analytic prior.
     - For **new** picks only, DS_i ← DS_i·min(1, d_i/0.5): proximity taper; "a zone price is sitting on is being delivered". It is applied to new picks only, so an incumbent is not swapped just before the hit.
  5. **Best per side:** argmax DS on each side.
     - A challenger must exceed the incumbent by h = 4 points on 2 consecutive confirmed bars (v2 P21).
     - No swap while the incumbent is APPROACHING.
     - DS < DS_min (35, v2 `minScore`; to be set by E2/LIQ-E13) → "no target" on that side.
  6. **Primary side:** the zero-drift, horizon-conditioned race between the two finalists:

     π_up = pW/(pW + pL), with pW = f_raceH(a = dist_up, b = dist_dn, σ_eff, 0, H) and pL with a and b swapped [v2:L466-482]; σ_eff = √(V_H/H)

     - Primary = up if π_up ≥ 0.55, down if ≤ 0.45, else **TWO-SIDED** (neutral), with ±0.02 hysteresis.
     - A gated side model (Bias module, BIAS-1) may move π only after prequential skill on the chart.
  7. **NEXT readout:** the same race on the nearest pool above vs the nearest below, internal pools included (F09).
  8. **Per-target outputs** (spec §4.7): price (near edge), direction (±1), distance in ticks (n_i), distance in ATR (d_i), Draw Score (DS_i), reason codes, lifecycle state. When the R8 gate passes, also "PoT H-bar: x%" with H, n and Brier skill in the tooltip. Until then it reads "Draw Score".
  9. **Reason codes:**
     - source tags (PDH, PWH−2, ASIA H, SWING-HTF, EQ×3, RH, WICK, FVG, ORH, 52WH);
     - reach class (CORE/EXTENDED/STRETCH);
     - OPP×n;
     - STALE;
     - T×k (informational);
     - BEHIND×nIn;
     - learned bits with their measured multiplier ("EQ ×1.06, n 412").
     - Codes with zero weight are marked "info".
  - **Confirmation:** at each confirmed close. Ranking never reads unconfirmed pivots or HTF bars.
- **Factor-by-factor disposition of spec §4.7:**

  | Spec factor | Measurable definition | Evidence | Role in APEX | Default |
  |---|---|---|---|---|
  | Distance to target | d in U/ATR, ticks | strong (backbone) | backbone (F21) | — |
  | Target hierarchy | source tier | null (E3 kind −0.04%; calib_ml external −0.27 logit, n.s.) | reason code, tie-break, γ = 2 option | weight 0 |
  | Pool quality | EQ, prominence, constituents | null or conflicting | ledger bits | 0 |
  | Cluster strength | constituent count | none | ledger bit | 0 |
  | Freshness | age, staleness | moderate (staleness) vs E3 null | STALE bit; expiry | 0 (learned) |
  | Prior interaction | tests, priorSweeps | null | ledger bits | 0 |
  | HTF relevance | HTF source; aligned side | null (E3 H3) | reason code; ledger bit | 0 |
  | Session relevance | clock (variance left) vs affinity | clock strong; affinity null | clock in the backbone; affinity excluded | clock on |
  | Confluence | anchors within 0.35 ATR | never positive | excluded (D3) | — |
  | Opposing structural barriers | untouched opposing OB/supply in the path | untested | ledger bit | 0 |
  | FVGs in the path | untouched opposing FVGs | weak-moderate, conflicting (ict_liq −2 to −3 pp; E3: BTC 1H only) | separate path-resistance readout and reason code; modifier on crypto ≥ 1H (F23) | −0.10 logit each on crypto ≥ 1H; 0 elsewhere (R10) |
  | Volatility conditions | U, lvr, vol state, burst | strong | backbone | on |
  | Momentum | 12-bar return toward the target (ATR) | null (E3 mom 0.00%) | ledger bit | 0 |
  | Approach behaviour | tests, approach speed | null | ledger bit | 0 |
  | Available travel distance | r50/r80 excursion quantiles | geometry | reach class; inside ER | — |
  | Selected prediction horizon | H by mode | strong (horizon matters as much as distance) | drives S, V_H, the race, d_max | Scalping 30, Day 60, Swing 60 bars (input) |

- **Required data:** F21 outputs, the pool list, the ledger.
- **Pine v6 availability:** O(n) scoring with n ≤ 60. The race costs ≤ 400 series terms twice per bar (v2 `f_raceH`). Feasible per bar: any single loop is limited to 500 ms per bar [docs writing_scripts/limitations.md]. *R10:* the total execution time over all bars depends on the user's plan (same page), so the summed per-bar cost of this module, F14, F21 (H future-time calls), F23 (pools × zones) and F28 must be measured with the Pine Profiler on 20,000 or more bars before "feasible" is final.
  - *R10 maths check of the race:* a Python port of v2 `f_raceH` gives, for a = 1, b = 2 ATR, σ = A/1.5, H = 20, zero drift: P(up first within H) = 0.6625, P(down first) = 0.3291, π_up = 0.668. A 20,000-path Monte Carlo with 50 sub-steps per bar gives 0.652 / 0.336 / 0.660, the small gap being the known discrete-monitoring bias. For zero drift the race with σ_eff = √(V_H/H) over H bars is exact under any deterministic variance path (a time change), so σ_eff loses nothing.
- **Proxy limitations:** DS is a ranking score, **not a probability**. The PoT label requires the gate.
- **Useful when:** choosing one destination per side and saying when there is none.
- **Fails when:** H is mis-set for the trader's horizon, or the surface is not warm.
- **Validation experiment:** LIQ-E13 (league table, SKEP-5), plus LIQ-E14 for the side race.
  - LIQ-E13 selectors on the same bars: DS (γ = 0/1/2), NEAREST, GEO (race-only side + nearest), MAX-ER, v2's hand score and RUNNER-UP.
  - Metrics: hit within H, edge vs S(d), ATR delivered = mean(y·d), Brier of PoT.
  - Pass for the default γ = 1: ATR delivered ≥ v2's score with CI excluding 0, and EDGE not worse than NEAREST by more than 1 pp, on at least 4 of 6 datasets per TF.
  - LIQ-E14: calibration of π_up. Pass: slope in [0.9, 1.1], Brier ≤ b/(a+b) on at least 5 of 7 datasets.
- **Existing evidence:**
  - A max-d·PoT picker delivered 1.10-1.43 ATR per target vs 0.86-1.09 for the engine-like hand score (13 datasets) [study:calib_ml §0.8, via quant_pot §1.17].
  - Geometry picks the first side right 67-75% of the time and is calibrated within a few points [study:bias_dol §0.1].
  - The legacy D costs 3.8-8.3 pp, every 95% CI excluding 0 [study:bias_dol §2.7].
  - f_raceH with σ_eff has calibration slope 1.00; with v2's drift, 0.69 [study:quant_pot §0.3].
  - Caveat: choosing the side by geometry raises raw hit % but cannot raise the distance-matched EDGE [study:bias_dol §0.6].
- **APEX recommendation:** **INCLUDE-CORE**. Redundancy: it consumes F21 once. Bias evidence enters only through the gated side model. REACT outputs never enter DS (D6).
- **Sources:** spec §4.7, §13; study quant_pot.final §1.3, §1.17; bias_dol.final §0-2.8, BIAS-1/2/8; calib_ml.final §0.8; skeptic.final SKEP-5, SKEP-8; ict_liq.final ICT-1, ICT-10; WORKSPACE_INSPECTION R02, R03, C2; v2:L660-696, 1964-2035.

### F23 · Opposing untouched imbalances in the path (ICT's "high-resistance run")
- **Classification:** A (small); evidence grade weak-moderate, **conflicting**. *R10: was "moderate (supports)". The exploratory ict_liq test supports it in 11 of 12 datasets. The pre-registered E3 finds it only on BTC 1H: CME-only 1H +0.053 (p 0.36), and its CI [−0.06, +0.16] excludes −0.10; 5m −0.028 (p 0.32); no OOS Brier skill on either TF [E3-R10].*
- **Definition:** nOpp_i = the number of untouched opposing FVGs whose near edge lies strictly between price and target i: bearish FVGs above price for a buy-side target, bullish FVGs below price for a sell-side target. Size ≥ 0.15 ATR; removed once touched.
- **Market mechanism:** In ICT terms, unrebalanced opposing arrays "resist" delivery. The neutral reading is that resting opposing interest or responsive activity near recent imbalances slows travel. The effect is small.
- **Mathematical implementation:**
  - β_OPP = −0.10·min(nOpp, 2) on the logit. This matches E3's 1H IS coefficient −0.1045 (se 0.0327). At p ≈ 0.45 it is about −2.5 pp per zone (R10 recomputed: −2.46 pp at p 0.45, −2.28 at p 0.66), matching ict_liq's −2 to −3 pp.
  - **R10 default:** the prior applies only on crypto charts of 1H and above, where ict_liq (BTC −2.9 pp) and E3 (BTC 1H IS −0.179, OOS refit −0.094) agree. This is the E3 R10 recommendation. Everywhere else the default is w = 0.
  - nOpp is always shown as a **separate path-resistance readout** (reason code OPP×n), not hidden inside the Draw Score. APEX ∞ §7.6 requires path resistance to be calculated separately from target attractiveness, and §7.7's example ("leading destination, but confidence is reduced because the route contains significant opposing structure") is exactly this readout.
  - The OPP bit goes in the ledger. The per-chart lift replaces the prior (or the zero default) after the gate.
  - Strict inequality excludes the target's own edge.
  - **Confirmation:** FVGs are known at the close of their third candle. A "touched" flag is set on the first touch.
- **Required data:** The FVG list (R3), including zones below the target-quality gate. ict_liq counted all FVGs ≥ 0.15 ATR, not only quality-gated ones.
- **Pine v6 availability:** Collect near edges once per bar, then O(pool × zones) ≤ 60 × 30. Feasible.
- **Proxy limitations:**
  - FVGs are price gaps, not observed orders.
  - Farther targets have more FVGs in the path, so the effect must be measured conditional on distance (it was).
- **Useful when:** for trend-agnostic path friction. The effect holds within trend strata: −2.4 vs −3.2 pp with and against the 100-bar trend.
- **Fails when:** OBs or supply zones are counted without evidence; when the counts are not scale-matched (classic_levels' weekly-scale artefact).
- **Validation experiment:** LIQ-E12.
  - H: nOpp lowers reach beyond distance.
  - Controls: (i) touched-FVG count (already in E3 H4b); (ii) **scale-matched phantom FVGs**: the same size distribution placed at random path positions; (iii) 12-bar momentum.
  - Data: E3 datasets plus BTC/EURUSD/GC (clean), 1H and 5m, H = 30 and 60.
  - Pass: the coefficient < 0 with p < 0.05 IS **and** OOS on both TFs, the phantom coefficient ≈ 0, and OOS ΔBrier ≥ 0. Otherwise the prior goes to 0 and per-chart learning applies.
- **Existing evidence:**
  - 1H −2.8 ± 0.8 pp (n 4,757); 5m −2.1 ± 1.0 (n 3,387); ≥ 2 FVGs −2.6 / −1.7; negative in 11 of 12 datasets [study:ict_liq §1.7].
  - E3 H4b: 1H IS −0.1045 (p 0.0014), with touched control −0.0991 (p 0.0027), OOS refit −0.0902 (p 0.022). OOS ΔBrier +0.58e-4 [−3.42, +4.51] (n.s.). 5m IS −0.0281 (p 0.32) [E3-prelim].
  - **R10:** the pooled 1H rows are 78% BTC, and the coefficient comes from BTC alone. BTC-only: IS −0.179 (p 4e-6), OOS refit −0.094 (week-clustered p 0.088). CME-only 1H: IS +0.053 (p 0.36), OOS refit −0.077 (p 0.37); each CME dataset alone is −0.02 to +0.07. With week clusters the pooled p is 0.010, and under the coarser BH correction it is q 0.111 [E3-R10, `out/r10/r10_coefs.txt`, opened by R10].
  - H6 alone: −0.02% (1H) and +0.02% (5m) Brier skill, both n.s.
  - The two designs differ (ict_liq: pools 1-4 ATR, no same-side intermediate pool, 30 bars, in-sample; E3: 0.25-6 ATR, BASE + momentum + stack, 60 bars, pre-registered with an OOS split). LIQ-E12 must reconcile them.
- **APEX recommendation:** **INCLUDE-CORE** as a separate path-resistance readout and ledger bit; the small −0.10 prior applies by default only on crypto ≥ 1H (R10 change; it was a universal prior). Supply/demand and OB barriers are **RESEARCH-ONLY** ledger bits (untested). Redundancy: partly correlated with counter-trend paths. The effect survives trend stratification, so no momentum term is added.
- **Sources:** study ict_liq.final §1.7, ICT-5; classic_levels.final §1.11; E3-prelim `models_log_1h.txt`, `models_log_5m.txt`; `E3_dol_hypotheses.md` B.4, D.2, R10.2 item 1; APEX ∞ spec §7.6-7.7.

### F24 · Target hierarchy and higher-timeframe relevance
- **Classification:** C; evidence grade moderate (null).
- **Definition:** The source tier (chart < STF < HTF < session < PD < PW) and the alignment of the target side with confirmed HTF bias.
- **Market mechanism:** In theory, more participants watch higher-order levels. HTF order flow "delivers" to them (ICT top-down).
- **Mathematical implementation:**
  - Tier is an ordinal importance used for the label and tie-breaks only.
  - HTF alignment = side × confirmed HTF bias (R7, `[1]` + `lookahead_on`).
  - Ledger bits KEY, SESSION, MTF and HTF-ALIGNED.
  - **Confirmation:** the HTF bias as of the last completed HTF bar.
- **Required data:** R7 HTF structure.
- **Pine v6 availability:** Feasible.
- **Proxy limitations:** HTF bias from structure has about coin-flip skill [study:bias_dol §2.7].
- **Useful when:** as reason codes and for the γ = 2 objective preference.
- **Fails when:** weighted. v2's draw pillar (30) with ×0.5 counter-draw cost first-touch accuracy.
- **Validation experiment:** E3 H3 (pre-registered).
  - H: target proximity × HTF alignment improves reach skill over BASE.
  - Pass: OOS ΔBrier > 0 with CI excluding 0 on both TFs **and** an aligned coefficient > 0 IS with Holm p < 0.05.
- **Existing evidence:**
  - E3 H3 hit60: 1H ΔBrier +0.26e-4 [−0.79, +1.31] (n 99,798); 5m −1.87e-4 [−4.26, +0.45] (n 45,128). **Fails.**
  - The EMA-trend variant: +4.65e-4 [−0.04, +9.22] (1H, p 0.05; n.s.) [E3-prelim].
  - H6 kind: −0.04% (1H) and +0.05% (5m, n.s.).
  - Draw alignment −0.107 logit (1H, Holm p 0.23) [study:calib_ml §B(b)].
- **APEX recommendation:** **RESEARCH-ONLY** (ledger bits; reason codes; no weight).
- **Sources:** study bias_dol.final §2.7; calib_ml.final §B(b); session_stats.final SESS-3; E3-prelim `models_log_*.txt`; v2:L506-516, 1891-1898.

### F25 · Confluence with reference levels and session-specific affinity
- **Classification:** C; evidence grade moderate (never positive; null).
- **Definition:**
  - Confluence: reference anchors (period opens, pivots, midpoints, VWAP) within 0.35 ATR of a pool.
  - Affinity: fixed session multipliers ("London raids Asia ×1.20") [v2:L597-602].
- **Market mechanism:** Practitioner theory that coincident references attract more orders.
- **Mathematical implementation:** None in the score. Anchors are recorded as tags. Self-confluence (a PDH pool counting its own PDH anchor) is removed.
- **Required data:** n/a.
- **Pine v6 availability:** n/a.
- **Proxy limitations:** n/a.
- **Useful when:** never as a weight. As a display tag at most.
- **Fails when:**
  - a weekly or monthly open within 0.35 ATR of a pool lowers it: CME −6.25 pp (z −3.2) and −4.22 (z −4.6); BTC −3.39 (z −2.8) [study:classic_levels §0.4]. *R10:* the two numbers per market are horizons H = 24 and H = 8 on 1h bars only. Weekly-scale placebos placed at the pool are also negative (CME −1.7 to −2.9 pp), so part of the deficit is generic, and the study itself treats unreplicated |z| < 3 results as exploratory [study:classic_levels B6];
  - every PD/PW pool gets about +5 score points of self-confluence in v2.
- **Validation experiment:** CL-3 bits with a phantom-level control, in the ledger.
  - H: an anchor within 0.35 ATR changes reach vs a phantom anchor.
  - Pass: as LIQ-E1. Not expected to pass.
- **Existing evidence:**
  - Above.
  - Confluence pillar −0.249 logit (5m, Holm p 0.11) [study:calib_ml §B(b)].
  - Macro and killzone windows +0.6 ± 0.5 pp [study:ict_time].
  - "London/NY makes the high or low" is the clock plus the arcsine law (±2.5 pp on 6 datasets) [study:session_stats §2.2].
- **APEX recommendation:** **EXCLUDE** (as weights). The time-of-day effect that is real lives in the clock (F21).
- **Sources:** study classic_levels.final §0.4, CL-2, CL-3; calib_ml.final §B(b); session_stats.final §2.2, SESS-3; ict_time.final; v2:L597-602, 676-680, 1941.

### F26 · Momentum toward the target and approach behaviour
- **Classification:** C; evidence grade moderate (null).
- **Definition:**
  - Momentum: the 12-bar return toward the target in ATR.
  - Approach behaviour: tests (F15), approach speed (d change per bar), and the leg direction.
- **Market mechanism:** The trend-following claim is that price travelling toward a level arrives more often.
- **Mathematical implementation:** Ledger bits MOM+ (mom ≥ 1 ATR toward the target) and FASTAPP (d fell ≥ 1 ATR in 3 bars). Weight 0.
- **Required data:** OHLC.
- **Pine v6 availability:** Feasible.
- **Proxy limitations:** Overlaps R6's momentum module.
- **Useful when:** as a diagnostic.
- **Fails when:**
  - weighted;
  - chasing at a fresh leg extreme: the leg-side pool is taken first −2.8 ± 0.9 pp less than geometry on 1H [study:price_action §0.8].
- **Validation experiment:** Inside LIQ-E13. A momentum bit lift with Holm correction.
- **Existing evidence:**
  - E3 H6 mom: −0.01% (1H) and −0.01% (5m). E3 H4b mom12 coefficient −0.0066 (1H, p 0.62) [E3-prelim].
  - The leg direction does not say which pool goes first [study:price_action §0.8].
- **APEX recommendation:** **RESEARCH-ONLY**.
- **Sources:** study price_action.final §0.8; E3-prelim `models_log_*.txt`.

### F27 · Crypto-perp funding crowding (optional, crypto perpetuals only)
- **Classification:** A; evidence grade weak-moderate (one market, real funding data).
- **Definition:** The funding-rate rank (percentile over 90 days) of the perpetual. Negative funding means shorts are crowded.
- **Market mechanism:** Crowded shorts' stops and liquidations sit above. When crowded longs' stops are hit, liquidations cascade.
- **Mathematical implementation:**
  - fr = the premium index or funding proxy from `request.security("<EXCHANGE>:<SYMBOL>_PREMIUM", "60", close[1], lookahead_on)`, rank over 2,160 hourly bars.
  - Ledger bit FUND-LO (rank ≤ 30%) on buy-side targets and FUND-HI (≥ 70%) for the REACT cell "SSL sweep with crowded longs".
  - **R10: the tested definition differs from this one.** The x1_positioning test used Binance's settled 8-hour funding: its **sign** (funding < 0) for the buy-side tilt, and a **trailing 180-day rank** (≥ 70% / < 30%) for the SSL-sweep cells [study:x1_positioning T3, X1P-3]. An hourly `close[1]` of the premium index is not the funding rate. X1P-3 estimates funding as the 8-hour mean premium plus the clamp(0.01% − P̄, ±0.05%) interest term, and the units of `_PREMIUM` are verified only from community scripts (unverified).
  - To grade what was tested, use FUND-NEG = estimated 8-hour funding < 0 for the buy-side bit, and a 180-day rank for FUND-HI. A 90-day rank and a rank-≤ 30% buy-side bit are untested variants and must be counted as such.
  - Weight 0 until the gate.
  - **Confirmation:** the last completed hour.
- **Required data:** A premium or funding symbol (exchange-specific; must exist on TradingView). `ignore_invalid_symbol = true`.
- **Pine v6 availability:** 1 `request.security`. Feasible where the symbol exists. Otherwise the module reports "no data" and contributes nothing (spec §13.2).
- **Proxy limitations:** The premium index approximates funding. The data come from one venue, while global positioning is spread across venues.
- **Useful when:** on BTC/ETH perps.
- **Fails when:** on spot-only or other assets; when funding is flat.
- **Validation experiment:** LIQ-E17.
  - H: with estimated funding < 0 (the tested condition; R10), buy-side is first more than calibrated geometry.
  - OOS on 2025-26 BTC/ETH perps (not in the original sample).
  - Pass: excess ≥ 3 pp with CI excluding 0 on both assets.
- **Existing evidence:**
  - Negative funding: BSL first +5.2 ± 2.1 pp above calibrated geometry (BTC 1H 2019-09 to 2025-01, 7,444 decided races; the sign holds in both halves).
  - After an SSL sweep with crowded longs (180-day funding rank ≥ 70%), continuation +6.1 ± 2.5 pp; with rank < 30% it reverses more often (−5.2 ± 2.5); signs hold in both halves. These are several cells on one asset and one venue; the study grades the whole "moderate-weak".
  - COT is null [study:x1_positioning §0.5].
  - OI flush does not mark a pool as spent [study:x1_positioning §0.6].
- **APEX recommendation:** **INCLUDE-OPTIONAL** (off by default; crypto perps only; gated).
- **Sources:** study x1_positioning.md §0.5-0.7, X1P-3.

### F28 · Destination vs reversal: the post-target reaction process (DOL.REACT)
- **Classification:** E (logic) and A (evidence); evidence grade strong (no average reversal edge after a sweep; market-specific signs).
- **Definition:** Two separate statistical processes (spec §4.8):
  - **Process A, destination (DOL.RANK):** Y_A = 1{target i traded through within H}. It is modelled by F21-F23 and graded per probe on the candidate ledger against S(d).
  - **Process B, reaction (DOL.REACT):** conditional on a sweep event e (class c, side s, classification bar t_c), Y_B ∈ {CONT, REV, NONE} = which barrier is traded through first within H_r.
    - U = X_e + s·x·A\* (continuation; x = 1.0; 0.5 and 2.0 secondary);
    - O = the near edge of the nearest live opposite-side pool at least 0.25·A\* beyond C_{t_c} and within 6·A\*, else P − s·3·A\* (reversal);
    - same-bar ties use the bar-path rule (bull bar O-L-H-C, bear bar O-H-L-C [v2:L1441]) or are excluded and counted.
- **Market mechanism:**
  - Reaching liquidity fills stops. The fills can fuel continuation (cascade) or exhaust it (responsive absorption).
  - Which one happens is not visible in bars. The data show the two roughly balance, with market-specific leans.
  - The four §4.8 scenarios map as follows:
    1. "Moving up toward BSL and still bullish": Process A has an open BSL probe; Process B has no record.
    2. "Sweeps BSL and continues": B = CONT.
    3. "Sweeps BSL and reverses": B = REV.
    4. "Moves toward SSL then reverses up": A's SSL probe resolves as a miss, or as a hit followed by B = REV.
- **Mathematical implementation:**
  - **Baseline:** driftless geometry `g = s·(C_{t_c} − O)/(s·(U − O))`, clipped to [0, 1] = P(CONT first | decided). Or the empirical RaceSurface where warm.
  - **Cells:** class (WP, SR0, SR_k, BA, FB, AH) × HTF alignment (with / against / none) × optional session block. Controls: a record every 10 bars with U/O at ±x·A.
  - **Learned lift:** `λ_c = logit((K_c + 40·ḡ_c)/(n_c + 40)) − logit(ḡ_c)`. Applied only if |z_c| ≥ 2 and n_c ≥ 60.
  - **Output:** P(CONT | decided) = σ(logit g + λ_c). It is labelled "this chart, n = …" and otherwise shows "geometry g".
  - **Static prior: zero for every class.** Optional ICT-9 prior: HOLD/BA against the HTF trend → λ = −0.10 (about a −2.5 pp continuation lean). Off by default.
  - **Consumers:**
    - (i) alerts: "Target reached · SR0 · on this chart continuation 51% (n 88) vs geometry 50%";
    - (ii) Setup Quality (§13 E) as context;
    - (iii) the Directional Bias Score (§13 B) as a gated feature;
    - **never** the Draw Score (D6).
  - Process A then re-ranks the remaining pools. After a buy-side sweep, the next destination is chosen by the same backbone, so a continuation or reversal target appears without any reversal assumption.
  - **Confirmation:** events at the classification bar; outcomes at their resolution bar. Prequential: frozen at issue, scored at resolution.
- **Required data:** Sweep events (F19), the pool list, the HTF bias (R7).
- **Pine v6 availability:** UDT `RaidRec`, capped at 96 open records, 11 cells × 3 accumulators (ICT-2 design). O(records) per bar. Feasible. *R10 consistency fix:* the cell definition above is 6 classes × 3 HTF states = **18 cells** (144 with the 8-block session split), not ICT-2's 11. With the n_c ≥ 60 gate that needs at least 1,080 resolved events before every cell can earn a lift. Most cells will show "geometry g" for a long time on 1H charts, which is the honest default.
- **Proxy limitations:** Continuation and reversal are price outcomes. They say nothing about intent.
- **Useful when:** for the honest answer to "what usually happens after a raid on this chart", and for alerts with measured odds.
- **Fails when:** a static reversal sign is hard-coded. v2's REJECT → −1 mapping is wrong-signed and costs D its accuracy [study:ict_liq §0.2, ICT-9].
- **Validation experiment:** LIQ-E16.
  - H: per-chart learned lifts improve the log-loss of P(CONT | decided) over geometry.
  - Prequential on 8 datasets, 1H and 5m.
  - Pass: ΔLL ≥ 0 on at least 6 of 8 with no dataset worse by > 0.5% (the gate protects), and a positive ΔLL CI on at least one dataset. Otherwise REACT shows geometry only.
  - LIQ-E10 (E3 H2) provides the pooled test of the static claim.
- **Existing evidence:**
  - Post-sweep ±1 ATR race vs the chart's unconditional odds: 1H all sweeps +1.1 ± 0.5 pp continuation (n 12,550); 5m −0.2 ± 0.7 (n 7,705).
  - REJECT excess by market (1H): NQ +4.9, GC +6.1, ES −4.6, EURUSD −0.8 pp [study:ict_liq §0.2].
  - skeptic: race 0.497-0.510 after holds and rejects (5m/15m/1h).
  - Turtle Soup never reliably above geometry (−0.129 to +0.082 on 9 datasets) [study:bias_dol §2.3].
  - E3 H2 above (fails).
  - E6 (pre-registered, placebo-matched): 0 of 42 subtype × TF × split tests show directional information; every subtype's continuation rate equals its race geometry [E6-prelim]. This is a third independent design supporting the zero static prior.
  - Osler 2005: cascade continuation for 15 min-2 h after round-number crossings, gone or reversed at 1-2 days [study:academic_sr §0.6].
- **APEX recommendation:** **INCLUDE-CORE** as a separate process, with a zero static prior, learned and gated lifts, and outputs that never enter the Draw Score.
- **Sources:** spec §4.8, §25; study ict_liq.final §0.2, §1.8, ICT-2, ICT-9; bias_dol.final §2.3; skeptic.final §0; academic_sr.final §0.6; x1_positioning.md §0.5; E3-prelim `h2_results.txt`; v2:L1441, 1535, 1580-1582, 1891-1898.

---

## 4. Interactions and redundancy

**Principle.** One evidence family gives one term. Every candidate feature is evaluated **conditional on the backbone** (distance in the volatility unit, horizon, clock). Correlated features are learned as one family vector with shrinkage. Nothing is added to the Draw Score twice.

| Family | Members that correlate | Why they correlate | Consolidation |
|---|---|---|---|
| **Geometry / variance** | distance, ATR, blended unit, lvr, vol state, time of day, post-sweep burst, gamma regime (R4/R6), horizon | All describe the variance between now and the horizon | One forward-variance model V_H feeds S, the analytic prior, the race and d_max (F20, F21). No separate "volatility conditions" weight |
| **Pool size / obviousness** | EQ, constituent count, tests, prominence, round proximity, "obvious" level, cost-basis proxies | All proxy for "more resting orders" | One ledger bit family. Zero default. Only EQ is a leading candidate (F05) |
| **Importance / hierarchy** | source tier, HTF source, key level, 52-week, range edge, session tag | Higher-order levels are also *farther* (distance confound) and older (staleness confound) | Reason codes plus the γ = 2 preference. Bits are measured conditional on distance |
| **Path** | nIn (stack), nOpp FVG, OB/supply barriers, weekly-scale levels in the path | All grow with distance and with the weekly-range unit [study:classic_levels §1.11] | nOpp has a prior only on crypto charts of 1H and above (R10, F23); elsewhere it is a separate path-resistance readout with zero default weight. All others are bits with **scale-matched phantom controls** |
| **Direction / bias** | HTF alignment, structure bias, D, premium/discount, ICT daily bias, momentum, CGO | Mostly trend proxies with about zero side skill beyond geometry | Not in DOL.RANK. They enter side selection only through the gated side model in the Bias module |
| **Post-sweep** | sweep class, depth, close location, displacement, MSS, volume context, funding | Describe one event | One REACT record per side per bar (D2). Never in the Draw Score (D6) |
| **Same price region** | PDH + swing + session high + EQ + FVG edge within tol | Same print or same stops | One cluster (D3). Tags only |
| **Time** | session affinity, killzone, weekday, "Today %" | Clock effects | The clock lives in V_H. Affinities are excluded. "Today %" is a separate horizon readout (SESS-1, owned by R8) |

**Known overlaps with sibling modules**
- R6's momentum composite and F26 measure the same thing. R6 owns momentum. F26 is a ledger bit only.
- The Bias module (§13 B) and F24 overlap. HTF alignment must never be both a Draw Score term and a Bias term.
- R3's FVG quality and F11/F23 overlap. Quality is a clutter gate only. Path counting uses all FVGs ≥ 0.15 ATR, not the quality-gated set.

---

## 5. Data requirements and assumptions

**Data the core needs (all from OHLC):**
- OHLC on the chart TF;
- `syminfo.mintick`;
- bar open and close times;
- the symbol session and an IANA time zone input;
- daily OHLC through one `request.security` call (ADR, 52-week, 20/40/60-day extremes);
- STF/HTF structure through R1/R7's requests (`[1]` + `lookahead_on`, never below the chart TF).

**Optional data:**
- **volume:** relative-volume context at sweeps only; a volume-quality check (zero or constant volume flags LOW DATA, and the term contributes nothing) (LFP P16);
- **a crypto-perp premium or funding symbol** (F27);
- **VIX/VIX3M** for a gamma-regime volatility state (owned by R4/R6).

**Not available, and never fabricated:**
- order-book depth;
- actual stop orders;
- options open interest by strike (GEX walls, max pain);
- true aggressor delta without footprint access;
- the identity or intent of traders.

**Assumptions:**
1. **Bar extremes capture the path maximum.** The touch/finish ratio is 2.00 on bars, so strict trade-through on H/L is a valid touch event [study:quant_pot §0.4].
2. **ATR is the right distance unit across assets.** Penetration medians span ×2.2 in ATR vs ×20 in % [study:orderflow_micro §0.3]. A blended unit corrects the volatility-mean-reversion bias.
3. **Stops cluster beyond salient prices.** Strong for round numbers (Osler 2003), indirect for swings.
4. **The empirical surface is stationary enough** over the loaded history. Partial pooling and a drift monitor (X1B-5) mitigate this.
5. **Confirmed-bar semantics.** Every state change is at a close. Live values are labelled provisional.
6. **Strict trade-through consumes a pool** (ICT and v2's decision history). A poke leaves residual stops, and the successor pool (F13) represents them.

---

## 6. Limitations and failure modes

**By asset class**

| Asset class | Specific issues | Handling |
|---|---|---|
| **Index, energy and metal futures** | Continuous-contract rolls create jumps. A file interleaving two contract months produced false sweeps and a −31.5 pp artefact in one study [study:ict_liq App. A]. The Globex day is 18:00-17:00 ET with a daily halt. Settlement differs from the last trade | T13c segment and roll detection (jump-and-back > 4 ATR). *R10:* E3's R10 found that a > 4 ATR screen misses contract interleaving with a smaller spread (YM/RTY 1h in Jun and Sep 2025; single YM/RTY minutes about 300 / 16 points off in Mar 2026). A finer screen caught them: an open jump > 1.5× median TR on 1h (> 3× on 1-minute), reversed within 3 bars [E3 Part E, R10.2 item 5]. Use that. Optional settlement as close (`ticker.modify(…, settlement_as_close = on)` [study:classic_levels §0.8]). Exchange-day periods |
| **FX** | A decentralised market. The feed is one venue's quotes. Volume is tick volume. Day boundary 17:00 ET. Weekend gaps | Volume terms off by default. Gap guard. Tolerances in ATR, never pips |
| **Equities and ETFs** | RTH vs ETH charts give different PDH. Overnight gaps. Splits and dividends shift history. Halts | Chart-session aware. Gap guard. Adjusted data (TradingView setting). Halts show as segment breaks |
| **Crypto spot** | 24/7. The UTC day is a convention. Venue-specific wicks (a "sweep" on one exchange may not exist on another). Funding-time volatility spikes at 00/08/16 UTC [study:quant_pot §1.8] | No session pools by default. The clock learns the funding spikes. Labels say "on this feed" |
| **Crypto perpetuals** | Liquidations trigger on **mark** price, not last price, so a last-price trade-through may not trigger liquidations. Funding crowding (F27). Liquidation-heatmap levels are not magnets (+0.7 ± 0.8 pp, n 10,792) [study:orderflow_micro §0.10] | Document mark vs last. F27 optional. No heatmap targets |

**Session and DST**
- Session windows are keyed to an IANA time zone (America/New_York by default), so they follow DST. UTC-keyed clocks shift by 1 h across DST (TIME-3 measured NY-keyed +3.9% vs UTC-keyed +3.5% Brier [study:quant_pot §0.1]).
- Bar-open membership (`time()`) is wrong on coarse bars (F02). Use interval overlap.
- On 4H charts no bar opens in 00:00-01:00, so v2's midnight anchor stays `na` forever [study:ict_time G3]. Session pools are disabled above 1H.

**By timeframe**
- On daily charts PD levels must be disabled (chart-TF gating).
- On 1m charts a fixed ATR radius excludes same-day key levels (0.16-0.20 ADR at 10 ATR [study:session_stats §0.4]). The horizon-aware d_max(H) and a separate day-end readout handle this.

**Statistical limits**
- The best-supported liquidity effects are 2-5 pp. A per-chart ledger with 5,000 bars detects at 80% power only 3.9-6.7 pp at a fixed look, and 5.5-9.5 pp anytime-valid [study:skeptic §0.7]. So "no measured edge" usually means "not measurable", not "no edge".
- Multiple testing: 16 or more ledger bits need gates (|z| ≥ 2, n ≥ 100, bounds) and a three-way verdict (SKEP-2). *R10:* |z| ≥ 2 per bit is not enough on its own. Under a global null, about 52% of charts would show at least one passing bit at a single look (F22), so the gate needs a correction across bits or an anytime-valid boundary.
- E3 numbers in this document were preliminary when written. R10 (2026-11-30) checked them against the final, R10-verified E3. All match; the corrections (H4b is BTC-only; lvr is not confirmed on CME 1H; R3M medians) are marked "R10".
- E6 numbers are preliminary (not red-teamed) [E6-prelim].
- Pine resource budget (R10): any single loop is limited to 500 ms per bar, and the total execution time depends on the user's plan [docs writing_scripts/limitations.md]. The per-module "feasible" claims in §3 have not been profiled together.

**Red-team cases to test (spec §21):**
- repeated sweeps of the same price within a few bars (D1 lineage, no double count);
- a wide bar through 3 stacked pools (D2: one event);
- a gap through a pool (GAP class);
- a flat-volume symbol (volume terms off);
- a 1-tick micro-poke (WP + successor);
- an exact touch (test, not sweep);
- a session window wrapping midnight;
- a DST weekend;
- a contract roll;
- a symbol switch mid-session (all state reset);
- low-volatility compression (the tick floor binds the tolerance);
- a news spike (penetration far beyond q90; the burst term);
- thousands of pools over history (capacity eviction and object budget).

---

## 7. Recommendations for APEX

### 7.1 DOL Engine v2: what to preserve, rework and drop (pool model, registry, PoT, ledger)

| v2 component | Lines | Verdict | Reason / change |
|---|---|---|---|
| `Level` UDT, `touched()` strict trade-through for pools, touch for arrays | 317-348, 623-624 | **PRESERVE** (extend) | Matches ICT and the decision history. Add the state field, constituent arrays, lineage, exact-touch = test |
| `f_anchorScan`, `tfOpenBar` + `f_barAtTime` | 1141-1209 | **PRESERVE** | Exact anchoring on the printing candle (the user's reference look) |
| `f_rangeTrack`, `f_sessTrack` | 807-863 | **REWORK** | Partial-period guard; chart-TF gating; interval session membership; NY PM and OR pools |
| `f_mergeAt` / `f_mergeLiq` (EQ merge, same-print rule, tier upgrade) | 1090-1131 | **REWORK** | Keep the same-print rule. Replace with the F14 bounded cluster. Two-sided EQ via F13 lineage. Do not move open probe edges |
| `f_stackSide`, inner ×0.70, `+0.45·stack` | 1230-1251, 684-685 | **REWORK → attribute only** | Heterogeneous evidence (F17) |
| `evaluate` density `0.9·eq + 0.45·stack + 0.35·tests + 0.8·prom + 1.2·tier`; fresh ramp; confluence; draw pillar | 660-696 | **DROP as written** | Replaced by the F22 Draw Score on the F21 backbone with gated bits |
| External registry `Ext`, eviction, re-entry every 5 bars | 365-374, 1211-1223, 1813-1852 | **PRESERVE** (fix) | Re-entry on every confirmed bar, or on a distance change ≥ 0.25 ATR. A raided registry level emits a sweep event (today it is removed silently for up to 4 bars [study:ict_liq §3]). Supersession labels |
| Sweep handling and `liqEvt` (±tier per pool; REJECT = −1) | 1554-1589, 1535 | **DROP** | Wrong sign and over-counting. Replaced by F18/F19 events (D2) and F28 REACT |
| `f_pot`, `f_race`, `f_raceH`, erfc helpers | 408-482 | **PRESERVE** | Correct maths (Monte Carlo verified). Call with zero drift and σ_eff |
| `potMu` drift | 917 | **DROP** | −3.66% LL in PoT, −3.58% in the race |
| Empirical surface `sUp/sDn`, `f_bump`, `f_surv`, `f_empPoT` | 1058-1062, 1265-1300, 1527-1532 | **PRESERVE** (re-key) | Calibrated (ECE 0.004). Re-key side × time of day in the blended unit, with partial pooling. Add an overflow guard |
| `f_potModel` Bayesian blend / `f_potBase` baseline | 1303-1322 | **PRESERVE** (merge) | Same form for the model and the baseline. Remove the cap from the maths |
| `f_reachD` reach bands | 1325-1338 | **PRESERVE** | Reach classes (F21) |
| `f_invalidation`, `f_raceAdj` | 1343-1373 | **REWORK** | Zero drift; σ_eff; stop beyond the learned q80 band and the round (F08, OF-2); gated adjustment |
| Ledger `Trial`, `f_openTrial`, `f_step` (bar-path rule), `f_book` | 375-395, 1426-1499 | **PRESERVE** (extend) | Leak-free; colour rule 88% correct. Add the candidate (shadow) ledger with feature bits (ICT-1/CAL-3), PoT grading, a mirror-controlled verdict and centred, open-keyed blocks (SKEP-2/3) |
| `f_calMult` family multipliers | 1376-1382 | **DROP** | Noise at n = 10 (66% of families off by ≥ 10% under the null [study:calib_ml §0.4]). Replaced by gated per-bit lifts |
| Selection: 2-bar challenger, ×2 flip hysteresis | 2011-2020 | **PRESERVE** | Stability. Drop the off-killzone multiplier. Freeze while APPROACHING |
| Two-stage draw-first selection, `dGate`, ×0.5 counter-draw | 1964-2035, 1891-1898 | **DROP** | Replaced by best-per-side plus the zero-drift race (F22) |
| HTF objective `showObj` | 170-171, 1984-1992 | **DROP** (as a separate object) | Covered by best per side and γ = 2 |
| Live sweep alert against the committed target | 1504-1509 | **PRESERVE** (relabel) | Provisional "SWEEPING" state. Confirmed alerts only at the close |
| Ghost trail | 1253-1263, 1585, 2021-2023 | **REWORK** | Ghost every outcome, including replaced and expired targets, with time to hit (SKEP-10) |

### 7.2 Ranked recommendations

| Rank | Recommendation | Module | Decision |
|---|---|---|---|
| 1 | Reach backbone: per-chart empirical surface (side × time of day, blended unit, partial pooling), driftless analytic prior with forward variance, warm-up universal prior (F21) | DOL.RANK | INCLUDE-CORE |
| 2 | 10-state lifecycle with the exact transition table and double-count rules D1-D8 (F18) | LIQ.LIFE | INCLUDE-CORE |
| 3 | Normalised-tolerance bounded clusters with identifiable constituents and every §4.4 attribute (F14) | LIQ.MAP | INCLUDE-CORE |
| 4 | Best buy-side and sell-side targets with the expected-reach Draw Score (γ input), reason codes, state, ticks, ATR; side by zero-drift race; TWO-SIDED allowed (F22) | DOL.RANK | INCLUDE-CORE |
| 5 | Destination and reaction as separate processes; REACT with a zero static prior and gated per-chart lifts; never in the Draw Score (F28) | DOL.REACT | INCLUDE-CORE |
| 6 | Sweep taxonomy (UNC/GAP/WP/SR/BA/FB/CONT-REV) with learned depth p; labels, alerts and REACT cells only (F19) | LIQ.SWEEP | INCLUDE-CORE |
| 7 | Sources: PD/PW/PM (F01), sessions with interval membership (F02), swings (F04), EQ/RH labels (F05), range tags (F06), historical refs (F07), FVG targets (F11), wick successors (F13), round-number geometry (F08) | LIQ.MAP | INCLUDE-CORE |
| 8 | Candidate (shadow) ledger with feature bits; gates \|z\| ≥ 2, n ≥ 100, bounded lifts, plus a correction across bits (R10); three-way verdict | LEDGER | INCLUDE-CORE |
| 9 | Opposing-FVG path resistance as a separate readout and ledger bit; −0.10 logit per zone (max 2) prior only on crypto ≥ 1H, zero elsewhere (F23; R10 change) | DOL.RANK | INCLUDE-CORE |
| 10 | Post-sweep burst variance term, learned amplitude, applied to model and baseline (F20) | DOL.RANK / LEDGER | INCLUDE-CORE |
| 11 | Age in trading time; expiry rules; STALE bit neutral until LIQ-E6 (F16) | LIQ.LIFE | INCLUDE-CORE |
| 12 | Opening range (F03), internal pivots as targets (F09), OB targets (F12), funding crowding (F27) | LIQ.MAP / DOL.RANK | INCLUDE-OPTIONAL |
| 13 | IRL/ERL (F10), stack (F17), hierarchy/HTF (F24), momentum/approach (F26), OB/supply barriers (F23 note) | LEDGER | RESEARCH-ONLY |
| 14 | Touch-count strength (F15), confluence and session affinity (F25), fixed raid → D mapping, drift, density rewards, `f_calMult` | — | EXCLUDE |

---

## 8. Open questions and Phase 6 experiments

**Open questions**
1. **EQ conflict.** ict_liq finds null reach (+0.3 ± 1.8 pp on 1H). calib_ml finds +0.29 logit (Holm p 0.007) on 1H. Different baselines and samples. LIQ-E3 decides.
2. **Staleness vs E3.** academic_sr finds stale pools reached 8-14 pp less. E3's log-age adds nothing, but its universe capped pool life. LIQ-E6 re-tests without the cap.
3. **Is the reclaim's sign market-specific or noise?** E3 R3 is +1.2 pp on 1H and −1.0 pp on 5m. Per-market REACT learning answers it per chart.
4. **Draw Score γ.** Is expected reach (γ = 1) what traders want as the default? It changes the visible target compared with v2 (the nearer pool often wins). A UX decision for the architect, informed by LIQ-E13.
5. **E3 status.** E3 results here are preliminary and must be re-checked after R10's verification. Part B of `E3_dol_hypotheses.md` is still empty. *R10 (2026-11-30): resolved. Part B is complete and R10-verified; see the [E3-prelim] note at the top. E6 is now reported too (not yet red-teamed); its thresholds are adopted in F18/F19.*
6. **Pivot ties.** TradingView does not document `ta.pivothigh` tie semantics. R1 must implement an explicit tie rule. *R10: smc_impl E12 found from two runtime re-implementations that the newest equal bar wins (moderate evidence). APEX's leftmost-wins rule is a deliberate departure and must be documented as one.*
7. **Mark vs last price** on perps for liquidation-based reasoning. TradingView charts last price by default.
8. **Weekly-scale unit.** Distance in prior-week-range units still predicts lower reach after the ATR match [study:classic_levels §0.2]. Should a weekly term join the unit (CL-7)?
9. **Overhaul remap.** The live `indicators/dol_engine.pine` is being overhauled. All v2 line references here are to the frozen baseline and must be re-mapped.
10. **(R10) OPP generality.** ict_liq supports the opposing-FVG cost on CME, but E3 does not (CME 1H +0.05, CI excludes −0.10). LIQ-E12 must decide whether the prior can extend beyond crypto ≥ 1H.
11. **(R10) Staleness vs clock.** academic_sr's staleness deficits were not matched on hour of day; E6 shows hour-matching removes its only age effect. LIQ-E6 must match on hour of day.

**Phase 6 experiment register** (pre-registration rules: chronological 60/40 split, purge and embargo, day-block bootstrap, Holm within family, BH across families, every variant counted)

| ID | Hypothesis (short) | Outcome · horizon | Baseline | Metric / test | Pass |
|---|---|---|---|---|---|
| LIQ-E1 | PD/PW/PM pools are reached more than random | Trade-through ≤ 60 bars | RaceSurface S(d) | OOS edge pp, block bootstrap | CI excludes 0, same sign IS/OOS, both TFs |
| LIQ-E2 | Interval membership changes session levels; session pools are reached more than random; NY AM afternoon one-sided | Level difference; trade-through ≤ 60; day end | Bar-open version; S(d); day-bootstrap null | Share wrong; edge pp; day-clustered z | (c) z ≥ 2.5 and ≥ 6/8 same sign |
| LIQ-E3 | EQ clusters are reached more than singles | Trade-through ≤ 30/60 | Singles at matched d; S(d) | Edge and offset-logit lift, Holm | Lift > 0, Holm p < 0.05 OOS both TFs, ≥ 5/7 datasets |
| LIQ-E4 | Wick successors are reached more than a burst-matched placebo | Trade-through ≤ 5 / ≤ 30 | Placebo created on sweep bars | Edge pp | 30-bar edge CI > 0 both TFs |
| LIQ-E5 | Touch count changes break odds, per kind | Break ≤ 12 bars after the k-th touch | k = 1 | Logit coefficient, Holm | Significant, same sign IS/OOS both TFs |
| LIQ-E6 | Stale pools are reached less | Trade-through ≤ 30 | S(d) at matched d, trend **and hour of day** (R10) | Reach ratio | < 0.95, CI < 1 IS and OOS on ≥ 2/3 TFs |
| LIQ-E7 | Stack effect is heterogeneous | Trade-through ≤ 30 | S(d); phantom stacks | Random-effects meta, I² | Universal default only if I² < 25% and pooled CI excludes 0 |
| LIQ-E8 | Lifecycle thresholds p, N, K, M, d50 are stable (= E6 §A.4) | As E6 | IS CI | Stability | OOS point inside IS CI. *R10: E6 reported (prelim): N = 3 stable and universal; p per TF (1h OOS just outside the IS CI); K not identified by the pre-registered estimand; M = 11; d50(H) universal* |
| LIQ-E9 | v2's per-pool `liqEvt` over-counts (= E6 §A.5) | Replay | D2 de-duplication | Over-count ratio, flips | Report only. *R10: E6 reported (prelim): 1.15 / 1.10 / 1.10× raw over-count; sign flips on about 25% of raid bars* |
| LIQ-E10 | Confirmed sweep-and-reclaim improves reversal (= E3 H2) | REV vs CONT ≤ 60 | RaceSurface; W class; placebo | Edge pp | E3 pre-registered rule |
| LIQ-E11 | Burst term improves near-term touch probability | Touch ≤ 10 after a sweep | Model without the term | ΔLL, block CI | ≥ 4/6 datasets positive, none worse by > 1% |
| LIQ-E12 | Opposing FVGs lower reach beyond distance (phantom-controlled) | Trade-through ≤ 30/60 | BASE + momentum + stack + touched + phantom | Logit coefficient; ΔBrier | Coefficient < 0 IS and OOS both TFs; phantom ≈ 0. *R10: report CME and crypto separately, with week-clustered SEs* |
| LIQ-E13 | The Draw Score selector beats strong baselines | Hit ≤ H; ATR delivered; edge | NEAREST, GEO, MAX-ER, v2 score, RUNNER-UP | League table, paired bootstrap | ATR delivered > v2 (CI), edge ≥ NEAREST − 1 pp on ≥ 4/6 |
| LIQ-E14 | The zero-drift σ_eff race is calibrated for side selection | Buy-side vs sell-side finalist first ≤ H | b/(a+b); drift race | Brier, slope | Slope in [0.9, 1.1]; Brier ≤ b/(a+b) on ≥ 5/7 |
| LIQ-E15 | The universal reach curve transfers to unseen instruments and TFs | Trade-through ≤ 60 | Instrument's own surface | Brier diff, CITL | Diff CI ∋ 0 or favours the prior; abs(CITL) ≤ 0.03 |
| LIQ-E16 | Per-chart REACT lifts improve continuation odds | CONT vs REV ≤ 60 | Geometry g | Prequential ΔLL | ≥ 6/8 non-negative, none worse by > 0.5% |
| LIQ-E17 | Funding crowding tilts the first side (OOS 2025-26) | Buy-side first, given estimated funding < 0 (R10: the tested condition) | Calibrated geometry | Excess pp | ≥ 3 pp, CI > 0 on BTC and ETH |
| LIQ-E18 | Sweep wicks stop short of rounds; tolerance sensitivity (18b) | Wick crosses R; cluster stats | Shifted-grid placebo; k_A grid | pp; ranking stability | ≤ −2 pp both TFs; reach invariant ±1 pp |
| LIQ-E19 | 52-week breaks raise next-5-day range | Realised range | Matched non-break days | Ratio | ≥ 1.10, CI excludes 1 |

---

## 9. Sources

**Opened in this session (local):**
- Spec: `dev-notes/brief/APEX_ULTIMATE_SPEC.md` (§0-25); `dev-notes/HANDOFF.md`.
- Frozen baseline `scratchpad/brief/baseline_v2.pine` (lines cited above).
- `apex/legacy/liquidity-flow-pro.pine` (`f_addLevel` bounded cluster; sweep/taken/test commit).
- `apex/research/WORKSPACE_INSPECTION.md` §3 (preserve, rework and drop tables).
- Pre-registrations `apex/research/experiments/E3_dol_hypotheses.md` and `E6_sweep_lifecycle.md` (Part A only; no results yet). *R10 (2026-11-30) also opened: E3 Part B-F and its R10 section; `E3_dol_hypotheses/out/models_results_{1h,5m}.txt`, `h1_results.txt`, `h2_results.txt`, `out/r10/r10_coefs.txt`; E6 Summary, B.3, B.5, B.6, Part D-E.*
- E3 output files: `h1_results.txt`, `h2_results.txt`, `models_log_1h.txt`, `models_log_5m.txt`, `transfer_results.txt`, `transfer.py` (preliminary).
- Pine v6 docs mirrors: `jabez4jc_pinescriptv6/concepts/sessions.md` (`time()` returns the bar's opening time, or `na` outside the session); `concepts/time.md` and `reference/time.md` (`bars_back` −1…−500 gives expected future bar times; `time_close`); `reference/ta.md` (`ta.pivothigh`, with no tie rule stated); `reference/session.md` (`session.isfirstbar_regular`); `reference/timeframe.md` (`timeframe.change`).

**Study reports (combined finals, opened in this session).** Each states its own verification of the primary literature:
- ict_liq, bias_dol, quant_pot, session_stats, classic_levels, skeptic (§0)
- orderflow_micro (§0, §1.7-1.9), academic_sr (§0, §2.3)
- ict_pd (§0), price_action (§0), calib_ml (§B(b))
- x1_positioning (§0), x1_behavioral (§0, §1); quant_regime and ict_time (grep-located sections)

**Primary literature cited** (verified by the study reports named; not re-opened by me):
- Osler, C. (2003). Currency orders and exchange-rate dynamics. *J. Finance* 58(5). Verified by ict_liq, skeptic and orderflow_micro.
- Osler, C. (2005). Stop-loss orders and price cascades. *JIMF* 24(2). Verified by ict_liq and academic_sr.
- Osler, C. (2000). Support for resistance. FRBNY EPR 6(2). Via academic_sr.
- Kavajecz, K. & Odders-White, E. (2004). Technical analysis and liquidity provision. *RFS* 17(4). Consistent across siblings; PDF not re-fetched.
- Garzarelli, F. et al. (2014). *Sci. Rep.* 4:4487. Chung, K. & Bellotti, A. (2021), arXiv 2101.07410. Via academic_sr.
- Broadie, Glasserman & Kou (1997). *Math. Finance* 7(4). Perelló et al. (2011), arXiv 1107.1174. Via quant_pot.
- George, T. & Hwang, C.-Y. (2004). *J. Finance* 59(5). Driessen, Lin & Van Hemert (2013). *Rev. Finance* 17(1). Via classic_levels and academic_sr.
- Bhattacharya, Holden & Jacobsen (2012). *Mgmt Sci.* 58(2), via academic_sr (R10 attribution fix). Urquhart (2017). *Econ. Letters*, via classic_levels.
- Gao, Han, Li & Zhou (2018). *JFE* 129(2). Via bias_dol and quant_pot.
- Hansen, Kim & Kimbrough (2024). *J. Fin. Econometrics* 22(1). Via quant_pot.
- Mok, Lam & Li (2000); Copeland, Lam & Jones (2004). Via session_stats.
- López de Prado (2018), *Advances in Financial Machine Learning*, ch. 3 (triple barrier). Via bias_dol.
- Connors & Raschke (1995), *Street Smarts* (Turtle Soup). Via ict_liq and bias_dol.
- UK FCA final notices on FX stop-loss triggering (Nov 2014; Barclays May 2015). Via orderflow_micro.
- Preprints with capped grades: Mahadzva (SSRN 7430998), weak; Tangirala (SSRN 7483658), moderate null; Barot (SSRN 7148099, 7359378); Taylor (arXiv 2610.35887); Mesfin (arXiv 2605.04004). Via ict_liq, skeptic, bias_dol and session_stats.
- **Unverified** (nobody in the project opened them): A's "8.7% of all orders at 00" (Osler); the tradingwyckoff CRT percentages; the "4,200-variant CRT backtest"; vendor pages (edgeful, Backtrex, Quantzee, Nordman). None of these is used for any APEX decision.

---

## Red-team review (R10)

- **Reviewer:** R10, independent red team and quality assurance. R10 did not write this document.
- **Date:** 2026-11-30.
- **Verdict:** **PASS WITH FIXES.** The document is thorough, well structured and honest in tone. Nothing in it is fabricated: every study number R10 traced was found as quoted. The defects are of five kinds:
  - claims overtaken by later results: E3 is now final and R10-verified, and E6 has reported;
  - one design default built on a pooled coefficient that turned out to be BTC-only;
  - several overstated evidence grades;
  - one mis-derived constant;
  - a few Pine and edge-case gaps.

  All are fixed in place and marked "R10". The author's structure, feature numbering and 13-field format are unchanged.

### R10.1 What was checked, and how
- **Completeness.**
  - A script check confirms that all 28 features carry all 13 fields: the 10 spec §1.2 Phase-3 fields, plus classification, existing evidence and recommendation.
  - Spec §4.1-4.8 is covered item by item:
    - §4.1/4.2 sources → F01-F08;
    - §4.3 → F09-F12;
    - §4.4 → F14-F16 and the attribute table;
    - §4.5 → F18;
    - §4.6 → F19-F20;
    - §4.7 → the F22 factor table;
    - §4.8 → F28.
  - The §25 directives (neutral when weak; scores ≠ probabilities; no institutional claims) are respected.
  - APEX ∞ §7, which CLAUDE.md names as the governing extension, was cross-checked as well (R10.4).
- **Fact-check.** About 150 numeric or factual claims were traced to source:
  - study reports: ict_liq, orderflow_micro, session_stats, quant_pot, quant_regime, calib_ml, bias_dol, academic_sr, classic_levels, ict_pd, price_action, ict_time, smc_impl, skeptic, x1_positioning, x1_behavioral;
  - E3 Part B, its R10 section and its `out/` files (`models_results_{1h,5m}.txt`, `h1_results.txt`, `h2_results.txt`, `out/r10/r10_coefs.txt`);
  - E6 (Summary, B.3, B.5, B.6, Part D-E);
  - 20 cited lines of `baseline_v2.pine`;
  - `apex/legacy/liquidity-flow-pro.pine` `f_addLevel`;
  - spec quotes;
  - the Pine docs mirror.
- **Maths.** R10 recomputed the following in `scratchpad/r10_liq03/checks.py`; all values are in the text.
  - Expected-reach maximiser: z* = 0.7518, PoT 0.452 (γ = 1); z* = 1.19, PoT 0.234 (γ = 2). The author's "z ≈ 0.75, PoT ≈ 45%" is confirmed.
  - E3 compact curve at d = 0.5 / 1 / 2 / 4 ATR: 0.889 / 0.817 / 0.660 / 0.397 on 1H, matching E3 B.7.
  - OPP prior: −0.10 logit = −2.46 pp at p 0.45 (confirmed).
  - d_max fallback: 12.01 ATR at H = 60 (confirmed).
  - The T5 analytic approach band and the F20 burst amplitude were both **wrong** (corrected; see R10.2).
  - A Draw Score worked example (DS 75.2).
  - v2 `f_raceH`, ported to Python and checked against a 20,000-path Monte Carlo (0.6625 vs 0.652; the gap is discrete-monitoring bias).
  - The false-pass rate of 16 ledger bits under a global null (0.52).
  - Units are price throughout the tolerance, the race and the analytic prior. The driftless race with σ_eff = √(V_H/H) is exact under a deterministic variance path.
- **Pine feasibility** (docs mirror):
  - confirmed: `time(…, bars_back = −1…−500)`, `timeframe.change("3M"/"12M")`, UDT fields holding arrays (objects.md), `request.security_lower_tf` (up to 200,000 intrabars), 40 / 64 unique requests, 500 ms per loop per bar;
  - not stated in the docs: how future bar times treat weekends and halts; whether a daily request reaches back before the first chart bar; what `math.max` returns for `na`. These are marked unverified in the text.

### R10.2 Changes made (all marked "R10" in the text)

| # | Where | Change | Reason / evidence |
|---|---|---|---|
| 1 | Provenance table | Added the [E3-R10] and [E6-prelim] markers; noted that every quoted E3 number matches the final Part B | E3 is complete and R10-verified (2026-11-28); E6 reported 2026-11-30, not red-teamed |
| 2 | Headline 1; F21 evidence | Caveat: pooled 1H rows are 76-78% BTC; the lvr gain is not confirmed OOS on CME 1H (+16.3e-4 [−33.9, +57.2]) | E3 R10.2 items 2-3 |
| 3 | Headline 4; design consequence; §2 row 23; F22 step 2 and factor table; F23; §4 path family; §7.2 rank 9; Q10; LIQ-E12 | **Opposing-FVG prior no longer universal.** −0.10 logit/zone only on crypto ≥ 1H; elsewhere 0, with OPP×n as a separate path-resistance readout. Grade moderate → weak-moderate, conflicting | E3 R10: the pooled 1H coefficient is BTC-only. CME 1H is +0.053 (p 0.36; CI [−0.06, +0.16] excludes −0.10); 5m is −0.028 (p 0.32); no OOS skill. E3 Part D recommends exactly this default. APEX ∞ §7.6 requires path resistance separate from attractiveness |
| 4 | §2 row 8; F04 | Stop-placement mechanism E/strong → A (indirect)/moderate | orderflow_micro §0.1 corrected ict_liq's "strong": there is no direct measurement of stops beyond swing extremes |
| 5 | §2 row 25; F13 | Fresh wick: A/moderate → D concept + A (burst only); the raw 60.8% re-take is mostly geometry | orderflow_micro §1.7: +4.3 pp at 3 bars, ≈ 0 at 30 bars |
| 6 | §2 row 28; F16; LIQ-E6; Q11 | Staleness moderate → weak, conflicting; LIQ-E6 must match on hour of day; optional staleness priors stay off | E6 B.6: no age effect once the baseline is hour-matched; the 15m hit was clock composition |
| 7 | §2 rows 34-35, 42 | Added E6 placebo nulls; split the clock grade by TF (strong on 5m/15m, weak on 1H) | E6 B.3; E3 H6 (1H session +0.05%) |
| 8 | F02 | Confirmation-bar wording fixed. Overlap membership is still wrong on 35% of 1H days (by 6-7% of the day range); exact bounds need 30m intrabars, otherwise the pool is flagged approximate | ict_time E19, TIME-1(a)/(b) |
| 9 | F04; Q6 | Native `ta.pivothigh` tie behaviour noted (the newest equal bar wins, smc_impl E12); APEX's leftmost-wins rule is a documented departure | smc_impl §0.5 |
| 10 | F05 | Era test: n 85 → 63, z −1.5 (not significant) | x1_behavioral table |
| 11 | F07 | `na` guard for the 252-day request; history reach marked unverified | Edge case (insufficient history) |
| 12 | F11 | The +7.0 pp "low-quality FVG" figure is one dataset (others −0.3 to −3.3) | ict_pd §0.2 table |
| 13 | F12 | Nordman vendor figure marked unverified | §9's own unverified list |
| 14 | F14 | Stop-band δ (REJECT median, prior 0.25) decoupled from F19's p; `na` guards; the Ã variant is untested; E6 merge share 40/39/23% | E6 B.3, Part D; ict_liq §1.8 |
| 15 | F18 defaults | **K 2 → 3, M 5 → 11, p 0.25 → 0.33** (E6). Logic defect fixed: with K = 2 < N = 3, SR_2 was unreachable and +2 reclaims became FB. H_a = 3 kept, with E6's d50(3) | E6 B.3, Part D.1 |
| 16 | F18 T5 | Analytic fallback 2Φ(−dκ/√3) puts the 0.5 point at 0.78 ATR vs E6's measured 0.60-0.64 → replaced with 0.33·H^0.57 | E6 T7 (√H rejected, β 0.55-0.58); R10 recompute |
| 17 | F18 T2 | Edge case: a PD/PW/PM level whose confirmation bar trades through P is born and swept on the same close (it was undefined) | Transition-table completeness |
| 18 | F18 evidence | E6 class shares; LIQ-E9 answered (1.15/1.10/1.10× over-count, about 25% sign flips); 0/42; APEX ∞ 14-state mapping | E6 Summary, B.7, Part D |
| 19 | F19 | p prior 0.33; "−0.5 continuation lean" was ICT-9's `liqEvt` event weight, not a logit → λ = −0.10 (F28); R3M medians IS (1.25/3.19) → OOS (1.28/3.30); E6 evidence | ict_liq ICT-9 spec; E3 `h2_results.txt` lines 23 vs 62 |
| 20 | F20 | **Burst b prior 0.40 → 0.60.** With decay τ_b = 5 the 3-bar mean multiplier is 1 + 0.679·b; matching the measured 3-bar variance 1.32-1.51 needs b = 0.48-0.75. b = 0.60 reproduces range ratios 1.19 / 1.11 / 1.04 at 3 / 10 / 30 bars | orderflow_micro §1.9; R10 recompute |
| 21 | F21 | Future-bar-time claim softened (unverified). Warm-up curve limits: ATR14 units, H = 60 only, ranking transfers but level does not (1H CITL −0.066 to −0.105), never a probability label. Era drift; √H misfit | Docs time.md; E3 B.7, B.6; E6 T7 |
| 22 | F22 | Worked DS example; γ = 0 makes DS ≈ 100·p̃ (must still read "Draw Score"); DS = `na` when the surface is empty; multiple-testing arithmetic; plan-dependent Pine budget; race check | R10 recompute; docs limitations.md; skeptic |
| 23 | F25 | The classic_levels confluence figures are H = 24/8 on 1h bars only; weekly-scale placebos are also negative | classic_levels B6 |
| 24 | F27; LIQ-E17 | The tested funding definition (sign of settled 8h funding; 180-day rank) differs from the proposed premium-index proxy and 90-day rank; the bits and the hypothesis are aligned to what was tested; `_PREMIUM` units unverified | x1_positioning T3, X1P-3 |
| 25 | F28 | RaidRec cells 11 → 18 (6 classes × 3 HTF); ≥ 1,080 events needed before every cell can earn a lift; E6 added as a third null | Internal consistency; E6 |
| 26 | §6 | Roll screen per E3 R10 (open jump > 1.5× median TR, reversed within 3 bars); multiple-testing note; E3/E6 status; Pine budget | E3 Part E, R10.2 item 5 |
| 27 | §7.2 rank 8 | An unescaped \|z\| broke the table (7 columns in a 5-column table); escaped, and a cross-bit correction added | Markdown check |
| 28 | §8 | Q5 resolved, Q6 updated, Q10-Q11 added; LIQ-E6/E8/E9/E12/E17 rows updated | Above |
| 29 | §9 | Sources R10 opened added; Bhattacharya et al. attributed to academic_sr, not classic_levels or x1_behavioral | academic_sr S9 |

### R10.3 Claims confirmed as written (sample)
- ict_liq:
  - B1 +0.1 ± 0.4 pp (n 52,762) and +0.8 ± 0.6 (n 30,887);
  - EQ table;
  - prominence −1.4 vs +1.7;
  - IRL table +1.7 / −2.6;
  - premium/discount +1.7 / +5.1;
  - nIn table;
  - opposing FVG −2.8 ± 0.8 (n 4,757), 11 of 12 datasets;
  - REJECT +1.5 ± 0.7 (n 5,899);
  - race +1.1 ± 0.5 (n 12,550);
  - market signs NQ +4.9 / GC +6.1 / ES −4.6.
- E3:
  - H1a, H1b and H1c (n 4,446 / 2,952);
  - H2 table;
  - H3 ΔBrier;
  - H4a/b coefficients;
  - H5 break rates;
  - H6 BSS (−0.093% to +0.075% on 1H; 5m session +2.62%);
  - B.7 coefficients.
- Other studies:
  - quant_pot: 3.66% drift, 1.79%, slopes 1.00 / 0.69, ratio 1.99-2.02, 4.67×;
  - skeptic: κ 1.39-1.54; MDE 3.9-6.7 / 5.5-9.5 pp;
  - session_stats: 64% → 19%, σ_day ≈ ADR/1.55, 79-91%;
  - calib_ml §B(b) table;
  - bias_dol: 67-75% and 3.8-8.3 pp;
  - x1_positioning: +5.2 ± 2.1 (n 7,444).
- Pine and code:
  - the cited v2 lines (strict trade-through, density, inner ×0.70, `potMu`, `liqEvt`, the same-print rule, the bar-path rule, `f_raceH`, `f_potModel`, `f_potBase`);
  - the LFP bounded span 2·tol;
  - spec §5 quotes.

### R10.4 Completeness against APEX ∞ §7 (governing extension per CLAUDE.md)
This document was written against APEX ULTIMATE §4. Against APEX ∞ §7 it still lacks:
- **§7.1:** current-day and current-week *developing* high/low as candidates. Here they are S1, display-only and never ranked: defensible, but the choice must be stated in the architecture.
- **§7.1:** a configurable custom session. F02 has fixed windows plus `input.session`; say explicitly that a user window is allowed.
- **§7.2 and §7.7:** per-candidate fields:
  - "number of independent formations";
  - "invalidation condition";
  - "expected time horizon";
  - "competing destination";
  - "feature reliability".

  Constituents, F21's ETA and the NEXT race cover most of them, but they are not listed as candidate outputs.
- **§7.3:** clustering-stability tests as volatility changes. LIQ-E18b covers the tolerance grid but not the volatility regimes.
- **§7.4:** the 14 named states. A mapping is now given in F18; the architect must choose one list.
- **§7.6:** obstacles beyond FVGs, OBs and the stack: VWAP zones, volume nodes, session boundaries, volatility exhaustion. Not covered here. The architect must assign them to a module (R4 volume and R6 volatility are the likely owners).

### R10.5 Residual concerns (not fixed here)
1. **E6 is not red-teamed.** K = 3, M = 11, p = 0.33 and d50(H) are adopted from a file that was still being written minutes before R10 read it. Re-check after E6's red team.
2. **The OPP default change is a design decision.** It follows E3's R10 recommendation and spec §25, but the ict_liq-vs-E3 conflict on CME is unresolved. The architect should confirm it, and LIQ-E12 decides it.
3. **Three evidence conflicts remain open:**
   - EQ: ict_liq null vs calib_ml +0.29 logit (LIQ-E3);
   - staleness: academic_sr vs E3 and E6 (LIQ-E6, now hour-matched);
   - the sign of the reclaim effect by TF (REACT).
4. **The evidence base is thin where it matters most.**
   - 1H results are 76-78% BTC.
   - CME 1H covers about 13 months and CME 5m about 3 months.
   - The universal curve's level is off by 5-10 pp on CME 1H, so it serves only as a ranking prior with an online intercept.
5. **Per-chart ledger multiplicity.** The gate as specified (|z| ≥ 2 per bit) would show a spurious "earned" bit on about half of null charts. The corrected gate (anytime-valid or BH across bits) is referenced but not specified in this document.
6. **Pine budget and platform facts are unverified:**
   - the summed per-bar cost (pools × zones, the race series, H future-time calls, REACT records) has not been profiled;
   - the behaviour of future `time()` across weekends and halts;
   - daily-request history before the first chart bar;
   - `_PREMIUM` units;
   - each 30m intrabar request for exact sessions uses one more request.
7. **The analytic prior is misspecified at short horizons** (√H rejected). It should only ever be a fallback or a cap.
8. **b = 0.60** assumes Brownian range-to-variance scaling. It remains a prior to be learned per chart (LIQ-E11).
9. **v2 line references** point to the frozen baseline. The live file is being overhauled (Q9).
10. **R10 did not re-run the study replications.** It traced numbers to their reports and E3 outputs and recomputed the formulas. Where a report itself flags its source as unverified (vendor pages, snippet-level sources), that status is carried through.
