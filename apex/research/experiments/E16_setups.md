# E16_setups · Historical behaviour of every setup type, abstention and FAST vs BALANCED (R1 + R2)

Role: R1+R2 setup / signal researcher. Key: `E16_setups`. Spec: Part XI §19, §19.1-19.3; Part XII §20.1, §20.3; Part XIX §27.2; Part XX §28.1-28.5.
Code: `apex/validation/python/experiments/E16_setups/` (outputs in `out/`, git-ignored).

## Part A · Pre-registration (frozen 2026-11-28, BEFORE any setup outcome was computed)

Only data-structure QC (`out/qc_data.json`: row counts, spans, gaps, guard bars, interleaving) had been computed when this part
was written. No hit rate, expectancy, MFE/MAE or baseline of any E16 setup had been computed. The SHA-256 of this Part A is stored
in `out/prereg.sha256`, with a frozen copy in `out/prereg_frozen.md`. Any later change is listed in Part C with both versions.

### A.0 What is already known (the prior; cited, not re-tested)

- E2 (this project): 4 signal families × FAST/BALANCED, 8 datasets: **0 of 8 variants pass**; a PDH/PDL sweep-and-reclaim
  (C2) is the only family with positive OOS point estimates, n is small (14-316 per dataset), the sign is unstable IS→OOS.
- E4: breakouts from compression do not behave differently from breakouts in expansion (OOS C−E fail5 and asym CIs include 0
  on 1h, 5m and BTC); on BTC Donchian breakouts fail more often than a symmetric null (+9 to +17 pp). Trend/range classifiers
  (ER, ADX, VR) do not separate momentum from mean reversion OOS (0 of 18 pass).
- E3 H1: "nearer pool first" is explained by geometry (OOS edge vs empirical base +0.85 pp, CI includes 0).
- Study (`ict_liq`, `ict_struct`, `skeptic`, `orderflow_micro`): no reversal edge after a same-bar rejection of a pool, at most a
  0-2 pp continuation lean; confirmed structure carries ~0 directional information; OHLCV intraday momentum families fail
  after costs on MNQ (0 of 14).
- DOL Engine v2 (`baseline_v2.pine`) emits **no BUY/SELL**: it emits alerts (new target, iFVG, target swept, draw flip),
  maps a raid that holds to +1 (continuation) and one that rejects to −1 (reversal) in `liqEvt` (lines ~1579-1582), and
  defines displacement as body ≥ 1.2·ATR[1] with body/range ≥ 0.6 (lines ~897-903). Liquidity pivots use length 5.

**Prior expectation, stated before testing:** most setups are indistinguishable from matched random entries before costs,
and negative after costs. A null result is an acceptable and useful outcome.

### A.1 Data

| Family | Datasets | Source | Span |
|---|---|---|---|
| 5m, 15m | NQL | `i2/dl/data_src/data/Dataset_NQ_1min_2022_2025.csv` (ET bar-END stamps −1 min; back-adjusted continuous, E2 A1) resampled | 2022-12-26 → 2025-12-11 |
| 5m, 15m | ES, NQ, YM, RTY, CL | `amt_data/cme/<SYM>/<SYM>_1min_*.csv` (UTC → ET) resampled | 2026-01-20 → 2026-04-15 |
| 1h | NQL | as above, resampled | 2022-12-26 → 2025-12-11 |
| 1h | ES, YM, RTY | `amt_data/cme/<SYM>/<SYM>_1h_*.csv` | 2025-03-21 → 2026-04-15 |
| 1h | CL | same | 2025-06-01 → 2026-04-15 (LOW QUALITY: holes, unidentified rolls) |
| 1h | BTC | `classic_tools/btc_1h.csv` (UTC spot) | 2016-01-01 → 2025-01-07 |

- **GC is excluded on every timeframe**, with evidence from `out/qc_data.json`: GC_1h has 369 interleaved "in-out" bars (open gap
  into and out of the bar both > 2.5 median ranges with opposite signs, the E2 guard_v2 detector), 304 stale bars and 33
  jump-and-back gaps > 4 ATR; GC_5m has 116 guard bars (16 in-out, 56 stale) and GC_15m 36. E6 found 101 jump-and-back bars in
  the GC 1-minute file and `ict_liq` found two contract months interleaved. A repair needs the contract calendar, which we do
  not have, so no repair is attempted.
