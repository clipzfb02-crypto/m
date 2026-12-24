# 03 · Market microstructure: the order book, order flow and price impact, and what a bar-based indicator can see

> **R-106 note (added 2026-12-17, Phase 3b completeness pass).** This document predates the user decision of
> 2026-12-16 recorded as ARCH §20.2 R-106: BUY/SELL is removed completely. M19 Setup Engine, M22 Risk Assessment
> and M23 Signal Engine are not built, BUILD_PLAN S13-S15 are removed, and the default chart shows the DOL target
> only. Wherever this text treats setups, signal markers, stops, costs or fills for trades, trade ledgers, risk
> panels or those three modules as engine design, read it as research and history; R-106 governs. Its measurements
> are unchanged.

APEX ∞ knowledge base, folder 03. Role: knowledge-base writer, market microstructure (order book, trade classification,
order flow, impact, adverse selection). Key: `KB03_microstructure`.

**Governing spec:** `dev-notes/brief/APEX_INFINITY_SPEC.md` Part III §3.1-§3.4 (order-book mechanics, order types, impact,
order flow). The control document `00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md` §2 maps spec 3.3/3.4 to this folder.
Part XXVII applies throughout: never fabricate order-book information. Spec §3.4 states the rule this document is built
around: *"OHLCV candles do not reveal the complete order book … A price wick does not prove absorption. A volume spike
does not prove institutional buying."*

**Governing engine documents** (they govern the engine where this document's reading differs; §13 lists every
difference): `apex/APEX_ARCHITECTURE.md` **[ARCH]**, `apex/APEX_MATHEMATICS.md` **[MATH]**,
`apex/APEX_FEATURE_REGISTRY.md` **[REG]**, `apex/APEX_DATA_LIMITATIONS.md` **[DL]**, and
`36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` **[LEDGER row n]** (ARCH §20 supersedes the ledger where they differ).

**Companion documents (cross-referenced, not repeated):**
- `02_EXCHANGE_MECHANICS/EXCHANGE_MECHANICS.md` **[KB02]**: CME's nine matching algorithms (FIX tag 1142), velocity
  logic, auctions, halts, and what a feed puts into a bar.
- `22_EXECUTION/EXECUTION.md` **[KB22]**: order types and their bar-level fill rules, the timing contract, costs, the
  tradeability gate, gaps and events.
- `11_VOLUME_ANALYSIS/VOLUME_ANALYSIS.md` **[KB11]**: volume types, trust, RVOL, VWAP, profiles, open interest.
- `21_RISK_MANAGEMENT/RISK_MATHEMATICS.md` **[KB21]**.

Written 2026-12-11. Spec coverage:

| Spec item | Where |
|---|---|
| §3.1 bid, ask, mid, spread, depth, L1/L2/L3, queue, price-time priority, hidden liquidity, icebergs, cancel/modify, partial fills, matching | §2, §3 (matching algorithms: KB02 §2) |
| §3.2 order types | pointer: KB22 §3 (the fill rules live there) |
| §3.3 Kyle λ, square-root law, temporary vs permanent impact, adverse selection | §5, §6 (Almgren-Chriss, implementation shortfall, arrival price: KB22 §11) |
| §3.4 CVD, aggressor, bid/ask volume, delta imbalance, footprint, absorption, exhaustion, stacked imbalance, iceberg detection, trade intensity, toxicity, VPIN | §7-§10, §3 (icebergs) |
| not in §3 but microstructure-owned: stop cascades and the post-sweep burst; feed delay and proxy labelling | §11, §12 |

**Tags**

| Tag | Meaning |
|---|---|
| **[atlas 02 §x]**, **[atlas 16 …]**, **[atlas 17 …]**, **[atlas 08 §x]** | `apex/MARKET_KNOWLEDGE_BASE/` documents. The atlas holds the feature-level detail; this document points to it. |
| **[E10-…]**, **[E12 …]** | Experiment reports in `apex/research/experiments/`, including their R10 red-team sections. |
| **[study: x Bn]** | `dev-notes/study/x.final.md`, test Bn (x1_internals has no final version: `dev-notes/study/x1_internals.md`). |
| **[KB02 …]**, **[KB21 …]**, **[KB23 K4-Tn]** | Other knowledge-base documents and their own tests. |
| **[X1]**, **[V1]** | Checks run for the companion documents 22 and 11 (code and output under their `checks/` folders). This document runs no new test. |
| **L1-L5** | Evidence level, spec §1.3: L1 observed, L2 derived measurement, L3 objective event, L4 model interpretation, L5 discretionary hypothesis (never stated as fact). |
| **[PR]**, **[DOC]**, **[EDU]**, **[PH]**, **[PRE]** | Source class: peer-reviewed; official documentation; educational; practitioner hypothesis; preprint (not peer-reviewed). |
| **[search-verified]** | Bibliographic details (authors, year, title, venue) confirmed by a web search on 2026-12-11 for this document. The paper's content was not re-read. |
| **[paper-index]**, **[study-verified]**, **[unverified]** | Verification status as recorded by the citing project document (atlas or study). Not re-opened here. |
| **[publisher-verified 2026-12-17]** | Added by the CR-6 citation pass: the publisher's own page for the item (article, chapter or DOI landing page) was opened and the venue, volume, issue and pages were read from it. Quoted wording, where the note says so, was read in the publisher's or the authors' full text. |

**What this document does not repeat.** Atlas 02 is the feature-level reference: for each microstructure concept it
gives the definition, the Pine v6 availability, the proxy limitations, a recommendation and a Phase 6 experiment
(VX-02-1…7). Its §5.1 proxy labelling standard (five parts per displayed number, a forbidden-wording list, a grep rule)
is binding and is cited, not copied. KB02 owns matching algorithms and feeds. This document adds: (i) one A-K treatment
per spec topic; (ii) what E10 (F2, Q4b/c, B4), E12 and the order-flow study established after or beside the atlas;
(iii) the engine decisions in ARCH/REG/DL and where they differ from the atlas (§13); (iv) what is still unknown (§15).

---

## 0. Executive summary

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | What part of the market can a Pine indicator observe? | Bars and lower-timeframe bars only (levels 0-1 of the observability ladder). `bid`/`ask` exist only on the "1T" chart timeframe. `request.footprint()` is Premium/Ultimate-only, one call per script, and is itself a classification of intrabar price action. Aggressor flags, depth (L2) and order-by-order data (L3) are never available. | [atlas 02 §1]; [DL] rows "Bid / ask", "Volume footprint", N8; [DOC] Pine v6 reference |
| 2 | Can bar data recover who initiated the trades? | Not beyond the bar's own move. Against true BTC taker flow (Binance, 16,547 hours), 1-minute-intrabar proxies agree on sign 55.2-64.3% vs 62.4-66.0% for the hourly candle, and add ΔR² ≤ 0.009 over the bar's own return. On CME, bar-sign and close-location proxies add ΔR² −0.020 to +0.018 over the own return. | [E10-F2] Q4b, Q4c |
| 3 | Does true aggressor flow predict the next bar? | No. Adding true δ/V to the previous return leaves OOS R² unchanged (BTC 1h −0.016% vs +0.012% without). | [E10-B4] |
| 4 | Is "absorption" at a swept level a reversal signal? | No. On BTC 1h with true taker flow, 68.6% of rejected sweeps carry delta *into* the pool. The clearly absorbed subset (|Δ| > 0.1·V, n 305) leans **continuation**: the wick is re-taken +4.7 ± 2.2 pp more often than the null at 30 bars. | [study: orderflow_micro B3] |
| 5 | How large is the market impact of a one-lot order? | Unknown in fact. The square-root law with a placeholder Y = 0.5 gives ES 0.12 ticks and NQ 0.82 ticks per lot. Y is not known per instrument, and no source opened in this project shows the law holds at one-lot size. "Negligible" therefore cannot be asserted in general. | [atlas 02 §3.6 R10]; arithmetic re-done in §5 D |
| 6 | Can Kyle's λ, the bid-ask spread or VPIN be estimated from bars? | No. λ from bar proxies is circular (the proxy is built from price). Bar-based spread estimators measure volatility: on ES the Roll estimate grows from 3.1 ticks on 1m to 44.4 ticks on 1h. VPIN on bulk-volume classification is a proxy of a proxy. | [atlas 02 §3.6, §3.17]; [atlas 16] R4a-T4 |
| 7 | Is any microstructure effect measurable on bars? | One: after a pool is traded through, two-sided excursions are larger for a few bars. The 3-bar range ratio is 1.15-1.23 on six intraday series after matching on ATR5/ATR50 deciles, and absent on daily equities (0.96-0.99). It says *when* both sides are reachable, not *which* side. | [study: orderflow_micro B10] |
| 8 | How much hidden liquidity is there? | On ES, native icebergs were 0.06% of orders but about 4% of traded volume in one week of 2019, with most refills under one second. Not observable from any TradingView data. | [study: orderflow_micro §1.11]; Zotikov & Antonov 2019 [PRE, paper-index] |
| 9 | What does the engine compute from microstructure? | Nothing directional. No delta, CVD, footprint, absorption, iceberg or VPIN quantity is computed in v1. Costs are presets or user inputs (M22). A delayed feed is a display warning, never a gate (M01). | [REG] removals table; [DL] P9; [LEDGER row 117] EXCLUDE; [ARCH §20 A-2] |
| 10 | Where does the atlas disagree with the engine design? | On four microstructure items: the optional delta display, the post-sweep volatility factor, the delayed-feed gate and the cost-gate formula. The architecture governs in each case. | §13 |

