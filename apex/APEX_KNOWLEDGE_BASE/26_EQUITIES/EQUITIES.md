# 26 · Equities and ETFs (and why options stay out): Sessions, Gaps, Corporate Actions, Fragmented Volume, Cash Indices and APEX Adaptation

> **R-106 note (added 2026-12-17, Phase 3b completeness pass).** This document predates the user decision of
> 2026-12-16 recorded as ARCH §20.2 R-106: BUY/SELL is removed completely. M19 Setup Engine, M22 Risk Assessment
> and M23 Signal Engine are not built, BUILD_PLAN S13-S15 are removed, and the default chart shows the DOL target
> only. Wherever this text treats setups, signal markers, stops, costs or fills for trades, trade ledgers, risk
> panels or those three modules as engine design, read it as research and history; R-106 governs. Its measurements
> are unchanged.

APEX ∞ knowledge base, folder 26. Role: R4a asset-class specialist. Key: `K4_asset_classes`.
Governing spec: `dev-notes/brief/APEX_INFINITY_SPEC.md` Part II §2.1 (equities, ETFs, options; tick, settlement, margin,
leverage, dividends, corporate actions, sessions, holidays), §2.3 (fragmented equity markets, ECNs, opening and closing
auctions, halts, circuit breakers, why volume differs between providers), Part XVI §24 ("Equities. ETFs."), Part XXI
§29 (gap, overnight, holiday and asset-class tests).

Read with `23_FUTURES/FUTURES.md` (**[doc 23]**: unit system §2, timeframe law §3, ATR-normaliser test §4, tails §9),
atlas `apex/MARKET_KNOWLEDGE_BASE/01_market_mechanics.md` (**[atlas 01]**: "Opening and closing auctions", "Equities and
ETFs specifics", gap-aware ATR, gap-through guard, volume-trust table) and the study `asset_specific.final.md`
(**[study: asset_specific]**: gap-throughs B4, gap inflation B5, 24-hour equity sessions H1, bar alignment §1.11).

**Evidence tags** as in docs 23-25: **[K4-Tn]** tests in `apex/validation/python/kb/K4_asset_classes/` (pre-registered
in `PREREG.md` / `PREREG2.md` / `PREREG3.md`; T23 is a descriptive audit with no prediction); **[official]** official
documentation opened as a search excerpt on 2026-12-03; **[search-summary]** an earlier pass's search summary, page not
opened; **[docs]** the local Pine v6 reference mirror, opened this session; **[unverified]**. Evidence levels L1-L5 per
spec §1.3. Source types: official documentation, peer-reviewed, educational, practitioner hypothesis.

---

## The data reality (read first)

| What APEX would need | Available here? | Consequence |
|---|---|---|
| Intraday stock bars (1m-1h) with extended hours | **No** | Every intraday stock behaviour claim is **not tested here**. |
| Intraday ETF bars, NAV/iNAV, creations | **No** | ETF statements are mechanics and arithmetic only. |
| Options chains, open interest, implied vols per strike | **No** | Options-derived features cannot be validated; EXCLUDE (§9). |
| Consolidated vs single-venue volume, auction prints | **No** | Volume-quality statements are documentation-based. |
| Corporate-action history with adjustment factors | **No** (only synthetic checks) | Adjustment arithmetic verified on synthetic data only. |
| Single-stock daily bars | GOOG 2004-08-19 → 2013-03-01 (2,148 days, **unadjusted**, no split inside the span) | Daily gap, earnings and scale facts. |
| Cash-index daily bars | SPX 1999-2026 (spliced from three sources), IXIC 1999-2018 | Stale-open and gap facts. |
| An equity-index future intraday | ES 1m 2026-01-20 → 2026-04-15; NQ 1m 2022-2025 | Used to **emulate** an RTH-only stock chart and to measure cash-index staleness. |

Spec reconciliation note (`SPEC_RECONCILIATION.md` §5): "There is no equities, ETF or options data… Claims for those
asset classes stay theoretical unless data is obtained." This document keeps that rule; the only exceptions are the
daily GOOG/SPX/IXIC facts and the ES-based emulations above, each labelled.

---

## 0. Executive summary

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | How different is a stock chart from a futures chart? | Every regular session opens with a gap. On GOOG daily the overnight return is **38%** of daily return variance (IXIC 25%), the open is beyond the prior day's high on 19% of days and below its low on 13%. | [K4-T10], [study: asset_specific B4-B5] |
| 2 | Does an RTH-only chart distort ATR events? | Yes, on the first bar: with a plain ATR threshold 11.5% of out-of-sample "large bar" events fall on the first bar of the day (uniform: 1.3%). The ATR inflation itself is modest after the open: median +6.5% over bars 2-20 (pre-registered ≥ 10%: FAIL), +21% on bar 0, +3% by bar 20. | [K4-T17] P17.2 PASS, P17.3 FAIL |
| 3 | Is the cash-index open real? | Only partly. SPX's open captured **0.71** of the ES overnight move (CI 0.63-0.77, n 59 days; 0.743 [0.701, 0.774] on 58 days once the vendor's 2026-03-16 roll day is dropped [KB04 §4 R10 correction]): it is a stale composite of first trades, not a market price; in the older SPX history the open equals the prior close on 95-98% of days (1999-2005), a synthetic open. Cash-index gaps and "opening ranges" are therefore distorted (about 30% of the overnight move missing at the open, more in old data), not usable as market gaps. | [K4-T17] P17.1 PASS, [K4-T10] |
| 4 | Are a single stock's largest gaps earnings events? | The extreme tail is: all 10 largest GOOG gaps (3.6-5.8 ATR) fall in January/April/July/October on days 15-22. The top 5% (n 107) are only partly so: 50.5% in those months (CI 41-60%, base 33%; pre-registered ≥ 60%: FAIL). SPX placebo 35.5%. | [K4-T20] |
| 5 | What does a corporate action do to stored levels? | A 2:1 split on an unadjusted chart is a jump of ~100 mean bar moves; back-adjustment moves half of the history off the cent grid; a 0.4% dividend adjustment moves 99.4% of prior prices off-grid and scales ATR by 0.996. Levels must be recomputed from the chart's series, never stored as prices across an adjustment change. | [K4-T17] unit checks |
| 6 | Do ATR thresholds work on stocks? | Yes (daily): out-of-sample exceedance score ATR14 2.61 pp vs fixed-dollar 10.93 and percent 8.41 on GOOG; SPX 3.82 vs 24.88 / 8.91. | [K4-T2] |
| 7 | How coarse is a stock's tick? | Price-dependent: GOOG daily ATR = 1,070 cents (227 bp). Derived: a $10 stock with a 3% daily ATR has ≈ 2.7 ticks per 5m ATR (coarse), a $500 stock ≈ 68. A US half-penny tick for qualifying stocks was adopted in 2024 (compliance date referenced as November 2026). | [K4-T23], [official: SEC] |
| 8 | Leveraged ETFs? | Daily-reset decay follows `ln(LETF) ≈ L·ln(I) − (L²−L)/2·Σr²` with error ≤ 0.6 log-pt (L = 2) over 252 days on SPX returns; the drag term was 2.6%/yr (L = 2, −1) and 7.8%/yr (L = 3) at median SPX variance. | [K4-T17] (arithmetic on index returns, fees and financing ignored) |
| 9 | Options? | No data; options-derived chart features (gamma exposure, max pain, "pinning") cannot be validated here and are EXCLUDED. Published pinning evidence on S&P futures covers 1992-2009 and reportedly faded later. | [study: asset_specific H3] |

