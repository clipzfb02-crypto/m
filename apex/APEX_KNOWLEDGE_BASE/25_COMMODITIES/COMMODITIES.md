# 25 · Commodities: Energy, Metals, Grains, Livestock and Spot Metals — Delivery, Term Structure, Reports, Limits and APEX Adaptation

> **R-106 note (added 2026-12-17, Phase 3b completeness pass).** This document predates the user decision of
> 2026-12-16 recorded as ARCH §20.2 R-106: BUY/SELL is removed completely. M19 Setup Engine, M22 Risk Assessment
> and M23 Signal Engine are not built, BUILD_PLAN S13-S15 are removed, and the default chart shows the DOL target
> only. Wherever this text treats setups, signal markers, stops, costs or fills for trades, trade ledgers, risk
> panels or those three modules as engine design, read it as research and history; R-106 governs. Its measurements
> are unchanged.

APEX ∞ knowledge base, folder 25. Role: R4a asset-class specialist. Key: `K4_asset_classes`.
Governing spec: `dev-notes/brief/APEX_INFINITY_SPEC.md` Part II §2.1 (commodities; contract specs, tick, multiplier,
expiration, settlement, margin, basis, carry, contango, backwardation, roll yield, sessions, holidays), Part XVI §24
("XAUUSD, XAGUSD, other commodity markets"), Part XXI §29 (gap, rollover, tick-size, holiday and asset-class tests).

