# 23 · Futures: Contract Mechanics, Scales, Carry, Rolls, Sessions and What APEX Must Adapt

> **R-106 note (added 2026-12-17, Phase 3b completeness pass).** This document predates the user decision of
> 2026-12-16 recorded as ARCH §20.2 R-106: BUY/SELL is removed completely. M19 Setup Engine, M22 Risk Assessment
> and M23 Signal Engine are not built, BUILD_PLAN S13-S15 are removed, and the default chart shows the DOL target
> only. Wherever this text treats setups, signal markers, stops, costs or fills for trades, trade ledgers, risk
> panels or those three modules as engine design, read it as research and history; R-106 governs. Its measurements
> are unchanged.

APEX ∞ knowledge base, folder 23. Role: R4a asset-class specialist. Key: `K4_asset_classes`.
Governing spec: `dev-notes/brief/APEX_INFINITY_SPEC.md` Part II §2.1 (instruments), Part XVI §24 (universal engine,
normalisation by instrument), Part XXI §29 tests 6-12 (gap, rollover, tick size, overnight, DST, holiday, asset class).
Companion documents in this key: `24_FOREX/FOREX.md`, `25_COMMODITIES/COMMODITIES.md`, `26_EQUITIES/EQUITIES.md`,
`27_CRYPTO/CRYPTO.md`. This document is the anchor of the five: the unit system (§2), the timeframe law (§3) and the
normaliser test (§4) apply to every asset class and are not repeated in the others.

Written 2026-11-30. It **builds on and does not repeat** `apex/MARKET_KNOWLEDGE_BASE/01_market_mechanics.md` (written by
the same role, cited as **[atlas 01]**: instrument normalisation layer, session templates and DST, measured bars-per-day
clock, gap-through guard, gap-aware ATR, roll handler, volume-trust weights, `syminfo` audit of the frozen v2 engine)
and `16_futures_execution.md` / `17_risk_transaction_costs.md` (**[atlas 16]**, **[atlas 17]**: fills, slippage, costs).
Where atlas 01 already established a mechanism, this document cites it and adds new measurements.

**Evidence tags.**
- **[K4-Tn]**: a test run for this document. Code: `apex/validation/python/kb/K4_asset_classes/` (`tN_*.py`), outputs
  in its `out/` folder, summary in `out/RESULTS.md`. Predictions were pre-registered in `PREREG.md`
  (SHA-256 `093d58d3a6b19f1b11388cf50832bf4ddd21c4e4eac991c0f4ed61529f495ffd`, written 14:56 UTC 2026-11-30 before
  any result). Every deviation is listed in RESULTS.md. Tests T11-T18 (`PREREG2.md`, SHA-256 `3b083845…a11245`) and
  T19-T22 (`PREREG3.md`, SHA-256 `21e5d904…ff71cd`) were added for docs 24-27; the ones that touch futures are cited
  here as well.
- **Revision 2026-12-03 (resume pass):** the §8 weekend-gap maximum and the §13 risk table were corrected after K4-T12
  showed that the 17.7-ATR "weekend gap" was a 239-hour vendor data hole; T11 (energy report clock), T12 (micro vs
  parent), T16 (MBT basis) and T21 (implied-volatility context of the test window) were added to §0, §8 and §10.
- **Revision 2026-12-10 (R10 red team):** the §8 daily-halt column was recomputed (the original counted ordinary
  hour-to-hour opens as halts), the events longer than 80 h were split into vendor data holes and exchange-holiday
  weekends, the CL roll step was relabelled as a raw weekend-reopen jump, and the micro/parent volume ratios were
  qualified. Details are in the closing "Red-team review (R10)" section; the code is in
  `apex/validation/python/kb/K4_asset_classes/r10/`.
- **[atlas NN]**, **[E-n]** (`apex/research/experiments/`), **[study: x]** (`brief/study/x.final.md`): earlier verified
  project work, cited as such.
