# 01 Financial market foundations: agent synthesis

- **Role:** Agent 1, Financial Market Scientist (spec ∞ Part XXII §30: exchange mechanics, futures, price discovery,
  order types, contract structure and market participants).
- **Phase:** 3b. **Date:** 2026-12-16.
- **Status:** knowledge document. The architecture (`apex/APEX_ARCHITECTURE.md`, "ARCH") governs the engine. Where
  this document reads a source differently, §15 states both readings and says which one governs. The user decision of
  2026-12-16 (ARCH §20.2 R-106: no BUY/SELL, the default chart shows the DOL only) is applied throughout: M19 Setup,
  M22 Risk and M23 Signal are removed, so a foundation fact whose only consumer was one of them is now "not used".
- **Verification (2026-12-17, adversarial pass):** FM1 re-run, output byte-identical; about 60 numbers traced to their
  sources; 6 external references confirmed by web search. Fixed: the Gorton & Rouwenhorst title and the cost-of-carry
  attribution (§3 B), the KB02 §6 mechanism list (§8 B), the FIFO fill condition (§4 D), the Kirilenko reference, the
  N3 pointer (§3 F); added disagreement D11 (§15).
- **Scope:**
  - contract structure: the instrument descriptor, tick grids, multipliers, quote conventions, carry;
  - futures: expiry, settlement, basis, continuous charts and rolls (cross-referenced to Agent 08, not repeated);
  - venues and matching engines; market states, auctions and settlement windows; halts, limits and circuit breakers;
  - order types, and what a bar can and cannot say about a fill or a "reach";
  - market-data feeds: what a bar is built from, volume provenance, and bar time versus clock time;
  - price discovery: the efficient price, information shares, lead-lag, and the intraday clock of discovery;
  - scheduled macro and central-bank releases as clocks;
  - market participants: what is observable, what is only inferable.

**How this relates to the topic documents.** These documents cover each topic in detail; this document does not
repeat them:
- KB01 `01_MARKET_FOUNDATIONS/MARKET_PARTICIPANTS_AND_INSTRUMENTS.md` (instruments, identities, participants, K6-PA tests);
- KB02 `02_EXCHANGE_MECHANICS/EXCHANGE_MECHANICS.md` (venues, matching, states, limits, feeds, K6-EM tests);
- KB04 `04_PRICE_DISCOVERY/PRICE_DISCOVERY.md` (efficient price, IS/CS, lead-lag, intraday discovery, K6-PD tests);
- KB23-KB27 (`FUTURES`, `FOREX`, `COMMODITIES`, `EQUITIES`, `CRYPTO`; the K4-T tests) and KB29 `MACROECONOMICS`;
- the atlas files `01_market_mechanics.md` and `16_futures_execution.md` in `apex/MARKET_KNOWLEDGE_BASE/` (frozen; cited,
  never edited);
- experiments E3 (reach definition), E8 (sessions and the clock), E11 (intermarket) in `apex/research/experiments/`;
- Agent 02 (`02_MARKET_MICROSTRUCTURE.md`: order book, queue, impact, aggressor flow, VPIN) and Agent 08
  (`08_FUTURES_EXECUTION_AND_RISK.md`: units, rolls and check FE1, sessions, costs, fills, gaps, risk maths).

This document adds four things:
1. the cross-cutting reading that only a market-foundations role can give: **every market fact reaches a DOL engine
   through one of four doors (unit, clock, integrity, outcome definition) or through none**, and the observability
   ladder that decides which (§12);
2. the market-mechanical meaning of the engine's reach definition: a strict trade-through is the bar-level image of the
   exchange event "the resting queue at that price was exhausted" (§7 T6, §12);
3. one new check, run here with its command: **FM1**, how long an H = 60 bar horizon lasts in clock time on each of 57
   data-lab series, because a vendor prints a bar only when something trades (§13);
4. a register of the conflicts between the foundation sources and the engine (§15), including two definitional ones
   (what a session level is; what counts as a data break).

---

## Conventions

| Item | Meaning here |
|---|---|
| Evidence level **L1-L5** | Spec ∞ §1.3: L1 observed market data (OHLCV, timestamps); L2 derived measurement (ATR, returns, shares); L3 objectively defined event or published rule; L4 model interpretation or arithmetic under a stated model; L5 discretionary hypothesis, never stated as fact |
| Source class | [PR] peer-reviewed; [PRE] preprint or working paper; [DOC] official documentation (exchange, regulator, platform); [EDU] educational; [PH] practitioner hypothesis |
| Verification | *as recorded in KBnn* (the topic document opened, excerpted or search-summarised the source; its own label, e.g. "search-summary", is kept); *unverified* (not opened by anyone in the project). **No web search was run for this document**: every external source below was already verified, or marked, by a topic document |
| Tags | [K6-PD-T1] KB01/02/04 K6 test; [K4-T5] KB23-27 K4 test; [atlas 01 R4a-T2], [atlas 16 R4a-T5] atlas measurement; [E8 B.0] experiment section; [ARCH §8.2], [ARCH R-25] architecture section or ruling; [MATH F-06] maths reference; [REG VLM-01] feature registry; [FE1] Agent 08 check; **[FM1]** the check run for this document |
| Units | A = ATR14 (Wilder); G = A/tick (granularity, M02); d = distance to a level in ATR; H = horizon in **engine bars**; times are America/New_York ("ET") unless marked CT or UTC |
| Decision words | INCLUDE-CORE, INCLUDE-OPTIONAL, RESEARCH-ONLY, EXCLUDE (spec ∞ §31.2); "not used, because…" where a source's decision has no consumer in the engine |

---

## 0. Executive summary

A DOL engine reads one thing from the market: a stream of OHLCV bars. Every fact about exchanges, contracts,
discovery and participants matters to it only if it changes **what a bar means**. Market facts reach the engine through
four doors (unit, clock, integrity, outcome definition); most of them reach it through none.

| What is established | Evidence | What the engine does |
|---|---|---|
| **No point, tick or percent threshold travels across instruments.** Median 1h ATR spans 5.7-556 ticks (×98) and 3.0-147.5 bp (×49) across futures roots; one ATR multiple keeps 34/34 tested roots at 7.8-12.3% exceedance against a 10% target; ATR beats pip, dollar and percent thresholds on spot FX, stocks and BTC too [K4-T1, K4-T2, K4-T18; KB23 §0; KB24 §0; KB26 §0; KB27 §0] | L2 | **Unit door.** Every distance is in ATR with a tick floor; G gates fine-grid logic (M02, INCLUDE-CORE) |
| A chart symbol is an instrument *plus conventions*: quote direction (CME FX futures quote USD per foreign unit, the inverse of USDJPY/USDCAD/USDCHF spot), carry, open type (auction, continuous, computed), adjustment, volume type [KB01 §11; KB24 §0 row 5] | L3 | M02 carries only an asset class 𝒞 from `syminfo` (futures-only root sets); the other descriptor fields have no consumer in v1 (§15 D4) |
| **A strict trade-through is an exchange event, an exact touch is not.** Under price-time priority, a trade one tick beyond L can only print after the resting quantity at L is used up; a print *at* L may fill only the front of the queue. First returns to pivot levels stop exactly at the level about 2.1/G of the time (ES 1m 24.6%, NQ 1m 5.4%, 6E 1m 45.4%) [atlas 16 R4a-T5; KB02 §2] | L3 (rule) + L2 (shares) | **Outcome door.** The DOL "reached" label O1 is a strict trade-through on the tick grid; equality is not a hit [ARCH §10.1 O1; E3 A.0]. The lifecycle keeps a separate Touched state [ARCH §6.2] |
| **The exchange clock decides when variance arrives.** The 09:30-10:00 ET half-hour carries the largest variance share of all 46 Globex half-hours in every sample (10.9-14.0% vs a uniform 2.2%); the 08:30 ET minute is rank 1 of 1,020 for jump intensity (J 4.44); CPI, NFP and FOMC release minutes have variance ratios 35.0, 18.5 and 39.8 [K6-PD-T3; KB29 H1-0830, H2] | L2 | **Clock door.** IANA home-zone session templates with EXACT/APPROX flags (M12); time of day enters only as the calibration bucket (e′) [ARCH §0 item 1, §10.5]; events only as variance and a manual list (M14) |
| **The clock carries variance, not direction.** The cash-open effect (+10.6 to +14.3 pp) is variance timing, not a drive; level type carries no reach information (0/33 Holm) [E8 B.0]; COT positioning does not predict direction (723 weeks, t −0.3 and +1.4; study, non-final) [KB01 §15]; last-half-hour momentum is null (t −0.93 in sample, −0.46 out of sample) [K6-PA-T2] | L2 nulls | Zero directional weight for every clock, participant or positioning variable [ARCH §0 item 1] |
| **Price is close to a martingale at bar scale, and linked markets are one price at ≥ 1m.** β_t ≈ 1 in 29/30 unbiasedness checks; ES/NQ ρ(0) 0.949 with no usable lag (max \|ρ(k≠0)\| 0.023, no Holm rejection, OOS R² vs own lags −0.00064); IS/CS are not identified from 1m bars (ES/MES IS bounds [0.004, 0.999]) [K6-PD-T1, T2, T3; E11 C1] | L2 | The only forward path is flat at C_t (M20, OFF by default after R-106); no lagged-intermarket feature without a pre-registered OOS win (M15 rule); IS/CS in Pine EXCLUDE |
| **The exchange's halts, holidays and rolls are visible only as missing or jumping bars.** 0 bars in the 17:00-17:59 ET halt on ES, YM, RTY, MES; with two holidays 2.4% of RTH minutes are missing; MBT ETH misses 12.6% of minutes [K6-EM-T3(a)(b)]. Unadjusted rolls print as untraded jumps (ES +49.6 to +58.7 points) [K4-T5]; GAP catches them on 1m-5m only [FE1] | L1 | **Integrity door.** GAP (\|O − C[1]\| > 4·A[1]) and HOLE (> 4 h, net of the template's scheduled breaks) in M01 [ARCH R-25, R-60]; no roll detector in v1 [ARCH §20.1 A-34; MATH F-06]; the user guide recommends back-adjusted charts |
| **NEW [FM1]: a bar horizon is a trade clock, not a wall clock.** A vendor prints a 1m bar only when something trades. Across 57 1m series, the median share of 60-bar windows (inside open trading) that last more than 66 minutes is 22.0%; on 10 thin series it exceeds 50% (M6B 96.3%, QG 92.0%, NKD 85.7%, E7 82.6%, median stretch 1.37-1.68). On ES, NQ, MES, MNQ, YM, RTY, GC, CL, 6E and SI it is ≤ 6.3%. At 5m the median share is 1.9% | L1/L2 | H stays in bars (consistent with ATR per printed bar and with the p₀ prior); the user guide must say that on thin 1m charts "60 bars" can mean 1.3-1.7 hours at the median (§13) |
| **Who trades, and why, is not in the data.** OHLCV carries no account, side or identity; COT is weekly, aggregate and self-classified; the micro-contract share points the *opposite* way to the "retail hours" guess (MES/ES 14.1% in Asia hours vs 8.2% in RTH) [KB01 §12-§14; K6-PA-T1] | L1 (absence), L5 (any story) | Participant labels EXCLUDE everywhere (L5) |