**What APEX should do**
- **INCLUDE-CORE:** the observability statement and the proxy labelling standard (atlas 02 §5.1) in M25/M26 and the
  forbidden-wording lint; the tick grid and G = ATR/tick (M02); cost presets with LOW/BASE/STRESS (M22, KB22 §7);
  the delayed-feed display flag (M01, M24 suffix).
- **INCLUDE-OPTIONAL (not in v1):** none of the order-flow proxies.
- **RESEARCH-ONLY:** post-sweep volatility factor σ_eff (pending LIQ-E11); a same-venue aggressor test (VX-02-1);
  size-aware impact note.
- **EXCLUDE:** bar delta, CVD, absorption/exhaustion labels, stacked imbalance, VPIN, Kyle's λ, bar-based spread
  estimators, iceberg or spoofing detection, liquidation heatmaps, market internals as flow.

---

## 1. Scope, notation and conventions

**Notation.** κ = tick size (`syminfo.mintick`); A = ATR14 of the chart; G = A/κ (ticks per ATR, the granularity used in
KB22 §5); b, a = best bid and best ask; m = (a + b)/2 the mid; s = (a − b)/κ the quoted spread in ticks; Q_b, Q_a the
displayed sizes at the best bid and ask; V = bar volume; δ = buyer-initiated minus seller-initiated volume in a bar
(so δ/V ∈ [−1, 1]); Q = an order's size in contracts; V_D = daily volume; σ_D = daily return volatility; P = price.

**Evidence levels.** A quoted bid or ask, a trade price and a bar's volume are L1. Anything computed from them without
a model (spread, δ/V from exchange aggressor flags, a range ratio) is L2. A sweep or trade-through on the tick grid is
L3. Any *estimate* of a quantity the bar does not contain (aggressor share from candle shape, impact from a formula with
an assumed constant) is labelled "proxy" or "est." and is at most L2-proxy; reading it as intent ("absorption",
"institutions") is L5.

**Modules fed** (spec §21):

| Module | What this document feeds | Status in v1 |
|---|---|---|
| M01 Data Integrity | feed-delay detection; proxy-label rules | `delayedLive`, display only [ARCH §3.1] |
| M02 Instrument Normalization | tick grid, G | CORE |
| M06 Liquidity Lifecycle | the microstructure reading of a sweep (stops become market orders) | geometry labels only (LIQ-10), weight 0 |
| M09 Volatility | the shock flag TR ≥ 3·A_{t−1} is the nearest engine relative of the post-sweep burst | CORE (VOL-05); σ_eff not built |
| M10 Volume | no delta or CVD block | not built |
| M22 Risk Assessment | spread and slippage as cost inputs; impact not modelled | CORE (presets) |
| M25 Visual / M26 Debug | labelling standard, forbidden wording | CORE |
| M21 Calibration | — | not used: no microstructure quantity enters a probability |

---

## 2. The limit order book: bid, ask, mid, spread, depth and what reaches a bar (spec §3.1)

### A. Concept
A limit order book (LOB) is the set of resting buy and sell limit orders for one instrument at one venue. The best bid b
and best ask a form the top of book (Level 1, L1). Level 2 (market-by-price) adds the aggregated size at each price;
Level 3 (market-by-order) shows each order and its queue position. A trade occurs when a marketable order meets the
best opposite quote, so trade prices sit at b or a and a bar's OHLC is a summary of trade prices only. [L1 definitions]

### B. Foundation
- In Glosten & Milgrom (1985) a risk-neutral, zero-profit market maker still sets a positive spread, because some
  counterparties are better informed. The spread is the price of adverse selection [PR, search-verified]. (Their
  abstract also states that a spread makes observed returns diverge from realisable returns.)
- Roll (1984) shows that bid-ask bounce induces negative first-order autocovariance in trade-price changes, and
  backs the effective spread out of it [PR, search-verified].
- KB02 §1-§2 covers the venue: CME Globex runs one central book per contract with a per-product matching algorithm
  [KB02, official, opened].

### C. Mechanism
A bar is built from the trade tape, not from the book. Quotes that never trade, cancellations and depth changes leave no
trace in OHLCV. A bar's high can be a single one-lot print. Equal OHLC on two venues does not imply equal books. On the
ladder of atlas 02 §1, Pine sees level 0 (chart OHLCV) and level 1 (intrabar OHLCV); level 2 is the Premium-only
footprint; level 3 is `bid`/`ask` on the 1T timeframe only; levels 4-6 (tape with aggressor flags, L2 depth, L3 queue)
are never available [atlas 02 §1; DOC Pine reference `bar_variables` bid/ask, `request.footprint`].

### D. Mathematics
- Mid m = (a + b)/2. Quoted spread s = (a − b)/κ ticks. Effective spread of a trade at price p: 2·|p − m|.
- Size-weighted mid ("microprice" in its simplest form): m_w = (a·Q_b + b·Q_a)/(Q_a + Q_b). It moves toward the side
  with less displayed size. It needs Q_a, Q_b, which Pine never has. [L2 if computed from real quotes; not computable]
- Roll estimator: s_Roll = 2·√(−Cov(Δp_t, Δp_{t−1})), undefined when the autocovariance is positive.
  *Why it fails on bars:* for a 1-tick spread the bounce contributes a variance of order κ²/2 per trade, while the
  variance of a 1-minute NQ return is of order A² with G = A/κ ≈ 39 on NQ 1m [atlas 16 R4a-T5]. The bounce term is
  therefore about 1/(2·39²) ≈ 0.03% of the return variance, far below sampling noise in the autocovariance. The
  estimator then reports volatility, not the spread.

### E. Data
- No quote, depth or trade-level data exists in the project [SPEC_RECONCILIATION §5; DL N8]. CME vendor 1-second
  files exist for a few weeks (6E, MBT) [DATA_CATALOG]; they are trade bars, not quotes.
- `bid`/`ask` built-ins: only on the 1T timeframe and updated only when a trade prints [atlas 02 §1; DOC].

### F. Implementation
The spread enters APEX only as a user input or a preset (KB22 §7; ARCH §11.1; REG RSK-02). It is never estimated
from bars.

### G. Reliability — results
- Bar-based spread estimators on ES 2026 (74 days): Roll 3.1 ticks on 1m, 9.2 on 5m, 15.8 on 15m, 44.4 on 1h,
  undefined on 32-46% of days; Corwin-Schultz 2.4 → 20.6 ticks from 1m to 1h. A quoted spread does not grow with bar
  length, so these estimates measure something else [atlas 16, R4a-T4]. NQ, CL, 6E, MBT and BTC show the same
  scaling. L2 result.
- The ES quoted spread "is normally one tick in liquid hours": practitioner knowledge, not measured [atlas 16] [PH].

