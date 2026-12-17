# 27 · Crypto: Spot, Perpetual Swaps and Regulated Futures — 24/7 Clocks, Venue Fragmentation, Funding, Basis and APEX Adaptation

> **R-106 note (added 2026-12-17, Phase 3b completeness pass).** This document predates the user decision of
> 2026-12-16 recorded as ARCH §20.2 R-106: BUY/SELL is removed completely. M19 Setup Engine, M22 Risk Assessment
> and M23 Signal Engine are not built, BUILD_PLAN S13-S15 are removed, and the default chart shows the DOL target
> only. Wherever this text treats setups, signal markers, stops, costs or fills for trades, trade ledgers, risk
> panels or those three modules as engine design, read it as research and history; R-106 governs. Its measurements
> are unchanged.

APEX ∞ knowledge base, folder 27. Role: R4a asset-class specialist. Key: `K4_asset_classes`.
Governing spec: `dev-notes/brief/APEX_INFINITY_SPEC.md` Part II §2.1 (cryptocurrency spot markets, cryptocurrency
perpetual futures; funding, basis, carry, settlement, margin, leverage, sessions), §2.3 (why volume from different
providers differs), Part XVI §24 ("Cryptocurrency"), Part XXI §29 (missing volume, volume spike, weekend gap, holiday,
asset-class tests).