**The cross-cutting statement this role makes.** The engine already uses exactly the market facts that survive the
observability ladder (§12): the tick grid and the ATR scale (unit), the exchange calendar (clock), missing and jumping
bars (integrity), and the trade-through as the definition of "liquidity taken" (outcome). Everything a bar cannot carry
(queue, book, participants, auctions' indicative prices, sub-second lead-lag, velocity pauses) is excluded, and the
sources agree on that. The residual risks are where a **convention** silently changes what a bar means: unadjusted
rolls (Agent 08, FE1), a stale computed open on cash indices (§10 T9, D5), and the trade clock on thin series (FM1).
None of them is a direction; each is a disclosure.

---

## 1. Module map: who uses which market fact

| Module | Market-foundation content | Topic here |
|---|---|---|
| M01 Data Integrity | GAP (> 4·A open gap), HOLE (> 4 h break net of scheduled breaks), `integInH`, `delayedLive`; no roll, limit or velocity detector [ARCH §3.1 row 01; R-25; R-60; A-34] | T2, T4, T5, T7 |
| M02 Instrument Normalisation | TR, A, Ā, G = A/tick, tick value TV, asset class 𝒞 (futures-only root sets), TF group 𝒢 [ARCH §3.1 row 02, §8.2] | T1 |
| M06 Lifecycle | Touched (`high ≥ P − tick and high ≤ P`) vs trade-through (7b, 8); gap-through at the open [ARCH §6.2; R-7; R-9] | T6 |
| M10 Volume | wV trust by feed type, within-slot volume table [REG VLM-01; MATH F-22; ARCH A-33] | T7 |
| M11 Auction (OPTIONAL-OFF) | session profile estimate only; no auction-open tag | T4 |
| M12 Session | IANA home-zone templates, EXACT/APPROX, halt and breaks, THIN_WINDOW, slot index [ARCH §3.1 row 12; E8 B.2] | T4, T9 |
| M13 HTF | PD/PW/PM from the symbol's D/W/M bars (the Globex day on CME futures) [ARCH R-11; atlas 01 §3] | T4, T8 |
| M14 Intermarket & Events | manual event list (tier A-FOMC / A / B), EMPTY/STALE, parse count; reference readout OFF [ARCH §3.1 row 14, §11.3; R-30; R-85] | T8, T9 |
| M15 Feature Registry | rule: no lagged-intermarket feature at ≥ 1m without a pre-registered OOS win [KB04 §8] | T8 |
| M17 DOL Ranking | d in ATR, H in bars, frozen prior (E3 B.7 RESEARCH cell for EQIDX/ENERGY futures ≤ 900 s at H = 60, else p₀) [ARCH §8.2] | T1, T7 |
| M20 Forecast | Expected Path ≡ C_t (martingale), U3 cone; OFF by default after R-106 | T8 |
| M21 Calibration | O1 strict trade-through outcome; session bucket (e′) [ARCH §10.1; §10.5] | T6, T9 |
| M24 Alerts | class 9 "DOL target reached" (trade-through), class 13 tier-A event ahead, class 14 data quality [ARCH §14] | T6, T9 |
| M25 Visual | DOL target only by default; notices (back-adjusted chart, event list state) | all |
| M19, M22, M23 | **REMOVED by R-106.** Limit-proximity abstention, cost presets per root and fill realism for markers lose their consumer | T5, T6 |

---

## 2. T1 · Contract structure and the instrument descriptor

### A. Concept
A chart is not "a market". It is one instrument's price, quoted on a tick grid with a multiplier, in a stated
direction, under a session template, with one definition of volume, one expiry or carry convention, and one adjustment
policy. Every engine distance must mean the same thing on ES, MNQ, 6J, ZN, GC or BTC. [L1/L3]

### B. Foundation
- Contract specifications fix the tick tk and point value pv; tick value TV = tk·pv; notional N = P·pv [DOC: CME
  contract pages, as recorded in KB23 §15 and KB01 §19].
- KB01 §11 defines a nine-field descriptor: class, quote_type, grid, session, volume_type, expiry, carry, open_type,
  adjustment. A field the platform does not expose is an input with a conservative default, never a guessed fact
  (spec Part XXVII; KB01 §11). [L3]
- Quote conventions invert direction for some pairs: CME FX futures quote USD per foreign unit (6J 0.006325, 6C 0.728,
  6S 1.277 in 2026), the inverse of USDJPY, USDCAD and USDCHF spot; a high on one chart is a low on the other
  [K4-T1b; KB24 §0 row 5]. Yields and 100 − rate futures invert against bond and rate prices [KB01 §6]. [L1/L3]

### C. Mechanism
Price changes scale with volatility, not with price level or tick size. A threshold in points or percent is a
different probability on every root and every year; a threshold in ATR is roughly the same probability everywhere
[K4-T2; KB23 §4]. The grid matters separately: when G = A/tk is small, a one-tick move is a large fraction of an ATR and
exact-touch effects dominate (§7 T6). [L2]

### D. Mathematics
Numerically checked identities, all in KB01 §0 row 3 (`math_checks_resume.py`, `math_checks_instruments.py`) [L2/L4]:
- ticks = x/tk; cash = x·pv; TV = tk·pv; G = A/tk; cost in ATR = c_ticks/G.
- Leverage L = N/M; a 50% margin close-out triggers at an adverse move of 0.5/L.
- Cost of carry F = S·e^{(r−q)T} and d ln F = d ln S − (r − q)dt (to 2e-15).
- Perpetual funding: 0.01% per 8 h = 10.95% simple, 11.57% compounded per year.
- Leveraged ETF: ln LETF ≈ L·ln I − ½L(L − 1)·Σr² (error ≤ 0.003 over 3 years vs 0.11-0.33 for naive L × index).
- Put-call parity, Black-Scholes gamma, modified duration and DV01 (≥ 7 digits); Treasury conversion factor at a 6%
  notional coupon; SOFR futures price = 100 − R; par swap rate s = (1 − DF_n)/Σ τ_i·DF_i on a flat curve (exact).

None of these enters the DOL engine except ticks, TV and G. The rest explain why other instruments break a
"continuous price" assumption (KB01 §0 row 2): expiry and rolls (futures), stale computed opens (cash indices),
corporate actions (stocks), inverted quotes (yields, rate futures, FX futures), funding carry (perpetuals), broker-made
prices (CFDs), non-linearity (options).

### E. Data
- Futures: ATR spans 5.7-556 ticks and 3.0-147.5 bp across roots; at 1m, 21 of 36 roots move less than 4 ticks per
  ATR [K4-T1; KB23 §2 E]. QG (E-mini gas) has 0.9 ticks per 1m ATR, HO 55 [KB25 §0 row 1].
- Spot FX: only 15% (2017-18) and 10% (2022-23) of EURUSD prices sit on the 1-pip grid; the tradeable step is the
  pipette; CME FX futures are coarse at 1m (G 1.1-3.4) [K4-T9, K4-T1c; KB24 §0 row 4].
- Crypto: the Bitstamp BTC effective tick changed by up to 100× (whole-dollar share 4-17% before 2022, 100% in
  2023-2025, 47% in 2026); `syminfo.mintick` knows only today's [K4-T23; KB27 §0 row 8].
- Stocks: a $10 stock with a 3% daily ATR has about 2.7 ticks per 5m ATR, a $500 stock about 68 [K4-T23; KB26 §0
  row 7]. [L1/L2]

### F. Implementation
M02 reads `syminfo.mintick`, `syminfo.pointvalue`, `syminfo.type` and `syminfo.root`. The asset class 𝒞 uses the root
sets **only when `syminfo.type == "futures"`** (EQIDX = ES, MES, NQ, MNQ, YM, MYM, RTY, M2K; ENERGY = CL, MCL; METALS =
GC, MGC, SI; CRYPTO = `syminfo.type == "crypto"`; OTHER = everything else), because by root alone the stock NYSE:CL was
classed as crude oil [ARCH §8.2; E12 R10 pass 2]. `syminfo.type` lists no "cfd" value in the v6 reference, so CFDs
cannot be detected from metadata [ARCH A-33; REG RI-4].

### G. Reliability
The ATR unit holds across roots (7.8-12.3% exceedance at a 10% target) and over time (out-of-sample quarterly mean
absolute deviation 0.4-1.4 pp vs 3.6-41 pp for fixed points) [K4-T2]. Metadata fields are less reliable: KB01 §11
marks `quote_type` as "user override (metadata unreliable)", and `syminfo.volumetype` is often "n/a", which does not mean
"no volume" [KB01 §11; KB02 §8]. [L2]

### H. Failure
- Coarse grids (G < 4): tick-floor and exact-touch effects dominate (§7 T6).
- A changed effective tick (BTC) makes a "minimum tick" rule wrong on old history [K4-T23].
- Negative prices (WTI −$37.63 on 2020-04-20) break log returns and percent normalisers; ATR in price differences stays
  finite [DOC: CFTC staff report, as recorded in KB25 §0 row 7; K4-T12].
- A user who compares a futures chart with an inverted spot chart without knowing the convention reads every high as a
  low. The engine never compares symbols, so this is a user-guide item only (§15 D4).

### I. Validation
KB01 §18 IN-X01 (descriptor fields against exchange specifications, 30 symbols, ≥ 95% agreement) and IN-X02 (Treasury
future vs 10-year yield sign correlation < −0.8). Both need TradingView and are NOT RUN.

### J. APEX integration
- **M02: INCLUDE-CORE** for ATR units, tick floor, G and the futures-only asset class [ARCH §3.1 row 02, §8.2].
- **Quote-type inversion flag, carry flag, open type, adjustment field: not used, because** v1 has no consumer: no
  direction score, no cross-symbol level mapping, no cost model after R-106 (§15 D4).
- Notional, margin and leverage readouts: EXCLUDE (atlas 01 §7 rank 22; KB01 §17 keeps money inside the removed M22).

### K. Sources
[KB01 §1, §6, §11, §17]; [KB23 §2-§4]; [KB24 §0]; [KB25 §0]; [KB26 §0]; [KB27 §0]; [K4-T1, T1b, T1c, T2, T9, T12, T18,
T23]; [atlas 01 §3 "Instrument normalisation layer", §7]; [ARCH §8.2, A-33]; CME contract pages and Pine v6 reference
[DOC, as recorded in KB23 §15 and KB01 §19].

---

## 3. T2 · Futures: expiry, settlement, carry, basis and rolls

### A. Concept
A future expires. A continuous chart symbol (`ES1!`) stitches successive contracts; on an unadjusted chart each switch
prints a jump that nobody traded. The basis F − S converges to zero at expiry. [L1/L3]

### B. Foundation
- Cost of carry, F = S·e^{(r−q)τ}: the textbook no-arbitrage relation [EDU, as recorded in KB23 §5 B and K4-T0; KB01
  §2]. The commodity term structure and its return component are documented in Gorton & Rouwenhorst 2006 [PR,
  search-summary, not opened, as recorded in KB23 §5 B, §15]; that paper is not the source of the formula.
- TradingView continuous symbols are unadjusted by default; back-adjustment is a chart setting or `ticker.modify(...,
  backadjustment.on)`; `syminfo.current_contract` is one value for the whole history, so it cannot mark historical
  rolls [DOC: Pine `ticker`/`syminfo` pages, as recorded in KB23 §5 F].
- ES settles on the 14:59:30-15:00:00 CT VWAP [DOC: CME ES settlement page, as recorded in KB02 §3]. [L3]

### C. Mechanism
In contango the next contract is priced higher, so equity-index rolls print up-jumps on an unadjusted chart. The jump
equals the basis difference between the two contracts (Agent 08 T2 derives D ≈ S·(r−q)·Δτ ≈ 50-67 ES points against a
measured +49.6 to +58.7). [L2/L4]

### D. Mathematics
- ES − SPX as a fraction of spot is linear in time to expiry: R² 0.90-0.99, implied (r − q) 3.34-3.92% [K4-T5].
- MBT − Bitstamp: b/S = 0.53 bp + 5.52%·τ (CI 5.04-6.01%, R² 0.874) [K4-T16; KB27 §0 row 6].
- GC − spot gold ≈ S·r·τ ≈ $34 for two months at 4% with gold at $5,048, about 1.1 hourly ATRs (derived, not tested;
  no spot data) [KB25 §0 row 10]. [L2/L4]

### E. Data
- Roll steps on unadjusted continuous charts: ES +49.6 to +58.7 points (2.0-4.9 ATR1h), NQ +229 to +270 [K4-T5;
  DATA_CATALOG §5.5]; SI +128 bp (+4.4 ATR1h) [KB25 §0 row 2].
- The CL "−228 bp" in KB23's headline is a raw Sunday-reopen jump that includes a weekend move; it is not a roll size
  [KB25 §0 row 2; Agent 08 §19 D15].
- [atlas 01 R4a-T2] lists the roll jumps found in the atlas data (e.g. ES +226 ticks, 3.1 ATR1h). [L1]

### F. Implementation
No roll detector in v1. A roll counts only when its open gap exceeds 4·A (M01 GAP). Agent 08's FE1 found that GAP fires
on 7/7 roll bars at 1m and 6/7 at 5m, but 0/7 at 15m and 5/25 at 1h [FE1]. The user guide therefore recommends a
back-adjusted continuous chart [ARCH §20.1 A-34; MATH F-06; ARCH §12.3 N3 row text, which sits in the M23 section that
R-106 removed; the advice itself is kept as a user-guide line, FM-D7].

### G. Reliability
The carry relation is tight on index futures (R² up to 0.99) and on MBT (0.874). Roll dates and sizes are
vendor-specific: the data lab's 2026-03-16 ES roll day also contaminated the SPX open-slope test (§10 T9) [K6-PD-T4].

### H. Failure
An untraded roll step looks like a liquidity sweep or a gap through every level between the two prices. On 15m and 1h
charts most roll steps are both undetected by GAP and larger than a typical target distance [FE1].

### I. Validation
Agent 08 §16 (FE1) and KB23 §5 I. KB23 K4-X04 (roll step vs basis arithmetic) is NOT RUN.

### J. APEX integration
- **M01: GAP/HOLE only (INCLUDE-CORE); roll detector: not built in v1** [ARCH A-34]. Back-adjusted chart advice: user
  guide (M25 notice text).
- Term-structure state, funding state, settlement and expiry notices: **not used, because** no v1 module consumes them
  (atlas 01 §7 ranks 15, 18, 19, 20 were OPTIONAL or RESEARCH-ONLY).
- Margin and leverage: not used (information only, and M22 is removed).

### K. Sources
[KB23 §5-§7, §15]; [KB01 §2]; [KB25 §0]; [KB27 §0]; [K4-T5, T16]; [atlas 01 §3 "Continuous-contract roll handler",
R4a-T2]; [Agent 08 §3, §16, §19 D1]; [ARCH A-34; MATH F-06]; Gorton & Rouwenhorst 2006 [PR, search-summary, as
recorded in KB23 §15].

---

## 4. T3 · Venues and matching engines

### A. Concept
Where a price is formed decides what a bar's high and low mean. A futures contract trades on one central limit order
book. US equities trade on many lit exchanges and off-exchange venues, and the chart shows a consolidated or a
single-venue tape. Spot FX and crypto trade over the counter or on many venues with no consolidated tape. [L3]

### B. Foundation
- CME Globex assigns each product one of nine published matching algorithms (FIX tag 1142): A Allocation, F FIFO,
  T FIFO with LMM, S FIFO with top order and LMM, C Pro-Rata, K Configurable, O Threshold Pro-Rata, Q Threshold
  Pro-Rata with LMM, V Institutional Prioritization. Pro-rata steps are always followed by FIFO for remainders; SOFR
  futures are the Allocation example [DOC: CME Globex Matching Algorithms, opened, as recorded in KB02 §0 row 1, §2 B].
- US equity off-exchange volume share above 50% from November 2024 (a Nasdaq economist's note), and a June 2026 SEC
  proposal to rescind Rule 611 with no final rule found [KB02 §1; both "search-summary" in KB02].
- Spot FX turns over about $9.6 trillion per day (BIS Triennial 2025) with no consolidated tape; chart "volume" on spot
  is a feed's own activity count [DOC: BIS, search-summary, as recorded in KB24 §0 row 1].

### C. Mechanism
In a continuous double auction an incoming marketable order trades against the best resting prices first, and within
one price by the product's priority rule. Under FIFO (index futures) a resting order at L fills only after every order
ahead of it at L. For an Allocation product a top-order step comes first, then pro-rata with a 2-lot floor, then FIFO
for the remainder [KB02 §2 C-D]. [L3]

### D. Mathematics
- Pro-rata share a_i = Q·q_i/Σq_j, floored. Every pro-rata allocation rounds to zero iff Q·max_i q_i < 2·Σ_j q_j; the
  algorithm is then "FIFO in disguise" for the remainder after any top-order fill (Q = 3 against (5, 5, 5): 0 pro-rata,
  3 FIFO) [KB02 §2 D, `math_checks_resume.py` (g); R10 wording fix].
- FIFO fill of a resting buy at L with Q_ahead contracts ahead: filled iff the cumulative sell-aggressor volume at L is
  at least Q_ahead + own size, or price trades below L; Q_ahead is not observable from OHLCV [KB02 §2 D]. [L4]

### E. Data
None in OHLCV. A 1m bar has no queue, no depth and no aggressor side; KB02 marks queue reconstruction NOT TESTABLE
[K6-EM-T3(d)]. Venue disagreement is measurable only at the level of the tape a chart uses: BTC daily highs and lows
differ between Coinbase and Bitstamp more than closes in 11/11 years (> 100 bp on 18-36% of days in 2015-2017,
0.7-3.3% since 2018) [K4-T15; KB27 §0 row 3]. [L1/L2]

### F. Implementation
Nothing in Pine exposes the matching algorithm, the queue or the venue mix. The engine uses the chart's own tape as the
only truth; on multi-venue instruments the user chooses the venue.

### G. Reliability
The algorithm list is official and per product; the per-product parameters were not opened [KB02 §2 D].

### H. Failure
- A level defined on one venue's extreme (BTC, spot FX, CFDs) may never print on another venue: extremes are the least
  consolidated part of a bar [KB27 §0 row 3].
- A cash-index or ETF chart is a different tape from the future; levels cannot be pasted across them in price
  (KB01 §17 "no cross-mapping of levels").

### I. Validation
KB01 §18 IN-X03 (two providers' index CFDs vs the future) is NOT RUN.

### J. APEX integration
- Matching-algorithm, queue or depth features: **EXCLUDE** (not observable) [KB02 §8].
- The venue enters only through the definition of the outcome: O1 is judged on the chart's own tape (§7 T6).
- No cross-venue or cross-instrument level mapping: INCLUDE-CORE as a rule (M04/M17) [KB01 §17].

### K. Sources
[KB02 §1-§2, §8]; [KB24 §0]; [KB27 §0]; [K4-T15]; CME Globex Matching Algorithms [DOC, opened in KB02]; BIS Triennial
Survey 2025 [DOC, search-summary in KB24]; SEC Rule 611 rescission proposal [DOC, search-summary in KB02]; Nasdaq, Cboe
and SIFMA off-exchange share notes [EDU, industry notes, search-summary in KB02].

---

## 5. T4 · Market states, auctions and settlement windows

### A. Concept
An exchange day is a sequence of states: pre-open, opening auction, continuous trading, closing auction or settlement
window, halt. A bar that straddles a state change mixes two price-formation rules. [L3]

### B. Foundation
- CME: after the 17:00-18:00 ET maintenance halt the Globex re-open goes through Pre-Open and an indicative opening
  price (IOP) auction [DOC: CME Market and Instrument States, as recorded in KB02 §0 row 6].
- NYSE: opening auction at 09:30 with imbalance publication from 08:00; closing auction at 16:00 with the MOC/LOC cutoff
  and imbalance publication from 15:50, D-orders frozen at 15:59:50 [DOC: NYSE auctions page, as recorded in KB02 §3].
- The CME trading day runs 18:00 → 17:00 ET; Sunday 18:00 opens Monday's day [atlas 01 §3 "Trading-day boundary"].
- TradingView aligns "D" to the exchange session; 1H/4H bars align to the session start (CME 18:00 → 4H bars at
  18/22/02/06/10/14) [atlas 01 §3, §6]. [L3]

### C. Mechanism
A call auction clears at one price; trades accumulated during pre-open print at once, so the first bar after a halt can
open with a gap that no continuous trading crossed. Settlement is a 30-second VWAP, not the last trade. [L3]

### D. Mathematics
- Call-auction clearing price p* = argmax_p min(D(p), S(p)); tie-breaks are venue-specific [KB02 §3 D].
- Settlement VWAP = Σ p_i·q_i / Σ q_i over the window; with no trades, the exchange's fallback hierarchy [KB02 §3 D].
- The close of the bar ending at 16:00 ET is only a proxy for ES settlement; its error is bounded by the 30-second
  range around 15:59:45 ET and was **not measured** (no ES tick data) [KB02 §3 D]. [L4]

### E. Data
- The daily halt is visible: 0 bars between 17:00 and 17:59 ET (Monday-Thursday) for ES, YM, RTY and MES; NQ has 1 and
  MNQ 2 single-lot prints stamped 17:00 [K6-EM-T3(a)] (P18 FAIL, minor).
- Weekend gaps are 5-9× daily-halt gaps (median 0.30-0.91 vs 0.06-0.15 ATR1h) [K4-T4].
- The CME holiday halt (12:00 CT stop, usual 17:00 CT reopen) leaves exactly 4.0 h of unscheduled gap and is not
  flagged as a HOLE by the strict "> 4 h" rule (7 reopens on NQ 1h and ES 1h) [ARCH R-60]. [L1]

### F. Implementation
M12 builds the session and halt calendar from IANA home-zone templates; M01's HOLE is a > 4 h gap net of the
template's scheduled breaks [ARCH R-25]. PD/PW/PM come from the symbol's D/W/M bars, so on CME futures the previous
day is the Globex day, overnight included [ARCH R-11; atlas 01 §3]. M11's auction-open tag (KB02 §8, KB04 §8
INCLUDE-OPTIONAL) is not built.

### G. Reliability
The schedules are official. The mapping from schedule to bars is exact only when both boundaries fall on the bar grid
(§10 T9 and E8 B.2).

### H. Failure
- Holidays: two exchange holidays in the sample created 2.4% missing RTH minutes; without a calendar input they look
  like data holes [K6-EM-T3(b)].
- A bar that contains the re-open auction carries the auction's gap; a level "swept" by that gap was never traded
  through in continuous trading. ARCH treats it as a gap-through, never as sweep evidence [ARCH R-7, R-9].
- Settlement-based "previous close" and last-trade close differ; the engine uses neither as a target.

### I. Validation
KB02 §3 I lists the Phase 6 checks (settlement proxy error with tick data; auction-bar flags). NOT RUN.

### J. APEX integration
- Session and halt calendar: **M12 INCLUDE-CORE**; HOLE net of breaks: **M01 INCLUDE-CORE** [ARCH R-25, R-60].
- Gap-through handling of levels jumped by an auction open: **M06 INCLUDE-CORE** [ARCH R-7, R-9].
- Auction-open tag: **not used, because** M11 is OPTIONAL-OFF and has no consumer that needs the tag (§15 D10).

### K. Sources
[KB02 §3, §7, §8]; [K6-EM-T3(a)(b)]; [K4-T4]; [atlas 01 §3, §6]; [ARCH R-7, R-9, R-11, R-25, R-60]; CME Market and
Instrument States, NYSE auctions page, CME ES settlement page [DOC, opened, as recorded in KB02 §9].

---

## 6. T5 · Halts, price limits and circuit breakers

### A. Concept
Exchanges stop or constrain trading when price moves too far or too fast. On bars, these rules show only as missing
minutes, flat runs or a price that stops at a round fraction of the reference. [L3]

### B. Foundation
- **Velocity logic (CME):** a move of a set number of ticks within a set time pauses matching; equity, metal, energy,
  treasury and FX groups go to Pre-Open, others to Reserved. Since 2026-04-05 the ETH reserved state lasts 5 s instead
  of 10 s [DOC: CME Velocity Logic wiki; CME Globex Notice 2026-03-23, opened by the KB02 author; the notice was not
  re-opened by R10].
- **US equity-index futures limits:** overnight hard ±7% from the reference (prior-day 14:59:30-15:00:00 CT VWAP);
  trading continues *at* the limit; a 3.5% dynamic circuit breaker pauses trading for 2 minutes if the market moves 3.5%
  within an hour; day session 7/13/20% downside levels coordinated with the equity market-wide circuit breakers
  [DOC: CME price-limits article 2020-03-23 and FAQ 2020-09-22, as recorded in KB02 §4]. Equities add LULD and MWCB
  [KB02 §4 B]. [L3]

### C. Mechanism
A limit truncates the range: the true "would-be" price is censored. A pause removes minutes. A velocity event lasts
seconds and cannot be seen at 1m. [L3/L4]

### D. Mathematics
Limit-proximity proxy: distance to ±7% of the prior daily close, or of the settlement-based close via
`settlement_as_close.on`; whether that equals the exact settlement reference (a 30-s VWAP) is unknown [KB02 §7]. [L2
proxy of L3]

### E. Data
- No limit day in the sample: the worst measured unadjusted overnight excursion was NQ −6.13% on 2025-04-07; the closest
  approach was probably 2024-08-05 at about −6.3% to −6.6% unadjusted (R10 estimate) [K6-EM-T3(c)] (P20 PASS).
- One trailing-60-minute range exceeded 3.5% (2026-03-23 07:09 ET: ES 3.56%, NQ 3.59%), with **no missing minutes**
  after it, so no visible pause [K6-EM-T3(c)].
- The same day's 07:05 ET 5-minute bar moved CL −13.1% [K4-T3; KB23 §0]. [L1]

### F. Implementation
None in v1. No velocity, DCB or limit-lock detector exists, and none is observable at bar resolution [KB02 §8].

### G. Reliability
The rules are official but parameters change (the 5 s ETH state is from 2026). The bar evidence is a single sample
period with no limit event, so any limit-day behaviour of the engine is untested.

### H. Failure
At a hard limit the "low" is an administrative floor, not a liquidity event. KB02 §8 proposed an `ADMIN_LIMIT` tag so
that such a floor is never ranked as a pool. The engine would rank it like any other swing low.

### I. Validation
KB02 §4 I (Phase 6, NOT RUN); a historical limit day (e.g. 2020-03) on TradingView is the only way to test it.

### J. APEX integration
- Velocity or DCB detection: **EXCLUDE** (sub-minute, not observable).
- Limit-proximity abstention: **not used, because** its consumers M22 and M23 were removed by R-106 (§15 D6).
- `ADMIN_LIMIT` tag in M01/M04: **RESEARCH-ONLY** (never observed in 2023-2026; Phase 6 item FM-X03, §16).

### K. Sources
[KB02 §4, §7, §8]; [K6-EM-T3(c)]; [KB23 §0]; CME Velocity Logic wiki, Globex Notice 2026-03-23, price-limits article and
FAQ [DOC, opened, as recorded in KB02 §9].

---

## 7. T6 · Order types, and what a bar can say about a fill or a reach

### A. Concept
An order type fixes what is guaranteed: price, execution, or neither. A bar records only that trades happened between
its low and high. The question that matters to a DOL engine is narrower than a fill: **when has the liquidity at a level
been taken?** [L3]

### B. Foundation
- Order-type guarantees (market: execution, not price; limit: price, not execution; stop and stop-limit: triggered by a
  trade at or through the trigger; MIT; IOC/FOK; GTC/GTD; OCO and brackets; trailing) [atlas 16 §3 "Order-type model";
  Agent 02 T2 owns queue mechanics].
- A market, FAK or Min-Qty order that would trigger a velocity event is cancelled while the market stays open [DOC:
  CME Velocity Logic, as recorded in KB02 §0 row 3].
- Price-time priority (T3): a trade at L + tick (for an aggressive buyer) is possible only after the visible quantity
  offered at L is exhausted. [L3, with the exceptions in H]

### C. Mechanism
- An **exact touch** (high = L) means at least one trade at L. Under FIFO only the orders at the front of the queue at L
  were filled; a resting order further back may not be.
- A **strict trade-through** (high ≥ L + tick on the tick grid) means continuous trading crossed L: the visible queue at
  L was consumed. This is the bar-level image of "the liquidity at L was taken".
- A **gap-through** (open beyond L) means L was never traded; the level was jumped, typically by an auction re-open
  (T4) or a news bar. [L3/L4]

### D. Mathematics
- Exact-touch share on first returns ≈ k/G with k ≈ 2.1 for G ≥ 8 (median share × G = 2.09, IQR 1.86-2.15 over 12 cells;
  log-log slope −1.07); it saturates on coarse grids [atlas 16 R4a-T5 fit].
- Shortest-path intrabar rule (bull bar O-L-H-C, bear bar O-H-L-C): 0.881-0.887 correct ordering on real bars vs
  0.806-0.807 for the emulator rule, matching the Brownian benchmark 0.887 vs 0.806 [atlas 16 §3, study trade_mgmt]. [L2]

### E. Data
- First returns to confirmed pivot(3) levels, 2026: ES 1m (G 8.4) exact 24.6%, +1 tick 16.2%, ≥ 2 ticks 59.2%,
  gap-through 0.7%; ES 5m 11.0%; ES 15m 5.1%; NQ 1m (G 39) 5.4%; 6E 1m (G ≈ 3) 45.4% [atlas 16 R4a-T5].
- Touch minus trade-through hit-rate gap for random levels: ES 5m +0.82 pp, ES 1h +0.26, NQ 1h +0.05, CL 1h +0.34,
  GC 1h +0.07 [atlas 16 §3, study x1_tv_validation]. [L2]

### F. Implementation
- O1 (the K4 reach label): the displayed best target T is traded through within H; strict trade-through `high > T`
  (BSL) / `low < T` (SSL) on the tick grid; equality is not a hit [ARCH §10.1 O1; E3 A.0].
- M06 keeps a separate Touched state (`high ≥ P − tick and high ≤ P`); a touch never ends a pool's life as a target;
  the first trade-through does [ARCH §6.2; R-2; R-6].
- Alert class 9 ("DOL target reached") uses the same trade-through [ARCH §14 as amended by R-106].
- After R-106 no entry, stop or fill rule is computed: the O7 fill conventions (stop by touch, target by a one-tick
  trade-through, gap fills at the open) have no consumer.

### G. Reliability
The R4a-T5 law is measured on one year of data and 12 cells; the hit-rate gaps are small (≤ 0.82 pp), so the choice
between touch and trade-through barely moves a reach *rate* but changes which bars count as "reached" on coarse grids.

### H. Failure
The trade-through reading of "queue exhausted" fails, or weakens, when:
- the print beyond L comes from an auction (re-open IOP) rather than continuous trading (handled as a gap-through when
  the open is beyond L; not when the auction prints inside the bar's range);
- implied (spread-leg) prices or hidden quantity exist (not observable; Agent 02 T1);
- the tape is one venue of many (BTC, spot FX, CFDs: the queue on another venue may be untouched, T3);
- the grid is coarse (G < 4): one tick beyond L is a large part of an ATR, so a "near miss" by one tick is common.

### I. Validation
atlas 16 §9 / atlas 01 R4A-X01 (the 2.1/G law out of period) and KB22/E17 fill parity; Phase 6.

### J. APEX integration
- **Strict trade-through as the reach definition: INCLUDE-CORE** (M06, M17 outcome, M21 calibration, M24 class 9)
  [ARCH §10.1 O1; E3 A.0]. This role confirms it is the definition with a market-mechanical meaning (§12).
- Entry, stop and bracket fill models: **not used, because** R-106 removed every trade plan (M19, M22, M23).
- Order-type, queue or "fill uncertain" displays: EXCLUDE (no consumer, not observable).

### K. Sources
[atlas 16 §3, §4, §8, R4a-T5]; [KB02 §0, §2]; [Agent 02 T1-T2]; [E3 A.0]; [ARCH §6.2, §12, §14, R-2, R-6]; CME Velocity
Logic [DOC, as recorded in KB02].

---

## 8. T7 · Market-data feeds: what a bar is built from

### A. Concept
A bar is a summary a vendor builds from trades. The vendor decides which trades count (blocks, spreads, EFRPs), which
session the bar belongs to, how it is time-stamped, whether a minute without trades gets a bar, and whether history is
later revised. [L1/L3]

### B. Foundation
- TradingView distinguishes intraday historical, EOD, realtime (possibly delayed) and extended-hours feeds. EOD volume
  can include block and OTC trades that intraday volume lacks; historical and realtime bars come from different feeds
  and can be revised, which TradingView calls an "unavoidable" form of repainting [DOC: Pine "Data feeds" and
  "Repainting" pages, as recorded in KB02 §0 row 11].
- KB02 §6 B lists ten mechanisms by which volume differs between providers: off-book trades (blocks, EFRP, OTC);
  consolidated vs single venue; tick count vs traded quantity; spread legs and implied matches; time stamping and bar
  labelling; session definition (RTH-only vs 23 h, EOD without extended hours); corrections and late prints; delayed or
  partial feeds; continuous-contract construction; bars with no trades (no bar vs a zero bar). Mechanism 10 is the
  subject of FM1 (§13). [L3]

### C. Mechanism
A vendor bar exists only if a trade printed in its interval (the data-lab CME files never contain a zero-volume bar,
[FM1] vol0 column). On a thin contract, quiet minutes simply have no bar, so a count of bars runs slower than the wall
clock. ATR measured per printed bar and a horizon counted in printed bars stay mutually consistent (both are in "trade
time"); the wall-clock meaning of "60 bars" does not. [L1/L4]

### D. Mathematics
- A z-score of log volume is invariant to a constant multiplicative provider factor ε: log(εV) − mean = log V − mean
  [KB02 §6 D]. Hence within-feed, within-slot normalisation is the only comparable volume.
- FM1 stretch of a window of H bars: s = (t_{i+H} − t_i)/(H·tf), on windows with no single step ≥ 45 min (§13). [L2]

### E. Data
- The project's "second vendor" was byte-identical to the first (OHLCV 100% equal on 29,427 and 40,965 matched
  minutes), so cross-provider disagreement could not be measured [K6-EM-T1] (P15 FAIL, premise false).
- Σ1m volume = 1h volume within 1% in 100% of full hours for ES and NQ (exact in 99.86%) [K6-EM-T2] (P17 PASS).
- Missing minutes: ES and NQ 0.000% of RTH and 0.005% of ETH minutes once two holidays are excluded; YM ETH 0.7%, RTY
  ETH 1.6%, CL ETH 2.0%, MBT ETH 12.6% [K6-EM-T3(b)].
- **[FM1]** Share of 60-bar 1m windows lasting > 1.1 × 60 minutes: ES, NQ, MES, MNQ, NQL 0.0%; YM, MYM 1.1%; RTY 3.7%;
  CL 4.0%; GC 1.1%; 6E 4.7%; SI 6.3%; MBT 12.5%; ZC, ZS, ZM, ZW 39.9-51.8% (RTH starts 0.0-9.7%); M6B 96.3%; QG 92.0%. The
  Bitstamp BTC file is the opposite convention: it fills quiet minutes with flat zero-volume bars (0.31% of its last
  year), so it shows no stretch at all. [L1/L2]

### F. Implementation
- M10 volume trust wFeed: 1.0 for futures; 0.4 for `volumetype == "tick"` or type "forex"; 0 for "index", "economic",
  "fundamental"; 0.6 for every other type. "n/a" is not a gate, and there is no "cfd" test [REG VLM-01; MATH F-22;
  ARCH A-33].
- `delayedLive` is display-only in M01 [ARCH §3.1 row 01].
- H, ETA50 and every engine window are counted in bars and labelled in bars [ARCH §8.5].

### G. Reliability
The vendor facts are measured on one vendor. Whether TradingView's own feed skips or fills quiet minutes was not checked
here (§16 U8).

### H. Failure
- Cross-chart volume comparisons are meaningless across feeds; EOD vs intraday volume differ by design.
- On thin 1m series the user reads "60 bars" as an hour; FM1 shows the median 60-bar window on M6B lasts 1.68 hours and
  the 90th percentile 2.97 hours.
- Revised history (vendor corrections) changes past bars; the engine's confirmed-bar discipline limits but cannot remove
  that exposure [KB02 §7].

### I. Validation
KB02 §6 I and §8: cross-provider volume (needs a genuinely independent source), Phase 6. FM1 Phase 6 extension: reach
rates of identical d and H on thin vs liquid roots (FM-X01, §16).

### J. APEX integration
- Volume provenance and within-slot normalisation: **M10 INCLUDE-CORE** [KB02 §8; KB01 §17].
- Bar-count horizon: **M17 INCLUDE-CORE as is** (consistent with ATR per printed bar and with the p₀ prior); clock
  conversion: **not used, because** the prior and the calibration are fitted in bars; the user guide carries the FM1
  statement (§14 FM-D15).

### K. Sources
[KB02 §5-§8]; [K6-EM-T1, T2, T3(b)]; [REG VLM-01; MATH F-22; ARCH A-33, §8.5]; [FM1]; Pine "Data feeds", "Repainting"
[DOC, as recorded in KB02 §9].

---

## 9. T8 · Price discovery: the efficient price, information shares and lead-lag

### A. Concept
Price discovery is the process by which new information enters the price. The standard model writes each observed
price as one common efficient price plus market-specific noise: p_i = m + s_i, with m a martingale. [L4]

### B. Foundation
- Information shares (Hasbrouck 1995) and component shares (Gonzalo & Granger 1995) measure which market leads in a
  cointegrated system; the information leadership share combines them (Yan & Zivot 2010; Putniņš 2013) [PR, as recorded
  in KB04 §10].
- E-mini futures dominate S&P 500 and Nasdaq-100 discovery at one-second resolution (Hasbrouck 2003); by 2011 the
  ES-SPY arbitrage window lasted a median 7 ms, down from 97 ms in 2005 (Budish, Cramton & Shim 2015) [PR, abstract or
  excerpt, as recorded in KB04 §0 row 2].
- The Epps effect: measured correlation falls at short sampling intervals because of asynchronous prices (Epps 1979)
  [PR, as recorded in KB04 §10].
- Historical futures-lead-spot estimates: 20-45 minutes in 1984-85 (Kawaller, Koch & Koch 1987), about 5 minutes by
  1990 (Stoll & Whaley 1990) [PR, via the study, as recorded in KB04 §5]. [L4]

### C. Mechanism
Arbitrage ties linked prices within the time it takes to trade both; any lead lives below that time. At ≥ 1m bars the
lead is averaged away, and what remains of a cross-correlation at non-zero lag is a leak of contemporaneous correlation
through each series' own autocorrelation. [L4]

### D. Mathematics
- Under pure noise, CS = s₂²/(s₁² + s₂²) [KB04 §2 D]; CS = α₂/(α₂ − α₁) in the VECM.
- Epps with staleness s: E[ρ̂(Δ)] ≈ ρ·(1 − s/Δ) [KB04 §3 D].
- Leak through own ACF: ρ_xy(k) ≈ ρ_xy(0)·φ_y(k) [KB04 §3 D].
- Weighted price contribution WPC_s = Σ_d sign(R_d)·r_{d,s}/Σ_d |R_d| [KB04 §4 D]. [L4]

### E. Data
- **ES/NQ 1m (required test):** ρ(0) = 0.949 [0.943, 0.954] on 83,841 minutes; largest non-zero lag ρ(−1) = −0.023;
  no Holm rejection; asymmetry A = −0.007 [−0.018, 0.003]; lagged NQ *worsens* the ES forecast out of sample (R² vs own
  lags −0.00064); median forecast effect 0.19 tick; all 20 lags within 0.74 HAC SE of the leak band (R10)
  [K6-PD-T1] (P1-P7 PASS).
- Epps curve 0.949 → 0.963 from 1 to 60 minutes; implied staleness ≈ 0.9 s (ES/NQ), 0.5 s (ES/MES), 4.3 s (MBT/BTC)
  [K6-PD-T1].
- **IS/CS unidentified at 1m:** ES vs MES IS bounds [0.004, 0.999]; CS 0.682 flips 0.45 → 0.84 between halves; the two
  prices differ by 0 ticks on 59% of minutes and the difference has AR(1) 0.016; ILS 0.194 where the truth is 0.5 in a
  pure-noise simulation [K6-PD-T2; K6-MATH-2ii].
- **Intermarket at 1m-1h (E11 C1):** 10 pairs, OOS R²_rel −0.0012 to +0.0032; smallest Holm p 0.16; the reference moves
  the prediction by 0.07-0.08 ticks for ES/NQ at 1m [E11 §0 C1, §7.1].
- **Crypto staleness:** MBT ← Bitstamp BTC OOS R² over own lags +0.0166, the reverse +0.0053: the thin future
  error-corrects toward spot. This is staleness, not an exploitable lead [K6-PD-T5] (P26 PASS). [L2]

### F. Implementation
Nothing is computed in Pine. The engine's only use of discovery theory is its null: the Expected Path is flat at the
last confirmed close (martingale), and no lagged reference series enters any score [ARCH §0 item 7; §9; M15 rule].

### G. Reliability
The nulls are pre-registered, Holm-corrected and out of sample; they replicate the literature's statement that
discovery leads live far below one minute.

### H. Failure
- Treating a contemporaneous correlation (0.95) as a lead.
- Reading a thin market's error-correction toward a liquid one as "the liquid market leads": it is staleness [K6-PD-T5].
- Estimating IS/CS from bars: unidentified, and the midpoint looks precise while meaning nothing [K6-PD-T2].

### I. Validation
KB04 §9 PD-X01..X0n (tick-data IS/CS offline; Phase 6). NOT RUN.

### J. APEX integration
- Martingale baseline: **M20/M21 INCLUDE-CORE** (the path is OFF by default after R-106; the baseline still defines
  the cone and the K4 comparison).
- Lagged-intermarket directional features: **EXCLUDE** (M14/M18) [KB04 §8; E11 C1]; registry rule in **M15**.
- IS/CS/ILS in Pine: **EXCLUDE**; offline with ticks: RESEARCH-ONLY.

### K. Sources
[KB04 §1-§3, §5, §8, §10]; [K6-PD-T1, T2, T5; K6-MATH-2ii]; [E11 §0, §7.1]; Hasbrouck 1995, 2003; Gonzalo & Granger
1995; Yan & Zivot 2010; Putniņš 2013; Budish, Cramton & Shim 2015; Epps 1979; Kawaller, Koch & Koch 1987; Stoll &
Whaley 1990 [PR, as recorded in KB04 §10].

---

## 10. T9 · The clock of discovery: cash open, overnight session, releases and events

### A. Concept
Information does not arrive uniformly. Exchange schedules (cash open and close, settlement, halts) and scheduled
releases (08:30 data, 10:00 data, FOMC at 14:00) concentrate variance in known windows. A cash index's "open" is a
computed value, not a traded price. [L3]

### B. Foundation
- Most close-to-open discovery happens pre-open; 74% of it in Barclay & Hendershott 2003 [PR, as recorded in KB04 §4 B];
  pre-opening price formation in Biais, Hillion & Spatt 1999 and Cao, Ghysels & Hatheway 2000 [PR, as recorded in KB04
  §10].
- Index providers enter unopened components at the previous close in the first index values [DOC: CME and S&P DJI method
  pages, as recorded in KB04 §0 row 6].
- Release schedules (BLS, Fed) are official; Pine has no event calendar, so the list is user-entered [KB29 §0;
  ARCH §11.3]. [L3]

### C. Mechanism
The cash open releases information accumulated overnight in stocks that could not trade; futures already priced part of
it, so the futures variance concentrates at the open without a predictable sign. A release minute is a variance shock
with no predictable direction in this project's data. [L2/L4]

### D. Mathematics
- Unbiasedness: R_d = a_t + β_t·r_d(t) + e, where R_d is the full-day return and r_d(t) the return from the day's start
  to t; under a martingale β_t = 1 at every checkpoint [KB04 §1 D].
- Variance share of slot s: VS_s = Σ_d r_{d,s}² / Σ_d Σ_s r_{d,s}²; WPC as in T8; WPC measures a slot's share of the
  day's direction, VS its share of activity [KB04 §4 D].
- Jump intensity J: a minute's move relative to the previous 10 minutes, not absolute volatility (in mean 1m range the
  08:30 minute ties the cash open, 14.1 vs 14.0 bp; in median range it ranks only 95th) [KB29 H1-0830, R10]. [L2]

### E. Data
- 09:30-10:00 ET has the largest variance share of all 46 Globex half-hours in every sample: NQ 2023/24/25 12.0 / 12.4 /
  11.4%, ES and NQ 2026 10.9 / 14.0% (uniform 2.2%) [K6-PD-T3] (P10 PASS in 5/5).
- The overnight session (18:00-09:30) contributes WPC 0.26-0.34, every CI excluding 0 [K6-PD-T3].
- β_t CIs contain 1 in 29/30 checkpoints (exception NQL 2023 at 15:00: 1.052 [1.008, 1.096], about chance) [K6-PD-T3].
- 08:30 slot variance share 2.4-6.5%, unstable by year [KB04 §8]; 08:30 ET minute J = 4.44 [4.04, 4.84], rank 1 of
  1,020, on ordinary days too [KB29 H1-0830].
- Release-minute variance ratios: CPI 35.0 [19.8, 58.8], NFP 18.5 [10.1, 31.4], FOMC 39.8 [19.6, 73.0] [KB29 H2].
  Pre-FOMC drift and first-move direction were not supported [KB29 §0].
- Cash-open drive: +10.6 to +14.3 pp residual reach in each NQL year, read as variance timing, not a drive [E8 B.0 H3a].
- SPX open captured 0.710 [0.626, 0.767] of the ES 16:00→09:30 move as registered; 0.743 [0.701, 0.774] without the
  2026-03-16 roll day; close-to-close 0.982, or 1.005 without the roll day [K6-PD-T4, R10-R1]. In older SPX history the
  open equals the prior close on 95-98% of days (1999-2005) [KB26 §0 row 3].
- On GOOG daily, the overnight return is 38% of daily return variance (IXIC 25%) [K4-T10; KB26 §0 row 1]. [L1/L2]

### F. Implementation
- M12: IANA home-zone templates, slot index, THIN_WINDOW; session levels EXACT only when both boundaries are on the bar
  grid, else APPROX (or exact via intrabars) [ARCH §3.1 row 12; E8 B.2; KB30 §4].
- M21: K4 is also calibrated in the current session bucket (e′), because the time-of-day *level* effect is the only E3
  secondary effect that survives every R10 correction [ARCH §10.5 (e′)].
- M14: manual event list, tier A-FOMC / A / B; EMPTY and STALE states, parse count; after R-106 its outputs feed alert
  class 13 and the display, never a score [ARCH §11.3, §14; R-30; R-85].
- No computed-open label exists for cash indices (§15 D5).

### G. Reliability
The cash-open variance peak is the most stable clock fact in the project (5/5 samples). The 08:30 slot share is unstable
by year; release effects rest on 24-34 events per type.

### H. Failure
- Assigning a sign to a clock window (killzone "drives", pre-FOMC drift): unsupported [E8 B.0; KB29 §0].
- Session levels computed by bar-open or overlap membership on a grid that does not contain both boundaries: wrong on
  50-95% of days (1H NY AM on 80.2% of 764 NQ days) [KB30 §0 row 2; E8 B.2].
- On a cash-index chart, the first bar's open is stale; a gap, FVG or "opening range" built on it is partly synthetic
  [KB26 §0 row 3; KB04 §8].
- An empty event list must read "event risk unknown", not "no events" [ARCH R-30].

### I. Validation
KB04 §9, KB29 Phase 6 list; E8 R10 reproduced the clock results. PT-X03 (Baltussen momentum, ES 2010-2026) NOT RUN.

### J. APEX integration
- Clock-time templates and exactness: **M12 INCLUDE-CORE**.
- Time of day as a calibration level, never a direction: **M21 INCLUDE-CORE** (bucket e′).
- Overnight session inside the discovery day: **M12/M13 INCLUDE-CORE** (PD levels on the Globex day).
- Events as variance only: **M14 INCLUDE-CORE** (manual list, empty by default).
- Cash-index computed-open label: **RESEARCH-ONLY** here, against KB04/KB26 INCLUDE-CORE (§15 D5).
- Intraday momentum, pre-FOMC drift, release direction: **EXCLUDE**.

### K. Sources
[KB04 §1, §4, §6, §8]; [KB26 §0]; [KB29 §0, H1-0830, H2]; [KB30 §0, §4]; [K6-PD-T3, T4]; [K4-T10, K4-T17]; [E8 B.0,
B.2]; [ARCH §10.5, §11.3, §14, R-30, R-85]; Barclay & Hendershott 2003; Biais, Hillion & Spatt 1999; Cao, Ghysels &
Hatheway 2000; Barclay & Warner 1993 [PR, as recorded in KB04 §10]; CME and S&P DJI index method pages [DOC, as
recorded in KB04].

---

## 11. T10 · Market participants: observable versus inferable

### A. Concept
Markets are made of participants with different horizons and motives (16 groups in KB01 §13: dealers and market makers,
HFT, CTAs, hedgers, asset managers, retail, and others). An OHLCV indicator sees none of them. [L1 for the absence]

### B. Foundation
- CFTC Commitments of Traders: Tuesday positions, released Friday 15:30 ET, classified by self-reported business purpose;
  the CFTC states it does not know the specific reasons for traders' positions [DOC: CFTC explanatory notes, opened, as
  recorded in KB01 §12, §15].
- The regulator's audit-trail taxonomy groups accounts by behaviour (Kirilenko et al. 2017: HFT 16 accounts, 28.57% of
  volume in their Panel B) and is not public [PR, excerpt, as recorded in KB01 §12].
