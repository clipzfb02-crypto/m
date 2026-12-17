# 24 · Forex: Spot FX, FX Futures and CFDs — Quotes, Pips, Rollover, Tick Volume, Sessions and APEX Adaptation

> **R-106 note (added 2026-12-17, Phase 3b completeness pass).** This document predates the user decision of
> 2026-12-16 recorded as ARCH §20.2 R-106: BUY/SELL is removed completely. M19 Setup Engine, M22 Risk Assessment
> and M23 Signal Engine are not built, BUILD_PLAN S13-S15 are removed, and the default chart shows the DOL target
> only. Wherever this text treats setups, signal markers, stops, costs or fills for trades, trade ledgers, risk
> panels or those three modules as engine design, read it as research and history; R-106 governs. Its measurements
> are unchanged.

APEX ∞ knowledge base, folder 24. Role: R4a asset-class specialist. Key: `K4_asset_classes`.
Governing spec: `APEX_INFINITY_SPEC.md` Part II §2.1 (spot FX, forwards, swaps, CFDs; tick, carry, settlement, sessions),
§24 (major forex pairs in the universal engine), §29 tests 2, 8, 9, 10, 12.
Read with `23_FUTURES/FUTURES.md` (the anchor: unit system §2, timeframe law §3, normaliser test §4 apply here and are not
repeated) and atlas `01_market_mechanics.md` **[atlas 01]** (spot-FX rollover guard, pip helper, volume-trust weights).

