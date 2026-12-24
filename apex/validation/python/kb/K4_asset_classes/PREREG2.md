# K4 asset classes: pre-registration, addendum 2 (tests T11-T18)

Written 2026-12-01 by R4a (key K4_asset_classes) BEFORE any of T11-T18 was run. Already known (and therefore not
"discoveries"): every result of T0-T10 in `out/RESULTS.md`; data structure only (timestamps, row counts, coverage) of
BTCUSD_CB_D, BTC 1D, SPX 1D, ES 1m, NQL 1h, MBT 1h, CL 1h, NG 1m, EURUSD_1H, EURUSD_15M. The SHA-256 of this file is
written to `out/prereg2.sha256` right after writing. Deviations go to `out/RESULTS.md` under "Deviations (addendum 2)".

Common rules: data only through `apexdata.load(id, tf, clean=True)` (via `k4lib`); ATR = Wilder ATR(14) seeded as
Pine; every normaliser for bar t uses bars <= t-1; New-York time = America/New_York, Chicago time = America/Chicago
(IANA, DST-aware); bootstrap = 10,000 resamples unless stated, seed 7; CIs are percentile 95%.

## T11 Scheduled energy reports (commodity event clock)
- Data: CL, HO, RB, NG 1m -> 5m (2026 window); CL vendor 1h (2025-06-01 .. 2026-04-15).
- Report-day rule (naive weekday rule, holiday shifts NOT handled): petroleum status report = Wednesday 10:30 NY for
  CL, HO, RB; natural-gas storage report = Thursday 10:30 NY for NG.
- Statistic: |log(close/prev close)| of the 5m bar that opens at 10:30 NY. Groups: report weekday vs the other four
  weekdays (Mon-Fri only). R = median(report days) / median(other days). CI: bootstrap of days within each group.
- P11.1: CL R >= 1.5 and CI lower bound > 1.
- P11.2: NG R >= 1.5 and CI lower bound > 1.
- P11.3: HO and RB: R > 1 with CI lower bound > 1 for both.
- P11.4: CL vendor 1h: (high - low)/ATR14(prev) of the 1h bar opening 10:00 NY; Wednesday vs other weekdays, ratio of
  medians >= 1.2, CI lower bound > 1.
- Descriptive (no prediction): placebo with Tuesday as the "report day" for CL 5m; R for the 10:30 bar on every root of
  the energy and metals classes; the 08:30 NY 5m bar R (all weekdays vs 10:30 other-days) for context.

## T12 Commodity data checks (descriptive, no predictions)
- Micro vs parent on common 1m stamps: MCL/CL, QM/CL, MGC/GC, SIL/SI, MNG/NG, QG/NG, MHG/HG: share of equal closes,
  median |close difference| in parent ticks, ratio of median 1m volume.
- CL/MCL unconfirmed candidate level shifts 2025-07-13 22:00 and 2025-08-10 22:00 UTC: close 5 trading days before,
  first open after, close 5 trading days after; is the shift reversed? (forensic only).
- Unit check (synthetic): a price path that crosses zero: log returns and percent-of-price normalisers are undefined or
  explode at P <= 0; ATR (price differences) stays finite. Pass = ATR finite on every bar, log/percent not.

## T13 "CME gap" on BTC (a practitioner hypothesis, L5): does spot revisit the CME Friday close more often than an
## equidistant mirror level?
- Data: Bitstamp BTC 1m (clean). Weekends whose Friday falls in 2018-01-05 .. 2026-05-22 (CME crypto futures moved to
  24/7 trading at the end of May 2026).
- CME close = Friday 16:00 Chicago; reopen = Sunday 17:00 Chicago. P_F = close of the last 1m bar opening before the
  close time; P_R = open of the first 1m bar opening at or after the reopen time. Skip the weekend if either bar is
  more than 10 minutes away from its target time. g = P_R - P_F; skip g = 0.
- Window: [reopen, reopen + 120 h). Fill = the 1m high/low reaches P_F. Mirror = the level at the same distance |g| on
  the other side of P_R; touched = the 1m high/low reaches it.
- D = mean(fill) - mean(mirror) over weekends (paired). CI: bootstrap over weekends. Halves by Friday date:
  H1 2018-01-05 .. 2021-12-31, H2 2022-01-01 .. 2026-05-22. Secondary subset: |g| >= 1% of P_F.
- Verdict rule (main sample, both halves): SUPPORTED if D > 0 with CI excluding 0 in both halves; REFUTED if D < 0 with
  CI excluding 0 in both halves; otherwise NOT SUPPORTED.
- Descriptive: median hours to fill / to mirror touch; fill rate by |g| tercile.

