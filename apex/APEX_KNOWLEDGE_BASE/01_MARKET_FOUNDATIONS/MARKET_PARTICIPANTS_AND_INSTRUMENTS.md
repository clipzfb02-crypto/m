# 01 · Market foundations: the instruments APEX may be applied to, and the participants behind the prices

> **R-106 note (added 2026-12-17, Phase 3b completeness pass).** This document predates the user decision of
> 2026-12-16 recorded as ARCH §20.2 R-106: BUY/SELL is removed completely. M19 Setup Engine, M22 Risk Assessment
> and M23 Signal Engine are not built, BUILD_PLAN S13-S15 are removed, and the default chart shows the DOL target
> only. Wherever this text treats setups, signal markers, stops, costs or fills for trades, trade ledgers, risk
> panels or those three modules as engine design, read it as research and history; R-106 governs. Its measurements
> are unchanged.

APEX ∞ knowledge base, folder 01. Role: R1b, financial market scientist (exchange mechanics, price discovery, participants).
Key: `K6_exchange_discovery`.

**Governing spec:** `dev-notes/brief/APEX_INFINITY_SPEC.md`, Part II.
- **§2.1:** every listed instrument type and every listed contract concept.
- **§2.2:** the 16 participant groups. *"Understand the difference between participant behavior that is observable and
  behavior that can only be inferred. Do not invent knowledge about the identity or intentions of market participants."*
- §2.1 ends with: *"The indicator must not assume that every market behaves like a continuously traded forex pair. Build an
  instrument-agnostic mathematical foundation."* This document's answer is the **instrument descriptor** in §1 and §11.
- Part XXVII prohibitions apply throughout.

**This document is a hub.** The asset-class documents hold the detailed, tested material:
- **[doc 23]** futures, `23_FUTURES/FUTURES.md`
- **[doc 24]** forex, `24_FOREX/FOREX.md`
- **[doc 25]** commodities, `25_COMMODITIES/COMMODITIES.md`
- **[doc 26]** equities, ETFs, cash indices and options, `26_EQUITIES/EQUITIES.md`
- **[doc 27]** crypto spot, perpetuals and CME crypto futures, `27_CRYPTO/CRYPTO.md`

This document does not repeat them. It adds:
- (a) the instrument types they do not cover in depth: **forwards, options mechanics, fixed income, swaps and CFDs**;
- (b) the cross-cutting contract mathematics in one place, with derivations checked in Python;
- (c) the **participant** analysis (§12-§16).

Venue mechanics are in **[doc 02]** `02_EXCHANGE_MECHANICS/EXCHANGE_MECHANICS.md`. Price discovery is in **[doc 04]**
`04_PRICE_DISCOVERY/PRICE_DISCOVERY.md`.

**Evidence tags**

| Tag | Meaning |
|---|---|
| **[official, opened / excerpt]** | Regulator or exchange page read 2026-12-03/04 (full page, or passages via a scraper) |
| **[official, search-summary]** | An official domain, but only the search-engine summary was read. A lead, not a verified fact |
| **[peer-reviewed, abstract / excerpt / bibliographic]** | As in doc 04 |
| **[study]** / **[study, non-final]** | Cited through a project study lens (`dev-notes/study/…`) that opened the source. *Non-final* = the lens is still a draft |
| **[K6-…]** | My tests (`apex/validation/python/kb/K6_exchange_discovery/`; pre-registered in `PREREG.md`, results in `RESULTS.md`) |
| **[K4-…]** | Asset-class track tests, cited from docs 23-27 |
| **[derived]** | A derivation in this document, checked numerically in `math_checks_resume.py` (f) or `math_checks_instruments.py` |
| **[unverified]** | Textbook or market-practice knowledge not checked here |

Evidence levels follow spec §1.3:
- **L1** observed;
- **L2** derived;
- **L3** objective event or published rule;
- **L4** model;
- **L5** discretionary hypothesis.

**Participant intent is always L5 in APEX unless a regulator publishes it.** Even a regulator does not publish intent: the
CFTC states that its staff "does not know specific reasons for traders' positions" (§13 B).

---

## 0. Executive summary

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | What must APEX know about an instrument before computing anything? | A small **descriptor**: class, quote type (price, yield, rate, computed index), grid and point value, session template, volume type, expiry/roll type, carry type, open type, adjustment. Every APEX distance is then expressed in dimensionless units (ATR, ticks/ATR). | §1, §11 [derived]; docs 23-27 |
| 2 | Which instruments break a "continuous FX-like" assumption, and how? | **Futures:** expiry, rolls and a daily halt. **Cash indices:** a computed, stale open; no volume. **Equities:** corporate actions, auctions, halts. **Yields and rate futures:** quote conventions that invert direction. **Perpetuals:** funding carry, 24/7. **CFDs:** broker-made prices, sessions and volume. **Options:** non-linear, with an expiry clock. | §2-§10 |
| 3 | Which identities were checked numerically? | Cost of carry and dlnF = dlnS − (r − q)dt (to 2e-15). Put-call parity, BS gamma, bond duration and DV01 (≥ 7 digits). Leveraged-ETF decay: ln LETF ≈ L·ln I − L(L−1)/2·Σr² (error ≤ 0.003 over 3 years, against a naive L × index error of 0.11-0.33; R10 recomputed it from `math_checks_instruments.json`). Par swap rate on a flat curve (exact). Treasury conversion factor (6% notional: CF = 1 at a 6% coupon). Perp funding of 0.01% per 8 h = 10.95% simple, 11.57% compounded per year. A 50% margin close-out triggers at an adverse move of 0.5/L. | §1-§10 [derived] |
| 4 | Can APEX observe who is trading? | **No.** OHLCV carries no account, no side and no identity. Public positioning data (CFTC COT) are **weekly** (Tuesday positions, released Friday 15:30 ET), aggregate, and classified by *self-reported business purpose*, not by intent. The regulator's own audit-trail taxonomy groups accounts by **behaviour** (Kirilenko et al.) and is not public. | §12-§13 [official, opened]; [peer-reviewed, excerpt] |
| 5 | Does the micro-contract share show "retail hours"? | It shows the **opposite of the registered guess**. The micro notional share is highest overnight (MES/ES 14.1%, MNQ/NQ 32.0% in Asia hours) and lowest at the cash close (MES 4.7-4.9%, MNQ 18.7-19.0% in 15:30-16:30 ET). In RTH it is 8.2% and 26.0%. Who trades micros is not observable. | [K6-PA-T1] P21 FAIL |
| 6 | Is there a "dealer-hedging" last-half-hour momentum in our data? | No. Baltussen form: NQ 2023-25 in-sample t −0.93, out-of-sample t −0.46. Gao form (post-hoc): t −0.56 and −0.94. ES and NQ 2026 are null too. The participant story behind it was never testable from bars (L5). | [K6-PA-T2] P22 FAIL; post-hoc null |
| 7 | Do public positioning data predict direction? | COT: no. 723 weeks of E-mini S&P, slopes t −0.3 and +1.4 [study, non-final]. Dealer-gamma estimates predict **range, not direction** (t −10.8 incremental to VIX-implied σ) [study, non-final]. | §15 |
| 8 | What does APEX build from this? | INCLUDE-CORE: the M02 instrument descriptor; the quote-type flag (inverting quotes); the carry-type flag for roll and funding notices; the rule that participant labels never enter scoring. INCLUDE-OPTIONAL: COT/GEX as *display-only, lag-aligned* context. EXCLUDE: any participant-intent feature, options-derived levels in scoring, and the micro-share "retail" signal. | §17 register |

---

# PART A — INSTRUMENTS

## 1. The instrument descriptor: contract mathematics shared by every instrument

### A. Concept
Spec §2.1 lists contract concepts: specifications, notional value, tick size, tick value, multiplier, expiration,
settlement, margin, leverage, basis, funding, carry, contango, backwardation, roll yield, dividends, corporate actions,
sessions and holidays.
- Each is either a **unit** (how a price distance converts to money), a **clock** (when the instrument trades, expires or
  pays), or a **carry** (what holding it costs or earns).
- APEX needs to know them only insofar as they change bar geometry, gaps, continuity or cost.

### B. Foundation
- Futures units, ticks, roll and basis [doc 23 §2, §5, §6]. Exchange specifications are cited there; ES/NQ/YM/RTY/GC/CL
  tables are [verified-web, atlas 01].
- FX quote conventions, pips and swaps [doc 24 §2-§3].
- Commodity term structure, storage and convenience yield [doc 25 §3].
- Equity settlement (T+1 from 2024-05-28), ticks and corporate actions [doc 26 §1, §4] [official there].
- Perpetual funding [doc 27 §2] [official exchange documentation there].
- TradingView exposes the unit fields: `syminfo.mintick`, `syminfo.pointvalue`, `syminfo.type`, `syminfo.volumetype`,
  `syminfo.current_contract`, `syminfo.expiration_date` and `syminfo.session` [docs mirror, verified in doc 23 §11 and doc
  26 §11].

### C. Mechanism