Evidence tags as in FUTURES.md: **[K4-Tn]** tests in `apex/validation/python/kb/K4_asset_classes/` (pre-registered,
PREREG SHA-256 `093d58d3…f495ffd`); **[atlas NN]**, **[study: x]**, **[E-n]** earlier project work; **[docs]** Pine v6
mirror; **[search-summary]** web result summary, page not opened (bis.org, binance.com, investor.gov, arxiv.org and
cmegroup.com were outside this session's allowed network); **[unverified]**. Evidence levels L1-L5 per spec §1.3.

**FX data available locally (all tested through `apexdata.load`)**
- Spot EURUSD: `EURUSD_1H` (5,000 1h bars, 2017-04-19 → 2018-02-07, with an integer "volume" field), `EURUSD_15M`
  (24,435 15m bars, 2022-10-09 → 2023-10-02, with "volume"), `EURUSD_D` (6,216 daily bars, 2002-05 → 2026-04, no volume).
  Source: public test datasets of open-source libraries (backtesting.py, smart-money-concepts, lorentzian-classification)
  [loader]; **the broker/feed behind them is not documented**, so feed-specific facts are measured, not assumed.
- CME FX futures 1m (6E, 6B, 6J, 6A, 6C, 6S, 6N, 6M, micros M6E/M6B/M6A, E7), 2026-03-08 → 2026-04-15 (M6E from
  2026-01-20) [loader]. Only **5 weekends** per root.
- **Not available:** any other spot pair, any bid/ask quotes, forward points or swap rates, any broker CFD feed, XAUUSD
  spot (gold is covered in doc 25 from COMEX futures). Statements about those are mechanics or literature, marked.

---

## 0. Executive summary

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | How big is the market and where is "volume"? | About **$9.6 trillion per day** (April 2025, all FX instruments; FX swaps $4.0 trillion; spot +42% since 2022), traded OTC with no consolidated tape. Chart "volume" on spot is a feed's own activity count. | BIS Triennial 2025 [search-summary, official statistics] |
| 2 | Is spot tick volume useless? | No. On EURUSD the activity count's deseasonalised rank correlation with bar range is **0.65** (15m, 2022-23) and **0.65** (1h, 2017-18), at least as high as CME 6E futures volume in 2026 (0.52; different periods and instruments, not a paired test). It measures activity, not size or direction. | [K4-T7], [atlas 01 R4a-T6] |
| 3 | What does a "pip" threshold mean? | Nothing universal. EURUSD 1h ATR ≈ 14 pips (2017-18) and 14.5 pips (2022-23); 6E 1h ATR 15.7 pips (2026); 6J/USDJPY and 6M/6C differ by quote convention and volatility (FX futures annualised vol 4.4% 6C → 12.1% 6A/6M). Pip thresholds fail like point thresholds; ATR units hold (FUTURES §4). | [K4-T1], [K4-T1b], [K4-T2] |
| 4 | Is the price grid the pip? | No. Both spot files are 5-decimal feeds: only **15% (2017-18) and 10% (2022-23)** of prices sit on the 1-pip grid. The tradeable step is the pipette (0.1 pip). 1h ATR = **141-145 pipettes**, a fine grid. CME FX futures are coarse at 1m (G 1.1-3.4 ticks). | [K4-T9], [K4-T1c] |
| 5 | Quote direction? | CME FX futures quote **USD per foreign unit**: 6J = 0.006325, 6C = 0.728, 6S = 1.277 in 2026 — the **inverse** of USDJPY/USDCAD/USDCHF spot. A high on the spot chart is a low on the futures chart. | [K4-T1b] L1 |
| 6 | When are FX gaps and quiet hours? | Weekly reopen Sunday 17:00 NY (both spot files). Weekend gap median **0.60 ATR1h / 7.3 pips** (2017-18) and **0.35 ATR1h / 5.5 pips** (2022-23); 6E futures 0.73 ATR1h (n = 5). The 17:00 NY rollover hour's median range is **0.65×** the median hour; the busiest hour is 10:00 NY (London/NY overlap). | [K4-T4], [K4-T9] |
| 7 | Is the long daily EURUSD history clean? | No. It is a vendor splice: in 2002-04 the median |ΔClose| is 0.74-0.76 ATR vs 0.34-0.45 later; the open equals the prior close on ~80% of days in 2002-2012 (every day except Mondays), on **100%** of days in 2014-2023 (weekend gaps erased) and on ~1.5% from 2025. Weekend-gap visibility depends on the vendor. | [K4-T2b], [K4-T2]; shares reproduced by R10 (`r10_checks.py` block C) |
| 8 | Do FX futures share one intraday clock with index futures? | No. FX futures put 17% of robust variance into 03:00-06:00 NY (London open) vs 9% for index futures; class-mean clock correlation FX vs equity index 0.68 (robust). | [K4-T3b] |
| 9 | Do ATR thresholds beat pip thresholds on spot FX? | Yes. Out-of-sample exceedance score (mean |e − 10%|): GM 0.37 / ATR14 0.88 vs fixed-pip 3.91 pp (1h 2017-18); ATR14 0.41 vs fixed-pip 5.92 pp (15m 2022-23). A pip threshold fired on 12-19% or on 3-5% of later bars depending on the period. | [K4-T18] P18.1 PASS |

**Decisions** (§10): INCLUDE-CORE ATR units for all FX thresholds (pips only as a display and cost-input unit), the
quote-direction (inversion) flag for spot↔futures comparisons, volume trust PROXY (activity count) with time-of-day
bucketing, the Sunday-17:00 reopen gap guard, 17:00-NY day boundary, rollover-window close-confirm at ≤ 15m (atlas 01);
INCLUDE-OPTIONAL swap/carry cost input; RESEARCH-ONLY carry-state and fix-window features; EXCLUDE pip constants,
"institutional volume" interpretations of tick counts, and any claim about broker order flow.

---

## 1. Market structure: an OTC network, not an exchange

### A. Concept
Spot FX is traded over the counter: dealer banks, non-bank market makers and electronic platforms quote prices to each
other and to clients. There is no single order book, no official last price, no consolidated tape. Retail charts show
one liquidity provider's or aggregator's quotes (often bid prices).

### B. Foundation
BIS Triennial Central Bank Survey 2025 (official statistics): turnover **$9.6 trillion per day** in April 2025, up 28%
from 2022; FX swaps the largest instrument at **$4.0 trillion**; spot +42%, outright forwards +60%; the UK the largest
centre at $4,745 bn/day [search-summary of the BIS press release of 2025-09-30 and the BIS Quarterly Review Dec 2025
(which quotes $9.5 trillion, likely a definitional/revision difference)]. Exchange-traded FX futures (CME 6E etc.) are a
small, centralised slice of the same exposure.

### C. Mechanism
- Price discovery is spread across venues; a feed's price is that feed's view (L1 for the feed, not for "the market").
- Liquidity follows the business day of the financial centres (Sydney/Tokyo → London → New York), with the London/NY
  overlap the deepest [study: asset_specific A6: Ito & Hashimoto 2006, abstract].
- CFDs on FX are broker contracts referencing these prices; hours, spreads, rollover charges and even the price grid are
  broker choices.

### D. Mathematics
None specific; the consequence is that L1 data (OHLC, volume) are **feed-relative**: `OHLC_feed = OHLC_market + ε_feed`,
with ε larger in thin hours (rollover) and for wicks.

### E. Data
Two spot files of unknown provenance and nine CME FX futures. No cross-feed comparison is possible locally.

### F. Implementation
Pine cannot identify the liquidity provider beyond `syminfo.prefix` (e.g., "OANDA", "FX", "FX_IDC") [docs: syminfo.md:148-163].
APEX keeps the feed name in its diagnostics and never compares levels across feeds without an explicit user request.

### G. Reliability
The structure facts are official statistics (strong). Feed differences: not measured here (no second feed).

### H. Failure
Wick prints that only one feed shows; spread spikes at rollover printed into bid-only bars.

### I. Validation
**K4-FX-X01.** On TradingView, EURUSD from two feeds over 60 days: share of 15m bars whose high differs by > 0.1 ATR.
Pass criterion for "feed-agnostic levels": < 5% of bars; otherwise APEX must warn that wick-based levels are feed-specific.
NOT RUN (needs TradingView).

### J. APEX integration
M01 Data Integrity: feed label + "OTC feed" notice: INCLUDE-CORE (text only). Any claim that a spot feed shows
"institutional order flow": **EXCLUDE** (spec §35.3-35.4; L5 at best).

### K. Sources
BIS Triennial Survey 2025 press release and Quarterly Review [search-summary; official statistics]; [study: asset_specific]
(Ito & Hashimoto 2006, JJIE, abstract); Pine docs [docs].

---

## 2. Quote conventions: base/quote, pips, pipettes, JPY pairs and the futures inversion

### A. Concept
A pair BASE/QUOTE (EUR/USD = 1.16) prices one unit of the base currency in the quote currency. A **pip** is the 4th
decimal (0.0001) for most pairs and the 2nd (0.01) for JPY pairs; a **pipette** is a tenth of a pip. CME FX futures price
the foreign currency in USD ("American terms"), so for pairs where USD is the base on spot (USD/JPY, USD/CAD, USD/CHF,
USD/MXN) the futures price is the **reciprocal**.

### B. Foundation
Market convention (educational); CME contract specs for 6E: €125,000, tick 0.00005 = $6.25 [search-summary, atlas 01];
other FX futures tick/multiplier from the loader, grids checked against the data [loader].

### C. Mechanism
Inversion flips the geometry: buy-side liquidity above USD/JPY highs is sell-side liquidity below 6J lows. Any
intermarket or SMT comparison between spot and futures (or between EUR/USD and USD/CHF) must align directions first.

### D. Mathematics
- `F_6J ≈ 1/S_USDJPY` (ignoring the forward points, §3). Since `d(1/S) = −dS/S²`, a move of x% in spot is −x% in the
  future to first order; ATR in % is preserved, ATR in price units is not comparable.
- Pip value per unit of base: `pipValue = pip / S` in base currency, `pip` in quote currency. For an account in a
  third currency the conversion needs a rate (`request.currency_rate`, daily, can repaint [docs: request.md:7-30]).
- Pip helper (atlas 01): `d = round(log10(1/mintick))`; if `syminfo.type == "forex"` and d is odd → `pip = 10·mintick`.

### E. Data [K4-T1b, K4-T9]
- 2026 median futures prices: 6E 1.160, 6B 1.335, 6A 0.702, 6N 0.584 (USD per foreign unit, same direction as spot
  EURUSD/GBPUSD/AUDUSD/NZDUSD); **6J 0.006325, 6C 0.728, 6S 1.277, 6M 0.0559** (inverse of USD-base spot pairs).
- Spot grids: share of EURUSD prices on the 1-pip grid 15.2% (2017-18) and 9.6% (2022-23); on the half-pip grid 20.2% and
  19.5%, i.e. close to the 10%/20% expected if the last digit were uniform (a full 5-decimal feed).
- Granularity: spot EURUSD 1h ATR **141 pipettes (14.1 pips)** in 2017-18, **145 (14.5)** in 2022-23; 15m 69 pipettes;
  4h 29-30 pips; daily 76-83 pips **[K4-T1]**. 6E 1h ATR 31.3 ticks = 15.7 pips; 6E 1m G = 3.0 ticks.

### F. Implementation
`syminfo.basecurrency` ("EUR" for EURJPY, "CAD" for CME:6C1!) and `syminfo.currency` [docs: syminfo.md:7-27] identify the
pair. Inversion flag for any comparison: `inv = syminfo.type == "futures" and syminfo.currency == "USD" and
syminfo.basecurrency != "" and refIsUsdBaseSpot` — APEX only needs it inside the optional intermarket module (M14),
where the user picks the reference symbol; the flag is then a user-confirmed input, not inferred.

### G. Reliability
Conventions: strong (L1). The pip heuristic: moderate (feed-dependent; fails on metals/CFDs).

### H. Failure
Exotic pairs with 3-decimal or 2-decimal quotes; CFD feeds with a grid finer than the tradeable one; non-USD crosses on
futures (E7 is a micro EUR/USD with tick 0.0001 [loader]).

### I. Validation
Atlas 01 R4A-X19 (pip/tick counts on TradingView EURUSD, USDJPY, XAUUSD). Added **K4-FX-X02:** correlation of 1h log
returns 6J vs USDJPY spot over the same 30 days must be < −0.95 (sign check of the inversion). NOT RUN (no USDJPY spot).

### J. APEX integration
M02: pips only as **display and cost-input units**; every threshold in ATR. M14: explicit inversion input for
spot↔futures and USD-base vs USD-quote references: INCLUDE-CORE where M14 is used.

### K. Sources
Convention (educational); CME 6E spec [search-summary, atlas 01]; loader metadata; Pine docs syminfo.md, request.md [docs];
[K4-T1], [K4-T1b], [K4-T9].

---

## 3. Settlement, rollover, swaps and carry

### A. Concept
Spot FX settles a few business days after the trade (T+2 for most pairs, T+1 for USD/CAD [educational; unverified
here]). Leveraged spot and CFD positions held past the daily cutoff (17:00 New York) are "rolled": closed and reopened
for the next value date, with a swap charge or credit equal to the interest-rate differential (the tom-next swap points)
plus a dealer markup. FX futures embed the same differential in their price (forward points) instead.

### B. Foundation
Covered interest parity (CIP, textbook): `F/S = (1 + i_quote·T)/(1 + i_base·T)` (simple rates, money-market day counts
ignored). CIP deviations after 2008 are documented in the literature (e.g., Du, Tepper & Verdelhan 2018, Journal of
Finance [unverified, not opened]). Carry trades (long high-yield, short low-yield currencies) earn the differential and
suffer crash risk (e.g., Brunnermeier, Nagel & Pedersen 2008, NBER Macroeconomics Annual [unverified, not opened]).

### C. Mechanism
The rollover charge is a cost of holding through 17:00 NY, like perpetual funding (doc 27) or futures carry (doc 23).
At the cutoff liquidity is thinnest: spreads widen, and bid-only feeds print wicks ([study: asset_specific C4]: CME "When
FX futures pause" — spreads "can expand to several pips"; BidFX: < 0.6% of daily FX volume trades 16:00-18:00 ET;
search-summary grade).

### D. Mathematics
- Forward points `fp = F − S ≈ S·(i_quote − i_base)·T`. Daily swap for holding long base `≈ notional·(i_base − i_quote)/360`
  minus markup (sign convention varies by broker).
- On a chart: FX futures (6E) sit above spot when `i_USD > i_EUR` (`fp > 0`); the quarterly roll step on an unadjusted
  continuous FX future ≈ `fp` for 3 months (doc 23 §5 logic).

### E. Data
No forward points, swap rates or simultaneous spot/futures data exist locally → **CIP and swap arithmetic are NOT TESTED
here**. The 17:00 effect is measured indirectly: the 17:00 NY hour has a median range **0.65× the median hour** in both
spot files (7.5 vs 11.6 pips in 2017-18; 3.7 vs 5.7 in 2022-23) **[K4-T9]**; the study measured no excess fake breaks at
1H (17:00 hour breaks a prior 24-bar extreme on 10.1% of days vs 18.9% median; wick-only share 0.43 vs 0.52
[study: asset_specific B2]).

### F. Implementation
- Pine: a user input "swap cost, bp per day" (sign by side) for the cost model of atlas 17; `time()` session
  `"1655-1715"` in `America/New_York` for the rollover window flag (atlas 01 ASSET-10).
- Offline: forward points would require a second series (6E vs EURUSD); a Phase-6 item.

### G. Reliability
The arithmetic is exact; broker swaps include markups and change with policy rates (unobservable in Pine).

### H. Failure
Triple swaps (weekend value dates, typically charged mid-week [practitioner convention; unverified]); holidays shifting
value dates; CFDs on FX with broker-specific schedules.

### I. Validation
**K4-FX-X03.** With 6E1!, 6E2! and EURUSD on TradingView: `6E − EURUSD` vs `S·(i_USD − i_EUR)·T` using published policy
rates; pass if the implied differential's sign matches in ≥ 95% of days. NOT RUN.

### J. APEX integration
M22 Risk: swap cost input **INCLUDE-OPTIONAL** (off by default; held positions across 17:00 only). Carry state as a
directional feature: **RESEARCH-ONLY** (monthly-horizon literature; no intraday liquidity-target evidence). Rollover
close-confirm at ≤ 15m: INCLUDE-OPTIONAL (atlas 01).

### K. Sources
CIP (textbook); Du, Tepper & Verdelhan (2018) and Brunnermeier, Nagel & Pedersen (2008) [unverified]; [study:
asset_specific B2, C4]; [K4-T9].

---

## 4. Sessions, the 24/5 week, weekend gaps and the FX day

### A. Concept
Spot FX trades continuously from Sunday ~17:00 to Friday 17:00 New York; the FX "day" runs 17:00 → 17:00 NY. Many feeds
show a Sunday evening segment that belongs to Monday's day. FX futures follow CME Globex (18:00 → 17:00 NY with a daily
halt).