Read with `23_FUTURES/FUTURES.md` (**[doc 23]**: unit system §2, timeframe law §3, normaliser test §4, tails §9) and
atlas `apex/MARKET_KNOWLEDGE_BASE/01_market_mechanics.md` (**[atlas 01]** "Crypto: 24/7 sessions, weekends and perpetual
funding", volume-trust table), atlas 17 (**[atlas 17]**: crypto cost presets, funding cost), the study
`asset_specific.final.md` (**[study: asset_specific]** F1-F7, §1.12) and `x1_positioning.final.md`
(**[study: x1_positioning]**: funding formula, funding-state test X1P-T3).

**Evidence tags** as in docs 23-26: **[K4-Tn]** tests in `apex/validation/python/kb/K4_asset_classes/` (pre-registered
in `PREREG.md` / `PREREG2.md` / `PREREG3.md`; T23 descriptive, no prediction); **[official]** official documentation
opened as a search excerpt on 2026-12-03; **[search-summary]**; **[docs]** Pine v6 reference mirror, opened; **[loader]**;
**[unverified]**. Evidence levels L1-L5 per spec §1.3.

**Crypto data available locally**
- **Bitstamp BTC/USD 1m**, 2012 → 2026-11 (one venue; through 2025-01-07 a Kaggle-derived history, from then the
  Bitstamp API via a public mirror) [loader licence note]; rebuilt to 5m-1D. 79 suspected outages listed by the loader.
- **Coinbase BTCUSD daily** (TradingView export, OHLC only), 2014-12 → 2026.
- **Binance BTCUSDT perpetual funding**, 8-hourly, 2019-09-10 → 2026-06-30 (7,457 settlements).
- **CME Micro Bitcoin (MBT) and Micro Ether (MET) 1m**, 2026-01-20 → 2026-04-15 (Globex hours; before CME's 24/7 switch).
- **Deribit DVOL** (BTC implied volatility index), daily 2021-2026.
- **Not available:** any perpetual swap OHLC, open interest, liquidations, order books, ETH spot, altcoins, stablecoin
  rates, intraday data from a second spot venue, on-chain data. Everything about those is mechanics or literature.

---

## 0. Executive summary

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | Is "24/7" one uniform clock? | No. Volatility and activity have a weekday × hour clock: weekend median \|1h return\| is 0.53-0.57× weekdays in 2023-2026 (0.86-0.99× in 2016-2019); the weekend carries **14-21%** of Bitstamp USD volume (uniform: 28.6%), the 13-21 UTC window ~50% (2024-25). | [K4-T14] P14.1 FAIL (2018-19 not < 0.85), [K4-T22] P22.1 PASS |
| 2 | Does plain ATR mis-fire on a 24/7 market? | Yes: out-of-sample "large bar" exceedance with a 90th-percentile k: Monday 16.3%, Saturday 5.5% (spread 10.9 pp). A weekday × hour clock-deseasonalised ATR cuts the weekday spread to **1.7 pp** and the hour spread from 21.7 to 5.9 pp. | [K4-T14] P14.2, P14.3 PASS |
| 3 | Is one venue's chart "the" BTC market? | For closes, nearly (Coinbase vs Bitstamp median \|ΔClose\| 0.7-2.3 bp since 2021); for **extremes, less so**: daily highs/lows differ more than closes in 11/11 years; > 100 bp on 18-36% of days in 2015-2017, 0.7-3.3% since 2018; one-venue flash prints of −23% (2017-04-15). | [K4-T15] P15.1 PASS |
| 4 | What does funding cost and how often does it spike? | Binance BTCUSDT: settlement every 8 h at 00/08/16 UTC; **35.8%** of settlements exactly +1.00 bp (the interest floor); median +1.00 bp; p99 10.6 bp; extremes ±30 bp (2020). Holding a long 24 h: median 3.0 bp, p99 31.7 bp. Simple annualised mean 1.1% (2026) to 30.6% (2021). | [K4-T8] P8.1 PASS |
| 5 | Do funding spikes predict volatility? | Not shown: the pre-registered out-of-sample test had no spikes (the distribution changed); a post-hoc causal version gave next-24h range ratio 1.13 [0.92, 1.40] (n 88). | [K4-T8] P8.2 NOT EVALUABLE |
| 6 | Is the CME-futures basis cost-of-carry? | Yes: MBT − Bitstamp converged linearly to expiry, `b/S = 0.53 bp + 5.52%·τ` (CI 5.04-6.01%, R² 0.874); 50 bp a month out → 5.7 bp in the last 24 h. | [K4-T16] P16.1, P16.2 PASS |
| 7 | Do "CME gaps" get filled more than chance? | No. Over 437 weekends (2018-2026) spot reached the CME Friday close in 78.7% of cases vs 80.3% for an equidistant mirror level (D −1.6 pp [−7.3, +4.1]); not supported in either half. CME crypto futures trade 24/7 since 2026-05-29, so the concept is also structurally ending. | [K4-T13] NOT SUPPORTED; [study: asset_specific F7] |
| 8 | Does the price grid stay fixed? | No. On Bitstamp every close is on cents, but the share on whole dollars was 4-17% before 2022, **100% in 2023-2025** and 47% in 2026: the venue's effective tick changed by up to 100×; `syminfo.mintick` only knows today's. | [K4-T23] |
| 9 | Are ATR thresholds needed? | Most of all classes: a fixed-dollar threshold's quarterly exceedance ranged 0.7-83.8% over 2016-2026 (score 40.9 pp); ATR14 1.42 pp, ATR100 1.36 pp. BTC 1h ATR ranged 2.7 $ (2016) to 559 $ (2025). | [K4-T2], [K4-T1] |

**Decisions** (§12): INCLUDE-CORE the UTC day and weekend flag, a weekday × hour volatility clock for event thresholds,
measured (not `mintick`-based) granularity, PARTIAL single-venue volume trust with unit awareness (base vs quote), outage
and zero-volume-candle flags; INCLUDE-OPTIONAL a funding-cost input, a second-venue wick confirmation, a stablecoin-quote
notice; RESEARCH-ONLY funding/premium state, CME basis, implied-vol (DVOL) context; EXCLUDE "CME gap" targets,
weekend-range bonuses, liquidation-heatmap "magnets", and fixed-dollar thresholds.

---

## 1. Spot crypto: venues, quote currencies, grids and the absence of a close

### A. Concept
A crypto spot market is an exchange-run order book in which a coin is traded against a fiat currency (USD, EUR) or a
stablecoin (USDT, USDC). Each venue is its own market: there is no consolidated tape, no official close and no session.

### B. Foundation
Atlas 01 (24/7, UTC day); exchange documentation (venue tick sizes and fee schedules vary by venue and change over time
[unverified for specific venues]); study asset_specific §1.12 (venue-specific wicks).

### C. Mechanism
- Arbitrageurs keep venues close, but they need inventory on each venue and face transfer delays and fees, so prices can
  diverge in stress and extremes (wicks) are venue-specific.
- A **stablecoin-quoted** pair (BTCUSDT) is priced in a token whose own USD value can move; BTCUSDT ≠ BTCUSD by the
  stablecoin's deviation from $1.
- Settlement is on the venue's ledger (immediate); custody/counterparty risk is venue risk (not visible on a chart).

### D. Mathematics
- Venue difference `d_X = (X_A − X_B)/X_B` for X ∈ {open, high, low, close}; for extremes, `|d_H|` and `|d_L|` measure
  venue-specific wicks.
- Stablecoin quote: `P_USDT = P_USD / s`, s = USD value of 1 USDT; a level in USDT maps to USD by s (≈ 1, but not
  identically).

### E. Data
- **[K4-T15]** Coinbase vs Bitstamp daily (UTC days, bp of the Bitstamp close):

  | Year | n | med \|dClose\| | med \|dHigh\| | med \|dLow\| | Share extremes > 100 bp |
  |---|---|---|---|---|---|
  | 2015 | 352 | 32.0 | 29.5 | 43.7 | 18.8% |
  | 2017 | 365 | 33.4 | 31.3 | 51.1 | 35.6% |
  | 2018 | 365 | 5.7 | 9.9 | 9.5 | 3.3% |
  | 2020 | 365 | 3.5 | 3.4 | 4.2 | 1.9% |
  | 2022 | 365 | 2.3 | 2.6 | 3.4 | 0.8% |
  | 2024 | 366 | 1.0 | 2.4 | 2.6 | 1.1% |
  | 2025 | 365 | 0.7 | 1.9 | 2.0 | 0.8% |

  P15.1 PASS: the pooled extreme difference exceeds the close difference in 11/11 years. Largest disagreements:
  2015-01-14 (lows $109.87 vs $152.40), **2017-04-15 (Coinbase low $900 vs Bitstamp $1,165, 2,258 bp, closes within
  46 bp)**, 2017-12-07 (highs $19,697 vs $16,616). Venue convergence improved by an order of magnitude after 2017.
- **[K4-T23]** Bitstamp grid: share of 1m closes on whole dollars 3.7-17% (2012-2021), 41% (2022), **100% (2023-2025)**,
  47% (2026); on whole cents 100% throughout.
- Venue-specific wicks in the 2025-10-10/11 liquidation cascade (ATOM ≈ −99.96% on one venue; USDe $0.65 on one venue
  vs ≈ $0.99 elsewhere) [study: asset_specific §1.12; secondary sources, facts disputed by venue].

### F. Implementation
- **Pine v6:** `syminfo.prefix` names the venue [docs: syminfo.md:148-163]; `syminfo.currency` ("USD", "USDT")
  and `syminfo.basecurrency` ("BTC") identify the pair [docs: syminfo.md:7-27]; `syminfo.type` = "crypto" (the docs also
  list "spot" and "swap" values; which crypto symbols return which is not documented [docs: syminfo.md:829-835;
  unverified]).
- Granularity: measure the grid from data (share of closes on k·mintick over 500 bars) rather than trusting
  `syminfo.mintick`, which is a single `simple` value for the whole history.
- Optional second-venue confirmation (M01): `request.security("<other venue>:BTCUSD", timeframe.period, [high, low])`
  with `[1]` + `lookahead_on` on HTF only; a pool is "swept" on the chart venue only if the other venue's extreme also
  crossed it within 0.1 ATR (user option).
- **Offline:** `t15_t16_crypto_venues.py`, `t23_descriptive_audit.py`.

### G. Reliability
Venue agreement of closes: strong since 2018; extremes: venue-specific in stress. Grid changes: a data fact of one venue.

### H. Failure
- One-venue flash crash prints (2017-04-15) treated as market-wide liquidity being taken.
- A stablecoin depeg moving a USDT-quoted chart with no change in BTC's USD price [mechanism; specific episodes
  unverified here].
- A tick-size change making old "equal highs" non-comparable with new ones.

### I. Validation
**K4-CR-X01 (venue-wick confirmation).** With 1m data from two venues (one year): share of single-venue sweeps of APEX
pools (overshoot ≥ 0.1 ATR) not matched on the second venue within the same bar; and whether unmatched sweeps differ in
the E6 lifecycle outcome. Pass for INCLUDE-CORE: unmatched share ≥ 10% and outcomes differ (CI excluding 0). NOT RUN (only
one venue intraday).
**K4-CR-X02 (grid-regime detector).** Offline on Bitstamp 1m: a 500-bar rolling share of closes on whole dollars crossing
0.9 flags the 2022 transition within 7 days, with no false switch in 2018-2021. NOT RUN (data in hand; Phase 6).

### J. APEX integration
M01: venue label + outage flags INCLUDE-CORE; second-venue confirmation INCLUDE-OPTIONAL. M02: measured grid
INCLUDE-CORE. Stablecoin-quote notice INCLUDE-OPTIONAL.

### K. Sources
[K4-T15], [K4-T23]; [study: asset_specific §1.12]; [atlas 01]; Pine docs syminfo.md [docs].

---

## 2. Perpetual swaps: funding, premium index, mark price and leverage

### A. Concept
A perpetual swap is a futures-like contract with no expiry. A periodic **funding** payment between longs and shorts
keeps its price near the spot index: when the perp trades above the index, longs pay shorts; below, shorts pay longs.
Positions are leveraged and liquidated against a **mark price** when margin runs out.

### B. Foundation (official documentation, search excerpt opened 2026-12-03)
- An exchange help-centre page (Bybit, "Introduction to Funding Rate", updated 2026-11-24): `F = clamp[(P̄ + clamp(I −
  P̄, −0.05%, +0.05%))·(8/N), cap, floor]` with interest rate **I = 0.01% per 8 h** by default, N the funding interval in
  hours, and the premium index `P = [max(0, impact bid − index) − max(0, index − impact ask)]/index`, time-weighted over
  the interval with weights rising toward settlement [official: exchange documentation].
- The same structure (Binance-style, 8-hour settlements at 00/08/16 UTC, faster intervals when capped) is documented by
  the study [study: x1_positioning §1.8] and atlas 17.
- Liquidation, mark price and auto-deleveraging rules are venue-specific [unverified here].

### C. Mechanism
- If |P̄ − I| < 0.05%, the inner clamp returns `I − P̄` and **F = I = 0.01%** exactly: a large share of settlements sits
  at exactly +1 bp. Only a sizeable premium or discount moves funding away from +1 bp.
- Funding is a carry cost (like FX swaps, doc 24 §3, or futures carry, doc 23 §6) paid only by positions open at the
  settlement instant.
- Leverage concentrates forced flows: liquidation cascades accelerate moves; their location (where stops and
  liquidation prices sit) is **not observable** from bars.

### D. Mathematics
- Cost of holding a perp across settlements k: `c_fund,bp = 10⁴·Σ_k side·F_k` (positive = cost for longs when F > 0).
- Simple annualisation at 3 settlements/day: `APR = 3·365·mean(F)`; 1 bp per 8 h = **10.95%** simple, **11.57%**
  compounded **[K4-T0]**.
- The funding-implied premium: when F ≠ I, `P̄ ≈ F` (outside the ±0.05% band) → the perp's average premium to the index.

### E. Data [K4-T8] (Binance BTCUSDT perpetual, 7,457 settlements, 2019-09-10 → 2026-06-30)
- Interval: **8.00 h on all 7,456** consecutive gaps; settlement hours UTC 00 (2,485), 08 (2,486), 16 (2,486).
- Distribution (bp per settlement): p0.1 −6.0, p1 −1.88, p5 −0.57, p25 +0.27, **p50 +1.00**, p75 +1.00, p95 +4.68,
  p99 +10.57, p99.9 +17.08. **35.8%** exactly +1.00 bp (P8.1 PASS); 14.6% negative; 14.3% above +1 bp.
- By year (mean bp; simple annualised; share exactly 1 bp; max; min):

  | Year | n | Mean bp | APR % | At 1 bp | Max | Min |
  |---|---|---|---|---|---|---|
  | 2019 | 338 | 0.68 | 7.5 | 66.9% | 7.8 | −5.2 |
  | 2020 | 1,098 | 1.57 | 17.2 | 50.5% | **30.0** | **−30.0** |
  | 2021 | 1,095 | 2.80 | **30.6** | 43.1% | 24.9 | −9.0 |
  | 2022 | 1,095 | 0.38 | 4.2 | 30.8% | 1.0 | −11.9 |
  | 2023 | 1,095 | 0.72 | 7.9 | 38.5% | 5.5 | −1.1 |
  | 2024 | 1,098 | 1.09 | 11.9 | 42.1% | 8.8 | −1.1 |
  | 2025 | 1,095 | 0.47 | 5.1 | 17.2% | 1.0 | −1.2 |
  | 2026 (H1) | 543 | 0.10 | 1.1 | 2.2% | 1.0 | −1.5 |

  The largest settlements: +30.00 bp (2020-02-12 00:00), −30.00 bp (2020-03-13 08:00, the COVID crash), +24.9 bp
  (2021-02-08). Since 2022 the maximum never exceeded 8.8 bp, and in 2025-26 funding sat mostly **below** +1 bp (perp at
  a discount often enough to lower the average): the distribution is non-stationary.
- Holding cost for a long across 24 h (3 settlements): median **3.0 bp**, p99 **31.7 bp**, worst day 51.2 bp.
- **P8.2 (spike → next-24h Bitstamp range ratio > 1.2, CI excluding 1, out-of-sample): NOT EVALUABLE** — no second-half
  settlement exceeded the first-half p99 (12.68 bp; second-half maximum 8.82 bp). Post-hoc causal variant (|F| ≥
  trailing-365-day p99): first half ratio 1.94 (n 32), second half **1.13 [0.92, 1.40]** (n 88; 82 positive spikes).

### F. Implementation
- **Pine v6:** funding is not a `syminfo` field. A premium-index symbol can be requested
  (`request.security("BINANCE:BTCUSDT_PREMIUM", …)`, naming per study x1_positioning; units must be checked on the
  platform [unverified]); one request. For costs, a user input "funding bp per 8 h" (default 1) is simpler and honest.
- Settlement instants: `hour(time, "UTC") % 8 == 0 and minute(time, "UTC") == 0` marks bars that contain a settlement
  (on intervals that divide 8 h).
- **Offline:** `t8_funding.py`.

### G. Reliability
Mechanics: official (one venue's documentation opened; Binance's own page not opened here). Distribution: one venue, one
pair, 6.8 years; non-stationary.

### H. Failure
Other venues use other caps, intervals (1 h, 4 h) and interest components; funding intervals shorten when capped
(atlas 17); a symbol's funding history is not on the chart.

### I. Validation
**K4-CR-X03 (funding-state replication)** = atlas 01's pre-registration of study X1P-T3 (funding < 0 → buy-side
liquidity first, +5.2 ± 2.1 pp above calibrated geometry, BTC 1h 2019-2025): replicate on a second venue and on ETH; pass
if the residual is > 0 with CI excluding 0 on both. NOT RUN.
**K4-CR-X04 (funding spikes, fresh data).** On 2026-07 → 2027-06 settlements: spikes defined by the trailing-365-day p99
(as in the post-hoc variant, now pre-registered); pass if the next-24h range ratio > 1.2 with block-bootstrap CI
excluding 1. NOT RUN (future data).