**Decisions** (§12): INCLUDE-CORE the US-stock/ETF profile (RTH anchor, gap-through guard on every open, gap-aware
first-bar TR, measured bars-per-day clock, PARTIAL volume trust with time-of-day and auction buckets, cash-index
volume-off and stale-open handling); INCLUDE-OPTIONAL earnings-gap gating via `request.earnings`, adjustment-change
notice, halt/LULD hole flag, leveraged-ETF decay note; RESEARCH-ONLY fundamentals, analyst targets, short-interest and
breadth features; EXCLUDE options-derived features, "dark pool"/"institutional" volume labels, fixed-dollar thresholds.

---

## 1. Instrument mechanics: shares, ticks, settlement, margin, leverage

### A. Concept
A share is a claim on a company's equity, traded continuously during exchange hours on many venues. An ETF is a fund
share traded the same way. Unlike futures there is no expiry, no multiplier (`syminfo.pointvalue` = 1), and price levels
are altered by corporate actions.

### B. Foundation (official documentation, search excerpts opened 2026-12-03)
- **Settlement:** the SEC moved the standard US settlement cycle from T+2 to **T+1**, compliance date **Tuesday
  2024-05-28** (SEC final rule "Shortening the Securities Transaction Settlement Cycle", Federal Register 2023-03-06;
  SEC risk alert) [official: SEC].
- **Tick size:** Regulation NMS Rule 612 sets the minimum quoting increment ($0.01 for quotes priced ≥ $1.00; sub-penny
  below $1 [educational; the $0.0001 figure is unverified here]). On 2024-09-18 the SEC amended Rule 612 to add a
  **$0.005** increment for NMS stocks priced ≥ $1.00 whose time-weighted average quoted spread (TWAQS) is ≤ $0.015 in an
  evaluation period [official: Federal Register 2024-21867; SEC small-entity compliance guide]. The compliance date was
  first set to the first business day of November 2025; a 2026 Commission order (Release 34-105058) refers to a
  **November 2026** compliance date [official: SEC, search excerpt; the exact current status for a given stock is
  unverified].
- Margin: broker and Regulation T rules (e.g. 50% initial margin for many stocks [educational; unverified here]).

### C. Mechanism
- A stock's grid is fixed in **dollars**, not in percent: the same $0.01 tick is 1 bp on a $100 stock and 10 bp on a $10
  stock. Granularity G = ATR/tick therefore depends on price level and volatility (doc 23 §2).
- Settlement and margin matter for cost and risk, not for bar geometry.
- Leverage on stocks is lower than on futures (margin rules), but leveraged ETFs embed daily leverage (§8).

### D. Mathematics
`G = A/0.01`; for intraday bars `G_m ≈ (P·σ_d·(m/390)^b)/tk` with σ_d the daily ATR in fractions and b ≈ 0.55 (doc 23 §3).

### E. Data
- GOOG daily: median close $489.79, median ATR14 $10.70 = **1,070 ticks**; median daily ATR/close **227 bp** (the ratio of
  the two medians is 218 bp, R10); by year G 600 (2004) → 1,265
  (2013) while bp fell 370 → 171 **[K4-T23]**: the tick scale doubled as the price rose; the bp scale halved.
- Derived intraday granularity (b = 0.55; not measured on stock intraday data) **[K4-T23]**:

  | Price | Daily ATR | Daily G | 5m G (derived) | Regime at 5m |
  |---|---|---|---|---|
  | $10 | 300 bp | 30 | 2.7 | coarse |
  | $50 | 200 bp | 100 | 9.1 | fine |
  | $500 | 150 bp | 750 | 68 | fine |

### F. Implementation
- **Pine v6:** `syminfo.mintick` (current grid only; a historical change of tick regime is invisible to it),
  `syminfo.pointvalue` (1 for stocks: "for all types of security except futures, the point value is usually equal to 1"
  [docs: syminfo.md:134-147]), `syminfo.type` ∈ {"stock", "fund", "dr", "right", "warrant", "structured", "index", …}
  [docs: syminfo.md:829-835]. Granularity regime `gReg` per bar from measured ATR (doc 23 §2), so a $10 stock's 1m chart
  is treated as coarse automatically.
- **Offline:** `t23_descriptive_audit.py`.

### G. Reliability
Rules: official (strong). Granularity by price: derived, exact given ATR.

### H. Failure
Penny stocks (sub-dollar ticks, extreme spreads); a stock that moves into or out of the half-penny regime (grid change
not reflected in history); ADRs priced in a different currency from the underlying.

### I. Validation
**K4-EQ-X01 (grid regime by price).** On 20 US stocks across price deciles (TradingView, 5m, one year): measured 5m G vs
the derived formula within ±30% for ≥ 80% of stocks. NOT RUN (no stock intraday data).

### J. APEX integration
M02: INCLUDE-CORE (no stock-specific constants; `gReg` measured). M22 costs: atlas 17 stock presets (≈ 2-5 bp large
caps, ≥ 20 bp small caps; ESTIMATED).

### K. Sources
SEC T+1 final rule and risk alert; Federal Register 2024-21867 and SEC tick-size compliance guide; SEC order 34-105058
[official, search excerpts]; Pine docs syminfo.md [docs]; [K4-T23].

---

## 2. Sessions, auctions, the overnight gap and the 24-hour trend

### A. Concept
US stocks trade a regular session 09:30-16:00 ET opened and closed by call auctions, plus pre-market (from 04:00) and
post-market (to 20:00) sessions; some brokers and TradingView offer an overnight session (20:00-04:00) for supported
stocks [study: asset_specific §1.1, H1]. Every regular open is a gap from the prior close.

### B. Foundation
Atlas 01 "Opening and closing auctions" (NYSE/Nasdaq call auctions; closing auction ≈ 9.44% of notional across US equities
in Q2 2024 per NYSE data-insights [search-summary]); study asset_specific H1: NYSE 22-hour proposal approved Feb 2025;
the SEC approved Nasdaq's extended-hours proposal on 2026-04-10 with a planned start on Sunday **2026-12-06**, not
confirmed live [secondary sources via the study]; Pine docs on sessions [docs: concepts/sessions.md:348-366].

### C. Mechanism
- Overnight information (earnings, macro, foreign markets) accumulates while the regular book is closed and is priced
  at the opening auction → a gap.
- Auctions concentrate volume into the first and last regular bars; on a bar chart the auction print and continuous
  trading share one bar.
- Extended-hours trading is thin: wide spreads, prints that a single venue's feed may or may not show.

### D. Mathematics
- Overnight return `r_on = ln(O_t/C_{t−1})`, intraday `r_id = ln(C_t/O_t)`; overnight variance share
  `Var(r_on)/(Var(r_on) + Var(r_id))`.
