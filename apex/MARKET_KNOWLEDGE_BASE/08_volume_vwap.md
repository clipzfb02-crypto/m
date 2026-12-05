# 08 · Volume, VWAP and Volume-at-Price

Author role: R4b, market microstructure and order-flow data specialist. Spec coverage:
- APEX_ULTIMATE_SPEC §7, second half: relative volume, volume percentiles, expansion and contraction, session/anchored/rolling VWAP, VWAP deviation, volume-at-price approximations, POC and value-area estimates, volume around breakouts and sweeps, "clearly identify the data source and feed limitations".
- APEX ∞ §12 (volume science: exchange, tick, contract, share, trade-count, notional and aggressor volume, open interest; volume spikes, anomaly detection, momentum, cumulative volume, volume-weighted dispersion; "never substitute volume for open interest"), §12.2 (VWAP: session, anchored, rolling, multi-session, bands, slope, cross, reclaim, distance; session selection, anchor selection and reset behaviour), §4.2 (volume profile construction), §2.3 ("why volume from different providers may differ") and §21 Module 10.
- Companion documents. `02_market_microstructure.md` covers bid/ask, impact, aggressor-side volume and delta proxies; its proxy labelling standard (§5.1 there) is binding here. `07_auction_market_theory.md` covers the auction *interpretation* of profiles: POC, VA, HVN/LVN, naked POC and their level tests. This document owns the *data side*: what `volume` is on each feed, how each volume feature is computed and normalised, how a profile is approximated from lower-timeframe bars and how wrong it can be, and what the volume evidence says. `09_volatility.md` owns the low-liquidity flag that consumes RVOL. `10_momentum.md` owns VWAP as trend context.

**Evidence tags** (same convention as `02`)
- **[E10-Qn]**: a pre-registered test I ran on the project's local data (`apex/research/experiments/E10_volume_vwap.md`; section A frozen 2026-11-27, SHA-256 in `out/prereg.sha256`, re-checked unchanged on 2026-11-29). Scripts and raw outputs: `apex/validation/python/experiments/E10_volume_vwap/` (`q1_volume_events.py` → `out/q1_volume_events.txt`, etc.).
- **[E10-X1]**, **[E10-X2]**: exploratory runs, not pre-registered. X2 (`x2_rvol_variants.py`, run 2026-11-29) was written after all other results were known.
- **[study: key]**: a number from a combined study report `brief/study/<key>.final.md`.
- **[atlas-NN]** (for example **[atlas-07 R3b-T1]**, **[atlas-01 R4a-T6]**, **[atlas-10 R6-T4]**, **[atlas-09]**): content or tests from sibling atlas documents `NN_*.md`, quoted from those documents and not re-run here.
- **[paper-index]**: abstract opened in this session through the research paper index. **[study-verified]**: a study report says it opened the source. **[unverified]**: nobody in the project opened it.
- **[docs]**: the local Pine v6 docs mirror `scratchpad/docsrc/jabez4jc_pinescriptv6/`, with file and line.
- Web access was not available in the resumed pass: the scraping service ran out of credits. No exchange or TradingView Help Center page was opened for this document.
- Baseline line numbers refer to the frozen `brief/baseline_v2.pine` (2,448 lines).
- **R10 review:** 2026-11-30. An independent red-team pass applied corrections in place and kept this structure. **[R10]** marks a correction or a check by that pass.
  - E10 was extended on 2026-11-30 (sections E-G of `E10_volume_vwap.md`) after this document was written. Its section G5 asks this document to absorb those results, and R10 did so where they change a claim. They are tagged **[E10-F1]** … **[E10-F6]** and **[E10-X3]**.
  - R10 re-ran `x2_rvol_variants.py` and `e6_vwap_bands.py`; both outputs reproduced byte for byte.
  - R10's own descriptive checks are in `scratchpad/r10_ms02_08_tools/r10_checks.py` → `out_r10_checks.txt` (exploratory, not pre-registered).
  - Each change and the residual concerns are listed in "Red-team review (R10)" at the end.
  - **[R10, 2026-12-03] Completion pass.** The 2026-11-30 / 12-01 passes edited §§0-3 in place but stopped before §§4-9 and before writing the review section. This pass re-checked those edits, brought §§4-8 into line with them (several passages there still described the pre-E10-extension design), fixed the remaining errors and appended the review section. Its own checks are in `scratchpad/r10c_ms02_08/` (`r10c_worked_examples.py` → `out_r10c_worked_examples.txt`); it re-ran both earlier R10 check scripts and `x2_rvol_variants.py`, and all three reproduced byte for byte.

---

## 0. Notation and the knowable-at convention

The symbols t, O/H/L/C/V, intrabars j ∈ J_t, A_t (ATR14 of the chart TF) and tick are defined in `02` §0. A value "known at t" is final at the close of bar t. On a realtime bar every volume value is **provisional**: `volume` grows tick by tick and only becomes final at `barstate.isconfirmed`.

| Symbol | Meaning |
|---|---|
| d(t) | trading-session index of bar t (CME: the 18:00 ET Globex day; FX: 17:00 New York; crypto: UTC day; stocks: the RTH day) |
| s(t) | clock slot of bar t: floor((time_t − sessionStart_{d(t)}) / tf). Elapsed time from the session open, so DST-safe for exchange sessions (§3.2) |
| N | baseline length in sessions (default 20) |
| B_t | slot baseline: median of V over the previous N sessions at slot s(t) |
| RVOL_t | V_t / B_t |
| a | VWAP anchor bar |
| p_k | price assigned to bar k's volume (hlc3 by default, as in `ta.vwap`; hl2 in the moment-consistent variant of §3.8) |
| W_t | Σ_{k=a}^{t} V_k, cumulative volume since the anchor |
| ρ | profile row height in price units (k ticks) |
| wV | volume-trust weight of the feed (§3.1): 1.0 FULL, 0.6 PARTIAL, 0.4 PROXY, 0 NONE |
| ATR_D | Wilder ATR(14) of session ranges, prior sessions only |

---

## 1. Scope and role in APEX

**What volume can and cannot tell an OHLCV indicator.**
- Volume is the one number besides price that every bar carries. On a central limit order book it is a complete count of what traded.
- It says nothing about *who* traded, *which side* was aggressive (`02` §3.8), or *what rests* in the book (`02` §3.5).
- On many feeds it is not even traded volume. FX and CFD feeds carry a broker's tick count. Crypto feeds carry one venue's volume. US stock feeds may be consolidated or not. Cash indices carry nothing.
- So a volume feature is only as good as the feed under it. The first job of the Volume Engine is to say which kind of volume it has.

**Modules fed (APEX ∞ §21).**

| Module | What this document supplies |
|---|---|
| M01 Data Integrity | volume type, trust weight `wV`, missing/zero/constant/interleaved-volume flags, intrabar coverage (§3.1, §3.12) |
| M10 Volume Engine (owner) | RVOL, cumulative RVOL, VPCT, robust volume z, expansion/contraction and thin states, the VWAP family, the volume-at-price engine (§3.2-§3.14) |
| M11 Auction Engine | profile arrays, POC/VA estimates with error bands; interpretation in `07` |
| M12 Session Engine | slot clock, VWAP anchors per asset class, stub-session and roll exclusions |
| M09 Volatility Engine | the thin-volume input to the low-liquidity flag (`09` "Low-liquidity periods") |
| M15 Feature Registry | `wV` and the missing-data state of every volume feature |
| M17 DOL Ranking | nothing positive. Volume is not a pool-size term (§3.22). The profile path cost follows `07` AMT-1 |
| M21 Calibration | ledger cells for breakout and sweep volume classes (§3.15, §3.16) |
| M22 Risk Assessment | daily volume for the square-root impact note (`02` §3.6); thin-session cost warning |
| M25 Visual / M26 Debug | optional VWAP, bands, profile, RVOL readouts with honest labels |

**What DOL Engine v2 does with volume today** (frozen baseline):
- a 1H OHLCV feed for a rolling 120-hour composite profile (`request.security` with `[1]` and `lookahead_on`, plus `request.security_lower_tf(…, "60", …)` on charts above 1H; lines 978-1016);
- profile allocation: 60% of each hour's volume flat over its range and 40% over its body, 48 rows, 1-2-1 smoothing (`f_profile`, 1384-1414);
- a path-volume ratio (`f_pathVol`, 1417-1424) that multiplies pool scores by ×1.10 when the path is thin (< 0.6) and ×0.85 when it is thick (> 1.4) (1945-1947);
- LVN zones from contiguous runs below 0.30 × peak (2250-2287).
- There is **no** relative volume, no VWAP (`grep vwap` finds nothing [study: classic_levels]) and no volume-quality check. On a volume-less symbol the profile is silently inert: `nz(h1V)` pushes zeros [study: asset_specific X16; amt_profile AMT-5].
- What to preserve: the non-repainting 1H feed pattern and the difference-array idea. What to replace: the 60/40 allocation (worse than uniform allocation from finer bars, §3.12), the ×0.85 thick-path penalty and the clamp-driven ×1.10 bonus (`07` AMT-1).

**Prior from the completed study, before E10.**
- Volume as pool size is null [study: orderflow_micro §1.6].
- Effort-vs-result splits at swept pools and climaxes are null at daily, 1H and 5m [study: wyckoff_sd §2.6, §2.7c].
- Relative volume adds at most about 3 pp of out-of-sample R² for the next-30-bar range at 1H, and nothing at 5m [study: wyckoff_sd §2.7d].
- Profile levels are reached at the distance-matched random rate [study: amt_profile §0.1].
- A frozen session VWAP is a weak magnet, and VWAP bands are null as targets [study: classic_levels T4].

E10 tested what remained open (§3.15, §3.16, §3.11, §3.13, §3.17, §3.18). **[R10]** E10's extension (sections E-F, 2026-11-30) then ran several of this document's Phase 6 follow-ups on local data. The results:
- the instrument hold-out of the sweep and breakout volume cells (VX-08-1, VX-08-5): FAIL;
- volume in the range forecast (VX-08-9): FAIL;
- the median-baseline cut-off portability (VX-08-2, second part): FAIL;
- the ATR-scaled interleave detector (VX-08-8): narrow FAIL;
- the missing/zero-volume rules on natural feeds: PASS;
- VWAP band coverage (VX-08-4b): PASS;
- roll-window RVOL (VX-08-11) on vendor data: no depression before the switch (pooled 0.986), a depression after it (0.698); the pre-roll exclusion is dropped, the post-switch one kept [R10, 2026-12-03: the result was not yet carried into §3.20].

These are absorbed below.

**The headline.** Volume is valuable to APEX as a **data-quality and normalisation signal**:
- Is this feed's volume real?
- Is this bar thin for its time of day?
- Where did the session trade?

It is not valuable as a **directional or target signal**. No volume feature tested here or in the study earned a score weight.

---

## 2. Classification table

E = established mechanics or exchange documentation; A = academic or statistical evidence; D = discretionary practitioner theory; C = contested or unsupported by tests. "Calculable" refers to TradingView/Pine data. Evidence levels per APEX ∞ §1.3 (L1 observed … L5 discretionary).

| Concept | Class | Evidence grade | Calculable? | Level | One-line note |
|---|---|---|---|---|---|
| Exchange (contract) volume on futures | E | strong | yes | L1 | Complete count on one central book |
| Share volume (stocks, ETFs) | E | strong (definition); feed scope unverified | yes | L1 | Consolidated vs venue and extended-hours scope are feed-dependent [unverified] |
| Tick volume (FX, CFDs) | E (definition) / A (as proxy) | moderate | proxy | L2 | Clock profile r 0.945 vs real volume; bar-level RVOL classes fail at 5m [E10-Q5] |
| Trade count | E | strong | no (not a Pine series) | — | Only where the volume *is* a count (`syminfo.volumetype == "tick"`) |
| Notional volume | E | strong | yes | L2 | V·price·pointvalue; needed for cross-asset comparison and impact |
| Aggressor (buy/sell) volume | E | strong (definition) | proxy only | L2 (proxy) | See `02` §3.8; never from candle colour |
| Open interest | E | strong (definition); D/C (quadrant reading) | yes (separate `_OI` series) | L1 | Not volume. CME end-of-day only [study: x1_positioning] |
| Volume type and trust weight | E | strong | yes | L1 | Must gate every volume feature |
| Missing, zero, constant, interleaved volume | E | strong | yes | L1/L3 | Rules validated on synthetic degradations [E10-Q5d] |
| Relative volume vs the same clock slot (RVOL) | A (normaliser) / C (signal) | moderate / none | yes | L2 | Removes the intraday U-shape; no forecasting value found; fixed class cut-offs do not transfer between instruments [E10-F4d, R10] |
| Cumulative (session-to-date) RVOL | A/D | weak | yes | L2 | Smoother; equities-style "in play" filter; only tested inside the E3 range-forecast block, which failed [E10-F3, R10] |
| Raw volume percentile (VPCT) | C | none, clock-confounded | yes | L2 | 91% (NQ) and 67% (21 instruments) of low-VPCT REJECT events fall in Asia hours [E10-X2, E10-F5]; its one pass failed the hold-out [R10 grade weak → none] |
| Robust volume z, spikes, anomalies | A | moderate (descriptive) | yes | L2 | Long-term volume distribution best fit by a log-normal among densities tested [paper-index]; within-slot log volume is still heavy-tailed: z ≥ 3 on 2.3% of NQ 5m bars, not 0.13% [R10] |
| Volume expansion and contraction | A | weak for forecasting | yes | L2 | Collinear with range (r 0.33-0.35) [E10-Q1]; a volume block (ln RVOL, 5-bar RVOL, cumulative RVOL) adds +0.0055 to +0.0069 OOS R² to the 12-bar range forecast (+0.0014 to +0.0057 once the last two true ranges are in the model), below the pre-registered 0.02 bar [E10-F3; R10 added the second range] |
| Volume moving averages; OBV, A/D, CMF, MFI, PVT, NVI | D | weak / none | yes | L2 | Restate price × volume; redundant with proxy CVD and momentum |
| Session VWAP | E (benchmark, CME settlement) / C (as signal) | strong (definition) / null (signal) | yes | L2 | Stretch from VWAP predicts nothing at 5m/1h [E10-Q2] |
| VWAP σ bands | E (definition) / C (as targets) | null to negative | yes | L2 | ±2σ: CME ≈ 0, BTC −1.4 to −1.7 pp [study: classic_levels T4]; they hold ≈ 65% / 97% of session volume, not 68% / 95% [E10-F6] |
| Anchored VWAP (objective anchors) | D | null | yes | L2 | Swing-anchored AVWAP = time-weighted placebo [study: x1_behavioral T3] |
| Rolling VWAP (N bars or a time window) | E (definition) | none | yes | L2 | `ta.vwma(hlc3, N)` |
| Multi-session (weekly, monthly) VWAP | D | null / negative | yes | L2 | BTC −2.4 to −2.9 pp as targets; CME +0.6 to +2.4 pp, no z reported [study: classic_levels T1] |
| VWAP distance, z, slope, cross, reclaim | D / C | null | yes | L2/L3 | corr 0.82 with EMA20-50 separation on 5m [atlas-10 R6-T4] |
| Volume-at-price estimate from intrabars | E (construction) | fidelity measured | proxy | L2 (est.) | Value area robust, POC fragile [E10-X1; atlas-07 R3b-T1] |
| POC estimate | C (as magnet) | moderate evidence of no edge | proxy | L2 (est.) | Naked POC reached at the matched rate [E10-Q3] |
| Value-area estimate | C (as target) / D (context) | moderate evidence of no edge | proxy | L2 (est.) | VA Jaccard 0.97 (5m) → 0.88 (60m) vs 1-minute reference |
| HVN / LVN, volume concentration | A (mechanism) / C (rejection) | weak | proxy | L2 (est.) | LVN band crossing speed not reproduced [E10-Q3]; see `07` |
| Volume at breakouts (acceptance) | C | none (0 of 2 primary cells; 21-instrument hold-out FAIL) | yes | L2 | +1.7 pp and +4.2 pp, CIs include 0 [E10-Q1]; hold-out +4.2 pp [−0.4, +8.6] [E10-F5] |
| Volume at sweeps (rejection), effort vs result | C | none (hold-out FAIL) [R10: was "weak"] | yes | L2 | Low-VPCT pokes re-taken more on NQ; clock-confounded [E10-X2]; failed on 21 new instruments [E10-F5] |
| Volume as liquidity-pool size | C | null | yes | L2 | Pivot-bar RVOL high − low −1.5 pp [study: orderflow_micro §1.6] |
| Thin-volume (low-liquidity) flag | E/A | moderate (existence); none (RVOL ≤ 0.3 threshold untested) [R10] | yes (where volume is real) | L2 | A data-quality input, not a signal |
| Time-at-price (TPO) fallback | E (definition) | n/a | yes | L2 | For symbols with no volume [study: amt_profile AMT-5] |
| Volume-volatility co-movement | A | strong (contemporaneous) | yes | L2 | Effort normally gives result (Karpoff 1987) [study: wyckoff_sd W28] |

---

## 3. Features

### 3.1 Volume definitions, feed type and the volume-trust weight (including missing and corrupt volume)
- **Classification:** E; strong (feed definitions). Detection rules: E; strong on synthetic tests.
- **Definition:** What the `volume` series measures on the chart's feed, and whether it can be trusted.

  | Kind | Meaning | Where APEX meets it |
  |---|---|---|
  | Contract volume | futures contracts matched on one exchange | ES1!, NQ1!, CL1!, 6E1!, MBT1! |
  | Share volume | shares traded; may be consolidated across venues or one venue, with or without extended hours | US stocks and ETFs [scope unverified] |
  | Tick volume | number of price updates (or trades) on the feed, not quantity | spot FX and CFD broker feeds; `syminfo.volumetype == "tick"` |
  | Base / quote volume | one crypto venue's quantity in coin units (base) or quote currency (quote) | BINANCE:BTCUSDT; `syminfo.volumetype` "base"/"quote" |
  | Trade count | number of transactions | not a Pine series (Binance klines carry it; Pine does not expose it [unverified for every feed]) |
  | Notional volume | V·price·pointvalue | derived |
  | Aggressor volume | buyer- or seller-initiated quantity | not available (`02` §3.8) |
  | Open interest | open contracts (a stock, not a flow) | separate `_OI` symbols (§3.21) |
  | None | no volume | cash indices (SPX, NDX), many CFDs |

