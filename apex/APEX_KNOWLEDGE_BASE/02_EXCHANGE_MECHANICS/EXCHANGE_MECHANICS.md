# 02 · Exchange mechanics: how trading venues match orders, how they open, close and halt, and what reaches an OHLCV bar

> **R-106 note (added 2026-12-17, Phase 3b completeness pass).** This document predates the user decision of
> 2026-12-16 recorded as ARCH §20.2 R-106: BUY/SELL is removed completely. M19 Setup Engine, M22 Risk Assessment
> and M23 Signal Engine are not built, BUILD_PLAN S13-S15 are removed, and the default chart shows the DOL target
> only. Wherever this text treats setups, signal markers, stops, costs or fills for trades, trade ledgers, risk
> panels or those three modules as engine design, read it as research and history; R-106 governs. Its measurements
> are unchanged.

APEX ∞ knowledge base, folder 02. Role: R1b, financial market scientist (exchange mechanics, price discovery, participants).
Key: `K6_exchange_discovery`.

**Governing spec:** `dev-notes/brief/APEX_INFINITY_SPEC.md`.
- Part II §2.3 lists: centralised exchanges, fragmented equity markets, OTC markets, ECNs, futures order books, continuous
  double auctions, opening and closing auctions, matching engines, trading halts, price limits, circuit breakers and
  market-data feeds. It also asks *"why volume from different providers may differ"* and *"why price data and volume data
  may represent different underlying market activity"*.
- Part XXVII prohibitions apply throughout. In particular, never fabricate order-book information.

**Companion documents:**
- `01_MARKET_FOUNDATIONS/MARKET_PARTICIPANTS_AND_INSTRUMENTS.md` **[doc 01]**
- `04_PRICE_DISCOVERY/PRICE_DISCOVERY.md` **[doc 04]**
- asset-class documents `23_FUTURES` … `27_CRYPTO` **[doc 23-27]**
- atlas `apex/MARKET_KNOWLEDGE_BASE/01_market_mechanics.md` **[atlas 01]**: sessions, roll, volume-trust table
- atlas `02_market_microstructure.md` **[atlas 02]**
- atlas `16_futures_execution.md` **[atlas 16]**: queue position and fills

This document does not repeat those. It upgrades several CME facts that atlas 01 and atlas 16 held only at search-summary
grade (matching algorithms, velocity logic, price limits) to **opened official documentation**.

**Evidence tags**

| Tag | Meaning |
|---|---|
| **[official, opened]** | An official exchange or regulator page whose text I read in full via a scraper, 2026-12-03/04. Page date given where the page shows one. |
| **[peer-reviewed, abstract]** | Journal article; abstract or publisher excerpt read, not the full paper. |
| **[search-summary]** | Only a search-engine summary was read. Treat as a lead, not a fact. |
| **[docs]** | Pine Script v6 reference mirror, page opened. |
| **[K6-…]** | My tests in `apex/validation/python/kb/K6_exchange_discovery/`. Pre-registered in `PREREG.md` (sha256 `f0db2b04…`), results in `RESULTS.md`. |
| **[atlas NN] / [doc NN]** | Project documents, each with its own sources. |
| **[unverified]** | Textbook or common knowledge not checked here. |

Evidence levels follow spec §1.3:
- **L1** observed: in the OHLCV.
- **L2** derived: a deterministic function of L1.
- **L3** objective event: an exchange or regulatory event with a published definition.
- **L4** model interpretation.
- **L5** discretionary hypothesis.

**Data used here (all local; no order-book, quote or equities data exists in the project):**
- CME futures 1m from one vendor (TopstepX API via a public repository), 2026-01-20 → 04-15: ES, NQ, YM, RTY, MES, MNQ, CL,
  GC, plus MBT (2026-02-22 → 03-27).
- Vendor 1h for ES and NQ, 2025-03-21 → 2026-04-15.
- NQ continuous 1m (back-adjusted), 2022-12 → 2025-12.
- MES and MNQ 1m from a second public repository (labelled MES_SK and MNQ_SK).
- Bitstamp BTC/USD 1m.

---

## 0. Executive summary

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | How does CME Globex decide who gets filled? | Per product, by one of nine published algorithms, identified in FIX tag 1142: A Allocation, F FIFO, T FIFO with LMM, S FIFO with top order and LMM, C Pro-Rata, K Configurable, O Threshold Pro-Rata, Q Threshold Pro-Rata with LMM, V Institutional Prioritization. Pro-rata steps are always followed by FIFO for remainders. The wiki names SOFR futures as the Allocation (pro-rata) case, with SOFR packs and bundles on FIFO. | [official, opened] CME Globex Matching Algorithms; Supported Matching Algorithms |
| 2 | Can an OHLCV indicator see the matching algorithm, the queue or the book? | No. A 1m bar has no queue, no depth and no aggressor side. Everything about queues is L4/L5 inside APEX. | Part XXVII; [K6-EM-T3(d)] NOT TESTABLE |
| 3 | What happens in a fast market on CME? | **Velocity logic.** A move of a predefined number of ticks within a predefined time pauses matching. Equity, metal, energy, treasury and FX groups go to **Pre-Open**; other products go to **Reserved**. Options auto-reserve and mass quotes are cancelled. A Market, FAK or Min-Qty order that would trigger the event is cancelled while the market stays open. Since **2026-04-05** the ETH reserved state lasts **5 s instead of 10 s**. | [official, opened] Velocity Logic (wiki, 2025-02-11); CME Globex Notice 2026-03-23 |
| 4 | What are the US equity-index futures limits? | **Overnight:** hard ±7% from the reference price (prior-day 14:59:30-15:00:00 CT VWAP). Trading continues *at* the limit. A **3.5% dynamic circuit breaker** pauses trading for 2 minutes if the market moves 3.5% within an hour. **Day session:** 7/13/20% downside levels coordinated with the stock market's market-wide circuit breakers. | [official, opened] CME price-limits article (2020-03-23) and FAQ (2020-09-22) |
| 5 | Did our data ever touch those limits? | No. The worst *measured unadjusted* overnight excursion from the prior 16:00 ET close (vendor 1h, 2025-03 → 2026-04) was **NQ −6.13%** on 2025-04-07; ES's worst was −5.41%. Before 2025-03 only back-adjusted NQ exists. Its worst day, 2024-08-05 (−6.06% adjusted), was probably about **−6.3% to −6.6% unadjusted**, 0.4-0.7 pp from the limit (R10 estimate). That makes it the closest approach, not 2025-04-07. One trailing-60-minute close range exceeded 3.5% (2026-03-23, 07:09 ET: ES 3.56%, NQ 3.59%). It was followed by **no missing minutes**, so there is no visible pause. | [K6-EM-T3(c)] P20 PASS; [R10-R4] |
| 6 | Where do auctions sit in the day? | CME: the Globex re-open after the 17:00-18:00 ET maintenance halt goes through Pre-Open, then an indicative-opening-price (IOP) auction. NYSE: opening auction at 09:30, with imbalance publication from 08:00 every second. Closing auction at 16:00, with the MOC/LOC cutoff and imbalance publication from 15:50 and D-orders frozen at 15:59:50. ES settles on the 14:59:30-15:00:00 CT VWAP. | [official, opened] CME Market and Instrument States; NYSE auctions page; CME ES settlement page |
| 7 | Does the daily CME halt show in the data? | Yes. 0 bars between 17:00 and 17:59 ET (Monday-Thursday) for ES, YM, RTY and MES. NQ has 1 and MNQ has 2: single 1-lot prints time-stamped 17:00. | [K6-EM-T3(a)] P18 FAIL (minor) |
| 8 | Are there minutes with no bar? | ES and NQ: **0.000% of RTH minutes and 0.005% of ETH minutes** once two exchange holidays are excluded. With the holidays included, 2.4% of RTH minutes are missing, so a session calendar is mandatory. YM ETH 0.7%, RTY ETH 1.6%, CL ETH 2.0%, **MBT ETH 12.6%**. A 60-bar window on MBT is not 60 minutes. | [K6-EM-T3(b)] P19 FAIL as registered; post-hoc ex-holiday |
| 9 | Why does volume differ between providers? | Mechanisms, each documented below: block, EFRP and off-book trades in or out; spread and implied legs; EOD vs intraday feeds; consolidated vs single venue (equities); time stamping and bar alignment; corrections; tick-count vs contract volume; delayed or partial feeds. **Our "second vendor" turned out to be byte-identical to the first** (OHLCV 100% equal on 29,427 and 40,965 matched minutes). The project therefore cannot measure cross-provider disagreement yet. | [K6-EM-T1] P15 FAIL (premise false); [docs] Pine "Data feeds" |
| 10 | Is a vendor's 1h volume the sum of its 1m volumes? | Yes, for this vendor. ES and NQ: Σ1m/1h within 1% in 100% of full hours, exact in 99.86%. YM, RTY and CL ≥ 99.9%. | [K6-EM-T2] P17 PASS |
| 11 | What does TradingView say about its own feeds? | Intraday historical, EOD, realtime (possibly delayed) and extended-hours feeds are distinct. **EOD volume can include block and OTC trades that intraday volume lacks.** This is common in stocks and almost nonexistent in crypto. Historical and realtime bars come from different feeds and can be revised. TradingView calls revisions an "unavoidable" form of repainting. | [docs] other_timeframes_and_data.md "Data feeds"; repainting.md |
| 12 | What should APEX do with this? | INCLUDE-CORE: session and halt calendar; bar-gap awareness (clock-time windows, not bar counts); a volume-provenance flag (intraday vs daily feed; `syminfo.volumetype` where populated, which the docs say is mostly crypto). INCLUDE-OPTIONAL: limit-proximity abstention, auction-open tag, `ADMIN_LIMIT` tag. EXCLUDE: any claim about queue, matching, velocity events, blocks or participants from OHLCV. | §8 register |