- Gap-through share: fraction of key-level "takes" where the open is already beyond the level (study B4).

### E. Data
- **[K4-T10]** (daily, days with a real open):

  | Series | Overnight share of variance | corr(overnight, intraday) | Open > prior high | Open < prior low |
  |---|---|---|---|---|
  | GOOG 2004-13 | **0.382** | −0.015 | 19.4% | 13.3% |
  | IXIC 1999-2018 | 0.250 | 0.016 | 24.0% | 14.8% |
  | SPX (real opens) | 0.113 | 0.208 | 11.2% | 6.3% |

  (SPX's low share is the stale-open artefact of §5, not a property of the market.)
- Gap-throughs [study: asset_specific B4]: GOOG daily: **38%** of prior-day-high takes and **29%** of prior-day-low
  takes happen with the open already beyond the level.
- Daily TR that exceeds the bar's range because of the gap [K4-T17]: SPX share of days with TR > H − L rose from 0% (1990s,
  synthetic opens) to 42% (2020s); IXIC 23-38%; GOOG 29-33%; mean gap share of TR 0.7-9.7% by decade.
- **Bar alignment** [study: asset_specific §1.11]: regular-session hourly bars start at 09:30; the last 4H bar of the day
  is 2.5 h long, so "4H structure" on stocks is built from unequal bars.

### F. Implementation
- **Pine v6:** `session.ismarket`, `session.ispremarket`, `session.ispostmarket` (on 1D and above pre/post are always
  false and `session.ismarket` is always **true** [docs: concepts/sessions.md:352-354]; for many futures the ETH session
  is the "regular" one, so `session.ismarket` is true all night there [docs: concepts/sessions.md:358]),
  `session.isfirstbar_regular`, `session.islastbar_regular`, `syminfo.session` (`session.regular`/`extended`)
  [docs: reference/session.md:7-125; concepts/sessions.md:348-366]. For tickers without pre/post sessions (e.g. BTCUSD)
  `session.ismarket` is always true [docs: concepts/sessions.md:356].
- RTH levels on an extended chart via `ticker.new(syminfo.prefix, syminfo.ticker, session.regular)` and
  `request.security` with `barmerge.gaps_on` [docs: concepts/sessions.md example at 281-282] or a chart-side RTH tracker
  (study ASSET-6, fewer requests).
- APEX US-stock profile (atlas 01): NY AM session only (Asia/London windows off), RTH open as the day anchor, gap-through
  guard always on, measured bars-per-day clock (78 five-minute bars), 4H warning.

### G. Reliability
Sessions: official/strong. Variance shares: daily data, one stock, two indices.

### H. Failure
- Thin extended hours: highs/lows printed at 04:00-09:30 are feed-dependent.
- 24-hour stock sessions (if and when live) change "overnight" into a traded period: gap statistics then shrink and
  extended-hours levels gain weight; nothing here can measure that yet.
- Early closes (half days) and holidays: compressed sessions (doc 23 §8).

### I. Validation
Atlas 01: session-mislabel test (zero London/Asia pools on stock charts; NOT RUN) and auction-bucket test (NOT RUN).
**K4-EQ-X02 (24-hour sessions).** Once 24-hour trading is live on a listed stock for ≥ 3 months: overnight-session share of
daily volume and the 09:30 gap in ATR units before vs after; reported descriptively. NOT RUN (future data).

### J. APEX integration
M12 Session Engine: US-stock template INCLUDE-CORE. M06 Lifecycle: gap-through guard INCLUDE-CORE (a gap-through is not a
sweep). M10: auction bucket for first/last regular bars INCLUDE-OPTIONAL (atlas 01).

### K. Sources
[K4-T10], [K4-T17]; [study: asset_specific B4, §1.11, H1]; [atlas 01]; Pine docs session.md, concepts/sessions.md [docs].

---

## 3. Gap-aware ATR and the RTH-only chart (emulated on ES)

### A. Concept
On a session-limited chart the first bar of each day carries the overnight gap inside its true range. A plain ATR then
(i) treats the open bar as a huge bar and (ii) stays inflated for the next ~14 bars.

### B. Foundation
Atlas 01 "Gap-aware ATR on session-limited charts"; study asset_specific B5 (Sunday-open TR/range 1.10-1.34, ATR
inflation p90 +14-17%), ASSET-9.

### C. Mechanism
`TR = max(H − L, |H − C_{t−1}|, |L − C_{t−1}|)` includes the gap when `C_{t−1}` is the prior session's close.

### D. Mathematics
Gap-aware TR on the first bar: `TR* = H − L`; elsewhere unchanged. Wilder ATR `A_t = A_{t−1} + (TR_t − A_{t−1})/14`, so a
gap of size g adds ≈ `(g − A)/14` to ATR and decays by a factor 13/14 per bar (half-life ≈ 9.4 bars).

### E. Data — emulation [K4-T17]
RTH-only ES 5m bars (09:30-16:00 NY only; 59 full days of 78 bars; k = 90th percentile of |ΔC|/ATR on the first 25% of
days):
- **P17.2 PASS:** 11.5% of out-of-sample events (39/340) fall on the first bar (pre-registered threshold 6.4%; uniform
  1.3%). First-bar TR / prior plain ATR: median **5.11**, p90 10.08.
- **P17.3 FAIL:** median plain/gap-aware ATR inflation over bars 2-20 = **6.5%** (threshold 10%); by bar position
  0: 21%, 1: 18%, 2: 16%, 5: 12%, 10: 8%, 15: 5%, 20: 3%, 30: 2%.
- Reading: the gap is mostly a **first-bar event problem** (events and sweeps on bar 0), not a large ATR bias afterwards.
  ES overnight moves are smaller than single-stock earnings gaps, so on stocks the inflation would be larger [derived,
  not tested].

### F. Implementation
- **Pine v6:** `trStar = session.isfirstbar_regular ? high - low : ta.tr(true)`; `atrStar = ta.rma(trStar, 14)`. Event
  thresholds use `atrStar[1]`; the first bar's own displacement/sweep evidence is replaced by the gap-through guard.
  O(1) per bar.
- **Offline:** `t17_t18_equity_fx.py`.

### G. Reliability
One emulation (index futures RTH, 59 days). Direction of the effect is mechanical; size depends on gap size.

### H. Failure
Extended-hours charts (the first regular bar is not a session start); stocks with halts at the open; daily charts (the
gap is inside daily TR by design: on 1D the whole day is one bar).

### I. Validation
**K4-EQ-X03.** On 20 US stocks 5m RTH (one year): first-bar share of plain-ATR events vs gap-aware events; pass if the
gap-aware rule brings the first-bar share within 2× uniform (≤ 2.6%). NOT RUN (no stock intraday data).

### J. APEX integration
M09/M02: gap-aware first-bar TR on session-limited charts **INCLUDE-CORE** (cheap; P17.2 shows the event distortion).
The "ATR stays inflated" correction is minor (P17.3 FAIL) and needs no separate machinery.

### K. Sources
[K4-T17]; [atlas 01]; [study: asset_specific B5, ASSET-9].

