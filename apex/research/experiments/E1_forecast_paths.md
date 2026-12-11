# E1 · Forecast paths: which forward-path method beats a random walk, and how should uncertainty be shown?

Role: R8 forecasting engineer. Key: `E1_forecast_paths`. Code: `apex/validation/python/experiments/E1_forecast_paths/`.
Spec: section 14 (one forward path, horizons 20-120 bars, default 60), sections 15, 20 and 25.

---

## 1. Pre-registration (written 2026-11-27 09:49 UTC, before any forecast result was computed)

Only data checks had been run when this section was written: timezone, duplicates, gaps and jumps.
Nothing in this section was changed after results were seen. Any later deviation is listed in section 9 with both versions.

### 1.1 Data
- **CME futures** (clone of axb0306/cme-futures-ohlc). Timestamps are UTC: the missing hour is 17:00 New York (the CME maintenance break) in both EST and EDT. There are no duplicates, no non-monotonic stamps and no bad OHLC rows.
  - **5m:** resampled from the 1-minute files (UTC 5-minute bins, left-labelled, empty bins skipped). NQ, ES, YM, RTY, CL and GC, 2026-01-20 → 2026-04-15.
    - GC 1-minute is clean (0 jump-and-back events), so GC 5m is included.
    - CL has genuine March-2026 shock bars. Volume is normal, they are not contract interleaving, and they are kept.
  - **1h:** NQ, ES, YM and RTY 2025-03-21 → 2026-04-15; CL from 2025-06-01.
    - **GC 1h is excluded.** It interleaves two contract months: 747 bar-to-bar jumps over 1.5%, 290 of them jump-and-back, and the off-month bars have volumes of 1-6. A repair is possible but was not attempted.
- **BTC 1h:** 2016-01-01 → 2025-01-07, 79,057 bars, no gaps.

### 1.2 Common definitions
- Decision at the close of bar t. Every feature uses bars ≤ t. Pivots count only from their confirmation bar (pivot length 5, so the confirmation bar is p+5).
- ATR = Wilder ATR(14) at t.
- Horizons H ∈ {20, 60, 120} bars; **primary H = 60**.
- Forecast object: a path P̂(t,k), k = 1..H, for the close at t+k.
- Origins: every bar after the warmup with t+120 inside the data. The origin set is the same for every method and horizon.
- **Walk-forward, expanding window.**
  - First fit at T0 = 2000 bars (5m), 1500 (CME 1h) or 3000 (BTC 1h).
  - Refit every R = 500 bars (5m), 250 (CME 1h) or 2000 (BTC 1h).
  - Training origins at refit T are s ≤ T − 121. This is the purge: every training outcome, up to s+120, is realized before T.
- **Development / holdout.** The walk-forward range [T0, n−121] is split chronologically at its midpoint.
  - **Holdout = second half. It is the headline result.**
  - The first half is reported as "WF-dev".
  - An in-sample (IS) diagnostic fits once on the dev half and evaluates on the same dev half.

### 1.3 Methods (each computed only from data ≤ t; parameters only from purged training origins)
| id | Method | Path P̂(t,k) − C_t |
|---|---|---|
| a | Zero-drift random walk (**baseline**) | 0 |
| a2 | Historical mean drift (baseline) | μ̂·k·ATR_t. μ̂ is the training mean of (C_{s+1} − C_s)/ATR_s. |
| b50, b100, b200 | Rolling OLS drift, anchored at the last close | β_L·k. β_L is the OLS slope of close on bar index over the last L bars. |
| bL100 | Rolling OLS, anchored at the line end | (ŷ_t − C_t) + β_100·k |
| c0 | Naive momentum (engine-style, not fitted) | ATR_t·m_t·Σ_{j≤k} 0.5^{(j−1)/12}. m_t = EMA_20 of x, where x_t = ΔC_t/ATR_{t−1}. |
| c | Momentum persistence, decay fitted online | ATR_t·b̂·m_t·Σ_{j≤k} φ̂^{j−1}. c_k = Σ m_s·y_{s,k}/Σ m_s², with y_{s,k} = (C_{s+k} − C_{s+k−1})/ATR_s for k = 1..120. (b̂, φ̂) fit c_k = b·φ^{k−1} by least squares, half-life on the grid {1, 2, 3, 5, 8, 12, 20, 30, 50, 80, 120, 200, 500, ∞}. |
| d | Volatility-scaled drift, √time, time-of-day clock | κ̂·clip(z_t, ±3)·σclk(t,k). z_t = (C_t − C_{t−100})/(C_t·√ℓ_t·√100). See the note below the table for σclk. κ̂ is the least-squares fit through the origin of (C_{s+60} − C_s)/σclk(s,60) on clip(z_s). |
| e | State-dependent drift | ATR_t·M_state(k). M is the training mean of (C_{s+k} − C_s)/ATR_s within the state. A state with fewer than 300 training origins gets 0. |
| f | Target-aware bridge | p̂(bucket,H)·(L − C_t)·min(1, k/k̂*(bucket)). See the note below the table. |
| g | Shrinkage blend | (1/5)·Σ_m β̂_{m,H}·(P̂_m(k) − C_t) over m ∈ {b100, c, d, e, f}. See the note below the table. |

- **σclk (method d):** σclk(t,k) = C_t·√(ℓ_t·Σ_{j=1..k} v(slot_{t+j})).
  - v is the training time-of-day variance factor of squared returns. Buckets are 30 minutes of NY time for 5m, the NY hour for CME 1h and the UTC hour for BTC.
  - Future slots follow the sequence of active slots (slots present on at least 50% of days in the first 2000 bars), so the maintenance break and weekends are skipped.
  - ℓ_t is an EWMA of squared return / v(slot), with half-life 288 bars (5m) or 120 bars (1h).
- **States (method e):** 9 states = structure bias × volatility tercile.
  - Structure bias is the direction of the last break of structure: the close crosses the latest confirmed swing high (bull) or swing low (bear). Pivot length 5.
  - The volatility tercile comes from the percentile rank of ATR_t/C_t in the trailing 500 bars, with cuts at 1/3 and 2/3.
- **Target (method f):** L is the nearest level on the bias side.
  - Candidates: the untaken prior-day high or low (the CME day starts at 18:00 NY; BTC uses the UTC day), and the unbroken confirmed swing highs or lows.
  - Distance buckets, in ATR: [0, 0.5, 1, 1.5, 2, 3, 4, 6, 10, ∞).
  - p̂ = the training reach rate within H in that bucket. k̂* = the training median bars-to-hit among hits within 120 bars.
  - A bucket with fewer than 50 training origins gets 0. The target is never assumed to be hit.
- **Shrinkage weights (method g):** β̂ = the least-squares slope through the origin of the realized H-move on that component's walk-forward forecast, clipped to [0,1]. It needs at least 1000 such origins; otherwise it is 0.
- **Variant count:** 11 non-baseline variants (a2, b50, b100, b200, bL100, c0, c, d, e, f, g) × 3 horizons = **33 tests per pool**. There are 3 pools: CME 5m, CME 1h and BTC 1h.

### 1.4 Metrics
1. **Terminal error.** e = (P̂(t,H) − C_{t+H})/ATR_t; report MAE (primary) and RMSE, each as a ratio to the random walk.
   - Diebold-Mariano test on the loss differential, one-sided (H1: the method beats the RW). Newey-West HAC with Bartlett lag H, plus the Harvey-Leybourne-Newbold correction.
   - Pooled test per pool: the cross-sectional mean of the per-timestamp loss differential across symbols, which keeps the cross-symbol correlation, then HAC-DM on that series.
   - Holm and BH corrections over the 33 tests.
   - 95% CI of the MAE ratio by circular block bootstrap (block 2H, 1000 replications).
2. **Directional accuracy at H.** The sign of P̂(t,H) − C_t against the sign of C_{t+H} − C_t; zero forecasts and zero moves are excluded and counted.
   - Wilson 95% CI on the **non-overlapping** subsample (every H-th origin), per symbol.
   - Pooled: block-bootstrap CI on timestamps.
   - Compared with 50% and with an always-up baseline (paired difference, block bootstrap).
3. **Path-shape error.** PMAE_H = mean over k = 1..H of |P̂(t,k) − C_{t+k}|/ATR_t; report the ratio to the RW and the HAC-DM test.
4. **Uncertainty bands.** Rolling out-of-sample residual quantiles (10/50/90), using only residuals already realized at t (origin s ≤ t − k).
   - U0: per-horizon empirical quantiles of resid/ATR_t.
   - U1: √k scaling. The quantiles of resid/(ATR_t·√j) for j ∈ {10, 20, 40, 60, 90, 120}, averaged across j.
   - U2: as U1, with σclk(t,j) as the scale.
   - U3: U0 estimated within the current volatility tercile.
   - U4: Gaussian ±1.2816·σclk, uncalibrated.
   - Primary window: the last W = 2000 realized origins. Sensitivity: W ∈ {100, 250, 500, 1000, 2000, 4000, expanding}.
   - Report coverage of [q10, q90] (nominal 80%), both tail rates (nominal 10% each), the q50 exceedance (nominal 50%), the mean width and the interval score (α = 0.2). Break these down by k ∈ {20, 60, 120} and by volatility tercile.
5. **Economic check (secondary).** On non-overlapping origins: trade in the forecast's direction, enter at O_{t+1}, exit at O_{t+H+1}.
   - Cost per side, commission included: NQ 2 ticks, ES 1.25, YM 2, RTY 2, CL 1.25, GC 1.25; BTC 5 bp.
   - Report the mean net P&L per trade in ATR units and in ticks, a block-bootstrap CI and the Deflated Sharpe Ratio over the 33 trials.

### 1.5 Pass criteria
- **A method "genuinely beats the RW"** on a pool at horizon H only if all of these hold on the **holdout**:
  - (a) the pooled MAE ratio is below 1 with one-sided DM p_Holm < 0.05 over the 33 tests;
  - (b) the MAE ratio is below 1 in at least 2/3 of that pool's symbols;
  - (c) the MAE ratio is below 1 in WF-dev as well.
- **Practically meaningful** means an MAE reduction of at least 2%. Anything smaller is reported as negligible, even if it is significant.
- **Directional edge:** the per-symbol non-overlapping Wilson lower bound is above 50%, and the method beats always-up with a bootstrap CI that excludes 0.
- **Calibrated band:** holdout coverage of [q10, q90] within ±5 pp of 80% at every k, and within ±8 pp in every volatility tercile.
- **Minimum band sample:** the smallest W at which pooled holdout coverage is within ±3 pp of 80% and the interval score is within 2% of the best W.
- **Expected outcome (prior, stated before the run).** The study found direction ≈ random walk and volatility structured. My prior: no drift method passes. If any passes, it will be small (< 2%). Volatility-clock bands should calibrate better than ATR·√k.

---

## 2. Resume audit: what was inherited, what was checked (2026-11-28)

An earlier attempt was interrupted by a usage limit. It left section 1, `e1_run.py`, a complete set of forecast files in `out/`, and an `e1_eval.py` that died during its first stage, so no results existed.