Read with `23_FUTURES/FUTURES.md` (**[doc 23]**), which is the anchor of this key: the unit system (§2), the timeframe
law (§3), the ATR-normaliser test (§4), roll steps (§5), basis and carry (§6), gaps and the volatility clock (§8) and
tails (§9) apply to every commodity future and are **not repeated** here. This document adds what is specific to
physical commodities: delivery, the term structure of storable and non-storable goods, scheduled supply reports, split
sessions, price limits, negative prices, micro/mini contracts, corrupted vendor files, and spot metals. It also builds on
atlas `apex/MARKET_KNOWLEDGE_BASE/01_market_mechanics.md` (**[atlas 01]**: "Other commodity futures", "Spot FX and spot
metals", price limits, roll handler) and the study `brief/study/asset_specific.final.md` (**[study: asset_specific]**).

**Evidence tags.**
- **[K4-Tn]**: tests run for this key. Code `apex/validation/python/kb/K4_asset_classes/tN_*.py`, outputs in `out/`,
  summary `out/RESULTS.md`. Pre-registrations: `PREREG.md` (T0-T10, SHA-256 `093d58d3…f495ffd`), `PREREG2.md`
  (T11-T18, `3b083845…a11245`), `PREREG3.md` (T19-T22, `21e5d904…ff71cd`, written 2026-12-03 10:08 UTC before those
  tests ran). T23 and T24 are **descriptive** audits with no prediction, defined after T19-T22 and labelled so.
- **[official]**: official documentation opened as a search excerpt on 2026-12-03 (EIA, USDA, CFTC, CME pages; the
  excerpt text was read, the full page was not scraped). **[search-summary]**: a web result summary from an earlier
  pass, page not opened. **[verified-web, atlas 01]**: CME contract pages opened by the atlas-01 pass on 2026-11-28.
  **[loader]**: tick and point value from `apexdata.py` metadata (grid checked against the data at build time).
- **[docs]**: the local Pine v6 reference mirror (`docsrc/jabez4jc_pinescriptv6/reference/*.md`), opened this session.
- Source types: official documentation, peer-reviewed, educational/textbook, practitioner hypothesis. Evidence levels
  (spec §1.3): L1 observed, L2 derived measurement, L3 objectively defined event, L4 model interpretation, L5
  discretionary hypothesis (never presented as fact).

**Commodity data available locally** (all through `apexdata.load(id, tf, clean=True)`):
- 1-minute OHLCV, TopstepX-sourced, for 22 commodity roots (energy CL, MCL, QM, NG, MNG, QG, HO, RB; metals GC, MGC,
  SI, SIL, HG, MHG, PL; grains ZC, ZS, ZW, ZL, ZM; livestock HE, LE), mostly **2026-01-20 → 2026-04-15** (NG and its
  minis end 2026-03-26/27 at their contract's expiry) **[K4-T23]**. One contract month per root at the end of the
  window (e.g. CL K26, GC J26, NG J26, grains K26, livestock M26) [loader].
- Vendor 1h files for CL (from 2025-06-01) and SI (from 2025-03-21); the GC vendor 1h file is **excluded** because it
  interleaves two contract months (§4; GC/MGC/PL 1h are rebuilt from 1m).
- Published implied-volatility indices OVX (crude) and GVZ (gold), daily, 2009-2026 [loader `VOL_INDICES`].
- **Not available:** spot gold/silver (XAUUSD/XAGUSD) quotes, any second contract month at the same time (no direct
  calendar spread), open interest, softs (coffee, cocoa, sugar, cotton), European/Asian commodity exchanges, physical
  premia, inventories, report contents, commodity ETFs. Everything about these is mechanics or literature and is
  marked "not tested here".
- **Window caveat [K4-T21]:** the 1m window was a crisis for oil and gold. The window median of OVX was 73.1 (98.4th
  percentile of 2009-2025) and of GVZ 33.9 (99.3rd percentile); realised 1h volatility was CL 86%, GC 44%, SI 98%,
  PL 83% annualised [K4-T1b]. **Every level number below is crisis-specific; ratios, rankings and mechanisms are the
  transferable content.**

---

## 0. Executive summary

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | Is "a commodity" one market type for APEX? | No. Four sectors with different sessions (23 h Globex for energy/metals; split day for grains; 4.6 h day session for livestock), grids (QG E-mini gas: 0.9 ticks per 1m ATR; HO: 55) and tails. Median 1h ATR spans 32 bp (ZC) to 147 bp (HO) within commodities alone. | [K4-T1], [K4-T23] |
| 2 | Does the term structure show on the chart? | Yes, as roll steps on unadjusted continuous charts: SI +128 bp (contango, +4.4 ATR1h, clean adjacent-bar step). The CL −228 bp (−2.4 ATR1h) is a raw jump at a Sunday reopen and includes the weekend move: its sign fits backwardation, its size is not a roll size (R10, §3 D). | [doc 23 §5], [K4-T5], R10 |
| 3 | What is wrong with the GC 1h vendor file? | 780 of 6,067 bars (12.9%) are prints of **another contract month**; they sit a median **311 bp = 7.0 ATR1h** away from the followed contract, and the sign of the offset flips in 2025-08/09. Neither pre-registered prediction (one sign ≥ 80%; 30-120 bp) held: the interleaved month is not adjacent. Any level or sweep logic on such a file creates 7-ATR artefacts. | [K4-T19] P19.1, P19.2 FAIL |
| 4 | Are CL "level shifts" in the vendor file rolls? | No. The two −10% jumps (2025-07-13, 2025-08-10) follow 556-h and 239-h **data holes** and are not reversed within 5 days: genuine moves over missing data. A "weekend gap" filter must check the length of the closed interval, and allow for exchange holidays (the four 92-h livestock events are Presidents' Day and Good Friday weekends, R10). | [K4-T12], R10 |
| 5 | Do scheduled reports show up? | The report-slot bar is large (CL 10:30 NY Wednesday bar 1.74× the median daytime 5m bar, p90 5.5×; NG Thursday 2.82×, p90 7.7×), but report-day vs other-day contrasts were **not significant** with 9-13 report days (all four pre-registered tests FAIL, low power). WASDE (n = 3): no consistent noon spike. | [K4-T11], [K4-T24] |
| 6 | Where are commodity tails? | Energy tails are mostly in **session gaps**: excess kurtosis CL 93 → 41 and NG 40 → 3.1 when gap bars are removed; metal and grain tails are **inside** the session (GC 14 → 15, SI 40 → 44, ZS 19 → 22). | [K4-T6] |
| 7 | Can prices go below zero? | Yes: the May-2020 WTI contract settled at **−$37.63** on 2020-04-20 (CFTC staff report). Log returns and percent normalisers then break; ATR (price differences) stays finite. | [official: CFTC], [K4-T12] unit check PASS |
| 8 | Are micros a scaled copy of the parent? | No. Same exposure, different book: equal 1m closes only 12-32% of the time (median difference 1-2 parent ticks); MGC's median 1m volume is 3.97× GC's and SIL's 3.48× SI's (ratio of totals on common minutes 3.46× and 2.74×, R10; 35-70% of the parent's notional depending on the statistic); QM/QG minis trade 4-5% of the parent and QG's coarser tick makes it 4× coarser. | [K4-T12], [K4-T1] |
| 9 | Is commodity volume informative? | Yes (exchange-complete per contract): deseasonalised volume-range ρ metals 0.73, energy 0.67, grains 0.66, livestock 0.53. | [K4-T7] |
| 10 | Spot gold (XAUUSD) vs GC? | Not testable here (no spot data). Derived: the GC-minus-spot basis ≈ S·r·τ ≈ $34 for two months at 4% with gold at $5,048, i.e. **≈ 1.1 hourly ATRs**, decaying to 0 into delivery and jumping at each roll. GC levels cannot be pasted onto XAUUSD in price. | L2 derived; not tested |

**Decisions** (§12): INCLUDE-CORE sector session templates (Globex 23 h, split grain day, livestock day), a data-hole vs
weekend discriminator, an off-contract print detector, ATR thresholds with zero-crossing-safe arithmetic, volume trust
FULL with roll down-weighting; INCLUDE-OPTIONAL a user event list for EIA/WASDE windows, an expiry/first-notice notice,
and a spot-vs-futures basis offset for intermarket comparisons; RESEARCH-ONLY term-structure state, report-day volatility
uplift, seasonality and positioning (COT) features; EXCLUDE fixed dollar thresholds, seasonal "bias" calendars, and any
label that infers hedger or "smart money" intent from bars.

---

## 1. Scope: what a "commodity" is for APEX

### A. Concept
A commodity market prices a physical good that can be produced, stored (or not), transported and consumed. On
TradingView it appears as (i) an exchange future (CL1!, GC1!, ZC1!), (ii) a spot or CFD quote for precious metals
(XAUUSD, XAGUSD) supplied by a broker or aggregator, or (iii) a fund that holds futures (an ETF, doc 26).

### B. Foundation
Exchange contract specifications (official documentation; [verified-web, atlas 01] for GC, SI, CL); the loader's
contract table [loader]; general market structure (educational).

### C. Mechanism
Three properties make commodities different from index futures (doc 23) and from FX (doc 24):
1. **Storage and delivery.** The futures price is tied to the spot by a storage arbitrage that can fail (non-storable
   goods, physical bottlenecks), so the term structure can sit far from the financing rate.
2. **Scheduled supply information.** Inventory and crop reports arrive on a calendar (EIA, USDA) and move the price.
3. **Sector-specific trading hours.** Agricultural markets keep shorter, split sessions inherited from floor trading.

### D. Mathematics
None specific beyond doc 23 §2 (units) and §6 (carry); §3 below extends carry with storage cost `u` and convenience
yield `y`.

### E. Data
22 roots, one window, one vendor (§ header). No commodity has more than ~13 months of intraday data here.

### F. Implementation
APEX identifies the sector from `syminfo.type` ("futures"; the docs also list a "commodity" type [docs:
syminfo.md:829-835], whose symbol coverage is not documented [unverified]) plus `syminfo.root` and a user sector input
(there is no `syminfo` sector field for futures; `syminfo.sector`/`industry` are equity fields).

### G. Reliability
Contract mechanics: strong (L1, official). Behavioural statements: one crisis window, so weak to moderate.

### H. Failure
Treating XAUUSD (OTC, 23 h, bid-quoted, tick volume) like GC (exchange, 23 h, contract volume, monthly expiries), or
treating corn like crude oil (split session, limits, coarse 1m grid).

### I. Validation
See §14 (K4-CM-X01..X08).

### J. APEX integration
M02 Instrument Normalization and M12 Session Engine take a sector profile (ENERGY, METALS, GRAINS, LIVESTOCK, SPOT
METAL): INCLUDE-CORE as presets of generic machinery, not as sector-specific signals.

### K. Sources
CME specs [verified-web, atlas 01] (official); loader metadata [loader]; Pine docs [docs] (official).

---

## 2. Contract mechanics by sector: units, ticks, delivery, micros and minis

### A. Concept
Each commodity future fixes a quantity (barrels, mmBtu, gallons, troy ounces, bushels, pounds), a tick and a delivery
or cash-settlement procedure. Micro and E-mini contracts trade the same underlying in smaller sizes, sometimes with a
coarser tick.

### B. Foundation
Contract specifications (official documentation): GC 100 oz, tick $0.10 = $10; SI 5,000 oz, tick $0.005 = $25; CL
1,000 bbl, tick $0.01 = $10, physically delivered [verified-web, atlas 01]; MCL financially settled [search-summary,
atlas 01]. The other roots' ticks and multipliers come from the loader, whose tick grid was checked against the data
[loader]; the multipliers are "unverified until checked against CME pages" per the loader's docstring.

### C. Mechanism
- **Physical delivery** (CL, NG, HO, RB, GC, SI, HG, PL, grains, live cattle) means longs who hold into the delivery
  period must take the good; speculative open interest leaves before the first notice/last trading day, the front month
  thins, and continuous charts switch months early. Lean hogs settle in cash to an index [general knowledge;
  unverified]. A forced exit from an expiring physical contract can be disorderly (WTI May-2020, §5).
- **Micro/mini contracts** have their own order books. Prices agree only approximately; volume and the tick grid differ.

### D. Mathematics
Tick value `TV = tk·pv`; granularity `G = ATR/tk` (doc 23 §2). For a mini with a coarser tick, `G_mini = G·tk/tk_mini`
at equal ATR: QG (tick 0.005) vs NG (tick 0.001) → G one fifth as large; measured 0.91 vs 3.79 at 1m, a factor 4.2
(the two books' ATRs differ slightly) **[K4-T1]**.

### E. Data
Contract table **[K4-T23]** (loader values; TV in USD per tick per contract):

| Root | Name | Tick | Multiplier | TV | Session template | Contract at window end |
|---|---|---|---|---|---|---|
| CL / MCL / QM | WTI crude / micro / E-mini | 0.01 / 0.01 / 0.025 | 1,000 / 100 / 500 | 10 / 1 / 12.50 | CME_GLOBEX | K26 |
| NG / MNG / QG | Henry Hub gas / micro / E-mini | 0.001 / 0.001 / 0.005 | 10,000 / 1,000 / 2,500 | 10 / 1 / 12.50 | CME_GLOBEX | J26 |
| HO, RB | ULSD, RBOB gasoline | 0.0001 | 42,000 | 4.20 | CME_GLOBEX | K26 |
| GC / MGC | Gold / micro | 0.1 | 100 / 10 | 10 / 1 | CME_GLOBEX | J26 |
| SI / SIL | Silver / micro (1,000 oz) | 0.005 | 5,000 / 1,000 | 25 / 5 | CME_GLOBEX | K26 |
| HG / MHG | Copper / micro | 0.0005 | 25,000 / 2,500 | 12.50 / 1.25 | CME_GLOBEX | K26 |
| PL | Platinum | 0.1 | 50 | 5 | CME_GLOBEX | J26 |
| ZC, ZS, ZW | Corn, soybeans, wheat | 0.25 (¢/bu) | 50 | 12.50 | CME_GRAINS | K26 |
| ZL / ZM | Soybean oil / meal | 0.01 / 0.1 | 600 / 100 | 6 / 10 | CME_GRAINS | K26 |
| HE, LE | Lean hogs, live cattle | 0.025 | 400 | 10 | CME_LIVESTOCK | M26 |

Micro vs parent on common 1m stamps **[K4-T12]**:

| Pair | n | Equal close | Median / p90 \|close diff\| (parent ticks) | Median 1m volume, micro ÷ parent (contracts) |
|---|---|---|---|---|
| MCL / CL | 61,317 | 32.1% | 1 / 3 | 0.70 |
| QM / CL | 29,824 | 14.8% | 2 / 8 | 0.04 |
| MGC / GC | 64,221 | 12.9% | 2 / 9 | **3.97** |
| SIL / SI | 80,448 | 12.2% | 2 / 8 | **3.48** |
| MNG / NG | 27,187 | 20.5% | 1 / 3 | 0.17 |
| QG / NG | 16,464 | 15.9% | 2 / 5 | 0.05 |
| MHG / HG | 44,697 | 22.8% | 1 / 3 | 0.44 |

R10: the last column is a ratio of two medians. On the same common stamps the ratio of **totals** is MCL/CL 0.95,
MGC/GC 3.46, SIL/SI 2.74, MHG/HG 0.47 [`r10/r10_checks.py` block F]: the median ratio understates MCL's share and
overstates the metal micros' share of contracts traded.

Granularity at 1m (median ticks per ATR14) **[K4-T1]**: QG **0.91**, ZC 0.85, ZM 1.25, ZW 1.2, ZS 1.5, HE 2.0, ZL 3.2,
NG 3.8 (coarse, G < 4); LE 5.2, HG 6.0 (granular); CL 8.9, MCL 12.1, SI 23.3, PL 29.5, RB 30.1, GC 33.9, HO 55.2 (fine).

### F. Implementation
- **Pine v6:** `syminfo.mintick`, `syminfo.pointvalue`, `syminfo.root`, `syminfo.expiration_date` (non-continuous symbols
  only), `syminfo.current_contract` (continuous symbols) [docs: syminfo.md:29-35, 76-80, 118-147, 467-483]. Granularity
  regime `gReg` from doc 23 §2 decides equal-level tolerances (a one-tick tolerance on QG 1m is more than one ATR).
- **Offline:** `apexdata.meta(root)`; `t12_commodity_checks.py`.

### G. Reliability
Contract facts strong. Micro/parent relations are one window; the MGC/SIL > parent volume ratio may reflect retail
participation during a metals crisis and is not a stable constant.

### H. Failure
- Using a micro's wick as "the" level when the parent printed 2-9 ticks away (p90 8-9 ticks for MGC/SIL).
- Applying a parent-calibrated tick tolerance to QG/QM (5× / 2.5× coarser ticks).
- Treating the micro's volume as small (MGC/SIL trade more contracts than the parent).

### I. Validation
**K4-CM-X01 (micro/parent level agreement).** For each pair, swing highs/lows (fractal N = 3) on 5m: share of micro
pivots with a parent pivot within 2 bars and within 0.1 ATR. Pass for "levels transferable": ≥ 90%. NOT RUN (data in
hand; Phase 6).

### J. APEX integration
M02: INCLUDE-CORE (unit system and `gReg` per symbol; never per sector). M04/M05: levels are per chart symbol; no
automatic micro↔parent merge (EXCLUDE until X01 passes).

### K. Sources
CME specs [verified-web, atlas 01]; loader [loader]; [K4-T1], [K4-T12], [K4-T23]; Pine docs [docs].

---

## 3. Term structure: storage, convenience yield, contango, backwardation and roll yield

### A. Concept
The futures curve plots prices for successive delivery months. **Contango**: later months dearer. **Backwardation**:
later months cheaper. **Roll yield**: the part of a futures position's return that comes from rolling from an expiring
contract into the next one at a different price.

### B. Foundation
- Cost of carry with storage and convenience yield (educational/textbook; the theory of storage associated with Kaldor,
  Working and Brennan [unverified, not opened]): `F(T) = S·e^{(r + u − y)T}`.
- Empirical literature: carry is a large component of commodity futures returns (Levine, Ooi, Richardson & Sasseville
  2017, NBER w22793, 1877-2015) and commodity futures earned an equity-like premium with low correlation to stocks
  (Gorton & Rouwenhorst 2006, Financial Analysts Journal 62(2)) [search-summary; working paper / peer-reviewed; not
  opened] — both cited via doc 23 §6.

### C. Mechanism
- **Storable goods with ample inventories** (gold, silver): arbitrage (buy spot, store, sell futures) holds the curve
  near full carry, so contango ≈ financing (precious-metal lease rates aside). Gold is the closest commodity analogue of
  an equity-index future (doc 23 §6).
- **Goods with scarce inventories or bottlenecks** (crude in a squeeze, livestock, old/new crop grains): holders value
  having the good now (convenience yield `y`), the curve inverts and cash-and-carry cannot pull it back.
- **Non-storable or seasonal goods** (natural gas, hogs, cattle): each delivery month is a different good (winter vs
  summer gas), so the curve has seasonal humps rather than one slope.

### D. Mathematics
- Implied net carry between two months τ₁ < τ₂: `c = ln(F₂/F₁)/(τ₂ − τ₁) = r + u − y` (annualised).
- Implied convenience yield `y = r + u − c` (L4: depends on assumed r and u).
- Roll yield of a long position rolled from month 1 to month 2: `RY ≈ ln(F₁/F₂) = −c·(τ₂ − τ₁)`: negative in contango,
  positive in backwardation.
- On an **unadjusted** continuous chart the roll appears as a step `Δ = F₂ − F₁`; a back-adjusted chart shifts history
  by −Δ (doc 23 §5).
- **Worked numbers (corrected by R10).** CL Feb-2026: the loader sizes the −228 bp step as the raw jump at a Sunday
  reopen after a 50-h closure (evidence: volume regime only), so it contains the weekend move; 2.37 ATR1h is at the 85th
  percentile of CL weekend gaps in this window [`r10/r10_checks.py` block E]. The arithmetic `c ≈ −0.0228·12 = −27%` a
  year and `y ≈ 31%` is therefore **not a measurement** of CL carry; only the sign (backwardation) is informative. SI
  Aug-2025: +128 bp per roll, a clean adjacent-bar offset against SIL. Silver's active months are Mar/May/Jul/Sep/Dec,
  so a late-August switch is most likely Sep → Dec (3 months): `c = ln(1.0128)·4 ≈ 5.1%` a year, about financing plus a
  small storage cost (`u − y ≈ +1%`); if the months were 2 apart, `c ≈ 7.7%` [month spacing inferred, unverified]. A
  tight physical market raises the convenience yield and *lowers* contango, so a large `c` is not evidence of tightness
  (the first version of this paragraph said the opposite).

### E. Data
- Measured roll steps (doc 23 §5, **[K4-T5]**): CL 2026-02-01 −1.50 = **−228 bp = −2.37 ATR1h** (raw weekend-reopen jump;
  sign only, see D); SI
  2025-08-21 +0.485 = **+128 bp = +4.38 ATR1h** (contango). Equity-index steps for comparison: +75-107 bp per quarter.
- **The GC vendor file as an accidental curve measurement [K4-T19].** The loader flags 780 of 6,067 bars of the
  excluded GC 1h vendor file as prints from another contract month. For the 379 off-contract bars with an on-contract bar
  within 3 bars on both sides, `d = ln(close_off / mean(neighbouring on-contract closes))`:
  - median |d| = **311.5 bp** (bootstrap CI 303-319: i.i.d., 2,000 draws against the 10,000 pre-registered; R10's
    calendar-day block bootstrap with 10,000 draws gives [296.6, 320.2]) = **7.0 ATR1h**; 76% positive;
  - share of interleaved prints within 50 bp of the followed contract (R10): 0-12% in 2025-03 → 2025-07, 37% in
    2025-08, 17% in 2025-09, 0% in 2025-10, 55-67% in 2025-11 and 2026-04 (n 3 and 11);
  - by month: +314 to +391 bp (2025-03 → 2025-07), +3 (2025-08), −126 (2025-09), −148 (2025-10), +19 (2025-11),
    −34 (2026-04).
  - Pre-registered predictions **FAILED** (P19.1 one sign ≥ 80%: 76%; P19.2 median |d| in 30-120 bp: 311 bp). The
    prediction assumed an adjacent delivery month; the data say otherwise.
  - **Post-hoc reading, not tested** (RESULTS deviation 11): at 3-5% financing, gold contango is 25-42 bp per month,
    so +311-391 bp is 7-16 months of carry (R10: 311 bp = 7.5-12.4 months, 391 bp = 9.4-15.6 months); the interleaved contract was probably a far deferred month (later = dearer)
    until the vendor's followed month moved past it (sign flips to −126/−148 bp ≈ 3-6 months earlier). The contract
    months cannot be identified from the file.
- **Not available:** two simultaneous curve points for any commodity; inventories; seasonal NG/livestock curves.

### F. Implementation
- **Pine v6:** a second request `request.security("COMEX:GC2!", …)` (continuous second month; the `2!` convention is
  TradingView's [general knowledge; not in the docs mirror, unverified]) would give a live calendar spread
  `ln(F2/F1)`; cost one request. History: `ticker.modify(syminfo.tickerid, backadjustment = backadjustment.on)` for the
  adjusted twin (doc 23 §5) [docs: ticker.md:130-160].
- **Offline:** `t19_t22_addendum3.py` (T19); loader roll table.

### G. Reliability
The carry identity is exact; inferred `y` depends on assumptions (L4). Curve shapes are regime-dependent: CL flips
between contango and backwardation over months; gold is reliably in contango; NG and livestock are seasonal.

### H. Failure
- Interleaved contract months (GC vendor file) produce "curve" artefacts of 7 ATR on a single-symbol chart.
- Expiry squeezes (front month detaches from the curve; WTI 2020).
- Roll dates differ by vendor and by product (monthly energy, bi-monthly active gold months, grain crop months).

### I. Validation
**K4-CM-X02 (gold carry).** On TradingView with GC1! and GC2!, daily `ln(F2/F1)/(τ₂ − τ₁)` over one year: pass if the
median lies within ±1.5 pp of a contemporaneous US T-bill yield (user-entered) and the sign is positive on ≥ 95% of days.
NOT RUN (needs TradingView second-month data).
**K4-CM-X03 (term-structure state as a liquidity-target feature).** H: on CL 1h, conditioning the E3/E4 first-passage
surface on the sign of the curve (from CL1!/CL2!) improves out-of-sample log loss of "upper pool before lower pool".
Pass: Δ log loss < 0 with day-block CI excluding 0 in both halves. NOT RUN (data need).

### J. APEX integration
- Roll step notice and back-adjusted twin: inherited from doc 23 (M01): INCLUDE-CORE / INCLUDE-OPTIONAL as there.
- **Term-structure state as a directional or ranking feature: RESEARCH-ONLY.** The literature concerns monthly
  returns, not intraday liquidity targets, and E3/E15/E16 found no directional feature that survives costs.
- Convenience-yield labels ("tight market"): EXCLUDE from the chart (L4 interpretation of an unobserved quantity).

### K. Sources
Textbook carry (educational); Gorton & Rouwenhorst (2006), Levine et al. (2017) [search-summary]; [K4-T5], [K4-T19];
doc 23 §5-§6; Pine docs ticker.md [docs].

---

## 4. Expiry, delivery months, continuous charts and corrupted vendor files

### A. Concept
A commodity continuous chart is a splice of contracts chosen by the vendor. Two failure modes matter beyond the roll
step: **interleaving** (prints from two months alternate inside one series) and **data holes** that look like gaps.

### B. Foundation
Loader QC flags (`off_contract`, `level_shift`, `gap_before`, `thin_day`) [loader]; atlas 01 roll handler; doc 23 §5.

### C. Mechanism
- Interleaving happens when a vendor's "front contract" logic follows volume minute by minute during a roll window or
  mixes two data products. Every switch is a price jump equal to the calendar spread.
- A data hole (feed outage, vendor gap) ending on a Sunday reopen looks like a weekend gap but spans weeks of real
  price movement.
- Physical-delivery months leave a thin expiring tail; the loader's thin-day rule flagged **no** 1m bar in the 22
  commodity roots (each series stops at or before its expiry, e.g. NG J26 ends 2026-03-27) **[K4-T23]**.

### D. Mathematics
- Off-contract print: `|ln(C_t/C_ref)| ≫ ATR/C` and the series returns to the reference within a few bars
  (jump-and-revert). Detector (proposed, L3): flag bar t if `|C_t − m_t| > k·ATR14_{t−1}` with
  `m_t = median(C_{t−3..t−1})` **and** `|C_{t+1..t+3} − m_t|` returns below `0.5·k·ATR` — this needs future bars, so in
  Pine it can only **retro-flag** after 3 bars (no lookahead, and history and realtime behave the same: the flag
  suppresses structure on the confirmed bar t+3 and removes bar t from ledgers). R10: anything drawn or alerted from bar
  t during bars t..t+2 is *retracted* later, which a user sees as a disappearing object; alerts that depend on bar t
  must wait the 3 bars or carry a "provisional" tag.
- Data hole vs weekend: closed interval `Δt_closed = t_open − t_prevclose`; a weekend on CME Globex is ≈ 49 h (Friday
  17:00 → Sunday 18:00 ET); anything above the template's longest scheduled break (+ a holiday allowance of 24 h) is a
  **long closure**. R10: this length rule cannot tell an exchange holiday from a vendor hole. The livestock weekends of
  Presidents' Day and Good Friday 2026 last 92 h between bar stamps (closed interval 91.4 h = 67.4 h + 24 h: exactly on
  the threshold), while the CL vendor hole of 2026-01-02 lasts 98 h, the same as a two-day holiday. Both are "no
  information" gaps and both get the gap guard; the label "data hole" needs a closure ≥ 72 h beyond the template break
  or a reference symbol that traded during the interval (proposal, untested).

### E. Data
- GC vendor 1h: 12.9% of bars off-contract, median distance **7.0 ATR1h** **[K4-T19]**; 36 candidate "rolls" in the
  loader roll table were all in that file [loader].
- Off-contract prints in other vendor 1h files (descriptive): YM 71 bars, RTY 68, MGC 106, PL 33, M2K 16 (few usable
  neighbour pairs; median |d| 20-103 bp) **[K4-T19 descriptive]**.
- CL vendor 1h: data holes of 556 h (ending 2025-07-13) and 239 h (ending 2025-08-10); the jumps (−10.2%, −9.7%) are
  not reversed within 5 days → genuine moves over missing data. 9 of 461 T4 "weekend" events exceeded 80 h
  **[K4-T12]**: R10 split them into **5 vendor holes** (CL 4, NG 1; ES traded on the missing weekdays) and **4
  exchange-holiday weekends** (HE, LE: Presidents' Day 2026-02-16 and Good Friday 2026-04-03; holiday dates computed,
  CME holiday pages not opened) [`r10/r10_checks.py` block B].

### F. Implementation
- **Pine v6:** the jump-and-revert retro-flag above (O(1) per bar, `var` buffer of 4 closes); the closed-interval check
  `time - time[1] > maxBreakMs` with `maxBreakMs` from the session template (atlas 01 gap-bar detector extended with a
  "hole" class). `syminfo.current_contract` is a `simple string` (one value per chart load), so it cannot date historical
  switches [docs: syminfo.md:29-35].
- **Offline:** loader `qc_frame()` flags; `t12_commodity_checks.py`, `t19_t22_addendum3.py`.

### G. Reliability
The detector mechanism is simple; its false-flag rate on genuine spikes (CL −13.1% shock of 2026-03-23, which did not
revert) depends on k and on the reversion test (§I).

### H. Failure
- A genuine spike that reverts within 3 bars (a liquidation wick) would be flagged as off-contract: the flag must only
  suppress *structure* and ledger use, never hide the bar.
- Holes inside a session on thin products (livestock) can be real halts or vendor gaps; both are "no information".

### I. Validation
**K4-CM-X04 (off-contract detector).** Offline on the GC vendor 1h file: recall of loader-flagged off-contract bars ≥ 90%
and false-flag rate ≤ 1% of bars on GC 1h rebuilt from 1m (clean). NOT RUN (data in hand; Phase 6, cheap).

### J. APEX integration
M01 Data Integrity: **INCLUDE-CORE** (hole-vs-weekend discriminator; off-contract retro-flag on futures; both feed the
data-quality weight and suppress M03-M07 events on flagged bars). The user-facing advice "use back-adjusted continuous
charts for commodity research" goes into the user guide.

### K. Sources
[loader] QC definitions; [K4-T12], [K4-T19], [K4-T23]; [atlas 01]; Pine docs syminfo.md [docs].

---

## 5. Volatility, scale and the zero-crossing problem

### A. Concept
How large is a normal bar in each commodity, how does it scale with timeframe, and what happens to percentage-based
arithmetic when a price approaches or crosses zero?

### B. Foundation
Doc 23 §2-§4 (unit system, exponent b, ATR normaliser); published implied-volatility indices (Cboe OVX, GVZ; L1 as
published series); CFTC staff report on 2020-04-20 [official: CFTC].

### C. Mechanism
Commodity volatility is driven by supply shocks (weather, geopolitics, inventories) and is regime-like: OVX's yearly
median ranged 19 (2014) to 56 (2026); GVZ 11.5 (2019) to 26.6 (2026) **[K4-T21]**. Low-priced contracts (NG at $3, HO at
$3.7) have large percentage moves per tick.

### D. Mathematics
- Same as doc 23 §2-§4: `G = A/tk`; `A(m₂) ≈ A(m₁)(m₂/m₁)^b`; thresholds `k·ATR14_{t−1}`.
- **Zero crossing.** For P ≤ 0: `ln(P_t/P_{t−1})` is undefined; `ΔP/P_{t−1}` explodes near 0 and flips sign below 0;
  bp-of-price normalisers fail. ATR uses price differences and is finite (but its level reflects the absolute price
  scale, which is meaningful in $/bbl).

### E. Data
Scale table (median, window 2026-01-20 → 2026-04-15, 1h unless stated) **[K4-T1, K4-T1b]**:

| Sector | Root | G 1m | G 1h | ATR 1h bp | ATR 1h USD/contract | Ann. vol % (1h) | b |
|---|---|---|---|---|---|---|---|
| Energy | CL | 8.9 | 101 | 122 | 1,010 | 86.1 | 0.558 |
| | NG | 3.8 | 36.1 | 115 | 361 | 73.3 | 0.531 |
| | HO | 55.2 | 556 | 147 | 2,340 | 96.0 | 0.586 |
| | RB | 30.1 | 294 | 100 | 1,240 | 66.6 | 0.596 |
| Metals | GC | 33.9 | 312 | 61.1 | 3,120 | 44.2 | 0.526 |
| | SI | 23.3 | 223 | 138 | 5,580 | 97.9 | 0.539 |
| | HG | 6.0 | 55.6 | 48.1 | 695 | 28.5 | 0.533 |
| | PL | 29.5 | 272 | 127 | 1,360 | 83.3 | 0.534 |
| Grains | ZC | 0.85 | 5.7 | 31.7 | 71 | 18.5 | 0.487 |
| | ZS | 1.5 | 15.3 | 33.0 | 192 | 18.8 | 0.535 |
| | ZW | 1.2 | 12.2 | 52.1 | 152 | 29.1 | 0.546 |
| | ZL | 3.2 | 33.5 | 53.2 | 201 | 30.8 | 0.532 |
| | ZM | 1.25 | 12.9 | 41.0 | 129 | 21.9 | 0.557 |
| Livestock | HE | 2.0 | 23.1 | 54.3 | 231 | 14.9 | 0.462 |
| | LE | 5.2 | 50.6 | 53.2 | 506 | 15.4 | 0.445 |

- Short or split sessions flatten the timeframe exponent (LE 0.445, HE 0.462, ZC 0.487) relative to 23-hour products
  (0.53-0.60): a 4h livestock "bar" is truncated by the 13:05 CT close (doc 23 §3).
- **Window context [K4-T21]:** OVX window median 73.1 (98.4th percentile of 2009-2025), GVZ 33.9 (99.3rd). Realised over
  implied: CL 86.1/73.1 = 1.18, GC 44.2/33.9 = 1.30 (realised from 1h bars incl. gaps; a different construction from the
  30-day implied index, so the ratio is indicative only).
- **Negative price (official):** the NYMEX WTI May-2020 contract fell from $17.73 (the CFTC press release's wording; the
  excerpt does not say whether this was the prior settlement or the day's opening price) to settle at −$37.63 on 2020-04-20, the
  day before expiry, with an intraday low of −$40.32; the first negative trade in the contract's 37-year history (CFTC
  interim staff report, 2020-11-23) [official: CFTC].
- Synthetic unit check: on a path with 363 bars at P ≤ 0, ATR was finite on 100% of bars after warm-up; log returns were
  undefined on 2.3% of bars; the largest |percent change| was 2,950% **[K4-T12]**.

### F. Implementation
- **Pine v6:** every APEX threshold in ATR units (doc 23 §4). Any log-return or percent feature must be guarded:
  `validLog = close > 0 and close[1] > 0`; otherwise `na` and the feature's reliability weight drops to 0 (spec §22.3).
  Display in price units uses `format.mintick`.
- **Offline:** `t1_scale_atlas.py`, `t1b_annvol.py`, `t12_commodity_checks.py`, `t19_t22_addendum3.py` (T21).

### G. Reliability
Rankings and exponents: strong within the window; levels: crisis-specific (T21).

### H. Failure
Percent-of-price thresholds near zero; ATR immediately after a supply shock (lags, doc 23 §4); 1m bars on coarse grains
(G ≈ 1: most 1m bars are 0-2 ticks).

### I. Validation
**K4-CM-X05 (zero-price red-team fixture, spec §29).** A synthetic CL-like series crossing zero for 30 bars: APEX must
emit no `na`-propagation errors, no runtime errors, and no events computed from percent features. Pass: zero errors,
zero percent-feature events. NOT RUN (Phase 6 PineTS fixture).

### J. APEX integration
M02/M09/M15: INCLUDE-CORE (ATR thresholds; P ≤ 0 guard on every log/percent feature). Implied-volatility indices as an
optional context series (M14): RESEARCH-ONLY (no tested use for liquidity targets).

### K. Sources
[K4-T1], [K4-T1b], [K4-T12], [K4-T21]; CFTC interim staff report on NYMEX WTI trading around 2020-04-20 and press release
8315-20 [official: CFTC, search excerpt]; Cboe OVX/GVZ histories via the loader (official data, terms not reviewed).

---

## 6. Sessions, split days, weekend gaps and the commodity volatility clock

### A. Concept
Energy and metals trade CME Globex nearly 23 hours (Sunday 18:00 → Friday 17:00 ET, daily 17:00-18:00 halt). Grains
trade an evening/overnight session and a day session with a pause. Livestock trades a day session only. Each break is a
potential gap bar.

### B. Foundation
Loader session templates checked against the data at build time [loader]: CME_GLOBEX; CME_GRAINS 19:00-07:45 and
08:30-13:20 CT; CME_LIVESTOCK 08:30-13:05 CT. Atlas 01 ("Other commodity futures": split sessions, exact current times
unverified there; here they are data-checked). [study: asset_specific] for DST and session coverage.

### C. Mechanism
Information that arrives while a market is closed (weekends; for grains the 07:45-08:30 pause; for livestock 13:05 →
08:30) is priced at the reopen as a gap. Activity concentrates in the hours of the dominant physical market (US
Midwest day for grains and livestock; London and New York for metals and energy).

### D. Mathematics
Gap in ATR units `g = |O_reopen − C_prev| / A1h_{prev}` (doc 23 §8); robust clock share per 3-hour block
`c_b ∝ Σ_{s∈b} median(|r| | s)²`.

### E. Data
- **Weekend gaps** per root (median ATR1h, n weekends) **[K4-T4]**: CL 0.64 (41), NG **2.52** (9), HO 1.05 (8), RB 0.91
  (9); GC 0.51 (9), SI 0.26 (55), HG 0.25 (8), PL 0.38 (9); ZC 0.73, ZS 0.64, ZW 0.64, ZL 0.87, ZM 0.51 (12 each);
  HE 0.36, LE 0.37 (12 each). Class medians: energy 0.87 (holes removed), metals 0.30, grains 0.72, livestock 0.36 (0.34
  if the two holiday weekends per root are also dropped, R10).
  Largest genuine weekend gaps (holes removed): energy 15.4, metals 8.2, grains 6.0, livestock 3.8 ATR1h **[K4-T12]**.
- **Split-session breaks**: grains median 0.214 ATR1h (n 231), livestock 0.254 (n 90), vs a true 30-120 min Globex daily
  halt of 0.058 (metals) and 0.104 (energy) and the grains' 45-min morning break 0.148 [R10 recomputation of **K4-T4**;
  the 0.018-0.029 first reported were ordinary hour-to-hour opens, doc 23 §8 E]: a grain or livestock chart has a
  meaningful gap **every day**, about 2-4× a Globex halt gap.
- **Robust clock** (share of daily variance per 3-hour New-York block) **[K4-T3b]**:

  | Block (NY) | Energy | Metals | Grains | Livestock |
  |---|---|---|---|---|
  | 00-03 | 0.080 | 0.098 | 0.072 | 0 |
  | 03-06 | 0.136 | 0.117 | 0.105 | 0 |
  | 06-09 | 0.168 | 0.134 | 0.133 | 0 |
  | 09-12 | 0.243 | 0.245 | 0.373 | **0.682** |
  | 12-15 | 0.157 | 0.107 | 0.172 | 0.318 |
  | 15-18 | 0.046 | 0.042 | 0 | 0 |
  | 18-21 | 0.097 | 0.138 | 0.055 | 0 |
  | 21-24 | 0.074 | 0.120 | 0.090 | 0 |

  Metals carry 26% of their variance in 18:00-24:00 NY (Asian hours) vs 15% for index futures; livestock 100% in the US
  day. Split-half stability of the robust clock: grains 0.68-0.90, livestock 0.92 **[K4-T3b]**; energy and metals clocks
  were dominated by the 2026-03-23 07:05 NY shock (CL −13.1% in one 5m bar) under the mean-based estimator (doc 23 §8).
- **Holidays:** short sessions are compressed (GC median range/ADR 0.58, incl. data-gap days [study: asset_specific D1]).

### F. Implementation
- **Pine v6:** session templates in `America/Chicago` for grains/livestock (CT is the exchange zone; `syminfo.timezone`
  returns the exchange zone [docs: syminfo.md:821-827]); gap-bar detector `time − time[1] > max(2·tf, 30 min)` (atlas 01);
  gap-aware ATR on grain/livestock charts (doc 23 §8, atlas 01) because they gap daily; robust per-symbol clock with the
  sector template as prior.
- **Offline:** `t4_gaps.py`, `t3b_robust_clock.py`.

### G. Reliability
Schedules strong (L1, data-checked). Clock shapes: moderate (one window; crisis for energy/metals).

### H. Failure
- Session hours change (exchange notices); holiday weeks; DST mismatch weeks shift European-hour activity in energy and
  metals (atlas 01; study asset_specific A1-A2: SGE gold open shifts with US DST).
- A 4h bar on livestock/grains is built from unequal pieces (the session ends mid-bar).

### I. Validation
Atlas 01's corn test (one gap bar per day at the day-session open, no sweep evidence on it; pass 100% of 20 days) stays
open. **K4-CM-X06:** on ZC/ZS 5m, share of APEX "sweeps" whose penetration happens on the 08:30 CT reopen bar before
vs after the gap-through guard; pass if the guard removes ≥ 90% of reopen-bar sweeps whose open is already beyond the
level. NOT RUN (Phase 6, data in hand).

### J. APEX integration
M12 Session Engine: **INCLUDE-CORE** sector templates (Globex, grains split, livestock day). M01/M06: gap-through guard on
every scheduled break (grains/livestock daily). M09: clock-deseasonalised volatility (the clock never adds direction).

### K. Sources
[loader] templates; [K4-T3b], [K4-T4], [K4-T12]; [atlas 01]; [study: asset_specific]; Pine docs [docs].

---

## 7. Scheduled supply reports: the commodity event clock

### A. Concept
Government statistical agencies publish inventories and supply/demand estimates on a calendar. The minutes after a
release carry a disproportionate share of a commodity's volatility; liquidity in the book can thin out just before.

### B. Foundation (official documentation, search excerpts opened 2026-12-03)
- **EIA Weekly Petroleum Status Report:** standard release **10:30 a.m. Eastern on Wednesday**, with holiday exceptions
  listed on the schedule page [official: EIA WPSR schedule].
- **EIA Weekly Natural Gas Storage Report:** standard release **10:30 a.m. Eastern on Thursday**, with holiday exceptions
  [official: EIA WNGSR schedule].
- **USDA WASDE:** **12:00 p.m. ET**, monthly; 2026 dates Jan 12, Feb 10, Mar 10, Apr 9, May 12, Jun 11, Jul 10, Aug 12,
  Sep 11, Oct 9, Nov 10, Dec 10 [official: USDA WASDE page].
- Literature via the study: the crude-oil reaction to EIA releases lasts about 25 minutes [study: asset_specific E10,
  journal abstracts]; FOMC 14:00 bars: GC 4.88× its trailing median, CL 1.34× (n = 8) [study: asset_specific E2].

### C. Mechanism
A report revises the market's inventory estimate; the price adjusts within seconds to minutes (doc 17 event risk). The
effect is a **volatility** event: its sign depends on the surprise, which APEX cannot observe.

### D. Mathematics
Report-slot ratio `R = median(|r| at the slot on report days) / median(|r| at the slot on other weekdays)`; bootstrap
over days.

### E. Data
**[K4-T11]** (5m bars, 2026 window, naive weekday rule; holidays not shifted):

| Root | Slot | R (report day vs other weekdays) | 95% CI | n report / other | Pre-registered |
|---|---|---|---|---|---|
| CL | Wed 10:30 | 1.27 | [0.55, 2.14] | 13 / 47 | P11.1 R ≥ 1.5, CI lo > 1: FAIL |
| NG | Thu 10:30 | 2.54 | [0.92, 7.77] | 9 / 35 | P11.2: FAIL (CI touches 1) |
| HO | Wed 10:30 | 1.31 | [0.29, 3.32] | 9 / 33 | P11.3: FAIL |
| RB | Wed 10:30 | 1.34 | [0.52, 3.35] | 10 / 37 | P11.3: FAIL |
| CL 1h | Wed 10:00 bar range/ATR | 1.11 | [0.91, 1.28] | 41 / 156 | P11.4 (≥ 1.2): FAIL |

- Descriptive: the 10:30 slot itself is large every weekday: the CL report-slot median |r| is **1.74×** the median
  08:00-15:00 5m bar (p90 5.5×), NG **2.82×** (p90 7.7×). CL placebo weekdays: Mon 0.87, Tue 0.75, Thu 1.50, Fri 0.99
  — Thursday (the gas report) also lifts CL. The 08:30 bar (US macro data) is 0.65-1.12× the 10:30 bar on energy and
  metals.
- **WASDE (n = 3, anecdotal) [K4-T24]:** the 12:00 NY 5m bar on Feb 10 / Mar 10 / Apr 9 vs other days: ZC 1.1 / 1.0 /
  3.1×; ZS 1.4 / 0.3 / 2.7×; ZW 1.0 / 5.4 / 13.9×; control CL 0.2 / 4.7 / 5.9×. No consistent report spike; noon carried
  other news too.

### F. Implementation
- **Pine v6:** no calendar feed exists in Pine (atlas 17 "manual event windows"). Recurring rules are known exactly
  (Wednesday/Thursday 10:30 ET; WASDE noon on listed dates), but holiday shifts and government shutdowns move them
  ([study: asset_specific H2] for macro releases). APEX therefore offers a **user event list** with the recurring rule
  as a default "possible event" for energy profiles; the event window widens costs (M22) and suppresses new structure
  inside the release bar (M06), never adds direction.
- **Offline:** `t11_energy_reports.py`, `t24_wasde_descriptive.py`.

### G. Reliability
Schedules strong (official). The measured report-day contrast is not established (low power, one crisis window); the
slot-level elevation (1.7-2.8×) is a robust descriptive fact of this window.

### H. Failure
Holiday-shifted releases (the naive weekday rule in T11 ignored them); simultaneous macro news (2026-03-23 shock);
report contents unknown to APEX.

### I. Validation
**K4-CM-X07 (power).** With ≥ 1 year of CL and NG 5m (≥ 50 report days each) and the official holiday-adjusted
schedule: R ≥ 1.3 with CI lower bound > 1 for CL (Wednesday) and NG (Thursday). NOT RUN (data need).

### J. APEX integration
M12/M22: user event list with energy/grain defaults: **INCLUDE-OPTIONAL**. Report-day volatility uplift as a model input:
RESEARCH-ONLY until X07 passes. Directional "report bias": EXCLUDE.

### K. Sources
EIA WPSR schedule page; EIA WNGSR schedule page; USDA WASDE page [official, search excerpts 2026-12-03]; [K4-T11],
[K4-T24]; [study: asset_specific E2, E10, H2]; atlas 17.

---

## 8. Price limits, circuit breakers and commodity tails

### A. Concept
Many agricultural futures have **daily price limits** (no trading beyond a band around the prior settlement, with
expansion rules); energy and metals use dynamic circuit breakers (brief pauses). Separately, commodity return tails
differ by sector in *where* they occur.

### B. Foundation
Grain limits reset semi-annually; corn's initial limit from 2026-05-01 is $0.30/bu (CME notice SER-9730)
[search-summary, atlas 01]; CME dynamic circuit breakers for other products [search-summary, atlas 01; details
unverified].

### C. Mechanism
At a limit, price cannot trade through; the market can lock (flat bars with or without volume) and gap the next session.
In energy, much of the extreme movement happens over closed periods (weekends, holes) because supply news (OPEC,
geopolitics) arrives at any time; in metals and grains, the extreme bars are intra-session (data releases, reports).

### D. Mathematics
Excess kurtosis of 1h log returns with and without session-gap bars; extreme bars in ATR units (doc 23 §9).

### E. Data
**[K4-T6]** (1h; "all" includes gap bars, "no gap" excludes bars after a session break):

| Root | Excess kurtosis all | No gap | Max \|ΔC\| in ATR | When (UTC) |
|---|---|---|---|---|
| CL | 92.6 | **41.0** | 17.5 | 2025-08-10 22:00 (data hole, §4) |
| NG | 39.7 | **3.1** | 8.9 | 2026-02-01 23:00 (Sunday reopen) |
| HO | 18.9 | 8.4 | 12.7 | 2026-03-01 23:00 (Sunday reopen) |
| RB | 25.8 | 13.5 | 9.2 | 2026-03-08 22:00 (Sunday reopen) |
| GC | 13.7 | 15.2 | 6.3 | 2026-01-29 15:00 |
| SI | 40.2 | 43.6 | 10.8 | 2025-11-30 23:00 |
| PL | 8.3 | 8.7 | 4.6 | 2026-01-29 15:00 |
| ZS | 18.9 | 22.1 | 12.2 | 2026-02-04 15:30 |
| ZM | 7.8 | 10.9 | 11.4 | 2026-02-04 15:30 |
| ZC | 8.8 | 11.3 | 4.5 | 2026-03-09 00:00 |
| HE | 6.3 | 1.2 | 4.4 | 2026-02-02 14:30 |

- Energy: removing gap bars halves CL's kurtosis and collapses NG's → energy risk concentrates at reopens.
  Metals/grains: kurtosis rises slightly without gaps → tails are intraday events.
- ZC daily: largest close-to-close move 22.75¢ on the 2026-01-12 trading day (a WASDE date [official: USDA]) < 30¢
  initial limit; no limit day in the sample [doc 23 §9].
- No limit-lock fingerprint (flat runs with volume) appeared in the commodity 1m data [K4-T6, K4-T7: flat 1m bars are a
  grid effect, 0.7% GC to 44% for coarse rates].

### F. Implementation
APEX cannot read limits (not in `syminfo`). It uses the generic frozen-bar and data-gap flags (atlas 01) and quantile
(not σ) thresholds (doc 23 §9). On energy symbols the gap-through guard matters more than any intraday spike filter.

### G. Reliability
Tail location by sector: moderate (one window, consistent across roots within sector). Limit rules: official but
changing (semi-annual resets).

### H. Failure
Limit-locked markets print flat bars that look quiet; a limit day on a 1H chart hides the lock inside one bar.

### I. Validation
Red-team fixture (spec §29.6): a 20-bar limit-locked run (high = low = limit, volume > 0) must create no equal-high
cluster, no FVG and no sweep; pass: zero events. NOT RUN (Phase 6).

### J. APEX integration
M01 frozen/gap flags: INCLUDE-CORE (generic). Limit detection: RESEARCH-ONLY. Sector tail profile (energy: guard reopens;
metals/grains: event windows): INCLUDE-CORE as profile defaults of existing guards.

### K. Sources
[K4-T6]; CME SER-9730 [search-summary, atlas 01]; USDA WASDE dates [official]; doc 23 §9.

---

## 9. Volume, open interest and positioning on commodities

### A. Concept
Commodity futures volume is complete per contract (one central book), split across months and across mini/micro books;
open interest (contracts outstanding) and the CFTC Commitments of Traders (positions by trader category, weekly) are the
classic positioning data.

### B. Foundation
Atlas 01 volume-trust table (futures FULL); CFTC COT reports (official; published Friday for Tuesday positions — the
loader notes the lag for its equity COT files) [loader docstring].

### C. Mechanism
Volume measures activity; open interest measures commitment. Neither reveals intent: a commercial hedger's short is a
hedge, not a forecast (spec §2.2: do not invent participant intentions).

### D. Mathematics
Informativeness `ρ = Spearman(log v − slot mean, log(H − L) − slot mean)` (doc 23 §10).

### E. Data
- Class medians of ρ (5m, deseasonalised) **[K4-T7]**: metals 0.73, energy 0.67, grains 0.66, livestock 0.53.
- Micro/mini volume ratios (§2) **[K4-T12]**.
- **Not available:** open interest, commodity COT data, volume by contract month.

### F. Implementation
- **Pine v6:** `volume` = the displayed contract's volume; time-of-day-relative only; roll-week down-weighting via the M01
  roll flag (doc 23 §10). Open interest is not a documented built-in in the Pine reference mirror; TradingView publishes
  OI series under separate symbols on some feeds [unverified; not in the docs mirror], so any OI use needs a user-supplied
  symbol and `ignore_invalid_symbol = true`.
- COT: `request.security` of a COT symbol [unverified naming]; weekly with a publication lag of 3 days → must be lagged to
  the Friday release (look-ahead risk).

### G. Reliability
Volume informativeness: strong across sectors. OI/COT: not assessed here.

### H. Failure
Roll week; holiday sessions; minis/micros; a weekly COT value applied to the Tuesday it describes (look-ahead).

### I. Validation
**K4-CM-X08 (COT positioning as a liquidity-target covariate).** H: weekly managed-money net positioning percentile does
not improve the E4 first-passage surface out of sample. Pass for EXCLUDE: Δ log loss CI includes 0. NOT RUN (no commodity
COT data locally).

### J. APEX integration
M10: INCLUDE-CORE with trust FULL (atlas 01 `wV = 1.0`) and roll down-weight; never directional [E10]. OI and COT:
RESEARCH-ONLY. "Commercials are buying" / "smart money accumulation" labels: **EXCLUDE** (L5, spec §35.4).

### K. Sources
[K4-T7], [K4-T12]; atlas 01; [E10]; loader docstring for COT lags.

---

## 10. Spot precious metals: XAUUSD and XAGUSD

### A. Concept
XAUUSD and XAGUSD are spot/OTC (or CFD) quotes for one troy ounce of gold or silver in US dollars, supplied by brokers
and aggregators. They trade nearly 23 hours with a daily break that mirrors COMEX, have no expiry, and carry an
activity-count "volume".

### B. Foundation
Atlas 01 "Spot FX and spot metals specifics" (17:00-18:00 ET break; rollover close-confirm ≤ 15m, study asset_specific
ASSET-10); doc 24 (OTC feeds, tick volume, synthetic opens). Market convention (educational) for loco-London spot.

### C. Mechanism
- Spot and GC are linked by the cash-and-carry arbitrage: `F ≈ S·e^{(r − l)τ}` with `l` the gold lease rate (small;
  [unverified magnitude]).
- A spot feed shows **one** provider's quotes; wicks can differ between feeds (doc 24 §1); volume is an activity count
  (PROXY trust).
- Holding a spot CFD overnight incurs a swap (financing) charge similar to FX rollover (doc 24 §3).

### D. Mathematics
- Futures-spot basis in price: `b = F − S ≈ S·(r − l)·τ`. With S = $5,048 (GC window median [K4-T1b]), r − l = 4%,
  τ = 2 months: **b ≈ $33.7 ≈ 1.08 × the GC 1h ATR ($31.2)**. At τ = 6 months, ≈ 3.2 ATR1h. L2 derived, not measured.
- Mapping a level L_F from GC1! to XAUUSD: `L_S ≈ L_F − b_t` (the basis at the time of mapping), and distances in ATR
  units are approximately invariant: `(L_F − F)/A_F ≈ (L_S − S)/A_S`.

### E. Data
None locally (no XAUUSD/XAGUSD quotes). GC/SI futures properties (§2-§8) are the closest measured analogue.

### F. Implementation
- **Pine v6:** `syminfo.type` for spot metals depends on the feed ("forex", "commodity" or "cfd"-like; the docs list
  "commodity" but no "cfd" value [docs: syminfo.md:829-835]; which feeds return which is [unverified]). APEX's profile
  rule: if `syminfo.basecurrency` is "XAU"/"XAG" (documented field [docs: syminfo.md:7-13]; values for metal feeds
  [unverified]) or the user selects SPOT METAL → FX-style session (17:00 NY day, Sunday reopen), PROXY volume trust,
  rollover close-confirm ≤ 15m, gap guard at the 17:00-18:00 ET break.
- For intermarket comparisons with GC (M14), an explicit basis offset or ATR-unit comparison, never raw prices.

### G. Reliability
Mechanics strong (educational/official); feed behaviour unmeasured here.

### H. Failure
Comparing GC1! levels with XAUUSD levels in price (off by ~1 ATR1h and drifting); broker-specific hours; feeds with
synthetic opens (doc 24 §6); bid-only wicks at the daily break.

### I. Validation
**K4-CM-X09 (spot vs futures levels).** On TradingView, 60 days of XAUUSD (two feeds) and GC1!: the share of GC daily
highs/lows that map onto XAUUSD daily highs/lows within 0.1 ATR after subtracting the basis. Pass for "levels transfer
by basis-shift": ≥ 90%. NOT RUN (needs TradingView data).

### J. APEX integration
M02/M12 SPOT METAL profile: INCLUDE-CORE (preset of FX and futures machinery). M14 basis offset: INCLUDE-OPTIONAL. Spot
metal "volume" as size: EXCLUDE (activity count only).

### K. Sources
[atlas 01] spot FX and metals; doc 24 §1, §3, §5, §6; [K4-T1b]; Pine docs syminfo.md [docs]; [study: asset_specific
ASSET-10].

---

## 11. What TradingView exposes for commodities (`syminfo.*`, verified against the docs mirror)

| Field / function | Commodity meaning | Type | Reference |
|---|---|---|---|
| `syminfo.type` | "futures" for CL1!, GC1!, ZC1!; "commodity" exists as a value (coverage undocumented); spot metals vary by feed | simple string | syminfo.md:829-835 |
| `syminfo.root` | "CL", "GC", "ZC" | simple string | syminfo.md:467-483 |
| `syminfo.mintick`, `syminfo.pointvalue` | tick and multiplier (GC 0.1 / 100) | simple float | syminfo.md:126-147 |
| `syminfo.expiration_date` | start of the last day; **non-continuous symbols only** | simple int | syminfo.md:76-80 |
| `syminfo.current_contract` | the contract behind a continuous symbol; one value per load | simple string | syminfo.md:29-35 |
| `syminfo.timezone` | exchange zone (America/Chicago for CME) | simple string | syminfo.md:821-827 |
| `syminfo.basecurrency` | base of a currency pair (e.g. metal spot feeds) | simple string | syminfo.md:7-13 |
| `syminfo.volumetype` | mostly "n/a" outside crypto | simple string | syminfo.md:837-847 |
| `ticker.modify(…, backadjustment, settlement_as_close)` | back-adjusted twin; settlement price as the daily close | function | ticker.md:130-160 |

Not exposed: delivery/first-notice dates of continuous symbols, the curve (second month needs a request), open
interest as a built-in, price limits, report calendars, inventories, COT, margins.

---

## 12. How each APEX calculation must adapt on commodities

| APEX calculation | Commodity hazard | Adaptation | Decision |
|---|---|---|---|
| Distances, tolerances (M02, M05) | QG/ZC/ZM/ZW 1m G ≈ 1; HO 55 | ATR units + tick floor; `gReg` | INCLUDE-CORE |
| Log/percent features (M08-M10, M15) | negative prices (WTI 2020) | `close > 0` guard → `na` + zero weight | INCLUDE-CORE |
| Sessions (M12) | split grain day, livestock day, Globex 23 h | sector templates in exchange time zone | INCLUDE-CORE |
| Gaps (M01, M06) | daily grain/livestock breaks 0.21-0.25 ATR1h; energy reopens hold the tails | gap-through guard on every scheduled break; gap-aware ATR | INCLUDE-CORE |
| Data integrity (M01) | interleaved months (7 ATR prints); multi-week holes | off-contract retro-flag; hole-vs-weekend discriminator | INCLUDE-CORE |
| Rolls (M01) | ±2-5 ATR1h steps; sign by curve | doc 23 roll handler; back-adjusted twin | INCLUDE-CORE |
| Volatility regime (M09, M16) | crisis windows; report slots | E4 percentile ranks on clock-deseasonalised ATR | INCLUDE-CORE |
| Volume (M10) | micros/minis separate books; roll week | `wV = 1.0`; per-symbol; ToD-relative | INCLUDE-CORE |
| Event windows (M12, M22) | EIA Wed/Thu 10:30 ET; WASDE noon | user list with defaults; cost widening; no direction | INCLUDE-OPTIONAL |
| Spot metals vs futures (M14) | basis ≈ 1 ATR1h at 2 months | explicit basis offset or ATR-unit comparison | INCLUDE-OPTIONAL |
| Expiry / first-notice notice (M25) | physical delivery tails | `syminfo.expiration_date` on non-continuous charts | INCLUDE-OPTIONAL |
| Term-structure state, report uplift, seasonality, COT | no intraday target evidence | — | RESEARCH-ONLY |
| Fixed $ thresholds; seasonal bias calendars; hedger-intent labels | break across roots/years; L5 | — | EXCLUDE |

---

## 13. Commodity risks (red-team list, spec §29)

| Risk | Size measured or documented | APEX guard |
|---|---|---|
| Roll gap (§29.7) | CL −228 bp (−2.4 ATR1h; raw reopen jump incl. the weekend move), SI +128 bp (+4.4 ATR1h) | roll handler; back-adjusted twin |
| Interleaved contract months (vendor) | 12.9% of GC vendor 1h bars, median 7.0 ATR1h off | off-contract retro-flag; exclude from ledgers |
| Data hole mistaken for a weekend | CL 556 h / 239 h holes, −10% moves; conversely 92-h livestock holiday weekends look like holes (R10) | long-closure guard for both; hole label only with a reference symbol |
| Weekend / reopen gap (§29.6) | energy max 15.4 ATR1h; NG median 2.5 ATR1h | gap-through guard |
| Daily split-session gap | grains 0.21, livestock 0.25 ATR1h median every day | gap guard on scheduled breaks |
| Limit move / lock (§29.6) | none in sample; ZC max 22.75¢ vs 30¢ limit | frozen-bar flag; quantile thresholds |
| Negative / near-zero price | WTI −$37.63 (2020-04-20) | P ≤ 0 guard on log/percent features |
| Report spike | CL 10:30 slot 1.7× (p90 5.5×); NG 2.8× (p90 7.7×) | event windows widen costs |
| Single-bar supply shock (§29.5) | CL −13.1% in 5 minutes (2026-03-23 07:05 NY) | quantile thresholds; regime hysteresis (E4) |
| Coarse grid (§29.8) | QG 1m G 0.91; ZC 0.85 | `gReg` gating; cost gate (atlas 17) |
| Crisis-window calibration | OVX/GVZ at the 98-99th percentile | recalibrate on longer data in Phase 6; report window |

---

## 14. Pre-registered Phase-6 experiments from this document

K4-CM-X01 micro/parent level agreement (§2), X02 gold carry from GC1!/GC2! (§3), X03 term-structure state as a target
covariate (§3), X04 off-contract detector recall/false-flag (§4), X05 zero-price fixture (§5), X06 grain reopen
gap-through guard (§6), X07 report-day volatility with ≥ 50 report days (§7), X08 COT covariate (§9), X09 spot-vs-futures
level mapping (§10). All NOT RUN; X01, X04 and X06 are runnable offline on data already in hand.

---

## 15. Sources

**Official documentation opened as search excerpts (2026-12-03):**
- U.S. Energy Information Administration: Weekly Petroleum Status Report schedule (eia.gov/petroleum/supply/weekly/
  schedule.php) — "10:30 a.m. eastern time on Wednesday"; Weekly Natural Gas Storage Report schedule (ir.eia.gov/ngs/
  schedule.html) — "10:30 a.m. eastern time on Thursdays".
- USDA Office of the Chief Economist, WASDE Report page — 2026 and 2027 release dates, 12:00 p.m. ET.
- CFTC, Interim Staff Report on Trading in NYMEX WTI Crude Oil Futures leading up to, on, and around April 20, 2020
  (published 2020-11-23) and press release 8315-20 — settlement −$37.63, intraday low −$40.32.

**Official documentation verified by an earlier pass:** CME contract pages for GC, SI, CL [verified-web, atlas 01].
**Search summaries (not opened):** CME notice SER-9730 (grain limits); CME dynamic circuit breakers; MCL settlement
[via atlas 01]; Gorton & Rouwenhorst (2006), Levine et al. (2017) [via doc 23].
**Pine Script v6 reference mirror (opened):** `reference/syminfo.md`, `reference/ticker.md` [docs].
**Project:** [K4-T1, T1b, T3b, T4, T5, T6, T7, T11, T12, T19, T21, T23, T24] with `out/RESULTS.md`; doc 23; atlas 01, 17;
study asset_specific (A1-A2, D1, E2, E10, H2, ASSET-10); E3, E4, E10, E15, E16.
**Unverified:** theory-of-storage attributions (Kaldor, Working, Brennan); lean-hog cash settlement; gold lease rates;
TradingView `2!` and open-interest symbol conventions; which feeds return `syminfo.type == "commodity"`.

---

## Red-team review (R10)

Reviewer: R10 independent red team, 2026-12-10 (method as in doc 23's R10 section; code
`apex/validation/python/kb/K4_asset_classes/r10/`). Verdict for this document: **pass with fixes**. Two worked
interpretations were wrong and are corrected; the measured tables stand.

### Changes made
1. **§3 D worked numbers.** The CL −228 bp "roll" is a raw jump at a Sunday reopen after 50 h (loader evidence: volume
   regime only); 2.37 ATR1h is at the 85th percentile of CL weekend gaps, so the −27% carry and 31% convenience yield
   were arithmetic on an unclean input, now marked as such (§0 #2, §3 E, §13 too). The SI paragraph said that a large
   contango was "consistent with silver's tight physical market"; the theory of storage says the opposite (tightness
   raises the convenience yield and lowers contango). Rewritten, with the likely Sep → Dec spacing (c ≈ 5.1%; 7.7% only
   if 2 months apart; spacing unverified).
2. **Data holes vs holidays (§0 #4, §4 D/E, §6 E, §13).** Of the 9 events longer than 80 h, 5 are vendor holes (CL 4,
   NG 1) and 4 are exchange-holiday weekends (HE, LE: Presidents' Day and Good Friday 2026, 92 h). The proposed "+24 h"
   hole rule puts those holidays exactly on the threshold and cannot separate a one-day holiday from a one-day hole;
   the text now asks for a long-closure guard for both and a hole label only with stronger evidence (untested).
3. **§6 E:** the "Globex daily halt 0.018-0.029" were ordinary hours (doc 23 §8 E); true halts 0.058 (metals), 0.104
   (energy), grains' 45-min break 0.148. Split-session breaks are 2-4× a halt gap, not ~10×. Livestock weekend median
   0.36 (not 0.34, which also dropped holiday weekends).
4. **Micros (§0 #8, §2 E):** "MGC trades 3.97× as many contracts" is a ratio of median 1m volumes; the ratio of totals is
   3.46× (SIL 2.74×, MCL 0.95×, MHG 0.47×).
5. **§3 E T19:** bootstrap was i.i.d. with 2,000 draws, not the 10,000 pre-registered; R10's calendar-day block
   bootstrap (10,000 draws) gives [296.6, 320.2] bp. Added the monthly share of interleaved prints within 50 bp of the
   followed contract. Carry-month range corrected to 7-16 months.
6. **§4 D retro-flag:** "no repaint" qualified: there is no lookahead, but objects and alerts from bar t are retracted at
   t+3, which needs a provisional tag.
7. **§5 E CFTC wording:** "$17.73" is the press release's wording (search excerpt re-checked by R10); the excerpt does
   not say whether it was the prior settlement or the day's open.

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
- **Re-derived:** GC − spot basis at S 5,048, r − l 4%, 2 months: $33.8 continuous / $33.7 linear = 1.08 GC 1h ATR
  (6 months: $102 = 3.27 ATR); gold contango 25-42 bp per month at 3-5%; SI +128 bp → 5.1% (3 months) or 7.7% (2
  months); MGC/SIL notional shares 0.40 / 0.70 from the median ratios.
- **T19** median |d| 311.5 bp, 7.03 ATR1h, monthly medians; **T21** OVX/GVZ percentiles 98.4 / 99.3; **T12** micro
  table; **T24** WASDE ratios; **T1b** CL 86.1%, GC 44.2%: byte-identical re-runs.
- CFTC press release 8315-20 (search excerpt): fall "from $17.73 per barrel to settle at −$37.63"; interim staff
  report excerpt: intraday low −$40.32. Official documentation, matches the document.

### Residual concerns
- No second contract month is held, so no clean commodity curve measurement exists; carry and convenience-yield
  statements stay L4.
- The CME product holiday calendars were not opened; holiday detection used computed US holidays.
- The GC vendor file's interleaved contract months cannot be identified; the "far deferred month" reading stays a
  hypothesis (RESULTS deviation 11).
- Spot metals (XAUUSD/XAGUSD) remain untested (no data); `syminfo.type` for spot metals by feed is unknown.