- HFT and liquidity provision: Brogaard, Hendershott & Riordan 2014 (RFS 27(8)); Menkveld 2013 (JFM 16(4)) [PR, as
  recorded in KB01 §19].
- Intraday momentum attributed to dealer gamma hedging and to late-informed trading: Baltussen, Da, Lammers & Martens
  2021 (JFE 142(1)); Gao, Han, Li & Zhou 2018 (JFE) [PR, as recorded in KB01 §19].
- Retail CFD accounts: 74-89% lose money [DOC: ESMA, as recorded in KB01 §10]. [L3]

### C. Mechanism
Participants' actions aggregate into prices and volumes; the mapping back from a bar to who acted is not identified.
Stories of the form "smart money swept retail stops" assign identity and intent to an L1 event. They are L5. [L5]

### D. Mathematics
Micro share s = c/(c + 10), where c is the ratio of micro to parent contract counts (one micro = one tenth of the
notional): c = 0.94 → 8.6%, c = 3.71 → 27.1% [KB01 §14 D]. [L4]

### E. Data
- **Micro share by hour [K6-PA-T1]** (P21 FAIL, opposite sign to the registered "retail hours" guess): MES/ES 8.2% in
  RTH vs 14.1% in Asia hours; MNQ/NQ 26.0% vs 32.0%; minimum at 15:30-16:30 ET (MES 4.7-4.9%, MNQ 18.7-19.0%).