---

## 4. Corporate actions and price adjustment

### A. Concept
Splits, reverse splits, cash dividends, special dividends, spin-offs and rights issues change the share price without a
change in company value. Data vendors **adjust** history (splits by default; dividends optionally) so that returns are
continuous; an unadjusted chart shows a jump.

### B. Foundation
Pine docs: `adjustment.none`, `adjustment.splits`, `adjustment.dividends` constants; `ticker.new/ticker.modify(…,
adjustment)`, "if adjustment is not given, then default adjustment value is used (can be different depending on
particular instrument)" [docs: constants.md:7-9; ticker.md:130-197]. `request.splits()` (numerator/denominator),
`request.dividends()` (gross/net), `request.earnings()` [docs: request.md:32-92, 357-380; concepts/
other_timeframes_and_data.md:1554-1620].

### C. Mechanism
- **Split adjustment** (ratio a:b) divides all earlier prices by a/b: levels, ATR and volume (multiplied) rescale; the
  cent grid is not preserved.
- **Dividend adjustment** multiplies all earlier prices by `(1 − D/C_{ex−1})`: every historical level shifts by a small
  percentage, which changes when the next dividend is applied (history is rewritten each quarter).
- An APEX level stored as a price in a ledger becomes wrong after either change.

### D. Mathematics
- Multiplicative back-adjustment factor `f = Π_{events after t} f_e`, `P_adj(t) = f·P(t)`; ATR_adj = f·ATR; G_adj =
  f·ATR/tk (not a multiple of the grid); ratios `(L − P)/ATR` are **invariant** (f cancels) — the reason APEX stores
  ATR-unit distances, not prices.
- Unadjusted split jump: `ΔP = P·(1 − b/a)`, e.g. −50% at 2:1.

### E. Data — synthetic checks [K4-T17]
- 2:1 split, back-adjusted history: share of pre-split prices on the $0.01 grid **0.503** (unadjusted 1.000); on the
  unadjusted chart the split bar's jump was 78.9 = **101× the mean |ΔP|**.
- 0.4% dividend, multiplicative adjustment: share of pre-ex-date prices on the grid **0.006**; ATR ratio adjusted /
  unadjusted before the ex-date **0.996**.
- GOOG daily file: unadjusted, 2004-2013, no split inside the span (the class split of 2014 and 20:1 split of 2022 are
  after it [general knowledge; unverified]) → no real corporate-action test is possible locally.

### F. Implementation
- **Pine v6:** compute every level from the chart's own series in each run (no cross-session persistence exists in
  Pine anyway; `var` state is rebuilt on every load, so a changed adjustment setting rebuilds levels consistently).
  `request.splits(syminfo.tickerid, splits.numerator, barmerge.gaps_on)` returns a value on split bars: M01 can mark the
  split bar on an **unadjusted** chart as a data event (no sweep/FVG/displacement evidence), exactly like a roll step.
- `syminfo.main_tickerid` "can also include information about data modifications such as dividend adjustment"
  [docs: syminfo.md:102-108]: a notice can say "dividend-adjusted history: levels before the last ex-date are shifted".
  The exact string format is not documented [unverified].
- **Offline:** synthetic checks in `t17_t18_equity_fx.py`.