### B. Foundation
Market convention [study: asset_specific §1.1], atlas 01 (day boundary by asset class); loader session template
`FX_NY17` checked against both spot files [loader].

### C. Mechanism
No exchange closes the network; the week starts when Asian-Pacific dealers resume (Sydney/Wellington Monday morning =
Sunday afternoon/evening NY). News over the weekend creates a reopen gap.

### D. Mathematics
Weekend gap `g = |O_reopen − C_Friday| / A1h`; day boundary `newDay = hour(t, "America/New_York") == 17 and
minute == 0` or `timeframe.change("D")` on feeds aligned to 17:00.

### E. Data [K4-T4, K4-T9]
- Weekly reopen bar: **Sunday 17:00 NY** in 40/42 weeks (2017-18) and 49/51 (2022-23); the rest are data holes.
- Bars by NY weekday (1h, 2017-18): Mon 974, Tue 1,008, Wed 1,014, Thu 1,008, **Fri 716** (closes 17:00), **Sun 280**
  (evening segment of Monday's day).
- Weekend gaps: spot **0.60 ATR1h median (p90 1.58) = 7.3 pips (p90 26.8)** in 2017-18 (n 42); **0.35 (p90 0.97) = 5.5
  pips (p90 14.9)** in 2022-23 (n 51). 6E futures 0.73 ATR1h (n 5; other FX futures 0.12-0.80, n 5 each). True 30-120 min
  daily halt on FX futures: median 0.110 ATR1h (p90 0.43, n 192) [R10 recomputation of K4-T4; the 0.030 / n 4,960 first
  reported counted ordinary hour-to-hour opens as halts, doc 23 §8 E].
- **Vendor quirk:** the long daily file shows open = previous close on 100% of days in 2014-2023 — weekend gaps are
  erased by construction there [K4-T2b]. Measured gap statistics are therefore **feed properties**.
- **DST:** London and New York change clocks on different dates; for ~3-4 weeks a year the London open moves by one
  hour in NY time (atlas 01; [study: asset_specific A1]: index-futures European-open spike shifted in 93% of
  mismatch-week days). Tokyo has no DST.

### F. Implementation
Session windows in their own IANA zones (London in `Europe/London`, Tokyo in `Asia/Tokyo`, NY in `America/New_York`)
with overlap membership (atlas 01). FX day boundary: 17:00 NY by default for `syminfo.type == "forex"`; stub-day merge
for feeds with a 00:00 UTC day (atlas 01). Gap guard: reopen bar after ≥ 40 h is a gap bar.

### G. Reliability
Strong for the schedule (L1); gap sizes are feed- and period-specific (two periods differ ×1.7).

### H. Failure
Feeds with synthetic open = previous close (gap invisible; any gap-based logic silently disabled); brokers that start
the week at a different hour; holiday weeks (Christmas/New Year thin liquidity).

### I. Validation
**K4-FX-X04.** On three TradingView EURUSD feeds, the share of Sunday reopen bars with `open ≠ close[1]`: pass for
"gap logic applicable" if ≥ 90%; feeds below 10% must disable gap-dependent features automatically
(Pine: `reopen = time - time[1] >= 40 * 3600000`, then
`ta.cum(reopen and open != close[1] ? 1 : 0) / math.max(ta.cum(reopen ? 1 : 0), 1) < 0.1`; `ta.cum` takes a series int
or float, and Pine auto-casts int → float → bool only, never bool → number [docs: reference/ta.md:558-568;
language/type_system.md:974; visuals/plots.md:89], so the
first version, `ta.cum(open != close[1])`, would not compile [R10]). NOT RUN.

### J. APEX integration
M12 Session Engine: FX template (Asia/London/NY windows in local zones, 17:00 NY day, Sunday reopen): INCLUDE-CORE.
M01: synthetic-open detector (share of bars with `open == close[1]` over 500 bars > 0.95 → "continuity-filled feed", gap
features off): INCLUDE-CORE (it is one line and protects the gap guard from silent failure). **R10 amendment:** count
**reopen bars only** (bars after ≥ 40 h). On EURUSD_D 2002-2012 the ordinary weekday bars open at the prior close on
100% of days while the Monday reopen bars do so on 2% [`r10_checks.py` block C]: on an intraday chart of such a feed
the all-bars share would exceed 0.95 although the weekend gaps are real. On the intraday spot files the all-bars share
is 0.13 (1h) and 0.50 (15m), so the all-bars version did not misfire there.

### K. Sources
[K4-T4], [K4-T9], [K4-T2b]; [atlas 01]; [study: asset_specific]; loader template [loader].

---

## 5. Volume on FX: activity counts, futures volume and what each can say

### A. Concept
Spot FX charts carry "tick volume": the number of price updates (or a similar activity count) in the feed during the bar.
FX futures carry exchange volume (contracts). Neither is the volume of the FX market.

### B. Foundation
Feed definitions (official documentation: `syminfo.volumetype` returns "tick" where the vendor qualifies it, mostly crypto
[docs: syminfo.md:837-847]); atlas 01 R4a-T6 (activity count vs contracts on CME 6E: r = 0.864 on logs, 0.737
deseasonalised; session shares shift: Asia 15.6% of price changes vs 10.6% of contracts).

### C. Mechanism
More participants → more quote updates and wider ranges, so activity counts track activity. They do not weight by size,
do not identify aggressors, and depend on the feed's update policy.

### D. Mathematics
Informativeness ρ = Spearman(log v − slot mean, log(H − L) − slot mean).

### E. Data [K4-T7]
| Series | Period | ρ (deseasonalised) | n | Notes |
|---|---|---|---|---|
| EURUSD spot "volume", 15m | 2022-10 → 2023-10 | **0.652** | 24,423 | integer counts, median 704 per bar |
| EURUSD spot "volume", 1h | 2017-04 → 2018-02 | **0.648** | 4,998 | integer counts, median 1,261 |
| 6E futures volume, 15m | 2026-03 → 2026-04 | 0.518 | 2,558 | contracts |
| FX futures (8 roots), 5m | 2026 | 0.43-0.60, median 0.51 | 6.5-7.6k each | 6M 0.43, 6C 0.45 lowest |

The activity count is at least as informative about bar activity as futures volume (different periods; not a paired
test). FX futures 5m bars: 0.3-11.5% have zero volume or zero range (6M 11.5%), and 10-44% of 1m bars are flat
(granularity).

### F. Implementation
Volume trust `wV = 0.4` (PROXY) on `syminfo.type == "forex"`, `1.0` on FX futures (atlas 01); every volume feature
time-of-day relative; dead-volume test (`sum(volume, 50) == 0` → off).

### G. Reliability
Moderate: two spot periods, one futures window, no paired comparison.

### H. Failure
A feed that changes its counting rule; aggregators that report their own traded volume (unknown here); CFD feeds with
zero volume.

### I. Validation
Atlas 01 R4A-X06 (POC agreement between spot activity profile and 6E volume profile). Added **K4-FX-X05:** paired test,
same weeks, spot EURUSD activity count vs 6E volume: deseasonalised Spearman ≥ 0.6 between the two volume series.
NOT RUN (no overlapping spot data).

### J. APEX integration
M10 Volume: PROXY trust on spot FX: INCLUDE-CORE. "Tick volume = institutional participation": **EXCLUDE** (L5).
Directional volume features carry zero weight anyway [E10].

### K. Sources
[K4-T7]; [atlas 01 R4a-T6]; Pine docs syminfo.md [docs]; [E10].

---

## 6. Data quirks of FX feeds (measured)

### A-D. Concept and measurement
A feed can be complete and still mislead: synthetic opens, spliced histories, bid-only prints. Fingerprints:
`P(open == close[1])` by year; `median(|ΔC|/A)` by year; the share of bars on the pip grid.

### E. Data [K4-T2b, K4-T9]
| Fingerprint | EURUSD_D | Reading |
|---|---|---|
| open == prev close | ~0.80 (2002-2012), 0.98 (2013), **1.00 (2014-2023)**, 0.48 (2024), 0.015 (2025-26) | Synthetic continuity: Mon-Thu first, then every day; real opens only from 2025 (reproduced by R10, `r10_checks.py` block C: 2002-12 Mon-Thu stamps 1.00, Sunday-stamped reopen bars 0.02) |
| median \|ΔC\|/ATR14 | 0.74-0.76 (2002-04), 0.34-0.45 (2005-2026) | Different bar construction in 2002-04 |
| Normaliser test (FUTURES §4) | all normalisers 7.7-8.5 pp | The splice defeats every normaliser |

The intraday spot files have real opens and 5-decimal grids.

### F-J
- **F. Pine:** fingerprints are cheap: `var` counters of `open == close[1]` (on reopen bars, §4 J) and of
  `math.abs(close-close[1])/atr`; M01 shows "continuity-filled feed" / "history splice suspected" notices.
- **G. Reliability:** the counts are exact (L1); calling a feed "synthetic" is an interpretation (L4) that needs the
  Sunday-bar check of X06.
- **H. Failure:** a genuinely gapless market (crypto) also shows open ≈ previous close — gate by `syminfo.type`.
- **I. K4-FX-X06:** run the fingerprint on 10 TradingView FX feeds; pass if every flagged feed is confirmed synthetic by
  inspecting Sunday bars. NOT RUN.
- **J. APEX integration:** M01 notice, **INCLUDE-CORE** (notice only; it switches gap features off, never adds evidence).

### K. Sources
[K4-T2], [K4-T2b], [K4-T9]; loader provenance notes [loader]. The `out/t2b_eurusd_d_structure.txt` file has no producing
script in the K4 folder; R10 re-derived it exactly (`r10/r10_provenance.py`).

---

## 7. Volatility, scales and the normaliser on FX

### A. Concept
Major FX pairs are the lowest-volatility liquid instruments APEX will meet (except short-dated rates).

### B. Foundation
Wilder's ATR and the unit system, timeframe law and normaliser test of doc 23 §2-§4 (project tests); loader tick
metadata [loader]. No FX-specific external source.

### C. Mechanism
Low volatility against a fixed tick makes FX futures coarse at 1m, and FX volatility regimes change by ×2 or more across
years, so a pip constant drifts while an ATR follows the regime.

### D. Mathematics
`G = A/tk`; pips per ATR `= A/pip`; bp `= 10⁴·A/P`. Worked (re-derived by R10): spot 1h ATR 141 pipettes × 0.00001 / 1.17
= 12.1 bp; 6E 31.3 ticks × 0.00005 = 15.65 pips ≈ 13.5 bp at 1.16.

### E. Data [K4-T1, K4-T1b]
| Instrument | Period | Ann. vol % | ATR 1h bp | ATR 1h | G 1h (ticks) | G 1m (ticks) |
|---|---|---|---|---|---|---|
| EURUSD spot (daily) | 2002-2026 | 9.1 | — | daily 73 bp | — | — |
| EURUSD spot | 2017-18 | — | 12.1 | 14.1 pips | 141 pipettes | — |
| EURUSD spot | 2022-23 | — | 13.4 | 14.5 pips | 145 pipettes | — |
| 6E | 2026 | 7.2 | 13.5 | 15.7 pips | 31.3 | 3.0 |
| 6B | 2026 | 8.3 | 14.7 | — | 19.6 | 1.8 |
| 6J | 2026 | 6.4 | 12.3 | — | 15.6 | 1.6 |
| 6A | 2026 | 12.1 | 22.6 | — | 31.5 | 2.9 |
| 6C | 2026 | 4.4 | 8.9 | — | 12.9 | 1.2 |
| 6S | 2026 | 7.7 | 14.0 | — | 35.7 | 3.4 |
| 6N | 2026 | 11.3 | 19.6 | — | 22.8 | 2.0 |
| 6M | 2026 | 12.1 | 21.8 | — | 12.1 | 1.1 |

- Tails: 1h excess kurtosis of FX futures 2.0-7.4 (n = 639, below the P6.1 size threshold) — the mildest of all classes
  **[K4-T6]**; largest 1h move 2.9-5.9 ATR.
- Timeframe exponent b: FX futures 0.538-0.573 **[K4-T1]**.
- At 1m all eight FX futures are **coarse** (G < 4): a one-tick tolerance is 0.3-0.9 ATR **[K4-T1c]**; atlas 01: on 6E 1m
  the round-trip cost ≈ 1 ATR.

### F-J
Thresholds in ATR14 (events) / GM (probability surface), never pips. On ≤ 5m FX futures the cost-to-risk gate (atlas 17)
will usually say POOR, which is the honest answer. **M02/M22: INCLUDE-CORE.**
- **G. Reliability:** the normaliser ranking is high (two spot files plus doc 23 T2); vol levels are window-specific; the
  FX-futures tail numbers rest on 639 bars.
- **H. Failure:** ATR14 lags a volatility jump by ~9 bars (Wilder half-life ln 0.5 / ln(13/14) = 9.35 bars); coarse 1m
  grids saturate ATR; spliced daily histories (§6) defeat every normaliser.

### I. Validation
**K4-FX-X07 → run as [K4-T18] (PREREG2 P18.1): PASS.** The T2 normaliser design on the two intraday spot files
(k calibrated on the first 25%, out-of-sample score = mean |exceedance − 10%| over 4 chronological blocks; lower is
better; [min, max] block exceedance in brackets):

| File | n | FIXED (pips) | PCT | ATR14 | ATR100 | GM |
|---|---|---|---|---|---|---|
| EURUSD 1h 2017-18 | 4,900 | 3.91 [11.9, 18.5] | 1.97 | 0.88 [8.5, 9.6] | 0.82 | **0.37** [9.2, 10.3] |
| EURUSD 15m 2022-23 | 24,324 | 5.92 [2.9, 5.4] | 6.56 | **0.41** [9.7, 10.8] | 0.44 | 0.42 |

A fixed pip threshold calibrated in the first quarter of each file fires on 12-19% of later 1h bars (2017-18, rising
volatility) and on only 3-5% of later 15m bars (2022-23, falling volatility); ATR-based thresholds stay within
8.5-10.9%. The doc-24 rule "pips for display and costs, ATR for thresholds" is therefore tested on spot FX too, not only
on FX futures.

### K. Sources
[K4-T1], [K4-T1b], [K4-T1c], [K4-T6]; [atlas 01]; [atlas 17].

---

## 8. Intraday clock and event risk on FX

### A-C. Concept, foundation, mechanism
FX activity follows Tokyo, London and New York business hours; fixes (WM/Reuters 4pm London, 5-minute window since
2015) concentrate flows [study: asset_specific E9, Evans 2018 abstract; Krohn, Mueller & Whelan 2024 abstract]; central
bank decisions and data releases (08:30 NY US data) dominate the largest bars; official intervention can move a pair by
several percent in minutes (practitioner knowledge; specific episodes [unverified]).

### D. Mathematics
Robust clock `c_s ∝ median(|r| | s)²`, normalised over 48 half-hour New-York slots (doc 23 §8 D).

### E. Data [K4-T3b, K4-T9, K4-T6]
- Robust FX-futures clock (share of variance by 3-hour NY block): 00-03 0.081, **03-06 0.170** (London open), 06-09 0.152,
  **09-12 0.268** (London/NY overlap), 12-15 0.121, 15-18 0.045, 18-21 0.078, 21-24 0.085. Top slots 10:30, 11:00, 09:30.
  Split-half robust r 0.53-0.81 (only 34 days).
- Spot EURUSD median range by NY hour (pips, 2022-23): 00:3.9 … 03:10.1, 08:10.1, 09:11.8, **10:13.0** … 16:3.0, 17:3.7;
  2017-18 shape the same (max 10:00 21.2, min 00:00 6.4).
- Shock of 2026-03-23 07:05 NY: 6E +0.75%, 6J and 6C had their largest 1m move of the window at that minute (31 and 25
  1m-ATRs) **[K4-T6]**.

### F-J
Clock: per-symbol robust clock with the FX template as prior (FUTURES §8). Fix windows and central-bank events: the
user-maintained event list of atlas 17 (no built-in calendar exists in Pine). **M12: INCLUDE-CORE (clock);
RESEARCH-ONLY: fix-window features.**
- **G. Reliability:** the spot hour shape is the same in 2017-18 and 2022-23 (L1); the FX-futures clock rests on 34 days
  (split-half 0.53-0.81), moderate.
- **H. Failure:** DST mismatch weeks; one event day dominates a short window; a 5-minute fix window is invisible on
  ≥ 15m bars.

### I. Validation
**K4-FX-X08:** with ≥ 1 year of EURUSD 5m, the 15:55-16:05 London window's |r| exceeds the adjacent 20 minutes by a
factor whose bootstrap CI excludes 1. NOT RUN (no data).

### K. Sources
[K4-T3b], [K4-T6], [K4-T9]; [study: asset_specific E9, A6] (abstracts).

---

## 9. What TradingView exposes for FX (`syminfo.*`, verified against the docs mirror)

| Field | FX meaning | Reference |
|---|---|---|
| `syminfo.type` | "forex" for spot pairs; "futures" for 6E1!; CFDs may appear as "forex" or other types; **no "cfd" value exists** | syminfo.md:829-835 |
| `syminfo.basecurrency` / `syminfo.currency` | "EUR"/"USD" for EURUSD; "CAD" base for CME:6C1! | syminfo.md:7-27 |
| `syminfo.mintick` | feed grid (often 0.00001: pipette) | syminfo.md:126-133 |
| `syminfo.pointvalue` | usually 1 on spot (lot size unknown) | syminfo.md:134-147 |
| `syminfo.mincontract` | smallest tradeable amount per the exchange/feed | syminfo.md:110-117 |
| `syminfo.volumetype` | "tick" where qualified; often "n/a" | syminfo.md:837-847 |
| `syminfo.country` | na where the venue has no country | syminfo.md:15-20 |
| `syminfo.prefix` | the feed (liquidity provider/aggregator) | syminfo.md:148-163 |
| `request.currency_rate(from, to)` | daily conversion rate; **can repaint** | request.md:7-30 |

Not exposed: bid/ask, spreads, swap rates, forward points, the feed's counting rule, broker hours.

---

## 10. How each APEX calculation must adapt on FX

| Calculation | FX hazard | Adaptation | Decision |
|---|---|---|---|
| Distances, tolerances (M02, M05) | pip constants differ by pair and period; coarse 1m futures | ATR units; tick floor; `gReg` | INCLUDE-CORE |
| Spot↔futures/intermarket (M14) | futures quote inverted for USD-base pairs | explicit inversion input | INCLUDE-CORE (if M14 used) |
| Day boundary, PDH/PDL (M04, M12) | 17:00 NY day; Sunday segment; 00:00-UTC feeds stub | 17:00 NY default; stub merge | INCLUDE-CORE |
| Sessions/killzones (M12) | London/Tokyo DST drift | IANA zone per window; robust clock | INCLUDE-CORE |
| Gap guard (M01, M06) | Sunday reopen gaps 5-7 pips median; feeds that erase gaps | gap bar ≥ 40 h; synthetic-open detector | INCLUDE-CORE |
| Rollover window (M06) | thin 17:00 NY, wick prints | close-confirm sweeps ≤ 15m (atlas 01) | INCLUDE-OPTIONAL |
| Volume (M10) | activity counts | `wV = 0.4`, ToD-relative, never directional | INCLUDE-CORE |
| Costs (M22) | spread widening, swaps | atlas 17 presets in pips; swap input | INCLUDE-CORE / OPTIONAL |
| Carry, fix-window, intervention features | no intraday evidence | — | RESEARCH-ONLY |
| Pip-based thresholds; "institutional" tick-volume labels | not universal / L5 | — | EXCLUDE |

## 11. FX-specific risks (red-team)
| Risk | Measured / known | Guard |
|---|---|---|
| Weekend gap (§29.6) | 5.5-7.3 pips median, p90 15-27 pips | gap guard |
| Feed erases gaps | 100% synthetic opens 2014-2023 in one vendor history | synthetic-open detector |
| Rollover spread spike | 17:00 hour 0.65× median range but wick-prone [study] | close-confirm ≤ 15m; cost ×2 (atlas 17) |
| DST mismatch (§29.10) | London open shifts 1 h for ~3-4 weeks | IANA zones |
| Intervention / central-bank shock | 2026-03-23: 6E +0.75% in 5 min | quantile thresholds; event list |
| Coarse futures grid (§29.8) | 6E/6J/6C 1m G 1.2-3.0 | `gReg` gating; cost gate |
| Missing volume on CFDs (§29.2) | — | dead-volume test |

## 12. Pre-registered Phase-6 experiments
K4-FX-X01 feed agreement, X02 inversion sign, X03 forward points vs rate differential, X04 gap visibility per feed, X05
paired spot/futures volume, X06 fingerprint audit, X08 fix-window effect: NOT RUN (each needs TradingView or data not
held locally). X07 intraday normaliser test: **RUN as K4-T18, PASS** (§7).

## 13. Sources
- **Official statistics / documentation:** BIS Triennial Central Bank Survey 2025 (press release 2025-09-30; Quarterly
  Review Dec 2025) [search-summary]; Pine Script v6 reference mirror `syminfo.md`, `request.md` [docs, opened].
- **Peer-reviewed (cited via study abstracts):** Ito & Hashimoto (2006) JJIE; Evans (2018); Krohn, Mueller & Whelan
  (2024) [study: asset_specific]. **Unverified, not opened:** Du, Tepper & Verdelhan (2018); Brunnermeier, Nagel &
  Pedersen (2008); T+1/T+2 settlement and triple-swap conventions.
- **Project:** [K4-T1, T1b, T1c, T2, T2b, T3b, T4, T6, T7, T9, T18]; atlas 01, 17; study asset_specific; E10; loader.
  T18 was pre-registered in `PREREG2.md` (SHA-256 `3b083845…a11245`) and run 2026-12-01; re-run 2026-12-03 with
  byte-identical output.

---

## Red-team review (R10)

Reviewer: R10 independent red team, 2026-12-10 (method as in doc 23's R10 section; code
`apex/validation/python/kb/K4_asset_classes/r10/`). Verdict for this document: **pass with fixes**.

### Changes made
1. **§4 E daily halt on FX futures:** 0.030 ATR1h (n 4,960) replaced by the true 30-120 min halt, 0.110 (p90 0.43,
   n 192); the old class counted ordinary hours (doc 23 §8 E).
2. **§4 I Pine snippet:** `ta.cum(open != close[1])` would not compile (`ta.cum` takes series int/float; Pine never
   casts bool to a number). Replaced by a reopen-bar-only count with `? 1 : 0`.
3. **§4 J synthetic-open detector:** amended to count reopen bars only. On EURUSD_D 2002-2012 weekday bars opened at the
   prior close on 100% of days but Monday reopen bars on 2%, so an all-bars share on an intraday chart of such a feed
   would exceed 0.95 while the weekend gaps are real.
4. **§0 #2 softened:** spot activity count ρ 0.65 vs 6E 0.52 is not a paired comparison (different periods and
   instruments); "higher" became "at least as high".
