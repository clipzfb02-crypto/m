# K4 asset classes: pre-registration

Written 2026-11-30 by R4a (key K4_asset_classes) BEFORE any test in this folder was run. Only catalog metadata,
file headers and the first two rows of some datasets had been looked at. Priors already read (and therefore not
"discoveries" of this key): MARKET_KNOWLEDGE_BASE/01_market_mechanics.md (R4a-T0..T6: G = ATR/tick values for
6 CME roots, session/weekend/RTH gap sizes for ES/NQ/YM/RTY/GC/CL, roll steps, 6E activity-count vs volume),
study asset_specific.final.md (B1-B6, F1-F4), the data catalog roll table (ES quarterly steps 49.6-58.7 points
measured as ES-SPX basis steps). The SHA-256 of this file is written to `out/prereg.sha256` right after writing.
Deviations are listed in `out/RESULTS.md` under "Deviations".

## 0. Data (fixed)
- Loader: `apex/validation/python/apexdata.py` (`load(id, tf, clean=True)` drops off-contract / excluded / stale bars).
- Futures (TopstepX via cme-futures-ohlc, unadjusted vendor-stitched front contract): every root with a 1m file
  (50 roots incl. micros), window as available (mostly 2026-01-20 .. 2026-04-15). 1h files from the vendor where
  longer (ES, NQ, MES, MNQ, MYM, M2K, SI, SIL: 2025-03-21 .. 2026-04-15; CL, MCL from 2025-06-01).
  GC/MGC/PL 1h: use the files the loader builds from 1m (the vendor 1h file is excluded as interleaved).
- NQL: NQ 1m back-adjusted, 2022-12-26 .. 2025-12-11 (long-history futures).
- BTC: Bitstamp BTC/USD 1m 2012-2026 (spot, single venue). Analyses use 2016-01-01 onward unless stated
  (earlier years are thin and filled with flat candles).
- BTCUSDT_FUNDING (Binance perpetual funding, 2019-09 .. 2026-06) via `load_aux`.
- Spot FX: EURUSD_1H (2017-04 .. 2018-02), EURUSD_15M (2022-10 .. 2023-10), EURUSD_D (2002 .. 2026).
- Cash index / equity: SPX daily 1999-2026, IXIC daily 1999-2018, GOOG daily 2004-2013. No intraday equity,
  no ETF, no options data exist locally: every intraday equity/ETF/options statement is NOT TESTED HERE.
- ATR = Wilder ATR(14) (RMA of true range) unless stated. Every normaliser used for bar t is computed from bars
  <= t-1 (no look-ahead).

## 1. Tests and predictions

### T0 Synthetic/unit checks (must all pass; they are correctness checks, not findings)
- G = ATR/tick is invariant to multiplying price and tick by the same constant; a fixed-point threshold is not.
- Cost of carry: F = S exp((r-q)T) vs the linear form S(1+(r-q)T): error < 0.05% of S for (r-q) <= 5%, T <= 0.25 y.
- Funding annualisation: rate f per 8h -> simple annual 3*365*f; compounding check.
- Roll yield sign: long futures in backwardation earns positive roll yield when spot is unchanged.
- Square-root time scaling: for a simulated Gaussian random walk, ATR(k-bar aggregate)/ATR(1-bar) ~ k^0.5
  (log-log slope in [0.47, 0.53]).

### T1 Scale atlas (descriptive + 3 predictions)
- Per dataset and timeframe (1m 5m 15m 1h 4h 1D): median ATR14 in ticks (G), in bp of price, tick in bp,
  median price, ATR14 x point value (USD per contract), annualised volatility from daily log returns.
- P1.1: at 1h, across the futures roots, max/min of median G >= 10 (fixed tick thresholds cannot be universal).
- P1.2: at 1h, max/min of median ATR in bp across the futures roots >= 5 (fixed % thresholds cannot be universal).
- P1.3: log-log slope of median ATR vs bar minutes over 5m..4h lies in [0.40, 0.60] for >= 80% of roots
  (square-root-of-time scaling as the default timeframe adaptation). 1m excluded (microstructure); 1D excluded
  (session breaks).

### T2 Normaliser stability (core test of "no fixed point thresholds")
- Target y_t = |close_t - close_{t-1}| on 1h bars (daily bars for SPX, EURUSD_D, GOOG).
- Normalisers n_{t-1}: FIXED (constant per instrument), PCT (close_{t-1}), ATR14, ATR100, GM = sqrt(ATR14*ATR100).
- Calibration: on the first 25% of each series, k is the 90th percentile of y/n (so exceedance = 10% in-sample).
  Out of sample: split the remaining 75% into calendar quarters (1h datasets with < 6 quarters: into 4 equal
  chronological blocks); exceedance rate e_q = P(y > k n) per block. Score = mean |e_q - 0.10|.
- Datasets: NQL 1h, BTC 1h (2016+), ES 1h, NQ 1h, SI 1h, CL 1h, EURUSD_D, SPX 1D, GOOG 1D.
- P2.1: ATR14 or GM has a lower score than FIXED on every dataset, and lower than PCT on >= 6 of 9.
- P2.2 (cross-instrument): pool all futures roots at 1h over their common window; one universal k (pooled 90th
  percentile of y/n) per normaliser. Share of roots whose own exceedance lies in [5%, 15%]:
  >= 90% for ATR14, < 50% for PCT. (FIXED cannot be pooled across instruments: units differ.)