- **Last-half-hour momentum [K6-PA-T2]** (P22 FAIL): NQL in-sample b −0.0095 (t −0.93); out of sample b −0.0126
  (t −0.46), sign-hit 0.44; the Gao form (post-hoc) is null too; the 2026-03-16 roll day leaves it null.
- **Positioning (study, non-final):** COT does not predict E-mini direction over 723 weeks (t −0.3, +1.4); dealer-gamma
  estimates predict range, not direction (t −10.8, incremental to VIX-implied σ); crypto funding: +5.2 ± 2.1 pp
  buy-side-first when shorts are crowded [KB01 §15]. [L2, non-final where marked]

### F. Implementation
Nothing. No participant, positioning or options-derived input exists in v1. KB01 §17 rated COT and gamma as
display-only INCLUDE-OPTIONAL / RESEARCH-ONLY; ARCH builds neither (§15 D9).

### G. Reliability
The nulls are on long samples (723 weeks) or pre-registered; the one positive (crypto funding, +5.2 pp) is from the
non-final study and was not replicated in the engine's experiments.

### H. Failure
- Labelling an L1 event with an L5 actor ("institutions", "retail trapped", "dealers pinned").
- Reading the micro share as a retail share: who trades micros is not observable [KB01 §14].
- Using COT before its Friday 15:30 ET release time: look-ahead [KB01 §18 PT-X01].