- **Pre-registration timing.** The report file was last written at 09:50 UTC on 2026-11-27. The first forecast output was written at 09:55 UTC. Section 1 is kept byte-for-byte; its SHA-256 before this section was appended was `fd1e5609…a31`.
- **Checks run in this session** (`e1_verify.py`):
  - **Timezone.** On NQ 1h the missing daily hour is 22:00 UTC in January and 21:00 UTC in July, which is 17:00 New York in both cases. The stamps are UTC, as section 1 says.
  - **GC 1h.** 747 bar-to-bar jumps over 1.5%, 289 of them jump-and-back (section 1 said 290; the difference is the counting rule). The jump-and-back bars have a median volume of 4, against 257 overall. This confirms the two contract months are interleaved, so GC 1h stays **excluded**.
  - **GC 1-minute.** 7 jumps and 0 jump-and-back, so GC 5m is kept.
    - **[R10 correction]** The 1.5% rule is too coarse for this file. It misses 166 interleaved prints on 2026-01-20 to 01-23, each about 0.7% off the main contract. It also misses that from CME day 2026-03-30 to the end of the file the series follows a thin, sparse contract: daily volume under 4k against a file median of about 170k, and 5-554 one-minute bars a day. That tail holds 483 of the 5,886 GC 5m holdout origins. See the R10 section.
      - **[R10, second pass]** The median full-session day before 2026-03-27 trades about 133k, not 170k. The thinning starts on CME day 2026-03-27 (21k), and 759 holdout origins fall from that day on. The January prints come before the first GC 5m origin (2026-01-29), so they touch only early features and training.
  - **CL 1h.** 17 jump-and-back bars, 16 of them in March-April 2026. Their median volume is 9,691, against 3,375 overall. These are genuine shock bars and are kept.
    - **[R10 addition]** The CL 1h file also has three multi-day holes that the code treats as consecutive bars:
      - 2025-06-20 → 07-13, with a −11.2% close-to-close step (log return; −10.6% simple);
      - 2025-07-31 → 08-10, with a −10.1% step (log; −9.6% simple);
      - 2025-11-30 → 12-07.

      It also has 20 low-volume off-contract bars, on 2025-06-19/20 and 09-01. All of these fall in training or WF-dev, before the CL holdout starts on 2026-01-08.
    - **[R10 addition]** At the index calendar spread (0.4-1.3%), the 1h files of NQ, ES, YM and RTY contain off-contract bars that the 1.5% rule cannot see. These are thin deferred-contract segments or interleaving around the June and September 2025 rolls: 90 / 14 / 62 / 42 bars. The YM and RTY 1-minute files have 3 and 7 such prints on 2026-03-15 to 03-18, inside the 5m holdout. See the R10 section.
      - **[R10, third pass]** The data lab's independent off-contract rule finds more of these prints in the 5m holdout: YM 5 (3 on 03-16/18 and 2 on 04-02) and RTY 16 (13 on 03-15 to 03-18 and 3 on 04-02/03). Rerunning the CME 5m pool on the data lab's cleaned bars changes no conclusion (R.6).
  - **Feature truncation test.** Features computed on `data[:N]` equal the full-data features at every bar < N. Tested on NQ 1h (N = 3001), NQ 5m (N = 7777) and BTC 1h (N = 20011). Features checked: ATR, momentum, OLS slopes and line end, structure bias, volatility tercile, target level and distance bucket, squared returns and clock position. No mismatches.
  - **Fit truncation test.** Every walk-forward parameter fitted at refit T is identical whether the data ends at bar T or at the full length. Tested on NQ 1h (T = 2750) and ES 5m (T = 6000). Parameters checked: a2 μ; c b and half-life; d κ and ℓ; the e state means; the f reach rates and median hit times; and the training hit times.
- **Code-review findings** (disclosed in section 9; none changes a conclusion):
  - (i) The active-slot calendar for CME 1h uses the first 2000 bars, which run 500 bars past T0 = 1500.
  - (ii) The f and g paths at non-anchor horizons feed only the U1/U2 bands for those two methods.
  - (iii) Pandas deprecation fixes in `e1_eval.py`, which do not change any number.
- **Rerun.** `e1_run.py` and `e1_eval.py` were both rerun end to end in this session (venv: numpy 2.5.5, pandas 3.1.1, scipy 1.18.1). Every number below comes from that rerun.
- **Data lab.** `apex/validation/python/apexdata.py` and `data_catalog.json` did not exist at run time, so the raw files were loaded directly, as described in section 1.1.

## 3. Samples

| series | bars | WF origins | WF-dev / holdout origins | holdout period (UTC) |
|---|---|---|---|---|
| NQ, ES, YM, RTY 5m | 16,774-16,787 | 14,654-14,667 | ≈7,330 / ≈7,330 each | 2026-03-09 → 2026-04-15 |
| CL 5m | 16,613 | 14,493 | 7,246 / 7,247 | 2026-03-09 → 2026-04-15 |
| GC 5m | 13,892 | 11,772 | 5,886 / 5,886 | 2026-03-02 → 2026-04-15 |
| NQ, ES, YM, RTY 1h | 6,270-6,271 | 4,650-4,651 | 2,325 / 2,325 each | 2025-11-12 → 2026-04-15 |
| CL 1h | 4,520 | 2,900 | 1,450 / 1,450 | 2026-01-08 → 2026-04-15 |
| BTC 1h | 79,057 | 75,937 | 37,968 / 37,969 | 2020-09-03 → 2025-01-07 |

- Holdout origins per pool: CME 5m 42,459; CME 1h 10,751; BTC 1h 37,969.
- The origins overlap, so the number of independent H-bar windows is about origins/H. At H = 60 that is ≈700 (CME 5m), ≈180 (CME 1h) and ≈630 (BTC).
  - **[R10, fourth pass] correction: the CME figures count each symbol's windows separately, so they overstate the independent sample about 5×.** The symbols of a pool trade at the same timestamps and co-move:
    - Distinct holdout timestamps: 7,333 (CME 5m), 2,325 (CME 1h), 37,969 (BTC). At H = 60 that is **≈122 (CME 5m), ≈39 (CME 1h) and ≈633 (BTC)** distinct-time 60-bar windows; at H = 120, ≈61 / ≈19 / ≈316.
    - The 60-bar moves of NQ, ES, YM and RTY correlate at 0.92 (5m) and 0.77 (1h) on average.
    - For b100 and c0 the pooled loss differential carries the information of only about 1.2-1.4 (CME 5m) and 1.7-2.1 (CME 1h) independent symbols (`e1_r10d_dependence.py`, part A).
    - The pre-registered pooled DM test and the block-bootstrap CIs already work on the cross-sectional mean per timestamp, so they include this dependence. Only this count was overstated. See R.7.
- There is no BTC 5m file, so BTC appears at 1h only.

## 4. Results: point forecasts (terminal error at t+H, holdout = headline)

**Verdict: 0 of 99 pre-registered tests pass (11 variants × 3 horizons × 3 pools).**
- **MAE (primary) and path-MAE.** No test reaches even a nominal one-sided p < 0.05 before correction. The smallest raw p is 0.28 for MAE and 0.29 for path-MAE, and every Holm-adjusted p is 1.
- **RMSE (secondary).** The only nominal wins are g on BTC at all three horizons: RMSE ratio 0.999 / 0.997 / 0.996 at H = 20 / 60 / 120, raw p 0.030 / 0.020 / 0.050, Holm 0.96 / 0.67 / 1.
  - The gain is a 0.1-0.4% RMSE reduction with no MAE gain (MAE ratio 1.000-1.003). It slightly trims large misses during BTC trends, consistent with BTC's positive fitted momentum coefficient.
  - It is 5-20 times smaller than the 2% practical threshold and does not survive correction.
- **Best holdout MAE ratio:** 0.997, for method c on CME 1h at H = 60 (raw p = 0.28, CI [0.987, 1.007]).
- **The in-sample diagnostic (IS) looks far better than out of sample.** IS shows several Holm-significant "wins", for example:
  - g: CME 1h H = 20, MAE 0.989, Holm 0.003;
  - g: BTC H = 20, RMSE 0.996, Holm 0.001.
  - e: CME 1h H = 60 has an IS MAE of 0.939 (raw p 0.019).

  All of these disappear on the holdout. Fitting and testing on the same period would have produced a false positive.

### 4.1 H = 60 (primary)

Column guide: MAE ratio vs RW [95% block-bootstrap CI] · one-sided DM p, raw (Holm) · symbols with ratio < 1 · RMSE ratio · path-MAE ratio · WF-dev MAE ratio · IS MAE ratio.

| method | CME 5m | CME 1h | BTC 1h |
|---|---|---|---|
| a2 hist. drift | 1.002 [0.993, 1.011] · 0.66 (1) · 1/6 · 1.003 · 1.000 · 1.007 · 1.001 | 1.011 [0.978, 1.042] · 0.74 (1) · 1/5 · 1.015 · 1.008 · 0.948 · 0.952 | 1.002 [0.993, 1.012] · 0.68 (1) · 0/1 · 0.997 · 1.001 · 1.000 · 0.995 |
| b50 OLS | 1.467 [1.359, 1.592] | 1.722 [1.591, 1.863] | 1.434 [1.373, 1.496] |
| b100 OLS | 1.381 [1.257, 1.510] | 1.362 [1.221, 1.506] | 1.268 [1.216, 1.325] |
| b200 OLS | 1.312 [1.184, 1.472] | 1.156 [1.093, 1.229] | 1.182 [1.139, 1.228] |
| bL100 OLS line end | 1.547 [1.393, 1.730] | 1.492 [1.300, 1.701] | 1.402 [1.335, 1.475] |
| c0 engine momentum | 1.121 [1.082, 1.163] | 1.193 [1.133, 1.253] | 1.126 [1.102, 1.150] |
| c fitted momentum decay | 1.002 [1.001, 1.003] · 1 (1) · 1/6 · 1.001 · 1.001 · 1.005 · 1.002 | 0.997 [0.987, 1.007] · 0.28 (1) · 3/5 · 0.997 · 1.001 · 0.999 · 0.995 | 1.006 [1.001, 1.010] · 1 (1) · 0/1 · 0.998 · 1.006 · 1.009 · 1.006 |
| d vol-scaled + clock | 1.006 [1.002, 1.011] · 1 (1) · 0/6 · 1.002 · 1.006 · 1.010 · 1.003 | 0.999 [0.977, 1.024] · 0.47 (1) · 3/5 · 1.004 · 1.001 · 1.004 · 0.995 | 1.008 [0.999, 1.017] · 0.97 (1) · 0/1 · 0.999 · 1.012 · 1.012 · 1.010 |
| e state drift | 1.014 [0.998, 1.030] · 0.97 (1) · 0/6 · 1.010 · 1.012 · 1.018 · 1.006 | 1.021 [0.975, 1.066] · 0.80 (1) · 0/5 · 1.025 · 1.016 · 1.005 · **0.939** | 1.007 [0.996, 1.019] · 0.92 (1) · 0/1 · 0.997 · 1.007 · 1.008 · 0.998 |
| f target bridge | 1.032 [1.013, 1.054] | 1.067 [1.033, 1.104] | 1.031 [1.020, 1.043] |
| g shrinkage blend | 1.000 [0.999, 1.001] · 0.58 (1) · 1/6 · 1.000 · 1.000 · 1.001 · 0.998 | 1.002 [0.996, 1.007] · 0.76 (1) · 3/5 · 1.003 · 1.001 · 0.998 · 0.975 | 1.000 [0.997, 1.004] · 0.56 (1) · 0/1 · 0.997 · 1.002 · 0.999 · 0.998 |

- The b, c0 and f rows show the MAE ratio [CI] only. Each of them has raw p = 1 and Holm p = 1 in every pool.
- Random-walk MAE in ATR units (holdout):
  - CME 5m: 2.68 / 5.10 / 7.93 at H = 20 / 60 / 120;
  - CME 1h: 2.72 / 4.62 / 5.91;
  - BTC: 2.58 / 4.91 / 7.45.

### 4.2 By family, across all horizons (H = 20, 60, 120)

- **b: regression drift extrapolation.** 7% to 118% worse than the RW in every pool and horizon, and in every symbol (0 of 12 symbols below 1 in any cell). It gets worse with a longer horizon and a shorter window: CME 1h H = 120 b50 is 2.176 [1.858, 2.535]. Extending a fitted trend line is the worst choice tested.
- **c0: naive engine-style momentum** (EMA of normalized returns, fixed 12-bar half-life). 6.5% to 23% worse everywhere, with every CI above 1.
- **f: target-aware bridge to the nearest DOL-style level, weighted by the past reach rate.**
  - 2.3% to 6.7% worse, and all 9 pool × horizon CIs exclude 1 on the worse side. Examples: CME 1h H = 60 1.067 [1.033, 1.104]; BTC H = 20 1.042 [1.034, 1.050].
    - **[R10, fourth pass] qualifier: robustly 8 of 9.** A Monte Carlo under a known null shows that the pre-registered 95% block-bootstrap CIs cover only 0.91-0.93 at these sample sizes (R.7). The CME 5m H = 120 cell (1.023 [1.002, 1.046]) is marginal: once the CI is widened to true 95% coverage its lower bound is 0.999, and the worse-direction DM test gives Holm p = 0.095. The other 8 cells stay significant under both checks.
  - It is never better than the RW in any symbol.
  - Shaping the path toward the nearest liquidity level makes the forecast measurably less accurate, even when the shift is discounted by its historical reach rate.
