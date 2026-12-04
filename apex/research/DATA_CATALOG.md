# APEX data lab: dataset catalog

Role R5-DATA. Written 2026-11-30. It completes and replaces the interrupted draft of 2026-11-29: the data files and per-dataset QC from that draft were kept after re-checking, and the roll analysis was rewritten.

**Machine-readable twin:** `apex/validation/data_catalog.json`. It holds the full QC detail, every roll event and every cross-check.

**Loader:** `apex/validation/python/apexdata.py`.

**Downloads:** `apex/validation/fetch_data.sh`.

**Data directory:** `apex/validation/data/`, which is git-ignored (`apex/.gitignore`). Never commit data.

**How the evidence is labelled**

- **[measured]**: computed in this session (2026-11-29/30) by `apexdata.py` on the files listed here. Numbers come from `data_catalog.json` or `data/qc/*.qc.json`.
- **[study]**: taken from a study report in `scratchpad/brief/study/*.final.md`, with the report named.
- **[general knowledge, unverified]**: exchange conventions not re-read from an exchange page in this session. These include CME contract specifications, roll calendars and holiday calendars.

---

## 0. Bottom line

1. **There is no single long, clean, multi-asset intraday dataset.** What exists:
   - **NQ 1-minute, 2022-12-26 to 2025-12-11** (`NQL`): 1,048,575 bars, 767 trading days, back-adjusted, with no roll jumps. This is the backbone for any multi-year intraday test.
   - **Bitstamp BTC/USD 1-minute, 2012-01-01 to 2026-11-29** (`BTC`): 7,842,478 bars. It is spot from a single exchange, and the early years are thin.
   - **51 CME futures roots** from one vendor (TopstepX API, via `axb0306/cme-futures-ohlc`):
     - 1-minute bars over **about one quarter** (2026-01-20 to 2026-04-15 for 22 roots; shorter for the rest). That is 2,516,869 1m bars in total.
     - Vendor 1-hour bars back to 2025-03-21 for the index, metals and silver roots. Other roots have less.
   - **Daily index, volatility and FX history**: SPX 1999-2026, NASDAQ Composite 1999-2018, VIX family, EURUSD 2002-2026, Coinbase BTC 2014-2026.
2. **There are no intraday equities, no ETFs and no crypto perpetual OHLCV.**
   - The only single stock is GOOG daily 2004-2013, a survivor chosen after the fact.
   - Perpetuals are covered only by the Binance BTCUSDT funding-rate series (8-hourly, 2019-09 to 2026-06).
   - No order book, footprint or bid/ask data exists anywhere on disk.
3. **The vendor futures series is unadjusted, and its contract selection is irregular** [measured]:
   - The vendor switched the equity-index contracts before the CME volume roll in June and September 2025: ES about 3 weeks early in June (2025-05-22), the other seven index roots 4 days early in June (2025-06-08), and all eight about 1.5 weeks early in September (2025-08-31/09-01). It then followed the deferred contract at about 0.3-3% of normal volume for 4-16 trading days (ES 0.3-0.5%, NQ 0.5-0.8%, the other six 0.65-2.9%).
   - GC 1h interleaves two contract months: 12.9% of bars are off-contract, so the file is excluded.
   - Several files end on an expiring contract with near-zero volume. Those tails are excluded.
   - The roll table (section 5.5) holds every switch the detector **confirmed**; it is **not** complete. ES, NQ, MES, MNQ and MYM have complete quarterly tables over the vendor-1h span, checked against independent references or a sibling. Known gaps (R10): M2K's September 2025 switch, GC's 2026-01-20 switch, most silver and energy rolls, and RTY's June and September 2025 switches in its excluded `1h_vendor` file; YM's excluded-file table is wrong. `load(..., adjust="panama")` warns for these roots.
4. **Timestamps are verified** [measured]:
   - All sources are UTC bar-open after conversion.
   - Lag-correlation checks against independent sources peak at lag 0.
   - Vendor 1m bars rebuilt from the vendor's 1-second files match 99.95% bar-for-bar with open labels, and only 2.5% with close labels.
5. **Bar Replay (spec test 10) and real-time behaviour (test 11) cannot be tested from files.** They need TradingView itself. 1-second files allow only a limited intrabar simulation (6E and MBT, a few weeks each).

---

## 1. Using the data

```python
import sys; sys.path.insert(0, "apex/validation/python")
import apexdata as ad
ad.datasets()                     # 65 dataset ids
m = ad.meta("NQ")                 # tick, point_value, asset_class, session template, exchange tz, rolls, QC, files
df = ad.load("NQL", "5m")         # time (UTC epoch ms, bar OPEN), open, high, low, close, volume, ts (UTC)
df = ad.load("ES", "1m", clean=True, tz="America/New_York")   # drop off-contract / excluded / stale bars
df = ad.load("NQ", "1h", adjust="panama")                     # back-adjust the confirmed contract switches (warns where the table is incomplete)
df = ad.load("YM", "1h_vendor", allow_excluded=True, clean=True)  # opt in to an excluded vendor file
vol = ad.load_aux("VOL_INDICES")  # VIX, VIX1D, VIX9D, VIX3M, VVIX, SKEW, OVX, GVZ, DVOL; 'time' = availability time
ad.resample(df, "4h", "CME_GLOBEX")  # session-aware resampling; ad.session_frame(...) gives trading day and segment
```

**File format.** `data/<ID>_<tf>.csv.gz`. Columns:

| Column | Meaning |
|---|---|
| `time` | UTC epoch milliseconds of the **bar open**. A 1D bar carries the nominal session open, as Pine's `time` does: 18:00 New York for CME Globex, 09:30 New York for US cash, 00:00 UTC for crypto, 17:00 New York for FX. |
| `open`, `high`, `low`, `close` | Prices. |
| `volume` | Volume. `NaN` where the source has none. |

Timeframes: 1m, 5m, 15m, 1h, 4h, 1D, wherever the source allows.

**Derived timeframes are session-aware.**

- **CME Globex:** 1h and 4h bins start at 18:00 New York. The 4h bins are 18-22-02-06-10-14.
- **Grains:** bins anchor at each segment start, 19:00 and 08:30 Chicago.
- **Crypto:** bins start at UTC multiples.
- **The 1D trading day** is the date on which the session ends, as in Pine `time_tradingday`.
- **How the anchors were checked:** against the vendor's own 4h and daily files (`vendor_alignment_check` in the JSON). For ES 4h, 98.5% of 1,636 matched bars agree; the mismatches cluster in March-April 2026. For ES 1D against the vendor daily file, 94.8% of 270 matched days agree (R10 re-run). That convention is inferred from vendor files, **not** confirmed on a TradingView chart.

**Quality flags.** They live in the sidecar `data/qc/<ID>_<tf>.flags.csv.gz` and are added as a `flags` column by `load(..., flags=True)`.

| Bit | Name | Meaning | Dropped by `clean=True` |
|---|---|---|---|
| 1 | ohlc_bad | high < max(open, close), low > min(open, close) or high < low (kept, not repaired) | no |
| 2 | off_contract | print from another contract month: an in-out bar, or a low-volume excursion run | **yes** |
| 4 | level_shift | open jumps more than 4 median bar ranges (and at least 4 ticks) from the previous close; a roll or a real gap | no |
| 8 | gap_before | template-open time missing before this bar beyond the threshold | no |
| 16 | thin_day | trading-day volume below 15% of the trailing-20-day median (deferred or expiring contract); `drop_thin=True` drops it | no |
| 32 | zero_vol | volume is 0 (on Bitstamp: a filled flat candle) | no |
| 64 | out_of_template | bar outside the nominal session template | no |
| 128 | excluded | inside a declared excluded window | **yes** |
| 256 | stale | tiny-range bar followed by a large gap | **yes** |
| 512 | partial | derived bar built from less than 50% of the file's typical source coverage | no |

Derived timeframes (5m and up) are built only from base bars that pass `clean`, for futures, or that lie outside excluded windows, for other assets.

**The flags are offline sample filters, not real-time features** (spec 20.2, look-ahead). `off_contract` and `stale` look at the next bar, the in-out test scales by the whole trading day's median range, and `thin_day` uses the whole day's volume and the whole file's median. Use them to choose which bars enter a test; never feed them to a model as inputs, and remember that `drop_thin=True` selects days on same-day total volume, which is known only at the session end.

**Post-hoc exclusion (R10).** `POST_HOC_EXCLUDED` in `apexdata.py` adds windows that no pre-declared rule produced. `load()` marks them `excluded`, so `clean=True` drops them, and the catalog lists them with `post_hoc: true`. There is one: M2K 1m/5m/15m from 2026-03-08 22:00 to 03-13 20:59 UTC (section 5.3). Label any result that depends on it as post hoc.

**Pre-declared exclusion rules.** These were written in `apexdata.py` before any GC result was examined.

