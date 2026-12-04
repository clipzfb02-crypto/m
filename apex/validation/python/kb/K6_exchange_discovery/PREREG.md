# K6 exchange mechanics / price discovery / participants: pre-registration

Written 2026-12-04 by R1b (key K6_exchange_discovery), before any test result in this folder was computed.
Before writing it I had looked only at: dataset ids, column names, flag-bit names, `meta()` records, and the key names
(not the values) of `data/qc/analysis.json` → `cross_checks`. Earlier results by other agents that I had read are cited
as priors:
- E11 C1: 1m/5m out-of-sample lead-lag, no pair passes Holm, ES←NQ 1m OOS R²_rel −0.0009.
- Atlas 15 I6 / R7-T1: 1h and 15m lead-lag nulls.
- x1_positioning: the COT null and the GEX range-not-direction result.

Any later deviation from this plan is listed in `RESULTS.md` under "Deviations". The SHA-256 of this file is stored in
`out/prereg.sha256` immediately after writing.

## 0. Data (fixed)

- **1m futures, one vendor** (TopstepX via a public repository; unadjusted, front contract stitched by the vendor), loaded
  with `apexdata.load(id, '1m', clean=True)`, which drops off_contract, excluded and stale bars:
  ES, NQ, YM, RTY, MES, MNQ (2026-01-20 → 2026-04-15) and MBT (2026-02-22 → 2026-03-27).
- **1m second vendor:** MES_SK (2026-03-15 → 2026-05-04) and MNQ_SK (2026-01-02 → 2026-05-01), `clean=True`.
- **1m long history:** NQL (back-adjusted continuous NQ, 2022-12-26 → 2025-12-12), `clean=True`.
- **1m spot:** BTC (Bitstamp), restricted to the MBT window.
- **1h vendor:** ES and NQ 1h (2025-03-21 → 2026-04-15), used only for EM-T2 and EM-T3. GC 1h is excluded (corrupted).
- **Clock and session:**
  - Timestamps are UTC epoch milliseconds of the bar OPEN. New York (ET) time comes from tz conversion (DST-aware).
  - A 1m bar opening at hh:mm ET covers [hh:mm, hh:mm+1). Its close is the price "at" hh:mm+1.
  - Globex trading day: 18:00 ET (previous calendar day) → 17:00 ET.
  - RTH = bars opening 09:30-15:59 ET. ETH = every other bar.
- **Returns:**
  - r_t = ln(C_t / C_{t−1}), kept only if bar t−1 opened exactly 60 s before bar t, both bars pass `clean`, and both are
    in the same Globex day.
  - Cross-instrument work uses "synchronous minutes" only: both instruments have a valid return at the same t.
- **Outlier guard (pre-declared):** a return is dropped if |r| > 50 × MAD-σ of that instrument's 1m returns. The count of
  dropped returns is reported. It guards against undetected roll jumps.

## 1. Splits and causality (fixed)

- Chronological halves by Globex trading day: the first half of days is H1, the second is H2.
- Every forecast at t uses only returns ≤ t−1. Out-of-sample coefficients are fitted on H1 and evaluated on H2.
- **Confidence intervals:**
  - Day-block bootstrap: resample Globex days with replacement, B = 2000 (B = 1000 for NQL), seed 20261204, 95%
    percentile intervals.
  - Regression t-statistics use Newey-West HAC with 10 lags.
- **Multiple testing:** Holm-Bonferroni across the lags of each pair (α = 0.05) and, separately, across pairs for the
  headline statistic.

## 2. Tests and predictions

### PD-T1 ES/NQ 1m lead-lag (REQUIRED)

- **Statistic:**
  - ρ(k) = corr(r_ES,t , r_NQ,t−k) for k = −10..+10, on synchronous minutes.
  - k > 0 means NQ's past return co-moves with ES now, so NQ leads. k < 0 means ES leads.
  - Lagged pairs are formed only when both t and t−k lie inside one contiguous run of consecutive minutes.
- **Inference for each k:**
  - an iid band ±1.96/√n;
  - a HAC t-test of the slope in the standardised regression z_ES,t = a + b z_NQ,t−k;
  - a day-block bootstrap CI.
  - Holm is applied across the 20 non-zero lags.
- **Leadership summaries for K = 5:**
  - A = Σ_{k=1..5} ρ(k) − Σ_{k=1..5} ρ(−k).
  - LLR = Σ ρ(k)² / Σ ρ(−k)².
  - Both get bootstrap CIs.
- **Splits:** full sample, H1, H2, RTH-only and ETH-only.
- **P1:** contemporaneous ρ(0) ≥ 0.80 in RTH.
- **P2 (main prediction, the prior from E11 and from the literature on sub-second leadership):** no economically
  meaningful 1m lead. |ρ(k)| < 0.05 for every k ≠ 0 in the full sample and in RTH.
  - Statistical significance of some small |ρ(±1)| is possible given n ≈ 80k (SE ≈ 0.0035). It is reported, not hidden.
- **P3:** the leadership asymmetry is economically negligible. |A| < 0.05, and the sign of A is not stable across H1 and
  H2, or its CI includes 0 in at least one half.