## T14 Seasonal (clock-deseasonalised) ATR on a 24/7 market and on index futures
- Target y_t = |C_t - C_{t-1}| on 1h bars. Normalisers (all lagged one bar):
  N1 plain ATR14; N2 clock-ATR = c_s(t) * A*_{t-1}, A* = RMA14(TR_t / c_s(t)); N3 = N2 with an hour-only clock.
- Clock: c_s = median(|1h log return| in slot s over the PREVIOUS calendar year) divided by the mean over slots of the
  same medians (mean 1). Slots: BTC = (UTC weekday, UTC hour), 168 slots (N2) and UTC hour only (N3).
  NQL = New-York hour, 24 slots (N2 = N3 for NQL). NQL 2023 uses a 2023 clock (in-sample, calibration year only).
- Calibration k = 90th percentile of y/n on the calibration period; BTC: 2016-01-01 .. 2019-12-31 (clock 2016 from 2015
  data), OOS 2020-01-01 .. 2026-11-29. NQL: calibration 2023, OOS 2024-01-01 .. 2025-12-11.
- P14.1: BTC ratio weekend/weekday of median |1h log return| < 0.85 in every calendar year 2018-2026.
- P14.2: BTC OOS: spread (max - min) of exceedance across the 7 UTC weekdays with N1 >= 4 pp, and N2's spread <= 0.5 x
  N1's.
- P14.3: BTC OOS: spread across the 24 UTC hours with N1 >= 4 pp, and N2's (or N3's) spread <= 0.5 x N1's.
- P14.4: NQL OOS: spread across New-York hours with N1 >= 10 pp; N2 reduces it by >= 50%; N2 overall OOS exceedance in
  [8%, 12%].

## T15 Cross-venue extremes (BTC: Coinbase daily vs Bitstamp daily, both UTC days)
- Common UTC dates. Per year: median |dClose|, |dHigh|, |dLow| in bp of the Bitstamp close; share of days with
  |dHigh| or |dLow| > 100 bp.
- P15.1: in >= 80% of years with >= 200 common days, the median of the pooled |dHigh| and |dLow| exceeds the median
  |dClose| (daily extremes are more venue-specific than synchronous closes).

## T16 CME micro-bitcoin basis to spot (MBT 1h vs Bitstamp 1h, 2026-02-22 .. 2026-03-27)
- Basis b = MBT close - Bitstamp close of the same 1h bar; expiry assumed = 2026-03-27 16:00 London (last Friday of
  March; the series is assumed to be the March contract throughout: checked by the absence of a level shift).
- P16.1: regression of b/S on tau (years to expiry): slope > 0 with bootstrap (day blocks) CI excluding 0.
- P16.2: median |b| over the last 24 h of data before expiry < 15 bp.

## T17 Equities without equity intraday data: stale cash-index opens, session-limited ATR, corporate-action arithmetic
- Days common to ES 1m and SPX 1D (2026-01-20 .. 2026-04-15). ES overnight = ln(ES open of the 09:30 NY 1m bar /
  ES close of the 15:59 NY 1m bar of the previous trading day); SPX overnight = ln(SPX open / SPX prev close).
- P17.1: OLS slope of SPX overnight on ES overnight in (0, 0.9) and bootstrap (days) CI upper bound < 1.
- RTH-only ES 5m series (09:30-16:00 NY bars only; "stock chart emulation"). Plain ATR14 uses TR with the previous
  RTH close (so the first bar carries the overnight gap); gap-aware ATR14 uses TR = high - low on the first bar of
  each day. Event = |C_t - C_{t-1}| > k * ATR14_{t-1}, k = 90th percentile on the first 25% of days (plain).
- P17.2: OOS (last 75% of days) share of plain events that fall on the first bar of the day >= 6.4% (5 x 1/78).
- P17.3: median over bars 2-20 of each day of plain ATR14 / gap-aware ATR14 - 1 >= 10%.
- Descriptive: SPX/IXIC/GOOG daily share of days with TR > high - low and mean (TR - (H - L))/TR by decade.
- Unit checks (synthetic): split back-adjustment and dividend multiplicative adjustment move historical prices off
  the tick grid (share on grid reported) while G = ATR/tick of the adjusted history scales consistently; daily-reset
  leveraged products: ln(LETF_T/LETF_0) ~= L*ln(I_T/I_0) - (L^2 - L)/2 * sum r_t^2 checked on SPX daily returns for
  L in {2, 3, -1} over 252-day windows (median absolute error reported, no threshold).

## T18 Intraday spot-FX normaliser test (doc 24 K4-FX-X07)
- EURUSD_1H and EURUSD_15M; T2 design: FIXED (one pip constant per file), PCT, ATR14, ATR100, GM; k on the first 25%;
  OOS 4 equal chronological blocks; score = mean |e - 0.10|.
- P18.1: ATR14 or GM beats FIXED by >= 2 pp of score on both files.