### G. Reliability
Arithmetic exact; vendor adjustment policies vary by instrument and are undocumented in Pine (the default "can be
different depending on particular instrument").

### H. Failure
- Mixing adjusted HTF requests with an unadjusted chart (two different price histories).
- Spin-offs and special dividends adjusted differently by different vendors.
- Users comparing an APEX level with a level read off another platform's (differently adjusted) chart.

### I. Validation
**K4-EQ-X04 (adjustment invariance).** On 10 stocks with a split in the last 3 years (TradingView): APEX level ranks and
ATR-unit distances computed on split-adjusted vs unadjusted data agree for all bars after the split; on the split bar the
unadjusted chart emits zero sweep/FVG/displacement events. Pass: 100% agreement, zero events. NOT RUN.

### J. APEX integration
M01: split-bar event flag (via `request.splits`, one request) **INCLUDE-OPTIONAL** (needed only on unadjusted charts);
adjustment notice INCLUDE-OPTIONAL. M15 registry rule (ATR-unit storage) already makes features adjustment-invariant:
INCLUDE-CORE (no new code).

### K. Sources
Pine docs constants.md, ticker.md, request.md, concepts/other_timeframes_and_data.md, syminfo.md [docs]; [K4-T17].

---

## 5. Cash indices: no volume, stale opens, and why futures carry the overnight

### A. Concept
A cash index (SPX, NDX, IXIC, DJI) is a computed value from component prices, published during the regular session. It
has no trades of its own, no overnight session, and its "open" is computed from components that have not all opened yet.

### B. Foundation
Study asset_specific (cash-index "open" prints before components trade; gap statistics invalid on cash indices);
index methodology (educational).

### C. Mechanism
At 09:30 ET many components have not printed; the index's first value uses prior closes for those, so it under-reacts to
the overnight move and catches up over the first minutes. Futures (ES, NQ) trade overnight and carry the information.

### D. Mathematics
`r_on^SPX = α + β·r_on^ES + ε`; β < 1 measures the staleness of the open.

### E. Data
- **P17.1 PASS [K4-T17]:** SPX overnight = 0.6 bp + **0.710** × ES overnight (bootstrap CI 0.628-0.766), corr 0.977,
  n 59 days (2026-01-21 → 2026-04-15). One of those days (2026-03-16) carries the vendor's ES March→June roll step;
  without it the slope is **0.743 [0.701, 0.774]**, R² 0.973, n 58 [KB04 §4, R10 correction; post hoc, not
  pre-registered]. Over the same days the overnight share of close-to-close variance is 0.296 using
  the SPX open but 0.559 using ES (09:30 open vs prior 15:59 close).
- **Vendor history [K4-T10]:** in the SPX daily file the open equals the prior close (±0.005) on 95-98% of days in
  1999-2005, 43% in 2006, 1-26% in 2007-2013 and 0% from 2014: the older history has **synthetic opens** (a vendor
  construction), so any gap statistic on old SPX daily data is meaningless. IXIC and GOOG have real opens throughout.
- Cash-index volume: the local SPX file carries a volume column on 87.8% of days (vendor-supplied aggregate; not an
  index property) [K4-T10]; TradingView cash indices generally show no volume [atlas 01 volume table, NONE trust].

### F. Implementation
- **Pine v6:** `syminfo.type == "index"` → volume features off (dead-volume test, atlas 01), gap-dependent features off or
  labelled "computed open", and an optional user-chosen futures reference (M14) for overnight context.
- **Offline:** `t17_t18_equity_fx.py`, `t9_t10_fx_equity.py`.

### G. Reliability
β < 1 is a structural fact (one window); synthetic-open history is a vendor fact for this file only.

### H. Failure
Index CFDs (US500, NAS100) quote nearly 24 h from futures-derived prices; they behave like futures, not like the cash
index — APEX must not apply the cash-index profile to them [unverified naming of `syminfo.type` for CFDs].

### I. Validation
**K4-EQ-X05 (open staleness by minute).** On SPX and ES 1m (TradingView): β of the SPX return from the prior close to
minute k on the ES return over the same interval, k = 1…15; pass if β rises monotonically and exceeds 0.95 by k ≤ 10.
NOT RUN (no SPX intraday data).

### J. APEX integration
M01/M10: cash-index profile (volume NONE, computed-open label) INCLUDE-CORE. M14: futures reference for overnight
context INCLUDE-OPTIONAL. Opening-range or gap logic on a cash index: EXCLUDE.

### K. Sources
[K4-T10], [K4-T17]; [study: asset_specific §1.1]; [atlas 01].

---

## 6. Fragmented volume, the consolidated tape and what a stock's volume can say

### A. Concept
A US stock trades on many lit exchanges, alternative trading systems and off-exchange (internalisers, dark pools).
Consolidated volume sums trades reported to the public tapes; a single-venue feed shows only that venue's trades. Volume
on a chart is therefore **feed-dependent**.

### B. Foundation
Atlas 01 volume-trust table (US equities/ETFs: PARTIAL; "feed-dependent: consolidated tape or a single venue; auctions
inside first/last bar; a large off-exchange share"); spec §2.3 ("understand why volume from different providers may
differ"). The off-exchange share is often cited around 40-50% of US equity volume in recent years [practitioner;
unverified here].

### C. Mechanism
- A single-venue feed undercounts and can show a different intraday profile (venue market share varies by time of day).
- Auction prints inflate the first/last regular bar.
- Off-exchange prints are reported with delay rules and may carry prices inside the spread; they cannot be signed.

### D. Mathematics
Same informativeness statistic as doc 23 §10; on daily data the deseasonaliser is the weekday mean.

### E. Data
- GOOG daily: weekday-deseasonalised Spearman ρ(log volume, log range) = **0.240** (n 2,148) **[K4-T23]** (compare
  intraday futures ρ 0.5-0.74: daily data mix information days and quiet days differently; not a like-for-like
  comparison).
- **Not available:** any intraday stock volume, any venue split, any auction print.

### F. Implementation
- **Pine v6:** `volume` as delivered by the feed; `syminfo.volumetype` is mostly "n/a" outside crypto [docs:
  syminfo.md:837-847]. Volume trust `wV = 0.6` (PARTIAL) for `syminfo.type ∈ {"stock", "fund", "dr"}` (atlas 01),
  time-of-day-relative volume with separate buckets for `session.isfirstbar_regular` and `session.islastbar_regular`.
- `request.footprint()` exists but is Premium/Ultimate-only and limited [atlas 01, docs: request.md:150-170]; APEX does
  not depend on it.

### G. Reliability
Documentation-level only (no intraday stock data).

### H. Failure
Switching between a consolidated and a single-venue feed changes every volume feature; ETFs whose secondary-market volume
understates their liquidity (creation/redemption, §8).

### I. Validation
**K4-EQ-X06 (feed invariance).** On 10 stocks with both a consolidated and a single-venue feed on TradingView: relative-
volume z-scores agree within 0.2 on ≥ 90% of RTH 5m bars. Pass → volume features feed-agnostic; fail → PARTIAL trust
stays and a feed notice is shown. NOT RUN.

### J. APEX integration
M10: PARTIAL trust, ToD + auction buckets: INCLUDE-CORE. "Dark-pool", "institutional block" or "smart money" volume labels:
**EXCLUDE** (L5; spec §35.3-35.4). Volume carries no directional weight [E10].

### K. Sources
[atlas 01]; Pine docs syminfo.md, request.md [docs]; [K4-T23]; [E10].

---

## 7. Halts, LULD bands, market-wide circuit breakers and earnings events

### A. Concept
Single US stocks are paused when they hit Limit Up-Limit Down (LULD) bands or for news; the whole market halts at
market-wide circuit-breaker (MWCB) levels. Earnings releases (mostly outside regular hours) create the largest scheduled
single-stock gaps.

### B. Foundation (official documentation, search excerpts 2026-12-03)
- **LULD:** price bands are "a percentage level above and below the average reference price of a security over the
  preceding five-minute period"; for reference prices above $3.00: Tier 1 securities 5% during 09:30-15:35 (wider in
  the last 25 minutes), Tier 2 securities 10% during 09:30-16:00 [official: LULD Plan site, search excerpt re-checked by
  R10 2026-12-10; the first version said Tier 2 above $3 was 5%; opening-period treatment unverified]; "if the market does not
  exit a Limit State within 15 seconds, the primary listing exchange declares a five-minute Trading Pause" [official:
  LULD Plan site]; bands of 5%, 10%, 20% or the lesser of $0.15 or 75% depending on price and tier [official:
  investor.gov glossary "Stock market circuit breakers"].
- **MWCB:** 7%, 13% and 20% declines of the S&P 500 [search-summary via doc 23 §9].
- Earnings timing: `earnings.future_time` and `request.earnings()` [docs: earnings.md:7-60; request.md:62-92].

### C. Mechanism
A pause stops trading for ≥ 5 minutes: 1m charts show a hole or flat bars, and the reopen can gap. An earnings release
reprices the stock in one step at the next session open (or in thin extended hours).

### D. Mathematics
Gap in ATR units `g_t = |ln(O_t/C_{t−1})| / (ATR14_{t−1}/C_{t−1})`.

### E. Data — earnings gaps [K4-T20] (GOOG daily 2004-09 → 2013-03)
- Top 5% of days by g (threshold 0.71 ATR, n 107): **50.5%** in January/April/July/October (bootstrap CI 41.1-59.8%;
  base 33.3%) → **P20.1 FAIL** (pre-registered ≥ 60%), although above the base rate.
- Within those months, 70.4% fall on day ≥ 15 → **P20.2 PASS** (earnings come in the second half of the month).
- The 10 largest gaps (3.6-5.8 ATR; +10.2%, +12.2%, +13.1%, +17.4%, −8.0%, −6.9%, +7.4%, +13.2%, −5.9%, +8.8%) **all**
  fall on days 15-22 of January/April/July/October (2004-10-22 … 2012-01-20).
- Placebos: SPX top-5% share 35.5% (CI 29.9-41.4%), IXIC 39.0%: no index concentration.
- On top-5% days the gap is a median **37%** of the day's true range (all days: 0%).
- The earnings-month calendar is general knowledge about the company [unverified in this session]; no earnings dates are in
  the data.

### F. Implementation
- **Pine v6:** historical earnings bars via `request.earnings(syminfo.tickerid, earnings.actual, barmerge.gaps_on)`
  (non-`na` on report bars) [docs: concepts/other_timeframes_and_data.md:1610-1616]; default `lookahead_off`.
  `earnings.future_time` gives the next expected report but "is only fetched once during the script's initial
  calculation" [docs: earnings.md:45-60] → valid for a forward notice, useless as a historical flag.
- M01 marks an earnings gap bar as an **event gap**: the gap-through guard applies, displacement/sweep evidence from the
  gap is suppressed, the event ledger excludes it from feature grading.
