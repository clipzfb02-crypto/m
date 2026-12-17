# 22 · Execution: from a confirmed bar to a realistic fill, and what it costs

> **R-106 note (added 2026-12-17, Phase 3b completeness pass).** This document predates the user decision of
> 2026-12-16 recorded as ARCH §20.2 R-106: BUY/SELL is removed completely. M19 Setup Engine, M22 Risk Assessment
> and M23 Signal Engine are not built, BUILD_PLAN S13-S15 are removed, and the default chart shows the DOL target
> only. Wherever this text treats setups, signal markers, stops, costs or fills for trades, trade ledgers, risk
> panels or those three modules as engine design, read it as research and history; R-106 governs. Its measurements
> are unchanged.

APEX ∞ knowledge base, folder 22. Role: knowledge-base writer, execution (timing, order types on bars, fill rules,
slippage, costs, the tradeability gate, gaps, events, implementation shortfall). Key: `KB22_execution`.

**Governing spec:** `dev-notes/brief/APEX_INFINITY_SPEC.md` §3.2 (order types), §3.3 (Almgren-Chriss, implementation
shortfall, arrival price), §20.3 (execution realism: spread, commission, slippage, stop execution, limit non-fill,
impact, latency, gap risk, contract size). The rule from §20.3 is the thread through this document: *"Never treat a
candle touching an entry price as proof a realistic trade would have filled there."*

**Governing engine documents** (they govern where this document's reading differs; §14 lists every difference):
`apex/APEX_ARCHITECTURE.md` **[ARCH]** §11 (M22), §12.8 (O7 ledger), §20; `apex/APEX_MATHEMATICS.md` **[MATH]**
F-24, F-58, F-63; `apex/APEX_FEATURE_REGISTRY.md` **[REG]** RSK-*; `36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md`
**[LEDGER]**.

**Companion documents (cross-referenced, not repeated):**
- `21_RISK_MANAGEMENT/RISK_MATHEMATICS.md` **[KB21]**: §3 expectancy with costs, §4 stop distance and execution realism
  (T2b break tails, T0-0m integer contracts), §5 sizing, §12 risk panel.
- `03_MARKET_MICROSTRUCTURE/MARKET_MICROSTRUCTURE.md` **[KB03]**: book, queues, impact, adverse selection, stop cascades.
- `02_EXCHANGE_MECHANICS/EXCHANGE_MECHANICS.md` **[KB02]**: matching algorithms, halts, the daily maintenance break.
- `23_FUTURES/FUTURES.md` **[KB23]**: contract specifications, rolls.

Written 2026-12-11. Spec coverage:

| Spec item | Where |
|---|---|
| §3.2 market, limit, stop, stop-limit, MIT, FOK, IOC, GTC, GTD, trailing, bracket, conditional | §3 (table), §4-§6, §13 |
| §3.3 Almgren-Chriss, implementation shortfall, arrival price | §11 (impact itself: KB03 §5) |
| §20.3 spread, commission, slippage | §6, §7 |
| §20.3 stop execution | §6, §9, §10 |
| §20.3 limit non-fill | §5 |
| §20.3 market impact, latency | §11, §12 |
| §20.3 gap risk | §9 |
| §20.3 contract size | pointer: KB21 §4-§5 (T0-0m) |
| §19.1, §26.1 confirmed bars, alerts, historical-realtime equivalence | §2, §12 |

**Tags**

| Tag | Meaning |
|---|---|
| **[atlas 16 …]**, **[atlas 17 …]** | `apex/MARKET_KNOWLEDGE_BASE/16_futures_execution.md`, `17_risk_transaction_costs.md`; R4a-T1…T5 are atlas 16's own tests |
| **[E12 …]**, **[E16]**, **[E17 T6]** | Experiment reports in `apex/research/experiments/` |
| **[study: x]** | `dev-notes/study/x.final.md` (trade_mgmt, x1_tv_validation, asset_specific, orderflow_micro) |
| **[X1]** | The check run for this document: `22_EXECUTION/checks/x1_same_bar_rule.py`, output in `x1_same_bar_rule.out.txt` (§4) |
| **L1-L5**, **[PR]/[DOC]/[EDU]/[PH]/[PRE]**, **[search-verified]**, **[study-verified]**, **[unverified]** | as defined in KB03's header |

**What this document does not repeat.** Atlas 16 is the feature-level reference (13 execution features, each with
definition, Pine availability, validation experiment and recommendation). Atlas 17 owns the cost presets and the event
list design. E12 is the experiment that tested tradeability metrics. KB21 §4 already maps every §20.3 item to its
handler. This document (i) gives each execution topic one A-K treatment; (ii) adds one new measurement, X1 (how much the
O7 "stop first" convention moves a ledger, against 1-minute truth); (iii) states the engine decisions and where they
differ from atlas 16/17 and E12 (§14); and (iv) lists what is still unknown (§16).

---

## 0. Executive summary

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | When can a signal be acted on? | At the open of the bar after the confirming close (FAST, O_{t+1}) or one bar later (BALANCED, O_{t+2}). Using the next open instead of the signal close moves R by a mean of −0.007 to +0.006R, with mean \|ΔR\| 0.030-0.056R on CME index and energy futures (GC 1h 0.50R, from session and roll gaps). | [ARCH §12.8]; [study: x1_tv_validation T4] via atlas 16 |
| 2 | Does a touch fill a limit order? | No. First returns to a level stop exactly at it on about 2.1/G of occasions (G = ATR/tick): 5.4% on NQ 1m, 24.6% on ES 1m, 45% on 6E 1m. A one-tick trade-through is the only certain fill; O7 requires it for targets. | [atlas 16 R4a-T5]; [ARCH §12.8] |
| 3 | What does the same-bar "stop first" rule cost? | **X1 (new):** on NQ with 1-minute truth, stop-first lowers mean gross R by 0.005-0.008R at the placebo geometry (a 2.0, b 1.9, H 60) and 0.010-0.031R at a = b = 1 (H 20). The shortest-path rule stays within ±0.004R of truth. Ambiguous bars: 0.5-3.3% of trades. | [X1] |
| 4 | Do limit entries suffer adverse selection beyond geometry? | Not measurably at study sizes: fill 0.696 vs 0.735 predicted (5m), win given fill 0.195 vs 0.181. | [atlas 16]; [study: trade_mgmt T4-A] |
| 5 | How much does a round trip cost? | BASE presets: ES 2.46, NQ 3.65, MNQ 6.14 ticks, crypto 12.5 bp. These are assumptions with LOW/STRESS ranges; no fill data exist to test them. | [ARCH §11.1]; [atlas 17] |
| 6 | What predicts after-cost results? | The zero-edge cost drag. In NQ 1m out-of-sample quintiles of cost-to-risk, realised net R was −0.030…−0.266 against a predicted −0.021…−0.278. The pre-registered metric TQ failed and ranked outcomes backwards (0/25 cells; 14/25 significant the wrong way). | [E12 T3d, H3a] |
| 7 | How often is a stop unusable for cost reasons? | At the structural stop, cost-to-risk ≥ 0.10 on 51-80% of E-mini 1m bars, 22-49% at 5m, 10-27% at 15m, 2-14% at 1h. | [E12 C2, from T2] |
| 8 | Do stops protect across breaks and news? | Not reliably. A structural 1h stop was jumped on 13-16% of weekend positions in 2025-26, but on 3.7% in NQ 2023-25 (regime-dependent). On FOMC and first-Friday mornings a 5m stop was hit within 30 minutes on 69% and 68% of days (controls 28%, 45%). | [E12 C5, T4b, T4d] |
| 9 | What about impact and latency? | Not modelled. One-lot impact is unknown (KB03 §5); latency below one bar is invisible to a bar ledger except at release minutes. | [KB21 §4]; [KB03 §5] |
| 10 | Can a trailing stop be graded on bars? | No. On the assumed OHLC path a 1R trailing stop gains +0.016R (3.2 SE) at 5m; on the real 1-minute path it gains +0.001R. | [study: trade_mgmt B2] |

**What APEX should do**
- **INCLUDE-CORE:**
  - the timing contract;
  - the O7 fill rules: next-open entry, touch stop, one-tick target, gap fills at the open, stop first;
  - the cost model with ESTIMATED presets and LOW/BASE/STRESS;
  - the CRR/CRR′ tradeability state;
  - survival-weighted break cost;
  - event windows from a user list (empty by default);
  - the "stops can fill beyond the stop price" disclosure.
- **INCLUDE-OPTIONAL:** limit-entry fill-uncertainty note when G < 8 (atlas 16); BALANCED mode's extra bar.
- **RESEARCH-ONLY:** the X1 size of the stop-first bias at real marker geometries (Phase 6); the per-stop-distance
  break prior (atlas 16 R10); realised slippage (needs fill logs).
- **EXCLUDE:** trailing-stop grading; TQ; any impact or Almgren-Chriss computation in Pine; a fill at the signal close
  for trade grading.

---

## 1. Scope, notation and conventions

**Notation.**

| Symbol | Meaning |
|---|---|
| t | decision (signal) bar |
| C_t | signal close |
| O_{t+k} | open k bars later |
| s ∈ {+1, −1} | side |
| I | stop (invalidation) |
| T | target |
| S = \|C_t − I\| | risk distance, the O7 unit of R |
| D = \|T − C_t\| | target distance |
| A | ATR14 |
| κ | tick |
| G = A/κ | ticks per ATR |
| a = D/A, b = S/A | target and stop distances in ATR |
| c | round-trip cost in price units |
| c_ticks | c in ticks |
| s_RT | round-trip spread in ticks |
| ε | slippage per side in ticks |
| F | commission per side |
| TV | tick value |
| H | horizon in bars |

**Evidence levels.** A fill price from a broker is L1; a bar-ledger fill is an L2 convention applied to L1 bars; the
cost presets are L4 assumptions; "the stop would have filled at I" on an event bar is L4.

**Modules fed:**

| Module | What this document feeds | Status |
|---|---|---|
| M22 Risk Assessment | cost model, CRR/CRR′/CMR, break cost, event windows, BE, L_real | CORE [ARCH §11] |
| M23 Signal | O7 marker ledger, placebo ledger, verdict, FAST/BALANCED entry bar | CORE [ARCH §12.8] |
| M24 Alert | once-per-bar-close alerts; delayed-feed suffix | CORE |
| M14 Intermarket & Events | the event list parse | CORE |
| M12 Session | break templates (daily halt, weekend, RTH-only) | CORE |
| M21 Calibration | — | not used: execution conventions never enter a probability |

---

## 2. The timing contract: decision bar to earliest fill

### A. Concept
A signal formed on bar t is knowable only when bar t closes. The earliest realistic price for a market order is the
next open. Any later action (manual reaction, alert delivery, a confirmation rule) moves the fill further.

### B. Foundation
Spec §19.1 (confirmed-bar signals) and §26.1 (historical and realtime behaviour must match). Pine executes on historical
bars once per closed bar, and the broker emulator fills on historical bars "after a bar closes" [DOC, Pine
`concepts/strategies.md`, via atlas 16].

### C. Mechanism
The close is the last trade of the bar. Filling there assumes zero reaction time. The next open is the first price at
which an order sent after the close can trade. Across a session break the next open is a gap open (§9).

### D. Mathematics
- Entry fill e = O_{t+1} (FAST) or O_{t+2} (BALANCED) [ARCH §12.8; MATH F-63].
- Entry-delay effect in R: ΔR = s·(e − C_t)/S. It is a cost when positive moves are against the position.
- Invalid fill: if O_{t+k} is at or beyond I or T, the trade is skipped and counted [ARCH §20.2 R-44].
- Forecast grading (first passage) uses C_t as reference, because the forecast's own unit is the close; trade grading
  uses e. Mixing the two flatters a ledger by the mean |ΔR| [atlas 16].

### E. Data
OHLC only.

### F. Implementation
`barstate.isconfirmed` for emission; `alert.freq_once_per_bar_close` for alerts; the strategy twin's
`process_orders_on_close = false` reproduces the next-open reference, `true` the close reference [atlas 16; DOC].

### G. Reliability — results
[study: x1_tv_validation T4, via atlas 16] ES/NQ/RTY/YM/CL: mean ΔR −0.007 to +0.006R; mean |ΔR| 0.030-0.056R; p95
0.088-0.121R. GC 1h: mean |ΔR| 0.50R (p95 2.97R), because the unadjusted continuous contract carries session and roll
gaps. Hit outcomes for fixed-price barriers were identical. L2.

### H. Failure
Gap bars: the next open is far from C_t, and the delay is really gap risk. BALANCED (O_{t+2}): no measurement of the
second bar's delay cost exists; it is roughly the first bar's |ΔR| again plus whatever the confirmation filter selects
for (unknown).

### I. Validation
Atlas 16 registered "mean |ΔR| ≤ 0.07R on index futures, gap-bar entries reported separately". The k = 2 sensitivity
(BALANCED) is not measured: open question §16.

### J. APEX integration
M23 entry bar by mode; M22 checks the entry bar's event window (FAST t + 1; BALANCED checked at t for t + 1 and at
emission for t + 2) [ARCH §11.3]. INCLUDE-CORE.