### I. Validation
KB01 §18 PT-X01..X03 (COT timestamps; micro-share decomposition; Baltussen on ES 2010-2026). NOT RUN.

### J. APEX integration
- Any participant-intent label: **EXCLUDE in every module** (L5) [KB01 §17; spec §2.2].
- COT or gamma display: **not used, because** v1 has no positioning feed and the evidence is null for direction.
- Micro-share "retail" signal: **EXCLUDE**. Within-slot volume normalisation (composition differs by slot): **M10
  INCLUDE-CORE** [KB01 §17].

### K. Sources
[KB01 §12-§17, §19]; [K6-PA-T1, T2]; CFTC COT notes [DOC, opened]; ESMA [DOC]; Kirilenko et al. 2017 [PR, excerpt];
Brogaard, Hendershott & Riordan 2014; Menkveld 2013; Baltussen et al. 2021; Gao et al. 2018; Moskowitz, Ooi & Pedersen
2012 [PR, as recorded in KB01 §19].

---

## 12. Cross-cutting synthesis

### 12.1 The observability ladder

Each market fact sits at the highest evidence level a bar can carry for it. The level decides whether, and through
which door, it may enter the engine.

| Market fact | What the bar shows | Highest level reachable from OHLCV | Door into the engine | Module |
|---|---|---|---|---|
| Tick grid, multiplier | prices on the grid | L1 (metadata) | Unit | M02 |
| Volatility scale | ranges | L2 (ATR) | Unit | M02, M09 |
| Session schedule, halts, holidays | missing bars, bar times | L1 + L3 (published rule) | Clock, integrity | M12, M01 |
| Scheduled releases | a variance spike at a known minute | L2 (variance ratio) + L3 (calendar, user-entered) | Clock | M14 |
| Queue exhausted at L | a trade one tick beyond L | L3 (strict trade-through) | Outcome | M06, M21 |
| Exact touch at L | high = L | L1, but fill unknown | none as an outcome (Touched state only) | M06 |
| Roll, outage, vendor splice | a jump or a hole | L1 (only beyond the GAP/HOLE thresholds) | Integrity | M01 |
| Auction price at the re-open | an opening gap | L1 (gap); the IOP itself is not in bars | Integrity (gap-through) | M06 |
| Settlement | nothing exact | L4 proxy (16:00 bar close) | none | — |
| Price limit, velocity pause, DCB | a flat run or nothing | L4 at best | none | — |
| Lead-lag between linked markets | a contemporaneous co-move | L2 (null at ≥ 1m) | none | — |
| Information share (IS/CS) | not identified | L4, unidentified | none | — |
| Volume by provider | one feed's number | L2 within one feed only | Within-feed normalisation | M10 |
| Who traded, and why | nothing | L5 if claimed | none | — |