- **R10 note:** for an after-close report the gap is on the *next* session's first bar, while the bar on which
  `request.earnings` returns a value depends on how the feed dates the report (unverified, no bar-level test). Pine gives
  no historical before/after-market field, so M01 should mark the report bar **and** the next session's first bar.
- Halts: the generic data-gap / frozen-bar flags (atlas 01) catch LULD pauses on 1m charts.

### G. Reliability
Earnings tail concentration: strong for the extreme tail (10/10), moderate for the top 5% (one stock, 8.5 years).
Rules: official.

### H. Failure
Stocks without earnings data on the feed; pre-market reports (the data point and the gap arrive on the same bar);
extended-hours charts where the gap is spread across pre-market bars.

### I. Validation
**K4-EQ-X07 (earnings gating).** On 30 large caps (daily, 10 years, TradingView): share of prior-day-high/low "sweeps" on
earnings days that are gap-throughs vs on other days; pass if the earnings-day gap-through share exceeds the other-day
share with a bootstrap CI excluding 0 → justifies the event-gap label. NOT RUN.

### J. APEX integration
M01/M12: earnings event-gap flag via `request.earnings` **INCLUDE-OPTIONAL** (one request; stocks only). Halt holes:
generic M01 flags INCLUDE-CORE. Pre-earnings "drift" or post-earnings direction: RESEARCH-ONLY / EXCLUDE (no data;
directional claims need their own validation).

### K. Sources
LULD Plan site; investor.gov glossary [official, search excerpts]; MWCB [search-summary via doc 23]; Pine docs
earnings.md, request.md, concepts/other_timeframes_and_data.md [docs]; [K4-T20].

---

## 8. ETFs: NAV, creation/redemption, distributions, leveraged and commodity ETFs

### A. Concept
An exchange-traded fund issues and redeems shares in large blocks with authorised participants against a basket or cash;
arbitrage keeps the market price near the net asset value (NAV). Leveraged/inverse ETFs reset their exposure daily.
Commodity ETFs usually hold futures and inherit roll yield.

### B. Foundation
Fund structure (educational; no prospectus opened in this session [unverified details]). Leveraged-ETF path dependence
(educational; derived and checked numerically here). Commodity roll yield: doc 25 §3.

### C. Mechanism
- **Premium/discount:** in thin hours or when the underlying is closed (an ETF on foreign stocks during the US session;
  a bond ETF in stress) the ETF price can deviate from NAV; the ETF then leads price discovery and its own levels are
  "real" trading levels, not NAV levels.
- **Daily reset:** an L× ETF compounds daily L·r_t, which in a volatile, trendless period loses value relative to L× the
  index (volatility drag).
- **Commodity ETFs:** returns = spot change + roll yield (negative in contango) + collateral yield − fees.
- **Distributions** adjust history like dividends (§4).

### D. Mathematics
Daily reset, no fees/financing: `ln(LETF_T/LETF_0) = Σ ln(1 + L·r_t) ≈ L·Σ r_t − (L²/2)·Σ r_t²` and
`ln(I_T/I_0) ≈ Σ r_t − ½Σ r_t²` → `ln(LETF_T/LETF_0) ≈ L·ln(I_T/I_0) − ((L² − L)/2)·Σ r_t²`.

### E. Data [K4-T17] (SPX daily returns, 252-day windows, n 323 windows; fees and financing ignored)

| L | Median / p95 / max \|exact − approx\| (natural-log units; 0.01 = 1 log point) | Median drag term `((L²−L)/2)·Σr²` |
|---|---|---|
| +2 | 0.0001 / 0.0026 / 0.0060 | **0.026** (2.6% a year) |
| +3 | 0.0005 / 0.0149 / 0.0275 | **0.078** (7.8% a year) |
| −1 | 0.0000 / 0.0003 / 0.0004 | 0.026 |

The approximation is good to ≤ 0.6 log points for L = 2; for L = 3 the error reaches 2.8 points in volatile years (higher
moments). **No ETF price data were tested** — these are properties of the arithmetic applied to index returns.

### F. Implementation
- **Pine v6:** `syminfo.type == "fund"` → stock profile; for leveraged products (detected only by name/user input — no
  documented leverage field [unverified]) an optional notice "daily-reset product: multi-day ATR-unit targets are path-
  dependent". NAV is not exposed in `syminfo` [docs: no such field].
- **Offline:** `t17_t18_equity_fx.py`.

### G. Reliability
Arithmetic: strong. Premium/discount and AP behaviour: not measured.

### H. Failure
ETFs on closed underlyings (international equity ETFs during US hours); leveraged ETFs held over weeks (drag); commodity
ETFs during super-contango (WTI 2020, doc 25 §5); thin ETFs with wide spreads.

### I. Validation
**K4-EQ-X08 (LETF decay on real products).** For a 2× and a 3× S&P 500 ETF (TradingView daily, ≥ 5 years): predicted vs
realised 252-day log ratio after an annual fee input; pass if the median absolute error < 1 log point. NOT RUN.

### J. APEX integration
M02/M12: ETFs use the stock profile (INCLUDE-CORE). LETF decay notice: INCLUDE-OPTIONAL (user-flagged). NAV-premium
features: RESEARCH-ONLY (no data in Pine).

### K. Sources
[K4-T17]; doc 25 §3, §5; fund structure (educational, unverified).

---

## 9. Options: why APEX excludes options-derived features

### A. Concept
Equity and index options give the right to buy/sell at a strike by an expiry. Their open interest and dealer hedging are
often claimed to create "magnet" strikes, "gamma walls" or "max pain" targets.

### B. Foundation
Study asset_specific H3: S&P futures pinning on serial option expiries 1992-2009 (Golez & Jackwerth 2012, Journal of
Financial Economics 106(3), abstract via the study) and no pinning in 2016-2025 per a 2026 SSRN paper (secondary summary)
[peer-reviewed / working paper, not opened here]. Dealer-positioning ("GEX") estimates are practitioner constructs that
assume dealer sides [practitioner hypothesis, L5].

### C. Mechanism
Delta-hedging of large option open interest near expiry can dampen moves around a strike — if dealers are net long gamma.
The sign of dealer positioning is **not observable** from public data; it is assumed.

### D. Mathematics
Not developed: no data and no Pine access to option chains (`syminfo.type` lists "option" as a value [docs:
syminfo.md:829-835], but no chain or Greeks API exists in the Pine reference mirror).

### E. Data
None.

### F-H. Implementation, reliability, failure
Not implementable from chart data; any "options level" would be a user-typed price (a manual level, like any other).
Claims about dealer intent fail spec §2.2 ("do not invent knowledge about the identity or intentions of participants").
Reliability (G): nothing measured here, so no reliability can be claimed for any options-derived level.

### I. Validation
**K4-EQ-X09 (pinning).** With options OI data for SPY/SPX (≥ 3 years), test whether the close on monthly expiry days lies
closer to the max-OI strike than on matched non-expiry days (ATR units, bootstrap). NOT RUN (no data).

### J. APEX integration
Options-derived features (GEX, max pain, "call wall"): **EXCLUDE**. A user may enter such prices as manual levels; APEX
treats them as unlabelled levels with no attraction weight.