- **Rule (a):** a vendor 1h file whose off-contract share exceeds **1%** is excluded. Its 1h, 4h and 1D files are then rebuilt from the cleaned 1m file. The excluded vendor file stays loadable as `<ID>_1h_vendor` with `allow_excluded=True`.
- **Rule (b):** a run of 3 or more consecutive thin trading days that touches the start or end of a file becomes an excluded window.

---

## 2. Toolchain

**Virtual environment:** `scratchpad/apexvenv`, created with `python -m venv` and pip on 2026-11-29. It was re-verified importable on 2026-11-30.

| Package | Version |
|---|---|
| Python | 3.13.18 |
| numpy | 2.5.5 |
| pandas | 3.1.1 |
| scipy | 1.18.1 |
| statsmodels | 0.15.0 |
| pyarrow | 26.0.1 |
| patsy | 1.0.3 |
| tzdata | 2026.6 |
| python-dateutil | 4.0.0 |

Neither fallback (`x1_tools/pylib`, `smt_b_tools/venv`) was needed.

**Commands:**

| Command | What it does |
|---|---|
| `python -I apexdata.py build` | full rebuild |
| `python -I apexdata.py catalog` | roll analysis, cross-checks and catalog only |
| `python -I apexdata.py selftest` | synthetic tests of the session templates, resampler and QC detectors |
| `python -I apexdata.py summary` | list datasets and bar counts |

Run each from `apex/validation/python` with `$VENV/bin/python`. The selftest passes. A full build of all 65 datasets took about 4 minutes; `catalog` takes about 25-55 seconds (R10 re-runs).

---

## 3. Sources

Every source is fetched by `fetch_data.sh` as a blob-less sparse git checkout at a **pinned commit**. Hosts the session proxy blocked on 2026-11-29 are not used: cdn.cboe.com, data.binance.vision, stooq.com and api.github.com. The few study files that came from those hosts are copied from the study cache instead. Licences were read from each repository at the pinned commit in this session [measured].

| Source | URL | Pinned commit (date) | Licence (verified) | Used for |
|---|---|---|---|---|
| CME futures OHLC, TopstepX API | github.com/axb0306/cme-futures-ohlc | 60abd3f (2026-04-15; still HEAD on 2026-11-30) | **No licence file in the repository.** Data from the TopstepX/ProjectX API. Research use only; do not redistribute. | 51 roots: 1m, vendor 1h/4h/daily; 1s files for 6E/MBT (study cache) |
| NQ 1-minute and companions | github.com/s-k-28/nq-es-trader-5k-payout | 0ee4392 (HEAD on 2026-11-30) | MIT (LICENSE, 2026) covers the repository. Original vendor of the data not stated. | `NQL`, `MNQ_SK`, `MES_SK`, `MGC_SK`, `SIL_SK` |
| Bitstamp BTC/USD 1-minute | github.com/ff137/bitstamp-btcusd-minute-data | e6e7ddb (HEAD has moved; daily updates) | Code MIT. Data: rows to 2025-01-07 are **CC BY-SA 4.0**, attribution "Zielak (mczielinski), Bitcoin Historical Data, Kaggle". Later rows are **CC BY 4.0**, from the Bitstamp API (DATA_LICENSE). | `BTC` |
| arch package datasets | github.com/bashtage/arch | d3e858f | BSD-style copyright licence (LICENSE.md, covers the package). Data provenance not stated. | `SPX` (1999-2018 part), `IXIC`; WTI not used |
| backtesting.py test data | github.com/kernc/backtesting.py | ca2e261 | AGPL-3.0 (repository). Data licence not stated. | `GOOG`, `EURUSD_1H` |
| smart-money-concepts test data | github.com/joshyattridge/smart-money-concepts | 1b62fd6 | MIT (code). Data licence not stated. | `EURUSD_15M` (MT5 export) |
| lorentzian-classification parity baselines | github.com/artificial-intelligence-edge/lorentzian-classification | 128c6b4 | MIT (code). TradingView/OANDA/Coinbase data terms apply. | `EURUSD_D`, `BTCUSD_CB_D` |
| Study cache (x1_implied_vol, x1_positioning, classic_levels) | original download URLs not recorded by the study | n/a | Cboe and CFTC terms not reviewed. Research use only. | `VIX`, `SPX` 2011-2026 parts, `VOL_INDICES`, `COT_ES`, `COT_NQ`, `BTCUSDT_FUNDING`, 1s files |

**Reproducibility check [measured].** `fetch_sparse` was re-run into an empty directory for backtesting.py. It reproduced `GOOG.csv` byte-for-byte: SHA-256 `60e961a5…`. `data/raw/SHA256SUMS.txt` records every raw file. R10 re-ran `fetch_sparse` for backtesting.py and smart-money-concepts into an empty directory on 2026-12-04: all 6 files matched `SHA256SUMS.txt` byte for byte. R10 also added the one raw file the list was missing (`study_cache/x1_pos_data/cot/ac7255_cot.csv`, the `COT_NQ` source).

---

## 4. Dataset inventory

`status`: **ok** = served by default. **excluded** = loadable only with `allow_excluded=True`.

### 4.1 Long series (the backbone)

| ID | What | Period (UTC) | Bars | Volume | Notes |
|---|---|---|---|---|---|
| `NQL` | E-mini Nasdaq-100 continuous, 1m (s-k-28) | 2022-12-26 to 2025-12-12 01:51 | 1m 1,048,575; 5m 209,752; 15m 69,920; 1h 17,488; 4h 4,563; 1D 767 | exchange volume, 0% zero | See the NQL notes below. |
| `BTC` | Bitstamp BTC/USD spot, 1m | 2012-01-01 to 2026-11-29 | 1m 7,842,478; 5m 1,562,433; 15m 520,812; 1h 130,206; 4h 32,556; 1D 5,432 | Bitstamp volume. 16.7% of minutes are zero-volume flat fills. | 8 outage windows of 4 h or more are excluded (section 5.7). |
| `SPX` | S&P 500 cash index, daily | 1999-01-04 to 2026-11-25 | 7,018 | Yahoo-format volume | Spliced from three parts (see the SPX notes below). |
| `VIX` | Cboe VIX daily OHLC | 1990-01-02 to 2026-10-30 | 9,306 | none | 47 rows violate OHLC consistency: kept and flagged. Every 1990-1991 bar is flat (open = high = low = close: close-only history); 5.4% of all bars are flat. Start range or intraday-path tests in 1992. |
| `EURUSD_D` | OANDA:EURUSD daily (TradingView export) | 2002-05-05 to 2026-04-09 | 6,216 | none | 100% of prices on the 0.000005 grid, 75% on 0.00001: half-pipette values, consistent with mid quotes (R10; the earlier "old 4-digit quotes" reading was wrong). The open convention changes (R10): weekday opens equal the previous close through 2023, which is normal for a 24-hour market. Weekend opens show the gap in 2002-2012 (0-11% equal) but equal Friday's close in 2013-2023 (91-100%), so weekend gaps are hidden there. From 2024 opens are separate prints (48% equal in 2024, 0-2% from 2025). Test weekend gaps only on 2002-2012 or from 2025. |
| `BTCUSD_CB_D` | COINBASE:BTCUSD daily (TradingView export) | 2014-12-01 to 2026-05-20 | 4,155 | none | 2014 holds only 9 bars, 2 of them flat; 1 flat bar in 2015. |
| `IXIC` | NASDAQ Composite, daily (arch) | 1999-01-04 to 2018-12-31 | 5,031 | yes | |
| `GOOG` | Alphabet daily, unadjusted (backtesting.py) | 2004-08-19 to 2013-03-01 | 2,148 | yes | A survivor stock, chosen after the fact. Do not generalise from it. |

**NQL notes.**

- Stamps are New York local time, labelled at the bar **close**. They are shifted 1 minute to the bar open and converted to UTC.
- The file has 1,048,575 data rows. That equals the spreadsheet row limit, so it is **truncated**: it ends mid-session on 2025-12-11 at 20:52 New York.
- It is back-adjusted, by an undocumented method. No roll jumps were found.
- 38 holes over 60 open minutes were found, mostly holidays. The largest are 23-27 h.

**SPX notes.** The three parts are arch 1999-2018, study-cache `g1` 2011-2023 and `spx3` 2021-2026. Overlaps were checked before splicing: 1,887 and 399 overlapping days, with a maximum absolute difference of 0.0. Provenance of the Yahoo-format parts was not recorded by the study (unverified).

**Daily open conventions (R10, [measured]).** SPX opens equal the previous close on 95-98% of days 1999-2005, 43% in 2006, 16% in 2007, 1-2% 2008-2010, 9-26% 2011-2013 and 0% from 2014. Those opens are placeholders, not first prints. Overnight-gap or open-relative tests on SPX must start in 2014, or treat open = previous close as a missing open. EURUSD_D has the same problem (see its row).