The rule this role draws from the ladder: **a market fact enters the engine only at L1-L3, and only through a door
that does not carry direction.** Every L4 fact (settlement proxy, limit proximity, information shares) and every L5
story stays out.

### 12.2 Why "draw on liquidity" is well defined only as a trade-through

"Liquidity" at a level, in practitioner usage, is resting orders: limit orders and stop orders clustered beyond swing
points and session extremes [PH; KB07/KB08 and Agent 03 own the hypothesis]. Whose orders and how many is L5. What the
exchange guarantees is narrower and observable (T3, T6): under price-time priority, a trade one tick through L means the
visible quantity resting at L was consumed. So the only definition of "the draw was delivered" that (a) is an exchange
event, (b) can be read from a bar, and (c) does not depend on a story about who rested there, is the strict
trade-through. The engine's O1 is that definition [ARCH §10.1 O1; E3 A.0]. Its known leaks are listed in T6 H: auction
prints, implied and hidden liquidity, multi-venue tapes, coarse grids.

### 12.3 Where a convention changes what a bar means

Three conventions change the meaning of bars without any warning on the chart. None is a direction; each needs a user
disclosure.

| Convention | Size | How often | Engine defence | Disclosure |
|---|---|---|---|---|
| Unadjusted continuous futures | ES roll +49.6 to +58.7 points (2.0-4.9 ATR1h) [K4-T5] | Quarterly | GAP catches it on 1m-5m only [FE1] | "Use a back-adjusted chart" [ARCH N3 text; Agent 08] |
| Computed open on cash indices | the open captures 0.71-0.74 of the overnight futures move [K6-PD-T4] | Every session on index charts | none | §15 D5: say that opening gaps and FVGs on cash-index charts are partly synthetic |
| Trade clock on thin series | median 60-bar 1m window 1.37-1.68 h on the four thinnest series [FM1] | Continuous on thin 1m charts | none needed (bars are consistent internally) | "H and ETA are in bars; on thin 1m charts bars run slower than the clock" |

### 12.4 One answer to "what does the engine know about the market?"

It knows the tick and the ATR scale of the chart's own instrument, the exchange calendar of its home zone, which bars
are missing or jumped, and whether price traded through a level. It does not know who traded, why, on which venue first,
how deep the book was, or whether a limit or pause intervened. The sources agree on that boundary; the conflicts in
§15 are about how much of the calendar and descriptor machinery to build, not about where the boundary lies.

---

## 13. Check FM1: how long is an H = 60 bar horizon in clock time?

**Question.** A vendor prints a bar only when something trades (T7). The engine counts H, ETA50 and every window in bars.
How far do 60 bars drift from 60·tf minutes inside open trading, by instrument and session?

**Definitions (stated before the run).**
- For a window starting at bar i: span = t_{i+60} − t_i; stretch s = span/(60·tf).
- Excluded: windows with any single step ≥ 45 minutes (daily halt, weekends, holidays, long holes), so the check measures
  only missing prints inside open trading.