---

## 1. Venue types: centralised exchanges, fragmented equity markets, OTC markets and ECNs

### A. Concept
A *venue* is a place where buy and sell interest meets under a set of rules. The rules cover who may participate, how
orders are prioritised, what is published and when trading stops. Spec §2.3 asks for four venue types. They differ in one
property that matters most for APEX: **how much of the traded activity for an instrument is visible in one data stream.**

### B. Foundation

| Venue type | Archetype | Price formation | What one data stream shows | Source |
|---|---|---|---|---|
| **Centralised exchange with a single order book** | CME Globex for ES/NQ/GC/CL futures | One central limit order book (CLOB) per contract; matching rules published per product | Essentially all on-book trading in that contract. Off-book block and EFRP trades are reported to the exchange separately (§5-6) | [official, opened] CME matching-algorithm and market-state wiki pages |
| **Fragmented equity market** | US stocks and ETFs | Many exchanges plus off-exchange venues (ATS or "dark pools", wholesalers, bilateral trading), linked by Regulation NMS | A single exchange's feed shows a fraction of volume. The consolidated tape (SIP) aggregates exchange quotes and all reported trades. Off-exchange trades print through FINRA trade reporting facilities (TRFs) | [search-summary] Reg NMS Rule 611 pages; Nasdaq/Cboe market-share notes |
| **OTC dealer market** | Spot FX, swaps, most bonds | Bilateral quotes from dealers; multi-dealer platforms; no single consolidated tape for spot FX | Whatever the data vendor's liquidity sources are. "Volume" on a retail FX chart is usually a tick count or one platform's volume | **[doc 24]** FOREX; [docs] `syminfo.volumetype` = "tick" |
| **ECN / electronic communication network** | Equity ECNs (historically), FX ECNs | An electronic order book run by a broker or venue, open to subscribers | That ECN's own flow only | [unverified: textbook] |

**Equity fragmentation in numbers (search-summary, not verified against primary data):**
- A Nasdaq economist reports that **November 2024 was the first month in which more US equity volume executed off-exchange
  than on**, and that it stayed above 50% into January 2025.
- Most of the rise came from non-ATS bilateral and wholesaler trading. Dark-pool share has been range-bound since 2019.
- A Cboe note put the TRF at about 45% of overall volume in April 2023.

**Order protection.**
- Rule 611 (the Order Protection Rule) requires trading centres to keep policies against trading through *protected
  quotations*: automated, round-lot quotes at each exchange's best bid and offer.
- The search results report a **June 2026 SEC proposal to rescind Rule 611 and Rule 610(e)** (file S7-2026-20). I found
  no final rule. [search-summary]

### C. Mechanism
- **Futures:** one book. Price and volume on a 1m bar of ES are the trades in that contract on Globex, as delivered by the
  vendor. The open question is only which off-book prints and which spread legs the vendor includes (§6).
- **Equities:** the "price" of AAPL at 10:31 is formed across more than a dozen exchanges and the off-exchange venues.
  - A chart's bar is either consolidated (all reported trades) or venue-specific.
  - The two can differ in high, low and volume, but rarely in close.
  - The EOD bar can contain prints (late reports, block or OTC) that intraday bars lack. [docs]
- **Spot FX:** there is no consolidated tape. Two providers' EURUSD highs can differ by pips. Their "volume" fields measure
  different things (**[doc 24]**, **[atlas 01]** volume-trust table).
- **Crypto:** each exchange is its own centralised venue, and a "market" is a set of fragmented venues with no NBBO
  (**[doc 27]**: Coinbase vs Bitstamp highs and lows differ more than closes in 11/11 years).

### D. Mathematics
- **Venue share.** s_v = V_v / Σ_u V_u.
- **One-feed volume.** A single-venue volume series V_v,t equals s_v,t · V_t. If s_v,t varies through the day (it does, for
  equities and crypto), then volume-based features computed on one venue confound **activity** with **venue share**.
  - Example: the venue's own z-score z_v,t = (ln V_v,t − μ_v)/σ_v = (ln V_t + ln s_v,t − μ_v)/σ_v.
  - It is a clean activity measure only when s_v,t is constant, so that ln s_v,t is absorbed in μ_v.
- **Futures.** On a single-book futures contract s_v ≈ 1 for on-book trading, so the confound is only the off-book share
  (blocks, EFRP) and the spread-leg treatment.

### E. Data
- No equities, ETF or options data exists in the project (SPEC_RECONCILIATION §5). Equity fragmentation is **not tested
  here**.
- What the project can show is the futures side. On a single-book contract the 1m data is internally consistent:
  - Σ1m = 1h volume in 100% of full hours [K6-EM-T2].
  - Price-volume agreement between two downloads is total [K6-EM-T1].
- Crypto cross-venue divergence is measured in **[doc 27]** (K4-T15).

### F. Implementation
- **Pine v6 feasibility:**
  - `syminfo.type` gives "stock", "futures", "forex", "crypto", "cfd", "fund", "index", "bond" and others
    [docs, chart_information.md].
    - **R10 caveat:** the reference entry (`reference/syminfo.md`) lists "stock", "fund", "dr", "right", "bond",
      "warrant", "structured", "index", "forex", "futures", "spread", "economic", "fundamental", "crypto", "spot",
      "swap", "option" and "commodity". It does **not** list "cfd", although the user-manual page does.
    - Code must therefore send unknown values to a default branch and must not assume "cfd" occurs.
  - `syminfo.volumetype` gives "base", "quote", "tick" or "n/a" [docs, reference/syminfo.md].
    - **R10 caveat**, from the same reference entry: "Only some data feed suppliers provide information qualifying
      volume. As a result, the variable will return a value on some symbols only, mostly in the crypto sector."
    - So "n/a" is the expected value for most futures, stocks and indices. It does not mean "no volume".
  - `syminfo.prefix` gives the exchange or feed prefix.
  - Together these let M01/M02 classify venue structure at load time, deterministically, with no network calls.
- A sketch (not compiled):

  ```
  venueClass = syminfo.type == "futures" ? "single_book" :
               syminfo.type == "stock" or syminfo.type == "fund" ? "fragmented" :
               syminfo.type == "forex" or syminfo.type == "cfd" ? "otc" :
               syminfo.type == "crypto" ? "venue_specific" : "other"
  volIsTicks = syminfo.volumetype == "tick"
  ```

- **Offline research form:** venue-share estimation needs consolidated plus venue data. The project has none. RESEARCH-ONLY.

### G. Reliability
- The venue taxonomy is L3: it comes from published rules.
- `syminfo.*` values are as reliable as TradingView's symbol metadata [docs]. Their correctness per symbol is
  **unverified** here: no TradingView access, per SPEC_RECONCILIATION §5.

### H. Failure
- Treating a single-venue crypto or equity chart as "the market".
- Treating FX tick volume as traded contracts.
- Comparing volume z-scores across symbols whose `volumetype` differs.
- Assuming Reg NMS order protection is permanent: it is under a 2026 rescission proposal [search-summary].

### I. Validation (pre-registered for Phase 6)
**VT-1.** On TradingView, log `syminfo.type`, `syminfo.volumetype` and `syminfo.prefix` for the target symbol list. The
prediction:
- CME futures are "futures". Their volumetype is most likely "n/a": the reference says the variable is populated
  mostly for crypto (R10 revision; the earlier prediction was "base"). **Unverified**: the docs do not list per-symbol
  values.
- FX pairs from a dealer feed are "tick" *if* the feed qualifies volume at all, otherwise "n/a" (unverified).
A mismatch is a data-limitations entry, not a code bug.

### J. APEX integration
- **M02 Instrument Normalization:** venue class and volume type. **INCLUDE-CORE**, L2.
- **M10 Volume:** volume features are down-weighted when volumetype is "tick", or when the venue class is
  "venue_specific" without a consolidated source. **INCLUDE-CORE**, L2.
  - "n/a" must **not** disable volume. It is the normal value on most non-crypto symbols (R10, §1 F caveat).
  - Use `syminfo.type` and the venue class to decide whether volume is contracts or ticks.

### K. Sources
- [official, opened] CME client-site wiki "CME Globex Matching Algorithms" (updated 2025-02-11) and "Market and Instrument
  States" (2025-02-10).
- [search-summary] Reg NMS Rule 611 (17 CFR 242.611; SEC FAQ on Rules 610/611; SEC proposal 34-105655, June 2026; SIFMA
  comment letter 2026-08-17).
- [search-summary] Nasdaq "slicing the liquidity pie" (2019) and later notes; Cboe "Off-exchange trends"; SIFMA Insights on
  off-exchange trading (2021).
- [docs] Pine v6 `syminfo.type`, `syminfo.volumetype`.

---

## 2. Matching engines: the continuous double auction, price-time priority and pro-rata