### 4.2 CME futures, 51 roots (TopstepX vendor)

**Specifications.** Tick size and point value per root are in `meta(id)` [general knowledge, unverified]. The tick grid **is** verified against the data: share of prices on the grid = 1.000 for every CME root.

**Session template.** CME Globex runs 18:00-17:00 New York, Sunday to Friday, except:

- grains (ZC, ZS, ZW, ZL, ZM): 19:00-07:45 and 08:30-13:20 Chicago;
- livestock (HE, LE): 08:30-13:05 Chicago.

Out-of-template bar share is 0.000 in both DST regimes for 1m files.

**1m coverage by start date** [measured]:

| 1m start | Roots | Trading days to 2026-04-15 |
|---|---|---|
| 2026-01-20/21/25 | ES NQ YM RTY MES MNQ MYM M2K GC MGC SI SIL PL CL MCL ZC ZS ZW ZL ZM HE LE M6E NG | about 60-63 |
| 2026-02-08/15/22 | RB, HG, HO, MNG, QG, MHG, ZB, UB, ZN, TN, ZF, ZT, MBT, MET | about 25-45 |
| 2026-03-08 | 6E 6B 6J 6C 6A 6S 6N 6M E7 M6B M6A NKD QM | about 29 |

Further limits on the 1m spans:

- NG, MNG, QG, MBT and MET end on **2026-03-26/27**, when their updater contracts (J26 and H26) expired [expiry timing: general knowledge, unverified].
- GC, MGC and PL lose their last 11-13 trading days to excluded thin tails.
- MCL 1m misses 1-2 weeks after month-ends (4 holes, 370.5 open hours; 5.6). M2K 1m/5m/15m lose 2026-03-08 22:00 to 03-13 20:59 to the post-hoc window (5.3).

**Vendor 1h spans** (1h, 4h and 1D come from the vendor 1h file where it is used):

| Roots | Vendor 1h span | Notes |
|---|---|---|
| ES NQ MES MNQ MYM M2K SI SIL | 2025-03-21 to 2026-04-15 | about 6,270 bars, 277 trading days |
| CL | from 2025-06-01 | holes: 2025-06-20 to 07-13 (347 open hours missing) and 2025-07-31 to 08-10 |
| MCL | from 2025-06-01 | 12 holes, 2,087 open hours missing: a hole after almost every month-end (R10) |
| NG | from 2025-11-02 | one hole from 2025-11-07 to 2026-01-25 (1,265 open hours): little usable vendor 1h before 2026-01-25 (R10) |
| M6E | from 2025-12-21 | |
| All other roots | about the same span as their 1m file | |

For grains and livestock, the 1D file comes from the clock-aligned vendor 1h file, which starts between 2025-08 and 2026-01. Their 1h and 4h files are built from 1m.

**Vendor 1h EXCLUDED under rule (a)** [measured]:

| Root | Off-contract share of vendor 1h | Where it sits |
|---|---|---|
| GC | 12.9% | spread over 2025-03 to 2025-11 |
| PL | 1.9% | |
| MGC | 1.8% | |
| YM | 1.13% | inside the June and September 2025 switch windows |
| RTY | 1.08% | inside the June and September 2025 switch windows, except 2 of the 68 flagged bars (August 2025) |

For these five roots, 1h, 4h and 1D cover only the 1m span. The vendor file is available as `<ID>_1h_vendor`. For YM and RTY, `load(id, "1h_vendor", allow_excluded=True, clean=True)` gives a year of 1h data with the flagged bars removed. That use is **outside the pre-declared rule** and must be labelled post hoc wherever it is used.

### 4.3 Second sources and short series

| ID | What | Period | Finding [measured] |
|---|---|---|---|
| `MES_SK` | MES 1m (s-k-28) | 2026-03-15 to 2026-05-04 | **Identical** to the CME-repo MES on 29,427 common bars, including volume. Same vendor, so not an independent check. Extends MES by about 13 trading days. |
| `MNQ_SK` | MNQ 1m (s-k-28) | 2026-01-02 to 2026-05-01 | Rows before 2026-03-05 are an NDX-derived synthetic series: only 4% on the tick grid, zero volume, RTH only, the same values as `mnq_ndx_jan_feb_2026.csv`. They form an **excluded window**. After that the file is identical to the CME-repo MNQ. |
| `MGC_SK` | MGC 1m | 2026-03-22 to 2026-05-01 | **0% equal** to the CME-repo MGC: a 325-tick median close difference. MGC_SK is on the active contract; its daily volume is about 70k-560k where the CME-repo file shows 5-30. This confirms the CME-repo MGC tail is a dead contract. |
| `SIL_SK` | SIL 1m | 2026-04-12 to 2026-05-01 | 0% equal to the CME-repo SIL: a different contract month. 5.5% off-contract prints. |
| `EURUSD_1H` | EUR/USD 1h, broker tick volume | 2017-04-19 to 2018-02-07 | 5,000 bars. Naive stamps were read as UTC; the inference is checked by the weekly open/close falling at 17:00 New York in both DST regimes. |
| `EURUSD_15M` | EUR/USD 15m, MT5 export, tick volume | 2022-10-09 to 2023-10-02 | 24,424 bars. Server time inferred as New York + 7 h; out-of-template share 0.000 in both DST regimes. |

### 4.4 Auxiliary series (`load_aux`)

| Name | Content | Period | Look-ahead note |
|---|---|---|---|
| `VOL_INDICES` | Daily closes of VIX, VIX1D, VIX9D, VIX3M, VVIX, SKEW, OVX and GVZ (Cboe history format, study cache), plus Deribit DVOL | Cboe series to 2026-10-30 (VIX from 1990, VIX1D from 2022-05-13, VIX9D from 2011, VIX3M, OVX and GVZ from 2009-09). **DVOL is sparse:** 691 values from 2021-03-23 to 2026-04-11, 129 a year (2022-2025), in blocks separated by 15 gaps of exactly 78 days, which looks like an artefact of how the file was pulled. VVIX starts 2006-03, SKEW 1990. | `time` = 16:15 New York of the date, for every column (DVOL is a 16:00 New York value). Use `time`, not the date. |
| `COT_ES` | CFTC legacy COT, E-mini S&P 500, weekly | 2006-01-03 to 2026-01-20, 1,047 rows | `time` is the as-of date (1,033 Tuesdays, 13 Mondays, 1 Wednesday). The report is normally published the following Friday [general knowledge, unverified], so `time` is **not** knowable. Join on `time_available` (as-of + 6 days, 00:00 New York). The earlier advice "lag it at least 3 days" was look-ahead: Tuesday + 3 days is Friday 00:00, before the Friday afternoon release (R10). |
| `COT_NQ` | CFTC Traders in Financial Futures, NASDAQ-100 consolidated, weekly | 2022-01-04 to 2026-03-03, 218 rows | Same `time` / `time_available` convention. `time_available` follows the normal schedule only. During US government shutdowns (2018-12 to 2019-01 and 2025-10 to 2025-11 [general knowledge, unverified]) reports came out weeks late: drop those weeks or lag them further. Monday as-of rows and holiday weeks may also be published later than `time_available` (unverified). |
| `BTCUSDT_FUNDING` | Binance BTCUSDT perpetual funding, 8-hourly | 2019-09 to 2026-06 | |

---

## 5. Quality checks and findings

Every check runs for every dataset and timeframe. The full output is in `data/qc/<ID>.qc.json` and the `qc` blocks of `data_catalog.json`.

### 5.1 Timestamps and time zones [measured]

**Template check.** Out-of-template bar share in the DST and standard-time regimes:

| Dataset | DST | Standard time |
|---|---|---|
| CME 1m files | 0.000 | 0.000 |
| NQL | 0.000 | 0.000 |
| EURUSD_15M | 0.000 | 0.000 |
| EURUSD_1H | 0.0006 | 0.000 |

A wrong UTC conversion or DST handling would push whole hours out of the template in one regime.

**Bar labels: open or close.**

- The vendor's 1-second files were aggregated to 1m and compared with the vendor 1m:
  - 6E: 30,106 bars, 99.95% OHLC-identical; 2.5% if the vendor labelled bars at the close.
  - MBT: 14,596 bars, 99.96% identical; 0.14% under close labels.
- So vendor stamps are bar-open.

**Lag correlation** of bar returns against an independent source. All peak at lag 0.

| Pair | Lag −1 | Lag 0 | Lag +1 | n |
|---|---|---|---|---|
| vendor NQ 1h vs NQL 1h | −0.013 | 0.9986 | −0.015 | 4,289 |
| ES 1m vs MES_SK 1m | −0.025 | 0.989 | −0.030 | 29,427 |
| NQ 1m vs MNQ_SK 1m | −0.007 | 0.986 | 0.008 | 52,994 |
| Bitstamp vs Coinbase 1D | −0.064 | 0.978 | −0.035 | 4,154 |
| BTC spot vs MBT 1h | 0.111 | 0.993 | 0.106 | 531 |

