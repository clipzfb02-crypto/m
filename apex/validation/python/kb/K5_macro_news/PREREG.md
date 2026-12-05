# K5 macro / intermarket / event risk: pre-registration

Written 2026-12-01 by R7b (key K5_macro_news) BEFORE any outcome statistic in this folder was computed. At this point
only data date ranges, QC metadata and the event calendar (`events/events.csv`, built from fetched official schedules
by `k5_events.py`) had been looked at. Priors from earlier work:
- x1_implied_vol: ES 1h CPI/NFP 08:00 hour ×3.87 (median ×6.7), FOMC 14:00 hour ×4.75; its dates were typed from memory.
- K4-T11: CL 5m Wednesday 10:30 ratio 1.27 [0.55, 2.14] under a naive weekday rule.
- K1-T7: hourly |r| seasonality.
- Atlas 15 I4: rolling ρ varies 1.3-2.7× more than constant-correlation nulls.
- E4: volatility regime.
Deviations are reported in MACROECONOMICS.md under "Deviations". The SHA-256 of this file is stored in
`out/prereg.sha256` right after writing.

## 0. Data (fixed)
- **S1:** NQL 1m (NQ continuous, back-adjusted) 2022-12-27 → 2025-12-11. The primary long sample.
- **S2:** CME 1m 2026-01-20 → 2026-04-15: ES, NQ, YM, RTY, CL, GC (to 2026-03-26, excluded window after), SI, HG,
  ZN, ZT, ZB (from 2026-02-22), 6E, 6J (from 2026-03-08), HO, RB. A second, later period.
- **S3:** BTC/USD 1m (Bitstamp spot) 2023-01-01 → 2025-12-11.
- **S4:** 1h 2025-03-21 → 2026-04-15: ES, NQ, MYM (YM proxy), M2K (RTY proxy), SI, CL (from 2025-06-01), BTC.
  - Short 1h series built from 1m: GC (2026-01-20 → 03-26), ZN (2026-02-22 →), 6E (2026-03-08 →).
  - VIX daily (Cboe) and the ES daily realised variance give the regime variables.
- All timestamps are UTC bar-open. New York (NY) time comes from an IANA tz conversion (DST-aware). Weekdays are
  Mon-Fri by NY date. Only bars inside the dataset's coverage are used; no filling.

## 1. Definitions (fixed)
- 1m bar range g = ln(H/L). 1m return r = ln(C_t/C_{t-1}), used only when the previous bar opened exactly 60 s earlier.
- Event release bar = the 1m bar whose NY open time equals the release time on the release date.
- Control days for 08:30 events: weekdays in the sample that are not CPI, NFP or FOMC days.
  Control days for 14:00 events: weekdays that are not FOMC decision days or FOMC-minutes days.
  Control days for EIA: weekdays that are not EIA release days.
  Control days still contain other unlisted releases (claims, PPI, retail sales, ISM, ...), so every event/control
  ratio is CONSERVATIVE (biased toward 1).
- Bootstrap: resample days with replacement (event and control days independently in T2). B = 1000 (T1, T4) or
  2000 (T2). 95% percentile CIs.

## 2. Tests

### T1 Unconditional time-of-day signature (no calendar used)
- For each instrument and minute-of-day m (NY): A(m) = mean over weekdays of g(m); A_med(m) = median.
- Bump ratio J(m) = A(m) / mean(A(m-10 .. m-1)). J_med uses A_med.
- Target minutes: 08:30, 10:00, 14:00. Positive control: 09:30 (US cash open). Rank of J(m) among all 1020 minutes
  00:00-16:59 NY.
- **H1-0830 / H1-1000 / H1-1400 (each):** on S1, the J bootstrap CI lower bound > 1.5 and rank ≤ 10. Replication on
  S2 ES and NQ: CI lower bound > 1.5.
- **Classification (pre-registered):**
  - "everyday bump" if J_med ≥ 1.5;
  - "event-driven bump" if J ≥ 1.5 and J_med < 1.25;
  - otherwise "mixed".
- Descriptive: J at the target minutes for every S2 instrument; BTC weekdays vs weekends (no US releases on
  weekends, so a weekend 08:30 bump is expected to be absent: placebo); the top 15 minutes by J per instrument.

### T2 Conditional event study (fetched calendar)
- Event classes: CPI (08:30), NFP (08:30), FOMC (14:00); secondary FOMC_MINUTES (14:00, time unverified); EIA
  (10:30, or 12:00 on the listed exceptions; CL, HO, RB on S2 only).
- **M1** release-bar range ratio R0 = mean g(event bar) / mean g(same NY minute, control days); also median/median.
- **M2** window variance ratio VR(k) = mean_event Σ_{j<k} r²_{t0+j} / mean_control Σ_{j<k} r²_{t0+j}, for k ∈ {1, 5, 15, 30, 60, 120}.
  A day enters only if ≥ 90% of the k returns exist.
- **M3** excess decay: e(j) = mean_event r²_{t0+j} − mean_control r²_{t0+j}, j = 0..179.
  C(k) = Σ_{j<k} e(j) / Σ_{j<180} e(j). Report k50, k80, k90.
