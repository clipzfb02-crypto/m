# 02 · Market Microstructure and Order-Flow Data

Author role: R4b, market microstructure and order-flow data specialist. Spec coverage:
- APEX_ULTIMATE_SPEC section 7 (bid and ask, spread, market and limit orders, depth, impact, liquidity provision and taking, aggressor-side volume, execution, slippage, queue priority, adverse selection, volume imbalance, cumulative delta; "never manufacture order-book data from OHLCV").
- APEX ∞ Part II §3 (order-book mechanics, Level 1/2/3, order types, market impact models: Kyle's λ, square-root law, Almgren-Chriss, implementation shortfall, arrival price; order-flow concepts: footprint, stacked imbalance, absorption, exhaustion, iceberg detection, trade intensity, order-flow toxicity and VPIN) and the evidence hierarchy of ∞ §1.3.
- The volume, VWAP and volume-at-price features are in the companion document `08_volume_vwap.md`. Liquidity pools, stop clusters and sweeps are in `03_liquidity_theory.md`; this document only covers their microstructure mechanism and the one timing effect (§3.15).

**Evidence tags**
- **[E10-Qn]**: a test I ran in this session on the project's local data, pre-registered before any outcome was computed (`apex/research/experiments/E10_volume_vwap.md`, section A frozen 2026-11-27, SHA-256 in `out/prereg.sha256`). Scripts and raw outputs: `apex/validation/python/experiments/E10_volume_vwap/` (`q4_delta_proxies.py` → `out/q4_delta_proxies.txt`, etc.). **[E10-X1]** is an exploratory add-on, not pre-registered.
- **[study: key]**: a number from a combined study report (`brief/study/<key>.final.md`), replicated by that study's researcher B unless marked "A only".
- **[paper-index]**: the paper's abstract (sometimes a full-text passage) was opened through the research paper index. This document was drafted in a first pass that a usage limit interrupted. In the resumed pass (2026-11-29) **every [paper-index] source cited below was opened again** and its abstract re-read against the claim made here. Two claims were corrected as a result (Dubach 2026 in §3.8; Kyle's λ in §3.6). **[study-verified]**: a study report says it opened the source. **[unverified]**: nobody in the project opened it; it is cited from the literature only.
- **[docs]**: the local Pine v6 docs mirror `scratchpad/docsrc/jabez4jc_pinescriptv6/`, with file and line. Re-checked in the resumed pass.
- The web was mostly unreachable. In the first pass the general search quota was exhausted and exchange hosts (for example CME's client wiki) did not resolve. In the resumed pass the scraping service ran out of credits, so TradingView's Help Center articles (volume footprint, the built-in Volume Delta indicator) **could not be opened**. **No exchange rulebook was re-opened.** Exchange mechanics below are standard, but I mark the specific exchange claims that I could not check.
- The E10 outputs quoted here were re-checked against the raw files in `out/` in the resumed pass (pre-registration hash, Q1-Q5 and X1 numbers). A further exploratory run, **[E10-X2]** (`x2_rvol_variants.py`, 2026-11-29), is used in `08`.
- Baseline line numbers refer to the frozen `brief/baseline_v2.pine` (2,448 lines).
- **R10 review:** 2026-11-30. An independent red-team pass applied corrections in place and kept this structure. **[R10]** marks a correction or a check by that pass. E10 was extended on 2026-11-30 (sections E-F of `E10_volume_vwap.md`, after this document was written); R10 absorbed the results that change claims here, tagged **[E10-F2]** etc. R10 re-ran `x2_rvol_variants.py` and `e6_vwap_bands.py`: both outputs reproduced byte for byte. R10's own descriptive checks are `scratchpad/r10_ms02_08_tools/r10_checks.py` → `out_r10_checks.txt` (exploratory, not pre-registered). Each change and the residual concerns are listed in "Red-team review (R10)" at the end. A completion pass on 2026-12-03 re-checked the document, fixed one cross-reference and added an addendum to that section.

---

## 0. Notation and the knowable-at convention

| Symbol | Meaning |
|---|---|
| t | chart bar index. A value "known at t" is final at the close of bar t and may drive logic from bar t+1. |
| O_t, H_t, L_t, C_t, V_t | chart bar OHLCV (∞ evidence level 1). |
| j ∈ J_t | intrabars of chart bar t from `request.security_lower_tf` (ascending time). Complete at the close of t; on a realtime bar the array grows tick by tick (provisional). |
| A_t | ATR(14) of the chart TF (Wilder), known at t. |
| tick | `syminfo.mintick`. |
| δ | signed volume ("delta"): buy-initiated minus sell-initiated volume. **True δ requires exchange aggressor flags; every δ computable in Pine is an estimate (§3.8).** |
| Φ | standard normal CDF. Pine has no `erf`; use Φ(x) ≈ 1 / (1 + e^(−1.702x)) (max abs error ≈ 0.01). |

Evidence levels (∞ §1.3): L1 directly observed (OHLCV, time; bid/ask only where truly provided), L2 derived measurement, L3 objectively defined event, L4 model interpretation, L5 discretionary hypothesis (never shown as fact).

---

## 1. Scope and role in APEX

Microstructure is the mechanism under every liquidity concept APEX uses: stops are resting conditional orders that become market orders, "liquidity" is resting limit orders, a sweep is aggressive flow consuming them, and the cost of acting on a signal is the spread plus impact. The problem is data. TradingView gives an indicator **bars**, not trades, quotes or the book. This document therefore has two jobs:

1. State, concept by concept, **what Pine can observe, what it can only estimate, and what is impossible**, and how an estimate must be labelled.
2. Decide which estimates are worth computing, using the study evidence and the E10 tests.

The observability ladder that governs every decision:

| Level | Data | Pine v6 access | APEX use |
|---|---|---|---|
| 0 | Chart OHLCV | built-ins | everything |
| 1 | Intrabar OHLCV (seconds to minutes) | `request.security_lower_tf` (all plans; up to 100K intrabars on non-professional plans, 125K Expert, 200K Ultimate) [docs: writing_scripts/limitations.md 261-271; study: pine_eng]. **[R10]** The newer docs mirror says the request's `calc_bars_count` defaults to "the same as the number of chart bars available for the symbol and timeframe" (5K-40K by plan) [docs: reference/request.md 300; writing_scripts/limitations.md 412-420]; the older mirror says the default is 100,000 [docs-mmmy: pine-script-reference/Functions.md 10018]. Pass `calc_bars_count` explicitly to get the plan's intrabar budget | volume-at-price, delta *proxies*, sub-bar ordering |
| 2 | TradingView volume footprint (buy/sell volume per row) | `request.footprint()`: Premium/Ultimate plans only; one call per script [docs: reference/request.md 150-170] | not in the main script (§3.13) [R10, 2026-12-03: the draft pointed to §3.17, which is VPIN] |
| 3 | Last bid / ask at each tick | `bid`, `ask` built-ins, **only on the "1T" chart timeframe**; `na` elsewhere; updated only when a trade prints [docs: reference/bar_variables.md, `ask`/`bid`; release_notes.md Feb 2025] | not usable by a bar-based engine (§3.2) |
| 4 | Trade tape with exchange aggressor flag | not available | — |
| 5 | Order book depth (Level 2, market-by-price) | not available | — |
| 6 | Order-by-order book and queue (Level 3, market-by-order) | not available | — |

Modules fed (APEX ∞ module list):
- **M01 Data Integrity**: feed-delay detection (§3.16), proxy labelling rules, volume-quality flags (shared with `08`).
- **M02 Instrument Normalization**: tick grid, ticks-per-ATR, large-tick flag (§3.1).
- **M06 Liquidity Lifecycle**: microstructure basis for sweep classes; delta context label at sweeps (opt-in, §3.11).
- **M09 Volatility Engine / M20 Forecast Engine**: post-sweep volatility factor (§3.15).
- **M10 Volume Engine**: optional estimated-delta block (§3.8, §3.10).
- **M21 Calibration Engine**: shadow-ledger cells for every research-only label.
- **M22 Risk Assessment Engine**: spread, slippage, implementation-shortfall accounting (§3.2, §3.6, §3.7).
- **M25 Visual / M26 Debug**: proxy labels and tooltips.

---

## 2. Classification table

E = established mechanics or exchange documentation; A = academic or statistical evidence; D = discretionary practitioner theory; C = contested or unsupported by tests. "Calculable" refers to TradingView/Pine data.

| Concept | Class | Evidence grade | Calculable in Pine? | Evidence level | One-line note |
|---|---|---|---|---|---|
| Tick size, price grid, ticks per ATR | E | strong | yes | L1/L2 | `syminfo.mintick`; the unit for every buffer and cost |
| Bid, ask, midprice, spread | E | strong | no (bars); proxy only | L1 if real | Bars carry trade prices; spread must be a user input |
| OHLC spread estimators (Roll, Corwin-Schultz, Abdi-Ranaldo) | A | weak (as liquidity measures) | proxy | L2 | Track volatility more than liquidity [paper-index] |
| Market vs limit orders; liquidity taking vs provision | E | strong | no | — | Bars cannot say who was passive |
| Order types (stop, stop-limit, MIT, IOC, FOK, GTC, GTD, trailing, bracket) | E | strong | no (concept only) | — | Stops become market orders: the cascade mechanism |
| Order-book depth, Level 2/3, market depth | E | strong | **no** | — | Never manufacture from OHLCV |
| Queue priority (price-time FIFO, pro-rata) | E | strong (mechanics; CME page not re-opened) | **no** | — | Unobservable; matters for limit-entry fill realism |
| Hidden liquidity, icebergs | E | moderate | **no** | — | ≈ 4% of ES volume, refills < 1 s [study-verified] |
| Market impact: square-root law | A | strong | no (needs metaorders) | L4 | δ ≈ 1/2 across all TSE stocks [paper-index] |
| Kyle's λ; Amihud illiquidity | A | strong (theory) / moderate | proxy (contaminated) | L4 | Proxy δ is built from price, so λ̂ is circular |
| Almgren-Chriss; implementation shortfall; arrival price | A/E | strong (framework) | partly (cost accounting only) | L2 | Use IS accounting in M22; no optimal-execution model |
| Slippage and execution cost | E | strong | user input + bar proxies | L2 | Incomplete when the user gives no cost |
| Adverse selection | A | strong (theory) | no | L4 | Why limit fills at levels are conditionally worse |
| Aggressor-side volume; trade classification (tick rule, Lee-Ready, BVC) | A | moderate | proxy | L2 (proxy) | 52-74% sign agreement from chart-bar candles vs a 1-s tick-rule reference; 60-66% vs true BTC taker flow, and 1-minute intrabars do not beat the candle against truth [E10-Q4, E10-F2; R10 corrected from 58-74%] |
| TradingView footprint buy/sell volume | E (product) | strong that it exists and is a price-action classification (docs); none for its accuracy [R10: grade was blank] | partial (Premium; itself a classification) | L2 (proxy) | Docs: volume is categorised "based on intrabar price action" |
| Volume imbalance / order-flow imbalance (OFI) | A | strong (contemporaneous, book data) | no (book OFI); proxy (trade imbalance) | L2 (proxy) | Predictive value at bar scale: none [E10-Q4] |
| Cumulative delta (CVD) | E (definition) / D (use) | weak | proxy | L2 (proxy) | Proxy CVD ≈ cumulative candle colour × volume |
| Delta divergence, absorption, exhaustion | D → C | none to contradicted | proxy | L5 claims | Absorption is the norm on rejection bars and leans continuation [study: orderflow_micro B3] |
| Stacked imbalance (footprint) | D | none | partial (Premium footprint) | L5 claim | No validation found |
| Trade intensity (trades per unit time) | A | moderate | proxy (FX tick volume, crypto trade count not in Pine) | L2 | See `08` §3.17 |
| Order-flow toxicity, VPIN | A → C | contested | proxy-of-proxy | L4 | Inferred VPIN diverges from true VPIN [paper-index] |
| Stop cascades and the post-sweep volatility burst | A | strong (FX literature) / moderate (bars) | yes (timing factor) | L3/L2 | The one robust bar-level microstructure effect |
| Delayed data feed | E | strong | yes | L1 | CME data free on TradingView = 10-minute delay [study-verified] |
| Market internals (TICK, ADD, TRIN) as flow proxies | A/D | none for the engine's problem | yes (US index only) | L2 | No incremental value after time alignment [study: x1_internals] |
| Crypto liquidation levels / heatmaps | E (mechanics) / C (magnet) | none for forecasting | proxy | L5 claim | Proxy heatmap null [study: orderflow_micro B9] |

---

## 3. Features

### 3.1 Price grid: tick size, ticks per ATR, large-tick flag
- **Classification:** E; strong.
- **Definition:** The minimum price increment (tick) and its relation to typical movement. The ratio R_t = A_t / tick says how many ticks an average bar spans. A market is "large-tick" at a timeframe when the spread is almost always one tick and queues are long relative to trade size.
- **Market mechanism:** On a large-tick contract price moves in discrete one-tick steps after a queue is depleted, so queue sizes carry information (on 10 liquid Nasdaq stocks, queue imbalance gave "a considerable improvement" in predicting the next mid-price move for large-tick stocks and "a moderate improvement" for small-tick ones [paper-index: Gould & Bonart 2015, arXiv 1512.03492; R10 re-opened, wording softened from "much better"]). Fast trend following on *daily* signals (τ = 5-50 days, about 100 futures) collapsed after about 2009 on small-tick contracts but survived on large-tick ones [study: quant_regime, Kurth, Eisler, Rej & Bouchaud 2026; R10: the draft said "short-term", which could be read as intraday]. Every fixed-tick rule ("1-2 ticks beyond the swing") behaves differently across instruments: the rejected-sweep median depth spans ×2.2 in ATR units but ×20 in percent of price across 11 series [study: orderflow_micro §1.4].
- **Mathematical implementation:**
  - tick = `syminfo.mintick`; R_t = A_t / tick (known at t).
  - `ticks(x) = x / syminfo.mintick`; `atrUnits(x) = x / A_t`.
  - Large-tick flag at the chart TF: LT_t = 1 if median over 200 bars of (H − L)/tick < 4, else 0 (a bar typically spans fewer than 4 ticks). Default 4 is a judgement: at ≤ 3 ticks per bar, one-tick rounding changes ATR-unit features by ≥ 25%. Untuned; evaluate in Phase 6.
  - Cost in ATR units: c_ATR = (spread + 2·slippage + fee_ticks) · tick / A_t, round trip, all in ticks (§3.7) [R10: fee term added for consistency with §3.7].
  - Edge cases: A_t is `na` during the first 14 bars (and 0 on a flat feed), and a non-positive `syminfo.mintick` is guarded even though no case was observed. The ratios then return `na` and every downstream feature shows `n/a`, never 0 [R10].
- **Required data:** `syminfo.mintick`, `syminfo.pointvalue`, chart OHLC.
- **Pine v6 availability:** built-ins; trivial cost. Feasible.
- **Proxy limitations:** The bar range is not the spread. LT_t says "few ticks per bar", not "one-tick spread"; FX feeds with fractional pips and crypto with tiny ticks are always small-tick.
- **Useful when:** normalising every distance (M02); flagging 1-minute charts of large-tick contracts where ATR-unit thresholds become coarse.
- **Fails when:** the feed's `mintick` differs from the exchange tick (some CFDs, back-adjusted continuous futures whose adjusted prices are off-grid).
- **Validation experiment:** VX-02-6 (§8): do ATR-unit sweep classes and buffers behave differently when LT_t = 1? Pre-registered: rejected-sweep depth quantiles in ATR units differ by > 25% between LT = 1 and LT = 0 bars of the same instrument family.
- **Existing evidence:** [study: orderflow_micro §1.4] (ATR beats ticks and percent for stop-band depth, 11 series); [paper-index] Gould & Bonart 2015.
- **APEX recommendation:** **INCLUDE-CORE** (M02). Every distance in APEX is stored in ticks and ATR units. The large-tick flag is a data-quality annotation, not a score input. No redundancy.
- **Sources:** [docs: reference/syminfo.md]; Gould & Bonart (2015) arXiv 1512.03492 [paper-index]; study reports orderflow_micro, quant_regime.

### 3.2 Bid, ask, midprice and the bid-ask spread
- **Classification:** E; strong.
- **Definition:** Best bid b (highest resting buy limit), best ask a (lowest resting sell limit), midprice m = (a + b)/2, quoted spread s = a − b, effective spread 2·|p − m| for a trade at p.
- **Market mechanism:** The spread compensates liquidity providers for order-processing cost, inventory risk and adverse selection (Glosten & Milgrom 1985; Kyle 1985) [unverified: classic theory, not re-opened]. It is the minimum round-trip cost of a marketable entry and exit. Spreads widen at session rolls, news and thin hours: FX spreads widen from a fraction of a pip to several pips at the 17:00 New York rollover, when under 0.6% of daily FX volume trades 16:00-18:00 ET [study: asset_specific C4, CME and BidFX sources].
- **Mathematical implementation:**
  - In Pine the true spread exists only on a "1T" chart: s_tick = ask − bid at each trade print [docs: reference/bar_variables.md]. A bar-based engine cannot use it.
  - APEX therefore takes the spread as a **user input** in ticks, `costSpreadTicks` (default `na` = unknown → every cost-dependent output is labelled "incomplete", spec §16).
  - Optional asset-class preset tables are display hints only, never silent defaults.
  - OHLC estimators (documented, not adopted):
    - Roll (1984): ŝ = 2·√(−Cov(ΔC_t, ΔC_{t−1})) when the covariance is negative, undefined otherwise.
    - Corwin & Schultz (2012), two consecutive bars t, t+1: β = Σ_{k=0}^{1} [ln(H_{t+k}/L_{t+k})]², γ = [ln(max(H_t, H_{t+1}) / min(L_t, L_{t+1}))]², α = (√(2β) − √β)/(3 − 2√2) − √(γ/(3 − 2√2)), Ŝ = 2(e^α − 1)/(1 + e^α); known at t+1.
    - Abdi & Ranaldo (2017): η_t = (ln H_t + ln L_t)/2, c_t = ln C_t, ŝ² = 4·mean[(c_t − η_t)(c_t − η_{t+1})], Ŝ = √max(ŝ², 0); known at t+1.
    - Formulas as commonly reproduced; the original papers were not re-opened [unverified]. Their existence and use as the standard benchmark set is confirmed by Brouty, Garcin & Roccaro (2024) [paper-index, arXiv 2407.17401].
- **Required data:** true quotes (not available); for estimators, OHLC.
- **Pine v6 availability:** `bid`/`ask` on 1T only; estimators feasible but see below. Feasible as user input.
- **Proxy limitations:** The estimators are dominated by volatility. On daily data, percent-cost proxies built from high-low-open-close prices correlate more with realized variance than with high-frequency liquidity benchmarks; only the closing *quoted* spread tracks liquidity better [paper-index: Będowska-Sójka & Echaust 2020, Entropy 22(7):783]. On intraday bars the bid-ask bounce is a small fraction of the range, so the estimators are mostly noise. TradingView FX charts are typically bid-plotted, so the ask side is invisible [study: asset_specific §1, C3/C4].
- **Useful when:** the user supplies the real spread; the Risk engine converts it to ATR units and compares it with the expected move.
- **Fails when:** the user leaves the cost unknown (then APEX must say "incomplete", not assume zero); spread spikes at rolls and news that a constant input misses.
- **Validation experiment:** VX-02-2 (§8): Corwin-Schultz and Abdi-Ranaldo vs true quoted spread on one liquid crypto pair (bookTicker data); pass only if rank correlation with the true spread ≥ 0.5 after partialling out |return| and range.
- **Existing evidence:** [paper-index] Będowska-Sójka & Echaust (2020); [study: asset_specific C4].
- **APEX recommendation:** **INCLUDE-CORE as a user input** (M22 Risk Assessment), with the "incomplete" label when unknown and a session-roll warning window (spread risk flag 16:45-18:15 ET for FX and metals, configurable). OHLC spread estimators: **EXCLUDE** (they measure volatility, which M09 already measures). Redundancy: the estimators would double-count ATR/realized volatility.
- **Sources:** [docs: reference/bar_variables.md `ask`, `bid`; release_notes.md Feb 2025]; Będowska-Sójka & Echaust (2020) PMC7517344 [paper-index]; Brouty et al. (2024) arXiv 2407.17401 [paper-index]; Roll (1984) J. Finance 39(4); Corwin & Schultz (2012) J. Finance 67(2); Abdi & Ranaldo (2017) RFS 30(12) [all three unverified].

### 3.3 Market vs limit orders; liquidity taking vs provision; aggressive vs passive
- **Classification:** E; strong.
- **Definition:** A marketable order (market order, or a limit priced through the opposite best) executes immediately against resting orders and *takes* liquidity; it is the **aggressor**. A non-marketable limit order rests in the book and *provides* liquidity; it is **passive**. Every trade has exactly one aggressor and one passive side. Cancellations and modifications change displayed liquidity without trading; partial executions leave the remainder resting.
- **Market mechanism:** Price moves when aggressive flow exhausts the queue at the best price; resting depth is the "liquidity" that DOL theory says price is drawn to. Over short intervals price changes are driven mainly by the order-flow imbalance at the best quotes, linearly, with slope inversely proportional to depth [paper-index: Cont, Kukanov & Stoikov, arXiv 1011.6402]. In ES at one-second frequency, price and flow impacts are significant and shocks dissipate almost entirely within a second [paper-index: Takahashi 2025, arXiv 2508.06788].
- **Mathematical implementation:** Not computable. The concept defines the vocabulary for §3.8-3.11 and for the sweep classes in `03` (a sweep is aggressive flow that consumed resting stops-turned-market-orders beyond a level).
- **Required data:** a tape with aggressor flags (not available).
- **Pine v6 availability:** infeasible.
- **Proxy limitations:** A green candle does not mean buyers were aggressive: a bar can close up on net seller-initiated volume when passive buyers lift their own bids, or on thin quotes. Bar-sign agreement with true taker flow is 66% on BTC 1h [E10-Q4; study: orderflow_micro D1].
- **Useful when:** explaining why sweeps and stop runs happen (documentation, tooltips).
- **Fails when:** treated as observable.
- **Validation experiment:** none (definitional); proxies are tested in §3.8.
- **Existing evidence:** [paper-index] Cont, Kukanov & Stoikov; Takahashi 2025.
- **APEX recommendation:** **EXCLUDE** as a feature (documentation only). APEX never prints "buyers" or "sellers in control" as a fact.
- **Sources:** Cont, Kukanov & Stoikov, arXiv 1011.6402 [paper-index; study-verified]; Takahashi (2025) arXiv 2508.06788 [paper-index].

### 3.4 Order types and why the displayed price is not the fill price
- **Classification:** E; strong.
- **Definition and relevance:**

| Order type | Executes | Relevance to APEX |
|---|---|---|
| Market | immediately at available prices; walks the book | slippage = distance walked; the stop-run mechanism |
| Limit | at the limit or better, if reached and the queue clears | fill not guaranteed even when price touches the limit (queue, §3.5) |
| Stop (stop-market) | becomes a market order when the trigger trades | stops beyond swings turn into same-direction market orders: cascades (§3.15) |
| Stop-limit | becomes a limit order at the trigger | may not fill through a gap: invalidation can be skipped |
| Market-if-touched | becomes a market order when the trigger trades (on the favourable side) | take-profit flow at levels |
| IOC / FOK | fill what is available now and cancel the rest / all or nothing | aggressive flow that leaves no resting trace |
| GTC / GTD / day | lifetime | stops live a median 0.46 days in FX (Osler 2005) [study: orderflow_micro L3, A-read] |
| Trailing stop | trigger follows price | refreshes stop clusters behind trends |
| Bracket / OCO / conditional | linked entry, stop and target | clustered take-profits exactly at round numbers, stops just beyond them (Osler 2003) [study: orderflow_micro L1] |

- **Market mechanism:** Stop orders are the physical content of "liquidity pools". Osler's bank order book: stop-buys sit at 01-10 above a "00" 14.4% of the time vs 7.4% at 90-99 below; take-profits sit at "00" 9.3% of the time [study: orderflow_micro L1, numbers via sibling ict_liq].
- **Mathematical implementation:** none in the indicator; the Risk engine models a market-order entry at the next bar's open plus slippage (§3.7) and treats stop exits as market orders filled at the stop price plus slippage, or at the open when a gap jumps the stop (gap-through guard, `asset_specific` ASSET-2).
- **Required data:** none beyond OHLC for the cost model.
- **Pine v6 availability:** documentation; the cost model is feasible.
- **Proxy limitations:** OHLC cannot tell whether a limit at a touched price would have filled.
- **Useful when:** realistic tradeability (M22) and honest backtests (E12).
- **Fails when:** a backtest assumes limit fills on touch (optimistic, ignores queue and adverse selection, §3.12).
- **Validation experiment:** covered by E12 tradeability (fills at next open + slippage vs touch fills).
- **Existing evidence:** [study: orderflow_micro L1-L3, L15].
- **APEX recommendation:** **INCLUDE-CORE** as the execution convention in M22 (market-order entry next open; stop exits with gap handling; limit fills only if price trades *through* the limit by ≥ 1 tick). No feature.
- **Sources:** Osler (2003) J. Finance 58(5); Osler (2005) JIMF [study-verified via orderflow_micro / ict_liq]; CFTC (Fett & McPhail) stop orders summary [study: A only].

### 3.5 Order-book depth (Level 2), order-by-order data (Level 3) and queue priority
- **Classification:** E; strong for the mechanics; no evidence needed.
- **Definition:** Level 1 = best bid/ask and last trade. Level 2 = aggregated size at each price level (market-by-price). Level 3 = every order with its queue position (market-by-order). Queue priority decides who fills at a price: price-time (FIFO) gives priority to the earliest order; pro-rata allocates by size (used on some interest-rate products). The CME matching-algorithm page could not be opened in this session; that ES/NQ use FIFO is standard knowledge, marked [unverified here].
- **Market mechanism:** Support and resistance coincide with peaks in limit-order depth (Kavajecz & Odders-White 2004) [study-verified: academic_sr S4]; large price changes happen where the book has gaps next to the best price (Farmer et al. 2004) [study-verified]. Queue position has value because early orders fill before the price moves against them; it can be quantified only with an order-book model [paper-index: Huang, Pulido, Rosenbaum, Saliba & Sfendourakis, arXiv 1902.10743].
- **Mathematical implementation:** **None. APEX must not compute, draw or imply depth.** Specifically forbidden: "liquidity heatmaps" from OHLCV, "resting orders at level X" labels, depth bars derived from volume profile (traded volume is not resting volume), queue estimates.
- **Required data:** exchange depth feeds (MBP/MBO).
- **Pine v6 availability:** infeasible: no `request.*` returns depth [docs: reference/request.md lists security, security_lower_tf, footprint, financial, economic, dividends, earnings, splits, currency_rate, seed; none returns the book].
- **Proxy limitations:** Volume profile measures where trades *happened*, not where orders *rest*. Equal highs and swing extremes are where stops and limits are *likely* to rest (L4 interpretation), never an observed book.
- **Useful when:** never as data; as documentation for why levels matter.
- **Fails when:** a feature silently treats a traded-volume node as a "wall" (DOL v2's ×0.85 thick-path penalty, baseline line 1947, was unsupported [study: amt_profile §0.2, orderflow_micro OF-5]).
- **Validation experiment:** none possible.
- **Existing evidence:** [study: academic_sr S4, orderflow_micro L5, L10].
- **APEX recommendation:** **EXCLUDE** (impossible). Add a red-team test that greps the source for depth/heatmap/order-book wording in labels.
- **Sources:** Kavajecz & Odders-White (2004) RFS 17(4); Farmer et al. (2004) arXiv cond-mat/0312703 [both study-verified]; Huang et al. (2019) arXiv 1902.10743 [paper-index]; [docs: reference/request.md].

### 3.6 Market impact: square-root law, Kyle's λ, Almgren-Chriss, implementation shortfall
- **Classification:** A; strong (square-root law, IS accounting) / strong theory, weak estimability (Kyle's λ from bars).
- **Definition:**
  - **Square-root law:** the average price impact of a metaorder of total size Q executed over a period is I(Q) ≈ Y·σ_D·(Q/V_D)^δ with δ ≈ 1/2, σ_D daily volatility, V_D daily volume, Y a constant of order one.
  - **Kyle's λ:** the price response per unit of signed order flow: ΔP = λ·(signed flow) + noise (Kyle 1985) [unverified].
  - **Almgren-Chriss:** choose a liquidation trajectory minimising expected cost plus a risk-aversion multiple of cost variance, with linear permanent and temporary impact (Almgren & Chriss 2000) [unverified].
  - **Implementation shortfall (IS):** side·(average fill price − decision price)·Q plus fees plus the opportunity cost of unfilled size. **Arrival price** = the mid (or last) when the order is released.
  - **Temporary vs permanent impact [R10, added for ∞ §3.3]:** the temporary part is the price concession paid while the order executes and decays afterwards; the permanent part is the shift in price that remains. Executing faster raises temporary impact (and cost) but lowers the risk of price drift while waiting; Almgren-Chriss formalises that speed-risk trade-off. Maitrier et al. (below) report impact that decays as an inverse square root of time after execution, i.e. a large share of it is transient.
- **Market mechanism:** Revealed liquidity is tiny, so large orders are split and executed over long periods; order flow is long-memory and impact is concave [paper-index: Bouchaud, Farmer & Lillo 2008, arXiv 0809.0822]. A V-shaped latent supply/demand profile explains the square root [paper-index: Tóth et al. 2011, arXiv 1105.1694]. On all trading accounts of all liquid Tokyo Stock Exchange stocks over eight years, δ = 1/2 within statistical error at the stock and trader level [paper-index: Sato & Kanazawa, arXiv 2411.13965]. The square root already holds for single child orders once the market has "digested" them, followed by an inverse-square-root decay in time, and synthetic (scrambled) metaorders show the same law: impact is largely mechanical [paper-index: Maitrier, Loeper, Kanazawa & Bouchaud, arXiv 2502.16246].
- **Mathematical implementation (what APEX can do):**
  - IS accounting for signals (M22): decision price = signal bar close C_t; arrival = O_{t+1}; expected fill = O_{t+1} + side·(s/2 + slip)·tick. Report cost and the arrival gap |O_{t+1} − C_t| / A_t as measured quantities (known at t+1). This is what E12 uses.
  - Impact for a user size Q (optional): I (price units) ≈ Y·σ_D·P·√(Q/V̄_D), with σ_D the daily return volatility (20-day close-to-close σ of log returns; ATR_D/P is a rougher substitute), P the price, V̄_D the 20-session median of daily volume via `request.security(syminfo.tickerid, "D", ta.median(volume, 20)[1], lookahead = barmerge.lookahead_on)`, and Y = 0.5 as a placeholder. Divide by `syminfo.mintick` for ticks. [R10: the draft mixed a dimensionless σ with a price-unit result, and its request returned only yesterday's volume, not a 20-session median.]
  - **[R10] What the formula gives for retail sizes is instrument-dependent, so "negligible" cannot be asserted in general.** With Y = 0.5 and local data (`out_r10_checks.txt` F):
    - ES (C1, to 2026-04-15: P 7,058, σ_D 1.07%, V̄_D 1.70M): 1 lot 0.12 ticks, 10 lots 0.37, 100 lots 1.16;
    - NQ (N1, to 2025-12-11: P 26,091, σ_D 1.22%, V̄_D 597K): 1 lot 0.82 ticks, 10 lots 2.6, 100 lots 8.2.
    On ES the half-spread (0.5 tick at a 1-tick spread) dominates; on NQ the formula's number is already larger at 1 lot. These Q/V ratios (10⁻⁶ to 10⁻⁴) are far below typical metaorder sizes. Maitrier et al. report the square root already for single child orders on the TSE, but whether Y and the law carry over to one-lot futures orders is not established by any source opened here [unverified]. Y is unknown per instrument, so the number is an order-of-magnitude note, never a precise cost; the honest output compares it with the user's spread input and says which dominates.
  - Kyle's λ from bars: λ̂ = Cov(ΔC_j, δ̂_j)/Var(δ̂_j) over intrabars j of a session. **Not adopted**, for two reasons.
    - Every Pine δ̂ (§3.8) is itself computed from price changes, so λ̂ is mechanically positive and uninterpretable.
    - Inferred trade signs can flip the measured λ. On a prediction-market order book where on-chain settlement gives the true aggressor, trade direction inferred from the public feed agreed with the truth on only 59% of buckets. Kyle's λ changed sign between inferred and true directions on 60% and 43% of markets in two 7-day windows [paper-index: Dubach 2026, arXiv 2604.24366; a crypto-style venue, not a futures exchange].
  - Amihud illiquidity on bars: ILLIQ_t = |ln(C_t/C_{t−1})| / (C_t·V_t) (Amihud 2002) [unverified]; on futures the denominator needs `syminfo.pointvalue` to be a currency volume, and it is undefined on zero-volume bars [R10]. It is a ratio of volatility to dollar volume; clock-normalised relative volume (`08` §3.2) captures "thin" periods more directly.
- **Required data:** for the law itself: metaorders (account-level data). For APEX's use: daily volume, volatility, user size, user spread.
- **Pine v6 availability:** IS accounting feasible (M22); impact note feasible (one daily request, often shared with existing HTF requests); λ and Almgren-Chriss not meaningful in an indicator.
- **Proxy limitations:** V_D on a continuous futures symbol is the active contract's volume around rolls; crypto V_D is single-venue (`08` §3.18); Y varies.
- **Useful when:** warning that a stop or target closer than the cost is not tradeable; documenting why execution prices differ from chart prices.
- **Fails when:** presented as a precise slippage forecast; applied to tiny orders where the half-spread dominates.
- **Validation experiment:** E12 tradeability (IS from signal close to next open, by session) — already registered. For impact itself none is possible without execution data (data need DN-3).
- **Existing evidence:** [paper-index] Tóth et al. 2011; Bouchaud, Farmer & Lillo 2008; Sato & Kanazawa 2024; Maitrier et al. 2025; Muhle-Karbe, Ouazzani Chahdi, Rosenbaum & Szymanski 2026 (arXiv 2601.23172: a unified Hawkes model gives power-law impact consistent with the square root).
- **APEX recommendation:** IS accounting **INCLUDE-CORE** (M22). Size-aware square-root impact note **INCLUDE-OPTIONAL** (off by default; only when the user enters a size; labelled "order-of-magnitude"; shown next to the half-spread, never replaced by "negligible" without that comparison [R10]). Kyle's λ, Amihud ILLIQ, Almgren-Chriss: **RESEARCH-ONLY** (documentation). Redundancy: ILLIQ overlaps ATR and relative volume.
- **Sources:** Tóth et al. (2011) arXiv 1105.1694; Bouchaud, Farmer & Lillo (2008) arXiv 0809.0822; Sato & Kanazawa arXiv 2411.13965; Maitrier et al. arXiv 2502.16246; Muhle-Karbe et al. arXiv 2601.23172 [all paper-index]; Kyle (1985) Econometrica 53(6); Almgren & Chriss (2000) J. Risk 3; Amihud (2002) J. Financial Markets 5(1) [unverified].

### 3.7 Slippage and execution cost
- **Classification:** E; strong.
- **Definition:** Slippage = side·(fill price − intended price). For a market order it is the half-spread plus any depth walked; for a stop it includes the gap between trigger and fill.
- **Market mechanism:** Cost is highest exactly when signals cluster: at session opens, news, rolls and after sweeps (the burst of §3.15). Stops execute more on volatile days and supply liquidity in the direction of the move [study: orderflow_micro L15, CFTC summary, A only].
- **Mathematical implementation:**
  - User inputs: `costSpreadTicks`, `costSlipTicks` (per side), `costFee` (per round trip, in ticks or currency); `na` = unknown.
  - Round-trip cost in ATR units: c_ATR,t = (s + 2·slip + fee_ticks)·tick / A_t (known at t).
  - Tradeability gate (M22): a setup with target distance d_T and stop distance d_S (ATR units) is "cost-dominated" when c_ATR ≥ k_c·min(d_T, d_S), default k_c = 0.10 (cost above 10% of the smaller leg). The default is a design choice for display; E12 measures the after-cost expectancy curve versus k_c.
  - Session multiplier (optional): slip × m_session, m = 2 in the configured roll window and the first bar after a session open; documented as an assumption.
- **Required data:** user cost inputs; ATR; session clock.
- **Pine v6 availability:** feasible, trivial.
- **Proxy limitations:** constant costs miss spread spikes; the gap-through convention approximates stop fills.
- **Useful when:** filtering signals whose expected move is too small for the cost (spec §16).
- **Fails when:** costs are left at zero by default (forbidden: unknown must display "incomplete").
- **Validation experiment:** E12 (registered): after-cost expectancy of APEX signals vs k_c and cost assumptions.
- **Existing evidence:** [study: trade_mgmt, orderflow_micro]; E12 pre-registration.
- **APEX recommendation:** **INCLUDE-CORE** (M22). Redundant with nothing; it consumes ATR from M09.
- **Sources:** E12 pre-registration (`apex/research/experiments/E12_tradeability.md`); study reports.

### 3.8 Aggressor-side volume and trade classification (estimated delta)
- **Classification:** A; moderate (the literature on classification accuracy); the estimates are proxies.
- **Definition:** Buy volume V⁺ and sell volume V⁻ by aggressor, delta δ = V⁺ − V⁻. Without aggressor flags, δ is estimated:
  - **Tick rule:** a trade is a buy if its price is above the previous different price (s_i = sign(p_i − p_{i−1}), carried forward when zero).
  - **Lee-Ready:** quote rule (above mid = buy) with the tick rule at the mid (Lee & Ready 1991) [unverified].
  - **Bulk volume classification (BVC):** V⁺ = V·Φ(ΔP/σ_ΔP) per bar (Easley, López de Prado & O'Hara 2012/2016) [study-verified for the 2016 paper].
  - **Candle proxies:** bar sign V·sign(C − O); close location V·(2C − H − L)/(H − L).
- **Market mechanism:** True δ moves price contemporaneously (§3.3). The question is only how well a bar-level estimate tracks true δ.
- **Mathematical implementation (Pine, bar t, intrabars j ∈ J_t at intrabar timeframe τ):**
  - Bar sign: δ̂¹_t = Σ_j V_j·sign(C_j − O_j).
  - Close location: δ̂²_t = Σ_j V_j·(2C_j − H_j − L_j)/(H_j − L_j) (0 when H_j = L_j).
  - BVC: δ̂³_t = Σ_j V_j·(2Φ(z_j) − 1), z_j = ΔC_j / σ_j, σ_j = standard deviation of ΔC over the last 100 intrabars up to and including j (computed inside the lower-TF context, so no look-ahead). If σ_j = 0 (100 flat intrabars on a thin symbol) z_j is undefined: set the term to 0 and count it as "unclassified" [R10].
  - Intrabar tick rule: δ̂⁴_t = Σ_j V_j·s_j, s_j = sign(C_j − C_{j−1}) carried forward when zero.
  - Normalised: f_t = δ̂_t / Σ_j V_j ∈ [−1, 1]; `na` when Σ_j V_j = 0 or the intrabar array is empty [R10]. Known at the close of t; provisional while t is live.
  - Pine sketch (one request; τ = "1" when the chart TF ≤ 60 minutes, else the largest TF giving ≥ 24 intrabars):
    ```pine
    f_ts() =>
        var float s = 0.0
        float d = math.sign(ta.change(close))
        s := d != 0 ? d : s
        s
    f_z() =>
        float sd = ta.stdev(ta.change(close), 100)
        sd > 0 ? ta.change(close) / sd : 0.0      // [R10] zero-variance guard
    [ltV, ltZ, ltS] = request.security_lower_tf(syminfo.tickerid, ltfTau,
         [volume, f_z(), f_ts()], ignore_invalid_timeframe = true, calc_bars_count = 100000)   // [R10] explicit budget
    ```
    Whether a user function with `var` state evaluates correctly inside the lower-TF context must be confirmed by compilation and a parity test in Phase 5 [unverified].
- **Required data:** intrabar OHLCV; true aggressor data only for validation.
- **Pine v6 availability:** `request.security_lower_tf`, one extra request; 100K intrabars ≈ 69 days of 1-minute bars for a 24-hour market, **only if** `calc_bars_count` is set (the newer docs give a default equal to the chart-bar count, which is 3.6-29 days of 1-minute CME data for 5K-40K bars [R10; `out_r10_checks.txt` E]). Feasible (partial history on long charts).
- **Proxy limitations (measured):**
  - **Against a 1-second tick-rule reference (CME 6E, 6B, M6E, M6B, MBT, MET; 2026-03-08 → 04-15):** chart-bar proxies agree on sign **52-74%** at 5m-1h (6E 5m: bar sign 66.5%, close location 65.2%, BVC 67.3%, Pearson r 0.44-0.55; all six series r 0.34-0.64). Summed over **1-minute intrabars**, BVC and the tick rule agree **72-80%** on 6E/6B/M6E/MBT/MET (r 0.60-0.75) and **79-88%** on the thin M6B. Their partial correlation with the reference given the bar's own return is 0.42-0.84, vs −0.07 to 0.22 for bar sign and close location and −0.02 to 0.57 for chart-bar BVC (highest on thin contracts) [E10-Q4, rows re-read by R10]. [R10 corrected: the draft gave 58-74%, "82-88% on M6B" (the M6B 1h tick rule is 82.8% but BVC 78.6%) and 0.06-0.26; E10 B4 itself was corrected the same way on 2026-11-30.] Against any function of the bar's own return (20 return bins), bar sign and close location add ΔR² −0.020 to +0.018; 1-minute-intrabar BVC and tick rule add +0.12 to +0.54 [E10-F2, Q4c]. Caveat: the intrabar tick rule and the reference are the same algorithm at two resolutions, so this agreement is mostly two path-based estimates agreeing with each other, not truth (E10's own reading).
  - **Against true aggressor flow (Binance BTCUSDC, taker-buy volume, 16,560 hours 2024-01 → 2025-11):** 1h bar sign 66.0% (r 0.33), close location 62.4%, BVC 65.8%; partial r given return 0.06-0.11. With 1h intrabars, 4h bars 60-64% and daily bars 57-62%: **coarse intrabars add nothing** [E10-Q4; study: orderflow_micro D1, 60-66%].
  - **[E10-F2, Q4b; added by R10] 1-minute intrabars against true aggressor flow (cross-venue).** Proxies built from Bitstamp 1-minute bars of the same UTC hour, scored against Binance taker delta (16,547 hours; 1h returns of the two venues correlate 0.9985): the volume-weighted 1-minute tick rule (the estimator recommended below) agrees on sign **61.9%** at 1h and 60.7% at 4h, below the Binance hourly bar sign (66.0% / 63.1%). The best intrabar proxy (equal-weight BVC) reaches 64.3% / 61.4%; the equal-weight tick rule is the worst (55.2% / 54.5%). Over the bar's own return, intrabar proxies add ΔR² ≤ 0.009. The pre-registered rule (≥ +5 pp and ΔR² ≥ 0.05) is not met: **against true flow, a 1-minute candle "delta" is a re-expression of the price path.** Caveat: the minute path came from a different venue than the truth; a same-venue test (Binance 1-minute klines) was blocked by the network proxy.
  - Literature: BVC is less accurate than the tick rule and Lee-Ready (Chakrabarty, Pascual & Shkilko 2015) [study-verified].
    - On ground-truth settlement data from a prediction market (1.20 billion trades), aggregate tick-rule and BVC accuracy is 49.83% and 50.51%, and the classification errors bias inferred VPIN and OFI [paper-index: Qin & Yang 2026, arXiv 2606.04217].
    - On a different prediction-market sample with quotes (16.6 million prints), equal-day balanced accuracy is 0.942 for Lee-Ready, 0.768 for the tick test and 0.670 for retrospective BVC. Under share-volume weights the measured five-minute taker impact is +0.689 cents with true signs but −0.374 (tick) and −0.119 cents (BVC) with inferred signs. That sign reversal disappears when tied print rows are excluded [paper-index: Dubach 2026, arXiv 2610.06412]. **Correction from the first pass**: the draft said "sign errors reverse measured impact" without the tied-print condition.
    - Prediction markets are a long way from CME futures. These papers show how a classifier *can* fail against ground truth, not how it fails on ES or NQ.
  - So: a candle tells you the sign of true delta about two times in three. The one available test of 1-minute intrabars against *true* aggressor flow (cross-venue, above) found **no improvement**; a same-venue test is still open (DN-1). [R10: the draft said "untested"; E10-F2 has since run the cross-venue version.]
  - **TradingView's "up/down volume".** TradingView ships built-in Up/Down Volume and Volume Delta indicators. My understanding is that they request lower-timeframe bars and assign each bar's volume to "up" or "down" from its price direction [unverified: the Help Center article and the library that does the request are not in the docs mirror, and the article could not be opened]. The mirror documents only two relevant paths:
    - `request.security_lower_tf` (arrays of intrabar OHLCV);
    - `request.footprint` (§3.13), which "categorizes volume values from lower timeframes as 'buy' (upward) or 'sell' (downward) based on intrabar price action" [docs: concepts/other_timeframes_and_data.md 2619].
    
    Whatever the exact rule, any up/down split built from intrabar price direction belongs to the same estimate class as δ̂¹/δ̂⁴ above. It must carry the same proxy label. It is not exchange aggressor data.
- **Useful when:** a trader wants a labelled pressure readout; ledger cells that test delta context on the user's own chart.
- **Fails when:** read as order flow; on FX (tick volume, `08` §3.17); on bars with few intrabars; when the intrabar history runs out (older bars silently have no data, must show `na`).
- **Validation experiment:** VX-02-1 (§8): truth test with 1-minute Binance klines (taker-buy volume is in every kline): does the 1-minute intrabar tick rule reach ≥ 75% sign agreement with true 1h delta? [R10: the cross-venue version (E10-F2) gave 61.9%; the same-venue version remains open.]
- **Existing evidence:** [E10-Q4]; [study: orderflow_micro D1, L27]; [paper-index] Qin & Yang 2026; Dubach 2026.
- **APEX recommendation:** **INCLUDE-OPTIONAL** (M10, off by default), as a labelled display only: the intrabar tick-rule estimate. Against the 1-second reference it ties with intrabar BVC: 6E 5m 73.5% vs 75.3%, 15m 73.6% vs 76.4%, 1h 75.6% vs 74.7%. The tick rule was chosen because trade-level studies rank it above BVC against ground truth (Chakrabarty et al.; Dubach 0.768 vs 0.670). **[R10] Against true BTC aggressor flow, built from 1-minute bars, it does worse than the hourly candle (61.9% vs 66.0%) and the equal-weight BVC does slightly better (64.3%) [E10-F2]; neither carries aggressor information beyond the price path.** The choice between the two is therefore a labelling convention, not an accuracy ranking, and the readout must not be described as closer to order flow than a candle. It is shown as "Est. buy-sell pressure (tick-rule proxy on 1-min bars; not exchange aggressor data)", with `na` when intrabars are missing or `syminfo.volumetype == "tick"` is detected (`08` §3.17). **Never** a score input to D, Draw or Setup. Redundancy: chart-bar candle proxies are mostly the bar's return (partial r −0.07 to 0.22 for bar sign and close location; ΔR² over return bins −0.020 to +0.018 [E10-F2]), so they duplicate momentum and close location; if the block is on, show one estimator only.
- **Sources:** E10 (`out/q4_delta_proxies.txt`; `out/e2_delta_truth.txt` [R10]); Chakrabarty, Pascual & Shkilko (2015) JFM 25; Easley, López de Prado & O'Hara (2016) JFE 120(2) [study-verified]; Qin & Yang (2026) arXiv 2606.04217; Dubach (2026) arXiv 2610.06412 [paper-index]; Lee & Ready (1991) J. Finance 46(2) [unverified]; [docs: concepts/other_timeframes_and_data.md 1024-1060; writing_scripts/limitations.md 261-271].

### 3.9 Volume imbalance and order-flow imbalance (OFI)
- **Classification:** A; strong for book OFI (contemporaneous); none for bar-level predictive use.
- **Definition:** Book OFI (Cont, Kukanov & Stoikov): over an interval, the sum of signed changes in best-bid and best-ask queue sizes (bid size up or ask size down = buy pressure). Trade imbalance: δ/V over an interval. Footprint "imbalance": buy volume at one price vs sell volume at the adjacent price (§3.13).
- **Market mechanism:** OFI moves price contemporaneously with slope ∝ 1/depth [paper-index]. Predictability decays fast: market-wide order-imbalance predictability lasted ≤ 30 min in 1996, ≤ 10 min in 1999 and ≤ 5 min in 2002 (Chordia, Roll & Subrahmanyam 2005) [study-verified: x1_internals L-series]; extreme order-sign bias accompanies pinned prices, not large returns (Patzelt & Bouchaud 2017) [study-verified]. Exceptions exist in crypto: opening imbalance at quarter-hour marks predicts 4-12 h perpetual returns in 6 Binance contracts (Kim & Hansen 2026) [study-verified, abstract]; 15-minute reversal after taker-driven moves, 1.3 bp gross vs ≈ 5 bp cost (Kitron & Wengrowicz 2026) [study-verified].
- **Mathematical implementation:** Book OFI: not computable. Bar trade-imbalance proxy: f_t of §3.8; smoothed ī_t = EMA_5(f_t).
- **Required data:** quotes and sizes (book OFI); intrabars (proxy).
- **Pine v6 availability:** book OFI infeasible; proxy feasible (§3.8).
- **Proxy limitations:** inherits §3.8's sign agreement (52-88% against a path-based reference, 55-66% against true flow [R10 corrected from "60-75%"]); at bar scale the contemporaneous relation is already in the bar's return.
- **Useful when:** never as a forecast at APEX timeframes; as a display only.
- **Fails when:** used to predict. Measured: OOS R² of r_{t+1} on r_t plus δ/V is −0.030% (vs −0.029% without) on 6E 5m with the reference delta, −0.287% (vs −0.274%) on 6B 5m, and −0.016% (vs +0.012%) on BTC 1h with **true** delta [E10-Q4].
- **Validation experiment:** none beyond VX-02-1; the predictive question is answered negatively at 5m/1h.
- **Existing evidence:** [E10-Q4]; [paper-index] Cont, Kukanov & Stoikov; [study: x1_internals, orderflow_micro L12, L13, L28].
- **APEX recommendation:** **EXCLUDE** book OFI (impossible); bar imbalance proxy **RESEARCH-ONLY** (it is the §3.8 estimate; no separate feature). Redundancy: identical to §3.8 and §3.10.
- **Sources:** as listed.

### 3.10 Cumulative delta (CVD) and delta divergence
- **Classification:** E (definition) / D → C (divergence as a reversal signal); weak to none.
- **Definition:** CVD_t = Σ_{u=a}^{t} δ_u from an anchor a (session start). Divergence: price makes a new high (low) while CVD does not.
- **Market mechanism (claimed):** "Buyers are exhausted" when price rises without aggressive buying. The mechanism is plausible for true flow (passive selling absorbing aggression), but there is no published validation at bar scale, and the true-delta test contradicts the absorption reading (§3.11).
- **Mathematical implementation:** proxy CVD̂_t = Σ_{u=a}^{t} δ̂⁴_u, normalised by Σ V_u (∈ [−1, 1]); session anchor from the Session Engine; divergence = H_t > max(H over the previous k bars since a) and CVD̂_t < CVD̂ at that earlier high, confirmed at t. Proxy CVD is close to "cumulative candle direction weighted by volume", so it largely restates price.
- **Required data:** as §3.8.
- **Pine v6 availability:** feasible on top of §3.8.
- **Proxy limitations:** the proxy CVD never converges to the true path. [R10 corrected: the draft said its correlation with the true path "decays with the number of bars". With independent per-bar errors the correlation of cumulative sums equals the per-bar correlation, while the absolute tracking error Σ(δ̂ − δ) grows like √n, or like n under any bias.] Measured on BTC 1h with true taker delta (Binance, 2024-01 → 2025-11, bar-sign proxy, UTC-day anchor; `out_r10_checks.txt` G): per-bar correlation 0.40; correlation of the cumulative paths 0.58 after 4 hours and 0.44 after 24 hours; the cumulative paths agree in sign 66% after 1 hour and 60-61% after 12-24 hours. A proxy-CVD divergence can therefore appear purely from classification error.
- **Useful when:** display for traders who ask for it, clearly labelled.
- **Fails when:** treated as evidence of institutional absorption (∞ L5).
- **Validation experiment:** VX-02-5 (§8) on true taker data (BTC, ETH): divergence at new 20-bar extremes vs a race against geometry.
- **Existing evidence:** none supporting; [study: orderflow_micro L21, B3] contradicting at bar level.
- **APEX recommendation:** Proxy CVD line: **INCLUDE-OPTIONAL** as part of the §3.8 block (same toggle, same label). Divergence signal: **EXCLUDE** from scoring; **RESEARCH-ONLY** ledger cell. Redundancy: same information as §3.8 and as momentum/price persistence.
- **Sources:** [study: orderflow_micro §1.10, L21].

### 3.11 Absorption and exhaustion (footprint vocabulary)
- **Classification:** D → C; contradicted at bar level.
- **Definition:** Absorption: heavy aggressive volume into a level without price progress, then a close back inside. Exhaustion: a delta spike followed by drying volume.
- **Market mechanism (claimed):** a large passive participant absorbs aggression, so price should reverse.
- **Mathematical implementation (as tested, not adopted):** at a REJECT sweep bar of a buy-side pool (high > P, close < P), "absorbed" = true δ into the pool > 0.1·V.
- **Required data:** true δ for testing; proxy δ̂ in Pine.
- **Pine v6 availability:** proxy feasible; true δ infeasible.
- **Proxy limitations:** on top of §3.8's error, the label is not rare: it is what a rejection bar normally looks like.
- **Useful when:** never as a reversal signal.
- **Fails when:** read as the practitioner rule. On BTC 1h with true taker delta, **68.6%** of rejected sweeps carry delta into the pool (68.4% at 4h); the clearly absorbed subset (n 305) leans **continuation**: wick re-taken +4.7 ± 2.2 pp at 30 bars, throwback +0.0 [study: orderflow_micro B3]. "Effort vs result" splits by volume at swept pools are null on daily and EURUSD 1h (n 1,823) and at 5m [study: wyckoff_sd §2.6, §2.7c].
- **Validation experiment:** VX-02-5 extends B3 to other venues and ETH.
- **Existing evidence:** [study: orderflow_micro B3; wyckoff_sd 2.6, 2.7c].
- **APEX recommendation:** **EXCLUDE** as a signal or score input. If the §3.8 block is on, the sweep tooltip may show the neutral fact "Est. Δ into pool 34% of volume (proxy) · base rate on this chart: x%" (orderflow_micro OF-7), graded by a ledger cell (**RESEARCH-ONLY**). Redundancy: overlaps the REJECT class itself (most REJECT bars qualify).
- **Sources:** [study: orderflow_micro §1.10, OF-7; wyckoff_sd §1.9, §2.6-2.7].

### 3.12 Adverse selection
- **Classification:** A; strong (theory and measurement in quote data).
- **Definition:** The loss a liquidity provider suffers because it trades more often with better-informed counterparties: passive orders fill exactly when price is about to move through them.
- **Market mechanism:** For a passive buyer, the fill probability is highest when price is likely to keep falling [paper-index: Lehalle & Mounjid, arXiv 1610.00261, using labelled trade data]; strategic liquidity providers weigh adverse selection against waiting costs [paper-index: Bonart & Gould, arXiv 1511.04116]. Implication for APEX: a limit entry resting at a swept level has a worse *conditional* outcome than the unconditional touch statistic suggests, because the fills that happen are biased toward the trades that continue through.
- **Mathematical implementation:** no estimator. The backtest convention (M22, §3.4) requires a trade-through of ≥ 1 tick for limit fills and reports touch-fill and trade-through-fill results side by side in E12.
- **Required data:** order-level data (not available) for measurement; OHLC for the convention.
- **Pine v6 availability:** convention feasible.
- **Proxy limitations:** a trade-through rule is conservative but still ignores queue position.
- **Useful when:** realistic expectations for "buy the sweep at the level" setups.
- **Fails when:** backtests count every touch as a fill.
- **Validation experiment:** inside E12: expectancy of limit entries at swept levels with touch-fill vs trade-through-fill conventions; pre-registered expectation: trade-through fills show lower expectancy.
- **Existing evidence:** [paper-index] Lehalle & Mounjid; Bonart & Gould; Glosten & Milgrom (1985) [unverified].
- **APEX recommendation:** **RESEARCH-ONLY** as a concept; its consequence (fill convention) is **INCLUDE-CORE** in M22.
- **Sources:** Lehalle & Mounjid arXiv 1610.00261; Bonart & Gould arXiv 1511.04116 [paper-index]; Glosten & Milgrom (1985) JFE 14(1) [unverified].

### 3.13 TradingView volume footprint (`request.footprint`), stacked imbalance
- **Classification:** E (product documentation); the underlying split is itself a classification proxy.
- **Definition:** For each bar, rows of `ticks_per_row` ticks with buy volume, sell volume, delta, POC/VAH/VAL rows and imbalance flags (a row has a buy imbalance when its buy volume exceeds the sell volume of the row below by `imbalance_percent`, default 300%) [docs: reference/request.md 150-170; reference/footprint.md; reference/volume_row.md]. Stacked imbalance (practitioner): ≥ 3 consecutive rows with same-side imbalance. **[R10, added for ∞ §3.4 "bid volume / ask volume / delta imbalance"]** On platforms with a trade feed, footprint columns are called "bid volume" (sells hitting the bid) and "ask volume" (buys lifting the ask), and the diagonal comparison above is the "delta imbalance". TradingView's columns are "buy"/"sell" from a price-action classification (below), so they must not be labelled bid or ask volume (§5.1).
- **Market mechanism:** as §3.8-3.11.
- **Mathematical implementation:** `footprint fp = request.footprint(ticksPerRow, 70, 300)`; `fp.delta()`, `fp.poc()`, `row.has_buy_imbalance()`.
- **Required data:** TradingView's intrabar data.
- **Pine v6 availability:** **partial and restrictive.** The function was added in January 2026 [docs: release_notes.md 311-371]. "Only accounts with Premium or Ultimate plans can use scripts that call this function"; "a single script cannot include more than one `request.footprint()` call" [docs: reference/request.md 168-170; writing_scripts/limitations.md 219]. The concept page adds that a script with several calls "raises a *runtime error*" and that accounts below Premium "**cannot** use scripts that request volume footprint data" [docs: concepts/other_timeframes_and_data.md 2621, 2638]. The docs do not say which intrabar resolution the footprint classifies (ticks, seconds or minutes). They link to a Help Center article that could not be opened [unverified]. The concept page says a footprint "categorizes volume values from lower timeframes as 'buy' (upward) or 'sell' (downward) based on intrabar price action" [docs: concepts/other_timeframes_and_data.md 2619]. So TradingView's footprint delta is **also an estimate** from intrabar price changes, not exchange aggressor flags. It can be requested for other timeframes through `request.security(..., request.footprint(n)[1], lookahead = barmerge.lookahead_on)` [docs: same page 2778-2790].
- **Proxy limitations:** same class of estimate as §3.8; the "imbalance" rows inherit it.
- **Useful when:** a separate, Premium-only companion script for traders who want footprints.
- **Fails when:** placed in the main APEX script: the presence of the call locks out every user below Premium (reading of the docs; to be confirmed by a compile test on a lower-tier account) [unverified].
- **Validation experiment:** VX-02-7 (§8): agreement of `footprint.delta()` with the §3.8 intrabar tick-rule estimate and, on BTC, with true taker delta (requires a Premium account; DN-5).
- **Existing evidence:** none for stacked imbalance; [study: orderflow_micro "Considered and not proposed"; amt_profile §1.3].
- **APEX recommendation:** **EXCLUDE** from `APEX_ULTIMATE.pine`. A companion script is **RESEARCH-ONLY**. Stacked imbalance: **EXCLUDE** (no evidence, Premium-only data).
- **Sources:** [docs as cited].

### 3.14 Hidden liquidity, icebergs, spoofing
- **Classification:** E; moderate.
- **Definition:** Iceberg orders display part of their size and refill; hidden orders display none; spoofing places displayed orders intended to be cancelled.
- **Market mechanism:** On ES (one week of June 2019), native icebergs are 0.06% of orders by number but about 4% of traded volume; most tranches refill in under one second; more than half of synthetic icebergs are cancelled (Zotikov & Antonov 2019) [study-verified]. Detected icebergs attract matching market orders (Frey & Sandås 2017) [study: A].
- **Mathematical implementation:** none; detection needs market-by-order data and sub-second timing.
- **Required data:** Level 3 feed.
- **Pine v6 availability:** infeasible.
- **Proxy limitations:** a bar with high volume and small range is not an iceberg; it is a high-volume, small-range bar.
- **Useful when:** never in APEX.
- **Fails when:** labelled from candles.
- **Validation experiment:** none possible.
- **Existing evidence:** [study: orderflow_micro §1.11, L14, L26].
- **APEX recommendation:** **EXCLUDE.** Red-team test: no "iceberg", "absorption detected" or "spoof" text in any label.
- **Sources:** Zotikov & Antonov (2019) arXiv 1909.09495 [study-verified]; Frey & Sandås (2017) QJF [study: A].

### 3.15 Stop cascades and the post-sweep volatility burst (microstructure timing)
- **Classification:** A; strong (FX order-book literature) / moderate-strong at bar level intraday.
- **Definition:** When price trades through a cluster of stop orders, the stops become same-direction market orders and accelerate price; at bar level this appears as larger two-sided excursions for a few bars after any pool trade-through.
- **Market mechanism:** Extra move after crossing a round number vs an arbitrary level in FX, in 1/100 %: DEM 1.12 / 0.89 / 0.57 / 0.85 at 15 min / 30 min / 1 h / 2 h; negative at 1-2 days (Osler 2005, A-read) [study: orderflow_micro L2]. Crypto liquidation cascades: 88% of forced selling within 30 minutes [study-verified: Garcia Seuma 2026].
- **Mathematical implementation (owned jointly with `03`; summarised so it is not double-counted):**
  - Burst ratio (measured): future two-sided range/ATR on the 3 bars after a sweep ÷ the same on all bars, within ATR5/ATR50 deciles: **1.15-1.23** on six intraday series (EURUSD 1h ×2, NQ 1h, GC 1h, BTC 1h, BTC 15m), 1.08-1.15 at 10 bars, 1.04-1.10 at 30 bars; daily equities 0.96-0.99 (no burst) [study: orderflow_micro B10].
  - APEX factor (orderflow_micro OF-6): learned per chart, f3 = clamp(vb3/vbAll, 0.8, 1.6), f10 = clamp(vb10/vbAll, 0.8, 1.4), where vbAll, vb3, vb10 are EMAs of (H − L)/A_{t−1} over all bars, bars 1-3 after the last sweep, bars 4-10 after it (sweep bar excluded). Effective σ over a horizon h: σ_eff(h) = σ·√( (1/h)·Σ_{k=1}^{h} f(age_k)² ). Known at t (uses only past bars).
  - Applied to **both** the model and the baseline probability surfaces (otherwise the ledger EDGE is biased: random levels 1-3 ATR away are reached +2.1 to +3.4 pp more often from a sweep bar on BTC [study: orderflow_micro B11]).
- **Required data:** OHLC; sweep events from M06.
- **Pine v6 availability:** feasible; ≤ 30-iteration loop per bar; no request.
- **Proxy limitations:** the burst says *when* both barriers become reachable, not *which side*.
- **Useful when:** short-horizon reach/ETA readouts and forecast uncertainty right after sweeps; ledger fairness.
- **Fails when:** applied on daily equities (absent) or read as direction.
- **Validation experiment:** VX-02-4 (§8): calibration of the forecast-band coverage and of pBase for trials opened ≤ 3 bars after a sweep, with and without the factor.
- **Existing evidence:** [study: orderflow_micro §1.9, B2, B10, B11; academic_sr S6, S31].
- **APEX recommendation:** **INCLUDE-CORE** (M09 Volatility Engine supplies σ_eff to M17/M20/M21). Must multiply, not add to, any other volatility clock (session clock, regime state). Redundancy: partly overlaps a fast ATR ratio; the B10 test shows it survives that control intraday.
- **Sources:** [study: orderflow_micro]; Osler (2005) JIMF [study-verified].

### 3.16 Delayed data feeds
- **Classification:** E; strong.
- **Definition:** A feed that delivers bars minutes late. TradingView states that all of CME Group's data is available free in 10-minute-delay mode [study-verified: x1_internals INT-6, tradingview.com/cme]. In the internals study, ES/NQ/YM prices were 585 s and VIX 930 s late relative to the internals feed [study: x1_internals §0.2].
- **Market mechanism:** none; it is a data artefact. On a delayed chart every realtime alert is late and any cross-symbol request can be out of sync, which can manufacture fake edges: before alignment, ΔADD "predicted" the next 5-minute ES return with t = +14.3; after alignment t = −0.4 [study: x1_internals].
- **Mathematical implementation:**
  - Base test (x1_internals INT-6): `feedDelayed = barstate.isrealtime and timenow > time_close + 90000` (ms), latched as `everDelayed := everDelayed or feedDelayed`. On a live feed the developing bar's `time_close` is in the future, so the test is false [docs: reference/time.md 127-131 `timenow`].
  - **Why the margin must be a fixed 90 s and the latch is required (corrected in the resumed pass).** With a delay d, at real time τ the chart shows the bar that contains τ − d. Its close time lies in (τ − d, τ − d + tf]. The test fires only while that close is more than 90 s in the past, which is a fraction ≈ (d − 90 s)/tf of each bar when tf > d.
    - With d = 10 min, the test is true on every realtime tick on a 1m or 5m chart. On a 1H chart it is true only from about 1.5 to 10 minutes after each hourly boundary (real time). During that window the delayed chart still shows the previous hour's bar, whose close is already past. The latch turns this into a permanent flag within one bar.
    - The first-pass draft used a margin of `max(90000, tfMs)`. That margin can never fire when tf ≥ d (15m, 1H, 4H charts on a 10-minute delay), so it was wrong and has been removed.
    - [R10 check, `out_r10_checks.txt` D: simulated real time, d = 600 s] Share of real time the fixed-margin test is true: 1m and 5m 100%; 15m 56.7%; 1H 14.2%; 4H 3.5%; D 0.6%, each equal to (d − 90 s)/tf. The first-pass margin: 0% from 15m up. A live feed (d = 0): 0% on every TF. The derivation above is correct.
  - **[R10] Persistence before latching.** Because the latch makes any single false positive permanent, latch only after the base test holds on ≥ 3 realtime updates within one bar. On a delayed liquid feed the 8.5-minute post-boundary window has many updates; a single late update (a post-close settlement or corrected print on a daily or weekly chart, or a lone tick after a halt) then cannot set the flag. Whether such late updates arrive more than 90 s after `time_close` on TradingView was not verified; VX-02-3 tests D and W charts and the post-close window.
  - Faster, TF-independent variant when the script already has a 1-minute request (for example the §3.8 block or the `08` profile): `t1 = request.security(syminfo.tickerid, "1", time_close)`. Flag the feed as delayed when `barstate.isrealtime and timenow − t1 > 120000` on 3 consecutive realtime updates. The 3-update persistence guards illiquid symbols, where a minute can pass with no trade.
  - Known at: the first realtime update that satisfies the test; historical bars cannot be classified.
- **Required data:** `timenow`, `time_close`.
- **Pine v6 availability:** feasible, trivial.
- **Proxy limitations:**
  - Historical bars cannot be checked.
  - Detection on charts above the delay is intermittent (hence the latch).
  - In Bar Replay `timenow` is probably wall-clock time while bars are replayed, so the flag would say the data is not live, and the label there should read "replay / not live" rather than "delayed". [R10: unverified; the docs mirror says nothing about `timenow` or `barstate.isrealtime` in Bar Replay. To be confirmed in VX-02-3.]
- **Useful when:** always: header warning, alert suffix "(delayed feed)", and disabling cross-symbol realtime logic.
- **Fails when:** the chart is in Bar Replay (realtime semantics differ; must be tested).
- **Validation experiment:** VX-02-3 (§8).
- **Existing evidence:** [study: x1_internals §0.2, INT-6].
- **APEX recommendation:** **INCLUDE-CORE** (M01 Data Integrity; M24 Alert Engine suffix). No redundancy.
- **Sources:** [study: x1_internals]; [docs: reference/time.md 127-131].

### 3.17 Trade intensity and order-flow toxicity (VPIN)
- **Classification:** A → C (VPIN contested); trade intensity A, moderate.
- **Definition:** Trade intensity = trades per unit time. VPIN: split time into equal-volume buckets of size V_B; classify each bucket's volume with BVC; VPIN = Σ_{τ=1}^{n} |V^S_τ − V^B_τ| / (n·V_B) over the last n buckets (Easley, López de Prado & O'Hara 2012) [unverified for the 2012 RFS paper; BVC 2016 study-verified].
- **Market mechanism (claimed):** persistent one-sided flow signals informed trading that will widen spreads and raise volatility.
- **Mathematical implementation:** feasible as arithmetic on intrabar volume and the §3.8 BVC estimate (volume buckets assembled from 1-minute intrabars).
- **Required data:** trade counts (not in Pine except as FX tick volume or venue-specific fields not exposed); true aggressor flags for meaningful VPIN.
- **Pine v6 availability:** proxy feasible; true inputs infeasible.
- **Proxy limitations:** VPIN on BVC is a proxy of a proxy. On a ground-truth tape, inferred VPIN "diverges substantially from ground-truth VPIN" and OFI estimates are directionally biased [paper-index: Qin & Yang 2026]. Andersen & Bondarenko's critique that VPIN's volatility "prediction" is mechanical is widely cited [unverified].
- **Useful when:** not in APEX.
- **Fails when:** presented as toxicity.
- **Validation experiment:** none planned (data need DN-1 would allow one).
- **Existing evidence:** [paper-index] Qin & Yang 2026; [study: orderflow_micro L27].
- **APEX recommendation:** **EXCLUDE** VPIN. Trade intensity: no true series; FX tick volume is handled as volume-quality context in `08` §3.17.
- **Sources:** Qin & Yang (2026) arXiv 2606.04217 [paper-index]; Easley, López de Prado & O'Hara (2012) RFS 25(5) [unverified].

### 3.18 Market internals (TICK, ADD, VOLD, TRIN) as aggregate flow proxies
- **Classification:** A/D; none for the engine's problem (tested).
- **Definition:** NYSE/Nasdaq upticks minus downticks (TICK), advancers minus decliners (ADD), up-volume minus down-volume (VOLD), the Arms index (TRIN).
- **Market mechanism:** aggregate stock-level flow; index futures lead the cash market (seconds today), so stock internals mostly lag ES [study: x1_internals L-series].
- **Mathematical implementation:** see `15_intermarket.md` and x1_internals INT-1 (freshness guard: internals bar time within 2 chart bars and strictly before the chart bar).
- **Required data:** `USI:` symbols, US RTH only.
- **Pine v6 availability:** feasible (+3 requests), US index futures only, 09:30-16:00 ET.
- **Proxy limitations:** vendor-specific scales; 30-second snapshots under-sample extremes; delayed feeds.
- **Useful when:** ledger cells only.
- **Fails when:** fed into scoring: on 35-37 sessions with correct alignment none of TICK, ADD, VOLD, TRIN, breadth or ΔVIX predicts which nearest pool is taken first beyond geometry and momentum; TICK extremes at levels: −3.2 pp [−13.7, +7.8] (n 103 vs 408); one weak effect (balanced TICK tape → both pools raided +6.2 pp [+1.1, +12.5]) [study: x1_internals §0].
- **Validation experiment:** owned by x1_internals INT-2 ledger cells.
- **Existing evidence:** [study: x1_internals].
- **APEX recommendation:** **RESEARCH-ONLY** (M14 Intermarket, ledger cells; off by default). Not counted as order flow. Redundancy: overlaps price momentum of the index itself.
- **Sources:** [study: x1_internals].

### 3.19 Crypto liquidation levels and open-interest heatmaps
- **Classification:** E (liquidation mechanics) / C (magnet claim); none for forecasting.
- **Definition:** Long liquidation ≈ entry·(1 − 1/L + mmr); vendor heatmaps project estimated new positions onto leverage tiers.
- **Market mechanism:** forced orders are real (BitMEX: liquidated traders averaged 60× leverage; Oct 10, 2025: about $19 bn liquidated, $2.1 bn auto-deleveraged in 12 minutes on one venue) [study-verified: orderflow_micro L16, L17].
- **Mathematical implementation (as tested):** taker-flow proxy for ΔOI, tiers 25/50/100× weighted .40/.35/.25, mmr 0.005, $100 bins, 72-bar half-life, deleted on cross.
- **Required data:** open interest by venue (TradingView OI symbols exist for some venues; coverage unverified), entry estimates.
- **Pine v6 availability:** partial; the map is modelled, not observed.
- **Proxy limitations:** OI is misquoted by some large exchanges [study-verified: Giagkiozis & Said 2023]; leverage tiers are assumptions.
- **Useful when:** not in APEX.
- **Fails when:** treated as resting orders: heaviest bin reached +0.7 ± 0.8 pp vs a distance-matched level (n 10,792, BTC 1h 2024-25) [study: orderflow_micro B9].
- **Validation experiment:** none planned.
- **Existing evidence:** [study: orderflow_micro §1.13, B9].
- **APEX recommendation:** **EXCLUDE.**
- **Sources:** [study: orderflow_micro].

---

## 4. Interactions and redundancy

1. **One estimated-flow family.** Bar-sign delta, close-location delta, BVC delta, intrabar tick-rule delta, proxy CVD, proxy imbalance, footprint delta and VPIN all derive from intrabar price changes and volume. They are one feature family with one toggle and one displayed estimator (the intrabar tick rule, §3.8). They are never summed or used as confirmations of each other.
2. **Estimated flow vs price momentum.** Candle-based delta proxies (bar sign, close location) have partial correlation −0.07 to 0.22 with the reference once the bar's own return is controlled, and add ΔR² −0.020 to +0.018 over any function of the return [E10-Q4, E10-F2; R10 corrected from 0.06-0.26]: they are mostly the return. Against true BTC flow, even 1-minute-intrabar proxies add ΔR² ≤ 0.009 [E10-F2]. If ever admitted to a score, they would double-count the Trend Engine's momentum and the close-location features. Default: zero weight.
3. **Absorption vs the REJECT class.** 68.6% of rejected sweeps already carry "delta into the pool" [study: orderflow_micro B3]. An absorption label adds almost nothing beyond the sweep class in M06.
4. **Post-sweep burst vs volatility state.** The burst factor (§3.15) multiplies σ on top of the regime and session volatility clocks; it must not be added as a separate "volatility expansion" vote in M16.
5. **Spread estimators vs ATR.** OHLC spread estimators track volatility; adopting them would count ATR twice. Spread is a user input.
6. **Internals vs index momentum.** Breadth largely lags index futures; treat as context of the same move.
7. **Depth language.** Volume profile nodes, equal highs and round numbers are where liquidity is *likely* (L4); none is observed depth. The DOL Ranking Engine counts each pool once, by its source tier [study: orderflow_micro §1.6].

---

## 5. Data requirements and assumptions

| Item | Source | Assumption / handling |
|---|---|---|
| OHLCV, time | chart | L1; volume quality checked in `08` §3.1 |
| Intrabars | `request.security_lower_tf` | 100K intrabars on non-professional plans (≈ 69 days of 1-minute 24h data) when `calc_bars_count` is set; the documented default is the chart-bar count (5K-40K) [R10]; older chart bars get `na` for intrabar features and must say so |
| Tick size, point value | `syminfo.mintick`, `syminfo.pointvalue` | continuous back-adjusted futures may sit off-grid |
| Spread, slippage, fees | user inputs | unknown → "incomplete" labels |
| Session clock | Session Engine (exchange time zone, DST-aware) | roll windows configurable |
| Feed delay | `timenow`, `time_close` | realtime only |
| True aggressor flow, quotes, depth | not available | validation only (DN-1, DN-2) |
| Footprint | Premium/Ultimate only | not in the main script |

Assumptions stated once: bars are trade-price bars (FX often bid-based); intrabar order within a bar is unknown below the intrabar resolution; every estimate is labelled with its method; nothing is inferred about participants' identity or intent (∞ L5).

### 5.1 Proxy labelling standard (binding for M10, M25, M26, alerts and the data window)

Every microstructure or volume number APEX displays carries five parts:
1. a plain name;
2. a qualifier, "(est.)" or "(proxy)", whenever the value is not directly observed;
3. its method;
4. its data source, including the venue for crypto and the volume type;
5. its evidence level from ∞ §1.3.

Missing inputs show `n/a` with a reason, never zero.

| Quantity | Allowed label (example) | Forbidden wording | Evidence level | Missing-data state |
|---|---|---|---|---|
| Intrabar delta estimate | "Est. buy-sell pressure +34% (tick-rule proxy, 1m bars; not exchange aggressor data)" | "delta", "buyers in control", "aggressive buying", "absorption" | L2 (proxy) | `n/a · no intrabars` beyond the intrabar budget; `n/a · tick volume` when the volume is a tick count |
| Proxy CVD | "Est. cumulative pressure (proxy) since 18:00 ET" | "CVD", "order flow", "institutional flow" | L2 (proxy) | resets to `n/a` when any bar in the session lacks intrabars |
| Footprint values (companion script only) | "Footprint buy/sell (TradingView classification from intrabar price action)" | "bid/ask volume" | L2 (proxy) | `n/a · plan` when the plan does not allow footprints |
| Spread | "Spread 1 tick (user input)" | an inferred spread shown as fact | L1 if real; user input otherwise | "Costs: incomplete" when not entered |
| Impact | "Impact ≈ 0.3 ticks (√-law, order of magnitude)" | "expected slippage" | L4 | hidden unless a size is entered |
| Liquidity location | "Likely stop cluster (above equal highs)" | "resting orders", "liquidity wall", "iceberg", "spoofing", "smart money" | L4/L5 | n/a |
| Volume profile | "Volume profile (est. from 1m bars, uniform allocation)" | "order book", "depth" | L2 (est.) | `n/a · no volume` / `coverage 63%` |
| Volume itself | "Volume (CME, contracts)", "Volume (tick count, broker feed)", "Volume (Binance only, base units)" | unqualified "volume" on tick or single-venue feeds | L1 | `VOL n/a` |
| Feed delay | "⚠ Delayed feed (≈10 min)" | — | L1 | — |

Red-team rule: a grep of the source for the forbidden wording must return only comments, never `label`, `table`, `alert` or tooltip strings.

---

## 6. Limitations and failure modes

- **Futures (CME):** free data is 10 minutes delayed (§3.16); continuous contracts roll on volume at a session boundary [study: asset_specific]; back-adjusted prices can be off the tick grid; the 1-second validation data covers only six FX and crypto micro contracts over five weeks (no ES/NQ tick truth). Daily halt 17:00-18:00 ET.
- **FX spot:** decentralised; each broker's "volume" is its own tick count (`08` §3.17); charts are usually bid-plotted, so spread and ask are invisible; spreads spike at the 17:00 New York rollover.
- **Equities and ETFs:** fragmented venues and off-exchange trading; what TradingView reports as volume for a US stock (consolidated or not, extended hours or not) was not verified in this session [unverified]. Opening and closing auctions concentrate volume in single prints.
- **Crypto spot and perpetuals:** volume and taker flow are venue-specific (`08` §3.18); perpetual funding and liquidations create forced flow; OI misquotation [study-verified]; 24/7 sessions, so "session" anchors are conventions (UTC day).
- **Session and DST:** the burst factor and any session-anchored CVD must use exchange-time sessions; DST shifts move UTC-clocked features by an hour twice a year (US and UK switch on different dates, e.g. 2026-03-08 vs 2026-03-29).
- **Pine-specific:** intrabar features are provisional on realtime bars; they must not feed confirmed alerts until `barstate.isconfirmed`; `request.security_lower_tf` returns empty arrays on bars without data; a user function with `var` inside a lower-TF request needs a compile and parity check; without an explicit `calc_bars_count` the intrabar history may be only the chart-bar count [R10; docs mirrors disagree on the default].
- **Failure modes to red-team:** proxy delta on FX tick volume; proxy delta on bars older than the intrabar budget; delayed feed with cross-symbol requests; a label that implies order-book knowledge; the footprint call locking out lower plans.

---

## 7. Recommendations for APEX (ranked)

| Rank | Recommendation | Decision | Module |
|---|---|---|---|
| 1 | Never compute, draw or label order-book depth, queues, icebergs, absorption or "institutional" flow; adopt the proxy labelling standard (§5.1); red-team grep for forbidden wording | EXCLUDE (rule) + INCLUDE-CORE (labelling standard) | M01, M25, M26, red team |
| 2 | Tick grid, ticks-per-ATR and large-tick flag; all distances in ticks and ATR | INCLUDE-CORE | M02 |
| 3 | Delayed-feed detector with header warning and alert suffix | INCLUDE-CORE | M01, M24 |
| 4 | Spread, slippage and fee as user inputs; "incomplete" when unknown; roll-window spread-risk flag | INCLUDE-CORE | M22 |
| 5 | Execution convention: market entry at next open + costs; stop exits with gap-through; limit fills only on trade-through; implementation-shortfall accounting from the signal close | INCLUDE-CORE | M22 (and E12) |
| 6 | Post-sweep volatility factor applied to model and baseline alike | INCLUDE-CORE | M09 → M17, M20, M21 |
| 7 | Estimated buy-sell pressure (intrabar tick rule on 1-minute bars) with proxy CVD, opt-in, display and ledger only; labelled a re-expression of the price path (no better than the candle against true flow, E10-F2) [R10] | INCLUDE-OPTIONAL | M10, M21, M25 |
| 8 | Size-aware square-root impact note when the user enters a size | INCLUDE-OPTIONAL | M22 |
| 9 | Delta context at sweeps as a neutral tooltip with this chart's base rate; ledger cell | RESEARCH-ONLY | M06, M21 |
| 10 | Market internals as ledger cells (US index futures only) | RESEARCH-ONLY | M14, M21 |
| 11 | Kyle's λ, Amihud ILLIQ, Almgren-Chriss, OHLC spread estimators | RESEARCH-ONLY / EXCLUDE | documentation |
| 12 | `request.footprint`, stacked imbalance, VPIN, liquidation heatmaps, iceberg detection | EXCLUDE | — |

---

## 8. Open questions and Phase 6 experiments

Pre-registration rules for every experiment: hypotheses and pass criteria frozen before outcomes; out-of-sample decision block; block bootstrap by session (intraday) or ISO week (hourly); Holm within the primary family.

- **VX-02-1 Proxy delta vs true aggressor flow with 1-minute intrabars.** Data: Binance public 1-minute klines (they carry taker-buy volume) for BTCUSDT and ETHUSDT, 2023-2025. Hypothesis: the intrabar tick rule on 1-minute bars agrees with the true 1h delta sign ≥ 75% (vs 66% for the 1h bar sign). Metric: sign agreement, Pearson r, partial r given return. Baseline: 1h bar sign. Pass: agreement ≥ 75% and partial r ≥ 0.3 on the second half. If it fails, the optional block is relabelled "candle-direction volume" and kept off by default. **[R10] Status:** the cross-venue version (Bitstamp 1-minute path, Binance truth, E10-F2) gave 61.9% at 1h, below the 66.0% hourly-candle baseline; it fails this rule. The same-venue run is blocked (data.binance.vision and api.binance.com return 403 through the proxy) and stays open.
- **VX-02-2 OHLC spread estimators vs true spread.** Data: crypto best bid/ask snapshots (bookTicker) or a TradingView 1T logger (DN-2). Hypothesis: Spearman ρ(Ŝ, true spread) ≥ 0.5 after partialling out |return| and range. Pass otherwise EXCLUDE stands.
- **VX-02-3 Delayed-feed detector.**
  - Synthetic: replay a realtime feed shifted by 0, 1, 10 and 15 minutes.
  - Live: a CME symbol without a subscription vs with one, on 1m, 5m, 15m, 1H and 4H charts, and [R10] on D and W charts across the post-close window (settlement or corrected prints after `time_close`) and the first ticks after the daily halt.
  - Pass:
    - zero false positives on live feeds over 5 sessions, including an illiquid symbol and the D/W post-close window [R10];
    - with the latched base test, detection within one chart bar on every TF (on TF > delay, at the first post-boundary window);
    - with the 1-minute variant, detection within 3 realtime updates;
    - documented behaviour in Bar Replay.
  - The first-pass margin `max(90 s, tf)` is included as a negative control: it must fail on 15m and above.
- **VX-02-4 Post-sweep σ factor calibration.** Outcome: coverage of the 80% forecast band and calibration (Brier, reliability slope) of pBase and pModel for trials opened ≤ 3 bars after a sweep vs others; horizon H = 5, 10, 30 bars; data NQ 5m (N1), CME 1h (C2), BTC 1h. Pass: after the factor, the post-sweep coverage error is within ±3 pp of nominal and post-sweep vs other EDGE difference is ≤ 1 pp.
- **VX-02-5 Delta at sweeps and proxy-CVD divergence on true data.** Data: Binance 1h/15m with taker volume, BTC and ETH, 2020-2025. Hypotheses: (a) "absorbed" REJECT sweeps (Δ into pool > 0.1·V) differ from other REJECT sweeps in continuation excess by ≥ 3 pp (two-sided); (b) CVD divergence at new 20-bar extremes leans reversal by ≥ 3 pp vs geometry. Baseline: driftless race geometry. Pass: CI excluding 0, same sign in both assets.
- **VX-02-6 Large-tick behaviour.** Do rejected-sweep depth quantiles (ATR units) differ by > 25% between LT = 1 and LT = 0 bars? Data: ES/NQ 1-minute (large-tick at 1m) vs 15m. Pass: a > 25% difference triggers tick-floored buffers in M02.
- **VX-02-7 `footprint.delta()` vs tick-rule proxy (needs a Premium account; DN-5).** Hypothesis: sign agreement ≥ 90% with the §3.8 estimate (if the footprint is the same class of estimate, it should agree closely). Descriptive.
- **Open questions:** Does TradingView's footprint use intrabar tick data or 1-second bars? Do any TradingView crypto feeds expose taker volume as a requestable series? What exactly is TradingView's US-equity volume (consolidated, extended hours)? None could be answered from the docs mirror.

---

## 9. Sources

**Opened in this session**
- Pine v6 docs mirror (`scratchpad/docsrc/jabez4jc_pinescriptv6/`): `reference/request.md` 150-170 (`request.footprint`); `reference/footprint.md`; `reference/volume_row.md`; `concepts/other_timeframes_and_data.md` 1024-1060 (`request.security_lower_tf`), 2617-2642 and 2778-2790 (footprint, "categorizes volume ... based on intrabar price action"); `writing_scripts/limitations.md` 209-221, 261-271 (request limits, intrabars); `reference/bar_variables.md` (`ask`, `bid`: "available only on the '1T' timeframe"); `release_notes.md` (February 2025 bid/ask; March 2023 seconds timeframes in `request.security_lower_tf`); `reference/syminfo.md` 837-847 (`volumetype`); `reference/time.md` (`timenow`).
- Paper index (abstracts; all re-opened in the resumed pass on 2026-11-29): Tóth et al. (2011) arXiv 1105.1694; Bouchaud, Farmer & Lillo (2008) arXiv 0809.0822; Sato & Kanazawa, arXiv 2411.13965; Maitrier, Loeper, Kanazawa & Bouchaud, arXiv 2502.16246; Maitrier & Bouchaud, arXiv 2506.07711; Muhle-Karbe, Ouazzani Chahdi, Rosenbaum & Szymanski, arXiv 2601.23172; Cont, Kukanov & Stoikov, arXiv 1011.6402; Takahashi (2025) arXiv 2508.06788; Qin & Yang (2026) arXiv 2606.04217; Dubach (2026) arXiv 2610.06412 and arXiv 2604.24366; Będowska-Sójka & Echaust (2020) Entropy 22(7):783, PMC7517344; Brouty, Garcin & Roccaro (2024) arXiv 2407.17401; Gould & Bonart (2015) arXiv 1512.03492; Lehalle & Mounjid (2016) arXiv 1610.00261; Bonart & Gould (2015) arXiv 1511.04116; Huang, Pulido, Rosenbaum, Saliba & Sfendourakis (2019) arXiv 1902.10743. (The first pass also listed Aldridge 2026, arXiv 2607.01377, as context. It is not used in the text and was not re-opened, so it has been removed.) [R10: Maitrier & Bouchaud, arXiv 2506.07711, is listed here but not cited in the text.]
- **Re-opened by R10 (2026-11-30, paper index):** Dubach arXiv 2604.24366 and 2610.06412; Qin & Yang 2606.04217; Sato & Kanazawa 2411.13965; Maitrier et al. 2502.16246; Muhle-Karbe et al. 2601.23172; Gould & Bonart 1512.03492; Takahashi 2508.06788; Lehalle & Mounjid 1610.00261; Będowska-Sójka & Echaust PMC7517344. Each abstract supports the claim made here, with the wording changes listed in the R10 section.
- **R10 docs checks:** `reference/request.md` 148-170, 289-312 (`calc_bars_count` default "the same as the number of chart bars available"); `writing_scripts/limitations.md` 261-271, 412-420 (chart-bar counts by plan); `reference/bar_variables.md` (`ask`/`bid`); `reference/time.md` 81-87, 127-137 (`time_close`, `timenow`); `concepts/other_timeframes_and_data.md` 2617-2645; the older mirror `mmmy_pine-script-doc-v6/pine-script-reference/Functions.md` 10018 (default 100,000).
- **E10 sections E-F (2026-11-30):** `out/e2_delta_truth.txt` (Q4b, Q4c), `out/e1_holm9.txt`.
- Docs added in the resumed pass: `release_notes.md` 311-371 (January 2026 footprint release) and 590-599 (February 2025 `bid`/`ask`); `concepts/other_timeframes_and_data.md` 2617-2645 (footprint plan restriction and runtime error); `reference/bar_variables.md` 7-16, 42-48 (`ask`/`bid` update "only on new ticks").
- E10 experiment (this session): `apex/research/experiments/E10_volume_vwap.md` sections B-D; `apex/validation/python/experiments/E10_volume_vwap/out/q4_delta_proxies.txt`, `q5_volume_quality.txt`, `q1_volume_events.txt`.

**Verified by a study report** (`brief/study/`): orderflow_micro.final.md (Osler 2003/2005/2000; Kavajecz & Odders-White 2004; Farmer et al. 2004; Chakrabarty, Pascual & Shkilko 2015; Easley, López de Prado & O'Hara 2016; Zotikov & Antonov 2019; Kitron & Wengrowicz 2026; Kim & Hansen 2026; Garcia Seuma 2026; Chitra 2025; Cheng et al. 2021; Giagkiozis & Said 2023; FCA FX final notices 2014-15); x1_internals.md (Chordia, Roll & Subrahmanyam 2002/2005; Patzelt & Bouchaud 2017; TradingView CME delay statement); academic_sr.final.md; amt_profile.final.md; wyckoff_sd.final.md; asset_specific.final.md; quant_regime.final.md (Kurth et al. 2026); pine_eng.final.md.

**Cited from the literature, not opened by anyone in the project [unverified]:** Kyle (1985) Econometrica 53(6) 1315-1335; Glosten & Milgrom (1985) JFE 14(1) 71-100; Lee & Ready (1991) J. Finance 46(2) 733-746; Roll (1984) J. Finance 39(4) 1127-1139; Corwin & Schultz (2012) J. Finance 67(2) 719-760; Abdi & Ranaldo (2017) RFS 30(12); Amihud (2002) J. Financial Markets 5(1) 31-56; Almgren & Chriss (2000) J. Risk 3(2); Easley, López de Prado & O'Hara (2012) RFS 25(5); Andersen & Bondarenko (2014) J. Financial Markets; CME Globex matching-algorithm documentation (host unreachable).

---

## Red-team review (R10)

Reviewer: R10, independent red team (did not write this document). Date: 2026-11-30. Scripts and outputs: `/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/r10_ms02_08_tools/` (`r10_checks.py` → `out_r10_checks.txt`, SHA-256 5caa7456…; `rerun_x2.py`, `rerun_e6.py`). All R10 numbers are descriptive and exploratory, not pre-registered.

**What was checked**
- **Format.** A script check confirms that all 19 features carry all 13 fields (the 10 spec Phase-3 fields plus classification, existing evidence and recommendation). Spec §7 and ∞ §3.1-3.4 items are all covered; two were thin and were added (temporary vs permanent impact and execution speed in §3.6; bid/ask volume and delta imbalance in §3.13).
- **Study numbers** re-read against the reports: orderflow_micro §1.4 (×2.2 vs ×20), L1-L3 (14.4% / 7.4% / 9.3%, 0.46 days), L16-L17, L26 (icebergs), B3 (68.6%, +4.7 ± 2.2, n 305), B9 (+0.7 ± 0.8, n 10,792), B10 (×1.15-1.23 / 1.08-1.15 / 1.04-1.10; daily 0.96-0.99), B11, D1, OF-6 formula; x1_internals (585 s / 930 s, t +14.3 → −0.4, −3.2 pp [−13.7, +7.8], +6.2 pp, CRS 30/10/5 min); asset_specific C4 and §1.1; academic_sr S4; wyckoff_sd §2.6; quant_regime (Kurth et al.). All match, except the two wording issues listed below.
- **E10 numbers** re-read against `out/q4_delta_proxies.txt` and `out/e2_delta_truth.txt`. Four ranges in §3.8 were wrong (below).
- **Paper-index sources:** ten abstracts re-opened (listed in §9). All support their claims; Gould & Bonart was overstated.
- **Docs:** `request.footprint` (plan limit, one call, runtime error, "based on intrabar price action"), `bid`/`ask` (1T only, updated on trades), `timenow`, `time_close`, `syminfo.current_contract` (`simple string`), and the intrabar limits all match the mirror. The `calc_bars_count` default was missing (below).
- **Maths, recomputed:**
  - Φ ≈ 1/(1 + e^(−1.702x)) has max abs error 0.0095 (at x = −0.57), so "≈ 0.01" is right.
  - Delayed-feed detector: simulated real time with d = 600 s reproduces (d − 90 s)/tf exactly (15m 56.7%, 1H 14.2%, 4H 3.5%, D 0.6%). The first-pass margin is 0% from 15m up, and a live feed gives 0% on every TF. The author's corrected derivation is right.
  - Square-root impact recomputed on local ES and NQ data (below).
  - IS, round-trip cost and the Corwin-Schultz, Abdi-Ranaldo and Roll formulas have consistent units and match their standard forms (the original papers stay unverified).

**Changes made (each marked [R10] in the text)**
1. **§3.8, §2, §3.9, §4, §7: candle-proxy ranges corrected.**
   - Chart-bar sign agreement: 58-74% → **52-74%** (thin M6B/MET included).
   - M6B 1-minute-intrabar agreement: "82-88%" → **79-88%** (1h BVC 78.6%).
   - Candle partial r: "0.06-0.26" → **−0.07 to 0.22** for bar sign and close location, and −0.02 to 0.57 for chart-bar BVC.
   - Pearson r 0.44-0.55 is 6E 5m only; across all six series it is 0.34-0.64.
   - E10 corrected its own B4 the same way on 2026-11-30.
2. **§3.8 absorbs E10-F2 (run after this document was written).** Against true BTC aggressor flow, 1-minute intrabar proxies do **not** beat the hourly candle. The recommended volume-weighted tick rule scores 61.9% vs 66.0% for the candle, and ΔR² over the bar's own return is ≤ 0.009. The draft said "untested" and described the tick rule as the best measured proxy.
   - The estimator stays INCLUDE-OPTIONAL as a labelled display, but its rationale is rewritten: tick rule vs BVC is a labelling choice, not an accuracy ranking.
   - VX-02-1 status updated: the cross-venue version fails, and the same-venue version is blocked.
3. **§3.6: square-root impact.**
   - Units fixed: I = Y·σ_D·P·√(Q/V̄_D) in price units.
   - Request fixed: the draft's `volume[1]` gave yesterday's volume, not a 20-session median.
   - The claim "for retail sizes in index futures the result is far below one tick and dominated by the half-spread" was **false for NQ**. With Y = 0.5 the formula gives 0.82 ticks at 1 lot and 2.6 ticks at 10 lots on NQ (2025-12 data), vs 0.12 / 0.37 ticks on ES (2026-04). The text now gives the numbers and requires a comparison with the user's spread instead of "negligible".
   - Extrapolation to Q/V ≈ 10⁻⁶ is marked unverified.
4. **§3.6:** temporary vs permanent impact and the speed-risk trade-off were added (∞ §3.3). Units and the zero-volume case were added to the Amihud formula.
5. **§3.10: wrong statistical claim fixed.** "Proxy-CVD correlation with the true path decays with the number of bars" does not hold. With independent errors the correlation of sums equals the per-bar correlation; what grows is the absolute tracking error.
   - Measured on BTC 1h with true delta: per-bar r 0.40; cumulative r 0.58 at 4 h and 0.44 at 24 h; cumulative sign agreement 66% → 60-61%.
6. **§1 ladder, §3.8, §5, §6: `calc_bars_count`.**
   - The newer docs mirror says a request's default history equals the chart-bar count (5K-40K by plan), not the 100K intrabar cap. The older mirror says 100,000.
   - The "≈ 69 days of 1-minute data" holds only if `calc_bars_count` is passed. The Pine sketch now passes it.
7. **§3.8 sketch:** zero-variance guard for BVC z, `na` when Σ V = 0, and the σ window wording ("including j").
8. **§3.16: delayed feed.**
   - Added persistence (≥ 3 realtime updates) before latching, because the latch makes any single false positive permanent (post-close settlement or late prints on D/W charts).
   - The Bar Replay behaviour is marked unverified.
   - VX-02-3 extended to D/W charts and the post-close window.
   - The simulation result was added.
9. **§3.1, wording and scope.**
   - Gould & Bonart: "much better" → "considerable vs moderate improvement" (their abstract).
   - Kurth et al. concerns daily 5-50-day trend signals, not "short-term" trading.
   - Cost formula: fee term added, consistent with §3.7.
   - `na` guards: ATR warm-up and a non-positive tick.
10. **§2:** the footprint row had a blank evidence grade; it is now filled.
11. **§9:** an unused source is flagged (Maitrier & Bouchaud 2506.07711), and the R10 re-opened sources, docs lines and E10 E-F outputs are listed.

**Classification check.** The E/A/D/C labels are appropriate. No "institutional", "smart money" or probability wording was found outside the forbidden-wording list and quotations. The only "probability" mentions are the defined ones (fill probability in Lehalle & Mounjid, pBase as a calibrated ledger quantity owned elsewhere).

**Residual concerns (not fixed here)**
- **`calc_bars_count` default:** the two docs mirrors disagree. Phase 5 must test which default the platform uses; until then, always pass it explicitly.
- **Delayed-feed detector:** whether TradingView delivers post-close updates more than 90 s after `time_close` on live D/W futures charts is unknown. The persistence rule is a design guard, not a validated fix. Bar Replay semantics are unverified.
- **Delta truth test:** the only test against true aggressor flow is cross-venue (Bitstamp path vs Binance truth). A same-venue test may still show a gain from 1-minute intrabars. Until it runs, the estimator must not be described as closer to order flow than a candle.
- **Impact note:** Y = 0.5 and the law's validity at one-lot sizes are unverified. The ES/NQ numbers depend on the σ and volume windows chosen (last 40-60 sessions).
- **Unverified:** Kyle, Glosten-Milgrom, Lee-Ready, Roll, Corwin-Schultz, Abdi-Ranaldo, Amihud, Almgren-Chriss and Easley et al. 2012 remain unopened. The formulas match the standard forms R10 knows, but no one in the project opened the originals.
- **E10 G1 sketch (outside this file):** it tests `syminfo.type == "cfd"`, but "cfd" is not a documented `syminfo.type` value [docs: reference/syminfo.md 831]. See `08` R10 review.

**Verdict:** pass with fixes. The document's central conclusions hold: no order-book data, labelled proxies only, zero weight, the post-sweep volatility factor, and the execution conventions. The factual errors were in ranges and in one impact claim, and the E10 extension had made two passages stale. All are corrected in place.

**Addendum: completion pass, 2026-12-03.** A second R10 session re-checked this document; the 2026-11-30 pass had left `08`'s review section unwritten, and that is now done there.

Scripts: `/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/r10c_ms02_08/`.

**Re-runs.** `r10_checks.py` and `x2_rvol_variants.py` reproduced their stored outputs byte for byte.

**Independent recomputations** (`out_r10c_worked_examples.txt`):
- **Square-root impact**, from the inputs in §3.6, with I = 0.5·σ_D·P·√(Q/V̄_D):
  - NQ: 0.206 / 0.651 / 2.060 points = 0.82 / 2.61 / 8.24 ticks for 1 / 10 / 100 lots;
  - ES: 0.029 / 0.092 / 0.290 points = 0.12 / 0.37 / 1.16 ticks.

  Units check: the dimensionless σ_D times price P gives price units, and Q/V̄_D is dimensionless.
- **Delayed-feed duty cycle**, simulated on a 1-second grid with d = 600 s. The fixed 90 s margin gives 100 / 100 / 56.6 / 14.1 / 3.5 / 0.6% on 1m / 5m / 15m / 1H / 4H / D. The closed form (d − 90)/tf agrees to grid resolution. The first-pass `max(90 s, tf)` margin is 0% from 15m up.

**Re-checked against the docs mirror:**
- `request.footprint` signature, defaults and imbalance rule (reference/request.md 150-170; reference/volume_row.md 49-61);
- the `calc_bars_count` text in both mirrors;
- the chart-bar minimums (writing_scripts/limitations.md 412-420);
- the requesting-footprints-on-other-datasets section (concepts 2778-2790).

**Re-checked against E10:** the §3.8 rows for 6E/6B in `out/e2_delta_truth.txt` match.

**Change:**
24. **§1 ladder:** the footprint row pointed to "§3.17" (VPIN). It now points to §3.13.

No other error was found. The verdict above stands: **pass with fixes.**

**Residual concern carried to `08` and E10.** E10's G1 deliverable says no historical switch marker exists, because `syminfo.current_contract` is a `simple string`. That overlooks `asset_specific` ASSET-4's back-adjusted-difference detector. `08` §3.20 now uses ASSET-4. E10 G1 is outside this review's files and should be updated by its owner.
