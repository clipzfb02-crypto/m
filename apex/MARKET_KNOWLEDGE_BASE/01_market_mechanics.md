# 01 · Market Mechanics by Asset Class

Author role: R4a, market mechanics, futures execution and transaction costs specialist. Spec coverage: APEX_ULTIMATE_SPEC section 2.1 (asset classes), and the instrument parts of sections 7, 9, 12, 13.1, 16, 19 and 21. Under APEX ∞ it covers Part II §2.1 and §2.3 (instruments, venues, sessions, holidays, settlement, data feeds) and feeds Modules 01, 02 and 12.

**How to read the evidence tags**
- **[R4a-Tn]** is a test I ran in this session on the study's local data. Scripts and raw outputs are in `/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/r4a_tools/` (written `$SP/r4a_tools/` below): `r4lib.py` (loaders), `t0_sanity.py` (tick grid), `t1_cmr.py` (available move vs cost), `t2_gaps.py` (session-break gaps and roll steps), `t3_events.py` (event windows), `t4_spread.py` (bar-based spread estimators), `t5_touch.py` (touch vs trade-through), `t6_tickvol.py` (activity count vs volume). Outputs are `out_t*.txt` / `out_t*.csv`. Every number is quoted with its dataset and n.
- **[study: key]** is a number from a combined study report (`brief/study/<key>.final.md`, or `<key>.md` for the x1 lenses), replicated by that report's researcher B unless stated.
- **[verified-web]** means the primary page was opened by this role. CME contract-spec pages opened: ES, MES, NQ, MNQ, YM, RTY, GC, SI, CL (2026-11-28, first pass). **[search-summary]** means a web-search result summary, not the page itself (in the 2026-11-29 pass cmegroup.com could not be reached from this session's network and the scraping service had no credits, so the micro, 6E, MBT, ZN, NG and grain facts added then are search-summary grade; **[R10]** the MYM, M2K, MGC, MCL, 6E and MBT rows were upgraded to verified-web on 2026-12-01). **[docs]** means the local Pine v6 mirror (`docsrc/jabez4jc_pinescriptv6/`). **[unverified]** means none of these.
- Revision history:
  - First pass (2026-11-28): a bug in the first run of T1/T2 was found and fixed (pandas 3 stores timestamps in microseconds, so the gap guard never fired). All numbers come from the corrected run.
  - Resumed pass (2026-11-29): the first-pass draft was re-verified, not rewritten.
    - All seven scripts were re-run; the outputs are byte-identical to the first pass (`$SP/r4a_tools/rerun/`; `orig_outputs/` holds the originals).
    - Every Pine docs line citation and every study-report number quoted here was re-checked against its source.
    - Corrections: the micro-contract rows (MCL is financially settled; MGC is physically settled); the 2025-06-08 roll note; the T6 definition.
    - Additions: notional value, margin and leverage; term structure and roll yield; non-decimal price grids (Treasury futures); other commodity futures (energy, grains, price limits); a consolidated instrument-agnostic calculation map (§5.1); and an audit of how the frozen DOL Engine v2 handles instruments (§5.2).
  - R10 red-team pass (2026-11-30, completed 2026-12-01): corrections were applied in place and this structure was kept. **[R10]** marks a correction or a check by that pass. R10's scripts and outputs are in `$SP/r10_mech_tools/` (`r10_checks.py`, `r10_c4.py`, `math_checks.py`, `r10b_math.py` → `out_r10_checks.txt`, `out_math_checks.txt`, `out_r10b_math.txt`; re-runs of the author's T0, T1b, T5 and T6 in `rerun_r10/` and `rerun_r10b/`, all byte-identical). On 2026-12-01 the scraping service could reach cmegroup.com again, so R10 opened the MYM, M2K, MGC, MCL, 6E and MBT contract-spec pages and upgraded those rows to [verified-web]. Each change and the residual concerns are listed in "Red-team review (R10)" at the end.
  - R10 completion pass (2026-12-03): one edge case added (the daily halt is not flagged on 2h-4h charts); see the review addendum.

**Datasets used by my tests**
- C1M: CME 1-minute OHLCV, UTC, 2026-01-20 → 2026-04-15, ES, NQ, YM, RTY, GC, CL (≈83,000 bars each; GC 67,323 before de-interleaving). Unadjusted continuous.
- C1H: CME 1-hour, 2025-03-21 → 2026-04-15 (CL from 2025-06), ES, NQ, YM, RTY, CL (≈6,150 bars). GC 1H excluded because it splices two contract months (study: academic_sr, ict_liq).
- NQL: NQ 1-minute, ET, 2022-12-26 → 2025-12-11, 1,048,575 bars, back-adjusted (no roll steps).
- 6E (CME EUR/USD futures) and MBT (CME Micro Bitcoin): 1-minute and 1-second OHLCV, about five weeks in March-April 2026.
- BTC spot 1-hour 2016-2025 (78,945 bars used) and EURUSD spot 1-hour 2017-18 (4,888 bars).
- No equities, ETF, options or quote (bid/ask) data exist locally. Every equities/ETF statement below is mechanics or literature, not a measurement.

---

## 1. Scope and role in APEX

Every APEX number is a distance, a time or a volume. All three depend on the instrument: the tick grid, the money value of a tick, the session clock, the trading-day boundary, how continuous contracts are stitched, and what "volume" means on the feed. A calculation that is correct on NQ can be wrong on EURUSD, AAPL or BTCUSDT.P without any code error. This document defines the **instrument layer** that every other module reads, so that no other module ever hard-codes a symbol, a time zone or a tick.

Modules fed (APEX ∞ numbering):
- **M01 Data Integrity**: gap bars, stub days, roll bars, missing volume, interleaved or spliced data, feed type.
- **M02 Instrument Normalization**: tick, point value, granularity, distance units, asset-class profile.
- **M12 Session Engine**: exchange-time session templates, DST, trading-day boundary, RTH/ETH, holidays, measured bars per day.
- **M09 Volatility**: gap-aware true range and ATR on session-limited charts; the gap that a roll injects.
- **M10 Volume**: volume-quality class (centralised, tick count, fragmented, single venue, none).
- **M04-M06 Liquidity database and lifecycle**: day boundary for PDH/PDL; the gap-through guard; roll-shifted levels.
- **M22 Risk Assessment**: tick value for cost and size; gap and roll risk; settlement and expiry notices (detailed in docs 16 and 17).
- **M21 Calibration**: excludes roll and gap artefacts from outcome ledgers.

---

## 2. Classification table

E = established market mechanics or exchange documentation; A = academic or statistical evidence; D = discretionary practitioner theory; C = contested or unsupported by tests.

| Concept | Class | Evidence grade | Objectively calculable? | One-line note |
|---|---|---|---|---|
| Tick size (minimum price fluctuation) | E | strong | yes | `syminfo.mintick`; confirmed on CME pages and on the data grid [R4a-T0] |
| Point value / tick value / contract unit | E | strong | yes | `syminfo.pointvalue`; tick value = mintick × pointvalue |
| Granularity G = ATR / tick | E (definition) + A [R4a-T5] | strong / moderate | yes | Low G means tick discreteness dominates fills and tolerances |
| Micro vs E-mini (same price, different cost) | E | strong | yes | MES/MNQ share ES/NQ prices; only cost in ticks differs |
| CME Globex hours and the daily 17:00-18:00 ET maintenance break | E | strong | yes | [verified-web] on all nine CME pages opened |
| Trading day ≠ calendar day; day boundary by asset class | E | strong | yes | CME 18:00 ET, spot FX 17:00 NY, crypto 00:00 UTC, stocks 09:30 RTH |
| Exchange time zones and DST | E | strong | yes | IANA strings in `time()`/`timestamp()` follow DST [docs] |
| US/EU DST mismatch weeks | E | strong | yes | European opens shift 1 h in ET for about 4 weeks a year [study: asset_specific] |
| RTH vs ETH (named sessions) | E | strong | yes | Futures: ETH is TradingView's "regular"; RTH = "us_regular" [docs] |
| Holidays, early closes, outages, stub days | E | strong | proxy | No calendar in Pine; detect from measured bars per day |
| Measured bars per day/week | E (arithmetic) | strong | yes | Wall-clock ratios are 1.9-2.3× wrong on stocks [study: asset_specific] |
| Session-break gaps (halt, weekend, overnight RTH) | E + A | strong / moderate | yes | Sizes measured [R4a-T2] |
| Gap-through vs sweep | E | moderate | yes | 38% of futures Sunday-open PD takes are gap-throughs [study: asset_specific] |
| Continuous-contract roll and roll gap | E | strong | yes | Roll steps measured: ES +226 ticks (3.1 ATR1h) on 2025-12-14 [R4a-T2] |
| Back-adjustment | E | strong | yes | `ticker.modify(..., backadjustment)` [docs]; off by default on TradingView [study: asset_specific] |
| Settlement price vs last trade on daily bars | E | strong | yes | `settlement_as_close` [docs] |
| Expiry, last trading day | E | strong | partial | `syminfo.expiration_date` only on non-continuous symbols [docs] |
| Opening and closing auctions (equities) | E | strong | proxy | Auction prints are inside the first/last bar; no auction book in Pine |
| Price limits, circuit breakers, halts | E | strong | proxy | Rules exist [search-summary]; a halt shows only as missing or flat bars |
| Futures volume (centralised exchange) | E | strong | yes | One venue, one consolidated count |
| Spot FX "volume" = activity count | E | strong (definition) | proxy | Activity count tracks volume (r 0.74 deseasonalised on 6E) but distorts session shares [R4a-T6] |
| Equities volume (fragmented, consolidated tape) | E | strong | proxy | Feed-dependent; off-exchange share and auctions matter |
| Crypto volume (single venue) | E | strong | proxy | One venue's volume; venue-specific wicks exist [study: asset_specific] |
| Missing volume (cash indices, some CFDs) | E | strong | yes | Empirical zero-volume test; `syminfo.volumetype` cannot detect it [study: asset_specific] |
| Crypto 24/7 sessions and weekend compression | A | strong | yes | BTC Saturday range 0.46 of a weekend-inclusive ADR in 2023-25 [study: asset_specific] |
| Perpetual funding | E | strong | partial | Mechanism documented; funding state only via premium-index symbols [study: x1_positioning] |
| Asset-class auto-detection | E (docs) | strong | partial | `syminfo.type` lacks "cfd"; needs an empirical 24/7 check |
| Cost of carry / basis | E | strong | no (without a spot feed) | Explains roll-step size; not needed by APEX beyond roll handling |
| Term structure: contango, backwardation, roll yield | E | strong (definitions) | proxy (front vs second continuous contract) | Calendar spread `c1 − c2` is computable on TradingView; directional value untested |
| Notional value, margin, leverage | E | strong | partial | Notional = price × point value is computable; margin is set by exchange and broker, not in Pine |
| Non-decimal price grids (Treasury futures in 32nds/64ths; FX pips) | E | strong | yes | Ticks still come from `syminfo.mintick`; only display needs `format.mintick` |
| Daily price limits on grains, livestock and some others | E | strong (rules exist) | proxy | Limit-locked days print flat bars; limits reset semi-annually on grains [search-summary] |
| Options, swaps, forwards as instruments | E | strong | no (not chart underlyings in APEX) | Out of scope; implied volatility is covered by the x1_implied_vol lens |
| Session-directional drifts (overnight drift, pre-FOMC) | A → C | strong historically, decayed | yes | Documented decay; never a fixed prior [study: asset_specific] |

---

## 3. Features

### Instrument normalisation layer (ticks, money, ATR, granularity)
- **Classification:** E; strong (definitions and exchange specifications). The granularity rule is A; moderate [R4a-T5].
- **Definition:** A single set of conversions that every module uses to express prices as ticks, money and volatility units, plus a granularity measure G that says how coarse the tick grid is relative to normal movement.
- **Market mechanism:** Exchanges trade on a fixed price grid. A level, a stop or a cost exists only in whole ticks. The same 10-tick move is noise on NQ 1h (ATR 279 ticks) and a full bar on 6E 1m (ATR 3 ticks). Normalising by ticks alone makes thresholds instrument-specific; normalising by ATR alone ignores that orders, costs and tolerances cannot be smaller than one tick.
- **Mathematical implementation:**
  - Symbols: `tk = syminfo.mintick`; `pv = syminfo.pointvalue`; `A_t` = Wilder ATR(14) of the chart, known at the close of bar t.
  - Ticks: `ticks(x) = x / tk`. Money per contract: `cash(x) = x · pv` (in `syminfo.currency`). Tick value: `TV = tk · pv`.
  - Distance in ATR: `dA = x / A_t`. Distance in horizon units: `dH = x / u_H`, with `u_H` from the volatility engine (doc 09).
  - Granularity: `G_t = A_t / tk`. Discreteness regime: `G < 4` coarse, `4 ≤ G < 8` granular, `G ≥ 8` fine.
  - Every tolerance mixes both units: `tol = max(k_t · tk, k_a · A_t)`. Defaults: equal-high tolerance `k_t = 1`, `k_a = 0.10`; stop buffer `k_t = 2`, `k_a = 0.10` (doc 16 gives the stop-band choice); minimum risk floor `max(4·tk, 0.25·A_t)`.
  - Rounding: every price shown or used as an order level goes through `math.round_to_mintick()`; stop levels round away from the entry, limits toward it.
  - Exact-touch share at a level (used by docs 16/17): `p_exact ≈ 2.1 / G` for `G ≥ 8` [R4a-T5]. **[R10]** This is an empirical frequency measured on first returns to confirmed pivot(3) levels in one 2026 quarter. It is not a calibrated probability for other level types (session extremes, round numbers) until R4A-X01 tests them.
  - Knowable: `tk`, `pv` are simple values known on bar 0. `A_t` and `G_t` are known at the close of bar t; anything confirmed uses `A_{t}` of the confirming bar, never a later one.
- **Required data:** symbol metadata; OHLC of the chart timeframe.
- **Pine v6 availability:** `syminfo.mintick`, `syminfo.pointvalue`, `syminfo.mincontract`, `syminfo.currency` (all simple) [docs: reference/syminfo.md]; `math.round_to_mintick` [docs: reference/math.md:338]; `ta.atr`. Cost: negligible. Feasible.
- **Proxy limitations:** `syminfo.pointvalue` is 1 for most non-futures, so FX lot sizes, CFD contract sizes and crypto contract multipliers are not known. Money conversion between `syminfo.currency` and the account currency is not done. Some CFD feeds quote a finer grid than the tradeable one.
- **Useful when:** always. It is the foundation of instrument-agnostic thresholds.
- **Fails when:** a feed's mintick is not the tradeable tick (some FX feeds show fractional pips; some brokers' CFD multipliers differ from the exchange). G is distorted by gaps and roll steps unless ATR is gap-aware (feature below).
- **Validation experiment:** H: across instruments and timeframes, the share of first returns to a confirmed pivot that are exact touches is `k / G` with k in [1.5, 2.7]. Data: NQL 1m/5m/15m 2022-25 (out of the period T5 used), plus 6E/MBT. Metric: log-log slope of exact share on G and the median k for cells with G ≥ 8 and n ≥ 1,500. Pass: slope in [−1.25, −0.85] and median k in [1.5, 2.7]. Baseline: a constant share (slope 0).
- **Existing evidence:**
  - [R4a-T0] Data grids: ES 0.25, NQ 0.25, YM 1, RTY 0.10, GC 0.10, CL 0.01, 6E 0.00005, MBT 5.00; 100% of prices on grid in each file.
  - [R4a-T5] Exact-touch share against G over 21 instrument × timeframe cells (6 CME futures + 6E, 1m/5m/15m, 2026): for the 12 cells with G ≥ 8 and n ≥ 1,500, median `k = share × G = 2.09` (IQR 1.86-2.15); log-log slope −1.07. Examples: ES 1m G 8.4 → 24.6% exact touches (n 14,824); NQ 1m G 39.5 → 5.4%; 6E 1m G 3.0 → 45.4% (saturating).
  - [study: orderflow_micro] Rejected-sweep depth spans ×2.2 across 11 series in ATR units but ×20 in % of price; ATR is the right unit, learned per chart; fixed tick or percent buffers are wrong.
  - [R4a-T1] Median ATR14 in ticks (2026 C1M): ES 1m 8.4 / 5m 20 / 15m 38; NQ 1m 39 / 5m 94; CL 1m 8.9; 6E 1m 3.0; MBT 1m 9.2 bp.