- NQ_1h (CME, 2025-03 → 2026-04) is measured but **not pooled**: it overlaps NQL_1h in time.
- Guards (E2 A6 / guard_v2, E12 A6): roll reopen bars of the unadjusted CME equity files (1h: 2025-06-08 22:00, 2025-09-01
  00:00, 2025-12-14 23:00, 2026-03-15 22:00 UTC; the 2026 1-minute files show the same unadjusted roll gap at 2026-03-15 22:00,
  e.g. NQ +164.75 pts); in-out and stale bars (E2 guard_v2 a+b); CL open gaps > 8 robust σ (1h) or > 10 σ (5m/15m).
- **Segments:** a new segment starts at every guard bar and at every data hole > 100 h. All state (ATR, EMAs, pivots, pools,
  structure, percentiles) is computed per segment from scratch, so no level or indicator crosses a roll or a hole.
  The resulting segment counts are in `out/qc_data.json` (YM_1h and RTY_1h have 51-52 segments because of the roll windows).
- **Flattening:** an open trade is closed at the close of the last bar before (i) a gap > 4 h (weekend, holiday: known from the
  calendar) or (ii) a segment break. The daily 1-hour CME halt does not flatten.
- Time: America/New_York for all datasets (BTC converted from UTC, for session buckets only). Trading day: futures = ET date
  of (bar open + 6 h) (Globex opens 18:00 ET); BTC = UTC date.
