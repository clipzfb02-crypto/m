# 17 · Risk, Transaction Costs and Tradeability

Author role: R4a, market mechanics, futures execution and transaction costs specialist. Spec coverage: APEX_ULTIMATE_SPEC section 16 ("Risk and execution intelligence": spread, slippage, tick size, contract specifications, volatility, session liquidity, available movement, stop distance, reward-to-risk, target distance, execution delay, gaps, news/event risk, incomplete estimates, poor trade locations), section 12 (manual event windows; "do not claim to detect economic news without an actual calendar data source"), section 20.2 (transaction-cost sensitivity); APEX ∞ §15.1 (event risk), §20 (risk engine, EV with costs) and Module 22 (Risk Assessment Engine).

**Evidence tags** as in doc 01: **[R4a-Tn]** = my tests (`/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/r4a_tools/`, written `$SP/r4a_tools/`); **[study: key]**; **[docs]**; **[verified-web]**; **[search-summary]**; **[unverified]**. Cost figures are **assumptions** unless a row says it was measured; APEX shows them as such.

**Revision note (2026-11-29, resumed pass).** The first-pass draft was re-verified, not rewritten.
- T1-T4 were re-run with identical outputs; one script was added (T1b, the median of MFE/ATR).
- Corrections:
  - STRESS totals for MYM/M2K, MGC/MCL and crypto were wrong arithmetic and are now recomputed with the E12 rule;
  - five CMR cells and two cost-in-ATR values were mis-transcribed from `out_t1.txt`;
  - the EM multiplier is now the median of the ratio over 36 cells;
  - the ES session ratio;
  - the draft wording of the veto default.
- Additions:
  - the 10:00 ET control result for event slots;
  - a cross-check against the 2-point MNQ friction used in the literature;
  - a note that the frozen DOL Engine v2 has no cost model.

**R10 review (2026-11-30).** An independent red-team pass applied corrections in place and kept this structure. **[R10]** marks a correction or a check by that pass. Scripts and outputs: `$SP/r10_mech_tools/` (`r10_checks.py`, `r10_c4.py`, `math_checks.py` → `out_r10_checks.txt`, `out_math_checks.txt`). The largest change: this draft described E12 as NOT RUN, but **E12 is COMPLETE** (`apex/research/experiments/E12_tradeability.md`, executed 2026-11-29). Its pre-registered TQ metric failed out of sample and ranked outcomes backwards, so TQ is withdrawn here and replaced by E12's deliverable C1: the cost-to-risk gate CRR, CMR as context, and R:R as display only. Each change and the residual concerns are listed in "Red-team review (R10)" at the end. **[R10, 2026-12-03]** A completion pass re-ran T1 and T3 (byte-identical), recomputed the worked examples (`r10c_math.py` → `out_r10c_math.txt`), fixed five further items and wrote the closing review section, which the 2026-11-30/12-01 pass had not reached.

---

## 1. Scope and role in APEX

The spec asks APEX to "identify poor trade locations and conditions where expected movement is insufficient relative to execution costs" and not to "encourage trading simply because a directional signal exists". The study and the experiments give a hard background for this:
- Under a near-martingale, brackets, partials and trailing stops create no gross expectancy; measured changes are within ±0.01R [study: trade_mgmt B2, 61,804 5-minute and 109,999 1-hour paired records].
- The gross per-trade content of tested OHLCV signals on liquid index futures is 0.07-1.50 points against a 2-point MNQ round-trip friction [study: skeptic §1.31, Mesfin 2026], and "most of the apparent edge in short-timeframe versions disappears once trades whose cost exceeds 10% of the risk are removed" (open-source sweep test, same section).
- E1 found no forecast-path method beats the zero-drift random walk out of sample (0 of 99 tests) [HANDOFF, E1].
- **[R10]** E12 found that the pre-registered tradeability metric TQ ranks outcomes backwards out of sample, while realised net R tracks the arithmetic zero-edge cost drag −c/(S + c). E16 found that none of 20 setup types beats random after costs [HANDOFF, E12, E16].

So the most reliable thing APEX can say about a trade is often **how much of the plausible movement the costs will eat**, and **what the plan's risk really is** after spread, slippage, commissions, gaps and scheduled events. That is the Risk Assessment Engine's job.

Modules fed: **M22 Risk Assessment** (all features here), **M19 Setup Quality** (tradeability gate and net R:R), **M23 Signal** (an optional "poor tradeability" veto that turns BUY/SELL into NEUTRAL with a reason code), **M21 Calibration** (net R̄ ± SE, news tags, cost-labelled statistics), **M09 Volatility** (event-window variance multiplier), **M25 Visual / M26 Debug** (the tradeability line and the incomplete-estimate label), **M24 Alerts** (event-in-horizon alert).

---

## 2. Classification table

| Concept | Class | Evidence grade | Objectively calculable? | One-line note |
|---|---|---|---|---|
| Bid-ask spread as a cost | E | strong | proxy (user input) | Not estimable from bars [R4a-T4] |
| Slippage on market/stop orders | E + A | moderate | proxy (assumption) | Scenarios LOW/BASE/STRESS (doc 16) |
| Commissions and exchange fees | E | strong (mechanism); moderate (the preset levels: fee schedules graded moderate in study trade_mgmt P16) **[R10]** | yes (user input) | ES all-in round turn $2.80-$5.76 in 2026 [study: trade_mgmt P16] |
| Round-trip cost in ticks / bp / pips | E (arithmetic) | strong | yes | `c = spread + 2·slip + 2·comm/TV` |
| Cost in ATR (`c_ticks / G`) | E (arithmetic) + A | strong / moderate | yes | ES 1m 0.29 ATR, ES 5m 0.12, 6E 1m 0.96, MBT 1m 1.36 [R4a-T1] |
| Available movement EM_H | A | moderate | yes | Median of MFE_dir(12)/ATR14 = 1.44 (range 1.33-1.66) over 36 instrument × timeframe cells, but 0.75-1.91 across 5m session blocks [R4a-T1b] |
| Cost-to-move ratio (CMR) | A | moderate (as a cost-of-timeframe description); none as a trade ranker | yes | First-order on 1m charts, small on 1h [R4a-T1]; does not rank trades within a chart: ρ(−CMR, R_net) ≈ 0 in 22 of 25 OOS cells [E12 H3d] **[R10]** |
| Cost-to-risk ratio (CRR) and cost in R | A | moderate | yes | The tradeability gate. Realised net R tracks the zero-edge drag −c/(S + c) by CRR quintile; ρ(−CRR, R_net) > 0 in 23 of 25 OOS cells; the A10 confirmation pointed the same way in every evaluable cell but missed its decision rule on power (1 of 3 NQ cells) [E12] **[R10]** |
| Tradeability TQ = (min(D, EM) − c)/(S + c) | C | none (tested and failed) | yes | **Withdrawn [R10].** E12 H3a held in 0 of 25 cells and was significantly reversed in 14 of 25: TQ is dominated by 1/S and ranks outcomes backwards |
| Reward-to-risk (gross, net) | E (arithmetic) | strong | yes | Geometry, not edge [study: trade_mgmt] |
| Breakeven win rate, net of costs | E (arithmetic) | strong | yes | `BE_net = (1 + c_R)/(1 + RR)` |
| Stop distance in ticks/ATR; minimum viable stop | E + A | moderate | yes | Cost per R rises as 1/stop |
| Session liquidity (thin windows cost more) | E + A | moderate (mechanism), none (APEX magnitude) | proxy | Spread multipliers are assumptions; no quotes |
| Scheduled-event risk with a manual calendar | E + A | strong (mechanism), moderate (magnitudes) [R4a-T3] | yes (if user supplies dates) | Never invent timestamps |
| Recurring "possible event" clock presets | A | weak **[R10]** (was moderate) | yes (as possibility) | Calendars shift (shutdowns) [study: asset_specific H2]; the all-weekday 08:30 slot is only 1.45× its same-day baseline, "weak, off by default" [E12 T4e, C5] |
| Gap / hold-through-break risk | E + A | moderate [R4a-T2] | yes | See doc 16 |
| Position size from cash risk | E (arithmetic) | strong | yes | `syminfo.pointvalue` |
| Measured EV: ledger R̄ net ± SE | A | moderate | yes | Model EV formulas are geometric artefacts [study: trade_mgmt] |
| Performance statistics (win rate, PF, MDD, Sharpe/Sortino/Calmar, VaR/CVaR, exposure) **[R10]** | E (definitions) | strong as definitions; weak as per-chart evidence | yes (ledger or strategy twin) | Functions of the same trials as R̄; MDD grows with n; research-only except a small debug panel |
| Funding cost on perpetuals | E | strong (mechanism) | partial | Premium-index request or user input |
| Kelly, risk of ruin, VaR/CVaR on chart | A | strong (theory) | partial | Kelly f* = 0 at geometric win rates; invites over-sizing |
| Incomplete-estimate labelling | E (spec requirement) | n/a | yes | State machine below |

---

## 3. Features

### Round-trip cost model
- **Classification:** E; strong (arithmetic and fee schedules). Spread and slippage magnitudes: assumptions (moderate).
- **Definition:** The total cost of entering and exiting one unit, expressed in ticks (exchange-listed futures), basis points (crypto, equities) or pips (spot FX), and converted to price, ATR and R.
- **Market mechanism:** A round trip of two marketable orders pays one full bid-ask spread relative to mid, plus slippage on each side, plus commissions and exchange/regulatory fees on each side. Limit orders save the spread but take non-fill and adverse-selection risk (doc 16). Crypto venues charge percentage maker/taker fees; equities have near-zero commissions but spreads in cents and small regulatory fees on sales.
- **Mathematical implementation:**
  - Ticks (futures): `c_t = s_RT + 2·ε + 2·F_side / TV`, with `s_RT` = one quoted spread in ticks, `ε` = slippage ticks per side, `F_side` = all-in commission and fees per side (account currency), `TV = syminfo.mintick · syminfo.pointvalue`.
  - Price: `c = c_t · syminfo.mintick`. Basis points (crypto, equities): `c_bp = 2·fee_bp + s_bp + 2·ε_bp`; price `c = c_bp · close / 10⁴`. Pips (spot FX): `c = c_pips · pipSize` with `pipSize = 10·mintick` on 5-decimal feeds (`mintick` = 0.00001) [assumption: check the feed].
  - In ATR: `c_A = c / ATR14 = c_t / G` (doc 01). In R for a plan with risk S: `c_R = c / S` (= CRR).
  - **[R10] One R_net convention** (E12 A7 and doc 16 §6.1): `R_net = (side·(exit − entry) − c) / (S + c) = (R_gross − c_R) / (1 + c_R)`. Risk then includes the cost, so a full stop-out is exactly −1R net, and the zero-edge expectancy is `E₀[R_net] = −c/(S + c) = −c_R/(1 + c_R)`. The draft used `R_gross − c_R` in two places (the TQ mechanism and the ledger feature); the two conventions differ by the factor 1/(1 + c_R), which is < 10% when CRR < 0.10.
  - Modes: `LOW` (limit both sides, commission only), `BASE` (table below), `STRESS` (spread × 2, slippage 1.5 ticks per side; crypto 3 bp per side) — the E12 A3 scenarios.
  - Knowable: inputs at bar 0; ATR and S at the confirming bar.
- **Required data:** user inputs (or presets); tick size and point value; ATR.
- **Pine v6 availability:** `input.float`, `syminfo.mintick`, `syminfo.pointvalue` [docs]. Feasible; no request.
- **Proxy limitations:** the spread is not observable inside Pine; presets are typical-condition assumptions. Fees differ by broker, volume tier and membership.
- **Useful when:** every net statistic, the tradeability gate, position size.
- **Fails when:** the user's real costs differ from presets (wrong level of "net"); illiquid symbols with multi-tick spreads; currency conversion for non-USD accounts.
- **Validation experiment:** H: APEX's net-of-cost conclusions do not change sign between BASE and STRESS for any result reported as "positive after costs". Data: every Phase 6 after-cost test. Metric: sign and CI of mean R_net at LOW/BASE/STRESS. Pass: a result is labelled "robust to costs" only if its CI excludes 0 at STRESS; otherwise "cost-sensitive".
- **Existing evidence:** [study: trade_mgmt] 2026 ES all-in round turn $2.80 (exchange + NFA only) to $5.76 (an all-in retail broker) from fee schedules; $4.50 + 1 tick costs a median 0.027R on the engine's 5m stop, 0.009R on 1h. [study: skeptic] MNQ 2-point friction (Mesfin 2026). E12 A3 BASE table (below).
- **APEX recommendation:** INCLUDE-CORE (M22). Inputs: asset-class preset (Auto), spread ticks, slippage ticks per side, commission per side; scenario selector LOW/BASE/STRESS. Redundancy: the only cost model in APEX; docs 16 and every net statistic read it.
- **Sources:** study trade_mgmt §1.18, P16 (fee schedules: NexusFi, Tradeify, Top One/Tradovate, Topstep, CME fee schedule PDF as listed there); study skeptic §1.31; E12 pre-registration A3 (`apex/research/experiments/E12_tradeability.md`); CME tick values [verified-web].