- **e: state-dependent drift** (structure bias × volatility tercile).
  - 0.6% to 4.8% worse out of sample. It is the clearest overfit: on CME 1h at H = 60 it looks 6.1% better in-sample (IS 0.939) and is 2.1% worse on the holdout.
  - The state means are not stable enough to extrapolate.
- **c (fitted decay), d (vol-scaled drift with clock), a2 (historical drift), g (shrinkage).**
  - At H = 60 their MAE ratios are 0.997-1.011, and no difference is significant.
  - Over all horizons and pools they run from 0.997 to 1.022. The only values below 1 are 0.997-0.999 (c and d on CME 1h), and none is significant.
  - **[R10 correction]** None is significantly *better*, but some are significantly *worse*. The block-bootstrap CI lies above 1 in 3 of the 12 H = 60 cells: c on CME 5m [1.001, 1.003], c on BTC [1.001, 1.010] and d on CME 5m [1.002, 1.011]. Over all horizons it lies above 1 in 11 of 36 cells: c in 6, d in 4 and g in 1, all on CME 5m or BTC. The excess is 0.1-1.9%, which is negligible, and every one of these bounds stays above 1 with blocks of 4H and 8H.
    - The values below 1 also include g on CME 1h at H = 20 (0.9996) and a2 on CME 5m at H = 20 (1.0000 to four decimals).
  - The fitted parameters are unstable:
    - The momentum coefficient b of c changes sign by instrument. At 1h it is negative in every NQ and ES block (median −0.20 and −0.27, which is short-term reversal); at 5m its sign is mixed; for BTC it is positive.
    - The κ of d changes sign by instrument: CL 1h −0.34, BTC +0.17, NQ 5m −0.06.
    - **[R10, second pass]** The negative sign holds at 1h in every CME symbol, not only NQ and ES: YM in 18 of 19 blocks (median −0.08), RTY in 19 of 19 (−0.11) and CL in 12 of 12 (−0.07). That is 87 of 88 CME 1h blocks.
    - **[R10 check]** The negative 1h coefficient is not an artefact of the off-contract bars. On the repaired data it is still negative in all 19 NQ and all 19 ES blocks, with medians of −0.17 and −0.25.
  - **g behaves as designed: it shrinks to almost nothing.** Its fitted weights are 0 in many blocks; YM 5m and GC 5m made exactly zero forecasts on 4,738 and 4,272 holdout origins. The result is a near-RW path with no measurable gain.
- **Best per pool and horizon** (holdout MAE ratio, Holm p):
  - CME 5m: H = 20 a2 1.000 (1); H = 60 g 1.000 (1); H = 120 g 1.000 (1).
  - CME 1h: H = 20 d 0.999 (1); H = 60 c 0.997 (1); H = 120 c 1.004 (1).
  - BTC: H = 20 a2 1.001 (1); H = 60 g 1.000 (1); H = 120 g 1.003 (1).

### 4.3 Power

The CI half-widths of the near-zero methods are:
- ±0.1% for g on CME 5m;
- ±1.0% for c on CME 1h;
- ±2.4% for d on CME 1h;
- ±0.4-1.0% on BTC.

The pre-registered "practically meaningful" threshold is a 2% MAE reduction. An effect of that size would have been detected on CME 5m and BTC. On CME 1h, detection is borderline for the noisiest method (d). The null is therefore informative, not just underpowered.

**[R10 correction] The power claim above is too strong.** The R10 verifier computed the power of the pre-registered test itself (one-sided HAC/HLN DM), using each method's observed loss-differential variance (`e1_r10b_stats.py`). Each cell shows the probability of detecting a 2% MAE reduction, unadjusted at α = 0.05 / at the first Holm step, α = 0.05/33:

| pool, H | a2 | c | d | e | g |
|---|---|---|---|---|---|
| CME 5m, 60 | 1.00 / 0.96 | 1.00 / 1.00 | 1.00 / 1.00 | 0.86 / 0.40 | 1.00 / 1.00 |
| CME 5m, 120 | 0.82 / 0.34 | 1.00 / 1.00 | 1.00 / 1.00 | 0.29 / 0.03 | 1.00 / 1.00 |
| CME 1h, 20 | 0.95 / 0.62 | 1.00 / 1.00 | 0.94 / 0.61 | 0.58 / 0.13 | 1.00 / 1.00 |
| CME 1h, 60 | 0.31 / 0.03 | 0.99 / 0.88 | 0.60 / 0.14 | 0.20 / 0.02 | 1.00 / 1.00 |
| CME 1h, 120 | 0.14 / 0.01 | 0.92 / 0.53 | 0.31 / 0.04 | 0.11 / 0.01 | 1.00 / 1.00 |
| BTC, 60 | 1.00 / 0.94 | 1.00 / 1.00 | 1.00 / 0.96 | 0.99 / 0.84 | 1.00 / 1.00 |
| BTC, 120 | 0.78 / 0.30 | 1.00 / 1.00 | 0.99 / 0.84 | 0.69 / 0.20 | 1.00 / 1.00 |

At H = 20, every cell on CME 5m and BTC is 1.00 / 1.00.

- **Where the null is informative:**
  - c and g in every pool, except c on CME 1h at H = 120, which reaches only 0.53 at the Holm level;
  - every method in the table on CME 5m and BTC at H ≤ 60, except e on CME 5m at H = 60.
- **Where it is not informative:**
  - a2, d and e on CME 1h at H ≥ 60;
  - e and a2 at H = 120.

  In these cells a real 2% gain would usually have been missed. They are not evidence that such a gain is absent.
- **The b, c0 and f verdicts do not depend on power:** they are significantly worse than the RW.

## 5. Results: directional accuracy at H (holdout)

**No method shows a directional edge**, under either reading of the criterion (Wilson lower bound > 50% in at least 2/3 of symbols, or in every symbol, plus beating always-up with a CI that excludes 0).

- **H = 60, pooled accuracy and always-up rate:**

  | pool | accuracy range of the 11 methods | always-up |
  |---|---|---|
  | CME 5m | 0.482-0.513 | 0.502 |
  | CME 1h | 0.411-0.554 | 0.537 |
  | BTC | 0.497-0.529 | 0.529 |

  - No method beats always-up with a CI excluding 0.
  - On CME 1h several methods are significantly **worse** than always-up:

    | method | diff vs always-up [95% CI] |
    |---|---|
    | b50 | −0.126 [−0.200, −0.044] |
    | f | −0.110 [−0.192, −0.021] |
    | c0 | −0.081 [−0.149, −0.014] |
    | a2 | −0.034 [−0.061, −0.009] |
    | e | −0.025 [−0.050, −0.002] |

  - **[R10, third pass]** The list above is CME 1h only. At H = 60, c on BTC is also significantly worse than always-up: −0.032 [−0.062, −0.001]. Over all horizons, 28 of the 99 holdout cells are significantly worse than always-up (CME 1h 9, BTC 19, CME 5m 0), and none is better. On BTC at H = 20 and 120 almost every method trails always-up, because BTC rose over the 2020-2025 holdout.

- **Per-symbol non-overlapping Wilson intervals with a lower bound above 50%** (only 2 cells out of all methods × symbols at H = 60):
  - CME 1h, method c, YM: 0.744 [0.589, 0.854], n = 39.
  - BTC, method e: 0.540 [0.501, 0.579], n = 633. It does not beat always-up: −0.004 [−0.011, 0.005].
  - Method c on CME 1h was below always-up in WF-dev (0.515 vs 0.588). Both cells are what chance alone produces across this many cells.
- **The always-up rate is not skill.** The 50-54% always-up rates reflect each window's drift. APEX should never present "direction correct x%" for the path.

## 6. Results: path-shape error (MAE over steps 1..H)

- The best path-MAE ratio is 1.000-1.002 in every pool and horizon (g, c or a2). The smallest raw p is 0.29, and every Holm p = 1.
- Across all horizons, the b family is 5-84% worse along the whole path, c0 is 11-21% worse and f is 4-8% worse.
- **No method draws a better path than the flat line at the last close.**

## 7. Results: economic check (secondary; holdout, non-overlapping, after costs)

Costs are round trips in ATR units:
- 5m: NQ 0.045, ES 0.13, YM 0.10-0.13, RTY 0.15, CL 0.065, GC 0.03.
- CME 1h: 0.013-0.05.
- BTC: 0.15.

These costs are small next to the typical absolute move over H, which the RW MAE puts at 2.6-7.9 ATR. Costs are not what blocks an edge.

Of 99 trials, 38 have a positive mean. Three have a CI lower bound above 0; about 2.5 are expected by chance at a 2.5% one-sided tail.

| pool | H | method | mean net / trade (ATR) [95% CI] | trades | DSR |
|---|---|---|---|---|---|
| CME 1h | 60 | c | +1.52 [0.14, 3.15] | 180 | 0.555 |
| BTC 1h | 120 | a2 | +1.37 [0.15, 2.68] | 316 | 0.296 |
| BTC 1h | 60 | e | +0.58 [0.04, 1.21] | 633 | 0.210 |

- **[R10 note]** The count of trials with a CI above 0 is Monte Carlo-sensitive. The bootstrap draws from one shared RNG stream, so the count depends on the seed and on the call order. Rerunning the economic bootstrap with five seeds gives 2, 3, 4, 4 and 4 such trials, always among CME 1h c at H = 60, BTC a2 at H = 60 and 120, and BTC e at H = 60 and 120. The DSR does not use the bootstrap and is unchanged.
- **The maximum DSR is 0.555, far below 0.95.** None survives deflation for 33 trials per pool.
  - **[R10, third pass]** The DSR is computed on weekly returns, so its sample is the number of holdout weeks: 7 per trial on CME 5m, 20-22 on CME 1h and 225-227 on BTC. On CME 5m it rests on 7 observations and says little either way. The conclusion does not depend on it, since no trial's bootstrap CI or DSR comes close to a pass.
- The CME 1h c result rests on 39 trades per symbol over five months. Its MAE ratio is not significant (p = 0.28), and its WF-dev direction was below always-up.
- The BTC a2 result is long-the-historical-drift, which is buy-and-hold in a 2020-2025 bull market.

## 8. Results: uncertainty bands

### 8.1 Pre-registered schemes (holdout, window W = 2000, random-walk centre)

Each cell shows the coverage of [q10, q90] at k = 20 / 60 / 120 (nominal 0.80) · the low / mid / high volatility-tercile coverage at k = 60 · the interval score at k = 60 (ATR units).

| scheme | CME 5m | CME 1h | BTC 1h |
|---|---|---|---|
| U0 empirical per horizon | 0.793 / 0.786 / 0.766 · 0.728 / 0.782 / 0.858 · 26.97 | 0.797 / 0.782 / 0.805 · 0.625 / 0.779 / 0.890 · 22.20 | 0.794 / 0.786 / 0.767 · 0.686 / 0.810 / 0.879 · 27.51 |
| U1 ATR·√k pooled | 0.819 / 0.780 / 0.739 · 0.718 / 0.779 / 0.854 · 26.77 | 0.787 / 0.787 / 0.833 · 0.637 / 0.782 / 0.891 · 21.92 | 0.802 / 0.780 / 0.754 · 0.679 / 0.805 / 0.875 · 27.31 |
| U2 time-of-day clock pooled | 0.822 / 0.794 / 0.779 · 0.830 / 0.803 / 0.745 · 27.08 | 0.746 / 0.768 / 0.813 · 0.764 / 0.776 / 0.763 · 21.49 | 0.800 / 0.783 / 0.759 · 0.757 / 0.792 / 0.806 · 26.31 |
| **U3 per horizon within vol tercile** | 0.786 / 0.777 / 0.757 · 0.788 / 0.768 / 0.771 · 27.25 | 0.786 / 0.778 / 0.794 · 0.741 / 0.801 / 0.785 · 21.29 | 0.789 / 0.768 / 0.744 · 0.766 / 0.772 / 0.768 · 27.64 |
| U4 Gaussian ±1.28·σclk | 0.868 / 0.841 / 0.834 · 0.874 / 0.842 / 0.802 · 26.75 | 0.805 / 0.843 / 0.882 · 0.843 / 0.843 / 0.844 · 21.29 | 0.834 / 0.814 / 0.789 · 0.804 / 0.813 / 0.826 · 25.78 |