### J. APEX integration
M22: funding cost input INCLUDE-OPTIONAL (atlas 17 default 1 bp per 8 h on perps). Funding/premium state as a ledger
covariate: RESEARCH-ONLY (one venue; X03 pending). Funding as a directional signal on the chart: EXCLUDE until X03 passes.
Liquidation levels: §9.

### K. Sources
Exchange help-centre page on funding (Bybit, search excerpt) [official]; [study: x1_positioning §1.8, X1P-T3]; atlas 17;
[K4-T0], [K4-T8].

---

## 3. Regulated crypto futures: CME Bitcoin, Micro Bitcoin, Micro Ether and the basis

### A. Concept
CME lists cash-settled monthly bitcoin and ether futures. The futures-minus-spot basis is a carry, like an equity-index
future's (doc 23 §6), but its "rate" reflects crypto lending and demand for leveraged long exposure, not only interest.

### B. Foundation (official documentation, search excerpts opened 2026-12-03)
- Micro Bitcoin: **0.10 bitcoin**, "financially settled", settled to the **CME CF Bitcoin Reference Rate (BRR)**,
  "1/50 of the contract size" of the 5-bitcoin contract; Micro Bitcoin futures "expire the last Friday of the month and
  settle in cash to the CME CF Bitcoin Reference Rate" [official: CME product pages and education lesson].