- **P4 (out-of-sample):** OLS of r_ES,t on r_NQ,t−1..t−5 plus r_ES,t−1..t−5, fitted on H1 and evaluated on H2.
  - OOS R² vs the zero forecast ≤ 0.002, and R² relative to the own-lags-only model ≤ 0.001.
  - Median |forecast| < 1 tick (0.25 index points).
  - The same holds for NQ on lagged ES.
- **Secondary:**
  - (a) Epps curve: ρ(0) of non-overlapping returns at Δ = 1, 2, 5, 15, 30, 60 min on the synchronous grid, with
    bootstrap CIs.
    - **P5:** ρ(0) at Δ = 30 min ≥ ρ(0) at Δ = 1 min (Epps effect: non-decreasing in Δ).
  - (b) Large-move conditioning: ρ(1) restricted to minutes where |r_NQ,t−1| is in its top 1%. Exploratory, no prediction.
  - (c) The same ρ(k) analysis for:
    - ES/YM, ES/RTY, NQ/RTY;
    - MES_SK/MNQ_SK (second vendor);
    - ES/MES (same index: a positive control. ρ(0) should be near 1. Any lag reflects staleness or bar construction,
      not information);
    - MBT/BTC spot (futures vs spot).
    - **P6:** P2 holds for ES/YM, ES/RTY and NQ/RTY.
    - **P7:** for ES/MES, ρ(0) ≥ 0.95.
    - MBT/BTC: exploratory. The sign of the lead is not predicted. Thin MBT trading (stale prices) is expected to create a
      positive ρ(+k) with spot leading (non-synchronous trading).

### PD-T2 Information shares (Hasbrouck IS, Gonzalo-Granger CS, ILS)

- **Pairs (log prices, 1m synchronous closes):** ES vs MES, NQ vs MNQ, MBT vs BTC spot.
- **Model:** VECM with a known cointegrating vector (1, −1) and a constant:
  - Δp_t = c + α (p1 − p2)_{t−1} + Σ_{j=1..p} Γ_j Δp_{t−j} + e_t;
  - p chosen by BIC from 1..10;
  - rows whose lags span a gap are dropped.
- **Shares:**
  - CS_1 = α_⊥,1 / (α_⊥,1 + α_⊥,2), with α_⊥ ∝ (α_2, −α_1).
  - IS from ψ = α_⊥' (scaled long-run impact) and the Cholesky factor of Ω, both orderings. The upper and lower bounds
    and the midpoint are reported.
  - ILS_1 = |IS_1/IS_2 · CS_2/CS_1| / (|IS_1/IS_2 · CS_2/CS_1| + |IS_2/IS_1 · CS_1/CS_2|) (Putniņš 2013 / Yan-Zivot),
    using IS midpoints.