### A. Concept
During continuous trading, an exchange runs a **continuous double auction**:
- Buyers and sellers post limit orders, which rest in the book.
- An incoming order that crosses the best opposite price trades immediately at the resting order's price.
- The **matching algorithm** decides which resting orders at that price are filled, and in what proportion.

### B. Foundation

**CME Globex algorithms (tag 1142)** [official, opened, "Supported Matching Algorithms"]

| Value | Algorithm | Gist |
|---|---|---|
| F | FIFO | Price, then time priority |
| A | Allocation | Enhanced pro-rata. A **top order** (the first order that betters the market) gets priority. Pro-rata with a **2-lot minimum**: allocations are rounded down, and an allocation below 2 lots rounds to zero. Excess lots go FIFO |
| T | FIFO with LMM | Lead market makers get a percentage first, then FIFO |
| S | FIFO with Top Order and LMM | Top order first, then the LMM share, then FIFO |
| C | Pro-Rata | Allocation proportional to resting size, remainders FIFO |
| K | Configurable | Product-configured mix of steps |
| O | Threshold Pro-Rata | Pro-rata above a minimum size threshold |
| Q | Threshold Pro-Rata with LMM | As O, plus LMM |
| V | Institutional Prioritization Match Algorithm | Listed with value V. Not detailed here |

Further rules from the same official pages:
- **Pro-rata never ends an algorithm.** A FIFO step follows to allocate residuals.
- An order **loses its time priority** when its quantity is increased, its price changes or its account changes.
- If the aggressor quantity exceeds all resting quantity at a level, the resting orders are filled in time priority.
- **Implied orders have the lowest priority** in FIFO.

**Which products use which.**
- The "CME Globex Matching Algorithms" page describes **Allocation (pro-rata) as used for SOFR futures**, with SOFR packs
  and bundles matching FIFO.
- The liquid outright futures APEX targets (E-mini equity index, metals, energy) are described in **[atlas 16]** as FIFO.
  That was search-summary grade there. It is consistent with the official page's naming of SOFR as the pro-rata case, but
  I did not open a per-product table. **Verify per product** before relying on it.

### C. Mechanism
- **FIFO.** Queue position is everything. A resting limit order at a level is filled only after the volume ahead of it
  trades or cancels. This creates the **adverse-selection asymmetry** of limit orders: they fill for certain when price
  trades through and sometimes when it only touches (**[atlas 16]**, "exact-touch problem").
- **Pro-rata.** Size matters more than time. Participants inflate posted size and the book looks deeper than real intent.
  Any "displayed depth = conviction" reasoning fails doubly there (L5 at best).
- **The continuous double auction produces the trade sequence.** A 1m bar's OHLC are the first, maximum, minimum and last
  trade prices in the minute; volume is the summed trade quantity. Matching rules do not change OHLC for a given sequence
  of crossing orders. They change *who* traded, which OHLCV never shows.

### D. Mathematics
- **Pro-rata share** of an incoming quantity Q among resting sizes q_i at the level, before rounding:
  - a_i = Q · q_i / Σ_j q_j.
  - CME Allocation then floors a_i and zeroes allocations below 2.
  - The residual R = Q − Σ_i ⌊a_i⌋·1{⌊a_i⌋ ≥ 2} is allocated FIFO.
- **Dimension check:** a_i is in contracts. The ratio q_i/Σq is dimensionless.
- **Edge case (derived and checked numerically, `math_checks_resume.py` (g)):** ⌊a_i⌋ < 2 for every i iff a_i < 2 for
  every i, i.e. iff **Q · max_i q_i < 2 · Σ_j q_j**. Then every pro-rata allocation is zeroed and the FIFO step allocates
  everything: the algorithm is FIFO in disguise. Example: Q = 3 against q = (5, 5, 5) gives a = (1, 1, 1) → (0, 0, 0)
  pro-rata, 3 contracts FIFO; Q = 10 against the same queue gives (3, 3, 3) pro-rata and 1 contract FIFO.
  - Allocation's **first** step is the top-order allocation (table above), which comes before pro-rata.
  - So for small incoming orders on an Allocation product, whatever remains after any top-order allocation is matched
    by time priority. The derivation above applies to that remainder (R10 wording fix). (The 2-contract floor is the rule as summarised
  from the CME page in B; the per-product parameters were not opened.)
- **FIFO fill condition** for a resting buy at price L with Q_ahead contracts ahead:
  - fill iff the cumulative sell-aggressor volume at L ≥ Q_ahead + own size, or price trades below L.
  - Q_ahead is unobservable from OHLCV, so a fill at "touch" is undetermined (**[atlas 16]**).

### E. Data
- Nothing in OHLCV identifies the matching algorithm, the queue or the order sizes. **Not tested here. Not testable** with
  local data.
- The only related observable: the **bar's close is the last trade**. Two contracts on the same index (ES and MES) can
  therefore close at different prices inside the same minute.
  - Measured: ES/MES ρ(0) of 1m returns is 0.9916; RTH 0.9965 [K6-PD-T1].
  - The gap to 1 is the last-trade asynchrony described in **[doc 04]**.

### F. Implementation
- **Pine v6:** no access to queue or matching information.
- `request.footprint()` exists in v6, with two limits [docs]:
  - "Only accounts with Premium or Ultimate plans can use scripts that call this function" (`reference/request.md`).
  - It "categorizes volume values from lower timeframes as 'buy' (upward) or 'sell' (downward) based on intrabar price
    action" (`concepts/other_timeframes_and_data.md`).
- Its buy/sell split is therefore an **estimate of aggressor side from price direction**, not exchange aggressor data,
  and it carries no queues (L4 at best). That is covered in **[atlas 02]** and out of scope here.
- **Offline:** CME MDP 3.0 market-by-order (MBO) data would show queues. MBO is "full depth"; market-by-price (MBP) is
  10 levels of real plus 2 of implied liquidity [search-summary: CME client-site wiki MDP 3.0 pages, Databento docs]. Not
  available locally.

### G. Reliability
- The algorithm list and rules are official (L3).
- The per-product assignment (FIFO for E-minis) is not opened per product. Treat it as **official-but-indirect**.

### H. Failure
- Labelling a wick "absorption by a large resting order" or "stop run into resting liquidity". Without book data these are
  L5 narratives (Part XXVII: "A price wick does not prove absorption").
- Simulating limit fills at touch in backtests: optimistic under FIFO (**[atlas 16]**).

### I. Validation
- Not testable with local data.
- **Phase 6 (if MBO data is ever obtained):** compare the touch-fill rate of simulated passive orders against MBO queue
  reconstruction.

### J. APEX integration
- **M22 Risk Assessment / backtests:** fills at touch are counted as *not filled* unless price trades through. This is
  already in **[atlas 16]**. **INCLUDE-CORE** for backtest realism, L2.
- **Matching or queue features in Pine: EXCLUDE.** The data does not exist.

### K. Sources
- [official, opened] CME client-site wiki: "Supported Matching Algorithms"; "CME Globex Matching Algorithms" (updated
  2025-02-11); "CME Globex Matching Algorithm Steps".
- [search-summary] CME SER 8867 (Sept 2021: residual allocation in certain Treasury calendar spreads changed from
  "leveling" to FIFO).
- [search-summary] CME MDP 3.0 wiki pages ("Market by Price – Multiple Depth Book", "Market by Order Full Depth"); Databento
  GLBX.MDP3 dataset docs.

---

## 3. Market states, opening and closing auctions, and settlement windows

### A. Concept
Continuous trading is bracketed by **call auctions**:
- orders accumulate without matching;
- an indicative price is published;
- at a set moment everything crosses at the single price that maximises matched volume.

Auctions concentrate liquidity and produce reference prices: openings, closings and settlements.

### B. Foundation

**CME Globex states** [official, opened: "Market and Instrument States", wiki 2025-02-10]

| Level | States |
|---|---|
| Group | Pre-Open; Pre-Open No Cancel; Opening (IOP); Open; Pause; Close-Not Final; Close-Final; Post-Close |
| Instrument | Pre-Open/Reserved; Open; Pause; Close (Forbidden); Pre-Cross; Cross |

- **IOP.** In Pre-Open, orders can be entered and an **indicative opening price** is calculated and disseminated. At the
  open the market crosses at the IOP. Rule 573 governs the Globex opening: [search-summary] excerpt of CME Rule 573; the
  rule text itself was not opened.
- **Daily rhythm for CME equity-index futures** (**[atlas 01]**, sessions table, which has its own sources):
  - Sunday-Friday 18:00 → 17:00 ET;
  - a daily maintenance halt 17:00-18:00 ET;
  - the re-open goes through Pre-Open, then IOP.
- **ES settlement** [official, opened: CME wiki "E-Mini S&P 500 Futures" settlement procedure; page update stamp "Oct 26"]:
  - The lead month settles at the **VWAP of Globex trades 14:59:30-15:00:00 CT**, rounded to 0.25.
  - If there is no trade, the bid/ask midpoint is used. If there is no two-sided market, a carry formula is used:
    Index + (days/365 · r · Index), where r is a normalised rate net of expected dividends.
  - MES and NES (E-Nano S&P 500) settle equal to ES, each rounded to its nearest tradable tick. R10 re-opened the page
    to check this; an earlier wording had garbled NES.
  - The second month settles via the spread VWAP.
  - **Final settlement** is the **Special Opening Quotation (SOQ)** of the index on the third Friday.
  - BTIC settles on the 14:15-14:45 CT VWAP.
