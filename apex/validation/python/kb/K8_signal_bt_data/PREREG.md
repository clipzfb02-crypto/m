# K8 signal / backtest / data engineering: pre-registration

Written 2026-12-04 by R10b (key K8_signal_bt_data), BEFORE any test result in this folder was computed.
Only file listings, column names and the E16 event-pickle schema had been looked at. The E16 setup results are
known (E16 report, read in full) and are the prior for T2; T2 is therefore a post-test re-analysis of splits E16
already spent, and it cannot promote any setup (section T2.6). The SHA-256 of this file goes into `out/prereg.sha256`
immediately after writing. Deviations are reported in the KB documents, with both texts.

Environments: `scratchpad/apexvenv` (numpy 2.5.5, pandas 3.1.1, scipy 1.18.1) for T0, T1, T3, T4.
T2 imports E16's own loader (`e16analysis.load`, `daily_matrix`), which imports numba; it runs in E16's
environment `scratchpad/venv_E16_setups` so the daily matrices are bit-identical to E16's. All runs use `nice -n 10`.

Sharing rule: no test in this folder fits a parameter that APEX ships. Every test is either an identity check,
an outcome-free count, or a statistical re-analysis of outcomes E16 already computed.

---

## T0 Synthetic checks of the mathematics (no market data)

- **T0.1 Discrete crossing rate.** For a stationary Gaussian sequence X_t with unit variance and lag-1 correlation rho,
  the per-bar up-crossing probability of level u is p_up(u) = P(X_{t-1} < u <= X_t) = Phi(u) - Phi2(u, u; rho).
  The expected run length above u is L(u) = (1 - Phi(u)) / p_up(u).
  Check: simulate z_t = (S_t - S_{t-20}) / sqrt(20) on a Gaussian random walk S (rho = 0.95 exactly), n = 2,000,000,
  u in {1.0, 1.5}. Pass: simulated p_up within 3% (relative) of the formula, and simulated mean run within 3% of L(u).
- **T0.2 Hysteresis entry rate.** Same z. Enter when z >= u_in, exit when z < u_out = u_in - 0.5. Descriptive:
  entries per 1,000 bars vs plain up-crossings; prediction: entries <= 0.6 x up-crossings at u_in = 1.0.
- **T0.3 RC / SPA size and power** (implementation in `k8lib.py`; stationary bootstrap, mean block 5, B = 999,
  500 Monte Carlo replications, T = 750, iid normal returns with equicorrelation 0.3, sd 1):
  - S1 size: N = 50, all means 0. Pass: rejection rate at 5% within [0.02, 0.08] for RC and for SPA_c.
  - S2 poor alternatives: 1 zero-mean strategy + 99 with mean -0.10. Prediction: SPA_c rejection within [0.01, 0.08];
    RC rejection <= SPA_c rejection (RC is conservative when many alternatives are poor).
  - S3 power, mixed: 1 strategy with mean +0.10 + 99 with mean -0.10. Prediction: SPA_c power > RC power.
  - S4 power, simple: 1 strategy with mean +0.15 + 49 zero-mean. Prediction: SPA_c power >= 0.80.

## T1 Signal persistence and duplicate prevention (spec 19.2; outcome-free, no forward data used)

- **Data:** NQL 5m and NQL 1h (2022-12-26 to 2025-12-11), ES 5m, NQ 5m (2026-01-20 to 2026-04-15, clean=True),
  ES 1h and NQ 1h (vendor 1h 2025-03-21 to 2026-04-15, adjust='panama', validated tables), BTC 1h
  (2017-01-01 to 2025-01-07). 7 datasets. Bars are processed in time order; nothing reads bar t+1.