BTC spot vs MBT also has lag ±1 correlations of about 0.11 (n = 531), larger than the other pairs; the peak is still at lag 0.

Also: ES 1D vs SPX 1D close-to-close, keyed by trading day, has correlation 0.962 (n = 268, rolls not removed).

**Duplicates and ordering.** No dataset had exact duplicate rows or conflicting duplicate stamps. Every file is strictly increasing after the stable sort, and every input was already sorted.

### 5.2 OHLC consistency, prices and the tick grid [measured]

- Zero OHLC violations everywhere except `VIX`: 47 rows in early Cboe history, flagged and not repaired.
- No zero, negative or NaN prices.
- The tick-grid share is at least 0.999 for every dataset with a defined tick (51 CME roots, NQL, MES_SK, MGC_SK, SIL_SK, GOOG, VIX, EURUSD_15M, EURUSD_1H, BTCUSD_CB_D), except: MNQ_SK at 0.79 (synthetic window) and EURUSD_D at 0.75 on the 0.00001 grid (it is 1.000 on the 0.000005 grid: half-pipette mid quotes; R10 correction).
- `SPX` and `IXIC` sit at 4% on the 0.01 grid. Their prices carry float noise (Yahoo-style); they are not corrupted.

### 5.3 Interleaved contract months (off-contract prints)

**Detector.**

- An **in-out bar** has an open gap into the bar and an open gap out of it, both over 2.5 median bar ranges and at least 4 ticks, with opposite signs.
- An **excursion run** of up to max(24, 240/tf) bars leaves the level and returns by a matching jump (within 50%) while its median volume is under 30% of the rolling median.

**GC 1h, the study's finding, replicated** [measured on the same file the study used, byte-identical].

| Metric | This session | Study |
|---|---|---|
| Bars with \|Δclose\| > 1.5% (6,067 bars) | **742** | 742 (`ict_liq.final.md`) |
| Jump-and-back pairs, simple definition | 288 | 279 (`ict_liq`) / 281 (`academic_sr`) |
| Off-contract share, this detector | **12.9%** (780 bars) | n/a |

- The off-contract bars are spread over 2025-03 to 2025-11, with median volume 3 against 257 for all bars.
- **Decision:** GC vendor 1h is excluded by rule (a). GC 1h, 4h and 1D are rebuilt from cleaned 1m. The excluded file also shows 36 switch-like persistent jumps of $7-112 in absolute size, 6 of them negative (`confirmed_in_excluded_file` in the roll table; R10 recount, was "35, about $20-110"). They are toggles between contract months, not rolls: never back-adjust with them.

**GC 1m is also contaminated, which the study missed.** 477 of 67,323 bars (0.71%) are off-contract.

- Where they sit (R10): 267 in 2026-01-20 to 01-27, the window around the vendor's G26 to J26 switch, and 210 in March-April (175 + 35), mostly inside the excluded thin tail. Flagged bars have median volume 5, but some single bars carry up to 306 contracts, so the flag is not purely a low-volume filter.
- Example, 2026-01-20 19:57 UTC: 4764.3, then 4799.1 at volume 3, then back to 4765.5, then 4800.2.
- That is the $35 G26/J26 spread: the series toggles between the two months around the switch.
- **The switch itself is not in the roll table (R10).** The 1m file starts on 2026-01-20 14:28 UTC on G26 and moves to J26 at about 19:59 UTC (+34.9, flagged `level_shift` only). The first ~5.5 hours of GC 1m are therefore on the old contract, and `adjust="panama"` does not correct them. MGC moved later (2026-01-25 23:00, +37.3, found by the MGC-GC offset step).
- The study's 1.5% threshold could not see it: $35 is 0.75% of price.
- `clean=True` removes the flagged bars.

**Other notable 1m off-contract shares** (all flagged, dropped by `clean=True`):

| Root | Share | Median volume, flagged vs all |
|---|---|---|
| MET | 11.5% | 3 vs 14 |
| NKD | 6.1% | |
| M2K | 2.6% | all in 2026-03. The detector catches only the thin blocks: from 2026-03-09 to 03-13 the vendor 1m series also alternates between H26 and M26 in 1-5 hour blocks at normal volume, and the clean M2K − RTY 1m offset stepped by ±14.5-17 points 19 times. R10 added a **post-hoc** excluded window for M2K 1m/5m/15m, 2026-03-08 22:00 to 03-13 20:59 UTC (6,891 1m bars; clean 1m bars 83,139 → 76,215). After it, the clean offset has no steps. M2K 1h/4h/1D come from the vendor 1h file, which stays on M26 and is unaffected. |
| ZL | 1.8% | |
| QM | 1.3% | |
| MBT | 1.1% | |

Every other root is below 1%.

### 5.4 Thin (deferred or expiring) contract segments [measured]

**Excluded tails, rule (b):**

| Roots | Excluded from | Trading days | Volume vs file median |
|---|---|---|---|
| GC, MGC (1m and 1h) | 2026-03-26 22:00 UTC (to 2026-04-15) | 13 | 0.2% (GC); about 0.0% (MGC) |
| PL | 2026-03-29 22:00 UTC | 11 | |
| MGC vendor 1h | first 4 days, 2025-03-21 to 2025-03-26 | 4 | |

- The updater contract is J26 (April gold). The active month had moved on; `MGC_SK` (on the active month) shows about 70k-560k contracts a day against 5-30 in the CME-repo file.
- `MNQ_SK`: the synthetic window to 2026-03-04 is excluded.

**Mid-file thin runs** are flagged (`thin_day`) but **not** excluded. `drop_thin=True` removes them.

- Index roots (vendor 1h; R10 re-measured): 2025-05-22 to 06-12 for ES (16 trading days at 0.31% of normal volume), 2025-06-09 to 06-13 for the others (NQ 5 days at 0.76%; the other six 4-5 days at 1-2.9%), and 2025-09-01 to 09-12 for all eight (10 days; ES and NQ 0.53%, the others 0.65-2.5%). The vendor had switched to the next quarterly contract early.
- M2K vendor 1h also has a thin run 2026-03-09 to 03-13 (5 days, 7.5%): the vendor 1h file was already on M26.
- GC 1h has seven thin runs (2025-07 to 2026-01).
- Prices in these windows are real prices of the deferred contract, but spreads are wide and stale prints are more common. **Use them for level or sweep tests only with care.** The pre-registered default should be `drop_thin=True` for sweep and microstructure tests.

### 5.5 Continuous-contract switches (roll stitches)

**The vendor series is unadjusted.** Its switch dates do not follow a documented rule, and they differ between roots.

**Detector.** A candidate is a persistent jump: |open − previous close| ≥ 3 local median ranges and ≥ 4 ticks, with the median close of the next 10 bars on the new side by at least 50% of the jump. Off-contract and stale bars are excluded. Evidence:

- **adjacent_bar_jump:** the jump sits between adjacent bars, not at a US news or cash-open clock time. A continuous auction does not jump between adjacent bars.
- **volume_regime:** median volume of the next 46 bars over the previous 46 is above 5 or below 0.2. This is not accepted across data holes.
- **reference_step:**
  - ES: the step in the daily ES − SPX basis at the 16:00 New York close.
  - NQ: the step in vendor NQ − back-adjusted NQL.
- **residual_vs_ES_market_move:** for the other US index contracts, the jump minus β × ES's genuine move at the same bar is at least 0.45%.
  - A quarterly carry is about 0.6-1.1% of price [general knowledge, unverified].
  - Genuine weekend-gap residuals measured here are at most 0.35%.
  - A residual below 0.25% rejects the candidate.
- **sibling_offset_step** (added by the first R10 pass, 2026-12-03): a step in the 1h close offset between two contracts on the same underlying (pairs ES/MES, NQ/MNQ, YM/MYM, RTY/M2K, GC/MGC, SI/SIL, HG/MHG, CL/MCL, CL/QM; the JSON stores second minus first). Siblings that switch on the same bar leave the offset flat, so a step means one of them switched alone. It is attributed to the root whose volume regime changes, and the step gives the size. Results are in `roll_analysis.sibling_offset_steps` in the JSON.

**How accurate the sizes are (R10, [measured]).** Eight switches have a size known from a reference: NQ and MNQ in June and September 2025 (NQ − NQL), and MES's four (ES − SPX, or the ES/MES offset step). On them, the "jump minus β × ES genuine move" estimator has an RMS error of 0.071% of price and a maximum of 0.117%; it underestimates NQ June and September by 12-25 points. A close-to-close variant does no better (RMS 0.077%). Treat a residual-sized switch as uncertain by about ±0.1% of price: about 6 ES points or 25 NQ points.

**Confirmed switches, US equity index** [measured]. Times are UTC; size = new − old contract, in index points. Tables as in the JSON after R10.