### K. Sources
ARCH §11.3, §12.8, §20.2 R-44; MATH F-63; atlas 16 "Execution timing contract"; study x1_tv_validation §1.8, T4; Pine v6
`concepts/strategies.md` [DOC].

---

## 3. Order types and their bar-level fill rules (spec §3.2)

### A. Concept
Each order type guarantees exactly one thing (execution, price, or persistence) and gives up something else. A bar
ledger must choose, for each order type, a fill rule that does not assume what the order does not guarantee.

### B. Foundation
Exchange and platform documentation (CME Globex order types via KB02; TradingView broker emulator [DOC]); atlas 16
"Order-type model" [atlas 16, classification E, strong].

### C. Mechanism
Marketable orders (market, triggered stop, MIT) take liquidity and pay the spread plus slippage. Resting orders (limit,
the limit leg of a stop-limit) supply liquidity and risk not filling (KB03 §3, §6). Time-in-force (GTC, GTD, IOC, FOK)
says how long an order may rest. Linked orders (OCO/bracket, OTO/conditional) chain fills.

### D. Mathematics: the table
Bar-level rules for a buy (sells mirror). "Atlas 16 rule" is the general recommendation; "O7" is what the engine's
ledger actually does.

| Order | Guarantees | Does not guarantee | Atlas 16 bar rule | O7 / engine |
|---|---|---|---|---|
| Market | execution (normal markets) | price | next open ± s/2 ± ε | entry at O_{t+1} or O_{t+2}; cost c charged once in R |
| Limit at L | price ≤ L | execution | certain only if low ≤ L − κ; exact touch uncertain | targets need high ≥ T + κ (a sell limit at T) |
| Stop at S | trigger | price | trigger high ≥ S; fill max(S, O) + ε; gap bar O + ε | protective stop by touch, filled at I (no ε inside the bar; cost is in c); gap through → open |
| Stop-limit (S, L) | price ≤ L once triggered | execution | fill only if price trades back ≤ L in the bar | not used |
| Market-if-touched | trigger on a favourable touch | price | as a stop in the favourable direction | not used |
| IOC / FOK | no resting | size | not modellable (needs depth) | not used |
| GTC / GTD | persistence | — | vertical barrier at H | time exit at the close of emission + H |
| OCO / bracket | one leg cancels the other | sequencing inside a bar | intrabar path rule | **stop first** on a both-touch bar (§4) |
| Conditional (OTO) | child exists after the condition | child's execution | child created on the confirming bar; same-bar trigger flagged | not used |
| Trailing stop | stop follows the extreme | path | not graded on bars | not used (§13) |

### E. Data
OHLC, tick size.

### F. Implementation
O7 in the indicator [ARCH §12.8]; a strategy twin for Phase 6 maps each row to `strategy.entry/exit` with `limit`/`stop`
and `backtest_fill_limits_assumption = 1` [atlas 16 "Strategy-twin fill contract"].

### G. Reliability
Definitions: E (strong). Fill rules: L2 conventions whose bias is measured where possible (§2, §4, §5).