- **Score:** z_t = (C_t - C_{t-20}) / (ATR14_t * sqrt(20)) (E2 A2), Wilder ATR14. Warm-up: first 50 bars skipped.
- **Condition:** bull B_t = z_t >= theta, bear mirror z_t <= -theta. Primary theta = 1.0; secondary 1.5.
- **Policies** (each emits bull and bear markers; counts below are bull + bear):
  - P0 STATE: emit on every bar where the condition holds.
  - P1 EDGE: emit on a false -> true transition.
  - P2 EDGE + COOLDOWN 6: P1, but an edge emits only if >= 6 bars have passed since the last EMITTED marker on that
    side (suppressed edges do not restart the clock; E16 convention).
  - P3 HYSTERESIS: a side state enters at |z| >= theta and exits when |z| < theta - 0.5; emit on entry.
  - P4 HYSTERESIS + MIN DWELL 3: P3, but the state cannot exit before 3 bars in state.
  - P5 DEBOUNCE 2: emit on the 2nd consecutive bar of a condition run (once per run).
  - P6 REFRACTORY 6: an edge emits only if the condition was false on each of the previous 6 bars before the run
    began (a gap of > 6 bars since the side's previous true bar); causal.
- **Reference episodes (offline bookkeeping only):** runs of the condition merged across gaps of <= 6 false bars.
- **Metrics per dataset and policy:** emissions per 1,000 bars; duplicate share = share of emissions that are the
  2nd or later emission inside one reference episode; miss share = share of reference episodes with no emission;
  median lag from episode start to the first emission (bars); whipsaw share = share of emissions followed by an
  opposite-side emission within 6 bars; empirical lag-1 autocorrelation of z; empirical up-crossing rate of the
  bull condition vs T0.1's formula evaluated at the empirical rho.
- **Predictions (theta = 1.0):**
  - H1.1 STATE/EDGE emission ratio >= 3 in all 7 datasets (theory at rho = 0.95: about 5).
  - H1.2 EDGE duplicate share >= 0.20 in all 7 datasets.
  - H1.3 COOLDOWN, HYSTERESIS and REFRACTORY each cut the EDGE duplicate share by >= 50% (relative) in >= 6 of 7.
  - H1.4 DEBOUNCE 2 adds exactly 1 bar of median lag and has a miss share > 0 in all 7; COOLDOWN, HYSTERESIS and
    REFRACTORY have median lag 0.
  - H1.5 (descriptive) observed up-crossing rate / Gaussian formula: reported, no pass rule (fat tails and
    volatility clustering make the Gaussian formula an approximation).

## T2 White's Reality Check and Hansen's SPA on the E16 variant universe (spec 28.5)

- **Data:** E16's event pickles `apex/validation/python/experiments/E16_setups/out/events_*.pkl` (development =
  train + validation, test = the split E16 evaluated once), loaded with E16's `load()`; daily matrices built with
  E16's `daily_matrix()` (per-day sum of net R of trades signalled that day, pooled over the family's datasets,
  zero on days without a trade). Families 5m, 15m, 1h.
- **Universes:** U1 = the 20 setups x 12 variants (k0/k1/k2 x S/R2 x 24/12; 240, 240, 228 columns, as in E16 B.4).
  U2 = U1 + the 4 rule baselines x 12 variants.