### H. Failure
An inferred spread shown as fact; a constant spread applied to thin sessions (KB22 §7 multiplies costs by 1.5 in the
CME 16:00-18:00 ET window, an assumption); FX and crypto spreads that differ by venue and account.

### I. Validation
No test of the true spread is possible without quotes. Phase 6 can only re-run R4a-T4 on a quote dataset if one is
obtained (data need recorded in atlas 16).

### J. APEX integration
M02 (tick grid, G) and M22 (spread as an input). **Not used:** any book quantity (depth, queue, microprice, imbalance
of displayed size), because Pine cannot observe it (ladder levels 4-6) and Part XXVII forbids fabricating it.

### K. Sources
Glosten & Milgrom (1985); Roll (1984); KB02; atlas 02 §1, §3.2; atlas 16 R4a-T4; Pine v6 reference [DOC].

---

## 3. Queues, priority, partial fills, cancellations, hidden liquidity and icebergs (spec §3.1)

### A. Concept
At one price, resting orders form a queue. Under price-time priority (FIFO) the earliest order fills first; under
pro-rata allocation fills are shared by size. A partial fill executes part of an order and leaves the rest resting.
Hidden liquidity is size not shown in the displayed book. An iceberg shows a small "tip" and refills it from hidden
size after each fill.

### B. Foundation
- CME publishes nine matching algorithms, selected per product (FIX tag 1142); FIFO for the E-mini equity futures;
  allocation (pro-rata) for SOFR futures; pro-rata steps are always followed by FIFO for remainders [KB02 §2, official,
  opened]. Implied orders have the lowest FIFO priority [KB02 §6].
- Iceberg measurements: Zotikov & Antonov (2019), one week of ES in June 2019 [PRE, paper-index, via study]. Detected
  icebergs attract matching market orders: Frey & Sandås (2017) [PR, via study orderflow_micro].

### C. Mechanism
A trader who joins a queue late fills only if enough volume trades at that price to consume the orders ahead. A touch
that prints a few contracts fills only the front of the queue; a trade-through by one tick fills everyone. This is why
"price touched my limit" is not "my limit filled" (KB22 §5). On most venues a change of price, and usually an increase
of size, re-queues an order at the back, while a size decrease keeps priority [unverified as a CME rule here; KB02
covers only the published algorithms]. Native CME icebergs keep their order ID across refills, so only
market-by-order (L3) data can identify them; synthetic icebergs (refilled by a client's software) appear as new orders
arriving just after fills [study: orderflow_micro §1.11].

### D. Mathematics
- Queue fill condition for a resting buy limit at L with q_ahead contracts ahead: filled iff traded volume at L
  (seller-initiated, after the order joined) ≥ q_ahead + own size, or price trades below L. Neither term is in a bar.
- Bar-level consequence, measured on first returns to confirmed pivot levels: P(exact touch) ≈ k/G with k ≈ 2.1 for
  G ≥ 8 (median share × G = 2.09, IQR 1.86-2.15, 12 cells) [atlas 16, R4a-T5]. Worked example: NQ 1m, G ≈ 39 →
  2.1/39 ≈ 5.4% of first returns stop exactly at the level (measured 5.4%); ES 1m, G ≈ 8.4 → 25% (measured 24.6%).
  On those bars the fill of a resting order at the level is undecidable from OHLC.

### E. Data
None at queue level. Exact-touch shares come from OHLC on the tick grid [atlas 16 R4a-T5].

### F. Implementation
None in the engine. KB22 §5 sets the ledger rule: a target or a limit counts only on a one-tick trade-through.

### G. Reliability — results
- Icebergs (ES, 2019): 0.06% of orders by number, about **4% of traded volume**; most tranches refill in under one
  second; more than half of synthetic icebergs are cancelled [study: orderflow_micro §1.11; Zotikov & Antonov 2019].
- Of exact touches, 65-80% are traded through within the next 5 bars on 1m/5m, so a resting order usually gets a
  second chance, but only as price moves against the new position [atlas 16 R4a-T5]. This is adverse selection (§6).

### H. Failure
Calling a high-volume price "an iceberg", "a wall" or "resting liquidity": traded volume is not resting depth
[atlas 08 §3.12; atlas 02 §5.1 forbidden wording]. Assuming FIFO on pro-rata products (not relevant to the index,
metal and energy futures APEX targets).

### I. Validation
None possible without MBO data. The exact-touch law has its own out-of-period test (R4A-X01, atlas 16).

### J. APEX integration
**Not used** for detection (no L3 data). Used indirectly: the one-tick trade-through rule for targets in O1 and O7
(ARCH §10.1, §12.8) is the engine's answer to queue uncertainty. Wording "iceberg", "spoofing", "liquidity wall" is
forbidden in labels (atlas 02 §5.1).

### K. Sources
KB02 §2, §6; atlas 16 R4a-T5; study orderflow_micro §1.11; Zotikov & Antonov (2019) arXiv 1909.09495; Frey & Sandås
(2017).

---

## 4. Order types (spec §3.2): pointer

The order-type table (market, limit, stop, stop-limit, MIT, IOC/FOK, GTC/GTD, OCO/bracket, conditional/OTO, trailing),
what each guarantees, and the bar-level fill rule for each are in **KB22 §3**, which synthesises atlas 16 "Order-type
model". The microstructure point that governs all of them: a *marketable* order takes liquidity and pays the spread
plus any depth it walks; a *resting* order supplies liquidity, earns the spread, and bears queue and adverse-selection
risk (§3, §6). A stop order is a dormant market order; that is why stops become fuel for cascades (§11).

---

## 5. Price impact: the square-root law, Kyle's λ, temporary and permanent impact (spec §3.3)

### A. Concept
Impact is the price move caused by one's own trading. **Temporary** impact is the concession paid while executing,
which decays afterwards; **permanent** impact is the part that remains because the trade revealed information.

### B. Foundation
- **Kyle (1985)**, Econometrica 53(6), 1315-1335 [PR, search-verified]: one informed trader, noise traders and
  competitive market makers. Price is linear in total order flow: p = μ + λ·(x + u), where x is the insider's order and
  u the noise order. In the single-auction equilibrium λ = ½·√(Σ₀/σ_u²), with Σ₀ the prior variance of the asset value
  and σ_u² the variance of noise trading. Depth 1/λ rises with noise trading and falls with private information.
- **Square-root law** (empirical): the average impact of a metaorder of total size Q is I(Q) ≈ Y·σ_D·(Q/V_D)^δ with
  δ ≈ ½. Explained by a V-shaped latent liquidity profile (Tóth et al. 2011, Physical Review X [PR, search-verified])
  and long-memory order flow (Bouchaud, Farmer & Lillo 2008); δ = ½ within error on all trading accounts of all liquid
  Tokyo stocks over eight years (Sato & Kanazawa); already visible for single child orders, with an inverse-square-root
  decay in time afterwards (Maitrier et al.) [these three PRE, paper-index, via atlas 02 §3.6].

### C. Mechanism
Displayed liquidity is small relative to large orders, so large orders are split and executed over time; each child
order consumes depth and the remaining latent liquidity reprices. Impact is concave in size because the latent book
thickens away from the price. A trader's own impact is therefore a cost (KB22 §11 decomposes it inside implementation
shortfall).