### T3 Intraday volatility clock by asset class
- 5m bars; mean squared 5m log return per 30-minute exchange-time slot (New York time for all CME roots;
  UTC for BTC), normalised to sum 1 (a "volatility clock"). Roots with >= 30 trading days.
- Classes: equity index (ES NQ YM RTY NKD), energy (CL NG HO RB), metals (GC SI HG PL), FX (6E 6B 6J 6A 6C 6S 6N
  6M), rates (ZN ZB ZF ZT TN UB), grains (ZC ZS ZW ZL ZM), livestock (HE LE), crypto futures (MBT MET).
  Micros/minis duplicating a parent are excluded from the class statistics.
- P3.1: split-half (first vs second chronological half) Pearson correlation of each root's clock >= 0.80 for
  >= 80% of roots.
- P3.2: mean within-class root-to-root correlation > mean between-class correlation (class templates are needed;
  one template for all classes is not enough).
- Descriptive: peak slot, peak/median ratio, RTH (09:30-16:00 NY) share; BTC by year: share of variance in
  13:00-21:00 UTC.

### T4 Gaps by class
- Weekend gap = open of the first bar after a >= 40 h time gap minus the previous close; daily-halt gap = same for
  a 30-120 min gap; split-session gap (grains, livestock) = same for a gap of 30 min .. 18 h that is not a weekend.
  Size in units of the 1h ATR14 at the pre-gap bar (1h bars built from 1m by the loader).
- P4.1: median |weekend gap| > median |daily-halt gap| (in ATR1h) for every class with >= 8 weekends.
- Descriptive: MBT/MET weekend gap vs Bitstamp BTC change over the same closed window (correlation, n small).
- Descriptive: EURUSD spot weekend gaps (1H and 15M files).

### T5 Carry and basis: ES vs SPX
- Daily basis b = close of the ES 1h bar that opens 15:00 New York (ends 16:00) minus the SPX daily close.
  Contract segments between the confirmed vendor switches; expiry = 3rd Friday of the contract month
  (M25 2025-06-20, U25 2025-09-19, Z25 2025-12-19, H26 2026-03-20, M26 2026-06-19).
  tau = (expiry - date)/365. Regress b/S on tau with a separate intercept per segment.
- P5.1: slope > 0 in every segment with >= 20 days; implied annual (r - q) in [1%, 5%] in every such segment.
- P5.2: pooled within-segment R^2 of b/S on tau >= 0.5.
- Exploratory (no prediction): change of the implied rate across segments.

### T6 Tails and limit fingerprints
- P6.1: excess kurtosis of 1h log returns > 3 for every dataset with >= 1,000 1h bars.
- Descriptive: max |1m move| / ATR14(1m, previous bar); share of 1h bars with |move| > 4 ATR14(prev).
- Descriptive forensic: NQL 2022-25 days whose overnight move from the prior 16:00 NY close exceeds 5%; data holes
  of 2-10 minutes inside Globex hours on those days vs all days (dynamic-circuit-breaker fingerprint).
- Descriptive: ZC daily moves vs the published initial limit (0.30 USD/bu = 30 cents; search-summary source).

### T7 Volume quality by class
- 5m bars; Spearman correlation of log(volume) and log(high-low) after subtracting each 30-minute slot's mean
  (deseasonalised), per root; share of zero-volume 1m bars; BTC by year: share of flat filled 1m candles
  (volume 0), median daily volume (BTC units).
- P7.1: deseasonalised volume-range correlation >= 0.5 for >= 80% of futures roots with median 5m volume >= 50.
- Exploratory: the same correlation on EURUSD_15M spot "volume" (an activity count) and on BTC Bitstamp 5m by year.

### T8 Perpetual funding (Binance BTCUSDT)
- Settlement interval histogram; distribution of per-settlement funding in bp; share exactly +1.00 bp (0.0001);
  simple annualised mean; top 10 absolute spikes with dates.
- P8.1: funding equals exactly 0.0001 on >= 30% of settlements.
- P8.2: chronological halves. Spike = |f| >= 99th percentile of |f| in the first half. In the SECOND half, the
  BTC (Bitstamp) high-low range of the next 24 h after spike settlements divided by the same quantity after all
  settlements: ratio > 1.2 with a block-bootstrap 95% CI excluding 1. Window starts at the settlement time
  (funding is known only after settlement).

### T9 Spot FX quirks (EURUSD)
- Descriptive: price-grid check (share of prices on 1e-4 vs 1e-5 grid); ATR in pips and pipettes per tf;
  Sunday stub candles in EURUSD_D (bars with time on a Sunday) by year; 17:00 NY hour range vs the median hour;
  "volume" field type (integers? correlation with range).

### T10 Equities and cash indices (daily only)
- Descriptive: SPX/IXIC open == previous close (stale-open fingerprint) share by year; GOOG overnight share of
  daily return variance (replication of study B5: 38%); volume field presence.
- Everything intraday on equities/ETFs: NOT TESTED HERE (no data).