### K. Sources
[study: asset_specific H3]; Pine docs syminfo.md [docs].

---

## 10. Volatility, scales and normalisation on stocks and indices

### A. Concept
Stocks are more volatile than indices and carry idiosyncratic (earnings) jumps; daily ATR in bp varies by name and by
price regime.

### B-D. Foundation, mechanism, mathematics
- **B.** Doc 23 §2-§4 (unit system, exponent, normaliser test; project tests).
- **C.** A stock's ATR is pushed up by idiosyncratic jumps (earnings, §7) and decays afterwards; its size in ticks
  grows with the share price (§1 E).
- **D.** Thresholds `k·ATR14_{t−1}`; `G = ATR/0.01`; ATR14 forgets a jump with a half-life of ln 0.5 / ln(13/14) = 9.35
  bars (R10 derivation).

### E. Data
- Normaliser test, daily, out-of-sample exceedance score (pp; lower is better) **[K4-T2]**:

  | Series | FIXED ($) | PCT | ATR14 | ATR100 | GM |
  |---|---|---|---|---|---|
  | SPX 1D (83 quarters) | 24.88 | 8.91 | **3.82** | 7.43 | 5.40 |
  | GOOG 1D | 10.93 | 8.41 | **2.61** | 5.01 | 3.88 |

  ATR14 wins on both; on daily data ATR100 adapts too slowly to regime changes (2008).
- GOOG daily ATR: 370 bp (2004) → 405 bp (2008) → 171 bp (2013) **[K4-T23]**.
- VIX for context: yearly medians 10.8 (2017) to 28.6 (2009) in the 2007-2026 yearly table (1990-2006 not tabulated); 20.8 in
  the 2026 window (66.7th percentile of 1990-2025) **[K4-T21]**.

### F-J
Same as doc 23: thresholds `k·ATR14_{t−1}` (events), GM for probability surfaces; earnings gaps excluded from ATR
updates **only** via the gap-aware first-bar rule (§3), not by dropping data. M02/M09: INCLUDE-CORE.
I (validation): the daily result is pre-registered T2 (P2.1); an intraday stock normaliser test needs intraday stock data
(§14). NOT RUN.

### K. Sources
[K4-T2], [K4-T21], [K4-T23]; doc 23 §4.

---

## 11. What TradingView exposes for equities (`syminfo.*` and related, verified against the docs mirror)

| Field / function | Meaning for stocks/ETFs | Type | Reference |
|---|---|---|---|
| `syminfo.type` | "stock", "fund", "dr", "right", "warrant", "structured", "index", "option", … | simple string | syminfo.md:829-835 |
| `syminfo.session` | `session.regular` / `session.extended` of the chart | simple string | syminfo.md:494-500 |
| `session.ismarket / ispremarket / ispostmarket` | bar in RTH / pre / post (on ≥ 1D: `ismarket` always true, pre/post always false) | series bool | session.md:101-125; concepts/sessions.md:352-354 |
| `session.isfirstbar_regular / islastbar_regular` | first/last RTH bar (auction buckets) | series bool | session.md:28-100 |
| `syminfo.pointvalue` | 1 | simple float | syminfo.md:134-147 |
| `syminfo.shares_outstanding_float / _total`, `syminfo.employees`, `syminfo.shareholders` | company data | simple | syminfo.md:45-75, 502-594 |
| `syminfo.sector`, `syminfo.industry`, `syminfo.isin`, `syminfo.country` | classification and identity | simple string | syminfo.md:15-20, 82-101, 484-493 |
| `syminfo.recommendations_*`, `syminfo.target_price_*` | analyst data (series) | series | syminfo.md:173-466, 595-798 |
| `syminfo.main_tickerid` | may encode data modifications (e.g. dividend adjustment) | simple string | syminfo.md:102-108 |
| `dividends.future_amount / _ex_date / _pay_date` | next dividend; fetched once per load | series | dividends.md |
| `earnings.future_time / _eps / _revenue / _period_end_time` | next report; fetched once per load | series | earnings.md:7-60 |
| `request.dividends / splits / earnings / financial` | historical corporate data on report bars | series float | request.md:32-150, 357-380 |
| `ticker.new / ticker.modify(…, session, adjustment)` | RTH/ETH and adjustment variants | function | ticker.md:130-197 |
| `adjustment.none / splits / dividends` | adjustment constants | const string | constants.md:7-9 |

Not exposed: NAV, creation units, consolidated-vs-venue flag, auction imbalances, off-exchange share, short interest
(only FINRA short-sale volume via separate symbols [study: x1_positioning; unverified naming]), option chains, borrow
cost, halt status.

---

## 12. How each APEX calculation must adapt on equities and ETFs

| APEX calculation | Equity hazard | Adaptation | Decision |
|---|---|---|---|
| Distances, tolerances (M02, M05) | dollar tick; G depends on price (≈ 2.7 at 5m for a $10 stock) | ATR units + tick floor; measured `gReg` | INCLUDE-CORE |
| Day anchor, sessions (M12) | RTH vs ETH; 78 bars/day at 5m; unequal 4H bars | US-stock profile; RTH open anchor; 4H warning | INCLUDE-CORE |
| Gap handling (M01, M06) | every open gaps; 38%/29% of PDH/PDL takes are gap-throughs | gap-through guard on every open | INCLUDE-CORE |
| ATR on RTH charts (M09) | first-bar TR 5× ATR; 11.5% of events on bar 0 | gap-aware first-bar TR | INCLUDE-CORE |
| Corporate actions (M01, M15) | split jump ~100× mean move; adjusted history off-grid | ATR-unit storage; split-bar event flag on unadjusted charts; adjustment notice | CORE / OPTIONAL |
| Earnings (M01, M12) | largest gaps are earnings gaps | `request.earnings` event-gap flag | INCLUDE-OPTIONAL |
| Halts (M01) | LULD 5-min pauses; MWCB | data-gap / frozen-bar flags | INCLUDE-CORE |
| Volume (M10) | fragmented, feed-dependent; auctions | `wV = 0.6`; ToD + auction buckets; never directional | INCLUDE-CORE |
| Cash indices (M01, M10) | computed opens (β 0.71); no volume | volume off; computed-open label; optional futures reference | INCLUDE-CORE |
| ETFs (M02) | NAV premium; leveraged decay | stock profile; LETF notice | CORE / OPTIONAL |
| Fundamentals, analyst targets, breadth, short volume | no tested link to liquidity targets | — | RESEARCH-ONLY |
| Options-derived levels (GEX, max pain), dark-pool labels | no data; L5 | — | EXCLUDE |
| Fixed-dollar thresholds | break across names and years | — | EXCLUDE |

---

## 13. Equity risks (red-team list, spec §29)