| Root | Switch bars (size) | Evidence |
|---|---|---|
| ES | 2025-05-22 00:00 (+54.85); 2025-09-01 00:00 (+51.47); 2025-12-14 23:00 (+58.65); 2026-03-15 22:00 (+49.56) | All four are ES − SPX basis steps. The basis steps are the only daily changes ≥ 0.25% in 265 days; the median absolute daily change is 2.2 points (R10 recomputed: 265 days, 4 steps, median 2.17). The May switch also shows as a −53.75 step in the MES − ES offset: ES moved alone. |
| NQ | 2025-06-08 22:00 (+229.25); 2025-09-01 00:00 (+234.25); 2025-12-14 23:00 (+270.2); 2026-03-15 22:00 (+230.5) | The first two are NQL offset steps, exact to the bar. The last two are ES residuals of +1.07% and +0.95%, sized by the residual. |
| MES | 2025-06-08 22:00 (+54.25, the ES/MES offset step); the other three take ES's reference sizes (+51.47, +58.65, +49.56) | volume regime, ES residual, sibling offset |
| MNQ | 2025-06-08 22:00 and 2025-09-01 00:00 take NQ's reference sizes (+229.25, +234.25); 2025-12-14 23:00 (+281.2) and 2026-03-15 22:00 (+224.0) are residual sizes | volume regime and ES residual |
| MYM | 2025-06-08 22:00 (+323.7); 2025-08-31 22:00 (+310.7); 2025-12-14 23:00 (+394.9); 2026-03-15 22:00 (+295.3); all residual sizes | volume regime and ES residual |
| M2K | 2025-06-08 22:00 (+17.5); 2025-12-14 23:00 (+20.66); 2026-03-08 22:00 (+13.6, the RTY/M2K offset step; the vendor 1h file moved to M26 a week before RTY). **The September 2025 switch is missing: it is not even a candidate.** Panama-adjusted M2K before 2025-09 is therefore about 20 points (about 0.85%) too low. | volume regime, ES residual, sibling offset |
| YM | Default files (built from 1m): 2026-03-15 22:00 (+378.5). That size rests on one opening print. MYM's switch on the same bar is +295.3, and the first 15-60 YM 1m closes give 295-307, so +378.5 is probably about 80 points (0.17%) too large. Excluded `1h_vendor`: 2025-09-04 12:00 (+343.3), 2025-09-09 00:00 (+321.3), 2025-12-14 23:00 (+344.9). Two September events and no June switch: **this table is wrong**. | ES residual |
| RTY | Default: 2026-03-15 22:00 (+15.7, the RTY/M2K offset step). Excluded `1h_vendor`: only 2025-12-14 23:00 (+20.86); **the June and September 2025 switches are missing**. | ES residual, sibling offset |

**Other confirmed switches** (no external reference, so lower confidence):

| Root | Switch bars (size) | Status after R10 |
|---|---|---|
| GC | Default files (built from 1m): none. Excluded `1h_vendor`: 36 toggles (5.3), not rolls. | **Incomplete**: the 2026-01-20 ~19:59 UTC G26 to J26 switch in 1m (+34.9) is missing (5.3). |
| MGC | 2026-01-25 23:00 (+37.3, the GC/MGC offset step); excluded `1h_vendor`: 2025-03-23 22:00 (+26.8, a raw session-open jump that includes the genuine gap) | 1m only; sized by the sibling |
| SI | 2025-08-21 00:00 (+0.485, the SI/SIL offset step) | **Incomplete**: one switch in 13 months of a contract that rolls about every two months [roll cycle: general knowledge, unverified] |
| SIL | 2025-06-22 22:00 (+0.515, a raw session-open jump that includes the genuine weekend gap); 2025-08-24 22:00 (+0.505, the SI/SIL offset step; was +0.635 before the sibling check) | **Incomplete**: two switches in 13 months. SIL's June switch has no SI counterpart. |
| CL | 2026-02-01 23:00 (−1.50, a raw session-open jump that includes the weekend gap; volume evidence only) | **Doubtful**: MCL and QM have no matching switch, yet the clean CL − MCL 1m offset shows no step. Either both switched undetected or the CL event is not a switch. |

**Unresolved:** 86 candidates across all roots stay "candidate" (`roll_candidates` in the JSON).

- These are mostly session-open jumps on roots without a reference: energy, FX, rates, grains, crypto.
- **Rolls on these roots, especially monthly CL, NG, HO and RB, are largely below the detection threshold.** Treat their 1h files as unadjusted with unknown stitch points. Exclude ±1 trading day around every candidate, and around the expected CME roll dates, from level-carry-over tests.

**Rejected:** 61 candidates were rejected by a reference as genuine market gaps. Examples: the ES/NQ weekend gaps of 2025-04-22, 2025-10-12, 2026-03-22 and 2026-04-12.

**Panama adjustment** (`adjust="panama"`) adds each confirmed size to all earlier bars.

- Check: after adjustment, vendor NQ − NQL is flat. Its 1-99% range is 237-256 points, against a raw range of −711 to −225 (R10 recomputed on n = 4,289 bars: 237.39-255.92, raw −711.25 to −224.75). It is flat within each quarter but not across them: the monthly median is 255.7 for 2025-03 to 05, 240.9 for 06-08 and 244.2 for 09-12. NQL's own, undocumented adjustment evidently uses different roll dates or sizes, so a level difference of up to about 15 points (0.07%) between the two series is unexplained.
- The bar containing a switch is mixed and is left unadjusted.
- Additive adjustment shifts old levels but not old ranges, so **percentage returns and %-of-price thresholds on old segments are distorted** (by about 1% per quarter of carry for the index roots). Use log returns within one contract, or ratio-adjust separately.
- **Validated tables (R10):** ES, NQ, MES, MNQ and MYM. For M2K, YM (both tables), RTY `1h_vendor`, GC (both files), SI, SIL and CL, `load(..., adjust="panama")` emits a warning (`PANAMA_CAVEATS` in `apexdata.py`). Do not use the panama series of those roots for level or carry-over tests.

**Where the vendor switches fall** (R10 correction; the earlier text said "2-3 weeks before" for both 2025 quarters). In June 2025, ES switched about 3 weeks before the CME roll (05-22) and the other seven index roots 4 days before it (06-08). In September 2025, all eight switched about 1.5 weeks before it (08-31/09-01). In December 2025 and March 2026 they switched 3 days after it (12-14, 03-15); M2K's vendor 1h file moved a week early in March (03-08). The CME roll dates themselves are general knowledge (the Thursday 8 days before expiry, i.e. 2025-06-12, 2025-09-11, 2025-12-11 and 2026-03-12) and unverified.

### 5.6 Missing bars and holes against the session template [measured]

| Dataset | Holes (over 60 open min for 1m files, over 240 for vendor 1h) | Open hours missing | Notes |
|---|---|---|---|
| ES / NQ 1m | 2 | 11.8 | Presidents' Day 2026-02-16 and Good Friday 2026-04-03 |
| ES vendor 1h | 5 | 98 | US holidays, plus a 19-hour hole from 2025-11-28 02:00 UTC (the day after Thanksgiving). The same hole is in CL, so it is market- or vendor-wide. Cause not verified; it is consistent with a reported CME outage that day [general knowledge, unverified]. |
| NQL 1m | 38 | 302 | holidays (23-27 h) plus short gaps, e.g. 2023-04-05 18:02 for 5 h |
| CL vendor 1h | 7 | **711** | **2025-06-20 to 07-13 (347 h)**, 2025-07-31 to 08-10 (136 h), 2025-11-30 to 12-07 (114 h) |
| MCL vendor 1h | 12 | **2,087** | a hole of 1-3 weeks after almost every month-end, e.g. 2025-06-18 to 07-13 (393 h) and 2025-07-31 to 08-17 (251 h) (R10) |
| MCL 1m | 4 | **370.5** | the same month-end pattern: 2026-01-30 to 02-15 (230 h) and 2026-02-27 to 03-08 (R10) |
| NG vendor 1h | 1 | **1,265** | 2025-11-07 to 2026-01-25 (R10) |
| GC 1m | 51 | 189 | mostly inside the excluded April tail |
| 6E 1m | 1 | 5.8 | Good Friday |
| BTC 1m | 0 | 0 | the source fills gaps (section 5.7) |

- Coverage per trading day against the template is 0.99-1.00 at the median for the liquid roots.
- Coverage is 0.43-0.81 for roots that do not print every minute: QG, M6E, M6B, E7, HO, RB, ZC, ZM, MNG. **There, a missing 1m bar means no trade, not missing data.**
- Holiday detection uses a hard-coded US holiday list [general knowledge, unverified].

### 5.7 Volume quality [measured]