- Reported: share with s > 1.10 and > 1.50, median and 90th percentile, for all windows and split by start time (RTH =
  09:30-16:00 ET weekdays; ETH = all other starts). Auxiliary: share of zero-volume bars, to tell a "skip" vendor from a
  "fill" vendor.
- Data: every `*_1m.csv.gz` and `*_5m.csv.gz` file in `apex/validation/data/` (57 series each; mostly 2026-01-20 →
  2026-04-15; NQL 2022-12-26 → 2025-12-12; BTC Bitstamp last 365 days).

**Command.**
```
python3 apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/fm1_bar_clock_horizon.py \
    > apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/fm1_bar_clock_horizon.out.txt
```
(about 20 s; output in `fm1_bar_clock_horizon.out.txt` beside the script).

**Results, 1m (selected rows; all 57 in the output file).**

| Series | Share s > 1.10 | Share s > 1.50 | Median s | p90 s | RTH starts > 1.10 | ETH starts > 1.10 |
|---|---|---|---|---|---|---|
| M6B | 96.3% | 61.1% | 1.68 | 2.97 | 95.5% | 96.7% |
| QG | 92.0% | 55.3% | 1.60 | 3.68 | 91.9% | 92.0% |
| NKD | 85.7% | 38.8% | 1.40 | 1.97 | 82.2% | 87.1% |
| E7 | 82.6% | 39.2% | 1.37 | 2.57 | 78.1% | 84.8% |
| MET | 77.1% | 36.1% | 1.32 | 2.30 | 56.1% | 90.6% |
| ZC | 51.8% | 23.5% | 1.12 | 2.17 | 4.1% | 79.7% |
| ZS | 39.9% | 14.2% | 1.05 | 1.68 | 0.0% | 57.6% |
| ZN | 17.9% | 2.0% | 1.00 | 1.22 | 0.1% | 25.8% |
| MBT | 12.5% | 4.0% | 1.00 | 1.13 | 5.3% | 15.7% |
| SI | 6.3% | 0.1% | 1.00 | 1.07 | 1.3% | 8.5% |
| 6E | 4.7% | 0.2% | 1.00 | 1.05 | 0.6% | 6.4% |
| CL | 4.0% | 0.3% | 1.00 | 1.02 | 0.5% | 5.4% |
| RTY | 3.7% | 0.0% | 1.00 | 1.03 | 0.0% | 5.2% |
| GC | 1.1% | 0.5% | 1.00 | 1.00 | 1.3% | 1.0% |
| YM | 1.1% | 0.0% | 1.00 | 1.02 | 0.0% | 1.6% |
| ES, NQ, MES, MNQ, NQL | 0.0% | 0.0% | 1.00 | 1.00 | 0.0% | 0.0% |
| BTC (Bitstamp, fills quiet minutes) | 0.0% | 0.0% | 1.00 | 1.00 | 0.0% | 0.0% |

Over all 57 1m series: median share > 1.10 is 22.0%; 10 series exceed 50%; 19 are below 5%. At **5m** the median share
is 1.9%; only MET exceeds 50% (58.7%); 36 of 57 are below 5%. Zero-volume bars: 0.00% in every main-vendor CME file;
0.31% in the Bitstamp BTC 1m file (quiet minutes filled with flat bars). [L1/L2]

**Reading.**
1. On the engine's research-calibrated instruments (EQIDX and ENERGY futures, where the RESEARCH prior cell applies at
   ≤ 900 s) the stretch is negligible: ≤ 4.0% of windows at 1m (CL 4.0%, RTY 3.7%, MCL 2.2%, M2K 1.7%, YM 1.1%, ES/NQ/MES/MNQ 0.0%) and ≤ 2.4% at 5m
   (M2K 2.4%; ES, NQ, CL 0.0%).
   The fitted prior is therefore not exposed to the trade clock.
2. Thin 1m series run on a trade clock: the median 60-bar window lasts 1.3-1.7 hours on M6B, QG, NKD, E7 and MET, and
   the 90th percentile up to 3.7 hours (QG). Grains are clock-true in RTH and stretched overnight.
3. ATR per printed bar and H in printed bars are consistent with each other, and with p₀ = 2Φ(−d/(0.625·√H)), if the
   series is a random walk in trade time. Whether reach rates on thin roots match the prior in bars or in clock time is
   **not tested here** (FM-X01, §16).
4. Vendor conventions differ: a "fill" vendor (Bitstamp file) shows no stretch but adds flat zero-volume bars, which
   lower ATR instead. The convention of TradingView's own feed was not checked (§16 U8).

**Caveats.** One vendor, about three months for most roots; the 45-minute exclusion also drops unscheduled holes
between 45 min and 4 h; the `_SK` rows come from a second source that the data catalog already flags as a different
series (SIL_SK and SIL share no close on 2,507 common minutes; MNQ_SK has 22.2% zero-volume bars), so they are not used in
the reading.

---

## 14. Decisions for APEX

| # | Decision | Module | Evidence | Level |
|---|---|---|---|---|
| FM-D1 | All distances in ATR with a tick floor; G = A/tick gates fine-grid logic; no point, pip, dollar or percent constants | M02 (INCLUDE-CORE) | K4-T1, T2, T18; KB23 §0; KB24 §0; KB27 §0 | L2 |
| FM-D2 | Asset class 𝒞 from `syminfo`, root sets only for `syminfo.type == "futures"` | M02 (INCLUDE-CORE) | ARCH §8.2; E12 R10 pass 2 (NYSE:CL) | L3 |
| FM-D3 | KB01's other descriptor fields (quote_type, carry, open_type, adjustment): not built in v1; the user guide states the inverted-quote and adjustment conventions | — (not used, no consumer) | KB01 §11, §17; KB24 §0 row 5; §15 D4 | L3 |
| FM-D4 | The reach outcome is a strict trade-through on the tick grid; a touch is a separate lifecycle state | M06, M17, M21, M24 (INCLUDE-CORE) | E3 A.0; ARCH §10.1 O1; atlas 16 R4a-T5; §12.2 | L3 |
| FM-D5 | Exchange-clock session templates in IANA home zones; membership by the runtime exactness test with EXACT/APPROX; never overlap, contained or midpoint rules | M12 (INCLUDE-CORE) | E8 B.2 rule 4; KB30 §4; ARCH §3.1 row 12 | L3 + L2 |
| FM-D6 | HOLE = gap > 4 h net of scheduled breaks; GAP = open gap > 4·A; no roll, limit or velocity detector | M01 (INCLUDE-CORE; detectors EXCLUDE) | ARCH R-25, R-60, A-34; MATH F-06; FE1; KB02 §8 | L1 |
| FM-D7 | Back-adjusted continuous chart recommended in the user guide | M25 notice / guide | K4-T5; FE1; ARCH N3 text | L1 |
| FM-D8 | Volume trust by feed type; within-feed, within-slot normalisation only; "n/a" is not a gate | M10 (INCLUDE-CORE) | REG VLM-01; MATH F-22; KB02 §6, §8; KB01 §14 | L2 + L3 |
| FM-D9 | Time of day enters only as a calibration level (bucket e′) and a slot index, never as direction | M12, M21 (INCLUDE-CORE) | K6-PD-T3; E8 B.0; ARCH §0 item 1, §10.5 | L2 |
| FM-D10 | Martingale baseline: the only path is flat at C_t (OFF by default after R-106) | M20, M21 (INCLUDE-CORE) | K6-PD-T3 β_t; E1 0/99; ARCH §9 | L4 model, L2 support |
| FM-D11 | No lagged-intermarket feature at ≥ 1m without a pre-registered OOS win over own lags; reference readout OFF | M15 rule, M14 | K6-PD-T1; E11 C1 | L2 null |
| FM-D12 | Scheduled releases only as variance and a manual list; EMPTY/STALE means "event risk unknown" | M14, M24 class 13 (INCLUDE-CORE) | KB29 H1, H2; ARCH §11.3, R-30, R-85 | L2 + L3 |
| FM-D13 | Participant, positioning and options-derived labels: none, anywhere | all (EXCLUDE) | KB01 §12-§17; K6-PA-T1, T2 | L5 |
| FM-D14 | Limit-proximity abstention: not used (consumers removed by R-106); `ADMIN_LIMIT`: RESEARCH-ONLY until a limit day is tested | — / M01, M04 research | K6-EM-T3(c); KB02 §8; §15 D6 | L3 rule, L2 proxy |
| FM-D15 | H, ETA50 and windows stay in bars; the user guide states the FM1 trade-clock caveat for thin 1m charts | M17 (as is), guide | FM1 | L1/L2 |
| FM-D16 | Cash-index computed-open label: RESEARCH-ONLY; the user guide says opening gaps and FVGs on cash-index charts are partly synthetic | guide; M01/M02 research | K6-PD-T4; KB26 §0 row 3; §15 D5 | L2 |
| FM-D17 | Matching, queue, depth, velocity-event and IS/CS features: none | — (EXCLUDE) | KB02 §8; K6-PD-T2; K6-EM-T3(d) | not observable |

---

## 15. Disagreements

The architecture governs the engine. Each row states both readings openly. D2, D3 and D11 are disagreements on a
fundamental definition (what a session level is; what counts as a data break; whether a horizon counts bars or clock
time); they are stated here, not resolved silently.

| # | Topic | Other reading | Engine reading (governs) | Comment from this role |
|---|---|---|---|---|
| D1 | Roll handling | atlas 01 §7 rank 5 (roll detection INCLUDE-CORE, M01/M21) and KB23 §5 J ("M01 INCLUDE-CORE (roll handler)") | No roll detector in v1; a roll counts only as GAP > 4·A [ARCH §20.1 A-34; MATH F-06] | Fully argued in Agent 08 §19 D1 with FE1. Agreed: the residual is a disclosure (back-adjusted charts) |
| D2 | **Session membership (definition)** | atlas 01 §3 and §7 rank 2: "overlap membership, coverage guard" (a bar belongs to a window if `[time, time_close)` overlaps it) | Runtime exactness test; EXACT when both boundaries lie on the bar grid (or via intrabars), APPROX otherwise; "never use overlap, contained or midpoint rules" [E8 B.2 rule 4; KB30 §4 F-23; ARCH §3.1 row 12] | E8 measured that no membership rule is exact off-grid and overlap does not dominate bar-open (overlap cuts 1h NY AM error to 28.3% but makes OR15 wrong on 91.9%). The engine's reading is the measured one |
| D3 | **Data break (definition)** | atlas 01 §7 rank 3: gap-bar detector at ≥ max(2·tf, 30 min); KB02 §7: a bar gap ≥ 2 min in active hours is a candidate pause | HOLE = > 4 h net of scheduled breaks [ARCH R-25]; the 4.0 h CME holiday halt is not a HOLE [R-60] | Short gaps are not breaks for the engine. FM1 shows they are common on thin 1m series (they stretch the horizon, §13); they do not invalidate levels. Agreed, with the FM-D15 disclosure |
| D4 | Instrument descriptor | KB01 §11, §17: nine-field descriptor and the quote-type inversion flag INCLUDE-CORE (M02, M14) | M02 exports TR, A, Ā, G, TV, 𝒞, 𝒢 only [ARCH §3.1 row 02] | The inversion flag protects cross-symbol comparison and direction labels; v1 has neither (E11: zero intermarket weight; R-106: no BUY/SELL). No loss now; revisit if any cross-symbol feature is added |
| D5 | Cash-index computed open | KB04 §8 and KB26: "computed-open label; no gap features on cash indices" INCLUDE-CORE (M01, M02) | Not built; opening gaps are OFF by default, chart FVGs are ON [ARCH §8.1; §17.5 ⑥] | A cash-index chart still forms FVGs and PD levels from a stale open. Untested (no intraday cash-index data, KB04 §0 row 7). This role rates the label RESEARCH-ONLY and asks for a user-guide sentence (FM-D16) |
| D6 | Limit-proximity abstention, `ADMIN_LIMIT` | KB02 §8: INCLUDE-OPTIONAL in M22/M23 and in M01/M04; KB01 §16 "abstention near limits" | Not built; R-106 removed M22 and M23 | No limit day in 2023-2026 [K6-EM-T3(c)]; RESEARCH-ONLY (FM-D14) |
| D7 | SPX open slope | KB26 (K4-T17): 0.71 | KB04 R10: 0.743 [0.701, 0.774] without the 2026-03-16 roll day | Evidence question, not an engine question: KB04's roll-free value is the better estimate; no module depends on it |
| D8 | Intrabar order on a bar that touches two barriers | atlas 16 §3: shortest-path rule INCLUDE-CORE (0.881-0.887 correct) | Stop-first in the O7 ledger [ARCH §12.8]; Agent 08 §19 D2 | Moot after R-106 (no ledgers). O2a first-touch geometry is K3 display only |
| D9 | COT and gamma display | KB01 §17: COT display-only INCLUDE-OPTIONAL (M25, M26); gamma regime RESEARCH-ONLY (M09, M16) | Not built | Directional evidence is null; display-only positioning adds an L5 temptation without measured value. Agreed with ARCH |
| D10 | Auction-open tag | KB02 §8 and KB04 §8: INCLUDE-OPTIONAL in M11 | M11 is a profile estimate only; no tag | No consumer after R-106; gap-through handling (M06) already covers the outcome effect of an auction gap |
| D11 | **Horizon and window unit (definition)** | KB02 §8: "Bar-gap awareness: clock time, not bar count" is INCLUDE-CORE (M01, M12); KB02 §7: "time-based features (session clocks, DOL decay, 'minutes since') must use `time`, not `bar_index`" | H, ETA50 and the forecast windows are counted in bars [ARCH §8.2, §8.5]; session windows are clock windows (M12) | Added at verification. FM1 (§13) measured the cost of the bar reading: on the median 1m series, 22.0% of 60-bar windows last more than 1.10 × 60 minutes, and on 10 series more than half do. The engine's reading governs and keeps ATR and horizon in the same trade clock; the disclosure is FM-D15 |