### H. Failure
Broker-specific triggers (FX stops on bid vs ask), synthetic order types held at the broker, partial fills and
exchange protection ranges are invisible to a bar ledger [atlas 16].

### I. Validation
TVV-7 parity: the in-script ledger and the strategy twin give identical outcomes on ≥ 99.5% of trades [atlas 16]. Not
run.

### J. APEX integration
M23 (O7 rules), M22 (cost). APEX emits **market entries at the next open** only; the other types are vocabulary for the
user guide and the twin.

### K. Sources
Atlas 16 "Order-type model", "Strategy-twin fill contract"; KB02; ARCH §12.8; Pine `concepts/strategies.md` §Order types
[DOC].

---

## 4. Intrabar path ambiguity: which barrier traded first

### A. Concept
When one bar's range contains both the stop and the target, OHLC does not say which traded first. A ledger needs a
convention: stop first (pessimistic), shortest path (most likely), or the lower-timeframe path (truth up to its own
resolution).

### B. Foundation
- Under a driftless diffusion the minimal-travel path is the most likely ordering of the extremes. For a bull bar
  (C > O) the shortest path is O-L-H-C; for a bear bar, O-H-L-C. Identity: len(O-L-H-C) − len(O-H-L-C) = 2(O − C)
  [study: trade_mgmt §1.13].
- TradingView's emulator orders the extremes by which one the open is closer to [DOC, via atlas 16].

### C. Mechanism
Ambiguous bars are rare when the barriers are far apart in ATR units. They become common when a + b is small relative
to the bar's range, on coarse timeframes, and on news bars. Stop first turns each ambiguous trade into a full loss. That
biases mean R downwards by roughly (share of ambiguous trades) × (share that truly hit the target first) × (1 + a/b).

### D. Mathematics
- Shortest-path accuracy on real bars: 0.881-0.887 correct ordering of the extremes vs 0.806-0.807 for the emulator rule
  (5m n 93,428; 15m n 32,377; 60m n 8,211); Brownian benchmark 0.887 vs 0.806 [study: trade_mgmt T1, via atlas 16].
- O7 uses stop first "for comparability with the quoted record" of E17 T6; it replaced v2's candle-colour ordering
  (88.1% vs 80.6% for open-first) [ARCH §18 removals table].
- **X1 design** (`checks/x1_same_bar_rule.py`; descriptive, not pre-registered):
  - Data: NQL (NQ continuous, back-adjusted) 2022-12 → 2025-12, chart timeframes 5m, 15m and 1h.
  - Decision bars: every 10th bar from bar 100. Direction from a fixed-seed generator (seed 20261211).
  - Levels: T = C_t + s·a·A_t and I = C_t − s·b·A_t, tick-rounded, with A the Wilder ATR14 of the chart.
  - Fills and exits: entry at O_{t+1}, then the O7 rules (stop by touch, one-tick target, gap fills after the entry
    bar, time exit at emission + H).
  - Each bar on which both barriers trade without a gap is resolved three ways:
    - SF: stop first;
    - SP: shortest path, with a doji counted as stop first;
    - M1: walk the 1-minute bars inside it with the same rules. A tie inside one 1-minute bar is resolved by shortest
      path and counted.
  - Gross R only.
  - Two geometries: the placebo default (a 2.0, b 1.9, H 60) and a tight one (a = b = 1, H 20).

### E. Data
NQL chart bars and NQL 1-minute bars, loaded through the project loader (`validation/python/apexdata`).

### F. Implementation
Run: `python3 -I apex/APEX_KNOWLEDGE_BASE/22_EXECUTION/checks/x1_same_bar_rule.py` (output saved as
`x1_same_bar_rule.out.txt`).

### G. Reliability — results [X1]

| TF | Geometry | Trades | Invalid fills | Ambiguous bars (share) | Still tied at 1m | Mean gross R: SF / SP / M1 | SF − M1 | SP − M1 | Outcome flips vs M1: SF / SP |
|---|---|---|---|---|---|---|---|---|---|
| 5m | a 2.0, b 1.9, H 60 | 20,958 | 1 | 110 (0.52%) | 45 | −0.0202 / −0.0147 / −0.0149 | −0.0053 | +0.0002 | 0.26% / 0.07% |
| 5m | a 1, b 1, H 20 | 20,954 | 9 | 210 (1.00%) | 51 | −0.0302 / −0.0197 / −0.0200 | −0.0101 | +0.0004 | 0.51% / 0.13% |
| 15m | a 2.0, b 1.9, H 60 | 6,972 | 4 | 56 (0.80%) | 21 | −0.0138 / −0.0053 / −0.0056 | −0.0082 | +0.0003 | 0.40% / 0.10% |
| 15m | a 1, b 1, H 20 | 6,971 | 9 | 141 (2.02%) | 17 | −0.0221 / −0.0032 / −0.0032 | −0.0189 | 0.0000 | 0.95% / 0.32% |
| 1h | a 2.0, b 1.9, H 60 | 1,731 | 2 | 17 (0.98%) | 2 | +0.0277 / +0.0384 / +0.0348 | −0.0071 | +0.0036 | 0.35% / 0.29% |
| 1h | a 1, b 1, H 20 | 1,731 | 6 | 57 (3.29%) | 8 | −0.0402 / −0.0102 / −0.0090 | −0.0312 | −0.0012 | 1.56% / 0.40% |

**Reading.**
1. Stop first lowers mean gross R by 0.005-0.008R at the placebo default geometry. At a = b = 1 it lowers it by 0.010R
   (5m), 0.019R (15m) and 0.031R (1h). The 1h tight-geometry bias exceeds the ±0.02R margin of the O7 verdict
   (ARCH §12.8). The verdict is a marker − placebo difference, and after 30 markers the placebo copies the median
   marker a/A and b/A (ARCH §12.8), so only the part of the bias that the two ledgers do not share enters it.
2. Shortest path tracks the 1-minute resolution within ±0.004R in all six cells, and flips at most 0.40% of outcomes.
3. About 41% of the 5m ambiguous bars (45 of 110) are still ambiguous at 1-minute resolution. A finer feed would be
   needed to resolve them, and none exists here.
4. Under M1 the mean is slightly negative in five of six cells. That is consistent with the asymmetric fill rule (stop
   by touch, target by one-tick trade-through) and the tick rounding of levels. It was not separated in this check.
5. The 1h cells hold only 1,731 trades and 17-57 ambiguous bars, so their differences are imprecise. The 5m and 15m
   cells are the stable ones.

**What it means for the verdict.** The marker-minus-placebo statistic is unbiased by this convention only when both
ledgers have the same ambiguity profile. The architecture already excludes default-geometry placebo records from the
verdict for this reason: "the default's a > b still changes … the size of the same-bar stop-first bias" [ARCH §12.8].
X1 gives that sentence its first numbers: the bias moves from −0.005R to −0.031R as the barriers tighten. Markers whose
geometry is tighter than the placebo's would carry the larger bias. The direction is against BEATS (conservative), but
it can turn an honest NO MATERIAL EDGE into WORSE at tight geometries on coarse bars. L2.

### H. Failure
News bars (whipsaw paths); tight geometries on coarse bars; any rule that changes the stop inside a bar (§13).

