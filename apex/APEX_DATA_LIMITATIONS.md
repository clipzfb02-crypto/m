# APEX ∞ · Data Limitations (canonical)

- **Status:** Phase 4 deliverable required by APEX ∞ Part XXIX ("data coverage and proxy limitations"). Written 2026-12-03 by the specification writer (registry).
- **Authority:** subordinate to `apex/APEX_ARCHITECTURE.md` ("ARCH §n") and `APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md` ("row N", "C-NN"). Feature ids (NRM-02, DOL-01, …) are those of `apex/APEX_FEATURE_REGISTRY.md` ("REG"); formula numbers are those of `apex/APEX_MATHEMATICS.md` ("F-nn", "MATH AI-n"). Inconsistencies are recorded in **§8 Architecture issues**, not resolved silently.
- **Sources:** `apex/research/DATA_CATALOG.md` ("DC §n"), the data sections (A1 / A.0 / §1.1 / §3) of experiments E1-E17, `apex/research/OFFLINE_TOOLCHAIN.md` ("OT §n"), the asset-class KB documents 23-27 ("KB 23" …), and the Pine v6 documentation mirror (`docsrc/jabez4jc_pinescriptv6/`: `writing_scripts/limitations.md`, `reference/syminfo.md`, `reference/bar_variables.md`, `concepts/other_timeframes_and_data.md`; cited "Pine docs").
- **Verification register:** as ARCH §1.3 (reconciled 2026-12-05: E10 and E11 verified with corrections on 2026-12-04; E17 by R10 + R10b on 2026-12-04, [P-E17] resolved 2026-12-05). Provisional: [P-E2]; E14 (VC in PineTS only, TradingView NOT RUN) and E13 (VC on DOL v2, not run on APEX) were R10-verified on 2026-12-04, so both flags are cleared.
- **Nothing here is a new measurement.** Numbers are quoted from the cited sections; arithmetic marked "computed here" uses only ARCH and MATH constants.

---

## 0. Bottom line