| Risk | Size measured or documented | APEX guard |
|---|---|---|
| Overnight / earnings gap (§29.6, §29.9) | GOOG top-10 gaps 3.6-5.8 ATR, all earnings-month days 15-22 | gap-through guard; event-gap flag |
| First-bar ATR distortion (RTH charts) | 11.5% of events on bar 0; first-bar TR 5.1× ATR | gap-aware first-bar TR |
| Split on unadjusted chart | jump ≈ 100× mean move (synthetic) | split-bar event flag |
| Dividend-adjusted history rewrite | 99.4% of prior prices off-grid; ATR ×0.996 | ATR-unit storage; recompute per load |
| Stale cash-index open | SPX open captures 0.71 of the overnight move | cash-index profile |
| Synthetic opens in vendor history | SPX 1999-2005: open = prior close on 95-98% of days | M01 synthetic-open detector (doc 24 §6) |
| LULD pause / MWCB halt (§29.6) | 5% bands (Tier 1), 5-minute pause; 7/13/20% | data-gap/frozen flags |
| Feed switch (consolidated ↔ venue) | not measured | PARTIAL trust; feed notice |
| Low-priced stock grid (§29.8) | derived G ≈ 2.7 at 5m for $10 / 3% ATR | `gReg` gating; cost gate |
| 24-hour equity sessions (structural change) | planned, unconfirmed (Nasdaq 2026-12-06) | session template is data-driven (measured bars/day) |

---

## 14. Where APEX cannot be validated on equities (explicit list)

1. Any intraday stock or ETF behaviour (sweeps, FVGs, sessions, volume features, cost gate) — **no data**.
2. Auctions, consolidated vs venue volume, off-exchange share — **no data**.
3. Corporate actions on real history (adjustment factors, spin-offs) — **synthetic arithmetic only**.
4. Earnings beyond one stock's daily gaps (GOOG 2004-2013) — **one name**.
5. ETF NAV premia, creations, leveraged-ETF fees/financing — **arithmetic only**.
6. Options (pinning, dealer positioning, max pain) — **no data; EXCLUDED**.
7. Non-US equity markets (lunch breaks in Asia, different auction rules, price limits in some markets) — **not covered**.

Pre-registered Phase-6 experiments (all NOT RUN, all need TradingView or new data): K4-EQ-X01 grid regime by price (§1),
X02 24-hour sessions (§2), X03 first-bar guard on real stocks (§3), X04 adjustment invariance (§4), X05 cash-index open
staleness by minute (§5), X06 consolidated vs venue volume (§6), X07 earnings gating (§7), X08 LETF decay on real
products (§8), X09 pinning (§9). Atlas 01's session-mislabel and auction-bucket tests stay open.

---

## 15. Sources

**Official documentation opened as search excerpts (2026-12-03):**
- SEC, "Shortening the Securities Transaction Settlement Cycle" final rule (Release 34-96930; Federal Register
  2023-03-06), SEC risk alert (2024-03-27) and SEC page on T+1 — compliance date 2024-05-28.
- SEC/Federal Register 2024-21867 "Regulation NMS: Minimum Pricing Increments, Access Fees, and Transparency of Better
  Priced Orders"; SEC small-entity compliance guide "Tick Sizes"; SEC press release 2024-137; SEC order Release 34-105058
  (2026) referring to a November 2026 compliance date.
- LULD Plan website (luldplan.com) and investor.gov glossary "Stock market circuit breakers".

**Pine Script v6 reference mirror (opened):** `reference/syminfo.md`, `reference/session.md`, `reference/request.md`,
`reference/earnings.md`, `reference/dividends.md`, `reference/ticker.md`, `reference/constants.md`,
`concepts/sessions.md`, `concepts/other_timeframes_and_data.md` [docs].

**Search summaries via earlier passes (not opened):** NYSE closing-auction share (atlas 01); MWCB levels (doc 23); NYSE
and Nasdaq extended-hours approvals (study asset_specific H1).
**Peer-reviewed / working papers via the study (abstracts):** Golez & Jackwerth (2012) JFE 106(3); a 2026 SSRN paper on
fading pinning [study: asset_specific H3].
**Project:** [K4-T2, T10, T17, T20, T21, T23] with `out/RESULTS.md`; doc 23, 25; atlas 01, 17; study asset_specific
(B4, B5, §1.1, §1.11, H1, H3, ASSET-6, ASSET-9); E10.
**Unverified:** sub-dollar tick ($0.0001), Regulation T 50% margin, off-exchange share (40-50%), GOOG's reporting calendar
and later splits, `syminfo.main_tickerid` string format, leverage metadata for ETFs, CFD `syminfo.type` values.

---

## Red-team review (R10)

Reviewer: R10 independent red team, 2026-12-10 (method as in doc 23's R10 section; code
`apex/validation/python/kb/K4_asset_classes/r10/`). Verdict for this document: **pass with fixes**. The data-reality
table at the top is honest; the fixes are one documentation error, one rule error and two overclaims.

### Changes made
1. **`session.ismarket` on 1D+ (§2 F, §11):** the document said all three session flags are false on daily charts; the
   docs say `session.ismarket` is always **true** on 1D and above (concepts/sessions.md:352-354), and for many futures
   the ETH session is the "regular" one (line 358).
2. **LULD tiers (§7 B):** "Tier 1 (and Tier 2 above $3) 5%" was wrong: above $3.00, Tier 2 bands are 10% all session and
   Tier 1 bands are 5% until 15:35 (LULD Plan site, search excerpt re-checked by R10). Opening-period treatment marked
   unverified.
3. **§0 #3 overclaim:** "the cash-index open is not real ... artefacts" became "only partly": SPX's open carries 0.71 of
   the ES overnight move (a stale composite); the 1999-2005 opens are synthetic.
4. **§1 E GOOG scale:** 227 bp is the median of daily ATR/close; the ratio of the two medians quoted beside it is 218 bp.
5. **§7 F earnings flag:** for after-close reports the gap is on the next session's first bar; the bar on which
   `request.earnings` returns a value depends on the feed's dating (unverified), so M01 should mark both bars.
6. **§10:** VIX yearly medians labelled as the 2007-2026 table; B-D written out and an explicit I item added; §9 G stated.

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
- **T17** (SPX overnight slope 0.710 [0.628, 0.766]; first-bar share 11.5%; ATR inflation 6.5%), **T20** (0.505 [0.411,
  0.598], all top-10 gaps in Jan/Apr/Jul/Oct days 15-22), **T10** (SPX synthetic opens 0.95-0.98, 1999-2005) and **T23**
  (GOOG 1,070 ticks, 227 bp): byte-identical re-runs.
- **Re-derived:** stock tick scale for $10 / $50 / $500 stocks at 300 / 200 / 150 bp daily ATR: daily G 30 / 100 / 750
  ticks, 5m G (b 0.55) 2.7 / 9.1 / 68; leveraged-ETF drag coefficients (L² − L)/2 = 1, 3, 1 for L = +2, +3, −1; drag
  0.026 at L = 2 implies an annual Σr² of 0.026 (≈ 16% volatility); Wilder half-life 9.35 bars.

### Residual concerns
- There is still no intraday stock, ETF, options or consolidated-volume data: every intraday equity statement is
  theory or an ES-based emulation, as the document says.
- LULD opening-period doubling, Regulation T margins, tick-size rules and off-exchange shares remain search summaries
  or unverified.
- The earnings result rests on one stock (GOOG 2004-2013); the earnings calendar used to interpret it is unverified.