### I. Validation
The Phase 6 version should rerun X1 at the **actual** marker and placebo geometries (each record's a/A, b/A) on every
dataset. The question is whether the marker-minus-placebo bias from stop first exceeds 0.005R (open question §16).
Atlas 16's own pass criterion for shortest path (outcome disagreement vs 1-minute truth ≤ 0.3% of trials) is met in
four of six X1 cells; it fails at 15m a = b = 1 (0.32%) and 1h a = b = 1 (0.40%) [X1 output, last column].

### J. APEX integration
M23 O7 ledger and the M25 scenario display both use stop first [ARCH §12.8, §20.2 R-44]. ARCH governs. This document
recommends no change in v1, because comparability with E17 T6 is the stated reason. It records the bias size for the
Phase 6 report and flags the tight-geometry case (§14 item 1).

### K. Sources
X1 (this folder); study trade_mgmt §1.13, T1; study x1_tv_validation §2.2; atlas 16 "Intrabar path rule"; ARCH §12.8,
§18; MATH F-63.

---

## 5. Limit orders: touch vs trade-through, fill probability and adverse selection

### A. Concept
A limit order at a level fills for certain only if price trades through the level. An exact touch fills only the front
of the queue. Fills that do happen are selected toward the moments price moves against the new position.

### B. Foundation
Queue mechanics: KB03 §3. Adverse selection of limit orders: Handa & Schwartz (1996), Linnainmaa (2010) [PR,
study-verified via abstracts, via atlas 16]; Glosten & Milgrom (1985) for the general mechanism [PR, search-verified].

### C. Mechanism
On an exact touch the ledger cannot know whether the order filled. On a trade-through it did. If the level is the
trader's *target* (a sell limit for a long), counting touches as fills overstates wins. If it is the *entry*, counting
touches as fills overstates both fills and, through adverse selection, losers.

### D. Mathematics
- P(exact touch) ≈ k/G, k ≈ 2.1 for G ≥ 8 (median share × G = 2.09, IQR 1.86-2.15, 12 cells; log-log slope −1.07)
  [atlas 16 R4a-T5]. Worked: NQ 1m G 39 → 5.4% (measured 5.4%); ES 1m G 8.4 → 25% (measured 24.6%); CL 1m G 8.9 →
  23.6% (measured 23.8%); 6E 1m G 3 saturates at 45%.
- Driftless fill-then-race model for a limit entry e below a reference, target d above, stop r below: P(fill before
  target) = d/(d + e); win|fill = 1/(1 + RR_zone) with RR_zone = (d + e)/(r − e). E[R | fill] = 0 before costs
  [atlas 16; study trade_mgmt §1.12].
- Display rule (atlas 16): when a setup uses a limit at a level and G < 8, show "fill uncertain (exact touches ≈ x%)"
  with x = 100·min(0.5, 2.1/G).

### E. Data
OHLC, tick size, confirmed levels.

### F. Implementation
O7 target: high ≥ T + κ (one-tick trade-through). The twin: `backtest_fill_limits_assumption = 1`, which fills only when
price exceeds the limit by one tick, at the limit price [DOC, via atlas 16].

### G. Reliability — results
- Exact touches: as above; of exact touches, 65-80% are traded through within 5 bars on 1m/5m [atlas 16 R4a-T5]. L2.
- Limit-entry setups (sweep → MSS → FVG): fill 0.696 vs 0.735 predicted (5m, 853 setups), 0.752 vs 0.774 (1h, 1,124);
  20-26% ran to the target unfilled; win|fill 0.195 vs 0.181 model (5m), 0.170 vs 0.189 (1h). No measurable adverse
  execution beyond geometry at these sizes [study: trade_mgmt T4-A, via atlas 16]. L2.
- K7 and most backtests fill a target on a touch. That over-states wins on low-G charts by up to about 2.1/G times the
  share of touch-and-reverse returns [KB21 §4 H; atlas 16]. Not quantified for the engine's own targets.

### H. Failure
Low-G charts (ES 1m, CL 1m, 6E 1m); a user's limit a few ticks inside the level (the touch problem moves with it);
pro-rata products (not targeted).

### I. Validation
R4A-X01 (out-of-period 2.1/G law) and the optimistic-vs-conservative win-rate gap for limit entries [atlas 16]. Not run.

### J. APEX integration
M23 O7 target rule (CORE). The fill-uncertainty note is OPTIONAL in M25 for user-placed limits. APEX itself issues no
limit entries.

### K. Sources
Atlas 16 R4a-T5, "Limit-entry fill probability"; study trade_mgmt §1.12, T4-A; KB03 §3, §6; KB21 §4.

---

## 6. Market and stop slippage, including release bars

### A. Concept
Slippage is the difference between the decision or trigger price and the fill, beyond the half-spread. Stops are the
worst case because they trigger together and in fast markets.

### B. Foundation
- Stop cascades: an extra move after FX round numbers are crossed, over 15 minutes to 2 hours (Osler 2005) [PR,
  study-verified], KB03 §11.
- Announcement microstructure:
  - depth is withdrawn around releases (Scholtus, van Dijk & Frijns 2014);
  - most of the adjustment takes about 40 seconds, with an overreaction corrected in minutes 2-3 (Ederington &
    Lee 1995);
  - volatility stays elevated for about 15 minutes (Ederington & Lee 1993).
  All three are [PR, study-verified via abstracts, via atlas 16].

### C. Mechanism
A triggered stop is a market order into one-sided flow. Inside a release minute, depth is thin and the bar's range is
many times normal, so the fill can be anywhere in the range.

### D. Mathematics
- Market order per side: c_side = s/2 + ε (ticks).
- Stop, ordinary bar (atlas 16): fill = max(S, O_t) + ε·κ, capped at high_t (buy).
- Stop, release bar (atlas 16, R10-corrected): central case min(max(S, O_t) + R_bar/2, high_t); worst case high_t;
  R_bar = high_t − low_t. The anchor at max(S, O_t) prevents a fill below the open on a gap bar (buy stop 100, bar
  O 105 H 106 L 104 → 106, not 101).
- Scenario ε: 0 (LOW, limit-only), 0.5 (BASE), 1.5 (STRESS) ticks per side [E12 A3; atlas 17].
- Strategy twin: `slippage` is an integer number of ticks, so BASE half-spread + slippage per side (1.0 tick ES/YM/CL;
  1.125 RTY; 1.25 NQ/GC) is entered as `slippage = 1` plus the remainder as cash commission [atlas 16 R10].

### E. Data
OHLC; the user's event list; no quotes or fills exist (DL N8).

### F. Implementation
The engine puts slippage only inside c (2·ε·m ticks per round trip). O7 fills the stop at I by touch and at the open
on a gap; it applies no release-bar fill rule (§14 item 7).

### G. Reliability — results
- Release-minute 1-minute ranges on NQ 2022-12 → 2025-12, versus 08:20 on the same days (20 / 40 ticks at p50 / p90)
  [atlas 16 R4a-T3]:

  | Release | Days | p50 | p90 | max |
  |---|---|---|---|---|
  | First Friday 08:30 (NFP proxy) | 36 | 308 | 713 | 799 |
  | Thursdays 08:30 (claims) | 155 | 112 | 338 | — |
  | Other weekdays 08:30 | 581 | 35 | 196 | 1,141 |
  | FOMC 14:00 | 24 | 252 | 439 | 950 |
  | FOMC 14:01 | 24 | 159 | — | — |
  | FOMC 14:30 (press conference) | 24 | 84 | — | — |
  | FOMC 13:50 | 24 | 22 | — | — |

  All values in ticks.
- A 5m structural stop breached on an event morning overshot by a median of 1.3-1.6R measured to the breach bar's
  extreme. No breach bar opened beyond the stop, so this is an **upper bound**; the 1-minute lower bound is 0
  [E12 T4d, R10]. L2.
- Realised slippage on ordinary bars: **unknown**. Every ε is an assumption [atlas 16].
- Benchmarks:
  - With $4.50 per round turn plus 1 tick of slippage, the engine's 5m stop costs a median 0.027R (p90 0.11R)
    [study: trade_mgmt].
  - A published 14-family MNQ 5m study used a 2-point round trip (8 MNQ ticks). That sits between APEX's BASE
    (6.14) and STRESS (9.64) [study: skeptic, via atlas 16].

### H. Failure
Release bars graded with ordinary slippage; size beyond displayed depth (impact, KB03 §5); limit-locked markets.

### I. Validation
Atlas 16's test (BASE within [0.5×, 2×] of median realised slippage for 1-lot ES/NQ/CL by session) needs user fill logs.
NOT RUN; no data.

### J. APEX integration
M22 cost (ε inside c, scenario-labelled). Release bars are handled by permission rather than by fill price: a tier-A
window's POOR part on the decision or entry bar makes the state POOR (§10). INCLUDE-CORE.

### K. Sources
Atlas 16 "Market-order and stop-order slippage model", "Event-time execution", R4a-T3; E12 A3, T4d, R10; study
trade_mgmt §1.18, B2; study asset_specific §1.6; Osler (2005).

---

## 7. The round-trip cost model and the zero-edge drag

### A. Concept
Every trade pays spread, slippage and commission once in and once out. In R units, cost is c/S. With no edge, the
expected net result per trade is minus that cost.

### B. Foundation
Optional stopping: under zero drift, E[gross R] = 0 for any bounded bracket. Net of costs, the zero-edge expectation is
−c/S in O7's unit R = S [MATH §A3, F-63; E16 A.4; E17 T6].

### C. Mechanism
A tighter stop does not change the cost in price, so cost per unit of risk rises as 1/S. That is the cost channel
E12 confirmed (§8).

### D. Mathematics
- c_ticks = s_RT·m + 2·ε·m + 2·F/TV, with m = 1.5 in THIN_WINDOW (16:00-18:00 ET, CME Group futures only), else 1.0.
  Percent-fee symbols use c = C·bp/10⁴ [ARCH §11.1].
- BASE presets (round trip, ticks; futures only, by `syminfo.root`, labelled ESTIMATED) [ARCH §11.1; atlas 17]:

  | ES | MES | NQ | MNQ | YM | RTY | GC | CL | Crypto |
  |---|---|---|---|---|---|---|---|---|
  | 2.46 | 3.46 | 3.65 | 6.14 | 3.15 | 3.40 | 3.13 | 2.60 | 12.5 bp |

  Arithmetic check:
  - NQ: 1.5 + 2·0.5 + 2·2.88/5 = 3.652.
  - MNQ: 1.5 + 1 + 2·0.91/0.5 = 6.14.
  - Crypto STRESS: 17.0 bp (atlas 17, recomputed by the E12 rule).
- Zero-edge drag: drag_R = −CRR = −c/S (O7 unit). In E12's unit R = S + c it is −CRR/(1 + CRR); the two differ by
  0.017R at CRR 0.14 [ARCH §11.2; MATH AI-17].
- Break-even hit rate: BE = (1 + CRR)/(1 + D/S) = 1/(1 + RR_net), RR_net = (D − c)/(S + c). Worked [ARCH §11.2]:
  CRR 0.03, RR_net 0.81 → D/S 0.864 → BE 0.553.
- **Derived here:** CRR = c_ticks/(b·G). The OK band (CRR < 0.05) therefore needs b·G > 20·c_ticks, i.e. a stop wider
  than 20 round-trip costs: NQ > 73 ticks, ES > 49, MNQ > 123, CL > 52. At E12's median structural stop (b ≈ 1.9 ATR),
  NQ needs G > 38 ticks per ATR, ES > 26 and MNQ > 65. L2 (arithmetic on the presets).

### E. Data
`syminfo.root`, `syminfo.type`, `syminfo.mintick`, `syminfo.pointvalue`; user inputs in Manual mode.

### F. Implementation
M22 [ARCH §11.1]:
- presets only when `syminfo.type == "futures"`;
- crypto only when the type is "crypto";
- everything else is INCOMPLETE until Manual costs are entered;
- the thin multiplier applies to CME futures only.

E12 R10 pass 2 found three defects in the original sketch:
- a stock with root CL got CL futures costs (7.8-9.9% of price);
- a cash fee divided by an FX tick value gave EURUSD 500% of price;
- the thin multiplier on BTC gave 13.75 bp.

### G. Reliability — results
- The drag predicts realised net R by CRR quintile [E12 T3d, NQ 1m OOS]:

  | | Q1 | Q2 | Q3 | Q4 | Q5 |
  |---|---|---|---|---|---|
  | Realised net R | −0.030 | −0.060 | −0.079 | −0.133 | −0.266 |
  | Predicted drag | −0.021 | −0.045 | −0.075 | −0.125 | −0.278 |

  L2.
- Every tested geometry rule is negative after costs: E17 T6 has no positive net R in any of 32 cells, with 22 CIs
  below 0 [MATH §A3, citing E17 R10b]. E16: before costs every setup is about a random entry with the same geometry
  [MATH §A3]. These are what the identity predicts.
- The cost **levels** are not validated. They rest on fee schedules and a one-tick spread assumption; no quote or fill
  data exist [atlas 16, 17].

### H. Failure
A cost-in-R computed from the *average* cost understates the tightest stops: on BTC, c_R reached 0.53-0.56R at its 99th
percentile [KB21 §4 H]. Per-plan CRR, computed from the actual stop, avoids it.

### I. Validation
Atlas 17's "robust to costs" rule: a positive result is labelled robust only if its CI excludes 0 at STRESS. User fill
logs would test the levels.

### J. APEX integration
M22 (CORE). Costs never raise a score: "good tradeability never raises any score" [ARCH §11.3].

### K. Sources
ARCH §11.1-§11.2; MATH §A3, F-63, AI-17; atlas 17 cost table; E12 A3, T3d, R10; E16; E17 T6; KB21 §3-§4.

---

## 8. The tradeability gate: CRR, CRR′, CMR, and why TQ was withdrawn

### A. Concept
A permission that says whether a plan's costs and scheduled risks are small relative to its risk distance. It never
raises a score; it only removes markers.

### B. Foundation
E12 pre-registered three candidate metrics and tested them out of sample on 25 random-entry cells. It then confirmed
the cost-to-risk gate on fresh 2026 data (A10) [E12].

### C. Mechanism
Net R ≈ gross R − c/S. Any metric that rewards tight stops (as a reward-to-risk ratio does) rewards high cost per unit
of risk, and so ranks outcomes backwards.

### D. Mathematics [ARCH §11.2-§11.3]
- CRR = c/S (risk-based sizing, default).
- CRR′ = CRR + Σ_j N(k_j)·g_j, where:
  - N(k) is the zero-drift probability that neither T nor I has been reached k bars after entry;
  - g_j = P_thr·E[excess] for each scheduled break inside the horizon;
  - E12 C5 defaults: daily halt 0.02R, weekend or holiday 0.225R, RTH-only overnight 0.33R;
  - terms with N < 0.005 are dropped, with at most 3 terms (§9).
- CRR′_fix = (c + S·Σ N·g)/(1.9·A) under fixed-contract sizing.
- Bands: OK < 0.05; MARGINAL 0.05-0.10; POOR ≥ 0.10.
- CMR = c/EM_H, a readout only. CMR_H > 0.10 makes the state MARGINAL ("H too short for costs").
- States, worst reason wins:
  1. INCOMPLETE: no cost model, or no session template.
  2. POOR: the POOR part of a tier-A window overlaps the decision or entry bar.
  3. POOR: CRR′ ≥ 0.10.
  4. INCOMPLETE: no structural stop in [0.5, 8] ATR.
  5. MARGINAL: any of
     - CRR′ in [0.05, 0.10);
     - a tier-B window;
     - the remainder of a tier-A window;
     - a registered event inside the horizon;
     - CMR_H > 0.10.
  6. OK: none of the above.
- Markers require OK in **both** FAST and BALANCED modes.

### E. Data
Cost model; structural stop; session template; event list.

### F. Implementation
M22 recomputes the state every confirmed bar per side. The O7 placebo ledger is held to the same permissions, so that
marker − placebo is not biased by the cost mix (ARCH §12.8: a reduced model gives +0.012R toward BEATS without it).

### G. Reliability — results [E12]
- **TQ withdrawn.** TQ = (min(D, EM) − c)/(S + c):
  - H3a held in 0 of 25 P0 cells, and the difference was significant with the opposite sign in 14 of 25;
  - ρ(TQ, R_net) < 0 in 23 of 25;
  - ρ(TQ, CRR) = +0.56 to +0.82, so TQ is dominated by 1/S.
- **CRR carries the cost channel.** ρ(−CRR, R_net) > 0 in 23 of 25 cells; ρ(−CMR, R_net) > 0 in only 3 of 25.
- **Confirmation on 2026 data (H3e).**
  - Held in 1 of 3 NQ cells (NQ 1m: −0.108 [−0.189, −0.025]); NQ 5m −0.168 [−0.520, 0.128]; NQ 15m not evaluable
    (10 POOR trades).
  - MNQ 1m and 5m and all six secondary 1m cells hold.
  - Not supported by its own decision rule, but the direction was the same in every evaluable cell.
- **How often POOR at the structural stop** (CRR ≥ 0.10 at BASE cost; E12 C2 percentile view, from T2):

  | Timeframe | E-minis | GC | BTC |
  |---|---|---|---|
  | 1m | 51-80% | 24% | 99% |
  | 5m | 22-49% | 7% | 92% |
  | 15m | 10-27% | 2.5% | 73% |
  | 1h | 2-14% | 0.2% | 48% |

- **Geometry** [E12 B2, R10].
  - Structural stops are 1.69-2.30 ATR and DOL targets 1.61-2.36 ATR away (medians).
  - Futures median RR_net is 0.61-1.04, with RR_net ≥ 1 on only 36-51% of bars.
- The survival weighting of break costs (CRR′) is an **untested design amendment**; Phase 6 P6-B1 checks it against
  E12's realised gap losses [ARCH §11.2].

### H. Failure
Applying CMR bands derived at H = 12 to H = 60 makes them about 2.4× more lenient [ARCH §11.2; MATH AI-1]. Ignoring the
break boundary misclassifies the 16:55 bar on 5m: E12's sketch missed 60 of 720 NQ 5m bars, fixed with
`time_close > haltToday` [ARCH §11.2].

### I. Validation
P6-B1 (survival-weighted CRR′ vs realised gap loss); a powered rerun of H3e on NQ 5m/15m once enough POOR trades exist.

### J. APEX integration
M22 → M23 permission (CORE). States and wording are fixed by ARCH §11.3.

### K. Sources
E12 (H3a-H3f, B2, T3d, A10, C1-C5, R10); ARCH §11; MATH AI-1, AI-17, F-24, F-58.

---

## 9. Gap and break risk for stops

### A. Concept
A stop is dormant while the market is closed. If the market reopens beyond it, the stop fills at the reopen, and the
loss exceeds 1R.

### B. Foundation
Exchange schedules: the CME daily maintenance halt, weekend and holiday closures (KB02); for RTH-only charts the
overnight session. Atlas 16 "Gap risk for stops" (classification E, strong mechanism).

### C. Mechanism
News arrives while the market is closed. The smaller the stop relative to typical gaps, the larger the loss in R.
Rates are regime-dependent: weekend news clusters in time.

### D. Mathematics
- Fixed-ATR view (atlas 16): for a stop k·A1h from the pre-break close, P(through) = P(|gap| > k·A1h)/2 for a random
  direction; excess given through = (|gap|/A1h − k)/k in R.
- Engine view: g_j = P_thr,j·E[excess_j] with E12 C5 defaults:

  | Break | P_thr | Excess | g_j |
  |---|---|---|---|
  | Daily halt | 2% | 1R | 0.02R |
  | Weekend or holiday | 15% | 1.5R | 0.225R |
  | RTH-only overnight | 33% | 1R | 0.33R |

  Each g_j is weighted by the survival probability N(k_j) to the break [ARCH §11.2].
- Worked [ARCH §11.2]: with a = b = 2 ATR, survival to 24 bars ≈ 0.07, so a 1h daily halt adds ≈ 0.01R. A weekend six
  bars after a Friday entry adds ≈ 0.14R (POOR).
- L_real = 1R + CRR + Σ N·g (expected worst-case loss readout).

### E. Data
Bar times, session templates (M12), gap history.

### F. Implementation
M22 CRR′ and gap_R; break boundary inclusive at the decision bar's `time_close`; breaks in progress get k = 0; a break
belongs to the plan only if its reopen bar is a held bar [ARCH §11.2, R-26, R-27, R-66]. Without a session template the
state is INCOMPLETE ("gap risk unknown").

### G. Reliability — results
- Fixed 1-ATR1h stops [atlas 16 R4a-T2]:

  | Break | Data, n | P(\|gap\| > 1 ATR1h) | Mean excess given through |
  |---|---|---|---|
  | Daily halt | NQ 2022-25, 585 | 1.2% | 0.53R |
  | Weekend | NQ 2022-25, 154 | 13.6% | 0.95R |
  | RTH-only overnight | NQ 2022-25, 758 | 65.8% | 1.66R |

- Structural stops [E12 C5, T4b, R10]:
  - **1h, weekend:** gapped through on 13-16% of positions (E-minis 2025-26; per weekend, long or short, 24-30%;
    NQ C1H 15/50 = 30% [Wilson 19%, 44%]). NQ 2023-25: 3.7%, and 1 of 101 NQ weekends in 2023-24. Median overshoot
    0.9-1.6R.
  - **5m, weekend:** 18-41% gapped through, median overshoot 2.3-4.1R.
  - **Daily halt:** 0-1.6% for 1h-type stops; 3-6% for 5m-type stops (E12 C5 table).
- Ledger tails [KB21 §4, T2b, NQ 1m bracket]:
  - break-spanning trades are 0.15% of trades but hold all 48 trades with |net R| > 5;
  - weekend-spanning mean −1.657R, worst −46.28R.
- **The prior depends on the stop size** [atlas 16 R10]: a 5m-type stop held over a weekend carries about 0.4-1.7R of
  expected extra loss, against 0.225R in the 1h-type default.

### H. Failure
- One rate for all regimes: per position, 2025-26 (13-16%) was about 4× worse than NQ 2023-25 (3.7%).
- One prior for all stop sizes: it understates 5m holds.
- Unscheduled closures.

### I. Validation
Atlas 16: the per-chart exceedance at k = 1 ATR1h should predict next-quarter gap-through frequency within its binomial
CI in ≥ 80% of windows. P6-B1 for the engine's weighting. Neither run.

### J. APEX integration
M22 CRR′/gap_R/L_real (CORE); M12 templates. The fixed g_j per class is a conflict with atlas 16's stop-size-dependent
prior (§14 item 6); ARCH governs.

### K. Sources
Atlas 16 "Gap risk for stops", R4a-T2; E12 C5, T4b, R10; ARCH §11.2, §20.2 R-26/R-27/R-66; KB21 §4 T2b; KB02.

---

## 10. Scheduled event windows

### A. Concept
Around scheduled releases (FOMC, payrolls, CPI) ranges explode and stops are hit far more often. A tradeability rule must
know when they are.

### B. Foundation
Ederington & Lee (1993, 1995); Scholtus et al. (2014) [PR, study-verified via abstracts]; E12 T4d [own test].

### C. Mechanism
Depth is withdrawn before the release, so the first minutes move many ATR. Stops placed for ordinary volatility are hit
mechanically, whatever the setup.

### D. Mathematics [ARCH §11.3]
- Window sizes:

  | Tier | Pre | Post | Effect |
  |---|---|---|---|
  | A-FOMC | 5 min | 120 min | POOR part, then MARGINAL |
  | A (NFP, CPI, tier-1) | 5 min | 45 min | POOR part, then MARGINAL |
  | B | 2 min | 15 min | MARGINAL only |

- POOR if the window's POOR part [e − pre, e + 15 min) overlaps the decision or entry bar. MARGINAL for the remainder
  of a tier-A window, for a tier-B window, or for any registered event inside (t, t + H].
- Input: a manual text list ("YYYY-MM-DD HH:MM T", New York time), **empty by default**. A line with an unknown tier is
  rejected and counted, never defaulted. An empty or stale list means "event risk unknown", disclosed and not blocking.

### E. Data
User-supplied list only. Pine has no economic calendar for intraday events (atlas 17).

### F. Implementation
M14 parses; M22 applies; DQ chip shows "events: n read, m rejected".

### G. Reliability — results [E12 T4d, R10; NQ 5m structural stops; NQL 2022-12 → 2025-12]

| Event | Days | 30-min TR ratio vs controls | Per-position hit within 30 min (controls) | Per-day, one side hit |
|---|---|---|---|---|
| FOMC 14:00 | 24 | 3.66 [3.16, 4.27] | 0.69 (0.28) | 95.8% |
| First Friday 08:30 (NFP proxy) | 36 | 2.69 [2.12, 3.26] | 0.68 (0.45) | 88.9% |

- 8 of the 36 first Fridays were not NFP days, by the reviewer's recollection of the BLS calendar (not verifiable
  offline). On the 34 recalled actual dates the ratio is 3.50× [3.01, 4.04] and the per-position hit rate 0.76
  [E12 R10].