- Bitcoin futures: **5 bitcoin** per contract, BRR-defined [official: CME].
- CME crypto futures moved to 24/7 trading on 2026-05-29 [study: asset_specific §0.7, B-corrected date; CME/trade press;
  secondary: taken from the study report, no CME notice opened in this session].
- Tick/multiplier for MBT/MET in the data: MBT tick 5 × 0.1 = $0.50; MET tick 0.5 × 0.1 = $0.05 [loader].

### C. Mechanism
Cash-and-carry (buy spot, sell futures) earns the basis; its size depends on the cost of funding spot and on demand for
leveraged longs. At expiry the futures settles to the BRR (an aggregate of constituent spot venues), so the basis to any
single venue converges to near zero, not exactly zero.

### D. Mathematics
`b_t/S_t = α + c·τ_t + ε_t`, τ in years to expiry; c = implied annual carry (doc 23 §6).

### E. Data
- **[K4-T16]** MBT − Bitstamp, same 1h bar closes, 530 hours (2026-02-22 → 2026-03-27 expiry, March contract assumed
  throughout): **c = 5.52%** a year (day-block CI 5.04-6.01%), intercept 0.53 bp, R² 0.874. Weekly medians: 50.0 bp
  (32.7 days to expiry) → 47.0 → 35.1 → 23.3 → 11.5 → **5.7 bp** (2.3 days). P16.1 and P16.2 PASS. Largest hour-to-hour
  basis change 35.5 bp (median 19 USD).
- Compare: ES implied (r − q) 3.34-3.92% (doc 23 §6). The crypto carry exceeded the equity carry by ~2 pp in this window.
- **[K4-T4]** MBT weekend gaps (Globex era): median **2.46 ATR1h** (n 4), MET 3.09 (n 4); MBT gap vs Bitstamp change over
  the same closed window: correlation 0.993 (n 4): the futures gap simply catches up with 49 hours of spot trading.
- **[K4-T1, T1b, T6]** MBT 1h: G 133 ticks, 96.7 bp, annualised 48.9%; MET 1h: G 49, 119 bp, 65.0%; excess kurtosis
  MBT 5.0, MET 13.3 (4.5 without gap bars).

### F. Implementation
`syminfo.type == "futures"`, `syminfo.root` "MBT"/"BTC"/"MET"; doc 23 roll handler and expiry notice apply. On
pre-2026-05-29 history the Globex session template and weekend gap guard apply; after it, the 24/7 template with a
weekend maintenance window [study: asset_specific; exact window unverified].

### G. Reliability
Basis convergence: strong (one contract, R² 0.87). Carry level: one month; varies with crypto leverage demand.

### H. Failure
Session-template change on 2026-05-29 inside a chart's history; expiry-day settlement windows; MBT vs BTC contract switch
in vendor continuous series.

### I. Validation
**K4-CR-X05 (24/7 transition).** On MBT 1h before vs after 2026-05-29: weekend gap frequency and size; pass for "gap guard
can be switched off after the transition" if post-transition weekend gaps are within the weekday hour-to-hour distribution
(p95). NOT RUN (post-transition data not held).

### J. APEX integration
Doc 23 machinery (roll, expiry, gap guard): INCLUDE-CORE. Basis/carry as a feature: RESEARCH-ONLY.

### K. Sources
CME Micro Bitcoin and Bitcoin product pages; CME education lesson "Micro Bitcoin futures product overview" [official,
search excerpts]; [K4-T1, T1b, T4, T6, T16]; [study: asset_specific]; [loader].

---

## 4. The "CME gap" hypothesis (practitioner hypothesis, L5): tested

### A. Concept
Practitioners claim that when CME bitcoin futures reopen on Sunday at a price different from Friday's close, spot price
later returns to "fill the gap" at the CME Friday close more often than chance.

### B. Foundation
Practitioner hypothesis [L5]; study session_stats (4-week fill 86.7% vs mirror 89.4%) [study: asset_specific F7].

### C. Mechanism (proposed by proponents)
An untraded price interval on the futures chart "attracts" price. A neutral reading: the Friday close is simply a level
at a certain distance; random-walk geometry fills nearby levels often.

### D. Mathematics
Paired comparison on weekends w: `D = mean(fill_w) − mean(mirror_w)`, where the mirror is the level at the same distance
|g| on the other side of the reopen price; window 120 h; bootstrap over weekends.

### E. Data [K4-T13] (Bitstamp spot 1m as the spot proxy; 437 weekends 2018-01-05 → 2026-05-22; 1 skipped)

| Sample | n | P(fill CME close) | P(mirror) | D | 95% CI |
|---|---|---|---|---|---|
| All | 437 | 0.787 | 0.803 | −0.016 | [−0.073, +0.041] |
| 2018-2021 | 209 | 0.756 | 0.732 | +0.024 | [−0.062, +0.110] |
| 2022-2026 | 228 | 0.816 | 0.868 | −0.053 | [−0.123, +0.018] |
| \|g\| ≥ 1%, all | 251 | 0.689 | 0.705 | −0.016 | [−0.108, +0.076] |

- **R10 caveat on the proxy:** both the "CME Friday close" and the "Sunday reopen" are **Bitstamp spot** prices at the
  CME close (16:00 CT) and reopen (17:00 CT) times, not CME futures prices (`t13_cme_gap_btc.py`). The futures close
  differs from spot by the basis (MBT 0.5-50 bp in the 2026 window, §3) and CME holiday weekends are not removed. The
  test is therefore of the spot-level version of the claim; a futures-level replication is still open.
- Verdict (pre-registered, both halves): **NOT SUPPORTED**. Fill rates fall with gap size like any level (small-gap
  tercile 93.8% vs mirror 95.9%; large 62.3% vs 56.8%). Median time to fill 11.1 h vs 4.0 h to the mirror. 58% of gaps
  were up-gaps.