**Pass criterion:** coverage within ±5 pp of 80% at every k, and within ±8 pp in every volatility tercile.

| scheme | passes on | notes |
|---|---|---|
| U3 | CME 5m, CME 1h | Fails BTC: k = 120 coverage 0.744. |
| U2 | CME 5m, BTC | Fails CME 1h: k = 20 coverage 0.746, worst tercile deviation 11.8 pp (high-volatility tercile at k = 20: 0.682). **[R10, third pass: this note said "tercile spread 11.8 pp"; 11.8 pp is the worst tercile's distance from 80%, not a spread.]** |
| U4 | BTC only | Over-covers CME by up to 8 pp (0.83-0.88 everywhere except CME 1h k = 20, which is 0.805). Fat tails make ±1.28σ wider than the empirical 80%. |
| U0, U1 | none | Every pool fails on terciles: the worst tercile deviation for the RW centre is 11.5-17.5 pp. |

- **Why unconditional bands fail.** They under-cover in low volatility (0.63-0.73 at k = 60) and over-cover in high volatility (0.85-0.89). Volatility mean-reverts, so ATR-normalized moves are larger after quiet periods and smaller after loud ones.
- **What conditioning on the volatility tercile does.** It removes that bias. The tercile coverage spread at k = 60 falls from 13-27 pp (U0) to 1-6 pp (U3).
- **No scheme passes all three pools.**
- **[R10 note] The pass/fail verdicts near the ±5 pp line are within sampling error.** The verdicts use point estimates. The weekly-block 95% CIs of coverage that `e1_eval.py` already stores are wide:
  - CME 5m U3: k = 120 0.757 [0.708, 0.815];
  - CME 1h U3: k = 120 0.794 [0.724, 0.862];
  - CME 1h U2: k = 20 0.746 [0.700, 0.803];
  - BTC U3: k = 120 0.744 [0.711, 0.773].

  The CME 5m holdout spans only about six weekly blocks, so even its CIs are rough. "U3 passes CME 5m and fails BTC" is therefore not a resolved difference.
- **Findings that are robust to sampling error:**
  - unconditional bands are mis-sized by volatility tercile (a tercile spread of 13-27 pp);
  - conditioning on the tercile removes most of that spread;
  - U4 over-covers CME: CME 1h k = 120 0.882 [0.830, 0.932]; CME 5m k = 20 0.868 [0.847, 0.889];
  - BTC under-covers at k = 120: the U3 CI ends at 0.773 and the U2 CI at 0.792.
- **The centre hardly matters.** Bands around g, c or d have coverage within 1.3 pp of the RW-centred bands in every cell, because those centres are nearly flat.
- **Median.** The q50 exceedance is 0.50-0.51 on CME 5m and BTC for U0/U3. On CME 1h at k = 120 it is 0.41-0.43: the median of past 120-bar moves, taken from the dev period's strong rally, overstated the holdout's moves.

### 8.2 Pre-registered minimum sample (RW, common origins)

The rule is the smallest W with pooled coverage within ±3 pp of 80% and an interval score within 2% of the best W.

| scheme | k = 20 | k = 60 | k = 120 |
|---|---|---|---|
| U0 | 1000 (all pools) | 4000 (CME 5m, BTC), 2000 (CME 1h) | 4000 (CME 5m, BTC), expanding (CME 1h) |
| U1 | 1000 (CME 1h), 2000 (CME 5m), 4000 (BTC) | 2000 (CME 5m, CME 1h), 4000 (BTC) | never qualifies: at W ≥ 1000, coverage is 0.73-0.76 on CME 5m and BTC and 0.81-0.84 on CME 1h |

At W = 100 the coverage is 0.68-0.71 at k = 20 and 0.34-0.41 at k = 120.

### 8.3 Post-hoc sensitivity (NOT pre-registered; exploratory, on an already-seen holdout)

The minimum-W result points to effective sample size. Overlapping k-step residuals are strongly autocorrelated, so a window of W origins holds only about c = W/k independent outcomes. `e1_bands_posthoc.py` re-ran U0 and U3 for the RW centre with W = c·k (per tercile for U3), with c ∈ {5, 10, 17, 25, 33, 50}: 36 cells per pool. On CME 1h the larger c values exceed the history, so they were not testable there.

Each cell gives the range of pooled holdout coverage across the pools where that c was testable. The tercile columns give the range over all terciles, k values and pools.

| c = W/k | U0c coverage (k = 20 / 60 / 120) | U0c tercile range | U3c coverage (k = 20 / 60 / 120) | U3c tercile range |
|---|---|---|---|---|
| 5 | 0.682-0.712 / 0.698-0.700 / 0.700-0.725 | 0.576-0.812 | 0.710-0.718 / 0.731-0.755 / 0.742-0.787 | 0.692-0.814 |
| 10 | 0.742-0.751 / 0.752-0.759 / 0.751-0.761 | 0.613-0.865 | 0.745-0.756 / 0.766-0.776 / 0.762-0.772 | 0.709-0.791 |
| 17 | 0.767-0.771 / 0.764-0.775 / 0.766-0.803 | 0.624-0.886 | 0.769-0.776 / 0.779-0.792 / 0.771-0.775 | 0.742-0.813 |
| 25 | 0.777-0.779 / 0.782-0.786 / 0.776-0.785 | 0.636-0.883 | 0.779-0.784 / 0.782-0.797 / 0.779 | 0.763-0.820 |
| 33 | 0.783-0.788 / 0.783-0.785 / 0.779-0.780 | 0.628-0.889 | 0.785-0.789 / 0.785-0.799 / 0.778 | 0.758-0.830 |
| 50 | 0.787-0.790 / 0.790-0.796 / 0.781-0.787 | 0.676-0.885 | 0.790-0.791 / 0.786 / 0.781 | 0.773-0.801 |

- **Coverage depends on c, not on W.** Coverage reaches 0.776-0.799 once c ≥ 25.
- **At c = 5 an "80%" band covers only 0.68-0.79**, and U0c only 0.68-0.73.
- **A residual 1-2 pp under-coverage at k = 120 persists** even at c = 50 (0.781-0.787). Past quantiles do not foresee future volatility shifts.
  - **[R10 check]** This is not caused by the CME data errors. BTC has no roll or contract problems and shows 0.781. On repaired CME 5m data it is 0.790, and 0.788 with the roll windows excluded.
- **Tercile balance holds at large c.** U3c keeps every tercile within 0.74-0.83 for c ≥ 17, and within 0.76-0.83 for c ≥ 25. U0c stays at 0.61-0.89 for c ≥ 10.
- Treat these numbers as design guidance, not as confirmed results.

## 9. Deviations and disclosures

1. **Active-slot calendar.** Section 1 defines the active slots (used by method d and by bands U2/U4) from "the first 2000 bars". For CME 1h, T0 = 1500, so origins 1500-1999 (WF-dev only) used a calendar built partly from later bars. It records only which hours have bars, never prices, and it does not touch the holdout.
2. **Band inputs for f and g.** For f and g, the path at the U1/U2 pooling horizons {10, 40, 90} is taken from the smallest pre-registered H that contains them. The H-specific reach rate (f) and weights (g) therefore differ slightly from the terminal-horizon path. This affects only the U1/U2 bands of f and g, and none of the headline rows.
3. **U3 window.** U3 uses W/3 = 667 per tercile at W = 2000; section 1 did not fix this window. It is the cause of U3's BTC k = 120 under-coverage (c ≈ 5.6; see 8.3).
4. **Directional criterion.** "Per-symbol Wilson lower bound > 50%" was evaluated two ways: in ≥ 2/3 of symbols, and in every symbol. Both fail for every method.
5. **Pooled series.** Pooled DM and directional series use timestamps where at least half the pool's symbols have a value.
6. **Data loading.** The raw files were used because the data-lab loader did not exist. GC 1h is excluded; GC 5m comes from the clean 1-minute file. **[R10 correction]** The GC 1-minute file is not clean: it has interleaved prints in January 2026 and a thin, sparse tail from 2026-03-30. The other CME files have off-contract bars and unadjusted roll jumps. The R10 section reruns everything on repaired data.
7. **Rerun.** The interrupted evaluation was rerun from the same code. The only edit was replacing the pandas `sum(1)`/`mean(1)` positional-argument calls with `axis=1`, which changes no value.
8. **Section 8.3 is post-hoc.** It reuses the holdout and was added after section 8.1 was seen. It is reported as exploratory.
9. **Test counts.**
   - Confirmatory point tests: 99 (MAE primary; RMSE and path-MAE secondary, 99 each).
   - Directional cells: 99. Economic trials: 99.
   - Band cells: 405 (5 schemes × 9 centres × 3 k × 3 pools, descriptive).
   - Minimum-sample grid: 2 schemes × 2 centres × 3 k × 7 W × 3 pools.
   - Post-hoc band cells: 108.

## 10. Answer to the question

- **No candidate path method beats a zero-drift random walk out of sample.** The pre-registered 99 tests cover NQ, ES, YM, RTY, CL and GC at 5m, NQ, ES, YM, RTY and CL at 1h, and BTC at 1h, at horizons of 20, 60 and 120 bars.
- **That holds on every error measure.**
  - Terminal MAE: the best is 0.997, p = 0.28.
  - RMSE: the best is 0.995. The only nominal wins, g on BTC at 0.996-0.999, are not significant after correction (Holm ≥ 0.67) and are negligible in size.
  - Path-shape error: the best is 1.000.
- **Direction and economics show no edge.**
  - Direction at H: no method beats 50% or always-up.
  - After costs: the maximum DSR is 0.555.
- **Methods that are worse than the RW:**

  | method | how much worse | significance |
  |---|---|---|
  | Regression extrapolation (b family) | 7-118% | significant |
  | The engine's current momentum style (c0) | 6-23% | significant |
  | The target-aware bridge toward the nearest liquidity level (f) | 2-7% | significant in all 9 cells. **[R10, fourth pass]** Robust in 8 of 9; CME 5m H = 120 is marginal once the bootstrap's measured under-coverage is corrected (R.7) |
  | State-dependent drift (e) | 1-5% out of sample | **[R10 correction]** significantly worse in 2 of 9 cells (CME 5m H = 20 [1.002, 1.016]; BTC H = 20 [1.003, 1.011]), with the CI including 1 in the other 7; it looked 6% better in-sample |

- **The prior in section 1 held.** It predicted "no drift method passes".
- **Part of the prior did not hold.** It predicted the volatility-clock bands would calibrate best. In fact, conditioning the empirical quantiles on the volatility tercile (U3) gives the most consistent calibration across volatility regimes, and the clock version (U2) fails on CME 1h.
- **Uncertainty is the part that can be estimated honestly.** Use rolling, horizon-specific empirical residual quantiles, conditioned on the volatility tercile. Coverage is within about 2-3 pp of nominal once the window holds at least about 25 independent horizons, with a small residual under-coverage at the longest horizon.
  - **[R10 qualifier]** The window rule ("about 25 independent horizons") comes from the post-hoc, exploratory analysis in 8.3, run on an already-seen holdout. For U3 at k ≥ 60 it rests on CME 5m and BTC only, because CME 1h has too little history. The pre-registered result is narrower: at W = 2000, U3 removes the tercile bias and meets the ±5 pp criterion on CME 5m and CME 1h, but not on BTC at k = 120. Those verdicts are within sampling error (8.1).
- **[R10 qualifier] Power.** "No method beats the RW" is well powered for c and g, and for most methods on CME 5m and BTC at H ≤ 60. It is not well powered for a2, d and e on CME 1h at H ≥ 60, or at H = 120 (see 4.3). The methods that are significantly worse (b, c0, f) need no power argument.

## 11. Design implications for APEX (spec §14, §15, §25)

1. **Default path method: zero drift, a flat median at the last close.**
   - Nothing tested improves on it.
   - The shrinkage blend g converges to it anyway, and spec §25 says to prefer the simpler model.
   - Do **not** ship:
     - regression-line extension (b*);
     - the EMA-momentum projection with a fixed decay (c0, the current engine style);
     - a path bent toward the DOL target (f);
     - state-mean drift (e).

   Each of these made the path measurably worse out of sample.
2. **What the "one forward path" shows: a scenario cone, not a prediction.**
   - Draw the centre line at the band median. Empirically this is almost exactly the last close; the rolling q50 offset can be used, and it is ≈ 0.
   - Draw the q10-q90 cone for k = 1..H around it.
   - Colour the cone green or red by the current **bias state** from the structure/DOL modules. The label must say what the colour means, for example "Bias: bullish (structure) · drift forecast: none detected · 80% range".
     - **[R10, fourth pass] post-hoc caution (exploratory; not pre-registered, holdout already seen, one of 108 cells).** The structure bias carries no reliable directional content. Its Mincer-Zarnowitz slope on the ATR-normalized H-move (holdout, block-bootstrap CI) is:
       - CME 5m: H = 60 −0.17 [−0.68, +0.34];
       - CME 1h: H = 60 **−0.90 [−1.48, −0.31]**, with a bias hit rate of 0.430 against 0.537 for always-up, and negative in 5 of 5 symbols;
       - BTC: H = 60 +0.34 [+0.02, +0.71], with a hit rate of 0.499 against 0.529 for always-up.

       Over the CME 1h holdout, the bullish/bearish colour would have pointed the wrong way more often than not. The colour must stay a description of structure; its label and the user guide must say it is not a direction forecast.
   - **The cone carries the visual weight required by spec §14.** At H = 60 the 80% band spans about 14-16 ATR (±7-8 ATR), so it is large and visible without inventing drift.
3. **The DOL target as a separate overlay.**
   - It may be drawn as a labelled conditional scenario ("if bias holds → target X"), never as the expected path.
   - Optionally state where the target sits inside the cone, e.g. "target at the 78th percentile of 60-bar outcomes". This is an end-of-horizon quantile. A touch or reach probability must come from a separately calibrated model (spec §15), not from this cone.
4. **Uncertainty method (default): U3 conditional empirical quantiles.**
   - At each anchor horizon j, store the realized z = (C_{s+j} − C_s)/ATR14_s, tagged with the volatility tercile at origin s. Store it only once it is realized, at bar s + j ≤ t.
   - Tercile: the percentile rank of ATR14/close over the trailing 500 bars, with cuts at 1/3 and 2/3.
   - Band at k = C_t + ATR14_t × quantile_{10,50,90}(z_k | the current tercile).
   - Default window per tercile: W_g = 33·H realized origins (1,980 for H = 60). Implement it with a ring buffer and `array.percentile_linear_interpolation`, evaluated on the last bar only.
   - For a continuous cone, use anchors at, say, k ∈ {H/6, H/3, H/2, 2H/3, 5H/6, H} and interpolate linearly in √k between them. **This interpolation was NOT RUN, so it needs a check.**
   - Fallback when per-tercile history is too short: U0 (unconditional, W = 33·H), labelled "not regime-adjusted". At W = 2000 its coverage is 2-18 pp too low in the low-volatility tercile and 3.5-9 pp too high in the high-volatility tercile, over all pools and k ∈ {20, 60, 120}. **[R10, third pass: the high-tercile range read "4-9 pp"; the smallest value is 3.5 pp, and the low-tercile range is 1.9-17.5 pp.]**
   - Do not use Gaussian ±1.28σ or plain ATR·√k bands as the default (U4 and U1 fail, see 8.1). The time-of-day clock (U2) is an optional future refinement only. It fails on CME 1h and needs a learned slot table.
5. **Minimum sample before bands are shown: count independent horizons, n_eff = W/H.**
   - **n_eff ≥ 25** in the current tercile (W_g ≥ 25·H): show the cone normally.
     - H = 60 needs ≥ 1,500 realized origins per tercile, roughly 4,500 + 500 + H bars of history.
     - H = 120 needs ≥ 3,000 per tercile, roughly 9,000+ bars.
   - **10 ≤ n_eff < 25:** show it dashed and labelled "provisional". Expected coverage is about 0.74-0.80.
   - **n_eff < 10:** do not draw a band. Expected coverage is 0.68-0.79, typically 0.70-0.75, and calling such a band "80%" would be misleading. Show only a "not enough history for a range" note.
   - With the U0 fallback the same thresholds apply to the total window, without the per-tercile split.
6. **Horizon defaults.**
   - Keep H = 60 as the default; drift is equally absent at 20, 60 and 120.
   - Expect H = 120 cones to run about 1-2 pp narrow even with long history. One option is to widen the k ≥ 90 quantiles by a small documented factor after live validation. Otherwise label the cone "≈78% at the longest horizon".
7. **Live self-check (spec §15 honesty).**
   - The indicator should keep its own ledger of past cones and display realized coverage, e.g. "last 200 cones: 77% inside the 80% band".
   - This lets the user see calibration on their own symbol and timeframe.
   - **The Forecast Quality Score (spec §13 F) should be built from n_eff and this live coverage.** It must not be built from directional agreement: directional skill at H was not detected.
8. **Never label path direction with a probability or accuracy figure.** The measured direction-at-H accuracy is 50% ± noise. A bias label is a description of structure, not a forecast of the next H bars.
9. **Promotion rule for future drift ideas.** A new drift component (for example from E3, E7 or E9) may replace zero drift only if it passes section 1.5 on this harness. That means: Holm-corrected pooled DM on the holdout, a majority of symbols better, the same sign in WF-dev, and at least a 2% MAE gain to be called meaningful.

## 12. Caveats

- **Short CME history.** The 5m data covers about 12 weeks, of which the holdout is about 5.5 weeks. It includes the March 2026 oil shock and the related volatility. The 1h data covers about 13 months. BTC covers 9 years but is a single asset. Each instrument has one chronological holdout, so the result belongs to one regime per instrument.
- **Unknown roll method.** The roll construction of the continuous futures in the source clone is not documented. Roll jumps, if present, are dampened by ATR normalization but not removed.
  - **[R10 correction]** Roll jumps are present and unadjusted.
    - The index series switch contract at the Sunday open after the roll Thursday: 2025-12-14 23:00 UTC (NQ +1.03%, ES +0.82%, YM +0.68%, RTY +0.78%) and 2026-03-15 22:00 UTC (+0.67 / +0.52 / +0.62 / +0.40%).
    - Both switches are inside the CME 1h holdout, and the March switch is inside the 5m holdout, where it is 6.5-8 ATR(5m).
      - **[R10, second pass]** Corrected sizes. In ATR of the previous bar, the March gap is NQ 7.9, ES 6.5, YM 8.1 and RTY 3.5 at 5m (so 3.5-8, not 6.5-8), and 0.7-1.8 at 1h. The December gap is 2.2-3.1 ATR(1h).
      - The roll is inferred: the files carry no contract field. The evidence is that on both roll weekends, for all four indices, the Sunday-open gap is positive and matches the index calendar spread in sign and rough size. A genuine weekend move is mixed into each gap.
    - Around the June and September 2025 rolls the 1h series also carry thin or interleaved contract months.
    - The R10 section measures the effect: repairing the prints and excluding the roll windows leaves every conclusion unchanged.
- **Approximate DM variance.** DM with Bartlett HAC at lag H only approximates the variance for overlapping forecasts and can be slightly anti-conservative. That does not matter here: no test is near significance.
  - **[R10, fourth pass] measured.** In a Monte Carlo under a known null with these sample sizes (1,000 replications; `e1_r10d_mc.py`), the one-sided 5% test rejects at 0.046-0.069, so the statement holds.
  - The bigger issue is the block bootstrap: its nominal 95% CIs of the MAE ratio cover only 0.91-0.93, and longer blocks cover less (8H: 0.81-0.92), because few blocks remain.
  - The MAE results do not change with the HAC lag: the smallest p is 0.28, 0.28 and 0.30 at lags H, 2H and 4H.
  - The "significantly worse" findings are checked against both effects in R.7.
- **Fixed structure parameters.** Structure and target parameters were fixed: pivot length 5, the target candidate set, and the distance buckets. Other definitions could behave differently. However, every family failed in the same direction, and the study's broader finding ("direction ≈ random walk, volatility structured") predicts this.
- **Post-hoc band evidence.** The band-window rule (8.3) and the U3 recommendation lean on post-hoc analysis of a seen holdout. They should be confirmed by APEX's live self-check (implication 7) and in the Phase-6 validation.
- **NOT RUN:**
  - interpolation of the cone between anchor horizons;
  - bands for BTC at 5m (no data);
  - GC 1h (corrupted, not repaired);
  - a cross-check of the Pine implementation against this Python reference.

## 13. Reproduction

All scripts are in `apex/validation/python/experiments/E1_forecast_paths/`. Outputs go to `out/`, which is git-ignored.

```
V=<venv with numpy 2.5.5, pandas 3.1.1, scipy 1.18.1>/bin/python
nice -n 10 $V -I e1_verify.py         # data, timezone, GC integrity, truncation (no-lookahead) tests
nice -n 10 $V -I e1_run.py            # walk-forward forecasts for 12 series   (~25 s)
nice -n 10 $V -I e1_eval.py           # metrics -> out/results.json, out/tables.md  (~80 s)
$V -I e1_summary.py                   # pre-registered verdicts -> out/summary.md
nice -n 10 $V -I e1_bands_posthoc.py  # exploratory band-window sensitivity -> out/bands_posthoc.json
nice -n 10 $V -I e1_r10_clean.py      # R10: repair contract-month errors, rerun, re-evaluate -> out/r10_clean/
nice -n 10 $V -I e1_r10_indep.py out/r10_clean/indep.json   # R10: independent a2/b/c0/c re-implementation
nice -n 10 $V -I e1_r10_lookahead.py BTC_1h 40000           # R10: future-perturbation test (forecasts)
nice -n 10 $V -I e1_r10_posctl.py                           # R10: synthetic positive control
nice -n 10 $V -I e1_r10b_indep_ef.py CME_1h BTC_1h CME_5m   # R10 pass 2: independent e/f/RW/U3 re-implementation
nice -n 10 $V -I e1_r10b_lookahead_bands.py NQ_1h 4500 CL_1h 3500 NQ_5m 13000 GC_5m 11000   # forecasts + band edges
nice -n 10 $V -I e1_r10b_exclusion.py                       # R10 pass 2: data-error exclusion, own DM/Holm
nice -n 10 $V -I e1_r10b_stats.py                           # R10 pass 2: CI block length, power, bootstrap seeds
nice -n 10 $V -I e1_r10c_indep_d.py                         # R10 pass 3: independent d, U2, U4 (own loader, no E1 import)
nice -n 10 $V -I e1_r10c_econ_g.py                          # R10 pass 3: g weights, economics + DSR from raw opens, Wilson cells
nice -n 10 $V -I e1_r10c_dataqc.py                          # R10 pass 3: E1 bars vs the data lab's bars and QC flags
nice -n 10 $V -I e1_r10c_datalab.py                         # R10 pass 3: CME 5m pool rerun on the data lab's cleaned bars
$V -I e1_r10c_claims.py                                     # R10 pass 3: report statements vs results.json
nice -n 10 $V -I e1_r10d_unit.py                            # R10 pass 4: adversarial unit tests of the stats helpers (exit 0 = pass)
nice -n 10 $V -I e1_r10d_indep.py                           # R10 pass 4: RW MAE, b100/c0 ratios + DM, U0 coverage from raw CSVs (no E1 import)
nice -n 10 $V -I e1_r10d_dependence.py                      # R10 pass 4: effective sample, HAC-lag sensitivity, post-hoc MZ slopes, power
nice -n 10 $V -I e1_r10d_mc.py                              # R10 pass 4: Monte-Carlo size of the DM test, coverage of the block-bootstrap CI
```

The `e1_r10c_*` scripts read the data lab's files in `apex/validation/data/` (git-ignored, built 2026-11-29) and write to `out/r10c/`. The `e1_r10d_*` scripts write to `out/r10d/`.

**[R10, fourth pass] CPU contention.** numpy uses multithreaded OpenBLAS here. On a shared, oversubscribed machine its threads spin-wait: `e1_eval.py` took 17.7 min instead of about 80 s. With `OPENBLAS_NUM_THREADS=1` it takes about 2 min. With one thread, 134 values in `results.json` differ in the last bits (maximum relative difference 2.2e-15), because large dot products are summed in a different order; nothing else changes. The default thread count reproduces the stored files bit for bit.

Data paths are set at the top of `e1_run.py`: the CME clone and BTC 1h in the session scratchpad. The bootstrap RNG seed is 20261127.

## Red-team verification (R10)

Verifier: R10 red team, 2026-11-29.

**Third pass (2026-11-30).** A third R10 pass re-verified this experiment and the two passes below; its results, corrections and final verdict are in R.6. Its inline notes are marked **[R10, third pass]**.

**Fourth pass (2026-12-03).** A fourth R10 pass completed the full rerun that the third pass left unfinished. It also tested what no earlier pass had: the effective sample size, the true size of the DM test and the true coverage of the block-bootstrap CIs, plus adversarial unit tests of the statistics helpers. Its results, corrections and verdict are in R.7. Its inline notes are marked **[R10, fourth pass]**.

**Status of this pass.** This is the second R10 pass.
- **What the first pass left.** The first pass ran on 2026-11-28 and was interrupted before it wrote this section. It left:
  - the inline **[R10 …]** notes in sections 2, 4, 8, 9, 10 and 12;
  - the scripts `e1_r10_clean.py`, `e1_r10_indep.py`, `e1_r10_lookahead.py` and `e1_r10_posctl.py`.
- **How this pass treated that work.** This pass did not trust the first pass either. It:
  - reran all four of those scripts from scratch copies, with identical outputs: `e1_r10_lookahead.py` on BTC 1h finds no array differing at t ≤ N;
  - checked every inline R10 number against the raw files or the script outputs;
  - added the `e1_r10b_*.py` checks.
- **Notes added by this pass** are marked **[R10, second pass]**, **[R10 correction]**, **[R10 note]** or **[R10 qualifier]**.
- **Section 1 is untouched.** It is still a byte-for-byte prefix of this file: SHA-256 `fd1e5609…a31`, the version committed in `c467eff` at 2026-11-27 09:50:45 UTC.

### R.1 What was reproduced

| check | how | result |
|---|---|---|
| Full rerun | A fresh copy of `e1_run.py`, `e1_eval.py` and `e1_summary.py`, run in the same venv (numpy 2.5.5, pandas 3.1.1, scipy 1.18.1). | All 2,856 forecast arrays are bit-identical to `out/*.npz`. `results.json` is identical except for the runtime fields. `tables.md` and `summary.md` are byte-identical. |
| Report against `results.json` | A script over every headline number in sections 3-8. | Everything matches (see the list below the table). |
| Independent re-implementation: a2, b50, b100, c0, c | `e1_r10_indep.py`, from the first pass. It does not import the E1 code; it was reviewed against section 1 and rerun. | 45 pool × H × method cells. Pooled holdout MAE ratios agree to 6e-10 and per-symbol ratios to 5e-9. |
| Independent re-implementation: e, f, RW and U3 bands | `e1_r10b_indep_ef.py`, from this pass. It uses per-bar loops written from the section 1 text. | All 18 e and f cells agree to 4 decimals, e.g. f at H = 60 is 1.0667 on CME 1h and 1.0311 on BTC; e on CME 1h is 1.0212. The target is found at 91-99% of origins. U3 RW coverage is identical to 8.1 (k = 20 / 60 / 120): CME 5m 0.786 / 0.777 / 0.757, CME 1h 0.786 / 0.778 / 0.794, BTC 0.789 / 0.768 / 0.744. |
| Independent statistics | `e1_r10b_exclusion.py`, with its own HAC/HLN DM and Holm. | Every holdout MAE ratio matches exactly, and every DM p to within 1e-16. |
| No lookahead, end to end | `e1_r10b_lookahead_bands.py` replaces every bar after N with an unrelated random walk and reruns the whole pipeline. | Tested on NQ 1h, CL 1h, NQ 5m and GC 5m. At every origin ≤ N, all 114 forecast arrays and all 60 band-edge arrays are bit-identical. The band arrays cover U0-U4, the RW and g centres, and W = 2000 and expanding. After N, 105 of 114 and 60 of 60 change; the 9 unchanged arrays are the RW's zero forecasts. The first pass ran the forecast part on BTC 1h (N = 40,000) with the same result. |
| Positive control | `e1_r10_posctl.py`, rerun; its output is identical to the first pass. Synthetic prices on the NQ 1h calendar with a persistent AR(1) drift (ρ = 0.995, t(4) shocks), 3 symbols per drift strength, run through the unchanged harness. | No drift: 0 of 12 checks pass (best raw p 0.038, Holm 1). Drift share 0.3: 0 pass (best ratio 0.990). Share 0.6: c passes at H = 60 and 120 (0.971 and 0.967; Holm 0.011 and 0.007), and g at H = 20 and 60 (0.973 and 0.952). So the harness can return a pass, it does not pass noise, and a drift worth 1% of MAE or less cannot be detected with these methods. |

- **What the lookahead test adds.** It covers what the truncation tests in section 2 could miss: the pivots' confirmation lag, PDH/PDL, the clock tables, the purged walk-forward fits, g's weights and the realized-only band windows.
- **Numbers checked against `results.json`:**
  - point forecasts:
    - 0 of 99 passes;
    - smallest raw p: 0.278 for MAE and 0.288 for path-MAE;
    - the three BTC g RMSE wins and their Holm values;
    - best ratios: MAE 0.9972, RMSE 0.9947, path-MAE 0.9996;
    - family ranges: b 1.069-2.176, c0 1.065-1.229, f 1.023-1.067, e 1.006-1.048;
    - the whole H = 60 table;
    - the RW MAE values;
    - the IS Holm "wins";
  - direction:
    - the accuracy ranges;
    - the five cells worse than always-up;
    - the Wilson cells: 2 at H = 60, and 10 of 396 overall against about 9.9 expected at 2.5%;
  - economics: 38 positive means, 3 CIs above 0, a maximum DSR of 0.555, and the costs in ATR;
  - bands:
    - the band table and its pass/fail verdicts;
    - the 8.2 minimum-W table;
    - the 8.3 ranges;
    - the 14.2-16.0 ATR band width at k = 60;
  - the fitted-parameter signs.
- **Not verifiable.**
  - The pre-crash `e1_eval.py` of 2026-11-27 is not in git, so the claim that the only edit was `axis=1` cannot be checked.
  - What can be checked: its git history since the first commit shows only that edit, and the code implements section 1.4 as written.
  - `e1_run.py` has an mtime of 2026-11-27 09:54, before the first forecast output.

### R.2 Data errors

**Verified from the raw files:**
- **Index roll switches inside the holdout.** NQ, ES, YM and RTY have positive Sunday-open gaps on 2025-12-14 23:00 and 2026-03-15 22:00 UTC, of +0.40% to +1.03%, which matches the calendar spread.
  - In ATR they are 3.5-8.1 ATR(5m) in March, and 0.7-1.8 ATR(1h) in March and 2.2-3.1 ATR(1h) in December.
  - The roll is inferred: the files have no contract field.
- **The GC 1-minute tail.** From CME day 2026-03-27 the file follows a thin contract: 21k that day, and from 2026-03-30 only 23-3,547 contracts and 5-554 bars a day, against a median full-session day of about 133k. That affects 759 GC 5m holdout origins from 03-27, 483 of them from 03-30.
- **Problems in the training period only** (none falls in a holdout):
  - NQ 1h trades only 1.5-8k a day from 2025-06-09 to 06-12, against about 400-600k, so the series follows a thin contract;
  - CL 1h has multi-day holes;
  - GC 1-minute has the January interleaving.

**Effect on the conclusions:**
- **By exclusion.** `e1_r10b_exclusion.py` uses the original forecasts and drops every origin whose window [t − 50, t + 120] touches an error: 171 per index 5m series, 342 per index 1h series and 879 for GC 5m.
  - 0 of 99 tests pass.
  - The best ratio is 0.9975 (d, CME 1h, H = 60, p = 0.41), and the smallest raw p is 0.27.
  - By this script's own moving-block bootstrap, 67 of 99 cells are significantly worse, against 68 with all origins. The report's own CIs give 67 with all origins.
  - The H = 60 ratios move by at most 0.04 (b50 on CME 1h, 1.722 → 1.684). c on CME 1h moves from 0.997 to 1.001.
- **By repair and full rerun.** `e1_r10_clean.py` comes from the first pass and was rerun by this pass.
  - **Rerun result.** The rerun matches the first pass exactly: the same repair log, all 2,856 repaired forecast arrays bit-identical, and every value in `results_r10_repaired.json` and `results_r10_repaired_rollx.json` identical.
  - **The repairs** removed off-contract 1h bars (90 NQ, 14 ES, 62 YM, 42 RTY and 20 CL, all in June-September 2025), 3 YM and 7 RTY 1-minute prints, and the GC thin-tail days and January prints. The roll windows were excluded in the `repaired_rollx` variant.
  - **Results on the repaired data:**
    - 0 of 99 tests pass. The best ratio is 0.995 (c, CME 1h, H = 60, p = 0.15), and the only nominal p < 0.05 values are RMSE.
    - f is still significantly worse in all 9 cells.
    - U3 still passes CME 5m and CME 1h and fails BTC at k = 120.
    - 4 economic trials have a CI above 0; the maximum DSR is 0.519.
  - **Results with the roll windows also excluded:**
    - 0 of 99 tests pass. The best ratio is 0.9965 (d, CME 1h, H = 60, p = 0.38).
    - f is still significantly worse in all 9 cells, and the U3 verdicts are unchanged.
    - 3 economic trials have a CI above 0; the maximum DSR is 0.497.
- **A limit of the repair rules.** They use future bars to recognise bad prints: a centred 501-bar median, and the close after a run. That is acceptable for cleaning a data file but not for a live feature, so here they serve only as a sensitivity check.

### R.3 Statistics

- **Implementations.** DM with Bartlett HAC at lag H and the HLN correction, Holm and BH, Wilson, the circular block bootstrap and the DSR are all implemented correctly. The DSR follows Bailey and López de Prado, with non-excess kurtosis. Spot check: Wilson for 29/39 gives [0.589, 0.854].
- **Block length.** 22 cells among f, e, a2, c, d and g have a CI above 1. All 22 keep a lower bound above 1 with blocks of 4H and 8H (`e1_r10b_stats.py`).
  - **[R10, fourth pass] This check is weaker than it looks.** Under a known null, longer blocks make the bootstrap CI cover *less*, not more: 0.91-0.93 at 2H, 0.87-0.92 at 4H, 0.81-0.92 at 8H (`e1_r10d_mc.py`), because only 5-30 blocks remain. R.7 re-checks these cells with a coverage-corrected CI and with the worse-direction DM test: 19 of the 22 survive both checks. f on CME 5m at H = 120 and d on BTC at H = 120 fail both. c on BTC at H = 120 passes the CI check but has a Holm p of 0.078.
- **Overlap.** Every CI accounts for overlapping horizons; no i.i.d. CI is applied to overlapping returns.
  - The point-forecast CIs are block-bootstrap.
  - The directional Wilson CIs use non-overlapping origins.
  - The economic check uses non-overlapping trades with weekly blocks.
- **Costs.** Per side, commission included: NQ 2 ticks, ES 1.25, YM 2, RTY 2, CL 1.25 and GC 1.25; BTC 5 bp. Entry is at O_{t+1} and exit at O_{t+H+1}. This is consistent with the brief.
- **Multiple testing.** There are 33 tests per pool, with Holm and BH as pre-registered. The IS diagnostic and section 8.3 are labelled as what they are. The code contains no undisclosed variant or parameter search.

### R.4 Corrections made

No code in sections 1-8 and no pre-registered number was changed. The text corrections, each marked in place, are:
1. **4.2 (F2-F3).** "No difference is significant" was wrong. None of the near-RW methods is significantly better, but 11 of 36 cells (c in 6, d in 4, g in 1) are significantly, though negligibly, worse: 0.1-1.9%.
2. **4.3.** The power claim was too strong. A Holm-level power table now shows where the null is informative and where it is not: not for a2, d and e on CME 1h at H ≥ 60, and not for e and a2 at H = 120.
3. **7.** The count of 3 CIs above 0 is Monte Carlo-sensitive: it is 2-4 across bootstrap seeds. The DSR is unchanged.
4. **8.1.** The pass/fail verdicts at the ±5 pp line are within sampling error. The band findings that are robust are now listed.
5. **10.**
   - A post-hoc qualifier is added to the rule of at least 25 independent horizons.
   - A power qualifier is added to the headline.
6. **4.2.** The 1h coefficient of c is negative in 87 of 88 CME 1h blocks, across all five symbols, not just NQ and ES.
7. **Notes from the first R10 pass.**
   - The median full GC day is about 133k, not 170k.
   - The CL steps are log returns.
   - The March 5m roll gap is 3.5-8 ATR, because RTY's is 3.5.
   - The roll switch is inferred, not observed.

### R.5 Verdict

**Confirmed with corrections.**

The core result reproduces exactly and survives every attack tried:
- No forward-path method beats a zero-drift random walk on the holdout.
- Regression extrapolation (b), engine-style momentum (c0) and the DOL-target bridge (f) make the path measurably worse.
- State drift (e) is an in-sample overfit.
- Conditioning the band quantiles on the volatility tercile removes the regime mis-sizing of unconditional bands.

The corrections narrow how strongly the results are claimed:
- the power is limited on CME 1h and at H = 120;
- "indistinguishable" becomes "slightly worse";
- the band verdicts are within sampling error;
- the window rule is post-hoc.

None of them changes the design recommendation: a zero-drift cone with tercile-conditioned empirical quantiles, the DOL target as a separately labelled scenario, and a live coverage self-check.

### R.6 Third pass (R10, 2026-11-30)

**Scope.** The workflow asked for this verification again. This pass trusted neither E1 nor the two earlier R10 passes. It spent its effort on what they had not covered:
- the components nobody had re-implemented: method d, the clock bands U2 and U4, and g's purged weights;
- the economic check and DSR, rebuilt from raw prices;
- the data lab's independent QC (`apex/validation/data/`, built 2026-11-29, after both passes).

Section 1 is still byte-identical to the version committed in `c467eff` (SHA-256 `fd1e5609…a31`). No E1 or earlier R10 code was changed; the five new scripts are `e1_r10c_*.py`.

**Reproduced.**

| check | how | result |
|---|---|---|
| Full rerun | Fresh copies of `e1_run.py`, `e1_eval.py` and `e1_summary.py`, run in the same venv (numpy 2.5.5, pandas 3.1.1, scipy 1.18.1) into a scratch folder. | **[R10, fourth pass] correction.** This cell held an unfilled placeholder, "R6_REPRO". The third pass's rerun was only partial: its forecast stage rerun reproduces all 2,856 arrays bit for bit (checked by the fourth pass with the third pass's own comparison script), but its evaluation stage never ran (the eval log is empty), so `results.json`, `tables.md` and `summary.md` were not regenerated by that pass. The fourth pass completed a full rerun, with everything identical (R.7). |
| Independent d, U2, U4 | `e1_r10c_indep_d.py`. It has its own loader, Wilder ATR, tercile rank, slot calendar, clock, EWMA and rolling quantiles, all written from section 1, and imports no E1 module. All 12 series. | **d:** the pooled holdout MAE ratios match to 1e-9 at every H. CME 1h: 0.99935 / 0.99933 / 1.02210. CME 5m: 1.00477 / 1.00602 / 1.00243. BTC: 1.01855 / 1.00791 / 1.01216. Per-symbol ratios match to 7e-10, and all 159 walk-forward κ̂ values to 6e-16. **U2 and U4:** coverage at k = 20, 60 and 120 and in every tercile is identical in all three pools, e.g. U2 CME 1h k = 20 0.746, U4 CME 1h k = 120 0.882, U2 BTC k = 120 0.759. |
| g weights (purge) | `e1_r10c_econ_g.py` rebuilds every block's weights from the stored component forecasts, using only origins s ≤ T − 121, and then rebuilds g. | The weights match the stored ones to 3e-8 (float32 storage), and the g forecasts to 0.3% relative. On YM 5m, 23 of the 90 block × horizon fits have all five weights at 0: 9 because fewer than 1,000 training origins exist yet, and 14 because every coefficient was clipped at 0. On GC 5m it is 18 of 72 (9 and 9). This confirms that g shrinks to zero drift and uses no future outcome. |
| Economics and DSR | Same script. Its own loader supplies raw opens; its own tick and cost table is NQ/ES 0.25, YM 1, RTY 0.1, CL 0.01, GC 0.1, with costs per side of 2 / 1.25 / 2 / 2 / 1.25 / 1.25 ticks and 5 bp for BTC. Its own DSR implementation. | All 99 trade counts are identical. The mean net P&L per trade matches to 1e-15 and the DSR to 3e-13. A fresh bootstrap seed (2,000 replications) puts 2 trials' CIs above 0 (CME 1h c at H = 60; BTC a2 at H = 120), inside the 2-4 range found in the second pass. |
| Directional Wilson cells | Same script. | All 396 per-symbol non-overlapping cells are identical (lower bounds to 2e-9). 10 have a lower bound above 50%, against about 9.9 expected by chance. |
| Report text against `results.json` | `e1_r10c_claims.py`, covering statements the earlier passes did not list. | Costs in ATR, the b, c0, f and e ranges (MAE and path-MAE), the nominal p < 0.05 cells (only BTC g on RMSE), the band verdicts with terciles at every k, the band widths and the q50 exceedance all match, apart from corrections 1-4 below. |

