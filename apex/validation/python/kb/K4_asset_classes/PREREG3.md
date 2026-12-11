# K4 asset classes: pre-registration, addendum 3 (tests T19-T22)

Written 2026-12-03 by R4a (key K4_asset_classes) BEFORE any of T19-T22 was run. Already known (not discoveries):
every result of T0-T18 (`out/RESULTS.md`, `out/t11`..`t17_t18` files); the data STRUCTURE only of: the loader's roll
table (CL 1 confirmed, SI 1 confirmed, GC 36 candidates found only in the excluded vendor 1h file, MGC 1); the
`VOL_INDICES` auxiliary frame (columns VIX, VIX1D, VIX9D, VIX3M, VVIX, SKEW, OVX, GVZ, DVOL_4pm_ET; dates 1990-01-02 ..
2026-10-30; OVX/GVZ 4,304 non-missing days, DVOL 691); GOOG daily 2004-2013 (n 2,148). The SHA-256 of this file is
written to `out/prereg3.sha256` right after writing. Deviations go to `out/RESULTS.md` under "Deviations (addendum 3)".

Common rules as in PREREG2: data only through `apexdata.load` / `load_aux`; ATR = Wilder ATR(14) seeded as Pine;
normalisers for bar t use bars <= t-1; bootstrap 10,000 resamples, seed 7, percentile 95% CIs.

## T19 Term structure read from the corrupted GC vendor 1h file (turning a data defect into a measurement)
- Data: `load('GC', '1h_vendor', flags=True, allow_excluded=True)`. The loader flags prints from another contract month
  interleaved into the series as `off_contract` (flag bit 2).
- For every off-contract bar i that has an on-contract bar within 3 bars before AND within 3 bars after it:
  d_i = ln(close_i / ref_i), ref_i = mean of the closes of the nearest on-contract bar before and after.
  d_i is the calendar spread (other month minus followed month, in log points) plus noise of about one bar's move.
- P19.1: one sign dominates: the share of d_i with the majority sign >= 0.80 (n >= 20 required; else NOT EVALUABLE).
- P19.2: median |d_i| in [30, 120] bp (one to three months of carry at a 3-5% annual financing rate on gold).
- Descriptive: median d by calendar month; |d| / ATR14 of the on-contract series; implied annual rate if the two
  months are 2 months apart (median |d| x 6). Same procedure on every other id with off-contract bars in any 1h file
  (descriptive only).

## T20 Equities: are the largest overnight gaps of a single stock earnings-driven? (GOOG daily 2004-2013)
- g_t = |ln(O_t / C_{t-1})| / (ATR14_{t-1} / C_{t-1}) (gap in ATR units, ATR lagged). Top 5% of days by g_t.
- Earnings months for GOOG = January, April, July, October (general knowledge of the company's reporting cycle;
  [unverified] in this session; no earnings calendar is in the data).
- P20.1: share of top-5% days that fall in earnings months >= 0.60, bootstrap (days) CI lower bound > 1/3.
- P20.2: within earnings months, top-5% days cluster in the second half of the month (day >= 15): share >= 0.6.
- Descriptive: same on SPX (2000-2026, days with a real open only) and IXIC as index placebos; the gap share of TR on
  top-5% days; the largest 10 GOOG gaps with dates.

## T21 Was the 2026-01-20 .. 2026-04-15 test window unusually volatile? (implied-volatility indices, L1 published)
- Daily closes of OVX (crude oil), GVZ (gold), VIX (S&P 500), DVOL (bitcoin, Deribit). History = all dates before
  2026-01-01 with a value; window = 2026-01-20 .. 2026-04-15.
- Statistic: percentile of the window median within the history's daily distribution.
- P21.1: OVX window median above the 80th percentile of OVX history.
- P21.2: GVZ window median above the 80th percentile of GVZ history.
- P21.3: VIX window median below the 80th percentile of VIX history.
- Descriptive: DVOL (short history, 691 days); yearly medians of all four; the realised/implied ratio in the window
  (K4-T1b annualised realised vol of CL, GC, ES, BTC divided by the window median OVX, GVZ, VIX, DVOL).

## T22 Crypto: weekend activity share and day-of-week volume on one venue (Bitstamp BTC 1m, descriptive)
- Per calendar year 2014-2026: weekend (Saturday + Sunday UTC) share of USD volume (volume x close) and of the count of
  1m bars with non-zero volume; ratio of median weekend daily USD volume to median weekday daily USD volume.
- Prediction P22.1: the weekend share of USD volume is below 2/7 = 28.6% in every year 2018-2026.
- Descriptive: the same on the 24-hour UTC profile (share of USD volume 13:00-21:00 UTC by year).