### D. Mathematics
- Price units: I ≈ Y·σ_D·P·√(Q/V̄_D); ticks: divide by κ.
- **Worked example (recomputed here from atlas 02's inputs, Y = 0.5 placeholder):**
  - ES: P 7,058, σ_D 1.07%, V̄_D 1.70 M, Q = 1 → 0.5 × 0.0107 × 7,058 × √(1/1.70×10⁶) = 0.0290 points = **0.12 ticks**.
  - NQ: P 26,091, σ_D 1.22%, V̄_D 597 K, Q = 1 → 0.5 × 0.0122 × 26,091 × √(1/597,000) = 0.206 points = **0.82 ticks**.
  - On ES the half-spread (0.5 tick at a 1-tick spread) dominates; on NQ the formula's number is already larger at one
    lot (10 lots: ES 0.37, NQ 2.6 ticks [atlas 02 §3.6 R10]). Whether the law (and Y) holds at Q/V̄_D ≈ 10⁻⁶ is not
    established by any source opened in the project [atlas 02 §3.6 R10, unverified].
- Kyle's λ from bars: λ̂ = Cov(ΔC_j, δ̂_j)/Var(δ̂_j) over intrabars. Every Pine δ̂ is built from price changes (§7),
  so λ̂ is mechanically positive and uninterpretable. With inferred trade signs on a venue where the true aggressor is
  known, λ changed sign between inferred and true directions on 60% and 43% of markets in two 7-day windows
  (Dubach 2026, a prediction-market venue) [PRE, paper-index, via atlas 02].

### E. Data
Metaorder (account-level) data for the law; signed flow and depth for λ. None available. For APEX's use: daily volume,
daily volatility and a user size.

### F. Implementation
Not built. Atlas 02 specified an optional size-aware note (one daily request for V̄_D, Y = 0.5, labelled
"order-of-magnitude", shown next to the half-spread). ARCH has no order-size input, so there is nothing to apply it to.

### G. Reliability — results
Theory and large-order evidence: strong [PR/PRE]. Retail one-lot impact: unknown. The project's numbers are formula
outputs, L4, not measurements.

### H. Failure
Presenting the formula output as expected slippage; calling one-lot impact "negligible" without comparing it with the
half-spread (atlas 16 and KB21 §4 say "assumed negligible"; atlas 02 R10 says this cannot be asserted: §13 item 5).

### I. Validation
Impossible without execution data (atlas 02 data need DN-3). A user fill log would allow the KB22 §6 slippage test.

### J. APEX integration
**Not used**, because there is no order-size input and Y is unknown per instrument; M22's slippage term ε (KB22 §7)
absorbs one-lot execution cost as an explicit assumption with LOW/BASE/STRESS. Kyle's λ: **not used**, because it is
not estimable from bars. Documentation only.

### K. Sources
Kyle (1985); Tóth et al. (2011) arXiv 1105.1694; Bouchaud, Farmer & Lillo (2008) arXiv 0809.0822; Sato & Kanazawa
arXiv 2411.13965; Maitrier et al. arXiv 2502.16246; Muhle-Karbe et al. (2026) arXiv 2601.23172; Dubach (2026) arXiv
2604.24366; atlas 02 §3.6.

---

## 6. Adverse selection (spec §3.3)

### A. Concept
Adverse selection is the expected loss of trading with better-informed counterparties. For a market maker it is the
reason for the spread (§2 B). For a resting limit order it appears as *fills that happen disproportionately when the
trade is about to fail*: the order fills because price is moving through it.

### B. Foundation
Glosten & Milgrom (1985) [PR, search-verified]. For limit orders: non-execution risk and adverse execution (Handa &
Schwartz 1996; Linnainmaa 2010) [PR, study-verified via abstracts, via atlas 16].

### C. Mechanism
A buy limit below the market fills only if price falls to it. If price never falls, the trader misses the move; if price
falls *through* it, the order fills exactly when sellers dominate. On bars the second case shows up as the exact-touch
statistic: 65-80% of exact touches are traded through within 5 bars [atlas 16 R4a-T5].

### D. Mathematics
Driftless race for a limit entry e below a reference price, target d above it and stop r below the reference:
P(fill before target) = d/(d + e); given a fill, P(target before stop) = (r − e)/(r + d) = 1/(1 + RR_zone), with
RR_zone = (d + e)/(r − e). Hence E[R | fill] = 0 before costs [atlas 16, study trade_mgmt §1.12]. Adverse selection
beyond geometry would show as win|fill below this break-even.

### E. Data
OHLC, zone and target levels; no queue data.

### F. Implementation
None in the engine beyond conservative fill conventions: entries at the next open, targets on a one-tick trade-through
(KB22 §2-§5).

### G. Reliability — results
Sweep → MSS → FVG limit entries: fill rate 0.696 vs 0.735 predicted (5m, 853 setups) and 0.752 vs 0.774 (1h, 1,124);
win|fill 0.195 vs 0.181 model (5m) and 0.170 vs 0.189 (1h). **No measurable adverse execution beyond geometry at these
sample sizes** [atlas 16; study trade_mgmt T4-A]. L2 result.

### H. Failure
Strong trends (the driftless law fails); news (KB22 §10).

### I. Validation
Atlas 16 registered the test (fill rate within ±4 pp of Σ d/(d + e); win|fill within ±3 pp of Σ BE_zone, NQL
out of period). Not run.

### J. APEX integration
**Not used** as a feature. APEX's markers are market entries at the next open (ARCH §12.8), so limit-entry adverse
selection applies only to a user who chooses to enter with a limit; KB22 §5 says how to label that.

### K. Sources
Glosten & Milgrom (1985); Handa & Schwartz (1996); Linnainmaa (2010); atlas 16; study trade_mgmt.

---

## 7. Trade classification and the aggressor side: tick rule, Lee-Ready, bulk volume (spec §3.4)

### A. Concept
The aggressor is the side whose marketable order crossed the spread. Buyer- and seller-initiated volume, and their
difference δ ("delta"), require knowing the aggressor of every trade. Exchanges know it; most data products infer it.

### B. Foundation
- **Tick rule:** a trade above the previous different price is a buy, below it a sell.
- **Lee & Ready (1991)**, J. Finance 46(2), 733-746 (June 1991), doi:10.1111/j.1540-6261.1991.tb02683.x [PR,
  publisher-verified 2026-12-17]: classify by the quote (above the mid = buy), use the tick test at the mid, and lag
  quotes because they are often recorded ahead of the trade that triggered them. Their §I evaluates the tick test
  alone: for 150 NYSE firms in 1988 (non-opening trades whose quote had not changed in the last 5 seconds), it
  classifies 92.1 % of trades at the ask as buys and 90.2 % of trades at the bid as sells (their Table I). Their §IV
  summary says the tick test "provides remarkably accurate directional inferences", and a simple model in the paper
  has it classify "at least 85 percent of all trades at the midpoint of a spread". [CR-6, 2026-12-17: the 2026-12-11
  verifier withdrew the "remarkably accurate" quotation because the abstract does not contain it. The publisher's
  full text shows the wording in §IV (Summary), not in the abstract, so the quotation is restored with that location.]
- **Bulk volume classification (BVC):** split a bar's volume by the standardised price change,
  V_B = V·Φ(ΔP/σ_ΔP), V_S = V − V_B (Easley, López de Prado & O'Hara 2016, JFE 120(2)) [PR, study-verified].
- On trade-level ground truth BVC loses to the tick rule and Lee-Ready (Chakrabarty, Pascual & Shkilko 2015, J.
  Financial Markets 25) [PR, study-verified].

### C. Mechanism
Every bar-level classifier (bar sign, close location, BVC, an intrabar tick rule over 1-minute bars) is a function of
the price path. It can only recover aggressor flow to the extent that price moved in the direction of net aggression.
TradingView's footprint (`request.footprint`) classifies lower-timeframe volume from intrabar price action too, so it
belongs to the same proxy class [E10-F2; DOC Pine `concepts/other_timeframes_and_data.md`].

### D. Mathematics
Atlas 02 §3.8 defines four proxies δ̂¹-δ̂⁴: bar sign V·sign(C − O); close location V·(2C − H − L)/(H − L);
BVC on the bar; and an intrabar (1-minute) volume-weighted tick rule. The honest test is *incremental* information:
regress δ/V on bins of the bar's own return x = (C − O)/A (model M0), add the proxy (M1), and score
ΔR² = R²(M1) − R²(M0) out of sample [E10 A-section, Q4c]. A proxy that only re-expresses x has ΔR² ≈ 0 however high
its raw correlation.

### E. Data
- CME: no aggressor flags; the E10 reference was a 1-second tick rule, itself path-based.
- BTC: Binance klines carry taker-buy volume (true aggressor share), 2024-01 → 2025-11 (16,547 hours); the proxies
  were built from Bitstamp 1-minute bars (cross-venue; 1h return correlation 0.9985) [E10-F2].

### F. Implementation
None in v1 (§13 item 1). The atlas 02 §5.1 label for any future display: "Est. buy-sell pressure (tick-rule proxy, 1m
bars; not exchange aggressor data)", L2 proxy; forbidden: "delta", "buyers in control", "absorption".

### G. Reliability — results

| Test | Result | Tag |
|---|---|---|
| CME, own-return bins alone | explain R² 0.02-0.36 of the 1-second-tick-rule δ/V | [E10-F2 Q4c] |
| CME, + bar sign / close location | ΔR² −0.020 to +0.018 over 36 cells: nothing beyond the bar's own return | [E10-F2 Q4c] |
| CME, + 1-minute BVC or tick rule | ΔR² +0.12 to +0.54, but against a path-based reference: two path estimates agreeing at different resolutions | [E10-F2 Q4c] |
| BTC 1h vs true taker δ/V: hourly candle proxies | sign agreement 62.4-66.0%, ΔR² −0.0006 to +0.0032 | [E10-F2 Q4b] |
| BTC 1h: 1-minute intrabar proxies | 55.2-64.3% (best −1.7 pp below the candle), ΔR² −0.0043 to +0.0086 | [E10-F2 Q4b] |
| BTC 4h | candle 60.6-63.1%; intrabar 54.5-61.4% | [E10-F2 Q4b] |
| Same-venue version (Binance 1-minute bars vs Binance truth) | not run (VX-02-1) | [atlas 02 §8] |
| Prediction-market tape, 1.20 bn trades with settlement truth | tick rule 49.83%, BVC 50.51% aggregate accuracy; classification errors bias inferred VPIN and OFI | Qin & Yang (2026) [PRE, paper-index] |

**Reading** [E10-F2]: against true aggressor flow, the bar's own return explains about 19% of δ/V at 1h; the 1-minute
path adds under 1%. A candle "delta" re-expresses the direction and size of the bar's move (r 0.25-0.36 with true δ/V at
1h-4h). L2-proxy at best.