**Data errors: cross-check against the data lab.** The data lab's QC rules were declared independently of R10's (`e1_r10c_dataqc.py`).
- **Bars and timestamps.** The data lab confirms that the CME timestamps are UTC bar opens. E1's NQ, ES, YM, RTY and CL 5m bars and its NQ, ES and CL 1h bars are the data lab's bars: every timestamp is present except 4 CL 5m bars, and OHLC is equal on 99.9-100% of bars. The YM, RTY and CL 5m differences are the 1-minute prints that the data lab drops before it aggregates.
- **CME 1h holdouts.**
  - **NQ, ES and CL.** The data lab's flag files mark no off-contract, excluded or stale bar in any holdout origin's window [t − 50, t + 120].
  - **YM and RTY.** Under its own pre-declared rule (off-contract share above 1%), the data lab excludes the vendor 1h files and rebuilds 1h from 1 minute: 71 and 68 off-contract bars, all in June-September 2025. This independently confirms R10's finding that these files carry off-contract bars, and that those bars sit in training only. The data lab does not publish the dates of the vendor files' 5 (YM) and 3 (RTY) stale bars.
  - **Thin days.** The only thin days its QC lists inside the 1h holdouts are the 2025-11-28 half session (plus 2025-12-01 for CL) and the partial last day of the file. The data lab does not flag these as off-contract, and E1 keeps them.