5. **A-K completeness:** §6 gained explicit F/G/J items, §7 gained B, C, D, G and H, §8 gained D, G and H.
6. **Provenance:** the EURUSD_D open = previous close shares (§0 #7, §6) were in no saved output; R10 reproduced them
   (block C). `out/t2b_eurusd_d_structure.txt` has no producing script; R10 re-derived it exactly (`r10_provenance.py`).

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
- **EURUSD_D open = previous close by year (block C):** 0.80-0.81 (2002-2012; Mon-Thu stamps 1.00, Sunday-stamped
  reopen bars 0.02), 0.981 (2013), 1.000 (2014-2023, 0.996 in 2019), 0.477 (2024), 0.015 (2025), 0.014 (2026), matching
  the document.
- **Conversions:** EURUSD 1h ATR 141 pipettes at 1.17 = 12.1 bp; 6E 31.3 ticks × 0.00005 = 15.65 pips = 13.5 bp.
- **T18** (1h GM 0.37 vs fixed-pip 3.91 pp; 15m ATR14 0.41 vs 5.92 pp) and **T9** (rollover hour 0.65×; Sunday 17:00
  reopen in 40/42 and 49/51 weeks): byte-identical re-runs.
- `request.currency_rate` can repaint, and `syminfo.type` has no "cfd" value: both confirmed in the docs mirror.

### Residual concerns
- The BIS $9.6 trillion figure, settlement (T+1/T+2) and swap conventions remain search summaries or unverified.
- All FX-specific experiments except X07 (run as T18) are NOT RUN; feed-dependence claims rest on one vendor's history.
- Spot FX volume statements rest on two EURUSD files from one feed; other pairs and feeds are untested.
- Forwards and FX swaps (spec §2.1) are covered only as carry mechanics (§3), with no data.