1. **The target reads only the chart's own symbol:** OHLC, volume, bar times, symbol metadata (`syminfo.*`), its higher/lower-timeframe copies through `request.*`, and the user's inputs. The market data panel (on by default, 1m to 4h charts) also reads VIX (or a VIX-futures price), the dollar index, the US 10-year yield and, on some index symbols, the QQQ or SPY perpetual, and holds a fixed list of 2027 release dates. It never changes the target. No bid/ask, order book, footprint, open interest, funding or option chain is read (§1).
2. **The research evidence is futures- and BTC-shaped.** Every pre-registered experiment ran on CME futures (NQ 1m 2022-12 → 2025-12; 51 CME roots for one quarter, 2026-01 → 2026-04; CME 1h 2025-03 → 2026-04) and Bitstamp BTC/USD (1h 2016 → 2025). There are **no intraday equities, ETFs, spot FX or crypto perpetual OHLCV** in any experiment (DC §0, §6). FX evidence is two CME FX futures over 29 days, plus KB-level studies on two old spot files.
3. **So APEX is evidence-backed on CME equity-index and energy futures (≤ 1h) and on BTC (1h)**, mechanically usable but unvalidated on FX, stocks, ETFs and other futures. ARCH encodes this: the research-calibrated prior exists only for EQIDX/ENERGY ≤ 15 min at H = 60, every other chart uses the regime-blind p₀ with the on-chart level learner and the label "unvalidated market", and markers need a cost model that exists as a preset only for ES, MES, NQ, MNQ, YM, RTY, GC, CL and crypto (ARCH §8.2, §11.1, R-15).
4. **One quarter of CME intraday data is one regime.** The CME 1m files (Jan-Apr 2026) sit in crisis-level implied volatility for energy and metals (OVX at the 98.4th, GVZ at the 99.3rd percentile of 2009-2025; KB 23 #12). Only NQ (3 years) and BTC (9 years) carry multi-regime evidence.
5. **What the platform itself does was never observed:** TradingView compile, Bar Replay, realtime alerts, the Profiler, TradingView's continuous-contract roll dates and back-adjustment, its 4h bar anchor, and plan-dependent history depth (OT §6; E14 R10: PineTS only). Every Pine mechanic is verified in PineTS only (E14 VC), and no "non-repainting" claim is made before the Phase 6 audit (VALIDATION_PLAN AC-4/AC-7). E13 is R10-verified on DOL v2 only, and its tick replay (C7) cannot see commit-vs-reload divergence, which only the static lints and the user's Bar Replay can catch.
6. **Proxies are named, typed and weighted 0.** Tick volume, single-venue crypto volume, estimated costs, manual event times, session membership from bar opens, and the intraday volatility clock are proxies with measured or stated distortions (§3). None of them enters a score, rank, direction or probability; the cost and event proxies can only remove a marker.
7. **After Phase 6 (2026-12-23) these limits stay open.** All statistics use data that the design had also seen. 4h, daily and weekly charts have stress tests but no reach statistics (N11); on weekly charts no second build checks the monthly levels. CPI days were not tested (N10). Tooltips, tables, object styles and part of the alert classes and higher-timeframe reads were not compared. The 80% range held about 73% on ES and NQ 5m in volatile times. A later first bar can change the target for a while. See `APEX_TESTS/phase6/RESULTS_SUMMARY.md`.

---

## 1. What a TradingView indicator can observe

| Data | Pine source | Availability | APEX use (REG ids) |
|---|---|---|---|
| OHLC of the chart symbol | `open/high/low/close` | every symbol; history-buffer reach 10,000 bars for OHLC/`time`, 5,000 for other series (Pine docs limitations) | everything; `max_bars_back(time, 5000)` (ARCH §5) |
| Volume | `volume`, `syminfo.volumetype` ∈ {"base", "quote", "tick", "n/a"} | exchange volume on futures; broker tick counts on spot FX; venue or aggregated volume on crypto; none (0/na) on cash indices | trust gate and readouts only (VLM-01-04), weight 0 |
| Bar time | `time`, `time_close`, `timeframe.in_seconds()` | every symbol | slots, sessions, τ strides, event windows (SES-01-04, INT-02) |
| Symbol metadata | `syminfo.mintick`, `pointvalue`, `type`, `root`, `timezone` | every symbol; `type` values differ between doc pages (RI-4) | units, cost conversion, asset class (NRM-08-10) |
| Chart type | `chart.is_standard` | every chart | non-standard guard (DQ-04) |
| Higher timeframes of the same symbol | `request.security(…, expr[1], lookahead_on)` | every symbol; 40 unique `request.*` calls (64 on Ultimate) | R1-R6: 6 calls (HTF-01-04, LIQ-02) |
| Lower-timeframe arrays | `request.security_lower_tf` | up to 100K intrabars on Basic-Premium, 125K Expert, 200K Ultimate (Pine docs) | R7: exact session H/L where bar-open membership is inexact (SES-02) |
| Another symbol | `request.security(symbol, …)` | any symbol the platform offers | R8-R11, ON by default, market data panel only (ARCH R-166); the target never reads them |
| Bid / ask | `bid`, `ask` | **only on the "1T" timeframe**, `na` on every other timeframe (Pine docs bar_variables) | not used: spreads are user inputs or presets (RSK-02) |
| Volume footprint | `request.footprint()` | Premium and Ultimate only; one call per script; buy/sell classified from intrabar price action (Pine docs) | **not used**: it is itself an intrabar classification proxy, and a script that calls it cannot run on lower plans (§3 P9) |
| Economic series | `request.economic()` | values of economic series | not used: it gives values, not release timestamps, so event windows stay a manual list (INT-01) |
| Corporate data | `request.earnings/dividends/splits` | stocks | not used in v1 (KB 26 lists earnings gating as INCLUDE-OPTIONAL; RI-10) |
| Wall clock | `timenow` | realtime bars only | delayed-feed display only, never a gate (DQ-07; A-2) |
| History depth | chart bars | at least 5,000 (Basic), 10,000 (Essential, Plus), 20,000 (Premium), 25,000 (Expert), 40,000 (Ultimate) when the data exist (Pine docs limitations) | decides which learned outputs can exist (§6) |
| Not available to Pine at all | — | order book depth, trade-side (aggressor) flags outside the footprint proxy, liquidations, options chains, NAV/iNAV, an event calendar | not computed (REG §9) |

---

## 2. Feature-to-data matrix

**Legend.** Observability: ✓ observable from the chart's own data; ≈ observable only through a proxy or with a known distortion; ✗ not observable. Evidence: **[T]** tested on that asset class in E1-E17 (dataset named); **[K]** KB or atlas study only; **[—]** untested. "p₀" = the regime-blind fallback prior (F-28); "INCOMPLETE" = no cost model, hence no markers until the user enters Manual costs (RSK-02).

| Module · features | CME futures (index, energy; metals, rates, ags) | FX (spot broker feed; CME FX futures) | Stocks | ETFs | Crypto (spot; perpetuals) |
|---|---|---|---|---|---|
| **M01** integrity: GAP, HOLE, standard chart (DQ-01-07) | ✓ [T] E3/E6 gap and hole rules on CME; ≈ roll steps on unadjusted continuous charts (RI-2) | ✓ [—] spot; weekend is a scheduled break of the FX template; FX futures as CME | ✓ [K] every RTH open gaps (GOOG: open beyond the prior high on 19% of days, below the low on 13%, KB 26 #1); a > 4 ATR opening gap blocks markers for H bars; halts shorter than 4 h are invisible to the HOLE rule (KB 26 lists a halt/LULD flag as INCLUDE-OPTIONAL, not built) | as stocks | ✓ [T] Bitstamp outages ≥ 4 h are HOLEs (DC §5.7); 24/7, no scheduled breaks |
| **M02** units: ATR, ticks, TV, asset class (NRM-01-10) | ✓ [T] ATR multiple keeps 34/34 roots in band (KB 23 #3); tick grid verified (DC §5.2); EQIDX/ENERGY/METALS classes | ✓ [K] ATR beats pip thresholds (0.37-0.88 vs 3.9-5.9 pp, KB 24 #9); mintick is the pipette (10-15% of prices on the pip grid); 6J/6C/6S quote the inverse of spot | ✓ [K] daily only (ATR 2.61 vs fixed-$ 10.93 pp on GOOG, KB 26 #6); tick coarse on cheap stocks (≈ 2.7 ticks per 5m ATR at $10) | as stocks | ✓ [T]; ≈ `mintick` knows only today's grid: Bitstamp's effective tick changed up to 100× over history (KB 27 #8); class CRYPTO only if `syminfo.type == "crypto"` (RI-4) |
| **M03** structure (STR-01-08) | ✓ [T] E7 CME 1h, NQ 5m/15m | ✓ [—] spot; [T] 6E/6B 5m only in E9 | ✓ [—] | ✓ [—] | ✓ [T] E7 BTC 1h (BTC carried 71% of pivots) |
| **M04** PD / PW / PM (LIQ-02) | ✓ [T] E3 H1, E8 P1a-b (PD, PW); PM [—] | ✓ [—]; day boundary 17:00 New York; vendor-dependent weekend gaps (EURUSD daily open = prior close on 100% of days 2014-2023 in one vendor file, KB 24 #7) | ✓ [—]; PD is RTH or ETH depending on the chart's session setting | as stocks | ✓ [T] E3 (UTC day, Monday week) |
| **M12/M04** session H/L (SES-02) | ✓ [T] E8 exactness test on CME 1m, incl. the US/UK DST mismatch weeks | ✓ [T] 6E/6B 1m DST (29 days, E8 FX1m); spot [—] | ≈ [—] Asia/London templates are meaningless for US stocks; the equity template is RTH | as stocks | ✓ [T] E8 BTC 1h Part 1 (UTC) |
| **M06** lifecycle: sweep, reclaim, accept (LIQ-08-11) | ✓ [T] E6 CME 1h/15m/5m, NQ 3 years | ✓ [T] 6E/6B 5m (E6); spot [—] | ✓ [—]; opening gap-throughs are GAP-flagged, not sweeps | as stocks | ✓ [T] E6 BTC 1h; ≈ one-venue extremes: daily highs/lows differ between venues by > 100 bp on 0.7-3.3% of days since 2018 (KB 27 #3) |
| **M07** FVG (IMB-01-06) | ✓ [T] E3 H4a | ✓ [—] | ✓ [—]; 3-bar gaps across the overnight gap are open-gap artefacts | as stocks | ✓ [T] E3 BTC 1h |
| **M09** volatility percentile, Hys-B, tercile, shock (VOL-01-07) | ✓ [T] E4 CME 1h/5m; deseasonalised on ≤ 1h | ✓ [K] FX clock differs from index futures (17% of robust variance at 03:00-06:00 NY vs 9%, KB 24 #8); the slot table learns it per symbol [—] | ≈ [K] first-RTH-bar ATR +21% (KB 26 #2); gap-aware TR not built (RI-10) | as stocks | ≈ [T] E4 BTC 1h raw percentile; weekday × hour clock not modelled (weekend abs 1h return 0.53-0.57× weekdays, KB 27 #1; RI-10) |
| **M10** volume trust, RVOL, THIN (VLM-01-04) | ✓ wFeed 1.0 [T] E10 (exchange volume, 0% zero-volume bars, DC §5.7) | ≈ wFeed 0.4 tick volume [T] E10 (tick volume fails RVOL classes at 5m on 6/6 symbols); KB 24: tick count tracks range (ρ 0.65) | ≈ wFeed 0.6 [—] (consolidated vs venue volume undocumented) | ≈ 0.6 [—] | ≈ 0.6 [T] E10 (two BTC venues disagree on 38.5% of RVOL classes; base vs quote units) |
| **M11** auction profile (AUC-01, OFF) | ≈ [T] E10 Q3 (POC ±1-3 rows from coarse intrabars) | ≈ tick volume [—] | ≈ [—] | ≈ [—] | ≈ [T] E10 |
| **M12** THIN window, break calendar (SES-03-04) | ✓ [T] E12: THIN 16:00-18:00 ET; halt, weekend; RTH-only overnight emulated on index futures; CME holiday early closes are not modelled (the calendar assumes a 17:00 ET halt every weekday, E12 R10.4); the CME template applies only to CME, CBOT, COMEX and NYMEX prefixes, so other futures (e.g. EUREX) get gap risk INCOMPLETE and m = 1.0 (E12 R10 pass 2) | ≈ [K] weekend break only; no THIN window (m = 1.0, RI-5); weekend gap median 0.35-0.60 ATR1h (KB 24 #6), not an E12 test | ≈ RTH-only overnight 0.33·1R from E12's **index-futures** emulation [T on ES/NQ/RTY/YM, not on stocks]; earnings gaps not modelled | as stocks | ✓ no scheduled breaks; outages are HOLEs; perpetual funding not modelled |
| **M13** HTF rows (HTF-01-04) | ✓ [T] E11 (D/4H/1H; 4H bins anchored at 18:00 New York: the data lab's assumption, **not verified on TradingView**, DC §1) | ✓ [—] (FX 4h anchor unverified) | ✓ [—]; 4H bars split a 6.5-hour session unevenly | as stocks | ✓ [T] E11 BTC (UTC blocks) |
| **M14** events, reference (INT-01-04) | ✓ manual list [T] E12 (FOMC 24 days on NQ 2023-25; NFP proxy; **CPI not run**); the list is user-typed: lines that do not parse or carry an unknown tier are rejected and counted, never defaulted (E12 R10.4); reference ES↔NQ ρ 0.96 [T] E11 (VC) | ✓ manual list [—]; rollover and swap not modelled | ✓ manual list [—]; earnings dates not read | as stocks | ✓ manual list; reference NQ stale on 32.6% of BTC bars (96.6% at weekends) [T] E11 |
| **M17** reach prior and ranking (DOL-01-10) | RESEARCH curve for EQIDX/ENERGY at ≤ 15 min and H = 60 [T] E3 B.7 (5m-like fit: NQ 2022-25 + NQ/ES/YM/RTY/CL 5m 2026; leave-one-instrument-out ±4.3 pp); every other cell (other H, charts > 15 min incl. all 1h, metals, rates, ags, FX futures) → p₀ + OE50 [T for p₀ on CME: within 1.2-5.9 pp before learning, E4 R4] | p₀ + OE50 [—] | p₀ + OE50 [—] | p₀ + OE50 [—] | p₀ + OE50 [T] (p₀ within 0.9-2.5 pp on BTC before learning; OE50 repairs a wrong prior on BTC, E4 R4). BTC dominated E3's 1h-like curve, which is **not used**: it under-predicts CME 1h by 6.6-10.5 pp (A-9) |
| **M20** cone (FC-01-07) | ✓ [T] E1 CME 5m/1h; E17 NQ 1m-1h, CME 5m/1h (pooled; per dataset, CME 5m fails at H ≥ 40-60 and CME 1h at many H on TEST, E17 R10.5: status capped PROVISIONAL at H ≥ 40, N21) | ✓ empirical per chart [—] | ✓ [—] | ✓ [—] | ✓ [T] E1, E17 BTC 1h |
| **M21** calibration, K4 (CAL-01-08) | ✓ per chart; gate parameters by simulation only (P6-P1) | ✓ per chart | ✓ per chart | ✓ per chart | ✓ per chart |
| **M22** costs, CRR′, tradeability (RSK-01-09) | presets ES, MES, NQ, MNQ, YM, RTY, GC, CL ESTIMATED [T] E12 C3; MYM, M2K, MCL, MGC, SI and all other roots INCOMPLETE until Manual (RI-6) | ✗ no preset → INCOMPLETE; spread unobservable on bars; swap/rollover cost not modelled | ✗ no preset → INCOMPLETE; borrow and short costs not modelled | ✗ as stocks | 12.5 bp preset [T] E12 (BTC 1h; MBT 1m 5 weeks, LOW SAMPLE): the 5 bp taker fee per side fits perpetual base tiers but understates spot base tiers (≈ 10 bp per side at the largest venue, unverified); the MBT rows applied this percent model to CME Micro Bitcoin ($3.50 per contract per side at the median $70,025; the actual MBT fee was not checked) with a 0.5 bp spread below MBT's 1-tick minimum (≈ 0.71 bp; one tick gives BASE ≈ 12.7 bp and CMR_MFE ≈ 0.81 instead of 0.798, immaterial) (E12 R10.6); perpetual funding not modelled (KB 27 #4: median 3.0 bp per 24 h held long, p99 31.7 bp) |
| **M23** markers, ledgers (SIG-01-09) | ✓ tested record [T] E2, E16, E17 on CME + BTC: no edge after costs | after Manual costs only; tested record does **not** cover FX | after Manual costs; not covered | not covered | ✓ preset; tested record includes BTC 1h (E2 C3: 20% of trades; E16 R10 X3: nearest-pool geometry worse than random on BTC) |
| **Not observable on any class** | ✗ order book, aggressor flow (outside the footprint proxy), open interest (not read), options, liquidations | ✗ broker order flow, institutional volume | ✗ NAV, dark-pool share, options | ✗ NAV/iNAV, creations/redemptions | ✗ funding (not in OHLCV), OI, liquidation levels, cross-venue book |

---

## 3. Proxy and distortion register

Each proxy states what APEX would like to know, what it uses instead, how good the substitute measured, and how the chart labels it. None carries directional weight.

| # | Wanted | Proxy used | Measured fidelity / distortion | On-chart treatment |
|---|---|---|---|---|
| P1 | Traded size on spot FX | broker tick count (`volumetype == "tick"`) | tracks activity (deseasonalised ρ 0.65 with range, KB 24 #2) but fails RVOL classes at 5m on 6/6 symbols (E10, row 12) | wV 0.4; volume readouts labelled "tick volume"; weight 0 |
| P2 | Market-wide crypto volume | one venue's volume | two BTC venues disagree on 38.5% of RVOL classes (E10, row 12); Bitstamp minute fills are zero-volume flat candles (16.7% of minutes, DC §4.1) | wV 0.6 (halved when > 10% zero bars); "single venue" label |
| P3 | Cash-index volume and opens | none (index volume 0/na); the cash open | SPX's open captured 0.71 of the ES overnight move; old SPX opens equal the prior close on 95-98% of days (KB 26 #3) | wV 0; the GAP flag still guards the open |
| P4 | The true front-month futures series | TradingView's continuous contract (`ES1!`), rolled on TradingView's schedule, optionally back-adjusted | roll steps 2.0-4.9 ATR1h (ES), 2.1-4.2 (NQ), −228 bp (CL) on unadjusted series (KB 23 #6); research vendors' switch dates differ from both TradingView's and CME's (DC §5.5, §6.4) | a large step is a GAP (no sweep evidence, integInH); no roll detector exists (RI-2); user guide recommends back-adjustment |
| P5 | Exact session high/low | bar-open membership; R7 intrabars when a bar straddles a boundary | bar-open membership exact only when both boundaries fall on the bar grid (0 errors in 148 such cells; exact by construction, so this checks E8's code), else wrong on 50-95% (its transfer to TradingView depends on the bar anchor; E8 R10.5 #7, D.5); NY AM on 1H wrong on 80.2% of 764 NQ days (E8 H2a/H2b, row 40) | EXACT/APPROX flag on every session level |
| P6 | The intraday volatility clock | a per-symbol slot table of mean TR over the last 20 sessions (30-minute slots) | E4 R10 T1: the raw 5m volatility state is mostly the clock; a mean-of-squares clock is stable on only 5/34 roots, a median clock r 0.96-0.98 on index futures (KB 23 #9); no weekday split (crypto weekends, RI-10) | π stays INSUFFICIENT until slots are warm (MATH AI-5); label only gates EXPANDED |
| P7 | Round-trip trading cost | presets (spread + slippage assumed, fees partly verified) or Manual inputs | realised net R tracks the predicted drag across CRR quintiles (E12, row 204), but spread and slippage are assumptions; Asian-hour costs per unit move 2.4-3.6× NY AM (E12 B1) not modelled off the CME thin window | "ESTIMATED" on every cost figure; INCOMPLETE without a model; zero cost never assumed |
| P8 | Event schedule | user's manual list (America/New_York, tiers) | FOMC first-5-minute range 3.7× [3.2, 4.3]; first Friday dilutes NFP (8 of 36 were not NFP days, E12 R10); CPI never measured | empty or stale list = "event risk unknown" on markers, alerts and chip; never pre-filled (C-25) |
| P9 | Aggressor (buy/sell) flow | not used. TradingView's `request.footprint()` classifies lower-timeframe volume by intrabar price action (Pine docs) | against true Binance aggressor flow, 1-minute intrabar classification (Bitstamp intrabars, a linked venue, not Binance's own) agreed 55-64% vs 62-66% for the hourly candle; a same-venue test is still open (E10 G4, R10 R3.7); bar-sign proxies add nothing beyond the bar's own return (ΔR² −0.020 to +0.018) (E10 Q4, row 117) | not computed; "absorption"/"delta" wording banned (row 223) |
| P10 | Gap and halt risk for a held position | E12 C5 per-position defaults: daily halt 2%/1R, weekend 15%/1.5R, RTH-only overnight 33%/1R, survival-weighted (F-58) | weekend gap-through on 24-30% of weekends (2025-26) but 1 of 101 NQ weekends (2023-24): regime-dependent; overshoot 0.9-1.6R is an upper bound on slippage (row 209, R10); the survival weighting itself is untested (P6-B1) | folded into CRR′; tooltip states "estimated" |
| P11 | A delayed feed | `timenow − time` on the realtime bar (proposal, RI-3) | not measured; cannot tell "delayed" from "no trade" on thin symbols (1m coverage 0.43-0.81 per day on QG, M6E, ZC …, DC §5.6) | chip warning and alert suffix only; never a gate |
| P12 | Price grid of old crypto data | today's `syminfo.mintick` | Bitstamp closes on whole dollars 4-17% before 2022, 100% in 2023-25, 47% in 2026 (KB 27 #8) | tick-grid rounding of old levels may differ from the grid they printed on; keys still unique |
| P13 | The reach probability of an unseen instrument | p₀ (Brownian, σ₁ = 0.625 per bar) or the CME-fitted RESEARCH curve | p₀ within 1-6 pp of the truth before learning (E4 R4) and +4 to +6 pp high at H ≤ 20 (E17 T2 L1, VC); the 1h-like level misses unseen instruments by 5-10 pp (E3 B.7); on contracts whose 5m ATR is under ≈ 10 ticks, continuous barrier geometry overstates race outcomes (E10 R10: median 5m ATR 1.6-9.0 ticks on 18 of 21 hold-out contracts; mean g 0.741 vs 0.702 on the tick grid; the E5 HOLD base rate −4.8 pp becomes −0.95 pp [−2.34, +0.38]); p₀ is also continuous and has not been re-checked on the tick grid | K3 only ("model estimate, not calibrated on this chart"); "%" only after the chart's own gate (CAL-04) |
| P14 | HTF bars as TradingView builds them | the data lab's session-aware resampling (4H bins 18-22-02-06-10-14 New York on CME) | ES 4h vs vendor 4h: 98.5% of 1,636 bars agree, mismatches cluster in Mar-Apr 2026 (DC §1); not checked against TradingView | HTF rows read only TradingView's own `request.security` bars; the research-to-platform mismatch is a Phase 6 check |

---

## 4. Data coverage used in the research

### 4.1 Sources (DC §3, §4)

| Id (DC) | What | Span (UTC) | Volume | Main defects |
|---|---|---|---|---|
| NQL | NQ E-mini 1m, back-adjusted continuous (vendor unknown) | 2022-12-26 → 2025-12-11 (1,048,575 rows: truncated at the spreadsheet limit) | exchange, 0% zero | 38 holes > 60 min (holidays); back-adjustment method undocumented |
| CME 1m (51 roots, TopstepX API) | 22 roots from 2026-01-20; others from Feb-Mar 2026 | → 2026-04-15 (≈ 25-63 trading days) | exchange | unadjusted; index-root switches inside the span fall on 2026-03-15, 3 days after the CME roll date (that date is general knowledge, unverified); M2K 1m alternates between H26 and M26 in 1-5-hour blocks at normal volume on 2026-03-09 → 03-13, so a post-hoc window 2026-03-08 22:00 → 03-13 20:59 UTC is excluded; GC 1m 0.71% off-contract, and its G26 → J26 switch (2026-01-20 ≈ 19:59 UTC) is missing from the roll table; thin tails excluded (DC §5.3, §5.5 R10; the June/September 2025 switch timing belongs to the vendor 1h row) |
| CME vendor 1h | ES, NQ, MES, MNQ, MYM, M2K, SI, SIL; CL, MCL from 2025-06 | 2025-03-21 → 2026-04-15 (≈ 6,270 bars) | exchange | GC (12.9%), PL, MGC, YM, RTY excluded by rule (a); their default 1h files are rebuilt from 1m and cover one quarter (YM, RTY 1,400 bars from 2026-01-20; GC 1,087 bars, 2026-01-20 → 03-26), and any use of an excluded vendor file is post hoc (DC §6 item 12); unadjusted: the vendor switched the index roots before the CME roll in 2025, in June ES ≈ 3 weeks early (05-22) and the other seven 4 days early (06-08), in September all eight ≈ 1.5 weeks early (08-31/09-01), each time followed by the deferred contract at ≈ 0.3-3% of normal volume for 4-16 trading days; in December 2025 and March 2026 it switched 3 days after the roll (DC §0.3, §5.5 R10; CME roll dates are general knowledge, unverified); CL holes up to 347 open hours |
| BTC | Bitstamp BTC/USD 1m (spot, one venue) | 2012 → 2026-11-29; use from 2017 | venue; flat zero-volume fills | 8 outage windows ≥ 4 h excluded (one of 13 days) |
| FX | EURUSD 1h (2017-04 → 2018-02, broker tick volume); EURUSD 15m (2022-10 → 2023-10, MT5 export); EURUSD daily 2002-2026 | as stated | tick counts / none | vendor splice in the daily file; used in KB 24 only (E10 F1: seasonality shape) |
| Equities / indices | GOOG daily 2004-2013 (survivor); SPX daily 1999-2026 (spliced); IXIC daily 1999-2018 | daily only | yes / none | no intraday equity or ETF data; KB 26 only |
| Auxiliary | VIX family, DVOL; CFTC COT (ES, NQ); Binance BTCUSDT funding (8-hourly) | various | — | used in KB studies only |
| 1-second | 6E, 6B, M6E, M6B (2026-03-08 → 04-15); MBT, MET (→ 03-27) | weeks | 1-second OHLCV, **no aggressor side** | E10 Q4/Q5 reference only |

### 4.2 Coverage per experiment

| Exp (R10) | Datasets × TF | Span | Exclusions and guards |
|---|---|---|---|
| E1 (VC) | NQ, ES, YM, RTY, CL, GC 5m; NQ, ES, YM, RTY 1h, CL 1h from 2025-06; BTC 1h | 5m 2026-01-20 → 04-15; 1h 2025-03 → 2026-04; BTC 2016 → 2025-01 | GC 1h excluded (interleaving) |
| E2 [P] | NQ 5m, 15m, 1h (NQL); ES, YM, RTY, CL 1h; BTC 1h (8 datasets) | NQL 2022-25; CME 1h 2025-26; BTC 2016-25 | roll guard; CL LOW QUALITY; GC excluded |
| E3 (VC) | 1h: NQ, ES, YM, RTY, CL, BTC; 5m: NQL, NQ, ES, YM, RTY, CL | as above | GC excluded both TFs; segments at holes > 80 h (CME) / 3 h (BTC) |
| E4 (VC) | 1h: ES, NQ, RTY, YM; 5m: ES, NQ, RTY, YM, CL, GC; BTC 1h | 1h 2025-03 → 2026-04; 5m Q1 2026; BTC 2016-25 | GC 1h, CL 1h excluded; R10 found roll-week interleaving in YM/RTY 1h and GC 1m (no verdict changed) |
| E5 (VC) | NQ, ES 1h (smoke test only) | 2025-03 → 2026-04 | R10 corrected the ES roll dates |
| E6 (VC) | 1h: ES, NQ, YM, RTY, CL, NQL, BTC; 15m: NQL, ES, NQ, YM, RTY, CL; 5m: NQL, ES, NQ, YM, RTY, CL, 6E, 6B (21 series) | NQL 3 y; CME Q1 2026; 6E/6B 2026-03-08 → 04-15 | GC excluded on all TFs; gap-throughs a separate class |
| E7 (VC) | 1h: NQ (NQL), ES, YM, RTY, CL (LOW QUALITY), BTC; NQ 5m, 15m | NQL 2022-25; CME 2025-26; BTC 2016-25 | GC excluded; BTC ≈ 70% of OOS 1h events |
| E8 (VC) | NQL 1m; CME 1m ES, NQ, YM, RTY, CL; GC 1m repaired; 6E/6B 1m; CME 1h; BTC 1h; fresh holdout MES/MNQ/MGC 1m to 2026-05 | NQL 767 days; CME 62-63 days; FX 29 days | GC 1h excluded; GC 1m repaired (1.78% of bars dropped) |
| E9 (VC) | NQL 5m, 15m, 1h; NQ, ES, YM, RTY 5m 2026; ES, YM, RTY 1h; 6E, 6B 5m; BTC 1h, 4h, 1d (15 datasets) | as above | GC and CL excluded; Panama-adjusted at the 4 roll bars |
| E10 (VC) | NQ 1m → 5m, 1h (primary); CME 5m and 1h; BTC 1h; Binance BTCUSDC 1h (taker flow) 2024-01 → 2025-11; 1-second FX/crypto futures; EURUSD 1h | as stated | GC excluded |
| E11 (VC) | DAY (chart 1h): NQL, ES, SI, CL, BTC 2019-26; SCALP (chart 5m): NQL, ES, NQ, YM, RTY, CL, GC (to 03-26), BTC 2023-26 | as stated | data lab `clean=True`; GC, YM, RTY 1h excluded by the 1% rule |
| E12 (VC) | NQ/MNQ 1m, 5m, 15m, 1h (NQL); ES/MES, YM, RTY 1h; ES, MES, YM, RTY, CL, GC 5m/15m (Q1 2026); BTC 1h; MBT 1m (5 weeks, LOW SAMPLE) | as stated | GC de-interleaved; roll and hole guards |
| E13 (VC on DOL v2) | 50 scenarios, 127,045 bars (26 real segments, 24 synthetic), run on DOL v2 only | as stated in E13 §1 | **APEX not run**; S43/S48 plant no level at 20,000.00, so repeated sweeps of one level are untested until generator 1.2.0; C7 cannot see commit-vs-reload divergence; C8's shortfall from 1.0 is tick-grid rounding (an exact integer-tick trio gives 1.0) |
| E14 (VC) | NQ 1h (6,271 bars) and ES 5m in PineTS | 2025-26 | TradingView compile, Bar Replay, realtime **NOT RUN**; the P6 240 leak control was exercised at 2 of 3 prefix cuts (one cut ended on a 240 bucket boundary) |
| E15 (VC) | NQL 1h, 15m, 5m; ES, YM, RTY 1h; CL 1h (LOW QUALITY); BTC 1h; NQ, ES, YM, RTY 5m (12 datasets, 6 instruments) | as above | GC excluded; CL 5m not used |
| E16 (VC) | NQL 5m, 15m, 1h; ES, NQ, YM, RTY, CL 5m/15m; ES, YM, RTY, CL 1h; BTC 1h (59 setup × TF cells) | as above | GC excluded |
| E17 [P] | 1m: NQL, ES, NQ, YM, RTY; 5m: NQL, ES, NQ, YM, RTY; 15m: NQL; 1h: NQL, ES, YM, RTY, CL, BTC | as above | GC excluded; CL 1h only; TEST evaluated twice (disclosed) |

### 4.3 Coverage matrix (asset class × chart timeframe)

| Class | 1m | 5m | 15m | 1h | 4h | D |
|---|---|---|---|---|---|---|
| CME equity index (NQ, ES, YM, RTY) | E8, E12, E17 | E1-E4, E6-E12, E15-E17 | E2, E6, E7, E9, E12, E15-E17 | E1-E17 (except E13) | **none** (atlas only) | none |
| CME energy (CL) | E8 | E1, E3, E4, E6, E10-E12, E16 | E6, E12, E16 | LOW QUALITY (holes up to 23 days, unidentified rolls): E1-E3, E6, E7, E10-E12, E15-E17; excluded by E4, E9 | none | none |
| CME metals (GC, SI) | E8 (repaired) | E1, E4, E11, E12 (de-interleaved) | E12 | SI (E11 DAY); GC 1h rebuilt from de-interleaved 1m, one quarter (E12); vendor GC 1h excluded everywhere | none | none |
| CME FX futures (6E, 6B) | E8 (29 days) | E6, E9 (≈ 5 weeks) | none | none | none | none |
| Rates, grains, livestock, softs | none (KB 23 scale atlas only) | none | none | none | none | none |
| Crypto (BTC spot, one venue) | MBT futures (E12, 5 weeks) | E11 (BTC 2023-26); E12 (MBT) | E12 (MBT) | E1-E4, E6-E12, E15-E17 | E9 | E9 |
| Spot FX | none | none | KB 24 (EURUSD 2022-23) | KB 24, E10 F1 (EURUSD 2017-18) | none | KB 24 |
| Stocks, ETFs | none | none | none | none | none | KB 26 (GOOG, SPX, IXIC) |

**Universal parameters were verified on 5m-1h only** (E6, E7, E4, E1, E3; ARCH §17.4). Even there the approach band d_app = 0.33·H^0.57 is a pooled fit: β is universal, but the per-TF d50/d80 are universal in only 6 of 8 (H, quantile) cells (d50 at H = 5 misses by 0.013 ATR, d80 at H = 20 by 0.005 ATR; E6 R10, 12-04). 1m charts rest on E8/E12/E17, 4h and daily charts on no pre-registered DOL test: ARCH labels 4h "TF not tested" in the Swing style (ARCH §17.2).

### 4.4 Period and regime concentration

- **CME intraday = one quarter** (2026-01-20 → 2026-04-15): it contains a US DST change, the US/UK DST mismatch, a quarterly roll and an energy shock (CL ≈ 64 → 94 in the files; OVX and GVZ near record percentiles). Useful across instruments and sessions, weak for regime claims (DC §6.2; KB 23 #12).
- **CME 1h = 13 months** (2025-03 → 2026-04), out-of-sample segments ≈ 5 months; the four index futures overlap in time, so the effective number of independent markets is well below the dataset count (E7 A1).
- **Multi-regime evidence comes from NQ** (2023 trend, 2025 tariff shock) **and BTC** (2016-2025: bull, bear, crash). BTC dominates pooled 1h families (≈ 70% of E7's OOS events; ≈ 78% of E3's 1h-like rows), so 1h findings that are "carried by BTC" are flagged as such in the ledger (rows 20, 27, 85, 179). E7's R10 narrows rows 20 and 27 further (ARCH §20 A-28, A-29). The fractal-level effect is established on BTC 1h only, and the CME-only pool fails the registered rule. "Breaks fail more often than they extend" is BTC-only out of sample (CME pool −1.7 to −4.0 pp, inside its null). The DB2.0 displacement pass is 1-bar-return momentum (+0.17 [−0.11, +0.47] ATR when matched on the signed 1-bar return). 41 of 69 BTC secondary cells lie outside their nulls against 13 of 69 CME cells (about 9 expected by chance), and the CME cluster is the Q6 below-drift hit rate. The CME OOS window is about 5 months for ES/YM/RTY, so every CME-specific E7 statement has low power.
- **One vendor for all CME roots** (TopstepX API) with undocumented, irregular contract selection; results depending on exact prints (one-tick sweeps, equal highs) inherit vendor artefacts (DC §6.3). The second sources MES_SK and MNQ_SK come from the same vendor (MES_SK equals MES on 29,427 bars; MNQ_SK equals MNQ on every bar from 2026-03-05), so a replication on them (VALIDATION_PLAN D5) tests a later period, not an independent source. Contract toggling shows only where a mini/micro sibling exists: M2K's normal-volume H26/M26 blocks were found only through the RTY offset, so roots without a sibling may hide the same defect (DC R10 residual concerns 1 and 3).
- **No second independent CME source** except NQL (vendor unknown) and the SPX cash reference; licences restrict reuse (DC §6.8-6.9).
- **Roll tables are validated only for ES, NQ, MES, MNQ and MYM** (complete quarterly tables over the vendor-1h span, with each switch checked against an independent reference or a sibling). The others are incomplete or doubtful:
  - M2K's September 2025 switch is missing, so its Panama series before 2025-09 is ≈ 20 points (≈ 0.85%) too low;
  - GC's 2026-01-20 1m switch is missing;
  - SI and SIL show only one and two switches in 13 months;
  - CL's 2026-02-01 switch is doubtful;
  - YM's default 2026-03-15 size is probably ≈ 80 points (0.17%) too large;
  - the excluded `1h_vendor` tables of RTY (June and September 2025 missing) and YM (wrong) are unusable.

  Switches sized by the residual estimator carry ≈ ±0.1% of price error: RMS 0.071% and maximum 0.117% on the n = 8 switches with a reference size, which is ≈ 6 ES or 25 NQ points. `load(..., adjust="panama")` warns for these roots (`PANAMA_CAVEATS`), and their Panama series are not used for level or carry-over tests. Monthly energy, FX, rates and grain rolls are mostly below the detection threshold, so those files are unadjusted with unknown stitch points (DC §0.3, §5.5 R10).
- **One post-hoc exclusion:** the M2K 1m/5m/15m window 2026-03-08 22:00 → 03-13 20:59 UTC (6,891 1m bars) was set after the data had been seen (DC §5.3). Any result that depends on it, or on an excluded `1h_vendor` file, is labelled post hoc (DC §6 item 12).
- **The QC flags use look-ahead.** `clean=True` and `drop_thin=True` are computed offline over whole files, so they select samples with information a live chart does not have. Research run on cleaned files (E11, for example) therefore describes a cleaner series than the one the indicator sees. Where the difference could matter, results are reported with and without the flags (DC §6 item 10; VALIDATION_PLAN Deviations DEV-7).

---

## 5. What was not testable, and what APEX does about it

| # | Not testable here | Why | Consequence in APEX | Route to a test |
|---|---|---|---|---|
| N1 | TradingView compile, runtime limits, Profiler | no TradingView access; PineTS and the validator accepted invalid code (OT §6, R-8) | the user's compile and Profiler are mandatory steps; every operation count is an estimate (ARCH §16.4) | user: compile, P6-R1 |
| N2 | Bar Replay, realtime ticks, rollback, server-side alerts | needs the platform (OT §6; DC §7 tests 10-11) | no "non-repainting" or alert-parity claim before VALIDATION_PLAN AC-4/AC-7; only confirmed-bar logic and `[1]` HTF reads; the offline tick replay (E13 C7, OT T7) cannot see commit-vs-reload divergence (E13 R10.3), so the static lints (L-TIME, L-REQ, APX5/APX7) are the only offline check | user checklist (ARCH §15); E13's 60 tests |
| N3 | TradingView continuous-contract roll dates, back-adjustment, session bins, the 4h anchor | research data come from other vendors (DC §6.4, §10.2) | GAP flag only (RI-2); HTF period from the request's own `time[1]` | TradingView-native exports of NQ1!, ES1!, GC1! with back-adjustment on and off (DC §10 need 2) |
| N4 | Plan-dependent history depth and the dataset start TradingView chooses | OT §6 | bounded windows so that two charts with enough history agree (ARCH principle 5); every learned number prints n | P6-S1 start-point parity |
| N5 | Intraday equities and ETFs (gaps, auctions, halts, corporate actions, consolidated volume) | no data (DC §0.2) | OTHER class: p₀ + OE50, costs INCOMPLETE until Manual, "unvalidated market" | data need 3 (DC §10) |
| N6 | Spot FX intraday DOL behaviour | only KB-level studies on two old EURUSD files | as N5 | data need 1 (add 6E/6J and spot) |
| N7 | Crypto perpetuals (OHLCV, funding, OI, liquidations) | only the funding series exists; data.binance.vision blocked (DC §10.4) | perpetuals run on the CRYPTO path if typed "crypto" (RI-4); funding cost not modelled | data need 4 |
| N8 | Order flow (bid/ask, aggressor side, book, footprint) | no exchange record of buyers and sellers, no book (DC §6.6) | the panel shows an estimate from 1-minute candles, named "est.", which the target never reads (ARCH §20.2 R-166); no level 3, no dark-pool or options-flow feed; tested as a filter without a proven edge (`validation/market_data_edge/README.md`) | — (spec forbids fabrication) |
| N9 | Open interest, options | no option chain (row 118; KB 26 #9) | only the VIX (or a price that follows VIX futures) is shown in the panel; nothing is computed from it | — |
| N10 | CPI and other tier-A releases beyond FOMC/NFP | CPI not run in E12 | the panel lists the 2027 jobs, CPI and Fed rate-decision times (display only); tier A applies the FOMC/NFP-derived windows to any user-tagged tier-A event | Phase 6 with a dated release list |
| N11 | 4h and daily charts | no pre-registered DOL test above 1h (except E9 BTC 4h/1d for momentum) | universal parameters applied unchanged; Swing style labels 4h "TF not tested" | Phase 6 on NQL 4h/D, BTC 4h/D |
| N12 | Rates, grains, livestock, softs, metals (as DOL targets) | GC excluded for interleaving; others never tested | p₀ + OE50; GC preset only | data need 1 |
| N13 | The HTF "fresh read" on the HTF-closing bar | PineTS returns the HTF bar's open for `time_close(htf)` (OT §5 R-13 (b); E14 first proposed it as R-12, which is another register entry) | not built in v1 (row 5) | TradingView check |
| N14 | √k cone interpolation; survival-weighted break costs; the K4 gate's false-label rate; the PAV projection | NOT RUN or design amendments | each isolated behind one constant (ARCH §19.1) | P6-F1, P6-B1, P6-P1 |
| N15 | Long-run CME regime robustness of the RESEARCH prior and the CME 1h lvr weight | 13 months of 1h, one quarter of 1m | RESEARCH curve only at ≤ 15 min, H = 60; 1h uses p₀ | fresh data after 2026-04-15 (E3 R10.2 #2) |
| N16 | Mobile tooltips | no device test | honesty words in the always-visible status line and alerts (ARCH §12.5) | user with TradingView mobile |
| N17 | Non-standard charts, symbol changes in the UI, the "may repaint" alert dialog | platform UI (OT §6) | non-standard guard: no markers, no ledgers | user check |
| N18 | Weekday × hour crypto clock, gap-aware first-bar TR on stocks, FX quote inversion in spot-vs-futures comparisons | KB recommendations not adopted in v1 (RI-10) | volatility label may read weekends as COMPRESSED; first-RTH-bar ATR inflated; no spot-futures comparison is made | VOL-X11 extension; P6-M2 on a crypto 15m chart |
| N19 | Atlas 11's CME descriptive statistics on repaired files (moment table, kurtosis decomposition, Gaussian band coverage, design effects, correlation table) | R5 computed them on the unrepaired vendor files, and R10 recomputed only GC (for example, the clean CME SD/(1.4826·MAD) range is 1.51-2.15 once GC's interleaved prints are removed). YM and RTY off-contract prints and unadjusted roll steps remain in the other series, and their effect is not measured (atlas 11 R10) | design rationale only (MATH A2: robust scales, no kurtosis display); no on-chart constant is taken from these tables | rerun on files repaired with `e1_r10_clean.py` (VALIDATION_PLAN RT-11, Deviations DEV-12) |
| N20 | Pre-registered MTF and intermarket effects (HTF agreement skill, ρ and n_eff of the HTF rows, correlation instability, lead-lag) | atlas 14/15 (R7) are exploratory: one vendor, ≈ 13 months of CME 1h dominated by correlated index futures, a simplified structure rule, and 4-bar blocks instead of TradingView-aligned 4h bars. n_eff 2.0-2.2 rests on 38 D-state changes and on correlations of structure states, not of forecast errors. Correlation instability is 1.3-2.7× a fat-tailed null, not 3.2-4.0× (atlas 14/15 R10) | HTF rows and the reference symbol carry no directional weight (λ = 0); "≈ 2 effective timeframes" is a rough readout; the BALANCED abstention is a declared product choice (accuracy-neutral, E11 VC); the sister-swept term is RESEARCH and not built in v1 (E11 R10) | MTF-E9 and IM-E2/E3 re-run pre-registered on longer same-source data (data need 1) |
| N21 | Per-instrument out-of-sample coverage of APEX's own trailing cone (W_g = 33·H) | E17 tested static DEV-fitted bands per dataset (R10.5: 49 of 136 TEST cells fail ±5/±8 pp; every CME 5m set at H ≥ 40-60, 0.69-0.75 at H = 120; YM_1h at every H, 0.70-0.76; ES_1h at H = 10-80; CL_1h at H ≥ 40); the CME 1m/5m TEST windows are about one month and CME 1h about four months, with no multiplicity control; E1's trailing-window coverage (0.776-0.799 at c ≥ 25) is pooled and post hoc | cone status capped at PROVISIONAL on EQIDX/ENERGY 5m-1h at H ≥ 40 with "range provisional beyond 40 bars on CME 5m-1h (E17)" and no coverage claim; tooltip caveat; the live self-check cannot detect a 0.69-0.75 shortfall at n_eff 25 | VP-D4 per root and TF on fresh data (lift at ±5 pp pooled, ±8 pp per tercile, n_eff ≥ 25); P6-F1 |
| N22 | CME holiday early closes and holiday sessions inside a plan horizon | Pine has no exchange calendar; E12's sketch assumed a 17:00 ET halt every weekday (E12 R10.4) | the break calendar predicts only the daily halt and weekends: a horizon crossing an unlisted early close shows no gap risk in advance; the closure is flagged afterwards by HOLE when it exceeds 4 h (F-06) | Phase 6: list the CME early-close days in the NQ/ES files and count the unflagged horizons |
| N23 | Session highs and lows from 30-minute intrabars at the far end of a very long history | the request keeps at most 100,000 intrabars (ARCH §20.2 R-112), and that cap can cut into one chart bar when the number of intrabars per chart bar does not divide 100,000 (R-160) | at most one chart bar per run, the oldest covered one: if it straddles a session boundary, that one session can be marked exact although some of its intrabars were cut; 2 intrabars per bar (a 1h chart with the default inputs) is not concerned. Older sessions are marked APPROX | none planned |
| N24 | What price did while chart data is missing | the feed has no bars there; a gap of more than 4 h beyond the scheduled breaks is a HOLE (F-06, R-25), and so is a full-day holiday closure (R-60) | every live level from before the hole is dropped as unknown, and a level whose window contains the hole is never shown (R-3, R-161); the target can change or be missing until new levels form | Phase 6: stress pairs with planted holes compare script and SUT-R; what price did in a hole stays unknown |

---

## 6. History depth: what each plan's chart can show

Bars TradingView loads at minimum when the data exist (Pine docs): Basic 5,000; Essential and Plus 10,000; Premium 20,000; Expert 25,000; Ultimate 40,000. Requirements (ARCH §9.2, §10.4; MATH EX-15, EX-19, AI-5; "computed here" uses ARCH's design assumption of ≈ 7 resolved probes per issue bar, which P6-P1 measures):

| Output | Bars needed | 5,000 | 10,000 | 20,000 | 40,000 |
|---|---|---|---|---|---|
| Draw Score (DOL-06: ring ≥ 100 values after bar 513) | ≈ 563-613 | ✓ | ✓ | ✓ | ✓ |
| Cone PROVISIONAL (n_eff ≥ 10 in the current tercile) | H = 20: 1,120; 60: 2,360; 120: 4,220 | ✓ | ✓ | ✓ | ✓ |
| Cone NORMAL (n_eff ≥ 25) | H = 20: 2,020; 60: 5,060; 120: 9,620 | H ≤ 40 only | ✓ (H = 120 marginal: 9,620) | ✓ | ✓ |
| Volatility state out of WARMUP on CME (≤ 1h; 20-session slot rule as ARCH §6.3 / 5-session rule as BUILD_PLAN; MATH AI-5) | 1m 28,114 / 7,414; 5m 6,034 / 1,894; 15m 2,354 / 974; 1h 974 / 629 | 1m ✗/✗; 5m ✗/✓ | 1m ✗/✓; 5m ✓ | 1m ✗/✓ | 1m ✓ |
| Full calibration window W_cal (H ≤ 80) | 10,000 + H + 513 | ✗ (window = all bars, n printed) | ≈ (just short) | ✓ | ✓ |
| K4 possible at H = 60 for a perfectly calibrated display (clause (a): 500 issue bars × S_p 5; clauses (c) and, since RT_math, the per-tercile equivalence (e): n ≥ 789 / 5,172 / 8,949 **per tercile** at deff 1 / 5 / 8) | ≈ 3,100 / 11,700 / 19,800 (RT_math: max(500, 3n/7) issue bars × 5 + 573; the earlier ≈ 3,100 / 4,300 / 7,000 counted n once, for (c) alone) | deff ≲ 2.3 (≈ 2,070 records per tercile; RT_math pass 2, R2-14) | deff ≲ 4.4 (window ≈ 9,430 bars; 4.6 once W_cal = 10,000 fits) | deff ≲ 8.3 with W_cal = 20,000 | as 20,000 |
| K4 at H = 60 with a true 2 pp bias (n ≥ 2,361 / 15,638 / 26,901 **per tercile**; RT_math pass 2: this row still counted n once and read "deff 1 only" in every column) | ≈ 5,630 at deff 1; the default window holds at most ≈ 10,000/5 × 7 = 14,000 records, ≈ 4,670 per tercile (computed here) | ✗ (deff ≲ 0.9 would be needed) | deff ≲ 1.7 | deff ≲ 1.8 (W_cal 10,000); ≲ 3.2 with W_cal = 20,000 | as 20,000 |

Reading: on a Basic-plan 1m chart the volatility state never leaves WARMUP under the 20-session rule, so the V check blocks every marker (MATH AI-5 proposes the 5-session exit). K4 needs the current volatility tercile (and, on ≤ 1h charts, the current session bucket) to be certified on its own (ARCH §10.5 (e)/(e′), RT_math), so with deff ≥ 5 it needs W_cal above the 10,000 default; with any realistic dependence and a small calibration bias it is not reachable inside the bounded window, so "Draw Score n (rank)" is what most users will see: the gate working as designed (ARCH §10.5).


### 6.1 Where history starts, and what that does to the target (ARCH §20.2 R-67, R-69)

**What TradingView does (Pine docs, *Repainting · Dataset variations · Starting points*; `MARKET_KNOWLEDGE_BASE/14_multi_timeframe.md` FM9):**
- It loads at most 5,000 / 10,000 / 20,000 / 25,000 / 40,000 bars, depending on the plan (the table above).
- It aligns the first bar to a calendar boundary:
  - 1-14 minute charts to the start of a week;
  - 15-29 minute charts to the start of a month;
  - 30-1,439 minute charts to the start of a year;
  - daily and above to the first available bar.
- As time passes, the first bar of the same chart moves forward. Two users on different plans see different first bars.

**What APEX does with that history:**
- APEX knows only the chart levels it saw form on the loaded bars, plus prior-period and higher-timeframe levels. Those come through `request.security`, which has deeper history.
- A level stays a target until it is traded, however old it is: there is no age cap (DOL §3.4) and no expiry (DOL §5.1).
- So two charts of the same symbol and timeframe with different history can show a different target for a long time. Examples:
  - another plan;
  - the same chart after its first bar has moved.
- The shorter chart does not know the older level. In the S9 build on ES 5m, after a 1,000-bar later start, the target differed on and off for 2,289 bars.
- Shortly after the first bar, a prior-period or higher-timeframe level can be shown as untraded even though it traded before that bar: trades before the first bar are not checked.
- In its first ≈ 200 bars, a chart can drop a far zone that a longer chart keeps. The ejection unit falls back to ATR14 until ATR200 exists (ARCH §20.2 R-53).
- Draw Score ranks both sides' targets over the last 500 bars. Where a chart with more history shows another target (a level formed before this chart's first bar), both Draw Scores can differ for up to 500 bars. (ARCH §20.2 R-94; added at S20b, BUILD_PLAN S20 "Docs".)

**What the user is told:**
- The target tooltip shows when the level formed and its age in bars.
- If the level formed before the chart's first bar, the tooltip says so.
- The Detailed panel shows once where the chart's history starts.
- The target alert carries the formation date.
- Compare targets only between charts with the same first bar (ARCH §20.2 R-69; BUILD_PLAN S16, S17, S20).

**Untested range:** E6 B.6 tested level age only up to ≈ 2,000 bars. On 5m that is ≈ 7 trading days, so on 5m older levels have no age evidence either way. An age cap would not fix the start dependence: a cap short enough for 2·H = 120 bars would delete session and prior-period levels.

**How it is tested:** the start-point test (P6-S1, the BUILD_PLAN milestone gate) attributes these disagreements by recorded cause and fails any it cannot trace (VALIDATION_PLAN DEV-50).

---

## 7. What a user gets on each asset class (summary)

| Class (as APEX types it) | Prior | Cost model | Sessions | Volume | Research evidence | Markers |
|---|---|---|---|---|---|---|
| EQIDX futures (ES, MES, NQ, MNQ, YM, RTY; MYM, M2K) | RESEARCH at ≤ 15 min, H = 60; p₀ otherwise; OE50 on | preset ESTIMATED (MYM, M2K: Manual, RI-6) | CME template | trusted (1.0) | strongest: NQ 3 years + one quarter of all index roots | available; tested record "no edge after costs" |
| ENERGY (CL; MCL) | as EQIDX | CL preset; MCL Manual | CME | 1.0 | CL 5m one crisis quarter; CL 1h LOW QUALITY | available on CL |
| METALS (GC, MGC, SI) | p₀ + OE50 | GC preset; others Manual | CME | 1.0 | GC mostly excluded (contract interleaving) | GC only, unvalidated |
| CRYPTO (`type == "crypto"`) | p₀ + OE50 (1h-like curve not used) | 12.5 bp preset | 24/7 UTC | single venue (0.6) | BTC 1h 2016-25, one venue | available; BTC 1h evidence includes nearest-pool geometry worse than random (E16 R10 X3) |
| OTHER: other futures roots, spot FX, stocks, ETFs, indices, unknown types | p₀ + OE50, "unvalidated market" | INCOMPLETE until Manual | template by type and prefix (FX / equity; CME only for futures on CME, CBOT, COMEX or NYMEX prefixes); other futures: no template, gap risk INCOMPLETE and m = 1.0 (E12 C4 rule 7, R10 pass 2), else user choice | 1.0 (other futures), 0.4 (tick volume or FX), 0.6 (stock, fund, unknown and other types), 0 (index, economic, fundamental) (MATH F-22) | none pre-registered (KB only) | only after Manual costs; untested |

---

## 8. Architecture issues (data-specific)

The registry's issue list (`APEX_FEATURE_REGISTRY.md` §11) holds the full set. The items with a data cause are summarised here so that this document stands alone; the ids are the registry's.

| # | Sev. | Issue (short) | Proposed resolution |
|---|---|---|---|
| RI-2 | M | ARCH's Q·Data check and N3 cite a "roll flag" that no module defines; there is no historical roll marker in Pine, and the 4·A GAP rule misses many 1h roll steps on unadjusted continuous charts | integInH = GAP ∨ HOLE in v1; document; recommend back-adjusted continuous charts; COLLAPSE gate stays a Phase 6 candidate (E10 R10: blind to a series that starts on a non-front contract; does not clean the following RVOL baselines; the post-roll 0.80 median sits on the ≤ 0.8 boundary) |
| RI-3 | L | the delayed-feed flag has no formula, and any `timenow` rule confuses "delayed" with "no trade" on thin symbols | display-only wording "no new candle: market closed or data late" |
| RI-4 | M | `syminfo.type` values differ between the Pine reference ("spot", "swap", "option", "commodity", no "cfd") and the concepts page ("cfd"); the wFeed table uses "cfd" and "tick volume"; crypto pairs typed "spot"/"swap" would lose the CRYPTO class, preset and 24/7 template | fail safe to OTHER, read `volumetype` for tick volume, drop "cfd", map "economic"/"fundamental" to wFeed 0 (E10 R10), show the raw type string, ask for the session template when the type is unknown; user check on eight symbols before release |
| RI-5 | L | the cost multiplier exists only for the CME thin window; RVOL-THIN is a readout (ledger row 109 says CORE) | ARCH M10 "readout only"; errata line; tooltip says m = 1.0 off CME |
| RI-6 | L | EQIDX/ENERGY include MYM, M2K, MCL, which have no measured cost preset | no unmeasured presets; N2 tooltip names the measured sibling |
| RI-10 | M | KB 23-27 INCLUDE-CORE asset profiles (crypto weekday × hour clock, measured crypto granularity, stock gap-aware first-bar TR and RTH anchor, FX quote handling) are not in ARCH | confirm the omission is deliberate (R-15); listed in §5 N18 with consequences |

One further data point for the lead architect, not an inconsistency: the RESEARCH prior is applied to **1m-15m** charts but was fitted on **5m** bars only (DOL AI-21), on a 5m-like pool whose CME part is one quarter; P13 in §3 and N15 in §5 carry the consequence.

---

## 9. Data needs, ranked by the features they would unlock

| Rank | Data (DC §10) | Unlocks (REG ids) |
|---|---|---|
| 1 | Long multi-instrument CME 1m history (ES, NQ, YM, RTY, GC, CL, 6E, ZN; 2015 →), unadjusted with a roll calendar | VALIDATED prior cells and per-H tables (DOL-01; ARCH §8.2 export protocol); CME 1h lvr weight (NRM-05); metals and rates out of p₀; a real roll detector (RI-2) |
| 2 | TradingView-native exports of NQ1!, ES1!, GC1! (back-adjustment on and off) | the platform's roll dates, session bins and 4h anchor (§3 P4, P14); HTF-01-02 parity |
| 3 | Intraday equities and ETFs (SPY, QQQ, a sector set; split/dividend adjusted; delisted-inclusive) | an equity profile (gap-aware TR, RTH anchor, earnings windows: RI-10); cost presets; any evidence for N5 |
| 4 | Crypto perpetual OHLCV, open interest and funding (2020 →), a second spot venue | CRYPTO cost model with funding; venue-extreme checks for sweeps (§2 M06); RVOL across venues (P2) |
| 5 | Tick or 1-second data over longer windows | realtime behaviour (N2) beyond simulation; intrabar sweep timing (LIQ-12) |
| 6 | Exchange roll calendars and contract specifications from CME | replaces the general-knowledge tick sizes, point values and holiday lists in the data lab (DC §6, §10.6) |

*End of APEX_DATA_LIMITATIONS.md. Every number is quoted from the cited sources or computed here from ARCH/MATH constants; no new measurement is claimed.*