### H. Failure
Treating the 72-88% CME "agreement" of path proxies with a path reference as accuracy; presenting footprint buy/sell
as exchange data; cross-venue proxies on crypto.

### I. Validation
VX-02-1 (atlas 02 §8): same-venue truth test with Binance 1-minute klines, pass if the intrabar tick rule reaches
≥ 75% sign agreement with true 1h delta and partial r ≥ 0.3 on the second half. Open.

### J. APEX integration
**Not used in v1** [DL P9; REG removals; LEDGER row 117 EXCLUDE]. Reason: it adds nothing beyond price at bar scale, and
a display invites the forbidden reading. ARCH governs over atlas 02's INCLUDE-OPTIONAL display (§13 item 1).

### K. Sources
Lee & Ready (1991); Easley, López de Prado & O'Hara (2016); Chakrabarty, Pascual & Shkilko (2015); Qin & Yang (2026)
arXiv 2606.04217; E10 F2/Q4; atlas 02 §3.8; Pine v6 documentation [DOC].

---

## 8. Order-flow imbalance, cumulative delta and delta divergence (spec §3.4)

### A. Concept
- **Book order-flow imbalance (OFI):** over an interval, the net change in best-bid size minus best-ask size (bid size
  up or ask size down counts as buy pressure), corrected for price changes of the best quotes.
- **Trade imbalance:** δ/V over an interval.
- **Cumulative volume delta (CVD):** Σδ since an anchor.
- **Delta divergence:** a new price extreme with lower bar or cumulative delta.

### B. Foundation
OFI moves price contemporaneously, with slope inversely proportional to depth (Cont, Kukanov & Stoikov 2014, "The
price impact of order book events", J. Financial Econometrics 12(1), 47-88; arXiv 1011.6402) [PR, search-verified
2026-12-11 by the verifier; the atlas lists only the arXiv version].
A stock's own lagged order imbalance predicted its returns at up to 30 minutes in 1996, up to 10 minutes in 1999 and up
to 5 minutes in 2002 (Chordia, Roll & Subrahmanyam 2005, per-stock regressions for the 150 largest NYSE stocks, Table 2
of the accepted manuscript, by the paper's second t-statistic) [PR, publisher-verified 2026-12-17]. [CR-6 correction:
an earlier wording said "market-wide imbalance"; the regressions are per stock, not on a market-wide aggregate.]
Crypto exceptions exist: opening imbalance at quarter-hour marks predicts 4-12-hour returns on six Binance perpetuals
(Kim & Hansen 2026) [PRE, study-verified, abstract]; a 15-minute reversal after taker-driven moves is 1.3 bp gross
against about 5 bp of cost (Kitron & Wengrowicz 2026)
[PRE, study-verified, via atlas 02 §3.9].

### C. Mechanism
Imbalance is the market's contemporaneous response to net aggression. It is informative about the *current* bar's move,
which the bar already shows, and its forecasting power decays within minutes in liquid markets.

### D. Mathematics
- Proxy CVD on bars: Ĉ_n = Σ_{t=1}^{n} δ̂_t. With independent per-bar errors e_t = δ̂_t − δ_t, Corr(Σδ̂, Σδ) equals the
  per-bar correlation, while the tracking error |Σe_t| grows like √n, and like n under any bias in the proxy
  [atlas 02 §3.10 R10 correction].
- Measured on BTC 1h with true taker delta (bar-sign proxy, UTC-day anchor): per-bar r 0.40; cumulative-path r 0.58
  over 4 hours and 0.44 over 24 hours; cumulative sign agreement 66% falling to 60-61% [atlas 02 R10, out_r10_checks G].

### E. Data
Book OFI needs quotes and sizes: not available. Trade imbalance needs aggressor flags: only on Binance klines (§7 E).

### F. Implementation
None.

### G. Reliability — results
OFI predictive value at bar scale: null [E10-Q4]. Even true δ/V adds nothing for next-bar returns [E10-B4]. Delta
divergence: never tested in the project; its usual reading ("hidden selling into a rally") is L5.

### H. Failure
A proxy CVD drifts away from the true path; any session gap or missing intrabar breaks it; divergence between two
path-derived series is not information about participants.

### I. Validation
VX-02-1 would also score a proxy CVD. No other test planned.

### J. APEX integration
**Not used:** book OFI is not computable; trade imbalance and CVD are the §7 proxy and add nothing beyond price
[LEDGER row 117]. Divergence: L5, never displayed.

### K. Sources
Cont, Kukanov & Stoikov arXiv 1011.6402; Chordia, Roll & Subrahmanyam (2005) [publisher-verified 2026-12-17]; Kim &
Hansen (2026)
arXiv 2607.09426; Kitron & Wengrowicz (2026); E10 Q4, B4; atlas 02 §3.9-§3.10.

---

## 9. Absorption, exhaustion, stacked imbalance and the footprint chart (spec §3.4)

### A. Concept (footprint vocabulary) [PH]
- **Absorption:** heavy aggressive volume into a level without price progress, then a close back inside.
- **Exhaustion:** a delta spike followed by drying volume.
- **Diagonal (footprint) imbalance:** ask-side volume at price p against bid-side volume at p − κ above a ratio
  (commonly 3:1 in practitioner software [PH, unverified]).
- **Stacked imbalance:** three or more consecutive rows with an imbalance in the same direction [PH].