- **NYSE auctions** [official, opened: nyse.com/trade/auctions]:
  - **Opening:** order-entry gateways open 06:30. Imbalance information is published from 08:00, every second. The
    auction is at 09:30.
  - **Closing:** the cutoff for MOC/LOC entry is 15:50, when closing imbalance publication starts. D-orders are frozen at
    15:59:50. The auction is at 16:00.
  - Imbalance messages carry the indicative match price, total and market imbalance, paired quantity and reference price.
  - NYSE Arca, American and Texas run early open auctions, a 09:29:55 freeze and a closing auction within collars.

### C. Mechanism
- An auction **trades the accumulated imbalance at one price**. The bar that contains it often shows a jump in volume and a
  price set by the cross, not by continuous trading.
- On CME the Sunday/daily re-open bar's **open is an auction price**. The "gap" from the prior 17:00 close to the 18:00
  open is a call-auction outcome, not a continuous move.
- For a stock, the official close is the closing-auction price. Many vendors' daily close equals it.
- **Settlement (ES):** the official settlement is a 30-second VWAP, not the last trade. "Prior day's close" on a vendor's
  daily bar may differ from the exchange settlement used for price limits and margining. In our data this was not testable:
  no settlement series.

### D. Mathematics
- **Call-auction clearing price:** p* = argmax_p min(D(p), S(p)), where D(p) is the cumulative buy quantity at limit ≥ p
  and S(p) the cumulative sell quantity at limit ≤ p.
  - Tie-break rules, such as minimum imbalance and closeness to a reference price, are venue-specific (NYSE "reference
    price", collars).
- **Settlement VWAP over [t0, t1]:** VWAP = Σ_i p_i q_i / Σ_i q_i over trades i in the window. It is dimensionally a price.
  - **Edge case:** no trades → fallback hierarchy, as above.
- **APEX's settlement proxy** is the close of the bar ending at 16:00 ET. The error vs the true settlement is bounded by
  the 30-second price range around 15:59:45 ET. **Not measured here** (no tick data for ES locally).

### E. Data
- **[K6-PD-T3]** The 09:30-10:00 ET slot (the US cash open) carries the **largest variance share** of all 46 half-hour
  Globex slots:
  - NQ 2023: 12.0% (bootstrap share as the largest slot: 0.98);
  - 2024: 12.4% (0.98);
  - 2025: 11.4% (1.00);
  - ES 2026: 10.9% (0.92);
  - NQ 2026: 14.0% (0.99).
  - A uniform share would be 2.2%.
  - The cash-equity opening auction is the largest single discovery event for the index futures, even though the futures
    themselves trade continuously through it. Details in **[doc 04]** §4.
- **[K6-PD-T4]** The cash index's own daily "open" is a computed value, not an auction price. Components that have not
  yet opened enter it at the previous close (CME final-settlement page; the CME SOQ article calls the opening value "at
  best a misnomer").
  - Measured on one vendor's SPX daily file, 59 days: the open gap regressed on ES 16:00 → 09:30 has **slope 0.710
    [0.626, 0.767]**, R² 0.954, as registered.
  - One of those days (2026-03-16) contains the vendor's ES contract switch (about 75 bp). Without it the slope is
    **0.743 [0.701, 0.774]**, R² 0.973 (R10).
  - The close-to-close slope is 0.982 [0.928, 1.015], or 1.005 [0.991, 1.019] without the roll day.
  - This repeats [K4-T17] in doc 26 §5 on the same data. Details in **[doc 04]** §4 E(b).
- **[K6-EM-T3(a)]** The maintenance halt is visible: zero bars 17:00-17:59 ET Monday-Thursday in ES, YM, RTY and MES. NQ
  has one bar and MNQ two: 1-lot prints stamped exactly 17:00.
- The closing window 15:30-16:30 ET has the **lowest micro-contract share** of the day:
  - MES/ES 4.7-4.9% of notional vs 14% overnight;
  - MNQ/NQ 18.7-19.0% vs 32%.
  - E-mini (large-multiplier) notional dominates most around the cash close and settlement [K6-PA-T1, **[doc 01]** §14]. Whether that is a volume rise in the E-mini or a fall in the micro is not decomposed here.
  - Who that is, is L5.

### F. Implementation
- **Pine v6:** the cash-open slot and the settlement window are clock windows. Use
  `time(timeframe.period, "0930-1000", "America/New_York")` and `time(timeframe.period, "1559-1600", "America/New_York")`.
- Never key them off the chart or user time zone (spec §14).
- The first bar after a session break is detectable as `session.isfirstbar` [docs]. Its open should be tagged "auction open"
  in M11 and M12.
  - **R10 caveat** [docs, `reference/session.md`]: "If extended session information is used, only returns `true` on the
    first bar of the pre-market bars."
  - On a stock chart with extended hours, the 09:30 opening-auction bar is therefore `session.isfirstbar_regular`, not
    `session.isfirstbar`.
  - For CME futures, the Globex re-open bar is the session's first bar.
- **Offline:** settlement-proxy error needs tick data. RESEARCH-ONLY.

### G. Reliability
- State names, auction times and the settlement method are L3 [official, opened].
- The 09:30 variance-share result is L2, tested out of sample by year [K6-PD-T3].

### H. Failure
- Treating the 18:00 ET re-open gap as a "liquidity void" to be filled. It is an auction outcome; whether it is filled is
  an empirical question for M06/M17.
- Using the vendor's daily close as the settlement (limits, margin) without a tolerance.

### I. Validation (Phase 6)
**VT-2.** On TradingView ES1!, compare the 1D close with the 15:59 ET 1m close and, where available, the published
settlement.
- Run it with both `settlement_as_close.on` and `.off` in `ticker.modify()`. The docs say this parameter "Specifies whether
  a futures symbol's `close` value represents the actual closing price or the settlement price on "1D" and higher
  timeframes" [docs, `reference/ticker.md`].
- Whether TradingView's settlement value equals the CME settlement is **unverified**. Prediction: |1D close − settlement| ≤ 2 ticks on ≥ 95% of days. **Unverified**; it depends on the daily feed
definition.

### J. APEX integration
- **M12 Session:** cash-open and settlement windows as clock windows. **INCLUDE-CORE**, L3 plus L2.
- **M11 Auction:** the "auction open" flag on the first bar after a break. **INCLUDE-OPTIONAL**, L3.
- **M09 Volatility:** the time-of-day variance profile peaks 09:30-10:00 ET. **INCLUDE-CORE**, L2 [K6-PD-T3].

### K. Sources
- [official, opened] CME wiki "Market and Instrument States" (2025-02-10); CME wiki "E-Mini S&P 500 Futures" (settlement
  procedure); NYSE "Auctions" page (opening/closing process, imbalance fields, collars).
- [search-summary] CME Rule 573 excerpt; CME "Indicative Opening Price overview"; CME "Understanding the Special Opening
  Quotation".

---

## 4. Halts, price limits and circuit breakers

### A. Concept
Exchanges stop or constrain trading when prices move too far or too fast:
- **velocity pauses** for sub-second spikes;
- **price banding** that rejects orders far from the market;
- **dynamic circuit breakers** for moves within a rolling window;
- **daily price limits** relative to a reference price;
- **market-wide circuit breakers** coordinated with cash equities;
- **single-stock bands** (LULD).

For APEX they matter in three ways. Near a limit, the price distribution is truncated. A pause creates a gap of missing
bars. And at a limit, "support" or "resistance" is administrative, not market-made.

### B. Foundation

**4.1 CME velocity logic** [official, opened: wiki "Velocity Logic", updated 2025-02-11; CME educational video page 2015]
- It detects a market move of a predefined number of ticks up or down within a predefined time.
- When a lead-month future triggers:
  - if it belongs to an **equities, metals, energy, treasury or FX group**, the **whole group goes to Pre-Open**;
  - otherwise the instrument goes to **Reserved**.
- Options in the related markets auto-reserve, and resting mass quotes are cancelled.
- During the reserved period, orders can be entered, modified and cancelled; mass quotes are rejected.
- The market re-opens with an IOP check, iterating if needed.
- A **Market, Fill-and-Kill or Minimum-Quantity order that would trigger velocity logic is cancelled**, and the market
  stays open.
- **Change in force since 2026-04-05** [official, opened: CME Globex Notice 2026-03-23]:
  - "the Reserved State duration triggered by a Velocity Logic event will be reduced from 10 seconds to five seconds
    during Extended Trading Hours (ETH). This change applies to all products with Velocity Logic enabled."
  - The same notice disables velocity logic during the daily and final settlement windows for NYMEX/COMEX energy and metal
    futures. A dynamic-circuit-breaker halt during the settlement window stays at 5 seconds.

**4.2 Dynamic circuit breakers (DCB) and price limits, US equity-index futures**

[official, opened: CME "Understanding Price Limits and Circuit Breakers", 2020-03-23]
- "CME Group U.S. Equity futures have 7% price limits overnight and remain open for trading at that limit."
- "Dynamic Circuit Breakers will be in effect with a width of 3.5%. If a contract market moves beyond +/- 3.5% within an
  hour during the overnight session, trading will be paused for two minutes."
- Daytime trading follows market-wide circuit breakers.

[official, opened: CME "US-Based Equity Index Futures Price Limits FAQ", 2020-09-22, as read 2026-12-03]
- **Reference price:** the prior day's VWAP of the lead month, 14:59:30-15:00:00 CT.
- **08:30-14:25 CT:** downside levels at 7%, 13% and 20%, with the coordination procedure described in the FAQ.
- **14:25-15:00 CT:** only the 20% level applies.
- **15:00-16:00 CT:** +7%, and the higher (less negative) of −7% or the −20% level, plus the 3.5% DCB.
- **17:00-08:30 CT (overnight):** hard ±7%, plus the 3.5% DCB.
- A market-wide halt under **NYSE Rule 7.12** triggers a coordinated futures halt.
- Equity options go to pre-open when the futures are limit bid or offered at the overnight 7%. The Global Command Center
  reviews conditions at intervals stated in the FAQ (10 minutes, as read).
- Re-opening timings after a coordinated halt are in the FAQ. **Verify against current Rule 589** before coding them; the
  rule text itself was not opened.

**Other asset classes.** CME applies DCBs and price limits to other product groups with product-specific widths
[search-summary]. Widths are not restated here because I did not open a current table.

**4.3 Cash equities** [official, opened: SEC investor bulletin "New Measures to Address Market Volatility", page modified
2013-04-09; rules may have changed since]
- **Limit Up-Limit Down (LULD):** bands of 5%, 10% or 20%, or the lesser of $0.15 or 75%, depending on tier and price,
  around the **average price of the prior 5 minutes**.
  - Bands are doubled at the open and close windows.
  - A stock that cannot trade inside the band enters a **15-second limit state**, then a **5-minute trading pause**.
  - Phased in from 2013-04-08 and 2013-10-08 (per the bulletin).
- **Market-wide circuit breakers (MWCB):** 7%, 13% and 20% declines of the **S&P 500** from the prior close.
  - Levels 1 and 2 before 15:25 halt trading for **15 minutes**. Level 3 halts trading for the rest of the day.
  - They were formerly 10/20/30% on the DJIA.
  - Effective date: the SEC bulletin says "implemented on February 4, 2013", but Nasdaq Trader's MWCB page says the
    revised rule "was implemented Monday, April 8, 2013" [official, search excerpts, checked by R10]. The later date
    appears to be the actual one.

**4.4 Price banding / protection ranges.** CME rejects orders priced outside a band around the last price (protection
functionality) [search-summary; atlas 01 lists "Globex protection ranges" as unverified]. Band widths are not opened here.

### C. Mechanism
- **A pause ends in an auction.** After velocity logic or a DCB, the instrument re-opens through Pre-Open and IOP. In OHLCV:
  - a pause shorter than a minute (5-10 s reserved state) is **invisible**;
  - a 2-minute DCB pause should produce **≥ 2 consecutive missing 1m bars** in an otherwise active market, followed by a
    re-open bar whose open is an auction price.
- **At a hard limit (overnight ±7%) trading continues at the limit price**, not beyond it. The OHLC then shows a "floor" or
  "ceiling" that is administrative. Range, ATR and swing measures are truncated. Every high and low at the limit is a rule
  artefact, not a liquidity level.
- **Market-wide halts** stop equity trading. Futures are halted in coordination, so cross-market features (ES vs SPX basis)
  are undefined during halts.

### D. Mathematics
- **Limit proximity** for the overnight session, against the reference R (prior settlement):
  - d_up = (L_up − P)/P, with L_up = R(1+0.07);
  - d_dn = (P − L_dn)/P, with L_dn = R(1−0.07).
  - Dimensionless; both ∈ (−∞, 0.07·R/P].
  - **Edge case:** the reference is unknown at the Sunday open before the first settlement is available to Pine. Use the
    prior Friday's 16:00 ET close as a proxy.
- **DCB proximity:** m_60 = max_{s ∈ (t−60 min, t]} |ln P_t − ln P_s|. A trigger requires m_60 ≥ ln(1.035) ≈ 0.0344.
  - The exact CME reference for the "within an hour" window was not opened.
  - m_60 is therefore a **proxy**. A close-range version, ln(max/min) over the window, is an upper bound.
- **Censoring.** If an L_dn floor binds, the observed overnight low is min(true latent low, L_dn). Range estimators
  (Parkinson etc., **[atlas 09]**) are biased downward on such days.

### E. Data — [K6-EM-T3(c)]

Overnight excursions vs the prior 16:00 ET close (the proxy reference):

| Series | Days | Worst down | Day | Worst up | Day | Days ≥ 5% | Days reaching 7% |
|---|---|---|---|---|---|---|---|
| NQ vendor 1h (unadjusted), 2025-03 → 2026-04 | 265 | **−6.13%** | 2025-04-07 | +4.25% | 2025-05-12 | 1 | **0** |
| ES vendor 1h (unadjusted) | 265 | −5.41% | 2025-04-07 | +3.31% | 2025-05-12 | 1 | **0** |
| NQ continuous 1m (back-adjusted), 2023 → 2025-12 | 735 | −6.06%* | 2024-08-05 | +4.10%* | 2025-05-12 | 3 (2024-08-05, 2025-01-27, 2025-04-07) | **0** |
| NQ 1m with the measured −708.5-point offset (valid only for the 2025-03 → 06 contract period) | 735 | −6.28% on 2024-08-05 (a lower bound on that day's unadjusted move; see below); −6.13% on 2025-04-07 | 2024-08-05 | +4.25% | 2025-05-12 | 3 | **0** |

\* Back-adjusted levels understate percentage moves by roughly the adjustment/price ratio. The offset version of
2025-04-07 matches the unadjusted vendor 1h to two decimals (−6.13%), which cross-validates the two series.

- **P20** (no ETH day reaches ±7%): **PASS**. The overnight limit never bound in 2023 → 2026-04, including the April 2025
  tariff shock.
- **Closest approach (R10 correction).** The earlier text said 0.9 pp, on 2025-04-07 (−6.13%), but that compared an
  unadjusted 2025 value with *adjusted* 2023-24 values.
  - The NQ back-adjustment is additive, so it understates % moves.
  - 2024-08-05 is −6.06% on adjusted levels (reference 19,995.25, ETH low 18,784).
  - Unadjusted, it is −6.28% with the 708.5-point offset measured for 2025-03..06. This value was already in the author's
    `em_tests.json` (`NQL_offset_-708.5.max_dn_day`) but was not reported. With the three further rolls between
    2024-08 and 2025-03 (each 150-270 points), the offset is about 1,160-1,520, which gives −6.43% to −6.56%.
  - So the closest approach was most likely **2024-08-05, about 0.4-0.6 pp from the limit**. This is an estimate: the
    project has no unadjusted NQ before 2025-03.
  - Reaching −7% would need an offset of about 2,690 points, which is implausible, so P20 still passes.
- **Roll Mondays (R10).** The vendor 1h series switch contract at the Sunday 18:00 ET open. Excursions measured from
  Friday's 16:00 close (the old contract) therefore include the roll step.
  - Up-excursions on roll Mondays: ES +1.18 / +1.09 / +1.42 / +1.77%; NQ +1.21 / +1.33 / +1.72 / +2.07%.
  - About 0.75-1.05 pp of each is the step: 49.6-58.7 ES points, 229-270 NQ points.
  - The step does not affect the table's extremes, since none of them is a roll day. Any future limit-proximity
    statistic must still subtract the step or exclude roll days (doc 04 §4 H).
- **Trailing-60-minute close range ≥ 3.5% in ETH.**
  - NQ 1m 2023-2025: **none**. The largest was 2.90% (3.02% with the offset), on 2025-04-04 06:57 ET.
  - ES and NQ 1m 2026: one window each, on 2026-03-23, first crossing 07:09 ET: ES 3.56%, NQ 3.59%. **No missing minute in
    the next 10.**
  - Reading: either no DCB fired (the close range is an upper bound on the directional move from the DCB reference, which
    I could not open), or the pause was shorter than the data can show. **Not identifiable.**
- **Velocity-logic events:** NOT TESTABLE in 1m OHLCV. The reserved state is 5-10 s.

### F. Implementation
- **Pine v6 limit-proximity flag (sketch, not compiled):**

  ```
  ref = request.security(syminfo.tickerid, "1D", close[1], lookahead = barmerge.lookahead_on)  // prior daily close (proxy)
  dnRoom = (close - ref * 0.93) / close
  nearLimit = syminfo.type == "futures" and dnRoom < 0.01
  ```

  `close[1]` with `lookahead_on` on the daily series is the documented non-repainting idiom for the previous day's value
  [docs, repainting.md]. It must be checked by the M01/M26 repaint audit.
  - Caveat: for futures, the vendor's daily close is not the CME settlement (VWAP) (§3).
    - Pine can request a settlement-based daily close with
      `ticker.modify(syminfo.tickerid, settlement_as_close = settlement_as_close.on)` [docs, `reference/ticker.md`].
    - Whether that value equals the CME settlement is unverified (VT-2).
    - Either way, on a roll day `close[1]` of a continuous contract belongs to the old contract.
- **Bar-gap detection for pauses:** `gapMin = (time - time[1]) / 60000 - timeframe.in_seconds() / 60`. A gap of ≥ 2
  minutes inside session hours, right after a large m_60, is a *candidate* pause. It is an L4 label, never L3.
- **Offline:** CME MDP 3.0 security-status messages (tag 35=f) would identify pauses exactly [official, opened: velocity
  page]. Not available locally.

### G. Reliability
- Limit and DCB rules: L3, from official pages dated 2020. The 2026 notice confirms velocity logic is current; the
  FAQ-level limit details were **not re-verified against the current Rule 589** text.
- The overnight-excursion table is L2 (proxy reference).

### H. Failure
- **Unmodelled censoring.** A 7%-limit day would produce a "perfect" horizontal low, which DOL logic would rank as an equal
  low / liquidity pool. APEX must label prices at L_dn ± 1 tick as `ADMIN_LIMIT`, not as liquidity.
- **Pine rule drift.** CME changed the reserved-state duration in April 2026. Hard-coding exchange parameters in Pine
  ages badly. Make them inputs with dated defaults.

### I. Validation (pre-registered for Phase 6)
- **VT-3.** On every future limit-touch day in the out-of-sample period, the `nearLimit` flag must be true on the bars
  within 1% of L_dn.
- **VT-4.** If tick or security-status data becomes available, measure the false-positive rate of the bar-gap
  "candidate pause" label.

### J. APEX integration
- **M22 Risk Assessment:** a limit-proximity state forces **abstention** (spec §19: abstention as a first-class output)
  within 1% of a hard limit. **INCLUDE-OPTIONAL**, L3 rule plus L2 proxy. It never fired in 2023-2026 data.
- **M01 Data Integrity:** the `ADMIN_LIMIT` price tag and the candidate-pause bar-gap label. **INCLUDE-OPTIONAL**, L4.
- **Velocity or DCB event detection from OHLCV: EXCLUDE.** Not observable.

### K. Sources
- [official, opened] CME client-site wiki "Velocity Logic" (2025-02-11).
- [official, opened] CME "Understanding Velocity Logic" (education video page, 2015).
- [official, opened] CME Globex Notice, 2026-03-23 (sections "Velocity Logic Reserved State Update – April 5" and "Market
  Integrity Control Changes for NYMEX and COMEX Energy and Metal Futures – April 5").
- [official, opened] CME "Understanding Price Limits and Circuit Breakers" (2020-03-23); CME "US-Based Equity Index
  Futures Price Limits FAQ" (2020-09-22).
- [official, opened] SEC investor bulletin on LULD and MWCB (modified 2013-04-09).
- [search-summary] CME dynamic-circuit-breaker FAQ page; Investor.gov "stock market circuit breakers"; CQG, Databento and
  tastytrade velocity-logic explainers.

---

## 5. Market-data feeds: what a bar is built from

### A. Concept
An OHLCV bar is a **summary of a trade stream** produced by a data pipeline:
exchange → feed (incremental messages) → vendor aggregation → chart.

Each stage makes choices:
- which trades count (on-book, block, spread legs, corrections);
- how time is stamped (exchange matching time vs receipt time; bar open vs bar close labelling);
- what a "minute with no trade" becomes (no bar, or a flat bar).

### B. Foundation
- **CME MDP 3.0** [search-summary: CME wiki MDP pages, Databento docs]:
  - incremental refresh messages (MsgType X) maintain market-by-price books of up to 10 levels of real plus 2 levels of
    implied liquidity, and a market-by-order full-depth book;
  - trade summaries, security status (35=f) and settlement messages travel on the same channels.
- **Pine "Data feeds"** [docs, other_timeframes_and_data.md, "Data feeds" section, opened] distinguishes:
  - intraday historical data;
  - end-of-day (EOD) data. The docs say "some trades (block trades, OTC trades, etc.) may only be available at the *end*
    of the trading day". They add that EOD-intraday volume differences "are almost nonexistent for instruments such as
    cryptocurrencies, but they are commonplace in stocks".
  - EOD feeds "do not contain information from *extended hours*". "Slight price discrepancies may also occur between EOD
    and intraday feeds". These quotations were made verbatim by R10; earlier versions paraphrased inside quotation marks.
  - realtime data, possibly delayed;
  - extended-hours data.
  - Historical and realtime bars come from different feeds, and brokers or exchanges may revise realtime bars.
- **Pine "Repainting"** [docs, repainting.md, opened]: "Revisions of the data feed from a provider and variations in the
  starting bar of the chart's history can cause repainting behavior that may be unavoidable in a script."
- **Blocks and EFRPs** [search-summary: CME block-trade FAQ, CME EFRP guide for equity index products, Cboe CFE notes]:
  - block trades are privately negotiated and executed apart from the CLOB;
  - an EFRP's futures leg is reported to the exchange and cleared, while its cash leg is not;
  - CME publishes EFRP volume daily by instrument;
  - Cboe's statistics show block and EFRP volume in separate columns. Whether a vendor's daily volume includes them is
    **feed-specific and unverified**.

### C. Mechanism
- **Bar construction from trades:** O = first trade price in [t, t+Δ); H = max; L = min; C = last; V = Σ quantity.
  - A minute with no trade usually has **no bar** (TradingView and our vendor).
  - Bars are labelled by their **open time**: our loader convention, which is also Pine's `time`.
- **Two feeds, two histories.** When the realtime bar closes, the historical feed later supplies its "official" version.
  Volume can change if late prints or corrections arrive. A script that stored the realtime value sees a different
  history after reload. This is the data-revision form of repainting, and it cannot be fixed in code.
- **Spread and implied trades.** A calendar-spread trade generates leg prints in each outright. Whether the vendor counts
  them in the outright's volume, and how implied matches are printed, is a feed decision. **Unverified** for TradingView.

### D. Mathematics
- **Aggregation identity within one feed:** V_1h = Σ_{k=0..59} V_1m(t+k) and C_1h = C_1m(t+59), when all minutes come from
  the same trade set.
- **Violations** measure feed differences: r = Σ V_1m / V_1h − 1.

### E. Data
- **[K6-EM-T2]** Within the vendor, the identity holds:

  | Symbol | 1h source | Full hours | Σ1m/1h within 1% | Exact equality | 1h close = last 1m close |
  |---|---|---|---|---|---|
  | ES | vendor 1h | 1,397 | 100% | 99.86% | 100% |
  | NQ | vendor 1h | 1,393 | 100% | 99.86% | 100% |
  | YM | vendor 1h (excluded variant) | 1,185 | 100% | 99.92% | 100% |
  | RTY | vendor 1h (excluded variant) | 1,097 | 99.91% | 99.82% | 100% |
  | CL | vendor 1h | 1,183 | 99.92% | 99.92% | 100% |

- **[atlas 01]** (R4a-T6, study-verified there): on 6E, tick-derived activity counts correlate 0.864 (log) with real
  volume. A trade count is a proxy for volume, not a substitute.

### F. Implementation
- **Pine:**
  - `barstate.isconfirmed` gates every volume-derived state.
  - Do not cache realtime volumes across bars. Recompute from the history the platform provides.
  - `syminfo.volumetype` identifies tick volume *where the feed qualifies volume at all*. The docs say this is mostly
    crypto, so "n/a" is common and uninformative (§1 F).
  - Daily-bar volume via `request.security(…, "1D", volume)` may come from the EOD feed and may include block or OTC
    volume [docs]. Never mix it with sums of intraday volume in one ratio.
- **Offline:** the loader already checks vendor consistency (`apexdata.vendor_consistency`, `cross_checks`).

### G. Reliability
- The within-vendor identity is L2-verified (above).
- Cross-feed behaviour on TradingView is [docs] at statement level and **unverified** in numbers.

### H. Failure
- Ratios of daily volume (EOD feed) to summed intraday volume. They differ by construction for stocks [docs].
- "Volume at the realtime bar" alerts that later disagree with the history.
- Treating a missing minute as a zero-volume minute: no bar ≠ a bar with V = 0.

### I. Validation (Phase 6)
**VT-5.** On TradingView ES1! and SPY:
- compare `request.security("1D", volume)` with the summed RTH and ETH 1m volume per day;
- prediction: ES ratio within ±2%; SPY ratio > 1 on most days (EOD includes off-session and off-exchange prints).
- **Unverified.**

### J. APEX integration
- **M01 Data Integrity:** a feed-provenance tag per volume feature (intraday vs daily, `volumetype`). **INCLUDE-CORE**, L2.
- **M10 Volume:** no cross-feed ratios. **INCLUDE-CORE** as a rule.

### K. Sources
- [docs] Pine v6 mirror: `concepts/other_timeframes_and_data.md` ("Data feeds"), `concepts/repainting.md` (historical vs
  realtime, revisions), `reference/syminfo.md` (`volumetype`), `concepts/chart_information.md`.
- [search-summary] CME MDP 3.0 wiki pages; Databento GLBX.MDP3 docs; CME "Frequently asked questions: blocks", "EFRP
  transactions for equity index products"; Cboe CFE block/ECRP note.

---

## 6. Why volume differs between providers (and what our "second vendor" turned out to be)

### A. Concept
Spec §2.3: *"Understand why volume from different providers may differ. Understand why price data and volume data may
represent different underlying market activity."*

Prices agree across providers far more often than volumes. A price is one trade. Volume is a **sum over a definition**,
and each provider defines the sum differently.

### B. Foundation: the mechanisms (each labelled with its evidence)

| # | Mechanism | Affects | Evidence |
|---|---|---|---|
| 1 | **Off-book trades** (blocks, EFRP, OTC prints) included in daily but not intraday volume | Volume (daily ≠ Σ intraday) | [docs]: EOD volume may include block or OTC trades; [search-summary] CME block and EFRP pages |
| 2 | **Consolidated vs single-venue** (equities, crypto) | Volume level and share, plus highs and lows | [search-summary] off-exchange share ≈ 45-50%+; [doc 27] K4-T15 |
| 3 | **Tick count vs traded quantity** (FX, CFDs) | Everything volume-based | [docs] `volumetype` "tick"; [atlas 01] |
| 4 | **Spread legs and implied matches** counted or not in outrights | Futures volume | [official, opened] implied orders exist and have the lowest FIFO priority; vendor treatment **unverified** |
| 5 | **Time stamping and bar labelling** (open vs close label, exchange vs receipt time, time zone) | Which minute a trade lands in | [K6-EM-T1]: best shift 0 for the two downloads; **[atlas 01]** loader time-zone checks |
| 6 | **Session definition** (RTH-only vs 23h; EOD lacks extended hours) | Daily volume | [docs] EOD has no extended hours |
| 7 | **Corrections and late prints** applied in history but not in realtime | Volume revisions | [docs] repainting: data revisions |
| 8 | **Delayed or partial feeds** (non-subscriber delay, missing venues) | Realtime bars | [docs] realtime "possibly delayed" |
| 9 | **Continuous-contract construction** (roll date, which month's volume) | Volume around rolls | **[doc 23]** §5 roll steps |
| 10 | **Bars with no trades** (no bar vs a zero bar) | Bar counts, moving windows | [K6-EM-T3(b)] |

### C. Mechanism
- Mechanisms 1, 2, 3 and 6 change the **definition** of volume.
- Mechanisms 5, 7 and 8 change **which bar** a trade belongs to, or **when** it is known.
- Mechanisms 4 and 9 change **which contract** it belongs to.
- **Price is robust to all except 2 and 5.** That is why "price and volume may represent different underlying market
  activity": the close is one trade in one book, while the volume is a provider-specific population of trades.

### D. Mathematics
- **Two providers A and B** with V_B,t = (1 + ε_t)·V_A,t. Any volume feature f = g(V) is distorted by the elasticity of g.
  - A **z-score of log volume is invariant to a constant ε** (it cancels in demeaning).
  - It is **not invariant to time-varying ε_t**. That includes session- or venue-share variation, and day-level
    block-volume inclusion.
- So relative, within-feed, log, deseasonalised volume features survive a constant provider difference. Absolute
  thresholds ("volume > 10,000") do not.

### E. Data — [K6-EM-T1], an honest negative result
- The project holds MES and MNQ 1m from a second public repository (MES_SK, MNQ_SK). The plan was to measure
  cross-provider volume disagreement.
- **Finding:** on every matched minute the two files are **identical**:
  - open, high, low, close and volume equal in **100%** of 29,427 (MES) and 40,965 (MNQ) matched minutes;
  - daily totals equal on 24 and 31 days;
  - best timestamp shift 0. A ±1-minute shift reduces close equality to 7.7% and 1.6%.
- The only difference is **coverage**:
  - the main file has **6.2% more minutes for MES** (median volume 609 contracts on those minutes), which the second file
    lacks;
  - the data lab had already recorded the same identity (`share_ohlc_equal = 1.0`, MES) and a partial-coverage last day.
- **Conclusion:** the second repository is a re-export of the same source, not an independent vendor.
  - P15 (volumes would differ) **FAILS because its premise was false**.
  - **Cross-provider volume disagreement remains untested in this project.**
  - The MES_SK/MNQ_SK replication in **[doc 04]** is therefore a *different time window*, not a *different vendor*.
- What *is* shown: within one provider, volume is internally consistent across bar intervals [K6-EM-T2].

### F. Implementation
- **Pine:**
  - compute volume features as **within-symbol, within-feed, log, time-of-day-normalised** z-scores;
  - never compare raw volume across symbols or feeds;
  - do **not** gate volume features on `syminfo.volumetype != "n/a"`. That would disable volume on most non-crypto
    symbols (R10, §1 F caveat). Gate on `volume > 0` history and the venue class instead.
- **Offline:** obtaining an independent feed (exchange settlement volumes, or a second vendor) is listed as an open issue.

### G. Reliability
- The mechanism list is L3/L4 from documentation.
- The project's own cross-vendor evidence is **nil**: the vendors are not independent.

### H. Failure
- Calibrating volume thresholds on one provider and running them on another.
- Believing two downloads "replicate" each other when they come from one source.

### I. Validation (Phase 6)
- **VT-6.** If an independent source is obtained (for example the CME daily volume report for ES), compare its daily ES
  volume with the vendor's 23h sum.
- Prediction: within ±3% on most days, larger on block-heavy days. **Unverified.**

### J. APEX integration
- **M10 Volume:** feed-invariant volume normalisation (log, within-symbol, clock-deseasonalised). **INCLUDE-CORE**, L2.
- **M01:** a volume-provenance note in the Debug view. **INCLUDE-CORE**.

### K. Sources
As §5, plus `apex/validation/data/qc/analysis.json → cross_checks.MES_SK_vs_MES` (data lab).

---

## 7. What this implies for TradingView data, item by item

| Data question | What APEX can know on TradingView | What it cannot know | Level |
|---|---|---|---|
| Is this minute part of a session? | `time(tf, session, "America/New_York")`, `session.ismarket`, `syminfo.session` [docs] | Holiday schedules, unless supplied as a calendar input | L3 |
| Was there a pause or halt? | A bar gap ≥ 2 min in active hours (candidate) | Velocity-logic and DCB events (5-120 s); their cause | L4 at best |
| Is price near a limit? | Distance to ±7% of the prior daily close (proxy), or of the settlement-based close via `settlement_as_close.on` [docs] | Whether that equals the exact CME settlement reference (a 30-s VWAP); roll-day contract mismatch | L2 proxy of L3 |
| Who traded? | Nothing | Participant type, intent, aggressor side | — (Part XXVII) |
| Book depth or queue | Nothing in OHLCV | Everything | — |
| Is volume comparable to another chart's? | Only within one symbol and feed, after log and deseasonalising | Cross-feed equality; block and EFRP inclusion | L2 / unverified |
| Will history change? | `barstate.isconfirmed` reduces exposure | Vendor revisions of historical bars ("unavoidable") [docs] | — |
| Is a 60-bar window 60 minutes? | `time - time[1]` reveals gaps | — | L1 |

The last row is important for thin markets:
- MBT ETH is missing 12.6% of minutes and RTY ETH 1.6% [K6-EM-T3(b)].
- A 60-bar ATR on MBT spans more than 60 clock minutes overnight.
- APEX's time-based features (session clocks, DOL decay, "minutes since") must use `time`, not `bar_index`.

---

## 8. APEX integration register (this document)

| Feature | Decision | Module | Evidence | Rationale |
|---|---|---|---|---|
| Session and maintenance-halt calendar (Globex 18:00-17:00 ET, 17:00-18:00 halt, holiday sessions as input) | INCLUDE-CORE | M12 Session, M01 | L3 + L1 [K6-EM-T3(a)(b)] | The halt is visible (0 bars). Two holiday sessions created 2.4% missing RTH minutes |
| Bar-gap awareness: clock time, not bar count | INCLUDE-CORE | M01, M12 | L1 [K6-EM-T3(b)] | MBT ETH missing 12.6%; RTY 1.6% |
| Volume provenance (intraday vs EOD feed; `volumetype` only where populated, never an "n/a" gate); within-feed log z-scores only | INCLUDE-CORE | M01, M10 | L2 + [docs] | Volume definitions differ by feed. The project could not measure cross-vendor differences (same-source files) |
| Cash-open and settlement windows as clock windows | INCLUDE-CORE | M12, M09 | L3 + L2 [K6-PD-T3] | The 09:30-10:00 ET slot has the largest variance share every year |
| Auction-open flag on the first bar after a break | INCLUDE-OPTIONAL | M11 Auction | L3 | The open is an IOP auction price |
| Limit-proximity abstention (±7% overnight proxy) | INCLUDE-OPTIONAL | M22 Risk, M23 Signal | L3 rule, L2 proxy [K6-EM-T3(c)] | Never bound in 2023-2026 (closest: probably 2024-08-05, about −6.3% to −6.6% unadjusted, R10 estimate). Cheap insurance against censored-range artefacts |
| `ADMIN_LIMIT` tag on prices at a hard limit | INCLUDE-OPTIONAL | M01, M04 | L3 | Prevents ranking an administrative floor as a liquidity pool |
| Candidate-pause label from bar gaps | RESEARCH-ONLY | M26 Debug | L4 | Unvalidated; the one 3.5% window showed no gap |
| Velocity-logic or DCB detection | EXCLUDE | — | not observable | Sub-minute events |
| Queue, matching-algorithm or depth features | EXCLUDE | — | not observable | Part XXVII |
| Touch-fill realism in backtests (fill only on trade-through) | INCLUDE-CORE | M22, backtests | L2 [atlas 16] | FIFO queue position is unknown |

---

## 9. Consolidated sources

**Official documentation, opened 2026-12-03/04 (text read via a page scraper; the cmegroup.com and CME wiki hosts are not
reachable by the session's plain fetcher)**
1. CME client-site wiki, "CME Globex Matching Algorithms" (updated 2025-02-11); "Supported Matching Algorithms"; "CME Globex
   Matching Algorithm Steps".
2. CME client-site wiki, "Velocity Logic" (updated 2025-02-11). CME education, "Understanding Velocity Logic" (2015).
3. CME client-site wiki, "Market and Instrument States" (2025-02-10).
4. CME client-site wiki, "E-Mini Standard and Poors 500 Futures" (settlement procedure).
5. CME Globex Notice, 2026-03-23 (velocity reserved-state change; energy/metals settlement-window controls).
6. CME, "Understanding Price Limits and Circuit Breakers" (2020-03-23).
7. CME, "US-Based Equity Index Futures Price Limits FAQ" (2020-09-22).
8. SEC investor bulletin, "New Measures to Address Market Volatility" (LULD, MWCB; modified 2013-04-09).
9. NYSE, "Auctions" (opening and closing process, imbalance publication, collars).
10. Nasdaq Trader, "Market Wide Circuit Breaker" page. Search excerpt only, read by R10 for the 2013-04-08
    implementation date.

**Pine documentation [docs]:** v6 mirror, `concepts/other_timeframes_and_data.md`, `concepts/repainting.md`,
`concepts/chart_information.md`, `reference/syminfo.md`.

**Search-summary only:**
- CME Rule 573;
- CME dynamic-circuit-breaker FAQ;
- CME MDP 3.0 wiki pages and Databento GLBX.MDP3 docs;
- CME block-trade FAQ and EFRP guide; Cboe CFE block/ECRP note;
- Reg NMS Rule 611 (eCFR 17 CFR 242.611; SEC FAQ 610-611; SEC proposal 34-105655 of June 2026; SIFMA comment letter
  2026-08-17);
- Nasdaq, Cboe and SIFMA off-exchange share notes;
- CQG, Databento and tastytrade velocity-logic explainers;
- CME SER 8867.

**Local evidence:** `apex/validation/python/kb/K6_exchange_discovery/`:
- `PREREG.md`, `RESULTS.md`;
- `em_tests.py` → `out/em_tests.json`; `em_posthoc_missing.py` (post-hoc);
- data-lab cross-checks `apex/validation/data/qc/analysis.json`.

---

## Red-team review (R10)

R10 is the independent red team; this review is dated 2026-12-10. It covered:
- completeness against the A-K template and spec §2.3;
- the sources, re-opening where possible;
- the maths;
- a re-run of the K6 EM, PD and PA scripts;
- evidence and source labels;
- Pine claims against the v6 docs mirror.

The audit code is `apex/validation/python/kb/K6_exchange_discovery/r10_redteam.py` (R4 and R1), and it is not
pre-registered.

**Verdict: pass with fixes.** Every spec §2.3 item is covered:
- exchanges and venue structure;
- matching engines;
- auctions and settlement;
- halts, price limits and circuit breakers;
- feeds;
- why volume differs.

The fixes are mostly in the Pine-feasibility claims and in one wrong "closest approach" statement.

### What R10 reproduced
- **[K6-EM-T1].** OHLCV equality is 100% on 29,427 MES and 40,965 MNQ matched minutes. The best shift is 0, and ±1
  minute gives 7.7% and 1.6% close equality. MES_SK lacks 6.2% of minutes (median volume 609.5).
- **[K6-EM-T2].** The table matches `em_tests.json` exactly: hours, the within-1% share, exact equality and close
  equality.
- **[K6-EM-T3(a)/(b)].** Halt bars are 0/1/0/0/0/2 for ES/NQ/YM/RTY/MES/MNQ.
  - Ex-holiday missing shares: ES/NQ RTH 0, ETH 0.005%; YM ETH 0.73%; RTY 1.63%; CL 1.95%; MBT 12.6%.
  - With holidays, RTH is 2.37%.
- **[K6-EM-T3(c)].**
  - Worst down: NQ 1h −6.13% and ES 1h −5.41% (2025-04-07); NQL adjusted −6.06% (2024-08-05).
  - Worst up: NQ +4.25%, ES +3.31%, NQL +4.10% (2025-05-12).
  - The ≥ 3.5% trailing-range window is on 2026-03-23 (ES 3.56%, NQ 3.59%), with 0 missing minutes in the next 10.
  - The NQL maximum range is 2.902% (3.016% with the offset).
- **PD-T3 and PD-T4 figures cited in §3 E:** see doc 04's R10 section. PD-T4 was corrected for the roll day.
- **Maths.**
  - The Allocation edge case, ⌊a_i⌋ < 2 for all i ⇔ Q·max q_i < 2Σq_j, was re-derived.
  - The examples were recomputed: Q = 3 vs (5, 5, 5) → (0, 0, 0) + 3 FIFO; Q = 10 → (3, 3, 3) + 1 FIFO.
  - The DCB threshold ln(1.035) = 0.0344 checks.
- **Sources re-opened by R10:**
  - The CME client-site wiki "E-Mini Standard and Poors 500 Futures" page (updated "Oct 26"). It confirms:
    - the 14:59:30-15:00:00 CT VWAP, rounded to 0.25;
    - the midpoint, then a carry fallback;
    - MES and NES settling equal to ES;
    - BTIC on the 14:15-14:45 CT VWAP;
    - SOQ final settlement.
  - The SEC investor bulletin, search excerpt: LULD phases from 2013-04-08 and 2013-10-08.
  - The Nasdaq Trader MWCB page, search excerpt: implemented 2013-04-08.

### Changes R10 made
1. **Closest approach to the 7% limit** (§0 row 5, §4 E, §8). It was "0.9 pp, 2025-04-07"; it is now "probably
   2024-08-05, about −6.3% to −6.6% unadjusted, 0.4-0.6 pp".
   - The author's own offset run already showed −6.28% on 2024-08-05, but the doc did not report it.
   - P20 still passes. Reaching −7% would need a roll offset of about 2,690 points.
2. **Roll Mondays** (§4 E). The vendor 1h up-excursions on roll days include the step: ES +1.09 to +1.77%, NQ +1.21 to
   +2.07%, of which 0.75-1.05 pp is the step. The step leaves this table's extremes unaffected, but future
   cross-day statistics must handle it.
3. **`syminfo.volumetype`** (§0, §1 F, §1 I VT-1, §1 J, §5 F, §6 F, §8).
   - The reference says it returns a value "on some symbols only, mostly in the crypto sector".
   - The earlier gate "require `volumetype != "n/a"` for any volume feature" would have disabled volume on CME futures
     and stocks. It was removed.
   - The VT-1 prediction for CME futures was changed from "base" to most likely "n/a".
4. **`syminfo.type` "cfd"** (§1 F). The docs mirror is inconsistent: the user manual lists it and the reference entry
   does not. Code needs a default branch.
5. **`request.footprint()`** (§2 F). It needs a Premium or Ultimate plan. Its buy/sell split is "based on intrabar
   price action", which is an estimate, not exchange aggressor data.
6. **`session.isfirstbar`** (§3 F). With extended hours it marks the first *pre-market* bar, so the stock 09:30 auction
   bar is `session.isfirstbar_regular`.
7. **`settlement_as_close`** (§3 I VT-2, §4 F, §7). Pine can request a settlement-based 1D close via `ticker.modify`.
   Whether it equals the CME settlement is unverified.
8. **NES** (§3 B). "NIKKEI-type relatives" was wrong. NES is the E-Nano S&P 500, as the re-opened page shows. The
   no-trade fallback wording now follows the page.
9. **MWCB date** (§4 B). "Revised 2013-02-04" was replaced: the bulletin says 2013-02-04, Nasdaq Trader says it was
   implemented 2013-04-08, and the later date appears to be the actual one.
10. **Data-feeds quotations** (§5 B). These were paraphrases inside quotation marks. They are now verbatim from
    `concepts/other_timeframes_and_data.md` and `concepts/repainting.md`.
11. **Allocation wording** (§2 D). The top-order step precedes pro-rata. Only the remainder after any top-order fill
    is "FIFO in disguise".
12. **PD-T4 figures in §3 E** now include the roll-free values.

### Residual concerns
- **Not re-opened by R10; they rest on the author's scrape:**
  - the 2026-03-23 CME Globex notice (5 s ETH reserved state);
  - the price-limits FAQ wording for 15:00-16:00 CT;
  - the velocity-logic wiki page;
  - the matching-algorithm wiki pages;
  - the NYSE auction times.
- **Rule 589** was not opened by the author or by R10. The FAQ details date from 2020.
- **The 2024-08-05 unadjusted estimate** depends on an assumed offset of 1,160-1,520 points, from three rolls of
  150-270 points each. The project has no unadjusted NQ before 2025-03.
- **Cross-provider volume disagreement** is still untested: EM-T1's second source is the same vendor.
- **No `syminfo.*` value has been observed on TradingView** (VT-1). The volumetype and cfd caveats come from
  documentation only.
- **The `nearLimit` sketch** uses `close[1]` of a continuous contract. On roll days that is the old contract's close.
  The Pine implementation must handle this; nothing was compiled.