- **APEX recommendation:** INCLUDE-CORE (M02). Every module reads distances through this layer. Redundancy: none; this is the unit system. The granularity flag also feeds docs 16 and 17.
- **Sources:** Pine v6 docs mirror (reference/syminfo.md mintick/pointvalue/mincontract; reference/math.md round_to_mintick) [docs]; CME contract specs [verified-web]; study orderflow_micro §1.4; [R4a-T0], [R4a-T1], [R4a-T5].

### Contract specification table and asset-class profile
- **Classification:** E; strong.
- **Definition:** The facts that differ by instrument (contract unit, tick and tick value, hours, settlement, last trading day, roll cycle), and a profile that groups symbols into classes with the same session and volume behaviour.
- **Market mechanism:** Each venue defines its own hours, breaks, auction rules, settlement and listing cycle. Those rules decide where day levels come from, when gaps occur, whether volume exists and what a stop costs.
- **Mathematical implementation:**
  - Specification facts used by APEX (all [verified-web] on cmegroup.com contract-spec pages on 2026-11-28 unless marked):

    | Symbol | Contract unit | Tick (outright) | Tick value | Globex hours (ET) | Listing / roll | Settlement | Last trade |
    |---|---|---|---|---|---|---|---|
    | ES | $50 × S&P 500 | 0.25 | $12.50 | Sun 18:00 - Fri 17:00, daily break 17:00-18:00 | Quarterly H/M/U/Z | Financial | 09:30 ET, 3rd Friday |
    | MES | $5 × S&P 500 | 0.25 | $1.25 | same | Quarterly | Financial | 09:30 ET, 3rd Friday |
    | NQ | $20 × Nasdaq-100 | 0.25 | $5.00 | same | Quarterly | Financial | 09:30 ET, 3rd Friday |
    | MNQ | $2 × Nasdaq-100 | 0.25 | $0.50 | same | Quarterly | Financial | 09:30 ET, 3rd Friday |
    | YM | $5 × DJIA | 1.00 | $5.00 | same | Quarterly | Financial | 09:30 ET, 3rd Friday |
    | RTY | $50 × Russell 2000 | 0.10 | $5.00 | same | Quarterly | Financial | 09:30 ET, 3rd Friday |
    | GC | 100 troy oz | 0.10 | $10.00 | Sun-Fri 18:00-17:00, 60-min break from 17:00 | Monthly (26 consecutive) | Deliverable | 12:30 CT, 3rd-last business day of the contract month |
    | SI | 5,000 troy oz | 0.005 | $25.00 | same as GC | Monthly | Deliverable | 12:25 CT, 3rd-last business day |
    | CL | 1,000 barrels | 0.01 | $10.00 | Sun-Fri 17:00-16:00 CT (= 18:00-17:00 ET), 60-min break | Monthly | Deliverable | 3 business days before the 25th of the prior month |
    | MYM | $0.50 × DJIA | 1.00 | $0.50 | as YM (Sun 18:00 - Fri 17:00 ET, daily break 17:00-18:00) | Quarterly (Mar, Jun, Sep, Dec), 4 consecutive quarters | Financial | 09:30 ET, 3rd Friday [**[R10]** verified-web, CME MYM contract-spec page, opened 2026-12-01] |
    | M2K | $5 × Russell 2000 | 0.10 | $0.50 | as RTY (Sun 18:00 - Fri 17:00 ET, daily break 17:00-18:00) | Quarterly (Mar, Jun, Sep, Dec), 5 consecutive quarters | Financial | 09:30 ET, 3rd Friday [**[R10]** verified-web: CME M2K contract-spec page, opened 2026-11-30 and re-opened 2026-12-01] |
    | MGC | 10 troy oz | 0.10 | $1.00 | as GC (Sun-Fri 18:00-17:00 ET, 60-min break from 17:00) | Feb, Apr, Jun, Aug, Oct and Dec in the nearest 24 months | Deliverable | 3rd-last business day of the contract month [**[R10]** verified-web, CME Micro Gold contract-spec page, opened 2026-12-01; the draft had the listing cycle and last trade as unverified] |
    | MCL | 100 barrels | 0.01 | $1.00 | as CL (Sun 17:00 - Fri 16:00 CT, 60-min break from 16:00 CT) | Monthly, current year + next 3 calendar years | **Financially settled** against the CL final settlement (CL is deliverable) | 1 business day before the corresponding CL contract's last trade [**[R10]** verified-web, CME Micro WTI contract-spec page, opened 2026-12-01] |
    | 6E | €125,000 | 0.00005 | $6.25 | Sun-Fri 17:00-16:00 CT, 60-min break from 16:00 CT | Quarterly (Mar, Jun, Sep, Dec) for 20 consecutive quarters, plus serial months | Deliverable | 09:16 CT, 2 business days before the 3rd Wednesday of the contract month [**[R10]** verified-web, CME Euro FX contract-spec page, opened 2026-12-01]; tick grid confirmed in data [R4a-T0] |
    | MBT | 0.1 BTC | 5.00 per BTC | $0.50 | 24/7 except maintenance Saturday 02:00-04:00 CT and Mon-Fri 16:00-16:02 CT | 6 consecutive months + 4 further quarterly months | Financial, against the CME CF Bitcoin Reference Rate | 16:00 London on the last Friday of the contract month (earlier if that day is not a London and US business day) [**[R10]** verified-web, CME Micro Bitcoin contract-spec page, opened 2026-12-01]; tick grid confirmed in data [R4a-T0] |
    | ZN (10-year T-note) | $100,000 face value | ½ of 1/32 point (= 1/64 = 0.015625) | $15.625 | [unverified] | Quarterly [unverified] | Deliverable [unverified] | [unverified] [search-summary: tick and value] |
    | NG (Henry Hub natural gas) | 10,000 mmBtu | 0.001 | $10.00 | [unverified] | Monthly [unverified] | [unverified] | [unverified] [search-summary: unit, tick, value] |
    | ZC (corn) | [unverified] | [unverified] | [unverified] | Split day session with a morning break [unverified exact times] | [unverified] | Deliverable [unverified] | Daily price limit: initial $0.30/bu, expanded $0.45/bu from 2026-05-01; limits reset each May and November [search-summary of CME notice SER-9730 and the grain price-limit FAQ] |

  - Reading for APEX: the index micros have the same price series and the same tick in index points as their parents, but a tick worth 1/10 as much (MGC and MCL likewise; MBT is 1/50 of the 5-BTC contract). Fixed per-contract commissions therefore weigh about 10× more in ticks (doc 17). MCL's financial settlement and earlier expiry mean a continuous MCL chart can roll on a different day from CL.
  - Asset-class profile `mkt` (from study asset_specific ASSET-1): Index futures, Other futures, FX/spot metals, Crypto, US stocks/ETFs, Cash index, Other. Auto rule: `syminfo.type` + `syminfo.root` + `syminfo.basecurrency`; then an empirical refinement: any bar on a UTC Saturday marks the symbol 24/7 (catches CFDs typed "spot" or "commodity").
  - Knowable: type, root, basecurrency are simple (bar 0). The 24/7 refinement becomes true on the first Saturday bar and is then latched (`var`).
- **Required data:** symbol metadata; bar timestamps.
- **Pine v6 availability:** `syminfo.type` (values include "stock", "fund", "index", "forex", "futures", "crypto", "spot", "commodity"; no "cfd"), `syminfo.root`, `syminfo.basecurrency`, `syminfo.current_contract`, `syminfo.expiration_date`, `syminfo.timezone`, `syminfo.session` [docs: reference/syminfo.md]. Feasible.
- **Proxy limitations:** CFDs and broker-synthetic symbols have no exchange specification; their hours and multipliers are broker choices. `syminfo.type` "spot" covers metals CFDs on some feeds. The profile is a classification, not a guarantee.
- **Useful when:** choosing session templates, gap rules, volume trust and cost presets automatically.
- **Fails when:** exotic symbols are misclassified (default class "Other" keeps generic behaviour; the user can override). Spreads, indices built by the vendor and continuous "!" symbols of non-US exchanges follow different rules.
- **Validation experiment:** H: the auto profile assigns the intended class on a fixed list of 40 TradingView symbols across 7 classes (ES1!, MNQ1!, CL1!, GC1!, 6E1!, EURUSD on two feeds, XAUUSD on two feeds, BTCUSDT.P, BTCUSD spot, AAPL, SPY, SPX, NDX, DAX CFD, …). Metric: share correctly classified, checked by hand in TradingView. Pass: ≥ 95%, and every misclassification falls back to "Other" rather than a wrong session template. Status: NOT RUN (needs TradingView).
- **Existing evidence:** [verified-web] nine CME specification pages; [study: asset_specific] §1.1 trading-day table, ASSET-1 detection code and preset table; Pine docs remarks on `syminfo.type` and `syminfo.volumetype`.
- **APEX recommendation:** INCLUDE-CORE (M02, M12). The profile drives session presets, gap rules, volume trust and cost presets. Redundancy: the profile is an input to F-features below, not a score.
- **Sources:** cmegroup.com contract-spec pages for ES, MES, NQ, MNQ, YM, RTY, GC, SI, CL [verified-web]; study asset_specific §1.1, ASSET-1; Pine docs reference/syminfo.md [docs].