- **Statistics, benchmark = no trade (0):**
  - net R per day (primary); gross R per day (secondary); edge vs matched random per day, i.e. the daily sum of
    (nR - rnR) over events with a finite rnR (secondary).
  - White RC: V = max_k sqrt(T) mean_k; p from the stationary bootstrap of V* = max_k sqrt(T)(mean*_k - mean_k).
  - Hansen SPA (studentized): T_SPA = max(0, max_k sqrt(T) mean_k / omega_k), omega_k^2 = bootstrap variance of
    sqrt(T) mean*_k; recentring c: mu_k = mean_k * 1{sqrt(T) mean_k / omega_k >= -sqrt(2 ln ln T)}; l: max(mean_k, 0);
    u: 0. p_c, p_l, p_u reported.
  - Bootstrap: stationary, mean block 5 days (E16's block), B = 2,000, seed 20261204. Sensitivity: mean block 10.
- **Predictions (net R, U1):** H2.1 RC p > 0.10 and SPA_c p > 0.10 in all 6 family x split cells.
  H2.2 (gross R, U1) SPA_c p > 0.05 in >= 5 of 6 cells. H2.3 (edge vs random, U1) SPA_c p > 0.05 in >= 5 of 6.
- **T2.5 Minimum detectable edge.** For each family (development, primary variant k0_S_24, all setups pooled):
  per-trade sd of net R; day-cluster design effect deff = n * var(cluster sums) / (sum over trades of squared
  deviations); required trades n* = deff * ((1.645 + 0.842) sd / delta)^2 for delta in {0.02, 0.05, 0.10} R, and
  the implied calendar time at the family's mean trades per instrument-day. Descriptive.
- **T2.6 Status.** The test split was spent by E16 on 2026-11-28; R10 has re-analysed it since. T2 is a
  post-test robustness analysis. A rejection would NOT promote any setup; it would only be reported as a
  discrepancy with E16's DSR result and sent to the red team.

## T3 Continuous-contract adjustment invariants (spec 27 "contract adjustments")

- **Data:** NQ 1h and ES 1h vendor files (raw), 2025-03-21 to 2026-04-15; their confirmed roll tables from
  `apexdata.meta()` (validated for ES and NQ by R10). Series: RAW, PANAMA (apexdata adjust='panama'),
  PANAMA_TICK (the same with each size rounded to the nearest tick), RATIO (each earlier bar multiplied by
  f = (C_prev + size) / C_prev at each switch, C_prev = last close before the switch bar; applied cumulatively).
- **Identities to verify** (non-switch bars only; the switch bar itself is a mixed bar):
  - I1 PANAMA: Delta-close equals RAW's exactly (max abs diff <= 1e-9); ATR14 identical outside the 14 bars after a
    switch.
  - I2 RATIO: Delta-log-close equals RAW's (max abs diff <= 1e-12).
  - I3 PANAMA: relative error of simple returns on old bars vs RAW; prediction: max ~ sum of later sizes / price
    (NQ about 4-5%, ES about 3-4%).
  - I4 RATIO: point ranges of old bars scaled by the cumulative factor; tick-grid share of old bars < 0.10.
  - I5 PANAMA with non-tick sizes: tick-grid share of the bars before the last non-tick-multiple switch; prediction
    < 0.10 for NQ (sizes 270.17 and 230.50 are not multiples of 0.25); PANAMA_TICK restores 1.000.
  - I6 RAW: at each switch bar, the open gap in ATR14 units, and the number of confirmed pivot(3) swing levels
    (from the previous 100 bars, not yet traded through) that lie strictly between the previous close and the
    switch-bar open; prediction: >= 1 such "spurious crossing" at each of NQ's 4 switches.

## T4 Day definition and prior-day levels (spec 27 "session conventions", 14 "never hardcode local time")

- **Data:** NQL 1m (2022-12-26 to 2025-12-11), UTC bar-open stamps; days with fewer than 600 bars in the
  reference day are skipped as partial.
- **Definitions of "day":** G = CME Globex trading day [18:00 ET previous calendar day, 17:00 ET) labelled by its
  end date (reference; Pine `time_tradingday` convention); U = UTC calendar day; N = New York calendar day;
  R = RTH [09:30, 16:00) ET; D4 = calendar day in fixed UTC+4 (a chart time zone such as Asia/Dubai).
- **Measurement:** at the 09:30 ET bar of each G-day d, PDH_X = the high of the most recent COMPLETED X-day whose
  end <= that time (and likewise PDL_X). Compared with PDH_G = the high of G-day d-1. Reported per X:
  share of days with PDH_X != PDH_G (exact), share with |difference| > 0.25 x ATR_D (ATR14 of G-day ranges known
  at d, i.e. days <= d-1), median and 90th percentile of |difference| / ATR_D; same for PDL; day-block bootstrap
  95% CIs for the shares (block 5 days, B = 2,000).
- **Predictions:** PDH_R differs on >= 25% of days; PDH_U on >= 20% (the Sunday 22:00-24:00 UTC stub becomes
  Monday's "previous day"); PDH_D4 on >= 50% (its boundary falls at 15:00/16:00 ET, inside RTH); PDH_N on >= 10%.