| Concept | What it is | What it changes on a chart |
|---|---|---|
| Tick size `tk` | Minimum price increment | Granularity G = ATR/tk. A coarse grid makes small tolerances meaningless (doc 23 §2) |
| Multiplier / point value `pv` | Money per 1.0 price unit per contract | Nothing geometric. Cost and risk in money |
| Tick value | `tk · pv` | Fixed costs in ticks (micros pay ~10× more per tick of notional) |
| Notional | `P · pv` per contract | Leverage = notional / margin |
| Expiration | Last trading day of a dated contract | Rolls → steps on continuous charts (doc 23 §5) |
| Settlement | Cash or physical; a daily settlement price | Daily close ≠ last trade on some feeds (`settlement_as_close`, doc 23 §11) |
| Margin, leverage | Collateral per position | Nothing geometric. Forced flows at extremes (unobservable) |
| Basis `F − S` | Price of carry to expiry | A continuous future drifts against spot; converges at expiry |
| Carry | Financing minus yield (interest, dividends, storage, convenience, funding) | The roll step size and sign |
| Contango / backwardation | Deferred futures above / below nearby | Sign of the roll step; "roll yield" of a held future |
| Funding | Periodic perp payment (doc 27 §2) | No price step; a cost clock (every 8 h on many venues) |
| Dividends, corporate actions | Cash and share events on equities | Back-adjusted history is rewritten (doc 26 §4) |
| Sessions, holidays | When the instrument trades | Gaps, missing bars, auction opens (doc 02 §3-§4) |

### D. Mathematics [derived; checked in `math_checks_resume.py` (f) and `math_checks_instruments.py`]
- **Units.**
  - ticks(x) = x/tk.
  - cash(x) = x·pv per contract.
  - Notional N = P·pv.
  - Tick value = tk·pv. Check: ES 12.50 and MES 1.25; NQ 5.00 and MNQ 0.50. The ratio is exactly 1/10.
- **Leverage and margin.**
  - With margin M and leverage L = N/M, an adverse move of 1/L of price consumes the initial margin.
  - A close-out at 50% of initial margin (the ESMA rule for retail CFDs, §10) triggers at **0.5/L**.
  - Examples: L = 30 → 1.67%; L = 20 → 2.5%; L = 2 → 25%.
- **Cost of carry.**
  - F = S·e^{(r − q)T}, with q including dividends (or −storage + convenience for commodities).
  - Example: S = 100, r = 4%, q = 1.3%, T = 0.5 → F = 101.359.
  - Holding the future: **d ln F = d ln S − (r − q)dt** (max abs deviation 2·10⁻¹⁵ in simulation).
  - So in contango (r > q) a held future earns spot minus carry. The negative difference is the "roll yield".
  - The basis converges to 0 at expiry (simulated basis at T = 0.0). Over a quarter at r − q = 3% the carry is 75 bp.
- **Funding (perpetuals).**
  - The default 0.01% per 8 h is 0.0001 × 3 × 365 = **10.95% per year simple** and **11.57% compounded**.
  - Funding is paid only by positions open at the settlement instant (doc 27 §2).
- **Dimension check.**
  - tk, P and F are in price units; pv is in money per price unit; L, G and the shares are dimensionless.
  - r, q and funding rates are per unit time. (r − q)T is dimensionless.

### E. Data
- Measured in the sibling documents:
  - tick-granularity atlas across 40+ roots [K4-T1, doc 23];
  - ES basis regressions, implied r − q 3.3-3.9%, R² 0.977 [K4-T5, doc 23 §6];
  - commodity term structure [doc 25 §3];
  - funding clamping at +1 bp [doc 27 §2].
- From K6:
  - **ES vs MES: same price grid, separate books.** The 1m last-trade difference is 0 ticks on 59% of minutes and within
    1 tick on 97.8%, with AR(1) 0.016 (n = 83,790) [K6, doc 04 §2].
  - Contract ratios: micro/E-mini contracts traded per day (median) are MES/ES **0.94** and MNQ/NQ **3.71** [K6-PA-T1].
    At a tenth of the notional, the micros are 8.6% and 27% of combined notional by this arithmetic. That matches the
    measured RTH shares of 8.2% and 26.0% (§14).

### F. Implementation
- **Pine v6:** read `syminfo.mintick`, `syminfo.pointvalue`, `syminfo.type`, `syminfo.volumetype`,
  `syminfo.current_contract` and `syminfo.expiration_date` once (simple values), and build the descriptor (§11).
  - Thresholds are in ATR units with a tick floor (doc 23 §4).
  - Money values only in M22 (cost and risk).
- **Not exposed:** margins, open interest (in general), roll dates, price limits, holiday calendars, funding rates (doc 23
  §11; doc 27 §10).

### G. Reliability
- The identities are exact (deterministic).
- Exchange-specified values are as reliable as the platform's symbol metadata. The platform values were verified against
  the docs mirror in docs 23 and 26, not against live symbols [open issue].

### H. Failure
- Treating a point distance as comparable across instruments (×98 tick differences across roots, doc 23).
- Assuming `pointvalue = 1` means "no leverage" (CFDs, §10).
- Missing a quote inversion (yields, §6).
- Ignoring that a back-adjusted series has no tradable level history (doc 23 §5).

### I. Validation (Phase 6)
- **IN-X01.** For 30 TradingView symbols across the classes in §11, record the descriptor fields the platform returns and
  compare them with the exchange specification.
  - Pass: ≥ 95% field agreement.
  - Every disagreement is listed in M02's override table.
  - **NOT RUN** (no TradingView access from the lab).

### J. APEX integration
- **M02 Instrument Normalization: the descriptor and dimensionless units.** **INCLUDE-CORE**, L3 rules + L2 arithmetic.
- **M22 Risk:** money values from `pv` and tick value; leverage arithmetic for display only. **INCLUDE-CORE.**

### K. Sources
Docs 23 §2-§6 and §11, 24 §2-§3, 25 §3, 26 §1 and §4, 27 §2; `math_checks_resume.py` (f);
`math_checks_instruments.py` (ii), (iii), (iv), (vii).

---

## 2. Futures and forwards

### A. Concept
- A **future** is an exchange-traded, standardised agreement to buy or sell at a set price on a later date. It is
  centrally cleared and **marked to market daily**.
- A **forward** is the same economic agreement made bilaterally (OTC). It is not standardised, usually not marked to
  market daily, and it carries counterparty credit risk [unverified textbook].

### B. Foundation
- Futures: doc 23 in full, covering units, timeframe scaling, normalisation, expiry and roll, basis, margin, sessions,
  limits and volume.
- Venue and matching: doc 02 §1-§2.
- The no-arbitrage carry relation applies to both instruments. Under deterministic interest rates, forward and futures
  prices coincide. With stochastic rates correlated with the underlying, they differ (a convexity effect) [unverified
  textbook].
- FX forwards follow covered interest parity: F = S·(1 + i_quote·τ)/(1 + i_base·τ) for simple-interest money-market
  rates [unverified textbook]. The FX swap points in doc 24 §3 are this F − S.

### C. Mechanism
- **Daily settlement.** The clearing house moves variation margin every day, so a futures position's gains and losses are
  realised daily. A forward's are realised at maturity.
- **Charting.**
  - Futures have public, centralised prices and volume.
  - Forwards have no public tape. Prices are dealer quotes, and TradingView typically does not chart outright forwards
    [unverified].
  - A forward's information reaches APEX only indirectly, through spot FX and FX futures (doc 24).

### D. Mathematics
- Carry identities in §1 D.
- **Continuous-contract roll step** at a roll from front contract c₁ to next contract c₂: Δ = F_{c₂} − F_{c₁} at the roll
  time. A back-adjusted series subtracts Δ from all history; a ratio-adjusted series multiplies it by F_{c₂}/F_{c₁}
  (doc 23 §5).

### E. Data
Doc 23 has the measured roll steps (2-5 ATR1h), weekend gaps and limits. K6 adds:
- **Session.** The 17:00-18:00 ET halt is visible (0 bars Mon-Thu) [K6-EM-T3(a), doc 02].
- **Missing minutes.** ES and NQ ETH 0.005% once holidays are excluded; MBT ETH 12.6% [K6-EM-T3(b), doc 02].
- **Price limits.** No ±7% overnight limit day in 2023 → 2026-04 [K6-EM-T3(c)].
  - The worst *measured unadjusted* move was NQ −6.13% on 2025-04-07.
  - The closest approach was probably 2024-08-05: −6.06% on back-adjusted NQ, about −6.3% to −6.6% unadjusted. That
    is an R10 estimate, because additive back-adjustment understates % moves (doc 02 §4 E).
- **Volume.** Σ1m volume = 1h volume for this vendor [K6-EM-T2].

### F. Implementation
Doc 23 §12 module map. Forwards: none, since they are not charted.

### G. Reliability
High for exchange-traded futures (rules L3, tests L2). Forwards: not applicable.

### H. Failure
- **Rolls:** treating a roll step as a market move.
- **Calendar:** using bar counts across the daily halt or holidays.
- **Spreads:** confusing calendar-spread symbols with outrights (`syminfo.type == "spread"`, doc 23 §11).

### I. Validation
Doc 23 §14 (K4-X0x); doc 02 §4 I.

### J. APEX integration
- **Futures:** doc 23's module map is adopted unchanged (INCLUDE-CORE items there).
- **Forwards:** no APEX feature. **EXCLUDE** (no chart data). Their only APEX relevance is carry arithmetic (§1).

### K. Sources
- Doc 23; doc 02.
- Textbook carry and parity relations [unverified].
- `math_checks_instruments.py` (ii).

---

## 3. Spot FX

### A. Concept
Spot FX is the exchange of two currencies for settlement typically two business days later, traded OTC in a dealer
network 24 hours a day, 5 days a week [doc 24 §1, §4].

### B-H. Covered in doc 24
- Quote conventions: base and quote, pips and pipettes, JPY pairs, and the inversion of FX futures (doc 24 §2).
- Rollover and swap points (doc 24 §3).
- The 24/5 week and the 17:00 New York FX day (doc 24 §4).
- **No central volume:** TradingView FX "volume" is a broker or venue activity count (doc 24 §5).
- Measured feed quirks (doc 24 §6).
- From K6's venue perspective (doc 02 §1): FX is the clearest **OTC** case. There is no single tape, so "the price" is one
  liquidity provider's or aggregator's stream, and two vendors' FX bars legitimately differ.

