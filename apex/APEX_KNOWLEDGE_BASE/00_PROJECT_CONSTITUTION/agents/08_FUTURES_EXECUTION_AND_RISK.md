# 08 Futures, execution and risk: agent synthesis

- **Role:** Agent 8, Futures and Execution Specialist (spec ∞ Part XXII §30: "futures, contracts, session behavior,
  fees, spreads, slippage, execution and risk mathematics").
- **Phase:** 3b. **Date:** 2026-12-16.
- **Status:** knowledge document. The architecture (`apex/APEX_ARCHITECTURE.md`, "ARCH") governs the engine. Where
  this document reads a source differently, the Disagreements section states both readings and says which one governs.
- **Scope:**
  - the futures contract: tick, multiplier, micros, expiry, rolls, basis, margin;
  - sessions, breaks, holidays and daylight-saving time as they affect cost and gap risk;
  - transaction costs (spread, fees, slippage) and the cost presets;
  - fill realism on bars, stop execution, gaps and scheduled events;
  - the tradeability gate (CRR, CRR′, CMR, drag);
  - risk mathematics as information only: EV, break-even, sizing, Kelly, ruin, drawdown, VaR/CVaR, ratios and
    correlated exposure.
- **R-106 (ARCH §20.2, user decision 2026-12-16):** BUY/SELL is removed completely. M19 Setup, M22 Risk Assessment
  and M23 Signal Engine are not built. That removes the cost model (presets, Manual, group ③, the thin multiplier, the
  costs data-quality subsystem), CRR, CRR′, CRR′fix, CMR, CMR_H, R:R, break-even, drag, gap_R, survival N(k),
  `tradeState`, the sizing basis, markers, next-open entries, O7 fills, the marker/mirror/placebo ledgers, the verdict
  and the plan lines. M12's thin window and break plan survive only as the Debug registry rows FX_THINW and FX_BRK;
  M14 events stay (alert class 13, the Detailed events row, the events subsystem and its "event risk unknown" state).
  This document was written before R-106 was recorded: its M21-ledger, M22, M23 and plan-display content and
  decisions are kept for the record and marked **REMOVED by R-106** (verification note, 2026-12-17). The futures facts
  (units, rolls, sessions, DST, cost sizes, fill conventions, risk mathematics) and the arithmetic of FE1 and FE2
  stand. What still reaches the engine from this document is M01 (GAP, HOLE), M02 (units), M12 templates, M14 events,
  M24's suffixes and the user guide. ARCH governs.

**How this relates to the topic documents.** These documents already cover each topic in detail, and this document
does not repeat them:
- KB21 `21_RISK_MANAGEMENT/RISK_MATHEMATICS.md` (risk mathematics, tests T0-T5, the risk panel);
- KB22 `22_EXECUTION/EXECUTION.md` (fills, costs, the gate, check X1);
- KB23 `23_FUTURES/FUTURES.md` (contract mechanics, scales, rolls, basis, tests K4-T*);
- KB30 `30_SESSION_RESEARCH/SESSION_RESEARCH.md` (templates, DST, breaks, session costs);
- atlas files `16_futures_execution.md` and `17_risk_transaction_costs.md` in `apex/MARKET_KNOWLEDGE_BASE/`;
- experiments E12 (`apex/research/experiments/E12_tradeability.md`) and E8 (`E8_session_time.md`);
- Agent 02 (`02_MARKET_MICROSTRUCTURE.md`), which owns impact, the four "doors" of microstructure and check MS2.

This document adds four things:
1. the cross-cutting reading that only a futures-and-execution role can give: **one ledger of every friction**, each
   with its sign, size and whether the engine models it (§15);
2. two new checks, each run here and reported with its command:
   - **FE1**: do contract rolls on an unadjusted continuous chart escape the engine's only roll defence?
   - **FE2**: at which bar length does cost stop dominating, and what gross edge does a plan need to pay its costs?
3. one register of the conflicts between those sources and the engine (§19);
4. a decision table that ties each item to a module (§18).

---

## Conventions

| Item | Meaning here |
|---|---|
| Evidence level **L1-L5** | Spec ∞ §1.3: L1 observed market data (OHLCV, timestamps); L2 derived measurement (ATR, returns, rates); L3 objectively defined event; L4 model interpretation or arithmetic under a stated model; L5 discretionary hypothesis, never stated as fact |
| Source class | [PR] peer-reviewed; [PRE] preprint or working paper; [DOC] official documentation; [EDU] educational; [PH] practitioner hypothesis |
| Verification | *as recorded in KBnn* (the topic document opened or searched the source; its label is kept); *unverified* (not opened by anyone in the project). No web search was run when this document was written: every external source below was already verified, or marked unverified, by a topic document. The verification pass (2026-12-17) spot-checked five of them with generic web searches (MacLean, Thorp & Ziemba; Scholtus, van Dijk & Frijns 2014; Magdon-Ismail et al. 2004; Ederington & Lee 1995; Gorton & Rouwenhorst 2006): all exist as cited |
| Tags | [E12 B0] experiment section; [K4-T5] KB23 test; [atlas 16 R4a-T5]; [KB22 §4]; [ARCH §11.2]; [MATH F-06]; [REG SES-03] feature registry; [LEDGER row 210] evidence ledger; [X1] KB22 check; [MS2] Agent 02 check; **[FE1]**, **[FE2]** checks run for this document |
| Units | A = ATR14 (Wilder); G = A/tick (the granularity, M02); R = S = abs(C_decision − I), the O7 unit [ARCH §12.8]; c = round-trip cost in price units; a = D/A, b = S/A; times are ET unless marked UTC |
| Cost scenarios | LOW / BASE / STRESS round trips of E12 C3 and ARCH §11.1; presets are labelled ESTIMATED |
| Decision words | INCLUDE-CORE, INCLUDE-OPTIONAL, RESEARCH-ONLY, EXCLUDE (spec ∞ §31.2) |

---

## 0. Executive summary

Futures reach APEX through three channels:
- **the unit system:** prices are converted to ATR and R before any decision;
- **the clock:** sessions, breaks, rolls and events;
- **the cost of a round trip.**

None of them is a direction. Every number below enters the engine as a unit, a permission or a disclosure, never as a
score.

| What is established | Evidence | What the engine does |
|---|---|---|
| No tick or percent threshold travels across futures: median 1h ATR spans 5.7-556 ticks (×98) and 3.0-147.5 bp (×49) across 36 roots. One ATR multiple keeps all 34 tested roots at 7.8-12.3% exceedance against a 10% target [K4-T1, K4-T2; KB23 §0] | L2 | Every distance is in ATR with a tick floor; G gates fine-grid logic (M02). Fixed point or percent constants: EXCLUDE |
| ATR grows with bar length as minutes^b, b = 0.548 (IQR 0.533-0.559), slightly faster than √time [K4-T1; KB23 §3] | L2 | Cross-timeframe scaling uses the measured exponent (KB23 §12; owner M09/M13, Agent 06) |
| Unadjusted continuous charts print each roll as an untraded jump: ES +49.6 to +58.7 points (2.0-4.9 ATR1h), NQ +229 to +270 [K4-T5; DATA_CATALOG §5.5] | L1 | v1 has no roll detector. A roll counts only if its open gap exceeds 4·A (GAP), and N3 tells the user to use back-adjusted charts [ARCH §12.3 N3; MATH F-06; §20.1 A-34] |
| **The GAP rule catches rolls on 1m-5m only, and it never protects records already open.** Of the roll bars measured on unadjusted charts, GAP fires on 7/7 at 1m and 6/7 at 5m, but 0/7 at 15m and 5/25 at 1h. On 15m and 1h, 6/7 and 12/25 roll bars are undetected **and** larger than the median stop (1.9 ATR). GAP blocks only later markers, and O7 does not cut records, so a record open across any roll bar beyond the stop books the jump: ±1.1 to ±2.9 R on 1h, ±6 to ±15 R on 1m. On 4h, four of the five artefacts that pass the stop fall inside the bar, where no open-gap rule can see them [FE1] | L2 | Not handled (ARCH governs). Recommendation: make "use a back-adjusted chart on intraday futures" a release requirement in the user guide, not a footnote; keep a roll detector RESEARCH-ONLY (§18, §19 D1) |
| Weekend gaps are 5-9× daily-halt gaps (median 0.30-0.91 vs 0.06-0.15 ATR1h) [K4-T4]. A 1h structural stop was gapped through on 13-16% of weekend positions in 2025-26 (3.7% on NQ 2023-25) [E12 B0, R10] | L2 | Survival-weighted break cost in CRR′ (g = 0.02 / 0.225 / 0.33 R) and L_real; untested design, Phase 6 P6-B1 [ARCH §11.2] |
| Cost dominance is a property of the bar length. At the E12 median plan, the BASE round trip is CRR 0.10-0.22 on 1m index futures and 0.009-0.031 on 1h index futures [E12 T2; FE2]. On index futures and CL, the median plan leaves POOR at 1.0-4.9-minute bars and reaches OK at 3.8-16.8 minutes; under STRESS it needs 3.6-14.4 and 12.7 to more than 60 minutes (GC is below 1 minute at BASE). BTC at 12.5 bp needs about 52 minutes just to leave POOR [FE2] | L2 (cell medians) / L4 (interpolation) | M22 gate: OK < 0.05, MARGINAL 0.05-0.10, POOR ≥ 0.10 on CRR′. Markers require OK in both modes [ARCH §11.3] |
| CRR predicts the realised drag; TQ did not work. NQ 1m out of sample: realised −0.030 to −0.266 R against predicted −0.021 to −0.278 R by CRR quintile. TQ: 0/25 cells, 14/25 significant the wrong way [E12 B3, T3d; KB22 §8] | L2 | CRR/CRR′ INCLUDE-CORE; TQ EXCLUDE [ARCH §11; KB22 §15] |
| A touch is not a fill. First returns stop exactly at a level about 2.1/G of the time [atlas 16 R4a-T5]. Stop-first on a shared bar costs 0.005-0.008 R at the default geometry and up to 0.031 R at a = b = 1 [X1] | L2 | O7: stop by touch at I, target by a one-tick trade-through, gap fills at the open, stop first [ARCH §12.8] |
| Scheduled releases break stops. On FOMC and NFP days a 5m structural stop was hit within 30 minutes on 69% and 68% of days (controls 28% and 45%); the median overshoot of 1.3-1.6 R is an upper bound [E12 B4] | L2 | Manual event list (empty by default); tier-A window on the decision or entry bar → POOR; an empty or stale list means "event risk unknown" and does not block [ARCH §11.3; R-30] |
| High win rate with negative EV is the normal case without an edge: 36/36 random-direction cells [KB21 T1]. No sizing rule rescues a negative EV [T2]. Kelly sizing built on estimated inputs harms: oracle Kelly has P(DD ≥ 50%) = 1.000 within 1,000 trades; plug-in Kelly from 50 trades has median growth 0 [T0, T2-B] | L2 (simulation) | Net R:R, BE, CRR and drag beside each plan (M22 → M25). Kelly, ruin, VaR and ratios are excluded from the chart. The risk panel is OFF and arithmetic only [KB21 §12-§13] |
| **A BEATS verdict is a selection statement before costs.** At the median E12 plan its +0.02 R margin covers the cost only where CRR ≤ 0.02: 6 of 32 futures cells at BASE (NQ, MNQ, YM, CL 1h; GC 15m, 1h) and 2 of 32 under STRESS (NQ 1h, GC 1h). To break even net, the plan must beat its geometric hit rate by 0.3-1.6 percentage points on 1h and 2.2-10.8 points on 1m. Detecting a break-even edge needs at least 7,700-263,000 independent decided trades on 1h [FE2] | L4 (arithmetic) | The verdict compares gross R by design [ARCH §12.8]; the user guide must say so [ARCH RT_math second pass, item 10]. This document adds the numbers that make that sentence necessary (§9, §15 C) |

*R-106: in the right-hand column, every M22, M23, marker, O7, verdict, plan-readout and risk-panel entry is REMOVED
(no plan, record or verdict is built). The two left-hand columns stand as futures and execution facts, and the
engine entries of the first three rows (ATR units, the timeframe exponent, GAP) are unchanged, except that the N3
reason text goes with M23, so the back-adjusted-chart advice now rests on the user guide alone (§18).*

**The cross-cutting statement this role makes.** Every bar-level convention the engine uses is a friction with a sign
and a size, and they do not all point the same way.
- **Modelled, conservative:** stop-first on a shared bar, the one-tick target, the cost c.
- **Optimistic, bounded by permission:** the stop fill at I on a release bar.
- **Unmodelled:** impact, latency, partial fills.
- **A new term found here (FE1):** the roll artefact on unadjusted charts. Per record it is the largest of all (±1-3 R
  on 15m-1h). It is rare, invisible to the engine, and removed completely by one chart setting.

§15 puts them in one ledger. Its reading: the costs the engine *charges* are the right size; the costs it *cannot see*
are either small per record (impact, latency at one lot) or rare and large (rolls, unregistered releases). The rare
and large ones are handled by the user's chart and event-list choices, so the user guide carries them.

---

## 1. Module map: who computes what

| Module | Futures, execution or risk content | Topic here |
|---|---|---|
| M01 Data integrity | GAP (> 4·A open gap), HOLE (> 4 h unscheduled), `dataOK`; no roll detector in v1 [MATH F-06; ARCH §20.1 A-34] | T2, FE1 |
| M02 Units | A, Ā, G = A/tick, tick floor | T1 |
| M12 Sessions | IANA home-zone templates, daily halt, weekend, THIN_WINDOW, break plan [REG SES-01…06; MATH F-24]. *R-106: THIN_WINDOW and the break plan now feed only the Debug rows FX_THINW and FX_BRK* | T3 |
| M14 Events | manual event list (A-FOMC / A / B), parse count, EMPTY / STALE state [ARCH §11.3; R-30] | T6 |
| M17 Selection | target T, D, horizon H (Agent 03's scope; read here for D) | T7 |
| M21 Calibration / ledgers | O7 ledger, placebo, three-way verdict [ARCH §12.8]. **REMOVED by R-106** (M21 keeps calibration only) | T5, T8 |
| M22 Risk | c, CRR, CRR′, CRR′_fix, gap_R, CMR_H, BE, L_real, tradeability state; risk panel (OFF) [ARCH §11; KB21 §12]. **REMOVED by R-106** | T4, T7-T12 |
| M23 Signal | next-open entry (FAST O_{t+1}, BALANCED O_{t+2}); markers require OK. **REMOVED by R-106** | T5 |
| M24 Alerts | event-risk-unknown suffix; delayed-feed suffix (Agent 02) | T6 |
| M25 Visual | plan lines, cost and gap readouts, "stops can gap" note. **REMOVED by R-106** (no plan is drawn) | T6, T7 |
| M26 Debug | cost-mix offset, verdict MDE (both **REMOVED by R-106**), parse counts | T8 |

---

## 2. T1 · The futures unit system and normalisation

### A. Concept
A futures price is quoted in points on a tick grid. One point is worth a fixed multiplier in money. Every engine
distance must be stated so that it means the same thing on ES, MNQ, GC or BTC. [L1]

### B. Foundation
Contract specifications set the tick tk and point value pv; the tick value is TV = tk·pv [DOC: CME contract pages,
as recorded in KB23 §15]. Micros (MES, MNQ, MYM, M2K) trade the same price series as their parents at one tenth of
the multiplier [KB23 §2 B]. [L1]

### C. Mechanism
Price moves scale with volatility, not with price level or tick size. A threshold in points means a different
probability on every root and every year. One in ATR units means roughly the same probability everywhere. [L2,
KB23 §4]

### D. Mathematics
- TV = tk·pv. G = A/tk. Cost in ATR: c_ATR = c_ticks/G [KB23 §12].
- Notional N = P·pv·q. Example: ES at 6,850 × $50 = $342,500 per contract; one 1h ATR is $1,020 on ES and $103 on MES
  [K4-T1, K4-T1b; KB23 §7 D].
- Timeframe law: A(m) ∝ m^b with b = 0.548, IQR 0.533-0.559, 35/36 roots in [0.40, 0.60] [K4-T1; KB23 §3]. Using
  √time understates the 5m→4h ATR ratio by about 21% [KB23 §12]. [L2]

### E. Data
36 parent roots plus micros, 1m-1D, 2022-2026 [KB23 §2 E]. Granularity G (ticks per ATR14), from KB23 §2 E:

| Root | 1m | 5m | 15m | 1h | 4h |
|---|---|---|---|---|---|
| NQ | 39.5 | 93.7 | 173 | 377 | 789 |
| ES | 8.4 | 20.0 | 37.7 | 81.8 | 169 |

At 1m, 21 of 36 roots move less than 4 ticks per ATR; at 1h none do. NQL's 1h G grew from 158 to 263 ticks (+66%)
over 2022-25 [KB23 §2 E]. [L2]

### F. Implementation
`syminfo.mintick`, `syminfo.pointvalue` and `syminfo.root` [DOC: Pine v6 reference, as recorded in KB23 §11].
M02 owns A, Ā and G. KB23 §12 maps the adaptations module by module.

### G. Reliability
The ATR multiple holds across roots (7.8-12.3% exceedance at a 10% target) and across time: the out-of-sample
quarterly mean absolute deviation is 0.4-1.4 percentage points, against 3.6-41 for a fixed point threshold
[K4-T2]. [L2]

### H. Failure
- **Coarse grids:** at G < 4 a one-tick move is a quarter of an ATR, so tick-floor effects dominate.
- **Discrete-monitoring bias:** bars with few price changes understate their range, which steepens the measured
  exponent [K4-T0].
- **Crisis levels:** the GC, SI, CL and PL level numbers come from a window at the 98th-99th percentile of implied
  volatility [K4-T21].

### I. Validation
KB23 §2 I (pre-registered, Phase 6). Unit tests: notional and tick value against hand calculation.

### J. APEX integration
**M02: INCLUDE-CORE** (ATR units, tick floor, G regime). Fixed point or percent constants: EXCLUDE [KB23 §0].

### K. Sources
[KB23 §2-§4, §12]; [K4-T0, T1, T1b, T2, T21]; CME contract pages and Pine docs [DOC, as recorded in KB23 §15].

---

## 3. T2 · Contract life: expiry, rolls, continuous charts, basis and margin

### A. Concept
A future expires. A chart symbol such as `ES1!` stitches successive contracts together. At each switch the unadjusted
series jumps by the price difference between the old and the new contract (the roll step). That move was never
traded. [L1]

### B. Foundation
- **Cost of carry:** F = S·e^{(r−q)τ}. The basis F − S shrinks to zero at expiry [EDU: the textbook carry relation;
  for the basis of commodity futures, PR: Gorton & Rouwenhorst 2006, as recorded in KB23 §15].
- **Continuous charts:** TradingView's continuous symbols are unadjusted by default. Back-adjustment is a chart
  setting, or `ticker.modify(..., backadjustment.on)` in code [DOC: Pine `ticker.md`, as recorded in KB23 §5 F].
- `syminfo.current_contract` is a simple string, one value for the whole history, so it cannot flag historical rolls
  [DOC: `syminfo.md`, as recorded in KB23 §5 F]. [L1]

### C. Mechanism
In contango (r > q for equity indices) the next contract is priced higher. Each roll therefore prints an up-jump on
an unadjusted chart. The jump equals the basis difference between the two contracts. [L2]

### D. Mathematics
- **Roll step:** D ≈ S·(r−q)·Δτ.
  - With S ≈ 6,000-6,850, r − q ≈ 3.3-3.9% and Δτ = 0.25 year, this gives 50-67 ES points.
  - The measured steps are +49.6 to +58.7.
  - This is arithmetic done here [L4]. KB23's K4-X04 test of the same relation is NOT RUN.
- **Basis:** ES − SPX as a fraction of spot is linear in time to expiry: R² 0.90-0.99, implied (r − q) 3.34-3.92%,
  pooled within-segment R² 0.977 [K4-T5; KB23 §6]. [L2]
- **Margin and leverage:** L = N/margin. Margin is collateral, not cost [KB23 §7]. [L1]

### E. Data
Loader roll table `apexdata.meta(root)['rolls']` [DATA_CATALOG §5.5]:
- ES +49.6 to +58.7 points per quarter (+75 to +94 bp; 2.0-4.9 ATR1h);
- NQ +229 to +270 (+95 to +107 bp; 2.1-4.2 ATR1h);
- SI +0.485 (+128 bp);
- CL −1.50 (−228 bp). This one mixes the roll with a 50-hour weekend move, so only its sign is usable [K4-T5; KB23 §0
  item 6, R10].
- GC: the 1h vendor file interleaves contract months, with 36 candidate steps, and is excluded [KB23 §5 H]. [L1]

### F. Implementation
- **ARCH (governs):** no roll detector. GAP = |O_t − C_{t−1}| > 4·A_{t−1}; HOLE = an unscheduled gap > 4 h; "a roll
  counts only when it opens beyond 4·A as a GAP" [ARCH §12.2 Q·Data; §12.3 N3; MATH F-06; P-15].
- **Atlas 01 and KB23 §5 F (not built):** one back-adjusted twin request, rollJ = Δ(close − cAdj), suppression of the
  roll bar and the next two, and exclusion from the ledgers.
- **Expiry notice (non-continuous symbols):** `syminfo.expiration_date`, INCLUDE-OPTIONAL [KB23 §12].
- **Margin or leverage readout:** EXCLUDE [KB23 §7 J].

### G. Reliability
The roll mechanism is exact. How well the engine copes with it depends on bar length and chart setting [FE1, §16]:

| Chart TF | GAP fires on a roll | Roll bar undetected and beyond the median stop (1.9 ATR) |
|---|---|---|
| 1m | 7/7 | 0/7 |
| 5m | 6/7 | 1/7 (RTY, J/A 3.51) |
| 15m | 0/7 | 6/7 |
| 1h | 5/25 | 12/25 |
| 4h | 0/25 | 5/25 (4 of them inside the bar) |
| 1D | 0/25 | 0/25 |

[L2]

### H. Failure
On an unadjusted 15m-1h chart, a roll bar is an untraded move of 2-5 ATR:
- it fills O7 stops and targets that nobody could have filled;
- it enters the cone rings, which skip only HOLE windows [ARCH §9.2, M-3];
- it breaks swing and liquidity structure (Agents 03-04 territory).

Two further failure modes:
- **Live rolls:** visible only after a chart reload [study asset_specific §1.10, as recorded in KB23 §5 H].
- **Interleaved contract months:** these produce false stops. E12's QC found 13 interleaved RTY bars and 3 YM bars
  around the March 2026 roll (2026-03-15 to 03-18), for example RTY 2504.3 → 2489.1 → 2504.3 within two minutes
  [E12 deviation D1]. The interleave detector is not built [ARCH A-34].

### I. Validation
- Atlas 01 R4A-X03 (artefact count before and after the roll handler): not run.
- K4-X04 (roll step from the basis trend, within 10 bp): NOT RUN, because it needs the second-month series.
- FE1 here: descriptive, run.

### J. APEX integration
- **M01:** GAP/HOLE as built (ARCH governs). Roll detector: RESEARCH-ONLY here, where KB23 says INCLUDE-CORE (§19 D1).
- **User guide:** a back-adjusted continuous chart is required for intraday futures charts (§18).
- **Basis and term structure as features:** RESEARCH-ONLY (no ranking evidence) [KB23 §0].
- **Margin readout:** EXCLUDE.

### K. Sources
[KB23 §5-§7, §12-§13]; [K4-T5]; [DATA_CATALOG §5.5]; [ARCH §12.2, §12.3 N3, §20.1 A-34, P-15, M-3]; [MATH F-06];
[E12 A6, D1]; [FE1]; Gorton & Rouwenhorst (2006) [PR]; Pine `ticker.md` and `syminfo.md` [DOC].

---

## 4. T3 · Sessions, breaks, holidays and daylight-saving time

### A. Concept
A futures day has:
- scheduled closures: the CME daily halt 17:00-18:00 ET, and the weekend from Friday 17:00 to Sunday 18:00 ET;
- unscheduled closures: holidays and early closes;
- a thin hour before the halt;
- session opens whose clock time moves with daylight-saving time in another country. [L1]

### B. Foundation
- Exchange calendars [DOC: CME, as recorded in KB23 §8 and KB30 §11].
- IANA time zones and DST rules [DOC: Pine `session.md`, `concepts/sessions.md`, as recorded in KB23 §15].

### C. Mechanism
- A position held across a break can reopen beyond its stop.
- Thin hours give smaller moves for the same spread, so the cost per unit of movement is higher.
- A window fixed in ET drifts by one hour against London or Tokyo during DST mismatch weeks. [L2]

### D. Mathematics
- **Break membership (MATH F-24):** a break [B_s, B_e) belongs to a plan iff B_e ≥ the decision bar's `time_close`
  and B_s < the horizon end. Its offset in bars is k_b = max(0, ⌈(T_b − T_e − D_b)/Δ⌉) [KB30 §11 D].
- **Session membership:** membership on bar opens is exact iff both session boundaries fall on the bar grid [E8 B.2;
  KB30 §4].
- **Thin window:** m = 1.5 on the cost when the decision bar opens in 16:00-18:00 ET, on CME Group futures only
  [REG SES-03; ARCH §11.1]. [L3]

### E. Data
| Item | Value | Tag |
|---|---|---|
| Weekend vs halt gap, median | 0.30-0.91 vs 0.06-0.15 ATR1h (5-9×) | [K4-T4; KB23 §0 item 7] |
| Weekend gap-through of a 1h structural stop, per position | 13-16% (E-minis 2025-26); 3.7% (NQ 2023-25) | [E12 B0, R10] |
| Weekend gap-through, per weekend | 24-30% (2025-26) vs 1 in 101 NQ weekends (2023-24) | [E12 R10; KB30 §16] |
| Daily-halt gap-through | 0-1.6% | [E12 B0] |
| Cost per unit of movement (CMR), Asia ÷ NY AM, 5m | NQ 3.55, ES 2.63, RTY 3.17; about 1.2-1.3 on 1h | [E12 B1 T1c; KB30 §11 G] |
| DST mismatch days, 2026 | 21 (March) + 7 (October) | [KB30 §3 G] |
| ET-fixed London window vs London-home window, mismatch days | different high or low on 83.3% | [E8 H2d; KB30 §2 G] |
| London-open volume step, mismatch minus aligned | +0.559 [+0.384, +0.738] | [E8 H2c] |
| 1H chart, NY AM session extremes from bar opens | wrong on 80.2% of 764 NQ (NQL) days | [E8 H2b; KB30 §4 G] |

[L2]

### F. Implementation
- M12 holds home-zone templates per asset class and a map from exchange prefix to template [ARCH R-30].
- M12 produces the break plan for M22 (SES-03, SES-04).
- Holidays and early closes are not predicted in v1. They are flagged after the fact as HOLE when the unscheduled part
  exceeds 4 h [ARCH R-60]. The CME holiday halt leaves exactly 4.0 h, so it is not flagged.

### G. Reliability
- Home-zone templates are supported by E8 H2c/H2d (L2).
- The g_j break priors are not stable: the weekend rate moved from 1 in 101 to 24-30% between regimes [E12 R10].
  [L2]

### H. Failure
- Unlisted holidays: on Good Friday 2026, CL was closed for 3 days [KB30 §11 H].
- Applying THIN to non-CME symbols gave BTC 13.75 bp instead of 12.5 bp [E12 R10 pass 2].
- An exchange holiday and a vendor data hole look alike: both are about 92-98 h [KB23 §13].

### I. Validation
VP red-team tests 9 and 11; VP-D7 (positions that cross a break); P6-B1 (survival weighting) [KB30 §11 I].

### J. APEX integration
- **M12 templates and break plan → M22:** INCLUDE-CORE. *R-106: M22 is REMOVED; the templates stay in M12, and the
  break plan and thin window feed only the Debug rows FX_BRK and FX_THINW.*
- **THIN multiplier:** CME-only (ARCH governs; §19 D9). **REMOVED by R-106** (cost-only).
- Session statistics as direction: not used (Agent 03, KB30).

### K. Sources
[KB23 §8]; [KB30 §2-§4, §11, §15-§16]; [E8 H2a-H2d, B.2]; [E12 B0, B1, R10]; [MATH F-24]; [ARCH R-30, R-60];
[REG SES-03, SES-04]; CME calendars and Pine session docs [DOC].

---

## 5. T4 · The transaction cost model

### A. Concept
One round trip costs the spread crossed twice, slippage on both fills, and exchange plus broker fees. Thin hours make
it larger. [L1]

### B. Foundation
- **Spread and fees:** official exchange and broker schedules [DOC, as recorded in atlas 17].
- **Implementation shortfall** as the total cost against the decision price [PR: Perold 1988, search-verified in
  KB22 §17].

### C. Mechanism
A market or stop order pays at least the half-spread, plus slippage that grows with order size and urgency. Fees are
fixed per contract. Converted to R, fixed costs therefore weigh most on small stops. [L2]

### D. Mathematics
- c_ticks = s_RT·m + 2·ε·m + 2·F/TV [ARCH §11.1; E12 A3].
- Percent-fee symbols (crypto, and Manual mode on non-futures): c = C·bp/10⁴.
- c_ATR = c_ticks/G; CRR = c/S. [L3 definitions]

### E. Data
Presets in ticks, round trip [ARCH §11.1; E12 C3; atlas 17]. All are labelled **ESTIMATED**:

| Root | LOW | BASE | STRESS |
|---|---|---|---|
| ES | 0.46 | 2.46 | 5.46 |
| MES | 1.46 | 3.46 | 6.46 |
| NQ | 1.15 | 3.65 | 7.15 |
| MNQ | 3.64 | 6.14 | 9.64 |
| YM | 1.15 | 3.15 | 6.15 |
| RTY | 1.15 | 3.40 | 6.65 |
| GC | 0.63 | 3.13 | 6.63 |
| CL | 0.60 | 2.60 | 5.60 |
| Crypto | 10.0 bp | 12.5 bp | 17.0 bp |

Any other symbol is INCOMPLETE until Manual costs are entered. [L4: the presets are estimates, not measurements]

**Micros cost more for the same exposure** (arithmetic on the presets, done here). Ten micros equal one E-mini in
exposure, and both share the same tick, so the cost ratio is the ratio of ticks:
- MES/ES = 3.46/2.46 = **1.41×**;
- MNQ/NQ = 6.14/3.65 = **1.68×**.

At the same stop in ATR, a micro's CRR is higher by the same factor. The FE2 cost horizon of a micro is 1.9-2.7× longer
than its parent's at BASE and 1.3-1.8× under STRESS (§15 B). [L4]

### F. Implementation
- M22 computes c every bar.
- Presets apply by `syminfo.root` **and** `syminfo.type == "futures"`: by root alone, the stock NYSE:CL got CL futures
  costs of 7.8-9.9% of price [E12 R10 pass 2; ARCH §11.1].
- Manual mode has four inputs, all defaulting to 0. It stays INCOMPLETE while c = 0 [ARCH R-75].

### G. Reliability
- The cost model is arithmetic on assumed inputs.
- Realised slippage was never measured: the project has no fills [KB22 §16; DL].
- The presets assume a one-lot market order at retail fee tiers. [L4]

### H. Failure
- **Spreads:** thin-session spreads are wider than the constant the model assumes, so Asia and THIN costs are
  understated [E12 B1 T1c].
- **Crypto fees:** the crypto preset's 5 bp taker fee per side fits perpetual-futures base tiers and understates spot
  base tiers (≈ 10 bp per side; unverified) [ARCH §11.1].
- **Impact:** at one lot it is not negligible on every root. By formula it is 0.25-1.57× the half-spread [MS2].

### I. Validation
- E12 T3d: the realised drag matches CRR (§8).
- Realised slippage calibration: RESEARCH-ONLY, because it needs fills [KB22 §15].

### J. APEX integration
**M22: INCLUDE-CORE** (cost model, presets labelled ESTIMATED, LOW/BASE/STRESS, Manual, INCOMPLETE state).
**REMOVED by R-106:** no cost model is built; the cost sizes above remain user-guide and research content.

### K. Sources
[ARCH §11.1, R-75]; [E12 A3, B1, C3, R10]; [atlas 17 cost presets]; [KB22 §7]; [MS2]; Perold (1988) [PR].

---

## 6. T5 · Fill realism on bars

### A. Concept
A bar shows four prices and no path. A bar ledger must decide three things:
- when an order can first fill;
- whether a touch fills a limit;
- which barrier traded first when both lie inside one bar. [L1]

### B. Foundation
- Bar-level fill rules of a broker emulator [DOC: Pine `concepts/strategies.md`, as recorded in KB22 §17].
- Limit-order adverse selection [PR: Glosten & Milgrom 1985; Handa & Schwartz 1996; Linnainmaa 2010, as recorded in
  KB22 §17].

### C. Mechanism
- A signal confirmed at a bar's close can be acted on at the next open at the earliest.
- A limit at a level fills only if trading goes through the level, or if the queue ahead of it clears.
- A filled limit is more likely to be a loser (adverse selection). [L2/L4]

### D. Mathematics
- **Entry:** FAST at O_{t+1}, BALANCED at O_{t+2}. An open at or beyond I or T is an invalid fill, skipped and counted
  [ARCH §12.8; R-44].
- **Stop:** filled on touch (low ≤ I for a BUY) at I, or at the open when the open gaps through.
- **Target:** needs high ≥ T + tick, then fills at T, or at the open on a gap.
- **Shared bar:** stop first.
- **Net R** = (s·(exit − fill) − c)/S. [L3]

### E. Data
| Convention | Measured effect | Tag |
|---|---|---|
| Next open instead of the signal close | mean ΔR −0.007 to +0.006; mean \|ΔR\| 0.030-0.056 (GC 1h 0.50, from session and roll gaps) | [study x1_tv_validation T4, via KB22 §2] |
| Touch fills a limit | stops exactly at the level on about 2.1/G of first returns: NQ 1m 5.4%, ES 1m 24.6%, 6E 1m 45% | [atlas 16 R4a-T5] |
| Stop first on a shared bar | −0.005 to −0.008 R at the placebo default geometry; up to −0.031 R at a = b = 1 on 1h | [X1; KB22 §4] |
| Shortest-path rule | 0.881-0.887 accurate on 1-minute paths | [atlas 16, via KB22 §14 #1] |
| Trailing stop graded on OHLC | +0.016 R (3.2 SE) on the assumed path, +0.001 R on the real 1-minute path | [study trade_mgmt B2; KB22 §13] |
| Unrounded bracket levels | bias 1m gross R by up to −0.037 R per trade | [KB21 R10 R1] |

[L2]

### F. Implementation
The O7 ledger, mirror and placebo all use these fills [ARCH §12.8]. Placebo levels are not tick-rounded [ARCH R-44].

### G. Reliability
The O7 rules are conservative for targets and stops, so they lean against the marker. The main exception is the
release-bar stop fill (T6). [L2]

### H. Failure
- Bar ledgers that fill on touch, or take target first, manufacture edge. The optimistic intrabar rule made 3 of 360
  cells positive, and 10 of 21 1m gross cells once levels were on the tick grid [KB21 §13].
- Trailing-stop grading on OHLC is an artefact [KB22 §13].

### I. Validation
- X1 extension to the real marker geometries: Phase 6, RESEARCH-ONLY [KB22 §15].
- R4A-X01, the out-of-period test of the 2.1/G law: not run [KB22 §5 I].

### J. APEX integration
- **M23:** next-open entry. **REMOVED by R-106.**
- **M21/M23:** O7 fills, INCLUDE-CORE (ARCH). **REMOVED by R-106** (no record is built).
- Limit fill-uncertainty note at G < 8: INCLUDE-OPTIONAL (M25) [KB22 §15]. Moot after R-106 (no plan is drawn).
- Trailing-stop grading and close-price fills: EXCLUDE.

### K. Sources
[KB22 §2-§5, §13-§15]; [atlas 16 R4a-T5]; [X1]; [ARCH §12.8, R-44]; [KB21 R10]; Glosten & Milgrom (1985), Handa &
Schwartz (1996), Linnainmaa (2010) [PR].

---

## 7. T6 · Stop execution: slippage, gaps and scheduled events

### A. Concept
A stop is a trigger, not a price. It fills at the first price available after the trigger. That price can be far
beyond the stop after a break or during a release. [L1]

### B. Foundation
- Stop-loss clustering and cascades [PR: Osler 2005, as recorded in KB22 §17].
- Price adjustment to scheduled news is largely complete within about 40 seconds, with the overshoot corrected in
  minutes 2-3 [PR: Ederington & Lee 1995, search-verified in KB22 §17].
- Order-book depth falls around announcements [PR: Scholtus, van Dijk & Frijns 2014, search-verified in KB22 §17].

### C. Mechanism
- **Across a break:** the reopen price reflects all news during the closure. A stop inside that range fills at the
  open.
- **On a release bar:** the price can pass through the stop between quotes.

The loss in R is unbounded in both cases. [L2]

### D. Mathematics
- **Break cost:** g_j = P_thr,j·E[excess_j]. The defaults are 0.02 R (daily halt), 0.15 × 1.5 R = 0.225 R (weekend or
  holiday) and 0.33 R (RTH-only overnight).
- **Survival weighting:** CRR′ = CRR + Σ N(k_j)·g_j, where N(k) is the zero-drift probability that neither barrier
  has been hit k bars after entry.
- **Loss readout:** L_real = 1 R + CRR + Σ N·g [ARCH §11.2].
- **Worked example:** with a = b = 2 ATR, a 1h position survives 24 bars with p ≈ 0.07. A weekend six bars after entry
  adds 0.139 R, which makes the plan POOR [ARCH §11.2 example]. [L4]

### E. Data
| Item | Value | Tag |
|---|---|---|
| 1m-ATR stops held across the CME weekend | worst −46.3 R; 28.2% of 103 trades lost > 2 R; all 48 trades with \|R\| > 5 spanned a break | [KB21 T2b, POST-HOC] |
| 1h net p01 | −1.02 to −1.15 R (CME); −1.28 to −1.52 R (BTC, a cost effect, not a gap effect) | [KB21 T1 H4, R10] |
| FOMC / NFP, 5m stop hit within 30 min | 69% / 68% of days (controls 28% / 45%); median overshoot 1.3-1.6 R (upper bound) | [E12 B4] |
| FOMC 14:00 bar range vs normal | GC 4.9×, ES 2.7×, CL 1.3× (n = 8) | [study asset_specific §0, via KB30 §11] |
| PD-level takes that are gap-throughs at the session open, ES/NQ 1H | 10% overall; 38% on Sunday opens | [study asset_specific §0, via KB30 §11] |

[L2]

### F. Implementation
- **Event list:** a manual `input.text_area`, one line per event ("YYYY-MM-DD HH:MM T", in America/New_York), empty by
  default.
- **Bad lines:** rejected and counted ("events: n read, m rejected").
- **Windows:** A-FOMC pre 5 / post 120 min; A pre 5 / post 45; B pre 2 / post 15.
- **Effect:** a tier-A window on the decision or entry bar makes the plan POOR; a tier-B window or a registered event
  inside the horizon makes it MARGINAL.
- **Empty or stale list:** "event risk unknown". It is disclosed on every marker and alert, and it does not block.
  The list is STALE iff every listed event is earlier than the bar's open [ARCH §11.3; R-30]. [L3]

### G. Reliability
- The g_j priors are regime-dependent (§4 G).
- Survival weighting is an untested design (P6-B1).
- Event effects are measured on FOMC and NFP only. CPI and other releases are not tested [KB22 §16]. [L2]

### H. Failure
- O7 fills a release-bar stop at I, which is optimistic. A registered event is blocked by permission instead. An
  unregistered one leaves the record optimistic [KB22 §14 #7].
- An empty list blocks nothing by design.
- Release dates shift: NFP moved three times in 2025-26 [atlas 17 event feature].

### I. Validation
P6-B1 (survival weighting against E12's realised gap losses); VP-D7; E12 C4/C5 fixtures.

### J. APEX integration
- **M14** (list, windows) and **M22** (CRR′, gap_R, L_real): INCLUDE-CORE. *R-106: M14 stays (class 13, the
  Detailed events row, the events subsystem); the M22 part is REMOVED.*
- **M25:** "stops can gap" note. **REMOVED by R-106** (no stop is drawn).
- **M24:** "event risk unknown" suffix.

### K. Sources
[KB21 T1, T2b]; [KB22 §6, §9-§10]; [E12 B0, B4, C4, C5]; [ARCH §11.2-§11.3, R-30]; [atlas 16 gap and event features];
Osler (2005), Ederington & Lee (1995), Scholtus et al. (2014) [PR].

---

## 8. T7 · The tradeability gate: CRR, CRR′, CMR, drag (and why TQ was withdrawn)

### A. Concept
Before a plan is worth showing, its cost must be small relative to its risk. Costs are known in advance; direction is
not. So this is the one judgement the engine can make honestly. [L3]

### B. Foundation
Under zero drift and optional stopping, the expected gross R of any bracket is 0, so the expected net R is −c/S
[ARCH §11.2; MATH §A3]. [L4, exact under the model]

### C. Mechanism
The drag per record is the cost in R. A gate on CRR blocks plans whose zero-edge loss is large. The break term adds
expected loss beyond the stop. That term is a tail-risk permission, not an expectation, because gaps through T offset
it on average [ARCH §11.2 RT_math pass 2]. [L4]

### D. Mathematics
- CRR = c/S.
- CRR′ = CRR + Σ N(k_j)·g_j.
- CRR′_fix = (c + S·Σ N·g)/(1.9·A_t), under fixed-contract sizing.
- drag_R = −CRR in the O7 unit. E12's unit R = S + c gives −CRR/(1 + CRR).
- CMR = c/EM_H, a readout only. CMR_H > 0.10 → MARGINAL.
- Bands: OK < 0.05, MARGINAL 0.05-0.10, POOR ≥ 0.10.
- State order: INCOMPLETE (no costs or no template) → POOR (tier-A window) → POOR (CRR′ ≥ 0.10) → INCOMPLETE (no
  stop in [0.5, 8] ATR) → MARGINAL → OK [ARCH §11.3]. [L3]

### E. Data
| Item | Value | Tag |
|---|---|---|
| Share of plans with CRR ≥ 0.10 at the structural stop | 51-80% (1m E-minis), 22-49% (5m), 10-27% (15m), 2-14% (1h) | [E12 T2] |
| Realised vs predicted drag, NQ 1m OOS by CRR quintile | −0.030…−0.266 vs −0.021…−0.278 R | [E12 B3, T3d] |
| TQ (the trade-quality score) | 0/25 cells pass; 14/25 significant the wrong way | [E12; KB22 §8] |
| Blanket "break in horizon → MARGINAL" rule | blocks every CME 1h marker at H ≥ 23 bars, and ≈ 65% of 15m bars | [ARCH §11.2] |
| Median structural stop / nearest target | ≈ 1.9 ATR (1.7-2.3) / 1.6-2.4 ATR | [E12 T2] |

[L2]

### F. Implementation
M22 computes the gate every engine bar (ARCH §11.2 cost note). Markers require OK in both modes. FAST's "keep POOR
with a warning" is overridden [ARCH §11.3; C-21].

### G. Reliability
- CRR tracks the realised drag (L2).
- Survival weighting is untested (P6-B1).
- The CMR bands of E12 C2 were tied to H = 12. At H = 60 they would be about 2.4× more lenient, so ARCH keeps CMR as a
  readout [ARCH §11.2; MATH AI-1].

### H. Failure
- **Stop definition:** E12's numbers are for its swing stop (most recent confirmed swing, p = 3). The engine uses the
  nearest opposite Active pool with 0.5 ≤ b ≤ 8, so its CRR distribution may differ [KB22 §14 #4].
- **TQ:** it rewarded the wrong plans (E12).

### I. Validation
E12 B3/T3d (done); P6-B1 (pending); the Phase 6 CRR distribution at the engine's own stops (pending).

### J. APEX integration
- **M22:** CRR, CRR′, CRR′_fix, gap_R, CMR_H and state, INCLUDE-CORE. **REMOVED by R-106.**
- **TQ:** EXCLUDE.
- **Good tradeability never raises a score** [ARCH §11.3].

### K. Sources
[ARCH §11.2-§11.3]; [E12 B3, C2, T2, T3d]; [KB22 §8, §14]; [MATH §A3, AI-1, AI-17].

---

## 9. T8 · Expected value, break-even and the edge a plan must have

### A. Concept
EV = p·W − (1 − p)·L − c. A win rate means nothing without the payoff ratio and the cost. [L3]

### B. Foundation
Elementary probability. The net break-even hit rate is BE = (1 + CRR)/(1 + D/S) = 1/(1 + RR_net) [ARCH §11.2;
atlas 17]. [L3]

### C. Mechanism
- A small target gives a high hit rate, and costs take a larger share of each small win.
- Without an edge, the hit rate sits at the geometric value BE0 = 1/(1 + RR), below the net break-even BE. [L4]

### D. Mathematics
- **Edge needed:** the hit-rate edge a plan needs over geometry is dp = BE − BE0 = CRR/(1 + RR). In R, the gross
  expectation it needs is CRR [FE2].
- **Worked example:** CRR = 0.03, RR_net = 0.81 → D/S = 0.864 → BE = 1.03/1.864 = 0.553 [ARCH §11.2].
- **Detectability:** detecting dp with a two-sided 5% test at 80% power needs at least
  n80 = (1.96 + 0.8416)²·BE0(1 − BE0)/dp² independent decided trades. This is a lower bound: overlap, time exits and
  clustering raise it [FE2]. [L4]

### E. Data
| Item | Value | Tag |
|---|---|---|
| Random-direction brackets, target ≤ 0.5 × stop | gross win rate 0.617-0.761; net EV negative in 36/36 cells (CI < 0 in both halves) | [KB21 T1] |
| Example: NQ 1m, 0.5/1.5 ATR | net win rate 0.735 vs BE 0.825; −0.123 R per trade; PF 0.59 | [KB21 §0 item 1] |
| dp at the E12 median plan, BASE | 1m 2.2-10.8 pp; 5m 1.0-4.8; 15m 0.6-2.6; 1h 0.27-1.60 (futures) | [FE2] |
| n80 at the median plan, BASE | 1m 168-3,973; 1h 7,659-262,598 | [FE2] |
| Cells where the +0.02 R BEATS margin covers the median CRR | 6/32 futures cells at BASE (NQ, MNQ, YM, CL 1h; GC 15m, 1h); 2/32 at STRESS (NQ 1h, GC 1h) | [FE2] |

[L2 for KB21 T1; L4 for FE2]

### F. Implementation
- **M22 → M25:** net R:R, BE (as a decimal), CRR and drag beside each plan.
- **v2's model EV** ("EV = invWin·RR − (1 − invWin)") is removed. It printed −0.62 to −0.97 R where the zero-drift
  truth is 0 [KB21 §13; LEDGER row 210].

### G. Reliability
- KB21 T1's negative-EV verdict is robust (36/36).
- Its pre-registered win-rate clause H1 failed in 7 one-minute cells, where the cost exceeded a 0.25-ATR target
  [KB21 §14 item 1].

### H. Failure
- Quoting a win rate alone. ARCH's L-WORDS lint forbids "win rate" outside the R-verdict builder [ARCH §7.3 L-WORDS;
  R-52].
- Reading a BEATS verdict as "profitable". BEATS compares gross R, so at most median cells it is compatible with a
  negative net expectation (§15 C).

### I. Validation
KB21 T1 (done). A pre-registered T1 re-run with tick-grid levels is proposed [KB21 §14 item 3].

### J. APEX integration
- **M22, M25:** BE, net R:R and drag, INCLUDE-CORE. **REMOVED by R-106.**
- **M21:** the verdict on gross R with the net line beside it [ARCH §12.8]. **REMOVED by R-106.**
- Win rate as a standalone readout: EXCLUDE.

### K. Sources
[KB21 §0, §3, §13-§14]; [atlas 17 R:R and break-even feature]; [ARCH §11.2, §12.8]; [FE2].

---

## 10. T9 · Position sizing, integer contracts and micros

### A. Concept
Size converts a stop in price into money at risk. Futures trade in whole contracts, and crypto in steps of
`mincontract`. [L1]

### B. Foundation
Fixed-fractional and fixed-dollar sizing; drawdown-controlled sizing [PR: Grossman & Zhou 1993, as recorded in KB21
§15]. [L4]

### C. Mechanism
- Sizing scales the outcome; it does not change its sign. A negative EV stays negative at any size.
- Drawdown-aware rules cap losses by shrinking the stake toward zero. [L4]

### D. Mathematics
- **Size:** q = floor((risk money)/((S + c)·pv), mincontract). The guard is S + c > 0, and the size is floored, never
  rounded up [atlas 17 sizing feature; KB21 §5].
- **Micros:** the same price series at 1/10 of pv. Their cost in ticks is higher (§5 E). [L3]

### E. Data
| Item | Value | Tag |
|---|---|---|
| E = −0.05 R per trade, R:R 2, 1,000 trades, fixed-fraction 1% | loses on 91.1% of paths, halves equity on 53.1% | [KB21 T2] |
| Same, R:R 0.5 | loses on 99.2% of paths | [KB21 T2] |
| Drawdown-aware and floor rules under negative EV | cap the drawdown at 25% / 20% by shrinking to a near-standstill (median final equity 0.79-0.88) | [KB21 T2-A] |
| Rounding one contract up | 1.2-8× the intended risk (MNQ with a 150-point stop 1.20%; GC with a 20-point stop 8.00%, at a 1% target) | [KB21 T0-0m] |
| Martingale sizing | 93.75% winning sessions, negative mean, 68% of accounts below the start after 300 sessions | [KB21 T2-C] |

[L2]

### F. Implementation
The risk panel is OFF by default and arithmetic only:
- size from the user's own inputs, with an integer floor and "below one contract";
- loss at the stop;
- deterministic loss-sequence arithmetic.

Every row carries COMPLETE / est. / INCOMPLETE. When the account currency differs from the symbol's, the panel is
INCOMPLETE: no currency conversion is done, because it would cost one of the 8 request slots [KB21 §12, §14 item 5].

### G. Reliability
The arithmetic is exact. Its usefulness depends on the user's inputs.

### H. Failure
- Rounding up to one contract.
- Margin-based leverage readouts invite over-sizing [KB23 §7 J].
- Micros look "safer", but each unit of exposure costs 1.41-1.68× more (§5 E).

### I. Validation
KB21 §12.7 red-team fixtures (exact).

### J. APEX integration
- **M22 compute, M25 display:** INCLUDE-OPTIONAL, OFF. **REMOVED by R-106** (the sizing basis goes with M22).
- Martingale and averaging-down options: EXCLUDE [KB21 §13].

### K. Sources
[KB21 §5, §12-§13]; [atlas 17 sizing]; [KB23 §2, §7]; Grossman & Zhou (1993) [PR].

---

## 11. T10 · Kelly, risk of ruin and drawdown

### A. Concept
- **Kelly** maximises long-run log growth for a known edge.
- **Risk of ruin** is the probability that equity hits a floor.
- **Drawdown** is the fall from a running peak. [L4]

### B. Foundation
- Kelly (1956) [PR, as recorded in KB21 §15].
- Good and bad properties of the Kelly criterion [academic chapter: MacLean, Thorp & Ziemba 2010/2011, as recorded
  in KB21 §15].
- The maximum drawdown of a Brownian motion [PR: Magdon-Ismail et al. 2004, re-opened by KB21 R10].
- Ruin bounds: the Lundberg/Cramér bound (textbook, unverified).

### C. Mechanism
- Kelly needs the true p and b. Estimation error enters quadratically into growth.
- Over-betting by 2× gives zero growth.
- The expected maximum drawdown grows with the square root of the sample. [L4]

### D. Mathematics
- Kelly fraction for a binary bet: f* = p − (1 − p)/b. It is 0 at the geometric win rate.
- At zero drift, E[MDD] = 2γσ√T with γ = √(π/8) [Magdon-Ismail et al. 2004, as checked in KB21 §7]. [L4]

### E. Data
| Item | Value | Tag |
|---|---|---|
| Oracle Kelly (p = 0.55, b = 1) | P(drawdown ≥ 50% within 1,000 trades) = 1.000 | [KB21 T0] |
| Plug-in Kelly from 50 trades | median growth 0; 29% of paths never bet; over-bets by > 2× on 20% | [KB21 T2-B] |
| Plug-in Kelly on zero-edge laws | bets on 44-51% of paths; ends below the start on 26-44% | [KB21 T2-B] |
| Ruin formulas | verified; their inputs cannot be known on a chart | [KB21 T0-0e/f] |

[L2 (simulation)]

### F. Implementation
None on the chart. The deterministic loss-sequence row ("n consecutive stops cost x") replaces ruin probability in
the OFF panel [KB21 §13].

### G. Reliability
The formulas are exact. The inputs (p, b, and their stability) are not available live: the engine has no calibrated
direction probability [ARCH §12.8 static-text tension].

### H. Failure
- Kelly on a backtest's win rate, which over-bets.
- Ruin quoted as a property of the chart instead of the trader.

### I. Validation
Offline only (Phase 6), with the estimation error included.

### J. APEX integration
Kelly, fractional Kelly, optimal f and ruin probability: **EXCLUDE** from the chart; RESEARCH-ONLY offline
[KB21 §13].

### K. Sources
[KB21 §6-§8, §13]; Kelly (1956), Grossman & Zhou (1993), Magdon-Ismail et al. (2004) [PR]; MacLean, Thorp & Ziemba
[academic chapter]; Vince "optimal f" [PH, unverified].

---

## 12. T11 · VaR, CVaR, fat tails and ratio statistics

### A. Concept
- **VaR_α** is a loss quantile; **CVaR/ES** is the mean loss beyond it.
- **Sharpe, Sortino and Calmar** relate return to dispersion or drawdown. [L4]

### B. Foundation
| Topic | Sources (class and verification as recorded in KB21 §15) |
|---|---|
| Coherence of expected shortfall | Acerbi & Tasche 2002 [PR] |
| VaR backtests | Kupiec 1995; Christoffersen 1998 [PR] |
| The 97.5% ES standard | Basel MAR33.3 [DOC] |
| Cornish-Fisher expansion | Maillard 2012 [PRE] |
| Sharpe-ratio statistics | Lo 2002 [PR, re-opened by KB21 R10] |

### C. Mechanism
Fat tails make normal VaR too small. Overlapping trades and wrong annualisation inflate ratios. [L2]

### D. Mathematics
Definitions as in KB21 §9-§10. They are not repeated here.

### E. Data
| Item | Value | Tag |
|---|---|---|
| Excess kurtosis of 1h log returns > 3 | 17/17 datasets (ES 105, CL 93, NQL 67) | [K4-T6; KB23 §9] |
| Normal 99% VaR breach rate (target 1%) | SPX 2.4-2.5%; BTC 2.1-2.2% | [KB21 T3] |
| Normal ES97.5 shortfall | under-predicts realised tail loss by 25-30% (SPX), 22-28% (BTC) | [KB21 T3] |
| Cornish-Fisher out of its domain | 95% VaR for a short BTC position breached on 11.4-11.9% of days | [KB21 T3b] |
| Overlapping trades | naive Sharpe inflated 3.63× (expected √12 = 3.46) | [KB21 T4] |
| Annualisation errors | 1m bars counted as a 6.5 h session on a 23 h market halve the ratio; 252 vs 365 days on crypto ×1.20 | [KB21 T4] |

[L2]

### F. Implementation
None on the chart. The strategy twin's tester report shows PF, Sharpe and Sortino [DOC: Pine `concepts/strategies.md`,
as recorded in atlas 17]. APEX does not quote them.

### G. Reliability
The definitions are exact. The estimates from one chart's ring of 300 are unstable: PF is unstable at n ≤ 100
[KB21 §13]. [L2]

### H. Failure
Normal VaR; Cornish-Fisher outside its domain; ratios computed on overlapping trades; the wrong period count.

### I. Validation
Offline only: Kupiec, Christoffersen, block bootstrap.

### J. APEX integration
VaR, CVaR, Sharpe, Sortino, Calmar, MDD, recovery factor and PF on the chart: **EXCLUDE**. Offline: RESEARCH-ONLY
with frequency, overlap, HAC and window rules [KB21 §13].

### K. Sources
[KB21 §9-§10, §13]; [KB23 §9]; Acerbi & Tasche, Kupiec, Christoffersen, Lo [PR]; Maillard [PRE]; Basel MAR33.3 [DOC];
Sharpe, Sortino & Price, Young, RiskMetrics, Cornish & Fisher [unverified, KB21 §15].

---

## 13. T12 · Correlated exposure

### A. Concept
Positions in correlated instruments are one position for risk. [L2]

### B. Foundation
Correlations rise in the tails [PR: Longin & Solnik 2001, as recorded in KB21 §15].

### C. Mechanism
- A shared factor (the US equity index) drives NQ, ES, YM and RTY.
- A stop on one usually means a stop on the others.

### D. Mathematics
n_eff = (Σw)²/ΣΣ w_i w_j ρ_ij [KB21 §11].

### E. Data
| Item | Value | Tag |
|---|---|---|
| NQ-ES 1h correlation | 0.96 | [KB21 T5] |
| Equity-index basket | n_eff 1.10 | [KB21 T5] |
| P(ES stopped \| NQ stopped), paired brackets | 89.5% [83.7, 93.5] | [KB21 T5] |

[L2]

### F. Implementation
None. Pine does not see the user's open positions.

### G. Reliability
High within the equity-index class.

### H. Failure
Treating four index markers as four bets.

### I. Validation
Not applicable on the chart.

### J. APEX integration
The readout is EXCLUDED. The user guide carries a note with n_eff [KB21 §13].

### K. Sources
[KB21 §11, T5]; Longin & Solnik (2001) [PR].

---

## 14. Note · Impact, implementation shortfall and latency

These topics are owned by Agent 02 (A-K form there) and KB22 §11-§12, so they are not repeated in A-K form here. The
futures-execution reading adds only three points:
- **Impact.** At one lot, square-root impact is 0.25-1.57× the half-spread on the eight preset roots [MS2]. The engine
  has no impact term; the documentation says "unknown", not "negligible" (§19 D12). [L4]
- **Latency.** At one bar it is invisible to a bar ledger, except on release bars. BALANCED adds a full bar of delay
  by design. Its cost in R at real geometries is not measured [KB22 §16]. [L2]
- **Implementation shortfall** (Perold 1988; Almgren & Chriss 2000/2001 [PR, search-verified in KB22 §17]) is the
  right accounting frame. O7's "fill vs decision close" already holds its delay part. Execution-schedule optimisation
  (Almgren-Chriss) is EXCLUDED from Pine [KB22 §15].

---

## 15. Cross-cutting synthesis

### A. The friction stack: one ledger of every bar-level convention

Sign: "−" lowers the measured R of a record relative to a real fill, and "+" raises it (flatters the record).

| # | Friction | Sign | Size per record | Modelled? | Owner | Evidence |
|---|---|---|---|---|---|---|
| 1 | Round-trip cost c (spread, fees, slippage) | − | CRR: 0.10-0.22 R on 1m index futures, 0.009-0.031 R on 1h (BASE, median plan) | yes, charged once | M22 | [E12 T2; FE2] L2 |
| 2 | Stop first on a shared bar | − | 0.005-0.008 R (default geometry); up to 0.031 R (a = b = 1, 1h) | yes (rule) | O7 | [X1] L2 |
| 3 | Target needs a one-tick trade-through | − | removes touch-only "wins"; about 2.1/G of first returns stop exactly at the level | yes (rule) | O7 | [atlas 16 R4a-T5] L2 |
| 4 | Next-open entry instead of the signal close | ± | mean −0.007 to +0.006 R; \|ΔR\| 0.030-0.056 | yes (rule) | M23 | [KB22 §2] L2 |
| 5 | BALANCED delay (one more bar) | ? | not measured | timing only | M23 | [KB22 §16] — |
| 6 | Release-bar stop filled at I | + | an overshoot of median 1.3-1.6 R on FOMC/NFP 5m stops is ignored (upper bound) | blocked by permission only when the event is listed | M14, M22 | [E12 B4; KB22 §14 #7] L2 |
| 7 | Scheduled-break gaps | − (tail) | weekend gap-through 13-16% per 1h position (2025-26); g = 0.225 R prior | permission (CRR′) and readout; gaps through T offset the expectation | M12, M22 | [E12 B0, C5; ARCH §11.2] L2/L4 |
| 8 | Unrounded levels in simulators | − | up to 0.037 R gross on 1m | O7 placebo levels are not rounded; marker levels come from prices on the grid | Phase 6 | [KB21 R10] L2 |
| 9 | Market impact at one lot | − | 0.25-1.57× the half-spread by formula | no | — | [MS2] L4 |
| 10 | Latency, alert delay, partial fills | − | not measured | no | — | [KB22 §12] — |
| 11 | Integer contracts | ± money | rounding up gives 1.2-8× the intended risk | panel floors | M22 (OFF) | [KB21 T0-0m] L2 |
| 12 | **Roll on an unadjusted chart** | ± (long +, short −) | ±1.1 to ±2.9 R on 1h and ±1.2 to ±1.7 R on 15m per record open across it; ±6 to ±15 R on 1m | **no**: GAP (1m-5m only) blocks later markers but does not cut open records | M01 | **[FE1]** L2 |
| 13 | Interleaved contract bars at a roll | − | false stops (13 RTY and 3 YM bars in March 2026) | no | M01 (A-34) | [E12 D1] L1 |

**Reading.**
- Items 1-4 are modelled and conservative or neutral. They are why ARCH says the O7 ledger "replaces D3's strict
  trade-through stop and close-based entry, which flattered the live record".
- Items 9-10 are small per record but unmodelled. The documentation must call them "unknown".
- Items 6, 12 and 13 are rare but large, and the engine cannot see them unless the user acts: by listing events, by
  choosing a back-adjusted chart, or by avoiding roll weeks.

The engine is right to treat those three through permissions and disclosures rather than adjustments. But the user
guide must name all three, together, as the conditions under which the live record is optimistic or noisy.

### B. The cost horizon: where costs stop dominating

**Model.** CRR = c/S, with S ∝ ATR ∝ minutes^0.548. So at a fixed stop in ATR, CRR ∝ minutes^−0.548. The local
exponents measured on the E12 medians are −0.49 to −0.62 on most cells, with a range of −0.34 to −0.67 [FE2]. [L2]

**Bar length (minutes) at which the median plan crosses each band** [FE2]:

| Root | BASE < 0.10 | BASE < 0.05 | STRESS < 0.10 | STRESS < 0.05 |
|---|---|---|---|---|
| NQ | 1.0 | 3.8 | 3.6 | 12.7 |
| MNQ | 2.7 | 9.7 | 6.3 | 20.5 |
| ES | 2.4 | 9.0 | 10.8 | 54.6 |
| MES | 4.9 | 16.8 | 14.4 | > 60 |
| YM | 1.7 | 5.9 | 5.7 | 18.9 |
| RTY | 2.5 | 8.8 | 8.5 | 34.9 |
| GC | < 1 | < 1 | 1.0 | 3.8 |
| CL | 2.3 | 8.8 | 10.1 | 32.0 |
| BTC | 51.7 | > 60 | > 60 | > 60 |

[L4: log-log interpolation between the 1/5/15/60-minute cells; the periods differ by cell (E12 A2)]

**Consequences.**
- On 1m index futures the median plan is POOR or MARGINAL by construction. Markers there come only from plans with
  unusually wide stops.
- At BASE, the median plan is OK on 5m only for NQ and GC (ES, YM, RTY and CL are MARGINAL at 0.055-0.071; MNQ 0.073
  and MES 0.099 are MARGINAL too). On 15m it is OK for every futures root except MES (0.052); BTC is POOR there
  (0.153). Under STRESS, only NQ and GC are OK on 15m.
- Micros need 1.9-2.7× the bar length of their parent at BASE, and 1.3-1.8× under STRESS.
- BTC at the preset's 12.5 bp is a 1h instrument.

This matches E12's POOR shares (§8 E). It also explains why the engine's markers will be rare on 1m without any
directional reason: a 1m chart will look "quiet". The user guide should say that this comes from costs, not from
the market.

### C. The gate and the verdict measure different things

**What the arithmetic shows** [ARCH §11.3, §12.8; FE2] [L4]:
1. **The gate** asks whether the zero-edge loss is small: CRR′ < 0.05.
2. **The verdict** asks whether the markers select better than random entries under the same permissions, on gross R,
   with a ±0.02 R margin.
3. **A positive net expectation** needs a gross edge above CRR.
4. **When BEATS implies a positive net expectation.** BEATS guarantees (in the CS sense) that the marker's gross edge
   over the placebo exceeds 0.02 R. Under random direction, the placebo's gross expectation is 0. So BEATS implies a
   positive net expectation only where the markers' CRR ≤ 0.02.
5. **How often that holds.** At the median E12 plan this holds in 6 of 32 futures cells at BASE, all on 15m-1h.
   Under STRESS it holds in 2 (NQ 1h and GC 1h).
6. **What edge break-even needs.** In hit-rate terms, the plan must beat geometry by dp = CRR/(1 + RR): 0.3-1.6
   percentage points on 1h. Detecting that needs at least 7,700-263,000 independent decided trades.
7. **The ring cannot resolve it.** A chart's ring of 300 records cannot detect a break-even edge on any cell. This is
   consistent with ARCH's power statement that P6-M1 "protects only against harm ≳ 0.1 R" [ARCH M-9].

**Reading.**
- ARCH already makes the verdict gross on purpose, to remove the cost-mix bias, and already requires the user guide
  to say that BEATS "speaks about selection before costs" [ARCH §12.8; RT_math second pass, item 10].
- This document supplies the numbers behind that sentence.
- A BEATS on 1m-5m charts, if it ever appears, says nothing about profitability: the median plan there needs a gross
  edge of 0.04-0.22 R (GC 5m excepted, 0.020), which is 2-11× the margin.

### D. The roll artefact in the ledgers (FE1 applied to §12.8)

**Size.**
- O7 does not cut records at data holes [ARCH §12.8], and GAP only stops markers for the next H bars [ARCH §12.2].
  A record open across a roll therefore books it at the open as a gap exit, whether or not GAP fires: ±1.1 to
  ±2.9 R on 1h [FE1].
- The placebo opens at most one record per H bars, and each closes by its time exit, so at most one placebo record
  spans any given bar.
- A ring of 300 placebo records at H = 60 on 1h covers at least 18,000 bars, about 12 quarterly rolls at about 115
  bars per week. At most 12 placebo records can therefore carry the artefact.
- The placebo's direction is pseudo-random. Twelve random ±1.65 R terms (about the median 1h artefact: 1.63 R over the
  12 undetected roll bars beyond the stop, 1.71 R over all 17 beyond it) give a standard deviation of
  1.65·√12/300 ≈ 0.019 R (0.019-0.020 R for that range) on the ledger mean. That is an upper bound, and it is close
  to the ±0.02 R verdict margin.
- Most records exit long before H (median exits are well under H at 2-ATR barriers), so the real count is a fraction
  of 12. [L4: bound derived here; the realised count is unknown, §20 item 8]

**Effect.**
- The artefact adds noise, not bias, to the placebo.
- For markers it adds a bias only if their direction mix at roll bars is unbalanced.
- On a back-adjusted chart it disappears.

The cone rings keep GAP windows. On unadjusted charts each roll therefore enters up to H windows per horizon k as a
+2-5 ATR move. E1 was tested with roll gaps of 3.5-8 ATR inside [ARCH M-3], so the tested coverage already includes
them. A back-adjusted chart makes the live sample slightly *cleaner* than the tested one. That direction is benign for
the rings, and its size is not measured (§20).

---

## 16. Check FE1: rolls on an unadjusted chart against the engine's GAP flag

**Question.** The engine's only roll defence is GAP (|O_t − C_{t−1}| > 4·A_{t−1}) [MATH F-06; ARCH N3]. On which chart
timeframes does an unadjusted roll escape it while still being larger than a typical stop?

**Method.**
- **Switches:** every confirmed switch in the loader's roll table, on unadjusted files with `clean=True`.
  - ES, NQ, MES, MNQ and MYM have four switches (2025-05 to 2026-03).
  - M2K has three; its September 2025 switch is missing from the table.
  - YM and RTY have one (2026-03-15).
  - 1m-15m files start 2026-01-20, so only the March 2026 switches are measurable there.
- **Measured at each switch bar:**
  - J/A: the raw open jump in units of the chart's ATR14 at the previous bar;
  - D/A: the reference roll size;
  - whether GAP fires;
  - whether the switch falls at the bar's open or inside the bar.
- **O7 effect** at the E12 median geometry (b = 1.9, a = 2.0):
  - open gap: a short loses (J/A)/b R and a long gains it, filled at the open;
  - intrabar switch: −1 R or +1.05 R when D/A > b.
- **Context:** the percentile of |J|/A among weekend-reopen bars of the same file.

**Command** (from the repository root; needs the project's Python environment with numpy and pandas and the data lab
of DATA_CATALOG §2):
`python -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/fe1_roll_gap_blindspot.py > apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/fe1_roll_gap_blindspot.out.txt`
(about 5 s on the writer's run; about 40 s in the verification re-run, which reproduced the output byte for byte).
Output: `checks/fe1_roll_gap_blindspot.out.txt`. *R-106: no O7 record is built, so the per-record R effects below are
historical; the roll jump still enters the chart's ATR14 and every price distance on an unadjusted chart (by
construction, L4), so the back-adjusted-chart requirement of §18 stands.*

**Results** (all root-switch cells) [L2]:

| TF | n | Median J/A (range) | GAP fires | Beyond b | Undetected and beyond b | Weekend-gap percentile, median |
|---|---|---|---|---|---|---|
| 1m | 7 | +20.31 (+11.47 to +28.18) | 7/7 | 7/7 | 0/7 | 58 |
| 5m | 7 | +6.75 (+3.51 to +8.06) | 6/7 | 7/7 | 1/7 | 67 |
| 15m | 7 | +2.80 (+1.39 to +3.29) | 0/7 | 6/7 | **6/7** | 58 |
| 1h | 25 | +3.03 (+0.49 to +5.43) | 5/25 | 17/25 | **12/25** | 89 |
| 4h | 25 | +0.79 (−0.02 to +2.57) | 0/25 | 5/25 | 5/25 (4 intrabar) | 74 |
| 1D | 25 | +0.36 (−0.01 to +0.78) | 0/25 | 0/25 | 0/25 | 76 |

The four E-mini parents alone (ES, NQ, YM, RTY), undetected and beyond b: 15m 3/4, 1h 4/10, 4h 2/10.

**Examples** (O7 artefact per record):
- NQ 1h 2025-06-08 22:00 UTC (the Sunday reopen): J/A +3.24, GAP silent → short −1.71 R, long +1.71 R.
- ES 1h 2025-12-14: J/A +3.10, silent → ±1.63 R.
- YM 1m 2026-03-15: J/A +28.18, GAP fires → ±14.83 R.
- ES, NQ, MES and MNQ 4h 2025-09-01 00:00 UTC (20:00 ET, inside the 18:00-22:00 ET bin): the jump is in the bar's
  range (D/A 2.20-2.57). It is invisible to any open-gap rule and decides an O7 record at −1 R or +1.05 R.

**Interpretation.**
1. **The 4·A rule works where A is small against the step.** On 1m-5m a roll is 3.5-28 ATR, so GAP catches it, except
   RTY 5m (3.51). Catching it stops new markers for H bars; it does not cut records already open, which book the
   jump in full (±3 to ±15 R).
2. **It fails where A is comparable to the step.** On 15m-1h a roll is mostly 2-5 ATR, below 4 but above a median stop.
   These are exactly the timeframes where the median plan is OK on cost (§15 B), so they are the ones that produce
   markers.
3. **A roll bar is not obviously odd.** On 1h it sits at about the 89th percentile of weekend gaps, so it looks like a
   large weekend gap rather than a data defect.
4. **Coincident moves change the verdict.** Whether a roll exceeds b depends on the genuine move at the switch. At the
   2026-03-15 switch, a −0.54 to −0.60 ATR weekend move partly cancelled the roll on 1h (J/A 1.26-1.77 against D/A
   1.80-2.32).
5. **On 4h** most switches fall inside a bar. An open-gap detector cannot work there at any threshold.

**Limits.**
- 1m-15m have one switch per root.
- The data are E-mini and micro index futures only (CL's −1.50 step is mixed with a weekend move; GC is excluded).
- The O7 effect assumes a record open across the switch at the median geometry. How many records do that is not
  measured.
- The research tests themselves are not affected: E12 excluded roll-guard bars [E12 A6], and E17 cut segments at
  rolls [ARCH M-3].

---

## 17. Check FE2: cost horizon, break-even edge and detectability

**Question.** At the E12 median plan of each instrument and timeframe:
- what are CRR, the net break-even hit rate and the hit-rate edge needed to pay the cost?
- how many trades are needed to detect that edge?
- does the +0.02 R BEATS margin cover the cost?
- at which bar length does the median plan leave POOR and reach OK?

**Method.** Arithmetic only.
- **Input:** E12 T2 is parsed from `E12_tradeability.md` §B2, so nothing is hand-transcribed: S_p50 in ticks and
  RR_gross p50.
- **Costs:** the BASE and STRESS presets of ARCH §11.1 / E12 C3. BTC STRESS = E12 CRR p50 × 17/12.5.
- **Per cell:**
  - BE0 = 1/(1 + RR);
  - BE = (1 + CRR)/(1 + RR);
  - dp = CRR/(1 + RR);
  - n80 = (1.96 + 0.8416)²·BE0(1 − BE0)/dp².
- **Cost horizon:** log-log interpolation between the 1, 5, 15 and 60-minute cells.
- **Parse check:** c/S_p50 against E12's own CRR p50: maximum difference 0.0006 over 32 futures cells.

**Command:**
`python3 -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/fe2_cost_horizon.py > apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/fe2_cost_horizon.out.txt`
(standard library only). Output: `checks/fe2_cost_horizon.out.txt`.

**Results** (BASE, selected rows; the full 36-row table is in the output) [L4]:

| Cell | S_p50 (ticks) | RR | CRR | BE0 | BE | dp (pp) | n80 | +0.02 R covers CRR? |
|---|---|---|---|---|---|---|---|---|
| NQ 1m | 36.0 | 1.15 | 0.101 | 0.465 | 0.512 | 4.72 | 878 | no |
| NQ 1h | 395.6 | 0.92 | 0.009 | 0.521 | 0.526 | 0.48 | 84,825 | yes |
| MNQ 1h | 395.6 | 0.92 | 0.016 | 0.521 | 0.529 | 0.81 | 29,976 | yes |
| ES 5m | 35.0 | 1.08 | 0.070 | 0.481 | 0.515 | 3.38 | 1,716 | no |
| ES 1h | 113.3 | 0.91 | 0.022 | 0.524 | 0.535 | 1.14 | 15,151 | no |
| MES 1h | 113.3 | 0.91 | 0.031 | 0.524 | 0.540 | 1.60 | 7,659 | no |
| GC 1h | 613.8 | 0.87 | 0.005 | 0.535 | 0.537 | 0.27 | 262,598 | yes |
| CL 15m | 69.8 | 1.00 | 0.037 | 0.500 | 0.519 | 1.86 | 5,657 | no |
| BTC 1h | 131.7 | 0.95 | 0.095 | 0.513 | 0.562 | 4.87 | 826 | no |

The cost-horizon table is in §15 B.

**Interpretation.**
- The timeframe law carries over to cost: CRR falls as minutes^−0.55, within the measured −0.49 to −0.62 on most
  intervals.
- **ES/MES 1h:** the exponents are −0.39, because the 1h cells come from a different vendor period (C1H against C1M).
  The ES and MES horizons beyond 15 minutes are therefore less certain.
- **Bound:** n80 is a lower bound (independent trades, a known BE0).

**Limits.**
- The cells are medians; plans in the tail of the stop distribution differ.
- The geometry is E12's swing stop, not the engine's nearest-pool stop (§8 H).
- The periods differ by cell (E12 A2).

---

## 18. Decisions for APEX

| Item | Decision | Module | Evidence |
|---|---|---|---|
| ATR units, tick floor, G regime; no fixed point or percent constants | INCLUDE-CORE | M02 | [K4-T1, T2] L2 |
| Measured timeframe exponent (b ≈ 0.55) for cross-TF scaling | INCLUDE-CORE (owned by Agent 06 / M09, M13) | M09, M13 | [K4-T1] L2 |
| GAP (> 4·A) and HOLE (> 4 h unscheduled) as the integrity flags | INCLUDE-CORE (as built) | M01 | [MATH F-06; ARCH R-60, R-77] L3 |
| "Use a back-adjusted continuous chart" on every intraday futures chart: a stated requirement in the user guide and the futures quick-start, beside N3 (R-106: N3 goes with M23, so the user guide carries it alone). On 15m-4h GAP misses most rolls; on every timeframe records already open book the jump. On 1D the effect is small (J/A ≤ 0.78) | INCLUDE-CORE (documentation) | user guide; N3 text (**REMOVED by R-106**) | **[FE1]** L2 |
| Roll detector via a back-adjusted twin request (rollJ = Δ(close − cAdj)), roll-bar suppression, ledger exclusion | RESEARCH-ONLY (ARCH: not built; costs a request slot; live rolls appear only after a reload) | M01 (future) | [KB23 §5 F; FE1] L2 |
| Interleave detector (one bar late) | RESEARCH-ONLY (ARCH A-34) | M01 | [E12 D1; ARCH A-34] L1 |
| Expiry and settlement notice on non-continuous symbols | INCLUDE-OPTIONAL | M02/M25 | [KB23 §12] L1 |
| Basis and term structure as features | RESEARCH-ONLY | — | [KB23 §0] L2 |
| Margin or leverage readout | EXCLUDE | — | [KB23 §7] L1 |
| Home-zone session templates, break plan, THIN (CME only) | INCLUDE-CORE (R-106: break plan and THIN feed only the Debug rows FX_BRK and FX_THINW) | M12 | [E8 H2c-d; REG SES-03] L2 |
| Holiday and early-close prediction | not in v1 (flagged afterwards) | M01, M12 | [ARCH R-60] L3 |
| Cost model, presets (ESTIMATED), LOW/BASE/STRESS, Manual, INCOMPLETE | INCLUDE-CORE; **REMOVED by R-106** | M22 | [E12 C3; ARCH §11.1] L4 |
| CRR, CRR′, CRR′_fix, gap_R, CMR_H; the bands; the state order | INCLUDE-CORE; **REMOVED by R-106** | M22 | [E12 B3, T3d] L2; survival weighting L4 (P6-B1) |
| TQ | EXCLUDE | — | [E12] L2 |
| Next-open entry; O7 fills (touch stop at I, one-tick target, gap fills at the open, stop first) | INCLUDE-CORE; **REMOVED by R-106** | M23, M21 | [X1; atlas 16 R4a-T5; ARCH §12.8] L2 |
| Event list (manual, empty default, parse count, EMPTY/STALE → "event risk unknown") | INCLUDE-CORE (R-106: the M22 part is REMOVED; M14 and M24 stay) | M14, M22, M24 | [E12 B4, C4; ARCH R-30] L2 |
| User-guide paragraph "when the live record is optimistic or noisy": unlisted releases, unadjusted rolls, roll-week interleaving | INCLUDE-CORE (documentation); R-106: moot for records (none is built), the roll part stands as chart advice | user guide | §15 A, [FE1], [E12 B4, D1] L2 |
| User-guide numbers for "BEATS is about selection before costs": the CRR ≤ 0.02 condition and the 1m-5m reading | INCLUDE-CORE (documentation); **REMOVED by R-106** (no verdict) | user guide (ARCH RT_math second pass, item 10) | **[FE2]** L4 |
| User-guide note "markers are rare on 1m because of costs" with the cost-horizon table | INCLUDE-OPTIONAL (documentation); **REMOVED by R-106** (no markers) | user guide | **[FE2]** L4 |
| Net R:R, BE, CRR and drag beside each plan | INCLUDE-CORE; **REMOVED by R-106** | M22 → M25 | [KB21 T1] L2 |
| Risk panel (sizing arithmetic, integer floor, loss at the stop, loss sequence), OFF | INCLUDE-OPTIONAL; **REMOVED by R-106** | M22, M25 | [KB21 T0-0m, §12] L2 |
| Kelly, ruin, VaR/CVaR, Sharpe-type ratios, MDD, PF, win rate on the chart | EXCLUDE (RESEARCH-ONLY offline) | — | [KB21 T0-T4] L2/L4 |
| Correlated-exposure readout | EXCLUDE (user-guide note with n_eff) | — | [KB21 T5] L2 |
| Impact term; Almgren-Chriss in Pine | EXCLUDE; documentation says "unknown" | — | [MS2; KB22 §15] L4 |
| Realised slippage calibration; X1 at real geometries; stop-size-dependent break prior | RESEARCH-ONLY (Phase 6) | — | [KB22 §15-§16] |

---

## 19. Disagreements

The architecture governs the engine. Each row states both readings openly.

| # | Topic | Other reading | Engine reading (governs) | Comment from this role |
|---|---|---|---|---|
| D1 | **Roll handling** | KB23 §5 J and §12: the roll handler is INCLUDE-CORE in M01, with ledger exclusion; atlas 01 specifies a back-adjusted twin request; E12 C4 rule 8: a roll bar or interleaved bar inside the horizon makes the plan's numbers INCOMPLETE | No roll detector in v1. A roll counts only as a GAP when it opens beyond 4·A. "Pine exposes no historical roll marker" [ARCH §12.2 Q·Data, §12.3 N3; MATH F-06; P-15; A-34] | ARCH's sentence is true of `syminfo` but not of the twin-request difference, which does mark historical rolls on CME continuous symbols [KB23 §5 F]. FE1 measures the residual ARCH accepted: on 15m-1h most rolls escape GAP and exceed the median stop, and on every timeframe records open across a roll book it. ARCH governs; the remedy is documentation (§18) plus a RESEARCH-ONLY detector |
| D2 | Same-bar rule | atlas 16: shortest path, INCLUDE-CORE (0.881-0.887 accurate) | Stop first, for comparability with E17 T6 [ARCH §12.8] | Cost 0.005-0.031 R [X1]; conservative |
| D3 | Zero-edge drag unit | E12: −CRR/(1 + CRR) (R = S + c) | −CRR (R = S) [ARCH §11.2; MATH AI-17] | 0.017 R apart at CRR 0.14; quote the unit with every drag |
| D4 | FAST and POOR | LEDGER C-21 "FAST keeps POOR with a warning"; D3: FAST accepts MARGINAL | Markers require OK in both modes [ARCH §11.3] | Fewer FAST markers |
| D5 | Structural stop | E12: the most recent confirmed swing (p = 3) minus a buffer | The nearest opposite Active pool, 0.5 ≤ b ≤ 8 ATR; none → INCOMPLETE [ARCH §11.1] | E12's POOR shares and FE2's numbers use E12's stop. The engine's own distribution is a Phase 6 measurement |
| D6 | Event-list staleness | atlas 17: "last entry older than 45 days" (LIST_STALE) | STALE iff every listed event is earlier than the bar's open (E12 C4's rule) [ARCH R-30] | Resolved in ARCH; atlas 17 open question 8 is closed |
| D7 | Malformed event lines | E12 sketch: unknown tier read as A, bad lines skipped silently | Rejected and counted; the parse count is shown [ARCH §11.3] | — |
| D8 | Break prior | atlas 16 R10: the prior read at the plan's stop size; per-chart learning with 100 gaps per class | Fixed g_j per class × survival N(k_j) [ARCH §11.2] | 5m weekend holds may be under-penalised; P6-B1 |
| D9 | Thin-session multiplier | atlas 16: m = 1.5 including FX rollover; atlas 02 §3.7: m = 2 at opens and roll windows | m = 1.5, 16:00-18:00 ET, CME futures only [REG SES-03] | BTC and FX carry no multiplier; Asia costs are understated [E12 B1 T1c] |
| D10 | Breaks inside the horizon | ledger 3.12 / D1 / D3: a blanket MARGINAL | Survival-weighted CRR′ | The blanket rule blocks every CME 1h marker at H ≥ 23 |
| D11 | CMR bands | E12 C2: OK < 0.07, MARGINAL 0.07-0.135, POOR ≥ 0.135 | CMR is a readout; CRR′_fix uses the CRR bands; CMR_H > 0.10 → MARGINAL | E12's bands at H = 60 would be ≈ 2.4× more lenient |
| D12 | Impact at retail size | atlas 16, KB21 §4: "assumed negligible" | Not modelled | The documentation must say "unknown" (0.25-1.57× the half-spread by formula) [MS2] |
| D13 | Win rate and PF in the M21 debug panel | atlas 17 (R10): INCLUDE-OPTIONAL | KB21 §14 item 2, LEDGER row 210 and ARCH's L-WORDS lint: "win rate" only inside the R-verdict builder [ARCH §7.3 L-WORDS; R-52] | Effectively resolved as EXCLUDE by the lint; this role agrees (§9 H) |
| D14 | Session definitions | v2 and E3/E12 analysis buckets in fixed ET | Home-zone templates; THIN 16:00-18:00 ET [KB30 §15 D1] | E12's per-session costs (§4 E) are on its own ET buckets, not on the engine's sessions |
| D15 | CL roll size | KB23 headline lists CL −1.50 (−228 bp) | Not used by the engine | A raw reopen jump that mixes the roll with a 50 h weekend move; usable for sign only (KB23 R10). It is not a roll measurement |

There is no disagreement on a fundamental definition beyond D1-D3. Each of those is stated, and the engine reading
governs. *R-106: D2-D5, D8, D10, D11 and D13 concern removed parts (O7, drag, markers, the structural stop, break
priors, CRR′, CMR bands, the verdict panel) and are now history; D1, D6, D7, D9 (as a cost fact), D12, D14 and D15
keep their content for the user guide and research.*

---

## 20. What remains unknown

1. **Realised slippage** per root and session: there are no fills in the project [KB22 §16]. The presets are
   estimates.
2. **The cost of BALANCED's extra bar of delay**, in R at real geometries.
3. **Stop-first bias at the engine's own marker geometries.** X1 covers two fixed geometries only.
4. **Event effects beyond FOMC and NFP** (CPI, tier-1 others). E12 tested FOMC and NFP only.
5. **Stability of the break priors.** The weekend gap-through rate moved from 1 in 101 weekends (2023-24) to 24-30%
   (2025-26). Survival weighting (P6-B1) is untested.
6. **Holidays and early closes.** Not predicted. A 4.0 h CME holiday halt is not a HOLE [ARCH R-60].
7. **One-lot impact and micro book depth.** Formula only [MS2]; no depth data.
8. **How many O7 records actually span a roll** on an unadjusted chart (moot after R-106: no record is built). FE1
   gives the size per record, and §15 D gives an upper bound on the placebo's noise (≈ 0.019 R). The realised count needs an O7 run on unadjusted against
   back-adjusted data.
9. **TradingView behaviour of a twin-request roll detector:** its history, its live behaviour after a roll without a
   reload, and its request-slot cost. NOT RUN.
10. **The engine's CRR distribution** at its nearest-pool stops, which may differ from E12's swing stops (D5).
11. **Currency conversion** for non-USD symbols. The panel is INCOMPLETE on a mismatch [KB21 §14 item 5].
12. **FX and equity templates and costs.** No data [KB30 §17].
13. **CME price limits and protection ranges** as seen on the chart. None were observed in the data [K4-T6].
14. **Spot vs perpetual crypto fee tiers.** The 12.5 bp preset fits perpetual base tiers; the spot figure is
    unverified [ARCH §11.1].
15. **Whether the cone rings on back-adjusted charts** cover slightly differently from E1's tested sample, which had
    roll gaps inside [ARCH M-3]. The direction is benign; the size is unmeasured.
16. **Intraday VaR.** KB21 T3 covers daily horizons only.

---

## 21. Checks run

| Check | Command (from the repository root) | Output | Result |
|---|---|---|---|
| FE1 roll blind spot | `python -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/fe1_roll_gap_blindspot.py` (project environment with numpy and pandas; data lab per DATA_CATALOG §2) | `checks/fe1_roll_gap_blindspot.out.txt` | §16 |
| FE2 cost horizon and break-even edge | `python3 -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/fe2_cost_horizon.py` (standard library) | `checks/fe2_cost_horizon.out.txt` | §17; parse check 0.0006 |

All other numbers are quoted from the tagged sources. No test was re-run for this document except FE1 and FE2.

---

## 22. Sources

**Peer-reviewed [PR]** (verification as recorded in the cited KB):
- Perold, A. F. (1988). The implementation shortfall: paper versus reality. *Journal of Portfolio Management*.
  [search-verified, KB22 §17]
- Almgren, R. & Chriss, N. (2000/2001). Optimal execution of portfolio transactions. *Journal of Risk* 3(2), 5-39.
  [search-verified, KB22 §17]
- Glosten, L. R. & Milgrom, P. R. (1985). *Journal of Financial Economics* 14(1), 71-100. [search-verified, KB22 §17]
- Handa, P. & Schwartz, R. (1996), *Journal of Finance* 51(5); Linnainmaa, J. (2010), *Journal of Finance* 65(4).
  [study-verified via abstracts, KB22 §17]
- Osler, C. (2005). Stop-loss orders and price cascades in currency markets. *Journal of International Money and
  Finance*. [study-verified, KB22 §17]
- Ederington, L. & Lee, J. H. (1995). The short-run dynamics of the price adjustment to new information. *JFQA* 30(1),
  117-134. [search-verified, abstract level, KB22 §17]
- Scholtus, M., van Dijk, D. & Frijns, B. (2014). Speed, algorithmic trading, and market quality around
  macroeconomic news announcements. *Journal of Banking & Finance* 38, 89-105. [search-verified, abstract level,
  KB22 §17]
- Kelly, J. L. (1956). A new interpretation of information rate. *Bell System Technical Journal* 35(4).
  [KB21 §15]
- Grossman, S. J. & Zhou, Z. (1993). Optimal investment strategies for controlling drawdowns. *Mathematical Finance*
  3(3), 241-276. [KB21 §15]
- Magdon-Ismail, M., Atiya, A., Pratap, A. & Abu-Mostafa, Y. (2004). On the maximum drawdown of a Brownian motion.
  *Journal of Applied Probability* 41(1). [re-opened by KB21 R10]
- Lo, A. W. (2002). The statistics of Sharpe ratios. *Financial Analysts Journal* 58(4), 36-52. [re-opened by
  KB21 R10]
- Kupiec, P. (1995), *Journal of Derivatives* 3(2), 73-84 (doi:10.3905/jod.1995.407942; publisher page opened
  2026-12-17 by the CR-6 pass); Christoffersen, P. F. (1998), *International Economic Review* 39(4), 841-862. [KB21 §15]
- Acerbi, C. & Tasche, D. (2002). On the coherence of expected shortfall. *Journal of Banking & Finance* 26(7),
  1487-1503. [KB21 §15]
- Longin, F. & Solnik, B. (2001). Extreme correlation of international equity markets. *Journal of Finance* 56(2),
  649-676. [KB21 §15]
- Gorton, G. & Rouwenhorst, K. G. (2006). Facts and fantasies about commodity futures. *Financial Analysts Journal*
  62(2), 47-68. [search summary, KB23 §15]

**Preprint or working paper [PRE]:**
- Maillard, D. (2012). A user's guide to the Cornish Fisher expansion. SSRN 1997178. [KB21 §15]

**Academic chapter:**
- MacLean, L. C., Thorp, E. O. & Ziemba, W. T. Good and bad properties of the Kelly criterion. In *The Kelly Capital
  Growth Investment Criterion* (World Scientific, 2011), ch. 39. [KB21 §15, R10]

**Official documentation [DOC]:**
- CME contract specification pages for ES, MES, NQ, MNQ, YM, RTY, GC, SI and CL. [verified by atlas 01, as recorded
  in KB23 §15]
- CME trading-hours and holiday calendars. [via KB23 §8, KB30 §11]
- Basel Committee, Basel Framework MAR33.3 (ES at 97.5%). [re-opened by KB21 R10]
- TradingView Pine Script v6 reference and user manual (local mirror):
  - `reference/syminfo.md`, `reference/ticker.md`;
  - `reference/session.md`, `concepts/sessions.md`;
  - `concepts/strategies.md`, `reference/strategy.md`.
  [as recorded in KB23 §15 and KB22 §17]

**Educational [EDU]:** none relied on for a number.

**Practitioner hypothesis [PH]:**
- Vince, "optimal f". [unverified, KB21 §15; excluded]
- A public Silver Bullet test's cost assumption ($4.50 + 2 ticks), a benchmark only. [atlas 16, via KB22 §17]

**Unverified (named, not opened):** Sharpe (1966, 1994); Sortino & Price (1994); Young (1991); J.P. Morgan/Reuters
RiskMetrics (1996); Cornish & Fisher (1938); Lundberg/Cramér ruin bound; Andersen & Bollerslev (1997) [KB21 §15,
KB23 §15].

**Project sources:**
- **Topic documents:** KB21 (§0-§15, T0-T5, R10); KB22 (§0-§17, X1); KB23 (§0-§13, K4-T0…T21, R10); KB30 (§2-§4,
  §11, §15-§17).
- **Atlas files:** `16_futures_execution.md` (R4a-T5, gap risk, event-time execution, R10); `17_risk_transaction_costs.md`
  (cost presets, R:R and break-even, sizing, performance statistics, event list, R10); `01_market_mechanics.md` (roll
  handler).
- **Experiments:** E12 `E12_tradeability.md` (A2, A3, A6, B0-B4, C1-C5, D1, T2, T3d, R10); E8 `E8_session_time.md`
  (B.2, H2a-H2d); E17 T6 and E1 (via ARCH M-3).
- **Engine documents:** ARCH §7.3, §9.2, §11, §12.2, §12.3 N3, §12.8, §20.1 A-34, §20.2 (R-30, R-42, R-44, R-52, R-60, R-75,
  R-77), P-15, M-3, M-9, M-25, RT_math second pass; MATH F-06, F-24, §A3, AI-1, AI-17; REG SES-01…06, RSK-01…09; LEDGER rows 203-211;
  DATA_CATALOG §1, §2, §5.5.
- **Agent documents:** 02 (MS2, the four doors), 06 (timeframe and volatility units).
- **Checks:** FE1 and FE2 (this document); X1 (KB22); MS2 (Agent 02).