### B. Foundation
These are practitioner constructs from footprint charts (e.g. a broker's educational guide, via the study) [EDU/PH].
No peer-reviewed test of their forecasting value was found by the study [study: orderflow_micro §1.10].

### C. Mechanism (claimed)
Large passive orders (possibly icebergs) absorb aggression at a level, so price cannot pass, and the aggressors are
trapped. The claim requires knowing passive size, which only L3 data shows (§3).

### D. Mathematics
Footprint rows need aggressor volume by price: (V_B(p), V_S(p)) per bar. Diagonal ratio r(p) = V_B(p)/V_S(p − κ).
Bar-level stand-in used by the study: on a rejected sweep, Δ into the pool = δ signed toward the raided side;
"absorbed" if Δ > +0.1·V.

### E. Data
True Binance taker flow on BTC 1h 2024-25 [study: orderflow_micro B3]. No footprint data anywhere [DL N8].

### F. Implementation
None. `request.footprint()` could provide TradingView's own classification on Premium/Ultimate plans only, one call
per script; it is a price-action classification (§7 C), and a script calling it cannot run on lower plans
[DL "Volume footprint"].

### G. Reliability — results [study: orderflow_micro B3, BTC 1h, REJECT bars]

| Subset | n | Re-take edge K3 | K10 | **K30** | Throwback K30 |
|---|---|---|---|---|---|
| Δ into pool > +0.1·V ("absorbed") | 305 | +5.4 ± 2.8 | +3.9 ± 3.0 | **+4.7 ± 2.2** | +0.0 ± 2.1 |
| Δ flat | 538 | +5.2 ± 2.3 | −0.2 ± 2.3 | −3.4 ± 2.0 | +2.0 ± 1.3 |
| Δ away < −0.1·V | 103 | +7.1 ± 5.5 | +11.5 ± 5.4 | +11.3 ± 3.1 | +3.7 ± 2.3 |

- 68.6% of REJECT bars (68.4% at 4h) carry delta into the pool: "absorption" is what a rejection bar normally looks
  like, not a rare event.
- The absorbed subset leans **continuation** (the wick is re-taken), the opposite of the practitioner reading. At 4h
  (n 55) nothing is significant.
- Volume-based "stopping volume" at sweeps failed its 21-instrument hold-out (−1.4 pp [−6.0, +3.2]) [atlas 08 §3.16;
  E10-F5]; see KB11 §11.

### H. Failure
Reading a long wick plus high volume as "absorption" (spec §3.4 explicitly forbids it); building stacked-imbalance
signals on proxy rows.

### I. Validation
None planned: the concept is excluded, and a same-venue BTC test of the B3 table on a second period would only refine a
null-to-contrary result.

### J. APEX integration
**Excluded** [LEDGER row 117: L5 for absorption]. M06's post-sweep subtype labels (LIQ-10: WP/SR, reclaim, accepted,
failed breakout) are geometry labels with directional weight 0 [REG LIQ-10]. The words "absorption", "exhaustion",
"stopping volume" are forbidden in output strings (atlas 02 §5.1).

### K. Sources
study orderflow_micro §1.10, B3, D1; atlas 02 §3.11, §3.13; atlas 08 §3.16; E10-F5; footprint guide (educational,
via study) [EDU].

---

## 10. Toxicity, VPIN and trade intensity (spec §3.4)

### A. Concept
Order flow is "toxic" when it adversely selects liquidity providers. VPIN (volume-synchronised probability of informed
trading) measures it as the average absolute buy-sell imbalance over equal-volume buckets. Trade intensity is the number
of trades per unit time.

### B. Foundation
Easley, López de Prado & O'Hara (2012), "Flow toxicity and liquidity in a high-frequency world", RFS 25(5),
1457-1493 [PR, search-verified]. Their abstract: VPIN is updated in volume time, needs trades classified as buys or
sells, introduces bulk volume classification, and is presented as "a useful indicator of short-term,
toxicity-induced volatility". Andersen & Bondarenko (2014), "VPIN and the flash crash", J. Financial Markets 17,
1-46, argue that VPIN is a poor predictor of short-run volatility and that its predictive content comes mainly from a
mechanical relation with trading intensity [PR, search-verified 2026-12-11 by the verifier, abstract-level]; the
authors' rejoinder is in the same volume.

### C. Mechanism
Persistent one-sided aggression signals information; liquidity providers widen spreads or withdraw, so volatility rises.

### D. Mathematics
Split the tape into n buckets of equal volume V_B; classify each bucket's volume into V_τ^B and V_τ^S (BVC);
VPIN = Σ_{τ=1}^{n} |V_τ^S − V_τ^B| / (n·V_B). On bars, buckets would be assembled from 1-minute intrabars.

### E. Data
True aggressor flags (not available on CME in the project; BTC taker share available). Trade counts are not a Pine
series except as tick volume on some FX feeds (KB11 §2).

### F. Implementation
None.

### G. Reliability — results
VPIN on BVC is a proxy of a proxy. On a ground-truth tape inferred VPIN "diverges substantially" from ground-truth
VPIN (Qin & Yang 2026) [PRE, paper-index]. The project never tested VPIN.

### H. Failure
Labelling a volume-imbalance number "toxicity" or "informed trading".

### I. Validation
None planned (atlas 02: data need DN-1 would allow one).

### J. APEX integration
**Excluded**: its inputs are the §7 proxy, its claimed output (volatility) is already measured directly by M09, and
the label would be L5.

### K. Sources
Easley, López de Prado & O'Hara (2012); Qin & Yang (2026); atlas 02 §3.17.

---

## 11. Stop orders as liquidity: stop clusters, cascades and the post-sweep volatility burst

### A. Concept
Protective stops are resting conditional orders that become market orders when triggered. Clusters of stops beyond
obvious levels are the "liquidity" a sweep consumes; when many trigger together they accelerate price (a cascade).
At bar level this appears as larger two-sided excursions for a few bars after a pool is traded through.

### B. Foundation
- Osler (2003), J. Finance 58(5), 1791-1819 [PR, study-verified]: on one bank's FX order book, stop-buys sit at 01-10
  above a round "00" 14.4% of the time vs 7.4% at 90-99 below; take-profits cluster at the round number.
- Osler (2005), JIMF [PR, study-verified]: stops are placed a median 0.43% from the market and live a median 0.46 days;
  crossing a round number produces extra movement over 15 minutes to 2 hours, negative at 1-2 days.
- Support/resistance coincides with resting *limit* depth (Kavajecz & Odders-White 2004, RFS 17(4)) [PR,
  study-verified]. Direct evidence of stops clustering beyond *swing* extremes was not found: that part is moderate
  and indirect [study: orderflow_micro §0 item 1].