### F-H. Implementation, reliability, failure
A "CME gap" level is an ordinary level at a distance; E3/E4's distance-and-volatility surface already prices its fill
probability. After 2026-05-29 (24/7 CME) gaps are limited to maintenance windows.

### I. Validation
Done here (pre-registered, null). No further work needed unless a new definition is proposed.

### J. APEX integration
"CME gap" as a special target or attraction bonus: **EXCLUDE**. The Friday close may appear as an ordinary level
(no label claiming magnetism).

### K. Sources
[K4-T13]; [study: asset_specific F7].

---

## 5. Time on a 24/7 market: the UTC day, weekends and the weekday × hour clock

### A. Concept
Crypto never closes, but activity and volatility follow human calendars: the US/European business day and the weekend.
The "day" is a convention (most venues and TradingView use 00:00 UTC).

### B. Foundation
Atlas 01 (UTC day, weekend gating); study asset_specific F1 (Saturday range 0.83 → 0.70 → 0.46 of a weekend-inclusive ADR
across 2017-19 → 2020-22 → 2023-25), F3 (Kaiko weekend volume share 28% → 13-16%, secondary), F4 (US-hours concentration;
Baur, Cahill, Godfrey & Liu 2019, Finance Research Letters 31, abstract), F6 (UTC vs New-York-midnight day: daily highs
differ on 45.7% of days, lows 42.7%), B3 (the weekend range is **not** a better Monday target at equal distance).

### C. Mechanism
Professional and institutional participation concentrates in US hours (and, for regulated products, in exchange hours);
weekends are thinner, so volatility and volume drop and a few large orders move price more per unit of volume.

### D. Mathematics
- Clock `c_s = median(|r| | slot s, previous calendar year)` normalised to mean 1, s = (UTC weekday, UTC hour), 168 slots.
- Clock-deseasonalised ATR: `A*_t = RMA14(TR_t / c_{s(t)})`, threshold for bar t: `k·c_{s(t)}·A*_{t−1}` (the clock factor
  is known from the timestamp; the clock is estimated on the previous year → causal) **[K4-T14 design]**.

### E. Data
- **[K4-T14]** weekend/weekday median |1h log return| by year: 2016 0.99, 2017 0.95, 2018 **0.88**, 2019 **0.86**, 2020
  0.75, 2021 0.83, 2022 0.65, 2023 0.56, 2024 0.57, 2025 0.57, 2026 0.53 → P14.1 (< 0.85 every year 2018-2026) **FAIL**
  because of 2018-2019; the compression has deepened steadily since.
- Out-of-sample 2020-01-01 → 2026-11-29 (k calibrated on 2016-2019), exceedance of k·normaliser (target 10%):

  | Normaliser | Overall | Mon | Tue | Wed | Thu | Fri | Sat | Sun | Weekday spread | Hour spread |
  |---|---|---|---|---|---|---|---|---|---|---|
  | N1 plain ATR14 | 11.7% | **16.3** | 12.1 | 11.9 | 11.6 | 11.1 | **5.5** | 13.3 | 10.85 pp | 21.71 pp |
  | N2 weekday × hour clock | 11.2% | 11.8 | 10.6 | 11.6 | 11.6 | 11.1 | 10.1 | 11.7 | **1.69 pp** | **5.91 pp** |
  | N3 hour-only clock | 11.4% | 15.8 | 11.8 | 11.7 | 11.2 | 10.8 | 5.5 | 13.2 | 10.35 pp | 6.99 pp |

  P14.2 and P14.3 PASS. Plain ATR **over-fires on Monday and Sunday** (the quiet weekend shrinks ATR just before activity
  returns) and under-fires on Saturday. The hour-only clock fixes hours but not weekdays: the weekday dimension is needed.
  Clock peak/trough 2.81/0.31 (2025).
- **[K4-T22]** Bitstamp USD volume: weekend share 19.1-23.4% (2014-2017), **13.9-20.9%** (2018-2026; P22.1 PASS);
  weekend/weekday median daily USD volume 0.59-0.81 (2014-17) → **0.39-0.44** (2022-26); the 13:00-21:00 UTC share rose
  from 0.38 (2014) to **0.50-0.51** (2024-25). The share of *active minutes* on weekends stayed 25-28.5% (trading never
  stops; size per minute falls).
- **[K4-T3b]** the BTC robust intraday clock (squared median |5m return| per 30-minute New-York slot, 2026 window) peaks
  at 09:30 NY (peak/median 4.87), puts **49%** of its variance into 09:30-16:00 NY (27% of the clock hours; index
  futures 65-70%), has split-half r 0.825, and correlates **0.91** with the equity-index-futures class clock: BTC's
  intraday volatility now follows US equity hours.

### F. Implementation
- **Pine v6:** `dayofweek(time, "UTC")`, `hour(time, "UTC")`; weekend flag gates FX-style session pools and killzones
  (atlas 01). Clock: 168 slot values updated causally (EWMA of |r| per slot, α ≈ 1/40 updates; each slot updates once a
  week on 1h, so the clock needs ~1 year to converge — ship a class prior from offline estimates and learn a shrunk
  per-symbol correction). Cheaper approximation: separable `c = c_hour × c_weekday` (24 + 7 values) — not tested
  (K4-CR-X06).
- The daily boundary: 00:00 UTC by default for `syminfo.type == "crypto"`, with an input for New-York midnight (study F6:
  the choice changes daily highs on 46% of days, so PDH/PDL depend on it).
- **Offline:** `t14_seasonal_atr.py`, `t19_t22_addendum3.py` (T22), `t3b_robust_clock.py`.

### G. Reliability
Weekday × hour clock: strong out of sample (7 years). Weekend compression: strong, trending.

### H. Failure
Regime shifts in participation (e.g. after US spot ETF launches or CME 24/7 [timing effects unverified]); holidays
(Christmas week); exchange maintenance windows.

### I. Validation
**K4-CR-X06 (separable clock).** BTC 1h, same design as T14: the separable clock's out-of-sample weekday and hour spreads
within 1 pp of N2's. NOT RUN (data in hand; Phase 6).

### J. APEX integration
M12: UTC day, weekend flag, weekday × hour clock **INCLUDE-CORE**. M09: clock-deseasonalised ATR for event thresholds on
24/7 symbols **INCLUDE-CORE** (T14 PASS); the clock never adds direction. Weekend-range bonus: **EXCLUDE** (study B3).

### K. Sources
[K4-T3b], [K4-T14], [K4-T22]; [study: asset_specific F1, F3, F4, F6, B3]; [atlas 01]; Pine docs time/dayofweek [docs].

---

## 6. Volatility, scale and tails of crypto

### A. Concept
Bitcoin is the most volatile liquid market APEX will meet routinely, its price rose by two orders of magnitude within the
data, and its tails are extreme.