- **M4** pre-release VR over [t0−30, t0) and [t0−5, t0).
- **M5** daily share: Σ r² over [t0, t0+60) divided by Σ r² over 07:00-16:00 NY, event vs control days; and the
  event/control ratio of the 07:00-16:00 total.
- **M6** (S4 replication of x1_implied_vol): ES and NQ 1h, the NY hour bar containing t0. Parkinson variance
  ln(H/L)²/(4 ln 2), event mean / control mean (and median ratio).
- **H2-CPI, H2-NFP, H2-FOMC:** on S1, VR(1) CI lower bound > 2.
- **H2-EIA:** on CL S2, R0 CI lower bound > 1.5.
- **Design rule (fixed now):**
  - The default post-event exclusion window for a class = the smallest k ∈ {5, 15, 30, 60, 90, 120} with
    C(k) ≥ 0.8 on S1.
  - The default pre-event window = 5 min, unless the [t0−5, t0) VR CI lower bound > 1.5, in which case 15 min.
- Cross-asset (S2, descriptive; n = 3 CPI, 3 NFP, 2 FOMC): R0 and VR(5) per instrument. BTC (S3): R0, VR(5).

### T3 Abnormal-move detector vs calendar (atlas 15 I19; never validated before)
- S1 1m. z = g / median of g at the same NY minute over the previous 20 weekdays (strictly earlier, causal).
  Flag if z ≥ 4 (sensitivity: 3, 6).
- Report:
  - recall on release bars (CPI/NFP 08:30, FOMC 14:00);
  - flag rate at the same minute on control days;
  - false flags per control day over 09:30-16:00 NY;
  - share of flags that fall in [t0, t0+5) of a listed event.
- **Usability rule:** the detector is usable as an "abnormal move" flag only if recall ≥ 0.6 AND false flags ≤ 1 per
  control day (09:30-16:00) at the chosen k. It is never a news detector; that use is out of scope by design.
- Report C(1) from T2. That is the share of the 3-hour excess variance that falls in the release bar itself, before the
  detector (which fires at that bar's close) could act.

### T4 Correlation stability by regime (S4, 1h)
- Returns are 1h log returns between consecutive aligned hours (exactly 1 h apart in both series).
- Regimes, assigned per NY date from information known at the prior day's close:
  - **R-VIX (primary):** prior-day VIX close vs terciles of VIX over 1990-01-02 → 2025-03-20 (before the sample).
  - **R-RV (secondary):** ES trailing 20-day sum of squared 1h returns vs its trailing 60-day median (HIGH if above);
    80-day burn-in.
- Pairs:
  - equity block: ES-NQ, ES-MYM, ES-M2K;
  - cross-asset: ES-SI, ES-CL, ES-BTC, SI-CL, SI-BTC, CL-BTC;
  - short descriptive: ES-GC, ES-ZN, GC-ZN, ES-6E, GC-6E.
- **H4a (equity block):** the raw ρ_high − ρ_low CI is > 0, AND the Forbes-Rigobon-adjusted difference CI contains 0
  (δ from ES's variance ratio). A pair supports the "volatility-induced" reading if both hold.
- **H4b (cross-asset):** "stable sign" if the pooled ρ in all three VIX regimes has CIs excluding 0 with the same
  sign. Otherwise "unstable or insignificant".
- **H4c (forecastability):**
  - Non-overlapping blocks of W = 120 aligned returns. Forecast z_b = atanh(ρ_b) from block 11 on with:
    (i) persistence z_{b−1}; (ii) the expanding mean of z_1..z_{b−1}; (iii) 0.
  - Loss = squared error in z. Persistence "wins" if the mean loss difference (persistence − expanding mean) is < 0
    with a paired bootstrap CI excluding 0.
  - Also report the noise share N = (1/(W−3)) / var(z_b).
  - **Prediction:** persistence does NOT beat the expanding mean on most pairs.
- Holm correction within H4a, H4b and H4c.

### T5 Pre-FOMC drift (Lucca & Moench 2015) and post-release direction
- **T5a:**
  - r_pre = ln(C at 13:59 NY on the decision day / C at 13:59 NY on the previous weekday). S1 NQ (n = 24 meetings,
    2023-2025); S4 ES 1h (14:00 bar open price on both days, n = 8).
  - Controls: the same window on every other weekday pair.
  - **H5a:** the mean excess (FOMC − control) CI is > 0 on S1.
  - **Prediction:** not supported (the study reported decay after 2015).
  - A directional prior is admissible only if supported on S1 AND S4.
- **T5b:**
  - For CPI, NFP and FOMC on S1: a = ln(C_{t0+4}/C_{t0−1}) (release bar plus 4 minutes) and
    b = ln(C_{t0+64}/C_{t0+4}).
  - **H5b:** Spearman ρ(a, b) ≠ 0 (CI excluding 0) per class and pooled.
  - **Prediction:** not supported (Ederington & Lee 1993: later adjustments are independent of the first minute).

## 3. Multiple testing
Primary families:
- H1 (3 minutes × S1);
- H2 (CPI, NFP, FOMC, EIA);
- H4a, H4b and H4c (each over its pairs);
- H5a and H5b (each).
Holm within each family. Everything else is descriptive.