- Sessions (ET hour of the signal bar's open, E12 A4): ASIA [18, 02), LONDON [02, 08), NY_AM [08, 12), NY_PM [12, 16),
  THIN [16, 18).

### A.2 Common causal features (all at the close of bar t from bars ≤ t, per segment)

- A = ATR14 (Wilder RMA of true range) at t. TR_t = true range. b = 0.10·A (stop buffer, E12 A5).
- EMA20, EMA50, EMA80 of close; `trend_up` = EMA20 > EMA50 and EMA50_t > EMA50_{t−5}; `trend_dn` mirrors.
  HTF proxy `htf` = sign(EMA80_t − EMA80_{t−4}) (E2 A2; avoids HTF request lookahead).
- z20 = (C_t − C_{t−20}) / (A·√20). RSI14 (Wilder). SMA20 of volume.
- Donchian: DH_n,t = max(H_{t−n..t−1}), DL_n,t = min(L_{t−n..t−1}) for n = 20, 50 (bar t excluded).
- BBW = 4·sd(C, 20)/SMA(C, 20). Percentile rank (Pine `ta.percentrank` convention, W = 500 previous values, E4 1.0) of ATR14,
  BBW and ER20 (Kaufman efficiency ratio, 20 bars). NaN until 500 values exist in the segment.
- **Volatility regime** (E4 Hys-A on the ATR percentile): C (enter ≤ 20, leave > 30), E (enter ≥ 80, leave < 70), else N;
  minimum dwell 5 bars; U (unknown) while the percentile is NaN.
- **Trend regime** (E4 R5 on the ER20 percentile): TREND (enter > 70, exit < 60), RANGE (enter < 30, exit > 40), else
  TRANSITION; dwell 5; U while NaN.
- **Structure pivots** (p = 3, E2/E12): bar i is a swing high if H_i > max(H_{i−3..i−1}) and H_i ≥ max(H_{i+1..i+3}); it is
  usable from bar i+3 (its confirmation bar). Swing lows mirror this. `SH` = level of the most recent confirmed swing high; it is
  "broken" by the first close above it and is then empty until the next swing high confirms. A close above an unbroken SH is a
  bullish break; `struct` = direction of the last break (start 0). A break with `struct` already +1 is a BOS, otherwise a CHoCH.
- **Liquidity pools** (engine-faithful, v2 `pivLen` 5): buy-side (BSL) pools are (i) confirmed swing highs with 5 bars each side
  (usable at pivot + 5), at most the 10 most recent live ones, (ii) PDH = high of the previous complete trading day, (iii) PWH =
  high of the previous complete trading week. A pool is live from the bar after it becomes available until the first bar whose
  high trades through it by ≥ 1 tick. Sell-side (SSL) pools mirror these. `T_up(t)` = the nearest live BSL pool ≥ C_t + 0.25·A;
  `T_dn(t)` mirrors it. A pool also stores the bar it became available (its age).
- **Session VWAP**: typical price (H+L+C)/3 weighted by volume, reset at each trading-day start; σ_v = the volume-weighted
  standard deviation of typical price around VWAP since the reset. Usable once ≥ 6 bars of the day exist.
- **Prior-day value area**: volume of each bar of the previous trading day spread uniformly over [L, H] into 50 equal price bins
  spanning that day's range; POC = the fullest bin; the value area grows from the POC by adding the fuller adjacent bin until it
  holds ≥ 70% of the volume; VAH/VAL = its edges. (An approximation from the dataset's own bars, documented as such.)
- **Opening range** (futures 5m/15m only): the high/low of the bars opening in [09:30, 10:00) ET. Not applicable on 1h data
  (the hourly bars are not aligned to 09:30) or BTC.
- **Displacement** (v2 definition): body |C−O| ≥ 1.2·A_{t−1} and body/range ≥ 0.6.

### A.3 Setup definitions (long shown; short mirrors every rule; a setup can fire at most once per 6 bars per direction)

Every setup is defined by: context, trigger (at the close of t), invalidation level I, target level T, horizon H.
R = planned risk S = |C_t − I|. **Risk bounds:** if S < 0.25·A, I is moved to C_t − 0.25·A (minimum-risk floor);
if S > 4·A the event is skipped (counted as `risk_too_wide`). A setup without a target ≥ 0.25·A away is skipped (`no_target`)
unless its rule names a fallback. Fallback target `2R` = C_t + 2·S (flagged `fallback`). Primary horizon H = 24 bars.

| ID | Family | Context | Trigger at t | Invalidation I | Target T (structural) |
|---|---|---|---|---|---|
| TC_PULLBACK | trend continuation | `trend_up` and `struct` = +1; within t−5..t−1 some low ≤ EMA20; L_pb = min(L_{t−5..t}) > EMA50 | C_t > H_{t−1} and C_t > EMA20 | L_pb − b | T_up, fallback 2R |
| TC_BREAKOUT | trend continuation | EMA20 > EMA50; C_{t−1} ≤ DH20_{t−1} | C_t > DH20_t | L_t − b | T_up, fallback 2R |
| TC_RETEST | trend continuation | a bullish break of level Lv at bar j ∈ [t−12, t−1], `struct` still +1, no close < Lv − 0.25·A since j | first bar after j with L_t ≤ Lv + 0.15·A and C_t > Lv and C_t > O_t | min(L_t, Lv) − b | T_up, fallback 2R |
| TC_MOMENTUM | trend continuation | EMA20 > EMA50 | z20 crosses up through +1.5 (z20_t ≥ 1.5 > z20_{t−1}) | min(L_{t−4..t}) − b | T_up, fallback 2R |
| RV_SWEEP | reversal | live SSL pools at t−1 | (a) L_t < P − tick for live SSL pools, C_t > P* = max swept P; or (b) swept at t−1 with C_{t−1} ≤ P*_{t−1} and C_t > P*_{t−1}; depth (P* − low)/A ≤ 1.5 | min(L of the sweep bar(s)) − b | T_up, fallback 2R |
| RV_FAILBO | reversal | close below DL20 at bar j ∈ [t−3, t−1] (a breakdown) | first C_t > DL20_j after j | min(L_{j..t}) − b | T_up, fallback 2R |
| RV_EXHAUST | reversal | (EMA20 − C)/A ≥ 2.5 at t−1, and a climax bar in t−3..t−1 (TR ≥ 2·A and V ≥ 2·SMA20(V)) | C_t > H_{t−1} | min(L_{t−3..t}) − b | EMA20_t (mean); skipped if < 0.25·A away |
| RV_CHOCH | reversal | `struct`_{t−1} = −1 | bullish CHoCH at t (C_t > unbroken SH) | min(L from the last confirmed swing-low pivot bar to t) − b | T_up, fallback 2R |
| RV_DIVERG | reversal | confirmed swing low at pivot bar i (confirmed i+3 ≤ t) with L_i < L_i' (previous confirmed swing low within 60 bars) and RSI14_i > RSI14_i' + 2 | first C_t > H_i for t ∈ [i+3, i+10] | L_i − b | T_up, fallback 2R |
| RG_REJECT | range | trend regime RANGE; range = [DL50, DH50] | L_t ≤ DL50_t + 0.25·A and C_t > DL50_t and (C−L)/(H−L) ≥ 0.5 | L_t − b | range mid (DH50+DL50)/2 |
| RG_VWAP | range / mean reversion | session VWAP usable | C_{t−1} < VWAP − 2σ_v and C_t ≥ VWAP − 2σ_v (re-entry into the 2σ band) | min(L_{t−5..t}) − b | VWAP_t |
| RG_VAROT | range / value rotation (80% rule) | prior-day VA exists; some close of the current day below VAL_p before t | first time per day: C_{t−1} and C_t inside [VAL_p, VAH_p] | min(L_{t−5..t}) − b | VAH_p |
| RG_FAILEXT | range | trend regime RANGE at j; close below DL50_j at j ∈ [t−3, t−1] | first C_t > DL50_j after j | min(L_{j..t}) − b | range mid (DH50_j + DL50_j)/2 |
| EX_COMPRESS | expansion | BBW percentile ≤ 20 at t−1 | C_t > DH20_t and C_{t−1} ≤ DH20_{t−1} | box mid (DH20_t + DL20_t)/2 | measured move DH20 + (DH20 − DL20) |
| EX_VOLEXP | expansion | none | TR_t ≥ 2·A_{t−1}, C_t > O_t, (C−L)/(H−L) ≥ 0.75 | bar mid (H_t + L_t)/2 | T_up, fallback 2R |
| EX_ORB | expansion (futures 5m/15m) | complete opening range [09:30, 10:00) ET | first close above ORH with bar open in [10:00, 12:00) ET (once per day per side) | OR mid | ORH + (ORH − ORL); also flattened at the last bar before 16:00 ET |
| EX_STRUCT | expansion | none | bullish break (BOS or CHoCH) at t with displacement (v2 definition) | L_t − b | T_up, fallback 2R |
| LQ_APPROACH | liquidity destination | nearest live BSL pool P with distance (P − C_t)/A ∈ [0.5, 1.5] for the first time (it was not in that band at t−1), and C_t − C_{t−3} ≥ 0.5·A | (onset of the approach) | min(L_{t−3..t}) − b | P (the pool) |
| LQ_POST_CONT | liquidity destination | a live BSL pool P available ≥ 10 bars is traded through at t (H_t ≥ P + tick) with O_t ≤ P (no gap-through); P = highest such pool | (target reached) → long | P − 1·A | P + 1·A |
| LQ_POST_REV | liquidity destination | same event | (target reached) → short | P + 1·A | P − 1·A |

- LQ_POST_CONT and LQ_POST_REV are the two sides of the same event (post-target continuation vs reversal). Descriptive split
  (not a separate test): close of t above P ("held", v2 `evt` = +1) vs at/below P ("rejected", v2 `evt` = −1).
- "Competing targets" is not re-measured: E3 H1 already tests which of two pools is reached first (geometry explains it).
- Directions are pooled in the primary tests; long and short are reported separately.

### A.4 Trade engine (identical for setups and baselines)

- **Fill:** market order at the open of bar e = t + 1 + k, where k is the confirmation depth (A.6). Skipped (counted) if that open
  is already at/beyond I or T, or if a flatten point lies between t and e.
- **Exits** (bars b = e, e+1, …): at b > e, an open at/beyond I exits at the open (gap stop), an open at/beyond T exits at the
  open (gap target). Stop if L_b ≤ I (fill at I); target if H_b ≥ T + 1 tick (a limit fill needs a trade-through, spec §20.3);
  both on one bar → the stop is assumed first (conservative; ties counted). Time exit at the close of bar e + H − 1, or at a
  flatten bar (A.1), or (EX_ORB only) at the last bar before 16:00 ET.
- **Costs** (E12 A3, round trip, charged once per trade): BASE ES 0.615, NQ 0.913, YM 3.15, RTY 0.340, CL 0.026 price units;
  BTC 12.5 bp. STRESS: ES 1.365, NQ 1.788, YM 6.15, RTY 0.665, CL 0.056; BTC 17 bp.
- **Outputs per trade:** outcome (target / stop / time / tie), gross and net PnL in price, in R (÷ S, the planned risk at t),
  in ATR (÷ A_t) and in bp; bars to exit; MFE and MAE (ATR, from the entry price) over the holding period and over the fixed
  window e..e+H−1 (truncated at flatten points).

### A.5 Baselines (spec §28.2)

- **B_RAND, matched random entries (primary baseline).** For every event and every variant, M = 10 random bars t′ drawn from
  the same dataset and split, same direction, same session bucket and same volatility-regime state, with no flatten point in
  t′..t′+1+k; levels are copied in ATR units (I′ = C_t′ − d·(S/A)·A_t′, T′ = C_t′ + d·(D/A)·A_t′), and the same confirmation
  rule, horizon, flatten rules and costs apply. Edge_e = netR_e − mean(netR of its M matches). Seed 20261128.
- **B_TREND:** EMA20/EMA50 cross onset; I = C − 1.5·A, T = C + 3·A (2R).
- **B_MOM:** onset of sign(C_t − C_{t−48}) change; same bracket as B_TREND.
- **B_MR:** close back inside the Bollinger(20, 2) band from outside; I = min(L_{t−5..t}) − b; T = SMA20.
- **B_PDHL** (previous high/low target model): at the first bar opening at/after 09:30 ET (futures) or 00:00 UTC (BTC) of each
  day, trade toward the nearer of PDH/PDL (T = that level); I at the same distance on the other side (1:1).
- **No trade** (0) and **buy-and-hold** (per-dataset return over the same split, in bp, as context).

### A.6 FAST vs BALANCED (confirmation depth and persistence)

- k = 0 **FAST**: enter at the open after the trigger bar.
- k = 1 **BALANCED**: the next bar must close beyond C_t in the trade direction without touching I or T; enter at the open after it.
- k = 2 **SLOW**: two such bars.
- Levels I and T and the R unit stay those fixed at t. Unconfirmed events are not traded (counted).
- Reported per setup: share confirmed, hit rate, mean net R per trade and per signal (unconfirmed = 0), bars to outcome, edge vs
  matched random (with the same k), and the paired cost of waiting (k = 0 vs k = 1 outcome on the events confirmed at k = 1).
- Persistence: the 6-bar cooldown (A.3) is the suppression rule for all variants; repeated-signal counts with and without it
  are reported (outcome-free).

### A.7 Abstention filters (spec §19.3; binary, causal at t)

| ID | No-trade condition |
|---|---|
| AB_CONFLICT | conflicting directional evidence: the votes struct, sign(z20) and `htf` are not unanimous (any disagreement or zero) |
| AB_UNSTABLE | unstable regime: the volatility-regime or trend-regime state changed within the last 10 bars, or trend regime = TRANSITION |
| AB_POOR_RR | poor reward-to-risk: planned net RR = (D − c)/(S + c) < 1.0, D = |T − C_t|, c = BASE round-trip cost |
| AB_HISTORY | insufficient history: percentiles not warm (< 500 bars in the segment) or < 30 earlier resolved events of this setup in this dataset |
| AB_VOLANOM | volatility anomaly: ATR percentile ≥ 95 or ≤ 5, or TR_t > 3·A_{t−1}, or |O_t − C_{t−1}| > 1.5·A_{t−1} |
| AB_ANY | any of the five above |
| AB_TRACK | weak calibration (adaptive; not part of AB_ANY): the mean net R of the last 30 resolved events of this setup in this dataset (exit before t) ≤ 0 |

Evaluation (primary variant, per TF family, all setups pooled and per setup): Δ = mean net R of kept events − mean net R of all
events, paired day-block bootstrap CI; Δ against random abstention with the same skip rate (1,000 random skip draws, p-value);
max drawdown (R) of the time-ordered non-overlapping trade sequence (one position per setup) for kept vs all vs the median of
random skips at the same rate.

### A.8 Splits, purging, walk-forward

- Per dataset, chronological by bar index: **train** [0, 50%), **validation** [50%, 70%), **test** [70%, 100%). Events belong
  to the split of their signal bar. Purge: an event whose latest possible exit (t + 1 + k + H) falls in the next split is
  dropped. Embargo: events in the first 30 bars of each split are dropped. Matched random draws obey the same rules.
- **The test split is untouched** until every decision in A.10 has been made on train + validation ("development"); the test
  is then evaluated once by a separate script. If a test result leads to any change, it is reported as a deviation and the
  changed result is labelled post-hoc.
- **Walk-forward (development only):** 5 expanding folds over the first 70% of each dataset (boundaries at 14/28/42/56/70%,
  embargo 30 bars). For fold f = 2..5: the setups with positive pooled mean net R on folds 1..f−1 (per TF family, primary
  variant) and the abstention filters with Δ > 0 on folds 1..f−1 are selected and traded on fold f. Reported: the WF-selected
  portfolio vs all setups vs matched random.

### A.9 Statistics and multiple testing

- CIs: moving-block bootstrap over trading days (pooled families cluster by calendar date across instruments), block 5 days,
  1,000 replicates, percentile 95% CIs; one-sided p-values from the same bootstrap. Wilson CIs for hit rates.
- **Primary tests:** 20 setups × 3 TF families = 60 tests of "edge vs matched random > 0" on the primary variant (FAST, structural
  target, H = 24, BASE costs). Benjamini-Hochberg at q = 0.10 and Holm at 0.05 across the 60.
- **Variant family** (counted for DSR/PBO): 20 setups × 3 depths (k = 0, 1, 2) × 2 targets (structural, 2R) × 2 horizons
  (24, 12) = **240 variants per TF family** (fewer where a setup is not applicable). Plus 4 baselines. Stress cost is a
  sensitivity, not a variant.
- **DSR** (Bailey & López de Prado 2014) of each primary variant and of the best variant per family, on the daily net-R series
  (sum of net R of trades entered that day, pooled over the family's datasets, zero on days without trades), N = number of
  variants in the family. **PBO** by CSCV (S = 16) on the T × N daily matrix of each family (development, and test).

### A.10 Decision rules (decided now)

Per setup and TF family, primary variant:
- **EMIT as BUY/SELL** only if ALL hold: (E1) development net mean R > 0 and edge vs random > 0, significant after BH (q = 0.10)
  across the 60 primary tests; (E2) test net mean R > 0 and edge vs random > 0 with one-sided p < 0.05; (E3) DSR ≥ 0.95
  (N = variants in the family, development) and family PBO < 0.5; (E4) n_test ≥ 30 and the test net mean > 0 in at least half of
  the family's datasets; (E5) test net mean > 0 at STRESS cost.
- **CONTEXT only** if not EMIT but the setup carries stable information: gross (pre-cost) edge vs random with development CI
  excluding 0 AND the same sign on test with one-sided p < 0.05 (a negative edge is "inverse context"); or a stable, significant
  difference in hit rate or MFE/MAE from matched random geometry, same sign on test.
- **DROP** otherwise.
- **Abstention filter adopted** if, on test, Δ > 0 with the CI excluding 0 for the pooled family in ≥ 2 of 3 families, Δ had the
  same sign in development, and the kept-sequence drawdown is smaller than the median random-skip drawdown at the same rate.
- **BALANCED preferred over FAST** for a setup if its mean net R per signal (unconfirmed = 0) is higher in development AND test
  with the paired difference CI excluding 0 on test; otherwise FAST (or neither if the setup is dropped).
- Exclusions: segments' first 100 bars (warm-up) emit no setups; events skipped by risk bounds, gaps or missing targets are
  counted and reported, not hidden.

### A.11 Declared variant count and what is NOT tested

- Declared: 240 variants per TF family × 3 families, 5 baselines, 7 abstention filters, 3 confirmation depths, 2 cost levels.
  Any analysis added later is labelled EXPLORATORY.
- Not tested: order-flow-dependent setups (no order-book data), news filters (no calendar), HTF setups above 1h (too few
  events), limit-order entries (non-fill risk cannot be measured from OHLC).

---