### B-D. Foundation, mechanism, mathematics
- **B.** Doc 23 §2-§4 (unit system, exponent, normaliser test) and §9 (tails); project tests.
- **C.** A two-orders-of-magnitude price rise makes dollar scales meaningless across years, while bp scales move only
  ×2.5; 24/7 trading leaves no gap bars, so tails sit inside the series.
- **D.** `G = A/tk` (tick taken as $1), bp `= 10⁴·A/P`, thresholds `k·ATR14_{t−1}`; timeframe law `A ∝ m^b`.

### E. Data
- **[K4-T1]** BTC (Bitstamp) median 1h ATR by year: 2016 $2.7 (49.9 bp), 2017 $35.9 (124 bp), 2018 $67.6 (100 bp), 2019
  $60.4 (80 bp), 2020 $81.8 (82 bp), 2021 $565 (116 bp), 2022 $230 (82 bp), 2023 $148 (52 bp), 2024 $440 (69 bp), 2025
  $559 (55 bp), 2026 $425 (57 bp). In dollars ×207; in bp ×2.5.
- 2026 window scale (tick taken as $1): G 1m 42, 5m 123, 15m 245, 1h 533, 4h 1,090, 1D 3,237; bp 5m 17.4, 1h 73.5, 1D 471;
  timeframe exponent **b = 0.561** (5m-4h); 1m→5m 0.67 (minute bars with few trades understate range, doc 23 §3).
- Annualised volatility: 53.2% (1h bars, 2026 window) **[K4-T1b]**; DVOL (implied) window median 53.0, the **30.6th**
  percentile of 2021-2025; yearly DVOL medians 87.0 (2021), 72.1, 53.9, 60.0, 46.6 (2025) **[K4-T21]**. Realised/implied
  1.00 in the window. Unlike oil and gold (doc 25), BTC was **not** in a volatility crisis in the window.
- **[K4-T2]** normaliser test (BTC 1h, 33 quarters): FIXED **40.93 pp** (quarterly exceedance 0.7-83.8%), PCT 5.87, ATR14
  1.42 (6.4-13.5%), ATR100 **1.36**, GM 1.40.
- **[K4-T6]** excess kurtosis of 1h log returns **36.1** (36.1 without gaps: no gaps on a 24/7 market); largest 1h move
  **31.8 ATR** (2019-04-02 04:00 UTC).

### F. Implementation
ATR units everywhere; on 24/7 symbols the clock-deseasonalised ATR of §5 for event thresholds; quantile (not σ)
thresholds. Percent-based features are safe (P > 0 always) but drift with the volatility regime (PCT 5.87 pp vs ATR 1.4).

### G-H. Reliability, failure
Scale laws: strong. Failure: exchange outages (flat filled candles) and single-venue spikes inflate ATR.

### I. Validation
Covered by doc 23 K4-X03 (multi-bar normaliser test, includes BTC). NOT RUN.

### J. APEX integration
M02/M09/M15: INCLUDE-CORE (as doc 23). Fixed-dollar thresholds: EXCLUDE.

### K. Sources
[K4-T1], [K4-T1b], [K4-T2], [K4-T6], [K4-T21].

---

## 7. Volume on crypto: one venue, two units, and filled candles

### A. Concept
Crypto volume on a chart is **one venue's** traded amount, in base units (BTC) or quote units (USD/USDT) depending on the
feed; empty minutes may be filled with flat zero-volume candles.

### B. Foundation
Pine docs: `syminfo.volumetype` = "base", "quote", "tick" or "n/a"; "only some data feed suppliers provide information
qualifying volume… mostly in the crypto sector" [docs: syminfo.md:837-847]. Atlas 01 volume-trust table (crypto PARTIAL,
single venue).

### C. Mechanism
Fragmentation: the venue's share of global volume changes over time; base-unit volume falls as the price rises even if
dollar activity grows.

### D. Mathematics
USD volume `V$ = Σ v_i·p_i ≈ v·close` per bar; informativeness ρ as doc 23 §10.

### E. Data [K4-T7, K4-T22]
| Year | Zero-volume 1m share | Median daily volume (BTC) | Median daily volume (USD m) | ρ(vol, range) 5m |
|---|---|---|---|---|
| 2014 | 24.2% | 9,697 | 5.1 | 0.48 |
| 2016 | 33.2% | 4,289 | 2.4 | 0.33 |
| 2018 | 3.8% | 9,277 | 63.0 | 0.67 |
| 2021 | 0.7% | 3,419 | 159.3 | 0.61 |
| 2022 | 2.7% | 1,828 | 49.3 | 0.42 |
| 2024 | 3.3% | 2,018 | 127.1 | 0.52 |
| 2025 | 1.1% | 1,511 | 156.3 | 0.54 |
| 2026 | 0.3% | 1,508 | 109.3 | 0.66 |

- Base-unit volume fell ~6× (2014 → 2025) while USD volume rose ~30×: **units decide the trend** of any long-run volume
  feature.
- Informativeness ρ 0.33-0.67 by year (median ≈ 0.52): comparable to FX futures, below index futures (0.74).
- 79 suspected outages (≥ 60 min of zero volume) listed by the loader, the longest 69-76 minutes (2013) [loader].

### F. Implementation
- **Pine v6:** `wV = 0.6` (PARTIAL) for `syminfo.type == "crypto"`; label units from `syminfo.volumetype`; relative volume
  by weekday × hour bucket (§5); dead/filled-candle detector: a bar with `volume == 0 and high == low` is a filled candle
  → excluded from volume and structure statistics (no new pools from a flat filled candle).
- **Offline:** `t7_volume_quality.py`, `t19_t22_addendum3.py`.

### G. Reliability
One venue; ρ unstable by year.

### H. Failure
Venues that report wash or incentive-driven volume [practitioner concern; unverified]; feeds switching between base and
quote units; aggregated "index" symbols whose volume is a vendor construction.

### I. Validation
**K4-CR-X07 (cross-venue volume agreement).** With two venues' 5m USD volume for the same year: weekday × hour-relative
volume z-scores agree within 0.3 on ≥ 80% of bars. NOT RUN (one venue intraday).

### J. APEX integration
M10: PARTIAL trust, unit-aware, clock-relative: INCLUDE-CORE. Filled-candle flag (M01): INCLUDE-CORE. "Whale"/"smart
money" volume labels: EXCLUDE (L5). Volume carries no directional weight [E10].

### K. Sources
Pine docs syminfo.md [docs]; [atlas 01]; [K4-T7], [K4-T22]; [loader]; [E10].

---

## 8. Data quality on crypto feeds

### A-D. Concept and checks
- **Outages:** a venue stops matching (maintenance, incidents) → zero-volume flat candles or holes; the price at the
  restart can jump.