- **Market mechanism:** Futures trade on one central book, so the count is complete. FX is OTC with no consolidated tape, so a broker feed counts its own updates. Equities are fragmented across venues and off-exchange. Crypto is fragmented across venues with different fees, participants and incentives [study: asset_specific §1.9, §1.12; atlas-01 "Volume quality by feed type"].
- **Mathematical implementation:**
  - **Trust class and weight** (shared with atlas-01): FULL (centralised futures) wV = 1.0; PARTIAL (stocks/ETFs, single-venue crypto) 0.6; PROXY (tick volume) 0.4; NONE 0. A user override input exists. Every volume-derived feature carries wV into the registry (M15). wV is applied **once**, at the group level, never per feature *and* per group (spec §13.2).
  - **Type detection.** `syminfo.volumetype` returns "base", "quote", "tick" or "n/a", but "will return a value on some symbols only, mostly in the crypto sector" [docs: reference/syminfo.md 837-847]. So "n/a" does not mean "no volume" [study: asset_specific §1.1]. Use it only for positive identification ("tick" → PROXY; "base"/"quote" → unit label). Otherwise infer the class from `syminfo.type` (futures / forex / crypto / stock / fund / index) plus the empirical tests below.
  - **[R10] `syminfo.type` has no "cfd" value.** The documented values are "stock", "fund", "dr", "right", "bond", "warrant", "structured", "index", "forex", "futures", "spread", "economic", "fundamental", "crypto", "spot", "swap", "option", "commodity" [docs: reference/syminfo.md 829-833]. A rule such as `syminfo.type == "cfd"` (used in E10's G1 sketch) never fires.
    - Broker CFDs and spot metals presumably arrive as "index", "commodity" or "spot" [unverified per symbol].
    - Default "commodity", "spot", "swap" and "spread" to PROXY unless `volumetype` or the empirical tests say otherwise. Give "economic"/"fundamental" NONE. Keep the user override.
  - **Missing and corrupt volume (validated, [E10-Q5d]),** each over a window of 100 bars, known at t:
    - NO-VOLUME: share of `na(volume)` = 1, or `math.sum(nz(volume), 50) == 0` → wV = 0, "VOL n/a".
    - ZERO-HEAVY: share of zero-volume bars > 10% inside session hours → wV × 0.5 and "VOL sparse".
    - CONSTANT: zero variance of volume over the window, or ≥ 20 identical consecutive values → wV = 0 ("VOL constant: synthetic?").
    - INTERLEAVED: immediate full reversals (bar t moves > x and bar t+1 returns to within 10% of bar t−1's close). With a fixed 0.5% move threshold the rule flagged GC 1H at 57.4 per 1,000 bars but also BTC 1H (10.8-17.6), CL 1H (11.5) and ES/NQ 1H (1.4-2.2): **not specific**. The production rule must use an ATR-scaled threshold (x = 1.5·A_t) and a minimum count (VX-08-8). Until validated it only writes a Debug warning.
      - [E10-F4a, R10] The ATR-scaled version was run and **failed narrowly**: raw GC 1H 43.3 per 1,000 bars against clean 1H series 0.44-2.08, with YM 2.08 just above the ≤ 2 bound. A threshold near 10 per 1,000 would separate the series here, but it is post hoc. The rule stays a Debug warning.
      - The data lab's repaired GC files score 0.00 (1H) and 0.96 (1m), so the lab's off-contract removal clears the signature.
    - **COLLAPSE (candidate) [E10-X3, exploratory; added by R10]:** the median RVOL over the last session < 0.2 → wV = 0 for RVOL and profile features, with the label "VOL collapse: contract switch?".
      - It caught the 2025 early-switch episodes on the vendor's continuous ES/NQ/YM/RTY 1H series (from 2025-05-22 on ES, 2025-06-09 on NQ/YM/RTY, and 2025-09-01 on all four [R10 corrected from "2025-06/09"; `out/x3_volume_collapse.txt`]): 87-94% of their bars, after about one session.
      - Volume in those episodes was 0.3-3% of normal.
      - False flags: 0.65-1.4% of bars on vendor 1H files, 0% on N1 and the C1 1-minute files. Single-session holidays were not flagged.
      - One setting was run. Validate in Phase 6 before it is more than a warning.
  - All three synthetic degradations (20% zeros, constant volume, `na`) were flagged correctly and no clean real series was flagged by the first three rules [E10-Q5d].
  - [E10-F4b, R10] On natural feeds the first three rules gave 0.000% false flags on 9 clean series and flagged 99.40% of a real 16,422-bar zero-volume stretch (MNQ). The unflagged rest is the 100-bar window warm-up. They also flagged 99.94% of Bitstamp 1-minute zero runs: **PASS** (pre-registered).
- **Required data:** `volume`, `syminfo.type`, `syminfo.volumetype`, session clock.
- **Pine v6 availability:** built-ins; O(1) per bar with running sums. Feasible.
- **Proxy limitations:** A feed can change its volume definition silently (broker migrations). A CFD can report zeros on some bars only. Interleaved continuous contracts (two contract months alternating, as found in the local GC files: 385 immediate full reversals > 0.5% in 1H data vs 0 in ES/NQ 1-minute [E10 A1]) cannot be repaired without contract identifiers.
- **Useful when:** always. This is the gate for every other feature in this document.
- **Fails when:** the type is inferred from `syminfo.volumetype == "n/a"` alone. That would switch volume off on most futures and stocks [study: asset_specific §1.1].
- **Validation experiment:** VX-08-8 (§8): ATR-scaled interleave detector, specificity and sensitivity (run as E10 E4a: narrow FAIL [R10]); Phase 6 validation of COLLAPSE on a second vendor or on TradingView's own continuous contracts.
- **Existing evidence:** [E10-Q5d, E10-F4a, F4b, X3]; [study: asset_specific §1.9, ASSET-7; pine_eng §1.13]; [atlas-01 R4a-T6]. The trust weights 1.0 / 0.6 / 0.4 / 0 are design values: E10 supports their ordering, not their sizes [E10-G1; R10].
- **APEX recommendation:** **INCLUDE-CORE** (M01, M10, M15). Redundancy: one trust weight per volume group, applied once.
- **Sources:** [docs: reference/syminfo.md 837-847]; E10 `out/q5_volume_quality.txt`; study reports asset_specific, pine_eng; atlas-01.

### 3.2 Relative volume vs the same clock slot (RVOL)
- **Classification:** A as a normaliser (the intraday volume cycle is a robust stylised fact); C as a signal; evidence grade moderate (normaliser) / none (forecasting).
- **Definition:** Volume of the bar divided by the typical volume of the same time of day over recent sessions.
- **Market mechanism:**
  - Intraday volume follows a strong, persistent clock pattern. In stocks it is U-shaped. In futures it peaks at the cash open and at the European open. In crypto it follows US and European hours.
  - The pattern is not stationary. In DJIA stocks its convexity changed after 2008 [paper-index: Graczyk & Queirós 2018, arXiv 1810.12099]. Crypto patterns by weekday, hour and within the hour grew stronger over the years and are linked to algorithmic trading and funding times [paper-index: Hansen, Kim & Kimbrough 2021, arXiv 2109.12142]. Precious-metals volume peaks at the openings and closings of major markets [paper-index: Batten et al. 2017, PMC5407636].
  - Raw volume is therefore mostly a clock. Any volume feature that is not clock-adjusted measures the time of day.
  - Volume co-moves with absolute price change (Karpoff 1987, a survey) [study: wyckoff_sd W28]. Its persistence is mostly the persistence of the number of trades [paper-index: Gopikrishnan, Plerou, Gabaix & Stanley 2000, cond-mat/0008113].
  - Who is on the other side: nobody in particular. RVOL measures participation, not direction.
- **Mathematical implementation:**
  - Slot clock: s(t) = floor((time_t − sessionStart_{d(t)}) / tfMs), with sessionStart the time of the first bar of the trading day (`timeframe.change("D")` marks it on futures, FX and crypto; stocks use the RTH open). Elapsed time from the session open is unaffected by DST on exchange sessions: CME's DST switch falls on Sunday 02:00 ET, before the 18:00 ET Sunday open. Crypto UTC days are DST-free, but the US and European volume peaks move by one hour in UTC twice a year; §6 covers the consequence.
    - **[R10] A foreign session's volume peak still moves in a CME clock.** While US and UK clocks differ (about 3 weeks in March and 1 week in late October/November), the London open falls at 04:00 ET instead of 03:00 ET. On index futures the European-open spike moved from the 03:00 to the 04:00 ET bucket on 93% of mismatch days (n = 15 days, one spring) [study: asset_specific A1].
    - So the elapsed-time slot is DST-safe for the session's own clock but not for foreign-session peaks: RVOL at 03:00-04:00 ET is distorted for those weeks, and for up to 20 sessions after them through the baseline.
  - Baseline: B_t = median{ V_u : s(u) = s(t), d(u) ∈ {d(t)−1, …, d(t)−N} }, N = 20, valid only with ≥ 10 prior sessions holding that slot. Sessions flagged as stub, post-switch roll window or COLLAPSE (M12; stub = bars < 35% of the median session count [study: asset_specific ASSET-3]) are not written into the baseline; holidays only if a calendar input flags them (below) [R10, 2026-12-03: the draft listed "holiday" as if Pine could flag it].
    - **[R10] Knowability.** Whether a session is a stub is known only at its end. So the current session's values must be **staged** in a separate column and committed at the next session start, never written bar by bar as in the sketch below.
    - A post-switch roll window is known when the switch is detected, so it can be skipped as it happens. A pre-roll exclusion would need retroactive deletion, and E10 found it unnecessary (§3.20). [R10, 2026-12-03] On historical bars the switch is detected by the back-adjusted-difference step of `asset_specific` ASSET-4, not by `syminfo.current_contract` (a `simple string`, one value per chart). A switch during a live session shows no step until the chart reloads [study: asset_specific §1.10], so live bars of the switch session can enter the baseline; COLLAPSE (§3.1) is the backstop.
    - Sessions flagged COLLAPSE (§3.1) must also be skipped. Otherwise a collapse lasting more than N/2 = 10 sessions becomes the median baseline and hides itself.
    - **[R10] Holidays are not stubs.** A CME holiday session that halts at 13:00 ET still has about 80% of its bars, and a US-stock half-day 54%, so the 35% rule does not exclude them. Pine has no holiday calendar. They are written into the baseline unless a calendar input is added; the median limits the damage to one value in 20.
  - RVOL_t = V_t / B_t; ℓ_t = ln(RVOL_t) clipped to [−3, 3]. `na` when B_t is `na` or 0 (a slot whose median is 0 on thin feeds) [R10]. Known at the close of t.
  - Live (provisional) variant: RVOL^live_t = V_t / (B_t · φ_t), φ_t = elapsed fraction of the bar (from `timenow`). Display only, never in confirmed logic. [R10] Guard φ_t ≥ 0.2: near the bar open the ratio divides by almost 0. It also assumes volume arrives evenly within the bar, which fails at session opens.
  - **Median, not mean (a change from E10).** E10 pre-registered the mean [E10 A2]. On NQ 5m the two agree in rank (Spearman 0.964) but the median baseline gives RVOL about 15% higher, so fixed thresholds move: RVOL ≥ 1.5 on 21.7% of bars (median) vs 14.8% (mean), RVOL < 0.8 on 32.5% vs 44.0%; κ(≥ 1.5) 0.762 [E10-X2]. The median is chosen because one news session (FOMC, CPI) inflates a mean baseline at that slot for 20 sessions. Consequence: **class thresholds must be stated for the median baseline**. Any replication of E10 must use the mean. On NQ 5m the median-baseline cut-offs high ≥ 1.75, low < 0.93 reproduce E10's class shares (14.8% and 44.0% of bars); with them, κ against E10's classes is 0.847 (high) and 0.836 (low) [E10-X2; R10 re-ran X2, identical].
    - **[E10-F4d, R10] These cut-offs do not transfer.** On 6 of 11 other series (YM, RTY, CL 5m; NQ, CL, N1 1H) the class shares fall outside ±3 pp; for example CL 5m high share is 24.0% vs 32.8%. κ is 0.75-0.86. The pre-registered portability test (VX-08-2, second part) **FAILED**.
    - So classes must be **per instrument and timeframe**: cut-offs at the quantiles of the chart's own RVOL history, from past bars only, that give the intended class shares. Alternatively, show the continuous RVOL value with no class. The 1.75 / 0.93 pair is an NQ 5m default only.
  - Daily and higher charts: B_t = median(V over the previous 20 bars); weekday seasonality is ignored.
  - Pine sketch (to be compiled and parity-tested in Phase 5):
    ```pine
    //@variable Flat ring buffer: slot-major, N columns of past sessions.
    var array<float> slotBuf = array.new<float>(nSlots * N, na)
    var int  sessNo   = -1
    var int  sessT0   = na
    if timeframe.change("D")
        sessNo += 1
        sessT0 := time
    int   slot  = math.min(nSlots - 1, int((time - sessT0) / (timeframe.in_seconds() * 1000)))
    // baseline from previous sessions only: read before writing this session's column
    array<float> col = slotBuf.slice(slot * N, slot * N + N)
    float base  = col.median()          // array.median ignores na? -> to be confirmed; else copy non-na values
    float rvol  = barstate.isconfirmed and base > 0 ? volume / base : na
    if barstate.isconfirmed and not stubOrRoll
        slotBuf.set(slot * N + (sessNo % N), volume)
    ```
    Memory: nSlots × N elements. A 1-minute CME chart has 1,380 × 20 = 27,600 (limit 100,000 per collection [docs: writing_scripts/limitations.md 367]); 5m has 5,520. Charts below 30 seconds exceed the limit (15-second: 110,400; 5-second: 331,200), so they fall back to VPCT with a label; a 30-second chart fits (55,200) [R10 recomputed; the draft said all seconds charts exceed it]. A staging column (above) adds nSlots elements. The session column must be written only after the read; the sketch shows that order. At session k the column k mod N still holds session k − N's value when it is read, so the baseline spans exactly sessions k − 1 … k − N. A skipped (stub, holiday or roll) session leaves an older value in its column, so the window then reaches back up to 2N sessions for that column; this is acceptable. Guards still to add: `na(sessT0)` before the first session start (no slot, RVOL `n/a`). Whether `array.median` skips `na` must be checked; if not, the warm-up must count valid entries explicitly.
- **Required data:** `volume`, `time`, session start; ≥ 10 prior sessions.
- **Pine v6 availability:** built-ins and one array; O(N log N) per bar for the median (N = 20). Feasible on ≥ 1-minute charts.
- **Proxy limitations:**
  - On tick-volume feeds RVOL is a ratio of update counts (§3.17).
  - On single-venue crypto it is that venue's RVOL; at E10 event bars the RVOL class differs between two BTC sources 38.5% of the time (§3.18).
  - Around futures rolls the front-month volume collapses before the switch (§3.20).
  - Early-close days have no late slots, which is handled by the per-slot baseline.
  - Volume is collinear with the bar's range: corr(log RVOL, range/ATR) = 0.33 on NQ 5m events [E10-Q1], so any RVOL effect must be checked against a range-matched control.
- **Useful when:**
  - the thin flag (RVOL ≤ 0.3 → `09` low-liquidity flag);
  - normalising every other volume feature;
  - a display readout "Vol 1.8× usual for 10:30";
  - ledger conditioning cells.
- **Fails when:**
  - used as a direction or follow-through signal (§3.15, §3.16);
  - used as a volatility forecast beyond the ATR ratio: +0.003 to +0.029 OOS R² at 1H, nothing at 5m [study: wyckoff_sd §2.7d]. With the clock in the baseline, a volume block adds +0.0069 (5m) and +0.0055 (1H) at H = 12 on NQ 2022-25. That is significant but below the pre-registered 0.02 bar: H9.1 FAIL. Without the clock term it appears to add +0.028 / +0.095, so clock-free tests overstate volume [E10-F3; R10];
  - fewer than 10 prior sessions exist (warm-up shows `n/a`).
- **Validation experiment:** VX-08-2 (§8) (Pine-Python parity including DST and roll weeks; median-baseline class shares: second part run, FAIL [E10-F4d]); VX-08-1 (§8) (clock-adjusted sweep test: instrument hold-out run, FAIL [E10-F5]).
- **Existing evidence:** [E10-Q1, X2, F3, F4d, F5]; [study: wyckoff_sd §2.7d; asset_specific]; literature above.
- **APEX recommendation:** **INCLUDE-CORE** as a computed normaliser and data-quality input (M10 → M09, M15, M21), with per-instrument class cut-offs [R10]. **Zero score weight** in D, Draw, Setup. Display optional. Redundancy: carries part of the same information as the volatility clock (`09` seasonal factor) and range/ATR; never added to them as an independent vote.
- **Sources:** E10 `q1_volume_events.txt`, `x2_rvol_variants.txt`; Graczyk & Queirós arXiv 1810.12099; Hansen, Kim & Kimbrough arXiv 2109.12142; Batten et al. PMC5407636; Gopikrishnan et al. cond-mat/0008113 [paper-index]; Karpoff (1987) JFQA 22(1) [study-verified, abstract]; [docs: writing_scripts/limitations.md 367; reference/array.md 621-628].

### 3.3 Cumulative (session-to-date) relative volume
- **Classification:** A/D; weak (no test in this project).
- **Definition:** Volume traded so far in the session divided by the typical volume traded by the same clock time.
- **Market mechanism:** A smoother "is today busier than usual" readout. Single-bar RVOL is noisy, while the cumulative ratio stabilises after the first hour. Equity traders use it to find stocks "in play" [unverified: practitioner usage].
- **Mathematical implementation:**
  - CV_t = Σ_{u ∈ d(t), s(u) ≤ s(t)} V_u.
  - CB_t = median over the previous N sessions of their cumulative volume at slot s(t).
  - CRVOL_t = CV_t / CB_t, known at t.
  - Same buffer layout as §3.2, storing cumulative values instead of bar values. A missing slot carries the previous cumulative value forward.
- **Required data:** as §3.2.
- **Pine v6 availability:** as §3.2 (a second buffer of the same size). Feasible.
- **Proxy limitations:** as §3.2. It is also dominated by the first high-volume hour of the session.
- **Useful when:** a one-number "session activity" readout in the Debug panel; day-type context for `07`.
- **Fails when:** treated as a trend-day predictor. No test exists. One related test: a gap-plus-first-30-minutes-plus-first-bar-RVOL classifier on MNQ 5m (947 days) flags 4.4% of days, but none of 8 directional configurations passed out of sample [paper-index: Mesfin 2026, arXiv 2605.11423; R10 re-opened: 40 classifier days, best T = 1.46].
- **Validation experiment:** folded into VX-08-9. **[E10-F3, R10]** E10 E3 put ln CRVOL into the volume block of the range forecast. The block failed the 0.02 materiality bar (H9.1 FAIL). CRVOL's own IS coefficient was negative (−0.068 at 5m, H = 12): a busy session-to-date pace narrows the next hour's range relative to an ATR that has already risen. No trend-day test was run.
- **Existing evidence:** none direct; part of the E3 block [E10-F3].
- **APEX recommendation:** **RESEARCH-ONLY** (Debug readout, ledger covariate). Redundancy: overlaps the session volatility clock and `07` day-type context.
- **Sources:** Mesfin (2026) arXiv 2605.11423 [paper-index].

### 3.4 Volume percentile (VPCT), robust volume z-score, spikes and anomalies
- **Classification:** VPCT C (clock-confounded); robust z and spike flags A, moderate (descriptive use only).
- **Definition:**
  - VPCT: the rank of V_t among the last n bars, not clock-adjusted.
  - Robust volume z: the distance of log volume from its slot median in MAD units.
  - A spike is an extreme robust z.
- **Market mechanism:** Spikes mark news, opens, rolls and liquidations. Treating the volume series as a mixture of locally stationary patches, the long-term distribution of trading volume is best described, among the densities tested, by the log-normal, which "gives the best agreement with the empirical distribution" [paper-index: Camargo, Queirós & Anteneodo 2013, arXiv 1302.3197; abstract re-opened by R10 on 2026-12-03]. So z-scores belong on the log scale. [R10: the draft said "log volume is close to log-normal"; it is volume itself. R10, 2026-12-03: the draft also placed the log-normal fit "within locally stationary segments"; the abstract states it for the long-term mixture.] The unconditional tail is heavier: share volume per interval shows a power-law decay (1,000 US stocks, 1994-95) [paper-index: Gopikrishnan et al. 2000, cond-mat/0008113; R10 re-opened]. Large transaction volumes are **not** what causes large price jumps; the authors conjecture that jumps come from order-flow fluctuations near vanishing liquidity [paper-index: Joulin, Lefevre, Grunberg & Bouchaud 2008, arXiv 0803.1769; R10 marked it as a conjecture]. So a spike describes participation, not the cause of the move.
- **Mathematical implementation:**
  - VPCT_t = `ta.percentrank(volume, 100) / 100`. Pine's percent rank is "the percents of how many previous values was less than or equal to the current value" [docs: reference/ta.md 1155-1161]. E10 used a mid-rank for ties; the difference is immaterial.
  - Robust z: z^V_t = (ln V_t − med_s) / (1.4826 · MAD_s), with med_s and MAD_s the median and MAD of ln V at slot s(t) over the previous N = 20 sessions (same buffer as §3.2, storing ln V). Floor MAD at 0.05 to avoid division by near zero.
  - Spike: z^V ≥ 3. Dry-up: z^V ≤ −2.5. Both are untuned judgements.
    - **[R10] The normal tail rate does not apply.** Under normality z ≥ 3 would occur on 1 bar in 741 (0.13%) and z ≤ −2.5 on 0.62%.
    - Measured on NQ 5m 2022-25 with this exact definition (slot median and MAD of ln V over the previous 20 sessions, MAD floor 0.05; n = 204,232 bars; `out_r10_checks.txt` F): z ≥ 3 on **2.31%** of bars (1 in 43), z ≤ −2.5 on 2.50%, |z| ≥ 3 on 3.79%.
    - Log volume within a slot is heavy-tailed. The labels "spike" and "dry-up" therefore mark roughly the top and bottom 2-3% of bars on this chart, not rare 3σ events, and must never be described with a normal-tail probability.
    - If a fixed rarity is wanted, set the cut-offs at empirical quantiles of the chart's own z history, from past bars only.
  - Known at t.
- **Required data:** as §3.2.
- **Pine v6 availability:** `ta.percentrank`; arrays. Feasible.
- **Proxy limitations:** VPCT on intraday charts is a clock variable. On NQ 5m out-of-sample REJECT events, 91.0% of those with VPCT ≤ 0.4 fall in Asia hours (18:00-03:00 ET) vs 40.1% of all REJECT events. Low clock-adjusted RVOL (< 0.8) has almost the base mix: Asia 41.5% [E10-X2]. On 21 other CME instruments (5m, 2026-01 → 04-15) the share is 67.1% [E10-F5; R10].
- **Useful when:**
  - VPCT: daily and weekly charts (no intraday clock), or as a fallback on seconds charts.
  - Robust z: anomaly flags (news bars, data errors) for M01 and for the Debug panel.
- **Fails when:** VPCT is read as "low conviction" on an intraday chart (it means "quiet hour"); spikes are read as institutional activity (∞ §3.4: "a volume spike does not prove institutional buying").
- **Validation experiment:** VX-08-1 tests the one VPCT result clock-adjusted (instrument hold-out run: the VPCT replication HF2 −1.4 pp [−6.0, +3.2] FAILED [E10-F5; R10]).
- **Existing evidence:** [E10-Q1 H1.3, H1.4; E10-X2, F5]; [R10] heavy-tail check above.
- **APEX recommendation:** robust volume z and spike/dry-up flags **INCLUDE-OPTIONAL** (M01 anomaly flag, Debug). VPCT **RESEARCH-ONLY** on intraday charts (fallback only). Redundancy: VPCT ≈ clock + RVOL; z^V ≈ ln RVOL rescaled. Use one per purpose.
- **Sources:** Camargo et al. arXiv 1302.3197; Joulin et al. arXiv 0803.1769 [paper-index]; [docs: reference/ta.md 1155-1161]; E10 `x2_rvol_variants.txt`.

### 3.5 Volume expansion, contraction and the thin-volume flag
- **Classification:** A; weak as a forecaster, moderate as a liquidity-state proxy.
- **Definition:** Persistent states of above-usual (expansion) or below-usual (contraction) clock-adjusted volume, plus a "thin" state for very low participation.
- **Market mechanism:** Volume and volatility cluster together. High volume goes with high current volatility, and volume helps bound near-future maximum volatility [paper-index: Zheng, Qiao, Tenenbaum, Stanley & Li 2014, arXiv 1403.5193]. Thin periods have wider spreads and less depth, so small orders move price [atlas-09 "Low-liquidity periods"].
- **Mathematical implementation:**
  - x_t = EMA_5(ℓ_t), with ℓ = clipped ln RVOL (§3.2).
  - Hysteresis states (known at t):
    - EXPANSION on x ≥ ln 1.5 (0.405), exit below ln 1.2 (0.182);
    - CONTRACTION on x ≤ ln 0.7 (−0.357), exit above ln 0.85 (−0.163);
    - otherwise NORMAL.
  - THIN_t = RVOL_t ≤ 0.3 on a FULL or PARTIAL feed. On PROXY feeds the threshold applies only at ≥ 1H (§3.17).
  - All thresholds are judgements (untuned). The hysteresis width keeps states from flipping every bar (spec §9).
  - **[R10] Measured firing rates** (NQ 5m 2022-25, median slot baseline, n = 206,992 bars; `out_r10b_checks.txt` E; descriptive):
    - THIN fires on 1.74% of bars (Asia 2.09%, London 1.68%, RTH 1.54%).
    - EXPANSION holds on 23.6% of bars and CONTRACTION on 23.0% (mean EXPANSION run 13.2 bars). These are not rare states: about half of all bars are outside NORMAL.
    - The ratio thresholds are fixed, so their firing rates will differ by instrument and timeframe, as the class cut-offs of §3.2 do [E10-F4d]. If a fixed rarity is wanted, use quantiles of the chart's own history, from past bars only.
- **Required data:** §3.2.
- **Pine v6 availability:** O(1). Feasible.
- **Proxy limitations:**
  - Expansion is largely the volatility state seen through volume: corr(log RVOL, range/ATR) = 0.33 [E10-Q1].
  - Relative volume adds ≤ 3 pp OOS R² for next-30-bar range at 1H and nothing at 5m beyond ln(ATR5/ATR100) [study: wyckoff_sd §2.7d].
  - **[E10-F3, R10]** With the clock in the baseline, the volume block (ln RVOL, 5-bar RVOL, cumulative RVOL) adds +0.0069 [+0.0032, +0.0102] (5m) and +0.0055 [+0.0026, +0.0085] (1H) OOS R² at H = 12 on NQ 2022-25. That is below the pre-registered 0.02 bar (H9.1 FAIL). At 1H it adds nothing beyond the last two true ranges (H9.2 FAIL: +0.0014 [−0.0001, +0.0029]).
  - THIN cannot see spreads or depth (`02` §3.2, §3.5).
- **Useful when:** THIN feeds the low-liquidity flag (`09`) that widens hysteresis, lowers Forecast Quality and suppresses breakout/sweep alerts on thin bars. EXPANSION/CONTRACTION as Debug context.
- **Fails when:** EXPANSION is added as a separate "volatility expansion" vote next to M09's V-axis (double count); "compression with drying volume → breakout" is asserted without a test.
- **Validation experiment:** VOL-X10 (owned by `09`) for the thin flag. VX-08-9 was run as E10 E3 and FAILED [E10-F3; R10]. The one candidate left is the secondary 5m / 60-bar cell (+0.0215 [+0.0104, +0.0313]), a Phase 6 confirmatory test, not a shipped input.
- **Existing evidence:** [study: wyckoff_sd §2.7d]; [E10-Q1 collinearity; E10-F3]; Zheng et al. 2014 [paper-index; R10 re-opened]; [R10] firing rates above.
- **APEX recommendation:** THIN **INCLUDE-CORE** as a data-quality input to M09/M22/M24. EXPANSION/CONTRACTION **INCLUDE-OPTIONAL** (Debug only, zero weight). Redundancy: M09's V-axis and seasonal clock.
- **Sources:** Zheng et al. arXiv 1403.5193 [paper-index]; study wyckoff_sd; atlas-09.

### 3.6 Volume moving averages and volume-momentum oscillators (OBV, A/D, CMF, MFI, PVT, NVI)
- **Classification:** D; weak to none.
- **Definition:** Classic volume indicators.
  - **OBV** = Σ sign(ΔC)·V.
  - **Accumulation/Distribution** = Σ CLV·V, with CLV = (2C − H − L)/(H − L).
  - **Chaikin Money Flow** = Σ_n CLV·V / Σ_n V.
  - **MFI**: an RSI of hlc3·V.
  - **PVT** = Σ (ΔC/C_{t−1})·V.
  - **NVI**: cumulative returns on volume-down bars.
  - Volume SMA/EMA.
- **Market mechanism (claimed):** "Volume precedes price." In practice each oscillator is a volume-weighted transform of the bar's own return or close location.
- **Mathematical implementation:** Pine built-ins `ta.obv`, `ta.accdist`, `ta.pvt`, `ta.nvi`, `ta.mfi()` [docs: reference/ta.md 7, 31, 56, 99, 1009].
  - **[R10] OBV is the close-to-close variant of the bar-sign proxy, not the same series.** The docs define it as `ta.cum(math.sign(ta.change(close)) * volume)` [docs: reference/ta.md 56-71]; `02` §3.8's δ̂¹ uses sign(C − O). They coincide only when each bar opens at the previous close. On NQ 5m (n = 208,985 bars) the two signs differ on 4.0% of bars, and their per-session sums correlate 0.993 (767 sessions) [`out_r10b_checks.txt` B]. So OBV belongs to the same proxy family. The draft said "exactly".
  - A/D is the cumulative close-location proxy (δ̂²).
  - Both proxies have partial correlation **−0.07 to 0.22** with a tick-level reference once the bar's return is controlled [E10-Q4 as corrected 2026-11-30; R10: the draft gave 0.06-0.26]. Against any function of the bar's own return (20 bins) they add ΔR² −0.020 to +0.018 [E10-F2].
- **Required data:** OHLCV.
- **Pine v6 availability:** built-ins, O(1). Feasible.
- **Proxy limitations:** They restate price; their "divergences" share the selection artefacts of price divergences [study: price_action L19, Filimonov & Sornette 2011].
- **Useful when:** never as an APEX input; users can add them separately.
- **Fails when:** counted as volume confirmation beside momentum (double count).
- **Validation experiment:** none planned (redundancy argument plus E10-Q4).
- **Existing evidence:** [E10-Q4] (the proxies they are built from); no project test of the oscillators themselves.
- **APEX recommendation:** **EXCLUDE.** Redundancy: identical to the `02` delta-proxy family and to `10` momentum.
- **Sources:** [docs: reference/ta.md]; E10 `q4_delta_proxies.txt`; study price_action.

### 3.7 Session VWAP: definition, anchors and reset behaviour
- **Classification:** E for the definition and its use as an execution benchmark (CME settles equity-index futures on a VWAP window); C as a signal; strong (definition) / null (signal).
- **Definition:** The volume-weighted average price since the session anchor a:
  VWAP_t = Σ_{k=a}^{t} V_k·p_k / Σ_{k=a}^{t} V_k, with p_k = hlc3_k by default.
- **Market mechanism:**
  - VWAP is a standard execution benchmark (E). The figure "about half of institutional flow is VWAP-benchmarked" comes from a working paper citing a bank survey; the study graded it weak-moderate and did not open it [study: classic_levels P10, class A, not A✓; **unverified**, R10]. Execution algorithms slice orders along the expected volume curve, and forecasting that curve is a research field of its own [paper-index: Cucuringu, Li & Zhang 2025, arXiv 2505.08180]. Who is on the other side: benchmarked algorithms trade *around* VWAP, not toward it.
  - CME's E-mini S&P daily settlement is a 30-second VWAP ending 15:00 CT (since 26 Oct 2020) [study-verified: classic_levels P16].
  - **The update identity** (exact, from the definition):
    VWAP_t − VWAP_{t−1} = (V_t / W_t)·(p_t − VWAP_{t−1}).
    VWAP is a filter whose gain g_t = V_t / W_t decays roughly as 1/n through the session. Early in the session it chases price; late in the session it barely moves. It always moves *toward* price, so "price returns to VWAP" is partly mechanical [study: classic_levels §1.7].
    [R10 recomputed on one NQ 5m session (276 bars): the identity holds to 2.7e-12 points; the gain is 0.239 at bar 2 and 0.0009 at the last bar; `out_r10b_checks.txt` C.]
- **Mathematical implementation:**
  - `[vw, up, lo] = ta.vwap(src, anchor, mult)`: anchor is a bool that resets the sums when true; the function returns `na` until the anchor first becomes true [docs: reference/ta.md 1787-1852].
  - **Anchors per asset class** (exchange time zones as IANA names, never fixed UTC offsets; ∞ §14):

    | Asset | ETH / full-day anchor | RTH anchor | Notes |
    |---|---|---|---|
    | CME futures | `timeframe.change("D")` = 18:00 ET Globex open | first bar with `not na(time(timeframe.period, "0930-1600", "America/New_York"))` after one with `na` | `session.isfirstbar_regular` fires at 18:00 on futures, so it **cannot** anchor RTH [study: asset_specific §1.1] |
    | US stocks / ETFs | `session.isfirstbar_regular` (09:30) | same | On extended-hours charts `timeframe.change("D")` anchors at 04:00, so pre-market volume enters. The convention must be an input, default RTH |
    | Spot FX / metals | 17:00 New York (feed-dependent day) | — | Volume is tick volume (§3.17) |
    | Crypto | 00:00 UTC (`timeframe.change("D")`) | optional 13:30 UTC "US session" anchor | Any crypto anchor is a convention [study: classic_levels §1.7] |
    | Weekly / monthly | `timeframe.change("W")`, `("M")` | — | §3.10 |

  - **[R10] RTH anchor on coarse futures charts.** `time(tf, session, tz)` returns `na` "if the time point is outside the session", and the time point is the bar's open [docs: reference/time.md 287-300]. In the project's vendor data, CME 1H bars open on the hour from 18:00 ET (TradingView's own alignment is unverified). On such charts the 09:00 bar is outside "0930-1600", so the first RTH bar opens at 10:00. A chart-bar RTH VWAP then leaves out the 09:30-10:00 cash-open volume, one of the heaviest half-hours of the day. On charts whose bars do not open at 09:30, compute the RTH VWAP from ≤ 30-minute intrabars, or label the anchor with its real time ("RTH VWAP from 10:00").

  - **Validity.** VWAP_valid_t requires (i) the anchor has occurred on this chart (the first partial session after load is invalid), (ii) ≥ 6 bars since the anchor (as in E10), and (iii) W_t > 0. If not, the value is `n/a`. [R10] (iii) matters on thin feeds: a session that opens with zero-volume bars has W = 0 and VWAP = 0/0 until the first trade.
  - **Reset behaviour.**
    - A holiday session resets normally but has few bars.
    - A halt inside the session does not reset.
    - A continuous-contract roll inside a session (TradingView switches at a session boundary [study: asset_specific §1.4]) needs no special handling for the session VWAP. A multi-session VWAP that spans a roll mixes two contracts and must be flagged.
  - Known at the close of t; provisional intrabar.
- **Required data:** OHLCV with real volume; session clock.
- **Pine v6 availability:** `ta.vwap`, O(1). Feasible where wV > 0.
- **Proxy limitations:**
  - hlc3 per bar is a proxy for the true trade-price distribution. On coarse bars VWAP differs from a tick VWAP. E10's own 1-minute session VWAP reproduced the data vendor's ETH VWAP to within 5e-6 points [E10 A1], so on 1-minute data the proxy is exact for practical purposes.
  - On tick-volume feeds VWAP is a "tick-weighted" average.
  - On single-venue crypto VWAP is that venue's VWAP.
- **Useful when:** display ("above session VWAP"); a reference price for the Risk engine's arrival-gap readout; the trend-context role in `10`.
- **Fails when:** used as a target, a magnet or a bias vote:
  - frozen session VWAP reach +1.51 pp (z 2.9) on CME 1H, smaller than a frozen TWAP placebo (+2.89, z 5.2); BTC +0.28 [study: classic_levels T4];
  - adding the side of a reference to the PDH-vs-PDL race changes Brier by −0.0006 to +0.0061 across five references (PP, session VWAP, weekly AVWAP, weekly open, monthly open): no gain [study: classic_levels T7; R10, 2026-12-03: the range is for all five, VWAP's own value is not reported separately];
  - deviation tests: §3.11.
- **Validation experiment:** covered by E10-Q2 (done) and VX-08-4 (band calibration, §8).
- **Existing evidence:** [E10-Q2]; [study: classic_levels T1, T4, T7, P9, P16]; Zarattini & Aziz (2023): a VWAP trend filter on QQQ, +671% and Sharpe 2.1 over 2018 to Sep 2023, with decay reported by third parties [study-verified: classic_levels P9]. That result is about bias filtering on one ETF, not targets.
- **APEX recommendation:** **INCLUDE-OPTIONAL** (M10 compute, M25 display; off by default; label "Session VWAP (CME, contracts)"). No score weight. Redundancy: POC and VA middle in balanced sessions (`07`); EMA-based trend context (`10`). Never counted as confluence with either.
- **Sources:** [docs: reference/ta.md 1787-1852]; Cucuringu et al. arXiv 2505.08180 [paper-index]; study classic_levels; study asset_specific.

### 3.8 VWAP deviation bands: the volume-weighted variance, a moment-consistent variant and numerical form
- **Classification:** E (definition); C as targets; null to negative.
- **Definition:** Bands at VWAP ± m·σ_t, where σ_t is the volume-weighted standard deviation of the bar prices around VWAP since the anchor.
- **Market mechanism (claimed):** Stretched prices revert to VWAP ("fade ±2σ"). There is no peer-reviewed test of reversion after a VWAP deviation [study: classic_levels §1.7].
- **Mathematical implementation:**
  - **Standard (variance-weighted) form:**
    σ²_t = Σ_{k=a}^{t} V_k (p_k − VWAP_t)² / W_t = Σ V_k p_k² / W_t − VWAP_t².
    This is the construction the study used for `ta.vwap(…, stdev_mult)` bands [study: classic_levels §1.7]. The Pine reference says only that the bands add and subtract "the standard deviation multiplied by this argument" without giving the formula [docs: reference/ta.md 1800]. **Parity of the built-in bands with this formula is unverified** and must be checked in Phase 5 before APEX relies on either.
  - **Numerically stable incremental form** (weighted Welford/West update, exact):
    W_t = W_{t−1} + V_t;
    μ_t = μ_{t−1} + (V_t / W_t)(p_t − μ_{t−1});
    S_t = S_{t−1} + V_t (p_t − μ_{t−1})(p_t − μ_t);
    σ²_t = S_t / W_t.
    It avoids subtracting two large numbers (Σ V p² / W and μ², both of order price²). With 64-bit floats the naive form is adequate for most symbols, but the incremental form returns exactly 0 on a one-bar session and never a negative variance.
    - **[R10] Guard:** skip the update when V_t ≤ 0 or `na`. Otherwise a zero-volume anchor bar gives W_t = 0 and V_t / W_t = 0/0, and `na` propagates to every later bar of the session. Checked: unguarded gives `nan`, guarded gives the exact two-pass value [`out_r10_checks.txt` B; `out_r10b_checks.txt` D].
    - [R10] The naive form's expected relative error is about ε·(p/σ)² with ε = 2.2e-16: 2e-10 for an NQ session (p/σ ≈ 1,000), 1e-9 for 6E, and 9e-6 even for a very quiet BTC minute patch (p/σ ≈ 200,000) [`out_r10b_checks.txt` G]. It fails only at p/σ ≳ 10⁷, which no session window reaches.
  - **Moment-consistent (within-bar) variant.** The standard form treats each bar's volume as traded at one price, so σ_t = 0 on the first bar of a session and is too small on coarse charts (a 1H session VWAP has about 23 points). If each bar's volume is spread uniformly over [L_k, H_k], as in the profile engine (§3.12), the law of total variance gives the variance of that volume-at-price distribution exactly:
    VWAP^u_t = Σ V_k m_k / W_t, with m_k = (H_k + L_k)/2;
    σ²_{u,t} = Σ V_k [ (H_k − L_k)²/12 + (m_k − VWAP^u_t)² ] / W_t.
    With intrabars, apply the same formula to the intrabars (the within-bar term shrinks toward zero at 1-minute resolution). This variant makes the bands the first two moments of the same distribution whose 70% mass is the value area. It is a proxy built on the same uniform-allocation assumption as the profile.
  - **Band semantics.** The volume-at-price distribution is not normal (often bimodal), so ±1σ does not contain 68% of volume and ±2σ is not a "95%" band. Bands are descriptive; they are never labelled with a probability.
  - **[E10-F6, R10] Measured coverage** (VX-08-4b, run; N1 NQ, 734 full ETH sessions; share of the session's 1-minute volume, spread uniformly over each bar's range, inside the band; median [IQR]):

    | Chart | standard ±1σ | standard ±2σ | moment-consistent ±1σ | moment-consistent ±2σ |
    |---|---|---|---|---|
    | 1m | 64.9% [60.7, 68.9] | 96.8% [94.9, 98.8] | 65.1% [60.8, 69.0] | 96.8% [94.9, 98.8] |
    | 5m | 64.2% [60.4, 68.1] | 96.5% [94.4, 98.6] | 65.2% [60.9, 68.9] | 96.8% [95.0, 98.8] |
    | 1h | 58.5% [54.5, 63.7] | 93.9% [90.3, 96.8] | 66.6% [61.6, 70.3] | 97.4% [95.7, 99.1] |

    - The pre-registered hypothesis **PASSED**: the 1h-vs-5m gap at ±1σ is 1.4 pp for σ_u and 5.6 pp for the standard σ. On 1h charts the standard σ is 8% smaller than on 1m charts (median ratio 0.918); σ_u is 1.018.
    - So ±1σ holds about 65% and ±2σ about 97% of session volume on NQ, with a session-to-session IQR of about ±4 pp. These coverages are one instrument's descriptive statistics. They may be quoted in a tooltip ("≈ 65% / 97% of session volume, NQ 2022-25"), never as a probability for the chart in view.
    - Coverage of traded volume is not the chance that price stays inside the band.
  - Known at the close of t.
- **Required data:** as §3.7; intrabars for the exact variant.
- **Pine v6 availability:** built-in bands, or three running sums (O(1)). Feasible.
- **Proxy limitations:** as §3.7. Bands from tick volume or single-venue volume inherit those feeds' problems.
- **Useful when:** display only (Detailed mode), with the tooltip "Volume-weighted dispersion since the anchor; not a probability band."
- **Fails when:** used as targets or fade levels:
  - ±2σ bands are reached about at the random-level rate on CME and less often on BTC (−1.70 / −1.44 pp, z −4.3 / −3.7) [study: classic_levels T4];
  - session-VWAP stretch in σ units carries no stable reversion or continuation at 5m or 1h [E10-Q2; §3.11].
- **Validation experiment:** VX-08-4 (§8): (b) coverage run as E10 E6, PASS [E10-F6]; (a) parity with `ta.vwap` still open (Phase 5).
- **Existing evidence:** [study: classic_levels T4]; [E10-Q2, E10-F6].
- **APEX recommendation:** **INCLUDE-OPTIONAL** (display, off by default). The moment-consistent variant is preferred if bands are shown: it agrees with the profile engine, and its coverage does not depend on the chart timeframe [E10-F6]. **EXCLUDE** bands as targets. Redundancy: VAH/VAL (`07`); Bollinger-type price bands (`09`).
- **Sources:** [docs: reference/ta.md 1787-1852]; study classic_levels §1.7, T4; E10 `q2_vwap_deviation.txt`.

### 3.9 Anchored VWAP (objective anchors only)
- **Classification:** D; null (tested).
- **Definition:** VWAP accumulated from a chosen event bar a. Examples: a confirmed swing, a gap, a session or week open, a sweep bar, an earnings date.
- **Market mechanism (claimed):** "The average cost of everyone who traded since the event", so it acts as support or resistance for those participants.
- **Mathematical implementation:**
  - AVWAP_t = Σ_{k=a}^{t} V_k p_k / Σ_{k=a}^{t} V_k, with σ as §3.8.
  - **Objective anchors only:** session/week/month open; the last confirmed pivot (swing) high or low from M03; the last sweep bar from M06; a session-break gap bar. User-drawn anchors (`input.time`) are display-only [atlas-07].
  - **Confirmation-time rule (no backdating).** A swing at bar t_p is confirmed at t_c = t_p + R (R right-side bars). AVWAP values for t ≥ t_c use bars t_p … t, all historical at t_c, which is legitimate. The line may be *drawn* back to t_p for readability, but it must be marked as appearing at t_c. No signal, alert or ledger cell may use it before t_c.
  - Implementation: at t_c, loop over the R + 1 bars since t_p to seed the sums (O(R)); then update in O(1) per bar.
- **Required data:** OHLCV with volume; M03/M06 events.
- **Pine v6 availability:** `ta.vwap(src, anchorBool)` cannot start from a past bar, so seed manually with a loop. Feasible: one set of running sums per active anchor, ≤ 4 anchors.
- **Proxy limitations:** "Cost basis" is an interpretation. Futures and FX have no account data, so who holds what is unknown [study: x1_behavioral].
- **Useful when:** display for traders who use it.
- **Fails when:** used as a target or level:
  - swing-anchored AVWAP reach excess on NQ 15m 2022-25: bull −0.48 ± 0.46 pp (n 11,565), bear −0.63 ± 0.47;
  - the AVWAP-minus-time-weighted-placebo touch difference is −0.57 ± 0.48 (15m) and +0.07 ± 0.95 (1h);
  - its small "stall" (−2.79 ± 0.47) is shared by the time-weighted placebo (−2.15 ± 0.55) [study: x1_behavioral T3];
  - weekly and monthly AVWAP as targets on BTC: −2.94 / −2.78 pp [study: classic_levels T1].
- **Validation experiment:** none new; the null is replicated across two studies.
- **Existing evidence:** as above.
- **APEX recommendation:** **INCLUDE-OPTIONAL** (display only, objective anchors, off by default); **EXCLUDE** as a level family. Redundancy: the swing level itself (`03` F04); time-weighted means.
- **Sources:** study x1_behavioral T3; study classic_levels T1.

### 3.10 Rolling VWAP and multi-session VWAP
- **Classification:** E (definition); none (rolling) / null to negative (weekly, monthly as targets).
- **Definition:**
  - Rolling VWAP over the last N bars, or over a time window T (for example 24 h on crypto, which has no natural session).
  - Multi-session VWAP: anchored at the week or month open.
- **Market mechanism:** A session-free volume-weighted mean. On 24/7 markets it avoids the arbitrary midnight reset.
- **Mathematical implementation:**
  - N-bar form: RVWAP_t = Σ_{k=t−N+1}^{t} V_k p_k / Σ V_k = `ta.vwma(hlc3, N)`. The docs define vwma as `sma(source*volume, length) / sma(volume, length)`, which is the same quantity [docs: reference/ta.md 1856-1858].
  - Time-window form: keep arrays of (time, V, V·p, V·p²); on each bar push the new bar and shift entries with time ≤ time_t − T. With bar count n_T in the window, the cost is amortised O(1).
  - σ: the windowed analogue of §3.8 from the three sums. A removal ("downdate") form of the incremental update exists but is less stable, so use the sums (64-bit floats suffice: relative error ≈ ε·(p/σ)², about 2e-12 for a 24-hour BTC window [R10, `out_r10b_checks.txt` G]).
  - [R10] Guard: `ta.vwma` and the window sums give 0/0 when every bar in the window has zero volume (thin feeds, outages); show `n/a`, not 0.
  - Weekly / monthly: `timeframe.change("W")` / `("M")` anchors. On CME the week starts Sunday 18:00 ET; on crypto Monday 00:00 UTC [study: classic_levels §1.8]. A window spanning a futures roll is flagged (§3.20).
  - Known at t.
- **Required data:** OHLCV with volume.
- **Pine v6 availability:** `ta.vwma`; arrays for the time window (≤ 1,440 entries for 24 h of 1-minute bars). Feasible.
- **Proxy limitations:** as §3.7.
- **Useful when:** display on crypto in place of a midnight-anchored VWAP.
- **Fails when:** weekly or monthly VWAP is used as a target (BTC −2.9 / −2.8 pp [study: classic_levels T1]).
- **Validation experiment:** none planned.
- **Existing evidence:** [study: classic_levels T1].
- **APEX recommendation:** rolling VWAP **INCLUDE-OPTIONAL** (display; default on crypto if VWAP display is on). Multi-session VWAP **INCLUDE-OPTIONAL** (display only). Redundancy: a rolling VWAP of N bars is close to an N-bar SMA when volume is flat. It belongs to `10`'s trend kernel family.
- **Sources:** [docs: reference/ta.md 1856]; study classic_levels.

### 3.11 VWAP-derived readouts: distance, z, slope, cross and reclaim
- **Classification:** D / C; null (tested at 5m and 1h).
- **Definition:**
  - Distance of the close from VWAP, in ATR units (d) or in VWAP-σ units (z).
  - VWAP slope.
  - Cross: the close changes side.
  - Reclaim: the close returns to the other side after a run of closes away.
- **Market mechanism (claimed):** Stretched → reversion; reclaim → continuation; rising VWAP → buyers in control.
- **Mathematical implementation (each known at the close of t):**
  - d_t = (C_t − VWAP_t) / A_t. **Primary readout**: robust to the early-session σ collapse.
  - z_t = (C_t − VWAP_t) / σ_t. Shown only when VWAP is valid (§3.7) and σ_t ≥ 0.25·A_t, using the moment-consistent σ_u (§3.8).
  - Slope: by the update identity of §3.7, VWAP_t − VWAP_{t−1} = g_t·(p_t − VWAP_{t−1}), so the slope is the volume share times the distance. It is therefore **redundant** with d and RVOL, and non-stationary through the session (g_t ∝ 1/n). If shown, use k-bar slope / (k·A_t) with k = 5.
  - Cross: sign(C_t − VWAP_t) ≠ sign(C_{t−1} − VWAP_{t−1}).
  - Reclaim: the close is back above VWAP after ≥ m = 3 consecutive closes below (mirror for below), confirmed at t. Default m = 3 is a judgement.
- **Required data:** §3.7.
- **Pine v6 availability:** O(1). Feasible.
- **Proxy limitations:** inherit §3.7 and §3.8.
- **Useful when:** a display readout ("+1.3 ATR above VWAP"); context in `10`.
- **Fails when:** used as a signal [E10-Q2], NQ 5m, H = 12 bars, outcome y = sign(z)·forward return in ATR (negative = reversion):
  - H2.1, mean y for |z| ≥ 2: OOS −0.106 ATR [−0.241, +0.023] (n 8,193), IS +0.119 [−0.007, +0.253] (n 10,072). The sign flips between halves: **FAIL**.
  - H2.2, VWAP beyond price-only references (y ~ a_vwap + a_twap + a_ema): b_vwap OOS +0.017 [−0.047, +0.078]: **FAIL**.
  - H2.3, high- vs low-volatility tercile: OOS −0.005 [−0.333, +0.351]: **FAIL**.
  - Descriptive: |z| in [1, 2) OOS +0.094 [+0.023, +0.169] (mild continuation; IS +0.029 n.s.). |a_vwap| ≥ 2 ATR +0.070 [+0.004, +0.144], but |a_twap| ≥ 2 ATR gives +0.065 [−0.003, +0.137]: shared with a time-weighted placebo, so not a volume effect. Time-of-day buckets: none significant.
  - Replications (C1 5m, C2 1h, N1 1h, B1 1h): no H2.1 cell significant except C2 NQ 1h IS (−0.222 [−0.425, −0.026]; OOS −0.076 n.s.). 1h H2.2 coefficients that exclude 0 come paired with offsetting TWAP coefficients, a collinearity signature.
  - Cluster membership: corr(VWAP deviation, EMA20−EMA50 separation) 0.82 on 5m; on 1H, corr with price−EMA20 0.72 [atlas-10 R6-T4].
  - Side of VWAP adds nothing to the PDH/PDL race [study: classic_levels T7].
- **Validation experiment:** none new (three pre-registered nulls plus two study nulls). A reclaim-specific test was not run; it is a cross with persistence and inherits the null on stretch and side.
- **Existing evidence:** [E10-Q2]; [atlas-10 R6-T4]; [study: classic_levels T7].
- **APEX recommendation:** d_t **INCLUDE-OPTIONAL** (display/Debug; zero weight). z, slope, cross, reclaim: **EXCLUDE** as features (redundant or null). Redundancy: a member of `10`'s trend cluster T on fine charts and S on coarse charts; never added to it.
- **Sources:** E10 `q2_vwap_deviation.txt`; atlas-10; study classic_levels.

### 3.12 Volume-at-price from lower-timeframe data: construction, rows, coverage and fidelity
- **Classification:** E (construction); the fidelity of OHLCV approximations is measured (A, moderate). Evidence level L2, labelled **estimate**.
- **Definition:** The distribution of traded volume over price rows within a window (session, rolling composite, fixed or visible range), approximated from bars because Pine has no trade-by-price data outside the Premium-only footprint (`02` §3.13).
- **Market mechanism:** Where volume traded is where participants transacted. It is not where orders rest (`02` §3.5): traded volume is not resting depth.
- **Mathematical implementation:**
  - **Source bars:** 1-minute intrabars from `request.security_lower_tf(syminfo.tickerid, "1", [high, low, volume])` on charts ≤ 15m; 5-minute intrabars on charts up to 1H; 15-minute above. TradingView's own volume profiles are also built from lower-timeframe bars [study: amt_profile §1.3].
  - **Rows:** ρ = k·tick. Compute at fine rows (k = max(1, round(range_est / (200·tick)))), then rebin to about 48-100 display rows. Rebinning a fine 1-minute profile to 48 rows costs almost nothing: VA Jaccard 0.96, POC error 6 ticks median [atlas-07 R3b-T1, U1r48]. Row keys r = floor(price / ρ), stored in a `map<int, float>` so a developing session can extend its range without re-basing (≤ 50,000 pairs [docs: writing_scripts/limitations.md 367]). For a fixed window, a contiguous array with a difference-array update is cheaper.
  - **Allocation (uniform, the best measured proxy; see the circularity note below [R10]):** for intrabar j with rows r_lo = floor(L_j/ρ) … r_hi = floor(H_j/ρ), add V_j / (r_hi − r_lo + 1) to each row. Difference-array form: D[r_lo] += w; D[r_hi + 1] −= w; prefix-sum once per profile read. **Do not** allocate at the close or at hlc3. With 1-minute bars at 4-tick NQ rows, close-only and hlc3-point allocation give VA Jaccard 0.74 vs 0.97 for uniform 5-minute bars [E10-X1]. [R10, 2026-12-03] That NQ comparison is partly circular: its reference is itself a 1-minute *uniform* profile, so any other allocation of the same 1-minute bars is scored against uniform by construction (at 20-tick rows close-only scores 0.935). The non-circular evidence is `07`'s 1-second references, where most bars span 0-1 tick: POC within 2 ticks for 1-minute close-only vs 1-minute uniform 0.41 vs 0.82 on 6E (17 sessions) and 0.52 vs 0.83 on 6B (23 sessions) [atlas-07 R3b-T1]. Uniform is therefore supported, but on small samples. The v2 60/40 range/body split has no measured advantage (60-minute 60/40: POC within 1 row 37.5% but p90 error 0.254 ATR_D vs 0.160 for 60-minute uniform [E10-X1]).
  - **Coverage:** cov = (number of intrabars received in the window) / (expected count). Below 0.9 the profile is labelled "partial"; below 0.5 it is `n/a`. Older chart bars beyond the intrabar budget get empty arrays (§5), and the profile must say so rather than silently shrink.
    - **[R10] Pass `calc_bars_count` explicitly.** Without it, "the number of requested bars is the same as the number of chart bars available for the symbol and timeframe" [docs: writing_scripts/limitations.md 269]. That gives 5K-40K intrabars (the minimum chart-bar counts by plan [docs: writing_scripts/limitations.md 412-420]), not the 100K budget of §5. At 1-minute intrabars on CME that is 3.6-29 trading days instead of 72 [R10 recomputed, `out_r10_checks.txt` E]. The older docs mirror differs (see `02` R10 review), so Phase 5 must test which default applies.
  - **Timing:** a completed session profile is known at the session's last bar. A developing profile is known at each bar and is provisional. A rolling composite is rebuilt on each new source bar or session [atlas-07]. Visible-range profiles are display-only (`chart.left_visible_bar_time`): scripts using it "automatically re-execute when its value updates", for example when the user scrolls, and alerts keep the value from the moment of creation, "which may lead to repainting" [docs: reference/chart.md 79-90; R10 re-opened].
  - **No-volume symbols:** time-at-price fallback (§3.23).
- **Required data:** intrabar OHLCV with real volume.
- **Pine v6 availability:** one `request.security_lower_tf` call (shared with the `02` delta block if both are on); a map or array; O(rows per intrabar) per bar plus O(rows) per read, within the 500 ms per-bar loop limit [docs: writing_scripts/limitations.md 29]. Feasible.
- **Proxy limitations (measured fidelity):**

  | Source → reference | POC within 1 row | POC error median / p90 (ATR_D) | VA Jaccard median | n |
  |---|---|---|---|---|
  | NQ RTH, 20-tick rows, 5-min uniform → 1-min uniform | 75.9% | 0.013 / 0.055 | 0.969 | 733 sessions |
  | 15-min uniform | 52.3% | 0.023 / 0.122 | 0.933 | 733 |
  | 30-min uniform | 35.6% | 0.038 / 0.123 | 0.909 | 733 |
  | 60-min uniform | 20.9% | 0.049 / 0.160 | 0.875 | 733 |
  | 60-min, v2-style 60/40 | 37.5% | 0.041 / 0.254 | 0.833 | 733 |
  | NQ RTH, 4-tick rows, 5-min uniform | 31.4% | 0.011 / 0.067 | 0.969 | 733 |
  | 4-tick rows, 60-min uniform | 4.6% | 0.051 / 0.163 | 0.877 | 733 |
  | 4-tick rows, 1-min close-only | 14.3% | 0.046 / 0.388 | 0.741 | 733 |
  | 6E ETH, 4-tick rows, 1-min uniform → 1-second bars | 95.7% | 0.000 / 0.029 | 1.000 | 23 |
  | 6E 5-min uniform | 82.6% | 0.000 / 0.053 | 0.941 | 23 |
  | 6E 60-min uniform | 30.4% | 0.045 / 0.104 | 0.909 | 23 |

  Source: [E10-X1] (exploratory; NQ reference = 1-minute bars, so errors are aggregation loss only, not error versus true trades; 6E reference = 1-second bars, 82% of them single-price). `07` reports the same pattern in ticks: 5-min POC error 12 ticks median, p90 99; 60-min 67 / 244 ticks [atlas-07 R3b-T1].
  - **Reading:** the **value area is robust** to bar resolution (Jaccard ≥ 0.87 even from 60-minute bars). The **POC is fragile**, because it is an argmax over a flat-topped distribution. Finer rows magnify POC error without changing the VA.
  - Allocation cannot know whether a bar's volume traded at its high or its low. Back-adjusted continuous futures shift past price levels at rolls.
- **Useful when:** session context, value-area display, LVN detection with honest semantics (`07` AMT-4), ledger bits.
- **Fails when:**
  - tick-precise levels are taken from coarse bars;
  - a profile is built on a no-volume feed without saying so;
  - a window spans an unadjusted roll;
  - a traded-volume node is called a "wall" or "resting liquidity".
- **Validation experiment:** VX-08-3 (§8) (Pine-Python parity) = `07` AMT-X4; `07` AMT-X4b (production-proxy fidelity on more instruments).
- **Existing evidence:** [E10-X1]; [atlas-07 R3b-T1]; [study: amt_profile §1.3, G1].
- **APEX recommendation:** **INCLUDE-CORE** as the profile engine (M10 compute → M11 consume): ≤ 5-minute intrabars on charts up to 1H, uniform allocation at fine rows, coverage flag, "est." label. **No** fixed score weight. [R10] Above 1H the source-bar rule above switches to 15-minute intrabars for history depth; the POC band then widens to the 15-30-minute value (§3.13), and the readout must name the intrabar resolution. Redundancy: VWAP and σ_u are the first two moments of the same distribution (§3.8). Never count VA and VWAP bands as separate confluence.
- **Sources:** E10 `x1_profile_fidelity.txt`; atlas-07; study amt_profile; [docs: writing_scripts/limitations.md 29, 261-271, 367; reference/request.md 284-310].

### 3.13 POC estimate (shown as a band)
- **Classification:** C as a magnet or target (moderate evidence of no edge); E as a descriptive statistic. L2 (est.).
- **Definition:** The row with the largest estimated volume in a completed or developing profile.
- **Market mechanism (claimed):** The price of greatest agreement; returns in balance.
- **Mathematical implementation:**
  - POC = argmax_r P(r). Ties go to the row nearest the profile midpoint (the CQG rule adopted in `07`).
  - **Display as a band**, not a line: POC ± e, where e is the q90 POC error for the intrabar resolution actually used. From [E10-X1] on NQ: 0.06·ATR_D (≤ 5-minute intrabars), 0.12·ATR_D (15-30 minutes), 0.16·ATR_D (60 minutes). On 6E the corresponding values are 0.03 / 0.05 / 0.07 / 0.10 for 1/5/15/60 minutes, but n = 23 sessions only.
  - Developing POC: provisional each bar. Completed: at the session end.
- **Required data:** §3.12.
- **Pine v6 availability:** one argmax per read. Feasible.
- **Proxy limitations:** as §3.12. Naked status flips on near-misses.
- **Useful when:** display "POC 18,412 ± 25 (est.)".
- **Fails when:** used as a level source or magnet:
  - naked RTH POCs (NQ, 735 sessions) were touched during later RTH sessions at 0.179 vs a distance- and volatility-matched baseline 0.185, excess −0.6 pp [−4.5, +3.1] (OOS n 330); IS −0.9 [−4.2, +2.5]; **FAIL** [E10-Q3 H3.1];
  - the study's CME, BTC and QQQ/SPY tests agree [study: amt_profile §0.1, B5; atlas-07].
- **Validation experiment:** done (E10 H3.1). AMT-X5 (`07`) covers POC_IN as a ledger bit.
- **Existing evidence:** [E10-Q3]; [study: amt_profile].
- **APEX recommendation:** **INCLUDE-OPTIONAL** (display band, off by default). **EXCLUDE** naked POCs as a level family. Redundancy: VWAP in balanced sessions; the largest HVN.
- **Sources:** E10 `q3_profiles.txt`, `x1_profile_fidelity.txt`; atlas-07.

### 3.14 Value-area estimate
- **Classification:** D as context; C as targets; moderate evidence of no level edge. L2 (est.).
- **Definition:** The contiguous band around the POC holding VA% (default 70) of the profile volume.
- **Market mechanism (claimed):** The range of accepted prices.
- **Mathematical implementation:** Start at the POC row. Repeatedly add the larger of the two adjacent rows (one-row variant; ties go to the upper row as in `07`) until the cumulative volume ≥ VA%·total. ≤ rows iterations, once per read. VAH/VAL = outer edges. Developing VA provisional; completed at session end.
- **Required data:** §3.12.
- **Pine v6 availability:** a `while` loop ≤ rows iterations per read. Feasible.
- **Proxy limitations:** robust to bar resolution (Jaccard 0.97 from 5-minute, 0.88 from 60-minute bars vs a 1-minute reference [E10-X1]). Sensitive to platform conventions: 70% vs 80% and the tie rule move the VAH on 20-65% of sessions [study: amt_profile §1.2].
- **Useful when:** AUCTION context in `07` (IN_VALUE, NEAR_EDGE bits); display.
- **Fails when:** VA edges are used as targets. In NQ 1-minute RTH profiles, VAH OOS −2.7 pp [−6.1, +0.7] (n 398), VAL +1.6 [−2.1, +5.5] (n 501), both vs the matched baseline [E10-Q3]. The study's tests agree [atlas-07].
- **Validation experiment:** `07` AMT-X5.
- **Existing evidence:** [E10-Q3, X1]; [study: amt_profile].
- **APEX recommendation:** **INCLUDE-OPTIONAL** (display; ledger bits owned by `07`). Redundancy: the VWAP σ_u bands describe the same distribution (§3.8); VAH, VAL and POC are one statistic, not three confluences.
- **Sources:** E10 `q3_profiles.txt`; atlas-07; study amt_profile.

### 3.15 Volume behaviour around breakouts (trade-through and close beyond a liquidity level)
- **Classification:** C; none (0 of 2 pre-registered primary cells passed; replications mixed; the 21-instrument hold-out FAILED [E10-F5, R10]).
- **Definition:** The volume of the first bar that trades through a liquidity level and *closes beyond* it (HOLD, acceptance). The claim under test: high-volume breakouts follow through more.
- **Market mechanism (claimed and documented):**
  - Claimed: participation behind the move confirms it.
  - Documented, but descriptive only:
    - volume spikes when price crosses a 52-week extreme and stays elevated for weeks (Huddart, Lang & Yetman 2009) [study: academic_sr S13];
    - pattern statistics say heavy breakout volume helps in 79% (up) / 67% (down) of pattern types, but "after a high volume breakout, performance doesn't improve much but failures triple", with no baseline [study-verified: wyckoff_sd W5, Bulkowski].
  - Volume at a crossing is a *consequence* of triggered stops and new orders (`02` §3.15). Whether it predicts what follows is an empirical question.
- **Mathematical implementation (as tested, [E10 A3]):**
  - Levels: prior-session high/low and the most recent confirmed p = 5 swing not yet traded through.
  - Event: the first bar t whose high strictly exceeds a buy-side level P (mirror for sell-side); HOLD if C_t > P.
  - Outcome: a race from t+1 over H = 24 bars between U = P + 1·A_{t−1} (continuation) and D = P − 1·A_{t−1}.
  - Continuation excess e = 1[U first] − g, with g = (C_t − D)/(U − D) the driftless geometry.
  - Volume classes: RVOL (E10's mean baseline) ≥ 1.5 vs < 0.8; VPCT ≥ 0.8 vs ≤ 0.4.
  - The statistic is the high-minus-low difference stratified by range/ATR terciles, because volume is collinear with range.
  - Known at the close of t.
  - APEX ledger cell (proposed): `BRK_VOL` ∈ {high, mid, low} by median-baseline RVOL, with the same outcome, per chart. [R10] The 1.75 / 0.93 cut-offs are an NQ 5m default only. They do not transfer [E10-F4d], so the cell uses per-instrument cut-offs at the quantiles of the chart's own RVOL history that give the intended class shares (§3.2).
- **Required data:** OHLCV with real volume; M04/M06 events.
- **Pine v6 availability:** O(1) at event bars. Feasible.
- **Proxy limitations:** RVOL depends on the feed (§3.1, §3.17, §3.18). corr(log RVOL, range/ATR) = 0.33, so range must be controlled.
- **Useful when:** a neutral descriptive tooltip ("Breakout bar: 2.1× usual volume for 10:30 (no measured follow-through edge)"); a per-chart ledger cell.
- **Fails when:** used as a breakout filter or score weight.
  - E10 primary (NQ 5m, 2022-12 → 2025-12, OOS from 2024-07-01):
    - Base rate, OOS HOLD (n 2,869): P(continuation first) 0.674 vs geometry 0.673, e = +0.1 pp [−1.5, +1.7]. Closing beyond the level carries no information beyond where the close sits.
    - H1.1 (RVOL): +1.7 pp [−3.7, +7.3] (n 1,049 / 438), Holm p 1.000, IS −0.2: **FAIL**.
    - H1.3 (VPCT): +4.2 pp [−0.6, +8.8] (n 1,311 / 638), Holm p 0.252, IS −0.6: **FAIL** [E10-Q1].
  - Replications (BH over 48 cells): C1 5m (2026-01 → 04) HOLD-RVOL NQ +18.2 [+3.3, +31.1] (BH p 0.204), RTY +16.4 [+7.3, +25.2] (BH p 0.024, the only HOLD cell surviving BH apart from a 10-event 1h artefact), ES +8.4, CL +3.0, YM −11.5 (n 71-149 per group). 1h cells have 8-43 events per group. Sign agreement with the hypothesis: HOLD-RVOL 7 of 12, HOLD-VPCT 5 of 12 [E10-Q1]. A later-period NQ/RTY effect is possible but not established.
  - **[E10-F5, R10] Instrument hold-out (VX-08-5 as pre-registered in E10 E5):** 21 CME instruments never used in Q1 (FX, rates, grains, energy, metals; 5m, 2026-01 → 04-15; 9,705 resolved events). HF3, HOLD, high − low median-baseline RVOL (≥ 1.75 vs < 0.93), range-stratified: **+4.2 pp [−0.4, +8.6]**, Holm p 0.228, sign agreement 16 of 21 instruments: **FAIL**.
    - Breakout volume has now leaned positive in Q1 OOS, C1 NQ/RTY/ES and this hold-out, but not in C1 YM or the NQ IS block. It has never passed a confirmatory test.
    - On these 21 instruments the HOLD base rate itself is **−4.8 pp [−6.2, −3.5]** (n 4,748): pooled, closes beyond the level were reversed more often than geometry implies, unlike NQ (+0.1). Not split by asset class.
    - This is an instrument hold-out over the same calendar period as C1, not a time hold-out. The time hold-out (data after 2026-04-15) remains the only open test.
  - Daily and EURUSD 1H swept pools that closed beyond: vr < 0.8 / 0.8-1.5 / > 1.5 continuation edge −0.024 / +0.008 / +0.013 (n 55 / 694 / 272) [study: wyckoff_sd §2.6].
  - Fourteen intraday OHLCV signal families on MNQ 5m 2021-2025, including volume rules: gross content 0.07-1.50 points vs a 2-point friction floor; none passes walk-forward [study: skeptic C21, Mesfin 2026].
- **Validation experiment:** VX-08-5 (§8). The instrument hold-out was run and FAILED [E10-F5]; the true time hold-out on index futures after 2026-04-15 stays open.
- **Existing evidence:** as above.
- **APEX recommendation:** **RESEARCH-ONLY** (ledger cell `BRK_VOL`, M21, a "ledger curiosity" in E10's words); optional neutral tooltip. No score, filter or alert gate. Redundancy: conditions the sweep class (`03` F19); not a separate class; overlaps range/ATR.
- **Sources:** E10 `q1_volume_events.txt`, `q1_groupmeans.txt`, `e5_fresh_instruments.txt`; study academic_sr, wyckoff_sd, skeptic.

### 3.16 Volume behaviour around sweeps (trade-through and close back inside), effort vs result, climaxes
- **Classification:** C; none. [R10: was "weak at best, and clock-confounded". The one passing NQ cell is clock-confounded and failed the 21-instrument hold-out (E10-F5).]
- **Definition:** The volume of a REJECT bar, one that trades through a level and closes back inside. Claims tested:
  - "stopping volume": high-volume rejections reverse more;
  - "effort without result": heavy volume and little progress means absorption and reversal;
  - "low-volume test / no supply": a quiet poke is a test that holds.
- **Market mechanism:**
  - The claims are footprint vocabulary without bar-level validation (`02` §3.11).
  - A plausible alternative: a thin poke triggers few of the stops beyond the level, so residual liquidity remains and the level is re-taken soon. 60.8% of rejected-sweep wicks are re-taken within 5 bars [study: orderflow_micro §1.7].
- **Mathematical implementation:** as §3.15 with REJECT events (C_t ≤ P). Same classes and outcome. Positive e = the level is re-broken (continuation through it). The proposed ledger cell `SWP_VOL` (clock-adjusted RVOL class, **stratified by clock bucket**: Asia 18-03, London 03-09:30, RTH open 09:30-11, mid 11-14, late 14-16, post 16-17 ET for CME; UTC thirds for crypto) was **dropped** under VX-08-1's pre-registered fail action after the E10-F5 hold-out [R10].
- **Required data:** as §3.15.
- **Pine v6 availability:** feasible.
- **Proxy limitations:** as §3.15. VPCT is mostly a clock variable on intraday charts (§3.4).
- **Useful when:** offline research only (the ledger cell is dropped) [R10].
- **Fails when:** used as a reversal signal.
  - E10 primary (NQ 5m OOS):
    - Base rate, REJECT (n 2,829): P(continuation first) 0.345 vs geometry 0.340, e = +0.5 [−1.3, +2.3].
    - H1.2 (RVOL ≥ 1.5 vs < 0.8): −1.3 pp [−6.6, +4.4] (n 727 / 732), IS −2.4: **FAIL**.
    - H1.4 (VPCT ≥ 0.8 vs ≤ 0.4): **−6.3 pp [−11.2, −1.7]** (n 1,136 / 748), Holm p 0.020, IS −2.1 [−6.6, +2.8]: **PASS** under the pre-registered rule. The difference comes from the *low* side: low-VPCT rejections e = +4.2 [+0.8, +8.0] (n 748, re-broken more than geometry), high-VPCT −1.9 [−4.5, +0.5]. The low clock-adjusted RVOL group is +1.9 [−1.3, +5.6] (n 732) [E10-Q1].
    - Replications: sign agreement 8 of 12, no REJECT cell significant after BH [E10-Q1].
    - [E10-F1, R10] Holm over all 9 primary hypotheses of E10 section A: H1.4 adjusted p **0.045**. It survives, just.
  - **Clock confound [E10-X2, exploratory, post-hoc].**
    - 91.0% of low-VPCT REJECT events fall in Asia hours (base 40.1%); high-VPCT ones fall mostly in London (52.8%).
    - Stratified by clock bucket, the OOS difference is −7.0 pp [−14.7, +1.0]; by clock × range −7.2 [−15.7, +1.3]; IS −2.1 and +1.1.
    - Within Asia, low-VPCT e +4.8 (n 681) vs high-VPCT −2.5 (n 126).
    - The direction survives inside Asia, but it cannot be separated from a time-of-day effect with this sample, and the clock-adjusted RVOL version failed.
  - **[E10-F5, R10] Instrument hold-out: all FAIL** (21 new CME instruments, 5m, 2026-01 → 04-15; REJECT n 4,957; Holm over 3):
    - HF1 (VX-08-1), low − high median-baseline RVOL, clock × range strata: +1.7 pp [−3.2, +6.6], Holm p 1.00, sign agreement 13 of 21.
    - HF2 (H1.4 replication), high − low VPCT, range strata: **−1.4 pp [−6.0, +3.2]**, Holm p 1.00, 14 of 21. With clock × range strata −1.9 [−7.8, +3.9].
    - 67.1% of low-VPCT rejections fall in Asia hours (NQ: 91%).
    - Decision (pre-registered fail action): the sweep-volume cell is dropped.
  - Effort vs result at swept pools (daily and EURUSD 1H with volume): REJECT continuation edge by vr < 0.8 / 0.8-1.5 / > 1.5: −0.010 / +0.047 / +0.033 (n 60 / 520 / 222) [study: wyckoff_sd §2.6].
  - Price-only climaxes on CME 5m (selling climax → 50% retrace before the low is retaken): by vr ≥ 2.5 / 1-2.5 / < 1: +0.048 ± 0.026 (n 239) / +0.074 ± 0.042 (98) / +0.197 ± 0.082 (22). Time-of-day-normalised high / mid / low: +0.076 ± 0.031 / +0.074 ± 0.042 / +0.055 ± 0.073. "High effort does not strengthen the reversal" [study: wyckoff_sd §2.7c].
  - True aggressor delta at BTC 1H rejections: "absorption" (delta into the pool) on 68.6% of REJECT bars; the clearly absorbed subset leans continuation (+4.7 ± 2.2 pp at 30 bars) [study: orderflow_micro B3].
  - Literature, all daily or weekly:
    - daily autocorrelation declines with volume (Campbell, Grossman & Wang 1993) [study-verified];
    - the direction of volume conditioning of weekly reversals conflicts between Conrad, Hameed & Niden (1994) and Cooper (1999) [study-verified, abstracts].
    - At minutes: negative drift bursts revert most when volume is high, and "these effects are not present in positive drift bursts" (Christensen, Oomen & Renò) [study-verified: wyckoff_sd W8].
  - Selection artefact: volume and volatility peaks at trend extremes reproduce in a random walk once extremes are chosen after the fact [study: price_action L19, Filimonov & Sornette 2011].
- **Validation experiment:** VX-08-1 (§8), the confirmatory clock-adjusted test: run as an instrument hold-out (E10 E5 HF1), FAIL. A time hold-out was not run; it could only reopen the question, since the cell is dropped.
- **Existing evidence:** as above.
- **APEX recommendation:** **EXCLUDE** [R10: was RESEARCH-ONLY with a `SWP_VOL` ledger cell; changed to follow the pre-registered fail action, E10 C1 and G3]. **Never** a reversal weight. No "stopping volume", "absorption" or "no supply" label (`02` §5.1). Rejection-bar RVOL may still be logged as a raw covariate in the ledger's research export, never as a class or cell. Redundancy: overlaps the REJECT class itself and the post-sweep volatility burst (`02` §3.15).
- **Sources:** E10 `q1_volume_events.txt`, `q1_groupmeans.txt`, `x2_rvol_variants.txt`, `e1_holm9.txt`, `e5_fresh_instruments.txt`; study wyckoff_sd, orderflow_micro, price_action.

### 3.17 FX and CFD tick volume, and trade intensity
- **Classification:** E (definition); A, moderate, as a proxy for activity.
- **Definition:**
  - Tick volume: the number of price updates the broker's feed produced in the bar. A 1-lot update counts the same as a 500-lot update.
  - Trade intensity: trades per unit time.
  - Some FX aggregators supply their own traded volume instead [atlas-01; which feeds is unverified].
- **Market mechanism:** Spot FX has no consolidated tape, so a broker can only count its own updates. More participants means more updates, so tick counts track activity but not quantity.
- **Mathematical implementation:**
  - Trust class PROXY (wV = 0.4) when `syminfo.volumetype == "tick"` or `syminfo.type == "forex"`, or for a broker CFD identified by the rules of §3.1. [R10] There is no `syminfo.type` value "cfd" [docs: reference/syminfo.md 829-833], so a CFD cannot be recognised by type; it arrives as "index", "commodity", "spot" or similar [unverified per symbol].
  - Allowed: clock-slot RVOL and THIN at ≥ 1H; the clock profile at any TF (seasonality); a tick-weighted profile labelled "tick-weighted profile (est.)", or the TPO fallback (§3.23) by user choice.
  - Not allowed: RVOL classes on < 1H bars, delta proxies (`02` §3.8 shows `n/a · tick volume`), VWAP labelled as volume-weighted (label "tick-weighted VWAP").
  - Known at t.
- **Required data:** `volume`, `syminfo.volumetype`, `syminfo.type`.
- **Pine v6 availability:** feasible.
- **Proxy limitations (measured):** E10's "tick" is a second whose close changed, from CME 1-second bars. That is an analogue of broker tick volume, not the same thing.
  - Pre-stated substitute rule: Spearman(RVOL) ≥ 0.8 and κ(RVOL ≥ 1.5) ≥ 0.6.
  - At 5m, tick count fails on 6 of 6 symbols (Spearman 0.60-0.89, κ 0.38-0.59). Active seconds pass on 2 of 6 (M6E, M6B).
  - At 1h, tick count passes on 3 of 6: 6B (0.890 / 0.602), M6E (0.922 / 0.786), M6B (0.906 / 0.772). 6E fails narrowly (0.906 / 0.593); MBT (n 32) and MET (n 96) fail. corr(log) is 0.76-0.97 throughout [E10-Q5a].
  - [R10] Sample sizes are small: 1h results rest on 27-29 sessions per symbol (n 292-411 hours) for the four FX contracts, 13 sessions (MBT) and 15 (MET), all from one 2026 spring window [`q5_volume_quality.txt` rows re-read]. The 1h "pass" sits at the threshold (6B κ 0.602 vs 0.6). Treat the ≥ 1H allowance as provisional until VX-08-6.
  - The clock profile transfers well: mean log volume by hour, EURUSD spot broker tick volume (2017-18) vs 6E real volume (2026): Pearson 0.945 (UTC hour), the same peak (14 UTC) and trough (04 UTC) [E10-Q5c].
  - Thin sessions are overstated: on 6E the Asia session carries 15.6% of price changes but 10.6% of contracts; median contracts per price change 15.4 on 6E vs 4.4 on MBT [atlas-01 R4a-T6].
- **Useful when:** seasonality, coarse thinness, a session-activity readout on FX.
- **Fails when:** bar-level volume classes on ≤ 15m FX charts; any "order flow" reading.
- **Validation experiment:** VX-08-6 (§8): true broker tick volume vs 6E futures volume for the same weeks.
- **Existing evidence:** [E10-Q5a, Q5c]; [atlas-01 R4a-T6].
- **APEX recommendation:** **INCLUDE-CORE** as the PROXY trust class and its restrictions (M01, M10). RVOL classes on FX: **INCLUDE-OPTIONAL** at ≥ 1H only. Trade intensity as a separate feature: **EXCLUDE** (no true trade-count series in Pine; `02` §3.17).
- **Sources:** E10 `q5_volume_quality.txt`; atlas-01; [docs: reference/syminfo.md 837-847].

### 3.18 Crypto exchange-specific volume (single venue, base vs quote units)
- **Classification:** E (definition); A, moderate (measured cross-venue disagreement).
- **Definition:** `volume` on a crypto symbol is one venue's matched quantity, in base units (coins) or quote units (USDT, USD). `syminfo.volumetype` reports which, on the symbols where the feed supplies it [docs: reference/syminfo.md 837-847]. Spot and perpetual markets on the same venue are separate symbols.
- **Market mechanism:**
  - Crypto trading is fragmented across venues with different fee schedules, participants and incentives.
  - Price formation happens mainly on centralised exchanges [paper-index: Hansen, Kim & Kimbrough 2021].
  - Self-trading (wash) shares on unregulated crypto venues have been estimated at 25-70% (Cong et al. 2023, cited in the abstract of Dubach 2026, arXiv 2604.24366 [paper-index for the citing abstract; Cong et al. unverified]).
  - Venue-specific wicks occur in cascades: in the 2025-10-10/11 liquidations, USDe printed $0.65 on one venue while staying near $0.99 on-chain [study: asset_specific §1.12, weak-moderate].
- **Mathematical implementation:**
  - Trust class PARTIAL (wV = 0.6). The label always names the venue and the units ("Volume: Binance spot only, BTC").
  - RVOL, profile and VWAP are computed on the chart venue.
  - Optional reference venue (RESEARCH-ONLY): `request.security("<VENUE>:<PAIR>", "", volume)` for up to 2 more venues, summed in **base units**. Cost: one request per venue (of 40 unique `request.*` calls, 64 on Ultimate [docs: writing_scripts/limitations.md 206]).
  - **[R10] Quote → base conversion.** The draft said quote-unit volumes are converted "with the `currency` argument or `request.currency_rate`". That is wrong. `request.currency_rate` "provides a daily rate" between two currencies [docs: reference/request.md 7-17], and the `currency` argument converts "values expressed in currency units (e.g., `open`, `high`, `low`, `close`)" [docs: reference/request.md 218, 298]. Neither turns USDT into BTC. Base volume = quote volume / price, and the right price is the bar's own VWAP, which a bar does not carry.
    - Dividing by hlc3 is a good approximation. On Binance BTCUSDC 1h (n = 16,560 bars, 2024-01 → 2025-11), quote / hlc3 recovers base volume with median |error| 0.038% and p99 0.37% (max 1.75%); quote / close is worse (median 0.12%, p99 0.93%) [`out_r10b_checks.txt` A; exploratory]. The error is bounded by the bar's range: median (H − L)/L is 0.55%.
    - A currency conversion (USDT → USD) is needed in addition only when venues quote in different currencies.
  - Long-window comparisons (years) must use base units. Quote volume rises with price; the 20-session RVOL baseline is barely affected. [R10 checked: on the same BTC 1h file, 20-day same-hour RVOL in quote vs base units has Spearman 0.9955 and median ratio 1.004 (p1-p99 0.87-1.26).]
- **Required data:** venue symbols.
- **Pine v6 availability:** feasible; composite costs requests.
- **Proxy limitations (measured):** Between a BTC 1H file of unknown venue and Binance BTCUSDC over 8,929 overlapping hours (2024-01-01 → 2025-01-07), prices agree (median close ratio 1.000007), but volume does not:
  - corr(log V) 0.593, Spearman(RVOL) 0.666, κ(RVOL ≥ 1.5) 0.472, which fails the substitute rule;
  - at 684 E10 event bars the RVOL class (low/mid/high) differs between the two sources 38.5% of the time; high↔low flips 4.4% [E10-Q5b].
  - Within one venue, trade count and volume agree: Binance trades vs volume Spearman 0.845, κ 0.665 [E10-Q5a].
  - The weekend volume share fell from 28% (2019) to 13-16% (2024), and US hours took 46% of 2024 volume [study-verified: asset_specific F3, F4].
- **Useful when:** within-venue RVOL and profiles, clearly labelled.
- **Fails when:** one venue's volume is read as "market volume"; a single-venue wick is read as market-wide liquidity being taken.
- **Validation experiment:** VX-08-7 (§8): a 3-venue composite vs single venue for ledger-cell classes.
- **Existing evidence:** [E10-Q5a, Q5b]; [study: asset_specific]; Hansen et al. 2021 [paper-index].
- **APEX recommendation:** venue and unit labelling plus PARTIAL trust **INCLUDE-CORE** (M01, M25). Multi-venue composite **RESEARCH-ONLY**.
- **Sources:** E10 `q5_volume_quality.txt`; Hansen, Kim & Kimbrough arXiv 2109.12142; Dubach arXiv 2604.24366 [paper-index]; study asset_specific.

### 3.19 Equities and ETFs: venue scope, auctions and extended hours
- **Classification:** E; strong (auctions exist); feed scope unverified.
- **Definition:** US stock and ETF volume can be consolidated across venues or come from one venue, with or without pre- and post-market prints. TradingView's definition for each feed was **not verified** in this project.
- **Market mechanism:** Listing exchanges open and close with single-price auctions. Closing-auction volume has been estimated at about 9-12% of consolidated volume [atlas-01, search summary, not opened: **unverified**, R10]. Extended hours are thin. 24-hour (overnight venue) prints exist on supported stocks [study: asset_specific §1.1].
- **Mathematical implementation:**
  - Slot RVOL (§3.2) absorbs the auction spike, because the first and last RTH bars are compared only with themselves.
  - Flag those bars with `session.isfirstbar_regular` / `session.islastbar_regular` [atlas-01; docs: concepts/sessions.md] for the Debug panel.
  - RTH VWAP excludes extended-hours bars by default (§3.7).
  - Profiles: RTH session by default.
- **Required data:** intraday stock data with session information.
- **Pine v6 availability:** feasible.
- **Proxy limitations:**
  - ETF volume is secondary-market volume, not basket volume [unverified: creation and redemption are off-exchange].
  - Off-exchange share unknown.
  - 4H stock bars are uneven (4 h + 2.5 h) [study: asset_specific §1.11].
- **Useful when:** stock/ETF charts.
- **Fails when:** raw-volume features are used without slots (the closing bar always looks like a spike).
- **Validation experiment:** VX-08-10 (§8): NOT RUN, no intraday equity data in the project.
- **Existing evidence:** atlas-01 (auctions); no local tests.
- **APEX recommendation:** slot handling **INCLUDE-CORE** (already part of §3.2); auction-bar flags **INCLUDE-OPTIONAL**. All equity-specific claims remain theoretical until data is obtained.
- **Sources:** atlas-01; study asset_specific.

### 3.20 Continuous-futures volume around rolls
- **Classification:** E (the switch mechanics); the size of the volume effect is measured on one vendor's rolls only (A, weak) [R10, 2026-12-03].
- **Definition:** A continuous symbol (ES1!) shows one contract at a time. TradingView switches contracts at a session boundary using a volume-driven rule [study: asset_specific §1.4, TradingView support via search summary]. Back-adjustment is off by default [study: asset_specific §1.10].
- **Market mechanism:** In the days before the switch, liquidity migrates to the next contract while the chart still shows the old one, so the chart's volume can fall even though the market's volume does not. How much depends on how early the switch rule moves; a rule that switches *too early* shows the reverse: a new contract with almost no volume (below).
- **Mathematical implementation:**
  - **Switch detection [R10, 2026-12-03, corrected].** The draft said "detect the switch by a change of `syminfo.current_contract`". That cannot work: `syminfo.current_contract` is a `simple string` [docs: reference/syminfo.md 29-33], fixed for the whole chart, so it only says *whether* the symbol is continuous (it is `na` otherwise), not *when* historical switches happened [E10-F4c makes the same point]. The documented route is `asset_specific` ASSET-4: one `request.security` on `ticker.modify(syminfo.tickerid, backadjustment = backadjustment.on)` [docs: reference/ticker.md 135-144]; the difference close − close_backadjusted steps by the roll gap on the switch bar. That sketch has not been compiled or parity-tested [unverified].
  - **Window [R10, 2026-12-03, changed after E10-F4c].** Exclude the switch session and the 2 sessions after it from the slot baseline (§3.2), and add the note "roll week" to RVOL there. Do **not** exclude the sessions before the switch: on the vendor's 16 switches their median RVOL was 0.986, inside the 0.9-1.1 band where VX-08-11's own rule drops the exclusion. The draft's ±2-session window is replaced.
  - Multi-session VWAP and composite profiles spanning the switch are flagged "spans roll" (unadjusted prices mix two contracts).
  - Interleaved contract data (§3.1) is a different failure. A switch rule that moves to an illiquid contract is caught by COLLAPSE (§3.1).
- **Required data:** the back-adjusted request (one `request.*` call), `syminfo.current_contract` (to know the symbol is continuous).
- **Pine v6 availability:** feasible (one request, per ASSET-4); compile test pending.
- **Proxy limitations:**
  - A live roll shows no step until the chart reloads [study: asset_specific §1.10], so the live switch session is not excluded in real time.
  - The measured sizes come from one data vendor's roll timing; TradingView's own rule was not tested [E10-F4c].
- **Useful when:** quarterly equity-index rolls, monthly energy rolls.
- **Fails when:** ignored. A 20-session baseline that contains post-switch sessions underestimates normal volume for its slots; a too-early switch can leave the chart on a contract with < 1% of normal volume for days.
- **Validation experiment:** VX-08-11 (§8), run as E10 E4c on vendor 1H data [R10, 2026-12-03]:
  - 16 switches (ES, NQ, YM, RTY; 2025-06 → 2026-03), median-baseline RVOL. Pooled PRE (2 sessions before) **0.986**; pooled POST (switch session + 2) **0.698**; all other bars 1.02.
  - The pooled figures mix two regimes [`out_r10b_checks.txt` F; recomputed in `out_r10c_worked_examples.txt` 7]. Dec/Mar switches: PRE median 1.051 (0.975-1.257), POST 0.800 (0.666-1.064), n 8 each. The Jun/Sep 2025 switches were early (the series sat on a contract that was not yet liquid): POST median 0.005 (0.003-0.008 except ES June, 2.98, where ES had already switched on 2025-05-22 and liquidity was returning against a collapsed baseline).
  - Open: the same test on TradingView's continuous contracts, and on CL's monthly rolls.
- **Existing evidence:** [E10-F4c, E10-X3]; E10 used roll guards on C1/C2 [E10 A1].
- **APEX recommendation:** **INCLUDE-CORE** (M12 → M10): post-switch exclusion via the ASSET-4 detector, COLLAPSE as the backstop, "spans roll" flags.
- **Sources:** study asset_specific (§1.4, §1.10, ASSET-4); atlas-01 "Continuous-contract roll handler"; E10 `out/e4_gating.txt` (c), `out/x3_volume_collapse.txt`; [docs: reference/syminfo.md 29-33; reference/ticker.md 135-144].

### 3.21 Open interest is not volume
- **Classification:** E (definition); D/C for the price-OI quadrant readings; weak evidence.
- **Definition:** Open interest (OI) is the number of open contracts at a moment, a stock. Volume is the number traded in a period, a flow. **Never substitute volume for open interest** (∞ §12.1).
- **Market mechanism:**
  - Each trade either opens, closes or transfers positions on each side. ΔOI = (opening trades on both sides) − (closing trades on both sides).
  - So the quadrant folklore ("price up, OI up = new longs, strong") is not uniquely identifiable. A rise in OI with rising price means new positions were opened on *both* sides, and OI cannot say which side was the aggressor. The same price and OI path can come from different mixes of participants [study: x1_positioning §1.7].
  - **[R10, 2026-12-03, added for ∞ §12.1, which asks for all four quadrants]** Every contract has one long and one short, so ΔOI > 0 means equally many new longs and new shorts, and ΔOI < 0 equally many closed longs and closed shorts. Price direction says nothing about which side opened or closed. Hence:

    | Price, OI | Common reading (D) | What is actually identified (E) |
    |---|---|---|
    | up, up | "new longs, strong trend" | net opening (as many new shorts as new longs). The new longs may have been the aggressors, or new shorts may have sold passively into the rally |
    | up, down | "short covering, weak rally" | net closing (as many longs exited as shorts covered). Either side may have been the aggressor |
    | down, up | "new shorts, strong decline" | net opening. New shorts may have been the aggressors, or new longs may have bought passively |
    | down, down | "long liquidation, weak decline" | net closing. Either side may have been the aggressor |

    Only "net opening vs net closing" is mechanics. The "strong / weak" readings are D and untested here, except the BTC sweep cell below (underpowered).
- **Mathematical implementation:**
  - CME: `request.security(ticker.standard(syminfo.tickerid) + "_OI", "1D", close[1], lookahead = barmerge.lookahead_on)`. OI is end-of-day and published the next morning, so `close[2]` is the strict publication-safe choice.
  - Crypto perpetuals: intraday `_OI` symbols per venue [study: x1_positioning §1.7, §1.8, table at 421-422].
- **Required data:** `_OI` symbols.
- **Pine v6 availability:** feasible (one request).
- **Proxy limitations:** daily-only on CME; some venues misquote OI [study-verified: Giagkiozis & Said 2023, via orderflow_micro].
- **Useful when:** positioning context (owned by `x1_positioning` / `15_intermarket`).
- **Fails when:** inferred from volume; read as a directional quadrant rule.
  - BTC OI at sweeps (n 217): "flush" bars close back inside 0.54 ± 0.08 vs 0.62 ± 0.04 for flat; breakout-first 0.58 ± 0.08 after a build vs 0.44 ± 0.04 flat. "Flush = spent pool = reversal" is not supported; underpowered [study: x1_positioning X1P-T4].
- **Validation experiment:** owned by x1_positioning.
- **Existing evidence:** as above.
- **APEX recommendation:** **RESEARCH-ONLY** in the Intermarket/positioning track. The Volume Engine never derives or labels OI.
- **Sources:** study x1_positioning.

### 3.22 Volume as liquidity-pool "size" and in the DOL path
- **Classification:** C; null.
- **Definition:** The claim that a swing high or low with more volume traded at or around it holds more stops, so it is a stronger draw. The related claim that a thin volume path speeds travel and a thick path blocks it (v2, lines 1945-1947).
- **Market mechanism (claimed):** Participation at a level means more stops referencing it.
- **Mathematical implementation (as tested):** pivot-bar RVOL, and volume traded in the swing zone since birth (the open-source "liquidity swings" idea). Reach of the nearest pool per side 0.5-4 ATR away within H = 30, vs a distance-matched random level [study: orderflow_micro §1.6].
- **Required data:** OHLCV.
- **Pine v6 availability:** feasible.
- **Proxy limitations:** traded volume is not resting stops (`02` §3.5).
- **Useful when:** never as a reach term.
- **Fails when:** used in ranking.
  - Pivot-bar RVOL high − low tercile −1.5 pp; zone volume −0.5 pp; signs differ by market (daily equities +4.2 to +8.9 pp, BTC −0.7 to −3.6) [study: orderflow_micro §1.6].
  - v2's ×1.10 thin-path bonus is wrong-signed or null, and 63-86% of its "thin" class are beyond-range targets clamped onto tail rows. The ×0.85 thick-path penalty is unsupported [study: amt_profile §0.2; atlas-07 AMT-1].
- **Validation experiment:** none new.
- **Existing evidence:** as above.
- **APEX recommendation:** **EXCLUDE** as a pool-size or reach term (M17). The profile path cost follows `07` AMT-1 (×1.00 beyond range, mild ×0.97 thin, neutral thick, then learned in the ledger). Redundancy: source tier is the only robust size proxy [study: orderflow_micro §0.4].
- **Sources:** study orderflow_micro, amt_profile; atlas-07.

### 3.23 Time-at-price (TPO) fallback when the symbol has no volume
- **Classification:** E (Market Profile's original unit is time at price); evidence n/a (robustness feature).
- **Definition:** When wV = 0 (cash indices, many CFDs), build the profile by giving every source bar one unit spread over its range.
- **Market mechanism:** Time spent at a price is the original Market Profile measure of acceptance [study: amt_profile §1.2].
- **Mathematical implementation:**
  - Identical to §3.12 with V_j ≡ 1. Label "Profile: time-at-price (no volume)".
  - VWAP is **not** silently replaced. It shows "VWAP n/a (no volume)". A TWAP line may be offered, labelled as such.
- **Required data:** OHLC.
- **Pine v6 availability:** feasible.
- **Proxy limitations:** fidelity vs a volume profile: TPO on 30-minute periods, NQ RTH: POC error 45 ticks median (p90 229), VA Jaccard 0.87 vs the 1-minute volume reference [atlas-07 R3b-T1]. The TPO tests in the study behaved like the volume ones [study: amt_profile AMT-5].
- **Useful when:** cash indices and CFDs; users who prefer TPO.
- **Fails when:** shown without the label.
- **Validation experiment:** none (robustness).
- **Existing evidence:** as above.
- **APEX recommendation:** **INCLUDE-OPTIONAL** (automatic when wV = 0 and profile display is on). Redundancy: replaces, never adds to, the volume profile.
- **Sources:** study amt_profile AMT-5; atlas-07.

---

## 4. Interactions and redundancy

1. **One family of "mean-like value references".** Session VWAP, rolling VWAP, anchored VWAP, TWAP, EMA20 and the POC are all averages or modes of recent prices.
   - corr(VWAP deviation, EMA20−50 separation) = 0.82 on 5m [atlas-10 R6-T4].
   - A frozen TWAP was a stronger "magnet" than a frozen VWAP on CME (+2.89 vs +1.51 pp) [study: classic_levels T4].
   - Swing-anchored VWAP behaves like a time-weighted placebo [study: x1_behavioral T3].
   - Volume weighting adds nothing measurable beyond price weighting [E10-Q2 H2.2].
   - Consolidation: one "value reference" readout per view, zero score weight, never counted as confluence with another member of the family.
2. **The same distribution, two summaries.** VWAP and σ_u (§3.8, moment-consistent variant) are the mean and standard deviation of the uniform-allocated volume-at-price distribution whose 70% mass is the value area (§3.14). VWAP bands and VAH/VAL are one statistic each, not independent levels. Show one or the other in a given panel.
3. **Volume ↔ volatility.**
   - RVOL, cumulative RVOL, expansion/contraction and spikes all co-move with range: corr(log RVOL, range/ATR) 0.33; corr(VPCT, range/ATR) 0.35 [E10-Q1].
   - Volume adds at most about 3 pp OOS R² beyond the ATR ratio at 1H [study: wyckoff_sd §2.7d].
   - M09 owns the volatility state. Volume enters M09 only as the THIN data-quality input, never as a second "expansion" vote.
4. **Volume ↔ clock.**
   - Raw volume and VPCT are mostly the clock (91% of low-VPCT rejections fall in Asia hours [E10-X2]).
   - RVOL removes the clock; the clock itself is owned by M12/M09 (`09` intraday volatility clock).
   - Never use raw VPCT on intraday charts. Never use RVOL and the clock factor as two independent inputs.
5. **Estimated flow family.** OBV, A/D, CMF, MFI, PVT (§3.6) and the `02` delta proxies are transforms of the bar's return or close location times volume. One family, one toggle, zero weight (`02` §4).
6. **Profile LVN ↔ FVG / liquidity void.** An LVN at bar scale and an FVG inside it describe the same fast-travel area (`07`; `05`). Count it once.
7. **Trust weight once.** wV multiplies the volume group's contribution once; features inside the group are not separately down-weighted.
8. **Breakout volume cell ↔ sweep classes.** `BRK_VOL` conditions the `03` F19 HOLD class inside the ledger. It is not an additional class and does not add to the class score. [R10, 2026-12-03: `SWP_VOL` was dropped in §3.16 under VX-08-1's fail action; this item still listed it.]

---

## 5. Data requirements and assumptions

| Item | Source | Handling |
|---|---|---|
| Bar volume | `volume` | L1; trust class and anomaly checks (§3.1); provisional on realtime bars |
| Volume type | `syminfo.volumetype` (some symbols, mostly crypto), `syminfo.type` | positive identification only; never "n/a ⇒ no volume" |
| Session start, slots | `timeframe.change("D")`, `time()` with IANA zones, Session Engine | elapsed-time slots; stub, post-switch roll and COLLAPSE sessions excluded from baselines; holidays only with a calendar input [R10] |
| Intrabars | `request.security_lower_tf` | coverage flag; `n/a` beyond the intrabar budget (table below); one call shared by profile and delta |
| VWAP anchors | §3.7 table | IANA zones; RTH anchor by time window on futures |
| Roll dates | roll handler (`01`, `asset_specific` ASSET-4: back-adjusted-difference step; not `syminfo.current_contract`, which is a `simple string`) | switch session + 2 after excluded; no pre-roll exclusion (§3.20) [R10] |
| Open interest | `_OI` symbols | separate series (§3.21) |
| Other venues (crypto) | `request.security` | optional, base units |

**Intrabar history on non-professional plans (100,000 intrabars [docs: writing_scripts/limitations.md 261-271]).** Expert ×1.25, Ultimate ×2. The figures assume every minute has a bar; illiquid symbols with missing minutes cover more days. [R10] They hold only when the request passes `calc_bars_count`; without it the newer docs give the chart-bar count (5K-40K by plan) as the default (§3.12). Figures recomputed in `out_r10c_worked_examples.txt` 4 (they match, to rounding).

| Intrabar TF | Crypto 24/7 | CME (23 h/day) | Spot FX (24 h × 5) | US stocks RTH (6.5 h) | US stocks extended (16 h) |
|---|---|---|---|---|---|
| 1 minute | 69 days | 72 trading days (≈ 14.5 weeks) | 69 trading days (≈ 14 weeks) | 256 sessions (≈ 1 year) | 104 sessions |
| 5 minutes | 347 days | 362 trading days (≈ 1.4 years) | 347 trading days | 1,282 sessions (≈ 5 years) | 520 sessions |
| 15 minutes | 1,042 days | 1,087 trading days | 1,042 trading days | 3,846 sessions | 1,562 sessions |

**Assumptions stated once.**
- Bar volume is final only at bar close.
- Intrabar prices within a bar are spread uniformly for profiles (§3.12).
- hlc3 represents a bar's trades for VWAP unless the moment-consistent variant is selected.
- Volume never identifies participants or their intent (∞ §3.4).
- Every volume number is labelled with source, units and method (`02` §5.1).

---

## 6. Limitations and failure modes

**By asset class.**
- **Futures (CME, COMEX, NYMEX).**
  - The best volume APEX will see: complete and centralised.
  - Limits:
    - free TradingView data is 10 minutes delayed (`02` §3.16), so realtime volume features are late too;
    - rolls depress the continuous symbol's volume after the switch (median RVOL about 0.7-0.8 on normal vendor switches), and an early switch rule can leave the chart on a contract with < 1% of normal volume; the sessions before a normal switch were not depressed (§3.20, E10-F4c) [R10];
    - back-adjusted prices shift profile levels;
    - micro and mini contracts (MNQ vs NQ) have different volume levels and participants, so RVOL is per symbol and is never compared across them;
    - the daily halt is 17:00-18:00 ET.
  - The local GC files interleave two contract months and were excluded [E10 A1].
- **Spot FX and CFDs.**
  - Tick volume only (§3.17).
  - Each broker's count differs.
  - Under 0.6% of daily FX volume trades 16:00-18:00 ET [study: asset_specific C4], so the rollover hour is always THIN.
  - Feeds on a 00:00 UTC day produce a Sunday stub candle [study: asset_specific §1.1].
  - Index and metal CFDs may carry no volume, which triggers the TPO fallback.
- **Equities and ETFs.** Auction prints, extended hours, unknown consolidation scope, uneven 4H bars (§3.19). No local data.
- **Crypto spot and perpetuals.**
  - Venue-specific volume, base vs quote units, possible wash trading, venue-specific wicks (§3.18).
  - Weekend volume is lower (13-16% share in 2024).
  - Funding times and hour boundaries carry volume bursts [paper-index: Hansen et al. 2021].
  - Perpetual and spot volumes differ in level and must not be mixed.
- **Cash indices.** No volume: VWAP `n/a`, TPO profile, no RVOL.

**Sessions and DST.**
- Elapsed-time slots keyed to the session open are DST-safe for exchange sessions, because the DST switch falls while the market is closed.
- Crypto on a UTC day is not. The US and European activity peaks move by one hour in UTC at each switch: US 2026-03-08 and 2026-11-01; UK 2026-03-29 and 2026-10-25. For about 20 sessions afterwards the slot baseline mixes pre- and post-switch hours, which depresses RVOL at the new peak hour and inflates it at the old one.
  - Mitigation, an input: key crypto slots to America/New_York clock time instead of UTC.
  - VX-08-2 includes the switch weeks.
- FX days anchored at 17:00 New York follow New York DST on most feeds; this is feed-dependent [study: asset_specific §1.1].
- Holiday half-days: **not** excluded by the stub rule. They keep about 54-80% of a normal session's bars, above the 35% stub cut-off, and Pine has no holiday calendar, so they enter the baseline unless a calendar input is added; the median limits the damage to one value in 20 (§3.2) [R10, 2026-12-03: the draft said they were excluded, contradicting §3.2].

**Pine-specific.**
- `request.security_lower_tf` "might calculate differently on historical and realtime bars, leading to repainting" [docs: reference/request.md 306]. Profile and intrabar features must use confirmed intrabars only for confirmed logic.
- The intrabar budget leaves older history without profiles (§5).
- Collections are limited to 100,000 elements, so charts below 30 seconds cannot hold a 20-session slot baseline on a 23-hour market (15-second: 110,400 elements; 30-second: 55,200 fits) (§3.2) [R10: the draft said all seconds charts].
- 40 unique `request.*` calls (64 on Ultimate) bound the crypto composite.
- Loops are limited to 500 ms per bar.

**Failure modes to red-team.**
- tick volume treated as contract volume;
- `volumetype == "n/a"` disabling volume on futures;
- a profile silently built from an empty intrabar array;
- RVOL baseline contaminated by a roll or a news day (mean baseline);
- roll switches "detected" from `syminfo.current_contract` (it cannot change across bars) [R10];
- fixed RVOL class cut-offs carried from NQ 5m to another instrument or timeframe (E10-F4d) [R10];
- spike/dry-up flags described with normal-tail rarities (z ≥ 3 fires on 2.3% of NQ 5m bars, not 0.13%; §3.4) [R10];
- VWAP z exploding at the session start;
- a VWAP anchor at 18:00 on a futures chart labelled "RTH VWAP";
- a crypto VWAP labelled as market VWAP;
- a POC drawn as a thin line from 60-minute bars;
- a volume spike labelled "institutional".

---

## 7. Recommendations for APEX (ranked)

| Rank | Recommendation | Decision | Module |
|---|---|---|---|
| 1 | Volume type, trust weight wV, and missing/zero/constant-volume detection gating every volume feature; COLLAPSE and INTERLEAVED as Debug warnings until validated [R10] | INCLUDE-CORE | M01, M10, M15 |
| 2 | Label every volume number with source, venue, units and method; forbidden-wording red-team test (`02` §5.1) | INCLUDE-CORE | M25, M26, red team |
| 3 | RVOL against a median same-slot baseline (N = 20, ≥ 10 sessions); stub, post-switch roll and COLLAPSE sessions excluded (holidays only with a calendar input); class cut-offs per instrument and timeframe from the chart's own history, or no classes; zero score weight [R10] | INCLUDE-CORE | M10 (→ M09, M15, M21) |
| 4 | THIN flag (RVOL ≤ 0.3 on FULL/PARTIAL feeds; ≥ 1H on PROXY feeds) into the low-liquidity flag, cost warning and alert suppression | INCLUDE-CORE | M10 → M09, M22, M24 |
| 5 | Profile engine: ≤ 5-minute intrabars, uniform allocation at fine rows, coverage flag, "est." label, TPO fallback | INCLUDE-CORE (display, LVN, ledger bits; no score) | M10 → M11 |
| 6 | Roll-window handling of volume baselines (switch session + 2 after, detected with the ASSET-4 back-adjusted step) and "spans roll" flags on multi-session windows [R10] | INCLUDE-CORE | M12 → M10 |
| 7 | Session VWAP with correct per-asset anchors; moment-consistent σ_u bands; rolling VWAP on crypto | INCLUDE-OPTIONAL (display, off by default) | M10, M25 |
| 8 | POC as an error band and VA display | INCLUDE-OPTIONAL | M11, M25 |
| 9 | AVWAP from objective anchors (confirmation-time rule); weekly/monthly VWAP | INCLUDE-OPTIONAL (display only) | M10, M25 |
| 10 | VWAP distance in ATR units; robust volume z, spike/dry-up flags; expansion/contraction state | INCLUDE-OPTIONAL (Debug, zero weight) | M10, M01, M26 |
| 11 | Breakout volume ledger cell (`BRK_VOL`, per-instrument cut-offs), a "ledger curiosity" pending a time hold-out [R10: `SWP_VOL` moved to rank 13] | RESEARCH-ONLY | M21 |
| 12 | Cumulative RVOL; VPCT on intraday charts; crypto multi-venue composite; open interest | RESEARCH-ONLY | M10, M14, M21 |
| 13 | Volume oscillators (OBV, A/D, CMF, MFI, PVT, NVI); VWAP z/slope/cross/reclaim as features; VWAP, bands, AVWAP, naked POC or VA edges as targets; volume as pool size; v2's ×1.10 / ×0.85 path multipliers; sweep-volume classes and the `SWP_VOL` cell (failed the 21-instrument hold-out, §3.16) [R10] | EXCLUDE | — |

---

## 8. Open questions and Phase 6 experiments

Rules for every experiment:
- hypotheses and pass criteria are frozen before outcomes are computed;
- the out-of-sample block decides;
- block bootstrap by session (intraday) or ISO week (hourly), 2,000 resamples;
- Holm within the primary family;
- a variant count is reported.

- **VX-08-1 Clock-adjusted sweep volume (confirmatory follow-up of E10 H1.4).**
  - Hypothesis: on REJECT events, e(low clock-adjusted RVOL, < 0.93 median baseline) − e(high, ≥ 1.75) ≥ +3 pp, within clock buckets.
  - Outcome: continuation excess over driftless geometry, ±1 ATR race, H = 24 bars.
  - Data: NQ 1-minute → 5m from 2025-12 onward (true hold-out once accumulated), plus ES, YM, RTY and CL 5m of the same period; ≥ 1,500 REJECT events.
  - Baseline: geometry; the low-vs-high contrast stratified by clock bucket × range tercile.
  - Test: block bootstrap.
  - Pass: stratified difference ≥ +3 pp, CI excluding 0, same sign in ≥ 3 of 5 instruments.
  - Fail action: drop the `SWP_VOL` cell.
  - **[R10] Status: run as an instrument hold-out (E10 E5 HF1; 21 other CME instruments, 2026-01 → 04-15), FAIL: +1.7 pp [−3.2, +6.6]. Fail action applied (§3.16).** The time hold-out on the instruments named above was not run (no data after 2026-04-15).
- **VX-08-2 RVOL implementation parity.**
  - Hypothesis: the Pine median-slot RVOL equals the Python reference exactly (to 1e-9 relative) on fixtures that include the DST weeks (2026-03-08, 03-29, 10-25, 11-01), a holiday half-day, a roll week and a feed gap.
  - Second part: on ES, YM, RTY and CL 5m, the 1.75 / 0.93 cut-offs reproduce the mean-baseline class shares within ±3 pp.
  - Metric: maximum absolute difference; class-share difference.
  - Pass: exact parity; shares within ±3 pp, otherwise publish per-asset cut-offs.
  - **[R10] Status:** second part run (E10 E4d, 11 series), **FAIL** (6 of 11 outside ±3 pp); per-instrument cut-offs adopted (§3.2). Parity: Phase 5.
- **VX-08-3 Profile parity and production fidelity** (= `07` AMT-X4 / AMT-X4b).
  - Hypothesis: the Pine profile (1-minute intrabars, uniform, fine rows) matches the Python reference with POC within 1 row on ≥ 95% of sessions and VA Jaccard ≥ 0.95.
  - Fidelity: against a 1-second reference on ≥ 2 instruments (6E, 6B; MBT when ≥ 20 sessions), POC within 2 rows ≥ 80%.
  - Data: NQ 1m, CME 1-second files.
  - Pass as stated.
- **VX-08-4 VWAP bands: parity and coverage of traded volume.**
  - (a) Parity: `ta.vwap(hlc3, anchor, 1)` bands vs the §3.8 volume-weighted formula, maximum relative difference < 1e-6. Otherwise document what the built-in computes.
  - (b) Coverage, descriptive: on NQ and ES, the share of each session's 1-minute volume inside ±1σ and ±2σ of the 5m-chart and 1H-chart session VWAP, standard vs moment-consistent σ.
  - Hypothesis: the moment-consistent σ_u makes 1H-chart band coverage agree with 5m-chart coverage within 5 pp; standard σ does not.
  - Pass: as stated. Bands are then documented with their measured coverage, never as probability bands.
  - **[R10] Status:** (b) run on NQ only (E10 E6), **PASS** (1.4 pp vs 5.6 pp); ES not run. (a) Phase 5.
- **VX-08-5 Breakout volume hold-out.**
  - Hypothesis H1.1 re-run with the median baseline (≥ 1.75 vs < 0.93): HOLD continuation excess higher by ≥ +3 pp.
  - Data: NQ and RTY 5m after 2025-12, the period where C1 showed +16 to +18 pp, plus ES and YM.
  - Pass: range-stratified difference ≥ +3 pp, CI excluding 0, on NQ and RTY separately, and ≥ 0 on ES and YM.
  - Fail: the `BRK_VOL` cell stays a ledger curiosity.
  - **[R10] Status:** run as an instrument hold-out (E10 E5 HF3, 21 other CME instruments), **FAIL**: +4.2 pp [−0.4, +8.6], Holm p 0.228. The time hold-out on NQ/RTY/ES/YM after 2026-04-15 stays open.
- **VX-08-6 Broker tick volume vs futures volume.**
  - Data need: spot EURUSD and GBPUSD broker tick volume overlapping CME 6E/6B 1-second data (2026-03/04).
  - Hypotheses: (a) 1H tick-volume RVOL vs 6E RVOL: Spearman ≥ 0.8 and κ(high) ≥ 0.6; (b) the tick-weighted session profile's POC is within 0.25 ATR_D of the futures profile POC on ≥ 70% of sessions.
  - Pass as stated. Otherwise FX RVOL classes are excluded at all TFs.
- **VX-08-7 Crypto venue composite.**
  - Data need: BTC and ETH 1H volume from 3 venues, 2024-2025.
  - Hypothesis: the share of E10-style event bars whose RVOL class differs between single-venue and 3-venue-composite RVOL is ≥ 25% (that is, single-venue labelling matters).
  - Pass: if ≥ 25%, offer the composite as an option; if ≤ 10%, single-venue is enough.
- **VX-08-8 ATR-scaled interleave detector.**
  - Rule: immediate full reversals of moves > 1.5·A_t.
  - Data: GC 1H/1m (known interleaved) vs ES, NQ, YM, RTY, CL, BTC 1H (assumed clean).
  - Pass: rate ≥ 20 per 1,000 bars on GC 1H and ≤ 2 per 1,000 on every clean series.
  - If it passes, the rule goes into M01 as a warning.
  - **[R10] Status:** run (E10 E4a), **FAIL** narrowly (YM 1H 2.08 > 2). Debug warning only.
- **VX-08-9 Does volume add to the range forecast beyond volatility?**
  - Hypothesis: adding ln RVOL, the expansion state and cumulative RVOL to a regression of log next-H-bar range (ATR units) on ln(ATR5/ATR100) and the clock factor raises OOS R² by ≥ 0.02.
  - Data: NQ 5m and 1H 2022-2025, split as E10; H = 12 and 60 bars.
  - Baseline: the volatility-only model.
  - Pass: ΔR² ≥ 0.02 on both TFs OOS. Otherwise volume stays out of M09 except THIN.
  - **[R10] Status:** run (E10 E3), **FAIL** (H9.1, judged at H = 12: +0.0069 at 5m, +0.0055 at 1H). At H = 60 the 5m block reaches +0.0215 [+0.0104, +0.0313] but the 1H block +0.0020 [−0.0015, +0.0056] (recomputed listing in `out_r10c_worked_examples.txt` 9), so the "both TFs" rule fails at H = 60 too. The 5m/60-bar cell is the only Phase 6 candidate.
- **VX-08-10 Equities auction bucket.** Hypothesis as atlas-01 (slot RVOL removes the open/close spike artefact). **NOT RUN**: no intraday equity data.
- **VX-08-11 Roll-week RVOL depression.**
  - Hypothesis: the median RVOL of ES and NQ 5m bars in the 2 sessions before a TradingView roll is ≤ 0.8.
  - Data: unadjusted continuous 1-minute data spanning ≥ 4 quarterly rolls.
  - Pass: if ≤ 0.8, keep the roll-window exclusion; if within 0.9-1.1, drop it as unnecessary.
  - **[R10] Status:** run as E10 E4c on one vendor's 1H continuous ES/NQ/YM/RTY (16 switches, not TradingView's rolls, not 5m). Pre-switch 0.986 → pre-roll exclusion dropped; post-switch 0.698 → post-switch exclusion kept (§3.20). Open: TradingView's continuous contracts and CL.

**Open questions (could not be answered from the docs mirror or local data):**
- What exactly is TradingView's US stock volume: consolidated, which venues, extended hours, odd lots?
- Does `array.median` ignore `na` elements?
- Do the `ta.vwap` bands use the volume-weighted variance of the source?
- At what intrabar resolution does TradingView build its built-in volume profiles and footprints?
- Does any TradingView crypto symbol expose trade count or taker volume as a requestable series?
- Do different FX brokers' tick volumes on TradingView agree with each other?

---

## 9. Sources

**Opened in this session (2026-11-29)**
- Pine v6 docs mirror (`scratchpad/docsrc/jabez4jc_pinescriptv6/`):
  - `reference/ta.md` 7-160 (`ta.accdist`, `ta.nvi`, `ta.obv`, `ta.pvt`, `ta.vwap` variable), 1009 (`ta.mfi`), 1155-1161 (`ta.percentrank`), 1787-1858 (`ta.vwap()`, `ta.vwma()`);
  - `reference/request.md` 150-170 (`request.footprint`), 284-324 (`request.security_lower_tf`, including the repainting remark at 306);
  - `reference/syminfo.md` 837-847 (`volumetype`);
  - `reference/array.md` 621-628, 1107-1114;
  - `writing_scripts/limitations.md` 29 (loop limit), 205-221 (request limits, footprint), 261-271 (intrabars), 367 (collections);
  - `concepts/other_timeframes_and_data.md` 2617-2645;
  - `release_notes.md` 311-371.
- Paper index (abstracts):
  - Graczyk & Queirós (2018) arXiv 1810.12099;
  - Hansen, Kim & Kimbrough (2021) arXiv 2109.12142;
  - Batten, Lucey, McGroarty, Peat & Urquhart (2017) PLoS ONE, PMC5407636;
  - Gopikrishnan, Plerou, Gabaix & Stanley (2000) cond-mat/0008113;
  - Camargo, Queirós & Anteneodo (2013) arXiv 1302.3197;
  - Joulin, Lefevre, Grunberg & Bouchaud (2008) arXiv 0803.1769;
  - Zheng, Qiao, Tenenbaum, Stanley & Li (2014) arXiv 1403.5193;
  - Cucuringu, Li & Zhang (2025) arXiv 2505.08180;
  - Mesfin (2026) arXiv 2605.11423;
  - Dubach (2026) arXiv 2604.24366.
- E10 (this assignment):
  - `apex/research/experiments/E10_volume_vwap.md` sections A-D, including B7 added today;
  - `apex/validation/python/experiments/E10_volume_vwap/out/` `q1_volume_events.txt`, `q1_groupmeans.txt`, `q2_vwap_deviation.txt`, `q3_profiles.txt`, `q4_delta_proxies.txt`, `q5_volume_quality.txt`, `x1_profile_fidelity.txt`, `x2_rvol_variants.txt`, `prereg.sha256`;
  - the frozen baseline `brief/baseline_v2.pine` 200-207, 978-1016, 1384-1424, 1940-1948.

**Verified by a study report** (`brief/study/`):
- classic_levels.final.md (§1.7, §1.8, T1, T4, T7, P9 Zarattini & Aziz 2023, P10, P16 CME settlement);
- wyckoff_sd.final.md (§1.9, §2.6, §2.7c, §2.7d, W5 Bulkowski, W7 Campbell, Grossman & Wang 1993, W8 Christensen, Oomen & Renò, W23, W27 Conrad, Hameed & Niden 1994 / Cooper 1999, W28 Karpoff 1987);
- orderflow_micro.final.md (§0, §1.6, §1.7, §1.10, B3);
- amt_profile.final.md (§0, §1.2, §1.3, AMT-1, AMT-5);
- asset_specific.final.md (§1.1, §1.4, §1.9-§1.12, C4, F3, F4, ASSET-3, ASSET-4, ASSET-7);
- x1_behavioral.md (T3);
- x1_positioning.md (§1.7, §1.8, X1P-T4);
- academic_sr.final.md (S13 Huddart, Lang & Yetman 2009);
- skeptic.final.md (C21, Mesfin 2026 arXiv 2605.04004);
- price_action.final.md (L19 Filimonov & Sornette 2011);
- pine_eng.final.md (§1.13).

**Sibling atlas documents quoted:** `01_market_mechanics.md` ("Volume quality by feed type", R4a-T6; "Opening and closing auctions"); `07_auction_market_theory.md` (R3b-T1 profile fidelity, AMT-1, AMT-4, AMT-X4/X5); `09_volatility.md` ("Low-liquidity periods"); `10_momentum.md` ("VWAP as trend context", R6-T4); `02_market_microstructure.md`.

**Opened or re-run by R10 (2026-11-30 → 12-03)**
- Docs mirror: `reference/syminfo.md` 29-33 (`current_contract`, `simple string`), 829-833 (`syminfo.type` values, no "cfd"), 837-847; `reference/ticker.md` 135-144 (`backadjustment`); `reference/time.md` 285-300 (`time()` returns `na` outside the session; IANA time zones); `reference/ta.md` 56-71 (`ta.obv` definition), 1155-1161, 1787-1858 (`ta.vwap` bands formula not given; `ta.vwma` = sma(src·vol)/sma(vol)); `reference/request.md` 7-17 (`request.currency_rate` "provides a daily rate"), 150-170, 218, 298-300 (`currency` argument; `calc_bars_count` default = chart-bar count); `reference/chart.md` 79-90 (`chart.left_visible_bar_time`); `reference/array.md` 621-628 (`array.median`: the docs do not say how `na` elements are treated); `writing_scripts/limitations.md` 29, 204-208, 259-271, 365-367, 412-420.
- E10 sections E-G and outputs `out/e1_holm9.txt`, `e3_range_volume.txt`, `e4_gating.txt`, `e5_fresh_instruments.txt`, `e6_vwap_bands.txt`, `x3_volume_collapse.txt`, `q2_vwap_deviation.txt`, `q3_profiles.txt`, `q5_volume_quality.txt`.
- Study reports re-read for the claims quoted: classic_levels (T1, T4, T7, P9, P10, P16), asset_specific (§1.1, §1.4, ASSET-4), atlas-07 R3b-T1 (1-second references).
- Paper index (abstracts): the 2026-11-30/12-01 passes record re-opening Mesfin arXiv 2605.11423, Gopikrishnan et al. cond-mat/0008113 and Zheng et al. arXiv 1403.5193, and reworded the Camargo et al. and Joulin et al. claims. The 2026-12-03 pass re-opened Camargo et al. arXiv 1302.3197 and Joulin et al. arXiv 0803.1769 (see the review section).
- Re-runs that reproduced byte for byte: `x2_rvol_variants.py` (twice), `e6_vwap_bands.py`, `r10_checks.py`, `r10b_checks.py`.

**Not opened by anyone in the project [unverified]:**
- the weighted incremental-variance update (West 1979; standard numerical method);
- Cong et al. (2023) on crypto wash trading (cited only through Dubach 2026's abstract);
- TradingView Help Center articles on volume footprints, built-in volume profiles, the Volume Delta indicator and US stock volume (could not be opened in this session);
- the exact construction of the `ta.vwap` bands.

---

## Red-team review (R10)

Reviewer: R10, independent red team (did not write this document). Passes: 2026-11-30 (§§0-3.4), 2026-12-01 (§§3.5-3.23) and 2026-12-03 (completion: re-check of both, §§4-9, this section). Scripts and outputs, all descriptive and exploratory, none pre-registered:
- `/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/r10_ms02_08_tools/` (`r10_checks.py` → `out_r10_checks.txt`; `r10b_checks.py` → `out_r10b_checks.txt`; `rerun_x2.py`, `rerun_e6.py`);
- `/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/r10c_ms02_08/` (`r10c_worked_examples.py` → `out_r10c_worked_examples.txt`, SHA-256 de5faf21…; re-runs `out_r10_rerun.txt`, `out_r10b_rerun.txt`, `rerun_x2_rvol_variants.txt`).

**What was checked**
- **Format.** A script check confirms that all 23 features carry all 13 fields (the 10 spec Phase-3 fields plus classification, existing evidence and recommendation). Spec §7 (second half) and ∞ §12, §12.1, §12.2 items are all covered. The one thin item, the four price-OI quadrants of ∞ §12.1, was added to §3.21.
- **E10 numbers** re-read against the raw outputs: `q1`, `q2`, `q3`, `q5`, `x1`, `x2`, `x3`, `e1_holm9`, `e3`, `e4`, `e5`, `e6`. Every number quoted in this document matches, apart from the items corrected below. E5 sign counts were recomputed: HF3 16 of 21 and HF2 14 of 21 as stated; HF1 has 12 strictly positive plus one +0.0 (E10 reports 13).
- **Re-runs.** `x2_rvol_variants.py` (run twice, on 2026-11-30 and 2026-12-03), `e6_vwap_bands.py`, `r10_checks.py` and `r10b_checks.py` each reproduced their stored output byte for byte.
- **Study numbers** re-read: classic_levels T1, T4, T7, P9, P10, P16; asset_specific §1.1, §1.4, ASSET-4; wyckoff_sd §2.6, §2.7c-d; orderflow_micro §1.6, §1.7, B3; x1_behavioral T3; x1_positioning; atlas-07 R3b-T1. All match except the T7 attribution (change 6).
- **Docs** (lines listed in §9) all match: `syminfo.type` values, `volumetype` remark, `current_contract` type, `backadjustment`, `time()` returning `na` outside the session, `ta.vwap` (band formula not documented), `ta.vwma`, `ta.obv`, `ta.percentrank`, `request.currency_rate`, the `currency` argument, `calc_bars_count`, collection, request and loop limits, and `chart.left_visible_bar_time`.
- **Paper index.** Camargo et al. and Joulin et al. were re-opened on 2026-12-03. Joulin's abstract supports the text as worded. Camargo's did not, and was corrected (change 15). Earlier R10 passes re-opened Mesfin, Gopikrishnan et al. and Zheng et al.
- **Maths, recomputed** (`out_r10c_worked_examples.txt`):
  - **Worked example 1 (VWAP family, 3 bars).** Bars H/L/C/V = 101/99/100.5/100, 102/100/101.5/300, 103/101/102/600.
    - hlc3 VWAP: 100.1667, 100.9167, 101.5667. The update identity gives the same increments (0.75 at gain 0.75; 0.65 at gain 0.60).
    - Standard σ² = 0.35667 from three forms: two-pass, raw sums, and the West update.
    - Moment-consistent: VWAP_u = 101.5 and σ_u² = 0.3333 (within-bar) + 0.4500 (between-bar) = 0.78333, against 0.78334 on a fine uniform grid. The law-of-total-variance formula of §3.8 is exact.
    - Units: all price or price². On a one-bar session the standard σ is 0 while σ_u = (H − L)/√12.
  - **Worked example 2 (mean vs median baseline).** Nineteen sessions at 1,000 plus one news session at 5,000 give a mean of 1,200 and a median of 1,000, so a 1,500 bar has RVOL 1.25 vs 1.50. This illustrates §3.2's rationale and why fixed cut-offs move between the two baselines.
  - The intrabar budget table (§5), the slot-buffer sizes (27,600 / 55,200 / 110,400 / 331,200), the hysteresis thresholds (ln 1.5 = 0.405, and so on) and the normal-tail rates (1 in 741; 0.62%) all reproduce.
  - **Edge cases** confirmed handled in the text: B_t = 0 or `na`; W_t = 0 at a zero-volume anchor (the West update must skip V ≤ 0); φ_t → 0 for live RVOL; all-zero windows in `ta.vwma`; fewer than 10 sessions of warm-up.
  - **Knowability.** The staging of stub sessions (only known at session end), the AVWAP confirmation-time rule and the provisional intrabar values are all stated. No look-ahead was found in the formulas.

**Changes made by the 2026-11-30 / 12-01 passes** (marked [R10] in §§0-3; summarised here because those passes did not write this section)
1. §3.1, §3.17: `syminfo.type` has no "cfd" value [docs], so E10's G1 sketch rule never fires. Fallback classes were added, and the trust weights are labelled design values whose ordering E10 supports but whose sizes it does not.
2. §3.1: the E10-F4a/F4b results were absorbed: the interleave detector narrowly FAILED (YM 2.08 > 2), and the missing/zero rules PASSED on natural feeds. The COLLAPSE candidate (E10-X3) was added.
3. §3.2: the per-instrument cut-offs were adopted after E10-F4d FAILED. Other fixes:
   - stub staging (knowability);
   - holidays are not stubs;
   - COLLAPSE sessions are kept out of the baseline;
   - a DST note for foreign-session peaks in a CME clock;
   - a guard φ ≥ 0.2 on live RVOL;
   - `na` when B = 0;
   - the buffer limit recomputed: 30-second charts fit;
   - the E10-F3 range-forecast result added.
4. §3.4: the "spike" and "dry-up" labels do not mark normal-tail events. z ≥ 3 fires on 2.31% of NQ 5m bars (normal: 0.13%), so cut-offs must be empirical quantiles. VPCT dropped from weak to none after the E10-F5 hold-out. Gopikrishnan and Joulin were reworded.
5. §3.5: measured firing rates were added (THIN on 1.74% of bars; EXPANSION and CONTRACTION about 23% each, so not rare). E10-F3 was absorbed (VX-08-9 FAIL).
6. §3.6: OBV is the close-to-close variant of the bar-sign proxy, not "exactly" the same series (signs differ on 4.0% of NQ 5m bars; session sums correlate 0.993). The candle partial-r range was corrected to −0.07 to 0.22.
7. §3.7: the "half of institutional flow" figure is marked unverified. Other additions:
   - the update identity recomputed on NQ;
   - VWAP validity requires W > 0;
   - an RTH anchor on 1H futures charts starts at 10:00, not 09:30, unless it is built from intrabars.
8. §3.8: a guard for zero-volume bars in the West update. The precision of the naive form was quantified (relative error ε·(p/σ)²). The E10-F6 band coverage (65% / 97%) and the preference for σ_u were added.
9. §3.10: a zero-volume guard on rolling VWAP; the precision figure for the windowed sums.
10. §3.12: `calc_bars_count` must be passed (without it, the default is the chart-bar count); the visible-range repainting quote; a note on the source-bar rule above 1H.
11. §3.15, §3.16: the E10-F5 instrument hold-out was absorbed (all three cells FAIL). `SWP_VOL` was dropped and the sweep-volume grade lowered to none, both following the pre-registered fail action. The Holm-over-9 result (0.045) was added.
12. §3.17: the sample sizes behind the 1h tick-volume "pass" are stated (27-29 sessions; 6B κ 0.602 against a 0.6 bar).
13. §3.18: the draft said quote volume converts to base "with `currency` or `request.currency_rate`". That is wrong [docs]. Base volume is quote / price; quote / hlc3 has a median error of 0.038% on BTC 1h. Quote-unit RVOL is nearly identical to base-unit RVOL (Spearman 0.9955).
14. §3.19: the closing-auction share (9-12%) is marked unverified.

**Changes made by the 2026-12-03 completion pass**
15. **§2, §3.4 (fact).** Camargo et al.'s abstract says the log-normal best fits the *long-term* volume distribution, which it treats as a mixture of stationary patches. The draft said "within locally stationary segments". Reworded.
16. **§3.20 (wrong Pine claim, and stale).**
    - "Detect the switch by a change of `syminfo.current_contract`" cannot work: it is a `simple string`, one value per chart [docs: syminfo.md 29-33; E10-F4c]. Replaced by `asset_specific` ASSET-4's back-adjusted-difference step [docs: ticker.md 135-144; not compiled].
    - The ±2-session window was replaced by "switch session + 2 after". E10-F4c (VX-08-11) found no depression before the switch (0.986) and a depression after it (0.698).
    - The early-switch collapse (POST 0.003-0.008) was split out from the normal switches (POST median 0.800).
    - The classification was narrowed: the size of the effect rests on one vendor's rolls.
    - §1, §3.2, §5, §6 and §7 were aligned with this.
17. **§4 item 8, §7 ranks 11 and 13 (stale).** `SWP_VOL` was still listed as a RESEARCH-ONLY ledger cell after §3.16 dropped it. It now sits under EXCLUDE.
18. **§6, §3.2, §5 (internal contradiction).**
    - The draft said holiday half-days were "excluded from baselines by the stub rule". §3.2 shows that they are not, and Pine cannot flag them without a calendar input.
    - "Seconds charts cannot hold a slot baseline" now reads "below 30 seconds".
19. **§3.7 (attribution).** The T7 Brier range (−0.0006 to +0.0061) covers five references, not "price above VWAP" alone.
20. **§3.12 (circular evidence).** The NQ comparison of close-only vs uniform allocation is scored against a uniform-built reference, so it favours uniform by construction. The non-circular evidence was added: atlas-07's 1-second references, where close-only puts the POC within 2 ticks 0.41 / 0.52 of the time vs 0.82 / 0.83 for uniform (6E n 17, 6B n 23).
21. **§8.** Status lines were added for VX-08-1, -2, -4, -5, -8, -9 and -11, which had been run in E10 sections E-F but were still described as future work. VX-08-9 now records that the 5m/60-bar cell clears 0.02 while the 1H/60-bar cell does not, so the "both TFs" rule fails at H = 60 as well.
22. **§3.1:** the COLLAPSE episode dates (ES from 2025-05-22, not June). **§2:** the B2 range-forecast figure was added. **§5:** the `calc_bars_count` caveat on the budget table. **§6:** three new failure modes to red-team. **§9:** the R10 sources.
23. **§3.21:** the four OI quadrants were added (∞ §12.1). Only net opening vs net closing is identified; the aggressor and the "strong/weak" readings are not.

**Classification check.**
- The E/A/D/C labels are appropriate after the changes above. Two were narrowed: sweep volume, weak → none (2026-12-01), and roll-effect sizes, from strong to measured on one vendor (2026-12-03).
- The words "institutional", "probability" and "proves" appear only in negations, quotations and the forbidden-wording lists.
- No score is called a probability. Band coverage is described as a share of traded volume, not as the chance that price stays inside.

**Residual concerns (not fixed here)**
- **Pine claims to test in Phase 5:**
  - Does `array.median` skip `na`? The docs are silent.
  - Do the `ta.vwap` bands equal the §3.8 formula? Unverified.
  - The `calc_bars_count` default: the two docs mirrors disagree.
  - Does the ASSET-4 roll detector compile and catch every switch? Not compiled.
  - Do the §3.2 and §3.8 sketches compile? Not compiled.
- **Roll handling** rests on one vendor's 16 switches at 1H. TradingView's own roll rule, CL's monthly rolls and the live-session case (no step until reload) are untested. COLLAPSE has one setting and is a Debug warning only.
- **Feed scope.** Equities (no data), broker FX tick volume (only a CME 1-second analogue) and multi-venue crypto are all untested here. The ≥ 1H FX RVOL-class allowance sits at the pass threshold.
- **Profile fidelity against true trades** rests on 6E/6B samples of 17-23 sessions. The NQ figures measure only aggregation loss against 1-minute bars.
- **Time hold-outs** of the breakout-volume cell and of the 5m/60-bar range-forecast cell are open (no data after 2026-04-15).
- **The trust weights** 1.0 / 0.6 / 0.4 / 0 remain design values.
- **Unverified sources:** West 1979, Cong et al. 2023, the TradingView Help Center articles, and the closing-auction share.

**Verdict:** pass with fixes.
- The central conclusion holds and is now consistent throughout: volume is a data-quality and normalisation signal with zero score weight. Every directional or target use tested here failed.
- The errors were: one wrong Pine claim (roll detection through `current_contract`); stale §§4-8 text that contradicted the R10-corrected §3; one misread abstract; one misattributed range; and one partly circular comparison. All are corrected in place.