- Stop hunting is documented in regulatory records (UK FCA final notices, Nov 2014 and May 2015: traders "attempted to
  trigger clients' stop loss orders") [DOC, study-verified]. Frequency unknown.

### C. Mechanism
Triggered stops execute into one-sided flow, so they fill worse than their trigger and push price further, possibly
triggering more stops. After the cascade, liquidity providers return and price can retrace: both continuation and
throwback become more likely in the short run, which is a volatility effect rather than a direction.

### D. Mathematics
- Burst ratio [study: orderflow_micro B10]: future two-sided range/ATR over K bars after a sweep bar, divided by the
  same quantity on all bars, *within ATR5/ATR50 deciles* (so a fast volatility ratio cannot explain it).
- Atlas 02 §3.15 effective-volatility factor (from OF-6): f3 = clamp(vb3/vbAll, 0.8, 1.6), f10 = clamp(vb10/vbAll,
  0.8, 1.4), with vbAll, vb3, vb10 EMAs of (H − L)/A_{t−1} over all bars, bars 1-3 and bars 4-10 after the last sweep;
  σ_eff(h) = σ·√((1/h)·Σ_{k=1}^{h} f(age_k)²).
- Stop band from rejected sweeps: pen = (high_sweep − P)/A; q80 ≈ 2.2·q50 everywhere [study: orderflow_micro §1.4].

### E. Data
Nine study datasets for B10/B11 (EURUSD 1h ×2, NQ 1h, GC 1h, BTC 1h and 15m, S&P/NASDAQ/GOOG daily); the §1.4
penetration bands use eleven [study: orderflow_micro B10, §0 item 3].

### F. Implementation
The engine has a related but different object: the shock flag shock_t = TR_t ≥ 3·A_{t−1}, with shockAge; the V check
fails while shockAge < ⌈H/4⌉ [REG VOL-05; MATH F-20]. It is triggered by range, not by a sweep, and it removes markers
rather than widening a forecast band. σ_eff is not built.

### G. Reliability — results [study: orderflow_micro B10, B11, §1.4]

| Horizon | EURUSD 17-18 | NQ | GC | EURUSD 24-26 | BTC 1h | BTC 15m | S&P D | NASDAQ D | GOOG D |
|---|---|---|---|---|---|---|---|---|---|
| 3 bars | 1.19 | 1.23 | 1.16 | 1.15 | 1.20 | 1.20 | 0.97 | 0.98 | 0.99 |
| 10 bars | 1.15 | 1.15 | 1.08 | 1.14 | 1.14 | 1.13 | 0.99 | 0.97 | 0.96 |
| 30 bars | 1.09 | 1.04 | 1.04 | 1.06 | 1.10 | 1.09 | 0.98 | 0.96 | 1.02 |

- Present on every intraday series, absent on daily equities: consistent with cascades lasting minutes to hours. L2.
- Ledger consequence (B11): a random level 1-3 ATR away is reached within 30 bars from a sweep bar +3.4 ± 0.8 pp (BTC
  1h) and +2.1 ± 0.3 pp (BTC 15m) more often than the unconditional baseline says; GOOG D +3.4 ± 2.0 pp (n 350); the
  other six series −1.1 to +1.0 pp. A ledger that opens trials right after sweeps is slightly flattered on crypto unless its baseline is
  volatility-conditioned.
- Rejected sweeps penetrate a median 0.16-0.19 ATR (daily equities), 0.23-0.27 (hourly FX, NQ, gold), 0.26-0.36 (BTC);
  in % of price the median spans ×20, in ATR units ×2.2: normalise by ATR [study: orderflow_micro §0 item 3].
- Round numbers act as geometry: sweep wicks stop short of a coarse round number (−4.2 pp, 3σ; BTC −4.1 to −7.4 pp
  by grid) [study: orderflow_micro §0 item 8].

**Still unknown.** Whether the burst is specific to sweeps or is a property of any large-range bar at a level: the B10
control matches on ATR5/ATR50 deciles, not on the sweep bar's own TR/A. A test that also stratifies by TR_t/A_{t−1}
would separate the two (proposed as an open question, §15).

### H. Failure
Reading the burst as direction; applying it on daily equities; double-counting it with the shock flag and a seasonal
clock (atlas 02: it must multiply, not add).

### I. Validation
VX-02-4 (atlas 02 §8): forecast-band coverage and pBase calibration for trials opened ≤ 3 bars after a sweep, with and
without the factor. LEDGER row 75 makes it pending LIQ-E11.

### J. APEX integration
**Not used in v1** (σ_eff); LEDGER row 75 rates it OPTIONAL-OFF pending LIQ-E11, against atlas 02's INCLUDE-CORE
(§13 item 2; ARCH governs). The shock flag (M09, VOL-05) covers the largest-range cases as a permission, not a forecast
input.

### K. Sources
Osler (2003, 2005); Kavajecz & Odders-White (2004); UK FCA final notices (2014, 2015); study orderflow_micro §1.4,
§1.9, B10, B11; atlas 02 §3.15; REG VOL-05.

---

## 12. Data provenance in real time: delayed feeds and the proxy labelling standard

### A. Concept
A delayed feed delivers bars minutes late; any realtime alert on it is late, and cross-symbol logic can be out of sync.
The labelling standard says how every estimated microstructure or volume number must be shown.

### B. Foundation
TradingView states that CME Group data is available free in 10-minute-delay mode [DOC, study-verified: x1_internals].
In the internals study ES/NQ/YM prices were 585 s late and VIX 930 s late relative to the internals feed; before
alignment ΔADD "predicted" the next 5-minute ES return with t = +14.3, after alignment t = −0.4 [study: x1_internals].

### C. Mechanism
A pure data artefact: a delayed bar is a correct bar shown at the wrong wall-clock time.

### D. Mathematics
Base test: `barstate.isrealtime and timenow > time_close + 90000` (ms), latched after it holds on ≥ 3 realtime updates
within one bar. With delay d and timeframe tf > d, the test is true on a share ≈ (d − 90 s)/tf of real time: for
d = 600 s, 100% on 1m and 5m, 56.7% on 15m, 14.2% on 1h, 3.5% on 4h, 0.6% on D (simulated; a live feed gives 0%)
[atlas 02 §3.16 R10]. A margin of max(90 s, tf) never fires when tf ≥ d, which is why the margin is fixed.

### E. Data
`timenow`, `time_close`, `barstate.isrealtime`. Historical bars cannot be classified.

### F. Implementation
ARCH: `delayedLive` (display only) from M01; a delayed feed makes the price subsystem DEGRADED in realtime only and is
never a gate; `timenow` and `barstate.isrealtime` appear only in the delayed-feed display helper (lint L-TIME)
[ARCH §3.1, §6.3, §7.3, §20 A-2].

### G. Reliability — results
The detector's arithmetic was checked by simulation [atlas 02 R10]. Behaviour in Bar Replay is unverified.

### H. Failure
Gating signals on `timenow` would break the equivalence of historical and live bars (spec §26.1), which is why ARCH
made it display-only.

### I. Validation
VX-02-3 (atlas 02 §8): D and W charts, the post-close window, Bar Replay. Needs TradingView itself.

### J. APEX integration
M01 `delayedLive`, M24 alert suffix "(delayed feed)", M25 chip; **not a gate** (§13 item 3). Labelling standard
(atlas 02 §5.1): binding for M10, M25, M26, alerts and the data window; a grep of output strings for the forbidden
wording must return nothing outside comments.

### K. Sources
atlas 02 §3.16, §5.1; study x1_internals INT-6; ARCH §20 A-2; Pine v6 reference `time.md` (`timenow`) [DOC].

---

## 13. Definition conflicts (this document vs the atlas and the engine design)

The architecture governs the engine. Each row states both readings and the governing one.

| # | Topic | Atlas / study reading | Engine reading (governs) | Note |
|---|---|---|---|---|
| 1 | Intrabar delta display | atlas 02 §3.8: INCLUDE-OPTIONAL (M10, off by default), labelled tick-rule estimate; LEDGER row 117: "estimated pressure (proxy)" OPTIONAL-OFF, weight 0 | DL P9 / REG removals: not computed in v1 | E10-F2 found the recommended tick rule (61.9%) below the hourly candle (66.0%) on true BTC flow, which weakens the atlas case further |
| 2 | Post-sweep volatility factor σ_eff | atlas 02 §3.15: INCLUDE-CORE (M09 → M17/M20/M21) | not in ARCH v1; LEDGER row 75 OPTIONAL-OFF pending LIQ-E11 | the shock flag (VOL-05) is a permission, not σ_eff |
| 3 | Delayed feed | atlas 02 §3.16: "disabling cross-symbol realtime logic"; ledger 3.12 clause 4: a marker gate | ARCH §20 A-2: display and alert suffix only, never a gate | a gate would break historical/live equivalence |
| 4 | Cost gate formula | atlas 02 §3.7: "cost-dominated" when c_ATR ≥ 0.10·min(d_T, d_S); session multiplier m = 2 at opens and roll windows | ARCH §11: CRR′ = c/S (+ survival-weighted break cost) with bands 0.05/0.10; m = 1.5 in the CME 16:00-18:00 ET window only | the atlas 02 gate predates E12; KB22 §8 |
| 5 | Retail impact | atlas 16 and KB21 §4: "assumed negligible" [unverified] | no impact term in ARCH | atlas 02 R10: not assertable (NQ 1 lot 0.82 ticks by formula). No engine consequence; documentation must state both |

---

## 14. Conclusions for APEX

| Item | Decision | Module | Why |
|---|---|---|---|
| Observability statement, labelling standard, forbidden-wording lint | INCLUDE-CORE | M25, M26 | spec §3.4, Part XXVII |
| Tick grid and G | INCLUDE-CORE | M02 | needed by fill rules (KB22) |
| Spread, slippage as inputs/presets | INCLUDE-CORE | M22 | not estimable from bars (§2 G) |
| Delayed-feed flag | INCLUDE-CORE (display) | M01, M24 | §12 |
| Post-sweep σ_eff | RESEARCH-ONLY | — | strongest bar-level microstructure effect, but untested as a forecast input (LIQ-E11) |
| Same-venue aggressor test | RESEARCH-ONLY | — | VX-02-1 |
| Size-aware impact note | RESEARCH-ONLY | — | no size input; Y unknown |
| Bar delta, CVD, OFI proxy, divergence | EXCLUDE | — | §7-§8: re-expresses price; no predictive value |
| Absorption, exhaustion, stacked imbalance, footprint | EXCLUDE | — | §9: contrary or untested; L5 |
| VPIN, Kyle's λ, spread estimators, iceberg/spoof detection | EXCLUDE | — | §2, §5, §10, §3 |

---

## 15. Open questions

1. **Same-venue aggressor recovery (VX-02-1).** Do Binance's own 1-minute bars recover Binance taker flow better than
   the hourly candle? E10's cross-venue test cannot answer it.
2. **Is the post-sweep burst specific to sweeps?** Re-run B10 with an extra stratum on the sweep bar's own TR/A_{t−1};
   if the ratio collapses to ≈ 1 within strata, the burst is a large-bar effect already covered by M09.
3. **One-lot impact and realised slippage.** No execution data exists; a user's fill log is the only route (KB22 §6).
4. **Queue rules on CME.** Which order modifications keep priority was not checked against CME documentation here
   (§3 C).
5. **Footprint internals.** At which intrabar resolution TradingView builds `request.footprint()` and its profiles is
   undocumented in the mirror [atlas 08 §8 open questions].
6. **Delayed-feed behaviour in Bar Replay** (VX-02-3).
7. **Stop clustering beyond swing extremes** (as opposed to round numbers) has no direct measurement in any source the
   study found.

---

## 16. Sources

**Peer-reviewed [PR]**
- Kyle, A. S. (1985). Continuous auctions and insider trading. *Econometrica* 53(6), 1315-1335. [search-verified]
- Glosten, L. R. & Milgrom, P. R. (1985). Bid, ask and transaction prices in a specialist market with heterogeneously
  informed traders. *Journal of Financial Economics* 14(1), 71-100. doi:10.1016/0304-405X(85)90044-3. [search-verified]
- Roll, R. (1984). A simple implicit measure of the effective bid-ask spread in an efficient market. *Journal of
  Finance* 39(4), 1127-1139. [search-verified]
- Lee, C. M. C. & Ready, M. J. (1991). Inferring trade direction from intraday data. *Journal of Finance* 46(2),
  733-746. doi:10.1111/j.1540-6261.1991.tb02683.x. [publisher-verified 2026-12-17: Wiley full text read for §I, Table I
  and §IV]
- Easley, D., López de Prado, M. & O'Hara, M. (2012). Flow toxicity and liquidity in a high-frequency world. *Review of
  Financial Studies* 25(5), 1457-1493. [search-verified]
- Easley, D., López de Prado, M. & O'Hara, M. (2016). Discerning information from trade data. *Journal of Financial
  Economics* 120(2). [study-verified]
- Chakrabarty, B., Pascual, R. & Shkilko, A. (2015). *Journal of Financial Markets* 25, 52-79 (BVC vs tick rule and
  Lee-Ready). [study-verified]
- Osler, C. (2003). Currency orders and exchange rate dynamics. *Journal of Finance* 58(5), 1791-1819. [study-verified]
- Osler, C. (2005). Stop-loss orders and price cascades in currency markets. *Journal of International Money and
  Finance*. [study-verified]
- Kavajecz, K. & Odders-White, E. (2004). *Review of Financial Studies* 17(4). [study-verified, via sibling study]
- Chordia, T., Roll, R. & Subrahmanyam, A. (2005). Evidence on the speed of convergence to market efficiency.
  *Journal of Financial Economics* 76(2), 271-292 (May 2005; NYSE stocks, 1996, 1999, 2002).
  doi:10.1016/j.jfineco.2004.06.004. [publisher-verified 2026-12-17 on ScienceDirect; the 30/10/5-minute horizons were
  read in Table 2 of the accepted manuscript (eScholarship qt8wb6140g, dated June 22, 2004): per-stock regressions on
  the stock's own lagged imbalance, not market-wide]
- Andersen, T. G. & Bondarenko, O. (2014). VPIN and the flash crash. *Journal of Financial Markets* 17, 1-46.
  [search-verified 2026-12-11 by the verifier]
- Cont, R., Kukanov, A. & Stoikov, S. (2014). The price impact of order book events. *Journal of Financial
  Econometrics* 12(1), 47-88; arXiv 1011.6402. [search-verified 2026-12-11 by the verifier]
- Tóth, B., Lempérière, Y., Deremble, C., de Lataillade, J., Kockelkoren, J. & Bouchaud, J.-P. (2011). Anomalous price
  impact and the critical nature of liquidity in financial markets. *Physical Review X* 1, 021006; arXiv 1105.1694.
  [search-verified 2026-12-11 by the verifier]
- Handa, P. & Schwartz, R. (1996), *Journal of Finance* 51(5); Linnainmaa, J. (2010), *Journal of Finance* 65(4).
  [study-verified via abstracts]
- Frey, S. & Sandås, P. (2017), *Quarterly Journal of Finance* (iceberg orders attract matching market orders).
  [study-verified via study orderflow_micro L14; title not re-checked here]
- Corwin, S. & Schultz, P. (2012), *Journal of Finance* 67(2); Abdi, F. & Ranaldo, A. (2017), *Review of Financial
  Studies* 30(12). [unverified: bibliographic details as recorded by atlas 16]

**Preprints [PRE] (not peer-reviewed; status as recorded by the citing project document)**
- Bouchaud, J.-P., Farmer, J. D. & Lillo, F. (2008), arXiv 0809.0822 (published as Chapter 2, "How Markets Slowly
  Digest Changes in Supply
  and Demand", pp. 57-160 of *Handbook of Financial Markets: Dynamics and Evolution*, eds. T. Hens & K. R.
  Schenk-Hoppé, Elsevier, Handbooks in Finance, 2009; publisher-verified 2026-12-17 on the ScienceDirect table of
  contents);
  Sato, Y. & Kanazawa, K., arXiv 2411.13965; Maitrier, G. et al., arXiv 2502.16246; Muhle-Karbe, J. et al. (2026),
  arXiv 2601.23172. [paper-index]
- Dubach (2026), arXiv 2604.24366. [paper-index]
- Qin, B. & Yang, R. (2026), Polymarket-v1 database, arXiv 2606.04217. [paper-index]
- Zotikov, D. & Antonov, A. (2019), CME iceberg order detection and prediction, arXiv 1909.09495. [paper-index]
- Kim, C. & Hansen, P. R. (2026), The quarter-hour effect, arXiv 2607.09426. [study-verified, abstract]
- Kitron & Wengrowicz (2026), 15-minute reversal in Binance pairs. [study-verified, via atlas 02 §3.9; full reference
  in study orderflow_micro §6]

**Official documentation [DOC]**
- TradingView Pine Script v6 reference and user manual (local mirror): `bar_variables` (`bid`, `ask`),
  `request.footprint`, `request.security_lower_tf`, `timenow`, limitations pages. [as cited by atlas 02 and DL]
- CME Globex matching algorithms and supported algorithms (FIX tag 1142). [official, opened, via KB02]
- UK Financial Conduct Authority: final notices to five banks (Nov 2014) and Barclays (May 2015) on FX failings.
  [study-verified]
- TradingView statement on CME delayed data. [study-verified via x1_internals]

**Educational [EDU]**
- Broker footprint-chart guide used by the study for the footprint vocabulary. [via study orderflow_micro §6]

**Practitioner hypotheses [PH]** (claims tested or excluded here, never stated as fact)
- "Absorption means reversal", "exhaustion", "stacked imbalance", "delta divergence", "icebergs/walls at high-volume
  prices", "stop hunting explains every sweep".

**Project sources**
- Atlas: `02_market_microstructure.md`, `16_futures_execution.md`, `08_volume_vwap.md`.
- Experiments: E10 (`E10_volume_vwap.md`: A, B4, F2, F5, R10), E12 (`E12_tradeability.md`).
- Study: `orderflow_micro.final.md` (§0, §1.4, §1.9-§1.11, B3, B10, B11, D1), `trade_mgmt`, `x1_internals`.
- KB: 02_EXCHANGE_MECHANICS, 21_RISK_MANAGEMENT, 22_EXECUTION, 11_VOLUME_ANALYSIS.
- Engine: APEX_ARCHITECTURE §3.1, §11, §20; APEX_MATHEMATICS F-20; APEX_FEATURE_REGISTRY VOL-05, LIQ-10, removals
  table; APEX_DATA_LIMITATIONS P9, N8; EVIDENCE_LEDGER rows 75, 117.