- CPI and other tier-1 releases: **not measured**.

### H. Failure
The user does not enter the event; shutdown-delayed releases; unscheduled news. An unknown tier silently read as A,
which E12's sketch did, is fixed in ARCH by rejection.

### I. Validation
Atlas 17 R4A-X09 (event windows); CPI windows unmeasured (§16).

### J. APEX integration
M14 → M22 (CORE). ARCH overrides E12's "unknown tier = A" (§14 item 5).

### K. Sources
E12 T4d, R10; atlas 16 "Event-time execution", R4a-T3; atlas 17; ARCH §11.3; study asset_specific §1.6.

---

## 11. Implementation shortfall, arrival price and Almgren-Chriss (spec §3.3)

### A. Concept
- **Implementation shortfall (IS):** the paper return at the decision price minus the realised return, including fees
  and the opportunity cost of unfilled size.
- **Arrival price:** the price when the order is released.
- **Almgren-Chriss:** the optimal schedule for executing a large order, trading the cost of impact against the risk of
  waiting.

### B. Foundation
- Perold (1988), "The implementation shortfall: paper versus reality", Journal of Portfolio Management (Spring 1988)
  [PR, search-verified].
- Almgren & Chriss (2000/2001), "Optimal execution of portfolio transactions", Journal of Risk 3(2), 5-39 [PR,
  search-verified].