- **CME:** exchange volume, with zero-volume share 0.000 on all 51 CME-repo roots. MNQ_SK's 22% zero-volume share is entirely its synthetic excluded window. Volume is consistent across the vendor 1m and 1h files: ES 1h aggregated from 1m equals vendor 1h volume on 99.8% of 1,400 bars.
- **Bitstamp BTC:** the source fills missing minutes with flat zero-volume candles. These are flagged `zero_vol`. Zero-volume share by year: 2012 95%, 2013 39%, 2014-2016 24-33%, 2017 8%, 2018-2019 3-4%, 2020-2026 0.3-4%. **Use BTC from 2017 for intraday tests.**
  - The source's provenance file lists 79 outage or zero-volume periods of 60 minutes or more. The 8 of 4 hours or more are excluded windows:
    - 2013-04-22 (4.5 h);
    - 2015-01-05 to 01-09 (108 h);
    - 2020-04-25 (4.8 h);
    - 2025-11-21 (15.6 h);
    - 2026-03-16/17 (26 h);
    - 2026-08-10/11 (26 h, scheduled);
    - 2026-08-22 (8.8 h);
    - **2026-09-30 to 10-13 (13 days, scheduled maintenance).**
- **No volume at all:** VIX, EURUSD_D and BTCUSD_CB_D. These are natural test cases for spec test 12.
- **FX spot volume is broker tick volume:** EURUSD_1H and EURUSD_15M.

### 5.8 Cross-source consistency [measured]

| Check | Result |
|---|---|
| BTC 1h rebuilt from Bitstamp 1m vs the study's `classic_tools/btc_1h.csv` | 79,053 bars, 100% identical: the study used this source |
| Vendor 1h vs 1h aggregated from vendor 1m, over the 1m overlap | ES 99.86%, NQ 99.86%, CL 99.93%, GC 95.97% (interleaving), M2K 91.5% |
| Mini vs micro, same underlying, 1m | ES/MES closes equal 59%, median difference 0 ticks; NQ/MNQ 21% equal, median 1 tick; GC/MGC 13% equal (12.7%), median 2 ticks. Separate order books, normally the same contract month. **Not** the same month where the vendor switched them on different bars (R10): GC/MGC 2026-01-20 to 01-25 (1m), RTY/M2K 2026-03-08 to 03-15 (1h; 1m partly post-hoc excluded) and ES/MES 2025-05-22 to 06-08 (1h). Exclude those windows, then the pairs are usable as "symbol change" pairs. |
| Second sources | MES_SK identical to MES and MNQ_SK identical to MNQ after the synthetic window: **same vendor, not independent**. MGC_SK and SIL_SK are on other contract months. |

---

## 6. Known biases and limitations

1. **Survivorship.**
   - Futures are continuous and do not suffer stock-style survivorship. But the 51 roots are today's liquid CME products, which is mild selection.
   - The only single stock (GOOG 2004-2013) is a famous survivor. There is no equity universe, so **no equity or ETF generalisation is possible.**
2. **Period and regime concentration.**
   - All CME 1m data is about one quarter, January-April 2026. It includes:
     - the US DST change of 2026-03-08 and the US/UK DST mismatch to 2026-03-29;
     - a quarterly roll;
     - a large energy move: CL front prices in the files rose from about 64 in February to about 94 in March 2026 [measured from the file, not verified against an exchange source].
   - Results from it are **one regime sample**. They are useful across instruments and sessions, weak for regime claims.
3. **Vendor dependence.** All 51 CME roots, MES_SK and MNQ_SK come from one vendor, the TopstepX/ProjectX API. Its contract selection is undocumented and was found to be irregular (5.3-5.5).
   - There is no second independent CME source, except NQL (vendor unknown) and the SPX cash reference.
   - Results that depend on exact prints (sweeps by one tick, equal highs) inherit vendor artefacts.
4. **Roll handling.**
   - Vendor files are unadjusted and NQL is back-adjusted, so the two price levels differ.
   - Level-based features computed across a switch are wrong unless adjusted or excluded. Back-adjustment changes the absolute levels of old bars, so round-number tests must use unadjusted data within one contract.
   - TradingView's own continuous contracts (`NQ1!`) roll on TradingView's schedule, with optional back-adjustment. **Neither our vendor's nor NQL's roll dates are guaranteed to match TradingView's.**
5. **Missing sessions and partial days.** Holidays are present as short sessions or holes. The NQL truncation drops everything after 2025-12-11 20:52 New York. Bitstamp has outages, including 13 days in 2026-09/10.
6. **No order flow.** There is no bid/ask, no trade-side, no book and no footprint. Any "delta" or "absorption" test can use only OHLCV proxies. Spec section 7 features that need real order flow **cannot be validated** with this lab.
7. **No perpetual futures OHLCV, open interest, liquidations or options chains.** Only the funding rate (Binance, 8-hourly) and implied-volatility index closes exist.
8. **Undocumented provenance:** the Yahoo-format SPX parts, the Cboe history files and the NQL vendor. The overlap checks reduce, but do not remove, this risk.
9. **Licences restrict reuse.** Several sources have no data licence. Research use only; never redistribute `data/`.
10. **Look-ahead in the QC flags (spec 20.2; R10).** The flags are computed offline over whole files (section 1). They select samples; they are not features a live indicator could know. Using `drop_thin=True` or `clean=True` makes the sample cleaner than what the indicator sees live on TradingView, so report results with and without them where the difference could matter.
11. **Daily open conventions (R10).** SPX daily opens before 2014 are often a copy of the previous close, and EURUSD_D hides weekend gaps in 2013-2023 (4.1). Open-gap or open-relative daily tests are invalid in those years.
12. **Post-hoc choices (R10).** The M2K 1m window (5.3) and any use of an excluded `1h_vendor` file are post hoc. Label results that depend on them.

---

## 7. Spec section 20.1 tests: which data can support them

Y = supports, P = partially, N = cannot. Per-dataset codes are in `spec_test_support` in the JSON. The rules behind them:

- tests 2-3 (out-of-sample, walk-forward): Y for spans of at least 365 / 730 days; P for at least 60 / 180 days;
- test 5 (regimes): Y for at least 1,000 days;
- tests 7 and 15 (sessions, session boundary): need intraday bars.

| # | Test | Best data | Verdict |
|---|---|---|---|
| 1 | Historical testing | all | **Y** |
| 2 | Out-of-sample | NQL (2023-2025 by year), BTC (2017-2026), SPX/VIX/EURUSD daily | **Y** for NQ, BTC and daily. **P/N** for CME 1m: about 60 days, or about 29 for FX. Split by date, not randomly. |
| 3 | Walk-forward | NQL (3 years), BTC (9 clean years), daily sets | **Y** on those. **N** on CME 1m. |
| 4 | Parameter sensitivity | any | **Y** |
| 5 | Different market regimes | BTC (2017-2026: bull, bear, crash), SPX/VIX 1999-2026 (2000, 2008, 2020, 2022), NQL (2023 trend, 2025 tariff shock) | **Y** (daily, BTC, NQL). **N** for CME 1m (one quarter). |
| 6 | Different volatility conditions | `VOL_INDICES` (VIX/VIX1D/VVIX/DVOL) aligned to SPX/NQL/BTC; realised vol from any series | **Y** |
| 7 | Different sessions | NQL, CME 1m (Asia/London/NY), BTC (24/7), EURUSD_15M (FX) | **Y** |
| 8 | Different instruments | 51 CME roots, 1m, one quarter (index, metals, energy, FX, rates, grains, livestock, crypto futures) + BTC spot + EURUSD | **P.** Breadth over one regime. No equities, ETFs or perpetuals. |
| 9 | Different timeframes | 1m to 1D from the same source (all intraday sets) | **Y** |
| 10 | Bar Replay | none: needs TradingView | **N.** Use the prefix-replay harness in `apex/validation/pine` for repaint logic. Actual Bar Replay must be run on TradingView. |
| 11 | Real-time behaviour | 1m (intrabar simulation for 5m+), 1s for 6E (2026-03-08 to 04-15) and MBT (2026-03-09 to 03-27) | **P.** Simulation only; no live feed. |
| 12 | Missing-volume conditions | VIX, EURUSD_D, BTCUSD_CB_D (no volume); BTC zero-volume fills; volume masking on any set | **Y** |
| 13 | Data-gap conditions | CL vendor 1h (3-week hole), Bitstamp outages, NQL holidays, GC thin tail; synthetic gap injection | **Y** |
| 14 | Symbol changes | ES vs MES, NQ vs MNQ, GC vs MGC, CL vs MCL/QM, 6E vs M6E/E7 (same underlying, different tick/point value; exclude the different-month windows in 5.8); raw vs panama; NQL vs vendor NQ | **P.** Spec and price-scale invariance can be tested. TradingView's symbol-change event itself cannot. |
| 15 | Session-boundary behaviour | CME 1m (18:00 New York reopen, 17:00 halt, Sunday open), NQL (3 years incl. 6 DST switches), grains (2 segments), BTC (UTC midnight), FX (17:00 New York) | **Y** |