- **Grid changes:** §1 (whole-dollar regime 2023-2025 on Bitstamp).
- **Source splices:** the Bitstamp file changes source on 2025-01-07 (Kaggle-derived → API mirror) [loader]; the 2026
  grid share (47% whole dollars) changed after that date.
- **Synthetic continuity:** on a 24/7 market `open ≈ close[1]` is normal (doc 24 §6 detector must be gated by
  `syminfo.type`).

### E. Data
Zero-volume 1m shares (§7); 79 outages; grid regimes (§1); T15's early-year venue disagreements (2014-2017).

### F-J
M01 rules on crypto: filled-candle flag (zero volume and zero range), outage holes (time gap > 2 bars on a 24/7 template),
grid-regime measurement; the synthetic-open detector is **off** for crypto. INCLUDE-CORE (cheap, protects M03-M07 from
artefacts).
- **G. Reliability:** the flags are exact counts on one venue's file (L1); whether a flat candle is an outage or a quiet
  minute is L4.
- **H. Failure:** a quiet minute with one trade looks like a filled candle; venue-level outages do not show on an
  aggregated index symbol.
- **I. Validation:** no separate experiment; the outage and grid counts are descriptive (T23).

### K. Sources
[loader]; [K4-T7], [K4-T15], [K4-T23]; doc 24 §6.

---

## 9. Liquidations, open interest and "liquidation magnets"

### A. Concept
Leveraged perp positions are liquidated when margin falls below maintenance. Third-party "liquidation heatmaps" estimate
where liquidation prices cluster from assumed leverage distributions and open interest, and present them as price
magnets.

### B. Foundation
Venue liquidation rules [unverified here]; study asset_specific §1.12 (Oct 2025 cascade, ≈ $19 bn liquidated,
secondary sources); study orderflow_micro (liquidation cascades concentrate forced selling within ~30 minutes, via atlas
01).

### C. Mechanism
Cascades are real (forced market orders); their trigger levels are not observable without position-level data. Heatmaps
assume leverage and entry distributions: they are model outputs (L4-L5), not observations.

### D-E. Mathematics and data
None locally: no OI, no liquidation prints, no position data.

### F-H
Not implementable from bars; Pine has no liquidation feed in the reference mirror. A heatmap level is an unverified
model level.

### I. Validation
**K4-CR-X08.** With venue liquidation prints and OI (≥ 1 year): do estimated liquidation clusters predict first-passage
beyond E3/E4 geometry? Pass: Δ log loss < 0 with CI excluding 0 in both halves. NOT RUN (no data).

### J. APEX integration
Liquidation-heatmap "magnets": **EXCLUDE** (spec §35.3, §35.4). OI features: RESEARCH-ONLY (no data). A realised cascade
appears in APEX only through its bars (volatility regime, gaps), never through inferred positions.

### K. Sources
[study: asset_specific §1.12]; [atlas 01] (study orderflow_micro).

---

## 10. What TradingView exposes for crypto (verified against the docs mirror)

| Field / function | Crypto meaning | Reference |
|---|---|---|
| `syminfo.type` | "crypto"; the value list also contains "spot" and "swap" (mapping to symbols undocumented) | syminfo.md:829-835 |
| `syminfo.prefix` | the venue (e.g. "BITSTAMP", "COINBASE") | syminfo.md:148-163 |
| `syminfo.basecurrency` / `syminfo.currency` | "BTC" / "USD" or "USDT" | syminfo.md:7-27 |
| `syminfo.volumetype` | "base", "quote", "tick" or "n/a" — mostly populated on crypto | syminfo.md:837-847 |
| `syminfo.mintick` | the venue's **current** grid (one `simple` value) | syminfo.md:126-133 |
| `syminfo.pointvalue` | 1 on spot | syminfo.md:134-147 |
| `session.ismarket` | always true for tickers without pre/post sessions (e.g. BTCUSD) | concepts/sessions.md:356 |
| `request.security(<other venue>, …)` | second-venue confirmation or premium index (naming unverified) | request.md:202-283 |
| `request.currency_rate(from, to)` | daily FX/stablecoin conversion; can repaint | request.md:7-30 |

Not exposed: funding history, open interest (as a built-in), liquidations, order books (except `request.footprint`,
Premium-only), venue market share, stablecoin peg status, maintenance schedules.

---

## 11. Risks specific to crypto (red-team list, spec §29)

| Risk | Size measured or documented | APEX guard |
|---|---|---|
| Venue-specific wick (§29.3, §29.5) | Coinbase low $900 vs Bitstamp $1,165 (2017-04-15); > 100 bp extreme differences on 0.7-3.3% of days since 2018 | optional second-venue confirmation; quantile thresholds |
| Weekend thinness (§29.6) | weekend |r| 0.53× weekdays (2026); weekend 14-21% of USD volume | weekday × hour clock; weekend flag |
| Monday/Sunday ATR mis-firing | plain-ATR exceedance Mon 16.3% vs Sat 5.5% | clock-deseasonalised ATR |
| Funding spike / carry cost | ±30 bp per 8 h (2020); p99 31.7 bp per day | funding cost input; event context only |
| CME weekend gap (pre-2026-05-29) | MBT median 2.46 ATR1h | doc 23 gap guard; no "gap fill" target |
| Exchange outage (§29.2) | 79 outages ≥ 60 min (Bitstamp) | filled-candle and hole flags |
| Grid change (§29.8) | whole-dollar share 4-17% → 100% → 47% | measured granularity |
| Stablecoin quote deviation | mechanism; USDe $0.65 on one venue in Oct 2025 (secondary) | stablecoin notice; USD-quoted reference option |
| Liquidation cascade (§29.5) | Oct 2025 ≈ $19 bn (secondary) | volatility regime (E4); no inferred liquidation levels |
| Fat tails | kurtosis 36; a 31.8-ATR hour | quantile thresholds |
| Structural change in sessions | CME 24/7 from 2026-05-29 | templates switch by date input; measured bars/day |

---

## 12. How each APEX calculation must adapt on crypto