- **GC thin tail.** The data lab declares GC from 2026-03-26 22:00 UTC (CME day 2026-03-27) a thin-contract window and excludes it. That matches the second-pass correction. It finds no GC 1-minute off-contract print between 2026-01-27 and 2026-03-29.
- **YM and RTY 1-minute prints inside the 5m holdout.** The data lab finds 5 and 16, not 3 and 7. See the note in section 2.
- **BTC.** E1's BTC 1h is resampled from the same Bitstamp 1-minute file the data lab uses; closes agree on 99.999% of hours.
  - The BTC holdout contains 5 zero-volume flat hours, and the longest run is 2 hours. 685 of 37,969 origins (1.8%) have one in their window.
  - None of the data lab's outage windows falls in the BTC holdout.
- **Rerun of the CME 5m pool on the data lab's cleaned bars** (`e1_r10c_datalab.py`). This drops the flagged prints and ends GC at 2026-03-26, which leaves 5,429 GC holdout origins instead of 5,886. Every E1 definition is unchanged.
  - **Point forecasts.** 0 of 33 tests pass.
    - The only MAE ratio below 1 is a2 at H = 20, 0.9997 (p = 0.42). The smallest p is 0.42 for MAE and 0.21 for RMSE.
    - The same 24 of 33 CIs lie above 1, and every ratio moves by at most 0.011.
    - f is still worse at every H: 1.032 [1.018, 1.048], 1.032 [1.012, 1.054] and 1.023 [1.002, 1.047].
  - **Bands.** The U3 verdict is unchanged: coverage is 0.787 / 0.778 / 0.758 and the worst tercile is 0.750. U4 still over-covers (0.862 at k = 20).
  - **Economics.** 1 of 33 trials has a CI above 0 (bL100 at H = 120, about 0.8 expected by chance), and the maximum DSR is 0.29.