### Cost presets by asset class (realistic backtest assumptions)
- **Classification:** E for commission structures; assumptions for spread/slippage; **all presets are labelled ESTIMATED**.
- **Definition:** Default BASE round-trip costs used when the user has not entered their own.
- **Market mechanism:** see the cost model. Micros carry about the same per-contract commission as E-minis on many brokers but a tenth of the tick value, so their cost in ticks is much higher.
- **Mathematical implementation:** BASE presets (E12 A3 for ES…BTC; my extension for the rest, same rule):

  | Instrument | Tick / TV | Comm. per side (USD) | Spread RT (ticks) | Slip per side (ticks) | **BASE RT** | LOW RT | STRESS RT | Status |
  |---|---|---|---|---|---|---|---|---|
  | ES | 0.25 / $12.50 | 2.88 | 1.0 | 0.5 | **2.46 ticks** | 0.46 | 5.46 | E12 A3 |
  | MES | 0.25 / $1.25 | 0.91 | 1.0 | 0.5 | **3.46** | 1.46 | 6.46 | E12 A3 |
  | NQ | 0.25 / $5.00 | 2.88 | 1.5 | 0.5 | **3.65** | 1.15 | 7.15 | E12 A3 |
  | MNQ | 0.25 / $0.50 | 0.91 | 1.5 | 0.5 | **6.14** | 3.64 | 9.64 | E12 A3 |
  | YM | 1.0 / $5.00 | 2.88 | 1.0 | 0.5 | **3.15** | 1.15 | 6.15 | E12 A3 |
  | RTY | 0.10 / $5.00 | 2.88 | 1.25 | 0.5 | **3.40** | 1.15 | 6.65 | E12 A3 |
  | GC | 0.10 / $10.00 | 3.15 | 1.5 | 0.5 | **3.13** | 0.63 | 6.63 | E12 A3 |
  | CL | 0.01 / $10.00 | 3.00 | 1.0 | 0.5 | **2.60** | 0.60 | 5.60 | E12 A3 |
  | MYM / M2K | $0.50 tick | 0.91 | 1.0 / 1.25 | 0.5 | **5.64 / 5.89** | 3.64 | 8.64 / 9.14 | extension; TV verified-web (**[R10]**, CME pages opened 2026-12-01) |
  | MGC / MCL | $1.00 tick | 0.91 | 1.5 / 1.0 | 0.5 | **4.32 / 3.82** | 1.82 | 7.82 / 6.82 | extension; TV verified-web (**[R10]**, 2026-12-01) |
  | 6E | 0.00005 / $6.25 | 2.88 | 1.0 | 0.5 | **2.92** | 0.92 | 5.92 | extension; TV verified-web (**[R10]**, 2026-12-01) |
  | Crypto perp (major pair) | % | 5 bp taker | 0.5 bp | 1 bp | **12.5 bp** | 4 bp (maker) | 17.0 bp | E12 A3 BASE; STRESS by the E12 rule (spread × 2, 3 bp slip per side); fee level unverified |
  | Crypto spot (major pair) | % | 10 bp taker | 0.5 bp | 1 bp | **22.5 bp** | 20 bp (if maker = taker) | 27.0 bp | extension; fee level unverified |
  | Spot FX major (EURUSD) | pip | incl. | — | — | **1.0 pip** | 0.5 | 2.0 | assumption [unverified] |
  | US large-cap stock / major ETF | bp | 0 | ≈1 cent | ≈0.5 cent | **≈2-5 bp** | 1 bp | 10 bp | assumption [unverified] |
  | Small/illiquid stock | bp | 0 | many cents | — | **≥ 20 bp** | — | ≥ 50 bp | assumption [unverified] |

  Money per contract (BASE): ES 2.4608 ticks × $12.50 = $30.76 per round trip (spread $12.50 + slippage $12.50 + commission $5.76); MES 3.456 × $1.25 = $4.32; NQ 3.652 × $5 = $18.26; MNQ 6.14 × $0.50 = $3.07. **[R10]** The draft printed $30.75, $4.33 and $18.25 by multiplying the rounded tick totals; its own components sum to $30.76, $4.32 and $18.26 (`r10b_math.py` B1).
  - Arithmetic check of every row: `RT = spread + 2·slip + 2·comm/TV`; LOW = `2·comm/TV`; STRESS = `2·spread + 2·1.5 + 2·comm/TV` (crypto: `2·fee + 2·spread + 2·3 bp`). All rows recomputed on 2026-11-29.
  - External cross-check: the MNQ falsification study used a 2-point round-trip friction (8 ticks) [study: skeptic §1.31, C21]. That sits between BASE (6.14) and STRESS (9.64), so the BASE preset is not lenient by that benchmark.
  - Session multiplier (assumption): spread and slippage × 1.5 in thin windows (16:00-18:00 ET on CME; 16:55-17:15 NY on spot FX/metals; weekends on crypto), as in the session-liquidity feature and E12 C3. **[R10]** The draft said "spread × 1.5" here but applied the multiplier to slippage as well in the formula below. Event multiplier: see the event-window feature.
- **Required data:** profile (doc 01); presets compiled into the script.
- **Pine v6 availability:** constants and `switch` on the profile. Feasible.
- **Proxy limitations:** presets are typical; real spreads widen in thin sessions and news; fee levels for crypto, FX and equities above are general knowledge, not verified in this session.
- **Useful when:** the user has not configured costs; first-look tradeability.
- **Fails when:** the user's broker or tier differs; non-USD accounts.
- **Validation experiment:** see the cost model (STRESS robustness). Additionally R4A-X12 (doc 16): BASE within [0.5×, 2×] of realised costs from user fill logs (NOT RUN; data need).
- **Existing evidence:** E12 A3 table (pre-registered, sources in E12 section E), reproduced unchanged in E12 C3 (**[R10]** all LOW/BASE/STRESS values and the BASE dollar figures recomputed in `math_checks.py` M1; every row matches, including the micro extensions). [study: trade_mgmt] P16 fee range.
- **APEX recommendation:** INCLUDE-CORE (M22) as "ESTIMATED" defaults; the label stays until the user enters their own values. Redundancy: inputs to the cost model only.
- **Sources:** E12 A3; study trade_mgmt P16; CME tick values [verified-web]; others [unverified].

### Available movement EM_H
- **Classification:** A; moderate.
- **Definition:** The movement a trade can plausibly capture over the selected horizon H, in price units: the typical favourable excursion of a randomly directed trade from the bar's close.
- **Market mechanism:** Costs are fixed per trade; movement scales with volatility and horizon. A trade on a quiet 1-minute chart has little room to pay for a fixed spread and commission.
- **Mathematical implementation:**
  - `EM_H(t) = ATR14_t · m_h(H)`, where `m_h(H)` is the rolling median, over completed windows only, of `MFE_dir/ATR14` at the bar's hour-of-day slot h (24 slots; 7×24 on 24/7 symbols), with `MFE_dir` = pooled up and down maximum favourable excursion over bars t+1..t+H. A window contributes only after it completes (at bar t+H), so nothing is backdated.
  - Warm-up prior: `m(12) = 1.4` until each slot has ≥ 20 completed windows. T1b gives the median of `MFE_dir(12)/ATR14` as 1.44 (range 1.33-1.66) over 36 cells. A prior slightly below the centre is the conservative choice: it understates EM and so overstates CMR.
  - Why hour slots: on 5m bars the same statistic ranges 0.75-1.91 across session blocks [R4a-T1b]. ATR is built from the previous 14 bars, so it lags the time-of-day volatility pattern. It understates the coming movement entering London/NY (about 1.5-1.8) and overstates it into the US afternoon (1.19-1.29 on every 5m series). **[R10]** The thin 16:00-18:00 block is not uniformly low: 0.75-1.10 on the index futures, but GC 1.91, MBT 1.51, CL 1.38 and 6E 1.22 (`out_t1b.txt`). The draft's "0.75-1.3 into the thin window" held only for the index futures. The direction of the hour-slot effect is therefore asset-specific, which is one more reason to learn `m_h` per chart rather than fix it per session.
  - Alternative when the volatility engine's forward variance is available (doc 09): `EM_H = κ · √V(H)` with κ fitted once offline; use whichever is better calibrated (open question).
  - Knowable: ATR at bar t; `m_h` from windows that ended by bar t.
- **Required data:** OHLC.
- **Pine v6 availability:** arrays per hour slot (24 × ring buffer of 50 values); `hour(time, tzExchange)`. Feasible; O(1) per bar plus one completed-window update.
- **Proxy limitations:** it measures typical movement, not the movement towards a particular target; it does not forecast direction.
- **Useful when:** comparing costs to movement; scaling the reward term when no target exists.
- **Fails when:** regime shifts (vol expansions) until the rolling medians adapt; event bars (handled by event windows); session breaks inside the horizon (windows spanning a gap > 4 h are excluded from the medians, as in T1).
- **Validation experiment:** H: the hour-slot `m_h` gives better-calibrated EM than a constant 1.4. Data: NQL 5m 2022-25, C1M 5m. Metric: pinball loss of EM as a median forecast of realised MFE_dir. Pass: lower loss with a day-block bootstrap CI excluding 0. NOT RUN (E12 C6 confirms it is still open). **[R10]** Since TQ is withdrawn (next feature), EM no longer enters any gate. It feeds CMR (context) and the "no target" display only, so this experiment is low priority.
- **Existing evidence:**
  - [R4a-T1b] Median of `MFE_dir(12)/ATR14`, pooled up and down, H = 12; windows across a > 4 h gap, a roll or a CL data hole are dropped. The figure in brackets is the interquartile range:
    - ES (2026): 1m 1.46 (0.68-2.58), 5m 1.40, 15m 1.34, 1h 1.47.
    - NQ: 2026 1m 1.44; NQL 2022-25 (n = 1.05 M 1m windows) 1m 1.45, 5m 1.39, 15m 1.33, 1h 1.49.
    - YM 1m 1.55; RTY 1m 1.57; GC 1m 1.51; CL 1m 1.55 / 1h 1.47; 6E 1m 1.66 (coarse grid) / 1h 1.44; MBT 1m 1.65 / 15m 1.40; BTC 1h (2016-25, n = 78,945) 1.34; EURUSD 1h 1.48.
    - Over all 36 cells: median 1.44, range 1.33-1.66.
  - The wide interquartile range (about 0.65-2.7) means EM is a typical value, not a forecast of a particular trade's room.
  - The first-pass figures were ratios of medians (median MFE / median ATR, from `out_t1.txt`). They differ from the median of the ratio by up to 0.27 (CL 15m: 1.388 vs 1.120; CL 1h 1.467 vs 1.722), which is why the Pine implementation must learn the median of the ratio. **[R10]** Corrected from "up to 0.4"; the maximum absolute difference over the 36 cells is 0.268 (`r10_c4.py`).
  - Session blocks on 5m (median ratio): ES ASIA 1.29, LONDON 1.62, NY_AM 1.62, NY_PM 1.22, THIN (16:00-18:00 ET) 1.01; NQL ASIA 1.24, LONDON 1.60, NY_AM 1.77, NY_PM 1.29, THIN 0.75; 6E ASIA 1.47, NY_AM 1.56, NY_PM 1.19.
  - Doc 09 shows the time-of-day clock dominates the intraday volatility state (study: ict_time, E4).
- **APEX recommendation:** INCLUDE-CORE (M22, reading M09). Redundancy: EM uses the same volatility clock as the forecast cone (doc 12); it is not a new volatility measure.
- **Sources:** [R4a-T1] `t1_cmr.py` → `out_t1.txt`, `out_t1_cmr.csv`; [R4a-T1b] `t1b_emratio.py` → `out_t1b.txt`; E12 A7 (EM definition); doc 09.