### Exchange-time session templates and DST
- **Classification:** E; strong. Activity follows the local exchange clocks: A; moderate [study: asset_specific A1-A4].
- **Definition:** Sessions (Asia, London, New York AM/PM, RTH, overnight) defined as time windows in a named IANA time zone, evaluated per bar, independent of the chart's display time zone and of the user's local time.
- **Market mechanism:** Liquidity arrives when the relevant cash markets open: Tokyo, China/Hong Kong, Frankfurt/London, New York. US and European clocks change on different dates, so for about four weeks a year European opens sit one hour **later** in New York time: London 08:00 and Xetra 09:00 fall at 04:00 ET instead of 03:00 ET (**[R10]** corrected from "earlier"; recomputed with IANA zones for 2026-03-16 and 2026-10-28 in `math_checks.py` M6, and consistent with study A1's 03:00 → 04:00 ET shift). Japan and China have no DST. A session fixed in UTC or in the user's local time drifts against the market twice a year.
- **Mathematical implementation:**
  - `inS_t = not na(time(timeframe.period, sessStr, tzSess))`, with `sessStr` like `"0930-1600"` and `tzSess` an IANA zone (default `"America/New_York"`). Overnight windows such as `"1800-0930"` are legal; the day digits name the day the session ends [docs: concepts/sessions.md].
  - Coverage-correct membership on coarse charts: a bar belongs to a window if its interval `[time, time_close)` overlaps the window (study ict_time TIME-1 a); on 1H charts, use 30-minute intrabars for exact edges (TIME-1 b).
  - Separate time zone per window: London windows in `"Europe/London"`, Tokyo in `"Asia/Tokyo"`, US in `"America/New_York"`; the user can override each. This is the only way to track mismatch weeks without a hard-coded table.
  - Coverage guard: push a session range as a level only when bars covered at least `covMin = 0.6` of its window (study asset_specific ASSET-1). Stock pre-market "London" (04:00-05:00 only) has coverage 0.33 and is not pushed.
  - Knowable: membership is known at bar open; a session range is complete and usable only on the first bar after the window ends.
- **Required data:** bar open and close times; session strings; time zones.
- **Pine v6 availability:** `time(timeframe, session, timezone)` with series session and timezone; `time_close`; `input.session`; `timestamp(timezone, …)`; IANA strings follow DST automatically, fixed "UTC±n" strings do not [docs: concepts/time.md "Time zone strings", reference/time.md]. Feasible; no request needed.
- **Proxy limitations:** a session window describes time, not who trades. Bars that straddle a window edge on 1H/4H charts blur the boundary unless intrabars are used.
- **Useful when:** building session ranges and opens, the volatility clock (doc 09), event windows (doc 17) and killzone labels.
- **Fails when:** a feed is missing bars inside a window (coverage guard); the chart is daily or higher (sessions are meaningless); the user enters times in their local zone instead of the exchange zone (the input tooltip must say which zone).
- **Validation experiment:** H: with separate IANA zones per window, the European-open activity spike stays inside the "London open" window in all weeks of a year, including the mismatch weeks. Data: index futures 1m over a spring and an autumn transition (C1M covers Mar 2026; a full year is needed). Metric: share of days on which the maximum 15-minute activity in 01:00-05:00 ET falls inside the defined window. Pass: ≥ 85% in mismatch weeks and in normal weeks, against a NY-fixed window that falls below 50% in mismatch weeks.
- **Existing evidence:** [study: asset_specific] A1: the index-futures European-open spike moves from 03:00 to 04:00 ET in 93% of 15 mismatch-week days (one spring; the study grades it moderate); A4: US 08:30/09:30 spikes do not move. **[R10]** The same study notes that the shift is not clean everywhere: on EUR/GBP futures the 02:00 ET bucket stays elevated in mismatch weeks (+0.50 log-ratio) next to the new 03:00 bump, so "the Frankfurt shift is not clean". B1: a Tokyo-local Asia range is not a better target than the NY-fixed one at equal distance (logit +0.031, CI [−0.053, +0.112], n 590 day-symbols): clocks are labels, not edges.
- **APEX recommendation:** INCLUDE-CORE (M12). Defaults: every window has its own exchange time zone input; nothing keys off the user's or chart's local time (APEX ∞ §14 explicitly forbids hard-coding a local zone). Redundancy: the session engine feeds the volatility clock and event windows; it adds no direct score.
- **Sources:** Pine docs concepts/sessions.md, concepts/time.md, reference/time.md [docs]; study asset_specific §1.3, ASSET-1; study ict_time TIME-1.

### Trading-day boundary and measured session clock (bars per day, stub days, holidays)
- **Classification:** E; strong (definitions). The stub-day rule: A; moderate [study: asset_specific D1].
- **Definition:** The trading day that PDH/PDL, daily ATR and "today" statistics refer to, and the measured number of chart bars in a full day and week, used instead of wall-clock ratios.
- **Market mechanism:** The CME trading day runs 18:00 → 17:00 ET (Sunday's 18:00 opens Monday's day); spot FX 17:00 → 17:00 New York on most feeds; crypto 00:00 → 24:00 UTC, seven days; US stocks 09:30-16:00 (with optional pre/post and overnight sessions). Holidays shorten days; outages create stubs. A 5-minute stock chart has 78 bars a day, a futures chart 276, a crypto chart 288 [study: asset_specific §1.8].
- **Mathematical implementation:**
  - Default day boundary = exchange day: `newDay = timeframe.change("D")` (TradingView aligns "D" to the exchange session). Options: "NY midnight", "NY 17:00" (study session_stats SESS-6).
  - Bars per full day: `bpd ← EMA_0.1(dBars)` updated only on days with `dBars/bpd ≥ 0.6`; same for the week (`bpw`).
  - **[R10]** Initialisation (edge case): `bpd` is `na` until the first complete day after the chart's partial first day ends. Seed it with that day's `dBars`; while it is `na`, use the wall-clock ratio and label the clock "warm-up". Without a seed, the `dBars/bpd ≥ 0.6` test divides by `na` and the clock never starts. Re-seed on a timeframe or symbol change.
  - Stub day: a day with fewer than `0.35 · bpd` bars does **not** reset the PDH/PDL tracker, so it merges into the next day. The partial first day on the chart is never pushed as a level.
  - Clock replacement: `f_tfBars(tf) = tf == "D" ? bpd : tf == "W" ? bpw : timeframe.in_seconds(tf)/timeframe.in_seconds()`. Half-lives and √(bars) scalings use it.
  - Half-day label: when the current day's projected count is below `0.75 · bpd`, show "½ DAY".
  - Knowable: `dBars` is known on each bar; a day's classification (full / stub) is known at its last bar, i.e., on the first bar of the next day.
- **Required data:** bar times; `timeframe.change`.
- **Pine v6 availability:** `timeframe.change("D")`, `time_tradingday` (00:00 UTC of the bar's trading day), `dayofweek(time, tz)`, `timeframe.in_seconds()` [docs: reference/time.md, reference/timeframe.md]. Feasible; no request.
- **Proxy limitations:** without a holiday calendar the clock cannot know in advance that today is short; it learns it at the end of the day. A real half-day and a data outage look the same.
- **Useful when:** any session-limited asset (stocks, cash indices, RTH-only charts), any feed with Sunday stub candles, and every holiday week.
- **Fails when:** the chart history is shorter than one full week (falls back to wall clock); on D/W charts (`timeframe.change("D")` is true on every bar; key levels from the day must be gated off there).
- **Validation experiment:** H: replacing wall-clock ratios with measured bars per day improves the calibration of distance-based reach probabilities on session-limited charts. Data: US stock 5m RTH charts (not available locally) or index futures RTH-only 5m built from C1M. Outcome: PDH/PDL reached within H bars. Metric: ECE and Brier of the reach model with each clock. Pass: Brier improves on RTH charts by ≥ 1% relative with a day-block bootstrap CI excluding 0, and does not worsen on ETH charts. Status: NOT RUN.
- **Existing evidence:** [study: asset_specific] wall-clock freshness runs √(288/78) = 1.9× (D) and √(2016/390) = 2.3× (W) too slow on stocks; stub days observed (CME outage 2025-11-27/28 = a 4-bar day; FX Sunday candles); D1: holiday and half-day extremes are not weaker next-day targets (taken 90.9% vs 87.6%, n = 11), so no tier demotion.
- **APEX recommendation:** INCLUDE-CORE (M12, M01). Redundancy: replaces every wall-clock bars-per-period constant in the engine (`hmD`, `hmW`, `f_tfRatio` callers at 1780-1797 of the frozen baseline).
- **Sources:** study asset_specific §1.5, §1.8, ASSET-3; study session_stats SESS-6; Pine docs reference/time.md (`time_tradingday`) [docs].

### RTH and ETH key levels
- **Classification:** E; strong (the sessions exist). Forecasting value: none measured beyond distance [study: asset_specific B2 (A)].
- **Definition:** Prior-day high/low/close computed from regular trading hours (index futures 09:30-16:15 ET; stocks 09:30-16:00) alongside the full electronic day.
- **Market mechanism:** Cash-equity participants, option settlement and many discretionary traders reference the RTH session. On index futures at least one ETH extreme differs from the RTH extreme on 70-85% of days (median gap 0.19-0.28 ADR) [study: asset_specific B1 (A), n = 216 days].
- **Mathematical implementation:**
  - Chart-side tracker on `"0930-1615"` (index futures) or `"0930-1600"` (stocks), `America/New_York`, with the coverage guard. Emit at the end of the window (16:15 / 16:00), not at the next session open.
  - On 30m/1H charts, a 30-minute intrabar tracker gives the exact 09:30 edge; 16:15 rounds to 16:30 on 30m bars (stated in the tooltip).
  - The prior RTH close ≈ settlement on index futures (study classic_levels: ES settlement is the 30-second VWAP ending 16:00 ET; not re-verified here).
  - Knowable: at the bar that closes the RTH window.
- **Required data:** intraday bars covering RTH.
- **Pine v6 availability:** `time()` with a session string; named sessions `"us_regular"` via `ticker.new(syminfo.prefix, syminfo.ticker, "us_regular")` exist [docs: concepts/sessions.md], but the request's mapping onto ETH bars outside its session is not documented, so the chart-side tracker is preferred (study asset_specific §1.2). Feasible.
- **Proxy limitations:** non-US futures have other RTH windows (e.g., FDAX); the preset is US-only.
- **Useful when:** index futures and stock ETH charts, where the "PDH" otherwise includes pre/post-market or overnight prints.
- **Fails when:** charts above 1H; half-days (coverage still full but the window ends early: the tracker must close at the actual last RTH bar).
- **Validation experiment:** see doc 04/05 owners; here only correctness: on ES1! ETH 5m, the tracked RTH high/low equals the 09:30-16:15 extreme of the C1M data on ≥ 99% of days. Pass: ≥ 99%.
- **Existing evidence:** [study: asset_specific] B1 (A) 70-85% of days differ; B2 (A) RTH PDH taken 58.5% vs ETH 50.9% next day, judged geometry, not excess.
- **APEX recommendation:** INCLUDE-OPTIONAL (M12, M04), off by default except "Auto" on stock ETH charts where it replaces the misleading ETH "PDH". Redundancy: overlaps the ETH PDH/PDL when the extremes coincide; de-duplicate by price (keep the higher-tier label once).
- **Sources:** study asset_specific §1.2, ASSET-6; study classic_levels CL-4 (settlement); Pine docs concepts/sessions.md [docs].

### Session-break gap detector and gap-through guard
- **Classification:** E; strong (mechanics). Sizes: A; moderate [R4a-T2].
- **Definition:** A gap bar is the first bar after a time gap (daily halt, weekend, holiday, overnight on RTH charts, outage). A gap-through is a gap bar that opens beyond a level's near edge. A gap-through is not a sweep: no resting order at the level traded at the level.
- **Market mechanism:** While the market is closed, information keeps arriving. Orders resting at a level are filled at the first available price, which can be far beyond the level. Stop orders become market orders at the reopen (doc 16). On RTH-only charts the whole overnight session is a gap.
- **Mathematical implementation:**
  - `gapBar_t = (time_t − time_{t−1}) ≥ max(2 · chartSec, 1800 s) · 1000`. The 30-minute floor stops thin symbols with skipped minutes from counting (study asset_specific).
  - **[R10] Daily and higher charts of session-limited symbols.** On a D chart `chartSec = 86,400`, so the Δt rule flags only bars after a ≥ 2-day break: Mondays and post-holiday days. On a daily stock chart every bar opens after an overnight break, yet Tuesday-Friday bars would not be flagged. That misses most of the GOOG-daily gap-throughs (study B4: 38.4% of PDH takes) that motivate this guard. The study's ASSET-2 code has the same gap. Rule: `gapBar_t = ΔtRule or (sessLimited and timeframe.isdwm)`, with `sessLimited` true for the US stocks/ETF and cash-index profiles and for RTH-only futures charts. Intraday charts of those symbols are already covered by the Δt rule, because the overnight break is ≥ 2 bars long.
  - **[R10, 2026-12-03] Daily halt on 2h-4h charts.** On CME futures the 60-minute halt makes Δt = 2h between the 16:00 bar and the 18:00 bar on a 2h chart, and 4h between the 14:00 and 18:00 bars on a 4h chart, which is below `2·chartSec` (4h and 8h). The Δt rule therefore flags the halt on 1h and lower charts only. The impact is small (halt gaps: median 0.07 ATR1h; stops gapped through 0-1.6% of the time [R4a-T2; E12 B4]), and weekends are still flagged on every intraday timeframe. A rule on the bar boundaries, `time_t − time_close_{t−1} ≥ 1800·1000`, would catch the halt at any timeframe if `time_close` of a session's last (partial) bar equals the session end. The docs do not state that (reference/time.md:81-83), so it is **unverified** and must be checked in TradingView before it replaces or joins the Δt rule.
  - `gap_t = open_t − close_{t−1}`; size in ticks `gap_t / tk` and in units of the last completed 1-hour ATR(14) (`A1h`), or of the chart ATR when the chart is ≥ 1H.
  - Gap-through for a buy-side level with near edge `E`: `gapBar and open > E` (sell-side mirror). On a gap-through: remove the level as "GAPPED", not "SWEPT"; add no raid/sweep evidence; the ledger records `gapHit = true` (the target was reached; it still counts as a hit, and can be filtered).
  - Classes: halt (gap ≤ 120 min and reopen at the session open), RTH overnight (session-limited profiles and RTH-only charts, 120 min < gap ≤ 40 h), weekend (> 40 h), other (holiday, outage). **[R10]** The RTH-overnight class was added: doc 16 keeps a separate gap buffer per class, and its gap sizes (median 1.55 ATR1h on NQ [R4a-T2]) differ from both halts and weekends.
  - Knowable: at the open of the gap bar (time and open are known at the first tick); classification is final at once.
- **Required data:** bar time and open/close.
- **Pine v6 availability:** `time`, `time[1]`, `timeframe.in_seconds()`, `timeframe.isdwm` [docs: reference/timeframe.md]. Feasible, no request.
- **Proxy limitations:** vendor bars sometimes fill halts with flat bars, which hides the gap; then the jump appears inside a bar.
- **Useful when:** every chart. Most valuable on stocks (every open gaps), RTH-only futures charts and Sunday opens.
- **Fails when:** a genuine stop run happens to open just beyond a level after a halt (treated as a gap by design); thin crypto pairs with many skipped bars (floor handles minutes, not hours).
- **Validation experiment:** H: excluding gap-through events from the sweep evidence lowers the variance of the directional-bias readout without changing its out-of-sample calibration. Data: ES/NQ/YM/RTY 1h (C1H) and a stock daily series. Metric: Brier score of the bias model with and without gap-through events; count of sweep events removed. Pass: Brier not worse (difference CI includes or is below 0) and ≥ 90% of removed events are Sunday/RTH opens.
- **Existing evidence:**
  - [R4a-T2] Gap sizes in units of the 1-hour ATR(14) at the pre-gap bar:

    | Gap type | Data, n | median \|gap\| | p90 | P(\|gap\| > 0.5 ATR1h) | P(> 1 ATR1h) |
    |---|---|---|---|---|---|
    | Daily halt 17:00-18:00 ET | NQ 2022-25, 585 | 0.068 | 0.274 | 3.9% | 1.2% |
    | Daily halt | ES/NQ/YM/RTY/GC/CL 2026, 40-48 each | 0.05-0.09 | 0.18-0.28 | 0-4.3% | 0-2.1% |
    | Weekend | NQ 2022-25, 154 | 0.235 | 1.35 | 27.3% | 13.6% |
    | Weekend | 6 symbols 2026, 12 each | 0.40-1.13 | 1.5-4.6 | 42-83% | 25-58% |
    | RTH-only chart, 09:30 open vs prior 15:59 | NQ 2022-25, 758 | 1.55 | 4.05 | 80.9% | 65.8% |
    | RTH-only chart | 6 symbols 2026, 50-60 each | 1.32-1.77 | 3.2-5.3 | 83-88% | 63-72% |
    | Ordinary 1m bar (no time gap) | all, ≈83,000 each | 0-3 ticks | 1-10 ticks | — | — |

    The 2026 weekend sample is small (12 weekends, a volatile quarter, one roll weekend included).
  - [study: asset_specific] B4: 38.4% of PDH and 29.4% of PDL takes on GOOG daily are gap-throughs; ES/NQ 1h 10% overall and 38% on Sunday opens; CL 8.6% (Sunday 23.1%).
- **APEX recommendation:** INCLUDE-CORE (M01, M06). The guard is a correctness fix, not a forecast. Redundancy: shares the `gapBar` flag with the gap-aware ATR, the roll handler and the gap-risk flag of doc 16; compute it once in M01.
- **Sources:** study asset_specific ASSET-2, B4, B5; [R4a-T2] `t2_gaps.py` → `out_t2.txt`.

### Gap-aware ATR on session-limited charts
- **Classification:** E (definition of true range) + A; moderate.
- **Definition:** A true range that excludes the overnight gap on gap bars when the chart is session-limited, so ATR measures intraday movement and the overnight variance is handled once, as a separate term.
- **Market mechanism:** Wilder's true range includes the jump from the prior close. On an RTH stock chart one bar per day carries the whole overnight move (the overnight return is 38% of daily return variance on GOOG daily 2004-13 [study: asset_specific B5]). ATR then jumps after every open and every √H-scaled forecast is inflated all day.
- **Mathematical implementation:**
  - `TRx_t = gapBar_t ? (high_t − low_t) : TR_t`; `ATRg = RMA(TRx, 14)`. Use `ATRg` when the profile is stocks or cash index, or when the user selects RTH-only on futures; otherwise the standard ATR.
  - Overnight variance as an explicit term: `σ²_gap = mean over the last 60 gap bars of min((gap/ATRg)², q95)` (in ATRg² units; q95 = the 95th percentile of the same 60 values), added once to any horizon that crosses a session break. Until 20 gap bars exist, use the profile prior and label it.
  - **[R10] Correction.** The draft used the *median* of the squared gaps. That estimates a quantile, not a variance: for normal gaps the median of z² is 0.455·σ², and on real RTH gaps it is lower still. R10-C2 on NQ 2022-25 RTH 09:30 gaps in ATR1h units (n = 758): mean z² = 6.04, median z² = 2.40, ratio 0.40; the winsorised (q95) mean is 5.43. A median-based σ²_gap would therefore understate the overnight variance by about 2.5×. The winsorised mean keeps most of the variance and limits the effect of single news gaps.
  - Knowable: at the close of each bar; `σ²_gap` updates at each gap bar.
- **Required data:** OHLC; gap flag.
- **Pine v6 availability:** `ta.tr(true)`, `ta.rma` [docs: reference/ta.md]. Feasible.
- **Proxy limitations:** differs from the platform's built-in ATR; the tooltip must say so.
- **Useful when:** stocks, ETFs, cash indices, RTH-only futures charts.
- **Fails when:** 24-hour futures and FX charts, where gaps are small (halt median 0.07 ATR1h [R4a-T2]) and the standard ATR is fine.
- **Validation experiment:** H: on RTH-only charts the gap-aware ATR forecasts next-bar intraday range better than the standard ATR. Data: ES/NQ RTH-only 5m built from C1M (and stock data if obtained). Metric: QLIKE loss of `ATR` vs `ATRg` as a forecast of next-bar `high − low`, excluding gap bars. Pass: QLIKE lower with a day-block bootstrap 95% CI excluding 0.
- **Existing evidence:** [study: asset_specific] B5: Sunday-open 1h bars on ES/NQ/CL inflate ATR14 by median 1-2%, p90 14-17%; GOOG overnight return = 38% of daily variance. [R4a-T2] RTH-chart gap median 1.3-1.8 ATR1h. Doc 09 (R6) covers estimator choice.
- **APEX recommendation:** INCLUDE-CORE (M09) with "Auto" (on for stocks/cash index/RTH-only charts; off on 24-hour charts). Redundancy: replaces, not adds to, the ATR; one ATR series system-wide.
- **Sources:** study asset_specific ASSET-9, B5; doc 09; Pine docs reference/ta.md [docs]; [R4a-T2].

### Continuous-contract roll handler and back-adjustment
- **Classification:** E; strong.
- **Definition:** Continuous futures (e.g., ES1!) splice successive contracts. On TradingView the default chart is unadjusted, so at each switch the price jumps by the spread between the old and new contract. Back-adjustment shifts past contracts by that difference.
- **Market mechanism:** Futures on a non-dividend-neutral underlying trade at spot plus carry. For equity indices the next quarterly contract trades above the front when interest rates exceed the dividend yield (cost of carry ≈ S·(r − q)·T); for commodities the curve can be in contango or backwardation. A splice therefore creates a jump that no trader experienced.
- **Mathematical implementation:**
  - Detection with one same-timeframe request: `tkAdj = ticker.modify(syminfo.tickerid, backadjustment = backadjustment.on)`; `cAdj = request.security(tkAdj, timeframe.period, close)`; `adjD = close − cAdj`; `rollJ_t = adjD_t − adjD_{t−1}`; `rollBar = |rollJ| > 2·tk`. On a chart that is already back-adjusted, `adjD ≡ 0` and the handler is inert (study asset_specific ASSET-4). **[R10]** The step test assumes additive back-adjustment, so that `adjD` is constant between switches. The study quotes TradingView support (43000685266): past contracts are shifted by "the difference between the Close of the new and old contracts for the nearest daily bar to the switching point". That is additive, so the assumption holds. The Pine docs mirror does not state the method. A ratio adjustment would make `adjD` drift with price and trigger false roll bars on large bars.
  - Phase 1 (correctness): on `rollBar` and the next two bars, skip FVG/OB/displacement creation; treat the bar as a gap bar for sweeps; exclude windows containing it from every outcome ledger; flag "ROLL +x — enable back-adjust".
  - Phase 2 (optional): add `rollJ` to every stored price level so distances stay consistent.
  - Knowable: on the switch bar, for history. A roll that happens while the chart is live is not visible in the back-adjusted request until the chart reloads; until then only the gap guard protects (study asset_specific §1.10).
- **Required data:** the continuous symbol and its back-adjusted variant.
- **Pine v6 availability:** `ticker.modify(tickerid, session, adjustment, backadjustment, settlement_as_close)`; the setting "only affects the data from symbols with this option available" [docs: reference/ticker.md:130-145]; `syminfo.current_contract` is na unless continuous [docs]. Cost: one `request.security` (limit 40 unique, 64 on Ultimate [docs: writing_scripts/limitations.md:206]). Feasible.
- **Proxy limitations:** TradingView's switch date follows its own volume-based rule (study asset_specific, TradingView support 43000691027 via search), which can differ from a trader's own roll date. The back-adjusted history is not tradeable prices; levels from the distant past are shifted.
- **Useful when:** any unadjusted continuous futures chart, especially CL (12 rolls a year), GC (6), and index futures (4).
- **Fails when:** the vendor flips contracts at odd times (study: Sep 2025 had no clean step because the vendor switched on Sep 3); live rolls (see above); data with interleaved contract months need de-interleaving first. GC 1m: 0.70% of bars (n = 474) open > 0.3% away from the prior close [R4a-T0]. T0 does not test reversion; **[R10]** R10-C3 measured that 65.4% of them (310/474) reopen within 0.1% of the pre-jump close within 5 bars, which is the interleave signature.
- **Validation experiment:** H: Phase 1 removes artefact sweeps and FVGs at roll bars without affecting other bars. Data: ES1!, NQ1!, CL1! unadjusted 1h on TradingView with known switch dates (or C1H with the measured roll reopen bars). Metric: number of sweeps/FVGs created within 3 bars of a roll bar, before vs after. Pass: zero artefact events after; no change elsewhere. Status: NOT RUN in Pine (needs TradingView); offline equivalent possible on C1H.
- **Existing evidence:**
  - [R4a-T2] Reopen jumps at the index rolls in the unadjusted C1H data (Sunday 18:00 ET, roll plus weekend mixed): 2025-12-14 ES +56.50 pts (+226 ticks, 3.1 ATR1h), NQ +260.75 (+1,043 ticks, 2.7), YM +332 (3.0), RTY +19.9 (2.2); 2026-03-15 ES +34.50 (+138 ticks, 1.4), NQ +164.75 (1.5), YM +289 (1.8), RTY +9.9 (0.7). On 2025-06-08, NQ (+944 ticks, 3.2), YM (+296, 2.7) and RTY (+168, 2.3) jumped, but ES moved only +21 ticks (0.3): the vendor switched ES on a different day. The September 2025 roll shows no step on any index (−0.1 to −0.4 ATR1h) because of the vendor flips listed next.
  - [R4a-T2] The largest 1h jumps also include vendor contract flips (ES +229 ticks on 2025-08-31 20:00, −224 on 2025-09-03 00:00) and CL data holes (−17.7 ATR1h on 2025-08-10).
  - [study: asset_specific] B6/C1: carry predicts about +40-50 ES points per quarter at 2025-26 rates; back-adjustment off by default (TradingView support 43000685266); live rolls appear only after reload.
  - [study: x1_tv_validation] Entering at the next open instead of the signal close changes R by 0.50R on average on GC 1h because of session and roll gaps, against 0.03-0.06R on clean CME data.
- **APEX recommendation:** INCLUDE-CORE for Phase 1 (M01, M06, M21); Phase 2 level shifting INCLUDE-OPTIONAL. The user guide recommends back-adjusted charts for analysis. Redundancy: the roll bar is a special gap bar; it reuses the gap guard.
- **Sources:** Pine docs reference/ticker.md, reference/syminfo.md [docs]; study asset_specific §1.4, §1.10, ASSET-4, B6; study x1_tv_validation §2.3; [R4a-T0], [R4a-T2].

### Settlement price, expiry and last trading day
- **Classification:** E; strong.
- **Definition:** The daily settlement price (used for margining) can differ from the last traded price; contracts stop trading on a defined day (index futures 09:30 ET on the third Friday of the contract month, financially settled; GC/SI/CL deliverable with their own last-trade rules [verified-web]).
- **Market mechanism:** Settlement is computed by the exchange over a window near the close; last-day trading and the final settlement process (for equity index futures, a special opening quotation of the cash index) can produce unusual prints. Volume migrates to the next contract during roll week.
- **Mathematical implementation:**
  - Daily bars: on futures, TradingView shows settlement as the daily close by default (`settlement_as_close.on`; study asset_specific §1.10). HTF daily structure therefore uses settlement closes. Tooltip only; no code path changes.
  - Non-continuous contracts: `daysToExpiry = (syminfo.expiration_date − time) / 86,400,000` (calendar days; `expiration_date` is "the start of the last day" of the contract [docs]). Show a notice when `daysToExpiry ≤ 7` calendar days, which is about 5 trading days. **[R10]** The draft compared calendar days with a trading-day threshold. A trading-day count would need a holiday calendar, which Pine does not have.
  - Continuous contracts: expiry is handled by the roll handler.
  - Knowable: metadata on bar 0.
- **Required data:** metadata.
- **Pine v6 availability:** `syminfo.expiration_date` (non-continuous only), `ticker.modify(..., settlement_as_close)` [docs]. Feasible.
- **Proxy limitations:** the settlement procedure itself is not visible; the bar only carries the result.
- **Useful when:** daily structure on futures; users charting a specific contract month.
- **Fails when:** the user mixes RTH closes and settlement closes when comparing with other platforms.
- **Validation experiment:** correctness only: on ES1! daily, the close equals the published settlement on ≥ 99% of days (requires a settlement series; NOT RUN).
- **Existing evidence:** [verified-web] termination rules on the nine CME pages; [study: asset_specific] §1.10 settlement-as-close default.
- **APEX recommendation:** INCLUDE-OPTIONAL (M02 notice, M25 tooltip). Low effort, informational. Redundancy: none.
- **Sources:** CME contract-spec pages [verified-web]; Pine docs reference/syminfo.md, reference/ticker.md [docs]; study asset_specific §1.10.

### Term structure: basis, carry, contango, backwardation and roll yield
- **Classification:** E; strong (definitions and carry arithmetic). Directional or target-ranking value for APEX: untested (evidence none).
- **Definition:**
  - Basis `B = F − S` (futures minus spot). Calendar spread `CS = F1 − F2` (front minus the next listed contract).
  - Contango: deferred above front (`F2 > F1`). Backwardation: deferred below front (`F2 < F1`).
  - Roll yield: the part of a futures position's return that comes from convergence to spot and from rolling into the next contract. For a long position it is positive in backwardation and negative in contango, other things equal.
- **Market mechanism:**
  - Cost of carry: `F = S · exp((r + u − q − y) · T)`, with r = financing rate, u = storage cost, q = income (dividends) and y = convenience yield, all annual, and T = years to expiry. For equity indices `F ≈ S · (1 + (r − q)·T)`.
  - When r > q, the next quarterly index contract trades above the front. That is why the unadjusted continuous ES/NQ/YM/RTY charts jumped up at the last two rolls [R4a-T2].
  - Commodities can invert (backwardation) when inventories are tight and the convenience yield is high.
  - Who is on the other side: hedgers (producers short, consumers long), index and ETF products that roll on published calendars, and arbitrageurs who keep the basis inside carry bounds.
- **Mathematical implementation:**
  - Second-contract request: `tk2 = syminfo.prefix + ":" + syminfo.root + "2!"`; `c2 = request.security(tk2, timeframe.period, close)`. The "2!" naming is TradingView's continuous second-month convention; it is not confirmed for every root, so guard with `na(c2)`.
  - Spread in ticks: `cs_t = (close − c2) / tk`.
  - State: `CONTANGO` if `c2 > close + 2·tk`; `BACKWARDATION` if `c2 < close − 2·tk`; else `FLAT`.
  - Annualised carry: `carry = ln(c2 / close) / Δτ`, with Δτ the listing gap in years (0.25 for quarterly index futures, 1/12 for monthly CL). This needs a per-root listing-cycle table; without one, show ticks only. **[R10]** Edge case: guard `close > 0 and c2 > 0` (and `na(c2)`), because the logarithm is undefined for non-positive prices; front-month WTI settled below zero in April 2020 [general knowledge, not opened here]. Fall back to the tick spread.
  - Roll-step forecast: on an unadjusted continuous chart the next switch jumps by about `c2 − c1`. This is shown as a notice ("next roll ≈ +x ticks") during the last 10 trading days before the expected switch.
  - Knowable: at each confirmed bar (both series closed). A 1-bar lag on the request is unnecessary when both series run on the same timeframe and the value is used only at confirmed bars.
- **Required data:** the second continuous contract; optionally a spot or cash-index series for the basis (cash indices trade only in RTH and have stale opening prints [study: asset_specific]).
- **Pine v6 availability:** `request.security` (1 call of the 40/64 budget), `syminfo.root`, `syminfo.prefix` [docs]. Feasibility: partial (symbol naming per root and per vendor).
- **Proxy limitations:**
  - The second month is thinner and can print stale bars in thin hours. Its session can differ from the front's.
  - On daily bars, settlement and last-trade closes differ.
  - A calendar spread is not the basis. For equity indices it mixes rates with seasonal dividends.
- **Useful when:** anticipating the size of a roll gap; explaining why back-adjusted and unadjusted levels disagree; commodity context (for example, a crude curve flipping into backwardation).
- **Fails when:** the front is near expiry and illiquid; a root has no "2!" series; spot FX and crypto spot (no term structure; perpetuals use funding instead).
- **Validation experiment:**
  - (a) Correctness, pre-registered.
    - H: the roll-step forecast `c2 − c1` on the last bar before the switch equals the measured jump on the switch bar within 2 ticks plus the bar's ordinary move.
    - Data: TradingView ES1!/ES2!, NQ1!/NQ2!, CL1!/CL2! over 8 rolls each.
    - Metric: absolute error in ticks. Pass: median ≤ 2 ticks + median |ΔC| of ordinary bars.
    - NOT RUN: no second-month data locally.
  - (b) Research.
    - H: CL backwardation state changes the next-day PDH/PDL reach rate relative to the distance-only model.
    - Data: ≥ 5 years of CL 1h.
    - Metric: logit coefficient of the state, with a day-block bootstrap CI.
    - Pass: CI excludes 0 with the same sign in both halves.
- **Existing evidence:**
  - [R4a-T2] Measured index roll jumps (ES +226 ticks on 2025-12-14, +138 on 2026-03-15) have the sign that positive carry predicts.
  - [study: asset_specific] B6/C1: carry predicts about +40-50 ES points per quarter at 2025-26 rates; the measured steps were +56.5 and +34.5 points.
  - A literature on commodity carry and term-structure premia exists, but it was not opened here (unverified). It concerns monthly returns, not intraday liquidity targets.
- **APEX recommendation:** the roll-step forecast notice is INCLUDE-OPTIONAL (off by default) as part of the roll handler (M01). The term-structure state is RESEARCH-ONLY. Redundancy: it shares the roll handler's notice. Funding is the perpetual-swap analogue of carry; never use both on one symbol.
- **Sources:** study asset_specific §1.4, B6, C1; [R4a-T2] `out_t2_roll.txt`; Pine docs reference/syminfo.md, concepts/other_timeframes_and_data.md (request patterns) [docs]; carry formula is textbook (no specific source opened).

### Notional value, margin and leverage
- **Classification:** E; strong.
- **Definition:**
  - Notional value per contract: `N = P × pointvalue`. For example, ES at 6,000 × $50 = $300,000; MES = $30,000.
  - Initial and maintenance margin (performance bond) are set by the exchange clearing house and raised by brokers. Leverage `L = N / margin`.
  - Crypto perpetuals: venue-set leverage tiers and liquidation prices.
- **Market mechanism:** margin is collateral, not a cost. Clearing houses raise margins when volatility rises. A position whose equity falls below maintenance is called or liquidated. On crypto venues, forced liquidations cluster and can cascade [study: orderflow_micro §1.13].
- **Mathematical implementation:**
  - `N_t = close · syminfo.pointvalue · q` (contracts q).
  - Risk as a share of notional: `S · pv · q / N = S / close` (dimensionless). **[R10]** The draft's `S · pv / N` dropped q and was off by a factor of q for q > 1. Example: ES stop of 10 points at 6,000 gives 0.17% of notional for any q.
  - Leverage only from a user input `M` (margin per contract): `L = N / M`.
  - Perpetual liquidation distance (isolated margin, fees ignored): approximately `entry · (1/L − mmr)`, with mmr = maintenance margin rate. It is venue-specific and is documented here, not implemented.
  - Knowable: at bar close.
- **Required data:** price; point value; user margin input.
- **Pine v6 availability:** `syminfo.pointvalue`; the strategy twin's `margin_long` / `margin_short` parameters [docs: reference/strategy.md]. Feasible for notional; infeasible for real margins (not in any data feed).
- **Proxy limitations:** margins change over time and by broker; FX and CFD point values are 1 in Pine, so notional is wrong there.
- **Useful when:** context for position size; explaining why a micro, not an E-mini, is needed for a small account.
- **Fails when:** for non-futures, non-USD accounts and CFDs.
- **Validation experiment:** unit test. Hand-computed notional for ES, MES, NQ, GC and CL at fixed prices must match the readout. Pass: exact.
- **Existing evidence:** contract multipliers [verified-web, search-summary]. No study replication applies.
- **APEX recommendation:** EXCLUDE as a chart readout: margin is unobservable, and a leverage display invites over-sizing (study trade_mgmt §1.19 on Kelly). Notional appears only inside doc 17's optional position-size readout. Strategy twin: set margin explicitly so tester results are not leverage artefacts. Redundancy: position sizing (doc 17).
- **Sources:** CME contract specs [verified-web]; Pine docs reference/strategy.md [docs]; study trade_mgmt §1.19; study orderflow_micro §1.13.

### Non-decimal price grids and price formatting (Treasury futures, FX pips, crypto)
- **Classification:** E; strong.
- **Definition:**
  - Some contracts quote in fractions. Treasury futures trade in 32nds of a point and fractions of 32nds; the 10-year note's tick is ½ of 1/32 = 1/64 = 0.015625 points, worth $15.625 [search-summary].
  - Spot FX quotes in pips (0.0001; 0.01 for JPY pairs), and many feeds add a fractional "pipette" digit.
  - Crypto ticks differ by venue and price level.
- **Market mechanism:** the grid is a venue convention. The economic unit is always `mintick × pointvalue`.
- **Mathematical implementation:**
  - All internal arithmetic is in ticks: `ticks = Δ / syminfo.mintick`. This is valid for 1/64 grids, because `syminfo.mintick = syminfo.minmove / syminfo.pricescale` [docs: reference/syminfo.md:165-167].
  - Equality tests use a half-tick tolerance (`|a − b| ≤ 0.5·tk`), never `==`, because 0.1-style ticks are not exact in binary. The frozen v2 already does this (lines 1112, 1142, 1216).
  - Display: `str.tostring(x, format.mintick)` returns a decimal string rounded to the tick [docs: reference/constants.md:160, reference/str.md:508]. It does not render 32nds. A Treasury label needs a helper, e.g., `h = math.floor(x)`, `t = (x − h) · 32`, printed as `h + "'" + str.tostring(t, "00.0")`. How TradingView's own price scale shows fractions is unverified.
  - Pip helper for FX cost inputs: let `d = math.round(math.log10(1 / syminfo.mintick))`. If `syminfo.type == "forex"` and `d` is odd (5-decimal or 3-decimal JPY feeds), then `pip = 10 · mintick`; otherwise `pip = mintick`. This is a heuristic, to be confirmed per feed.
  - Knowable: bar 0.
- **Required data:** symbol metadata.
- **Pine v6 availability:** `syminfo.mintick`, `syminfo.minmove`, `syminfo.pricescale`, `format.mintick`, `math.round_to_mintick` [docs]. Feasible.
- **Proxy limitations:** the pip heuristic fails on metals and CFDs (XAUUSD's "pip" is a broker convention). Some FX feeds publish a finer grid than the tradeable one.
- **Useful when:** costs are entered in pips; drawing level labels on Treasury futures.
- **Fails when:** exotic feeds use non-standard decimals.
- **Validation experiment:** unit test in TradingView on ZN1!, ZB1!, EURUSD (two feeds), USDJPY, XAUUSD and BTCUSDT. Pass: the computed pip and tick counts match the platform's ruler tool on all symbols except those flagged "pip undefined". NOT RUN (needs TradingView).
- **Existing evidence:** [search-summary] ZN tick and value; Pine docs.
- **APEX recommendation:** INCLUDE-CORE (M02) as part of the normalisation layer: ticks internally, a half-tick tolerance for equality, a fractional label helper for 32nds symbols, and a pip helper used only for FX cost inputs. Redundancy: none; it is part of the unit system.
- **Sources:** Pine docs reference/syminfo.md:118-169, reference/constants.md:160, reference/str.md:498-508 [docs]; Barchart/AMP contract pages via search [search-summary].

### Other commodity futures: energy, grains, softs, livestock
- **Classification:** E; strong (sessions and limits exist). APEX evidence: none (no local data beyond CL, GC and SI).
- **Definition:**
  - Agricultural futures trade a shorter split day: an evening/overnight session and a day session with a pause between them [exact current times unverified].
  - They carry daily price limits that reset twice a year. Corn's initial limit is $0.30/bu and the expanded limit $0.45/bu from 2026-05-01; resets are each May and November [search-summary of CME notice SER-9730 and the grain price-limit FAQ].
  - Natural gas (NG: 10,000 mmBtu, 0.001 = $10 [search-summary]) and other energies trade a near-24-hour Globex schedule [unverified for NG].
  - Scheduled reports (USDA crop reports, EIA petroleum Wednesdays for CL, EIA gas storage for NG [day and time unverified]) are event risks for doc 17's lists.
- **Market mechanism:**
  - A limit day stops price discovery: price cannot trade beyond the limit, orders queue, and the next session gaps.
  - Split sessions create one or more intraday gap bars per day.
  - Seasonal supply and demand (crop cycle, heating and cooling demand) shapes the curve and the volatility clock.
- **Mathematical implementation:**
  - No special code. The generic gap-bar detector (`≥ max(2·tf, 30 min)`) catches session pauses. The frozen-bar flag (≥ 3 zero-range, zero-volume bars) catches halts.
  - A limit-locked run prints flat bars **with** volume. A limit-lock heuristic is therefore RESEARCH-ONLY (as in the price-limit feature).
  - The "Other futures" profile turns on the gap guard and the roll handler; monthly and irregular roll cycles are detected, not tabled.
  - Knowable: at each bar.
- **Required data:** bars; optional user event list.
- **Pine v6 availability:** generic. Feasible.
- **Proxy limitations:** limit values are not in the data; limit days look like quiet bars; deferred months are thin.
- **Useful when:** any agricultural or energy chart.
- **Fails when:** limit days; contract months with little volume; irregular listing cycles that make the continuous contract switch at odd times.
- **Validation experiment:** correctness on a corn 5m chart in TradingView. The day-session pause must produce exactly one gap bar per day, with no sweep evidence on it. Pass: 100% of 20 days. NOT RUN.
- **Existing evidence:** search summaries only; no local data.
- **APEX recommendation:** INCLUDE-CORE as coverage by the generic machinery (gap bars, frozen bars, roll handler, event lists). No asset-specific feature. Redundancy: entirely the generic mechanisms.
- **Sources:** CME notice SER-9730 and the CME grain/oilseed price-limit FAQ via search [search-summary]; NG and ZN contract facts via search [search-summary].

### Opening and closing auctions (equities, ETFs, futures settlement)
- **Classification:** E; strong (the auctions exist); the share of volume is A/E; moderate [search-summary].
- **Definition:** US listing exchanges open and close the regular session with single-price call auctions (NYSE opening/closing auctions; Nasdaq Opening/Closing Cross). Imbalance information is published before the cross.
- **Market mechanism:** Between the opening and closing auctions, exchanges run a continuous double auction: a central limit order book in which incoming marketable orders match resting buy and sell limit orders by price, then by the venue's priority rule (doc 16). Futures have one such book per contract; US equities trade the same stock on many lit exchanges, electronic communication networks and alternative trading systems, and off-exchange, which is one reason a single venue's volume differs from the consolidated tape (**[R10]** added to cover APEX ∞ §2.3 "ECNs" and "continuous double auctions"; established market structure, no source opened in this pass; doc 02 does not cover it either). Index funds and benchmarked investors trade at the close; closing-auction volume concentrates liquidity in one print. Recent estimates put the US closing auction around 9-12% of consolidated volume (NYSE: 9.44% of notional across US equities in Q2 2024; an academic estimate 7.5% in 2018 vs 3.1% in 2010) [search-summary of NYSE data-insights and an AEA 2021 paper; pages not opened].
- **Mathematical implementation:** APEX cannot see the auction book. It can only flag the first and last RTH bar (`session.isfirstbar_regular`, `session.islastbar_regular`) and mark their volume as auction-inclusive, so volume percentiles exclude them or treat them as a separate bucket: `relVol_t` computed against the same time-of-day bucket only. Knowable at the bar.
- **Required data:** intraday bars with session information.
- **Pine v6 availability:** `session.isfirstbar_regular`, `session.islastbar_regular`, `session.ismarket` [docs: concepts/sessions.md]. Note: `islastbar` may not fire on thin symbols if no update occurs in the last bar [docs]. Feasible.
- **Proxy limitations:** no imbalance data; the auction price and the continuous-trading prints share one bar.
- **Useful when:** volume features on stocks/ETFs (doc 08): without time-of-day bucketing, the closing bar always looks like a volume spike.
- **Fails when:** cash index charts (no volume); futures (no auction at 16:00; settlement is a VWAP window).
- **Validation experiment:** H: time-of-day-bucketed relative volume removes the open/close spike artefact. Data: stock 5m (not available). Metric: share of "volume spike" flags in the first/last bar. Pass: falls to within 1.5× of the mid-day share. NOT RUN (data need).
- **Existing evidence:** [search-summary] closing-auction shares as above; study asset_specific: cash-index "open" prints before components trade (gap statistics invalid on cash indices).
- **APEX recommendation:** INCLUDE-OPTIONAL as bar flags feeding the volume engine's time-of-day buckets (M10). Never infer "institutional" activity from auction volume. Redundancy: the time-of-day bucketing also serves doc 08's relative volume.
- **Sources:** NYSE data-insights "closing auction price discovery opportunities reach new highs" and an AEA 2021 preliminary paper [search-summary]; Pine docs concepts/sessions.md [docs]; study asset_specific §1.1.

### Price limits, circuit breakers and trading halts
- **Classification:** E; strong (rules exist) [search-summary of CME FAQ pages].
- **Definition:** Exchange rules that cap or pause trading after large moves. For CME US equity index futures (rules as summarised from CME FAQ pages, mostly about the October 2020 change): overnight limits of ±7% with a 3.5% dynamic circuit breaker that pauses trading for two minutes; regular-hours levels coordinated with the stock market's 7%/13%/20% halts [search-summary; current CME Rule 589 not opened]. Single stocks have limit-up/limit-down bands; crypto venues have none of these.
- **Market mechanism:** At a limit, orders queue and price cannot trade through; after a pause the market reopens, often with a gap.
- **Mathematical implementation:** APEX treats a halt as data, not a signal: a missing-bar run inside a session flags `dataGap`; a run of ≥ 3 zero-range bars with zero volume inside a session flags `frozen`. Both lower the data-quality weight (M01) and suppress new structure on those bars. Knowable at each bar.
- **Required data:** bars, volume.
- **Pine v6 availability:** basic bar variables. Feasible.
- **Proxy limitations:** a limit-locked market can still print bars at the limit price; APEX cannot tell "locked" from "quiet".
- **Useful when:** crash days, single-stock news halts.
- **Fails when:** feeds fill halts with synthetic flat bars.
- **Validation experiment:** none for forecasting; red-team test (APEX ∞ §29) with a synthetic halt fixture: no new sweeps/FVGs on frozen bars. Pass: zero events.
- **Existing evidence:** [search-summary] CME price-limit FAQs.
- **APEX recommendation:** RESEARCH-ONLY for limit detection; INCLUDE-CORE for the generic data-gap/frozen-bar quality flag (M01). Redundancy: same flag family as gap bars.
- **Sources:** CME "U.S.-Based Equity Index Futures Price Limits: Frequently Asked Questions" and "Understanding Price Limits and Circuit Breakers" [search-summary, not opened].

### Volume quality by feed type
- **Classification:** E; strong (feed definitions). Proxy quality: A; moderate [R4a-T6].
- **Definition:** What the `volume` series measures on each asset class, and how much APEX may trust volume-based features there.

  | Feed type | Example | What `volume` is | Trust class |
  |---|---|---|---|
  | Centralised futures | ES1!, CL1!, 6E1! | Contracts traded on one exchange (complete) | FULL |
  | Spot FX | EURUSD on a broker or aggregator | Usually an activity count of the feed's own price updates ("tick volume"); some aggregators supply their own traded volume | PROXY |
  | US equities, ETFs | AAPL, SPY | Feed-dependent: consolidated tape or a single venue; auctions inside first/last bar; a large off-exchange share | PARTIAL |
  | Crypto spot / perps | BTCUSDT, BTCUSDT.P | One venue's volume (base or quote units); venue-specific prints | PARTIAL (single venue) |
  | Cash indices | SPX, NDX | None | NONE |
  | CFDs | XAUUSD, DE40 | Broker activity count or none | PROXY / NONE |

- **Market mechanism:** Futures trade on one central limit order book, so the count is complete. FX is a decentralised OTC market with no consolidated tape, so a broker feed can only count its own updates. Equities trade across many venues and off-exchange. Crypto is fragmented across venues with different participants and fees.
- **Mathematical implementation:**
  - Volume trust weight `wV ∈ {1.0 FULL, 0.6 PARTIAL, 0.4 PROXY, 0 NONE}` from the profile; override input.
  - Empirical dead-volume test (replaces `syminfo.volumetype`): `vDead = math.sum(nz(volume), 50) == 0`. If dead → `wV = 0`, volume features off, panel shows "VOL n/a". **[R10]** The draft wrote `sum(volume, 50) == 0`. In v6 the function is `math.sum` [docs: reference/math.md:412], and a feed that returns `na` volume would never be flagged, because every comparison with an `na` operand returns false [docs: language/type_system.md:907]. `nz()` makes `na` volume count as dead.
  - `syminfo.volumetype == "tick"` → PROXY label "tick volume".
  - Volume features must be time-of-day relative (`v_t / median(v at the same clock slot over 20 days)`), which removes most of the session-share distortion of tick counts.
  - Knowable at each bar; the dead test needs 50 bars of history.
- **Required data:** volume; metadata.
- **Pine v6 availability:** `volume`; `syminfo.volumetype` ("base", "quote", "tick", "n/a"; returned "on some symbols only, mostly in the crypto sector") [docs: reference/syminfo.md:837-847]. `request.footprint()` is Premium/Ultimate-only and limited to one call per script [docs: reference/request.md:168-170]. Feasible.
- **Proxy limitations:** a tick count weights a 1-lot change like a 500-lot change; it overstates activity in thin sessions. Single-venue crypto volume misses other venues. Candle colour does not give aggressor side: a lower-timeframe candle-sign delta proxy matches true taker delta only 60-66% of the time [study: orderflow_micro D1].
- **Useful when:** choosing whether volume profile, relative volume and VWAP weighting carry information (doc 08).
- **Fails when:** a feed changes its volume definition, or a CFD reports zeros on some bars.
- **Validation experiment:** H: on FX, a volume profile built from activity counts locates the same POC as one built from real futures volume. Data: EURUSD spot tick-volume bars and 6E futures volume for the same weeks (spot tick volume not available locally). Metric: share of sessions with POC within 0.25 ATR. Pass: ≥ 70%. NOT RUN (data need).
- **Existing evidence:** [R4a-T6] This is an analogue test, not spot-FX tick volume itself. The activity count is the number of 1-second records whose close differs from the previous record's close, so it counts at most one change per second; a broker tick count is finer. On CME 6E (5-minute bars built from 1-second records, n = 6,128, Mar-Apr 2026), this count correlates with real volume at r = 0.864 on logs (0.737 after removing the time-of-day profile); for MBT (n = 3,080) r = 0.920 (0.884). But session shares shift: 6E Asia carries 15.6% of price changes but only 10.6% of contracts; median contracts per price change 15.4 (6E) vs 4.4 (MBT). [study: orderflow_micro] true-delta tests on Binance taker volume; delta proxies 60-66% sign agreement.
- **APEX recommendation:** INCLUDE-CORE (M10, M01, M15): a volume-trust weight on every volume-derived feature, plus the dead-volume test. No feature may contribute a normal score when `wV = 0` (spec 13.2). Redundancy: volume features share one trust weight; do not apply it twice.
- **Sources:** Pine docs reference/syminfo.md, reference/request.md [docs]; study orderflow_micro §1.10, D1; study asset_specific §1.9, ASSET-7; [R4a-T6] `t6_tickvol.py` → `out_t6.txt`.

### Crypto: 24/7 sessions, weekends and perpetual funding
- **Classification:** E; strong (mechanics). Weekend compression: A; strong. Funding as a directional state: A; moderate-weak (one asset, one venue) [study: x1_positioning].
- **Definition:** Crypto spot and perpetual swaps trade continuously. The trading day is the UTC day. Perpetuals have no expiry; a funding payment between longs and shorts, settled at fixed times (Binance: 00/08/16 UTC, faster when capped), ties the perp price to the index.
- **Market mechanism:** Funding `F = P̄ + clamp(I − P̄, −0.05%, +0.05%)` per 8 hours, with `I = 0.01%` and `P̄` the time-weighted premium index (Binance-style) [study: x1_positioning §1.8]. When the perp trades above spot, longs pay shorts. Weekend and local-evening activity is lower; liquidation cascades concentrate forced selling within about 30 minutes [study: orderflow_micro].
- **Mathematical implementation:**
  - Weekend flag on 24/7 symbols: `wkend = dayofweek(time, "UTC") ∈ {Saturday, Sunday}`; FX-style session pools and killzones are gated off on weekends (label "WEEKEND"); the volatility clock uses seven day-of-week buckets (doc 09).
  - Funding cost of holding (doc 17): `cost_fund = Σ F_k · notional` over settlements crossed; in bp `= 10⁴ · Σ F_k`.
  - Funding state (optional): requested premium index `BINANCE:<PAIR>_PREMIUM`, trailing 180-day rank (study x1_positioning X1P-3), as a state for the ledger only.
  - Knowable: weekend flag at bar open; funding prints only after settlement (use the last settled value).
- **Required data:** UTC timestamps; optional premium-index series.
- **Pine v6 availability:** `dayofweek(time, "UTC")`; `request.security("BINANCE:BTCUSDT_PREMIUM", …)` (units must be checked on the platform; study x1_positioning §3). Feasible; the funding request costs one call.
- **Proxy limitations:** single-venue funding; different venues have different formulas and intervals. Venue-specific wicks (e.g., the 2025-10-10/11 cascade) are not market-wide liquidity [study: asset_specific §1.12].
- **Useful when:** BTC/ETH charts; any 24/7 CFD.
- **Fails when:** a symbol is a CME crypto future before 2026-05-29 (Globex hours) or after (24/7 with a weekend maintenance window); small altcoins with gaps in trading.
- **Validation experiment:** owned by x1_positioning X1P-3 (funding < 0 → BSL-first residual). APEX pre-registers a replication on a second venue (Bybit or OKX) and a second asset (ETH). Pass: residual > 0 with CI excluding 0 on both.
- **Existing evidence:** [study: asset_specific] F1: BTC Saturday range 0.83 → 0.70 → 0.46 of a weekend-inclusive ADR (2017-19 → 2020-22 → 2023-25); B3: the weekend range is not a stronger Monday target at equal distance (n = 1,661 windows). [study: x1_positioning] X1P-T3: funding < 0 → BSL first +5.2 ± 2.1 pp above calibrated geometry (n = 586 trials, BTC 1h 2019-2025); sign holds in both halves.
- **APEX recommendation:** Weekend gating INCLUDE-CORE (M12); funding cost INCLUDE-OPTIONAL in doc 17's cost model; funding state RESEARCH-ONLY (ledger covariate) until replicated. Redundancy: funding correlates with 72-hour momentum (corr 0.16; momentum explains > 50% of premium variation per He et al. as cited by x1_positioning); never count both as independent.
- **Sources:** study x1_positioning §1.8, §2.5, X1P-T3, §3; study asset_specific §1.1, §1.12, F1, B3; study orderflow_micro §1.13.

### Spot FX and spot metals specifics
- **Classification:** E; strong (rollover and hours); A; moderate (rollover-hour behaviour).
- **Definition:** Spot FX trades over the counter from Sunday 17:00 to Friday 17:00 New York time; the daily rollover at 17:00 NY moves value dates and coincides with the lowest liquidity of the day. Spot metals feeds mirror COMEX with a 17:00-18:00 ET break [study: asset_specific §1.1].
- **Market mechanism:** Spreads widen at the rollover; bid-plotted charts can print wicks that never traded at mid. Under 0.6% of daily FX volume trades 16:00-18:00 ET (BidFX, via study asset_specific C4).
- **Mathematical implementation:** On FX/metals charts ≤ 15m, bars overlapping 16:55-17:15 NY (metals also 18:00-18:10) require a close beyond a level to count as a sweep (study asset_specific ASSET-10); doc 17's thin-window cost multiplier (1.5, an assumption) applies inside that window. **[R10]** The draft said ×2 here, which contradicted doc 17's 1.5; neither value is measured (no quote data). Knowable at the bar.
- **Required data:** bar times.
- **Pine v6 availability:** `time()` with session `"1655-1715"` in `America/New_York`. Feasible.
- **Proxy limitations:** each broker's spread at rollover differs; the chart may plot bid only.
- **Useful when:** ≤ 15m FX and gold charts.
- **Fails when:** ≥ 1H (no measurable excess fake sweeps [study: asset_specific B2]).
- **Validation experiment:** H: on EURUSD ≤ 15m, rollover-window wick-only breaks exceed the median hour's. Data: EURUSD 5m (not available locally). Pass: excess with CI excluding 0. NOT RUN.
- **Existing evidence:** [study: asset_specific] B2: at 1H, the 17:00 hour breaks a prior 24-bar extreme on 10.1% of days vs 18.9% median, wick-only share 0.43 vs 0.52; C4: CME says fractional-pip spreads "can expand to several pips" at rollover (search summary).
- **APEX recommendation:** INCLUDE-OPTIONAL (M12, M06), on by default only for FX/metals ≤ 15m. Redundancy: shares the event/thin-window machinery of doc 17.
- **Sources:** study asset_specific §1.4, C4, B2, ASSET-10.

### Equities and ETFs specifics
- **Classification:** E; strong (sessions, auctions, corporate actions); evidence for APEX features: none measured (no local data).
- **Definition:** US stocks and ETFs trade 09:30-16:00 ET in the regular session, with pre-market from 04:00, post-market to 20:00, and on supported stocks a TradingView "24h" view adding a 20:00-04:00 overnight session [study: asset_specific §1.1, H1]. Prices are adjusted for splits and optionally dividends.
- **Market mechanism:** Every regular open gaps from the prior close; volume is fragmented; the opening and closing auctions concentrate liquidity; corporate actions change price history; ETF prices track a basket and can deviate in thin hours.
- **Mathematical implementation:** profile "US Stocks": NY AM session only (Asia/London windows off), RTH open replaces the midnight open as the open anchor, gap-aware ATR on, gap-through guard always on, RTH key levels on ETH charts, measured bars-per-day clock (78 bars/day at 5m), earnings timestamp from `earnings.future_time` for the event window (doc 17). Hourly regular-session bars start at 09:30 and the last 4H bar is 2.5 hours long [study: asset_specific §1.11]; a 4H structure timeframe on stocks is built from unequal bars (warn; suggest 2H).
- **Required data:** intraday bars with session; dividend-adjustment setting.
- **Pine v6 availability:** `session.ismarket/ispremarket/ispostmarket`, `syminfo.session`, `ticker.modify(..., adjustment = adjustment.dividends)`, `earnings.future_time` [docs]. Feasible.
- **Proxy limitations:** no auction imbalances, no off-exchange split, no short interest (only FINRA short-sale volume [study: x1_positioning §1.10]).
- **Useful when:** any stock/ETF chart.
- **Fails when:** thin small caps (bars missing, spreads of many ticks), halted stocks.
- **Validation experiment:** H: with the stock profile, the share of mislabelled session pools (London on pre-market, Asia on overnight prints) is zero. Data: 10 stock symbols on TradingView. Pass: zero. NOT RUN (TradingView).
- **Existing evidence:** [study: asset_specific] GOOG daily gap-throughs 38%/29%; overnight variance share 38%; bar alignment facts.
- **APEX recommendation:** INCLUDE-CORE as the "US Stocks/ETF" profile (M12, M02). Redundancy: a preset of other features, not a feature itself.
- **Sources:** study asset_specific §1.1, §1.11, H1, ASSET-1/6/7/9; Pine docs concepts/sessions.md, reference/earnings.md [docs].

---

## 4. Interactions and redundancy

1. **One gap flag, many consumers.** `gapBar` (M01) feeds the gap-through guard (M06), gap-aware ATR (M09), the roll handler (a roll bar is a gap bar with a known cause), the gap-risk flag in doc 16 and the "hold through break" warning in doc 17. Compute once; never let two modules each add a "gap" penalty to the same score.
2. **Profile presets are not evidence.** The asset-class profile switches templates; it must never add points to a Draw Score or a bias score. The session-directional drifts it could unlock (overnight drift, pre-FOMC drift, fix cycle) have decayed or are a few basis points [study: asset_specific §1.7]; they stay out.
3. **Granularity and tolerance.** G (ATR in ticks) appears in tolerances (equal highs, buffers), fill certainty (doc 16) and the tradeability metric (doc 17, cost in ATR = c_ticks / G). These are one quantity; documents 16 and 17 read G, they do not recompute a separate "tick ratio".
4. **Volume trust is multiplicative, once.** Volume profile, relative volume, VWAP weights and sweep-volume context all inherit `wV`. A feature's registry entry carries its data-quality weight; the decision engine must not apply `wV` again at the group level.
5. **Clock features.** Measured bars per day (M12), the time-of-day volatility clock (doc 09) and event windows (doc 17) are three views of one calendar. The event window multiplies the clock's variance; it does not add a separate risk score on top of a volatility-regime penalty for the same bars.
6. **Roll handling vs back-adjusted charts.** If the user loads a back-adjusted chart, the roll handler is inert by construction (`adjD ≡ 0`); no double adjustment.
7. **RTH vs ETH levels.** When both exist and coincide in price, keep one level with the higher tier; never count them as two confluent levels (spec 5: overlapping names for one price region are not independent).
8. **Carry, roll steps and funding are one family.** The term-structure spread forecasts the roll step that the roll handler detects; funding is the perpetual's carry. They feed notices and the data-quality layer, never a directional score, and at most one of them applies to a given symbol.
9. **Notional and position size.** Notional appears only inside doc 17's position-size readout; it is not a separate "exposure" feature.

---

## 5. Data requirements and assumptions

- **Always available on TradingView:** OHLCV of the chart, symbol metadata (`syminfo.*`), session flags, time functions with IANA zones. Every core feature in this document runs on these alone.
- **One extra request:** the back-adjusted twin of a continuous futures symbol (roll detection). Budget: 1 of 40 unique `request.*()` calls.
- **Optional requests:** crypto premium index (funding state); none of the core features need them.
- **User inputs:** time zone per session window; asset-class override; day-boundary choice; RTH/ETH key-level choice; the event list (doc 17).
- **Assumptions:**
  - `syminfo.mintick` equals the tradeable tick. True on exchange-listed futures (confirmed on data grids [R4a-T0]); may be false on some FX/CFD feeds.
  - The chart's "D" boundary equals the exchange trading day (TradingView aligns daily bars to the session). On FX feeds with a 00:00 UTC day, Sunday stub candles occur and the stub rule merges them.
  - Holiday calendars are not available inside Pine; holidays are detected after the fact.
- **Not available:** bid/ask quotes and spreads, order-book depth, auction imbalances, exchange settlement series, options open interest by strike, consolidated cross-venue crypto volume, holiday calendars, economic calendars, margins.

### 5.1 Instrument-agnostic calculation map

Every APEX calculation that depends on the instrument, the dependency, and the construct that removes the hard-coding. "Never" entries are the rules that block symbol-specific code (spec 2.1: "Never hardcode calculations for XAUUSD or NQ"; APEX ∞ §14: never hard-code a local time zone).

| APEX calculation (module) | Depends on | Instrument-agnostic construct | Never |
|---|---|---|---|
| Distances, tolerances, buffers, equal-high clustering (M02, M04, M05) | tick grid, volatility | `ticks = Δ/syminfo.mintick`; `dA = Δ/ATR`; `tol = max(k_t·mintick, k_a·ATR)`; equality within ½ tick | fixed points, fixed pips, fixed % |
| Price labels and stored order levels (M25, M19) | grid, display format | `math.round_to_mintick`; `str.tostring(x, format.mintick)`; 32nds helper when the profile is Treasury futures | hard-coded decimals |
| Money per tick, cost in money, size (M22) | contract multiplier | `TV = syminfo.mintick · syminfo.pointvalue`; currency `syminfo.currency` | dollar-per-point constants |
| Cost in ticks / bp / pips (M22) | asset class, venue | profile presets (doc 17) + user override; pip helper for FX only | one cost for all symbols |
| Session windows, killzones, session ranges (M12) | exchange clock, DST | `time(timeframe.period, sess, tzWindow)` with an IANA zone per window; overlap membership; coverage ≥ 0.6 | UTC offsets, the chart's or user's local zone |
| Trading-day boundary, PDH/PDL (M04, M12) | venue day | `timeframe.change("D")` (exchange day) by default; user options NY 00:00 / NY 17:00; stub-day merge | calendar midnight in a fixed zone |
| Bars per day/week, half-lives, √bars scalings (M12, M09, M05) | session length | measured `bpd`, `bpw` (EMA over full days) | `86400/chartSec`, `604800/chartSec` |
| Gap bars, gap-through guard (M01, M06) | breaks, weekends, RTH | `Δtime ≥ max(2·tf, 30 min)`, or every bar on D/W/M charts of session-limited profiles **[R10]** | a list of break times per symbol |
| ATR on session-limited charts (M09) | overnight gaps | gap-aware TR, Auto by profile | the platform ATR on RTH-only charts |
| Continuous-futures rolls (M01, M21) | vendor splice | back-adjusted twin request; `adjD` step; inert when already adjusted | a roll-date table |
| Volume features, VWAP weights, profiles (M10) | feed type | trust weight `wV` by profile + empirical dead-volume test; time-of-day-relative volume | `syminfo.volumetype` alone; raw volume across feeds |
| Weekend/24-7 behaviour (M12) | asset class | profile + empirical Saturday-bar latch | assuming every market is 24/5 FX |
| Event windows (M22) | calendar, DST | user lists in an IANA zone parsed with `timestamp(tz, …)` | built-in dates presented as a calendar; UTC entry |
| Settlement and expiry notices (M02) | contract | `syminfo.expiration_date` (non-continuous only); `settlement_as_close` tooltip | expiry tables |
| Funding / carry (M22) | instrument type | perps: premium-index request or user bp per 8 h; futures: calendar spread (research) | both on one symbol |

### 5.2 Instrument handling in the frozen DOL Engine v2 (what to keep, what to replace)

Line numbers refer to the frozen copy `brief/baseline_v2.pine` (2,448 lines).

| v2 behaviour (lines) | Assessment | APEX action |
|---|---|---|
| Equality and "same price" tests use `syminfo.mintick · 0.5` (1112, 1116, 1142, 1216) | Correct and instrument-agnostic | Keep; extend tolerances with an ATR term (`max(k_t·tick, k_a·ATR)`) |
| Prices in alerts printed with `format.mintick` (1509, 2080) | Correct | Keep; add the 32nds helper for Treasury profiles |
| PDH/PDL from `timeframe.change("D")` (945) | Correct exchange-day boundary | Keep; add stub-day merge and the D/W-chart gate |
| One time-zone input `tz = "America/New_York"` for every window (219); Asia "2000-0000", London "0200-0500" in that zone (107-108, 221-226) | London and Asia windows drift against their own markets in US/EU mismatch weeks and against Tokyo all year | Replace with one IANA zone input per window (defaults NY for US windows, Europe/London for London, Asia/Tokyo for Tokyo) and overlap membership |
| Wall-clock bars-per-period `hmD = √(86400/chartS)`, `hmW = √(604800/chartS)` (1792, 1797); `f_tfRatio` (567) for HTF ratios (1780-1781, 1864) | Wrong by √(288/78) ≈ 1.9× (D) and 2.3× (W) on stock charts [study: asset_specific] | Replace with the measured `bpd`/`bpw` clock |
| No gap-bar detection; a gap open beyond a level counts as a sweep | Gap-throughs are 38% of Sunday-open PD takes on ES/NQ 1h [study: asset_specific B4] | Add the gap-through guard |
| No roll handling on unadjusted continuous charts | Roll steps of 0.7-3.1 ATR1h at the last two index rolls (ES 1.4-3.1) create artefact sweeps/FVGs [R4a-T2] | Add the roll handler (Phase 1) |
| Raw `volume` in the volume profile and path cost (978-989, 1052-1057, 1416) with no trust weight | Tick counts and missing volume enter at full weight | Add `wV` and the dead-volume test |
| `request.security_lower_tf(..., "60", ...)` volume feed (982) | Platform-limited; feed-dependent | Keep only behind volume trust; owned by doc 08 |
| No asset-class profile, no weekend gate, no session coverage guard | 24/7 symbols get FX-style sessions on weekends | Add profile, weekend gate, coverage guard |

---

## 6. Limitations and failure modes (by asset class, session and DST)

| Asset class | Main mechanics risk for APEX | Mitigation |
|---|---|---|
| Index futures (ES, NQ, YM, RTY + micros) | Roll steps on unadjusted charts (0.7-3.1 ATR1h at the last two rolls across the four indices, ES 1.4-3.1 [R4a-T2]; **[R10]** corrected from "1.4-3.1", which was ES only); Sunday gaps; RTH-only charts carry overnight gaps of median 1.3-1.8 ATR1h | Roll handler; gap guard; gap-aware ATR on RTH charts |
| Energy (CL) | 12 rolls a year; vendor data holes; event spikes (EIA Wed 10:30) | Roll handler; data-gap flag; event preset |
| Micros (MES, MNQ, MYM, M2K, MGC, MCL) | Same prices as the parent, 1/10 tick value (cost in ticks higher, doc 17); MCL settles financially and expires one business day before CL; MGC lists only the Feb/Apr/Jun/Aug/Oct/Dec months [verified-web, R10] | Cost presets per symbol; roll handler detects the switch, no date table |
| Treasury futures (ZN, ZB …) | 32nds/64ths grid; decimal `str.tostring` output | Tick arithmetic unchanged; 32nds label helper |
| Agricultural futures (ZC, ZS, ZW …) | Split day session; daily price limits (limit-locked flat bars with volume); irregular listing cycles; USDA report days | Gap detector catches the pause; frozen-bar flag; user event list; no limit-lock scoring |
| Metals (GC, SI) | Bi-monthly rolls; feeds that interleave contract months (0.70% of GC 1m bars open > 0.3% from the prior close [R4a-T0]; 65% of those revert within 5 bars **[R10]**); FOMC reaction 4.9× normal bar [study: asset_specific E2, n = 8] | De-interleave check in M01 (flag "spliced feed"); event preset |
| FX spot | No central volume; rollover spreads at 17:00 NY; feed-dependent day (17:00 NY or 00:00 UTC → Sunday stub) | Volume PROXY weight; rollover guard ≤ 15m; stub-day merge |
| FX futures (6E…) | Coarse grid on short timeframes (6E 1m G ≈ 3.0; cost ≈ 1 ATR [R4a-T1]) | Granularity flag; tradeability warning |
| US stocks / ETFs | Every open gaps; fragmented volume; auctions; 4H bars unequal; pre/post/overnight prints | Stock profile; gap guard; gap-aware ATR; ToD-relative volume |
| Cash indices | No volume; stale opening print | Dead-volume test; "cash index" notice; recommend the future |
| Crypto spot | Single-venue volume and wicks; weekend compression; 24/7 | Volume PARTIAL weight; weekend gating; 7-day clock |
| Crypto perps | Funding; liquidation cascades; venue OI misquotes | Optional funding cost/state; no OI-based scoring |
| CFDs | Broker hours, multipliers and grids; `syminfo.type` has no "cfd" | Empirical 24/7 check; "Other" fallback; user override |

**Session and DST failure modes.**
- A session defined in a fixed UTC offset drifts one hour twice a year. Use IANA zones per window.
- In the US/EU mismatch weeks (2026: Mar 8 → Mar 29, Oct 25 → Nov 1), European opens are one hour **later** in New York time (04:00 instead of 03:00 ET; **[R10]** corrected from "earlier"); a NY-fixed London window misses the open spike (93% of 15 mismatch days shifted [study: asset_specific A1]).
- Overnight session strings name the day the session ends; "2000-0000" is ambiguous in the docs; gate by `dayofweek(time, tz)` instead of day digits where it matters (study asset_specific §1.1).
- `dayofweek` uses the bar open, so on overnight sessions it can name the previous calendar day [docs via study asset_specific].
- 1H/4H bars align to the session start (CME 18:00 → 4H at 18/22/02/06/10/14; FX 17:00; crypto 00:00 UTC; stocks 09:30), so a "London 02:00-05:00" window is covered by bars that start at 02:00 on futures but not on FX feeds aligned to 17:00. Use overlap membership.
- Holidays: CME equity products halt early around US holidays and Black Friday closes early (study asset_specific §1.5); the measured clock handles them after the fact; event lists must be user-maintained.
- Structural changes rule out constants: CME crypto futures went 24/7 on 2026-05-29; Nasdaq's extended hours were approved on 2026-04-10 with a planned start on 2026-12-06 (unconfirmed live) [study: asset_specific §0.7].

---

## 7. Recommendations for APEX (ranked)

| Rank | Recommendation | Decision | Module |
|---|---|---|---|
| 1 | Instrument normalisation layer: ticks, money, ATR units, granularity G, mixed tolerances `max(k_t·tick, k_a·ATR)`, `round_to_mintick` everywhere | INCLUDE-CORE | M02 |
| 2 | Session templates in exchange IANA time zones (one zone input per window), overlap membership, coverage guard | INCLUDE-CORE | M12 |
| 3 | Gap-bar detector (`≥ max(2·tf, 30 min)`) and the gap-through guard (no sweep evidence from gaps) | INCLUDE-CORE | M01, M06 |
| 4 | Measured bars-per-day/week clock, stub-day merge, no partial first period | INCLUDE-CORE | M12 |
| 5 | Continuous-futures roll detection (Phase 1: suppress artefacts, exclude from ledgers, notice) | INCLUDE-CORE | M01, M21 |
| 6 | Volume-trust weight by feed type + empirical dead-volume test | INCLUDE-CORE | M10, M15 |
| 7 | Asset-class profile with presets and manual override | INCLUDE-CORE | M02, M12 |
| 8 | Gap-aware ATR, Auto on session-limited charts | INCLUDE-CORE | M09 |
| 9 | Crypto weekend gating and 7-day clock buckets | INCLUDE-CORE | M12 |
| 10 | Data-gap / frozen-bar quality flag | INCLUDE-CORE | M01 |
| 11 | Non-decimal grids: half-tick equality, 32nds label helper, FX pip helper | INCLUDE-CORE | M02 |
| 12 | Other commodity futures covered by the generic machinery (no asset-specific code) | INCLUDE-CORE | M01, M12 |
| 13 | RTH key levels tracker | INCLUDE-OPTIONAL | M12, M04 |
| 14 | Roll Phase 2 (shift stored levels) | INCLUDE-OPTIONAL | M04 |
| 15 | Roll-step forecast notice from the second-month spread | INCLUDE-OPTIONAL | M01 |
| 16 | Auction bar flags for ToD-relative volume | INCLUDE-OPTIONAL | M10 |
| 17 | FX/metals rollover close-confirm (≤ 15m) | INCLUDE-OPTIONAL | M06 |
| 18 | Settlement/expiry notices | INCLUDE-OPTIONAL | M02, M25 |
| 19 | Funding state as a directional input | RESEARCH-ONLY | M14/M21 |
| 20 | Term-structure state (contango/backwardation) as context | RESEARCH-ONLY | M14/M21 |
| 21 | Price-limit / limit-lock detection | RESEARCH-ONLY | M01 |
| 22 | Notional / margin / leverage readout on the chart | EXCLUDE (notional only inside doc 17's size readout) | — |
| 23 | Session-directional drift priors | EXCLUDE | — |

---

## 8. Open questions and Phase 6 experiments

1. **R4A-X01 Granularity law.** Replicate `p_exact ≈ 2.1/G` out of period (NQL 2022-25, other symbols). Pass bands in the feature entry. Also test whether the constant depends on the level type (pivot vs session extreme vs round number).
2. **R4A-X02 Gap-through guard.** Does excluding gap-throughs from sweep evidence keep calibration while removing noise (C1H, stock daily)?
3. **R4A-X03 Roll handler.** Count artefact sweeps/FVGs at roll bars before and after Phase 1, on TradingView ES1!/NQ1!/CL1! and offline on C1H.
4. **R4A-X04 Measured clock.** Reach-model Brier on RTH-only charts with measured vs wall-clock bars per day (needs stock data or an RTH-only futures build).
5. **R4A-X05 Gap-aware ATR.** QLIKE of ATR vs gap-aware ATR on RTH-only 5m charts.
6. **R4A-X06 Tick-volume profile.** POC agreement between spot-FX activity-count profiles and 6E real-volume profiles (needs spot tick-volume data for the same weeks).
7. **R4A-X07 Profile classification.** 40-symbol classification check in TradingView.
8. **R4A-X18 Roll-step forecast.** `c2 − c1` before the switch vs the measured jump (ES/NQ/CL, 8 rolls each). Needs second-month data. NOT RUN.
9. **R4A-X19 Price-grid unit test.** Tick counts, pip helper and 32nds labels on ZN1!, ZB1!, EURUSD, USDJPY, XAUUSD, BTCUSDT. NOT RUN (TradingView).
10. **R4A-X20 Split-session coverage.** Corn 5m: exactly one gap bar per day at the session pause, no sweep evidence on it. NOT RUN (TradingView).
- Open questions:
  - TradingView's exact roll-date rule per root (vendor documentation only via search).
  - Whether the "2!" second-month continuous naming exists for every root and vendor.
  - The mapping of `"us_regular"` daily requests onto ETH bars.
  - Whether `syminfo.mintick` equals the broker's tradeable tick on major FX feeds.
  - The current CME price-limit rule text (Rule 589 not opened).
  - The current grain and NG session times (cmegroup.com unreachable from this session's own network; these items are search-summary or unverified as marked). The user can allow cmegroup.com in the session's network settings so the pages can be opened directly. **[R10]** Resolved for the micros, 6E and MBT: the M2K page was opened through the scraping service on 2026-11-30, and on 2026-12-01 the MYM, M2K, MGC, MCL, 6E and MBT pages were opened the same way (cached copies dated 2026-11-29 to 2026-12-01). The 6E and MBT last-trade rules are now verified-web (table above).

---

## 9. Sources

**Opened in this session (primary):**
- CME Group contract specifications, opened 2026-11-28: E-mini S&P 500 (https://www.cmegroup.com/markets/equities/sp/e-mini-sandp500.contractSpecs.html), Micro E-mini S&P 500, E-mini Nasdaq-100, Micro E-mini Nasdaq-100, E-mini Dow ($5), E-mini Russell 2000, Gold, Silver, Crude Oil (Light Sweet) contract-spec pages on cmegroup.com [verified-web].
- Pine Script v6 docs mirror (`docsrc/jabez4jc_pinescriptv6/`): reference/syminfo.md (mintick, pointvalue, mincontract, type, session, timezone, root, current_contract, expiration_date, volumetype, basecurrency); reference/ticker.md:130-178 (`ticker.modify`, `ticker.new`, backadjustment, settlement_as_close); reference/time.md (`time_tradingday`, `time()`); reference/math.md:338 (`round_to_mintick`); reference/timeframe.md:166; reference/request.md:168-170 (`request.footprint` limits); reference/earnings.md:45; concepts/sessions.md (session strings, named sessions, `session.*` variables); concepts/time.md (time-zone strings, IANA vs UTC offsets); writing_scripts/limitations.md:206 (40/64 unique requests) [docs].

**Search summaries (pages not opened), 2026-11-29 pass:**
- (**[R10]** The MYM, MGC, MCL, 6E and MBT entries below were superseded on 2026-12-01 by the opened contract-spec pages; see "Opened by R10" further down.)
- Micro E-mini Dow: CBOT rulebook chapter 28 excerpt (https://www.cmegroup.com/content/dam/cmegroup/rulebook/CBOT/III/28.pdf), NinjaTrader and Schwab pages ($0.50 × DJIA, 1-point tick = $0.50).
- Micro E-mini Russell 2000: CME Micro E-mini products overview (https://www.cmegroup.com/education/courses/micro-e-mini-futures/micro-e-mini-futures-products-overview.html) ($5 × index; tick not confirmed in this pass). **[R10]** Superseded: R10 opened the CME M2K contract-spec page (https://www.cmegroup.com/markets/equities/russell/micro-e-mini-russell-2000.contractSpecs.html) on 2026-11-30: $5 × Russell 2000; outright tick 0.10 = $0.50; quarterly, 5 consecutive quarters; financially settled; terminates 09:30 ET on the 3rd Friday [verified-web].
- Micro Gold: NYMEX/COMEX rulebook chapter 120 (https://www.cmegroup.com/rulebook/NYMEX/1a/120.pdf) and the CME microsuite metals page (10 troy oz, $0.10 = $1.00, physically settled).
- Micro WTI: CME Micro WTI fact card and FAQ (https://www.cmegroup.com/education/articles-and-reports/micro-wti-crude-oil-futures-faq.html) (100 bbl, $0.01 = $1.00, financially settled, expires one day before CL).
- Euro FX: CME Euro FX contract-spec page and a NinjaTrader page (€125,000, 0.00005 = $6.25; last trade 2nd business day before the 3rd Wednesday).
- Micro Bitcoin: CME micro-bitcoin spec page and Interactive Brokers page (0.1 BTC, $5 = $0.50; 16:00 London termination; CME CF Bitcoin Reference Rate).
- CME matching algorithms: Databento blog "CME matching algorithms explained"; CME client-site wiki "CME Globex Matching Algorithms" (E-mini S&P 500 FIFO; SOFR futures allocation/pro-rata) — used in doc 16.
- 10-year T-note ZN (Barchart profile; AMP contract specifications): ½ of 1/32 = $15.625. Henry Hub NG: 10,000 mmBtu, 0.001 = $10.
- CBOT grains: CME notice SER-9730 (https://www.cmegroup.com/content/dam/cmegroup/notices/ser/2026/04/ser-9730.pdf) and the grain/oilseed price-limit FAQ (https://www.cmegroup.com/articles/faqs/grain-oilseed-and-lumber-price-limit-faq.html) (corn $0.30/$0.45 from 2026-05-01; semi-annual resets). Grain trading hours not confirmed.

**Search summaries (pages not opened), 2026-11-28 pass:**
- Federal Reserve FOMC calendars 2023-2025 (federalreserve.gov/monetarypolicy/fomccalendars.htm; www.federalreserve.gov could not be fetched from this session's network) — used in doc 17's event test.
- CME "U.S.-Based Equity Index Futures Price Limits: Frequently Asked Questions"; "Understanding Price Limits and Circuit Breakers" (cmegroup.com).
- NYSE data-insights, "NYSE closing auction price discovery opportunities reach new highs"; Muravyev, AEA 2021 preliminary paper (closing-auction share); BlackRock "Viewpoint: a global perspective on market-on-close activity" (2020).

**Study reports (verified by their researchers):** asset_specific.final.md (§0-§4, B1-B6, ASSET-1…10, and its source list: TradingView support 43000685266, 43000685268, 43000691027; CME 24/7 crypto; BidFX; Kaiko; Krohn, Mueller & Whelan 2024; Boyarchenko et al. / NY Fed 2026; Baur et al. 2019); orderflow_micro.final.md (§1.4, §1.10, D1, `request.footprint`); x1_positioning.md (§1.7-§1.9, §2.5-§3, X1P-T3); x1_tv_validation.md (§1.5-§1.9, §2.3); session_stats.final.md (§1.7, §2.9, SESS-6); trade_mgmt.final.md; ict_time (TIME-1); classic_levels (CL-4).

**My tests:** `$SP/r4a_tools/` — `t0_sanity.py` → `out_t0.txt`; `t1_cmr.py` → `out_t1.txt`, `out_t1_cmr.csv`, `out_t1_sess.csv`; `t1b_emratio.py` → `out_t1b.txt` (added 2026-11-29); `t2_gaps.py` → `out_t2.txt`, `out_t2_gaps.csv`, `out_t2_roll.txt`; `t5_touch.py` → `out_t5.txt`, `out_t5_fit.txt`; `t6_tickvol.py` → `out_t6.txt`. Re-run outputs (2026-11-29, identical): `rerun/`. Python: `$SP/venv_E12_tradeability/bin/python` (numpy 2.5.5, pandas 3.1.1).

**Opened by R10 (2026-12-01, through the scraping service; cached copies of the CME pages dated 2026-11-29 to 2026-12-01):** CME contract-spec pages for Micro E-mini Dow (MYM), Micro E-mini Russell 2000 (M2K), Micro Gold (MGC), Micro WTI Crude Oil (MCL), Euro FX (6E) and Micro Bitcoin (MBT) on cmegroup.com [verified-web]: `markets/equities/dow-jones/micro-e-mini-dow`, `markets/equities/russell/micro-e-mini-russell-2000`, `markets/metals/precious/e-micro-gold`, `markets/energy/crude-oil/micro-wti-crude-oil`, `markets/fx/g10/euro-fx` and `markets/cryptocurrencies/bitcoin/micro-bitcoin`, each `.contractSpecs.html` under https://www.cmegroup.com/. They supersede the search-summary entries above for those six contracts.

**Unverified (stated from general knowledge, not opened or not confirmed by search):** ZN/NG/ZC hours, listing cycles and settlement; current grain session times; CME Globex protection ranges; the commodity carry literature. (**[R10]** The MGC listing cycle and last-trade rule and the 6E settlement type were removed from this list: verified-web on 2026-12-01.)

---

## Red-team review (R10)

Reviewer: R10, independent red team and QA. I did not write this document. Pass started 2026-11-30; completed 2026-12-01. Corrections were made in place and are marked **[R10]**.

**Verdict: pass with fixes.** The instrument layer is sound and honestly sourced. Every R4a test number I sampled reproduces exactly. The fixes are one factual inversion (the DST direction), one estimator error (σ²_gap), several missing edge-case guards, two formula errors, and contract facts that were search-summary grade and could now be verified.

**Scripts and outputs.** Folder: `/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/r10_mech_tools/`.
- `r10_checks.py` → `out_r10_checks.txt` (C1-C4, on the study's local data, descriptive).
- `math_checks.py` → `out_math_checks.txt` (M1-M11).
- `r10b_math.py` → `out_r10b_math.txt` (B1-B7).
- `fields_check.py`: field completeness.
- Re-runs of the author's T0, T1b, T5 and T6 are in `rerun_r10/` and `rerun_r10b/`. All four are byte-identical to `r4a_tools/out_t*.txt`.

### What was checked
- **Format.** All 19 feature entries carry all 13 fields (12 + Sources) in order (`fields_check.py`).
- **APEX ∞ §2.1 and §2.3 coverage.** Every listed instrument and concept is covered or explicitly scoped out (options, swaps and forwards). The exception was "ECNs / continuous double auctions", which is now added.
- **Pine docs citations,** opened in the mirror:
  - syminfo.md: 76-78 (`expiration_date` = "start of the last day"), 110-114 (`mincontract`), 165-167 (`mintick = minmove/pricescale`), 837-847 (`volumetype`);
  - constants.md:160; str.md:506-508;
  - math.md:338 (`round_to_mintick`) and 412 (`math.sum`);
  - ticker.md:130-145; request.md:166-170 (`request.footprint`); limitations.md:204-206 (40/64 requests);
  - timeframe.md (`timeframe.isdwm`); sessions.md:35-37 (overnight session strings); time.md:89-97 (`time_tradingday`);
  - language/type_system.md:907 (comparisons with `na` return false).
  - All match.
- **Frozen v2 line citations:** 107-108, 219, 221-226, 567, 945, 982, 1112, 1116, 1142, 1216, 1509, 1780, 1792, 1797 and 1864. All match the quoted code.
- **Study numbers** checked against the reports:
  - asset_specific: A1 (93% of 15 days, graded moderate), B1 (70-85%, n = 216), B2 (58.5% vs 50.9%), B4 (38.4/29.4%; 10.3/10.0%; 37.9/37.5%; CL 8.6/23.1%), B5 (+1-2%, p90 +14-17%; GOOG 38%), D1 (90.9% vs 87.6%, n = 11), E2 (GC 4.88×, n = 8), F1 (0.83 → 0.70 → 0.46), C4 (BidFX < 0.6%);
  - x1_positioning: X1P-T3 +5.2 ± 2.1 pp (n = 586); corr 0.16; He et al. > 50%;
  - orderflow_micro: ×2.2 in ATR vs ×20 in %; 60-66%.
  - All match.
- **Author's tests:**
  - T0 grids, and GC 474 jumps (0.70%);
  - T2 gap table and roll steps;
  - T6 (r 0.864/0.737, 0.920/0.884; Asia 15.6% vs 10.6%; 15.4 vs 4.4 contracts per change).
  - All match the raw outputs.
- **Contract facts:** six CME contract-spec pages opened on 2026-12-01 (below).
- **Worked examples recomputed:**
  - DST: London 08:00 = 04:00 ET on 2026-03-16 and 2026-10-28, 03:00 otherwise (M6).
  - Risk share of notional: ES 10 points at 6,000 is 0.167% for any q (M11).
  - Cost in ATR: ES 1m 0.293, 6E 1m 0.964, MBT 1m 1.364 (M9).
  - Session ratios: ES 2.63×, YM 3.67×, RTY 3.23×, NQ 2.60× (M10).
  - σ²_gap estimator bias (C2).
  - GC interleave reversion (C3).

### Changes made (in place)
1. **Exact-touch "probability" → "share".** It is an empirical frequency for pivot(3) levels in one 2026 quarter, not a calibrated probability for other level types.
2. **DST direction corrected** (§3 session templates and §6). In the US/EU mismatch weeks European opens fall one hour **later** in New York time (04:00, not 03:00 ET). The draft said "earlier". Recomputed with IANA zones (M6), and consistent with study A1.
3. **A1 caveat added.** The shift is "not clean" on EUR/GBP futures (the 02:00 ET bucket stays elevated). A1 rests on one spring (15 days).
4. **Measured clock initialisation.** `bpd` is `na` until the first full day, so the `dBars/bpd` test never starts. Seed it, show a "warm-up" label, and re-seed on a symbol or timeframe change.
5. **Gap bars on D/W/M charts of session-limited symbols.** The Δt rule misses Tuesday-Friday daily stock bars, which are most of the GOOG gap-throughs that motivate the guard. Added `or (sessLimited and timeframe.isdwm)`, and updated §5.1.
6. **σ²_gap estimator.** The median of squared gaps is a quantile, not a variance: 0.455·σ² for normal gaps, and 0.40 of the mean on real NQ RTH gaps (R10-C2, n = 758). It would understate overnight variance about 2.5×. Replaced by a q95-winsorised mean with a 20-gap prior.
7. **Roll detection assumption stated.** Additive back-adjustment (TradingView support 43000685266, via study). A ratio method would make `adjD` drift.
8. **GC interleave.** T0 does not test reversion. R10-C3: 65.4% (310/474) of > 0.3% open jumps reopen within 0.1% of the pre-jump close within 5 bars.
9. **Expiry notice.** The draft compared calendar days with a trading-day threshold. Now ≤ 7 calendar days, labelled.
10. **Risk share of notional.** `S·pv/N` dropped q; it is now `S·pv·q/N = S/close`.
11. **FX rollover cost multiplier.** ×2 contradicted doc 17's 1.5. Aligned to 1.5 and labelled an assumption.
12. **Roll-step range.** "1.4-3.1 ATR1h" was ES only; it is 0.7-3.1 across the four indices (§5.2, §6).
13. **Contract table upgraded to verified-web** for MYM, M2K, MGC, MCL, 6E and MBT. R10 opened the CME pages through the scraping service on 2026-11-30 (M2K) and 2026-12-01 (all six; cached copies dated 2026-11-29 to 2026-12-01). This filled the MGC listing cycle and last trade, which the draft had as unverified: Feb/Apr/Jun/Aug/Oct/Dec in the nearest 24 months; deliverable; 3rd-last business day. It also corrected or extended:
    - 6E: 20 quarterly months plus serial months; deliverable; 09:16 CT, 2 business days before the 3rd Wednesday;
    - MBT: maintenance Sat 02:00-04:00 CT and Mon-Fri 16:00-16:02 CT; listing;
    - MCL: listing cycle and last trade;
    - MYM: 4 consecutive quarters.
    - Sources, §6 and the unverified list were updated.
14. **Dead-volume test made `na`-safe:** `math.sum(nz(volume), 50) == 0`. The draft's `sum(volume, 50) == 0` uses a non-v6 name, and it can never flag an `na`-volume feed, because comparisons with `na` return false.
15. **RTH-overnight gap class added** (120 min < gap ≤ 40 h). Doc 16 keeps a separate buffer per class.
16. **Carry edge case.** `ln(c2/close)` is guarded for non-positive prices (general knowledge: WTI's negative settlement in April 2020), with a fallback to the tick spread.
17. **APEX ∞ §2.3 coverage.** Added continuous double auctions and ECNs/ATS/off-exchange trading to the auctions feature, as established mechanics with no source opened. Doc 02 does not cover them.

### Residual concerns
- **Granularity law.** The 2.1/G law (R4a-T5) comes from one 2026 quarter and pivot(3) levels only; R4A-X01 (out of period, other level types) is not run. Use it as a display heuristic, not a calibrated rate.
- **Units in R10-C2.** C2 measured gaps in ETH ATR1h units, not gap-aware ATRg. The winsorised-mean recommendation holds, but the magnitude on an RTH-only chart's own ATRg is untested.
- **Still search-summary or unverified:** ZN, NG and ZC hours, listing and settlement; current grain hours; CME Rule 589 price-limit text; Globex protection ranges; matching algorithms (doc 16); closing-auction shares; the "2!" second-month naming per root; TradingView's roll-date rule.
- **How the CME pages were opened.** They are a third-party scrape (cached copies), not a direct browser view. They were consistent with the data grids [R4a-T0] and the author's first-pass pages.
- **Halts and limit-locks.** The frozen-bar flag cannot distinguish a limit-lock from a quiet market (the document says so); a limit-locked run prints flat bars with volume and is not caught.
- **The `sessLimited` flag** on daily RTH-only futures charts depends on the profile or user setting. A misclassified profile reopens the daily gap-through hole.
- **Not validated in TradingView:** the asset-class auto-profile (R4A-X07), the price-grid helpers (X19) and the split-session coverage (X20) all need TradingView.
- **Size.** The document is now about 108 KB, above the typical range, because of the required additions.

### Completion pass (2026-12-03)
- **Gap detector edge case added.** On CME futures the 60-minute daily halt gives Δt = 2h on a 2h chart and 4h on a 4h chart. Both are below `2·chartSec`, so the Δt rule flags the halt only on charts of 1h and below. Weekends are still flagged on every intraday timeframe.
  - Impact is small: halt gaps have a median of 0.07 ATR1h, and E12 found stops gapped through 0-1.6% of the time.
  - A boundary rule, `time − time_close[1] ≥ 30 min`, is proposed. It works only if `time_close` of a session's last partial bar equals the session end, which the docs do not state (reference/time.md:81-83). It is therefore marked unverified and must be checked in TradingView.
- **Re-checked without change:**
  - field completeness (19 of 19);
  - the T2 halt, weekend and RTH gap rows against `out_t2.txt`;
  - the normalisation-layer definitions;
  - §5.1 of the calculation map.
- **Re-run.** The author's T1 and T3 were re-run on 2026-12-03 (`rerun_r10c/`); both are byte-identical. Docs 16 and 17 rely on them, and this document cites T1.