No other disagreement on a fundamental definition was found by this role. Volume trust is consistent across KB02 §8
(no "n/a" gate) and ARCH A-33 / MATH F-22.

---

## 16. What remains unknown

| # | Unknown | Why it matters | What would settle it |
|---|---|---|---|
| U1 | Cross-provider volume and bar disagreement | The "second vendor" was identical [K6-EM-T1]; within-feed normalisation is assumed, not shown, to be sufficient | A genuinely independent feed on matched minutes (KB02 §6 I) |
| U2 | Engine behaviour on a limit or circuit-breaker day | No limit day in the data; a hard floor would be ranked as a pool | A 2020-03 or 2024-08-05 replay on TradingView (FM-X03 below) |
| U3 | Cash-index opening artefacts | Stale opens may create synthetic FVGs and PD levels | Intraday SPX/NDX with the futures reference (KB04 PD-X list) |
| U4 | Whether descriptor metadata matches exchange specs | `syminfo` fields drive 𝒞, presets and wFeed | KB01 §18 IN-X01 |
| U5 | Reach rates on thin roots in bars vs clock | FM1 shows the trade clock; the effect on calibration is untested | FM-X01 below |
| U6 | Velocity-logic and DCB pauses on bars | Sub-minute; invisible at 1m | Tick data only; EXCLUDE stands |
| U7 | COT timing on TradingView | Look-ahead risk if ever displayed | KB01 §18 PT-X01 |
| U8 | Whether TradingView skips or fills quiet minutes, per symbol class | Decides whether FM1's stretch or a flat-bar ATR bias applies on the user's chart | A TradingView export of a thin 1m symbol (count zero-volume bars and time gaps) |
| U9 | Session templates for CME crypto futures after 24/7 trading began (2026-05-29, KB27 §0 row 7) | The CME template assumes a daily halt | A post-change MBT export |
| U10 | Settlement-proxy error | The 16:00 bar close vs the 30-s VWAP | ES tick data (KB02 §3 D) |

**Phase 6 proposals from this role (pre-registered here; none run).**
- **FM-X01:** for identical d and H, compare O1 reach rates on thin 1m roots (FM1 share > 50%) with liquid roots, in bars
  and in clock-matched horizons. Pass for "bars are the right unit": the bar-matched calibration slope is closer to 1
  than the clock-matched one on ≥ 4 of 5 thin roots.
- **FM-X02:** on cash-index charts, the share of chart FVGs formed on the first bar of the session vs a futures chart of
  the same index. Prediction: ≥ 2× higher on the cash index.
- **FM-X03:** on a historical limit day, count pools whose level equals the limit price and whether the engine ranked
  one as the best target. Pass for "no `ADMIN_LIMIT` needed": none ranked.

---

## 17. Checks run

| Check | Command | Result |
|---|---|---|
| FM1 bar-clock horizon (new) | `python3 apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/fm1_bar_clock_horizon.py > …/fm1_bar_clock_horizon.out.txt` | §13; 57 series at 1m and 5m; output file beside the script |
| Number and citation trace | every number in this document was read from the cited KB, atlas, experiment or ARCH line during writing (grep of the source for each value); no number was computed here except FM1 | No new experimental claim besides FM1 |

No other test is claimed. Every K4, K6, E-number and atlas measurement above is quoted from its source with its tag.

---

## 18. Sources

### Peer-reviewed [PR] (as recorded in the KB document named; not re-opened here)
- Hasbrouck, J. (1995). One security, many markets: determining the contributions to price discovery. *Journal of
  Finance* 50(4), 1175-1199. [KB04 §10]
- Gonzalo, J., & Granger, C. (1995). Estimation of common long-memory components in cointegrated systems. *Journal of
  Business & Economic Statistics* 13(1), 27-35. [KB04 §10]
- Hasbrouck, J. (2003). Intraday price formation in U.S. equity index markets. *Journal of Finance* 58(6), 2375-2400.
  [KB04 §10]
- Yan, B., & Zivot, E. (2010). *Journal of Financial Markets* 13(1), 1-19. [KB04 §10]
- Putniņš, T. (2013). *Journal of Empirical Finance* 23. [KB04 §10]
- Baillie, R., et al. (2002). *Journal of Financial Markets* 5(3). [KB04 §10]
- Budish, E., Cramton, P., & Shim, J. (2015). The high-frequency trading arms race. *Quarterly Journal of Economics*
  130(4). [KB04 §10]
- Epps, T. (1979). Comovements in stock prices in the very short run. *JASA* 74. [KB04 §10]
- Barclay, M., & Hendershott, T. (2003). *Review of Financial Studies* 16(4). [KB04 §10]
- Barclay, M., & Warner, J. (1993). *Journal of Financial Economics* 34. [KB04 §10]
- Biais, B., Hillion, P., & Spatt, C. (1999). *Journal of Political Economy* 107(6). [KB04 §10]
- Cao, C., Ghysels, E., & Hatheway, F. (2000). *Journal of Finance* 55(3). [KB04 §10]
- Kawaller, I., Koch, P., & Koch, T. (1987) and Stoll, H., & Whaley, R. (1990): futures-spot lead estimates, via the
  study [KB04 §5, §10].
- Brogaard, J., Hendershott, T., & Riordan, R. (2014). *Review of Financial Studies* 27(8), 2267-2306. [KB01 §19]
- Menkveld, A. (2013). *Journal of Financial Markets* 16(4), 712-740. [KB01 §19]
- Kirilenko, A., Kyle, A., Samadi, M., & Tuzun, T. (2017). The Flash Crash: high-frequency trading in an electronic
  market. *Journal of Finance* [abstract]; 2010 draft [excerpt, Panel B table]. [KB01 §12, §19]
- Baltussen, G., Da, Z., Lammers, S., & Martens, M. (2021). *Journal of Financial Economics* 142(1). [KB01 §19]
- Gao, L., Han, Y., Li, S., & Zhou, G. (2018). *Journal of Financial Economics*. [KB01 §19]
- Moskowitz, T., Ooi, Y., & Pedersen, L. (2012). *Journal of Financial Economics*. [KB01 §19]
- Gorton, G., & Rouwenhorst, K. G. (2006). Facts and fantasies about commodity futures. *Financial Analysts Journal*
  62(2), 47-68. [KB23 §15, search-summary; title and venue confirmed by a web search during verification]

### Official documentation [DOC]
- CME Group: Globex Matching Algorithms and Supported Matching Algorithms; Velocity Logic (wiki, 2025-02-11); Globex
  Notice 2026-03-23 (5 s ETH reserved state; not re-opened by R10); Market and Instrument States; equity-index price
  limits article (2020-03-23) and FAQ (2020-09-22); ES settlement procedure; contract specification pages; index
  method pages. [opened, as recorded in KB02 §9, KB23 §15, KB04 §10]
- NYSE opening and closing auction pages. [opened, KB02 §9]
- CFTC: Commitments of Traders explanatory notes [opened, KB01 §19]; staff report on the 2020-04-20 WTI settlement
  [KB25].
- SEC: investor bulletin on LULD and market-wide circuit breakers [opened, KB02 §9]; the June 2026 proposal to rescind
  Rule 611 [search-summary, KB02 §9]; tick-size rule (half-penny tick) [KB26 §0 row 7].
- BIS Triennial Central Bank Survey 2025 [search-summary, KB24].
- ESMA retail CFD loss disclosures (74-89%) [KB01 §10]; the "1-2 points over prime" CFD financing figure remains
  **unverified** (KB01 R10).
- TradingView Pine Script v6 reference and user manual: `syminfo.*`, `ticker.modify`, `time()`, "Data feeds",
  "Repainting", intrabar limits [as recorded in KB02 §9, KB23 §15, E8 B.2].
- S&P DJI and CME index methodology pages (opening values of cash indices) [KB04 §0 row 6].

### Educational [EDU]
- The textbook cost-of-carry relation F = S·e^{(r−q)τ} [KB23 §5 B "educational/textbook", checked numerically in
  K4-T0].
- Nasdaq, Cboe and SIFMA notes on the US off-exchange volume share [search-summary, KB02 §9].
- CQG, Databento and tastytrade velocity-logic explainers [search-summary, KB02 §9]; used only as background to the CME
  wiki.
- Practitioner and educational descriptions of sessions and killzones are summarised in KB30 and atlas 01, and are cited
  there.

### Practitioner hypotheses [PH] (named so they are not mistaken for evidence)
- "Retail trades the micros in RTH" (registered as K6 P21; the data show the opposite) [KB01 §14].
- "Dealer hedging drives last-half-hour momentum" (P22 FAIL in this data) [KB01 §15].
- "CME gaps get filled" (78.7% vs 80.3% for a mirror level; not supported) [K4-T13; KB27 §0 row 7].
- "Liquidity rests beyond swing points" (the DOL premise; owned by KB07/KB08 and Agent 03; enters the engine only
  through distance in ATR and the trade-through outcome).
- Session "killzone" drives and pre-FOMC drift (not supported) [E8 B.0; KB29 §0].

### Project evidence (internal)
- KB01, KB02, KB04, KB23-KB27, KB29, KB30; atlas 01 and 16; experiments E1, E3, E8, E11, E12; ARCH (incl. §20 rulings
  R-7, R-9, R-11, R-25, R-30, R-60, R-85, R-106, A-33, A-34); MATH F-06, F-22; REG VLM-01, RI-4; Agent 02 and Agent 08;
  DATA_CATALOG; check FM1 (this document).