| APEX calculation | Crypto hazard | Adaptation | Decision |
|---|---|---|---|
| Day boundary, PDH/PDL (M04, M12) | no close; UTC vs NY midnight changes highs on 46% of days | UTC default + input | INCLUDE-CORE |
| Sessions / killzones (M12) | FX-style pools fire on weekends | weekend gating; US-hours-weighted clock | INCLUDE-CORE |
| Event thresholds (M03-M07, M09) | plain ATR mis-fires by weekday (16.3% vs 5.5%) | weekday × hour clock-deseasonalised ATR | INCLUDE-CORE |
| Distances (M02) | price ×200 in the data; grid regime changes | ATR units; measured grid | INCLUDE-CORE |
| Volume (M10) | single venue; base vs quote units | `wV = 0.6`; unit label; clock-relative | INCLUDE-CORE |
| Data integrity (M01) | outages, filled candles, splices | filled-candle and hole flags; synthetic-open detector off | INCLUDE-CORE |
| Wick-based pools (M04, M06) | venue-specific extremes | second-venue confirmation | INCLUDE-OPTIONAL |
| Costs (M22) | funding, taker fees | atlas 17 presets; funding input | INCLUDE-OPTIONAL |
| Stablecoin quotes (M02, M25) | USDT ≠ USD | notice; optional USD reference | INCLUDE-OPTIONAL |
| Funding/premium state, CME basis, DVOL | one venue / one month; no target evidence | — | RESEARCH-ONLY |
| "CME gap" targets; weekend-range bonus; liquidation magnets; fixed-$ thresholds | NOT SUPPORTED / null / L5 / breaks | — | EXCLUDE |

---

## 13. Pre-registered Phase-6 experiments from this document

K4-CR-X01 second-venue wick confirmation (§1), X02 grid-regime detector (§1, offline-runnable), X03 funding-state
replication (§2), X04 funding spikes on fresh data (§2), X05 CME 24/7 transition (§3), X06 separable clock (§5,
offline-runnable), X07 cross-venue volume agreement (§7), X08 liquidation clusters (§9). All NOT RUN.

**Where APEX cannot be validated on crypto:** perpetual price behaviour (no perp OHLC), open interest and liquidations,
order-book claims, ETH spot and altcoins (only MET futures for 3 months), stablecoin depegs, any second spot venue at
intraday resolution, CME after the 24/7 switch.

---

## 14. Sources

**Official documentation opened as search excerpts (2026-12-03):**
- CME Group: Micro Bitcoin futures product page (0.10 bitcoin, financially settled, BRR, 1/50 of the 5-bitcoin contract);
  Bitcoin futures product page (5 bitcoin); education lesson "Micro Bitcoin futures product overview" (expire the last
  Friday of the month, cash-settled to the BRR); BTIC page (tick increments of BTIC contracts).
- Bybit Help Center, "Introduction to Funding Rate" (updated 2026-11-24): funding formula, I = 0.01% per 8 h, premium
  index definition, TWAP weighting.

**Pine Script v6 reference mirror (opened):** `reference/syminfo.md`, `reference/request.md`, `concepts/sessions.md`
[docs].

**Peer-reviewed via the study (abstract):** Baur, Cahill, Godfrey & Liu (2019), Finance Research Letters 31 (intraday and
weekly activity patterns across exchanges) [study: asset_specific F4].
**Secondary sources via the study:** Kaiko weekend-volume shares (The Block, Bloomberg) [F3]; Oct-2025 cascade
figures [§1.12]; CME 24/7 date [§0.7].
**Project:** [K4-T0, T1, T1b, T2, T3b, T4, T6, T7, T8, T13, T14, T15, T16, T21, T22, T23] with `out/RESULTS.md`; doc 23,
24; atlas 01, 17; study asset_specific, x1_positioning; E3, E4, E10.
**Unverified:** Binance's own funding page (not opened; Binance data used), venue tick sizes and fee levels, liquidation
rules, `syminfo.type` "spot"/"swap" mapping, premium-index and OI symbol names, the CME 24/7 maintenance window, US spot
ETF timing effects, wash-trading shares.

---

## Red-team review (R10)

Reviewer: R10 independent red team, 2026-12-10 (method as in doc 23's R10 section; code
`apex/validation/python/kb/K4_asset_classes/r10/`). Verdict for this document: **pass with fixes** (minor).

### Changes made
1. **§4 CME-gap test:** added the proxy caveat. Both the "CME Friday close" and the "reopen" are Bitstamp spot prices at
   CME times (`t13_cme_gap_btc.py`), not CME futures prices; the basis (0.5-50 bp, §3) and CME holiday weekends are
   ignored. The null result is about the spot-level version of the claim.
2. **§3 B:** the CME 24/7 date (2026-05-29) is labelled secondary (from the study report; no CME notice opened).
3. **A-K completeness:** §6 B-D written out; §8 gained explicit G, H and I items.

### Reproduced
- **All 21 K4 scripts re-run** on 2026-12-10 in a scratch copy of the folder with the project venv (pandas 3.1.1,
  numpy 2.5.5, scipy 1.18.1): every script exits 0 and every output is **byte-identical** to the author's except two,
  both caused by a loader (`apexdata.py`) change dated 2026-12-04, after the author's run: T1 changes only for the micro
  M2K at 1m-15m (G 10.6 → 10.1, b 0.565 → 0.582; parents and P1.1-P1.3 unchanged), and T5 gains a `sibling_offset_step`
  evidence label (numbers unchanged). The three pre-registration hashes (`093d58d3…`, `3b083845…`, `21e5d904…`) match
  the files.
- **Lookahead audit of the code:** the T2/T18 normalisers are lagged one bar; the T14 clock is estimated on the previous
  year and A* is lagged; T13 knows P_F and P_R at the reopen and scores only later bars; T17 and T20 use lagged ATR. T19
  uses a two-sided reference (neighbouring on-contract closes), acceptable because it is a descriptive data audit, not a
  signal. No leakage found.
- **T13** (437 weekends, D −1.6 pp [−7.3, +4.1]; both halves null), **T14** (P14.1 FAIL, P14.2-4 PASS), **T15/T16**
  (venue table; MBT basis slope 5.52% [5.04, 6.01]), **T22** (weekend share 13.9-20.9%), **T8** (35.8% of settlements
  at exactly 1 bp), **T21** (DVOL 30.6th percentile): byte-identical re-runs; T13 and T14 are causal (outcome windows
  start after the reopen; the clock is fitted on the previous year).
- **Re-derived:** funding 1 bp / 8 h = 10.95% simple, 11.57% compounded; yearly simple APRs 17.2% (2020, mean 1.57 bp),
  30.6% (2021, 2.80 bp), 11.9% (2024, 1.09 bp); MBT basis model 0.53 bp + 5.52% × τ = 50.0 bp at 32.7 days and 4.0 bp at
  2.3 days.

### Residual concerns
- T13 should be replicated on CME futures prices (with the basis) before the "CME gap" exclusion is treated as closed
  for futures-chart users; for the spot-level claim the null result stands.
- Funding data is one venue (Binance BTCUSDT); exchange rules, liquidation mechanics, OI and premium-index symbols are
  unverified; liquidation-magnet claims have no data at all (EXCLUDE stands).
- Pre-/post-24/7 CME behaviour is untested (K4-CR-X05 NOT RUN); the 2026-05-29 date is secondary.