### Cost-to-move (CMR), cost-to-risk (CRR) and the tradeability gate (TQ withdrawn)
- **Classification:** A. CRR: moderate (E12 OOS evidence, below). CMR: moderate as a description of how expensive a timeframe or session is; none as a trade ranker. TQ: **C, tested and failed** (E12 H3a reversed) **[R10]**.
- **Definition:** Numbers that say whether a plan's geometry leaves room after costs:
  - `CRR = c / S` — cost per unit of risk (`c_R`); **the gate**;
  - `drag_R = −c / (S + c) = −CRR / (1 + CRR)` — the expected zero-edge cost drag per trade in R, shown as the reason code ("COST −0.09R/trade");
  - `CMR = c / EM_H` — how much of the typical movement the round trip consumes; **context**, and the fallback when there is no structural stop;
  - ~~`TQ = (min(D, EM_H) − c) / (S + c)`~~ — **withdrawn [R10]**: the pre-registered E12 test showed that it ranks outcomes backwards.
- **Market mechanism:** For a zero-edge bracket, `E₀[R_net] = −c/(S + c)` (R_net convention of the cost model); any real edge must exceed it. On short timeframes c is a large share of ATR, so the same setup that is harmless on 1h is a guaranteed bleed on 1m. **[R10] Why TQ failed** (E12 B3): TQ is dominated by 1/S (Spearman ρ(TQ, CRR) = +0.56 to +0.82). A tight stop raises TQ and also raises the cost paid per unit of risk, so the "best" TQ tercile carried the largest drag.
- **Mathematical implementation:**
  - Inputs: c (cost model), EM_H (above), S = |entry − stop| from the plan's structural stop (for sweep setups, the swept-level stop), D = |target − entry| from the DOL target.
  - In the spec's own terms ("expected move in ATR vs round-trip cost in ticks"): `CMR = c_t / (m_h · G)`.
  - Bands (E12 C2; **[R10]** replaces the draft's provisional CMR 0.10/0.25 and TQ bands):
    - CRR: OK < 0.05 (drag < 0.048R); MARGINAL 0.05-0.10; POOR ≥ 0.10 (drag ≥ 0.091R). Absolute ratios, because the drag in R is absolute. It is also the open-source sweep test's 10% cut-off [study: skeptic §1.31].
    - CMR (context only, derived from the CRR bands and not separately tested): at the measured median structural stop S ≈ 1.9 ATR and m ≈ 1.4, CRR ≈ 0.74 · CMR, so OK < 0.07, MARGINAL 0.07-0.135, POOR ≥ 0.135.
    - Rolling-percentile bands are not used: a chart where every bar is expensive must not be told that 80% of its bars are OK (E12 C2).
  - State, worst reason wins, recomputed only at a confirming bar (E12 C1): INCOMPLETE (no cost model) → POOR (tier-A event window; event-window feature below) → POOR (CRR ≥ 0.10) → INCOMPLETE (no structural stop: show CMR with its band and say "no structural stop") → MARGINAL (0.05 ≤ CRR < 0.10, tier-B window, the rest of a tier-A window, or a scheduled break inside the horizon) → OK (CRR < 0.05).
  - No target: R:R and BE are INCOMPLETE; CRR is unaffected (it needs no target).
  - Knowable: at the confirming bar (all inputs known then).
  - Use: a gate and a reason code. With `vetoPoor = true` (default **on in BALANCED, off in FAST**), a POOR state turns a BUY/SELL into NEUTRAL with the reason "cost/risk" or "event window". The reason for the FAST default is that FAST favours responsiveness (spec 13.3); there it shows the POOR flag next to the marker instead. The gate never raises a score: good tradeability is a permission, not evidence of direction. Net R:R is display only and must not feed Setup Quality (E12 C1, B3.2).
- **Required data:** cost inputs; ATR; plan stop and target.
- **Pine v6 availability:** arithmetic. Feasible.
- **Proxy limitations:** costs are assumptions (ESTIMATED label); EM is typical movement, not target-specific; the CRR bands are fixed conventions whose cost channel E12 confirmed in direction, not a tuned optimum; the CMR bands are derived, not tested.
- **Useful when:** scalping timeframes, micros, coarse-tick instruments (6E 1m), crypto with taker fees, thin sessions.
- **Fails when:** costs are mis-entered; extreme volatility (EM lags); event windows (handled separately); a plan has no structural stop (CRR undefined; CMR context only).
- **Validation experiment:** E12 A7 and A10 — **run** (E12 COMPLETE, 2026-11-29) **[R10]**:
  - H3a (TQ terciles; = R4A-X13): **not supported, reversed** — holds in 0 of 25 P0 cells; the opposite sign with the CI excluding 0 in 14 of 25; sensitivities at LOW and STRESS cost, the stop-first rule and complete-target trades agree.
  - H3b (gross tercile gap ≈ 0): 17 of 25 include 0, as expected.
  - H3c (TQ-POOR mean R_net < 0; = R4A-X14): 6 of 25, uninformative (in 5 of those 6 cells the TQ-OK band was worse).
  - H3d: ρ(TQ, R_net) < 0 in 23 of 25 cells; ρ(−CRR, R_net) > 0 in 23 of 25; ρ(−CMR, R_net) > 0 in 3 of 25 (≈ 0 elsewhere).
  - A10 H3e (CRR-POOR worse than CRR-OK on fresh NQ 2026 data, ≥ 2 of 3 NQ cells): **not supported by its decision rule** (1 of 3: NQ 1m −0.108 [−0.189, −0.025]; NQ 5m −0.168 [−0.520, +0.128]; NQ 15m not evaluable with 10 POOR trades). The direction held in every evaluable cell; MNQ 1m/5m and all 6 secondary 1m cells hold.
  - A10 H3f (zero-edge drag calibrated within bands): NQ 1m yes; NQ 5m no (OK-band residual −0.067 [−0.120, −0.017]).
  - Remaining: R4A-X16 (STRESS robustness of any "positive after costs" claim) applies in Phase 6.
- **Existing evidence:**
  - **[R10] E12 T3d** (NQ 1m OOS, n ≈ 6,570 trades per quintile): realised mean R_net by CRR quintile −0.030, −0.060, −0.079, −0.133, −0.266, against the predicted drag −0.021, −0.045, −0.075, −0.125, −0.278. Share of bars where the primary structural stop is CRR-POOR at BASE cost (E12 C2): E-mini 1m 51% (NQ) to 80% (MES); 5m 22-49%; 15m 10-27%; 1h 2-14%; BTC with taker fees 99/92/73/48% (1m/5m/15m/1h).
  - [R4a-T1] CMR = BASE round-trip cost / median MFE_dir over H = 12 bars (C1M 2026 for 1m-15m and C1H for 1h unless stated; n per cell in `out_t1.txt`, e.g., ES 1m 83,656 windows):

    | Instrument | 1m | 5m | 15m | 1h |
    |---|---|---|---|---|
    | ES / MES (2026) | 0.205 / 0.288 | 0.091 / 0.128 | 0.049 / 0.069 | 0.029 / 0.041 |
    | NQ / MNQ (2026) | 0.066 / 0.112 | 0.029 / 0.048 | 0.015 / 0.026 | 0.009 / 0.015 |
    | NQ / MNQ (2022-25, n = 1.05 M 1m bars) | 0.130 / 0.219 | 0.055 / 0.093 | 0.030 / 0.050 | 0.012 / 0.020 |
    | YM | 0.175 | 0.073 | 0.038 | 0.020 |
    | RTY | 0.213 | 0.092 | 0.049 | 0.027 |
    | GC | 0.060 | 0.026 | 0.015 | — |
    | CL | 0.217 | 0.093 | 0.051 | 0.047 |
    | 6E (2026) | 0.584 | 0.266 | 0.146 | 0.065 |
    | MBT (taker 12.5 bp) | 0.798 | 0.351 | 0.191 | — |
    | BTC spot 1h (12.5 bp) | — | — | — | 0.117 |
    | EURUSD 1h (1 pip) | — | — | — | 0.049 |

  - Cost in ATR (`c_t/G`): ES 1m 0.29, MES 1m 0.41, ES 5m 0.12, MNQ 1m (2022-25) 0.31, CL 1m 0.29, 6E 1m 0.96, MBT 1m 1.36 ATR [R4a-T1]. Share of 1m bars whose ATR is smaller than the round-trip cost: CL 10.8%, MES 7.9%, RTY 5.6%, 6E 47.6%, MBT 76.8%.
  - Session dependence (5m; CMR on |C_{t+12} − C_t|; ASIA = 18:00-02:00 ET, NY_AM = 08:00-12:00 ET):
    - NQ (NQL 2022-25) 0.096 vs 0.026 (3.7×); MNQ 0.162 vs 0.044.
    - 2026 C1M: ES 0.129 vs 0.049 (2.6×), YM 0.121 vs 0.033 (3.7×), RTY 0.142 vs 0.044 (3.2×), NQ 0.039 vs 0.015 (2.6×).
    - 6E 0.325 vs 0.183 (1.8×); MBT 0.405 vs 0.234 (1.7×).
    - These assume a constant spread, so thin-session costs are understated.
  - [study: trade_mgmt] cost in R for the engine stop with $4.50 + 1 tick: 5m median 0.027R (p90 0.11R; ES 0.042, CL 0.041, RTY 0.043, YM 0.037, NQ 0.013, GC 0.010); at a 0.5 ATR stop 0.087R; 1h 0.009R.
- **APEX recommendation:** INCLUDE-CORE (M22, M19, M23 veto) as E12 C1: the CRR gate with the drag reason code, CMR as context, event and gap flags. **TQ: EXCLUDE** (failed its pre-registered test; ranks outcomes backwards) **[R10]**. Redundancy: CMR and CRR both contain c. The registry treats them as **one feature group (tradeability)** with one gate; the numbers are reason codes, not votes.
- **Sources:** E12 A4, A7, A10, B0-B3, C1-C2, C6 (`apex/research/experiments/E12_tradeability.md`, COMPLETE); [R4a-T1]; study trade_mgmt §1.18, B2; study skeptic §1.31.

### Reward-to-risk and breakeven, net of costs
- **Classification:** E; strong (arithmetic). Interpretation: A; moderate.
- **Definition:** Gross `RR = D/S`; net `RR_net = (D − c)/(S + c)`; breakeven win rate `BE = 1/(1 + RR)`; net breakeven `BE_net = (1 + c_R)/(1 + RR)`.
- **Market mechanism:** A higher R:R is not a better trade by itself: under a martingale the probability of reaching the target first falls exactly as R:R rises (`P = S/(S + D) = BE`), so the expectancy is zero before costs and `−c/(S + c) = −c_R/(1 + c_R)` after costs in the R_net convention (≈ `−c_R` when c_R is small; **[R10]** the draft wrote `−c_R`. That is exact in units of S, the convention of study trade_mgmt §1.18 (a loss pays −1 − c), but it is 5% larger at CRR 0.05 and 9% larger at 0.10 than the same drag expressed in the R_net convention used here, `r10b_math.py` B3; the difference is the unit, not an error of arithmetic) [study: trade_mgmt §1.2-§1.4]. Among races decided within H, the nearer barrier is favoured: decided races sat 2.1 pp (5m) / 1.9 pp (1h) below BE [study: trade_mgmt B1].
- **Mathematical implementation:** as defined; displayed as `R:R 2.4 (net 2.1) · BE 29% (net 32%)`. **[R10]** Recomputed: net 2.1 at gross 2.4 implies c_R = 0.097, so BE_net = 1.097/3.4 = 32.3% (= 1/(1 + RR_net)); the draft printed 31%. The driftless conditional race probability (doc 13/QPOT-02) is shown beside BE, labelled as a geometric benchmark, never a model "EV" formula. It may not carry a "%" probability label unless doc 13's calibration gate passes: E15 found the raw driftless PoT over-confident (calibration slope 0.51-0.73) [HANDOFF, E15] **[R10]**. Knowable at the confirming bar.
- **Required data:** plan stop, target, costs.
- **Pine v6 availability:** arithmetic. Feasible.
- **Proxy limitations:** none beyond the cost assumptions.
- **Useful when:** every plan.
- **Fails when:** presented as edge (it is not); targets far beyond the typical movement EM (show "target beyond typical move" as context; **[R10]** the draft relied on TQ's cap, which is withdrawn).
- **Validation experiment:** owned by study trade_mgmt (TM-1) and doc 13; here: H: realised decided-race win rate by R:R bucket equals the driftless conditional prediction within ±2 pp (NQL out of period). Pass: all buckets within ±2 pp.
- **Existing evidence:** [study: trade_mgmt] the old HUD "EV = invWin·RR − (1 − invWin)" had corr +0.02 with realised R on 163,249 records and showed −0.39R where realised R was +0.03R for R:R > 4; at R:R 1.6 and c = 0.04, BE rises from 38.5% to 40.0%; a ±0.10R standard error on R̄ needs about 50/120/230/580 independent trades for R:R ≤ 1 / 1-2 / 2-4 / > 4.
- **APEX recommendation:** INCLUDE-CORE (M22, M19 display). Redundancy: R:R is geometry; it must not add to Setup Quality as positive evidence.
- **Sources:** study trade_mgmt §1.1-§1.4, §1.18, B1, TM-1, TM-8.

### Stop distance normalisation and minimum viable stop
- **Classification:** E + A; moderate.
- **Definition:** The stop's distance in ticks, ATR and R-cost terms, and a floor below which costs dominate.
- **Market mechanism:** Cost per R scales as 1/S. Tight stops lose to costs (Lo & Remorov 2017: tight stops underperform buy-and-hold on US stocks because of trading costs [study: trade_mgmt P2]). Stops inside the typical sweep band are hit by a large share of rejected sweeps [doc 16].
- **Mathematical implementation:**
  - `S_t = S/tick`, `S_A = S/ATR14`, `c_R = c/S`.
  - Minimum viable stop for a target CRR ceiling `ρ` (default 0.10): `S_min = c/ρ`. Display "stop too tight for costs" when `S < S_min`, and the stop needed: `S_min/tick` ticks.
  - Floors used by plans: `S ≥ max(4·tick, 0.25·ATR14)` (doc 01).
  - Knowable at the confirming bar.
- **Required data:** plan stop; costs; ATR.
- **Pine v6 availability:** arithmetic. Feasible.
- **Proxy limitations:** as for costs.
- **Useful when:** scalping, micros, coarse ticks.
- **Fails when:** a structural stop is genuinely tight and correct; the warning is informational.
- **Validation experiment:** part of E12 H3d (Spearman ρ(−CRR, R_net)): **[R10]** run; ρ(−CRR, R_net) > 0 in 23 of 25 OOS cells.
- **Existing evidence:** [study: trade_mgmt] shadow-stop curve flat within ±0.01R gross from 0.5 to 3 ATR; after $4.50 + 1 tick, 0.5 ATR stops lose −0.12R at 5m.
- **APEX recommendation:** INCLUDE-CORE (M22). Redundancy: same quantity as CRR; one reason code.
- **Sources:** study trade_mgmt §1.17-§1.18, P2; study orderflow_micro §1.4-§1.5.

### Scheduled-event risk with manual event windows (no calendar feed)
- **Classification:** E (events and their timing are public mechanics) + A; strong for announcement volatility in the literature, moderate for magnitudes on NQ [R4a-T3].
- **Definition:** User-supplied event timestamps (and optional recurring "possible" slots) define windows in which APEX flags event risk, widens variance and slippage assumptions, optionally blocks new signals, and tags ledger outcomes. APEX never invents event timestamps.
- **Market mechanism:** Scheduled releases (CPI, NFP, FOMC, rate decisions, EIA inventories, earnings) reprice markets within seconds to minutes; depth is pulled, spreads widen, stops slip; volatility stays elevated for minutes to hours (Ederington & Lee 1993/1995; Scholtus et al. 2014; Lee 2012; Kurov et al. 2019 pre-release drift — all [study-verified via abstracts, asset_specific §1.6]). A release-bar sweep reflects news, not a stop run [study: asset_specific].
- **Mathematical implementation:**
  - Inputs: `input.text_area` lists of `YYYY-MM-DD HH:MM` in a stated IANA zone (default `America/New_York`), one list per tier; parsed once on `barstate.isfirst` with `str.split` and `timestamp(tz, y, m, d, h, mi)` (handles DST) [docs; study asset_specific ASSET-5]. A separate FOMC list (dates only, 14:00 ET). E12 C5 proposes the equivalent single list with a tier letter per line (`YYYY-MM-DD HH:MM T`); either works. Malformed lines must be skipped and counted ("k lines ignored"), never parsed into a wrong timestamp (**[R10]** edge case: `str.tonumber` returns `na` on bad input, and `timestamp()` with an `na` part must not create an event).
  - Window membership: `inEv_t = ∃ e: time_t < e + post and time_close_t > e − pre` (the bar's interval [time, time_close) overlaps [e − pre, e + post)). **[R10]** The draft tested the bar's open time only (`e − pre ≤ time_t < e + post`), which misses the bar that contains the release on any chart coarser than `pre`: a 1h bar opening 08:00 does not satisfy it for an 08:30 event with pre = 5 min (`r10c_math.py` D2). `time_close` is `na` only on the realtime bar of tick and price-based charts [docs: reference/time.md:81-83]; there, use `time + timeframe.in_seconds()·1000`.
  - Default windows from [R4a-T3]:

    | Tier | Examples | pre | post | Basis |
    |---|---|---|---|---|
    | A | NFP, CPI, rate decisions | 5 min | 45 min | NQ first-Friday ratio ≥ 1.5× until +41 min |
    | A-FOMC | FOMC statement + press conference | 5 min | **120 min** | ratio still 3.0× at +90 min; second spike at 14:30. **[R10]** The draft's 90 min ended while the ratio was still 3×; E12 T4e measured ≥ 2.7× the baseline at +120 min, and E12 C5 sets 120 min |
    | B | weekly claims, other 08:30, dated 10:00 data, EIA | 2 min | 15 min | Thursday ratio < 1.5× after +11 min |
    | Pre-release drift (optional) | tier A | 30 min | — | Kurov et al. 2019: drift from about 30 min before |

  - Effects inside a window: (1) tradeability state at least MARGINAL, POOR for tier A within [e − pre, e + 15 min]; (2) stop slippage graded with the release-bar bound (doc 16); (3) variance multiplier handed to the volatility clock (doc 09, TIME-8), not a separate PoT path; (4) sweep evidence weight 0 for sweeps on bars overlapping `[e − 1 min, e + 15 min)` (study ASSET-5); (5) ledger trials tagged `news`; (6) optional alert "event inside horizon" when `e ∈ [time_close, time_close + H·tf_ms)`, with `tf_ms = timeframe.in_seconds()·1000`. **[R10]** The draft's `(time, time + H·tf]` started the horizon at the confirming bar's open, so an event already printed inside that bar triggered the alert, and the last bar of the horizon was cut short; the plan's horizon starts at the earliest fill, `time_close` of the confirming bar (doc 16 timing contract).
  - Recurring possible slots (off by default; labelled "possible"): US 08:30 weekdays (Thursday claims "certain"), EIA Wednesday 10:30 (CL family), FOMC list. They never block signals; they only widen assumptions. A blanket 10:00 weekday slot is **not** a default; 10:00 releases (ISM, JOLTS, consumer sentiment) are not daily and belong in the dated list. **[R10] Evidence corrected.** The draft justified this with "the 10:00 window shows no elevation (window ratio 0.93, n = 772 days)". That ratio compares [09:55, 10:15) with [09:25, 09:45), a baseline that contains the 09:30 cash-open spike, so it cannot show elevation. R10-C1 on the same NQ data (772 weekdays): the 10:00 minute's median true range is 85 ticks against 51 at 09:59, and the 10:00 minute is 1.34× the mean of the previous 10 minutes (controls: 10:30 1.07×, which includes Wednesday EIA days; 11:00 1.10×). On average, the 10:00 minute is elevated, presumably by the release days in the sample, but the spike is short and not daily.
  - Knowable: list events are known in advance (as entered); recurring slots are clock rules.
- **Required data:** the user's event list; bar times.
- **Pine v6 availability:** `input.text_area` (up to 40,960 characters [study: x1_positioning §3]), `str.split`, `str.trim`, `str.substring`, `str.tonumber`, `timestamp(timezone, …)`, `earnings.future_time` for stocks [docs]. Feasible; parsing once.
- **Proxy limitations:** no calendar feed exists in Pine; lists go stale; release dates shift (shutdowns moved NFP to Thu 2025-11-20, Tue 2025-12-16, Wed 2026-02-11; the Fed revised its 2027 calendar on 2026-11-12 [study: asset_specific H2]); unscheduled news is invisible.
- **Useful when:** intraday trading on USD-linked assets; CL around EIA; stocks around earnings.
- **Fails when:** the list is empty or stale (then state "event risk unknown"); events in other zones entered in the wrong zone.
- **Validation experiment:** R4A-X09: H: outcome-ledger trials opened inside tier-A windows have worse calibration than trials outside, and excluding them improves the overall Brier score of the reach model. Data: NQL 5m 2022-25 with the 24 FOMC decision days and the first-Friday NFP proxy (labelled proxy). Metric: ECE and Brier inside vs outside; overall Brier with vs without exclusion. Pass: ECE inside ≥ 2 pp worse (bootstrap CI by day excluding 0) and overall Brier improves by ≥ 0.5% relative.
- **Existing evidence:**
  - [R4a-T3] NQ 1m, 2022-12 → 2025-12, median ratio of 1-minute true range to the same day's 08:00-08:19 mean:

    | Day type (n days) | −1 min | release | +1 | +5 | +10 | +15 | +30 | +45 | below 1.5× from |
    |---|---|---|---|---|---|---|---|---|---|
    | First Friday, NFP proxy (36) | 1.93 | 16.41 | 5.59 | 3.21 | 2.84 | 2.19 | 2.17 | 1.44 | +41 min |
    | Thursday, claims (155) | 1.03 | 4.96 | 2.63 | 1.85 | 1.57 | 1.45 | 1.47 | 1.15 | +11 min |
    | Other weekdays (581) | 0.93 | 1.53 | 1.40 | 1.16 | 1.13 | 1.11 | 1.32 | 1.10 | +1 min |

    FOMC decision days (24, ratio to 13:00-13:29): −1 min 1.54, 14:00 10.04, +1 6.12, +5 4.50, +10 3.02, +30 2.78, +31 (press conference) 4.14, +45 4.35, +60 4.16, +90 3.01; non-FOMC Wednesdays (132) stay 0.7-1.1.
    Window ratio (summed TR in [e − 5, e + 15) vs [e − 35, e − 15)): first-Friday 3.92 (36 days), Thursday 1.88 (155), FOMC 2.94 (24), other 08:30 1.19 (581), 10:00 all weekdays 0.93 (772), non-FOMC 14:00 Wednesdays 1.00 (132), 11:00 control 0.86 (772). **[R10]** The 10:00 and 11:00 rows are confounded by intraday decay after the 09:30 open (the 10:00 baseline window contains 09:30); see the recurring-slot bullet for the minute-level check.
  - **[R10] E12 (COMPLETE) on the same NQ 2022-25 data** (T4d/T4e, B0): the first 5 minutes of 1m range are 3.7× [3.2, 4.3] other days on FOMC days and 2.7× [2.1, 3.3] on first Fridays; the NFP proxy decays below 1.5× at about +39 min (T3 above: +41 min, a different baseline); FOMC stays ≥ 2.7× the baseline at +120 min.
    - Labels: "first Friday" is an NFP proxy (NFP is usually, not always, the first Friday, and it moved on shutdown-delayed dates). "Thursday 08:30" stands for weekly claims. The FOMC dates come from a search summary of the Federal Reserve calendar. The real profile of a dated release list is therefore likely sharper than these proxies.
  - [study: asset_specific] E2: FOMC 14:00 bar vs trailing 20-day median: GC 4.88×, ES 2.70×, NQ 2.32×, CL 1.34× (n = 8); E1: Thursday 08:00-hour bar ES 1.33× vs Monday 1.02×.
- **APEX recommendation:** INCLUDE-CORE (M22, M09, M21, M24) with the manual lists; recurring possible slots INCLUDE-OPTIONAL. Default FOMC list pre-filled with the dates known at release, with a tooltip that the user must maintain it. Redundancy: one window object feeds variance, costs, sweep weights, signals and ledger tags; none of them adds an independent "news score".
- **Sources:** [R4a-T3] `t3_events.py` → `out_t3.txt`; FOMC 2023-2025 decision dates from a WebSearch summary of the Federal Reserve's calendar announcements [search-summary; federalreserve.gov unreachable from this session]; study asset_specific §1.6, ASSET-5, E1, E2, H2; Pine docs reference/str.md, reference/time.md, reference/earnings.md [docs].

### Session liquidity cost adjustment
- **Classification:** E (thin sessions have wider spreads) + A; mechanism moderate, APEX magnitudes none (no quotes).
- **Definition:** A spread/slippage multiplier for windows with low liquidity.
- **Market mechanism:** Fewer participants means less depth and wider quotes: spot FX spreads are highest and volume lowest at 17:00 NY, and under 0.6% of daily FX volume trades 16:00-18:00 ET (Krohn, Mueller & Whelan AEA draft; BidFX — via study asset_specific C4); BTC weekend volume share fell to 13-16% of the week (Kaiko via study asset_specific F3).
- **Mathematical implementation:** `c_t,sess = s_RT · m_sess + 2·ε · m_sess + 2·F/TV`, with `m_sess = 1.5` in the profile's thin windows (CME 16:00-18:00 ET; spot FX/metals 16:55-17:15 NY and the 18:00 reopen; crypto weekends), 1.0 otherwise. A per-chart volume-relative variant (optional): `m_sess = clamp(√(V_all / max(V_slot, 1)), 1, 3)`, where `V_slot` is the median volume of the bar's time-of-day slot over the last 20 days and `V_all` the median over all slots, on FULL-trust volume feeds only. **[R10]** The draft's `√(medianVol_slot / vol_slot)` was ambiguous about which volume is the reference and had no zero-volume guard. The square-root link between spread and volume is an assumption (unverified; no quote data). Knowable at bar open (clock) or close (volume).
- **Required data:** session clock; volume (optional).
- **Pine v6 availability:** feasible.
- **Proxy limitations:** the multiplier is an assumption; volume is not depth.
- **Useful when:** Asia-session scalping, Sunday opens, FX rollover, crypto weekends.
- **Fails when:** the user's broker quotes differ.
- **Validation experiment:** R4A-X15: H: quoted spread in thin windows ≥ 1.3× RTH on ES/NQ/6E. Data: top-of-book quotes (not available). NOT RUN (data need).
- **Existing evidence:** [R4a-T1] even with a constant spread, CMR is 2.6-3.7× higher in ASIA than NY_AM on index futures 5m (1.7-1.8× on 6E and MBT); [study: asset_specific] C4, F3.
- **APEX recommendation:** INCLUDE-OPTIONAL (M22), default on with the clock multiplier, labelled assumption. Redundancy: thin windows also lower EM (fewer ticks of movement); the multiplier applies to cost only.
- **Sources:** study asset_specific §1.4, C4, F3; [R4a-T1] `out_t1_sess.csv`.

### Hold-through-break (gap) risk in the risk readout
- **Classification:** E + A; moderate [R4a-T2].
- **Definition:** The plan-level warning that a position held across the next scheduled break can gap through its stop, with the measured probability and expected excess loss.
- **Market mechanism:** stops are dormant orders; when the market reopens beyond them after a halt, weekend or (on RTH-only charts) the overnight session, they fill at the reopening price (doc 16, gap-risk feature).
- **Mathematical implementation:**
  - When the plan horizon crosses a scheduled break, the risk line adds `P(through at S)` and `E[excess R | through]`. Both are taken from the chart's last 100 gap bars (doc 16).
  - A "worst realistic loss" figure is added: `L_real = 1R + c_R + P(through)·E[excess]`, all in R. `P(through)` is the one-sided exceedance at the plan's stop distance in units of the 1-hour ATR: half the two-sided rate for a random direction. **[R10]** Despite its name, `L_real` is not a worst case. It is the loss at the stop plus an *unconditional* gap allowance, in units of S (gross R). It is also not the expected loss given a stop-out: a gap through the stop always ends in a stop-out, so `E[loss | stopped] = 1 + c_R + (P_thr / P(stopped))·E[excess]`, which is larger whenever P(stopped) < 1. Example: P_thr 15%, excess 1.5R, CRR 0.05 gives L_real 1.275R, but E[loss | stopped] is 1.425R at P(stopped) 0.6 and 1.612R at 0.4 (`r10b_math.py` B4). Label it "stop loss + gap allowance" and never "worst case" or "probability". With the R_net convention the same figure is `1 + P_thr·E[excess]/(1 + c_R)` net R. Until a break class has ≥ 30 gaps on the chart, use E12 C5's defaults (daily halt 2% / 1R; weekend 15% / 1.5R, which adds ≈ 0.22R; RTH-only overnight 33% / 1R) and label them "prior" (see doc 16, gap risk). **[R10]** These defaults are for 1h-type structural stops; E12 measured 18-41% and 2.3-4.1R over weekends for 5m-type stops, so the prior must be read at the plan's stop size (doc 16).
  - Knowable: the break schedule is known in advance from the session; the gap statistics update at each reopen.
- **Required data:** gap history (doc 01).
- **Pine v6 availability:** feasible.
- **Proxy limitations:** tail estimates from ~100 gaps are unstable.
- **Useful when:** swing holds, Friday afternoons, RTH-only charts (overnight gap > 1 ATR1h on 63-72% of nights [R4a-T2]).
- **Fails when:** unscheduled closures.
- **Validation experiment:** R4A-X10 (doc 16).
- **Existing evidence:** [R4a-T2] (doc 16 table): weekend NQ 2022-25 P(|gap| > 1 ATR1h) 13.6%, excess 0.95R; RTH-only overnight 65.8%, excess 1.66R. **[R10]** E12 (B0, T4b) with real structural 1h stops: gapped through on 13-16% of weekends on the E-minis in 2025-26 (NQ 2023-25: 3.7%), median overshoot 0.9-1.6R; daily halt 0-1.6%.
- **APEX recommendation:** INCLUDE-CORE (M22). Redundancy: same object as doc 16's gap-risk flag; shown once.
- **Sources:** [R4a-T2]; doc 16.

### Position size from cash risk
- **Classification:** E; strong (arithmetic).
- **Definition:** Contracts (or units) such that the loss at the stop, including costs, equals the user's cash risk.
- **Market mechanism:** none; bookkeeping.
- **Mathematical implementation:** `q = mc · floor(R_cash / ((S + c) · pv) / mc)`, with `mc = syminfo.mincontract` (1 for most futures; often < 1 on crypto) [docs], `c` in price units and `pv = syminfo.pointvalue`; for non-futures `pv = 1` and q is in units. If `q < mc`, show "risk too small for one unit" instead of 0. Display "round down". **[R10]** Worked examples (`r10b_math.py` B5): $500 risk, 10-point stop, each contract's own BASE cost: ES (2.46 ticks) raw 0.94 → 0 contracts ("risk too small"); MES (3.46 ticks) raw 9.20 → 9. (**[R10, 2026-12-03]** the earlier example applied the ES cost to MES and printed raw 9.42; `r10c_math.py` D1.) BTC $100 risk, $500 stop, 12.5 bp at $60,000, mincontract 0.001: 0.173. Add a small epsilon inside the floor (`math.floor(x/mc + 1e-9)`), because binary division can return 2.9999… for an exact 3.
  - **[R10] Other sizing rules of APEX ∞ §20.2** (arithmetic only, all informational; none is evidence and none assumes a funded-account rule). They differ only in how `R_cash` is set, and all feed the same `q` formula:
    - fixed dollar risk: `R_cash` = user input (above);
    - percent-of-equity / fixed fractional: `R_cash = f · E`, with the user's equity `E` and fraction `f` as inputs (Pine does not know the account);
    - volatility sizing: already implied when the stop is ATR-scaled, because `S ∝ ATR` makes `q ∝ 1/ATR` at fixed `R_cash`; a separate "volatility target" sizing is not added;
    - drawdown-aware: `R_cash = f · E · max(0, 1 − DD/DD_max)`, with the user's current drawdown `DD` and limit `DD_max` as inputs;
    - Kelly-based: excluded (see the Kelly feature; `f* = 0` at geometric win rates). **[R10]** The draft floored to whole contracts and then asked for one decimal, which is inconsistent for fractional crypto sizes; flooring to `mincontract` steps fixes both. Guard: `S + c > 0`. Knowable at the confirming bar.
- **Required data:** user's cash risk; stop; costs.
- **Pine v6 availability:** `syminfo.pointvalue`, `syminfo.mincontract` [docs]. Feasible.
- **Proxy limitations:** ignores currency conversion, margin, FX lot conventions and CFD multipliers.
- **Useful when:** futures and stocks.
- **Fails when:** FX/CFD (pointvalue 1 does not reflect lot size); the tooltip must say so.
- **Validation experiment:** unit test on ES, MES, GC, AAPL, BTC with hand-computed sizes. Pass: exact.
- **Existing evidence:** [study: trade_mgmt] TM-8 spec; Pine docs.
- **APEX recommendation:** INCLUDE-OPTIONAL (M22), hidden when cash risk = 0. Redundancy: none.
- **Sources:** study trade_mgmt TM-8; Pine docs reference/syminfo.md [docs].

### Measured expectancy net of costs (ledger R̄ ± SE)
- **Classification:** A; moderate.
- **Definition:** The model-free average realised R of graded plans on the chart, net of the cost model, with its standard error and a drift (beta) adjustment, shown instead of any model-based EV.
- **Market mechanism:** EV = P(win)·avg win − P(loss)·avg loss − costs (APEX ∞ §20.1). A model P(win) from geometry makes EV ≈ −c by construction (−c in price; −c/(S + c) in net R); only measured outcomes can show edge.
- **Mathematical implementation:** per graded trial: `R_net = (R_gross − c_R)/(1 + c_R)` (the cost model's convention; **[R10]** the draft wrote `R_gross − c_R`); drift-adjusted `R_adj = R_net − side·μ̂·τ/(S + c)` (study skeptic SKEP-4, in the same risk unit), with μ̂ estimated only from bars before the trial (no look-ahead); display `R̄ net −0.03 ± 0.02 (n 214, BASE costs)`; colour only when R̄ is outside an anytime-valid confidence-sequence bound (study calib_ml CAL-2, as used by skeptic SKEP-2) and SE ≤ 0.10R. **[R10]** The draft coloured at |R̄| > 2·SE. The ledger is re-read on every bar, so that is a repeated-look test: on real no-skill paths the skeptic study found a false "✓" at some look on 13.5% of paths with z ≥ 2 (skeptic §0, item 5), and R10's null simulation of a zero-edge RR 2 bracket ledger gives |z| > 2 at some look from n = 30 on 33% of 2,000 paths against 4.5% at a single final look (`r10c_math.py` D5). Even with the anytime bound, the colour means "outside the band", not "edge": the skeptic study also needs a mirror control before calling an edge. Knowable: as trials resolve.
- **Required data:** ledger trials (M21).
- **Pine v6 availability:** arrays/UDT counters. Feasible.
- **Proxy limitations:** per-chart samples are small (anytime MDE 5.5-9.5 pp of hit rate per 5,000 bars [study: x1_tv_validation, skeptic]; **[R10]** that MDE is for hit rates, not R̄; for R̄ the trade_mgmt rule of thumb applies: about 50-580 independent trades for ±0.10R, depending on R:R); overlapping trials need cluster SEs.
- **Useful when:** judging whether anything on this chart beats costs.
- **Fails when:** sample too small (show "insufficient sample"); regime change.
- **Validation experiment:** owned by doc 13 / SKEP-4 and the strategy twin (Phase 6).
- **Existing evidence:** [study: trade_mgmt] B2: R̄ −0.002 gross → −0.050 net on 5m CME (61,804 records); per-symbol 1h R̄ ranged −0.036 (ES) to +0.312 (GC trend beta) before drift adjustment.
- **APEX recommendation:** INCLUDE-CORE (M21, M22 display). Redundancy: replaces every model EV readout.
- **Sources:** study trade_mgmt TM-1, B2; study skeptic SKEP-4, §1.31; APEX ∞ §20.1.

### Performance and portfolio risk statistics (APEX ∞ §20 list) **[R10, added 2026-12-03]**
- **Classification:** E (arithmetic definitions); strong as definitions. As evidence on one chart's ledger: A; weak (small, overlapping samples; see below).
- **Definition:** The statistics APEX ∞ §20 lists that the draft did not cover, all computed on graded trials in net R (cost model's R_net convention): win rate `p̂ = W/n`; average win `W̄` and average loss `L̄` (R); profit factor `PF = Σ wins / |Σ losses|`; maximum drawdown `MDD` of the cumulative net-R curve; recovery factor `net R / MDD`; Sharpe-type ratio `mean(R)/sd(R)` per trade; Sortino-type ratio `mean(R)/downside deviation` (deviation of R below 0); Calmar `annualised return / MDD`; tail risk as empirical VaR_α (the α-quantile of R) and CVaR_α (the mean of R beyond it); exposure (share of bars with an open trial); correlated risk (the sum of same-direction open risk across correlated symbols).
- **Market mechanism:** none; bookkeeping. Every one of them is a function of the same trial outcomes as ledger R̄, so none adds independent evidence.
- **Mathematical implementation:**
  - Identities: expectancy `E[R] = p·W̄ − (1 − p)·L̄`; `PF = p·W̄ / ((1 − p)·L̄)`, so PF > 1 ⇔ E[R] > 0. Worked example (`r10c_math.py` D6): a zero-edge RR 2 bracket (p = 1/3) has gross PF 1.000 and E 0; at CRR 0.05 the net win is (2 − 0.05)/1.05 = 1.857R, net PF 0.929 and E −0.0476R = −c_R/(1 + c_R), matching the cost model.
  - Guards: PF is `na` with no losing trial (show "no losses, n = …", never ∞); ratios are `na` when sd or downside deviation is 0 or n < 30; Calmar needs a calendar span and is not computed on charts with < 1 year of trials.
  - No normality: VaR/CVaR are empirical quantiles of R, never `μ − z·σ`. Sharpe and Sortino are per-trade and not annualised: annualising needs non-overlapping trials at a fixed frequency, which ledgers do not have.
  - Path dependence: MDD grows with the number of trials even with zero edge. On a null net ledger (RR 2, CRR 0.05) the median MDD is 16.9R at n = 100, 39.0R at n = 400 and 105R at n = 1,600 (D6), so MDD and recovery factor are comparable only at equal n.
  - Knowable: as trials resolve; nothing is backdated.
- **Required data:** ledger trials (M21) or the Phase 6 strategy twin.
- **Pine v6 availability:** in an indicator, arrays or running sums over the ledger (feasible). In the strategy twin, `strategy.grossprofit`, `strategy.grossloss`, `strategy.wintrades`, `strategy.losstrades`, `strategy.max_drawdown`, `strategy.max_runup` [docs: reference/strategy.md:95-323], and the tester report shows profit factor, Sharpe and Sortino [docs: concepts/strategies.md:117-123]. Calmar is not built in. Exposure across symbols and correlated risk need the user's open positions, which Pine does not see.
- **Proxy limitations:** R-multiple statistics ignore sizing and compounding, so they are not account statistics; overlapping trials inflate n; ratio statistics have wide sampling error at per-chart n.
- **Useful when:** Phase 6 reports at LOW/BASE/STRESS cost, with block-bootstrap CIs, compared at equal n.
- **Fails when:** small n; regime changes; many variants are compared (selection); MDD compared across charts with different n.
- **Validation experiment:** unit tests on hand-computed ledgers (the D6 example). Pass: exact. No forecasting hypothesis applies.
- **Existing evidence:** none beyond the ledger results above (trade_mgmt B2; E12; E16). The definitions are standard [general knowledge; bibliographic origins of the Sharpe, Sortino and Calmar ratios not opened: unverified].
- **APEX recommendation:** win rate, W̄, L̄, PF and n beside ledger R̄ net: INCLUDE-OPTIONAL (M21 debug panel), with the cost-scenario label. Sharpe, Sortino, Calmar, MDD, recovery factor, VaR/CVaR: RESEARCH-ONLY (Phase 6 strategy twin and offline reports), never on the chart. Exposure and correlated risk: EXCLUDE from the indicator (positions unknown); user-guide note only. Redundancy: all are functions of the same trials as R̄; none may enter a score.
- **Sources:** APEX ∞ §20, §20.1; Pine docs reference/strategy.md, concepts/strategies.md [docs]; `r10c_math.py` D6.

### Funding and carry costs (perpetuals, FX rollover)
- **Classification:** E; strong (mechanism).
- **Definition:** Periodic payments for holding a perpetual swap (funding) or a spot FX position past the rollover (swap/rollover interest).
- **Market mechanism:** Binance-style funding `F = P̄ + clamp(0.01% − P̄, ±0.05%)` per 8 hours, settled at 00/08/16 UTC, with faster intervals when the rate is capped [study: x1_positioning §1.8] (**[R10]** the interval clause added; a fixed 8-hour count undercounts settlements then); the base rate 0.01% per 8 hours is 1 bp per settlement. FX rollover interest depends on the rate differential and the broker [unverified magnitudes].
- **Mathematical implementation:** `c_fund,bp = 10⁴ · Σ_{k crossed} side·F_k` for a perp position held across settlements k (positive = cost for longs when F > 0). Added to c only for plans whose horizon crosses a settlement. Source: requested premium index (approximate funding estimate) or a user input (bp per 8 h). Knowable: last settled F.
- **Required data:** premium index or user input.
- **Pine v6 availability:** `request.security("BINANCE:BTCUSDT_PREMIUM", …)` (units to check) [study: x1_positioning §3]. Feasible.
- **Proxy limitations:** venue-specific; estimated, not the settled rate.
- **Useful when:** multi-hour perp holds.
- **Fails when:** intraday scalps that cross no settlement (cost 0).
- **Validation experiment:** none needed beyond a unit test of the arithmetic.
- **Existing evidence:** [study: x1_positioning] formula and settlement times.
- **APEX recommendation:** INCLUDE-OPTIONAL (M22), default user input 1 bp per 8 h on perps, off elsewhere. Redundancy: none.
- **Sources:** study x1_positioning §1.8, §3.

### Kelly sizing, risk of ruin, VaR/CVaR on the chart
- **Classification:** A; strong (theory); not applicable at geometric win rates.
- **Definition:** Growth-optimal fraction `f* = p − (1 − p)/RR`; probability of ruin; value at risk.
- **Market mechanism:** With p from geometry, `p = BE` and `f* = 0`; a ledger p with wide CIs invites over-sizing [study: trade_mgmt §1.19].
- **Mathematical implementation:** not implemented in Pine; documented in the user guide; Phase 6 may report risk-of-ruin for a strategy twin.
- **Required data:** a calibrated p (not available on chart).
- **Pine v6 availability:** computable but misleading.
- **Proxy limitations:** n/a.
- **Useful when:** offline portfolio analysis.
- **Fails when:** shown with uncalibrated p.
- **Validation experiment:** none.
- **Existing evidence:** [study: trade_mgmt] §1.19.
- **APEX recommendation:** EXCLUDE from the chart; RESEARCH-ONLY offline. Redundancy: none.
- **Sources:** study trade_mgmt §1.19; APEX ∞ §20.

### Incomplete-estimate labelling (data-quality states of the risk readout)
- **Classification:** E (spec requirement: "where necessary inputs are unavailable, label the estimate as incomplete"); no evidence grade applies.
- **Definition:** Every risk/tradeability readout carries a state that says which inputs are real, estimated or missing.
- **Market mechanism:** not a market mechanism; honesty about inputs (spec 13.2: "a module with missing or unreliable data must not silently contribute a normal score").
- **Mathematical implementation:**
  - Flags: `costSrc ∈ {USER, PRESET, NONE}`, `stopSrc ∈ {STRUCT, ATR_FALLBACK, NONE}`, `tgtSrc ∈ {DOL, EM_ONLY, NONE}`, `evSrc ∈ {LIST, LIST_STALE (last entry older than 45 days), NONE}`, `emSrc ∈ {LEARNED, PRIOR}`, `dataOK` (no data gap/frozen bars in the ATR window; volume trust where used).
  - State: COMPLETE if costSrc = USER, stopSrc = STRUCT, tgtSrc = DOL, evSrc = LIST (or the profile has no scheduled-event preset), emSrc = LEARNED, dataOK. ESTIMATED if any input is a preset/prior/fallback but none is NONE. INCOMPLETE if any is NONE.
  - **[R10] Correction: completeness is per readout, not global.** Read literally, the rule above makes the whole readout INCOMPLETE when there is no event list or no target, and the next bullet then switches the cost veto off. Most users will have no event list, so the CRR gate would almost never act. It also contradicts this document's own rule ("No target: … CRR is unaffected") and E12 C4. The rule is therefore:
    - **CRR gate and drag**: INCOMPLETE only if costSrc = NONE or stopSrc = NONE (then CMR is shown as context), or if `dataOK` is false inside the plan horizon (E12 C4 item 8); ESTIMATED if costSrc = PRESET.
    - **R:R and BE**: additionally INCOMPLETE if tgtSrc = NONE.
    - **Event part**: evSrc = NONE or LIST_STALE gives the label "event risk unknown" (E12 C4 item 6). It never makes the gate INCOMPLETE and never implies "no event".
    - **CMR and EM**: emSrc = PRIOR → ESTIMATED.
    - **[R10, 2026-12-03] Two E12 C4 rules the draft lacked:** fewer than 100 bars of history makes CMR/EM INCOMPLETE (C4 item 5); an unknown session template (non-CME or irregular `syminfo.session`) makes the gap-risk part INCOMPLETE and switches the thin-window multiplier off with a label (C4 item 7).
    - The registry weight `w_q` below uses the state of the CRR gate.
  - Display: `TRADEABILITY MARGINAL · est. (costs preset, events unknown)`; INCOMPLETE readouts never trigger the cost veto in either direction (they cannot make a signal look tradeable) and are excluded from net statistics unless the user opts in. **[R10]** Exception, following E12 C1's order (worst reason wins): a tier-A event POOR state ranks above "INCOMPLETE (no structural stop)", so the event veto still applies when the stop is missing. Only "INCOMPLETE (no cost model)" outranks everything.
  - **[R10]** Event-list staleness: E12 C4 uses "older than the chart's last bar"; this draft uses "last entry older than 45 days". Phase 4 must pick one (open question 8).
  - Feature-registry weight: `w_q = 1.0` COMPLETE, `0.7` ESTIMATED, `0` INCOMPLETE for any score that uses tradeability (Setup Quality).
  - Knowable at the confirming bar.
- **Required data:** the flags above.
- **Pine v6 availability:** feasible.
- **Proxy limitations:** none.
- **Useful when:** always.
- **Fails when:** never; it can only be ignored.
- **Validation experiment:** red-team fixtures (APEX ∞ §29): missing volume, zero costs, no target, empty event list, data gap. Pass: each produces the expected state and no normal-weight contribution.
- **Existing evidence:** spec requirements; study asset_specific (volume dead test) and doc 01.
- **APEX recommendation:** INCLUDE-CORE (M22, M15, M25). Redundancy: shares the data-quality weight mechanism of the feature registry; one mechanism, not a second one.
- **Sources:** APEX_ULTIMATE_SPEC §13.2, §16; APEX ∞ §22 (missing-data states).

---

## 4. Interactions and redundancy

1. **One tradeability group.** CMR, CRR, the drag, the minimum-viable-stop warning and net R:R all derive from the same four inputs (c, EM, S, D). The registry holds them as one group with one gate (CRR) and several reason codes. Setup Quality may read the gate once; it must not add points for "good R:R" (display only). **[R10]** TQ is withdrawn (E12) and appears nowhere.
2. **Costs vs granularity vs fill certainty.** `c_A = c_t/G`; low G also means uncertain limit fills (doc 16). Show both, but only the cost channel enters the gate; fill uncertainty is a flag.
3. **Event windows** affect variance (doc 09), cost (here), sweep weights (doc 03/05) and ledger tags (M21) through one object. Forecast Quality may be lowered by the variance multiplier; it must not also subtract a separate "news" penalty.
4. **Session thinness** raises costs and lowers EM; both effects are real and point the same way, but the session clock is one input — document that CMR's session dependence is partly the volatility clock already used elsewhere.
5. **Gap risk** appears in the realistic-loss figure here and as a flag in doc 16; it is one estimate.
6. **R:R and DOL distance.** The DOL engine's distance features (doc 03, E3: log distance in ATR) must not be re-added to the Draw Score through R:R or a "target within EM" flag. Tradeability is used for permission only, never for target ranking. **[R10]** The draft's version of this rule referred to TQ, which is withdrawn; the reward cap min(D, EM) was never tested on its own (E12 C6), so "target within EM" stays context.

---

## 5. Data requirements and assumptions

- **Inputs:** cost settings (or presets); plan stop and target from M19/M17; ATR and volatility clock from M09; session profile from M02/M12; the event lists; cash risk (optional).
- **Assumptions:** costs are BASE presets until the user enters values; spread/slippage are not observable; session and event multipliers are assumptions; EM is typical movement; driftless geometry is the benchmark for R:R.
- **Measured here:** CMR tables and session dependence [R4a-T1]; EM multipliers [R4a-T1b]; gap sizes [R4a-T2]; event-window profiles [R4a-T3]; the failure of bar-based spread estimators [R4a-T4]. **[R10]** Measured in E12 (COMPLETE): the out-of-sample failure of TQ, the CRR cost channel, structural-stop gap-through rates and event-day stop overshoots.
- **Not available:** quotes, broker fills, fee tiers, economic calendars, funding settlements across venues, equity/ETF intraday data.
- **What the frozen DOL Engine v2 does (lines from `brief/baseline_v2.pine`):**
  - It has no spread, slippage or commission model: no cost input exists, and "cost" appears only as the volume-profile "path cost" (lines 23, 151).
  - Its ledger books gross R: target = `rr0`, stop = −1R, gap = R at the open, time exit = R at the close (1451-1458).
  - Its label and HUD expectancy `EV = invWin·invRR − (1 − invWin)` (2245-2246, 2359-2363) is gross of costs. The study showed it is a geometric artefact (corr +0.02 with realised R on 163,249 records [study: trade_mgmt]).
  - Its alert text prints "PoT xx%" (2081), a probability label for an uncalibrated model.
  - APEX keeps the ledger mechanics (doc 16 §6.1), adds this document's cost model to every R statistic, replaces the EV readout with ledger R̄ net ± SE, and leaves the PoT wording to the calibration owner (doc 13).

---

## 6. Limitations and failure modes (asset classes, sessions, DST)

- **Futures (E-mini vs micro):** micros pay similar commissions on a tenth of the tick value: BASE RT 3.46 ticks (MES) vs 2.46 (ES), 6.14 (MNQ) vs 3.65 (NQ). On 1m charts MES CMR is 0.29 and ES 0.21 [R4a-T1]; both are POOR as context under the E12 C2 CMR bands (POOR ≥ 0.135). **[R10]** The draft called ES MARGINAL under its provisional 0.10/0.25 bands, which E12 replaced. At the structural stop, CRR is POOR on 51% (NQ) to 80% (MES) of 1m E-mini bars (E12 C2). Thin Globex hours raise costs beyond the constant-spread numbers.
- **FX futures and spot:** 6E 1m cost ≈ 0.96 ATR (**[R10]** the draft said 0.97 here and 0.96 above; `out_t1.txt` gives 0.964); spot FX costs depend on the broker; rollover windows; no real volume for volume-weighted cost models.
- **Crypto:** taker fees dominate: MBT/BTC at 12.5 bp RT is 1.36 ATR on 1m, CMR 0.80 (POOR), 0.35 on 5m, 0.19 on 15m, 0.12 on 1h spot BTC [R4a-T1]; maker rebates change this but bring non-fill risk; funding adds cost on holds; weekend liquidity is thin; no circuit breakers.
- **Equities/ETFs:** no local data; costs are bp assumptions; every open gaps (gap risk dominates for overnight holds); earnings are scheduled events (`earnings.future_time`), halts are not.
- **Event calendars:** never computed; user lists go stale; release shifts happen (study asset_specific H2); FOMC calendars get revised.
- **DST:** event times are entered in an IANA zone and parsed with `timestamp(tz, …)`; a list entered in UTC would be off by one hour for half the year. Thin-window clocks use exchange time.
- **Statistical:** the CRR bands are fixed conventions whose direction E12 confirmed out of sample (the A10 decision rule was missed on power); the CMR bands are derived, not tested; per-chart R̄ needs hundreds of independent trials for ±0.1R precision.

---

## 7. Recommendations for APEX (ranked)

| Rank | Recommendation | Decision | Module |
|---|---|---|---|
| 1 | Round-trip cost model with LOW/BASE/STRESS scenarios; every net number labelled | INCLUDE-CORE | M22, M21 |
| 2 | Asset-class cost presets labelled ESTIMATED until the user enters costs | INCLUDE-CORE | M22 |
| 3 | Tradeability group (E12 C1): CRR gate (OK < 0.05, POOR ≥ 0.10) with the drag reason code, CMR as context (E12 C2 bands), event and gap flags; veto POOR → NEUTRAL in BALANCED | INCLUDE-CORE | M22, M19, M23 |
| 4 | Incomplete-estimate state machine (COMPLETE / ESTIMATED / INCOMPLETE) with registry weights | INCLUDE-CORE | M22, M15 |
| 5 | Manual event windows (tiered lists, default windows from T3), event-in-horizon alert | INCLUDE-CORE | M22, M09, M21, M24 |
| 6 | Net R:R and net breakeven beside the driftless race probability; no model EV | INCLUDE-CORE | M22, M19 |
| 7 | Available movement EM_H from hour-slot median MFE/ATR (prior 1.4) | INCLUDE-CORE | M22 |
| 8 | Minimum viable stop warning (`S_min = c/0.10`) | INCLUDE-CORE | M22 |
| 9 | Hold-through-break gap risk in the realistic-loss line | INCLUDE-CORE | M22 |
| 10 | Ledger R̄ net ± SE (drift-adjusted) | INCLUDE-CORE | M21 |
| 11 | Session cost multiplier (assumption) | INCLUDE-OPTIONAL | M22 |
| 12 | Recurring "possible event" slots | INCLUDE-OPTIONAL | M22 |
| 13 | Position size from cash risk (incl. costs) | INCLUDE-OPTIONAL | M22 |
| 14 | Funding cost on perps | INCLUDE-OPTIONAL | M22 |
| 15 | Kelly / risk of ruin / VaR on chart | EXCLUDE (offline only) | — |
| 16 | Spread estimated from OHLC | EXCLUDE | — |
| 17 | TQ = (min(D, EM) − c)/(S + c) as a gate or score (**[R10]** failed E12 H3a, reversed in 14 of 25 cells) | EXCLUDE | — |
| 18 | **[R10]** Win rate, W̄, L̄, profit factor and n beside ledger R̄ (cost-labelled); Sharpe/Sortino/Calmar/MDD/VaR only in Phase 6 reports | INCLUDE-OPTIONAL (panel) / RESEARCH-ONLY | M21 |

---

## 8. Open questions and Phase 6 experiments

1. **R4A-X13 (= E12 H3a, pre-registered).** OOS mean R_net(bottom TQ tercile) − mean R_net(top tercile) < 0; supported if in ≥ 60% of evaluable random-direction cells and ≥ 2 instruments other than NQ/MNQ; BH q = 0.10. E12 H3b (gross) expected null. **[R10] RUN: NOT SUPPORTED, reversed** (0 of 25; 14 of 25 significantly the other way). TQ withdrawn.
2. **R4A-X14 (= E12 H3c).** OOS mean R_net in the POOR band < 0 with CI excluding 0. **[R10] RUN:** 6 of 25, uninformative.
2b. **[R10] E12 A10 H3e (CRR confirmation).** CRR-POOR worse than CRR-OK on fresh NQ 2026 data in ≥ 2 of 3 NQ cells: RUN, not supported by the rule (1 of 3) but the same sign in every evaluable cell. A replication with more POOR trades (a longer 15m sample) is the open follow-up.
3. **R4A-X09 Event windows.** Tier-A trials worse calibrated; exclusion improves Brier ≥ 0.5%.
4. **R4A-X16 Cost robustness rule.** Every Phase 6 "positive after costs" claim must hold at STRESS.
5. **R4A-X17 EM calibration.** Hour-slot `m_h` vs constant 1.4: pinball loss.
6. **R4A-X15 Session spread multiplier.** Needs quotes (NOT RUN).
7. **R4A-X12 Preset realism.** Needs fills (NOT RUN).
- Open questions: should EM come from the volatility engine's forward variance (doc 09) instead of empirical MFE medians? Are the CMR bands asset-class specific (crypto maker vs taker)? How should a POOR veto interact with FAST mode (default off)? What is the right staleness rule for event lists (45 days proposed here; E12 C4 uses "older than the chart's last bar")?

---

## 9. Sources

**Opened in this session:**
- Pine Script v6 docs mirror: reference/syminfo.md (mintick, pointvalue, mincontract); reference/str.md, reference/time.md (`timestamp(timezone, …)`), reference/earnings.md:45; concepts/strategies.md:1872-2053 (commission, slippage, unfilled limits); reference/strategy.md:338-360 [docs].
- CME contract specifications (tick values) for ES, MES, NQ, MNQ, YM, RTY, GC, SI, CL [verified-web; see doc 01].

**Search summaries:** Federal Reserve FOMC meeting calendars 2023-2025 (federalreserve.gov; dates used: 2023-02-01, 03-22, 05-03, 06-14, 07-26, 09-20, 11-01, 12-13; 2024-01-31, 03-20, 05-01, 06-12, 07-31, 09-18, 11-07, 12-18; 2025-01-29, 03-19, 05-07, 06-18, 07-30, 09-17, 10-29, 12-10) [search-summary].

**Project files:** `apex/research/experiments/E12_tradeability.md` (pre-registration A3 costs, A4 move, A7 TQ and H3a-d; **[R10]** now COMPLETE: results B0-B4, deliverables C1-C6, addendum A10); `dev-notes/HANDOFF.md` (E1, E3, E4, E12 and E15 results).

**Study reports:** trade_mgmt.final.md (§1.1-§1.19, B1-B2, TM-1, TM-8, P2, P16 and its fee-schedule sources); skeptic.final.md (§1.31 costs, Mesfin 2026, open-source sweep test; SKEP-4); asset_specific.final.md (§1.4, §1.6, ASSET-5, C4, E1, E2, F3, H2 and its literature: Ederington & Lee 1993/1995, Scholtus et al. 2014, Lee 2012, Kurov et al. 2019); x1_positioning.md (§1.8, §3 funding and request patterns); x1_tv_validation.md (power, cost in R); orderflow_micro.final.md (§1.4-§1.5).

**My tests:** `$SP/r4a_tools/` — `t1_cmr.py` (→ `out_t1.txt`, `out_t1_cmr.csv`, `out_t1_sess.csv`), `t1b_emratio.py` (→ `out_t1b.txt`, added 2026-11-29), `t2_gaps.py` (→ `out_t2.txt`), `t3_events.py` (→ `out_t3.txt`), `t4_spread.py` (→ `out_t4.txt`). Re-run 2026-11-29 with identical outputs (`rerun/`).

**Search summaries (2026-11-29):** micro-contract tick values (MYM $0.50, MGC $1.00, MCL $1.00) and 6E ($6.25) — sources listed in doc 01 §9.

**Frozen baseline:** `brief/baseline_v2.pine` lines 23, 151, 375-395, 1425-1459, 2080-2081, 2110-2130, 2245-2246, 2359-2363 (read in this session).

**Opened by R10 (2026-12-01):** CME contract-spec pages for MYM, M2K, MGC, MCL, 6E and MBT (tick values $0.50, $0.50, $1.00, $1.00, $6.25 and $0.50) [verified-web; see doc 01 §9]. They supersede the 2026-11-29 search summaries above.

**Opened by R10 (2026-12-03), Pine docs mirror:** reference/time.md:81-83 (`time_close`), 207-210 (`hour(time, timezone)`), 417-427 (`timestamp(timezone, …)`); reference/str.md:468-483 (`str.tonumber` returns `na` on malformed input); reference/strategy.md:95-323 (`strategy.grossprofit`, `grossloss`, `wintrades`, `losstrades`, `max_drawdown`, `max_runup`), 336-360 (signature, `slippage` const int); reference/syminfo.md:110-116 (`mincontract`); reference/earnings.md:45-51; concepts/strings.md:7 and concepts/inputs.md:303 (40,960 characters); concepts/strategies.md:117-123 (profit factor, Sharpe, Sortino in the tester report), 1872-2053 [docs].

**Unverified (general knowledge, not opened):** crypto exchange fee levels (spot 10 bp, perp 5 bp taker), spot FX all-in 1-pip cost, equity bp costs and regulatory fees, FX rollover interest magnitudes. (**[R10]** The M2K tick value was removed from this list: verified-web.)

---

## Red-team review (R10)

Reviewer: R10, independent red team and QA. I did not write this document. The first pass (2026-11-30 to 2026-12-01) made the in-place corrections marked **[R10]** but stopped before this section. A completion pass on 2026-12-03 re-checked those corrections, made the fixes marked **[R10, 2026-12-03]** and wrote this section.

**Verdict: pass with fixes.** The cost arithmetic, the presets and every measured number I sampled are correct, and the document is honest about what is an assumption. The substantive problems were:
- it predated E12, so it promoted a tradeability metric (TQ) that E12 then showed ranks outcomes backwards;
- its completeness rule would have switched the cost veto off for most users;
- several edge cases in the event-window and ledger formulas;
- one statistical-validity error (a repeated-look 2·SE colour rule);
- the APEX ∞ §20 performance statistics were missing.

**Scripts and outputs.** Folder: `/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/r10_mech_tools/`.
- `math_checks.py` → `out_math_checks.txt` (M1 presets, M2 breakeven, M9 cost in ATR, M10 session ratios).
- `r10b_math.py` → `out_r10b_math.txt` (B1 money per round trip, B2 band edges, B3 conventions, B4 L_real, B5 sizing).
- `r10_checks.py` → `out_r10_checks.txt` (C1 10:00 control on NQ 1m, C4 median of ratio vs ratio of medians).
- `r10c_math.py` → `out_r10c_math.txt` (D1-D6, 2026-12-03).
- `rerun_r10c/`: the author's T1 (`t1_cmr.py`, with both CSVs) and T3 (`t3_events.py`) re-run with the E12 virtualenv on 2026-12-03. Both are byte-identical to `r4a_tools/out_t1*.{txt,csv}` and `out_t3.txt`; T3 differs only by pandas deprecation warnings, which went to stderr.

### What was checked
- **Format.** All 15 feature entries (14 by the author and one added by R10) carry all 13 fields in order (`fields_check.py`).
- **Spec coverage.**
  - APEX_ULTIMATE_SPEC §16: every listed item is covered. Execution delay is covered through doc 16's timing contract.
  - APEX ∞ §15.1, §20.1-§20.3 and Module 22: covered.
  - The APEX ∞ §20 list of performance statistics (win rate, average win and loss, maximum drawdown, recovery and profit factor, Sharpe, Sortino, Calmar, tail risk, exposure, correlated risk) was covered nowhere in `MARKET_KNOWLEDGE_BASE`. It is now a feature here.
- **Arithmetic, all recomputed:**
  - every preset row (BASE, LOW and STRESS; the micros and 6E; crypto 12.5/17.0 and 22.5/27.0 bp) and the BASE dollar figures;
  - the MNQ 2-point friction (8 ticks, between BASE 6.14 and STRESS 9.64);
  - the drag at the band edges (0.048R and 0.091R);
  - the derived CMR bands (CRR = 0.737·CMR, so 0.068 and 0.136);
  - BE_net in the display example (32.3%);
  - BE at R:R 1.6 and c 0.04 (38.5% → 40.0%);
  - Kelly f* = 0 at p = BE;
  - the L_real example, gross and net;
  - the sizing examples.
- **Author's measurements against the raw outputs:**
  - all 48 CMR table cells;
  - the cost-in-ATR values and the shares of 1m bars where ATR < cost;
  - the session ratios (2.6-3.7× on the index futures; 6E 1.78, MBT 1.73);
  - every T1b multiplier, the 36-cell median and range (1.441, 1.327-1.656), the session blocks and the NY_PM range 1.19-1.29;
  - the full T3 event table and its window ratios;
  - the RTH-only overnight 63-72% and the weekend 13.6%/0.95R and RTH 65.8%/1.66R gap figures (`out_t2.txt`).
  - All match.
- **E12 (`apex/research/experiments/E12_tradeability.md`):**
  - A3 presets; B0 verdicts (H3a 0 of 25 and 14 of 25 reversed; H3b 17 of 25; H3c 6 of 25; H3d 23/23/3 of 25; H3e 1 of 3; H3f);
  - the T3d quintiles; ρ(TQ, CRR) +0.56 to +0.82;
  - the C2 POOR shares (51-80% / 22-49% / 10-27% / 2-14%; BTC 99/92/73/48%);
  - the C5 gap defaults and the T4b rates;
  - the T4d stop hits (0.69/0.68 vs 0.28/0.45) and the T4e decay (FOMC 2.71 at +120 min).
  - All match.
- **Study reports:**
  - trade_mgmt: B2 n = 61,804/109,999; P16 $2.80-$5.76; 0.027R/p90 0.109R and the per-symbol values; 0.087R; 0.009R; 163,249 records and +0.02; −0.39R; 50/120/230/580 trades; −2.1/−1.9 pp; −0.036 to +0.312; −0.12R; Lo & Remorov via abstract;
  - skeptic §1.31/C21: 0.07-1.50 points, the 2-point friction, and the quoted 10%-of-risk sentence;
  - asset_specific: C4 (BidFX < 0.6% for 16:00-18:00 ET; Krohn et al.), F3 (13-16%), H2 (the three shutdown dates; the 2027 revision on 2026-11-12), E1, E2 and the §1.6 literature (study-verified via abstracts);
  - x1_positioning §1.8 (the funding formula and settlements) and §3 (40,960 characters);
  - x1_tv_validation (MDE 5.5-9.5 pp);
  - HANDOFF E1 (0 of 99), E15 (slope 0.51-0.73) and E16 (no setup type beats random after costs).
  - All match.
- **Pine docs:** each citation listed under "Opened by R10 (2026-12-03)" in §9 was opened, and each matches the use made of it.
- **Frozen v2** (`brief/baseline_v2.pine`): lines 23, 151, 1451-1458 (gross ledger R), 2080-2081 ("PoT %" alert), 2245-2246 and 2359-2363 (gross EV) all match §5.

### Changes made (in place)
First pass (2026-11-30 to 12-01), marked **[R10]**:
1. **E12 integrated.** The draft called E12 NOT RUN; it is COMPLETE.
   - TQ is reclassified C with no evidence (H3a reversed in 14 of 25 cells) and withdrawn from the definitions, the bands, the state machine, the interactions and the recommendations (rank 17: EXCLUDE).
   - E12 C1 replaces it: the CRR gate, the drag reason code, CMR as context and R:R as display only.
   - The provisional CMR 0.10/0.25 and TQ bands are replaced by the E12 C2 bands.
   - The validation experiments and §8 now carry their results.
2. **One R_net convention** (`(R_gross − c_R)/(1 + c_R)`, so a stop-out is −1R net) across the cost model, R:R and the ledger.
3. **BASE dollar figures** corrected to $30.76, $4.32 and $18.26. The draft multiplied rounded tick totals.
4. **Session multiplier.** The text and the formula now agree: it applies to spread and slippage.
5. **Contract facts.** The micro and 6E tick values are now verified-web (CME pages opened 2026-12-01).
6. **EM.**
   - The thin-window block is not uniformly low (GC 1.91, MBT 1.51).
   - The median-of-ratio vs ratio-of-medians gap is 0.268 at most, not "up to 0.4".
   - EM's calibration test is low priority now that no gate reads EM.
7. **BE_net** in the display example is 32%, not 31%. A "%" label on the driftless race probability now needs doc 13's calibration gate (E15).
8. **Event inputs.**
   - Malformed lines are skipped and counted.
   - The FOMC post-window is 120 min (E12 T4e/C5), not 90.
   - The 10:00 "no elevation" evidence is corrected: its baseline window contains the 09:30 open. The minute-level check gives 1.34×.
   - The E12 event results are added.
9. **Volume-relative session multiplier:** the reference volume is defined, a zero guard is added, and the √ link is labelled an assumption.
10. **L_real** is relabelled "stop loss + gap allowance", not a worst case.
    - The conditional loss given a stop-out and the net-R form are given.
    - E12 C5 priors are used until a break class has ≥ 30 gaps, read at the plan's stop size.
11. **Position size** floors to `mincontract` steps with an epsilon. The other APEX ∞ §20.2 sizing rules are added, all informational.
12. **Ledger.** The MDE figure applies to hit rates, not R̄.
13. **Completeness is per readout,** not global. The literal rule would have made the gate INCOMPLETE, and the veto inactive, for every user without an event list. A tier-A event POOR state outranks a missing stop. The conflicting staleness rule is flagged for Phase 4.
14. **§4 and §6:** TQ references removed; ES 1m CMR is POOR, not MARGINAL, under the E12 bands; 6E is 0.96 everywhere.

Completion pass (2026-12-03), marked **[R10, 2026-12-03]**:

15. **Sizing example.** MES now uses its own BASE cost (3.46 ticks): raw 9.20 → 9. The example had applied the ES cost and printed 9.42 (D1).
16. **Event-window membership** now tests interval overlap, `time < e + post and time_close > e − pre`. The open-time rule missed the release bar on any chart coarser than `pre` (D2). A fallback is given for a `na` `time_close`.
17. **Event-in-horizon alert.** The window now starts at the confirming bar's `time_close`. The old window counted an event that had already printed inside the confirming bar.
18. **Ledger colour rule.** A fixed |R̄| > 2·SE rule is a repeated-look test.
    - Skeptic: 13.5% false "✓" on real null paths.
    - R10 null simulation: 33% of paths cross at some look against 4.5% at one look (D5).
    - The rule is replaced by an anytime-valid bound (CAL-2), with the caveat that colour means "outside the band", not edge.
19. **Grades.**
    - Recurring "possible event" presets are downgraded from moderate to weak (E12: all-weekday 08:30 is 1.45×, "weak").
    - Commissions are split: mechanism strong; preset levels moderate (P16's own grade).
20. **Convention wording.** The draft's `−c_R` drag is exact in units of S (the trade_mgmt §1.18 convention). The note no longer calls it an overstatement without saying the unit differs.
21. **Funding** settles at faster intervals when the rate is capped (x1_positioning §1.8).
22. **E12 C4 items 5 and 7** were added to the incomplete-estimate rules: fewer than 100 bars; unknown session template.
23. **New feature: performance and portfolio risk statistics.** It has all 13 fields.
    - Identities PF = pW̄/((1 − p)L̄) and PF > 1 ⇔ E > 0. Worked example: net PF 0.929 and E −0.0476R at CRR 0.05 (D6).
    - Guards: PF `na` with no losses; ratios `na` at sd 0 or n < 30.
    - No normality: empirical VaR/CVaR.
    - No annualisation of overlapping trials.
    - MDD grows with n on a null ledger (16.9R, 39.0R and 105R at n = 100, 400 and 1,600).
    - Classification row and recommendation rank 18 added.

### Residual concerns
- **No data behind spread and slippage.** All spread and slippage presets are assumptions: no quote, depth or fill data exists, and R4A-X12 and X15 are NOT RUN. Crypto, FX and equity fee levels are unverified.
- **The CRR bands are conventions.** E12 confirmed their direction out of sample, but the A10 decision rule was missed on power, and the NQ 5m OK band is not calibrated (H3f). The CMR bands are derived, not tested.
- **EM ring buffer is too short on 1m charts.** Pooled up and down, a buffer of 50 values per hour slot holds only about 25 minutes of that slot. On 1m charts `m_h` is therefore a noisy, partly same-day estimate. Phase 4 should size the buffer in days of the slot (for example ≥ 20 days, subsampled) and keep the 1.4 prior until it fills. R4A-X17 is NOT RUN.
- **Event inputs remain proxies.**
  - Staleness rule: 45 days here vs E12 C4's "older than the chart's last bar". Unresolved.
  - The FOMC dates are search-summary grade.
  - The event profiles use proxies (first Friday, Thursday); CPI is not measured.
  - The tier-A POOR part (e − 5 → e + 15) is shorter than the measured elevation (+39 to +41 min). MARGINAL covers the rest; this is a design choice.
- **Two allowances are untested conventions.** L_real halves a two-sided exceedance, which assumes symmetric gaps; that is not tested. The central event-fill convention `R_bar/2` is also a convention (doc 16).
- **`time_close` is not fully documented.** The docs do not say what `time_close` returns for a session's last partial bar. It matters at session ends for the overlap rule and for doc 01's halt edge case; check it in TradingView.
- **The performance-statistics feature has no data behind it.** It rests on standard definitions and R10's simulations. The bibliographic origins of the Sharpe, Sortino and Calmar ratios were not opened.
