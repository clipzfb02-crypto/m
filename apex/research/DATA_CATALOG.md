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
   - The vendor switched the equity-index contracts 2-3 weeks before the CME volume roll in June and September 2025. It then followed a contract trading at about 0.3% of normal volume for 10-16 trading days.
   - GC 1h interleaves two contract months: 12.9% of bars are off-contract, so the file is excluded.
   - Several files end on an expiring contract with near-zero volume. Those tails are excluded.
   - Every switch found is in the roll table (section 5.5). The equity-index switches are confirmed against independent references.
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
df = ad.load("NQ", "1h", adjust="panama")                     # back-adjust the confirmed contract switches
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
- **How the anchors were checked:** against the vendor's own 4h and daily files (`vendor_alignment_check` in the JSON). For ES 4h, 98.5% of 1,636 matched bars agree; the mismatches cluster in March-April 2026. That convention is inferred from vendor files, **not** confirmed on a TradingView chart.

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

Run each from `apex/validation/python` with `$VENV/bin/python`. The selftest passes. A full build of all 65 datasets took about 4 minutes; `catalog` takes about 25 seconds.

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

**Reproducibility check [measured].** `fetch_sparse` was re-run into an empty directory for backtesting.py. It reproduced `GOOG.csv` byte-for-byte: SHA-256 `60e961a5…`. `data/raw/SHA256SUMS.txt` records every raw file.

---

## 4. Dataset inventory

`status`: **ok** = served by default. **excluded** = loadable only with `allow_excluded=True`.

### 4.1 Long series (the backbone)

| ID | What | Period (UTC) | Bars | Volume | Notes |
|---|---|---|---|---|---|
| `NQL` | E-mini Nasdaq-100 continuous, 1m (s-k-28) | 2022-12-26 to 2025-12-12 01:51 | 1m 1,048,575; 5m 209,752; 15m 69,920; 1h 17,488; 4h 4,563; 1D 767 | exchange volume, 0% zero | See the NQL notes below. |
| `BTC` | Bitstamp BTC/USD spot, 1m | 2012-01-01 to 2026-11-29 | 1m 7,842,478; 5m 1,562,433; 15m 520,812; 1h 130,206; 4h 32,556; 1D 5,432 | Bitstamp volume. 16.7% of minutes are zero-volume flat fills. | 8 outage windows of 4 h or more are excluded (section 5.7). |
| `SPX` | S&P 500 cash index, daily | 1999-01-04 to 2026-11-25 | 7,018 | Yahoo-format volume | Spliced from three parts (see the SPX notes below). |
| `VIX` | Cboe VIX daily OHLC | 1990-01-02 to 2026-10-30 | 9,306 | none | 47 rows violate OHLC consistency: kept and flagged. |
| `EURUSD_D` | OANDA:EURUSD daily (TradingView export) | 2002-05-05 to 2026-04-09 | 6,216 | none | 75% of prices on the 0.00001 grid (old 4-digit quotes). |
| `BTCUSD_CB_D` | COINBASE:BTCUSD daily (TradingView export) | 2014-12-01 to 2026-05-20 | 4,155 | none | |
| `IXIC` | NASDAQ Composite, daily (arch) | 1999-01-04 to 2018-12-31 | 5,031 | yes | |
| `GOOG` | Alphabet daily, unadjusted (backtesting.py) | 2004-08-19 to 2013-03-01 | 2,148 | yes | A survivor stock, chosen after the fact. Do not generalise from it. |

**NQL notes.**

- Stamps are New York local time, labelled at the bar **close**. They are shifted 1 minute to the bar open and converted to UTC.
- The file has 1,048,575 data rows. That equals the spreadsheet row limit, so it is **truncated**: it ends mid-session on 2025-12-11 at 20:52 New York.
- It is back-adjusted, by an undocumented method. No roll jumps were found.
- 38 holes over 60 open minutes were found, mostly holidays. The largest are 23-27 h.

**SPX notes.** The three parts are arch 1999-2018, study-cache `g1` 2011-2023 and `spx3` 2021-2026. Overlaps were checked before splicing: 1,887 and 399 overlapping days, with a maximum absolute difference of 0.0. Provenance of the Yahoo-format parts was not recorded by the study (unverified).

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

**Vendor 1h spans** (1h, 4h and 1D come from the vendor 1h file where it is used):

| Roots | Vendor 1h span | Notes |
|---|---|---|
| ES NQ MES MNQ MYM M2K SI SIL | 2025-03-21 to 2026-04-15 | about 6,270 bars, 277 trading days |
| CL | from 2025-06-01 | holes: 2025-06-20 to 07-13 (347 open hours missing) and 2025-07-31 to 08-10 |
| MCL | from 2025-06-01 | |
| NG | from 2025-11-02 | |
| M6E | from 2025-12-21 | |
| All other roots | about the same span as their 1m file | |