**What was hunted for and not found.**
- **Lookahead.** The rebuilt d, U2, U4 and g use only causal windows, and they reproduce the stored arrays exactly. Together with the second pass's future-perturbation test, this rules out hidden future inputs in those components.
- **Undisclosed variants.** There are 33 tests per pool, as pre-registered.
- **Statistics.** No i.i.d. CI is applied to overlapping outcomes.
- **Costs.** The tick sizes and costs are realistic. Round trips are 0.013-0.15 ATR, against typical 60-bar moves of 4.6-5.1 ATR.

**Corrections made in this pass** (text only; no pre-registered number changed):
1. **Section 5.** Significantly worse than always-up also includes BTC c at H = 60 (−0.032 [−0.062, −0.001]). Over all horizons, 28 of 99 cells are worse and none is better.
2. **Section 7.** The DSR rests on the number of holdout weeks: 7 on CME 5m, 20-22 on CME 1h and 225-227 on BTC. It is close to uninformative on CME 5m.
3. **Section 8.1.** The U2 note on CME 1h said "tercile spread 11.8 pp". The 11.8 pp is the worst tercile's deviation from 80% (0.682 at k = 20).
4. **Section 11.4.** The U0 high-tercile over-coverage is 3.5-9 pp, not 4-9 pp.
5. **Section 2.** The data lab counts 5 YM and 16 RTY off-contract 1-minute prints in the 5m holdout, against R10's 3 and 7. The data-lab rerun above shows this changes no conclusion.

**Verdict of the third pass: confirmed with corrections.** It agrees with R.5.
- Every headline number reproduces, now including independent re-implementations of every pre-registered method family and band scheme, and of the economic check from raw prices.
- An independent data-quality rule set agrees with R10's data findings and changes no conclusion.
- No forward-path method beats the zero-drift random walk on the holdout.
- b, c0 and f make the path measurably worse, and e is an in-sample overfit.
- Tercile-conditioned empirical bands remove the volatility-regime mis-sizing.
- The qualifiers in R.4 still apply: limited power on CME 1h and at H = 120, near-RW methods that are slightly worse, band verdicts within sampling error, and a post-hoc window rule.

### R.7 Fourth pass (R10, 2026-12-03)