**Spec section 21 red-team conditions (R10 addition).** Where each condition can be found in this lab. Selection rules (volatility deciles, trend or range days) must be fixed before results are seen.

| Condition | Where in the data | Verdict |
|---|---|---|
| Very low / extremely high volatility | Select by `VOL_INDICES` (VIX from 1990, VIX1D from 2022-05) or by realised volatility; SPX/VIX 2000-2002, 2008, 2020; NQL 2025-04; BTC 2017-2026 | **Y** |
| Sudden price gaps | CME weekend gaps (e.g. the rejected ES/NQ candidates of 2025-04-22, 2025-10-12, 2026-03-22, 2026-04-12); SPX overnight gaps from 2014 only; EURUSD_D weekend gaps 2002-2012 and from 2025 | **Y** |
| News-like spikes | CME 1m around scheduled release times; BTC 1m. No event calendar is on disk, so release times are general knowledge [unverified]. | **P** |
| Sideways, strong trends, reversal days | Any long series, classified by a pre-declared rule | **Y** |
| Thin sessions | CME holiday sessions (5.6), `thin_day` runs (5.4), CME Asia hours, BTC 2012-2016 | **Y** |
| Missing volume | VIX, EURUSD_D, BTCUSD_CB_D; BTC zero-volume fills; masking | **Y** |
| Incomplete historical data | CL/MCL/NG holes (5.6), NQL truncation, Bitstamp outages, the VIX 1990-1991 flat bars | **Y** |
| Continuous futures roll gaps | ES/NQ/MES/MNQ/MYM raw vs panama; GC `1h_vendor` toggles (`allow_excluded=True`); the M2K 2026-03 window (post hoc) | **Y** |
| Overnight sessions, DST changes | CME 1m (2026-03-08 and the US/UK mismatch to 03-29), NQL (6 DST switches), FX 17:00 New York | **Y** |
| Different tick sizes, asset classes | 51 CME roots (tick grid verified), NQ/MNQ, ES/MES, BTC, EURUSD, SPX | **Y** |
| Very small and large timeframes | 1s (6E, MBT, a few weeks), 1m to 1D | **P** below 1m |
| Conflicting higher-timeframe data | Vendor 4h vs session-aware 4h disagree on 1.5% of ES bars (1); NQL vs vendor NQ levels (5.5) | **P** |
| Repeated pivots, repeated sweeps, overlapping zones, many objects | Any long 1m series (NQL 1m: 1,048,575 bars) plus synthetic stress series | **Y** (data is not the limit) |
| Real-time candle updates | 1s files only; real-time behaviour needs TradingView | **P** |

---

## 8. What the data can test (summary; the full list is in the structured output)

The spec's example hypotheses (section 20) can be tested as follows:

- **H1, prior-day/week liquidity targets vs a naive baseline:**
  - primary: NQL (767 trading days);
  - replication: BTC 2017-2026 and CME 1m pooled by sector.
  - Baseline: a distance-matched random level, or the reflection-principle touch probability. The reflection principle (P(max ≥ L) = 2·P(S_T ≥ L)) assumes a driftless, continuous Gaussian path; drift, fat tails, gaps and discrete bars all bias it. Use it only beside the empirical distance-matched baseline, never alone (R10).
- **H2, sweep-and-reclaim reversal:** NQL 1m/5m; BTC; CME 1m pooled. Use `clean=True` and `drop_thin=True`.
- **H3, target proximity × HTF alignment:** NQL (1m to 1D from one source).
- **H4, volatility regime vs calibration:** NQL and SPX with `VOL_INDICES`, and BTC with DVOL from 2021. DVOL is sparse (691 values in blocks with 78-day gaps; 4.4), so a BTC test needs realised volatility as the main regime variable. Join on `time` (16:15 New York) to avoid look-ahead.
- **H5, FVG information beyond structure:** NQL and BTC.
- **H6, outperforming a trend baseline after costs:** NQL. Tick 0.25 and $20/pt are general knowledge [unverified]; one-tick slippage plus commission is an assumption, not a measurement. Report results across a range of cost assumptions (spec 20.2, transaction-cost sensitivity).
- **Robustness:**
  - DST: the NQL DST weeks, and the CME 1m US/UK mismatch of 2026-03-08 to 03-29.
  - Rolls: raw vs panama on ES/NQ 1h.
  - Gaps: CL 1h and the Bitstamp outages.
  - Missing volume: VIX, EURUSD_D, BTCUSD_CB_D.

---

## 9. Files on disk not standardised (and why)

| File | Why not |
|---|---|
| `study/amt_data/bt_2006_min5.txt` | 2,143 five-minute bars from January 2006, an unknown instrument (a backtrader sample), no volume |
| `study/bias_data/BTCUSD.csv` | monthly bars; superseded by Bitstamp 1m |
| `study/bias_data/wti.csv` (also in the arch checkout) | FRED DCOILWTICO close only, not OHLC |
| `study/session_data/btc_1h.pkl`, `classic_tools/btc_1h.csv` | identical to `BTC` 1h (5.8) |
| s-k-28 `ES_2min`, `ES_5min`, `ES_daily`, `NQ_2min`, `NQ_5min`, `NQ_daily` | duplicate the CME-repo coverage (2025-04 to 2026-04-28). Time zone and vendor unknown; first bars have zero volume. Kept in `raw/`. |
| lorentzian `pine_tastyfx_eurusd_1d_full_history` (1995-2026), `pine_btcusd_h1_trimmed` (2,064 bars) | second TradingView exports. Could cross-check EURUSD_D; not needed now. |
| `x1_int_data/dl/usi.csv` | a list of TradingView USI symbols (metadata), not data |
| `x1_iv_data/r*_*.csv`, `spx1.csv` | alternative pulls of series already covered |

---

## 10. Gaps and data needs (ranked)

1. **A long multi-instrument intraday futures history** (ES, NQ, YM, RTY, GC, CL, 6E, ZN; 2015 onwards; 1m; unadjusted plus a roll calendar). Without it, cross-instrument and regime tests rest on NQ alone, one quarter of vendor data, and BTC.
2. **TradingView-native exports** of the same symbols (`NQ1!`, `ES1!`, `GC1!`), so that roll dates, session bins and the 4h anchor match what the indicator sees. Must include one with back-adjustment on and one with it off.
3. **Intraday equities and ETFs** (SPY, QQQ, a sector set) with split and dividend adjustment and a delisted-inclusive universe.
4. **Crypto perpetual OHLCV**, open interest and funding (Binance or Bybit), 2020 onwards. data.binance.vision was blocked by the session proxy on 2026-11-29.
5. **Tick or 1-second data for longer windows** to test intrabar and real-time behaviour (spec test 11).
6. **Exchange roll calendars and contract specifications** from CME pages, to replace the general-knowledge values in `apexdata.py`.

---

## 11. Reproducing

```bash
bash apex/validation/fetch_data.sh            # pinned sparse checkouts and study-cache copies; writes raw/SHA256SUMS.txt
bash apex/validation/fetch_data.sh --build    # same, then: apexdata.py build (about 4 min, niced)
cd apex/validation/python && $VENV/bin/python -I apexdata.py catalog   # roll analysis + cross-checks + catalog
```

**Environment variables:**

| Variable | Effect |
|---|---|
| `APEX_RAW` | raw directory |
| `APEX_PY` | python to use |
| `APEX_STUDY` | study cache location |
| `FETCH_TICKS=1` | also fetch the vendor's 1-second files, about 680 MB |
| `FLOAT_REFS=1` | fetch branch heads instead of pinned commits; not reproducible |

The study-cache copies (Cboe, COT, funding, 1-second files) are reproducible only while the session scratchpad exists. Their original download URLs were not recorded by the study.

---

## Red-team review (R10)

Independent review on 2026-12-04 of `DATA_CATALOG.md`, `apexdata.py`, `fetch_data.sh` and `data_catalog.json`. It builds on a first R10 pass on 2026-12-03, which added the sibling-offset switch check, the switch-minute rule for 1m files, COT `time_available` and tz-aware bounds in `load`. Those code changes were not yet described in this document; they are now (5.5, 4.4).

**Verdict: pass with fixes.** The data lab is careful and mostly correct. Its timestamps, session handling, checksums and cross-checks reproduce. The main defects were in the roll tables and in a few statements that claimed more than the data shows: "every switch found is in the roll table", "same contract month", "flat" NQ − NQL, "lag COT 3 days". All are fixed below. No result was fabricated; every number below was recomputed in this session from the files on disk.

### Changes made

**Code (`apexdata.py`)**

