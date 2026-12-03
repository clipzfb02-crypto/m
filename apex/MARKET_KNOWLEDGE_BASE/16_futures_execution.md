# 16 · Futures Execution: Orders, Fills, Delay, Slippage and Gap Risk

Author role: R4a, market mechanics, futures execution and transaction costs specialist. Spec coverage: APEX_ULTIMATE_SPEC sections 7 (order types, slippage, queue priority), 16 (execution delay, gaps), 19.1 (realtime vs historical behaviour), 20 (fill assumptions in tests); APEX ∞ §3.2 (order types), §3.3 (impact, implementation shortfall), §20.3 (stop execution, limit non-fill, latency, gap risk) and the warning "never treat a candle touching an entry price as proof a realistic trade would have filled there".

**Evidence tags** are the same as in doc 01: **[R4a-Tn]** = my tests in this session (`/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/r4a_tools/`, written `$SP/r4a_tools/`); **[study: key]** = combined study reports; **[docs]** = local Pine v6 mirror; **[verified-web]** / **[search-summary]** / **[unverified]** as defined there. No quote, depth or fill data exist locally; every slippage number is either a documented assumption or a bar-derived bound, and is labelled so.

**Revision note (2026-11-29, resumed pass).** The first-pass draft was re-verified, not rewritten.
- The test scripts T2-T5 were re-run with identical outputs.
- The Pine docs line citations (concepts/strategies.md:200-207, 1814-1816, 2007-2012; reference/strategy.md:338-360) and the study numbers were re-checked.
- Corrections: the exact-then-through range (65-80%, not 68-80%).
- Additions:
  - CME matching-algorithm facts at search-summary grade;
  - a cross-check of the BASE cost against the 2-point MNQ friction used in the literature;
  - an audit of the fill rules already in the frozen DOL Engine v2 ledger (§6.1), so that APEX keeps what is correct.

**R10 review (2026-11-30).** An independent red-team pass applied corrections in place and kept this structure. **[R10]** marks a correction or a check by that pass. Scripts and outputs: `$SP/r10_mech_tools/`. Each change and the residual concerns are listed in "Red-team review (R10)" at the end. E12 (`apex/research/experiments/E12_tradeability.md`) is now COMPLETE; its results are cited where they bear on execution. **[R10, 2026-12-03]** A completion pass fixed the event-bar stop-fill anchor (see the review addendum).

---

## 1. Scope and role in APEX

APEX is an indicator, not an execution system. It still has to be honest about execution in four places:
1. **Outcome ledgers and validation (M21, Phase 6).** Every "target reached", "stop hit", R-multiple or after-cost result assumes a fill rule. A rule that fills on a touch, at the signal close, with no slippage, overstates results; one that is too harsh understates them. The fill contract must be explicit and identical in the in-script ledger and the strategy twin (study x1_tv_validation TVV-1).
2. **Setup Quality and Risk (M19, M22).** A setup's entry type (market after confirmation, limit at a level, stop entry) changes its fill probability, its cost and its risk. The display must say which.
3. **Signals and alerts (M23, M24).** A confirmed signal is knowable at a bar close; the earliest realistic action is after that. Alerts arrive later still.
4. **Risk warnings (M22).** Gap risk over session breaks, event-minute slippage and limit non-fill are known, measurable risks that APEX can flag without pretending to model the order book.

Modules fed: **M21 Calibration** (fill contract), **M19 Setup** (entry-type field, fill probability), **M22 Risk Assessment** (slippage and gap-risk flags), **M23 Signal** (timing contract), **M24 Alert** (latency note), **M26 Debug** (fill-convention diagnostics), and the Phase 6 **strategy twin**.

---

## 2. Classification table

| Concept | Class | Evidence grade | Objectively calculable from bars? | One-line note |
|---|---|---|---|---|
| Market order (price not guaranteed) | E | strong | proxy | Fill = touch price ± spread ± slippage; bars do not show the touch |
| Limit order (price guaranteed, execution not) | E | strong | proxy | Certain fill only on a trade-through; exact touch depends on queue [R4a-T5] |
| Stop (market) order | E | strong | proxy | Becomes a market order at the trigger; slips; fills at the open on a gap |
| Stop-limit order | E | strong | proxy | Can fail to fill on a gap or fast move (non-execution risk) |
| MIT, IOC, FOK, GTC, GTD, OCO/bracket, trailing | E | strong | partial | Logic is modellable; queue and partial fills are not |
| Price-time (FIFO) queue priority | E | strong (mechanism) | no | No queue data in OHLCV. FIFO on the E-mini S&P 500 and most liquid outright futures; allocation (pro-rata) algorithms on SOFR futures [search-summary] |
| Partial fills | E | strong | no | Size and depth not visible |
| Execution delay (decision at bar close → fill later) | E | strong | yes (as a rule) | Earliest fill = next bar open for confirmed signals |
| Alert/webhook latency | E | strong (exists) | no | Not measurable from bars; seconds to minutes |
| Intrabar path ambiguity | A | strong (theory) + moderate (data) | proxy | Shortest-path rule is the Brownian optimum: 0.887 vs 0.806 correct [study: trade_mgmt] |
| Touch vs trade-through hit rule | E + A | moderate | yes | +0.05 to +0.82 pp hit-rate difference [study: x1_tv_validation]; 2.1/G exact-touch share [R4a-T5] |
| Limit fill probability before target, d/(d+e) | A | moderate | yes | Observed 0.696 vs 0.735 model (5m) [study: trade_mgmt] |
| Adverse selection of limit fills | A | strong (concept), weak (measured here) | proxy | Handa & Schwartz; Linnainmaa; not measurable beyond geometry at study sizes |
| Slippage on market/stop orders | E + A | moderate | proxy (assumption) | Needs fills or quotes; scenarios only |
| Gap risk through stops | E + A | strong / moderate | yes | Sizes measured [R4a-T2] |
| Event-minute slippage bound | A | moderate | yes (bound) | Release-minute range p50 308 ticks on NQ first-Fridays [R4a-T3] |
| Stop cascades beyond levels | A | strong (FX) | proxy | Osler 2005; consistent with sweep depth data [study: orderflow_micro] |
| Market impact (square-root law, Kyle λ, Almgren-Chriss) | A | strong (institutional sizes) | no (needs size, depth, participation) | Assumed negligible for 1-10 lots in liquid futures (assumption, no data); owned by doc 02 |
| Implementation shortfall vs arrival price | A/E | strong (definition) | partial | Can be defined against the signal close |
| Bar-based spread estimators (Roll, Corwin-Schultz, Abdi-Ranaldo) | A → C (for this use) | moderate (tested here) | no | Scale with timeframe; they measure volatility, not the spread [R4a-T4] |
| Trailing-stop / partial / break-even grading on bars | A | moderate | no (path artefact) | OHLC path inflates trailing results by +0.016R (3.2 SE) [study: trade_mgmt] |
| TradingView broker emulator assumptions | E (platform docs) | strong | yes | Open-proximity path; no gaps inside bars; gaps fill at open [docs] |
| Bar Magnifier / bar detalization | E (platform docs) | strong | partial | Premium+; coverage limit 100K-200K intrabars [docs via study] |

---

## 3. Features

### Order-type model (what each order guarantees)
- **Classification:** E; strong.
- **Definition:** A table of order types and the single property each one guarantees, used to label APEX setups and to choose the fill rule in ledgers.

  | Order | Guarantees | Does not guarantee | Bar-level fill rule APEX uses |
  |---|---|---|---|
  | Market | Execution (in normal markets) | Price | Next tick after decision; in bars: next bar open ± spread/2 ± slip |
  | Limit buy at L | Price ≤ L | Execution | Filled when low < L − 0.5·tick (trade-through); exact touch = uncertain |
  | Stop buy at S | Triggers at S | Price (becomes market) | Trigger when high ≥ S; fill at max(S, open) + slip; on a gap bar: open + slip |
  | Stop-limit buy (S, L) | Price ≤ L once triggered | Execution | Trigger as stop; fill only if price trades back ≤ L inside the bar range; else unfilled |
  | Market-if-touched | Triggers on a touch of a better price | Price | As a stop in the favourable direction |
  | IOC / FOK | No resting | Fill size | Not modellable (size and depth) |
  | GTC / GTD | Persistence | — | Ledger expiry H bars (vertical barrier) |
  | OCO / bracket | One exit cancels the other | Sequencing inside a bar | Intrabar path rule decides which leg first |
  | Conditional (OTO, contingent on another fill or on a price/time condition) **[R10]** | The child order exists only after its condition is met | Execution of the child; broker-side vs exchange-side handling differs | The child is created at the earliest bar on which the condition is confirmed and fills under its own row's rule from the next price; a child that would trigger inside the parent's fill bar is decided by the intrabar path rule and flagged "same-bar" (the path is inferred, not seen) |
  | Trailing stop | Stop follows the extreme | Path detail | Not graded on bars (path artefact) |