### I. Validation
Doc 24 §12.

### J. APEX integration
As doc 24 §10: venue label, activity-count volume (M10 down-weight), FX-day session template. **INCLUDE-CORE.**

### K. Sources
Doc 24.

---

## 4. Equities, ETFs (including leveraged ETFs), dividends and corporate actions

### A. Concept
- **Equities:** shares of companies, traded on fragmented venues with opening and closing auctions (doc 02 §1, §3;
  doc 26).
- **ETFs:** fund shares traded like stocks. Their supply expands and contracts through **creation and redemption** by
  authorised participants (APs), which ties the price to the fund's net asset value (NAV).
- **Leveraged and inverse ETFs:** reset to a multiple L of the index's **daily** return.

### B. Foundation
- **SEC investor bulletin on ETFs** [official, search-summary]:
  - typically only authorised participants purchase and redeem shares directly with the fund, "in-kind" for creation
    units;
  - when an AP sees the ETF trading at a premium or discount to its estimated NAV, it may create or redeem, which pulls
    the price back toward NAV;
  - investors can pay more or less than the underlying value (premium or discount to NAV).
- Doc 26 §8 covers NAV, creation and redemption, distributions, and leveraged and commodity ETFs.
- Doc 26 §4 covers corporate actions and Pine's `adjustment.*`, `request.splits()` and `request.dividends()` [docs].
- Doc 26 §1 covers T+1 settlement and tick rules [official there].

### C. Mechanism
- **Arbitrage bounds.** The AP mechanism keeps an ETF's price near NAV, within the cost of creating and redeeming plus
  hedging the basket. The ETF price is therefore a *derivative* of the basket's prices and of their discovery (doc 04).
- **Leveraged ETFs** rebalance daily to keep exposure at L × NAV. Over several days their return is path-dependent: it
  loses to volatility even if the index ends flat.
- **Dividends.**
  - On the ex-date the share price falls by about the dividend [unverified textbook magnitude].
  - Dividend-adjusted history is rewritten each time (doc 26 §4).
  - For index futures, expected dividends enter q in the carry (§1 D).

### D. Mathematics [derived; `math_checks_instruments.py` (i)]
- **Leveraged-ETF path dependence.** A daily-reset LETF has value multiplier Π_t (1 + L·r_t). To second order:
  - ln(1 + L r) ≈ L r − L² r²/2;
  - ln(1 + r) ≈ r − r²/2;
  - so **ln(LETF_T/LETF_0) ≈ L·ln(I_T/I_0) − ½·L(L − 1)·Σ_t r_t²**.
- The decay term −½L(L−1)Σr² is ≤ 0 for every L ≥ 1 and every L ≤ 0: 2× and −1× both lose Σr², 3× and −2× both lose
  3Σr².
- **Check.** Three simulated years at about 19% annual volatility, Σr² = 0.108:

| L | Exact LETF log return | Second-order formula | Naive L × index |
|---|---|---|---|
| 2 | 1.2417 | 1.2409 | 1.3491 |
| 3 | 1.7020 | 1.6992 | 2.0236 |
| −1 | −0.7827 | −0.7827 | −0.6745 |
| −2 | −1.6746 | −1.6735 | −1.3491 |

- So **a leveraged ETF's chart levels are not a leveraged copy of the index's levels.** Liquidity targets (prior highs and
  lows) on an LETF chart differ from the index's by a volatility-dependent drift.

### E. Data
- No local stock or ETF intraday data (doc 26, "The data reality").
- Synthetic checks of split and dividend adjustment: [K4-T17] in doc 26 §4. The share of pre-split prices on the $0.01
  grid falls to 0.503 after back-adjustment.

### F. Implementation
- `syminfo.type` ∈ {"stock", "fund", "dr", "index", …} [docs, doc 26 §1].
- Adjustment awareness via `request.splits()` and `request.dividends()` [docs, doc 26 §4].
- For LETFs, no special computation. APEX analyses the LETF's own chart as a separate instrument, and its levels are
  never mapped onto the index.

### G. Reliability
Rules: official. LETF identity: exact to second order (derived and verified).

### H. Failure
- Mapping LETF or ETF levels onto the index (or the reverse).
- Treating an ETF's volume as the underlying's.
- Stale adjusted levels after a new dividend or split (doc 26 §4).

### I. Validation
Doc 26 §14 (no equity intraday data: equities cannot be validated locally).

### J. APEX integration
- **M01/M02:** adjustment-state awareness; levels recomputed from the chart's own series. **INCLUDE-CORE** (doc 26).
- **Cross-mapping levels between an ETF or LETF and its index.** **EXCLUDE** [derived].

### K. Sources
- SEC investor bulletin, *Exchange-Traded Funds (ETFs)* (sec.gov / investor.gov) [official, search-summary].
- Doc 26 §1, §4, §8.
- `math_checks_instruments.py` (i).

---

## 5. Options

### A. Concept
- An option gives the right, not the obligation, to buy (call) or sell (put) an underlying at a strike K by or at an
  expiry T, in exchange for a premium.
- Options are traded on exchanges (equity, index and futures options) and OTC.
- Their price depends on the underlying price, time, volatility, rates and dividends.

### B. Foundation
- Black-Scholes(-Merton) pricing and put-call parity are textbook material [unverified here; the identities below are
  verified numerically].
- **Exercise style.** US single-stock options are American-style; SPX options are European and cash-settled [unverified
  here].
- **Options data in APEX:** none. Pine has no option-chain or Greeks API; `syminfo.type` lists "option" as a value [docs,
  doc 26 §9].
- **Positioning lore:**
  - Pinning at expiry: S&P futures pinned on serial option expiries in 1992-2009 [peer-reviewed, via study].
  - Dealer gamma (GEX): a practitioner construct that **assumes** dealer sides [study, non-final].
  - Max pain is folklore [study, non-final]. The project's test results on these are in §15.

### C. Mechanism
- **Non-linearity.**
  - Option value is convex in the underlying.
  - **Delta** is the first derivative: how much underlying hedges one option.
  - **Gamma** is the second derivative: how fast that hedge changes.
- **Hedging flows.** A delta-hedged option position trades the underlying as price moves:
  - a hedger who is **short gamma** buys rallies and sells dips;
  - a hedger who is **long gamma** does the reverse.
  - The aggregate sign depends on who holds which side. That is **not public** (§13 row "options dealers").
- **Expiry clock.** Gamma rises toward expiry for at-the-money strikes and collapses after it. Daily-expiry (0DTE)
  options never appear in end-of-day open interest [study, non-final].

### D. Mathematics [derived; `math_checks_resume.py` (f)]
- **Put-call parity (European):** C − P = S·e^{−qT} − K·e^{−rT}.
  - Check with S = 100, K = 95, r = 4%, q = 1.3%, T = 0.5, σ = 20%: both sides agree to ≥ 7 digits.
- **BS gamma:** Γ = e^{−qT}·φ(d₁)/(S·σ·√T), with d₁ = [ln(S/K) + (r − q + σ²/2)T]/(σ√T).
  - Check: the closed form and the finite difference (h = 0.01) agree to ≥ 7 digits.
- **Dollar gamma per 1% move:** Γ·S²·0.01 per unit of underlying. This is the building block of every "GEX" number.
  - Classic GEX sums sign_i·Γ_i·OI_i·M·S²·0.01 over strikes, with sign_i **assumed** (+ for calls, − for puts in the
    naive version) [study, non-final]. The assumption is the weak link: open interest does not say who is long.
- **Dimension check:** Γ is in 1/price, and Γ·S²·0.01 is in price units per unit of underlying. Times the multiplier M
  it is money per 1% move.

### E. Data
None locally. Project results from the positioning study are in §15:
- GEX predicts range, not direction;
- max pain has no value;
- monthly-OPEX Fridays have a 6-8% smaller range, which is not significant [study, non-final].

### F. Implementation
- **Pine v6:** options data cannot be requested.
- Any options-derived level (call wall, put wall, zero gamma, max pain) can only be **pasted** by the user. It is
  date-stamped and expires.
- The positioning study proposes grading such levels in a shadow ledger before they may affect anything [study,
  non-final].

### G. Reliability
Identities: exact. Positioning interpretations: L4 at best (the sign assumption), L5 when they claim intent.

### H. Failure
- Reading open interest as directional conviction.
- Assuming dealer sides.
- Using end-of-day GEX intraday on 0DTE-heavy days.
- Treating "max pain" as a target.

### I. Validation
- **K4-EQ-X09 (pinning).** Doc 26 §9. NOT RUN (no OI data).
- **X1P-2.** The shadow ledger for pasted levels [study, non-final].

### J. APEX integration
- **Options-derived levels in scoring: EXCLUDE** (doc 26 §9). Agrees with the positioning study's default.
- **A pasted gamma-regime token as a volatility-state input to M09/M16:** **RESEARCH-ONLY**. Range evidence only; never
  direction [study, non-final].

### K. Sources
- Textbook BS and parity [unverified].
- Doc 26 §9.
- Study `dev-notes/study/x1_positioning.md` §1.1-§1.6 [study, non-final].
- `math_checks_resume.py` (f).

---

## 6. Fixed income: bonds, yields, Treasury futures and short-rate futures

### A. Concept
- A **bond** pays coupons and principal; its price and yield move inversely.
- **Treasury futures** are deliverable into a basket of government bonds.
- **Short-rate futures** (such as SOFR futures) are quoted as 100 minus an interest rate [unverified convention here].
- Charts may show a **price** (the bond or the future) or a **yield** (a rate series). These move in **opposite**
  directions.