### C. Mechanism
- For a single retail order, IS decomposes into delay (decision → arrival), spread, slippage and fees.
- For a large order, a temporary impact term grows with trading speed, while price risk grows with time.

### D. Mathematics
- IS in R for a ledger trade: IS_R = s·(e − C_t)/S + c/S = entry delay + cost [atlas 16; atlas 02 §3.6].
- Almgren-Chriss (standard form of the paper's model):
  - liquidate X shares over N intervals of length τ, holdings x_k, trades n_k = x_{k−1} − x_k;
  - permanent impact g(v) = γv;
  - temporary impact h(v) = ε·sgn(v) + η·v.
- Expected cost and variance:
  - E[cost] = ½γX² + ε·Σ|n_k| + (η̃/τ)·Σ n_k², with η̃ = η − ½γτ;
  - Var[cost] = σ²·Σ τ·x_k².
- Minimising E + λ·Var gives x_j = X·sinh(κ(T − t_j))/sinh(κT), with κ² ≈ λσ²/η̃ for small τ. λ → 0 gives the
  linear (TWAP-like) schedule; a large λ front-loads the trades.

### E. Data
Order size, depth and impact parameters for AC: none are available. IS needs only C_t, e and c.

### F. Implementation
The O7 net R already is IS in R. Nothing else is computed.

### G. Reliability
Theory [PR]. Retail one-lot impact is unknown (KB03 §5).

### H. Failure
Presenting an AC schedule or an impact estimate in an indicator with no size input.

### I. Validation
None possible without execution data.

### J. APEX integration
IS: **used**, implicitly, in O7 net R (M23). Almgren-Chriss and arrival-price benchmarking: **not used**, because APEX
has no order size, no depth data and emits single market entries. Documentation only.

### K. Sources
Perold (1988); Almgren & Chriss (2000/2001); atlas 16 "Market impact and implementation shortfall"; atlas 02 §3.6;
KB03 §5.

---

## 12. Historical vs realtime behaviour, alerts, latency and the strategy twin

### A. Concept
A bar ledger replays closed bars. Live trading happens tick by tick, and an alert reaches a human or a bridge with a
delay. The two must produce the same signals (spec §26.1), and the ledger must not claim fills that latency would deny.

### B. Foundation
Pine documentation: historical bars execute once per closed bar; the realtime bar re-executes on each tick unless
restricted; `calc_on_every_tick` can make strategies behave differently across historical and realtime bars [DOC, via
atlas 16 and study x1_tv_validation]. The platform halts a script's alerts after more than 15 alerts in 3 minutes
[DOC, via study trade_mgmt §1.15].

### C. Mechanism
Signals on confirmed bars only make historical and live identical. Latency matters only when it is a significant
fraction of the bar or when the bar is a release bar.

### D. Mathematics
- With a confirmed-bar signal and a next-open market entry, latency L adds a fill drawn from the first L seconds of bar
  t + 1 instead of its open. That is invisible to OHLC and small relative to the |ΔR| of §2, except on release minutes
  (§6, §10).
- Delayed feed (KB03 §12): the base test is true on a share ≈ (d − 90 s)/tf of real time.

### E. Data
None beyond the chart.

### F. Implementation
- `barstate.isconfirmed`.
- `alert.freq_once_per_bar_close`.
- A delayed-feed display flag (M01, never a gate).
- Strategy twin (Phase 6 harness, separate file):
  - `calc_on_every_tick = false`;
  - forecast mode `process_orders_on_close = true`, trade mode `false`;
  - integer `slippage` plus cash-commission remainder;
  - `backtest_fill_limits_assumption = 1`;
  - time stop with `strategy.close(…, immediately = true)` [atlas 16].

### G. Reliability
Platform behaviour [DOC]; Bar Replay and live tick behaviour cannot be reproduced offline (SPEC_RECONCILIATION §5).

### H. Failure
Intrabar alerts expected to match history; settings drift between the ledger and the twin; Bar Magnifier coverage
limits (100K-200K intrabars by plan) [study: x1_tv_validation §1.5].

### I. Validation
TVV-7 parity (≥ 99.5% identical outcomes); prefix-truncation repaint test (Phase 6, PineTS).

### J. APEX integration
M23/M24 (CORE). Latency: **not modelled**, because bar data cannot see it and APEX emits no orders. The delay cost is
covered by the next-open convention.

### K. Sources
Atlas 16 "Historical vs realtime execution behaviour", "Strategy-twin fill contract"; study x1_tv_validation §1.5-§1.9;
study trade_mgmt §1.15; KB03 §12.

---

## 13. Management rules graded on bars: break-even, partials, trailing stops

### A. Concept
Rules that change the exit after entry. Barrier rules (fixed levels decided in advance) are gradable on OHLC; rules that
update inside a bar (trailing) are not.

### B. Foundation
Optional stopping: under a martingale no management rule creates expectancy; it only reshapes the distribution
[study: trade_mgmt §1.4; MATH §A3].

### C. Mechanism
A trailing stop moves with the extreme. On OHLC the ledger must assume where the extreme came in the bar relative to the
retracement, and the assumed path is smoother than the real one.

### D. Mathematics
For a 1R trailing stop, the bar ledger moves the stop to (extreme − 1R) and tests the low of the same bar against it.
This assumes the high came first, which flatters longs whenever the low actually came first.

### E. Data
1-minute paths for truth (trade_mgmt B2).

### F. Implementation
None in the engine.

### G. Reliability — results [study: trade_mgmt B2, via atlas 16]
On 5m with the real 1-minute path every rule changes mean R by < 0.01R:
- break-even after +1R: −0.008R (SE 0.003);
- a 1R trailing stop: +0.001R on the real path, but +0.016R (3.2 SE) on the assumed OHLC path, and +0.035R on 1h.

The OHLC "gain" is an artefact.

### H. Failure
Grading trailing stops on bars; claiming management "improves expectancy".

### I. Validation
Done by the study (B2).

### J. APEX integration
**Not used.** Trailing-stop grading is excluded; barrier-rule display (TP1 candidates) is OPTIONAL (TM-3) and not part
of v1's ledger.

### K. Sources
Study trade_mgmt §1.4, §1.8, B2; atlas 16 "Management rules graded on bars".

---

## 14. Definition conflicts

The architecture governs the engine. Each row states both readings and the governing one.

| # | Topic | Other reading | Engine reading (governs) | Consequence |
|---|---|---|---|---|
| 1 | Same-bar rule | atlas 16: shortest path, INCLUDE-CORE (0.881-0.887 accurate) | O7: stop first, for comparability with E17 T6 | X1: stop first costs 0.005-0.008R at the placebo default geometry and up to 0.031R at a = b = 1 on 1h; it should be reported in Phase 6 at real geometries |
| 2 | Zero-edge drag unit | E12: −c/(S + c) = −CRR/(1 + CRR) (R = S + c) | −CRR (R = S, O7 unit) | 0.017R apart at CRR 0.14; quote the unit with every drag |
| 3 | FAST and POOR | LEDGER C-21: "FAST keeps POOR with a warning"; D3 lets FAST accept MARGINAL | markers require OK in both modes | fewer FAST markers |
| 4 | Structural stop | E12 primary: most recent confirmed swing (p = 3) minus buffer max(2 ticks, 0.10 ATR) | nearest opposite-side Active pool with 0.5 ≤ b ≤ 8 ATR; none → INCOMPLETE (no 1.5-ATR fallback) | E12's POOR shares and stop distances are for its swing stop; the engine's distribution may differ |
| 5 | Event list | E12 sketch: unknown tier read as A, malformed lines skipped silently | rejected and counted; empty list = "event risk unknown", not blocking | — |
| 6 | Break prior | atlas 16 R10: read the prior at the plan's stop distance (5m-type stops 0.4-1.7R expected extra loss over a weekend); atlas 16 also proposes per-chart learning with 100 gaps per class | fixed g_j per class (0.02/0.225/0.33R) × survival N(k_j) | 5m weekend holds may be under-penalised; P6-B1 |
| 7 | Release-bar stop fill | atlas 16: central case min(max(S, O) + R_bar/2, high), worst case the extreme, flagged "event fill" | O7 fills the stop at I (or the open on a gap) on every bar | O7 records overlapping an unregistered event are optimistic; registered events are blocked by permission instead |
| 8 | Thin-session multiplier | atlas 16: m = 1.5 in thin windows incl. FX rollover; atlas 02 §3.7: m = 2 at opens and roll windows | m = 1.5, 16:00-18:00 ET, CME futures only | BTC and FX carry no multiplier |
| 9 | Scheduled breaks | ledger 3.12 / D1 / D3: a break inside the horizon → MARGINAL (blanket) | survival-weighted CRR′ | the blanket rule blocks every CME 1h marker at H ≥ 23 [ARCH §11.2] |
| 10 | CMR bands | E12 C2: CMR OK < 0.07, MARGINAL 0.07-0.135, POOR ≥ 0.135 | CMR is a readout; fixed sizing uses CRR′_fix with the CRR bands; CMR_H > 0.10 → MARGINAL | E12's bands, applied at H = 60, would be ≈ 2.4× more lenient |
| 11 | Impact at retail size | atlas 16, KB21 §4: "assumed negligible" | not modelled | atlas 02 R10: cannot be asserted (NQ 0.82 ticks per lot by formula); documentation must say "unknown" |

---

## 15. Conclusions for APEX

| Item | Decision | Module |
|---|---|---|
| Next-open entry; FAST/BALANCED | INCLUDE-CORE | M23 |
| O7 fills: touch stop at I, one-tick target, gap fills at open, stop first | INCLUDE-CORE (ARCH) | M23, M25 |
| Cost model, presets (ESTIMATED), LOW/BASE/STRESS, Manual mode | INCLUDE-CORE | M22 |
| CRR/CRR′/CRR′_fix states; CMR_H | INCLUDE-CORE | M22 |
| Survival-weighted break cost; gap_R; L_real | INCLUDE-CORE (untested design) | M22 |
| Event windows from a user list | INCLUDE-CORE | M14, M22 |
| Limit fill-uncertainty note (G < 8) | INCLUDE-OPTIONAL | M25 |
| Stop-first bias at real geometries (X1 extension) | RESEARCH-ONLY (Phase 6) | — |
| Stop-size-dependent break prior | RESEARCH-ONLY | — |
| Realised slippage calibration | RESEARCH-ONLY (needs fills) | — |
| TQ; trailing-stop grading; impact/AC in Pine; close-price trade fills | EXCLUDE | — |

---

## 16. Open questions

1. **Stop-first bias at actual geometries.** X1 used two fixed geometries. What is marker-minus-placebo bias at each
   record's own a/A, b/A, on each dataset? If it exceeds 0.005R, report it beside the verdict.
2. **BALANCED delay cost.** The O_{t+2} entry has never been measured against O_{t+1}.
3. **Realised slippage** for 1-lot market and stop orders, by session: no fill logs exist.
4. **CPI and other tier-1 windows**: unmeasured; only FOMC and first Friday are.
5. **Break prior by stop size and regime**: per position, 2025-26 weekends were about 4× worse than NQ 2023-25 (and
   1 of 101 NQ weekends in 2023-24 against 24-30% per weekend in 2025-26). What prior is stable?
6. **Holiday early closes**: not separately modelled in the break template.
7. **Whether the M1 slight negative mean in X1** comes from the one-tick target rule, the tick rounding, or both.
8. **One-lot impact** (KB03 §5): unknown.

---

## 17. Sources

**Peer-reviewed [PR]**
- Perold, A. F. (1988). The implementation shortfall: paper versus reality. *Journal of Portfolio Management*, Spring
  1988. [search-verified]
- Almgren, R. & Chriss, N. (2000/2001). Optimal execution of portfolio transactions. *Journal of Risk* 3(2), 5-39.
  [search-verified]
- Glosten, L. R. & Milgrom, P. R. (1985). *Journal of Financial Economics* 14(1), 71-100. [search-verified]
- Handa, P. & Schwartz, R. (1996), *Journal of Finance* 51(5); Linnainmaa, J. (2010), *Journal of Finance* 65(4).
  [study-verified via abstracts]
- Osler, C. (2005). Stop-loss orders and price cascades in currency markets. *Journal of International Money and
  Finance*. [study-verified]
- Ederington, L. & Lee, J. H. (1993, 1995); Scholtus, M., van Dijk, D. & Frijns, B. (2014). [study-verified via
  abstracts, study asset_specific §1.6]. Verifier, 2026-12-11 (generic bibliographic search): Ederington & Lee (1995),
  The short-run dynamics of the price adjustment to new information, *JFQA* 30(1), 117-134 (adjustment basically
  complete within 40 seconds; overshoot corrected in minutes 2-3); Scholtus, van Dijk & Frijns (2014), Speed,
  algorithmic trading, and market quality around macroeconomic news announcements, *Journal of Banking & Finance* 38,
  89-105 (overall depth falls around announcements). [search-verified, abstract-level]

**Official documentation [DOC]**
- TradingView Pine Script v6 user manual and reference (local mirror): `concepts/strategies.md` (broker emulator, order
  types, `process_orders_on_close`, `backtest_fill_limits_assumption`, `slippage`), `reference/strategy.md`, alert
  frequency and limits. [as cited by atlas 16]
- CME Globex order types and matching (via KB02).

**Educational / practitioner [EDU]/[PH]**
- None relied on for a number. The "public Silver Bullet test" cost assumption ($4.50 + 2 ticks) is cited by
  atlas 16 as a practitioner benchmark only [PH].

**Project sources**
- Atlas: `16_futures_execution.md` (all features, R4a-T2/T3/T4/T5, R10), `17_risk_transaction_costs.md`
  (cost table), `02_market_microstructure.md` §3.6-§3.7.
- Experiments: E12 (`E12_tradeability.md`: A3, A5, B2, C1-C5, H3a-H3f, T3d, T4b, T4d, R10), E16, E17 T6.
- Studies: trade_mgmt (§1.4, §1.12-§1.13, §1.15, §1.18, T1, T4-A, B2), x1_tv_validation (§1.5-§1.9, T4),
  asset_specific §1.6, orderflow_micro §1.3-§1.5, skeptic §1.31.
- KB: 21_RISK_MANAGEMENT §3-§5, 03_MARKET_MICROSTRUCTURE, 02_EXCHANGE_MECHANICS.
- Engine: ARCH §11, §12.8, §18, §20.2 (R-26, R-27, R-44, R-66, R-75, R-85); MATH §A3, F-24, F-58, F-63, AI-1, AI-17.
- Check: X1 (`checks/x1_same_bar_rule.py`, `checks/x1_same_bar_rule.out.txt`).