- **Market mechanism:** A resting order supplies liquidity and waits in a queue; a marketable order takes liquidity and pays the spread. On a central limit order book (CME Globex) resting orders at a price are filled by the product's matching algorithm. For the E-mini S&P 500 and most liquid outright futures it is pure price-time priority (FIFO); short-term interest-rate products such as SOFR futures use allocation (pro-rata) steps, where FIFO is applied only to remainders [search-summary: Databento "CME matching algorithms explained"; CME client-site wiki "CME Globex Matching Algorithms"]. Stops are dormant until triggered, then compete as market orders, often in a cascade [study: orderflow_micro §1.3, Osler 2005]. Exchanges add protections (e.g., CME Globex applies protection ranges to market and stop orders) [unverified in this session].
- **Mathematical implementation:** Each APEX setup carries `entryType ∈ {MARKET_NEXT_OPEN, LIMIT_AT_LEVEL, STOP_CONFIRM}` and the fill rule above. Ledgers record `entryType`, the fill price, and whether the fill was certain (trade-through) or uncertain (exact touch). Knowable: the order's existence at the confirming bar's close; the fill on a later bar.
- **Required data:** OHLC; tick size.
- **Pine v6 availability:** pure logic in an indicator; in a strategy twin `strategy.entry/exit/order` with `limit`/`stop` arguments [docs: concepts/strategies.md "Order types"]. Feasible.
- **Proxy limitations:** no partial fills, no queue, no protection ranges, no rejections.
- **Useful when:** labelling setups (`apex/APEX_KNOWLEDGE_BASE/31_SIGNAL_ENGINEERING`), ledgers, the strategy twin.
- **Fails when:** a user's broker uses different trigger prices (e.g., FX stops triggered on bid vs ask) or synthetic order types.
- **Validation experiment:** parity test: the in-script ledger and the strategy twin produce the same fills on the same bars for each entry type (TVV-7). Pass: identical outcomes on ≥ 99.5% of trades; every mismatch explained by a documented rule.
- **Existing evidence:** Pine docs order-type sections [docs]; study trade_mgmt §1.5 (entry models), §1.12 (limit-order risks); study x1_tv_validation §1.7 (fill mapping).
- **APEX recommendation:** INCLUDE-CORE (M19 entry-type field, M21 fill rules). Redundancy: none; it is the vocabulary used by the features below.
- **Sources:** Pine docs concepts/strategies.md §Order types, §Broker emulator [docs]; study trade_mgmt §1.5, §1.12; study orderflow_micro §1.3.