### B. Foundation
- **CME Treasury futures** [official, search-summary of CME pages "Understanding Treasury Futures" and "Calculating U.S.
  Treasury Futures Conversion Factors"]:
  - "conversion factor" invoicing, relative to a **6% notional coupon**;
  - the invoice price is the futures settlement × conversion factor + accrued interest;
  - the deliverable security that is cheapest to deliver (CTD) can switch as yields move;
  - "if all conversion factors were set to 1, then the security with the lowest issued coupon would always be the cheapest
    to deliver".
- **Matching.** CME lists SOFR futures as the Allocation (pro-rata) case [official, opened; doc 02 §2].
- **Bond mathematics** (price, duration, DV01): textbook [unverified]. Verified numerically below.

### C. Mechanism
- **Price-yield inversion.** A bond's (or a bond future's) chart rises when yields fall. A yield chart (e.g. a 10-year
  yield symbol) rises when bond prices fall.
- APEX's liquidity logic is direction-agnostic, so this does not break it. But any **label** saying "bullish" must state
  which quantity it refers to.
- **Treasury futures track the CTD.** The future behaves like the CTD bond divided by its conversion factor, plus carry. A
  CTD switch changes the future's duration, i.e. its volatility per yield move.
- **Short-rate futures** (100 − rate) move little on most days and jump on policy repricing. Their tick grid is coarse
  relative to daily ranges [unverified here; not in local data].

### D. Mathematics [derived; `math_checks_resume.py` (f), `math_checks_instruments.py` (vi)]
- **Price.** P(y) = Σ_i CF_i/(1 + y/2)^{2t_i}.
  - Check: a 10-year 4% semi-annual bond at a 4.5% yield prices at **96.009**.
- **Duration.**
  - Modified duration D_mod = D_Mac/(1 + y/2) = **8.115**.
  - DV01 = D_mod·P·10⁻⁴ = **0.0779** per 100 nominal. A ±1 bp bump gives the same to ≥ 7 digits.
- **Conversion factor (approximation).** CF ≈ the price per 1 of par at a 6% yield (semi-annual).
  - Results: CF = 1.000 for a 6% coupon; 0.851 for a 4% 10-year; 0.769 for a 4% 20-year; 1.149 for an 8% 10-year.
  - CF > 1 iff the coupon > 6%.
  - CME's exact formula rounds maturities to whole months or quarters. That rounding is not implemented here.
- **Short-rate future.** Price = 100 − R. So ΔPrice = −ΔR, and one basis point of rate is 0.01 price points.
- **Dimension check:** DV01 is in price per basis point. D_mod is in years. CF is dimensionless.

### E. Data
No bond, yield or rates-futures data are used in K6. Doc 23 lists the Z-root rates futures in the loader inventory; its
tick atlas covers them [K4-T1].

### F. Implementation
- **Pine v6:** `syminfo.type` distinguishes futures from indices and economic series [docs]. Whether a symbol quotes a
  yield cannot be read reliably from metadata [unverified] → M02 needs a **quote-type override** input: price, yield,
  rate, or 100 − rate.
- **Offline:** none.

### G. Reliability
Identities: exact. The CF approximation: correct definitionally, not to CME rounding.

### H. Failure
- Mixing yield and price series in intermarket comparisons without inverting one.
- Treating a CTD switch as a structural break in price action.
- Fixed point tolerances on 100 − rate futures (coarse grid).

### I. Validation
- **IN-X02.** On the 10-year Treasury future and the 10-year yield, compare 1m returns: the sign correlation must be
  negative (< −0.8).
  - This checks M02's quote-type flag on real data.
  - **NOT RUN** (no data).

### J. APEX integration
- **M02: quote-type flag** (price / yield / rate / 100 − rate) with an inverted-direction label. **INCLUDE-CORE**, L3.
- **M14:** any intermarket use of a yield and a price series must apply the inversion. **INCLUDE-CORE** (rule).

### K. Sources
- CME Group, "Understanding Treasury Futures"; "Calculating U.S. Treasury Futures Conversion Factors"; "Navigating Higher
  Yields: The Role of Treasury Futures…" (2023) [official, search-summary].
- CME Globex matching algorithms [official, opened; doc 02 §2].
- `math_checks_resume.py` (f); `math_checks_instruments.py` (vi).

---

## 7. Commodities

### A. Concept
Physical goods traded mainly through futures (energy, metals, agriculture, livestock), plus OTC spot for precious metals
(XAU, XAG) [doc 25 §1-§2].

### B-H. Covered in doc 25
- Storage and convenience yield, contango and backwardation, and roll yield (doc 25 §3).
- Delivery months and corrupted vendor files (doc 25 §4).
- The zero-crossing problem for log returns on spreads and negative prices (doc 25 §5).
- Split sessions and scheduled supply reports (doc 25 §6-§7).
- K6 adds: GC 1m in this vendor has about **20% missing minutes** (vendor holes, not market closure), and CL ETH 2.0%
  [K6-EM-T3(b), doc 02 §4 E].

### I. Validation
Doc 25 §14 (pre-registered Phase-6 experiments) and the I slots of doc 25 §1-§10.

### J. APEX integration
As doc 25. Carry-type "storage/convenience" in the M02 descriptor (§11). **INCLUDE-CORE.**

### K. Sources
Doc 25; doc 02 §4.

---

## 8. Cryptocurrency spot and perpetual futures

### A. Concept
- **Crypto spot:** trades 24/7 on many independent venues, with no consolidated tape and often no official close.
- **Perpetual futures:** have no expiry. A **funding** payment between longs and shorts keeps them near a spot index.

### B-H. Covered in doc 27
- Venue fragmentation (doc 27 §1).
- The funding formula, premium index, mark price and leverage (doc 27 §2) [official exchange documentation there].
- The CME bitcoin and micro-bitcoin contracts and their basis (doc 27 §3).
- The "CME gap" test (doc 27 §4).
- The 24/7 clock (doc 27 §5).
- K6 adds:
  - **MBT vs Bitstamp spot at 1m.** The thin micro future error-corrects toward spot (OOS R² over own lags +0.0166) more
    than spot toward it (+0.0053). Its Epps-implied staleness is 4.3 s, against 0.9 s for ES/NQ [K6-PD-T1/T5, doc 04 §5].
  - **MBT has 12.6% missing ETH minutes** [K6-EM-T3(b)]. A 60-bar window on MBT is not 60 minutes.

### D. Mathematics (addition)
Funding carry is 10.95% simple and 11.57% compounded per year at the default 0.01% per 8 h (§1 D).

### I. Validation
Doc 27 §13 (pre-registered Phase-6 experiments) and the I slots of doc 27 §1-§9.

### J. APEX integration
As doc 27:
- the funding cost input to M22: **INCLUDE-OPTIONAL** (history: M22 is not built under ARCH R-106);
- the funding state as a ledger covariate: **RESEARCH-ONLY**;
- funding as a directional signal: **EXCLUDE** until X03 passes;
- K6 adds: lead features between crypto futures and spot: **RESEARCH-ONLY** (doc 04 §5).

### K. Sources
Doc 27; doc 04 §5.

---

## 9. Swaps

### A. Concept
A swap exchanges two streams of cash flows.
- **Interest-rate swaps (IRS):** fixed for floating.
- **Total-return swaps (TRS):** the total return of an asset for a financing leg.
- **FX swaps:** spot plus a reversing forward (doc 24 §3).
- Also credit-default swaps.
Swaps are OTC: bilateral or centrally cleared, not exchange-traded [unverified textbook].

### B. Foundation
- Swap pricing is textbook [unverified]. The par-rate identity is verified below.
- US swap-dealer positions in *futures* are visible in aggregate in the CFTC Disaggregated report's "Swap Dealers"
  category, and in the TFF "Dealer/Intermediary" category [official, opened; §13].

### C. Mechanism
- **Hedging links to exchanges.** A dealer who pays fixed on an IRS, or pays an equity return on a TRS, typically hedges
  in futures or the cash market [unverified market practice]. Part of what appears on an exchange tape is therefore the
  hedge of an OTC position, and that position is invisible.
- **Hidden economic exposure.** A participant can hold economic exposure through a TRS without owning the asset. Neither
  exchange volume nor the futures COT report shows the end-holder.

### D. Mathematics [derived; `math_checks_instruments.py` (v)]
- **Par swap rate.**
  - With discount factors DF_i and accrual fractions τ_i, the fixed leg's PV per unit notional is s·Σ τ_i·DF_i.
  - A floating leg reset at market is worth 1 − DF_n.
  - Hence **s = (1 − DF_n)/Σ τ_i·DF_i**.
  - Check: a flat 4% semi-annual curve returns s = 4.0000%.
- **Dimension check:** s is a rate. Σ τ·DF is in years.

### E. Data
None. Swaps are not charted as tradable prices on TradingView. Swap *rates* may appear as reference series
[unverified].

### F. Implementation
None in Pine beyond reading a swap-rate series as an ordinary rate (quote-type "rate", §6).

### G-H. Reliability and failure
- Exposure through swaps is fundamentally unobservable from public price data.
- Any narrative that "swap dealers are hedging X here" is L5.

### I. Validation
None possible with project data.

### J. APEX integration
- **Swap-based features: EXCLUDE** (no data).
- A swap-rate series used as context only, via the M02 quote-type "rate": **INCLUDE-OPTIONAL** (M14).

### K. Sources
- Textbook [unverified].
- CFTC COT page and TFF notes [official, opened / excerpt].
- `math_checks_instruments.py` (v).

---

## 10. Contracts for difference (CFDs)

