# 35 · Data Engineering: Sourcing, Cleaning, Session-Aware Resampling, Rolls, Time Zones, Survivorship and Provenance

APEX ∞ knowledge base, folder 35. Role: R10b signal / backtest / data engineer. Key: `K8_signal_bt_data`.
Governing spec: `dev-notes/brief/APEX_INFINITY_SPEC.md` Part XIX §27 (document source, symbol, coverage, timeframe, time
zone, missing periods, contract adjustments, volume definition, data cleaning, corporate actions, session conventions; "do
not silently combine datasets from inconsistent sources"), §14 (never hardcode local time), Part XVI §24 (universal engine),
Part XXI §29 tests 6-12 (gap, rollover, tick size, overnight session, DST, holiday, asset class), §20.2 (no lookahead).
Companion documents: `31_SIGNAL_ENGINEERING/SIGNAL_ENGINEERING.md`, `32_BACKTESTING/BACKTESTING.md`.

Written 2026-12-10. It **builds on and does not repeat**:
- `apex/research/DATA_CATALOG.md` (**[CAT §n]**): the data lab's inventory, sources with pinned commits and licences,
  quality checks (timestamps, OHLC, tick grid, off-contract prints, thin segments, roll stitches, holes, volume,
  cross-source checks), biases and the R10 red-team review. This document is the engineering rationale and the APEX-facing
  rules; the catalog is the record.
- `apex/validation/python/apexdata.py` (**[apexdata]**): the loader (`load`, `meta`, `datasets`, `resample`,
  `session_frame`, `load_aux`, roll analysis, flags).
- `apex/MARKET_KNOWLEDGE_BASE/01_market_mechanics.md` (**[atlas 01]**: session templates, DST, gap guard, the back-adjusted
  twin-request roll handler) and `18_pine_v6_implementation.md` F22 (**[atlas 18 F22]**: `syminfo.*`, IANA zones,
  `time_tradingday`, session overlap test).
- `23_FUTURES/FUTURES.md` §5 (**[KB 23]**: expiration, continuous contracts, roll-step sizes [K4-T5]) and
  `30_SESSION_RESEARCH` where present.

**Evidence tags** as in the companion documents: **[K8-Tn]** = tests of this key (PREREG SHA-256
`fd62ecd11fbc36c9d4c6307b7dbdc355f5022b544527ce2e5e61d3263187d023`, hash written 2026-12-04T20:16:59Z before any result);
**[verified-web]**, **[search-summary]**, **[general knowledge]** as defined there. In this session the hosts
cmegroup.com and (through the plain fetch tool) a university host were outside the allowed network: the CME trading-hours
page was **not** opened; CME session times below rest on the data's own template check [CAT §5.1] and on third-party
pages seen only as search summaries. Source types: peer-reviewed, official documentation, educational, practitioner
hypothesis. Evidence levels L1-L5.

---

## 0. Executive summary

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | Which continuous-contract adjustment preserves what APEX measures? | **Additive back-adjustment (Panama).** Price changes are identical to the raw series bar for bar (max difference 0.0); ATR and all point distances are therefore unchanged except where the raw roll gap itself enters. **Ratio** adjustment preserves log returns exactly (max difference 1.8e-15) but scales old bars' ranges by up to 4.1% (NQ) / 3.4% (ES) and moves **100%** of old prices off the tick grid. Panama distorts old simple returns by up to 5.5% (NQ) / 4.2% (ES) relative, as predicted by Σ roll sizes / price. | [K8-T3] I1-I5, L2 |
| 2 | How badly does an unadjusted roll contaminate ATR? | The roll gap inflates Wilder ATR14 on 1h by 8-36% at the switch; the excess decays as (13/14)^k and needs **35-46 bars** to fall below 1% (theory 29-49). The pre-registered claim "identical outside 14 bars" was wrong: 14 bars later the excess is still 4-16%. | [K8-T3] I1, L2 |
| 3 | Do roll gaps create fake liquidity events? | Yes. On raw NQ 1h, 2 of 4 switches jumped over 1-2 untaken confirmed swing highs (spurious "trade-throughs" of buy-side pools); ES 1 of 4 (2 levels). | [K8-T3] I6, L1 |
| 4 | Does the architecture's gap guard (open gap > 4·ATR) catch rolls? | **On 1h, 2 of 8.** Roll gaps were 1.37-5.43 ATR1h (NQ 3.24, 4.43, 2.71, 1.50; ES 3.03, 5.43, 3.10, 1.37). On lower timeframes the same gap is several times larger in ATR units (derived). R10 tested this at the 2026-03-15 switch on 7 index roots: the guard fired on 1m 7 of 7, 5m 6 of 7 (RTY 3.5 ATR missed), 15m 0 of 7 (1.4-3.3 ATR) and 1h 0 of 7. The guard therefore catches rolls on 1m and most on 5m, misses small-gap switches on 15m, and misses most on ≥ 1h. Detection depends on the open gap at the switch, which includes the market's move over the break, not on the step alone. | [K8-T3] I6, L2; scaling derived from [KB 23 K4-T1]; [R10-R4] L2 (one switch) |
| 5 | How much does the definition of "day" change PDH/PDL? | Against the CME Globex trading day: UTC day differs on **36%** of days, New York calendar day **49%**, RTH **46%**, a UTC+4 chart day **37%**; 10-13% of days by more than 0.25 daily ATR (PDL 16-20%). On Mondays the UTC and NY "previous day" is the Sunday-evening stub (100% different). | [K8-T4] n = 749 days, L2 |
| 6 | When did the vendor roll? | Early and irregularly: ES 3 weeks early (2025-05-22, mid-session), NQ 4 days early in June, all index roots about 1.5 weeks early in September, onto a deferred contract trading at 0.2-0.7% of the previous volume for ES and NQ (0.3-3% across the eight index roots [CAT §0]). | [CAT §0, §5.4-5.5], [K8-T3] I6 volume ratios, L1 |
| 7 | How does TradingView back-adjust? | Additively, by the close difference between the new and the old contract on the nearest daily bar (usually the day before the switch); off by default (B-ADJ). | [verified-web] TradingView help (official documentation) |
| 8 | Can the QC flags be used live? | No. `off_contract`, `stale`, `thin_day` look ahead or use whole-day / whole-file statistics; they are offline sample filters only. | [CAT §1, §6.10], L3 |

**Decisions for APEX** (§11): INCLUDE-CORE the exchange trading day (`time_tradingday` / exchange-session daily bars) for
all prior-day levels with the definition shown; IANA time zones only; additive back-adjusted continuous data for every
level and ATR computation, with a roll detector (atlas 01 twin request) rather than the 4·ATR gap guard alone on ≥ 15m;
session-anchored resampling; provenance cards; offline-only use of QC flags. INCLUDE-OPTIONAL an RTH prior-day variant and a
roll-step notice. RESEARCH-ONLY ratio-adjusted series (for long-horizon return statistics). EXCLUDE chart/local time zones
for day boundaries, ratio adjustment for tick-grid levels, mixing adjusted and unadjusted sources in one comparison.

---

## 1. Scope and the data APEX research actually has

| Series | Coverage | Character | Use |
|---|---|---|---|
| `NQL` NQ 1m | 2022-12-26 → 2025-12-11 (1,048,575 bars, 767 trading days) | back-adjusted by an undocumented method; vendor unknown | backbone for multi-year intraday tests |
| `BTC` Bitstamp BTC/USD 1m | 2012 → 2026-11-29 (7.84 M bars) | single-exchange spot; zero-volume share 95% (2012) → 8% (2017) → 0.3-4% (2020-26) | intraday from 2017 only |
| 51 CME roots (TopstepX vendor) | 1m about one quarter (2026-01-20 → 2026-04-15 for 22 roots); vendor 1h from 2025-03-21 for index and metal roots | unadjusted, vendor-stitched front contract; irregular switches; GC 1h interleaved (excluded) | cross-instrument tests, rolls |
| Daily references | SPX 1999-2026, IXIC 1999-2018, VIX family, EURUSD, Coinbase BTC | mixed provenance | context, references |
| Missing entirely | intraday equities/ETFs, perpetual OHLCV, order book, bid/ask, footprint | — | features needing them cannot be validated |

[CAT §0, §4, §6]. Everything is loaded through `apexdata.load(symbol, tf, clean, adjust, tz, start, end, ...)`: UTC
epoch-ms bar-open `time`, OHLCV, optional flags.

---

## 2. Sourcing, licensing and provenance

### A. Concept
A number is only as good as the chain that produced it: which source, which commit, which licence, which transformation,
which exclusions. Spec §27 requires each of these to be documented, and forbids silently combining inconsistent sources.

### B. Foundation
- Reproducibility requires immutable inputs (pinned commits, checksums) and deterministic transformations (versioned code).
- Licences constrain redistribution, not research use; a source without a licence file is "research use only".
- Cross-source agreement is the only available check on an undocumented vendor (lag-0 correlation peaks, level offsets).

### C. Mechanism
`fetch_data.sh` pulls each source as a blob-less sparse git checkout at a **pinned commit**; `data/raw/SHA256SUMS.txt`
records every raw file; `apexdata.build()` standardises to `data/<ID>_<tf>.csv.gz` and writes QC to `data/qc/`;
`write_catalog()` produces `data_catalog.json` [CAT §2-3, §11].

### D. Mathematics
Provenance as a directed acyclic graph: raw file (SHA-256) → standardiser (code SHA-256, parameters) → standardised file
(SHA-256) → loader options (clean, adjust, tz, window) → analysis (script SHA-256, seed). A result is reproducible iff every
node is pinned. Cross-source checks: lag correlation ρ(ℓ) of bar returns for ℓ ∈ {−1, 0, +1}; level offset
Δ_t = P^A_t − P^B_t and its stability within and across roll periods.

### E. Data [CAT §3, §5.1, §5.8]
| Source | Pinned commit | Licence (verified at the commit) | Used for |
|---|---|---|---|
| CME futures OHLC via the TopstepX/ProjectX API (public repository) | 60abd3f | **no licence file**; research use only, never redistribute | 51 roots |
| NQ 1m and companions (public repository) | 0ee4392 | MIT covers the repository; data vendor not stated | NQL, MNQ_SK, MES_SK, MGC_SK, SIL_SK |
| Bitstamp BTC/USD 1m (public repository) | e6e7ddb | rows to 2025-01-07 CC BY-SA 4.0 (Kaggle attribution); later rows CC BY 4.0 (Bitstamp API) | BTC |
| arch package datasets | d3e858f | BSD-style; data provenance not stated | SPX 1999-2018 part, IXIC |
| backtesting.py test data | ca2e261 | AGPL-3.0 repository; data licence not stated | GOOG, EURUSD_1H |
| smart-money-concepts test data | 1b62fd6 | MIT (code); data licence not stated | EURUSD_15M |

- Reproducibility check: a fresh `fetch_sparse` reproduced `GOOG.csv` byte for byte; R10 re-fetched two sources into empty
  directories and all 6 files matched `SHA256SUMS.txt` [CAT §3].
- Timestamp agreement: vendor NQ 1h vs NQL 1h ρ(0) = 0.9986 (ρ(±1) ≈ −0.01); ES 1m vs MES 1m 0.989; Bitstamp vs Coinbase 1D
  0.978 [CAT §5.1].
- Level disagreement: after Panama adjustment, vendor NQ − NQL is flat within each quarter but its monthly median moves
  between 240.9 and 255.7 points: NQL's own adjustment uses different roll dates or sizes, an unexplained difference of up to
  about 15 points (0.07%) [CAT §5.5].

### F. Implementation
- **Offline:** `apexdata.meta(id)` returns source, tick, point value, session template, exchange tz, roll table, QC,
  excluded windows; `datasets()`, `catalog()`. Every K8 script records dataset ids, windows and loader options; K8's PREREG
  names them.
- **Pine:** the indicator sees TradingView's own feed, not these files. Its provenance is `syminfo.tickerid`,
  `syminfo.type`, `syminfo.timezone`, `syminfo.session`, `syminfo.mintick`, `syminfo.pointvalue`, `syminfo.volumetype`,
  `chart.is_standard`, and whether the symbol is continuous (`syminfo.current_contract`: "the ticker identifier of the underlying contract, if the current symbol is a continuous
  futures contract; na otherwise") [atlas 18 F22, atlas 01; Pine v6 reference manual, official documentation, checked by
  R10]. The
  Debug panel should print these, so a user report can be reproduced.

### G. Reliability
High for the files on disk (pinned, hashed, re-fetched). Low for the upstream vendors' own methods (undocumented contract
selection; NQL's adjustment; no second CME source).

### H. Failure
- An unpinned upstream ("HEAD has moved; daily updates" for Bitstamp) changes silently; only the pinned commit is valid.
- Combining NQL (adjusted, unknown vendor) and vendor NQ (unadjusted) levels in one test without stating it: they differ
  by a moving offset. E16 measured NQ_1h but did not pool it with NQL_1h for this reason [E16 C.6].
- Redistributing `data/` (licences forbid it for several sources; `data/` is git-ignored).

### I. Validation
Covered by the data lab (re-fetch checks) and VP §5.14 (every result quotes script and data SHA-256). Proposed addition
**K8-X10 · provenance lint**: a script that, for every result file under `apex/validation/`, checks that dataset ids,
windows, loader options and the script hash are recorded. *Pass:* 100% of Phase 6 result files. Not run here.

### J. APEX integration
Provenance cards and hashed inputs for every research result: **INCLUDE-CORE** (Phase 6). `syminfo` provenance block in the
Debug panel: **INCLUDE-OPTIONAL** (M01/M26). Mixing sources without a stated reconciliation: **EXCLUDE**.

### K. Sources
[CAT §0, §2, §3, §5.1, §5.5, §5.8, §11]; [E16 C.6]; atlas 18 F22; atlas 01. Licences: read at the pinned commits by the data
lab [CAT §3, "verified"].

---

## 3. Cleaning, quality flags and the volume definition

### A. Concept
Raw files contain bars that are wrong (OHLC violations), foreign (prints from another contract month), stale (a tiny bar
before a gap), thin (an expiring or deferred contract), or filled (zero-volume flat candles). Cleaning must remove what is
wrong for the research question without creating a sample the live indicator never sees.

### B. Foundation
- Spec §20.2: no lookahead. A filter that uses the next bar or the whole day cannot be a live feature.
- Survivorship-in-time: dropping bad bars after the fact makes the backtest cleaner than reality; report results with and
  without such filters where it could matter [CAT §6.10].

### C. Mechanism
Ten flag bits per bar [apexdata; CAT §1]:

| Bit | Name | Meaning | `clean=True` drops | Causal? |
|---|---|---|---|---|
| 1 | ohlc_bad | H < max(O, C), L > min(O, C) or H < L (kept, not repaired) | no | yes |
| 2 | off_contract | print from another contract month (in-out bar or low-volume excursion run) | **yes** | **no** (uses the next bar and the day's median range) |
| 4 | level_shift | open jumps > 4 median bar ranges (≥ 4 ticks) from the previous close: roll or genuine gap | no | yes |
| 8 | gap_before | template-open time missing before this bar | no | yes (needs the template) |
| 16 | thin_day | trading-day volume < 15% of the trailing-20-day or whole-file median | no (`drop_thin`) | **no** (whole day, whole file) |
| 32 | zero_vol | volume = 0 (Bitstamp: filled flat candle) | no | yes |
| 64 | out_of_template | bar outside the nominal session template | no | yes |
| 128 | excluded | inside a declared excluded window (pre-declared rule or R10 post hoc) | **yes** | no (declared after inspection) |
| 256 | stale | tiny-range bar followed by a large gap | **yes** | **no** (looks at the next bar) |
| 512 | partial | derived bar built from < 50% of the typical source coverage | no | yes |

Pre-declared exclusion rules: a vendor 1h file with > 1% off-contract bars is excluded and rebuilt from clean 1m (GC: 12.9%);
3+ consecutive thin days touching a file's start or end become an excluded window. Post-hoc exclusion (R10): M2K 1m/5m/15m
2026-03-08 22:00 → 03-13 20:59 UTC, where the vendor alternated contract months in 1-5 hour blocks [CAT §1, §5.3;
`apexdata.POST_HOC_EXCLUDED`].

**Volume definition** (spec §27): CME vendor volume is exchange volume of the selected contract (so it collapses after an
early switch to a deferred contract: ES and NQ 0.2-0.7% of the previous level at the June/September 2025 switches
[K8-T3 I6]; all eight index roots 0.3-3% of normal volume, the six smaller roots 0.65-2.9% [CAT §0]);
NQL volume is exchange volume (0% zero bars); Bitstamp volume is single-exchange spot volume with filled zero-volume minutes;
FX "volume" in these files is tick volume or absent. On TradingView, `syminfo.volumetype` ∈ {base, quote, tick, n/a} and
"n/a" does not prove there is no volume [atlas 18 F22; reference manual, checked by R10: "n/a" means "there is no
volume or its type is not specified", and only some feeds qualify volume].

### D. Mathematics
- Clean sample S_clean = {bars : flags & (2 | 128 | 256) = 0}; derived bars (≥ 5m) are built only from clean base bars
  [CAT §1].
- Volume trust on the chart (causal): `volOK = SMA_200(1{volume > 0}) ≥ 0.9 ∧ volume ≠ na` [atlas 18 F22; constant
  unvalidated, grade weak].

### E. Data [CAT §5.2-5.7]
- Tick-grid share ≥ 0.999 for every dataset with a defined tick except MNQ_SK (0.79, synthetic window) and EURUSD_D.
- Zero OHLC violations except 47 early VIX rows.
- Bitstamp zero-volume share by year: 2012 95%, 2013 39%, 2014-16 24-33%, 2017 8%, 2018-19 3-4%, 2020-26 0.3-4% → use
  BTC from 2017.
- NQL holes: 38 gaps beyond the template (holidays, e.g. 2023-04-05 18:02 for 5 h).

### F. Implementation
- **Offline:** `load(..., clean=True)` (and `drop_thin=True` where justified); `flags=True` to inspect. Results that depend
  on `clean`/`drop_thin` are reported with and without them [CAT §6.10].
- **Pine (M01):** only causal checks exist live: OHLC sanity, GAP (|O − C[1]| > 4·A[1]), HOLE (> 4 h break inside a
  session), volume trust, `chart.is_standard` [ARCH M01]. Off-contract prints cannot be detected live from one feed.

### G. Reliability
The flags were validated against cross-source references (CAT §5.3-5.5) and red-teamed; off-contract detection catches thin
interleaving reliably and normal-volume interleaving poorly (the M2K case).

### H. Failure
- Using an offline flag as a live feature (lookahead).
- Treating a level_shift as a data error and repairing it: it can be a real gap.
- Interpreting Bitstamp zero-volume flats as quiet trading.

### I. Validation
Owned by the data lab (selftest, cross-checks). For Phase 6: report each headline with `clean=False` as a sensitivity where
off-contract bars exist in the window [VP §5.11]. Not run here.

### J. APEX integration
Offline flags as sample filters: **INCLUDE-CORE** (research). Live M01 causal checks (GAP, HOLE, OHLC, volume trust,
standard chart): **INCLUDE-CORE**. Offline flags as live features: **EXCLUDE**.

### K. Sources
[CAT §1, §5.2-5.7, §6.10, R10]; `apexdata.py` flag constants and `POST_HOC_EXCLUDED`; atlas 18 F22; [ARCH M01].

---

## 4. Session-aware resampling

### A. Concept
Higher-timeframe bars must be built the way the exchange's session is structured. A CME 4h bar that starts at 00:00 UTC mixes
the end of one trading day with the start of the next, and shifts by an hour twice a year with DST; a session-anchored bar
does not.

### B. Foundation
CME Globex equity-index and most futures trade Sunday-Friday 18:00-17:00 New York with a daily halt 17:00-18:00
[apexdata `SESSIONS["CME_GLOBEX"]`; times verified against the data's own template, not against the exchange page, which
was not opened: CAT §5.1 shows 0.000 out-of-template bars in both DST regimes]. A trading day is labelled by the date on which
it ends (Pine `time_tradingday` convention [atlas 18 F22]; Pine v6 reference manual, official documentation, checked by
R10: "00:00 UTC of the trading day the current bar belongs to", and the manual's example notes that "the Friday session
starts on Thursday").

### C. Mechanism
`apexdata.bin_start(time_ms, tf, session, anchor='session')` assigns each base bar to a bin that starts at the session
anchor of its trading day; `resample(df, tf, session)` aggregates O = first, H = max, L = min, C = last, V = sum; bars from
less than half the typical coverage are flagged partial (bit 512) [apexdata; CAT §1].

### D. Mathematics
For a bar at time τ with trading-day anchor a(τ) (18:00 New York local time, converted with the IANA zone, so its UTC value
moves with DST): `bin(τ) = a(τ) + ⌊(τ − a(τ))/Δ⌋·Δ`. CME 1h bins start on the hour (18:00, 19:00, …, 16:00); 4h bins at
18-22-02-06-10-14 New York, the last one covering 14:00-17:00 (3 h, a short bin by construction); 1D = the trading day.
Crypto: anchors at UTC multiples; FX: 17:00 New York.

### E. Data
- Anchor check against the vendor's own higher-timeframe files: ES 4h 98.5% of 1,636 matched bars agree (mismatches cluster
  in March-April 2026); ES 1D 94.8% of 270 days (R10 re-run) [CAT §1].
- Consequence measured in E16: hourly bars are not aligned to 09:30 ET, so an opening-range setup cannot exist on 1h
  [E16 A.2].
- No K8 test on resampling.

### F. Implementation
- **Offline:** `apexdata.resample`, `session_frame(time_ms, session)` (trading day, session minute, segment, UTC offset).
- **Pine:** HTF bars come from `request.security(..., tf, ...)` with `[1]` + `lookahead_on` (no repaint) [atlas 18];
  in-script aggregation (e.g. an hourly true range on a 5m chart for gap statistics) must reset on `timeframe.change("60")`,
  which follows the exchange session. Whether TradingView's own 4h bars for CME symbols are session-anchored is
  **unverified** here (no platform access); the vendor's 4h files are.

### G. Reliability
High for the offline implementation (98.5% agreement with an independent vendor aggregation). Platform alignment unverified.

### H. Failure
- Clock-anchored (UTC) bins for a session market: bins straddle the halt and change composition at DST.
- Treating the short last bin of a session (14:00-17:00) as a full 4h bar in range statistics.
- Holiday sessions produce partial days; derived daily ranges from them are not comparable.

### I. Validation
**K8-X11 · Platform bar alignment.** On TradingView (user-run; not possible here): export ES 4h and 1D for one quarter and
compare with `apexdata.resample` of the same window. *Pass:* ≥ 98% identical OHLC on non-holiday bars. Listed in VP §6.3
style as an in-platform checklist item.

### J. APEX integration
Session-anchored aggregation and trading-day labelling: **INCLUDE-CORE** (M12 Session Engine, M02). Clock-anchored bins for
session markets: **EXCLUDE**.

### K. Sources
`apexdata.py` (`SESSIONS`, `bin_start`, `resample`, `session_frame`); [CAT §1, §5.1]; [E16 A.2]; atlas 18 F22; CME hours:
third-party search summaries only (unverified), consistent with the data's template check.

---

## 5. Roll handling: raw, additive (Panama), tick-rounded additive, ratio

### A. Concept
A futures contract expires; a continuous chart must switch to the next one. The two contracts trade at different prices
(cost of carry), so the switch creates a price step that never traded. Three ways to handle it: leave it (raw), shift all
earlier prices by the step (additive / "Panama" back-adjustment), or scale all earlier prices by the ratio (multiplicative /
ratio adjustment). Each preserves something and breaks something else.

### B. Foundation
- Cost of carry makes the step predictable in sign and size: ES − SPX basis is linear in time to expiry within each contract
  (R² 0.90-0.99) [KB 23 K4-T5]; equity-index roll steps are about +50 to +59 ES points and +229 to +270 NQ points per quarter
  (contango) [CAT §5.5].
- TradingView's back-adjustment is **additive**: earlier contracts are shifted by the difference between the close of the new
  and the old contract on the nearest daily bar to the switch (usually the day before), and it is **off by default** (the
  B-ADJ setting) [verified-web: TradingView help "How can I enable backadjustment for continuous futures?", official
  documentation, opened in this session]. Pine exposes it as `ticker.modify(tickerid, backadjustment = backadjustment.on)`
  [atlas 01, citing the Pine reference].
- Difference vs ratio adjustment trade-offs are widely described in practitioner and educational material [search-summary
  only; not opened]; K8-T3 measures them directly on our data instead.

### C. Mechanism
- **Raw:** honest prices of the contract held at each time, a fake step at each switch. Every statistic that spans the step
  (ATR, swing levels, distances to old levels, returns) is contaminated.
- **Additive:** P^adj_t = P_t + Σ_{switches after t} size_j. Price *differences* within the adjusted history are exact; levels
  are fictitious (and can become negative far back); percentage returns of old bars are distorted because the denominator
  changed.
- **Additive, tick-rounded:** sizes rounded to the tick, so the tick grid survives.
- **Ratio:** P^adj_t = P_t · Π_{switches after t} f_j with f_j = (C_prev + size_j)/C_prev. Log returns are exact; point
  distances and ranges of old bars are scaled; prices leave the tick grid.

### D. Mathematics (identities verified in K8-T3)
- I1 (additive): ΔC^adj_t = ΔC_t for every non-switch bar ⇒ TR and ATR are identical wherever the raw roll gap does not enter.
  The raw gap enters Wilder ATR through the RMA: `A_t = A_{t−1} + (TR_t − A_{t−1})/14`, so a one-bar excess e decays as
  `e·(13/14)^k`; bars to fall below a relative excess r: `k ≈ ln(r/e₀)/ln(13/14)`.
- I2 (ratio): Δln C^adj_t = Δln C_t exactly.
- I3 (additive): old-bar simple return error `ΔC/(C + Σ sizes) vs ΔC/C`, relative error ≈ Σ sizes / C.
- I4 (ratio): old-bar ranges scaled by the cumulative factor Π f_j; tick-grid share of old bars ≈ 0.
- I5 (additive with non-tick sizes): old bars leave the grid; rounding sizes to ticks restores it.
- Roll step in chart-ATR units scales with timeframe: with ATR ∝ (bar minutes)^b, b ≈ 0.548 [KB 23 K4-T1],
  `step/ATR_tf ≈ (step/ATR_1h)·(60/tf_min)^0.548` (derived, L2): about ×3.9 on 5m, ×2.1 on 15m, ×0.47 on 4h. The guard
  tests the open *gap*, so apply the law to the measured 1.37-5.43 ATR1h open gaps (the step sizes themselves are
  1.97-4.88 ATR1h). That gives about 5-21 ATR on 5m and 2.9-11.6 ATR on 15m: the 4·ATR guard would catch 6 of the 8
  switches on 15m, missing the two small-gap 2026-03 ones. On 4h it gives 0.6-2.5 ATR, and the guard would catch none.
- **Test of the scaling law (R10-R4; pre-registered in `R10_PREREG.md`, script `r10_redteam.py`).** At the 2026-03-15 22:00 UTC
  switch, raw vendor files for ES, NQ, YM, RTY, MES, MNQ and MYM were used, with gap = O_switch − C_prev and ATR = Wilder 14 at
  the bar before. M2K switched on 2026-03-08 and is reported but not counted. GAP > 4·ATR fired on 1m 7/7, 5m 6/7, 15m 0/7
  and 1h 0/7. Gap/ATR was 11.5-28.2 on 1m, 3.5-8.1 on 5m, 1.4-3.3 on 15m and 0.7-1.8 on 1h. All three pre-registered checks
  passed: 5m fire share ≥ 75%, 1h ≤ 25%, and 5m within ×2 of the law's prediction for 7 of 7 roots. The observed 5m values
  are 1.16-1.35× the prediction (e.g. ES 6.53 vs 5.35, NQ 7.89 vs 5.85), so the 0.548 exponent slightly under-predicts on
  the way down. This is one switch, a weekend gap. Whether the guard fires depends on that switch's gap, which includes the
  market's move over the break. A switch whose step is offset by the move is missed even on 5m (RTY here). Not tested:
  the twin-request detector (K8-X12).

### E. Data — results [K8-T3] (vendor NQ and ES 1h, 2025-03-21 → 2026-04-15; confirmed roll tables; n = 6,271 / 6,270 bars)

| Switch (UTC) | Size (points) | Size / ATR1h | Open gap / ATR1h | ATR excess at switch → after 14 bars | Bars to < 1% (theory) | Spurious swing highs jumped | Volume after / before |
|---|---|---|---|---|---|---|---|
| NQ 2025-06-08 22:00 | +229.25 | 3.15 | 3.24 | 14.4% → 8.6% | 41 (37) | 1 | 0.007 |
| NQ 2025-09-01 00:00 | +234.25 | 4.20 | 4.43 | 30.3% → 15.3% | 44 (47) | 2 | 0.002 |
| NQ 2025-12-14 23:00 | +270.17 | 2.81 | 2.71 | 13.4% → 7.6% | 38 (36) | 0 | 0.62 |
| NQ 2026-03-15 22:00 | +230.50 | 2.10 | 1.50 | 9.6% → 4.6% | 37 (31) | 0 | 0.55 |
| ES 2025-05-22 00:00 | +54.85 | 2.90 | 3.03 | 21.5% → 8.1% | 40 (42) | 0 | 0.003 |
| ES 2025-09-01 00:00 | +51.47 | 4.88 | 5.43 | 36.0% → 16.2% | 46 (49) | 2 | 0.002 |
| ES 2025-12-14 23:00 | +58.65 | 3.22 | 3.10 | 17.3% → 9.7% | 39 (39) | 0 | 0.67 |
| ES 2026-03-15 22:00 | +49.56 | 1.97 | 1.37 | 8.1% → 3.8% | 35 (29) | 0 | 0.62 |

Pre-registered identities:
- **I1 Δclose: PASS** (max |difference| 0.0 on non-switch bars, both roots).
- **I1 "ATR identical outside the 14 bars after a switch": FAIL** — a pre-registration error (Wilder's RMA has infinite
  memory). Max relative difference outside 14 bars: NQ 15.3%, ES 16.2%; the measured decay matches (13/14)^k (table).
- **I2: PASS** (max |Δlog difference| 1.8e-15).
- **I3: as predicted.** Max relative error of old-bar simple returns: NQ 5.5% (median in the first quarter 4.59%; predicted
  Σ sizes / price 4.63%); ES 4.2% (3.64%; predicted 3.63%).
- **I4: PASS.** Ratio tick-grid share of old bars 0.0; old-bar range scale 1.009-1.041 (NQ), 1.007-1.034 (ES).
- **I5: PASS.** Panama with the vendor's non-tick sizes: tick-grid share of old bars 0.0; Panama-tick 1.0; raw 1.0. All four
  ES sizes and the last two NQ sizes are not tick multiples (they are residual estimates, ±0.1% of price [CAT §5.5]).
- **I6: FAIL for NQ** (prediction: ≥ 1 spurious crossing at each of the 4 switches; observed at 2 of 4). Spurious crossings
  are all of swing *highs* (contango steps are upward), i.e. raw charts show buy-side pools "taken" at the roll.

Vendor timing [CAT §0]: the June and September 2025 switches were early (ES about 3 weeks, mid-session; others 4 days and
about 1.5 weeks) onto a deferred contract at 0.2-0.7% of normal volume for 4-16 trading days (ES and NQ; 0.3-3% across all
eight index roots [CAT §0]); December and March were at the
Sunday open with normal volume ratios. TradingView's own roll dates are not guaranteed to match either the vendor's or
NQL's [CAT §6.4].

### F. Implementation
- **Offline:** `apexdata.load(id, tf, adjust='panama')` (warns for roots with incomplete tables: M2K, YM, RTY, GC, SI, SIL, CL
  [`PANAMA_CAVEATS`]); for 1m-derived files the bar containing a switch is left unadjusted (mixed bar); for vendor 1h files
  bars with time < switch time are adjusted [apexdata]. K8-T3's `t3_rolls.py` builds RAW / PANAMA / PANAMA_TICK / RATIO and
  checks I1-I6; reusable as a regression test.
- **Pine (M01):** two options.
  1. Recommend that users enable back-adjustment (B-ADJ) on continuous futures; then levels and ATR are clean, and the
     displayed prices of old bars are fictitious (documented).
  2. Detect rolls on raw charts with the atlas 01 twin request: `cAdj = request.security(ticker.modify(syminfo.tickerid,
     backadjustment = backadjustment.on), timeframe.period, close)`, `adjD = close − cAdj`, `rollJ = Δ adjD`,
     `rollBar = |rollJ| > 2·mintick` (inert on an already-adjusted chart). Because TradingView's adjustment is additive
     (verified above), adjD is constant between switches, so the detector should have no false positives on ordinary bars
     (derived, L2; untested on the platform). Cost: one
     request. On a roll bar: suppress structure events for that bar and the next two, exclude it from ledgers, and either
     add rollJ to stored levels or retire them [atlas 01].
  The architecture's v1 relies on the GAP guard only [ARCH §12.2 Q row]; K8-T3 shows this misses 6 of 8 vendor rolls on 1h
  and lets the ATR excess (up to 36%) and spurious pool crossings through. See §11 decision.

### G. Reliability
The identities are exact; the contamination sizes are measured on 8 switches of two roots in one year, with vendor timing that
differs from TradingView's. The direction of every conclusion is general (carry steps always exist); the sizes are
instrument- and date-specific.

### H. Failure
- Ratio adjustment for a tick-level engine (equal highs, one-tick sweeps, round numbers) — nothing is on the grid any more.
- Panama levels used as "real" prices (round-number tests, displayed prices of old bars): they are shifted by the sum of
  later steps (up to about 4-5% of price over a year here, much more over decades).
- Panama with non-tick sizes: tick equality tests fail on all old bars; round sizes to the tick.
- Back-adjusted history changes at every new roll (all earlier bars shift): stored absolute levels from before a reload no
  longer match.
- Negative prices far back in additive series (e.g. crude oil) break percentage formulas; guard divisions [atlas 18 F22].
- A detector keyed on the 4·ATR open gap: misses most rolls on ≥ 1h, misses small-gap switches on 15m (0 of 7 roots at the
  2026-03 switch [R10-R4]) and occasionally on 5m, and also fires on genuine large gaps.

### I. Validation (pre-registered for Phase 6; not run here)
**K8-X12 · Roll detector on TradingView-style data.** On the vendor ES/NQ/MES/MNQ/MYM 1h and 5m files (raw) and their Panama
twins: apply the twin-request rule (rollJ from raw − adjusted) and the GAP rule. *Prediction:* twin rule detects 100% of
confirmed switches with 0 false positives; GAP rule detects ≤ 25% on 1h and ≥ 75% on 5m (from the scaling law; the GAP half was checked on one switch by R10-R4,
1h 0/7 and 5m 6/7). *Pass:*
both predictions hold; otherwise report the miss rates.

### J. APEX integration
- Additive back-adjusted data for all level and ATR computations: **INCLUDE-CORE** (M01/M02; user guide recommends B-ADJ).
- Twin-request roll detector with suppression and ledger exclusion on roll bars: **INCLUDE-CORE** (M01), because the GAP
  guard alone is insufficient on ≥ 15m [K8-T3 I6; R10-R4: 15m 0 of 7 roots at the 2026-03 switch].
- Roll-step notice ("contract switch: +230 points, 2.1 ATR; levels before it are on the old contract"): **INCLUDE-OPTIONAL**
  (M01/M25) [KB 23].
- Ratio-adjusted series: **RESEARCH-ONLY** (long-horizon return statistics offline). Ratio adjustment for chart levels:
  **EXCLUDE**.
- Tick-rounded additive sizes in research files: **INCLUDE-CORE** (offline tooling; recommended change to apexdata, not made
  here).

### K. Sources
[K8-T3] `t3_rolls.py` → `out/t3_rolls.json`; TradingView help center, back-adjustment article [verified-web; official
documentation]; [CAT §0, §5.5, §6.4]; `apexdata.PANAMA_CAVEATS`; [KB 23 §5, K4-T1, K4-T5]; atlas 01 roll handler (Pine
reference citations there, official documentation, not opened in this session); [ARCH §12.2].

---

## 6. Time zones, DST and the definition of "day"

### A. Concept
"Previous day high/low", "today's open", session windows and daily ATR all depend on where a day starts. A futures trading
day starts at 18:00 New York on the previous calendar date; a UTC day, a New York calendar day, a regular-trading-hours (RTH)
day and a day in the chart's display time zone all start elsewhere. Spec §14: never hardcode local time.

### B. Foundation
- Pine: `syminfo.timezone` is the exchange's IANA zone, and calendar functions default to it; IANA strings handle DST,
  fixed "UTC-4" strings do not; `time_tradingday` marks the trading day of overnight sessions [atlas 18 F22, citing the Pine
  manual (official documentation; not opened in this session)].
- Day boundaries for prior-day levels should use the exchange session (`timeframe.change("D")`), never the chart's or the
  user's local time [atlas 18 F22].

### C. Mechanism
With the Globex day G = [18:00 ET on d − 1, 17:00 ET on d), the evening session (18:00-24:00 ET) belongs to the next day.
- A **New York calendar day** puts that evening into the *same* date, so "yesterday" ends at midnight and the evening's
  extremes move to the wrong day.
- A **UTC day** ends at 19:00/20:00 ET; on Monday the latest complete UTC day is Sunday, which holds only the Sunday-evening
  stub (about 1-2 hours).
- **RTH** (09:30-16:00 ET) ignores the overnight session entirely.
- A **chart zone such as UTC+4** (no DST) ends its day at 15:00/16:00 ET, inside RTH; Monday's "previous day" is Friday's
  last hours.

### D. Mathematics
For definition X and evaluation time τ_d (the 09:30 ET bar of G-day d): `PDH_X(d) = max{H_b : b ∈ X-day x*}`, x* = the most
recent complete X-day whose end ≤ τ_d. Compared with PDH_G(d) = max high of G-day d − 1. Measured: share of days with
PDH_X ≠ PDH_G; share with |PDH_X − PDH_G| > 0.25·ATR_D (ATR_D = Wilder ATR14 of G-day ranges up to d − 1); quantiles of the
difference in ATR_D; day-block bootstrap 95% CIs (block 5 days, B = 2,000).

### E. Data — results [K8-T4] (NQL 1m, G-days from 2023-01-17, n = 749 days; days whose reference day has < 600 bars skipped)

| Definition | PDH ≠ G [95% CI] | Prediction | PDH differs by > 0.25 ATR_D | PDH p90 (ATR_D) | PDL ≠ G | PDL > 0.25 ATR_D | Monday / Tue-Fri PDH ≠ G |
|---|---|---|---|---|---|---|---|
| U = UTC day | 0.363 [0.340, 0.387] | ≥ 0.20 **PASS** | 0.104 | 0.29 | 0.375 | 0.159 | 1.00 / 0.21 |
| N = NY calendar day | 0.494 [0.465, 0.525] | ≥ 0.10 **PASS** | 0.121 | 0.31 | 0.479 | 0.190 | 1.00 / 0.37 |
| R = RTH 09:30-16:00 | 0.455 [0.422, 0.493] | ≥ 0.25 **PASS** | 0.116 | 0.28 | 0.513 | 0.172 | 0.39 / 0.47 |
| D4 = UTC+4 chart day | 0.370 [0.339, 0.401] | ≥ 0.50 **FAIL** | 0.127 | 0.34 | 0.352 | 0.158 | 0.87 / 0.25 |
| C = Chicago calendar day (EXPLORATORY, added) | 0.507 [0.479, 0.538] | none | 0.124 | 0.32 | 0.490 | 0.195 | 1.00 / 0.39 |

- When a definition differs, the median difference is 0.12-0.14 ATR_D for PDH and 0.16-0.20 ATR_D for PDL.
- D4 failed its prediction because, Tuesday-Friday, the D4 day differs from G only by the last 1-2 hours of each Globex day
  (16:00-17:00 ET in summer, 15:00-17:00 ET in winter): it adds those hours of day d − 2 and drops those of day d − 1, and
  the day's high is rarely set there (25% differ). The boundary is inside RTH only in winter, and then in its last hour; the
  pre-registration had assumed a mid-session cut.
- The Monday rows show the weekend mechanism: U, N and C "previous days" on Monday are the Sunday-evening stub (1-2 h in
  UTC, 6 h in New York, 7 h in Chicago; 100% different); D4's is Friday's last 1-2 hours (87%).

### F. Implementation
- **Offline:** `apexdata.session_frame(time_ms, 'CME_GLOBEX')` gives the trading day; `load(..., tz=...)` only changes the
  display column.
- **Pine:** prior-day levels from the exchange daily bar: `request.security(syminfo.tickerid, "D", high[1],
  lookahead = barmerge.lookahead_on)` (non-repainting idiom [atlas 18]) or an in-script accumulator reset on
  `timeframe.change("D")`; `time_tradingday` to label days; session windows with IANA zones ("America/New_York") and the
  arithmetic overlap test [atlas 18 F22]. The label must state the definition ("PDH (Globex day)"); an RTH variant uses
  `time(timeframe.period, "0930-1600", "America/New_York")` membership.
- *Official-documentation checks (Pine v6 reference manual, docs mirror read by R10):*
  - `time_tradingday` is "00:00 UTC of the trading day the current bar belongs to".
  - `ticker.modify`'s `settlement_as_close` parameter "specifies whether a futures symbol's **close** value represents the
    actual closing price or the settlement price on '1D' and higher timeframes". It is documented as affecting the close
    only. PDH/PDL taken from the daily high/low should therefore not depend on it (L4 from the wording; not tested on the
    platform). A level or ATR that uses the daily close does depend on it.
- Still **unverified** (no platform access): whether TradingView's daily bar for CME continuous futures spans exactly the
  Globex day.

### G. Reliability
Strong for NQ 2023-2025 (749 days, both DST regimes, tight CIs). Other instruments with the same session template should
behave alike; instruments with different sessions (grains, livestock, cash indices, 24/7 crypto) need their own template.

### H. Failure
- Any "previous day" computed from UTC or the chart zone on a Globex market: wrong on 36-49% of days, materially (> 0.25
  daily ATR) on 10-13% (PDH) and 16-20% (PDL).
- Fixed UTC offsets in session strings break twice a year at DST, and in the weeks when the US and Europe change on
  different dates (March and October/November) [atlas 18 F22; CAT §6.2].
- On 24/7 crypto there is no exchange day; the convention (UTC day) must be stated, and users in other zones see different
  "days" on other platforms.

### I. Validation (pre-registered for Phase 6; not run here)
**K8-X13 · Day-definition conformance.** SUT-R and the Pine engine on ES/NQ 1h and 5m: PDH/PDL pools must equal the Globex
trading-day high/low of d − 1 on 100% of days, including Mondays, holidays and the DST-mismatch weeks. *Pass:* 0 mismatches
in SUT-R; the Pine leg is checked by the user in-platform (VP §6.3).

### J. APEX integration
Exchange trading day for every daily level, with the definition in the label: **INCLUDE-CORE** (M12, M04 pools, M07). IANA
zones everywhere: **INCLUDE-CORE** (M12). RTH prior-day levels as a separately labelled option: **INCLUDE-OPTIONAL**.
Chart/local/UTC day boundaries for session markets: **EXCLUDE**.

### K. Sources
[K8-T4] `t4_dayhl.py` → `out/t4_dayhl.{csv,json}`; atlas 18 F22 (Pine time functions, IANA zones, overlap test); atlas 01
(session templates, DST); [CAT §5.1, §6.2]; apexdata `SESSIONS`.

---

## 7. Survivorship and corporate actions

### A. Concept
Survivorship bias: testing only on instruments that exist today (or exchanges that survived) excludes those that failed.
Corporate actions (splits, dividends, symbol changes) change a stock's price series without any trade.

### B. Foundation
- Continuous futures do not suffer stock-style survivorship (the contract chain continues), but the choice of roots — today's
  liquid CME products — is a mild selection [CAT §6.1].
- Single-exchange crypto (Bitstamp) is a surviving venue; failed venues and delisted coins are absent [CAT §6.1, general
  knowledge].
- Stocks: an unadjusted series shows a split as a price jump; a split-adjusted series rescales history; dividend adjustment
  changes levels further back. Pine provides `request.splits()` and `request.dividends()`, and `ticker.modify`/`ticker.new`
  accept an `adjustment` argument (`adjustment.none`, `adjustment.splits`, `adjustment.dividends`) [Pine v6 reference
  manual, official documentation; existence verified by R10 in the docs mirror, behaviour not tested].

### C. Mechanism
APEX makes no cross-sectional selection (it runs on whatever chart the user opens), so survivorship cannot bias a ranking of
instruments inside the product. It biases **research claims**: "works across assets" tested on survivors, and buy-and-hold
baselines on assets that went up.

### D. Mathematics
For a split with ratio k at time s: unadjusted P_t for t < s is k× the adjusted value; ATR and ranges scale by the same k, so
ATR-normalised quantities are invariant across the split *except* for bars whose window straddles s (the jump enters TR,
exactly like a roll gap, §5.D).

### E. Data
The lab holds no equity universe; the only single stock is GOOG daily 2004-2013, a survivor chosen after the fact
[CAT §0, §6.1]. No K8 test. **No equity or ETF generalisation is possible from this lab.**

### F. Implementation
- **Pine:** treat a split jump like a roll gap (M01 GAP flag catches multi-ATR jumps); recommend split-adjusted charts (the
  TradingView default for stocks is believed to be split-adjusted: general knowledge, **unverified**).
- **Offline:** any future equity test must use a point-in-time universe with delisted names and corporate-action files
  (not available).

### G. Reliability
Not measured; the statements are mechanisms, not results.

### H. Failure
Claiming cross-asset validity from futures and BTC alone; using GOOG as evidence for equities; unadjusted stock charts
feeding level-based logic across a split.

### I. Validation
**K8-X14 · Equity extension (data need).** Requires point-in-time constituents with delistings and corporate actions. Not
possible with current data; listed as a data gap [CAT §10].

### J. APEX integration
Universality claims limited to the tested asset classes: **INCLUDE-CORE** (documentation). Split/dividend handling via the
gap guard and adjusted charts: **INCLUDE-OPTIONAL** (M01). Equity-specific validation: **RESEARCH-ONLY** (data gap).

### K. Sources
[CAT §0, §6.1, §10]; general knowledge (educational) for split mechanics and platform defaults (unverified); Pine v6
reference manual for the request and adjustment identifiers (official documentation, docs mirror, R10).

---

## 8. Missing periods, holidays and partial sessions

- Holidays appear as short sessions or holes; NQL is truncated after 2025-12-11 20:52 New York; Bitstamp has outages,
  including 13 days in 2026-09/10, and 8 windows ≥ 4 h are excluded [CAT §4.1, §6.5].
- Research rule: flatten trades at gaps > 4 h and at segment breaks (rolls, holes) [E16 A.1/A.4]; skip partial reference
  days (K8-T4: < 600 bars).
- Pine rule: HOLE (> 4 h break inside a session) and GAP flags reset scenario state and block markers whose horizon crosses
  them (N3) [ARCH §12.3].
- Not separately tested here; VP §4.3 tests 6, 9-11 (large gap, overnight, DST, holiday) cover the engine.

---

## 9. Provenance card (template for every dataset and every result)

```
dataset:            <ID> (<instrument>, <venue>)       source: <repository/API>, commit <sha>, fetched <date>
licence:            <licence or "none: research use only">
symbol mapping:     <vendor symbol> -> <ID>; contract selection: <front/volume roll/undocumented>
coverage:           <start> -> <end> (UTC, bar-open stamps); bars per tf; holes: <n> (> template threshold)
session template:   <name> (<IANA zone>, segments), trading-day label = session end date; template check: <share>
time zone:          storage UTC; display <zone>; DST verified in both regimes: <yes/no>
bar label check:    open-labelled (method: <1s aggregation / lag correlation>)
contract adjustment: <raw / panama / panama_tick / ratio>; roll table: <n confirmed>, caveats: <PANAMA_CAVEATS>
volume definition:  <exchange contract volume / single-venue / tick / none>; zero-volume share: <x%>
cleaning:           clean=<bool>, drop_thin=<bool>; flags dropped: <bits>; pre-declared exclusions; post-hoc exclusions
corporate actions:  <n/a / split-adjusted / dividend-adjusted>
cross-source checks: <pair: lag-0 corr, level offset>
hashes:             raw <sha256>, standardised <sha256>, loader version <sha256>
known biases:       <survivorship, period concentration, vendor dependence, ...>
permitted uses:     <tests it can support>; forbidden: <tests it cannot>
```

Every Phase 6 result references the cards of the datasets it uses plus the script hash and seed (BACKTESTING §8).

---

## 10. Deviations from the pre-registration (T3, T4)

1. **T3 I1 ATR claim** was mis-specified (RMA memory); reported as FAIL with the corrected decay law, not re-defined.
2. **T3 RATIO construction:** a leftover placeholder loop in the first draft of `t3_rolls.py` was removed before the run;
   the factor f = (C_prev + size)/C_prev is applied cumulatively to all earlier bars, as pre-registered.
3. **T4 definition C** (Chicago calendar day) was added as EXPLORATORY; no prediction, no decision depends on it.
4. **T4 N-day end** was simplified in code to `Timestamp(d, NY) + 1 day` before the run; same definition.
5. CME hours page not opened (host outside the allowed network); session times rest on the data's template check.

---

## 11. Ranked recommendations for APEX

| # | Feature | Decision | Module | Evidence | Rationale |
|---|---|---|---|---|---|
| 1 | Exchange trading day (Globex) for all daily levels; definition in the label | INCLUDE-CORE | M12, M04, M07 | L2 [K8-T4] | other definitions differ on 36-49% of days |
| 2 | IANA zones only; no fixed offsets; no chart/local day boundaries | INCLUDE-CORE | M12 | L2 [K8-T4], atlas 18 F22 | DST and weekend stubs |
| 3 | Additive back-adjusted data (B-ADJ) for levels and ATR | INCLUDE-CORE | M01, M02 | L2 [K8-T3 I1-I2], verified TV method | preserves point distances and ATR exactly |
| 4 | Twin-request roll detector, suppression and ledger exclusion on roll bars | INCLUDE-CORE | M01 | L2 [K8-T3 I6] | GAP guard misses 6 of 8 rolls on 1h, and 7 of 7 roots on 15m at the 2026-03 switch [R10-R4]; ATR excess up to 36%; spurious pool crossings |
| 5 | Roll-step notice | INCLUDE-OPTIONAL | M01, M25 | [KB 23] | user awareness |
| 6 | Ratio-adjusted series | RESEARCH-ONLY | offline | L2 [K8-T3 I2, I4] | exact log returns, off-grid levels |
| 7 | Tick-rounded additive sizes in research files | INCLUDE-CORE (tooling) | apexdata | L2 [K8-T3 I5] | restores the tick grid |
| 8 | Session-anchored resampling | INCLUDE-CORE | M02, M12 | L2 [CAT §1] | consistent bins across DST |
| 9 | QC flags as offline sample filters only; results with and without | INCLUDE-CORE (research) | — | L3 [CAT §6.10] | flags look ahead |
| 10 | Live causal data checks (GAP, HOLE, OHLC, volume trust, standard chart) | INCLUDE-CORE | M01 | [ARCH M01] | honesty gates |
| 11 | Provenance cards, hashes, `syminfo` block in Debug | INCLUDE-CORE / OPTIONAL | Phase 6 / M26 | [CAT] | reproducibility |
| 12 | RTH prior-day variant (labelled) | INCLUDE-OPTIONAL | M04 | L2 [K8-T4] | differs from Globex on 46% of days; some users want it |
| 13 | Mixing adjusted and unadjusted sources in one comparison; ratio-adjusted chart levels; UTC/chart-day boundaries on session markets | EXCLUDE | — | L2 | measured distortions |
| 14 | Equity / ETF generalisation | RESEARCH-ONLY | — | data gap | no point-in-time universe |

---

## 12. Open issues

1. TradingView's roll dates and daily-bar definition for CME continuous symbols are not verified (no platform access); the
   vendor's switches were early and irregular.
2. The CME trading-hours page was not opened (network); hours rest on the data template check and third-party summaries.
3. ATR roll contamination on raw charts (35-46 bars on 1h) is not handled by the v1 architecture's GAP-only guard.
4. Panama sizes in the loader are not tick-rounded (ES all four, NQ two of four switches are residual estimates).
5. NQL's undocumented adjustment leaves a 15-point unexplained level difference vs vendor NQ.
6. No equity universe, no order flow, no perpetual OHLCV: those features cannot be validated.
7. Pine split/dividend functions exist (R10, reference manual). Their behaviour and the stock-chart default adjustment are
   unverified here.

---

## 13. Sources

| Source | Type | How verified |
|---|---|---|
| TradingView help center: "How can I enable backadjustment for continuous futures?" | official documentation | opened in this session |
| `apex/research/DATA_CATALOG.md` (§0-§11, R10) | project data record | read in this session |
| `apex/validation/python/apexdata.py` | project code | header, flags, caveats, sessions read in this session |
| `apex/MARKET_KNOWLEDGE_BASE/01_market_mechanics.md`, `18_pine_v6_implementation.md` F22 | project atlas (Pine statements cite the official manual, opened by the atlas pass, not in this session) | relevant sections read in this session |
| `apex/APEX_KNOWLEDGE_BASE/23_FUTURES/FUTURES.md` §5 | project KB | read in this session |
| [K8-T3, T4] | tests of this key | `apex/validation/python/kb/K8_signal_bt_data/` |
| CME Globex trading hours | official documentation | **not opened** (host blocked); third-party search summaries only; consistent with the data template check |
| Difference vs ratio back-adjustment trade-offs | educational / practitioner | search summaries only; not opened; superseded by K8-T3 measurements |
| Split/dividend mechanics, platform stock defaults | general knowledge | unverified |
| Pine v6 reference manual: `time_tradingday`, `syminfo.current_contract`, `syminfo.volumetype`, `ticker.modify` (`backadjustment`, `settlement_as_close`, `adjustment`), `request.splits`, `request.dividends` | official documentation | opened by R10 in the local docs mirror (pine-script-reference Variables/Functions/Constants) |

---

## Red-team review (R10)

Reviewer: R10 independent red team, 2026-12-10. Verdict for this document: **pass with fixes**. K8-T3 and K8-T4 reproduce
byte for byte. The roll-guard scaling claim was tested on new data and holds in direction, but it overstated the coverage on
15m. One volume figure was over-generalised from two roots. Several "unverified" Pine items are now verified against the
official reference. The new test was pre-registered in `apex/validation/python/kb/K8_signal_bt_data/R10_PREREG.md` (sha256
`738bed4a…`, hashed 2026-12-10T18:49:47Z before running). Code is `r10_redteam.py` (function `r4`); output is
`out/r10_redteam.{json,log}`.

### Changes made
1. **§0 row 4, §5.D, §5.H, §5.I, §5.J, §11 row 4, decisions paragraph:**
   - "1.4-5.4 ATR1h steps" were open *gaps*; the step sizes are 1.97-4.88 ATR1h.
   - "3-12 ATR on 15m … would catch nearly all" becomes 2.9-11.6 ATR, 6 of 8 by the law, with the two 2026-03 switches
     missed.
   - The R10-R4 result is added, and "insufficient on ≥ 1h" becomes "≥ 15m".
2. **§0 row 6, §3.C, §5.E:** "0.2-0.7% of the previous volume" holds for ES and NQ only [K8-T3]. Across the eight index
   roots CAT §0 gives 0.3-3% (the six smaller roots 0.65-2.9%).
3. **§6.F:** checked in the official Pine v6 reference manual:
   - `settlement_as_close` is documented as changing only the daily **close** of futures on 1D and higher timeframes. So
     daily-bar PDH/PDL should not depend on it (L4 from the wording), but close-based values do.
   - `time_tradingday` is quoted.
   - Whether TradingView's CME daily bar spans exactly the Globex day remains unverified.
4. **§4.B, §2.F, §3.C:** citations to the reference manual added for `time_tradingday` (including the "Friday session
   starts on Thursday" note), `syminfo.current_contract` and `syminfo.volumetype`.
5. **§7.B, §7.K, §12 item 7, §13:** `request.splits()`, `request.dividends()` and the `adjustment.*` constants exist (were
   "unverified"); their behaviour and the stock-chart default remain unverified. A §13 row for the reference manual was
   added.

### Reproduced
- **K8-T3 and K8-T4 re-run** in a scratch copy (apexvenv: Python 3.13.18, numpy 2.5.5, pandas 3.1.1, scipy 1.18.1):
  `t3_rolls.json`, `t4_dayhl.csv` and `t4_dayhl.json` are byte-identical. Every number in the §5.E and §6.E tables
  matches.
- **Lookahead audit:**
  - T3 pivots are confirmed at j + 3 ≤ i − 1 before a crossing is counted.
  - T4's materiality uses ATR_D from days ≤ d − 1, and every day-definition window ends at or before the bar it is
    evaluated on.
  - No leakage found.
- **Maths re-derived (R10-R1):**
  - The ATR excess decays as (13/14)^k: 30.3% falls below 1% after 47 bars, as in the table's theory column for
    NQ 2025-09-01.
  - Roll-step scaling factors 12^0.548 = 3.90, 4^0.548 = 2.14, 0.25^0.548 = 0.468.
- **DATA_CATALOG figures spot-checked:**
  - 0.9986, 0.989 and 0.978 agreement figures; 240.9 / 255.7; 98.5% of 1,636; 94.8% of 270; 12.9%.
  - The commit hashes; 1,048,575 bars / 767 days; 7,842,478 BTC bars; the zero-volume shares; 47 VIX rows.
  - CAT §0 and §5.4 vendor-switch timing and volume ratios.
  - All match, except the volume generalisation fixed above.
- **Official Pine documentation (docs mirror) confirms:**
  - `time_tradingday`, `syminfo.current_contract`, `syminfo.volumetype`.
  - `ticker.modify(tickerid, session, adjustment, backadjustment, settlement_as_close)`, default
    `backadjustment.inherit`; `backadjustment.on` exists.
  - `request.splits`, `request.dividends`.

### New test (R10-R4), result as run
- **Setup:** at the 2026-03-15 22:00 UTC switch, raw vendor 1m / 5m / 15m / 1h files for ES, NQ, YM, RTY, MES, MNQ and MYM
  were used. Gap = O_switch − C_prev (the Friday close); ATR = Wilder 14 at the previous bar. M2K switched on 2026-03-08; it
  was reported and excluded as pre-registered.
- **Guard |gap| > 4·ATR fired on:** 1m 7/7 (11.5-28.2 ATR), 5m 6/7 (3.5-8.1; RTY 3.51 missed), 15m 0/7 (1.4-3.3) and 1h
  0/7 (0.7-1.8).
- **Pre-registered checks, all PASS:**
  - 5m fire share ≥ 75% (86%).
  - 1h ≤ 25% (0%).
  - 5m within ×2 of the scaling prediction from the same switch's 1h gap: 7 of 7. Observed/predicted is 1.16-1.35.

### Residual concerns
- R10-R4 covers one switch, a weekend gap in one quarter. Mid-session vendor switches (ES 2025-05-22) and TradingView's
  own roll dates may behave differently. The twin-request detector (K8-X12) is still untested, on the platform and offline.
- The TradingView back-adjustment help page and the CME Globex hours page were opened by the author (the help page) or not
  at all (CME). R10 did not re-open either.
- The `settlement_as_close` reading for highs and lows comes from the documentation's wording, not a platform test.
- The CME vendor history is short (about one year of 1h for ES/NQ; three months of clean 5m). The roll-contamination sizes
  are instrument- and date-specific, as §5.G says.
- K8-X12 to X14 are not run. There is no equity universe, so survivorship statements remain mechanisms.