### Execution timing contract (confirmation bar → earliest fill)
- **Classification:** E; strong.
- **Definition:** The rule that says when a signal becomes knowable and when it can first be acted on. Default: a signal confirmed at the close of bar t can be filled no earlier than the open of bar t+1.
- **Market mechanism:** A bar's close is only known when the bar ends. Any action takes time (human reaction, alert delivery, order routing). Filling at the signal bar's close is optimistic; filling at the next open is the earliest realistic price for a market order.
- **Mathematical implementation:**
  - Knowable at `t` (confirmed bar, `barstate.isconfirmed`). Entry reference for forecast grading: `C_t` (the forecast's own unit). Entry reference for trade grading: `O_{t+1}`.
  - Entry-delay effect in R: `ΔR = side · (O_{t+1} − C_t) / risk`. Report mean and mean |ΔR|.
  - With an extra delay of k bars (manual traders, slow alerts): reference `O_{t+k}`; report sensitivity for k = 1, 2.
  - Strategy twin: `process_orders_on_close = true` reproduces the forecast reference (fill "immediately, on the same tick"); the default `false` reproduces the next-open trade reference [docs: concepts/strategies.md:1814-1816].
- **Required data:** OHLC.
- **Pine v6 availability:** `barstate.isconfirmed`, `alert.freq_once_per_bar_close`; strategy parameter `process_orders_on_close` [docs]. Feasible.
- **Proxy limitations:** the next open is itself a bar value; the true fill also pays spread and slippage (features below).
- **Useful when:** every confirmed signal and every after-cost statistic.
- **Fails when:** the next bar is a gap bar (session break, roll); then `ΔR` is large and belongs to gap risk, not to normal delay.
- **Validation experiment:** H: on clean futures data the entry-delay penalty is small relative to cost. Data: C1M 5m and C1H for six CME futures. Metric: mean and mean |ΔR| for random-direction and APEX-signal entries with the engine stop. Pass (descriptive, pre-registered expectation): mean |ΔR| ≤ 0.07R on index futures, and gap-bar entries reported separately.
- **Existing evidence:** [study: x1_tv_validation] T4: entry at the signal close vs the next open: mean ΔR −0.007 to +0.006R; mean |ΔR| 0.030-0.056R (p95 0.088-0.121R) on ES/NQ/RTY/YM/CL; 0.50R on GC 1h (p95 2.97R) because of session and roll gaps on the unadjusted continuous contract. Hit outcomes for fixed-price barriers are identical.
- **APEX recommendation:** INCLUDE-CORE (M23, M21). The ledger grades forecasts at `C_t` and trades at `O_{t+1}`, and labels which. Redundancy: gap-bar entries are routed to the gap-risk feature, not counted as delay.
- **Sources:** Pine docs concepts/strategies.md:198-207, 1814-1816 [docs]; study x1_tv_validation §1.8, §2.3.

### Intrabar path rule (which barrier first)
- **Classification:** A; strong (theory) and moderate (data).
- **Definition:** When a bar's range contains both the stop and the target, a rule decides which was hit first.
- **Market mechanism:** OHLC hides the path. The open, high, low and close occur in an unknown order; the minimal-travel path is the most likely under a driftless diffusion.
- **Mathematical implementation:**
  - Shortest-path rule: bull bar (C > O) → O-L-H-C; bear bar → O-H-L-C. Identity: len(O-L-H-C) − len(O-H-L-C) = 2(O − C) [study: trade_mgmt §1.13].
  - Gaps: a bar that opens beyond a barrier settles at the open.
  - TradingView broker emulator default differs: open closer to the high → O-H-L-C, else O-L-H-C; "no gaps inside each chart bar"; gaps between bars fill at the next open [docs: concepts/strategies.md:200-207].
  - Knowable: at the bar's close (the rule uses the close).
- **Required data:** OHLC.
- **Pine v6 availability:** pure logic. Feasible.
- **Proxy limitations:** irreducible error on double-touch bars (about 11% of extreme orderings are wrong even with the optimal rule).
- **Useful when:** every two-barrier race in ledgers.
- **Fails when:** news bars with whipsaw paths; trailing-stop logic (multiple path-dependent updates inside a bar).
- **Validation experiment:** parity check already done by the study; Phase 6 re-runs it on NQL 1m → 15m. Pass: shortest-path rule ≥ emulator rule in accuracy, and outcome disagreement vs 1-minute truth ≤ 0.3% of trials.
- **Existing evidence:** [study: trade_mgmt] real bars: engine rule 0.881-0.887 correct ordering vs 0.806-0.807 for the emulator rule (5m n = 93,428; 15m n = 32,377; 60m n = 8,211); Brownian benchmark 0.887 vs 0.806; a binned Bayes rule does no better (0.884). [study: x1_tv_validation] on 15m races (10,799 trials, 6 CME futures) the deciding bar touched both barriers in 1.03%; outcome disagreement vs 1-minute truth: emulator 0.19%, colour rule 0.14%, Bar Magnifier 0.02%; WIN|decided moves ≤ 0.05 pp.
- **APEX recommendation:** INCLUDE-CORE (M21). Keep the shortest-path rule; lower-timeframe resolution is not worth a request. Redundancy: none.
- **Sources:** study trade_mgmt §1.13, T1, B3; study x1_tv_validation §1.6, §2.2; Pine docs concepts/strategies.md:200-207 [docs].

### Limit order at a liquidity level: touch vs trade-through and queue uncertainty
- **Classification:** E (queue mechanics); A; moderate (measured shares) [R4a-T5].
- **Definition:** A limit order resting exactly at a level is filled for certain only if price trades through the level by at least one tick. If price only touches the level and reverses, the order fills only if it was near the front of the queue.
- **Market mechanism:** At a price level the resting orders form a queue (time priority on most futures). A touch that prints only a few contracts fills only the earliest orders. Many traders rest orders at the same obvious level (round numbers, prior highs), so a late order is likely at the back. A trade-through means every order at the level was filled.
- **Mathematical implementation:**
  - Granularity `G = ATR14 / tick` (doc 01).
  - First return to a confirmed pivot level L: classify the reaching bar as gap-through (opens beyond), exact touch (extreme within ½ tick of L), through by 1 tick, or ≥ 2 ticks.
  - Empirical law: `P(exact touch) ≈ k / G` with `k ≈ 2.1` for `G ≥ 8`; saturates for coarse grids (6E 1m, G ≈ 3: 45%) [R4a-T5].
  - Fill rules for ledgers:
    - certain fill: trade-through by ≥ 1 tick (`low ≤ L − tick` for a buy limit);
    - uncertain fill: exact touch; ledger records it as **unfilled** in the conservative mode and as filled in the optimistic mode; both are reported;
    - strategy twin: `backtest_fill_limits_assumption = 1` (fill only when price exceeds the limit by one tick, at the limit price) [docs: concepts/strategies.md:2007-2053].
  - Display: when a setup uses a limit at a level and `G < 8`, show "fill uncertain (exact touches ≈ x%)" with `x = 100·min(0.5, 2.1/G)`.
  - Knowable: classification at the close of the reaching bar.
- **Required data:** OHLC, tick size, confirmed levels.
- **Pine v6 availability:** pure logic; strategy parameter `backtest_fill_limits_assumption` (const int) [docs: reference/strategy.md:338, concepts/strategies.md:2007]. Feasible.
- **Proxy limitations:** queue position, displayed depth, hidden/iceberg orders and the size printed at the level are all invisible. An exact touch on a 1-minute bar may have traded thousands of contracts at the level or only one.
- **Useful when:** grading limit entries at pools, FVG edges and round numbers; choosing between a limit and a stop entry; low-granularity charts (FX futures 1m, ES 1m, CL 1m).
- **Fails when:** the user's order is a few ticks inside the level (then the exact-touch problem moves to that price); products with allocation (pro-rata) matching, where fill share depends on order size rather than queue time (SOFR futures [search-summary]; not relevant to the index, metal and energy futures APEX targets).
- **Validation experiment:** R4A-X01 (doc 01): the 2.1/G law out of period. Plus: H: ledgers that count exact touches as fills overstate limit-entry hit rates by about `2.1/G` × (share of touch-and-reverse). Data: NQL and C1M. Metric: difference in win rate between optimistic and conservative fill modes for the sweep → MSS → FVG limit entry (trade_mgmt rules 1.5a). Pass (descriptive): reported per timeframe with bootstrap CI.
- **Existing evidence:**
  - [R4a-T5] First returns to confirmed pivot(3) levels, 2026 C1M: ES 1m (n = 14,824, G 8.4) exact 24.6%, +1 tick 16.2%, ≥ 2 ticks 59.2%, gap-through 0.7%; ES 5m (n = 3,015, G 20) exact 11.0%; ES 15m (n = 989) 5.1%; NQ 1m (n = 14,806, G 39) 5.4%; CL 1m (n = 14,515, G 8.9) 23.8%; 6E 1m (n = 6,697, G 3.0) 45.4%; GC 1m (n = 11,870, G 33) 6.5%. Of exact touches, 65-80% on 1m/5m (68-80% excluding 6E 1m) were traded through within the next 5 bars. An order resting at the level therefore usually gets a second chance to fill, but only as price moves against the entry, which is the adverse-selection case of the next feature.
  - [R4a-T5 fit] median `share × G` = 2.09 (IQR 1.86-2.15) over 12 cells with G ≥ 8 and n ≥ 1,500; log-log slope −1.07.
  - [study: x1_tv_validation] touch minus trade-through hit-rate gap for random levels on the tick grid: ES 5m +0.82 pp (n 16,735), ES 1h +0.26, NQ 1h +0.05, CL 1h +0.34, GC 1h +0.07; largest where the tick is coarse relative to range.
- **APEX recommendation:** INCLUDE-CORE (M21 conservative fill rule; M19 "fill uncertain" flag). Redundancy: G is shared with doc 01 and doc 17; the hit-rule asymmetry (strict trade-through for liquidity targets, touch for stops) already in the engine is consistent with this.
- **Sources:** [R4a-T5] `t5_touch.py` → `out_t5.txt`, `out_t5_fit.txt`; study x1_tv_validation §1.7, §2.1; Pine docs concepts/strategies.md §Slippage and unfilled limits [docs].

### Limit-entry fill probability and adverse selection
- **Classification:** A; moderate (fill law), strong concept / weak measurement (adverse selection).
- **Definition:** For a limit entry e away from the current price, with the target d away in the other direction, the probability that the limit fills before the target is reached; and the risk that fills happen disproportionately when the trade is about to fail.
- **Market mechanism:** A limit order to buy below the market fills only if price falls to it. Price that never falls leaves the trader out of a winning move (non-execution risk); price that falls through the limit fills the order exactly when sellers dominate (adverse execution) [Handa & Schwartz 1996; Linnainmaa 2010, via study trade_mgmt].
- **Mathematical implementation:**
  - Driftless race: `P(fill before target) = d / (d + e)`. Given a fill with stop r from the reference price, `P(target before stop) = (r − e)/(r + d) = 1/(1 + RR_zone)` with `RR_zone = (d + e)/(r − e)`; so `E[R] = 0` before costs [study: trade_mgmt §1.12].
  - Ledger stage (optional): book fill rate vs Σ P(fill) (non-execution) and win|fill vs Σ BE_zone (adverse execution).
  - Knowable: the plan at the confirming bar; the fill and outcome later.
- **Required data:** OHLC; zone and target levels.
- **Pine v6 availability:** pure logic. Feasible.
- **Proxy limitations:** inherits the exact-touch problem; a fill counted on a touch is optimistic.
- **Useful when:** ICT-style retracement entries into a draw-aligned zone (doc 05), Setup Quality (M19).
- **Fails when:** strong trends (drift breaks the driftless law); news.
- **Validation experiment:** H: fill rate within ±4 pp of Σ d/(d+e), and win|fill within ±3 pp of Σ BE_zone, on out-of-period data (NQL 2022-25). Pass: both within bands with bootstrap CIs; a win|fill below BE by more than 3 pp is reported as adverse selection.
- **Existing evidence:** [study: trade_mgmt] T4-A: sweep → MSS → FVG limit entry: fill 0.696 vs 0.735 predicted (5m, 853 setups), 0.752 vs 0.774 (1h, 1,124); 20-26% ran to the target unfilled; win|fill with the FVG stop 0.195 vs 0.181 model (5m), 0.170 vs 0.189 (1h). No measurable adverse execution beyond geometry at these sizes.
- **APEX recommendation:** INCLUDE-OPTIONAL (M19 zone plan, TM-4). Redundancy: the zone's R:R and BE are geometric; they are not evidence of edge and must not add to Setup Quality as if they were.
- **Sources:** study trade_mgmt §1.12, T4-A, TM-4; Handa & Schwartz (1996) J. Finance 51(5), Linnainmaa (2010) J. Finance 65(4) [study-verified via abstracts].

### Market-order and stop-order slippage model
- **Classification:** E (slippage exists) + A; moderate (magnitudes are assumptions with ranges).
- **Definition:** The difference between the decision price (signal close, next open, or stop trigger) and the fill, beyond the half-spread.
- **Market mechanism:** A marketable order consumes the best quote; if the order exceeds displayed size, or the quote moves before arrival, it fills worse. Stops trigger together at obvious levels and in fast markets, so they fill into one-sided flow (stop cascades: an extra +0.27 to +2.35 hundredths of a percent over 15 minutes to 2 hours after crossing FX round numbers [study: orderflow_micro, Osler 2005]).
- **Mathematical implementation:**
  - Per-side cost in ticks for a market order: `c_side = s/2 + ε_m`, with s = quoted spread in ticks and ε_m slippage ticks.
  - Stop order (buy stop at S): `fill = max(S, O_t) + ε_s · tick` on the trigger bar t; on a gap bar `fill = O_t + ε_s · tick`. Bound inside a bar: `fill ≤ high_t` (buy) — the bar range is the worst case.
  - Scenario values (BASE from study E12 A3, LOW/STRESS as sensitivity): `ε = 0.5` tick per side BASE, `1.5` STRESS, `0` LOW (limit-only); spread 1 tick (ES, YM, CL), 1.25 (RTY), 1.5 (NQ, GC) BASE; ×2 STRESS.
  - Session multiplier (assumption, doc 17): `m_sess = 1.5` in thin windows (16:00-18:00 ET, FX rollover), 1.0 otherwise.
  - Event multiplier: inside a scheduled-event window, a buy stop triggered on the release bar fills at `min(max(S, O_t) + R_bar/2, high_t)` (central case) and at `high_t` (worst case); sell stops mirror with `max(min(S, O_t) − R_bar/2, low_t)` and `low_t`. `R_bar = high_t − low_t`. The trade is flagged "event fill". **[R10]** The draft wrote `ε_s = min(R_bar/2, …)`, an unfinished formula, and its central case could fill beyond the bar's extreme when the stop sits near it. The cap at the extreme fixes both. **[R10, 2026-12-03]** The first fix still anchored at S, so on a release bar that gaps beyond the stop it could fill below the open, at a price that never traded (buy stop 100, bar O 105 H 106 L 104: `min(101, 106)` = 101; anchored at the open: 106; `r10c_math.py` D3). The anchor is now `max(S, O_t)`, as in the ordinary stop rule above.
  - Strategy twin: `slippage` argument (const int, ticks; applied to market and stop fills only, "to make the fill price less favorable") [docs: reference/strategy.md:358]; excessive values can fill outside the bar [docs: concepts/strategies.md:2007]. **[R10]** Because `slippage` is an integer, the BASE 0.5-tick slippage cannot be entered as such. The tester also fills market orders at chart (trade) prices, so the half-spread must be added too. Per side: `s/2 + ε` = 1.0 tick for ES, YM and CL (enter `slippage = 1`), 1.125 for RTY and 1.25 for NQ and GC (enter `slippage = 1` and add the remainder as cash commission, `(s/2 + ε − 1) · TV` per contract).
  - Knowable: scenario parameters are inputs; bar-range bounds are known at the bar's close.
- **Required data:** OHLC; user's spread/slippage inputs; event list (doc 17).
- **Pine v6 availability:** pure logic; strategy `slippage` [docs]. Feasible.
- **Proxy limitations:** **no quote data exist on TradingView inside Pine and none locally.** The spread cannot be estimated from bars (next feature, [R4a-T4]). Every slippage number is an assumption until a user enters their own measured fills.
- **Useful when:** after-cost statistics, the tradeability gate (doc 17: CRR), stop placement warnings.
- **Fails when:** size is large relative to displayed depth (impact; out of scope), thin instruments with multi-tick spreads, limit-locked markets.
- **Validation experiment:** H: APEX's BASE assumption is within a factor of 2 of realised slippage for 1-lot ES/NQ/CL market and stop orders. Data: user fill logs or broker execution reports (not available). Metric: median realised slippage in ticks by session. Pass: BASE within [0.5×, 2×] of median realised in RTH; thin-session multiplier within [0.5×, 2×]. NOT RUN (data need: fills or quotes).
- **Existing evidence:** [study: trade_mgmt] with $4.50 per round turn + 1 tick slippage, the engine's 5-minute stop costs a median 0.027R (p90 0.11R); R̄ moves from −0.002 gross to −0.050 net (2 ticks: −0.080); a public Silver Bullet test assumed $4.50 + 2 ticks. [study: skeptic] Mesfin 2026 (14 OHLCV signal families on MNQ 5m, 2021-2025) used a 2-point round-trip friction. That is 8 MNQ ticks ($4.00), between APEX's BASE (6.14 ticks) and STRESS (9.64 ticks) MNQ presets (doc 17), so the BASE preset is not lenient by that benchmark. [R4a-T3] release-minute ranges (event bound, below).
- **APEX recommendation:** INCLUDE-CORE as an explicit, user-editable assumption with LOW/BASE/STRESS scenarios (M22, M21); every net number carries the scenario label. Redundancy: the slippage term is part of doc 17's round-trip cost; do not add it again to a separate "execution risk" score.
- **Sources:** Pine docs reference/strategy.md:338-360, concepts/strategies.md:1872-2053 [docs]; study trade_mgmt §1.18, B2; study orderflow_micro §1.3; study skeptic §1.31; E12 pre-registration A3 (`apex/research/experiments/E12_tradeability.md`).

### Bar-based spread estimators (why APEX does not estimate the spread)
- **Classification:** A for the estimators in their original domain (daily stock data); C for estimating intraday futures/FX spreads from OHLC; moderate (tested here).
- **Definition:** Roll (1984): `s = 2·√(−cov(Δp_t, Δp_{t−1}))`; Corwin & Schultz (2012) two-bar high-low estimator; Abdi & Ranaldo (2017) close-to-mid-range estimator `s² = 4·E[(c_t − η_t)(c_t − η_{t+1})]`, η = mid of high and low.
- **Market mechanism:** Bid-ask bounce induces negative autocorrelation in trade prices and inflates high-low ranges; the estimators back out the spread from those footprints. On fine-grained intraday futures the quoted spread is usually one tick and is swamped by volatility and tick discreteness.
- **Mathematical implementation:** as defined; computed per ET calendar day; converted to ticks (CME), bp (BTC) or pips (EURUSD). Falsification logic: a quoted spread does not depend on the bar length, so an estimate that grows with the timeframe is measuring something else.
- **Required data:** OHLC.
- **Pine v6 availability:** computable (rolling covariances), feasible but not useful.
- **Proxy limitations:** see results.
- **Useful when:** never inside APEX; only as a documented negative result.
- **Fails when:** always on this data (below).
- **Validation experiment:** done (T4). Phase 6 re-run on a quote dataset if one is obtained, to state the true error.
- **Existing evidence:** [R4a-T4] ES (74 days, 2026): Roll 3.1 ticks on 1m, 9.2 on 5m, 15.8 on 15m, 44.4 on 1h; undefined (positive autocovariance) on 32-46% of days. Corwin-Schultz 2.4 → 5.8 → 9.8 → 20.6 ticks; 36-41% of bar pairs negative. Abdi-Ranaldo 1.25, 0, 0, 12.0 ticks (unstable). NQ, CL, 6E, MBT, BTC 1h and EURUSD 1h show the same timeframe scaling (e.g., NQ Roll 15.9 → 167 ticks; BTC 1h Roll 38 bp). The ES quoted spread is normally one tick in liquid hours (practitioner knowledge; not measured here because no quote data exist).
- **APEX recommendation:** EXCLUDE (M22). The spread is a user input with presets (doc 17). Redundancy: none.
- **Sources:** [R4a-T4] `t4_spread.py` → `out_t4.txt`, `out_t4_spread.csv`. Roll (1984) J. Finance 39(4); Corwin & Schultz (2012) J. Finance 67(2); Abdi & Ranaldo (2017) RFS 30(12) [unverified: bibliographic details from memory, papers not opened; the formulas implemented are the standard published forms].

### Gap risk for stops (session breaks, weekends, RTH-only charts)
- **Classification:** E; strong (mechanism). Magnitudes: A; moderate [R4a-T2].
- **Definition:** The risk that a protective stop is jumped by a gap and fills at the reopen, beyond the stop price.
- **Market mechanism:** Stops are dormant orders. When the market reopens beyond them, they trigger and execute at the first available prices; on a stop-limit the order may not fill at all. Weekend news, the daily halt and (for RTH-only traders) the overnight session create these gaps.
- **Mathematical implementation:**
  - For a position held through a break with a stop k·A1h from the pre-break close (A1h = last completed 1-hour ATR14), on the adverse side: `P(through) = P(|gap| > k·A1h)/2` for a random direction; excess loss given a through `exR = (|gap|/A1h − k)/k` in R.
  - Flag `holdThroughBreak` when an open plan's horizon crosses a known break: next daily halt (futures 17:00 ET), Friday close (futures/FX), RTH close (stocks/RTH-only charts). The flag shows the measured per-chart P(through) at the plan's stop distance.
  - Per-chart learning: keep the last 100 gap-bar sizes in ATR units **per break class** (daily halt, weekend, RTH overnight); P(through) is their empirical exceedance at k. **[R10]** One pooled buffer would mix halt gaps (median 0.07 ATR1h) with weekend gaps (median 0.24-1.1) and understate weekend risk.
  - **[R10] Sample sufficiency.** A 5m chart with 20,000 bars holds about 70 trading days, so about 14 weekends; a 1m chart holds 2-3 weekends. Per-chart weekend exceedance is therefore unusable on intraday charts. Until a class has ≥ 30 gaps, use E12's conservative defaults (E12 C5: daily halt P_thr 2%, excess 1R; weekend 15%, 1.5R; RTH-only overnight 33%, 1R) and label them "prior".
  - **[R10] The prior depends on the stop size.** E12 C5's defaults are for 1h-type structural stops. For 5m-type structural stops E12 measured much higher rates: daily halt 3-6%, weekend 18-41%, with a weekend median excess of 2.3-4.1R (E12 C5 table, T4b). A 5m plan held over a weekend therefore carries about 0.4-1.7R of expected extra loss, not the 0.22R of the 1h default (`r10b_math.py` B6). The prior should be read at the plan's stop distance `k = S/A1h` (a lookup by k, interpolated between the two E12 columns), not as one number per break class.
  - Knowable: the break schedule is known in advance from the session; gap sizes are known at each reopen.
- **Required data:** bar times; gap flag (doc 01); the 1-hour ATR14 (A1h).
- **Pine v6 availability:** `time`, session functions; arrays for the last 100 gaps per class. Feasible. **[R10]** On charts below 1H, A1h needs one `request.security(syminfo.tickerid, "60", ...)` call (from the 40/64 budget) or an in-script aggregation of chart bars into hourly true ranges; the draft did not cost this.
- **Proxy limitations:** gap risk is fat-tailed; 100 gaps give an unstable p99. Event-driven weekend gaps cluster in time.
- **Useful when:** swing holds, Friday afternoons, RTH-only charts, stocks.
- **Fails when:** a market closes unexpectedly (outage, halt) — not on the schedule.
- **Validation experiment:** H: the per-chart empirical exceedance at k = 1 ATR1h predicts next-quarter gap-through frequency within its binomial CI. Data: NQL 2022-25 (train on rolling 100 gaps, test on the next 13 weeks). Metric: coverage of the 90% binomial interval. Pass: observed frequency inside the interval in ≥ 80% of test windows.
- **Existing evidence:** [R4a-T2]:

  | Break | Data, n | P(\|gap\| > 0.5 ATR1h) | P(> 1) | P(> 2) | mean excess beyond a 1-ATR1h stop, given through |
  |---|---|---|---|---|---|
  | Daily halt | NQ 2022-25, 585 | 3.9% | 1.2% | 0.2% | 0.53R |
  | Weekend | NQ 2022-25, 154 | 27.3% | 13.6% | 3.9% | 0.95R |
  | Weekend | 6 symbols 2026, 12 each | 42-83% | 25-58% | 8-33% | 1.1-2.8R |
  | RTH-only chart overnight | NQ 2022-25, 758 | 80.9% | 65.8% | 39.3% | 1.66R |
  | RTH-only chart overnight | 6 symbols 2026, 50-60 each | 83-88% | 63-72% | 32-43% | 1.29-1.93R |

  [study: trade_mgmt] the engine books a gap through the stop at the open (rOut worse than −1), which is correct. [study: asset_specific] 38% of futures Sunday-open PD takes are gap-throughs.
  - **[R10]** E12 (B0, T4b; COMPLETE) measured the rate for real structural stops rather than fixed ATR multiples: a position held over a weekend with a structural 1h stop opened beyond the stop on 13-16% of weekends on the E-minis in 2025-26 (NQ 2023-25: 3.7%), with a median overshoot of 0.9-1.6R. Over the daily halt the rate was 0-1.6%. These are the source of the "prior" defaults above.
- **APEX recommendation:** INCLUDE-CORE (M22) as a flag with the per-chart measured probability; no score change. On RTH-only charts the user guide warns that intraday stops do not protect overnight. Redundancy: uses doc 01's gap flag; the same gap bars are excluded from the ordinary slippage statistics.
- **Sources:** [R4a-T2] `t2_gaps.py` → `out_t2.txt`; study asset_specific B4; study trade_mgmt §1.1.

### Event-time execution (release-minute slippage bound)
- **Classification:** A; moderate (own test, 3 years of NQ) + strong literature on announcement volatility [study-verified].
- **Definition:** Around scheduled releases the bar range explodes and depth is pulled; a stop or market order inside the release minute can fill anywhere in that minute's range.
- **Market mechanism:** Depth is withdrawn before the release and total book depth falls in the release minute (Scholtus et al. 2014, via study asset_specific); most of the price adjustment comes within about 40 seconds, with some overreaction corrected in minutes 2-3 (Ederington & Lee 1995); volatility stays elevated for about 15 minutes and slightly for hours (Ederington & Lee 1993).
- **Mathematical implementation:** Event window membership from doc 17. Inside the window: stop fills graded at the bar's extreme in the adverse direction when the trigger bar is the release bar (worst case), and at stop + `R_bar/2` capped at that extreme as the central case (buy stop: `min(max(S, open) + R_bar/2, high)`, anchored at the open when the release bar gaps beyond the stop; **[R10, 2026-12-03]** the anchor was S); both reported. **[R10]** Cap added; see the slippage feature. E12 (T4d, B0) measured the consequence on NQ 5m structural stops: on FOMC and first-Friday mornings the stop was hit within 30 minutes on 69% and 68% of days (controls 28% and 45%), with a median overshoot on the breach bar of 1.3-1.6R. Knowable: the window is known in advance only if the user supplied the event; the bar range at the bar's close.
- **Required data:** OHLC; user event list.
- **Pine v6 availability:** `timestamp(tz, …)` for parsing event times [docs]. Feasible.
- **Proxy limitations:** the bar range bounds the fill; the actual fill depends on queue and speed. Unscheduled news is invisible.
- **Useful when:** any trade planned across 08:30 ET (US data), 10:00 ET, FOMC 14:00/14:30 ET, EIA 10:30 (CL), and similar.
- **Fails when:** the user did not enter the event; calendar shifts (shutdown-delayed releases [study: asset_specific H2]).
- **Validation experiment:** see doc 17 (R4A-X09, event windows).
- **Existing evidence:** [R4a-T3] NQ 1m 2022-12 → 2025-12, 1-minute range in ticks at the release minute vs 08:20 on the same days: first-Friday (NFP proxy, 36 days) p50 308 / p90 713 / max 799 ticks vs 20 / 40 at 08:20; Thursdays (claims, 155) p50 112 / p90 338; other weekdays (581) p50 35 / p90 196 / max 1,141. FOMC decision days (24): 14:00 p50 252 / p90 439 / max 950 ticks; 14:01 p50 159; 14:30 (press conference) p50 84; 13:50 p50 22.
- **APEX recommendation:** INCLUDE-CORE as part of the event-window feature of doc 17 (M22). Redundancy: one event window feeds cost, slippage, variance (doc 09) and the ledger's news tag; no separate execution score.
- **Sources:** [R4a-T3] `t3_events.py` → `out_t3.txt`; study asset_specific §1.6 (Ederington & Lee 1993/1995; Scholtus, van Dijk & Frijns 2014; Lee 2012) [study-verified via abstracts].

### Stop placement relative to liquidity (stops are race barriers, not protection)
- **Classification:** A; moderate.
- **Definition:** Where a protective stop sits relative to an opposing pool, and what that means for execution.
- **Market mechanism:** Stops cluster beyond obvious levels and round numbers (strong for round numbers, indirect for swing extremes [study: orderflow_micro]); a sweep triggers them in a cascade; a stop placed just beyond the pool joins that cascade and fills into it.
- **Mathematical implementation:**
  - Stop band learned per chart from rejected sweeps: penetration `pen = (high_sweep − P)/ATR`; core band q50, outer q80 ≈ 2.2·q50 (prior q50 = 0.25 ATR) [study: orderflow_micro §1.4].
  - Recommended stop beyond a buy-side pool at price P: `P + q80 · ATR_t + max(1, ε_s) · tick` (sell-side mirror). `q80` is in ATR units, because `pen` is; **[R10]** the draft added the ATR-unit quantile to a price without the `· ATR` factor. Display both the plan stop and "stops inside the band are hit by ~x% of rejected sweeps". Until the chart has about 30 rejected sweeps, use the prior (q50 = 0.25, q80 ≈ 0.55 ATR) and label it.
  - Knowable: the band from completed sweeps only (updated at each confirmed sweep).
- **Required data:** OHLC; pool levels; sweep events.
- **Pine v6 availability:** arrays for the band. Feasible.
- **Proxy limitations:** stop clustering at swing extremes is inferred from bar geometry, not order data.
- **Useful when:** invalidation placement in M22; honest risk display.
- **Fails when:** news sweeps (depth arbitrary), thin markets.
- **Validation experiment:** owned by doc 03/R2 (OF-2). Execution side: H: stops inside the q80 band are filled at worse prices (more slippage) than stops outside, measured as the bar range beyond the stop on the trigger bar. Data: C1M 1m/5m. Pass: median overshoot inside-band > outside-band with CI excluding 0.
- **Existing evidence:** [study: orderflow_micro] the engine's stop sits ≈ 0.30 ATR beyond the pool and is beaten by 41.0% of rejected sweeps (pooled 7 datasets; BTC 46-57%); REJECT q50 0.16-0.36 ATR across 11 series. [study: trade_mgmt] a stop 0.3 ATR beyond a traded-through swing pool is hit on the sweep bar 64% (5m) / 70% (1h); expectancy unchanged within noise when the stop is moved deeper (martingale).
- **APEX recommendation:** INCLUDE-CORE as a risk display (M22), not a score. Redundancy: owned jointly with doc 03 (stop band); the execution doc only adds the slippage note.
- **Sources:** study orderflow_micro §1.3-§1.5, OF-2; study trade_mgmt §1.6-§1.7, T3.

### Market impact and implementation shortfall
- **Classification:** A; strong for institutional order sizes; not applicable at retail size.
- **Definition:** Temporary and permanent price moves caused by one's own trading; implementation shortfall = paper return at the decision price minus realised return.
- **Market mechanism:** Large orders consume depth and reveal information. Models (Kyle's λ, the square-root law, Almgren-Chriss optimal execution) need order size, participation rate, depth and volatility. These belong to doc 02 (R4b).
- **Mathematical implementation:** APEX defines implementation shortfall in R for ledgers only: `IS_R = side · (fill − C_t)/risk`, the sum of delay, spread and slippage terms above. No impact model is computed.
- **Required data:** order size and depth (not available).
- **Pine v6 availability:** infeasible for impact; feasible for the IS decomposition.
- **Proxy limitations:** volume is not depth; a high-volume bar does not mean a deep book.
- **Useful when:** explaining the cost decomposition.
- **Fails when:** applied to 1-10 lot retail orders in ES/NQ, where impact is far below the spread and slippage assumptions [assumption; no data].
- **Validation experiment:** none in APEX.
- **Existing evidence:** literature summaries in doc 02; APEX ∞ §3.3 requires the study, not an implementation.
- **APEX recommendation:** EXCLUDE from Pine (document only). Redundancy: the IS decomposition reuses the delay and slippage features.
- **Sources:** APEX ∞ spec §3.3; doc 02 (market microstructure, R4b).

### Management rules graded on bars (trailing stops, partials, break-even)
- **Classification:** A; moderate.
- **Definition:** Rules that change the exit after entry.
- **Market mechanism:** Under a martingale no bracket, partial, break-even or trailing rule creates expectancy (optional stopping); they change the distribution. Path-dependent rules need the intrabar path.
- **Mathematical implementation:** barrier rules (fixed stop, fixed target, TP1 at a level, break-even armed from the next bar) are gradable on OHLC; trailing rules are not (they update inside bars).
- **Required data:** OHLC (barrier rules); lower-timeframe path (trailing).
- **Pine v6 availability:** feasible for barrier rules.
- **Proxy limitations:** OHLC path assumption inflates trailing results.
- **Useful when:** displaying TP1 candidates and measuring barrier rules in the ledger.
- **Fails when:** trailing stops are graded on bars.
- **Validation experiment:** owned by study trade_mgmt (done).
- **Existing evidence:** [study: trade_mgmt] B2: on 5m with the real 1-minute path every rule changes mean R by < 0.01R (break-even after +1R −0.008, SE 0.003); the 1R trailing stop gains +0.001R on the real path but +0.016R (3.2 SE) on the assumed OHLC path and +0.035R on 1h.
- **APEX recommendation:** EXCLUDE trailing-stop grading; INCLUDE-OPTIONAL barrier-rule display (TM-3). Redundancy: none.
- **Sources:** study trade_mgmt §1.4, §1.8, B2.

### Historical vs realtime execution behaviour
- **Classification:** E; strong (platform docs).
- **Definition:** On historical bars a script executes once per closed bar; on the realtime bar it executes on every tick unless restricted; alerts and strategy fills follow different timing.
- **Market mechanism:** a platform mechanism, not a market one. The broker emulator fills on historical bars "after a bar closes" and on realtime bars "after a new tick" [docs: concepts/strategies.md:200]; `calc_on_every_tick` can make a strategy "behave differently across historical and realtime bars" [docs via study x1_tv_validation].
- **Mathematical implementation:** APEX's confirmed signals use `barstate.isconfirmed`; any live preview is labelled provisional and excluded from confirmed alerts (spec 19.1). Strategy twin: `calc_on_every_tick = false`. Alerts: `alert.freq_once_per_bar_close`; the platform halts a script's alerts after more than 15 alerts in 3 minutes [docs via study trade_mgmt §1.15].
- **Required data:** none.
- **Pine v6 availability:** feasible.
- **Proxy limitations:** Bar Replay and live tick behaviour cannot be reproduced offline (SPEC_RECONCILIATION §5).
- **Useful when:** always.
- **Fails when:** users enable intrabar alerts and expect them to match history.
- **Validation experiment:** prefix-truncation repaint test in PineTS (Phase 6, owned by R9/R10); Bar Replay NOT RUN offline.
- **Existing evidence:** platform docs; study x1_tv_validation §1.8.
- **APEX recommendation:** INCLUDE-CORE (M23, M24). Redundancy: none.
- **Sources:** Pine docs concepts/strategies.md:198-207, 1585-1816 [docs]; study x1_tv_validation §1.8; study trade_mgmt §1.15.

### Strategy-twin fill contract (validation harness)
- **Classification:** E; strong (platform behaviour) + A; moderate (parity measurements).
- **Definition:** The `strategy()` settings that make TradingView's tester grade the same events as APEX's ledger, for Deep Backtesting and multi-symbol runs in Phase 6.
- **Market mechanism:** not a market mechanism; a measurement contract.
- **Mathematical implementation:**
  - Forecast mode: `process_orders_on_close = true` (entry at the signal close), `slippage = 0`, `commission_value = 0`, targets for liquidity levels at `edge + side·mintick` (trade-through) or `backtest_fill_limits_assumption = 1`.
  - Trade mode: `process_orders_on_close = false` (next open), `slippage` = the integer part of BASE (half-spread + slippage) per side, `commission_type = strategy.commission.cash_per_contract`, `commission_value` = BASE commission per side plus the fractional tick remainder in cash (see the slippage feature; **[R10]** `slippage` is const int), `backtest_fill_limits_assumption = 1`. The limit fills of `backtest_fill_limits_assumption` pay no spread or slippage, which matches the LOW scenario for limit entries. **[R10]** Caveat: commission applies to every fill, so the fractional-tick remainder carried as cash commission is also charged on limit fills (at most 0.25 tick per side for the BASE presets). Report it, or run limit-entry setups with a separate commission value.
  - Time stop: `strategy.close(id, immediately = true)` at bar0 + H.
  - Report every R statistic as gross or net with the scenario label.
- **Required data:** none beyond the chart.
- **Pine v6 availability:** `strategy()` parameters listed in reference/strategy.md:338 [docs]. Feasible (separate file; an indicator cannot be toggled into a strategy [study: x1_tv_validation]).
- **Proxy limitations:** the tester's fills are the same OHLC assumptions; Bar Magnifier helps only within its intrabar coverage (100K-200K intrabars by plan [study: x1_tv_validation §1.5]).
- **Useful when:** Phase 6 validation.
- **Fails when:** settings drift between the indicator ledger and the twin.
- **Validation experiment:** TVV-7 parity: ledger vs twin outcomes identical on ≥ 99.5% of trials.
- **Existing evidence:** [study: x1_tv_validation] §0.3 five mappings (hit rule, entry reference, touch vs race, same-bar rule, time stop) with measured effects.
- **APEX recommendation:** INCLUDE-CORE for Phase 6 (validation harness, not the shipped indicator). Redundancy: none.
- **Sources:** study x1_tv_validation TVV-1, TVV-7, §1.5-§1.9; Pine docs reference/strategy.md, concepts/strategies.md [docs].

---

## 4. What can and cannot be modelled from bars

| Question | From OHLCV bars? | APEX treatment |
|---|---|---|
| Was a limit at L certainly filled? | Yes, if price traded through by ≥ 1 tick | Conservative fill rule |
| Was a limit at L filled on an exact touch? | No (queue position unknown) | "Uncertain"; reported both ways; share ≈ 2.1/G |
| Which of stop and target came first inside one bar? | Approximately (shortest-path rule, ~88.7% correct ordering) | Shortest-path rule; disagreement ~0.1-0.2% of races |
| Did a stop gap? | Yes (gap bar opens beyond) | Fill at open; gap-risk statistics |
| How much did a market/stop order slip? | No (only a bar-range bound) | User assumption with LOW/BASE/STRESS; event bound |
| What was the spread? | No (estimators scale with timeframe [R4a-T4]) | User input with presets |
| How deep was the book / was there hidden size? | No | Not modelled; no "absorption" claims |
| Was there a partial fill? | No | Not modelled |
| What is my queue priority? | No | Not modelled |
| Market impact of my size? | No (needs depth and size) | Excluded (doc 02) |
| Trailing-stop results? | No (path artefact) | Not graded |
| How fast did my alert arrive? | No | Delay sensitivity k = 1, 2 bars |
| Was the market halted or limit-locked? | Partly (missing/frozen bars) | Data-quality flag |

---

## 5. Interactions and redundancy

1. **One cost decomposition.** Implementation shortfall = delay + half-spread + slippage + commission (+ gap excess on gap bars). Each term is computed once (here and in doc 17) and summed; no module adds a separate "execution penalty" on top of the cost-adjusted metrics.
2. **Granularity G links three uses**: tolerance (doc 01), fill certainty (here), cost in ATR (doc 17: `cost_ATR = c_ticks / G`). A low-G chart is therefore penalised once, through cost and the fill-uncertain flag, not three times.
3. **Gap bars** are routed: to gap risk (here), to the gap-through guard (doc 01), out of normal slippage and delay statistics, and out of the volatility estimate (gap-aware ATR on session-limited charts).
4. **Event windows** feed variance (doc 09), cost and slippage (doc 17), and the ledger news tag (M21). The same window must not lower the Forecast Quality score and add a separate risk penalty for the same bars without the registry knowing they are one input.
5. **Stop band vs slippage.** The stop band (doc 03/R2) sets where a stop goes; this document only adds the fill note. Do not count "stop inside the band" as both a liquidity-quality feature and an execution-risk feature.

---

## 6. Data requirements and assumptions

- **Available:** OHLCV, bar times, tick size, point value, session flags; user inputs for spread, slippage and commission; user event list.
- **Assumptions (stated wherever results are shown):**
  - spread and slippage are user/preset assumptions (BASE from the E12 pre-registration table A3, reproduced as E12 C3; LOW/STRESS sensitivity);
  - forecast grading enters at the signal close, trade grading at the next open;
  - limit fills require a 1-tick trade-through in conservative mode;
  - stops fill at max(stop, open) plus slippage; on the release bar the bound is the bar's extreme;
  - impact is zero (retail size).
- **Not available:** quotes, depth, queue, fills, latency, broker-specific trigger rules, exchange protection ranges.
- **Data needs to validate the assumptions:** a quote (top-of-book) dataset for ES/NQ/CL/6E across sessions; user fill logs; FX spot quotes at rollover.

### 6.1 Fill rules already in the frozen DOL Engine v2 ledger

Line numbers refer to `brief/baseline_v2.pine` (frozen copy). The v2 accuracy ledger (`type Trial`, lines 375-395; `f_openTrial` 1425-1430; `f_step` 1433-1459) already implements most of the execution contract above. APEX should keep it and add the missing parts.

| v2 rule (lines) | Matches this document? | APEX action |
|---|---|---|
| Entry reference = signal close: `entry = close`, risk = `math.abs(close - inv)` (1429-1430) | Yes, for **forecast** grading | Keep as the forecast reference; add a **trade** reference at `O_{t+1}` and label which one a statistic uses |
| Liquidity targets need a strict trade-through (`high > edge`), arrays a touch (`high >= edge`) (1435) | Yes (trade-through for resting liquidity) | Keep. Price levels are on the tick grid, so `high > edge` means at least one tick through. **[R10]** That holds only when `edge` is a raw bar price. A derived edge (a cluster mean of equal highs, a midpoint, an ATR offset) can sit between ticks, and then an exact touch of the higher price passes `high > edge`. APEX should round derived edges with `math.round_to_mintick` and test `high > edge + 0.5·tick`, which is one tick through for on-grid prices and robust to binary rounding |
| Stop hit on a touch (`low <= inv`) (1436) | Yes (conservative for the trader) | Keep |
| Shortest-path intrabar rule: bull bar O-L-H-C, bear bar O-H-L-C; a gap beyond a barrier settles at the open (1438-1441, 1444-1450) | Yes (the Brownian optimum [study: trade_mgmt]) | Keep |
| Gap through the stop booked at the open: `stopR = side·(open − entry)/risk` (1451-1452) | Yes (gap risk) | Keep; route these trials to the gap-risk statistics |
| Ordinary stop exit booked at exactly −1R; target at `rr0`; time exit at the close (1457-1458) | Partly. No slippage on stops, no spread, no commission | Add the cost model (doc 17): `R_net = (side·(exit − entry) − c)/(risk + c)`; report gross and net |
| No limit-entry ledger | — | Optional zone-plan ledger (`d/(d+e)`) with the conservative fill rule |
| Alerts once per bar close (2080-2088) | Partly. **[R10]** The new-target, iFVG and draw-flip alerts use `alert.freq_once_per_bar_close` (2081, 2083, 2088), but the target-swept alert uses `alert.freq_once_per_bar` (2084-2085). It fires intrabar on a touch of the unconfirmed realtime bar (`liveSweep`, 1504), and the `alertcondition` at 2092 is also unconfirmed (for `alertcondition` the user picks the frequency in the alert dialog, so it fires intrabar unless they choose "Once Per Bar Close") | Keep the bar-close alerts. Label the swept alert "live / provisional" or move it to bar close, so that no confirmed-signal alert fires intrabar (spec 19.1) |

---

## 7. Limitations and failure modes by asset class

- **Index futures (CME):** deep, one-tick markets in RTH; thin in 16:00-18:00 ET and around the Sunday open; stops at obvious levels cascade; roll weeks shift liquidity to the next contract (trade the front by volume; the continuous chart may switch on a different day).
- **Micros (MES, MNQ, MYM, M2K, MGC, MCL):** same prices, a tenth of the tick value; fixed commissions weigh about 10× more in ticks (doc 17); the micro book can be thinner than the E-mini's [unverified magnitude].
- **CL, GC, SI:** event spikes (EIA, FOMC: GC's FOMC bar 4.9× normal [study: asset_specific, n = 8]); monthly/bi-monthly rolls; GC feeds may interleave months (data, not execution, but it corrupts bar-based fills).
- **FX spot:** no central book; broker spreads vary and widen at the 17:00 NY rollover; stops may trigger on bid/ask rather than trade prices [unverified per broker]; no volume.
- **FX futures (6E):** coarse ticks on short timeframes (G ≈ 3 on 1m): exact touches 45% of level returns [R4a-T5]; spread is a large share of ATR.
- **Equities/ETFs:** every open gaps; auctions concentrate liquidity; halts (limit-up/limit-down) and short-sale rules; spreads in cents differ hugely between large and small caps.
- **Crypto spot/perps:** taker fees dominate (doc 17); venue-specific wicks can trigger stops on one venue only [study: asset_specific §1.12]; no circuit breakers; liquidation cascades fill stops far away within minutes [study: orderflow_micro]; 24/7 means no session gaps but weekend liquidity is thin.
- **Session/DST:** event times in ET do not move with DST in ET terms, but they move in UTC and in European local time; parse event times with an IANA zone. Thin-session multipliers keyed to clock windows must use exchange time.

---

## 8. Recommendations for APEX (ranked)

| Rank | Recommendation | Decision | Module |
|---|---|---|---|
| 1 | Execution timing contract: confirmed at close t, earliest fill O_{t+1}; forecast vs trade grading labelled | INCLUDE-CORE | M23, M21 |
| 2 | Conservative limit-fill rule (1-tick trade-through) with "fill uncertain" flag when G < 8 | INCLUDE-CORE | M21, M19 |
| 3 | Shortest-path intrabar rule; gaps settle at the open | INCLUDE-CORE | M21 |
| 4 | Slippage as explicit LOW/BASE/STRESS user assumptions; every net figure labelled | INCLUDE-CORE | M22, M21 |
| 5 | Gap-risk flag for plans that hold through a break, with per-chart measured exceedance | INCLUDE-CORE | M22 |
| 6 | Event-minute slippage bound inside user event windows | INCLUDE-CORE | M22 |
| 7 | Entry-type field on every setup (market-next-open / limit-at-level / stop-confirm) | INCLUDE-CORE | M19 |
| 8 | Strategy-twin fill contract for Phase 6 | INCLUDE-CORE (harness) | Phase 6 |
| 9 | Stop-band-aware stop display with slippage note | INCLUDE-CORE (display) | M22 |
| 10 | Limit-entry fill probability d/(d+e) zone plan | INCLUDE-OPTIONAL | M19 |
| 11 | Barrier-rule TP1 display (no trailing grading) | INCLUDE-OPTIONAL | M19 |
| 12 | Bar-based spread estimators | EXCLUDE | — |
| 13 | Market-impact models in Pine | EXCLUDE | — |
| 14 | Trailing-stop grading on bars | EXCLUDE | — |

---

## 9. Open questions and Phase 6 experiments

1. **R4A-X01** (doc 01) granularity law out of period; extend to level types.
2. **R4A-X08 Entry delay.** Mean |ΔR| for next-open vs signal-close entries on C1M/C1H/NQL, gap-bar entries separated. Pass: ≤ 0.07R on index futures (descriptive).
3. **R4A-X10 Gap-risk calibration.** Rolling 100-gap exceedance predicts next-quarter gap-through frequency (NQL). Pass: inside the 90% binomial interval in ≥ 80% of windows.
4. **R4A-X11 Limit-fill optimism.** Win-rate difference between optimistic (touch) and conservative (trade-through) fills for limit entries, by timeframe; expected ≈ proportional to 2.1/G.
5. **R4A-X12 Slippage assumption check.** Needs fills or quotes: BASE within [0.5×, 2×] of realised. NOT RUN (data need).
6. **Parity (TVV-7).** Ledger vs strategy twin on ≥ 99.5% of trials.
7. **R4A-X21 Limit-fill law out of period.** Fill rate within ±4 pp of Σ d/(d+e), and win|fill within ±3 pp of Σ BE_zone, on NQL 2022-25. A win|fill more than 3 pp below BE is reported as adverse selection.
8. **R4A-X22 Stop overshoot inside vs outside the sweep band.** The median bar range beyond the stop on the trigger bar is larger for stops inside the q80 band than outside (C1M 1m/5m; CI excluding 0).
- Open questions:
  - CME Globex protection ranges for market and stop orders, and stop-spike/velocity logic (not confirmed in this session).
  - Whether every APEX target product uses FIFO. This is search-summary for the E-mini S&P 500 and for "most liquid outright futures" only.
  - Broker trigger conventions for FX stops.
  - Whether micro books are materially thinner than E-mini books in thin sessions.

---

## 10. Sources

**Opened in this session:**
- Pine Script v6 docs mirror: concepts/strategies.md (broker emulator 198-215; order types 345-460; process_orders_on_close 1814-1816; commission 1876-1945; slippage and unfilled limits 1947-2053); reference/strategy.md:338-360 (`strategy()` parameters incl. `slippage`, `backtest_fill_limits_assumption`, `process_orders_on_close`, `use_bar_magnifier`) [docs].
- CME contract-spec pages (tick sizes and values used in cost conversions) [verified-web; see doc 01].

**Study reports:** trade_mgmt.final.md (§1.4-§1.18, T1-T4, B1-B3, TM-1…TM-8; its sources incl. Handa & Schwartz 1996, Linnainmaa 2010, Carr & López de Prado 2014, Glynn & Iglehart 1995, Osler 2000/2003/2005, Fischbacher et al. 2017, fee schedules); x1_tv_validation.md (§0, §1.5-§1.10, §2.1-§2.3, TVV-1/7); orderflow_micro.final.md (§1.3-§1.5, OF-2); asset_specific.final.md (§1.6 event mechanics: Ederington & Lee 1993/1995, Scholtus et al. 2014, Lee 2012; B4); skeptic.final.md (§1.31 costs; Mesfin 2026).

**My tests:** `$SP/r4a_tools/` — `t2_gaps.py` (gap risk), `t3_events.py` (event minutes), `t4_spread.py` (spread estimators), `t5_touch.py` (touch vs trade-through) with `out_t2.txt`, `out_t3.txt`, `out_t4.txt`, `out_t5.txt`, `out_t5_fit.txt`.

**Other project files:** `apex/research/experiments/E12_tradeability.md` (pre-registered cost table A3 and trade engine A7). **[R10]** E12 is now COMPLETE (executed 2026-11-29); its gap and event results (B0, B4, C5) are cited in the gap-risk and event features.

**Search summaries (pages not opened, 2026-11-29):** Databento, "CME matching algorithms explained" (https://databento.com/blog/cme-matching-algorithms-explained); CME client-site wiki "CME Globex Matching Algorithms" and "Supported Matching Algorithms" (cmegroupclientsite.atlassian.net); NexusFi "futures exchange matching algorithms". Used for: the E-mini S&P 500 is FIFO; SOFR futures use an allocation/pro-rata algorithm with FIFO for remainders.

**Frozen baseline:** `brief/baseline_v2.pine` lines 375-395, 1425-1459, 2080-2087 (ledger and alerts), read in this session. **[R10]** re-read 1433-1458, 1504 and 2080-2092; every cited line matches, apart from the alert-frequency correction in §6.1.

**Unverified (not opened):** Roll (1984), Corwin & Schultz (2012), Abdi & Ranaldo (2017) bibliographic details; CME Globex order protection ranges and velocity logic; broker FX stop-trigger conventions.

---

## Red-team review (R10)

Reviewer: R10, independent red team and QA. I did not write this document. Pass started 2026-11-30; completed 2026-12-01. Corrections were made in place and are marked **[R10]**. Scripts and outputs are in `/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/r10_mech_tools/` (see doc 01's review for the file list).

**Verdict: pass with fixes.** The execution contract is correct and well grounded:
- next-open trade reference;
- conservative 1-tick trade-through for limits;
- the shortest-path intrabar rule;
- gap-through stops booked at the open;
- costs kept as labelled assumptions.

The fixes were:
- two formula errors (an unfinished event-fill formula, and a stop-band unit error);
- one platform error (`slippage` is an integer);
- a pooled gap buffer that mixed break classes;
- gap priors that ignored stop size;
- an alert in the frozen v2 that fires intrabar despite the "once per bar close" claim;
- missing E12 results.

### What was checked
- **Format.** All 14 feature entries carry all 13 fields in order.
- **APEX ∞ coverage.** §3.2 order types were complete except "conditional orders" (added). §20.3 trade execution is complete: spread, commission, slippage, stop execution, limit non-fill, impact, latency, gap risk and contract size.
- **Pine docs:**
  - strategies.md:198-207 (emulator path, gaps), 1812-1817 (`process_orders_on_close`), 2005-2012 (slippage outside the bar; the limit-execution input);
  - strategy.md:338 (signature), 353 (`backtest_fill_limits_assumption`), 358 (`slippage` const int), 460-470 (`strategy.close(..., immediately)`);
  - faq/alerts.md:201 (more than 15 alerts in 3 minutes halts alerts).
  - All match.
- **Frozen v2:** ledger 1425-1459, `liveSweep` 1504, alerts 2078-2092. The fill rules match §6.1; the alert-frequency claim did not (fixed).
- **Studies:**
  - trade_mgmt: 0.881-0.887 vs 0.806-0.807; 64%/70%; T4-A fill 0.696 vs 0.735 and 0.752 vs 0.774; +0.016R at 3.2 SE;
  - orderflow_micro: 41.0% pooled, BTC 46-57%; q80 ≈ 2.2·q50 (0.39-0.82 ATR); REJECT q50 0.16-0.36 ATR;
  - x1_tv_validation T4 and race numbers.
  - All match.
- **Author's tests:** T3 (`out_t3.txt`: release-minute ranges 308/713/799, 112/338, FOMC 252/159/84/22) matches. T5 re-run is byte-identical.
- **E12 numbers** (B0, T4b, T4d, C5) match `E12_tradeability.md`.
- **Worked examples recomputed:**
  - Limit race with d = 3, e = 1, r = 2: P(fill) 0.75, P(win | fill) 0.20 = 1/(1 + RR_zone) (M3).
  - Gap excess in R: stop 1 ATR and gap 1.5 ATR give 0.5R; stop 0.5 ATR gives 2.0R (M4).
  - Twin slippage per side: ES/YM/CL 1.0, RTY 1.125, NQ/GC 1.25 ticks.
  - Sample sufficiency: 20,000 5m bars = 72.5 days ≈ 14 weekends (B6).

### Changes made (in place)
1. **Market impact.** "Negligible for 1-10 lots" is now labelled an assumption (no data).
2. **Event-fill formula.** The draft's `ε_s = min(R_bar/2, …)` was unfinished. It is now `min(S + R_bar/2, high)` (central) and `high` (worst) for buy stops, mirrored for sells. The cap stops a central case from filling beyond the bar.
3. **Strategy-twin slippage.** `slippage` is `const int`, so the BASE 0.5 tick cannot be entered. The tester fills at trade prices, so the half-spread must be added too. The integer part goes in `slippage` and the remainder in cash commission; trade-mode settings updated.
4. **Gap-risk learning per break class** (halt, weekend, RTH overnight). The pooled buffer mixed halt gaps (median 0.07 ATR1h) with weekend gaps.
5. **Sample sufficiency.** Per-chart weekend exceedance is unusable on intraday charts (about 14 weekends in 20,000 5m bars). E12 C5 priors are used until a class has ≥ 30 gaps.
6. **The 1-hour ATR needs a request,** or in-script aggregation, on charts below 1H; it is now costed.
7. **E12 (COMPLETE) results added.**
   - Weekend gap-through of structural 1h stops: 13-16% on the E-minis in 2025-26 (NQ 2023-25: 3.7%), overshoot 0.9-1.6R.
   - FOMC and first-Friday 5m stops are hit within 30 minutes on 69% and 68% of days (controls 28% and 45%), with a breach-bar overshoot of 1.3-1.6R.
8. **Stop-band unit error.** The draft added an ATR-unit quantile to a price; it is now `P + q80·ATR + max(1, ε_s)·tick`, with the prior q80 ≈ 0.55 ATR.
9. **v2 alerts.** §6.1 said "alerts once per bar close". The target-swept alert uses `alert.freq_once_per_bar` (2084-2085) on the unconfirmed `liveSweep` (1504), so it fires intrabar. For its `alertcondition` (2092), the user's dialog setting decides. Recommendation: label it provisional or move it to bar close.
10. **Gap prior depends on stop size.** E12 C5's defaults are for 1h-type stops. For 5m-type stops E12 measured 3-6% (halt) and 18-41% (weekend), with a weekend excess of 2.3-4.1R, i.e. 0.4-1.7R of expected extra loss against 0.22R. The prior is now read at k = S/A1h.
11. **Trade-through on derived edges.** `high > edge` is one tick through only for on-grid edges. Cluster means, midpoints and ATR offsets must be rounded with `math.round_to_mintick` and tested as `high > edge + 0.5·tick`.
12. **Twin caveat.** The cash-commission remainder is also charged on limit fills (at most 0.25 tick per side for BASE).
13. **Conditional (OTO/contingent) orders** added to the order-type table (APEX ∞ §3.2).
14. **Wording.** "Tradeability metric" → "tradeability gate (CRR)", because TQ was withdrawn in doc 17. E12 is now cited as COMPLETE.

### Residual concerns
- **No data behind slippage.** No quote, depth or fill data exists, so every slippage and spread number is an assumption; R4A-X12 cannot be run locally.
- **Event-fill convention.** The central case `R_bar/2` is a convention. E12's measured overshoot (1.3-1.6R on the breach bar, NQ 5m) is the better calibration target for Phase 6.
- **Gap priors depend on the period.** They are 13-16% in 2025-26 against 3.7% on NQ in 2023-25, so a fixed prior can be stale. Label it with its period.
- **Weak sources:**
  - Matching algorithms (FIFO for the E-mini S&P 500; pro-rata for SOFR) are search-summary grade.
  - Globex protection ranges are unverified.
  - The bibliographic details for Roll, Corwin-Schultz and Abdi-Ranaldo are unverified (the formulas are the standard forms).
- **The exact-touch law** (2.1/G) is from one 2026 quarter.
- **Bar Magnifier coverage** limits are quoted via a study, not opened.

### Completion pass (2026-12-03)
- **Event-bar stop fill on a gap bar fixed** (slippage feature and event-time feature). The first R10 fix anchored the central case at S: `min(S + R_bar/2, high)`. On a release bar that opens beyond the stop, that fills below the open, at a price that never traded. Example: buy stop 100, bar O 105 H 106 L 104 gives 101. The anchor is now `max(S, O_t)` (sells: `min(S, O_t)`), as in the ordinary stop rule (`r10_mech_tools/r10c_math.py` D3).
- **Re-checked without change:**
  - the twin slippage arithmetic: s/2 + ε per side is 1.0 tick (ES, YM, CL), 1.125 (RTY) and 1.25 (NQ, GC); the cash remainder is at most 0.25 tick per side;
  - `strategy()` signature and `slippage` const int (reference/strategy.md:338, 358);
  - concepts/strategies.md:1814 (`process_orders_on_close`) and 1872-2053 (costs);
  - the E12 T4d stop-hit rates and overshoots.
- **Note:** the event-window membership rule this document imports from doc 17 now uses interval overlap (doc 17 change 16).