- **[docs]**: the local Pine v6 reference mirror (`docsrc/jabez4jc_pinescriptv6/reference/*.md`), opened in this session.
- **[verified-web, atlas 01]**: CME contract-spec pages opened by the atlas-01 pass on 2026-11-28 (ES, MES, NQ, MNQ, YM,
  RTY, GC, SI, CL). **[search-summary]**: a web-search result summary; the primary page was **not** opened (in this
  session cmegroup.com, bis.org, investor.gov, binance.com and arxiv.org were outside the allowed network).
  **[loader]**: tick size / point value from `apexdata.py` metadata (tick grid checked against the data at build time;
  point values marked "unverified until checked against CME pages" by the loader's own docstring).
- **Source types:** official documentation (exchange, regulator, TradingView), peer-reviewed, educational, practitioner
  hypothesis. **Evidence levels (spec §1.3):** L1 observed, L2 derived measurement, L3 objectively defined event,
  L4 model interpretation, L5 discretionary hypothesis (never presented as fact).

**Data used** (all through `apexdata.load(id, tf, clean=True)`; off-contract, excluded and stale bars dropped):
- TopstepX-sourced CME/CBOT/NYMEX/COMEX 1-minute OHLCV for 50 roots incl. micros (most 2026-01-20 → 2026-04-15; FX,
  NKD, QM, rates from 2026-02/03), vendor 1h files back to 2025-03-21 for ES, NQ, MES, MNQ, MYM, M2K, SI, SIL (CL from
  2025-06-01). Unadjusted, vendor-stitched front contract; roll rule undocumented. GC/MGC/PL 1h are built from 1m
  (the vendor 1h file splices two contract months and is excluded) **[loader]**.
- NQL: NQ 1-minute back-adjusted, 2022-12-26 → 2025-12-11 (1,048,575 bars).
- SPX daily 1999-2026 (for the ES basis).
- **Window caveat:** 2026-01-20 → 2026-04-15 was unusually volatile for energy and metals (CL annualised 86%, SI 98%,
  PL 83% **[K4-T1b]**; one cross-asset shock on 2026-03-23 07:05 New York, §8). Confirmed independently by the published
  implied-volatility indices: the window medians of OVX (crude) and GVZ (gold) sat at the 98.4th and 99.3rd percentile
  of their 2009-2025 history, VIX at the 66.7th **[K4-T21]**. Every level number below is
  window-specific; the **ratios, laws and rankings** are the transferable content.

---

## 0. Executive summary

| # | Question | Answer from the data | Evidence |
|---|---|---|---|
| 1 | Can one tick threshold serve all futures? | No. Median 1h ATR spans **5.7 ticks (ZC) to 556 ticks (HO)**, a ratio of 98 across 36 parent roots. At 1m, 21 of 36 roots move less than 4 ticks per ATR (coarse grid), at 1h none do. | [K4-T1] P1.1 PASS |
| 2 | Can one percentage threshold serve all futures? | No. Median 1h ATR spans **3.0 bp (ZT) to 147.5 bp (HO)**, ratio 49. One universal %-of-price threshold leaves only **21%** of roots within 5-15% exceedance. | [K4-T1] P1.2, [K4-T2] P2.2 |
| 3 | Does an ATR multiple travel across instruments and time? | Yes. One universal k on ATR14 keeps **all 34** roots between 7.8% and 12.3% exceedance (target 10%). Over time, the better of ATR14/ATR100 keeps out-of-sample quarterly exceedance at a **mean absolute deviation of 0.4-1.4 pp** from target on NQL, BTC, ES, NQ, SI, CL (single quarters 5.2-13.0%); a fixed point threshold deviates by 3.6-41 pp on average (single quarters 0.7-84%). | [K4-T2] P2.1, P2.2 PASS |
| 4 | How does ATR scale with timeframe? | ATR ∝ (bar minutes)^b with **b = 0.548** median (IQR 0.533-0.559; 35/36 roots in [0.40, 0.60]) from 5m to 4h, i.e. slightly faster than √time. Livestock (0.445-0.462) and corn (0.487) are slower because their sessions are short. A random-walk simulation shows that bars containing few price changes understate range (discrete-monitoring bias, constant 0.5826), which steepens the measured exponent. | [K4-T1] P1.3 PASS, [K4-T0] |
| 5 | Is the futures basis the cost-of-carry convergence the textbook describes? | Yes, strongly. ES − SPX, as a fraction of spot, is linear in time to expiry within every contract: **R² 0.90-0.99**, implied annual (r − q) **3.34-3.92%** in five contracts (pooled within-segment R² 0.977). | [K4-T5] P5.1, P5.2 PASS |
| 6 | How big are roll steps on an unadjusted continuous chart? | ES +49.6 to +58.7 points per quarter (**+75 to +94 bp, 2.0-4.9 ATR1h**); NQ +229 to +270 (+95 to +107 bp, 2.1-4.2 ATR1h); CL −1.50 (−228 bp; a raw jump at a Sunday reopen after 50 h, so it mixes the roll with the weekend move: sign only, see §5 E); SI +0.485 (+128 bp, contango). | [K4-T5], loader roll table; R10 |
| 7 | Weekend gaps vs daily-halt gaps? | Weekend median 0.30-0.91 ATR1h by class vs a true 30-120 min daily halt 0.06-0.15 ATR1h (R10 recomputation: the originally reported 0.009-0.029 were mostly ordinary hour-to-hour opens, §8 E). P4.1 holds in all 4 evaluable classes; the weekend gap is 5-9× the halt gap, not 17-77×. | [K4-T4] P4.1 PASS (R10 re-run) |
| 8 | Are returns fat-tailed in every class? | Yes. Excess kurtosis of 1h log returns > 3 in **17/17** datasets with ≥ 1,000 bars (ES 105, CL 93, NQL 67, SI 40, BTC 36). | [K4-T6] P6.1 PASS |
| 9 | Is a mean-of-squares intraday volatility clock stable over 2-3 months? | **No.** Split-half r ≥ 0.80 for only 5/34 roots: one 5-minute shock (2026-03-23 07:05 NY, CL −13.1%) dominates. A median-based clock is stable for index futures (r 0.96-0.98) but not for coarse-grid rates. Class templates still differ (within-class r 0.87 vs between-class 0.60). | [K4-T3] P3.1 FAIL, P3.2 PASS; [K4-T3b] post-hoc |
| 10 | Is futures volume informative about activity? | Yes. Deseasonalised log volume vs log range, Spearman ρ ≥ 0.5 for 28/31 liquid roots (median 0.587; index 0.74, metals 0.73, energy 0.67, rates 0.56, FX 0.51). | [K4-T7] P7.1 PASS |
| 11 | Do limit or halt fingerprints show in the 1m data on crash days? | On the four NQ days in 2022-25 with ≥ 5% moves from the prior 15:59 NY close (2025-04-03/04/09/10), there were **no** 2-10 minute data holes and no flat-bar runs. Max overnight drop 6.70%, below the 7% overnight limit (limit rule: search-summary; reference price approximate). | [K4-T6] descriptive |
| 12 | Was the test window normal? | Not for energy and metals: the window medians of the published implied-volatility indices were at the **98.4th (OVX, crude) and 99.3rd (GVZ, gold) percentile** of 2009-2025; VIX was at the 66.7th. Level numbers for CL, GC, SI, PL are crisis levels; equity-index levels are ordinary. | [K4-T21] P21.1-3 PASS |
| 13 | Does a scheduled report show in the clock? | Report-slot 5m bars are large (CL 10:30 NY 1.74× the median daytime bar, NG 2.82×), but the weekday contrast (report day vs other days) was **not** significant with 9-13 report days per root. | [K4-T11] P11.1-4 FAIL (low power) |

**Decisions for APEX** (§11 for the full table): INCLUDE-CORE the unit system (ticks + ATR + granularity regime),
ATR-multiple thresholds (never points or %), the measured timeframe exponent instead of √time constants, the roll
handler and gap guard of atlas 01, robust (median-based) volatility clocks learned per symbol, fat-tail-aware
thresholds; INCLUDE-OPTIONAL the roll-step notice and settlement/expiry notices; RESEARCH-ONLY term-structure state
and basis as features; EXCLUDE margin/leverage readouts and any fixed point/percent constant.

---

## 1. Scope, notation and what a futures contract is

**Notation.** `tk` = minimum tick (`syminfo.mintick`), `pv` = point value (`syminfo.pointvalue`), `TV = tk·pv` tick value,
`A_t` = Wilder ATR(14) at the close of bar t, `G_t = A_t/tk` granularity, `S` spot, `F` futures price, `T` years to
expiry, `r` financing rate, `q` dividend/income yield, `u` storage cost, `y` convenience yield, `b = F − S` basis.

**A futures contract** is an exchange-listed, centrally cleared agreement to buy or sell a standardised quantity of an
underlying at a future date, marked to market daily against a settlement price (official documentation: CME contract
specifications, [verified-web, atlas 01]). Three properties matter to APEX:
1. **Standardisation** gives a fixed tick grid and multiplier: every price is a multiple of `tk`, every money amount a
   multiple of `TV` (L1).
2. **Expiry** means a chart of "ES1!" is a splice of different contracts; the splice is a vendor decision (L1 for the
   prices, L2 for the jump).
3. **Central clearing on one venue** makes volume complete for that contract (contrast FX, equities, crypto) (L1).

---

## 2. The futures unit system: tick, multiplier, notional, micros

### A. Concept
A futures price lives on a grid (`tk`), and one grid step is worth `TV` money per contract. A distance on the chart can be
expressed in points, ticks, money, percent of price or ATR units. Only some of these are comparable across instruments.

### B. Foundation
Exchange contract specifications (official documentation). Facts used by APEX, [verified-web, atlas 01] unless marked:

| Root | Unit (pv) | Tick | Tick value | Settlement | Cycle |
|---|---|---|---|---|---|
| ES / MES | $50 / $5 × S&P 500 | 0.25 | $12.50 / $1.25 | Financial | Quarterly H M U Z, 3rd Friday 09:30 ET |
| NQ / MNQ | $20 / $2 × Nasdaq-100 | 0.25 | $5.00 / $0.50 | Financial | Quarterly |
| YM / MYM | $5 / $0.50 × DJIA | 1.00 | $5.00 / $0.50 | Financial | Quarterly (MYM [search-summary]) |
| RTY / M2K | $50 / $5 × Russell 2000 | 0.10 | $5.00 / $0.50 | Financial | Quarterly (M2K tick value [unverified]) |
| GC / MGC | 100 / 10 troy oz | 0.10 | $10 / $1 | Deliverable | Monthly listing, active bi-monthly |
| SI | 5,000 troy oz | 0.005 | $25 | Deliverable | Monthly listing |
| CL / MCL | 1,000 / 100 bbl | 0.01 | $10 / $1 | CL deliverable, MCL financial [search-summary] | Monthly |
| Others (NG, HO, RB, HG, PL, 6x, Zx, HE, LE, NKD, MBT, MET) | [loader] | data-checked grid | `tk·pv` | see docs 24/25/27 | — |

### C. Mechanism
- The grid is a venue convention. The economic unit is `TV`. A micro contract (MES, MNQ, MYM, M2K, MGC, MCL) trades the
  **same price series** as its parent with one-tenth the multiplier: the chart is the same, only money per tick and
  fixed cost in ticks differ ([atlas 17]: a fixed per-contract fee weighs ~10× more in ticks on a micro).
- The data lab's cross-check confirms the same-price relation: MES vs ES 1m closes equal on 59% of bars, median
  absolute close difference **0 ticks**; NQ vs MNQ median 1 tick (separate order books, so small differences) **[loader
  cross_checks]**.

### D. Mathematics
- `ticks(x) = x/tk`; `cash(x) = x·pv`; notional `N = P·pv`; ATR in money `A·pv`; granularity `G = A/tk`.
- **Invariance.** If the price and tick are both multiplied by c (a contract redenomination, a micro, another
  currency), `G` and `x/A` are unchanged, a fixed-point threshold is not. Verified **[K4-T0]**: G 31.726 = 31.726 after ×37;
  a fixed 0.5-point threshold's exceedance moved from 1.3% to 93.6%.
- Dimensions: `tk` [price], `pv` [money/price], `G` [dimensionless], `x/A` [dimensionless]. Only dimensionless
  quantities may carry universal defaults (spec §24.1 "Do not use a fixed 5-point threshold universally").

### E. Data — the measured scale atlas [K4-T1]
Median ATR14 per timeframe in **ticks (G)**, median 1h ATR in **bp of price** and in **USD per contract**, annualised
volatility (from 1h data **[K4-T1b]**) and the timeframe exponent b (§3). Window 2026-01-20 → 2026-04-15 (FX, rates, NKD
from their first date). Parent roots; micros duplicate their parents within 0-5%.

| Class | Root | G 1m | G 5m | G 15m | G 1h | G 4h | ATR 1h bp | ATR 1h USD | Ann. vol % | b |
|---|---|---|---|---|---|---|---|---|---|---|
| Equity index | ES | 8.4 | 20.0 | 37.7 | 81.8 | 169 | 29.8 | 1,020 | 17.8 | 0.551 |
| | NQ | 39.5 | 93.7 | 173 | 377 | 789 | 38.1 | 1,880 | 22.0 | 0.551 |
| | YM | 12.3 | 31.5 | 61.6 | 139 | 281 | 28.6 | 693 | 17.5 | 0.566 |
| | RTY | 10.5 | 26.9 | 52.6 | 118 | 246 | 45.3 | 589 | 27.8 | 0.573 |
| | NKD | 6.5 | 13.7 | 27.0 | 65.4 | 144 | 61.7 | 1,640 | 34.8 | 0.610 |
| Energy | CL | 8.9 | 22.4 | 44.6 | 101 | 193 | 122 | 1,010 | 86.1 | 0.558 |
| | NG | 3.8 | 9.2 | 17.0 | 36.1 | 71.7 | 115 | 361 | 73.3 | 0.531 |
| | HO | 55.2 | 130 | 248 | 556 | 1,260 | 147 | 2,340 | 96.0 | 0.586 |
| | RB | 30.1 | 70.9 | 131 | 294 | 715 | 100 | 1,240 | 66.6 | 0.596 |
| Metals | GC | 33.9 | 82.6 | 149 | 312 | 633 | 61.1 | 3,120 | 44.2 | 0.526 |
| | SI | 23.3 | 58.6 | 108 | 223 | 478 | 138 | 5,580 | 97.9 | 0.539 |
| | HG | 6.0 | 15.1 | 27.4 | 55.6 | 120 | 48.1 | 695 | 28.5 | 0.533 |
| | PL | 29.5 | 71.6 | 133 | 272 | 572 | 127 | 1,360 | 83.3 | 0.534 |
| FX | 6E | 3.0 | 8.0 | 14.8 | 31.3 | 67.1 | 13.5 | 196 | 7.2 | 0.550 |
| | 6J | 1.6 | 4.1 | 7.4 | 15.6 | 32.6 | 12.3 | 98 | 6.4 | 0.538 |
| | 6C | 1.2 | 3.1 | 6.1 | 12.9 | 25.9 | 8.9 | 65 | 4.4 | 0.544 |
| Rates | ZN | 1.1 | 2.1 | 3.6 | 7.3 | 14.7 | 10.2 | 114 | 5.2 | 0.504 |
| | ZB | 0.8 | 1.8 | 3.2 | 6.6 | 13.4 | 18.0 | 206 | 9.3 | 0.522 |
| | ZT | 0.9 | 2.0 | 3.7 | 8.0 | 16.8 | 3.0 | 63 | 1.8 | 0.546 |
| Grains | ZC | 0.85 | 1.6 | 2.7 | 5.7 | 10.2 | 31.7 | 71 | 18.5 | 0.487 |
| | ZS | 1.5 | 3.6 | 7.0 | 15.3 | 28.1 | 33.0 | 192 | 18.8 | 0.535 |
| | ZW | 1.2 | 2.8 | 5.4 | 12.2 | 23.2 | 52.1 | 152 | 29.1 | 0.546 |
| Livestock | HE | 2.0 | 5.9 | 11.0 | 23.1 | 34.6 | 54.3 | 231 | 14.9 | 0.462 |
| | LE | 5.2 | 13.9 | 24.7 | 50.6 | 76.2 | 53.2 | 506 | 15.4 | 0.445 |
| Crypto futures | MBT | 12.8 | 33.2 | 61.7 | 133 | 281 | 96.7 | 67 | 48.9 | 0.552 |

Full table with all 50 roots (incl. 6B 6A 6S 6N 6M, ZF TN UB, ZL ZM, MET, micros): `out/t1_scale_atlas.txt`.

**Granularity regimes** (atlas 01 bands: coarse G < 4, granular 4-8, fine ≥ 8) among 36 parents **[K4-T1c]**:

| Timeframe | Coarse | Granular | Fine | Coarse roots |
|---|---|---|---|---|
| 1m | 21 | 4 | 11 | NG, all 8 FX, all 6 rates, all 5 grains, HE |
| 5m | 12 | 6 | 18 | 6C, 6M, all 6 rates, ZC, ZS, ZW, ZM |
| 15m | 6 | 7 | 23 | ZB, UB, ZN, TN, ZT, ZC |
| 1h | 0 | 4 | 32 | — |
| 4h | 0 | 0 | 36 | — |

**Long-run drift of the scale (NQL 1h by year)**: median ATR 39.6 → 40.5 → 48.9 → 65.7 points (2022*, 2023, 2024, 2025),
i.e. **G 158 → 263 ticks (+66%)** while ATR in bp stayed 23.7-29.1 **[K4-T1]**. A tick threshold tuned on 2023 NQ is 66%
too tight in 2025; an ATR threshold is unaffected by construction.

### F. Implementation
- **Pine v6:** `tk = syminfo.mintick`, `pv = syminfo.pointvalue`, `G = ta.atr(14)/tk` (all `simple`/`series` as
  documented [docs: reference/syminfo.md:110-147]; `syminfo.mintick = syminfo.minmove/syminfo.pricescale`
  [docs: syminfo.md:118-125]). Granularity regime `gReg = G < 4 ? 0 : G < 8 ? 1 : 2`. Cost: negligible.
- **Offline research form:** `apexdata.meta(id)['tick']`, `['point_value']`; the `t1_scale_atlas.py` routine.

### G. Reliability
The unit identities are exact (L1/L2). Granularity is a measurement (L2): stable in rank across timeframes (the ordering
of roots by G at 1m and 1h correlates almost perfectly by construction of b ≈ 0.55 for all), unstable in level across
regimes (NQL +66% in three years; CL and SI 2026 levels are crisis levels).

### H. Failure
- `syminfo.pointvalue` is the vendor's multiplier: on CFDs and some broker feeds it is 1 and money conversions are wrong
  [docs: syminfo.md:134-147 "For all types of security except futures, the point value is usually equal to 1"].
- A coarse grid (G < 4) makes "equal highs", wick penetration of one tick and exact touches common by arithmetic, not by
  behaviour: at 1m most FX, rates and grain futures live there **[K4-T1c]**; atlas 01 measured exact-touch share ≈ 2.1/G.
- Micros: identical prices but thinner books; prints can differ by a tick from the parent (NQ/MNQ median 1 tick).

### I. Validation (pre-registered for Phase 6)
**K4-X01 coarse-grid suppression.** H: on bars with G < 4, the share of "equal-high" clusters (tolerance
`max(1·tk, 0.10·A)`) whose later sweep outcome differs from a random level at equal distance is no larger than on G ≥ 8
bars. Data: ZN/ZC/6E 1m-15m vs ES/NQ/CL 1m-15m. Metric: logit of "swept before opposite" on log distance + cluster flag,
coefficient of the flag by regime. Pass: CI of the flag coefficient includes 0 in the coarse regime (supports suppressing
the cluster bonus there). Status: NOT RUN.

### J. APEX integration
- **M02 Instrument Normalization: INCLUDE-CORE.** Unit system; `gReg` exported to M04/M05 (tolerances), M19/M22 (fill
  certainty and cost-to-risk), M25 (labels with `format.mintick`).
- Rule: every user-facing threshold input is in **ATR units** (optionally with a tick floor); there are no point inputs.
- **M05 Liquidity Clustering:** in `gReg = 0` the equal-level tolerance collapses to the tick floor, so clustering is
  disabled or requires ≥ 3 touches (K4-X01 decides).

### K. Sources
CME contract-spec pages [verified-web, atlas 01] (official documentation); Pine v6 reference mirror `syminfo.md`
[docs] (official documentation); `apexdata.py` metadata and cross-checks [loader]; [K4-T0], [K4-T1], [K4-T1b], [K4-T1c].

---

## 3. The timeframe law: how volatility scales with bar length

### A. Concept
How large is a "normal" bar on 4h compared with 5m? A diffusion predicts range ∝ √(duration). APEX needs this to set
horizon-dependent tolerances, to translate a level's distance between timeframes and to define "a large bar" on any chart
(spec §24.3: "do not assume that a pattern defined on a one-minute chart has the same statistical meaning on a daily
chart").

### B. Foundation
Brownian scaling (educational/textbook): for a driftless Brownian motion with volatility σ, the expected range over
time τ is `E[R] = √(8/π)·σ√τ ≈ 1.596 σ√τ`. For a **discretely monitored** walk of n Gaussian steps the expected maximum
is approximately `σ(√(2n/π) − β)` with `β = −ζ(1/2)/√(2π) ≈ 0.5826` (the discrete-monitoring correction known from
barrier-option pricing; the constant was derived here and checked numerically, the literature reference was not opened:
[unverified source], [K4-T0] verified).

### C. Mechanism
Three effects push the measured exponent away from 0.5:
1. **Discreteness.** Bars with few price changes understate their own range (the walk is only observed at trades), so
   short bars are too small relative to long ones and the slope is steeper than 0.5. Simulation **[K4-T0]**: slope 0.650
   with 1 step per base bar, 0.547 with 10 steps, **0.509 with 200 steps**; the discrete formula matches the simulated
   mean range within 3.2% at n = 10 and ≤ 0.6% for n ≥ 40.
2. **Intraday seasonality.** The median 5m bar is an overnight bar; the median 4h bar mixes quiet and active hours.
   Ratios of medians therefore mix clocks (see §8).
3. **Session truncation.** Markets with short day sessions (livestock 08:30-13:05 CT, grains split session) cap the 4h
   bar, flattening the slope.

### D. Mathematics
`log A(m) = a + b·log m` fitted across m ∈ {5, 15, 60, 240} minutes on per-root medians. Use: `A(m₂) ≈ A(m₁)·(m₂/m₁)^b`.
With b = 0.55 instead of 0.5, translating a 5m ATR to 4h differs by `48^0.05 = 1.21`: a 21% error if √time is assumed.

### E. Data — results [K4-T1]
- **b = 0.548 median, IQR 0.533-0.559, 35/36 roots in [0.40, 0.60]** (P1.3 PASS). Lowest LE 0.445, HE 0.462, ZC 0.487
  (short or split sessions); highest NKD 0.610, RB 0.596, MCL 0.607. BTC (24/7) 0.561. ZN 0.504.
- From 1m to 5m the exponent is 0.552 median (IQR 0.528-0.588), consistent with discreteness at 1m for coarse grids.

### F. Implementation
- **Pine:** never hard-code √(ratio). Measure: `b̂ = math.log(ta.sma(atrHTF,N)/ta.sma(atrLTF,N)) / math.log(mHTF/mLTF)`
  is not available bar-by-bar without requests, so ship **b = 0.55** as the default horizon exponent with an input, and
  use measured bars per day (atlas 01) for day/week horizons. One `request.security` of the HTF ATR (with `[1]` +
  `lookahead_on`, [atlas 18]) can calibrate b on the chart if the budget allows.
- **Offline:** `t1_scale_atlas.py`; refit b per asset class in Phase 6 on longer data.

### G. Reliability
Strong across classes in one window (35/36). Stability across years is not tested here (only one window for most roots);
NQL year-by-year is a candidate (§I).

### H. Failure
Session-limited charts (RTH-only, stocks) and split sessions; 1m bars on coarse grids; days with a single dominant shock.

### I. Validation
**K4-X02.** H: b fitted on 2023 NQL equals b on 2025 NQL within ±0.03 and the 2026 TopstepX NQ value within ±0.03.
Pass: both differences inside the band with day-block bootstrap CIs. Status: NOT RUN.

### J. APEX integration
**M09 Volatility / M20 Forecast / M13 HTF: INCLUDE-CORE** as a constant `b = 0.55` (input, range 0.45-0.62) replacing
every `math.sqrt(tfRatio)` in the frozen v2 engine (atlas 01 §5.2 lists `hmD`, `hmW`, `f_tfRatio`). The forecast cone of
E1 already uses empirical horizon quantiles, which embed the true scaling; the exponent is for cross-timeframe
**tolerances and distances**, not for the cone.

### K. Sources
[K4-T0], [K4-T1]; Brownian range formula (educational, textbook); discrete-monitoring constant (derived; literature not
opened, [unverified source]).

---

## 4. Normalisation: why ATR units and not points or percent

### A. Concept
Every APEX threshold (sweep depth, displacement, equal-level tolerance, "large bar", stop buffer, target distance) must
mean the same thing on NQ, ZC, 6E and BTC, today and in three years. The choice of denominator decides whether it does.

### B. Foundation
Spec §24.1 ("Do not use a fixed 5-point threshold universally") and §8.3 (standardisation without leakage); E4 chose
`√(ATR14·ATR100)` as the probability-surface unit [E4]; atlas 01 defined mixed tolerances `max(k_t·tk, k_a·A)`.

### C. Mechanism
Volatility clusters and trends in level (NQ ATR +66% in three years; BTC 1h ATR in bp ranged 50-124 across years
**[K4-T1]**). A fixed point threshold silently changes meaning with the price level and the volatility regime; a percent
threshold fixes the price-level drift but not the volatility drift nor the cross-instrument difference (ZT 3 bp vs HO
147 bp per hour); an ATR threshold scales with both.

### D. Mathematics
Target `y_t = |C_t − C_{t−1}|`; normaliser `n_{t−1}` ∈ {FIXED = 1, PCT = C_{t−1}, ATR14_{t−1}, ATR100_{t−1},
GM = √(ATR14·ATR100)_{t−1}}. Calibrate `k = Q₀.₉₀(y/n)` on the first 25%; out-of-sample exceedance per calendar quarter
(or 4 blocks) `e_q = P(y > k·n)`; score `mean |e_q − 0.10|`. Cross-instrument: one pooled `k` per normaliser; share of
roots with `e ∈ [5%, 15%]`.

### E. Data — results [K4-T2]
Score in pp (lower = more stable); [min, max] block exceedance:

| Dataset | FIXED | PCT | ATR14 | ATR100 | GM |
|---|---|---|---|---|---|
| NQL 1h (9 quarters) | 7.09 [8.9, 28.3] | 4.43 | **0.88** [8.4, 10.8] | **0.84** | 1.07 |
| BTC 1h 2016+ (33 quarters) | 40.93 [0.7, 83.8] | 5.87 | 1.42 [6.4, 13.5] | **1.36** | 1.40 |
| ES 1h | 4.92 | 6.93 | **0.53** | 0.86 | 0.83 |
| NQ 1h | 3.64 | 6.24 | **0.36** | 0.94 | 0.60 |
| SI 1h | 34.23 [6.6, 73.0] | 18.92 | **0.40** [10.0, 10.7] | 2.39 | 1.52 |
| CL 1h | 13.44 [3.5, 53.9] | 10.27 | **1.12** | 1.89 | 2.01 |
| SPX 1D (83 quarters) | 24.88 | 8.91 | **3.82** | 7.43 | 5.40 |
| GOOG 1D | 10.93 | 8.41 | **2.61** | 5.01 | 3.88 |
| EURUSD_D (vendor splice) | 8.46 | **7.71** | 7.83 | 7.92 | 7.87 |

- **P2.1 PASS:** ATR14-or-GM beats FIXED 9/9 and PCT 8/9. The one loss (EURUSD_D) is a vendor-splice artefact that no
  normaliser can repair (RESULTS Deviation 3; doc 24 §6).
- **P2.2 PASS:** universal k: **ATR14 100% of 34 roots in [5%, 15%] (range 7.8-12.3%)**, ATR100 100% (7.1-14.4%),
  GM 100% (7.2-12.8%), **PCT 21% (0.0-38.5%)**.
- ATR14 beats ATR100 on intraday futures for this one-bar target (it adapts faster to regime shifts such as SI's 2026
  surge: ATR100 2.39 vs ATR14 0.40 pp); ATR100 is marginally better on the long NQL/BTC series. GM sits between.

### F. Implementation
- **Pine:** `a14 = ta.atr(14)`, `a100 = ta.atr(100)`, `gm = math.sqrt(a14*a100)`; every threshold `thr = k·a14[1]`
  (lagged, so the bar being judged does not set its own yardstick) with an optional tick floor `math.max(kT·tk, thr)`.
  Gap bars: use the gap-aware ATR on session-limited charts (atlas 01).
- **Offline:** `t2_normalisers.py`.

### G. Reliability
High (9 datasets, 34 roots, 5 asset classes, 1999-2026). Limitation: the target is a one-bar move; for multi-bar
targets GM may win (E4's choice for the first-passage surface stands; this test does not contradict it).

### H. Failure
- Immediately after a volatility jump, ATR lags: the first bars of a shock exceed thresholds en masse (SI block max
  15.4% for ATR100). Use ATR14 for event-type thresholds and GM for probability surfaces.
- Gap bars inflate ATR on session-limited charts (atlas 01, gap-aware ATR).
- A vendor definition change (EURUSD_D) breaks every normaliser.

### I. Validation
**K4-X03.** Repeat T2 for 3-bar and 12-bar targets and for the sweep-depth distribution of E6 on all 34 roots; pass if
ATR14 or GM keeps ≥ 90% of roots in [5%, 15%] for every target. Status: NOT RUN.

### J. APEX integration
**M02 + M15 Feature Registry: INCLUDE-CORE.** Registry rule: every price-distance feature is stored in ATR14 units
(events, tolerances) or GM units (probability surfaces); fixed-point and percent inputs are **EXCLUDED** (spec §35.13,
§35.17). Red-team tests §29.4/§29.5 (extremely low/high ATR) must use synthetic series scaled ×0.01 and ×100.

### K. Sources
[K4-T2]; [E4] (GM unit); spec §8.3, §24.1.

---

## 5. Expiration, settlement, continuous contracts and roll steps

### A. Concept
A contract stops trading on its last trading day and settles either financially (cash against a final settlement
value) or by delivery. Continuous charts (ES1!) splice successive contracts; on an **unadjusted** chart the splice is a
price jump nobody traded (L2 artefact).

### B. Foundation
Contract specs (official documentation, [verified-web, atlas 01]): index futures stop at 09:30 ET on the 3rd Friday of
the quarterly month and settle to a special opening quotation; CL's last trade is 3 business days before the 25th of the
prior month; GC/SI deliver. TradingView continuous symbols are unadjusted by default; back-adjustment is a chart or
`ticker.modify(..., backadjustment = backadjustment.on)` option [docs: reference/ticker.md:130-160] and
[study: asset_specific C2] (vendor support article, search-summary).

### C. Mechanism
The jump equals the spread between the new and old contract at the switch, i.e. the carry over the roll interval
(§6) plus any move during a closed period if the switch coincides with a session break.

### D. Mathematics
Step `Δ = F_new − F_old ≈ S·(r − q)·Δτ` for an index (Δτ ≈ 0.25 y); for commodities `≈ S·(r + u − y)·Δτ`. Size in ATR:
`Δ/A1h`. Sign: + contango, − backwardation.

### E. Data — results [K4-T5] (confirmed switches from the loader's roll table; evidence types: adjacent-bar jump, volume
regime change, reference step against SPX or back-adjusted NQL, residual against ES's market move)

| Root | Switch (UTC) | Step | bp of price | ATR1h |
|---|---|---|---|---|
| ES | 2025-05-22 00:00 | +54.85 | +93.6 | +2.90 |
| ES | 2025-09-01 00:00 | +51.47 | +79.3 | +4.88 |
| ES | 2025-12-14 23:00 | +58.65 | +85.8 | +3.22 |
| ES | 2026-03-15 22:00 | +49.56 | +74.8 | +1.97 |
| NQ | 2025-06-08 22:00 | +229.25 | +105.1 | +3.15 |
| NQ | 2025-09-01 00:00 | +234.25 | +99.5 | +4.20 |
| NQ | 2025-12-14 23:00 | +270.17 | +107.2 | +2.81 |
| NQ | 2026-03-15 22:00 | +230.50 | +94.7 | +2.10 |
| CL | 2026-02-01 23:00 | −1.50 | −228.2 | −2.37 |
| SI | 2025-08-21 00:00 | +0.485 | +128.0 | +4.38 |

- Equity-index steps are positive (r > q) and **NQ's are larger in bp than ES's** (95-107 vs 75-94 bp per quarter),
  consistent with a lower dividend yield on the Nasdaq-100 than on the S&P 500 (dividend yields: [unverified]).
- The vendor switched ES on 2025-05-22 (4 weeks before expiry) but 5 days before expiry in Dec/Mar: **vendor roll dates
  are irregular** and cannot be tabled.
- One step = 2-5 hourly ATRs: on an unadjusted chart it creates artefact FVGs, sweeps and displacement (atlas 01).
- **R10 caveat on the CL row.** The loader sizes the CL step as the *raw jump at a session open* and its only evidence is
  a volume-regime change; the bar follows a 50-hour weekend closure. The −1.50 therefore contains the genuine weekend
  move: 2.37 ATR1h sits at the 85th percentile of CL weekend gaps in this window (14.6% of 41 CL weekend events are as
  large) [`r10/r10_checks.py` block E]. Its sign agrees with backwardation, but it is not a roll size. The other rows are
  cleaner: ES steps are measured against SPX, NQ steps as the jump minus β × the ES move, and the SI step as an
  adjacent-bar offset against SIL.

### F. Implementation
Atlas 01's roll handler (one back-adjusted twin request; `rollJ = Δ(close − cAdj)`; suppress structure on the roll bar
and the next two; exclude from ledgers). Non-continuous symbols: `syminfo.expiration_date` (start of last day; na on
continuous symbols [docs: syminfo.md:76-80]); `syminfo.current_contract` names the underlying contract on continuous
symbols [docs: syminfo.md:29-35]: a change of `syminfo.current_contract` is **not** usable as a historical roll flag
because it is a `simple string` (one value for the whole history).

### G. Reliability
The mechanism is exact; detection depends on the twin request being available (CME continuous symbols; other venues
unverified).

### H. Failure
Live rolls are only visible after a chart reload [study: asset_specific §1.10]; feeds that interleave contract months
(GC 1h vendor file: excluded) produce dozens of false "rolls" (36 candidate steps flagged on GC in the loader table).

### I. Validation
Atlas 01 R4A-X03 (artefact count before/after) and R4A-X18 (roll-step forecast). Added **K4-X04**: on the 8 confirmed
ES/NQ steps, the step predicted from the pre-switch basis trend of §6 (`S·(r−q)̂·Δτ`) matches the measured step within
10 bp. Status: NOT RUN (needs the second-month series).

### J. APEX integration
**M01 Data Integrity: INCLUDE-CORE** (roll handler, Phase 1 of atlas 01). Roll-step notice: INCLUDE-OPTIONAL.

### K. Sources
[K4-T5]; loader roll table (`apexdata.meta(root)['rolls']`); [atlas 01]; Pine docs `ticker.md`, `syminfo.md` [docs].

---

## 6. Basis and cost of carry: the one futures relation that is (almost) deterministic

### A. Concept
The basis `b = F − S` is the price of carrying the underlying from today to expiry. It must converge to 0 at expiry.

### B. Foundation
No-arbitrage cost of carry (educational/textbook): `F = S·e^{(r + u − q − y)T}`; for an index `F ≈ S·(1 + (r − q)T)`.
Linearisation error ≤ 0.78 bp of S for |r − q| ≤ 5%, T ≤ 0.25 y **[K4-T0]**. Commodity term structure and its return
component are documented in the literature (Gorton & Rouwenhorst 2006, Financial Analysts Journal 62(2); Levine, Ooi,
Richardson & Sasseville 2017, NBER w22793: carry is the dominant component of commodity futures returns 1877-2015)
[search-summary; peer-reviewed / working paper; not opened].

### C. Mechanism
Arbitrageurs buy the cheaper leg and sell the dearer one (cash-and-carry), so the basis tracks the financing rate minus
the yield. At expiry the futures settles to the spot (the special opening quotation for index futures), so the basis
reaches zero mechanically.

### D. Mathematics
`b_t/S_t = α_c + (r − q)_c·τ_t + ε_t`, one intercept per contract c, `τ = (expiry − t)/365`. The slope is the implied
annual carry; the intercept absorbs the 16:00 timing mismatch and dividend seasonality.

### E. Data — results [K4-T5]
ES 1h bar closing 16:00 NY minus the SPX daily close, 265 days, five contracts:

| Contract (expiry) | Days | τ range (days) | Implied r − q % (SE) | R² | Median basis (pts) | Residual SD (bp) |
|---|---|---|---|---|---|---|
| M25 (2025-06-20) | 43 | 30-91 | 3.705 (0.169) | 0.923 | 25.7 | 5.3 |
| U25 (2025-09-19) | 68 | 21-120 | 3.549 (0.058) | 0.983 | 41.1 | 3.8 |
| Z25 (2025-12-19) | 72 | 7-108 | 3.476 (0.039) | 0.991 | 37.5 | 2.7 |
| H26 (2026-03-20) | 60 | 7-95 | 3.339 (0.072) | 0.974 | 27.6 | 3.9 |
| M26 (2026-06-19) | 22 | 65-95 | 3.921 (0.302) | 0.899 | 42.6 | 3.5 |

P5.1 PASS (all slopes in [1%, 5%]); **P5.2 PASS (pooled within-segment R² = 0.977)**. The implied rate drifts down
3.71 → 3.34% through 2025 (consistent in sign with policy-rate cuts in late 2025 [unverified]) and the short M26 segment
is imprecise (SE 0.30). Median absolute day-to-day basis change: 2.17 points.

### F. Implementation
APEX cannot observe the spot of most futures in Pine without a second request (cash indices trade RTH only and have
stale opens, doc 26). The relation is used **offline** to (a) predict the next roll step, (b) explain why
back-adjusted and unadjusted levels differ, (c) sanity-check vendor data.

### G. Reliability
Very high for equity indices (deterministic arbitrage relation); lower for commodities (convenience yield moves with
inventories) and absent for spot FX/crypto (FX forwards follow interest parity; perpetuals use funding, doc 27).

### H. Failure
Expiry week (thin front month), special dividends, stale cash prints, vendor switches.

### I. Validation
**K4-X05.** Out-of-sample: fit the slope on the first 60% of a contract's days; predict `b/S` for the rest; pass if the
median absolute error < 3 bp on ≥ 4/5 contracts. Status: NOT RUN (data in hand; deferred to Phase 6).

### J. APEX integration
Basis/term structure as a **directional or ranking feature: RESEARCH-ONLY** (no evidence it ranks liquidity targets;
[atlas 01] same verdict). Carry arithmetic for the roll notice: INCLUDE-OPTIONAL (M01).

### K. Sources
[K4-T0], [K4-T5]; cost-of-carry (textbook); Gorton & Rouwenhorst (2006), Levine et al. (2017) [search-summary].

---

## 7. Margin, leverage and daily settlement

- **A/B.** Clearing houses mark positions to the daily settlement price; initial and maintenance margins are set by the
  clearing house and raised by brokers (official documentation; values change over time and are not in any feed).
- **C.** Margin is collateral, not cost; leverage `L = N/margin`. A losing position below maintenance is called or
  liquidated: a path-dependent risk that a bar chart cannot show.
- **D.** `N = P·pv·q`; e.g. ES at 6,850 × $50 = $342,500 per contract (median ES price of the window **[K4-T1b]**);
  MES $34,250. One 1h ATR on ES = $1,020 per contract, on MES $103 **[K4-T1]**.
- **E/F.** `syminfo.pointvalue` gives `N`; margins are user inputs only; the strategy twin must set `margin_long/short`
  [docs: reference/strategy.md] (atlas 01).
- **G/H.** Margins change with volatility (more in a crisis), so any displayed leverage is stale.
- **I.** Unit test only (notional readout = hand calculation).
- **J.** On-chart margin/leverage readout: **EXCLUDE** (unobservable; invites over-sizing). Notional inside atlas 17's
  optional size readout only.
- **K.** CME specs [verified-web, atlas 01]; Pine docs [docs].

---

## 8. Sessions, daily halts, weekends, holidays and the intraday volatility clock

### A. Concept
CME Globex trades Sunday 18:00 → Friday 17:00 New York with a daily 17:00-18:00 halt (most products); grains and
livestock trade shorter, split sessions. The volatility of a bar depends strongly on the hour (the "clock").

### B. Foundation
CME specs [verified-web, atlas 01]; loader session templates (CME_GLOBEX, CME_GRAINS 19:00-07:45 + 08:30-13:20 CT,
CME_LIVESTOCK 08:30-13:05 CT; template **checked against the data** at build time [loader]); intraday U-shapes in
volatility and activity are long documented (e.g. Andersen & Bollerslev 1997 on intraday periodicity [unverified;
not opened]); [study: asset_specific], [study: session_stats].

### C. Mechanism
Information arrives on a schedule (cash opens, data releases at 08:30 ET, settlement windows, foreign opens), and
participation follows local business hours.

### D. Mathematics
Clock `c_s = E[r²|slot s] / Σ_s E[r²|slot s]` over 48 half-hour New-York slots; robust version
`c_s ∝ median(|r| | s)²`. Gap-bar returns excluded. Split-half stability `corr(c^{(1)}, c^{(2)})`.

### E. Data — results
**Gaps [K4-T4]** (|open − previous close| in units of the pre-gap 1h ATR14; 1h files back to 2025-03 where available):

| Class | True daily halt (closed 30-120 min) median / p90 / n | Weekend median / p90 / P(>1 ATR) / n | Split-session break (2-40 h) median / n | Ordinary hour-to-hour open median / n |
|---|---|---|---|---|
| Equity index | 0.078 / 0.318 / 544 | **0.691** / 3.13 / 40% / 139 | 0.111 / 20 | 0.009 / 15,202 |
| Energy | 0.104 / 0.452 / 270 | **0.911** / 5.05 / 46% / 67 | 0.175 / 9 | 0.024 / 7,302 |
| Metals | 0.058 / 0.211 / 318 | **0.304** / 1.55 / 15% / 81 | 0.105 / 11 | 0.018 / 8,962 |
| FX futures | 0.110 / 0.428 / 192 | 0.486 / 2.78 / 28% / 40 (5 per root) | — | 0.029 / 4,768 |
| Rates | 0.114 / 0.275 / 192 | 1.067 / 3.20 / 55% / 42 (7 per root) | — | 0.000 / 4,899 |
| Grains | 0.148 / 0.391 / 296 | **0.720** / 2.79 / 38% / 60 | **0.214** / 231 | 0.024 / 4,660 |
| Livestock | none on 1h bars | **0.363** / 1.51 / 25% / 24 | **0.254** / 90 | 0.020 / 458 |
| Crypto futures (MBT, MET) | 0.220 / 0.647 / 42 | 2.459 / 5.53 / 75% / 8 | — | 0.029 / 1,032 |

**R10 correction (2026-12-10).** The first version of this table reported a "daily halt (30-120 min)" class with
medians 0.009-0.031 and n 458-15,746. `t4_gaps.py` classified bars by their **spacing** (`time.diff()` 30-120 min), so on
1h bars every ordinary hour (spacing 60 min) counted as a halt: 94-100% of that class were ordinary hour-to-hour opens.
The table above classifies by the **closed interval** (spacing − 60 min) [`r10/r10_checks.py` block A; weekend and
break columns unchanged except one energy event that moved from "break" to "halt"]. P4.1 re-run with true halts:
**PASS in 4/4 evaluable classes** (equity 0.691 vs 0.078, energy 0.911 vs 0.104, metals 0.304 vs 0.058, grains 0.720
vs 0.148). Livestock has no 30-120 min halt on 1h bars and is not evaluable as pre-registered (its weekend median 0.363
exceeds its overnight-break median 0.254). The conclusion stands, but the margin is 5-9×, not 17-77×.

The largest "weekend" event, 17.7 ATR1h (CL, 2025-08-10), is **not a weekend gap**: it follows a 239-hour vendor data
hole. A post-hoc re-count drops the 9 of 461 events whose closed interval exceeds 80 h **[K4-T12 post-hoc, RESULTS
deviation 7]**. R10 split them [`r10/r10_checks.py` block B]: **5 are vendor data holes** (CL 4, NG 1; ES traded on the
missing weekdays) and **4 are exchange-holiday weekends** (HE and LE at Presidents' Day 2026-02-16 and Good Friday
2026-04-03, 92 h each; holiday dates computed, CME holiday pages not opened). Dropping only the holes moves the energy
median 0.911 → 0.868 and leaves livestock at 0.363 (the 0.342 first reported also dropped the holiday weekends). The
largest genuine weekend gap is **15.4 ATR1h (energy)**; equity index 5.9, metals 8.2, grains 6.0, FX 5.8, rates 5.3. The
worst true halt gap was 2.5 ATR1h (equity index); the 5.4 first reported was an ordinary hour.

**Clock [K4-T3, T3b].** Pre-registered mean-r² clock: split-half r ≥ 0.8 for **5/34 roots (P3.1 FAIL)**. Cause: one
5-minute bar, 2026-03-23 07:05 New York, moved CL −13.1%, ES −3.2%, ZN +0.85%, 6E +0.75% on heavy volume; the top 5 bars
carried 86-93% of the 07:00 slot's variance in ES, 6E, ZN and CL. The largest single bar alone carried 9-21% of a
root's whole-window variance (ES 14%, ZT 21%). Robust (median) clock, post-hoc: split-half median r 0.73; equity index
**0.96-0.98**, grains 0.68-0.90, livestock 0.92, FX 0.53-0.81, rates 0.19-0.67 (coarse grids saturate the median: ZN
peak/median ratio 1.02). Class differences persist: mean within-class r 0.87 vs between-class 0.60 (P3.2 PASS); robust
0.70 vs 0.53.

Robust class-mean clock, share of daily variance per 3-hour New-York block [K4-T3b]:

| Block (NY) | Equity idx | Energy | Metals | FX fut | Rates | Grains | Livestock |
|---|---|---|---|---|---|---|---|
| 00-03 | 0.045 | 0.080 | 0.098 | 0.081 | 0.109 | 0.072 | 0 |
| 03-06 | 0.086 | 0.136 | 0.117 | 0.170 | 0.119 | 0.105 | 0 |
| 06-09 | 0.095 | 0.168 | 0.134 | 0.152 | 0.173 | 0.133 | 0 |
| 09-12 | **0.412** | 0.243 | 0.245 | 0.268 | 0.163 | 0.373 | **0.682** |
| 12-15 | 0.148 | 0.157 | 0.107 | 0.121 | 0.120 | 0.172 | 0.318 |
| 15-18 | 0.067 | 0.046 | 0.042 | 0.045 | 0.086 | 0 | 0 |
| 18-21 | 0.090 | 0.097 | 0.138 | 0.078 | 0.118 | 0.055 | 0 |
| 21-24 | 0.057 | 0.074 | 0.120 | 0.085 | 0.113 | 0.090 | 0 |

Index futures put 65-70% of their robust variance into 09:30-16:00 NY (the cash session); energy, metals, FX and rates
only 28-46% (London and Asia matter more there).

**Holidays.** Atlas 01 and [study: asset_specific D1]: short sessions are compressed (median range/ADR ES 0.76, NQ
0.65), detected after the fact by the measured bars-per-day clock; no holiday calendar exists in Pine.

### F. Implementation
- **Pine:** session windows with IANA zones and overlap membership (atlas 01). The clock: a per-symbol table of 48 slot
  medians of |r|, updated causally (EWMA of each slot's |r| with α ≈ 1/40 days), stored in a `var array<float>`;
  cost O(1) per bar. Gap bars excluded from the update.
- **R10 note:** an EWMA of |r| is a *mean* of absolute returns, not the median clock tested in T3b. It is more robust
  than the mean-r² clock (P3.1 FAIL) but has **not** been tested. A causal running-median alternative is the per-slot
  update `m_s ← m_s + η·sign(|r| − m_s)` (stochastic-approximation quantile tracking; untested, no source opened).
- **Offline:** `t3_vol_clock.py`, `t3b_robust_clock.py`.

### G. Reliability
Gap ordering: high. Mean-based clock: low on short windows. Median clock: high for index futures, moderate for FX and
grains, low for coarse-grid rates.

### H. Failure
One shock dominates a mean; median saturates on coarse grids (use a mean of |r| winsorised at the slot's 95th percentile
as a compromise; untested); DST mismatch weeks (atlas 01); 2-3 months of data are too short for slot-level estimates on
thin products.

### I. Validation
**K4-X06.** Pre-register, on NQL 5m 2023-2025: clocks (mean r², winsorised mean, median-based) fitted on year 1,
evaluated as a deseasonaliser of |r| in years 2-3 (QLIKE of `|r|` forecast by `c_s·σ_day`). Pass: the robust clocks beat
mean-r² with a day-block bootstrap CI excluding 0. Status: NOT RUN.

### J. APEX integration
**M12 Session Engine: INCLUDE-CORE** (templates per class as priors; per-symbol robust clock learned on the chart).
**M09:** the clock deseasonalises the volatility regime (E4 already did this for intraday ranks). Gap handling: atlas 01
gap guard (M01, M06). A clock **never** adds directional evidence.

### K. Sources
[K4-T3], [K4-T3b], [K4-T4]; [atlas 01]; [study: asset_specific]; loader session templates [loader]; Andersen &
Bollerslev (1997) [unverified, not opened].

---

## 9. Price limits, circuit breakers and fat tails

### A. Concept
Exchanges cap or pause trading after extreme moves (price limits, dynamic circuit breakers, halts). Separately, return
distributions have fat tails: big bars happen far more often than a normal distribution allows.

### B. Foundation
CME equity-index price limits (overnight ±7%, dynamic circuit breakers, coordination with the stock market's
market-wide 7/13/20% S&P 500 halts) [search-summary of CME FAQ pages, atlas 01; MWCB levels: investor.gov glossary and
an SEC exhibit on the March 2020 halts, search-summary 2026-11-30, official documentation, pages not opened]. Grain daily
limits reset semi-annually (corn initial $0.30/bu from 2026-05-01 per CME notice SER-9730 [search-summary, atlas 01]).

### C. Mechanism
At a limit, orders queue and price cannot trade through; a reopen can gap. Fat tails come from information shocks and
volatility clustering (L2).

### D. Mathematics
Excess kurtosis `κ = E[(r−μ)⁴]/σ⁴ − 3` (0 for a normal). Extreme moves in ATR units `|ΔC|/A_{t−1}`.

### E. Data — results [K4-T6]
- **P6.1 PASS: excess kurtosis > 3 on 17/17 datasets** with ≥ 1,000 1h bars: ES 105, CL 93, NQ 80, NQL 67, SI 40, NG 40,
  BTC 36, RB 26, ZS 19, ZL 17, GC 14, RTY 14, YM 12, ZC 8.8, PL 8.3, ZW 7.2, ZM 7.8. Removing session-gap bars barely
  changes ES (113) but halves CL (41) and collapses NG (3.1): for energy, much of the tail is in gaps.
- Share of 1h bars with |ΔC| > 4 ATR14(prev): 0.0-0.8% by root; the largest 1h move: CL 17.5 ATR (2025-08-10 22:00, a
  vendor data hole per atlas 01), BTC 31.8 ATR (2019-04-02).
- Largest **1-minute** move in 1m-ATR units: 15-173 ATR, and for most roots it is the **Sunday 18:00 NY reopen bar**
  (ES 87, NQ 80, HO 173 on 2026-04-12 18:00): a 1m ATR-based spike detector fires on weekend gaps, not on behaviour.
  ZS shows 625 ATR on 2026-03-16 20:00 NY (grain reopen; probably a contract switch or bad print, [unverified]).
- **NQ crash forensics (NQL 2022-25):** four trading days moved ≥ 5% from the prior 15:59 NY close: 2025-04-03 (−5.5%),
  2025-04-04 (−6.7%), 2025-04-09 (+12.0%), 2025-04-10 (−6.7%). No 2-10 minute data holes (all-days mean 0.02/day) and
  no runs of flat bars with volume on those days. The 7% overnight limit (search-summary) was approached, not reached by
  this approximate reference (the official reference is the prior settlement, not available).
- ZC daily: largest close-to-close move 22.75 cents (USDA report day, 2026-01-12 trading day) < 30-cent initial limit;
  no limit day in the sample.

### F. Implementation
APEX treats halts as data (atlas 01: frozen-bar and data-gap flags). Fat tails mean: thresholds are quantiles of
`|ΔC|/A`, never σ-multiples of a normal; any "z-score" display must use empirical percentiles.

### G. Reliability
Kurtosis is extreme and sample-dominated (one bar can carry 21% of the variance, §8); its level is unstable, its sign is
universal.

### H. Failure
Limit-locked markets print flat bars that look quiet; RTH charts hide overnight limit days; the platform cannot see
pauses that vendors fill.

### I. Validation
Red-team §29.5/§29.6 fixtures: (a) a synthetic 10-ATR gap at the Sunday reopen must create **no** sweep/FVG/displacement
evidence; (b) a 20-bar limit-locked run (high = low, volume > 0) must not form equal-high clusters. Pass: zero events.

### J. APEX integration
**M01: INCLUDE-CORE** (frozen-bar/data-gap flags, gap guard); **M09/M15: INCLUDE-CORE** empirical-quantile thresholds;
limit detection itself RESEARCH-ONLY (limits are not in the data feed).

### K. Sources
[K4-T6]; CME limit FAQs [search-summary, atlas 01]; MWCB rules [search-summary: investor.gov glossary; SEC exhibit
"exhibit-3-148"]; CME notice SER-9730 [search-summary, atlas 01].

---

## 10. Volume on futures: complete for the contract, split across contracts

### A-D. Concept, foundation, mechanism, mathematics
One central limit order book per contract makes the count complete for that contract (official documentation; atlas 01
"FULL" trust). But (i) volume migrates between expiries during roll week, (ii) the mini and micro trade the same
exposure in separate books, (iii) the overnight session has a fraction of RTH volume. Informativeness test: Spearman
ρ between log volume and log range after removing each 30-minute slot's mean (both deseasonalised).

### E. Data — results [K4-T7]
**P7.1 PASS:** ρ ≥ 0.5 for 28/31 roots with median 5m volume ≥ 50 (median 0.587). Class medians: equity index 0.74,
metals 0.73, energy 0.67, grains 0.66, crypto futures 0.60, rates 0.56, livestock 0.53, FX 0.51. Below 0.5: 6C 0.45,
6M 0.43, 6J 0.50. No 1m bar had zero volume (the vendor omits empty minutes); flat 1m bars (high = low) range from
0.7% (GC) to 44% (TN, ZB, 6M), which is the granularity effect again. In the loader's cross-check the micro/parent
1m volume ratio is 0.23 (NQ vs MNQ) to 0.85 (ES vs MES) [loader cross_checks; ratio direction as defined there].
Commodity micros **[K4-T12]** (median 1m volume micro/parent, contracts; equal-close share; median close difference):
MGC/GC **3.97×**, 13%, 2 ticks; SIL/SI **3.48×**, 12%, 2 ticks; MCL/CL 0.70×, 32%, 1 tick; MHG/HG 0.44×; MNG/NG 0.17×;
QM/CL 0.04×; QG/NG 0.05×. These are ratios of two **medians**; on the same common minutes the ratio of **totals** is
MGC/GC 3.46×, SIL/SI 2.74×, MCL/CL 0.95×, MHG/HG 0.47× [`r10/r10_checks.py` block F]. In notional terms (MGC = 1/10 of
GC, SIL = 1/5 of SI) the metal micros carry 35-70% of the parent's notional flow in this window, depending on the
statistic: a micro chart is a different book with its own prints, not a scaled copy.

### F-J
- **Pine:** `volume` is complete for the displayed contract only; on a continuous chart it switches contract with the
  roll (a volume-regime step is one of the loader's roll evidences). Relative volume must be time-of-day bucketed.
- **G. Reliability:** the volume-range link is strong on liquid roots (28/31); volume *levels* and micro/parent ratios
  are window- and statistic-dependent (median vs total ratios differ by up to 35%, see E).
- **H. Failure:** roll week (old contract volume collapses), micros (thinner, not a different market), holidays.
- **I. K4-X07:** volume-relative features computed on ES vs MES must give the same z-scores within 0.2 on ≥ 90% of bars.
  NOT RUN.
- **J.** **M10 Volume: INCLUDE-CORE** with trust FULL on exchange futures (atlas 01 `wV = 1.0`), roll-week
  down-weighting via the M01 roll flag; volume never adds directional weight [E10].

### K. Sources
[K4-T7]; [atlas 01]; [E10]; loader cross-checks.

---

## 11. What TradingView exposes for futures (`syminfo.*`), verified against the docs mirror

| Variable / function | Futures meaning | Type | Doc reference |
|---|---|---|---|
| `syminfo.mintick` | outright tick (= `minmove/pricescale`) | simple float | syminfo.md:118-133 |
| `syminfo.pointvalue` | contract multiplier (GC1!: 100 oz) | simple float | syminfo.md:134-147 |
| `syminfo.mincontract` | smallest tradeable amount (usually 1) | simple float | syminfo.md:110-117 |
| `syminfo.root` | "ES" for ES1! | simple string | syminfo.md:467-483 |
| `syminfo.current_contract` | underlying contract of a continuous symbol, else na | simple string | syminfo.md:29-35 |
| `syminfo.expiration_date` | UNIX time of the start of the last day; **non-continuous only** | simple int | syminfo.md:76-80 |
| `syminfo.type` | "futures" (also "spread") | simple string | syminfo.md:829-835 |
| `syminfo.session` | `session.regular` / `session.extended` of the chart | simple string | syminfo.md:494-500 |
| `syminfo.timezone` | exchange time zone | simple string | syminfo.md:821-827 |
| `syminfo.currency` | quote currency (USD; JPY for some) | simple string | syminfo.md:21-27 |
| `syminfo.basecurrency` | "CAD" for CME:6C1!; "" for index futures | simple string | syminfo.md:7-13 |
| `syminfo.volumetype` | often "n/a" except crypto | simple string | syminfo.md:837-847 |
| `ticker.modify(id, session, adjustment, backadjustment, settlement_as_close)` | back-adjusted twin; settlement as daily close | function | ticker.md:130-160 |
| `"us_regular"` named session via `ticker.new` | RTH series of US futures | — | concepts/sessions.md:199, 287-304 |

Not exposed: margins, open interest (in general), the second-month price without a request, roll dates, price limits,
settlement procedure, holiday calendar, contract-month volume split.

---

## 12. How each APEX calculation must adapt on futures (module map)

| APEX calculation | Futures-specific hazard | Adaptation | Decision |
|---|---|---|---|
| Distances, tolerances, displacement, sweep depth (M02-M07) | ticks differ ×98, bp ×49 across roots | ATR14 units with tick floor; `gReg` gating | INCLUDE-CORE |
| Cross-timeframe scaling (M09, M13) | √time understates by ~21% over 5m→4h | exponent b = 0.55 (input); measured bars/day | INCLUDE-CORE |
| Session pools, killzones (M12) | class-specific clocks; split sessions | IANA templates per class + robust per-symbol clock | INCLUDE-CORE |
| Gap handling (M01, M06) | weekend gaps 0.3-0.9 ATR1h median, up to 15.4 (17.7 was a data hole); true daily halts 0.06-0.15 | atlas 01 gap guard; gap-aware ATR on RTH charts | INCLUDE-CORE |
| Continuous contract (M01, M21) | roll steps 2-5 ATR1h | roll handler; ledger exclusion | INCLUDE-CORE |
| Volatility regime (M09, M16) | fat tails; one bar = 21% of variance | percentile ranks (E4) on deseasonalised ATR; quantile thresholds | INCLUDE-CORE |
| Volume features (M10) | roll-week migration; micros | `wV = 1.0`, roll down-weight; ToD-relative | INCLUDE-CORE |
| Cost-to-risk gate (M22) | cost in ticks differs mini vs micro; coarse grids | atlas 17 presets; `cost_ATR = c_ticks/G` | INCLUDE-CORE |
| Expiry / settlement notices (M02, M25) | non-continuous symbols only | `syminfo.expiration_date` | INCLUDE-OPTIONAL |
| Roll-step notice (M01) | — | second-month spread | INCLUDE-OPTIONAL |
| Basis / term-structure state as a feature | no evidence of ranking value | — | RESEARCH-ONLY |
| Margin / leverage readout | unobservable | — | EXCLUDE |
| Any fixed point or percent threshold | breaks across roots and years | — | EXCLUDE |

---

## 13. Risks specific to futures (red-team list, spec §29)

| Risk | Size measured here | APEX guard |
|---|---|---|
| Roll gap on unadjusted continuous charts (§29.7) | ES +75-94 bp, NQ +95-107 bp per quarter; CL −228 bp (raw reopen jump incl. the weekend move); 2-5 ATR1h | roll handler; recommend back-adjusted charts |
| Weekend gap (§29.6) | median 0.30-0.91 ATR1h by class; P(>1 ATR) 15-46%; max 15.4 (energy; 17.7 was a data hole) | gap guard; no sweep evidence from gap bars |
| Vendor data hole mistaken for a weekend | CL 2025-07-13 (556 h hole, −10.2%) and 2025-08-10 (239 h, −9.7%): genuine moves across holes, not rolls [K4-T12] | M01 gap-length check: a closed interval longer than the template's longest scheduled break is a long closure; a one-day exchange holiday (livestock 92 h, R10) and a one-day vendor hole (CL 98 h) have the same length, so both get the gap guard and only a reference symbol trading in the interval proves a hole |
| Limit move / halt (§29.6) | none observed in the data; NQ −6.7% vs 7% limit | frozen/data-gap flags |
| Single-bar shock (§29.5, §29.49) | 2026-03-23 07:05 NY: CL −13.1% in 5 min | quantile thresholds, robust clocks, regime hysteresis (E4) |
| Unusual tick size (§29.8) | G at 1m < 4 for 21/36 roots | `gReg` gating |
| Daylight-saving transition (§29.10) | mismatch weeks shift European opens 1 h (atlas 01) | IANA zone per window |
| Exchange holiday (§29.11) | compressed sessions | measured bars/day, stub merge |
| Vendor data corruption | GC 1h interleaved months; CL data holes (17.7-ATR "move") | loader-style off-contract and level-shift checks in M01 (Pine: jump-and-revert detector) |

---

## 14. Pre-registered Phase-6 experiments from this document

K4-X01 coarse-grid cluster suppression (§2), K4-X02 stability of the timeframe exponent (§3), K4-X03 normaliser test on
multi-bar targets (§4), K4-X04 roll-step forecast from basis (§5), K4-X05 out-of-sample basis convergence (§6), K4-X06
robust clock as deseasonaliser (§8), K4-X07 mini/micro volume consistency (§10). Atlas 01's R4A-X01..X20 remain open.

---

## 15. Sources

**Opened / used in this session**
- Pine Script v6 reference mirror: `reference/syminfo.md` (lines cited in §11), `reference/ticker.md:130-197`,
  `reference/session.md:101-125`, `concepts/sessions.md:199, 287-304` [docs] — official documentation.
- Project data and code: `apexdata.py` (loader, roll table, cross-checks, session templates), `data_catalog.json`;
  K4 tests `t0`-`t9_t10` and outputs [K4-Tn]; from the 2026-12-03 revision also `t11` (energy reports), `t12`
  (micro/parent, data holes), `t16` (MBT basis, used in doc 27) and `t19_t22_addendum3` (T21 implied-volatility context).
- Project reports: atlas 01, 16, 17, 18; E4, E10; study asset_specific, session_stats [cited as such].

**Verified by an earlier pass (atlas 01, 2026-11-28):** CME contract-spec pages for ES, MES, NQ, MNQ, YM, RTY, GC, SI, CL
(official documentation).

**Search summaries (pages not opened, 2026-11-30):**
- Market-wide circuit breakers 7%/13%/20% of the S&P 500 (investor.gov glossary "stock market circuit breakers";
  SEC exhibit "exhibit-3-148" on the March 2020 halts) — official documentation.
- Gorton & Rouwenhorst (2006), "Facts and Fantasies about Commodity Futures", Financial Analysts Journal 62(2), 47-68
  (NBER w10595) — peer-reviewed; Levine, Ooi, Richardson & Sasseville (2017), NBER w22793 — working paper.
- CME equity-index price-limit FAQ; CME notice SER-9730 (grain limits) [search-summary via atlas 01].

**Unverified:** Andersen & Bollerslev (1997) intraday periodicity; the discrete-monitoring constant's literature source
(derived and verified numerically here); dividend yields of the S&P 500 / Nasdaq-100 and policy-rate path used only to
interpret signs.

---

## Red-team review (R10)

Reviewer: R10 independent red team, 2026-12-10. Method: read the whole document against spec §2.1 (instruments), the A-K
template (§31.1) and the evidence rules (§1.3); re-ran the author's tests; re-derived the worked numbers; wrote
`apex/validation/python/kb/K4_asset_classes/r10/r10_checks.py` (output `r10/out/r10_checks.txt`) and
`r10/r10_provenance.py` (output `r10/out/r10_provenance.txt`). Both are descriptive re-analyses, not new
pre-registered tests. Verdict for this document: **pass with fixes**. One table (§8 daily halts) was wrong because of a
code defect; the pre-registered conclusion survives.

### Changes made
1. **§8 E gap table and §0 #7 rewritten.** `t4_gaps.py` labels a bar a "daily halt" when its *spacing* is 30-120 min, so
   on 1h bars every ordinary hour (spacing 60) was a "halt": 94-100% of the 458-15,746 events per class were ordinary
   hour-to-hour opens. Reclassified by the closed interval (spacing − 60 min), true halts have medians 0.058-0.148
   ATR1h (crypto futures 0.220), not 0.009-0.031. P4.1 still passes in 4/4 evaluable classes; livestock has no true
   halt on 1h bars and drops out of the evaluable set; the weekend/halt margin is 5-9×, not 17-77×. The worst true halt
   gap is 2.5 ATR1h, not 5.4. §12 and the header note were updated to match.
2. **"9 data holes" corrected (§8 E, §13).** Of the 9 events longer than 80 h, 5 are vendor holes (CL 4, NG 1: ES traded
   on the missing weekdays) and 4 are exchange-holiday weekends (HE, LE at Presidents' Day and Good Friday 2026, 92 h).
   The livestock median 0.363 → 0.342 first reported had dropped genuine holiday weekends; it stays 0.363. The §13
   gap-length rule now says a length test cannot tell a one-day holiday from a one-day hole.
3. **CL roll step relabelled (§0 #6, §5 E, §13).** The loader sizes it as the raw jump at a Sunday reopen after 50 h
   (evidence: volume regime only); 2.37 ATR1h is at the 85th percentile of CL weekend gaps. Sign only, not a roll size.
4. **§0 #3 reworded.** "Within 0.4-1.4 pp of target" described a *mean absolute deviation* across quarters; single
   quarters of the better ATR variant ranged 5.2-13.0% (fixed points 0.7-84%).
5. **§8 F:** the EWMA-of-|r| clock is a mean, not the tested median clock; marked untested, with a streaming-median
   alternative (also untested).
6. **§10:** micro/parent volume ratios labelled as ratios of medians; ratios of totals added (MGC/GC 3.46×, SIL/SI
   2.74×, MCL/CL 0.95×, MHG/HG 0.47×); notional share 35-70%, not 40-70%. Missing "G. Reliability" added.
7. `RESULTS.md` received an R10 note (deviations 13-16) so the test record matches the corrected text.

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
- **Hand and script re-derivations (block G/H):** √time vs b = 0.55 over 5m → 4h: 48^0.05 = 1.21 (the "~21%" of §12);
  Wilder ATR14 half-life ln 0.5 / ln(13/14) = 9.35 bars; carry linearisation error 0.78 bp of S at |r − q| 5%, T 0.25;
  ES carry 3.5% × 0.25 y = 87.5 bp vs measured 75-94 bp per roll; ES notional 6,850 × $50 = $342,500, MES $34,250;
  funding 1 bp / 8 h = 10.95% simple, 11.57% compounded; ζ(1/2) = −1.46035 → β = 0.5826. Monte Carlo of the n-step
  range against 2(√(2n/π) − 0.5826): ratio 1.032 (n 10), 1.005 (n 40), 1.002 (n 200), matching T0.
- **Orphan output re-derived:** `out/t1c_granularity_counts.txt` (cited as [K4-T1c]) has no producing script; R10
  rebuilt it from `t1_scale_atlas.csv` with identical counts (1m 21/4/11, 5m 12/6/18, 15m 6/7/23, 1h 0/4/32).
- **Pine claims checked against the docs mirror:** `syminfo.*` line references, `syminfo.expiration_date` (start of
  the last day, non-continuous only), `syminfo.current_contract` (simple string), `ticker.modify` with
  `backadjustment` and `settlement_as_close` (ticker.md:130-196), the `"us_regular"` named session
  (concepts/sessions.md:199, 287-304) and `margin_long` (strategy.md): all correct. The `syminfo.type` list also holds
  "bond", "economic" and "fundamental", which the futures table does not need.

### Residual concerns
- **Spec §2.1 coverage:** rates futures (ZT-UB) appear only as rows in tables; cash fixed income (`syminfo.type`
  "bond"), OTC interest-rate swaps and CFDs as a product class have no section in any of docs 23-27. Options are
  covered only as an exclusion (doc 26 §9).
- The CL "roll step" is the only commodity backwardation example in the docs and it is contaminated; a clean CL roll
  needs a second contract month or a back-adjusted series (K4-X04 is still NOT RUN).
- Holiday classification uses computed US holiday dates; CME product-specific holiday hours were not opened.
- External sources stay as labelled: CME pages via atlas 01, circuit-breaker and limit rules as search summaries,
  Andersen & Bollerslev (1997) unverified. R10 opened no new futures pages.
- Level numbers come from one crisis-volatility window for energy and metals (T21); only ratios and rankings transfer.