### A. Concept
- A CFD is an OTC contract between a client and a provider that pays the difference in an underlying's price between
  opening and closing.
- There is no ownership of the underlying. Positions are leveraged, and an overnight financing charge accrues.
- The provider sets the quoted price (usually derived from the underlying's futures or cash market), the trading hours and
  the reported "volume".

### B. Foundation
- **ESMA product-intervention measures for CFDs sold to retail clients** [official, excerpt]:
  - **leverage limits on opening a position**, from 30:1 down to 2:1 depending on the underlying. The endpoints are from
    the excerpt; the per-class mapping is [unverified here];
  - a **margin close-out rule** per account, at 50% of the initial margin required;
  - **negative balance protection** per account, so retail losses cannot exceed account funds;
  - a standardised risk warning. ESMA cites data from several EU jurisdictions showing that **74-89% of retail investor
    accounts typically lose money** on CFDs;
  - ESMA's impact assessment notes that typical overnight financing fees are **1-2 percentage points above the prime
    rate**. R10 could not find this figure in the ESMA excerpts it searched, so it is **[unverified by R10]**. The
    74-89% figure *was* confirmed in ESMA's 2018 press release excerpt.

### C. Mechanism
- **Price.** The provider streams a price (often futures-derived for index CFDs). It may trade nearly 24 h even when the
  cash index is closed. Index CFDs therefore behave like the future, not like the cash index (doc 26 §5 H [unverified
  naming]).
- **Volume.** Provider-specific, often a tick count. It is not market volume (doc 02 §6).
- **Gapping.** When the underlying gaps, a leveraged CFD can lose more than its margin before close-out. That is why
  negative balance protection exists [official, excerpt: ESMA's discussion of gapping].

### D. Mathematics [derived; `math_checks_instruments.py` (iv)]
- **Close-out move.** At leverage L, the 50% margin close-out triggers after an adverse move of 0.5/L:
  - 30:1 → 1.67%;
  - 20:1 → 2.5%;
  - 10:1 → 5%;
  - 2:1 → 25%.
- **Financing.**
  - Per night: N·(benchmark + markup)/365. With a markup of 1-2 points above prime (the ESMA figure as cited above, unverified by R10), the markup alone
    costs N·0.01-0.02/365 per night.
  - That is about 0.27-0.55 bp of notional per night. Over a 20-day hold it is 5-11 bp of notional, before the benchmark
    rate itself [derived arithmetic].

### E. Data
No CFD data in the project.

### F. Implementation
- **Pine v6:** CFD symbols *may* present as `syminfo.type` "cfd". The docs mirror is inconsistent (R10 check):
  - the user-manual page `concepts/chart_information.md` lists "cfd";
  - the reference entry `reference/syminfo.md` does not. Its list is stock, fund, dr, right, bond, warrant,
    structured, index, forex, futures, spread, economic, fundamental, crypto, spot, swap, option, commodity.
  - So M02 must not rely on "cfd". It needs a user override for the class, and a default branch for unknown values.
- M02 must classify a CFD as "provider price, provider session, provider volume".

### G. Reliability
Rules: official (EU). Price and volume semantics: provider-specific, so low comparability across providers.

### H. Failure
- Applying the cash-index profile to an index CFD.
- Treating provider tick counts as volume.
- Assuming exchange holiday calendars.
- Comparing levels across providers. Each provider's price is its own.

### I. Validation
- **IN-X03.** For two providers' CFDs on the same index, compare 1m closes with the index future.
  - Prediction: CFD-future correlation ≥ 0.99 at 5m.
  - Prediction: daily highs and lows differ between providers by ≥ 1 tick on ≥ 20% of days.
  - **NOT RUN** (no data).

### J. APEX integration
- **M02/M10: CFD class flag** (provider price, session and volume; volume weight down to activity-count level).
  **INCLUDE-CORE**, L3.
- **M22: financing cost input for multi-day holds.** **INCLUDE-OPTIONAL.**

### K. Sources
- ESMA, product intervention measures on CFDs and binary options for retail clients (agreed 2018), including the impact
  assessment [official, excerpt].
- Doc 26 §5; doc 02 §6.
- `math_checks_instruments.py` (iv).

---

## 11. The M02 instrument descriptor (the instrument-agnostic foundation)

| Field | Values | Source in Pine | Why APEX needs it | Level |
|---|---|---|---|---|
| `class` | futures, forward*, spot FX, stock, ETF, LETF, cash index, option*, bond/yield, short-rate future, commodity spot, crypto spot, perpetual, swap rate, CFD | `syminfo.type` + user override (* = not chartable as such) | Selects the profiles below | L3 |
| `quote_type` | price, yield, rate, 100 − rate, computed index | user override (metadata unreliable) | Direction labels; intermarket inversion (§6) | L3 |
| `grid` | `tk`, `pv`, currency | `syminfo.mintick`, `syminfo.pointvalue`, `syminfo.currency` | Tick floor, G = ATR/tk, money (§1) | L3 |
| `session` | Globex 23/5 + halt; exchange RTH with auctions; 24/5 FX day; 24/7; provider (CFD) | `syminfo.session`, `syminfo.timezone`, IANA templates (doc 23 §8) | Clock windows, gaps, missing bars (doc 02 §3-§4) | L3 |
| `volume_type` | contracts, shares, base units, tick count, none | class + user override; `syminfo.volumetype` only where populated (the docs say mostly crypto; "n/a" is common and does not mean "none") | M10 weights (doc 02 §6) | L3 |
| `expiry` | dated, continuous (rolls), none, perpetual (funding) | `syminfo.current_contract`, `syminfo.expiration_date` | Roll handler, expiry notices (doc 23 §5) | L3 |
| `carry` | none, interest-dividend, storage-convenience, swap points, funding, CFD financing | class | Roll-step sign, cost inputs (§1) | L3 |
| `open_type` | auction, continuous re-open, computed (stale) | class | Auction-open tag (M11); computed-open label on cash indices (doc 04 §4) | L3 |
| `adjustment` | none, splits, dividends, back-adjusted, ratio-adjusted | `ticker.modify`, `adjustment.*` | Level validity (doc 26 §4; doc 23 §5) | L3 |

A descriptor value the platform does not expose is an **input with a conservative default**, never a guess presented as a
fact (spec Part XXVII). The default for an unknown `quote_type` is "price".

---

# PART B — PARTICIPANTS

## 12. Observable versus inferable: the framework

### A. Concept
For each participant group, two questions:
1. What is **observable**: public data that record the group's activity, with their frequency and lag.
2. What can only be **inferred**: a model (L4) or a hypothesis (L5) about identity, side or intent.

### B. Foundation
- **CFTC Commitments of Traders** [official, opened: cftc.gov COT page]:
  - Breaks down each **Tuesday's** open interest for futures and options markets in which 20 or more traders hold
    positions at or above the CFTC's reporting levels.
  - **Published Friday 15:30 ET** of the same week. Holidays can delay it.
  - Classification is "based on the **predominant business purpose self-reported** by traders on the CFTC Form 40 and is
    subject to review by CFTC staff for reasonableness".
  - "CFTC staff **does not know specific reasons for traders' positions** and hence this information does not factor in
    determining trader classifications". Example given: a producer/merchant's positions in a commodity count in that
    category "regardless of whether the position is for hedging".
  - **Four reports:**
    - **Legacy:** commercial and non-commercial; data from 1986-01-15.
    - **Supplemental:** 13 agricultural contracts, adding index traders.
    - **Disaggregated:** Producer/Merchant/Processor/User, Swap Dealers, Managed Money, Other Reportables.
    - **Traders in Financial Futures (TFF):** Dealer/Intermediary, Asset Manager/Institutional, Leveraged Funds, Other
      Reportables.
    - Disaggregated and TFF data start 2006-06-13.
  - Historical data are **not** revised once published.
  - Form 40 has no box for "Managed Money". A large trader can declare itself a "Hedge Fund" or "Managed Accounts and
    Commodity Pools".
- **TFF explanatory notes** [official, excerpt]:
  - **Dealer/Intermediary** includes large banks (US and non-US) and dealers in securities, swaps and other derivatives.
  - **Asset Manager/Institutional** includes pension funds, endowments, insurance companies, mutual funds and
    portfolio/investment managers whose clients are predominantly institutional.
  - **Leveraged Funds** are typically hedge funds and various money managers, including registered CTAs and CPOs and
    unregistered funds identified by the CFTC. They may engage in proprietary futures trading and trading on behalf of
    speculative clients.
- **Regulator audit trail (not public).** Kirilenko, Kyle, Samadi and Tuzun used CFTC account-level E-mini data (May 3-6,
  2010). They classified accounts **by trading behaviour** (volume and how the account's inventory evolves through the
  day), not by declared identity [peer-reviewed, *Journal of Finance* 2017, abstract; 2010 draft, full-text excerpt. The
  exact classification thresholds were not re-read here]. On May 6, 2010 (their Panel B):

| Category (behaviour-defined) | # accounts | % of volume | Volume-weighted aggressiveness |
|---|---|---|---|
| High-frequency traders | 16 | 28.57% | 45.53% |
| Intermediaries | 179 | 9.00% | 43.55% |
| Fundamental buyers | 1,263 | 12.01% | 61.08% |
| Fundamental sellers | 1,276 | 10.04% | 65.68% |
| Opportunistic traders | 5,808 | 40.13% | 60.28% |
| Small traders | 6,880 | 0.25% | 63.53% |

  Even with full account data, the regulator's researchers describe *behaviour* (how aggressively, how long, how much),
  not *intent*.

### C. Mechanism
- **OHLCV aggregates every participant's trades into four prices and one number.** There is no account, side, order type
  or identity (doc 02 §2 E). Participant information can enter APEX only from **external, lagged, aggregated** sources
  (COT, filings, exchange statistics), and only as context.
- **Category ≠ intent.** A "commercial" can speculate. A "leveraged fund" can hedge. A dealer's futures position can be
  the hedge of an invisible swap (§9).

### D. Mathematics
- **Lag alignment (no lookahead).** A COT value for Tuesday t₀ becomes usable only at **Friday t₀ + 3 days, 15:30 ET**. Any
  backtest must stamp it at release time, not at t₀. Holidays shift the release.
- **The usual COT index** (Williams form) is (net − min_N)/(max_N − min_N) over N weeks; N = 156 is typical [study,
  non-final]. It is a rank and dimensionless.

### E. Data
- COT null [study, non-final]: §15.
- No COT data inside K6.

### F. Implementation
- **Pine v6:** the official COT library builds tickers of the form `COT{,2,3}:<code>_<F|FO>_<metric>…` [study,
  non-final].
- **How TradingView timestamps a weekly COT value (Tuesday vs Friday) was not verified** → open issue. Until verified,
  any Pine use must shift values to the Friday release (`request.security` with a one-week lag as a conservative bound).

### G. Reliability
- The category data are official and accurate as *aggregates of self-classification*.
- They are weekly, lagged, and silent on intent.

### H. Failure
- **Lookahead:** using Tuesday-stamped values before Friday.
- **Category as intent:** reading "commercials are smart money" as fact. It is L5 lore.
- **Netting:** ignoring that the trader counts across categories do not sum (CFTC FAQ on spreading).

### I. Validation
- **PT-X01.** Verify TradingView's COT timestamps against the CFTC release calendar for 10 weeks, including a holiday week.
  **NOT RUN.**

### J. APEX integration
- **Participant categories as display-only context, lag-aligned to release time:** INCLUDE-OPTIONAL (M26 Debug, M25
  display).
- **In scoring: EXCLUDE.**

### K. Sources
- CFTC, *Commitments of Traders* main page and FAQ (cftc.gov/MarketReports/CommitmentsofTraders) [official, opened].
- CFTC, *Traders in Financial Futures: Explanatory Notes* [official, excerpt].
- Kirilenko, A., Kyle, A., Samadi, M., and Tuzun, T. (2017). The Flash Crash: high-frequency trading in an electronic
  market. *Journal of Finance* [peer-reviewed, abstract]; NBER/SSRN 2010 draft [excerpt, Panel B table].

---

## 13. The 16 participant groups: role, public footprint, and what is only inferable

Role descriptions are definitional. Where a claim about typical behaviour is made, it is labelled. **None of the
"inferable" column may be presented by APEX as an observed fact.**

| Group (spec §2.2) | Role (definition) | Public, observable footprint (source; frequency; lag) | Only inferable (L4/L5) | APEX treatment |
|---|---|---|---|---|
| Retail traders | Individuals trading own accounts | Futures: CFTC **Nonreportable** positions (below reporting levels; weekly; 3-day lag). Retail CFD loss rates (ESMA: 74-89% of accounts) [official]. Micro-contract volume share [K6-PA-T1], which is not retail-specific | That a given bar, level or volume spike is "retail"; that micros are retail flow (L5) | No feature. PA-T1 pattern documented, not used |
| Market makers | Firms quoting both sides continuously, often under exchange programmes (LMM, doc 02 §2) | Programme existence and rules (exchange pages) [official]. In the regulator taxonomy: "Intermediaries" (behaviour-defined; not public) | Their inventory, quotes, or "where they will push price" (L5) | No feature |
| Liquidity providers | Anyone resting limit orders. Includes market makers, HFTs and passive institutions | Nothing in OHLCV (no book, no side; doc 02 §2 E) | Location of resting liquidity (L5 from OHLCV; atlas 02 for book data) | Liquidity *candidates* are price levels (M04) with L2 definitions, never claimed resting orders |
| High-frequency trading firms | Automated, short-horizon trading | Regulator studies only. HFT trade direction predicts price changes over **seconds** and follows permanent changes; HFT liquidity-supplying orders are adversely selected (Brogaard, Hendershott and Riordan 2014) [peer-reviewed, abstract]. 16 accounts, 28.6% of E-mini volume on 2010-05-06 (Kirilenko et al.) | Any minute-scale "HFT footprint" in bars (L5). Their horizon is below the bar | No feature (doc 04 §3: no lead ≥ 1m) |
| Proprietary trading firms | Trade own capital, from HFT to discretionary | TFF "Leveraged Funds" may include proprietary futures trading [official, excerpt] | Which flows are prop (L5) | No feature |
| Hedge funds | Pooled vehicles with flexible mandates and leverage | TFF Leveraged Funds; Disaggregated Managed Money (self-declared "Hedge Fund" on Form 40) [official]. Equity holdings filings (quarterly, lagged) [unverified details] | Positions intraday; strategy; intent (L5) | No feature |
| Asset managers | Manage portfolios for clients | TFF Asset Manager/Institutional [official]. ETF creations and redemptions (daily shares outstanding) [unverified availability] | Rebalancing timing or size on a given day (L4/L5) | No feature |
| Pension funds | Long-horizon liability-driven investors | Inside TFF Asset Manager/Institutional [official] | Rebalancing flows (L5) | No feature |
| Banks | Dealers in securities, swaps and other derivatives; lenders | TFF Dealer/Intermediary; Disaggregated Swap Dealers [official] | Hedge vs proprietary purpose (CFTC itself does not know reasons) | No feature |
| Central banks | Monetary policy and FX reserves | Scheduled policy announcements (L3 events); published policy statements and balance sheets [unverified specifics] | Intervention timing or intent, unless announced (L5) | Event clock only (M12, user-entered); no direction |
| Commercial hedgers | Firms offsetting business price risk in futures | Legacy "Commercial"; Disaggregated Producer/Merchant/Processor/User [official] | That a position *is* a hedge (the CFTC says category ≠ purpose) | No feature (COT null, §15) |
| Commodity producers | Producers of physical goods | Inside Producer/Merchant/Processor/User [official]; supply reports (doc 25 §7) as L3 events | Hedging pressure on a given day (L5) | Event clock (doc 25); no direction |
| Arbitrageurs | Trade price differences between linked instruments | **Indirectly, by the effect:** ES/MES differ by 0 ticks on 59% of minutes [K6]; ES basis residual SD 2.7-5.3 bp [K4-T5]; the ETF price stays near NAV [official, search-summary]; the 1m lead-lag between ES and NQ is absent [K6-PD-T1] | Who the arbitrageurs are and when they act (sub-second; Budish et al. 2015) | Use the **effect** (tight linkage) as an L2 fact. No actor claim |
| Long-term investors | Buy-and-hold owners | Fund flows and holdings filings (lagged) [unverified details] | Daily activity (L5) | No feature |
| Systematic trend followers (CTAs) | Rules-based futures funds, many following time-series momentum | Inside Leveraged Funds / Managed Money [official]. The time-series momentum premium is documented across futures (Moskowitz, Ooi and Pedersen 2012) [peer-reviewed, via study] | Their current aggregate position, estimated by replicating trend rules (L4 model); "CTA selling now" (L5) | Momentum is measured directly from price (M08); no CTA-position claims |
| Options dealers | Market makers in options who delta-hedge | Option open interest by strike (exchange data, not in Pine) | **Dealer side and net gamma**: assumed, not observed (classic GEX sign assumption) [study, non-final] | Pasted gamma regime: RESEARCH-ONLY volatility state (§5); never direction |

**Cross-cutting conclusion.**
- For every group, the only observables are (a) weekly, lagged aggregate categories (COT); (b) regulatory or exchange
  rules; and (c) the *effects* of group activity on prices (linkage, variance timing).
- None of these identify **who** traded a given bar or **why**. APEX therefore treats participant attributions as L5 and
  keeps them out of scoring.

### A-K for the catalogue as a whole
- **A. Concept.** As above.
- **B. Foundation.** CFTC COT and TFF [official]; Kirilenko et al. [peer-reviewed]; Brogaard et al. [peer-reviewed];
  Menkveld (2013), "High frequency trading and the new market makers", *Journal of Financial Markets* 16(4), 712-740
  [peer-reviewed, bibliographic]; ESMA [official]; Budish et al. [peer-reviewed, doc 04].
- **C. Mechanism.** Each participant's orders enter the same continuous auction (doc 02 §2). The bar records the net
  price outcome and the gross volume only.
- **D. Mathematics.** None beyond lag alignment (§12 D). The aggressiveness ratio in the regulator study is the share of a
  category's volume that was executed against resting orders [peer-reviewed, excerpt].
- **E. Data.** §14-§16.
- **F. Implementation.** No participant variable in Pine except an optional lag-aligned COT series (§12 F).
- **G. Reliability.** Categories are accurate aggregates of self-classification; intent is unknowable.
- **H. Failure.** Narrative attribution ("smart money", "retail trapped", "dealers pinned it") presented as fact.
- **I. Validation.** PT-X01-PT-X03 (§18).
- **J. APEX integration.** §17.
- **K. Sources.** §19.

---

## 14. Who trades the micro contracts, and when? [K6-PA-T1]

### A. Concept
- Micro E-minis (MES, MNQ) have one-tenth the multiplier of E-minis. They are commonly described as aimed at smaller
  accounts [unverified marketing claim].
- If micros were mostly retail and retail traded mainly during US hours, the micro share of notional would peak in RTH.
  That was the registered guess.

### B. Foundation
Contract units: doc 23 §2. No literature on intraday micro shares was reviewed.

### C. Mechanism
- The share is a **ratio**. It rises when micro volume rises *or* E-mini volume falls.
- Without account data, who trades either contract is unobservable.

### D. Mathematics
- Notional share s = V_micro·pv_micro / (V_micro·pv_micro + V_mini·pv_mini), per half-hour slot. pv = 5 and 50 for MES and
  ES; 2 and 20 for MNQ and NQ. Prices cancel because both contracts trade the same index.
- With a contracts ratio c = V_micro/V_mini, s = c/(c + 10).
  - MES/ES c = 0.94 → s = 8.6%.
  - MNQ/NQ c = 3.71 → s = 27.1%.

### E. Data — [K6-PA-T1] (60 days, 2026-01-20 → 04-15; day-block bootstrap)

| Slot (ET) | 18:30 | 22:00 | 00:00 | 04:30 | 08:30 | 09:30 | 12:00 | 15:00 | **15:30** | **16:00** | 16:30 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| MES/ES share | 16.8% | 13.6% | 13.3% | 10.2% | 9.9% | 8.5% | 8.7% | 7.5% | **4.9%** | **4.7%** | 8.1% |
| MNQ/NQ share | 31.4% | 34.6% | 34.1% | 30.0% | 29.1% | 26.1% | 26.8% | 24.5% | **19.0%** | **18.7%** | 23.7% |

- **Prediction P21** (RTH share > Asia share): **FAIL, opposite sign.**
  - MES/ES: RTH 8.2% vs Asia (18:00-03:00) 14.1%. The difference is −0.054 [−0.059, −0.048], and RTH > Asia on 1.7% of days.
  - MNQ/NQ: 26.0% vs 32.0%, difference −0.062 [−0.067, −0.056], RTH > Asia on 0% of days.
- The **minimum** is in the 15:30-16:30 window, around the cash close and the ES settlement (15:59:30-16:00 ET; doc 02
  §3).

### F. Implementation
None. This is a descriptive fact about volume composition.

### G. Reliability
- Clear and stable within the quarter (the CIs are tight).
- One vendor, one quarter.
- The shares are **not decomposed** into "micro up" vs "E-mini down" per slot here [not tested].

### H. Failure
Reading the pattern as "retail trades overnight" or "institutions trade the close". Both are L5. The data say only
that E-mini notional dominates most at the close.

### I. Validation
**PT-X02.** Decompose each slot's share change into micro-volume and E-mini-volume components (log-ratio decomposition),
on TradingView MES/ES/MNQ/NQ 1m for 2023-2026. Prediction: the close minimum is driven by an E-mini volume rise
(> 60% of the log change).

### J. APEX integration
- **Micro share as a "retail" signal: EXCLUDE** (L5 attribution; no link to outcomes tested).
- **M10: volume features compare like with like.** Same contract and same clock slot, so the close's E-mini-dominated
  composition does not distort cross-slot volume z-scores. **INCLUDE-CORE**, consistent with doc 02 §6 J.

### K. Sources
`pa_tests.py` → `out/pa_tests.json`; doc 23 §2.

---

## 15. Public positioning data: COT and options-dealer estimates

### A. Concept
Can aggregate positioning data, the only public participant data, forecast direction or range?

### B. Foundation and data [study, non-final: `dev-notes/study/x1_positioning.md`]
- **COT, E-mini S&P, 2008-2026 (723 weeks).** Neither the speculator nor the hedger COT index predicts which side of the
  prior week's range is taken first. Slopes −0.017 (t −0.3) and +0.073 (t 1.4), non-monotonic.
- **Dealer gamma (GEX), SPX daily 2011-2026 (2,665 days), own test X1P-T1.**
  - Yesterday's GEX rank predicts today's **range** in ATR units, incremental to the VIX-implied σ: t = −10.8, R² 0.192 →
    0.231.
  - Pine-computable proxies (VIX term structure plus VIX-implied σ) recover about 75% of that gain.
  - It changes the upside reach only: P(PDH traded) t = −6.3; P(PDL) t = −0.7.
  - **Not direction.**
- **Max pain:** no value beyond chance. **Monthly OPEX Fridays:** a 6-8% smaller range (t −1.6 and −1.4), not
  significant.
- **Crypto funding** (Binance BTC 1h, 2019-09 → 2025-01, 7,444 races):
  - crowded shorts (negative funding) → buy-side liquidity is run first **+5.2 ± 2.1 pp** above calibrated geometry, with
    the sign holding in both halves;
  - this is the only positioning variable with a directional effect in the project, and it is venue-specific.
- **Literature cited there** (moderate evidence):
  - Baltussen, Da, Lammers and Martens (2021, *JFE* 142(1)): last-30-minute momentum across 60+ futures, attributed to
    short-gamma hedging;
  - Barbon and Buraschi: gamma imbalance and intraday momentum or reversal;
  - Ni et al. (2021): flow-signed gamma.

### C. Mechanism
- Range effects follow from hedging mechanics **if** the sign assumption holds. The range result itself is L2 on vendor
  GEX.
- Direction effects need intent or crowding, which the data do not identify.

### D. Mathematics
- GEX formula: §5 D.
- COT index: §12 D.
- Lag alignment: GEX[t−1] for session t; COT from its Friday release.

### E. Data (K6 addition) — [K6-PA-T2], the intraday-momentum pattern attributed to dealer hedging
- **Pre-registered (Baltussen form).** r_first = previous 16:00 → 15:30; r_last = 15:30 → 16:00.
  - NQL in-sample 2023-24: b = −0.0095 (t −0.93), n = 493.
  - Out of sample 2025: b = −0.0126 (t −0.46), n = 233. OOS sign-hit of sign(r_first) = 0.44.
  - ES 2026: b = +0.008 (t 0.37). NQ 2026: −0.007 (t −0.34).
  - **P22 FAIL.**
  - For completeness: the in-sample *fitted* model, whose slope is negative, had OOS R² +0.003 and forecast sign-hit 0.56.
    The slope is insignificant in both periods, so there is no evidence of either momentum or reversal.
- **Post-hoc (Gao form, not pre-registered).** r_first = previous 16:00 → 10:00.
  - NQL in-sample t −0.56; OOS t −0.94; OOS sign-hit 0.485.
  - ES 2026 t 0.16; NQ 2026 t −0.31.
  - **Null.**
- **R10 roll-day check.** The ES/NQ 2026 series are unadjusted and switch contract at the 2026-03-15 18:00 ET open. That
  day's r_first, measured from the previous 16:00 on the old contract, includes the roll step (178-224 bp).
  - Dropping 2026-03-16 leaves every 2026 row null: ES Baltussen +0.012 (t 0.49), ES Gao +0.010 (t 0.35), NQ Baltussen
    −0.004 (t −0.19), NQ Gao −0.003 (t −0.10).
  - NQL is back-adjusted, so its roll steps are removed. Its additive adjustment scales r_first and r_last alike, which
    leaves b essentially unchanged.

### F. Implementation
- COT and GEX can only enter as lag-aligned external series (COT via its library; GEX pasted).
- No Pine computation of dealer positioning is possible.

### G. Reliability
- The COT null and the GEX range effect come from the positioning study (non-final). Their tests are in
  `dev-notes/study/`.
- The K6 momentum null is pre-registered, but has low power (about 230 OOS days).

### H. Failure
- Using GEX for direction.
- Using COT for timing.
- Using either without release-time alignment.
- Generalising a crypto funding effect from one venue.

### I. Validation
- **PT-X03.** Re-test the Baltussen form on TradingView ES 2010-2026, split at 2018 (≥ 1,500 days per half).
  - Prediction (from the literature): b > 0 in both halves.
  - Our 2023-2026 null makes a pass uncertain.

### J. APEX integration
- **COT in scoring: EXCLUDE.** Display-only (lag-aligned): **INCLUDE-OPTIONAL.**
- **Pasted GEX regime as a range/volatility state (M09/M16): RESEARCH-ONLY** until the shadow ledger grades it. Direction:
  **EXCLUDE.**
- **Intraday momentum (first or last half hour): EXCLUDE** (doc 04 §4).
- **Crypto funding state: RESEARCH-ONLY**, as in doc 27 §2 J.

### K. Sources
- `dev-notes/study/x1_positioning.md` [study, non-final] and its sources.
- [K6-PA-T2], `pa_t2_posthoc_gao.py`.
- Gao, Han, Li and Zhou (2018), *JFE* [peer-reviewed, abstract].

---

## 16. What participant structure *does* imply for an OHLCV indicator (L2/L3 facts only)

| Fact | Level | Source | Implication |
|---|---|---|---|
| Linked contracts are arbitraged to within ~1 tick at 1m | L2 | [K6] ES/MES; [K4-T5] basis | Treat linked series as one price process at ≥ 1m; no lead features (doc 04 §3) |
| The cash open and the close/settlement concentrate activity | L2/L3 | [K6-PD-T3], [K6-PA-T1]; doc 02 §3 | Clock-window features (M12); volume z-scores within slot (M10) |
| Overnight sessions contribute real discovery | L2 | [K6-PD-T3] | Overnight levels are legitimate price-formed levels (M12/M13) |
| Leverage and forced liquidation exist (futures, perps, CFDs) | L3 | Exchange rules; ESMA | Tail moves and gaps happen; abstention near limits (doc 02 §4 J) |
| Who traded, and why | — | Not observable | Never stated by APEX |

---

## 17. APEX integration register (this document)

| Feature / rule | Decision | Module | Evidence level | Basis |
|---|---|---|---|---|
| Instrument descriptor (class, quote type, grid, session, volume type, expiry, carry, open type, adjustment) | INCLUDE-CORE | M02 (feeds M01, M10, M12) | L3 + L2 | §1, §11; docs 23-27 |
| Quote-type flag with direction inversion for yields and 100 − rate futures | INCLUDE-CORE | M02, M14 | L3 | §6 |
| CFD class flag (provider price, session, volume) | INCLUDE-CORE | M02, M10 | L3 | §10 |
| Dimensionless units everywhere (ATR, ticks/ATR); money only in M22 | INCLUDE-CORE | M02, M22 | L2 | §1 D; doc 23 §4 |
| Carry-type flag for roll and funding notices | INCLUDE-OPTIONAL | M01, M22 | L3 | §1, §8 |
| CFD financing and perp funding cost inputs | INCLUDE-OPTIONAL | M22 | L3 + L2 | §8, §10 |
| No cross-mapping of levels between ETF/LETF and index | INCLUDE-CORE (rule) | M04, M17 | L2 [derived] | §4 D |
| Options-derived levels (walls, max pain, zero gamma) in scoring | EXCLUDE | — | L5 / L4 | §5; doc 26 §9 |
| Pasted gamma regime as a volatility state | RESEARCH-ONLY | M09, M16 | L2 (vendor GEX) + L4 | §15 |
| COT categories in scoring | EXCLUDE | — | L2 null | §15 |
| COT as display-only, release-time aligned | INCLUDE-OPTIONAL | M25, M26 | L1 (official data) | §12 |
| Micro-share "retail" signal | EXCLUDE | — | L5 | §14 |
| Within-slot volume normalisation (composition differs by slot) | INCLUDE-CORE | M10 | L2 | §14; doc 02 §6 |
| Any participant-intent label ("smart money", "retail trapped", "dealers pinned") | EXCLUDE | all | L5 | Spec §2.2; §12-§13 |
| Forward- and swap-based features | EXCLUDE | — | no data | §2, §9 |

---

## 18. Phase-6 validation list (pre-registered here; none run)

| ID | Test | Prediction / pass rule | Needs |
|---|---|---|---|
| IN-X01 | Platform descriptor fields vs exchange specifications, 30 symbols | ≥ 95% agreement; disagreements go to the override table | TradingView |
| IN-X02 | Treasury future vs 10-year yield, 1m returns | Sign correlation < −0.8 (quote-type check) | TradingView |
| IN-X03 | Two providers' index CFDs vs the future | corr ≥ 0.99 at 5m; daily H/L differ ≥ 1 tick on ≥ 20% of days | TradingView |
| PT-X01 | TradingView COT timestamps vs CFTC release calendar | Values stamped at or after the Friday 15:30 ET release | TradingView |
| PT-X02 | Micro-share decomposition by slot | Close minimum driven by an E-mini volume rise (> 60% of the log change) | TradingView 2023-26 |
| PT-X03 | Baltussen last-half-hour momentum, ES 2010-2026 | b > 0 in both halves (literature prior) | TradingView |

---

## 19. Consolidated sources

**Official (regulator / exchange)**
- CFTC, *Commitments of Traders*, main page and FAQ [opened].
- CFTC, *Traders in Financial Futures: Explanatory Notes* [excerpt].
- ESMA, product intervention measures on CFDs for retail clients, including the impact assessment [excerpt].
- SEC / Investor.gov, *Investor Bulletin: Exchange-Traded Funds* [search-summary]. SEC, *Mutual Funds and ETFs* guide
  [search-summary].
- CME Group, "Understanding Treasury Futures"; "Calculating U.S. Treasury Futures Conversion Factors"; "Navigating Higher
  Yields" (2023) [search-summary].
- CME Group, Globex matching algorithms [opened; doc 02].

**Peer-reviewed**
- Kirilenko, Kyle, Samadi and Tuzun (2017), *JF* [abstract]; 2010 draft [excerpt].
- Brogaard, Hendershott and Riordan (2014), "High-frequency trading and price discovery", *RFS* 27(8), 2267-2306
  [abstract via RePEc].
- Menkveld (2013), *JFM* 16(4), 712-740 [bibliographic].
- Budish, Cramton and Shim (2015), *QJE* [excerpt; doc 04].
- Gao, Han, Li and Zhou (2018), *JFE* [abstract].
- Moskowitz, Ooi and Pedersen (2012), "Time series momentum", *JFE* [via study].
- Baltussen, Da, Lammers and Martens (2021), *JFE* 142(1) [via study, non-final].

**Project**
- Docs 02, 04, 23-27.
- `dev-notes/study/x1_positioning.md` [non-final].
- K6 scripts:
  - `pa_tests.py` (PA-T1, PA-T2);
  - `pa_t2_posthoc_gao.py`;
  - `math_checks_resume.py` (f);
  - `math_checks_instruments.py` (i)-(vii);
  - `pd_t1_leadlag.py` / `pd_t4_t5.py` (MBT/BTC);
  - `em_tests.py` (sessions, missing minutes, limits).
- Ledger: `RESULTS.md`.

**Unverified (textbook / market practice; flagged inline):**
- forward-futures convexity and covered interest parity;
- option exercise styles;
- the SOFR quote convention;
- yield-symbol metadata;
- swap hedging practice;
- CFD `syminfo.type` naming;
- the micro-contract target audience;
- filings details.

---

## Red-team review (R10)

R10 is the independent red team; this review is dated 2026-12-10. It covered:
- completeness against the A-K template and spec §2.1 and §2.2;
- the sources;
- the maths;
- a re-run of the K6 PA and instrument checks;
- evidence and source labels;
- Pine claims against the v6 docs mirror.

The audit code is `apex/validation/python/kb/K6_exchange_discovery/r10_redteam.py` (R2), and it is not
pre-registered.

**Verdict: pass with fixes.**
- Every spec §2.1 instrument class (futures, forwards, FX, equities, ETFs and LETFs, options, fixed income,
  commodities, crypto, swaps, CFDs, indices) has a section.
- Every spec §2.2 participant group appears in the 16-group table (§13).
- Participant identity is kept at L5, and the observable/inferable split follows Part XXVII.
- The fixes are numeric or documentation corrections. No claim needed to be withdrawn.

### What R10 reproduced
- **`math_checks_instruments.py`, re-run with identical output:**
  - carry identity to 2·10⁻¹⁵;
  - funding 10.95% simple and 11.57% compounded;
  - close-out move 0.5/L (30:1 → 1.67%, 2:1 → 25%);
  - par swap 4.000% on a flat 4% curve;
  - conversion factor 1.000 at a 6% coupon and 0.851 at 4% over 10 years;
  - micro tick values 1/10 of the E-mini's;
  - the LETF table: the exact, second-order and naive columns match to 4 decimals.
- **Re-derived:**
  - the LETF second-order decay −½L(L − 1)Σr². It is ≤ 0 for L ≥ 1 and L ≤ 0, and L = 3 and L = −2 both give 3Σr².
  - The micro notional share s = c/(c + 10): c = 0.94 → 8.6% and c = 3.71 → 27.1%.
- **[K6-PA-T1].**
  - The slot table matches `pa_tests.json` to 0.1 pp at every listed slot.
  - RTH vs Asia: −0.054 [−0.059, −0.048] and −0.062 [−0.067, −0.056]; RTH > Asia on 1.7% and 0% of days.
- **[K6-PA-T2].**
  - NQL in-sample b −0.0095 (t −0.93), OOS b −0.0126 (t −0.46), sign-hit 0.44.
  - Gao form: t −0.56 and −0.94.
  - ES and NQ 2026: t 0.37 and −0.34.
- **Sources.** ESMA's "74-89% of retail investor accounts" was confirmed in ESMA's 2018 press-release and
  additional-information excerpts.

### Changes R10 made
1. **§0 row 3.** The naive LETF error was "up to 0.35"; it is now **0.11-0.33**: L = 2 0.107, L = −1 0.108,
   L = 3 0.322, L = −2 0.326.
2. **§2 E, price limits.** The closest approach to the 7% limit is now 2024-08-05, at about −6.3% to −6.6% unadjusted
   (an R10 estimate). The earlier text used 2025-04-07 at −6.13%. The cause is that additive back-adjustment
   understates % moves (doc 02 §4 E).
3. **§10 F, `syminfo.type` "cfd".** The docs mirror is inconsistent: `concepts/chart_information.md` lists "cfd" and
   `reference/syminfo.md` does not. M02 needs a user override and a default branch.
4. **§11, `volume_type` source.** `syminfo.volumetype` is populated "mostly in the crypto sector" according to the
   reference. "n/a" is common and does not mean "no volume", so the class plus a user override is the primary source.
5. **§15 E, PA-T2.** Added the roll-day check. The 2026 ES/NQ rows contain the 2026-03-16 contract switch inside
   r_first; dropping it leaves all four rows null.
6. **§10 B, CFD financing.** ESMA's "1-2 points above prime" is now marked unverified by R10. The figure was not found
   in the ESMA excerpts R10 searched.

### Residual concerns
- **Sections §3, §7 and §8** (spot FX, commodities, crypto) use a hub form: "B-H covered in doc NN". The A-K template
  is therefore complete only across documents, not within this one. That is acceptable for a foundations document,
  but readers must follow the links.
- **Not re-opened by R10:**
  - the Kirilenko et al. Flash Crash trader-category counts and volume shares;
  - the CFTC COT release timing and its "reasons for positions" caveat;
  - the Menkveld (2013) and Baltussen et al. (2021) details.
  These are consistent with R10's prior knowledge and rest on the author's excerpts.
- **The ESMA leverage mapping per asset class** is [unverified] in the document; R10 did not check it either.
- **No `syminfo.*` value was observed on TradingView.** The descriptor's Pine sources are documentation-level only.
