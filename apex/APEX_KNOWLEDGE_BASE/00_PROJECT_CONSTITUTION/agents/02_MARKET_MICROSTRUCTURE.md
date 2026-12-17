# 02 Market microstructure: agent synthesis

> **R-106 note (added 2026-12-17, Phase 3b completeness pass).** This document predates the user decision of
> 2026-12-16 recorded as ARCH §20.2 R-106: BUY/SELL is removed completely. M19 Setup Engine, M22 Risk Assessment
> and M23 Signal Engine are not built, BUILD_PLAN S13-S15 are removed, and the default chart shows the DOL target
> only. Wherever this text treats setups, signal markers, stops, costs or fills for trades, trade ledgers, risk
> panels or those three modules as engine design, read it as research and history; R-106 governs. Its measurements
> are unchanged.
> `00_LEAD_ARCHITECT_SYNTHESIS.md` §3 lists the rows of this deliverable that R-106 turned into history.

- **Role:** Agent 2, Market Microstructure Specialist (spec ∞ Part XXII §30).
- **Phase:** 3b. **Date:** 2026-12-11.
- **Status:** knowledge document. The architecture (`apex/APEX_ARCHITECTURE.md`, "ARCH") governs the engine. Where
  this document reads a source differently, the difference is stated in the Disagreements section, together with the
  reading that governs.
- **Scope:** order books, liquidity, bid/ask, market impact (Kyle's λ, the square-root law, Almgren-Chriss,
  implementation shortfall), adverse selection, aggressor flow and the delta family, VPIN and toxicity, stop cascades,
  real-time data provenance, and what OHLCV-only Pine data cannot see.

**How this relates to the topic documents.** Each topic has its own detailed documents, and this document does not
repeat them:
- KB03 `03_MARKET_MICROSTRUCTURE/MARKET_MICROSTRUCTURE.md` covers the topics one by one;
- KB22 `22_EXECUTION/EXECUTION.md` covers fills, costs and the gate;
- KB11 `11_VOLUME_ANALYSIS/VOLUME_ANALYSIS.md` covers volume;
- the atlas files `02`, `08`, `16` and `17` in `apex/MARKET_KNOWLEDGE_BASE/` are the earlier sources.

This document adds four things:
1. the cross-cutting reading that only a microstructure role can give;
2. three new checks (MS1, MS1b, MS2), each run and reported with its command;
3. one register of the conflicts between all of those sources and the engine;
4. a decision table that ties each item to a module.

---

## Conventions

| Item | Meaning here |
|---|---|
| Evidence level **L1-L5** | Spec ∞ §1.3: L1 observed market data; L2 derived measurement; L3 objectively defined event; L4 model interpretation; L5 discretionary hypothesis, never stated as fact |
| Observability **rung 0-6** | Atlas 02 §1 ladder: 0 chart OHLCV; 1 intrabars (`request.security_lower_tf`); 2 `request.footprint`; 3 `bid`/`ask` on the 1T timeframe; 4 aggressor tape; 5 depth by price; 6 market-by-order. The word "rung" is used so that the ladder is not confused with the evidence levels or with the market-data tiers below |
| Market-data tiers | Written out as "top of book", "depth by price" and "market-by-order", never as "Level 1/2/3" |
| Source class | [PR] peer-reviewed; [PRE] preprint; [DOC] official documentation; [EDU] educational; [PH] practitioner hypothesis |
| Verification | *search-verified here* (checked by a generic web search for this document); *search-verified KB03/KB22* (checked by that document); *study-verified*; *paper-index* (abstract read via the project's paper index); *unverified*; *publisher-verified 2026-12-17* (CR-6 pass: the publisher's own page was opened and the venue, volume, issue and pages read from it) |
| Tags | [E10 F2] experiment section; [atlas 16 R4a-T5]; [KB03 §11]; [ARCH §11.1]; [REG VOL-05] feature registry; [LEDGER row 117] evidence ledger; [DL P9] data limitations; [MS1], [MS1b], [MS2] checks run for this document (see "Checks run") |
| G | The geometry ratio ATR/tick (M02) |

---

## 0. Executive summary

APEX sees rung 0 and nothing above it for any flow question: OHLCV, `time` and symbol metadata. It reads intrabars
(rung 1) only for session high/low exactness (`high`, `low`, `time`; ARCH §16 R7), never for volume or flow. The
research data have no order book, no bid/ask history and no footprint [KB35 §1; DL §1]. So microstructure enters
APEX as **constraints and costs, never as a directional input**.

| What is established | Evidence | What the engine does |
|---|---|---|
| A candle-derived "delta" re-expresses the bar's own return. On true Binance aggressor flow, bins of the 1h bar's return explain R² 0.186 of δ/V, and every tested candle or 1-minute-intrabar proxy adds at most ΔR² 0.009 out of sample. 1-minute intrabars agree in sign 55.2-64.3% of the time, against 62.4-66.0% for the hourly candle [E10 F2] | L2 | Delta, CVD, absorption, footprint, VPIN and iceberg detection are not computed. "Estimated pressure (proxy)" is OPTIONAL-OFF with weight 0 [LEDGER row 117; REG removals] |
| Costs dominate on 1m charts and not on 1h. The BASE round trip uses up 13-29% of the typical 12-bar move on 1m index and energy futures, 3-13% on 5m, 1.5-7% on 15m and ≤ 4% on 1h. Realised net R tracks the predicted drag by CRR quintile (NQ 1m out of sample: −0.030 to −0.266 against −0.021 to −0.278) [E12 header, B3; LEDGER row 204] | L2 | M22 computes c, CRR, CRR′ and CMR. Presets are labelled ESTIMATED, other symbols are INCOMPLETE, and the gate is CRR′ < 0.05 OK, 0.05-0.10 MARGINAL, ≥ 0.10 POOR [ARCH §11] |
| A touch is not a fill. First returns to a level stop exactly at it about 2.1/G of the time (5.4% on NQ 1m, 24.6% on ES 1m, 45% on 6E 1m), and 65-80% of exact touches are traded through within 5 bars [atlas 16 R4a-T5] | L2 | O1 hits and O7 target fills need a strict, one-tick trade-through. Stops fill on a touch. On a shared bar, the stop comes first [ARCH §12.8, §10.1 O1] |
| By the square-root formula, the one-lot impact is 0.25-1.57 × the half-spread across the eight preset roots: above the half-spread on NQ, YM and GC, and 0.25 × on ES [MS2] | L4 (formula; Y = 0.5 assumed) | No impact term (ARCH governs). The documentation must say "unknown; the same order as the half-spread on some roots", not "negligible" |
| The post-sweep volatility burst is real (× 1.08-1.28 over 3 bars, matched on ATR5/ATR50) [study B10; MS1 R1]. After also matching on the sweep bar's own range TR/A_{t−1}, it is ≈ 1 on 4 of 6 series. Matching removes 68-100% of the excess [MS1] | L2 (exploratory) | σ_eff is not built (ARCH). The engine's range-keyed shock flag is the right *kind* of object [REG VOL-05], though it covers only 9-18% of sweep bars |
| The delayed-feed state cannot be told apart from "no recent trade" on thin symbols [DL P11, RI-3] | L2 | M01 shows a chip and an alert suffix only, never a gate [ARCH §20 A-2] |
| Intent words ("absorption", "smart money", "institutional", "stop hunt") describe L5 hypotheses | L5 | Forbidden in the user interface [LEDGER row 223; VP-H1 L-WORDS] |

**The cross-cutting statement this role makes.** Microstructure enters APEX through four doors, and through no
other:

1. **Cost door (M22).** Spread, slippage, fees and the session multiplier give c, which gives CRR, CRR′, CMR and the
   zero-edge drag.
2. **Fill door (O7 in M23; O1 in M21 and M23).** Trade-through targets, touch stops, gap fills at the open, and the
   stop first on a shared bar.
3. **Volatility door (M09).** The shock flag is keyed on range, not on sweeps.
4. **Provenance door (M01, M10, M25, M26).** The volume trust weight wV, the delayed-feed chip, the proxy labels and
   the forbidden-words lint.