For grains and livestock, the 1D file comes from the clock-aligned vendor 1h file, which starts between 2025-08 and 2026-01. Their 1h and 4h files are built from 1m.

**Vendor 1h EXCLUDED under rule (a)** [measured]:

| Root | Off-contract share of vendor 1h | Where it sits |
|---|---|---|
| GC | 12.9% | spread over 2025-03 to 2025-11 |
| PL | 1.9% | |
| MGC | 1.8% | |
| YM | 1.13% | entirely inside the June and September 2025 switch windows |
| RTY | 1.08% | entirely inside the June and September 2025 switch windows |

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
| `VOL_INDICES` | Daily closes of VIX, VIX1D, VIX9D, VIX3M, VVIX, SKEW, OVX and GVZ (Cboe history format, study cache), plus Deribit DVOL | Cboe series to 2026-10-30 (VIX from 1990, VIX1D from 2022-05) | `time` = 16:15 New York of the date. Use `time`, not the date. |
| `COT_ES` | CFTC legacy COT, E-mini S&P 500, weekly | 2006 to 2026-01 | As-of Tuesday, published Friday. Lag it at least 3 days. |
| `COT_NQ` | CFTC Traders in Financial Futures, NASDAQ-100 consolidated, weekly | 2022 to 2026-03 | same lag |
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

Also: ES 1D vs SPX 1D close-to-close, keyed by trading day, has correlation 0.962 (n = 268, rolls not removed).

**Duplicates and ordering.** No dataset had exact duplicate rows or conflicting duplicate stamps. Every file is strictly increasing after the stable sort, and every input was already sorted.

### 5.2 OHLC consistency, prices and the tick grid [measured]

- Zero OHLC violations everywhere except `VIX`: 47 rows in early Cboe history, flagged and not repaired.
- No zero, negative or NaN prices.
- The tick-grid share is at least 0.999 for every dataset with a defined tick (51 CME roots, NQL, MES_SK, MGC_SK, SIL_SK, GOOG, VIX, EURUSD_15M, EURUSD_1H, BTCUSD_CB_D), except: MNQ_SK at 0.79 (synthetic window) and EURUSD_D at 0.75 (old 4-digit quotes).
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
- **Decision:** GC vendor 1h is excluded by rule (a). GC 1h, 4h and 1D are rebuilt from cleaned 1m. The excluded file also shows 35 switch-like persistent jumps of about $20-110 (`confirmed_in_excluded_file` in the roll table): the series moves back and forth between contract months.

**GC 1m is also contaminated, which the study missed.** 477 bars (0.71%) are off-contract.

- Example, 2026-01-20 19:57 UTC: 4764.3, then 4799.1 at volume 3, then back to 4765.5, then 4800.2.
- That is a $35 G26/J26 spread printing inside the front series.
- The study's 1.5% threshold could not see it: $35 is 0.75% of price.
- `clean=True` removes these bars.

**Other notable 1m off-contract shares** (all flagged, dropped by `clean=True`):

| Root | Share | Median volume, flagged vs all |
|---|---|---|
| MET | 11.5% | 3 vs 14 |
| NKD | 6.1% | |
| M2K | 2.6% | all in 2026-03 |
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

- Index roots: 2025-05-22 to 06-12 (ES), 2025-06-09 to 06-13 (the others) and 2025-09-01 to 09-12 (all eight). Daily volume there is about 0.3-0.8% of normal: the vendor had switched to the next quarterly contract early.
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

**Confirmed switches, US equity index** [measured]. Times are UTC; size = new − old contract, in index points.

| Root | Switch bars (size) | Evidence |
|---|---|---|
| ES | 2025-05-22 00:00 (+54.85); 2025-09-01 00:00 (+51.47); 2025-12-14 23:00 (+58.65); 2026-03-15 22:00 (+49.56) | All four are ES − SPX basis steps. The basis steps are the only daily changes ≥ 0.25% in 265 days; the median absolute daily change is 2.2 points. |
| NQ | 2025-06-08 22:00 (+229.25); 2025-09-01 00:00 (+234.25); 2025-12-14 23:00 (+270.2); 2026-03-15 22:00 (+230.5) | The first two are NQL offset steps, exact to the bar. The last two are ES residuals of +1.07% and +0.95%. |
| MES, MNQ, MYM | same four dates as NQ (MYM: 2025-08-31 22:00 instead of 09-01 00:00) | volume regime and ES residual |
| M2K | 2025-06-08 and 2025-12-14 confirmed. The September switch is unresolved (candidate). | |
| YM, RTY | 2026-03-15 22:00 in the default files. The 2025 switches are found only in the excluded `1h_vendor` files. | |