1. `POST_HOC_EXCLUDED`: a labelled post-hoc window for M2K 1m/5m/15m, 2026-03-08 22:00 to 03-13 20:59 UTC. `load()` sets the `excluded` bit on it, and `write_catalog()` lists it with `post_hoc: true`. Effect: 6,891 1m bars flagged. Clean bars: 1m 83,139 → 76,215; 5m 16,639 → 15,398; 15m 5,585 → 5,133; 1h unchanged (6,270 raw, 6,252 clean). Clean M2K − RTY 1m offset steps after the fix: 0 (19 before).
2. `PANAMA_CAVEATS`: `load(..., adjust="panama")` now warns for M2K (September 2025 switch missing), YM (2026-03-15 size likely about 80 points high; `1h_vendor` table wrong), RTY `1h_vendor` (June and September 2025 missing), GC (`1h_vendor` entries are toggles; the 1m switch is missing), SI, SIL (incomplete) and CL (doubtful). Tested: warnings fire for M2K, YM, GC, SI, SIL and CL, and not for ES, NQ or RTY default.
3. Docstrings: `clean` says the flags are offline filters with look-ahead; `adjust` states the additive distortion of percentage returns; `load_aux` adds the COT shutdown caveat.
4. `selftest` passes after every change.

**Generated catalog and raw files**

5. `data_catalog.json` regenerated with `apexdata.py catalog`. The only change is M2K `excluded_windows` gaining the post-hoc window. `data/qc/analysis.json` is unchanged.
6. `data/raw/SHA256SUMS.txt` (git-ignored) gained its one missing line, `study_cache/x1_pos_data/cot/ac7255_cot.csv` (the `COT_NQ` source), now 269 lines.

**This document**

7. §0.3: vendor switch timing corrected (ES 3 weeks early in June 2025, the other seven 4 days early, all eight about 1.5 weeks early in September; volume 0.3-3%, not 0.3%). "Every switch found is in the roll table" replaced by the list of complete and incomplete tables.
8. §1: offline-flag (look-ahead) note, post-hoc window note, ES 1D vendor alignment (94.8% of 270).
9. §2: catalog runtime 25-55 s.
10. §3: fetch reproducibility re-run (6 files) and the added checksum line.
11. §4.1: EURUSD_D grid explanation corrected (half-pipette mid quotes, not old 4-digit quotes) and its open convention documented; SPX open = previous close before 2014; VIX 1990-1991 flat bars (505 bars, 5.4% of all); BTCUSD_CB_D flat bars.
12. §4.2: MCL holes (vendor 1h and 1m), NG hole, RTY vendor flags not entirely in the switch windows (2 of 68 in August).
13. §4.4: COT "lag at least 3 days" replaced: it was look-ahead. Now join on `time_available`, with shutdown and holiday caveats. Spans and row counts added. DVOL sparsity documented.
14. §5.2-5.3: GC 1h excluded-file event count 35 → 36 and sizes $7-112; GC 1m off-contract distribution and the missing 2026-01-20 switch; M2K toggling and the post-hoc window.
15. §5.4: thin-run volumes per root (were "0.3-0.8%").
16. §5.5: `sibling_offset_step` evidence described; estimator error measured; tables rewritten to the current JSON (MES, MNQ, MYM, M2K, YM, RTY, GC, MGC, SI, SIL, CL); NQ − NQL "flat" qualified (quarter-to-quarter steps up to about 15 points); switch timing corrected; panama distortion and validated list added.
17. §5.6: hole thresholds (60 min for 1m, 240 min for vendor 1h); the 2025-11-28 hole is shared with CL; MCL and NG rows added.
18. §5.8: mini/micro pairs are not on the same contract month in three windows.
19. §6: items 10-12 (flag look-ahead, daily open conventions, post-hoc choices).
20. §7: test 14 caveat; a spec section 21 condition → data mapping.
21. §8: reflection-principle assumptions (H1), DVOL sparsity and `time` join (H4), cost sensitivity (H6).

`fetch_data.sh` was reviewed and not changed: pinned commits, `set -euo pipefail`, and no host the proxy blocks. It writes `SHA256SUMS.txt` once, after all copies; the missing line above means the list on disk predates the script's `ac7255_cot.csv` copy, and the next full run regenerates it. The checksum step is non-fatal (`|| echo`), so a failure there leaves the old list in place: check its date after a run.

### Re-run checks [measured, 2026-12-04]

| Check | Result |
|---|---|
| `apexdata.py catalog` re-run | identical to the committed JSON apart from `generated_utc`: 86 candidates, 61 rejected, 71 confirmed entries |
| `fetch_sparse` (backtesting.py, smart-money-concepts) | 6 of 6 files byte-identical to `SHA256SUMS.txt` |
| Checksums | 6 major raw files match `SHA256SUMS.txt`; 32 standardised files match the catalog `sha256`, 0 mismatches |
| 1s → 1m label test | 6E 99.95% of 30,106 bars (2.46% under close labels); MBT 99.96% of 14,596 (0.14%) |
| Lag correlations | all peak at lag 0; BTC vs MBT has ±1-lag values of about 0.11 (n = 531) |
| Vendor 1h vs 1h from 1m | ES 99.86%, NQ 99.86%, CL 99.93%, GC 95.97%, M2K 91.49% |
| ES 4h / 1D vs vendor | 98.53% of 1,636 / 94.8% of 270 |
| Mini vs micro equal closes | ES/MES 59%, NQ/MNQ 21%, GC/MGC 12.7% |
| Second sources | MES_SK identical on 29,427 bars; MNQ_SK equal to MNQ on 77.17% of 53,086 common bars: 100% of the 40,965 bars from 2026-03-05, 0% in the synthetic window |
| Out-of-template, CME 1m | at most 2 bars per file (0.000 to 3 decimals). Grains and livestock vendor 1h files are 5-17% out of template because they are clock-aligned; they feed only the 1D files. |
| Totals | 65 datasets; 51 CME roots with 2,516,869 1m bars |

### Worked examples recomputed

1. **Panama check, NQ.** Vendor NQ 1h, adjusted, minus NQL 1h on 4,289 common bars: 1-99% band 237.39 to 255.92, against a raw range of −711.25 to −224.75. Monthly medians step 255.7 → 240.9 → 244.2 at the June and September switches. The adjusted 1-99% band is 18.5 points wide, against 486.5 points between the raw minimum and maximum, and about 15 points of level difference between quarters stay unexplained.
2. **GC 1h interleaving.** On 6,067 vendor bars: 742 bars with |Δclose| > 1.5% (equal to `ict_liq.final.md`); 288 jump-and-back pairs (the study's 279/281 used slightly different definitions; `academic_sr`'s 692 equals the open-gap log-return count); 780 off-contract bars = 12.86%, above the 1% rule, so the exclusion is correct.
3. **Switch-size estimator.** On 8 reference-sized switches: RMS error 0.071% of price, maximum 0.117%; the close-to-close variant gives 0.077%.
4. **ES − SPX basis.** 265 trading days, exactly 4 daily changes ≥ 0.25%, all at the listed switches; median absolute daily change 2.17 points.

### Pine feasibility claims

Checked against the local Pine v6 reference mirror: `time_tradingday` returns 00:00 UTC of the trading day, and a daily bar's `time` is the session start, as §1 states. `ticker.modify` has a `backadjustment` argument (on, off, inherit) that only affects symbols with that option, which supports §6.4. The 4h bin anchor on TradingView is not documented there; §1 already marks it unconfirmed.

### Residual concerns

1. **Vendor dependence.** All 51 CME roots and both `_SK` second sources come from one vendor whose contract selection is undocumented and irregular. No independent CME source exists on disk.
2. **Roll tables remain incomplete** for M2K (September 2025), GC (2026-01-20 in 1m), SI, SIL, CL/MCL and all monthly energy, FX, rates and grain rolls. Only ES, NQ, MES, MNQ and MYM are validated. Residual-sized switches carry about ±0.1% of price error.
3. **Other roots without a sibling may hide toggling like M2K's.** The off-contract detector misses normal-volume blocks; only sibling pairs revealed it.
4. **The M2K window is post hoc.** It was added after seeing the data. Any result that depends on it must say so.
5. **The flags are offline.** `clean` and `drop_thin` select samples with information a live indicator does not have.
6. **COT availability** follows the normal Friday schedule. The 2018-2019 and 2025 shutdown delays, holiday weeks and Monday as-of rows are unverified and not encoded.
7. **The 2025-11-28 hole's cause** is unverified. A web check was attempted and failed: the search service was out of credits.
8. **The 4h anchor and roll dates on TradingView** are unconfirmed. TradingView exports are still the second-ranked data need (§10).
9. **NQL's back-adjustment is undocumented** and differs from the vendor's switch sizes by up to about 15 points between quarters.
10. **General-knowledge inputs** (CME specifications, holiday list, roll calendar, release times, silver roll cycle) remain unverified, as labelled throughout.

**Counts:** 39 claims or checks verified, 18 corrected, 6 unverifiable in this session.