Every quantity that passes through these doors has **directional weight 0**. The evidence in T1, T6 and T8 is the
reason: no tested rung-0 or rung-1 proxy carries flow information beyond the bar's return, and the post-sweep burst is
mostly the bar's range. Both are already in the engine's geometry.

---

## T1. The order book and what reaches a bar

**A. Concept.**
- A limit order book is the set of resting buy and sell limit orders at each price, queued by priority. The best bid
  and best ask define the spread. Depth is the resting size per price.
- A bar is an aggregate of trades: open, high, low, last price and volume over a time interval. For FX and CFDs it is
  often built from quotes, with a tick count as its "volume".
- So a bar records where trades happened. It does not record what was resting, cancelled or hidden, or who initiated
  each trade.

**B. Foundation.**
- Kyle (1985) splits market liquidity into three parts [PR, search-verified here]:
  - **tightness**, "the cost of turning around a position over a short period of time";
  - **depth**, "the size of an order flow innovation required to change prices a given amount";
  - **resiliency**, "the speed with which prices recover from a random, uninformative shock".
- Glosten and Milgrom (1985) explain the spread as compensation for trading against better-informed traders [PR,
  search-verified KB03].
- KB03 §2-§3 covers the order book, queues, partial fills and icebergs. KB02 covers the CME matching algorithms.

**C. Mechanism.**
- A bar's high is the highest price at which an aggressive order met resting liquidity, or the highest quote for
  quote-built bars.
- Price moves when the best level is consumed or cancelled.
- Trade prices bounce between bid and ask. So part of every bar's range is spread, and that part is large when G is
  small.

**D. Mathematics.**

*Observability ladder.* Atlas 02 §1 gives the detail; the table records what APEX uses at each rung.

| Rung | Content | Pine access | APEX use |
|---|---|---|---|
| 0 | Chart OHLCV, `time`, `syminfo.*` | always | all engine geometry |
| 1 | Intrabars | `request.security_lower_tf` | session H/L exactness only (R7: h, l, t) |
| 2 | Up/down volume per price | `request.footprint`: Premium/Ultimate plans, one call per script, classified by intrabar price action, not by aggressor [DL P9] | none |
| 3 | Current bid/ask | `bid`/`ask`, 1T timeframe only | none |
| 4-6 | Aggressor tape, depth by price, market-by-order | not available | none |

*Information ceiling (synthesis of E10 F2).* Let f be any of the tested proxies: the hourly-candle proxies P1-P3
and the 1-minute-intrabar proxies I1-I6 (E10 A6, E2). On BTC 1h with true aggressor δ/V:

R²(δ/V | bins of the bar's own return) = 0.186, and ΔR²(f) ≤ 0.009.

At 4h the values are 0.124 and ≤ 0.009 [E10 F2]. Within the tested set, the bar's return already holds almost
everything a candle can say about signed flow, and rung 1 adds under one percentage point of explained variance. The
result is an empirical ceiling for these proxies, not a theorem about every possible function.

Caveats:
- The BTC intrabars came from Bitstamp, a linked venue, and the truth came from Binance.
- No same-venue test with intrabars of 1 minute or finer was available [E10 B4]. That remains open.

*Spread share of the range (arithmetic here).* A one-tick spread is 1/G of an ATR: 12% on ES 1m (G 8.4), 2.6% on NQ
1m (G 39) and 33% on 6E 1m (G 3.0); the G values are from [atlas 16 R4a-T5]. Below G ≈ 10, the bid-ask bounce is a
visible part of every bar. This is why OHLC spread estimators blow up with the timeframe. The ES Roll estimate rises
from 3.1 ticks on 1m to 44.4 ticks on 1h, and it is undefined on 32-46% of days [atlas 16 R4a-T4]: at large G, the
range is volatility, not spread.

**E. Data.** The research data hold OHLCV for futures, FX, crypto and daily equities [KB35 §1]. True aggressor flow
exists only for BTC, as Binance taker-buy volume [E10 B4]. The CME reference series is a 1-second tick rule, which is
itself an estimate [E10 Q4].

**F. Implementation.**
- No order-book feature is implementable for history in Pine.
- `bid`/`ask` exist only on the 1T chart and only from the moment the script runs. A cross-timeframe request for 1T
  quotes does not give a history.
- `request.footprint` is plan-gated, and its buy/sell split is a price-action rule, not the tape [DL P9; atlas 02
  §3.10].

**G. Reliability.**
- The ceiling result is pre-registered and passed review (E10 R5: CONFIRMED WITH CORRECTIONS).
- The spread-share arithmetic is exact given G.

**H. Failure.**
- Treating a wick as evidence of resting size.
- Treating volume at a price as "liquidity at that price". Volume measures what traded, not what rested [atlas 08
  §3.22: pool-size claim null, EXCLUDE].
- Reading any rung-0 feature as flow.

**I. Validation.** A same-venue test with 1-minute intrabars against true aggressor flow would test whether the
ceiling holds at rung 1. That is VX-02-1 in atlas 02 §8: public Binance 1-minute klines carry taker-buy volume, so the
test needs only that download, which is not in the project data. Not run.

**J. APEX integration.**
- M02 computes G and the tick value.
- M13 makes the one `security_lower_tf` call for session H/L only.
- No module reads order-book state. **Not used, because** there is no data (rungs 3-6) or no added information
  (rungs 0-1) [E10 F2].

**K. Sources.** Kyle (1985); Glosten & Milgrom (1985); atlas 02 §1, §3.10; atlas 16 R4a-T4, R4a-T5; E10 B4, F2;
KB35 §1; DL §1, P9; ARCH §16 R7.

---

## T2. Order types, queue position and the fill gap

**A. Concept.**
- A market order takes liquidity at the best price. A limit order rests and waits for counter-flow. A stop becomes a
  market order when its price trades.
- At bar level, the question is whether an order at price P filled on a bar whose high or low reached P. KB22 §3 gives
  the full fill table for each order type.

**B. Foundation.**
- Under FIFO matching, a resting order fills only after the queue ahead of it is consumed [DOC: CME matching, via
  KB02].
- Limit orders suffer adverse selection: they fill more often when price goes on through them. Handa & Schwartz
  (1996) and Linnainmaa (2010) are [PR, study-verified, via KB03/KB22].

**C. Mechanism.** Price that just reaches P may trade a few lots there and turn. Whether a given order filled depends
on its queue position, which a bar cannot show. Price that trades through P fills every order resting at P.

**D. Mathematics.**
- Exact-touch share of first returns ≈ 2.1/G [atlas 16 R4a-T5]. Measured: ES 1m 24.6% (G 8.4), NQ 1m 5.4% (G 39),
  CL 1m 23.8%, 6E 1m 45.4% (G 3.0).
- Of exact touches, 65-80% are traded through within 5 bars. A resting order usually gets a second chance, but only
  as price moves against the entry.
- Bound on the bias in a touch-filled ledger (atlas 16): the win rate is overstated by at most about
  (2.1/G) × the share of touch-and-reverse cases.

**E. Data.** C1M 2026 1-minute futures; first returns to confirmed pivot(3) levels [atlas 16 R4a-T5].

**F. Implementation.**
- O1, the forecast outcome, counts a hit only on a strict trade-through: high > T, with equality not a hit (E3 A.0;
  ARCH §10.1 O1).
- O7, the live ledger, fills a target only at high ≥ T + tick, fills a stop on a touch, and takes the stop first when
  both trade on one bar (E17 T6; ARCH §12.8).
- Both rules sit on the safe side of the fill gap.

**G. Reliability.**
- The 2.1/G law is in-sample on one 2026 window [atlas 16].
- Limit-entry studies show no adverse selection beyond geometry at study sizes. Fill rates were 0.696 observed against
  0.735 predicted (5m, 853 setups) and 0.752 against 0.774 (1h, 1,124). The win rate given a fill was 0.195 against
  0.181 predicted [atlas 16; study trade_mgmt T4-A].
- The stop-first rule costs 0.005-0.031 R against a path-resolved order [KB22 §4 X1].

**H. Failure.**
- Backtests that fill on a touch flatter low-G charts. FX 1m with G ≈ 3 is the worst case.
- Treating a fill as information. A fill at a level says "price got here", not "the level held".

**I. Validation.**
- R4A-X01: the 2.1/G law out of period.
- R4A-X11: win-rate gap between optimistic and conservative fills [atlas 16 §8; KB22 §5 I].
- Not run.

**J. APEX integration.**
- M23 (O7) and M21/M23 (O1) use trade-through rules.
- M06 keeps "Touched" (state 6: high ≥ P − tick and high ≤ P) as an attribute, separate from "Swept" (7b) [ARCH §6.2].
- The spec's question wording, "will price *touch* the pool", is answered as "will price *trade through* it". See
  Disagreements D9.

**K. Sources.** atlas 16 R4a-T5, §8; study trade_mgmt T4-A; KB22 §3-§5, X1; KB03 §3-§4; ARCH §6.2, §10.1 O1, §12.8;
E17 T6.

---

## T3. Spread, slippage and the cost chain into M22

**A. Concept.** The cost of a round trip is:
- the spread crossed (or the queue risk taken instead);
- slippage beyond the touch, which is larger for stops and in thin markets;
- exchange and broker fees.

APEX expresses cost against the trade's own risk unit, not as money.

**B. Foundation.** Roll (1984) infers the effective spread from negative serial covariance [PR, search-verified KB03].
At bar level that estimator fails (T1 D). The engine therefore uses **assumed** costs per root. Spread and slippage
are assumptions; fees are partly verified [DL P7; E12 A3].

**C. Mechanism.** Cost is fixed in ticks while the move scales with √time. So the cost share falls roughly with
1/√(timeframe), and costs are first-order only on short charts. The E12 header figures, from 13-29% on 1m to ≤ 4% on
1h, are roughly consistent with this scaling: dividing the 1m range by √60 gives 1.7-3.7% on 1h (arithmetic here).

**D. Mathematics.** From ARCH §11.1-§11.2 (formulas not repeated here):
- c_ticks = s_RT·m + 2·ε·m + 2·F/TV, with m = 1.5 in THIN_WINDOW (16:00-18:00 ET, CME futures only).
- CRR = c/S; drag_R = −CRR in the O7 unit. E12's unit R = S + c gives −CRR/(1 + CRR).

The preset BASE round trips in ticks are: ES 2.46, MES 3.46, NQ 3.65, MNQ 6.14, YM 3.15, RTY 3.40, GC 3.13, CL 2.60.
Crypto is 12.5 bp [E12 A3; ARCH §11.1].

Worked example, arithmetic here:
- An NQ 1m marker with a structural stop of 2.0 ATR at G 39 has S = 78 ticks.
- CRR = 3.65/78 = 0.047: OK, but just under the 0.05 line.
- The NQ preset splits into spread 1.5 + slippage 2 × 0.5 + fees 2 × 2.88/5.00 = 1.15 ticks [E12 A3]. In
  THIN_WINDOW, m = 1.5 multiplies the first two terms: c = 2.25 + 1.50 + 1.15 = 4.90 ticks, and CRR = 0.063:
  MARGINAL.

**E. Data.** E12 uses 25 primary cells from 1m to 1h on CME futures and BTC [E12 A].

**F. Implementation.**
- M22 is a pure per-bar function.
- Presets apply only when `syminfo.type == "futures"`. With a root match alone, NYSE:CL got CL futures costs equal to
  7.8-9.9% of price [ARCH §11.1; E12 R10].
- Manual costs default to 0, and the state stays INCOMPLETE until the user enters them [ARCH §20.2 R-75].

**G. Reliability.**
- The drag model is validated on the CRR ranking: POOR is below OK in 10 of 10 evaluable cells, with the CI excluding
  0 in 9 [E12 R10.3].
- The 2026 confirmation missed its own power rule: it held in 1 of 3 NQ cells [E12 H3e].
- TQ, the earlier ratio, ranked outcomes backwards (0 of 25 cells; reversed in 14 of 25) and was withdrawn [LEDGER
  row 205].

**H. Failure.**
- Session costs are not modelled. Asian and thin hours cost 2.4-3.6× more per unit of move than the New York morning
  on 1m-15m index futures [E12 B1; DL P7]. The m = 1.5 window covers only the 16:00-18:00 ET halt edge, not the Asian
  session.
- Spread presets are guesses for every root [DL P7].

**I. Validation.**
- P6-B1: check the survival-weighted break term against E12's realised gap losses [ARCH §11.2 Status].
- An Asian-session cost multiplier would need its own pre-registered test. No such test is proposed in the plan; see
  Unknowns U5.

**J. APEX integration.** M22 (c, CRR, CRR′, CMR, BE, drag), M12 (THIN_WINDOW clock), M10 (THIN readout, context only)
and M23 (the permission reads M22's state).

**K. Sources.** Roll (1984); E12 header, A3, B1, B3, H3e, R10, R10.3; ARCH §11.1-§11.3, §20.2 R-75; DL P7; LEDGER rows
204-206; KB22 §7-§8.

---

## T4. Price impact: Kyle's λ, the square-root law, Almgren-Chriss and implementation shortfall

**A. Concept.**
- Impact is the price move one's own order causes.
- **Temporary** impact reverts after the order ends. **Permanent** impact is the information the order reveals.
- Implementation shortfall is the gap between the decision price and the realised execution, all costs included.

**B. Foundation.**
- Kyle (1985) [PR, search-verified here and in KB03]: the price is linear in net order flow, p = μ + λ·(x + u), with
  λ = ½·√(Σ₀/σ_u²) in the one-period model.
- Empirically, metaorder impact is concave, roughly √Q. Tóth et al. 2011 is [PR, search-verified KB03: *Physical
  Review X* 1, 021006]; Bouchaud, Farmer & Lillo 2008 and later preprints are [PRE, paper-index, via atlas 02 §3.6
  and KB03 §5].
- Almgren & Chriss (2000/2001) trade off impact cost against timing risk [PR, search-verified KB22].
- Perold (1988) defines implementation shortfall [PR, search-verified KB22].

**C. Mechanism.** A large order consumes depth beyond the best price and signals information. Splitting the order
lowers impact but leaves exposure to price risk for longer.

**D. Mathematics.**
- Square-root law: I ≈ Y·σ_D·P·√(Q/V̄_D), with Y of order 1. Y = 0.5 is used here as a placeholder [atlas 02 §3.6].
- Almgren-Chriss optimal schedule: x_j = X·sinh(κ(T − t_j))/sinh(κT) [KB22 §11].
- Implementation shortfall in R: IS_R = s·(e − C_t)/S + c/S, where e is the fill and C_t the decision close
  [KB22 §11].

**MS2: impact against the half-spread for every preset root.** Run from the repository root:
`python3 -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/ms2_impact_vs_halfspread.py`.

Inputs and method:
- P is the last close.
- σ_D is the standard deviation of the last 20 or 60 daily log returns.
- V̄_D is the median of the last 20 sessions.
- The data are the local daily bars, last day 2026-04-15 (GC: 2026-03-25).
- The check reproduces atlas 02 R10 exactly on its inputs: ES 0.12/0.37 and NQ 0.82/2.61 ticks.

| Root | I(1 lot), ticks | I(10 lots), ticks | BASE half-spread, ticks | I(1)/half-spread (σ 20 d; 60 d) |
|---|---|---|---|---|
| ES | 0.13 | 0.40 | 0.50 | 0.25; 0.22 |
| MES | 0.14 | 0.43 | 0.50 | 0.27; 0.24 |
| NQ | 1.03 | 3.26 | 0.75 | 1.38; 1.25 |
| MNQ | 0.54 | 1.70 | 0.75 | 0.72; 0.65 |
| YM | 0.78 | 2.48 | 0.50 | 1.57; 1.44 |
| RTY | 0.45 | 1.42 | 0.625 | 0.72; 0.67 |
| GC | 1.16 | 3.66 | 0.75 | 1.54; — (48 days) |
| CL | 0.48 | 1.52 | 0.50 | 0.96; 0.73 |

How to read the table:
- The formula's one-lot impact is the same order as the half-spread: above it on NQ, YM and GC, and a quarter of it on
  ES.
- The law is fitted on metaorders, executed as many child orders. One lot here is 6×10⁻⁷ (ES) to 1×10⁻⁵ (YM) of
  daily volume (arithmetic from the MS2 inputs), far below any metaorder size. The values are an order of magnitude,
  not a measurement (L4).
- The micro contracts are not right per contract. MES trades against the same liquidity as ES, so per its own volume
  the formula overstates its impact. In ES-equivalent size, one MES is 0.1 ES, and 0.13·√0.1 ≈ 0.04 ticks.
- The conclusion is narrow: "impact is negligible" cannot be asserted from these inputs, and neither can a
  measurable impact.

**E. Data.** No order-level data, so neither λ nor Y can be estimated. A bar-level λ̂ from signed volume is circular,
because the proxy sign is built from price [atlas 02 §2 table].

**F. Implementation.**
- ARCH has no impact term.
- The O7 ledger charges c once, at the decision geometry. Entry at the next open already contains the delay part of
  implementation shortfall [ARCH §12.8].
- Atlas 02 §3.6 proposed an optional size-aware note: INCLUDE-OPTIONAL, shown only when the user enters a size. It
  is in neither the registry nor ARCH, so it was not adopted.

**G. Reliability.**
- The square-root law is well replicated across markets [PR: Tóth et al. 2011; PRE, paper-index: the later
  preprints].
- Y and its dependence on the instrument are not known for these contracts.
- MS2 is arithmetic on L1/L2 inputs with an assumed Y.

**H. Failure.**
- Using the formula for one lot as if it measured anything.
- Calling impact "negligible" without the comparison. Atlas 16 and KB21 §4 do so [unverified there].
- Using λ̂ from candle delta.

**I. Validation.** An impact measurement would need fills of the user's own orders against the arrival price. No
such data exist (DL §9). No atlas validation item covers impact; VX-02-2 covers the spread estimators.

**J. APEX integration.** **Not used, because** there are no data to estimate it and no evidence that it changes a
decision at the sizes APEX assumes. M22's c is a per-lot cost. The documentation (M25 tooltip text, DL P7) should say
"impact not modelled; formula estimate is the same order as the half-spread on NQ, YM and GC".

**K. Sources.** Kyle (1985); Almgren & Chriss (2000/2001); Perold (1988); Tóth et al. (2011) [PR]; Bouchaud, Farmer &
Lillo (2008) [PRE]; atlas 02 §2, §3.6, R10; KB03 §5; KB22 §11; MS2.

---

## T5. Adverse selection

**A. Concept.** Liquidity providers lose to better-informed takers. The spread and the drift after a fill are the
price of that risk. A filled limit order is, on average, a worse trade than the same order unfilled.

**B. Foundation.**
- Glosten & Milgrom (1985) [PR, search-verified KB03].
- Kyle (1985) [PR, search-verified here].
- Limit-order adverse selection: Handa & Schwartz (1996); Linnainmaa (2010) [PR, study-verified].

**C. Mechanism.** A resting order at a level fills most surely when price trades through it. That is exactly when
price continues against the order. At bar level, this shows as touch-then-through sequences (T2 D).

**D. Mathematics.**
- Win given fill against model: 0.195 against 0.181 (5m) and 0.170 against 0.189 (1h) [atlas 16; trade_mgmt T4-A].
  Atlas 16 reads this as no measurable adverse execution beyond geometry at study sizes.
- KB03 §6 D gives the Glosten-Milgrom spread decomposition.

**E. Data.** Bar data only. The adverse part can be seen only through the geometry of touches and trade-throughs.

**F. Implementation.** APEX holds no resting orders. Markers enter at the next open, which is a market-order
convention. The main adverse-selection exposure is therefore the stop's slippage on fast moves, which sits in ε and
in the gap terms of CRR′ [ARCH §11.2].

**G. Reliability.** L2 for the limit-entry result. L4 for any claim about informed flow at a particular bar.

**H. Failure.** Inferring "informed traders are active" from a wick or a volume spike. That is L5 (spec ∞ §3.4 rule).

**I. Validation.** R4A-X11 (T2 I) measures the touch-fill optimism, which is the bar-level face of adverse selection.

**J. APEX integration.** **Not used** as a feature, because it is not observable at rung 0. It is covered by the
trade-through rules in O1 and O7 and by the stop-first rule (M23).

**K. Sources.** Glosten & Milgrom (1985); Kyle (1985); Handa & Schwartz (1996); Linnainmaa (2010); atlas 16; KB03
§6; KB22 §5.

---

## T6. Aggressor flow and the delta family

This topic covers trade classification, delta, CVD, OFI, footprint, bid/ask volume, stacked imbalance, absorption and
exhaustion. KB03 §7-§9 holds the per-feature detail; it is not repeated here.

**A. Concept.**
- Delta is buyer-initiated minus seller-initiated volume. CVD is its running sum.
- OFI is the net change in best-level depth.
- A footprint shows bid and ask volume per price inside a bar.
- "Absorption", "exhaustion" and "stacked imbalance" are practitioner readings of footprint patterns [PH].

**B. Foundation.**
- Lee & Ready (1991) classify trades with the quote and tick test [PR, publisher-verified 2026-12-17; the tick-test
  figures (92.1 % / 90.2 % agreement at the ask / bid, 150 NYSE firms, 1988) are in KB03 §7].
- Easley, López de Prado & O'Hara (2012) introduce bulk volume classification (BVC) [PR, search-verified KB03].
- Chakrabarty, Pascual & Shkilko (2015) compare BVC with the tick rule [PR, study-verified].
- Cont, Kukanov & Stoikov (2014) describe OFI [PR, search-verified KB03: *Journal of Financial Econometrics*
  12(1), 47-88; arXiv 1011.6402].
- The return predictability of order imbalance decays within minutes to an hour: on NYSE stocks, lagged imbalances
  predicted returns up to 30 minutes ahead in 1996 and only up to 5 minutes in 2002, and convergence to weak-form
  efficiency took more than 5 but less than 60 minutes; Chordia, Roll & Subrahmanyam (2005) [PR, publisher-verified
  2026-12-17; the 30/10/5-minute horizons (1996/1999/2002) were read in Table 2 of the accepted manuscript, where they
  are per-stock regressions on the stock's own lagged imbalance for the 150 largest NYSE stocks].

**C. Mechanism.**
- Aggressive buying lifts the ask, so price and signed flow move together inside the bar. That contemporaneous link is
  why any candle proxy correlates with true delta.
- The proxies are computed from the same prices, so they can add only what the path inside the bar adds beyond the
  return. E10 measured that addition at ΔR² ≤ 0.009 (T1 D).

**D. Mathematics.**
- Tick rule: sign(ΔP), carried forward on zero ticks.
- BVC: V_B = V·Φ(ΔP/σ_ΔP).
- Candle proxies: the bar sign, and close location (2C − H − L)/(H − L) times V [E10 A6].
- The ceiling (T1 D) is the quantitative result.

| Proxy, by rung | Sign agreement with reference | Increment over own return | Source |
|---|---|---|---|
| Rung 0, CME, against a 1-second tick-rule reference | 52-74% | Bar sign and close location: ΔR² −0.020 to +0.018 (36 cells, all E10 series) | [E10 B4, Q4c] |
| Rung 1, CME 1-minute intrabars, against the same path reference | 72-88% | — (shares the path; not an independent truth) | [E10 B4] |
| Rung 0, BTC 1h candle, against true aggressor flow | 62.4-66.0% | ≤ +0.0032 | [E10 F2] |
| Rung 1, BTC 1-minute intrabars (linked venue), against true aggressor flow | 55.2-64.3% | ≤ +0.0086 | [E10 F2] |

The second row shows how a proxy can look good: when the reference is itself built from the price path (a tick rule),
finer intrabars "agree" more. Against true aggressor flow, the advantage disappears.

**E. Data.** True flow exists only for BTC (Binance taker-buy). CME has no aggressor-flagged history in the project
[KB35 §1].

**F. Implementation.**
- No delta, CVD, OFI, footprint, absorption or imbalance feature is computed [REG removals; LEDGER row 117].
- The atlas proposed an optional, clearly labelled intrabar "estimated pressure (proxy)" display. The ledger keeps it
  OPTIONAL-OFF with weight 0, and REG and DL do not compute it in v1. See Disagreements D2.

**G. Reliability.**
- E10 F2: pre-registered, with the pass rule written in advance (≥ 5 pp and ΔR² ≥ 0.05). It failed by a wide margin.
- The out-of-sample R² of the next bar's return is ≈ 0 with or without delta, even with true delta on BTC: 6E 5m
  −0.030% against −0.029% without; BTC 1h −0.016% against +0.012% without [E10 B4].
- Absorption, exhaustion and stacked imbalance have no test with true flow in the project. They stay [PH], L5.

**H. Failure.**
- Treating a candle "delta divergence" as a second, independent signal. It is a function of the same bar.
- Labelling a proxy "delta" without the qualifier.
- Turning a footprint up/down split, which is a price-action classification, into an aggressor claim.

**I. Validation.**
- VX-02-1 (atlas 02 §8): same-venue 1-minute intrabars (Binance klines) against true flow. It is the only test that
  could reopen the family.
- VX-02-7: `footprint.delta()` against the intrabar estimate and true delta. It needs a Premium account.
- Neither has been run: the data are not in the project.

**J. APEX integration.** **Not used, because** the information ceiling caps any rung-0 or rung-1 proxy at the bar's
own return, which the engine already reads as geometry. If the OPTIONAL-OFF display is ever built, it belongs to M10
(computation) and M25 (labelled display), with weight 0, and M26 enforces the label lint.

**K. Sources.** Lee & Ready (1991); Easley, López de Prado & O'Hara (2012); Chakrabarty, Pascual & Shkilko (2015);
Chordia, Roll & Subrahmanyam (2005); Cont, Kukanov & Stoikov (2014); E10 A6, B4, F2, Q4c, R5; KB03 §7-§9; LEDGER row
117; DL P9, N8.

---

## T7. Toxicity: VPIN and trade intensity

**A. Concept.**
- VPIN (volume-synchronised probability of informed trading) measures order-flow imbalance in equal-volume buckets.
  It was proposed as an early warning of toxic flow.
- Trade intensity is the number of trades per unit time.

**B. Foundation.**
- Easley, López de Prado & O'Hara (2012) [PR, search-verified KB03].
- Andersen & Bondarenko (2014), "VPIN and the flash crash", *Journal of Financial Markets* 17, 1-46 [PR,
  search-verified here; DOI 10.1016/j.finmar.2013.05.005 confirmed in the RePEc record on 2026-12-17]. VPIN reached its
  all-time high after the flash crash, not before it. In the authors' follow-up, "Reflecting on the VPIN dispute"
  (*Journal of Financial Markets* 17, 53-64, 2014; earlier CREATES research paper 2013-42) [PR, search-verified
  here], VPIN is "largely driven, and significantly distorted, by the volume and volatility innovations".
- The VPIN authors' rejoinder is in the same volume, pp. 47-52 [PR, search-verified here].

**C. Mechanism (claimed).** When informed traders dominate, imbalance rises and market makers widen spreads or
withdraw, so volatility follows.

**D. Mathematics.** VPIN = Σ_{τ=1}^{n} |V_τ^S − V_τ^B| / (n·V_bucket), with buy and sell volume from BVC. On bars, the
buy/sell split is a function of ΔP/σ, so VPIN on bars is a smoothed |return|/σ on a volume clock: "a proxy of a proxy"
[atlas 02 §3.12].

**E. Data.** Pine exposes no trade-count series; volume is a count only where `syminfo.volumetype == "tick"`
[atlas 08 §3.17; unverified for every feed]. Tick volume on FX and CFDs counts quote updates. Atlas 08 §3.17 gives
tick volume trust wV 0.4 and EXCLUDEs trade intensity.

**F. Implementation.** Not built.

**G. Reliability.** On a ground-truth tape, inferred VPIN diverges substantially from true VPIN [PRE, paper-index: Qin
& Yang 2026, via atlas 02 §3.12]. The flash-crash claim is disputed in the peer-reviewed literature, as above.

**H. Failure.**
- Reading high bar-VPIN as "informed flow". It is mostly recent |return| and volume.
- Double-counting it with the engine's volatility state.

**I. Validation.** None proposed. The volatility it might predict is already modelled by M09 and M20 from range.

**J. APEX integration.** **Not used, because** on bars it re-expresses range and volume, which M09 and M10 already
read. Its toxicity reading is disputed even on true tapes [LEDGER row 117: EXCLUDE].

**K. Sources.** Easley et al. (2012); Andersen & Bondarenko (2014), their follow-up and the rejoinder; Qin & Yang
(2026) [PRE]; atlas 02 §3.12; atlas 08 §3.17; KB03 §10.

---

## T8. Stop clusters, cascades and the post-sweep burst

**A. Concept.**
- Protective stops rest beyond obvious levels. A trade-through triggers them as market orders, which can push price
  further: a cascade.
- The DOL methodology calls these resting stops "liquidity". At bar level, the claimed signature is larger two-sided
  ranges for a few bars after a level is swept.

**B. Foundation.**
- Osler (2003, 2005) [PR, study-verified, via KB03 §11]: stop-loss and take-profit orders cluster near round numbers,
  and crossings produce extra short-run movement.
- Direct evidence of stops clustering beyond *swing* extremes was not found [KB03 §11 B].
- Stop hunting appears in regulatory records [DOC, via KB03 §11]. Its frequency is unknown, so any claim that it
  explains a given sweep is L5.

**C. Mechanism.** The cascade (one-sided market orders) is followed by a return of liquidity providers. Both
continuation and throwback become more likely, which is a volatility effect, not a direction.

There is a competing explanation that needs no stops at all. A sweep bar must extend beyond a prior extreme, so it is
on average a **large** bar. Large bars are followed by large bars (volatility clustering). MS1 tests which explanation
carries the measured burst.

**D. Mathematics.**
- The B10 burst ratio and atlas 02's σ_eff factor are in KB03 §11 D.
- MS1 adds a second control: x_t = TR_t/A_{t−1}, the sweep bar's own range in units of the previous ATR. This is the
  same quantity as the engine's shock test TR_t ≥ 3·A_{t−1} [REG VOL-05; MATH F-20].

**MS1: is the burst specific to sweeps?** Run from the repository root:
`python3 -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/ms1_burst_specificity.py` (6.8 s).

Method. The definitions and the decision rule were frozen in the file header before any outcome was computed:
- Sweep bar as in B10: a live pivot-5 pool (at most 200) traded through, with high > level or low < level, whatever
  the close.
- Outcome: E_t(K) = (max H − min L over t+1..t+K)/A14_t.
- R2 is the mean over sweep bars of E / mean(E of non-sweep bars in the same ATR5/ATR50 decile × own-range decile
  cell), with a calendar-week bootstrap (1,000 resamples).
- Rule at K = 3: "large-bar effect" if R2 < 1.03 or its CI includes 1 on at least 4 of 6 series.

| Series | Sweep share of bars | Share of sweep bars that are shock bars | R1, B10 replication | R2b, ATR-ratio match only | **R2, plus own range** | Excess removed by own-range match | R3, large non-sweep bars |
|---|---|---|---|---|---|---|---|
| NQL 5m (2022-12 to 2025-12) | 9.1% | 9.0% | 1.102 | 1.118 | **1.004** [0.996, 1.013] | 97% | 1.271 |
| NQL 1h | 8.9% | 18.3% | 1.277 | 1.324 | **0.994** [0.963, 1.025] | 100% (R2 below 1) | 1.612 |
| ES 5m (2026 quarter) | 9.1% | 8.8% | 1.082 | 1.097 | **1.002** [0.971, 1.037] | 98% | 1.269 |
| GC 5m (2026 quarter) | 8.9% | 11.3% | 1.143 | 1.163 | **1.051** [1.008, 1.100] | 69% | 1.244 |
| BTC 1h (2020-2025) | 8.9% | 17.6% | 1.196 | 1.225 | **1.021** [0.999, 1.042] | 91% | 1.317 |
| BTC 15m (2020-2025) | 8.9% | 14.8% | 1.205 | 1.241 | **1.076** [1.062, 1.090] | 68% | 1.294 |

All values are at K = 3. "Excess removed" is 1 − (R2 − 1)/(R2b − 1), computed from the output file.

- **Decision (frozen rule): large-bar effect**, on 4 of 6 series.
- At K = 10 and K = 30, R2 lies between 0.984 and 1.026 on every series.
- Sweep bars are larger than other bars: the median x is 1.37-1.80, against 0.74-0.85 for non-sweep bars.
- Top-decile-range bars that are not sweeps show a larger ratio (R3 1.24-1.61) than sweep bars do (R2b
  1.10-1.32).
- The B10 burst replicates (R1 × 1.08-1.28). Most of it is the sweep bar's own size.

**MS1b: the residual, split by close.** Run from the repository root:
`python3 -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/ms1b_burst_by_close.py` (7.8 s). This is
descriptive and has no decision rule.

The split follows M06's distinction. A sweep bar that closes beyond at least one level it traded through is
"closed-through", the bar analogue of 7b. A bar that closes back inside every swept level is "closed-back", the bar
analogue of 8. Each group gets R2 at K = 3 against the same reference:

| Series | Closed-through share | Closed-through R2 | Closed-back R2 |
|---|---|---|---|
| NQL 5m | 51.1% | 0.993 [0.981, 1.005] | 1.017 [1.003, 1.030] |
| NQL 1h | 50.8% | 0.994 [0.953, 1.035] | 0.999 [0.956, 1.045] |
| ES 5m | 50.6% | 1.008 [0.974, 1.040] | 1.008 [0.965, 1.050] |
| GC 5m | 51.2% | 1.109 [1.048, 1.187] | 1.003 [0.950, 1.060] |
| BTC 1h | 51.7% | 1.039 [1.011, 1.068] | 0.999 [0.973, 1.027] |
| BTC 15m | 54.3% | 1.116 [1.099, 1.134] | 1.029 [1.014, 1.044] |

Where a residual exists (GC 5m, BTC 15m, and weakly BTC 1h), it sits mainly on bars that **closed beyond** the
level (+4-12% at K = 3). Closed-back bars keep at most a small one: +1.7% on NQL 5m and +2.9% on BTC 15m, with CIs
just above 1, and none elsewhere. On GC 5m and BTC 15m the closed-through residual fades by K = 10 (1.046, 1.043)
and is gone by K = 30. On index futures, neither group keeps a residual above +2%. This is the opposite of the
"stop run then reversal" reading, which would put the extra movement after rejections.

**E. Data.** NQL 5m and 1h, ES 5m and GC 5m (CME, raw), and BTC 1h and 15m (Bitstamp, 2020-2025), from the project
loader `apexdata`.

**F. Implementation.**
- The engine's shock flag is range-keyed: TR_t ≥ 3·A_{t−1}, with the V check failing while shockAge < ⌈H/4⌉
  [REG VOL-05; MATH F-20]. It removes markers; it does not widen a band.
- σ_eff is not built [ARCH; LEDGER row 75].
- MS1 supports that choice. It also shows that the shock flag fires on only 9-18% of sweep bars, so the range
  information sits mostly *below* the 3-ATR threshold.

**G. Reliability.**
- MS1 and MS1b are exploratory: one run, frozen rule, no hold-out.
- ES 5m and GC 5m cover one 2026 quarter.
- The pivot-5 pool is a simplification of the engine's 40-candidate pool.
- The residual on GC 5m and BTC 15m (+5-8% at K = 3) is not explained and is not ruled out as a sweep effect.

**H. Failure.**
- Building a sweep-keyed volatility multiplier. It would double-count range, which M09 and M20 already see through
  the ATR, and give sweeps a mechanism the data do not require.
- Reading the residual as direction.
- Applying the effect to daily equities, where B10 found none [KB03 §11 G].

**I. Validation.**
- **Re-specify VX-02-4 / LIQ-E11 as range-keyed.** Compare forecast-band coverage and pBase calibration for trials
  opened within 3 bars of a large-x bar (x deciles), with and without a TR/A_{t−1} term, and then test whether a
  sweep or closed-through indicator adds anything over x.
- The B11 ledger bias (a random level reached +2.1 to +3.4 pp more often after sweep bars on BTC [KB03 §11 G]) should
  be re-measured with the baseline matched on x. MS1 suggests it is the same large-bar effect.

**J. APEX integration.**
- M09: the shock flag stays range-keyed.
- M20 and M21: no σ_eff.
- M06: swept/rejected remain lifecycle states, not volatility inputs.
- σ_eff is **not used, because** MS1 attributes 68-100% of the burst to the bar's own range.

**K. Sources.** Osler (2003, 2005); KB03 §11, §15; study orderflow_micro B10, B11; atlas 02 §3.15; LEDGER row 75;
REG VOL-05; MATH F-20; MS1; MS1b.

---

## T9. Real-time provenance: volume types, delayed feeds and the proxy-labelling standard

**A. Concept.** Before a number is trusted, two questions apply: what was measured (exchange volume, tick count,
venue-only volume) and when it arrived (live, delayed, stale). Any estimated microstructure quantity must say that it
is an estimate.

**B. Foundation.**
- TradingView supplies CME data in a 10-minute delayed mode on free plans [DOC, study-verified via KB03 §12].
- In the internals study, unaligned delayed data produced a spurious predictor: t = +14.3 before alignment and −0.4
  after [study x1_internals, via KB03 §12 B].

**C. Mechanism.**
- A delayed or quiet feed leaves the last bar old. Cross-symbol logic then mixes times.
- `timenow − time` cannot separate "the feed is late" from "no trade printed" on thin symbols. 1m coverage on QG, M6E
  and ZC is 0.43-0.81 per day [DL P11].

**D. Mathematics.** The delayed-feed rule is proposed differently in two places:
- atlas 02 §3.16: `timenow > time_close + 90 s`, latched after 3 updates;
- REG DQ-07: `timenow − time ≥ Δ + 60 s`, display only.

Neither has been measured live [DL P11]. With a feed delay d, the atlas fixed-margin test is true for a fraction
≈ (d − 90 s)/tf of each bar when tf > d. A simulation with d = 600 s reproduces it: 100% on 1m and 5m, 56.7% on 15m,
14.2% on 1H [atlas 02 §3.16, R10]. So on slower charts the flag is off most of the time even on a delayed feed.

The five-part label standard is in atlas 02 §5.1: plain name, qualifier ("est." or "proxy"), method, data source and
evidence level.

**E. Data.** Volume type comes from `syminfo.volumetype`. Trust weights are in KB11 §3 (wV); tick volume has wV 0.4
[atlas 08 §3.17].

**F. Implementation.**
- M01 has the delayed-feed chip and alert suffix "feed delayed or no recent trade" [DL RI-3]. It is never a gate,
  because a gate would break historical/live equivalence [ARCH §20 A-2].
- M10: wV, RVOL and THIN are readouts only.
- M25 applies the labels.
- M26 / VP-H1 lints the forbidden words.

**G. Reliability.** The wording rule is a design decision, not a measurement. The delayed-feed formula is untested
(L4).

**H. Failure.**
- Gating markers on a delayed-feed guess.
- Showing an unlabelled estimate.
- Wording that asserts intent: "absorption", "institutional buying" (spec ∞ §3.4).

**I. Validation.** RI-3 / VX-02-3: a live check of the chip on a delayed CME chart and on a thin symbol (DL; atlas 02
§8). VP-H1 L-WORDS grep in the red team.

**J. APEX integration.** M01 (chip), M10 (trust), M24 (alert suffix), M25 (labels) and M26 (lint).

**K. Sources.** KB03 §12; KB11 §2-§3; atlas 02 §3.16, §5.1; atlas 08 §3.17; DL P11, RI-3; REG DQ-07; ARCH §20 A-2;
VALIDATION_PLAN VP-H1; LEDGER row 223.

---

## Decisions for APEX

| Item | Decision | Module | Supporting evidence |
|---|---|---|---|
| Round-trip cost c (presets ESTIMATED, Manual, INCOMPLETE) | CORE | M22 | E12 A3, B3, R10.3; LEDGER row 204 |
| CRR / CRR′ gate, bands 0.05 / 0.10 | CORE | M22 → M23 | E12 C1-C2; ARCH §11.2-§11.3 |
| CMR | CONTEXT (readout) | M22 → M25 | LEDGER row 206 |
| TQ | EXCLUDE | — | LEDGER row 205 (0 of 25; reversed in 14 of 25) |
| THIN_WINDOW cost multiplier m = 1.5 (CME 16:00-18:00 ET) | CORE, as in ARCH; scope noted in Unknowns U5 | M12 → M22 | ARCH §11.1; KB11 V1 |
| Trade-through hits (O1) and fills (O7); touch stops; stop first on a shared bar | CORE | M21, M23 | atlas 16 R4a-T5; E17 T6; KB22 X1 |
| Impact term | Not used; document as "unknown; formula of the same order as the half-spread on NQ, YM, GC" | M25 / DL text only | MS2; atlas 02 R10 |
| Delta, CVD, OFI, footprint, absorption, exhaustion, stacked imbalance, VPIN, iceberg detection, trade intensity | EXCLUDE | — | E10 F2, B4, Q4c; LEDGER row 117; T7 B |
| "Estimated pressure (proxy)" display | OPTIONAL-OFF, weight 0 (LEDGER); not built in v1 (REG) | M10, M25 if built | LEDGER row 117 |
| σ_eff post-sweep factor | Not used; re-specify LIQ-E11 / VX-02-4 as range-keyed | (M09, M20, M21 if ever built) | MS1, MS1b |
| Shock flag TR ≥ 3·A_{t−1} | CORE (permission) | M09 → M23 | REG VOL-05; MS1 (range carries the burst) |
| Delayed-feed chip | Display and alert suffix only | M01, M24, M25 | ARCH A-2; DL RI-3 |
| Volume trust wV, RVOL, THIN readouts | CORE readouts, weight 0 | M10 | KB11 §16 |
| Five-part proxy label; L5 wording ban | CORE (lint) | M25, M26 | atlas 02 §5.1; LEDGER row 223; VP-H1 |

---

## Disagreements

The architecture governs the engine in every row.

| # | Topic | Reading A | Reading B | Governs | Note from this role |
|---|---|---|---|---|---|
| D1 | Meaning of "liquidity" | DOL / spec ∞ §7: resting stops beyond levels, a "pool" to be drawn to (L4 model term) | Microstructure (Kyle 1985): tightness, depth, resiliency of the book | ARCH uses the DOL sense for M04-M06 objects | Both are legitimate, but they are different objects. In the UI, "pool" must never imply measured depth (L5 if it does). Atlas 08 §3.22 found volume as pool size null |
| D2 | Intrabar delta display | atlas 02 §3.8: INCLUDE-OPTIONAL, labelled tick-rule estimate | LEDGER row 117: OPTIONAL-OFF, weight 0; REG/DL: not computed in v1 | ARCH/REG (not computed) | E10 F2 weakens the atlas case further: 1-minute intrabars sit below the hourly candle on true flow. KB03 §13 item 1 agrees |
| D3 | Post-sweep σ_eff | atlas 02 §3.15: INCLUDE-CORE (M09 → M17/M20/M21) | LEDGER row 75: OPTIONAL-OFF pending LIQ-E11; ARCH: not built | ARCH | MS1 supports ARCH: own range carries 68-100% of the burst. The LIQ-E11 design should be range-keyed |
| D4 | Delayed-feed rule and role | atlas 02 §3.16: `timenow > time_close + 90 s`, latched after 3 updates, disables cross-symbol realtime logic | REG DQ-07: `timenow − time ≥ Δ + 60 s`; ARCH §20 A-2: display only; DL RI-3 wording | ARCH | Neither formula is measured. A gate would break history/live equivalence |
| D5 | Cost gate formula | atlas 02 §3.7: cost-dominated when c_ATR ≥ 0.10·min(d_T, d_S) | ARCH §11: CRR′ = c/S plus a survival-weighted break cost; bands 0.05/0.10 | ARCH | The atlas rule predates E12. KB03 §13 item 4; KB22 §14 |
| D6 | Session cost multiplier | atlas 02 §3.7: m = 2 in roll windows and the first bar after an open; atlas 16/17: m = 1.5, also around the FX rollover | ARCH §11.1: m = 1.5 in 16:00-18:00 ET, CME futures only | ARCH | None of the three covers the measured 2.4-3.6× Asian-hour cost per unit of move [E12 B1; DL P7]. See Unknowns U5 |
| D7 | Retail impact | atlas 16; KB21 §4: "assumed negligible" [unverified] | ARCH: no term (silent) | ARCH (no term) | MS2: one-lot formula impact 0.25-1.57 × the half-spread. The *text* "negligible" should be replaced by "not modelled". KB03 §13 item 5 |
| D8 | THIN role | atlas 08 §3.5; LEDGER row 109: CORE input to costs and alert suppression | REG VLM-03 / RI-5: readout only; the multiplier uses the clock window | ARCH/REG | KB11 §15 item 2. On 5m, P(THIN) is 0.126 in the 16-18 ET window against 0.024 outside: the two answer different questions [KB11 V1] |
| D9 | Hit definition | spec ∞ question: "will price touch the selected liquidity pool within H bars?" | ARCH O1: strict trade-through, high > T; equality is not a hit (E3 A.0) | ARCH | Microstructure supports ARCH. An exact touch is a queue-dependent non-event on about 2.1/G of first returns [atlas 16 R4a-T5] |
| D10 | Sweep definition in research vs engine | B10, MS1: any first trade-through of a pivot-5 pool, whatever the close | M06: 7b swept (high > P and close > P) vs 8 rejected (close ≤ P), over the 40-candidate pool | ARCH (for the engine) | Research results on "sweeps" pool both. MS1b shows that the residual burst, where present, is on closed-through bars |
| D11 | Terminology "level" | Spec: evidence level L1-L5; market data "Level 1/2"; atlas 02 "levels 0-6" | — | This document: "rung" for the ladder | Wording only; avoids reading "Level 2 data" as an evidence level |

---

## What remains unknown

| # | Unknown | Why it matters | What would settle it |
|---|---|---|---|
| U1 | Whether intrabars of 1 minute or finer from the **same venue** recover aggressor flow beyond the bar's return | The only route that could reopen T6 | VX-02-1 with public Binance 1-minute klines (taker-buy volume); not yet downloaded |
| U2 | The real spread and slippage per root and session | Every preset is an assumption [DL P7] | User fills or quote history (DL §9) |
| U3 | Impact at user sizes; the value of Y for these contracts | MS2 shows that the formula cannot be dismissed | Own fills against the arrival price |
| U4 | Whether the residual burst on GC 5m and BTC 15m (+5-8% at K = 3 over all sweep bars; +11-12% on closed-through bars) is a sweep effect or a finer range effect | It decides whether a range-keyed LIQ-E11 needs a sweep term | Range-keyed LIQ-E11 with an x-matched hold-out; larger GC sample |
| U5 | Whether a session cost multiplier for Asian hours would change gate decisions | 2.4-3.6× the cost per unit of move is unmodelled [E12 B1] | A pre-registered M22 variant on E12 cells; none is planned |
| U6 | Whether the delayed-feed rule fires correctly in real time | Untested formula [DL P11] | RI-3 live check |
| U7 | Whether stops cluster beyond swing extremes (not only round numbers) | It is the mechanism the DOL methodology assumes | Order-book or stop-order data; none available [KB03 §11 B] |
| U8 | Whether the B11 ledger-baseline bias disappears once matched on x | It affects how M21 and the placebo should condition | Re-run B11 with x-decile matching |
| U9 | Whether the 2.1/G touch law holds out of period | It sizes the touch-fill optimism | R4A-X01 |

---

## Checks run

| Check | Command (from `/home/user/m`) | Output | Runtime |
|---|---|---|---|
| MS1 burst specificity (frozen rule) | `python3 -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/ms1_burst_specificity.py` | `checks/ms1_burst_specificity.out.txt` | 6.8 s |
| MS1b burst by close (descriptive) | `python3 -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/ms1b_burst_by_close.py` | `checks/ms1b_burst_by_close.out.txt` | 7.8 s |
| MS2 impact vs half-spread (arithmetic) | `python3 -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/ms2_impact_vs_halfspread.py` | `checks/ms2_impact_vs_halfspread.out.txt` | < 2 s |

- All three checks read local data through `apex/validation/python/apexdata`.
- None of them changes an engine decision by itself.
- None is a Phase 6 pre-registered test.

---

## Sources

**Peer-reviewed [PR]**
- Kyle, A. S. (1985). Continuous auctions and insider trading. *Econometrica* 53(6), 1315-1335. [search-verified
  here, including the tightness/depth/resiliency definitions]
- Glosten, L. R. & Milgrom, P. R. (1985). Bid, ask and transaction prices in a specialist market with heterogeneously
  informed traders. *Journal of Financial Economics* 14(1), 71-100. [search-verified KB03]
- Roll, R. (1984). A simple implicit measure of the effective bid-ask spread in an efficient market. *Journal of
  Finance* 39(4), 1127-1139. [search-verified KB03]
- Lee, C. M. C. & Ready, M. J. (1991). Inferring trade direction from intraday data. *Journal of Finance* 46(2),
  733-746. doi:10.1111/j.1540-6261.1991.tb02683.x. [publisher-verified 2026-12-17]
- Easley, D., López de Prado, M. & O'Hara, M. (2012). Flow toxicity and liquidity in a high-frequency world. *Review of
  Financial Studies* 25(5), 1457-1493. [search-verified KB03]
- Andersen, T. G. & Bondarenko, O. (2014). VPIN and the flash crash. *Journal of Financial Markets* 17, 1-46.
  DOI 10.1016/j.finmar.2013.05.005. [search-verified here; DOI confirmed in the RePEc record 2026-12-17]
- Andersen, T. G. & Bondarenko, O. (2014). Reflecting on the VPIN dispute. *Journal of Financial Markets* 17, 53-64;
  earlier version CREATES Research Paper 2013-42, Aarhus University. [search-verified here, abstract-level]
- Easley, D., López de Prado, M. & O'Hara, M. (2014). VPIN and the Flash Crash: a rejoinder. *Journal of Financial
  Markets* 17, 47-52. [search-verified here]
- Almgren, R. & Chriss, N. (2000/2001). Optimal execution of portfolio transactions. *Journal of Risk* 3(2), 5-39.
  [search-verified KB22]
- Perold, A. F. (1988). The implementation shortfall: paper versus reality. *Journal of Portfolio Management*, Spring
  1988. [search-verified KB22]
- Chakrabarty, B., Pascual, R. & Shkilko, A. (2015). *Journal of Financial Markets* 25, 52-79. [study-verified, via
  KB03]
- Chordia, T., Roll, R. & Subrahmanyam, A. (2005). Evidence on the speed of convergence to market efficiency.
  *Journal of Financial Economics* 76(2), 271-292 (May 2005). doi:10.1016/j.jfineco.2004.06.004. [publisher-verified
  2026-12-17]
- Cont, R., Kukanov, A. & Stoikov, S. (2014). The price impact of order book events. *Journal of Financial
  Econometrics* 12(1), 47-88; arXiv 1011.6402. [search-verified KB03]
- Tóth, B. et al. (2011). Anomalous price impact and the critical nature of liquidity in financial markets.
  *Physical Review X* 1, 021006; arXiv 1105.1694. [search-verified KB03]
- Osler, C. (2003). Currency orders and exchange rate dynamics. *Journal of Finance* 58(5), 1791-1819; Osler, C.
  (2005). Stop-loss orders and price cascades in currency markets. *Journal of International Money and Finance*
  24(2), 219-241. [study-verified, via KB03; the 2005 volume and pages search-verified here]
- Handa, P. & Schwartz, R. (1996), *Journal of Finance* 51(5); Linnainmaa, J. (2010), *Journal of Finance* 65(4).
  [study-verified via abstracts, via KB03/KB22]

**Preprints and working papers [PRE]** (not peer-reviewed)
- Bouchaud, J.-P., Farmer, J. D. & Lillo, F. (2008). How markets slowly digest changes in supply and demand. arXiv
  0809.0822. Published as Chapter 2, pp. 57-160 of *Handbook of Financial Markets: Dynamics and Evolution*, eds. T.
  Hens & K. R. Schenk-Hoppé (Elsevier, Handbooks in Finance, 2009). [paper-index, via atlas 02 §3.6; chapter, pages
  and year publisher-verified 2026-12-17 on the ScienceDirect table of contents]
- Qin, B. & Yang, R. (2026), arXiv 2606.04217. [paper-index, via atlas 02 §3.12]

**Official documentation [DOC]**
- TradingView Pine Script v6 reference and user manual (local mirror): `bid`/`ask`, `request.footprint`,
  `request.security_lower_tf`, `timenow`, `syminfo.volumetype`. [as cited by atlas 02, DL and ARCH]
- CME Globex matching algorithms. [via KB02]
- TradingView statement on delayed CME data; UK FCA final notices (2014, 2015). [study-verified, via KB03]

**Educational [EDU]**
- None relied on for a number.

**Practitioner hypotheses [PH]** (L5; never stated as fact)
- "Absorption means reversal", "exhaustion", "stacked imbalance", "delta divergence", "stop hunting explains the
  sweep", "volume at a swing measures its pool".

**Project sources**
- Experiments:
  - E10 `apex/research/experiments/E10_volume_vwap.md` (A6, B4, F2, Q4c, R5);
  - E12 `apex/research/experiments/E12_tradeability.md` (header, A3, B0, B1, B3, H3a, H3e, C1-C5, R10);
  - E17 T6, via ARCH §12.8;
  - E3 A.0, via ARCH O1.
- Atlas (`apex/MARKET_KNOWLEDGE_BASE/`): `02_market_microstructure.md` (§1, §2, §3.6-§3.16, §5.1, §8, R10);
  `08_volume_vwap.md` (§3.5, §3.17, §3.22); `16_futures_execution.md` (R4a-T4, R4a-T5, §8);
  `17_risk_transaction_costs.md`.
- Knowledge base: KB03 §2-§13, §15; KB22 §3-§5, §7-§8, §11, §14, X1; KB11 §2-§3, §15-§16, V1; KB35 §1.
- Engine documents: `apex/APEX_ARCHITECTURE.md` §3.1, §6.2, §10.1 (O1), §11.1-§11.3, §12.8, §16 R7, §20 A-2, §20.2
  R-75; `apex/APEX_FEATURE_REGISTRY.md` DQ-07, VOL-05, VLM-03, RSK-02/03, removals; `apex/APEX_DATA_LIMITATIONS.md`
  §1, §9, P7, P9, P11, N8, RI-3; `36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` rows 75, 108-109, 117, 204-206, 223;
  `33_VALIDATION/VALIDATION_PLAN.md` VP-H1.
- Studies: `dev-notes/study/orderflow_micro.final.md` (§1.4, §1.9, B10, B11), trade_mgmt T4-A, x1_internals.
- Checks for this document: MS1, MS1b, MS2 (see "Checks run").