**Scope.** This pass trusted neither E1 nor the three earlier R10 passes. An attempt on 2026-12-01 was interrupted before it wrote anything here. It left `e1_r10d_dependence.py` and `e1_r10d_indep.py`; this pass reviewed both line by line, reran them, and added `e1_r10d_unit.py` and `e1_r10d_mc.py`.
- **Section 1** is still a byte-for-byte prefix of the version committed in `c467eff` (2026-11-27 09:50:45 UTC): the first 9,706 bytes hash to `fd1e5609…a31`.
- **No E1 code was changed.** The report corrections below are text only.

**Reproduced.**

| check | how | result |
|---|---|---|
| Full rerun, all stages | Scratch copies of `e1_run.py`, `e1_eval.py`, `e1_summary.py` and `e1_bands_posthoc.py` (SHA-256 identical to the repository files), same venv, default threads. | All 2,856 forecast arrays are bit-identical. The 12 meta files, `results.json` and `bands_posthoc.json` are equal apart from runtime fields. `tables.md` and `summary.md` are byte-identical. This replaces the third pass's unfinished rerun (R.6). |
| Same, single-threaded | `OPENBLAS_NUM_THREADS=1` | 134 values differ in the last bits (maximum relative difference 2.2e-15), from summation order. No other change. |
| Independent subset from raw CSVs | `e1_r10d_indep.py`: its own loader, Wilder ATR, OLS slope, EMA, percentile rank, DM test, a **moving**-block bootstrap (E1 uses a circular one) and its own U0 quantile windows. It imports no E1 module. CME 1h and BTC 1h, H = 20 / 60 / 120. | RW MAE matches to 5e-9, b100 and c0 MAE ratios to 5e-10, DM p to 1e-11. U0 coverage, overall and per tercile, is identical. The moving-block CIs are close to E1's: CME 1h H = 60 b100 [1.245, 1.539] vs [1.221, 1.506]; c0 [1.154, 1.263] vs [1.133, 1.253]. The output is byte-identical to the interrupted attempt's. |
| Statistics helpers | `e1_r10d_unit.py`, 18 adversarial tests. Holm and BH against brute-force references on 300 random p-value sets with ties and NaNs; Wilson against `scipy.stats.binomtest` at k = 0..n; the HAC variance against a direct double sum; the DM sign convention, NaN guard and HLN factor; bootstrap degenerate cases and wrap-around; the DSR against its closed form. | 18 of 18 pass. Wilson matches scipy to 4e-9 and the HAC variance matches to 1e-15. |
| Code review for lookahead | A fresh reading of `e1_run.py` and `e1_eval.py`. | Nothing new. Pivots are used from bar i + 5. Ranks are trailing. PDH/PDL come from the completed prior day. Fits use s ≤ T − 121. Band quantiles use residuals with s ≤ t − k. Trades enter at O_{t+1} and exit at O_{t+H+1}. The only non-causal input is the active-slot calendar, already disclosed in 9.1 (dev origins only). |

**New tests** (`e1_r10d_dependence.py` parts A, B, C and E; `e1_r10d_mc.py`).

1. **Effective sample size (part A).**
   - Distinct holdout timestamps: CME 5m 7,333, CME 1h 2,325, BTC 37,969. At H = 60 that gives **122 / 39 / 633** distinct-time windows, against the ≈700 / ≈180 / ≈630 stated in section 3. At H = 120 it gives 61 / 19 / 316.
   - Mean cross-symbol correlation of the 60-bar move: 0.92 across the four equity indices on 5m, 0.77 on 1h. Across all symbols it is 0.28 and 0.33, because CL and GC sometimes move against the indices.
   - **Effective number of independent symbols in the pooled loss differential**, N_eff = mean_s(LRV_s/n_s) / (LRV_pool/n_pool), with Bartlett lag H:

     | method | CME 5m (6 symbols) | CME 1h (5 symbols) |
     |---|---|---|
     | b100 | 1.2-1.3 | 1.7-1.9 |
     | c0 | 1.3-1.4 | 1.9-2.1 |
     | a2 | 2.3-2.5 | 1.4-1.5 |
     | e | 1.5-2.3 | 1.4-1.7 |
     | f | 1.8-2.1 | 2.3-2.4 |
     | d | 3.0-4.9 | 3.2-4.5 |
     | g | 2.3-5.1 | 2.7-4.3 |
     | c | 9.7-15.6 | 2.1-3.1 |

   - **Why c exceeds N on 5m.** Its fitted 5m coefficient is positive for NQ, YM, CL and GC but negative for ES and RTY in almost every holdout block, although NQ and ES move almost together. The per-symbol loss differentials therefore partly cancel: their mean pairwise correlation is −0.08, minimum −0.82. That is sign noise in the fitted parameter, not extra information, and it supports section 4.2's "the fitted parameters are unstable".
   - **Consequence.** The pre-registered pooled tests are not affected, because they work on the cross-sectional mean. Section 3's count of independent windows was overstated about 5×, and is corrected in place.
2. **HAC bandwidth (part B).** The 99 holdout cells were retested with Bartlett lags H, 2H and 4H.
   - MAE: the smallest p is 0.278 / 0.282 / 0.299; no cell is below 0.05 at any lag.
   - Path-MAE: 0.288 / 0.296 / 0.258; none below 0.05.
   - RMSE: the only nominal cells are BTC g, 3 → 2 → 1 below 0.05 as the lag grows, with the smallest Holm p 0.67 → 1 → 1.
   - The null does not depend on the bandwidth.
3. **Size of the DM test and coverage of the block-bootstrap CI** (`e1_r10d_mc.py`, 1,000 replications per setting).
   - **The null.** A fat-tailed random walk (t4 innovations) with AR(1) log-volatility (φ = 0.98), with overlapping H-bar moves and two persistent forecasts ±δ built from past momentum. Future moves are conditionally symmetric, so the true MAE ratio is exactly 1 and the loss differential has no autocovariance beyond lag H − 1.

     | n, H | DM size, pre-registered (Bartlett lag H + HLN) | DM size, rectangular lag H − 1 | 95% CBB coverage, block 2H (pre-registered) | 4H | 8H |
     |---|---|---|---|---|---|
     | 2325, 20 | 0.057 [0.044, 0.073] | 0.039 | 0.914 [0.895, 0.930] | 0.910 | 0.901 |
     | 2325, 60 | 0.054 [0.042, 0.070] | 0.040 | 0.907 [0.887, 0.924] | 0.892 | 0.859 |
     | 2325, 120 | 0.046 [0.035, 0.061] | 0.055 | 0.911 [0.892, 0.927] | 0.869 | 0.810 |
     | 7330, 60 | 0.069 [0.055, 0.086] | 0.059 | 0.927 [0.909, 0.942] | 0.923 | 0.915 |

   - **The DM test is close to nominal**, at most about 2 pp anti-conservative. Section 12's caveat stands. (Part D of `e1_r10d_dependence.py` gave 0.05-0.11 from only 200-300 replications; those Monte Carlo CIs contain these values.)
   - **The block-bootstrap "95%" CIs are really about 91-93% intervals, and longer blocks make them worse** (only 5-30 blocks remain). The second pass's block-length check (R.3) therefore did not test robustness in the safe direction.
4. **Are the "significantly worse" findings robust?** 67 holdout cells have a CI above 1. Each was re-checked two ways:
   - (i) the CI widened to true 95% coverage, scaling the half-width by 1.96/1.68 to match the worst observed 90.7% coverage;
   - (ii) the one-sided worse-direction DM test, whose size is near nominal per item 3, with Holm correction over 33 tests per pool.

   **64 of 67 survive both.**
   - b (36 cells) and c0 (9): all survive, with Holm p ≤ 0.0074.
   - f: 8 of 9 survive. **CME 5m H = 120 (1.023 [1.002, 1.046]) does not:** widened lower bound 0.999, Holm p 0.095.
   - e: both of its cells survive, so section 10's "significantly worse in 2 of 9 cells" stands.
   - Near-RW methods c, d and g: 9 of 11 survive. d on BTC at H = 120 fails both checks (widened lower bound 0.9999, Holm 0.078). c on BTC at H = 120 passes the widened CI (1.0001) but not Holm (0.078).
5. **Power by bandwidth (part E).** With lag 2H or 4H the section 4.3 table changes little, e.g. CME 1h H = 60: c 0.99/0.88 → 0.98/0.77, d 0.60/0.14 → 0.46/0.08. The cells classed as informative and uninformative stay the same.
6. **POST-HOC, exploratory: Mincer-Zarnowitz slopes (part C).** These are not pre-registered: 108 cells on an already-seen holdout, and the CME 1h result rests on about 39 distinct windows.
   - **Slope definition.** The slope through the origin of the ATR-normalized realized H-move on the forecast, with symbols resampled jointly by a circular block bootstrap (blocks of 2H).
   - **CME 1h, H = 60: trend-following signals pointed the wrong way.**
     - b50 −0.17 [−0.30, −0.06];
     - c0 −0.21 [−0.35, −0.04];
     - f −0.53 [−0.89, −0.15];
     - **the structure bias −0.90 [−1.48, −0.31]**, with a hit rate of 0.430 against 0.537 for always-up, and negative in 5 of 5 symbols.
   - **The reversal-fitted c had a positive slope** (+1.08 [+0.13, +2.03]) but no MAE gain (0.997, p = 0.28). This matches the negative 1h momentum coefficient in section 4.2: the CME 1h holdout showed short-term reversal.
   - **CME 5m:** every slope's CI includes 0. The bias is −0.17 [−0.68, +0.34].
   - **BTC:** many slopes are positive (bias +0.34 [+0.02, +0.71] at H = 60; a2 +0.79). Through-origin slopes reward any forecast that leans long in the 2020-2025 up-drift, though, and no hit rate beats always-up.
   - **Design consequence** (note added in 11.2): the bias colour of the cone is a description of structure. It must not be presented, or read, as a direction forecast.

**What was hunted for and not found.**
- **Lookahead.** None beyond the disclosed calendar item.
- **Fills.** No fill at the signal bar's close.
- **Statistics.** No i.i.d. CI on overlapping outcomes: per-symbol Wilson CIs use non-overlapping origins, and the pooled CIs use blocks.
- **Variants.** No undisclosed variant: 33 tests per pool, matching section 1.
- **Costs.** No change from R.3.
- **Data.** Nothing new beyond R.2 and R.6. The GC 1h file stays excluded.

**Corrections made in this pass** (text only; no pre-registered number changed):
1. **Section 3.** The "independent 60-bar windows" count for the CME pools added up the symbols' windows. The distinct-time counts are about 122 (CME 5m) and 39 (CME 1h), and the symbols co-move strongly.
2. **Sections 4.2 and 10.** f is "significantly worse in all 9 cells" robustly in 8 of 9; CME 5m H = 120 is marginal.
3. **R.3.** The block-length check is weaker than it read. 19 of its 22 cells survive the coverage-corrected checks.
4. **R.6.** The "R6_REPRO" placeholder is replaced: the third pass's full rerun stopped after the forecast stage.
5. **Section 11.2.** Added the post-hoc caution on the bias colour.
6. **Section 12.** The DM size and the bootstrap under-coverage are now measured.
7. **Section 13.** Added the r10d scripts and the CPU-contention note.

**Verdict of the fourth pass: confirmed with corrections.**
- **What reproduces.** Every stored output reproduces exactly from the code, and an independent re-implementation from the raw files reproduces the headline subset.
- **The pre-registered conclusion is unchanged.** 0 of 99 tests pass, at any HAC bandwidth, and the DM test is shown to hold close to its nominal size.
- **Methods that are worse.** b and c0 are robustly and substantially worse than the random walk. f is robustly worse in 8 of 9 cells.
- **What the corrections narrow.** They narrow the stated sample size, not the result: the CME evidence rests on about 39 (1h) to 122 (5m) distinct 60-bar windows from one regime each, which is why the power qualifiers in 4.3 matter.
- **The design recommendation stands**, with one added caution: a zero-drift centre, tercile-conditioned empirical bands, the DOL target as a separate labelled scenario, a live coverage self-check, and a bias colour that is explicitly not a direction forecast.