- **Splits:** H1, H2, plus day-block bootstrap CIs (B = 500) on the full sample.
- **Synthetic check, run first:**
  - (i) p1 = m_t, p2 = m_{t−1} + noise → IS_1, CS_1, ILS_1 > 0.8.
  - (ii) p1 = m + e1 and p2 = m + e2 with var(e2) = 4 var(e1), no lag → CS and IS move with the noise ratio, while
    ILS ≈ 0.5 (Putniņš' point).
- **P8:** ES has CS_ES > 0.5 and IS-midpoint > 0.5 against MES. NQ has the same against MNQ.
- **P9:** the IS bounds are wide (upper − lower > 0.2) for at least one pair at 1m (contemporaneous correlation of
  innovations).
- MBT vs BTC spot: exploratory, no prediction.

### PD-T3 Price discovery through the day / around the open

- **Data:** NQL 1m, split by calendar year (2023, 2024, 2025), plus ES and NQ 1m 2026.
- **Slots:** 46 half-hour slots of the Globex day (18:00 → 17:00 ET). Slot return r_{d,s} = sum of valid 1m log returns.
  Days with fewer than 600 valid returns are dropped.
- **Measures:**
  - R_d = Σ_s r_{d,s}.
  - Weighted price contribution: WPC_s = Σ_d sign(R_d) r_{d,s} / Σ_d |R_d| (Barclay-Warner / Cao-Ghysels-Hatheway form;
    Σ_s WPC_s = 1).
  - Variance share: VS_s = Σ_d r_{d,s}² / Σ_d Σ_s r_{d,s}².
  - Both get day-block bootstrap CIs.
- **Unbiasedness regression:** R_d = a_t + β_t r_d(18:00 → t) + e at each half-hour checkpoint t. Report β_t, R²_t and
  bootstrap CIs.
- **P10:** the 09:30-10:00 ET slot has the largest VS of the 46 slots in each NQL year and in ES and NQ 2026.
- **P11:** the RTH slots (09:30-16:00) together hold > 50% of the variance share in every NQL year.
- **P12:** the overnight block (18:00-09:30 ET) has WPC > 0.15, and its bootstrap CI excludes 0 in every NQL year. The
  overnight session contributes to discovery.
- **P13:** R²_t at the 09:30 checkpoint is < R²_t at the 10:00 checkpoint, and R²_t is non-decreasing at the
  checkpoints 09:30, 10:00, 12:00, 15:00, 16:00. Checked on the NQL full sample.

### EM-T1 Why volume differs between providers (same instrument, two vendors)

- **Pairs:** MES vs MES_SK (overlap 2026-03-15 → 2026-04-15), MNQ vs MNQ_SK (overlap 2026-01-20 → 2026-04-15).
- **Before matching:**
  - Choose the best timestamp shift s ∈ {−2, −1, 0, +1, +2} min, maximising the share of exactly equal closes.
  - Only the 2026-01-20 → 2026-02-28 sub-window is used for this choice. The rest is reported at that shift.
- **Metrics:**
  - share of minutes present in only one vendor;
  - exact-close-equality share and |Δclose| in ticks;
  - exact-volume-equality share;
  - median and IQR of the volume ratio;
  - Pearson r of log(1+volume);
  - daily-total volume ratio.
- **P14:** close equality ≥ 95% of matched minutes at the best shift.
- **P15:** volume equality < 90% of matched minutes, and the median daily-total volume ratio deviates from 1 by > 1%.
  Vendors disagree on volume more than on price.
- **P16:** ≥ 0.5% of minutes are present in one vendor only.

### EM-T2 Same vendor, different bar interval

- ES, NQ, YM, RTY, CL, compared on the 1m window:
  - vendor 1h volume vs the sum of the vendor's 1m volumes in the same clock hour;
  - vendor 1h close vs the last 1m close.
- **P17:** |Σ1m/1h − 1| ≤ 1% in ≥ 95% of the hours that have 60 1m bars, for ES and NQ. Exploratory for the others.

### EM-T3 Mechanics visible (or not) in OHLCV

- (a) **Scheduled daily halt:** the share of 1m bars opening 17:00-17:59 ET Monday-Thursday.
  - **P18:** 0 bars for ES, NQ, YM, RTY, MES and MNQ.
- (b) **Missing-minute frequency:** the share of expected minutes (Globex day minus the 17:00-18:00 halt, Sun 18:00 →
  Fri 17:00) with no bar, by instrument and by RTH/ETH. US holidays with an early halt are reported, not excluded.
  - **P19:** ES and NQ RTH missing < 0.5%. The ETH missing share exceeds RTH for every instrument. MBT has the highest
    missing share.
- (c) **Price-limit proximity:** for every Globex day in NQL 2022-2025 and in ES/NQ 1h 2025-2026:
  - the maximum and minimum ETH excursion from the prior day's 15:59 ET 1m close (a proxy; the official reference is
    the 14:59:30-15:00:00 CT VWAP);
  - the largest move over any rolling 60-minute window in ETH.
  - Report the days with |excursion| ≥ 5% and the windows with a 60-min move ≥ 3.5% (the published dynamic
    circuit-breaker threshold). Look for ≥ 2 consecutive missing minutes right after such a window.
  - Descriptive. **P20:** no ETH day reaches ±7% in the data.
- (d) **Velocity-logic events** (sub-second) cannot be identified in 1m OHLCV: NOT TESTED.

### PA-T1 Micro vs E-mini share by time of day

- Notional share = vol_micro × mult_micro / (vol_micro × mult_micro + vol_emini × mult_emini), computed per half-hour slot:
  - MES/ES, multipliers 5 and 50;
  - MNQ/NQ, multipliers 2 and 20.
- **P21:** the median micro notional share in RTH slots is greater than in Asia slots (18:00-03:00 ET), and the day-block
  bootstrap CI of the difference excludes 0.
- Attributing micro volume to retail traders is L5 and is not tested.

### PA-T2 Intraday momentum (last half hour)

- **Data:** NQL 2023-2025 and ES/NQ 2026.
- **Returns:**
  - r_first = ln C(15:30) − ln C(prev 16:00);
  - r_last = ln C(16:00) − ln C(15:30);
  - C(hh:mm) is the close of the bar opening at hh:mm−1.
- **Regression:** r_last = a + b r_first, HAC with 5 lags.
- **Split:** in-sample 2023-2024, out-of-sample 2025.
- **P22:** b > 0 in-sample, b > 0 out-of-sample, and the OOS sign-hit rate of sign(r_first) for sign(r_last) > 50%.
  - The literature prior is Baltussen et al. (2021) on many futures over decades. With about 250 OOS days, power is low,
    so the prediction is weak.
- Attributing this to option-dealer gamma hedging is L5 and is not tested.

### MATH checks (run before the real-data tests)

- IS and CS on the synthetic VECMs (see PD-T2).
- The WPC identity Σ_s WPC_s = 1.
- Cross-correlation sign convention: the synthetic y_t = x_{t−1} + e gives a peak at k = +1 for corr(y_t, x_{t−k}).
- Epps simulation: two Brownian motions with correlation 0.9, observed at Poisson trade times (mean 20 s and 60 s),
  sampled on the last-trade grid. ρ̂ at 1 min is well below 0.9 and rises with Δ.