**Other confirmed switches** (no external reference, so lower confidence):

| Root | Switch bars (size) |
|---|---|
| SI | 2025-08-21 00:00 (+0.485) |
| SIL | 2025-06-22 22:00 (+0.515); 2025-08-24 22:00 (+0.635) |
| CL | 2026-02-01 23:00 (−1.50); evidence is volume only |

**Unresolved:** 86 candidates across all roots stay "candidate" (`roll_candidates` in the JSON).

- These are mostly session-open jumps on roots without a reference: energy, FX, rates, grains, crypto.
- **Rolls on these roots, especially monthly CL, NG, HO and RB, are largely below the detection threshold.** Treat their 1h files as unadjusted with unknown stitch points. Exclude ±1 trading day around every candidate, and around the expected CME roll dates, from level-carry-over tests.

**Rejected:** 61 candidates were rejected by a reference as genuine market gaps. Examples: the ES/NQ weekend gaps of 2025-04-22, 2025-10-12, 2026-03-22 and 2026-04-12.

**Panama adjustment** (`adjust="panama"`) adds each confirmed size to all earlier bars.

- Check: after adjustment, vendor NQ − NQL is flat. Its 1-99% range is 237-256 points, against a raw range of −711 to −225.
- The bar containing a switch is mixed and is left unadjusted.

**Where the vendor switches fall.** These dates sit 2-3 weeks before the CME roll in June and September 2025, and 3 days after it in December 2025 and March 2026. The CME roll dates themselves are general knowledge (the Thursday 8 days before expiry, i.e. 2025-06-12, 2025-09-11, 2025-12-11 and 2026-03-12) and unverified.

### 5.6 Missing bars and holes against the session template [measured]

| Dataset | Holes over 60 open min | Open hours missing | Notes |
|---|---|---|---|
| ES / NQ 1m | 2 | 11.8 | Presidents' Day 2026-02-16 and Good Friday 2026-04-03 |
| ES vendor 1h | 5 | 98 | US holidays, plus 2025-11-28 to 11-30 (the day after Thanksgiving; cause not verified) |
| NQL 1m | 38 | 302 | holidays (23-27 h) plus short gaps, e.g. 2023-04-05 18:02 for 5 h |
| CL vendor 1h | 7 | **711** | **2025-06-20 to 07-13 (347 h)**, 2025-07-31 to 08-10 (136 h), 2025-11-30 to 12-07 (114 h) |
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
| Mini vs micro, same underlying, 1m | ES/MES closes equal 59%, median difference 0 ticks; NQ/MNQ 21% equal, median 1 tick; GC/MGC 13% equal, median 2 ticks. Separate order books, same contract month. Usable as a "symbol change" pair. |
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
| 14 | Symbol changes | ES vs MES, NQ vs MNQ, GC vs MGC, CL vs MCL/QM, 6E vs M6E/E7 (same underlying, different tick/point value); raw vs panama; NQL vs vendor NQ | **P.** Spec and price-scale invariance can be tested. TradingView's symbol-change event itself cannot. |
| 15 | Session-boundary behaviour | CME 1m (18:00 New York reopen, 17:00 halt, Sunday open), NQL (3 years incl. 6 DST switches), grains (2 segments), BTC (UTC midnight), FX (17:00 New York) | **Y** |

---

## 8. What the data can test (summary; the full list is in the structured output)

The spec's example hypotheses (section 20) can be tested as follows:

- **H1, prior-day/week liquidity targets vs a naive baseline:**
  - primary: NQL (767 trading days);
  - replication: BTC 2017-2026 and CME 1m pooled by sector.
  - Baseline: a distance-matched random level, or the reflection-principle touch probability.
- **H2, sweep-and-reclaim reversal:** NQL 1m/5m; BTC; CME 1m pooled. Use `clean=True` and `drop_thin=True`.
- **H3, target proximity × HTF alignment:** NQL (1m to 1D from one source).
- **H4, volatility regime vs calibration:** NQL and SPX with `VOL_INDICES`, and BTC with DVOL from 2021.
- **H5, FVG information beyond structure:** NQL and BTC.
- **H6, outperforming a trend baseline after costs:** NQL. Tick 0.25 and $20/pt are general knowledge [unverified]; one-tick slippage plus commission is an assumption, not a measurement.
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
