# E16_setups · Historical behaviour of every setup type, abstention and FAST vs BALANCED (R1 + R2)

Role: R1+R2 setup / signal researcher. Key: `E16_setups`. Spec: Part XI §19, §19.1-19.3; Part XII §20.1, §20.3; Part XIX §27.2; Part XX §28.1-28.5.
Code: `apex/validation/python/experiments/E16_setups/` (outputs in `out/`, git-ignored).
Run: `e16run.py <datasets>` → `e16analysis.py dev` → `e16test.py` (freezes the dev decisions by hash, reads the test split once) → `e16tables.py`.

**Headline (test split evaluated once, 2026-11-28):** 20 setup types × 3 timeframe families (59 cells; EX_ORB is not applicable on 1h), 229,587 primary-variant trades. **0 setups qualify as BUY/SELL, 0 as positive context, 1 as inverse context (TC_RETEST on 1h, worse than random), 58 dropped.** (R10 red team: everything reproduced. This line originally said "57 dropped"; the 59 cells are 1 inverse context + 58 DROP, as in B.1 and `out/final_decisions.csv`. The TC_RETEST 1h
effect is driven by BTC_1h and depends on the nearest-pool target. "0 positive context" is a knife-edge result: EX_STRUCT 15m misses the hit-rate CONTEXT route by 0.0008 on its development CI bound. It passes that route under three alternative implementations of the random baseline or the bootstrap, with no R edge. See the R10 section at the end.) Before costs, every setup except TC_RETEST 1h behaves like a random entry with the same stop/target geometry; after costs nearly all lose (mean net R −0.091 dev / −0.105 test). DSR ≤ 0.0015 for every primary variant. No abstention filter is adopted. BALANCED only trades less: the same per-trade expectancy, and about −0.4 R paid per trade for waiting. See Part B for results, Part D for the APEX recommendations and Part E for caveats.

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

## Part B · Results (development, then the untouched test, evaluated once)

### B.0 Verification and provenance (done before the test split was read)

| Check | What it tests | Result |
|---|---|---|
| `test_e16.py` simulator unit tests | next-open fill, 1-tick trade-through for targets, stop-first ties, gap stop at the open, flatten, BALANCED entry/rejection, invalid fill, short mirror, horizon | 10/10 pass |
| `test_e16.py` prefix test | every detector and `finalize()` recomputed on data truncated at the cut; events before the cut must be identical | NQL_1h, ES_5m, YM_1h, BTC_1h, 10 cuts: **0 mismatches** (no lookahead) |
| Independent re-simulation (separate pure-Python code) | 300 random dev events × 4 datasets × 2 variants (k0_S_24, k1_R2_12) | 2,386 trades: **0 mismatches** in status, outcome, exit bar and net R |
| Independent trigger recount (pandas, per segment) | raw TC_BREAKOUT and EX_VOLEXP triggers | ES_1h 339 = 339 and 317 = 317; NQL_15m 3,889 = 3,889 and 3,019 = 3,019 |
| Matched random coverage | M = 10 valid matches per traded event | k = 0: 100% of traded events have 10 (asserted on all 18 datasets); k = 1: 3.6-10.0% have fewer than 10, and 31 traded events have none (excluded from the edge mean). These figures are for the development split, setups and baselines. R10: k = 2 was not reported. There, 19.8-30.2% of development events (pooled 23%) have fewer than 10 matches and 129 have none (test: 20.0-30.9%, 56). The k = 2 edges in B.7 therefore rest on fewer matches |
| Freeze of the development decisions | `out/dev_decisions.json` SHA-256 `0f5829af08102afac0b8fe4824bf0e3b46b82e224b3bea8d7b8a354ecd55a743` | written 2026-11-28 20:31:31 UTC by `e16test.py` **before** `main("test")` ran; Part A hash `5006b682…c75a7` unchanged |

Population. 303,127 raw setup triggers on the 18 primary datasets → 230,866 after the cooldown and risk/target rules (A.3).
Traded with the primary variant (FAST, structural target, H = 24): **development 160,517 setup trades + 42,476 baseline trades;
test 69,070 + 18,256**. NQL dominates the pooled 5m/15m families (72-74% of their traded events) and BTC dominates 1h (67%; NQL_1h 16%); per-instrument
results are in T.2. Skips by rule are in `out/meta_<ds>.json` and in B.8.

### B.1 Decision per setup (pre-registered rules A.10, applied mechanically by `e16test.py`)

| | 5m | 15m | 1h |
|---|---|---|---|
| EMIT as BUY/SELL | none | none | none |
| CONTEXT (positive) | none | none | none |
| INVERSE CONTEXT | none | none | **TC_RETEST** |
| DROP | all 20 | all 20 | the other 18 |
| not applicable | – | – | EX_ORB (no 09:30 opening range on hourly bars) |

- **EMIT is impossible for every setup on development evidence alone.** E1 fails for all 59 cells: 0 of 59 pass Benjamini-Hochberg
  (q = 0.10) or Holm; the smallest development edge p-value is 0.010 (RG_REJECT 1h), and 3 nominal p < 0.05 are what chance gives
  (59 × 0.05 ≈ 3). E3 fails for all cells: the largest development DSR of a primary variant is 0.0007 (RV_EXHAUST 15m). E2, E4 and E5
  are reported for completeness (T.1): no setup has a test net mean R with a CI above 0, and 4 of 59 have a positive mean at STRESS cost.
- **TC_RETEST on 1h is inverse context.** Its gross edge vs matched random entries is −0.132 R [−0.192, −0.070] in development and
  −0.116 R [−0.220, −0.010] on test (n = 2,559 / 1,052). Net R per trade is −0.314 and −0.322. A retest of a freshly broken p = 3
  structure level on 1h does WORSE than a random entry with the same ATR geometry. This is not a reason to trade the opposite side,
  because a short against a retest is a different setup that was not tested. It is a reason not to present a retest as a continuation
  opportunity. On 5m and 15m the sign is the same on test (−0.030, −0.037), but the CIs include 0.
  **R10 qualification:**
  - BTC_1h carries the effect: 67% / 65% of the cell's trades, gross edge −0.158 (dev) and −0.142 (test), both CIs < 0.
  - Without BTC, the pooled 1h edge is −0.081 [−0.181, +0.018] in dev and −0.067 [−0.248, +0.137] on test. On the four CME 1h
    datasets alone it is +0.099 on test.
  - With the 2R target, and the same entry and stop, the edge is −0.033 [−0.083, +0.020] in dev and −0.046 [−0.129, +0.038] on test.
  - Against same-colour random bars (EXPLORATORY), the test edge is −0.084 [−0.187, +0.022]. With anchored-stop random bars it is
    −0.072 [−0.173, +0.031].
  - What the data supports is "BTC 1h retests with a nearest-pool target", not "1h retests" in general (R10.3).
- **The three development "winners" regress to zero.** RG_FAILEXT 5m, RV_EXHAUST 15m and RG_REJECT 1h had development edges with a
  CI above 0 (+0.122, +0.156, +0.178 R). On test their edges are −0.062 [−0.198, +0.077], −0.051 [−0.311, +0.212] and +0.010
  [−0.160, +0.185]. The three test cells with p < 0.05 positive (TC_PULLBACK 5m +0.057, LQ_POST_CONT 5m +0.059, TC_MOMENTUM 15m
  +0.155) all had NEGATIVE development edges (−0.016, −0.020, −0.028). This is what the multiple-testing count predicts: a selection
  on development would have picked a different set.
  - *R10 (pass 3, independent random baselines):* the development winners are partly noise in the 10-draw random baseline. With
    R10's own matched random entries and M = 50 draws per event, the development gross edges are +0.083 [−0.037, +0.207]
    (RG_FAILEXT 5m), +0.147 [−0.005, +0.301] (RV_EXHAUST 15m) and +0.135 [−0.006, +0.276] (RG_REJECT 1h). No development cell
    keeps a gross-edge CI above 0.
- **R10 (pass 3): EX_STRUCT 15m is a knife-edge DROP.** Post-test and descriptive; the pre-registered decision stands.
  - Its development hit-rate difference vs matched random is +0.0255 [−0.0008, +0.0495]. The CI misses "excludes 0" by 0.0008.
    On test it is +0.027, one-sided p = 0.040.
  - It passes the hit-rate CONTEXT route under three alternatives: R10's stationary bootstrap of the same random draws, and
    R10's independent random baselines with M = 10 and M = 50. In all three the development CI excludes 0 and the test one-sided
    p is 0.0115-0.046.
  - What it shows is a 2-4 pp higher target-hit rate with **no R edge**: gross edge +0.039 / +0.003, net R +0.012 / +0.009 per
    trade, every CI including 0.
  - Its development evidence (z ≈ 2.0-2.5) does not survive a correction over the 118 development cell-routes (59 cells × 2
    CONTEXT routes). The CONTEXT rule carries 13-19 cell-routes to the test, so at least one chance pass at one-sided 5% has a
    probability of about 0.5.
  - TC_RETEST 1h (gross edge, z ≈ −4.2) is the only cell-route that survives that correction, under all four implementations (R10.5).

### B.2 What the setups do (aggregate over the 59 setup × timeframe cells; full tables in T.1)

| | development | test |
|---|---|---|
| mean gross R per trade (cell average) | −0.010 | −0.029 |
| mean net R per trade, BASE cost | −0.091 | −0.105 |
| mean edge vs matched random (net R) | +0.000 | −0.018 |
| cells with net R CI entirely < 0 / > 0 | 38 / 0 | 32 / 0 |
| cells with positive net R point estimate | 7 | 8 |
| cells with gross R > 0 (point) | 20 | 14 |
| cells with edge vs random p < 0.05 positive / CI < 0 | 3 / 2 | 3 / 5 |
| cells passing BH (q = 0.10) on edge vs random | 0 | – |

- **Before costs, every setup is close to a random entry with the same geometry.** Gross R is near 0, and the median 24-bar MFE and
  MAE are each about 2.0 ATR for almost every setup, i.e. symmetric, which is the random-walk signature. (R10: both medians are within
  1.5-2.5 ATR in 49/59 dev and 53/59 test cells. Per-cell MFE − MAE runs from −0.28 to +0.65 ATR in dev and from −0.84 to +0.82 ATR
  on test.) Hit rates differ a lot between
  setups (0.11 for RG_VAROT 5m, 0.60 for LQ_APPROACH), but the difference comes from the geometry: target distance D/S. The matched
  random entries with the same D/S have the same hit rate (hit-rate difference within ±0.03 in 52 of 59 test cells, 53 of 59 in development).
- **After costs, almost everything loses.** BASE costs cost 0.01-0.29 R per trade (development 0.02-0.19), more for setups with
  tight stops. Examples: RV_SWEEP stop 0.80 ATR, TC_RETEST 0.81 ATR, LQ_POST about 1.0 ATR.
- **Frequency** (trades per instrument-day, test, primary variant): from 0.05 (RG_FAILEXT 1h) to 16.5 (LQ_APPROACH 5m). **Time to
  outcome**: the median bars to exit per cell range from 1 to 20; 66% of all trades exit within 6 bars, because the stops are tight
  relative to the 24-bar horizon.
- The MFE/MAE, hit rate (Wilson CI), bars to exit and target, gross R, net R with CI, stress R, profit factor and edge for every cell
  are in T.1.

### B.3 Baselines (spec §28.2)

| Baseline | test net R per trade, 5m / 15m / 1h | test edge vs matched random, 5m / 15m / 1h (every CI includes 0) |
|---|---|---|
| No trade | 0 (dominates every setup and every rule baseline on net R) | – |
| B_TREND (EMA20/50 cross, 1.5 ATR stop, 2R) | −0.040 / −0.101 / −0.182 | +0.026 / −0.098 / −0.065 |
| B_MOM (48-bar momentum flip) | −0.071 / −0.030 / −0.154 | −0.007 / −0.035 / −0.029 |
| B_MR (Bollinger re-entry → SMA20) | −0.128 / −0.098 / −0.192 | −0.018 / −0.024 / +0.001 |
| B_PDHL (RTH open → nearer PDH/PDL, 1:1) | −0.230 / −0.224 / −0.213 | −0.134 / −0.131 / −0.012 |
| Buy-and-hold (context only; return over the test split, not in R) | NQL +1,332 bp, ES +597 bp, CL −396 bp (5m); BTC +15,751 bp (1h) | – |

No setup beats the simple rule baselines in a way the data can distinguish. The best test setup cell, TC_MOMENTUM 15m, has +0.120 R
[−0.056, +0.344] with n = 130 and a negative development edge. Like the setups, the rule baselines are indistinguishable from random
entries before costs and negative after costs. Buy-and-hold is not comparable in R units; it is shown because the spec asks for it, and
because "being long" was the dominant return in these samples.

### B.4 Multiple testing: DSR and PBO (spec §28.5)

- Variant family per timeframe: 20 setups × 3 depths × 2 targets × 2 horizons = **240 (5m, 15m) and 228 (1h; EX_ORB not
  applicable) → 708 variants**, plus 12 baseline cells, 21 abstention tests (7 filters × 3 families), 59 FAST/BALANCED comparisons.
- **DSR** (daily net-R series pooled over the family's datasets, N = number of variants): the largest DSR of a primary variant is 0.0007
  in development and 0.0015 on test. The best variant per family is a different BALANCED/SLOW variant in each split. Development:
  RG_VAROT|k1_R2_24 (5m, daily SR 0.028), EX_ORB|k1_R2_12 (15m, 0.094) and EX_COMPRESS|k1_R2_24 (1h, 0.040), with DSR 0.000, 0.018 and 0.000.
  Test: RV_EXHAUST|k2_S_24 (5m), TC_MOMENTUM|k1_R2_24 (15m and 1h), with DSR 0.001, 0.006 and below 0.001. Without deflation their
  PSR(SR > 0) is 0.75-0.99. That is exactly the gap that deflation for 228-240 trials is designed to close.
  - Robustness: the SR0 benchmark uses the spread of the trial SRs, which costs inflate. With the null spread 1/√T instead, the best
    variants reach DSR 0.015-0.28, still far below 0.95.
- **PBO** (CSCV, S = 16) on the T × N daily matrix: development 0.20 (5m), 0.41 (15m), 0.19 (1h); test 0.32, 0.48, 0.10. PBO below 0.5
  does NOT mean a profitable variant exists. It means the RANKING of the variants is partly stable, and the stable part is mechanical:
  BALANCED/SLOW variants with 2R targets trade 60-80% less often, so they lose less to costs. Variants with a positive daily SR:
  development 17/240, 81/240, 34/228; test 36/240, 85/240, 32/228.
  - R10 robustness: CSCV PBO depends on which T mod 16 days are dropped. `apexstats.pbo_cscv` drops the first days instead of the
    last. It gives 0.15 / 0.33 / 0.19 in development and 0.44 / 0.48 / 0.08 on test. All are still < 0.5, and E3 fails through DSR
    in every case. Even a lenient deflation (N = 20 setups, null SR variance 1/(T−1)) leaves the best primary variant at DSR ≤ 0.25.
    Its undeflated PSR(0) is at most 0.90.

### B.5 Walk-forward (development only, A.8; folds 2-5 pooled)

| Family | ALL setups, net R [CI] | WF-selected setups, net R [CI] (n) | WF-selected edge vs random | WF-selected + WF-selected filters, net R (n) |
|---|---|---|---|---|
| 5m | −0.120 [−0.137, −0.102] | −0.118 [−0.172, −0.059] (1,862) | −0.024 [−0.079, +0.032] | −0.182 [−0.270, −0.085] (475); edge −0.127 [−0.223, −0.023] |
| 15m | −0.068 [−0.093, −0.039] | +0.011 [−0.073, +0.090] (834) | +0.031 [−0.050, +0.112] | +0.005 [−0.119, +0.136] (274) |
| 1h | −0.127 [−0.145, −0.109] | −0.034 [−0.111, +0.048] (845) | +0.057 [−0.022, +0.139] | −0.054 [−0.316, +0.237] (78) |

Selecting setups with positive past mean net R gives 1-4 setups per fold, and a different set in each fold. The selected portfolio is
not distinguishable from all setups or from random entries. Adding the filters that looked good in the past makes 5m significantly
WORSE than random.

### B.6 Abstention (spec §19.3; A.7 filters, all setups pooled, primary variant)

| Filter | skip rate (test) | development Δ net R [CI], 5m / 15m / 1h | test Δ net R [CI], 5m / 15m / 1h | adopted? |
|---|---|---|---|---|
| AB_CONFLICT (struct, sign z20, HTF not unanimous) | 30-35% | +0.000 [−0.006, +0.006] / +0.002 / **+0.016 [+0.005, +0.026]** | +0.009 [−0.000, +0.017] / +0.002 [−0.018, +0.022] / +0.005 [−0.013, +0.021] | no |
| AB_UNSTABLE (regime change ≤ 10 bars or TRANSITION) | 85-91% | −0.011 / −0.011 / −0.001 (all CIs include 0) | **−0.049 [−0.092, −0.013]** / −0.095 [−0.206, +0.010] / +0.067 [−0.001, +0.132] | no |
| AB_POOR_RR (planned net RR < 1) | 38-48% | **−0.018** / −0.005 / **−0.021** | **−0.027 [−0.039, −0.015] / −0.029 [−0.053, −0.010] / −0.027 [−0.049, −0.004]** | no (inverse; see X1) |
| AB_HISTORY (< 500 warm bars or < 30 past resolved events) | 1-8% | +0.000 / +0.006 / −0.002 | −0.000 / −0.001 / −0.010 [−0.020, −0.002] | no |
| AB_VOLANOM (ATR pct ≥ 95 or ≤ 5, TR > 3 ATR, gap > 1.5 ATR) | 21-26% | +0.003 / −0.000 / −0.001 | −0.003 / −0.007 / −0.003 (all CIs include 0) | no |
| AB_ANY (any of the five) | 96-98% | +0.003 / +0.018 / −0.019 (CIs about ±0.1) | −0.068 [−0.171, +0.039] / −0.209 [−0.405, +0.003] / +0.006 [−0.235, +0.295] | no |
| AB_TRACK (setup's last 30 resolved trades in this dataset have mean net R ≤ 0) | 62-78% | **+0.022 [+0.004, +0.038]** / +0.006 / **+0.065 [+0.041, +0.089]** | +0.001 / −0.008 / **+0.093 [+0.048, +0.133]** | no: passes 1h only, the rule needs ≥ 2 of 3 |

- Drawdown (test; ratio of the kept sequence's max drawdown to the median random skip at the same rate, 5m / 15m / 1h): AB_TRACK
  0.91 / 1.01 / **0.47** (1h: 347 R vs 734 R; all trades 3,041 R), AB_CONFLICT 0.92 / 1.08 / 0.99, AB_HISTORY 1.00 / 1.00 / 1.04,
  AB_VOLANOM 1.03 / 1.04 / 1.03, AB_POOR_RR 1.22 / 1.30 / 1.14, AB_UNSTABLE 1.44 / 2.30 / 0.70, AB_ANY 1.83 / 3.04 / 1.18. These drawdowns are
  large because the portfolio is "every setup on every dataset at once" with negative expectancy. They compare filters; they are not a
  realistic account.
- **No pre-registered abstention filter is adopted.** The supported abstention is the trivial one: since no setup has positive net
  expectancy, "no trade" beats every setup, so no-trade is the correct default output (spec §19.3 "first-class").

### B.7 FAST vs BALANCED vs SLOW (A.6; confirmation = the next k bars close beyond C_t without touching I or T)

Averaged over the setups of each family; test first, development in brackets (`out/*_fast_balanced.csv`):

| | 5m: k = 0 / 1 / 2 | 15m: k = 0 / 1 / 2 | 1h: k = 0 / 1 / 2 |
|---|---|---|---|
| share of signals confirmed | 1 / 0.40 / 0.26 [1 / 0.40 / 0.26] | 1 / 0.40 / 0.25 [1 / 0.39 / 0.24] | 1 / 0.35 / 0.22 [1 / 0.36 / 0.22] |
| hit rate (target before stop), per trade, k = 0 / 1 | 0.348 / 0.415 [0.346 / 0.420] | 0.359 / 0.435 [0.364 / 0.435] | 0.379 / 0.450 [0.373 / 0.455] |
| net R per TRADE | −0.087 / −0.103 / −0.093 [−0.099 / −0.095 / −0.091] | −0.058 / −0.048 / −0.010 [−0.050 / −0.038 / −0.018] | −0.173 / −0.170 / −0.181 [−0.126 / −0.104 / −0.106] |
| net R per SIGNAL (unconfirmed = 0) | −0.087 / −0.040 / −0.022 [−0.099 / −0.036 / −0.022] | −0.058 / −0.019 / −0.002 [−0.049 / −0.014 / −0.004] | −0.173 / −0.056 / −0.037 [−0.125 / −0.035 / −0.021] |
| edge vs matched random with the same k, per trade | −0.016 / −0.033 / −0.020 [+0.004 / +0.015 / +0.011] | −0.020 / +0.004 / +0.045 [+0.003 / +0.013 / +0.026] | −0.018 / −0.029 / −0.005 [−0.007 / +0.012 / +0.010] |

- **Confirmation does not improve the trade. It only reduces how many trades are taken.** Averaged per family, per-trade net R changes
  by at most 0.05 R and the edge vs random by at most 0.07 R, with no consistent sign across families or splits. Single cells move
  more: |k1 − k0| per-trade net R is up to 0.32 R in development and 0.23 R on test (R10). The per-signal figure improves because 60-75% of signals are not traded and expectancy is negative.
- **The higher hit rate is mechanical.** I and T are fixed at t, and a confirmed entry is nearer the target. Paired on the same events
  (confirmed at k = 1), the cost of waiting one bar is −0.38 to −0.41 R per trade on average (family means, both splits). Its CI is entirely
  below 0 in **all 59** setup cells, in both splits. (R10: this paired difference is mostly mechanical. BALANCED confirms an
  event only after its next bar closes beyond C_t, so on a confirmed event the FAST entry is already better by that bar's favourable
  move. A CI below 0 in every cell is therefore expected and is not separate evidence. The comparison that drives the decision is
  per signal, rule A.10.) Confirmation does select, after the fact, events whose FAST outcome is good:
  +0.24 to +0.38 R for events BALANCED confirms vs −0.32 to −0.40 R for events it rejects. But the later entry gives back as much as it selects.
- Rule A.10 marks BALANCED "preferred" in 27 of 59 cells (5m 9, 15m 4, 1h 14). This is the participation effect above, not better
  signals, and it is moot because no setup is emitted.

### B.8 Signal persistence (spec §19.2; outcome-free)

Share of raw triggers removed by the 6-bar same-direction cooldown: TC_PULLBACK 48%, TC_BREAKOUT 29%, LQ_POST_CONT/REV 25%, RG_VWAP
23%, RG_REJECT 21%, TC_MOMENTUM 21%, EX_VOLEXP 20%, LQ_APPROACH 20%, RV_SWEEP 15%, RV_FAILBO 13%, EX_COMPRESS 13%. The setups whose
definition is already a one-shot transition need no cooldown: RV_CHOCH 0.1%, RG_VAROT 0.4%, EX_ORB 0%, RG_FAILEXT 1.8%, RV_DIVERG 2.0%,
EX_STRUCT 2.4%, TC_RETEST 3.9%, RV_EXHAUST 5.9%. The design lesson for §19.2: define a signal as a state TRANSITION, not as a state,
and the duplicate problem largely disappears.

### B.9 Target reached → continuation vs reversal (the v2 `liqEvt` mapping; descriptive split of LQ_POST by the close of the raid bar)

| | held (close beyond the pool; v2 evt = +1): CONT hit / edge | held: REV hit / edge | rejected (close back inside; v2 evt = −1): CONT hit / edge | rejected: REV hit / edge |
|---|---|---|---|---|
| development 5m / 15m / 1h | 0.62-0.65 / −0.015, +0.022, +0.033 | 0.27-0.33 / +0.007, −0.075, −0.087 | 0.31-0.33 / −0.024, −0.039, +0.053 | 0.60-0.62 / −0.001, −0.004, −0.012 |
| test 5m / 15m / 1h | 0.62-0.65 / +0.043, −0.011, +0.034 | 0.27-0.30 / −0.090, **−0.143 [−0.277, −0.011]**, −0.051 | 0.28-0.33 / +0.072, −0.026, −0.087 | 0.60-0.64 / −0.027, −0.047, +0.014 |

The large hit-rate differences are geometry: the close of the raid bar sets where the next-open entry sits inside the ±1 ATR bracket
around the pool. Against geometry-matched random entries, neither a "held" raid (continuation) nor a "rejected" raid (reversal) has an
edge. Fading a held raid has a negative point estimate in 5 of 6 cells; one of those CIs excludes 0. This confirms, on a different design, the study's finding that v2's
raid → reversal mapping (`liqEvt` −1) has no reversal edge.

### B.10 Per instrument, regime and session (tables T.2 and T.3)

- **Regime and session cells** (setup × {vol regime, trend regime, session} × family, n ≥ 30 in both splits): 605 cells. 7.9% are
  significant (CI excludes 0) in development and 9.4% on test, against 5% nominal; the cells overlap and are not independent.
  **5 are significant in both splits with the same sign, against about 0.8 expected by chance, and all 5 are NEGATIVE edges.**
  - TC_BREAKOUT 5m in the U regime (the first 500 bars of a segment, after a roll or a hole), counted twice because vol U and trend U
    are the same events: −0.193 / −0.204 R.
  - TC_RETEST 1h in compression (vol C), −0.157 / −0.221 R, and in the ASIA session, −0.150 / −0.363 R.
  - LQ_APPROACH 1h in expansion (vol E): −0.048 / −0.082 R.
  - No positive regime or session effect replicates. Of the development-significant cells, 29 of 34 negative ones kept their sign on
    test, but only 7 of 14 positive ones.
- **Instruments** (setup × dataset, n ≥ 30 in both splits): 258 cells. 1 is significant in both splits: BTC_1h TC_RETEST, edge −0.158 /
  −0.147 R. 1 cell had a development net R CI above 0 (NQL_15m RG_FAILEXT, +0.153, n = 195); on test it is +0.128 [−0.128, +0.392], n = 79.
  1 of 258 test cells has a net R CI above 0. (R10 names it: RTY_1h RV_CHOCH, +0.248 [+0.050, +0.471], n = 39. Its development
  value is +0.016 [−0.136, +0.178], n = 105. A zero-mean null would give about 6.5 such cells per split.)
- Read honestly: the evidence that some setups are worse than random in some contexts is more stable than any evidence that a setup is
  better than random.

### B.11 EXPLORATORY (after the test; not part of any decision; labelled as such)

- **X1 · AB_POOR_RR is a units artefact.** Kept events (planned RR ≥ 1) have a median stop of 1.0 ATR; skipped events have 1.7 ATR.
  Cost per R is therefore larger for kept events (development 5m: 0.122 vs 0.079 R). The gross-R Δ of the filter is about 0 in
  development (−0.000, +0.006, −0.007, all CIs include 0) and slightly negative on test (−0.014, −0.021, −0.018). In ATR units the net
  Δ changes sign between splits (development +0.012 to +0.019, test −0.015, −0.018, +0.029). "Poor R:R" as defined carries no stable
  information. Measuring expectancy in R penalises tight stops through costs.
- **X2 · AB_TRACK per dataset.** The 1h pass is driven by BTC_1h: Δ +0.082 [+0.054, +0.112] in development, +0.079 [+0.018, +0.148]
  on test (n = 24,828 / 11,076). No CME dataset is significant in both splits; for example CL_5m is +0.110 in development and +0.011
  on test, and ES_5m +0.049 and +0.001. On a 9-year 24/7 market, a per-chart rolling ledger of a setup's own recent net outcome predicts
  its next outcome a little. On 3-13 months of CME futures it does not. This is a candidate for a future pre-registered test of the
  spec's "outcome tracking" stage (§19.1.8), not a finding.
- **X3 · Negative-edge persistence** (B.10). A plausible, UNTESTED mechanism for TC_RETEST: its stop sits 0.1 ATR beyond the retested
  level, which is itself an obvious resting-order pool, so the stop is closer to a liquidity magnet than a random stop of the same size.
  This would need a dedicated test: stop placement relative to pools, with a matched control.
  **R10 check of this mechanism (EXPLORATORY): not supported.**
  - With the identical entry and stop but a 2R target, the 1h edge is not significant (−0.033 dev, −0.046 test). An unusually
    attractive stop would show up with either target.
  - A random control whose stop is anchored below its own bar's low by the event's ATR offset leaves the development edge unchanged
    (−0.129 R). Stop anchoring as such is therefore not the cause.
  - Decomposition against geometry-matched random entries:
    - Most of the deficit comes from smaller payoffs on target hits: +1.74 vs +1.92 R on BTC dev, and +1.78 vs +1.88 R on BTC test.
      Distant nearest-pool targets are reached less often than random targets at the same distance.
    - The rest comes from a 2-4 pp higher stop share, on BTC only.
  - See R10.3.

## Part C · Deviations, implementation choices and changes after the freeze

All changes below were made BEFORE the test split was read (20:31 UTC), unless stated otherwise. None changed a decision rule.

1. **Bug fixes in `e16analysis.py`, made after the interrupted attempt and before the test:**
   - (a) a pandas `factorize` crash in the drawdown sequencer;
   - (b) `r.get("bh") is True` was always False for a numpy bool, which would have failed E1 for every setup. The fix can only make
     EMIT easier, and 0 cells pass BH either way;
   - (c) a NaN-to-int crash for EX_ORB on 1h (n = 0).
2. **Added reporting only** (no rule depends on it): win rate, average win and loss, gross and net profit factor, longest losing run,
   5% quantile of net R; the walk-forward pooled over folds with bootstrap CIs; the report tables script `e16tables.py`; the
   test/decision script `e16test.py` (named in A.8 as "a separate script").
3. **Implementation choices not spelled out in A.3:**
   - RV_EXHAUST's climax bar uses ATR and SMA20(volume) of the bar BEFORE the climax bar.
   - RV_CHOCH falls back to a 10-bar stop window if the last swing low is missing or more than 100 bars old. Checked: this never fired
     in 6,763 triggers.
   - The cooldown blocks a trigger ≤ 6 bars after the previous trigger of the same setup and direction that passed the cooldown
     (a trigger suppressed by the cooldown does not extend it); it is applied before the risk and target skips, so a trigger that
     later fails the risk or target rule still starts a cooldown. (Wording corrected by R10 to match `finalize()`; the code is unchanged.)
   - EX_ORB's matched random bars are drawn from bars opening in [10:00, 12:00) ET with the same vol regime.
   - The purge uses the longest holding window (27 bars) for every variant, which is conservative.
   - A.10 E4 ignores datasets with fewer than 10 test trades.
4. **Interpretations:**
   - AB_CONFLICT is implemented literally as pre-registered: the three votes are unanimous regardless of the trade's direction. A
     variant "votes agree with the trade" was not tested.
   - For abstention adoption, the drawdown condition has to hold in the same family as the Δ condition.
   - The "MFE/MAE vs matched random" route to CONTEXT (A.10) was not computed, because the random engine returns hit and R only.
     CONTEXT used the gross edge and the hit-rate difference.
5. **Test evaluated once.** Nothing was changed after it. B.11 and the regime/instrument replication counts in B.10 were computed after
   the test and are descriptive/exploratory. The undeflated PSR and the 1/√T DSR check in B.4 are also post-test robustness checks.
6. Data as pre-registered: GC excluded on every timeframe with the QC evidence of A.1. NQ_1h was measured but not pooled (it overlaps
   NQL_1h in time). `apexdata.py` did not exist, so `e16data.py` follows the E2/E4/E12 conventions.
7. **R10 red-team changes (2026-11-30, after the test; no decision, threshold or computed result was changed):**
   - Text qualifications marked "R10" were added to the headline and to B.1, B.2, B.4, B.7, B.11, Part D.2 and Part E.
   - The cooldown wording in item 3 was corrected.
   - The `e16test.py` docstring no longer lists an output file the code never wrote.
   - The verification code is in `r10/`.
8. **R10 pass 3 (2026-12-03, after the test):** no decision, threshold or E16-computed number was changed.
   - The 2026-12-01 R10 re-run, never written up, is now reported (R10.1 #12-#15). Three new checks were added (#16-#19).
   - Text corrections, marked "R10 (pass 3)":
     - headline: "0 positive context" is a knife edge; "every setup" now excepts TC_RETEST 1h;
     - B.0: k = 2 random-match coverage;
     - B.1: EX_STRUCT 15m knife edge; the development winners under independent baselines;
     - B.10: the test instrument cell is named;
     - Part E: a wrong sentence from the first R10 pass is corrected.
   - `r10/run_all.sh` now runs all 15 R10 scripts.

## Part D · Recommendations for APEX

1. **BUY/SELL: emit none of the 20 setups as a BUY or SELL signal, on any timeframe.** None passes the pre-registered gate. All are
   indistinguishable from random entries with the same geometry before costs (TC_RETEST 1h is worse), and negative after costs;
   none survives DSR. A BUY
   marker from any of these definitions would imply an edge the data does not show (spec Part XXVII 10, 11, 23, 24).
2. **Context only (descriptive, no direction claimed):** the setups may be RECOGNISED and shown as state descriptions, for example
   "sweep and reclaim of PDL", "CHoCH up", "approaching BSL 0.8 ATR", "ORB long", with the per-chart outcome ledger of §19.1.8 shown
   beside them (count, hit rate, net R with CI, "not better than random entries so far"). They must not be presented as entries.
   **TC_RETEST on 1h** should carry a caution reason code ("retest entries were worse than random entries on 1h") and must never be
   scored as continuation confluence.
   - *R10 scope correction:* the evidence is BTC 1h with the nearest-pool target. On the CME/NQL 1h data without BTC the effect is
     not significant in either split, and it disappears with a 2R target and the same entry and stop (R10.3). The reason code should
     therefore say "BTC 1h". On CME 1h charts the evidence is "no edge either way", the same as every other setup.
   - *R10 feasibility note (Pine):* a live ledger can show count, hit rate and mean net R with a normal-approximation CI, all from
     resolved outcomes only. The words "not better than random entries" need a causal placebo ledger inside the indicator: for
     example, placebo entries at fixed bar intervals with the setup's median S/A and D/A, resolved by the same engine. Without one,
     the label must not make a claim against random entries.
   - *R10 (pass 3):* EX_STRUCT 15m (a break with displacement) hits its target 2-4 pp more often than random entries with the same
     geometry, in both splits and under three of four implementations (B.1). Its R expectancy is the same as random. That does not
     justify a directional label or a "higher probability" claim. It is a candidate for a fresh pre-registered test on new data.
3. **Drop as signals:** everything else. Most detectors (sweep, CHoCH/BOS, pool reached, compression) are still needed as market-state
   inputs to the DOL map and regime modules. "Drop" applies to their use as a trade trigger, not to the state machine.
4. **No-trade is the default output.** It is not adopted because of a filter; it follows from the null. None of the seven abstention
   filters improves net expectancy out of sample in ≥ 2 timeframe families.
   - Do NOT implement "poor R:R" in R units as a quality gate: it removes the less-bad trades (X1).
   - A per-chart rolling ledger (AB_TRACK) is the one candidate worth a future pre-registered test, and it is promising on BTC 1h only.
5. **FAST vs BALANCED:** if APEX offers both modes, describe BALANCED honestly as "fewer, later signals with the same expectancy per
   trade". The higher hit rate of confirmed entries is a mechanical artefact of entering nearer the target, and it costs about 0.4 R per
   trade (B.7). Never present it as "higher accuracy" (Part XXVII 2).
6. **Post-target:** remove the v2 raid → reversal mapping (`liqEvt` = −1) and the continuation mapping as directional evidence. Neither
   has an edge against geometry-matched entries (B.9). Report a reached target as a state change of the liquidity map only.
7. **Architecture consequence** (with E1, E2, E3, E4): APEX's honest value is descriptive. It maps liquidity, ranks targets by
   distance and volatility (E3), shows regime state and a calibrated, zero-drift uncertainty cone (E1). Any future setup has to pass the
   same A.10 gate on new data before it can be emitted as BUY/SELL, and the Pine indicator should ship with signals OFF by default.

## Part E · Caveats

- **Short CME samples.** The CME 5m/15m data covers 3 months (2026-01-20 → 2026-04-15), so its test split is about 4 weeks. The CME
  1h data covers 13 months. The pooled 5m/15m families are dominated by NQL (2022-12 → 2025-12, back-adjusted) and 1h by BTC. Per
  instrument the CIs are wide (T.2). A small edge (|edge| < 0.05 R) on a single CME instrument cannot be excluded.
- **One operationalisation per setup.** Other reasonable definitions exist. The 708 variants, together with E2 (0 of 8 signal
  families), E4 (compression vs expansion breakouts not different) and the study (no reversal edge after sweeps; OHLCV intraday
  momentum fails after costs), all point the same way. A definition not tested here is still untested.
- **Execution.** Market orders at the next open only, with E12 costs (BTC 12.5 bp round trip). Limit-order entries were not tested,
  because non-fill risk cannot be measured from OHLC. No order flow and no news filter.
- **The matched random baseline** matches dataset, split, direction, session bucket and vol regime, and copies the geometry in ATR units.
  It does not match the trend regime or structure. Its purpose is to separate "the setup's timing" from "the setup's bracket geometry".
- **Day-block bootstrap.** Pooled families cluster by calendar date across instruments; the block is 5 days. Cells within a family are
  correlated, so per-cell CIs overstate independence. That is why the decision rests on BH, DSR and the replication counts, not on
  single cells.
- **Drawdowns** are portfolio-of-everything numbers in R, used only to compare filters with random skips at the same rate.
- **Bootstrap variant (added by R10).** R10 recomputed the per-cell CIs with a day-level stationary bootstrap (B = 2,000). Every
  point estimate is identical. CIs whose bound lies within about ±0.01 of 0 can change class. Examples: the development gross-edge
  CIs of RG_FAILEXT 5m and RV_EXHAUST 15m (lower bounds +0.005 and +0.006) include 0 under the stationary bootstrap. On test, one
  cell moves into "net R CI < 0" and one moves out of it. One A.10 decision would change. EX_STRUCT 15m passes the hit-rate CONTEXT
  route: development CI [+0.0014, +0.0492], test one-sided p = 0.046 (B.1, R10.5). (The first R10 pass wrote "no A.10 decision
  changes" here; R10 pass 3 found that this was wrong.) With small n, a non-circular moving-block
  bootstrap is visibly narrower; B_PDHL 5m test, n = 94, shows this. Do not use it for these cells.

---

## Appendix · Result tables (generated by `e16tables.py` from `out/dev_*.csv` and `out/test_*.csv`)

T.1 = per setup × family (development, then test). T.2 = net R per trade by instrument. T.3 = edge vs matched random by vol regime,
trend regime and session, pooled over the three families. Column notes: `/inst-day` = trades per instrument-day; hit = target before
stop (Wilson 95% CI); MFE / MAE = median 24-bar excursion from entry in ATR; bars = median bars to exit, all trades / target hits; R =
planned risk |C_t − I|; p = one-sided bootstrap p of edge ≤ 0; PF = profit factor.



### T.1 DEV · 5m family (primary variant FAST, structural target, H = 24, BASE costs)

| Setup | n | /inst-day | hit [95% CI] | MFE / MAE (ATR) | bars (all / to target) | gross R | net R [95% CI] | stress R | edge vs matched random, net R [95% CI] | p | PF net | BH |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TC_PULLBACK | 4237 | 5.60 | 0.423 [0.408, 0.438] | 2.05 / 1.96 | 5 / 4 | -0.014 | -0.092 [-0.137, -0.044] | -0.169 | -0.016 [-0.059, +0.029] | 0.784 | 0.82 | no |
| TC_BREAKOUT | 7838 | 10.35 | 0.342 [0.332, 0.353] | 2.16 / 2.08 | 4 / 3 | -0.005 | -0.104 [-0.147, -0.055] | -0.203 | -0.009 [-0.049, +0.034] | 0.687 | 0.83 | no |
| TC_RETEST | 6745 | 8.91 | 0.271 [0.261, 0.282] | 2.00 / 2.02 | 3 / 3 | -0.017 | -0.163 [-0.213, -0.111] | -0.308 | +0.001 [-0.047, +0.052] | 0.479 | 0.79 | no |
| TC_MOMENTUM | 668 | 0.88 | 0.292 [0.259, 0.328] | 2.01 / 1.59 | 10 / 4 | -0.022 | -0.079 [-0.156, +0.004] | -0.136 | -0.006 [-0.088, +0.086] | 0.556 | 0.83 | no |
| RV_SWEEP | 8974 | 11.85 | 0.163 [0.156, 0.171] | 2.07 / 2.17 | 3 / 6 | -0.047 | -0.208 [-0.257, -0.157] | -0.369 | -0.032 [-0.083, +0.019] | 0.882 | 0.76 | no |
| RV_FAILBO | 8352 | 11.03 | 0.194 [0.185, 0.202] | 2.00 / 2.10 | 6 / 8 | -0.023 | -0.120 [-0.154, -0.086] | -0.217 | -0.001 [-0.036, +0.031] | 0.530 | 0.83 | no |
| RV_EXHAUST | 514 | 0.68 | 0.447 [0.405, 0.491] | 2.24 / 2.52 | 5 / 4 | -0.042 | -0.096 [-0.170, -0.026] | -0.151 | -0.036 [-0.117, +0.043] | 0.819 | 0.81 | no |
| RV_CHOCH | 5706 | 7.54 | 0.446 [0.433, 0.459] | 2.09 / 2.03 | 10 / 4 | -0.002 | -0.046 [-0.069, -0.023] | -0.090 | -0.000 [-0.022, +0.022] | 0.500 | 0.87 | no |
| RV_DIVERG | 2259 | 2.98 | 0.366 [0.346, 0.386] | 2.11 / 2.07 | 8 / 5 | -0.009 | -0.064 [-0.108, -0.017] | -0.119 | +0.009 [-0.044, +0.057] | 0.374 | 0.87 | no |
| RG_REJECT | 2003 | 2.65 | 0.334 [0.314, 0.355] | 2.16 / 2.21 | 3 / 3 | +0.011 | -0.112 [-0.190, -0.027] | -0.235 | +0.022 [-0.061, +0.107] | 0.294 | 0.84 | no |
| RG_VWAP | 4541 | 6.00 | 0.259 [0.246, 0.271] | 1.98 / 2.08 | 5 / 6 | -0.034 | -0.152 [-0.200, -0.108] | -0.269 | -0.022 [-0.071, +0.021] | 0.833 | 0.79 | no |
| RG_VAROT | 729 | 0.96 | 0.114 [0.093, 0.139] | 2.09 / 1.81 | 20 / 9 | +0.064 | +0.008 [-0.088, +0.103] | -0.049 | +0.078 [-0.027, +0.187] | 0.068 | 1.02 | no |
| RG_FAILEXT | 698 | 0.92 | 0.364 [0.329, 0.400] | 2.19 / 2.14 | 4 / 4 | +0.069 | -0.019 [-0.131, +0.092] | -0.107 | +0.122 [+0.008, +0.238] | 0.018 | 0.97 | no |
| EX_COMPRESS | 3035 | 4.01 | 0.375 [0.358, 0.393] | 2.40 / 2.32 | 8 / 7 | +0.016 | -0.069 [-0.122, -0.015] | -0.154 | +0.009 [-0.040, +0.059] | 0.356 | 0.87 | no |
| EX_VOLEXP | 5090 | 6.72 | 0.309 [0.297, 0.322] | 2.67 / 2.47 | 2 / 2 | -0.039 | -0.165 [-0.211, -0.116] | -0.290 | -0.010 [-0.056, +0.039] | 0.674 | 0.77 | no |
| EX_ORB | 763 | 1.01 | 0.280 [0.250, 0.313] | 1.93 / 1.77 | 11 / 8 | +0.029 | +0.005 [-0.076, +0.087] | -0.020 | +0.007 [-0.075, +0.084] | 0.462 | 1.01 | no |
| EX_STRUCT | 3841 | 5.07 | 0.424 [0.409, 0.440] | 2.45 / 2.28 | 5 / 3 | +0.002 | -0.062 [-0.104, -0.021] | -0.126 | -0.001 [-0.040, +0.045] | 0.488 | 0.87 | no |
| LQ_APPROACH | 12779 | 16.88 | 0.597 [0.588, 0.605] | 2.14 / 2.06 | 4 / 3 | -0.024 | -0.088 [-0.101, -0.073] | -0.151 | -0.012 [-0.026, +0.002] | 0.960 | 0.77 | no |
| LQ_POST_CONT | 6251 | 8.26 | 0.458 [0.446, 0.471] | 2.22 / 2.14 | 2 / 2 | -0.034 | -0.181 [-0.215, -0.146] | -0.327 | -0.020 [-0.055, +0.018] | 0.865 | 0.71 | no |
| LQ_POST_REV | 6163 | 8.14 | 0.471 [0.458, 0.483] | 2.14 / 2.22 | 2 / 2 | -0.032 | -0.174 [-0.217, -0.136] | -0.317 | +0.003 [-0.035, +0.039] | 0.437 | 0.72 | no |
| B_TREND | 3802 | 5.02 | 0.265 [0.251, 0.279] | 2.14 / 2.02 | 8 / 8 | +0.042 | -0.032 [-0.085, +0.026] | -0.106 | +0.052 [+0.003, +0.104] | 0.021 | 0.95 | baseline |
| B_MOM | 10021 | 13.24 | 0.246 [0.238, 0.254] | 2.07 / 2.01 | 8 / 9 | +0.003 | -0.076 [-0.099, -0.050] | -0.154 | +0.007 [-0.017, +0.032] | 0.284 | 0.88 | baseline |
| B_MR | 9112 | 12.04 | 0.366 [0.356, 0.376] | 2.09 / 2.17 | 3 / 3 | -0.018 | -0.152 [-0.183, -0.117] | -0.285 | +0.011 [-0.019, +0.043] | 0.252 | 0.78 | baseline |
| B_PDHL | 243 | 0.32 | 0.424 [0.363, 0.487] | 4.08 / 3.58 | 2 / 2 | -0.113 | -0.164 [-0.301, -0.023] | -0.215 | -0.075 [-0.206, +0.056] | 0.844 | 0.72 | baseline |

### T.1 DEV · 15m family (primary variant FAST, structural target, H = 24, BASE costs)

| Setup | n | /inst-day | hit [95% CI] | MFE / MAE (ATR) | bars (all / to target) | gross R | net R [95% CI] | stress R | edge vs matched random, net R [95% CI] | p | PF net | BH |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TC_PULLBACK | 1304 | 1.72 | 0.403 [0.377, 0.430] | 2.18 / 2.13 | 5 / 4 | +0.000 | -0.043 [-0.111, +0.027] | -0.086 | -0.010 [-0.080, +0.058] | 0.638 | 0.92 | no |
| TC_BREAKOUT | 2529 | 3.35 | 0.350 [0.332, 0.369] | 2.35 / 2.22 | 4 / 3 | +0.008 | -0.043 [-0.113, +0.025] | -0.094 | -0.008 [-0.079, +0.061] | 0.581 | 0.93 | no |
| TC_RETEST | 2263 | 2.99 | 0.254 [0.237, 0.272] | 2.14 / 2.07 | 3 / 3 | -0.018 | -0.099 [-0.183, -0.016] | -0.179 | -0.049 [-0.131, +0.035] | 0.882 | 0.86 | no |
| TC_MOMENTUM | 278 | 0.37 | 0.263 [0.214, 0.317] | 1.68 / 1.42 | 10 / 4 | +0.033 | -0.001 [-0.139, +0.142] | -0.034 | -0.028 [-0.172, +0.124] | 0.634 | 1.00 | no |
| RV_SWEEP | 2922 | 3.87 | 0.156 [0.143, 0.169] | 2.21 / 2.32 | 3 / 5 | -0.038 | -0.125 [-0.203, -0.046] | -0.212 | -0.037 [-0.117, +0.044] | 0.795 | 0.84 | no |
| RV_FAILBO | 2782 | 3.68 | 0.209 [0.194, 0.224] | 2.26 / 2.31 | 5 / 6 | -0.020 | -0.070 [-0.140, +0.000] | -0.121 | -0.004 [-0.081, +0.070] | 0.522 | 0.90 | no |
| RV_EXHAUST | 197 | 0.26 | 0.538 [0.468, 0.606] | 2.74 / 2.31 | 4 / 4 | +0.125 | +0.100 [-0.047, +0.247] | +0.075 | +0.156 [+0.007, +0.302] | 0.022 | 1.24 | no |
| RV_CHOCH | 1943 | 2.57 | 0.408 [0.386, 0.430] | 2.29 / 1.99 | 8 / 4 | +0.008 | -0.016 [-0.059, +0.027] | -0.040 | +0.009 [-0.032, +0.049] | 0.363 | 0.96 | no |
| RV_DIVERG | 733 | 0.97 | 0.337 [0.304, 0.372] | 2.04 / 2.09 | 7 / 4 | -0.054 | -0.081 [-0.150, -0.017] | -0.108 | -0.049 [-0.119, +0.014] | 0.933 | 0.83 | no |
| RG_REJECT | 652 | 0.86 | 0.345 [0.310, 0.382] | 2.47 / 2.38 | 2 / 2 | -0.021 | -0.073 [-0.197, +0.060] | -0.124 | +0.005 [-0.130, +0.142] | 0.483 | 0.88 | no |
| RG_VWAP | 2307 | 3.05 | 0.332 [0.313, 0.351] | 2.17 / 2.11 | 2 / 3 | -0.058 | -0.138 [-0.197, -0.074] | -0.217 | -0.020 [-0.084, +0.048] | 0.701 | 0.80 | no |
| RG_VAROT | 633 | 0.84 | 0.227 [0.197, 0.262] | 2.13 / 1.76 | 13 / 7 | +0.062 | +0.029 [-0.070, +0.139] | -0.005 | +0.067 [-0.045, +0.176] | 0.110 | 1.05 | no |
| RG_FAILEXT | 258 | 0.34 | 0.399 [0.341, 0.460] | 2.56 / 1.90 | 3 / 3 | +0.088 | +0.051 [-0.114, +0.216] | +0.016 | +0.103 [-0.059, +0.272] | 0.119 | 1.09 | no |
| EX_COMPRESS | 991 | 1.31 | 0.403 [0.373, 0.433] | 3.00 / 3.13 | 6 / 6 | -0.022 | -0.066 [-0.149, +0.024] | -0.110 | -0.014 [-0.092, +0.068] | 0.605 | 0.88 | no |
| EX_VOLEXP | 2193 | 2.90 | 0.299 [0.280, 0.319] | 2.84 / 2.82 | 2 / 2 | -0.046 | -0.105 [-0.179, -0.023] | -0.164 | -0.055 [-0.132, +0.032] | 0.908 | 0.85 | no |
| EX_ORB | 674 | 0.89 | 0.427 [0.390, 0.465] | 2.09 / 1.97 | 4 / 4 | +0.021 | +0.000 [-0.074, +0.077] | -0.021 | +0.007 [-0.073, +0.091] | 0.450 | 1.00 | no |
| EX_STRUCT | 1293 | 1.71 | 0.441 [0.414, 0.468] | 2.84 / 2.55 | 4 / 3 | +0.041 | +0.012 [-0.055, +0.082] | -0.018 | +0.039 [-0.026, +0.108] | 0.117 | 1.03 | no |
| LQ_APPROACH | 3729 | 4.93 | 0.586 [0.571, 0.602] | 2.31 / 2.24 | 4 / 3 | -0.017 | -0.050 [-0.071, -0.028] | -0.083 | -0.006 [-0.029, +0.018] | 0.711 | 0.86 | no |
| LQ_POST_CONT | 1930 | 2.55 | 0.452 [0.430, 0.474] | 2.57 / 2.34 | 2 / 2 | -0.031 | -0.108 [-0.160, -0.053] | -0.186 | -0.012 [-0.068, +0.044] | 0.665 | 0.81 | no |
| LQ_POST_REV | 1928 | 2.55 | 0.446 [0.424, 0.468] | 2.37 / 2.55 | 2 / 2 | -0.090 | -0.164 [-0.218, -0.108] | -0.239 | -0.039 [-0.094, +0.018] | 0.915 | 0.72 | no |
| B_TREND | 1185 | 1.57 | 0.257 [0.232, 0.282] | 2.21 / 2.13 | 7 / 7 | +0.023 | -0.012 [-0.088, +0.068] | -0.047 | +0.000 [-0.073, +0.081] | 0.473 | 0.98 | baseline |
| B_MOM | 3391 | 4.49 | 0.257 [0.243, 0.272] | 2.33 / 2.37 | 7 / 8 | -0.000 | -0.040 [-0.081, +0.001] | -0.079 | -0.004 [-0.047, +0.036] | 0.567 | 0.94 | baseline |
| B_MR | 3006 | 3.98 | 0.367 [0.350, 0.384] | 2.33 / 2.37 | 2 / 3 | -0.055 | -0.124 [-0.177, -0.069] | -0.194 | -0.022 [-0.075, +0.032] | 0.800 | 0.80 | baseline |
| B_PDHL | 313 | 0.41 | 0.460 [0.406, 0.515] | 3.43 / 2.97 | 2 / 2 | -0.025 | -0.058 [-0.159, +0.042] | -0.091 | +0.055 [-0.045, +0.158] | 0.147 | 0.89 | baseline |

### T.1 DEV · 1h family (primary variant FAST, structural target, H = 24, BASE costs)

| Setup | n | /inst-day | hit [95% CI] | MFE / MAE (ATR) | bars (all / to target) | gross R | net R [95% CI] | stress R | edge vs matched random, net R [95% CI] | p | PF net | BH |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TC_PULLBACK | 1684 | 0.47 | 0.419 [0.396, 0.443] | 1.95 / 2.07 | 5 / 4 | -0.059 | -0.147 [-0.207, -0.090] | -0.185 | -0.047 [-0.105, +0.013] | 0.936 | 0.73 | no |
| TC_BREAKOUT | 2738 | 0.77 | 0.389 [0.371, 0.407] | 2.21 / 2.06 | 4 / 3 | -0.010 | -0.097 [-0.151, -0.045] | -0.137 | -0.011 [-0.070, +0.041] | 0.676 | 0.83 | no |
| TC_RETEST | 2559 | 0.72 | 0.266 [0.249, 0.283] | 2.01 / 2.13 | 3 / 3 | -0.148 | -0.314 [-0.377, -0.248] | -0.386 | -0.133 [-0.194, -0.069] | 0.999 | 0.61 | no |
| TC_MOMENTUM | 352 | 0.10 | 0.409 [0.359, 0.461] | 2.42 / 2.04 | 5 / 4 | +0.040 | -0.019 [-0.140, +0.095] | -0.055 | +0.080 [-0.035, +0.189] | 0.081 | 0.96 | no |
| RV_SWEEP | 3697 | 1.04 | 0.183 [0.171, 0.196] | 1.99 / 2.01 | 4 / 7 | -0.034 | -0.195 [-0.255, -0.131] | -0.266 | -0.045 [-0.111, +0.025] | 0.903 | 0.76 | no |
| RV_FAILBO | 2706 | 0.76 | 0.190 [0.176, 0.205] | 1.94 / 2.01 | 7 / 9 | +0.005 | -0.090 [-0.155, -0.024] | -0.133 | +0.016 [-0.051, +0.088] | 0.300 | 0.87 | no |
| RV_EXHAUST | 233 | 0.07 | 0.391 [0.330, 0.454] | 1.67 / 1.89 | 6 / 3 | -0.060 | -0.111 [-0.227, +0.008] | -0.134 | -0.042 [-0.167, +0.083] | 0.750 | 0.76 | no |
| RV_CHOCH | 2297 | 0.64 | 0.428 [0.407, 0.448] | 1.99 / 2.05 | 9 / 5 | -0.050 | -0.101 [-0.131, -0.068] | -0.122 | -0.049 [-0.079, -0.013] | 0.998 | 0.75 | no |
| RV_DIVERG | 921 | 0.26 | 0.345 [0.315, 0.377] | 1.80 / 1.89 | 10 / 7 | -0.032 | -0.092 [-0.158, -0.032] | -0.119 | -0.030 [-0.101, +0.038] | 0.830 | 0.80 | no |
| RG_REJECT | 517 | 0.14 | 0.327 [0.288, 0.368] | 1.97 / 1.80 | 5 / 6 | +0.123 | -0.004 [-0.143, +0.122] | -0.059 | +0.178 [+0.037, +0.309] | 0.010 | 0.99 | no |
| RG_VWAP | 2952 | 0.83 | 0.405 [0.388, 0.423] | 1.94 / 2.10 | 2 / 2 | -0.055 | -0.242 [-0.292, -0.193] | -0.329 | -0.015 [-0.067, +0.039] | 0.721 | 0.65 | no |
| RG_VAROT | 2049 | 0.57 | 0.452 [0.430, 0.474] | 1.96 / 1.88 | 6 / 5 | +0.021 | -0.074 [-0.118, -0.030] | -0.114 | +0.016 [-0.030, +0.059] | 0.278 | 0.85 | no |
| RG_FAILEXT | 143 | 0.04 | 0.210 [0.151, 0.284] | 1.68 / 1.80 | 9 / 13 | -0.054 | -0.151 [-0.359, +0.095] | -0.197 | -0.071 [-0.289, +0.189] | 0.721 | 0.77 | no |
| EX_COMPRESS | 1210 | 0.34 | 0.426 [0.398, 0.454] | 2.32 / 1.99 | 7 / 5 | +0.045 | -0.028 [-0.091, +0.036] | -0.059 | +0.031 [-0.038, +0.100] | 0.174 | 0.94 | no |
| EX_VOLEXP | 2752 | 0.77 | 0.316 [0.299, 0.334] | 2.20 / 1.97 | 2 / 2 | -0.009 | -0.117 [-0.175, -0.059] | -0.168 | +0.014 [-0.047, +0.072] | 0.305 | 0.83 | no |
| EX_ORB | 0 | – | – | – | – | – | – | – | – | – | – | n/a |
| EX_STRUCT | 1880 | 0.53 | 0.440 [0.418, 0.462] | 2.20 / 2.11 | 5 / 3 | -0.015 | -0.074 [-0.117, -0.025] | -0.099 | -0.005 [-0.053, +0.044] | 0.577 | 0.84 | no |
| LQ_APPROACH | 4684 | 1.31 | 0.583 [0.569, 0.598] | 2.09 / 1.95 | 4 / 3 | -0.016 | -0.096 [-0.120, -0.073] | -0.129 | -0.014 [-0.038, +0.009] | 0.872 | 0.76 | no |
| LQ_POST_CONT | 2240 | 0.63 | 0.457 [0.437, 0.478] | 2.23 / 1.88 | 1 / 1 | -0.001 | -0.183 [-0.244, -0.122] | -0.261 | +0.045 [-0.017, +0.109] | 0.085 | 0.73 | no |
| LQ_POST_REV | 2178 | 0.61 | 0.445 [0.425, 0.466] | 1.93 / 2.19 | 1 / 2 | -0.100 | -0.253 [-0.302, -0.202] | -0.321 | -0.050 [-0.098, +0.001] | 0.970 | 0.61 | no |
| B_TREND | 1424 | 0.40 | 0.272 [0.250, 0.296] | 2.01 / 1.87 | 10 / 10 | +0.041 | -0.041 [-0.104, +0.029] | -0.076 | +0.050 [-0.018, +0.119] | 0.081 | 0.93 | baseline |
| B_MOM | 3744 | 1.05 | 0.268 [0.254, 0.283] | 2.01 / 1.90 | 9 / 9 | +0.041 | -0.050 [-0.090, -0.015] | -0.088 | +0.017 [-0.025, +0.054] | 0.192 | 0.92 | baseline |
| B_MR | 3643 | 1.02 | 0.385 [0.370, 0.401] | 1.87 / 1.93 | 4 / 4 | -0.025 | -0.153 [-0.200, -0.102] | -0.208 | -0.001 [-0.050, +0.051] | 0.518 | 0.76 | baseline |
| B_PDHL | 2592 | 0.73 | 0.409 [0.390, 0.428] | 1.84 / 1.89 | 5 / 4 | -0.072 | -0.194 [-0.235, -0.154] | -0.244 | -0.032 [-0.071, +0.009] | 0.943 | 0.66 | baseline |

### T.1 TEST · 5m family (primary variant FAST, structural target, H = 24, BASE costs)

| Setup | n | /inst-day | hit [95% CI] | MFE / MAE (ATR) | bars (all / to target) | gross R | net R [95% CI] | stress R | edge vs matched random, net R [95% CI] | p | PF net | decision |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TC_PULLBACK | 1806 | 5.47 | 0.458 [0.436, 0.482] | 2.16 / 1.93 | 5 / 4 | +0.051 | -0.003 [-0.059, +0.047] | -0.057 | +0.057 [-0.001, +0.111] | 0.028 | 0.99 | DROP |
| TC_BREAKOUT | 3271 | 9.91 | 0.343 [0.327, 0.359] | 2.09 / 2.14 | 4 / 3 | -0.032 | -0.101 [-0.152, -0.047] | -0.168 | -0.026 [-0.077, +0.032] | 0.824 | 0.83 | DROP |
| TC_RETEST | 2995 | 9.08 | 0.271 [0.256, 0.288] | 2.01 / 2.03 | 3 / 3 | -0.046 | -0.148 [-0.213, -0.084] | -0.250 | -0.029 [-0.094, +0.043] | 0.803 | 0.80 | DROP |
| TC_MOMENTUM | 234 | 0.71 | 0.312 [0.256, 0.374] | 1.81 / 1.53 | 9 / 4 | -0.016 | -0.050 [-0.184, +0.108] | -0.084 | -0.028 [-0.164, +0.136] | 0.655 | 0.89 | DROP |
| RV_SWEEP | 3930 | 11.91 | 0.166 [0.155, 0.178] | 2.04 / 2.17 | 3 / 7 | -0.029 | -0.138 [-0.207, -0.061] | -0.247 | -0.020 [-0.085, +0.050] | 0.712 | 0.83 | DROP |
| RV_FAILBO | 3516 | 10.65 | 0.198 [0.185, 0.211] | 2.03 / 2.02 | 6 / 8 | -0.039 | -0.103 [-0.166, -0.047] | -0.167 | -0.023 [-0.093, +0.039] | 0.761 | 0.85 | DROP |
| RV_EXHAUST | 190 | 0.58 | 0.500 [0.430, 0.570] | 2.11 / 1.94 | 7 / 6 | +0.103 | +0.075 [-0.076, +0.218] | +0.047 | +0.078 [-0.101, +0.240] | 0.211 | 1.20 | DROP |
| RV_CHOCH | 2577 | 7.81 | 0.440 [0.421, 0.459] | 2.01 / 2.14 | 9 / 4 | -0.047 | -0.077 [-0.103, -0.050] | -0.106 | -0.043 [-0.073, -0.013] | 1.000 | 0.80 | DROP |
| RV_DIVERG | 972 | 2.95 | 0.403 [0.373, 0.434] | 2.01 / 1.94 | 9 / 5 | +0.005 | -0.034 [-0.096, +0.036] | -0.073 | +0.028 [-0.045, +0.100] | 0.243 | 0.92 | DROP |
| RG_REJECT | 752 | 2.28 | 0.277 [0.246, 0.310] | 1.99 / 2.38 | 3 / 3 | -0.152 | -0.233 [-0.359, -0.103] | -0.314 | -0.127 [-0.255, +0.004] | 0.971 | 0.68 | DROP |
| RG_VWAP | 1813 | 5.49 | 0.263 [0.243, 0.283] | 2.00 / 1.98 | 5 / 6 | -0.042 | -0.118 [-0.200, -0.034] | -0.194 | -0.018 [-0.098, +0.068] | 0.666 | 0.82 | DROP |
| RG_VAROT | 302 | 0.92 | 0.132 [0.099, 0.175] | 2.03 / 2.14 | 16 / 6 | -0.081 | -0.117 [-0.247, +0.014] | -0.153 | -0.086 [-0.222, +0.056] | 0.871 | 0.79 | DROP |
| RG_FAILEXT | 267 | 0.81 | 0.333 [0.280, 0.392] | 2.10 / 2.21 | 5 / 5 | -0.052 | -0.108 [-0.237, +0.026] | -0.163 | -0.062 [-0.198, +0.077] | 0.814 | 0.82 | DROP |
| EX_COMPRESS | 1316 | 3.99 | 0.366 [0.340, 0.392] | 2.31 / 2.43 | 8 / 7 | -0.006 | -0.060 [-0.139, +0.021] | -0.113 | -0.005 [-0.079, +0.070] | 0.553 | 0.89 | DROP |
| EX_VOLEXP | 2172 | 6.58 | 0.302 [0.284, 0.322] | 2.47 / 2.47 | 2 / 2 | -0.047 | -0.133 [-0.219, -0.045] | -0.218 | -0.015 [-0.108, +0.081] | 0.593 | 0.81 | DROP |
| EX_ORB | 304 | 0.92 | 0.263 [0.217, 0.315] | 1.96 / 1.79 | 15 / 8 | +0.048 | +0.031 [-0.086, +0.151] | +0.013 | +0.070 [-0.050, +0.190] | 0.128 | 1.07 | DROP |
| EX_STRUCT | 1563 | 4.74 | 0.402 [0.378, 0.426] | 2.22 / 2.40 | 6 / 3 | -0.067 | -0.111 [-0.175, -0.040] | -0.154 | -0.056 [-0.117, +0.011] | 0.953 | 0.77 | DROP |
| LQ_APPROACH | 5451 | 16.52 | 0.607 [0.594, 0.620] | 2.14 / 2.09 | 4 / 3 | -0.015 | -0.057 [-0.073, -0.041] | -0.100 | -0.009 [-0.026, +0.008] | 0.849 | 0.85 | DROP |
| LQ_POST_CONT | 2634 | 7.98 | 0.472 [0.453, 0.491] | 2.24 / 2.16 | 2 / 2 | +0.037 | -0.066 [-0.132, -0.002] | -0.169 | +0.059 [-0.004, +0.119] | 0.036 | 0.89 | DROP |
| LQ_POST_REV | 2588 | 7.84 | 0.455 [0.436, 0.474] | 2.16 / 2.23 | 2 / 2 | -0.086 | -0.182 [-0.236, -0.127] | -0.277 | -0.058 [-0.110, -0.003] | 0.980 | 0.70 | DROP |
| B_TREND | 1589 | 4.82 | 0.253 [0.232, 0.275] | 2.09 / 2.07 | 8 / 8 | +0.009 | -0.040 [-0.103, +0.037] | -0.090 | +0.026 [-0.036, +0.099] | 0.202 | 0.93 | baseline |
| B_MOM | 4147 | 12.57 | 0.249 [0.236, 0.262] | 2.06 / 2.04 | 8 / 9 | -0.020 | -0.071 [-0.112, -0.028] | -0.122 | -0.007 [-0.047, +0.036] | 0.625 | 0.89 | baseline |
| B_MR | 3888 | 11.78 | 0.368 [0.353, 0.383] | 2.08 / 2.07 | 3 / 3 | -0.040 | -0.128 [-0.168, -0.087] | -0.215 | -0.018 [-0.064, +0.024] | 0.793 | 0.80 | baseline |
| B_PDHL | 94 | 0.28 | 0.383 [0.291, 0.484] | 3.11 / 3.45 | 2 / 3 | -0.191 | -0.230 [-0.402, -0.026] | -0.269 | -0.134 [-0.318, +0.092] | 0.884 | 0.62 | baseline |

### T.1 TEST · 15m family (primary variant FAST, structural target, H = 24, BASE costs)

| Setup | n | /inst-day | hit [95% CI] | MFE / MAE (ATR) | bars (all / to target) | gross R | net R [95% CI] | stress R | edge vs matched random, net R [95% CI] | p | PF net | decision |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TC_PULLBACK | 552 | 1.67 | 0.433 [0.392, 0.475] | 2.07 / 2.09 | 6 / 4 | +0.051 | +0.023 [-0.128, +0.154] | -0.005 | +0.029 [-0.102, +0.150] | 0.327 | 1.05 | DROP |
| TC_BREAKOUT | 1112 | 3.36 | 0.344 [0.316, 0.372] | 2.17 / 2.15 | 4 / 3 | -0.054 | -0.089 [-0.179, +0.001] | -0.124 | -0.071 [-0.162, +0.019] | 0.930 | 0.85 | DROP |
| TC_RETEST | 1023 | 3.09 | 0.273 [0.246, 0.301] | 2.12 / 2.09 | 3 / 2 | -0.058 | -0.111 [-0.201, -0.016] | -0.163 | -0.037 [-0.125, +0.058] | 0.778 | 0.84 | DROP |
| TC_MOMENTUM | 130 | 0.39 | 0.338 [0.263, 0.423] | 1.56 / 1.20 | 6 / 4 | +0.151 | +0.120 [-0.056, +0.344] | +0.089 | +0.155 [-0.019, +0.343] | 0.038 | 1.28 | DROP |
| RV_SWEEP | 1319 | 3.98 | 0.168 [0.149, 0.189] | 2.01 / 2.20 | 3 / 6 | -0.064 | -0.124 [-0.219, -0.030] | -0.184 | -0.063 [-0.170, +0.042] | 0.878 | 0.84 | DROP |
| RV_FAILBO | 1208 | 3.65 | 0.201 [0.180, 0.225] | 2.02 / 2.22 | 6 / 7 | -0.108 | -0.145 [-0.225, -0.065] | -0.181 | -0.126 [-0.227, -0.025] | 0.996 | 0.79 | DROP |
| RV_EXHAUST | 76 | 0.23 | 0.395 [0.292, 0.507] | 1.52 / 2.36 | 5 / 4 | -0.091 | -0.103 [-0.335, +0.135] | -0.114 | -0.051 [-0.311, +0.212] | 0.660 | 0.79 | DROP |
| RV_CHOCH | 817 | 2.47 | 0.435 [0.401, 0.469] | 2.14 / 2.14 | 8 / 3 | -0.006 | -0.023 [-0.077, +0.035] | -0.039 | -0.022 [-0.081, +0.042] | 0.759 | 0.94 | DROP |
| RV_DIVERG | 305 | 0.92 | 0.334 [0.284, 0.389] | 2.11 / 2.01 | 7 / 4 | -0.076 | -0.097 [-0.228, +0.022] | -0.118 | -0.071 [-0.202, +0.043] | 0.898 | 0.79 | DROP |
| RG_REJECT | 284 | 0.86 | 0.324 [0.272, 0.380] | 2.07 / 2.32 | 2 / 2 | -0.043 | -0.085 [-0.257, +0.114] | -0.127 | -0.002 [-0.177, +0.195] | 0.483 | 0.86 | DROP |
| RG_VWAP | 912 | 2.76 | 0.325 [0.295, 0.356] | 2.02 / 2.17 | 3 / 3 | -0.125 | -0.177 [-0.269, -0.073] | -0.229 | -0.098 [-0.194, +0.010] | 0.966 | 0.74 | DROP |
| RG_VAROT | 254 | 0.77 | 0.256 [0.206, 0.313] | 1.98 / 1.80 | 11 / 6 | +0.027 | +0.004 [-0.146, +0.150] | -0.018 | +0.017 [-0.159, +0.182] | 0.457 | 1.01 | DROP |
| RG_FAILEXT | 112 | 0.34 | 0.304 [0.226, 0.394] | 2.31 / 1.50 | 5 / 4 | -0.024 | -0.055 [-0.312, +0.228] | -0.086 | -0.034 [-0.258, +0.220] | 0.585 | 0.91 | DROP |
| EX_COMPRESS | 493 | 1.49 | 0.383 [0.342, 0.427] | 2.64 / 2.88 | 6 / 5 | -0.090 | -0.118 [-0.212, -0.013] | -0.146 | -0.086 [-0.184, +0.028] | 0.936 | 0.79 | DROP |
| EX_VOLEXP | 884 | 2.67 | 0.313 [0.284, 0.345] | 2.72 / 2.49 | 2 / 2 | +0.074 | +0.034 [-0.083, +0.161] | -0.006 | +0.091 [-0.023, +0.218] | 0.079 | 1.05 | DROP |
| EX_ORB | 272 | 0.82 | 0.397 [0.341, 0.456] | 1.95 / 1.97 | 6 / 4 | +0.033 | +0.018 [-0.123, +0.165] | +0.002 | +0.061 [-0.085, +0.218] | 0.237 | 1.04 | DROP |
| EX_STRUCT | 565 | 1.71 | 0.451 [0.411, 0.493] | 2.77 / 2.51 | 4 / 2 | +0.029 | +0.009 [-0.064, +0.091] | -0.010 | +0.004 [-0.070, +0.083] | 0.438 | 1.02 | DROP |
| LQ_APPROACH | 1668 | 5.04 | 0.606 [0.582, 0.629] | 2.31 / 2.13 | 4 / 3 | +0.004 | -0.019 [-0.057, +0.020] | -0.042 | +0.011 [-0.029, +0.053] | 0.278 | 0.95 | DROP |
| LQ_POST_CONT | 850 | 2.57 | 0.449 [0.416, 0.483] | 2.26 / 2.11 | 2 / 2 | -0.019 | -0.075 [-0.173, +0.016] | -0.131 | -0.019 [-0.119, +0.072] | 0.671 | 0.87 | DROP |
| LQ_POST_REV | 834 | 2.52 | 0.460 [0.427, 0.494] | 2.10 / 2.26 | 2 / 2 | -0.105 | -0.152 [-0.231, -0.073] | -0.198 | -0.094 [-0.171, -0.021] | 0.995 | 0.73 | DROP |
| B_TREND | 550 | 1.66 | 0.222 [0.189, 0.258] | 1.91 / 2.17 | 7 / 7 | -0.077 | -0.101 [-0.209, +0.023] | -0.124 | -0.098 [-0.194, +0.019] | 0.947 | 0.84 | baseline |
| B_MOM | 1377 | 4.16 | 0.262 [0.240, 0.286] | 2.28 / 2.21 | 8 / 8 | -0.003 | -0.030 [-0.092, +0.027] | -0.057 | -0.035 [-0.104, +0.032] | 0.845 | 0.95 | baseline |
| B_MR | 1293 | 3.91 | 0.374 [0.348, 0.400] | 2.18 / 2.18 | 3 / 3 | -0.053 | -0.098 [-0.184, -0.016] | -0.143 | -0.024 [-0.123, +0.066] | 0.696 | 0.84 | baseline |
| B_PDHL | 135 | 0.41 | 0.385 [0.307, 0.469] | 3.10 / 3.17 | 2 / 1 | -0.197 | -0.224 [-0.395, -0.072] | -0.250 | -0.131 [-0.306, +0.022] | 0.950 | 0.63 | baseline |

### T.1 TEST · 1h family (primary variant FAST, structural target, H = 24, BASE costs)

| Setup | n | /inst-day | hit [95% CI] | MFE / MAE (ATR) | bars (all / to target) | gross R | net R [95% CI] | stress R | edge vs matched random, net R [95% CI] | p | PF net | decision |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TC_PULLBACK | 679 | 0.44 | 0.421 [0.385, 0.459] | 2.01 / 2.37 | 4 / 3 | -0.046 | -0.176 [-0.273, -0.076] | -0.229 | -0.043 [-0.148, +0.058] | 0.792 | 0.70 | DROP |
| TC_BREAKOUT | 1107 | 0.72 | 0.387 [0.358, 0.416] | 2.17 / 2.34 | 4 / 3 | -0.036 | -0.145 [-0.226, -0.052] | -0.190 | -0.053 [-0.141, +0.042] | 0.859 | 0.76 | DROP |
| TC_RETEST | 1052 | 0.69 | 0.285 [0.259, 0.313] | 1.99 / 2.30 | 3 / 3 | -0.106 | -0.322 [-0.428, -0.223] | -0.408 | -0.119 [-0.224, -0.012] | 0.986 | 0.60 | INVERSE_CONTEXT |
| TC_MOMENTUM | 186 | 0.12 | 0.317 [0.255, 0.387] | 2.18 / 2.05 | 6 / 4 | -0.021 | -0.118 [-0.282, +0.070] | -0.163 | -0.032 [-0.215, +0.172] | 0.604 | 0.79 | DROP |
| RV_SWEEP | 1690 | 1.10 | 0.175 [0.157, 0.193] | 2.17 / 2.14 | 4 / 6 | -0.070 | -0.273 [-0.362, -0.177] | -0.354 | -0.051 [-0.156, +0.053] | 0.847 | 0.68 | DROP |
| RV_FAILBO | 1153 | 0.75 | 0.237 [0.213, 0.262] | 2.16 / 1.82 | 7 / 7 | +0.024 | -0.085 [-0.162, +0.002] | -0.129 | +0.051 [-0.028, +0.137] | 0.116 | 0.87 | DROP |
| RV_EXHAUST | 127 | 0.08 | 0.409 [0.328, 0.496] | 1.81 / 1.89 | 9 / 6 | -0.078 | -0.153 [-0.325, +0.026] | -0.183 | -0.064 [-0.252, +0.134] | 0.718 | 0.71 | DROP |
| RV_CHOCH | 989 | 0.65 | 0.453 [0.422, 0.484] | 2.29 / 2.12 | 8 / 4 | -0.006 | -0.076 [-0.130, -0.023] | -0.103 | +0.005 [-0.052, +0.058] | 0.399 | 0.81 | DROP |
| RV_DIVERG | 393 | 0.26 | 0.361 [0.315, 0.410] | 1.92 / 1.97 | 10 / 6 | -0.085 | -0.156 [-0.237, -0.068] | -0.184 | -0.065 [-0.151, +0.028] | 0.935 | 0.68 | DROP |
| RG_REJECT | 271 | 0.18 | 0.339 [0.286, 0.398] | 2.39 / 1.97 | 4 / 4 | -0.012 | -0.141 [-0.299, +0.024] | -0.193 | +0.010 [-0.160, +0.185] | 0.456 | 0.79 | DROP |
| RG_VWAP | 1380 | 0.90 | 0.415 [0.389, 0.441] | 2.12 / 2.13 | 2 / 2 | -0.040 | -0.282 [-0.355, -0.204] | -0.382 | +0.009 [-0.067, +0.092] | 0.405 | 0.60 | DROP |
| RG_VAROT | 883 | 0.58 | 0.442 [0.409, 0.475] | 2.03 / 2.07 | 5 / 4 | -0.024 | -0.137 [-0.215, -0.066] | -0.183 | -0.020 [-0.100, +0.056] | 0.698 | 0.73 | DROP |
| RG_FAILEXT | 74 | 0.05 | 0.311 [0.217, 0.423] | 2.31 / 2.01 | 6 / 6 | +0.069 | -0.010 [-0.320, +0.309] | -0.045 | +0.172 [-0.161, +0.518] | 0.178 | 0.98 | DROP |
| EX_COMPRESS | 468 | 0.31 | 0.406 [0.362, 0.451] | 2.37 / 2.70 | 5 / 4 | -0.014 | -0.127 [-0.233, -0.025] | -0.171 | +0.007 [-0.096, +0.111] | 0.463 | 0.78 | DROP |
| EX_VOLEXP | 1392 | 0.91 | 0.316 [0.292, 0.341] | 2.31 / 2.17 | 2 / 2 | -0.050 | -0.218 [-0.302, -0.132] | -0.286 | -0.027 [-0.112, +0.060] | 0.744 | 0.71 | DROP |
| EX_ORB | 0 | – | – | – | – | – | – | – | – | – | – | n/a |
| EX_STRUCT | 877 | 0.57 | 0.426 [0.394, 0.459] | 2.20 / 2.39 | 5 / 3 | -0.065 | -0.149 [-0.208, -0.081] | -0.182 | -0.059 [-0.122, +0.012] | 0.945 | 0.71 | DROP |
| LQ_APPROACH | 2036 | 1.33 | 0.597 [0.576, 0.618] | 2.18 / 2.25 | 4 / 3 | -0.027 | -0.134 [-0.170, -0.100] | -0.176 | -0.011 [-0.047, +0.022] | 0.729 | 0.68 | DROP |
| LQ_POST_CONT | 1013 | 0.66 | 0.419 [0.389, 0.449] | 2.14 / 2.25 | 1 / 1 | -0.054 | -0.339 [-0.438, -0.233] | -0.451 | -0.041 [-0.130, +0.061] | 0.785 | 0.57 | DROP |
| LQ_POST_REV | 977 | 0.64 | 0.480 [0.449, 0.511] | 2.23 / 2.16 | 1 / 2 | -0.053 | -0.257 [-0.329, -0.182] | -0.339 | -0.015 [-0.095, +0.062] | 0.641 | 0.59 | DROP |
| B_TREND | 672 | 0.44 | 0.249 [0.217, 0.283] | 2.05 / 2.17 | 8 / 8 | -0.070 | -0.182 [-0.290, -0.088] | -0.227 | -0.065 [-0.176, +0.042] | 0.888 | 0.74 | baseline |
| B_MOM | 1772 | 1.16 | 0.264 [0.244, 0.285] | 2.11 / 2.22 | 8 / 8 | -0.024 | -0.154 [-0.205, -0.103] | -0.204 | -0.029 [-0.080, +0.025] | 0.854 | 0.78 | baseline |
| B_MR | 1598 | 1.04 | 0.384 [0.361, 0.408] | 2.11 / 1.98 | 3 / 4 | -0.034 | -0.192 [-0.260, -0.127] | -0.255 | +0.001 [-0.071, +0.067] | 0.489 | 0.71 | baseline |
| B_PDHL | 1141 | 0.74 | 0.414 [0.385, 0.442] | 1.86 / 1.89 | 5 / 4 | -0.051 | -0.213 [-0.271, -0.157] | -0.276 | -0.012 [-0.068, +0.041] | 0.670 | 0.63 | baseline |

### T.2 DEV · net R per trade by instrument, 5m (n); * = CI excludes 0 (only marked when n >= 30)

| Setup | NQL_5m | ES_5m | NQ_5m | YM_5m | RTY_5m | CL_5m |
|---|---|---|---|---|---|---|
| TC_PULLBACK | -0.11* (3037) | -0.14 (244) | -0.05 (241) | -0.09 (229) | -0.00 (253) | -0.00 (233) |
| TC_BREAKOUT | -0.11* (5608) | -0.15 (453) | -0.08 (449) | +0.06 (451) | -0.12 (467) | -0.19* (410) |
| TC_RETEST | -0.16* (4902) | -0.19* (374) | -0.14 (391) | -0.10 (382) | -0.15 (383) | -0.27* (313) |
| TC_MOMENTUM | -0.09 (452) | -0.05 (40) | -0.06 (39) | +0.14 (54) | -0.12 (47) | -0.31 (36) |
| RV_SWEEP | -0.18* (6491) | -0.26* (511) | -0.17* (533) | -0.32* (489) | -0.36* (477) | -0.24* (473) |
| RV_FAILBO | -0.11* (5978) | -0.14 (452) | -0.27* (485) | -0.08 (500) | -0.11 (509) | -0.19* (428) |
| RV_EXHAUST | -0.13* (359) | -0.09 (28) | +0.23 (20) | -0.05 (47) | -0.20 (34) | +0.12 (26) |
| RV_CHOCH | -0.05* (4175) | -0.07 (310) | -0.01 (334) | -0.01 (304) | -0.01 (324) | -0.12* (259) |
| RV_DIVERG | -0.07* (1606) | +0.03 (149) | +0.05 (140) | -0.11 (126) | -0.16* (125) | -0.15 (113) |
| RG_REJECT | -0.09* (1453) | -0.29* (126) | -0.15 (120) | -0.05 (108) | -0.14 (115) | -0.21 (81) |
| RG_VWAP | -0.14* (3377) | +0.03 (228) | -0.10 (233) | -0.03 (264) | -0.38* (236) | -0.50* (203) |
| RG_VAROT | +0.01 (504) | -0.14 (48) | +0.30 (45) | +0.04 (44) | -0.12 (45) | -0.02 (43) |
| RG_FAILEXT | -0.04 (487) | -0.03 (31) | +0.11 (51) | +0.16 (47) | -0.10 (50) | -0.03 (32) |
| EX_COMPRESS | -0.09* (2216) | +0.06 (168) | +0.19 (169) | -0.02 (160) | -0.13 (184) | -0.14 (138) |
| EX_VOLEXP | -0.14* (3716) | -0.18 (268) | -0.17* (257) | -0.10 (286) | -0.28* (290) | -0.44* (273) |
| EX_ORB | -0.02 (551) | +0.21 (44) | +0.08 (43) | -0.01 (40) | +0.25 (38) | -0.09 (47) |
| EX_STRUCT | -0.06* (2811) | -0.13 (197) | -0.07 (195) | -0.00 (201) | -0.01 (219) | -0.13* (218) |
| LQ_APPROACH | -0.09* (9208) | -0.06* (702) | -0.04 (731) | -0.08* (718) | -0.13* (706) | -0.14* (714) |
| LQ_POST_CONT | -0.16* (4485) | -0.26* (345) | +0.03 (366) | -0.20* (368) | -0.35* (363) | -0.36* (324) |
| LQ_POST_REV | -0.15* (4417) | -0.31* (348) | -0.04 (360) | -0.21* (358) | -0.31* (359) | -0.30* (321) |
| B_TREND | -0.05 (2758) | -0.02 (230) | +0.05 (203) | +0.13 (199) | +0.06 (196) | -0.19 (216) |
| B_MOM | -0.08* (7298) | -0.02 (532) | -0.05 (528) | +0.02 (548) | -0.03 (561) | -0.25* (554) |
| B_MR | -0.14* (6572) | -0.22* (515) | -0.05 (506) | -0.14 (498) | -0.23* (513) | -0.29* (508) |
| B_PDHL | -0.06 (172) | -0.60 (13) | -0.78 (17) | -0.08 (16) | -0.39 (14) | -0.23 (11) |

### T.2 DEV · net R per trade by instrument, 15m (n); * = CI excludes 0 (only marked when n >= 30)

| Setup | NQL_15m | ES_15m | NQ_15m | YM_15m | RTY_15m | CL_15m |
|---|---|---|---|---|---|---|
| TC_PULLBACK | -0.04 (950) | +0.01 (71) | -0.05 (80) | -0.04 (69) | -0.09 (63) | -0.12 (71) |
| TC_BREAKOUT | -0.01 (1847) | -0.10 (144) | -0.12 (140) | -0.12 (139) | -0.13 (132) | -0.17 (127) |
| TC_RETEST | -0.10 (1646) | -0.23 (130) | -0.17 (127) | -0.13 (123) | +0.07 (125) | -0.00 (112) |
| TC_MOMENTUM | +0.07 (206) | -0.50 (14) | -0.28 (13) | +0.02 (15) | +0.01 (16) | -0.25 (14) |
| RV_SWEEP | -0.16* (2128) | -0.18 (158) | +0.03 (152) | -0.00 (163) | -0.02 (162) | -0.02 (159) |
| RV_FAILBO | -0.09* (2035) | -0.02 (155) | +0.07 (147) | +0.10 (156) | -0.09 (148) | -0.08 (141) |
| RV_EXHAUST | +0.12 (142) | +0.00 (11) | +0.27 (12) | +0.15 (9) | +0.19 (12) | -0.34 (11) |
| RV_CHOCH | -0.04 (1421) | +0.09 (104) | +0.10 (120) | +0.02 (104) | +0.08 (101) | -0.10 (93) |
| RV_DIVERG | -0.06 (536) | +0.02 (39) | -0.13 (47) | -0.24* (46) | -0.15 (35) | -0.18 (30) |
| RG_REJECT | -0.08 (511) | +0.53 (30) | -0.07 (34) | -0.34 (34) | -0.41 (25) | +0.09 (18) |
| RG_VWAP | -0.11* (1731) | -0.10 (112) | -0.10 (126) | -0.16 (125) | -0.33* (114) | -0.46* (99) |
| RG_VAROT | +0.01 (443) | +0.13 (43) | +0.05 (36) | +0.06 (37) | -0.02 (37) | +0.16 (37) |
| RG_FAILEXT | +0.15* (195) | -0.47 (13) | -0.44 (20) | +0.32 (12) | -0.91 (10) | +0.45 (8) |
| EX_COMPRESS | -0.07 (773) | -0.14 (45) | -0.13 (48) | -0.03 (46) | -0.01 (35) | +0.09 (44) |
| EX_VOLEXP | -0.07 (1621) | -0.34* (116) | -0.04 (104) | -0.11 (125) | -0.14 (119) | -0.38* (108) |
| EX_ORB | -0.04 (495) | +0.31* (36) | +0.23* (36) | +0.04 (38) | +0.17 (35) | -0.18 (34) |
| EX_STRUCT | +0.01 (950) | +0.15 (66) | +0.24 (74) | -0.07 (61) | -0.03 (68) | -0.16 (74) |
| LQ_APPROACH | -0.05* (2732) | -0.06 (211) | -0.02 (190) | -0.04 (186) | -0.11* (186) | -0.04 (224) |
| LQ_POST_CONT | -0.11* (1427) | -0.09 (108) | -0.09 (101) | +0.09 (90) | -0.11 (95) | -0.32* (109) |
| LQ_POST_REV | -0.14* (1419) | -0.21* (112) | -0.04 (103) | -0.29* (93) | -0.22* (93) | -0.36* (108) |
| B_TREND | -0.05 (853) | +0.05 (63) | +0.07 (67) | +0.21 (67) | +0.26* (67) | -0.20 (68) |
| B_MOM | -0.06* (2521) | -0.02 (179) | +0.08 (164) | +0.03 (182) | +0.08 (174) | -0.14 (171) |
| B_MR | -0.08* (2181) | -0.27* (174) | -0.05 (163) | -0.33* (168) | -0.33* (159) | -0.21* (161) |
| B_PDHL | -0.08 (220) | -0.11 (19) | +0.04 (22) | +0.00 (15) | +0.04 (20) | -0.00 (17) |

### T.2 DEV · net R per trade by instrument, 1h (n); * = CI excludes 0 (only marked when n >= 30)

| Setup | NQL_1h | ES_1h | YM_1h | RTY_1h | CL_1h | BTC_1h |
|---|---|---|---|---|---|---|
| TC_PULLBACK | -0.11 (237) | -0.29* (81) | +0.02 (53) | +0.02 (56) | -0.20 (50) | -0.16* (1207) |
| TC_BREAKOUT | +0.12 (463) | +0.03 (149) | +0.00 (138) | +0.04 (131) | -0.30* (94) | -0.17* (1763) |
| TC_RETEST | -0.07 (391) | -0.13 (138) | -0.19 (110) | -0.24 (121) | -0.21 (79) | -0.40* (1720) |
| TC_MOMENTUM | +0.05 (107) | -0.09 (29) | -0.04 (30) | -0.26 (31) | -0.19 (10) | +0.01 (145) |
| RV_SWEEP | -0.10 (581) | -0.33* (196) | -0.19 (173) | -0.24 (174) | -0.12 (120) | -0.21* (2453) |
| RV_FAILBO | +0.04 (501) | -0.21 (158) | +0.01 (138) | -0.02 (139) | -0.17 (101) | -0.13* (1669) |
| RV_EXHAUST | +0.19* (49) | -0.15 (9) | +0.14 (13) | +0.01 (12) | +0.04 (6) | -0.25* (144) |
| RV_CHOCH | -0.09* (373) | -0.06 (98) | +0.06 (99) | +0.02 (105) | -0.08 (74) | -0.13* (1548) |
| RV_DIVERG | -0.05 (151) | -0.00 (47) | -0.11 (38) | -0.06 (43) | -0.08 (35) | -0.11* (607) |
| RG_REJECT | +0.13 (89) | +0.13 (25) | -0.59 (20) | +0.68 (16) | -0.15 (17) | -0.04 (350) |
| RG_VWAP | -0.04 (505) | -0.24* (157) | -0.23* (169) | -0.26* (153) | -0.51* (100) | -0.28* (1868) |
| RG_VAROT | +0.04 (304) | -0.09 (106) | -0.07 (86) | -0.09 (114) | +0.01 (75) | -0.10* (1364) |
| RG_FAILEXT | -0.09 (34) | +0.21 (5) | -0.25 (4) | +0.44 (7) | -0.64 (8) | -0.19 (85) |
| EX_COMPRESS | +0.02 (239) | -0.25* (42) | +0.22 (48) | -0.09 (47) | +0.06 (27) | -0.05 (807) |
| EX_VOLEXP | -0.15* (592) | -0.14 (165) | +0.13 (166) | +0.10 (170) | -0.08 (100) | -0.15* (1559) |
| EX_ORB | – | – | – | – | – | – |
| EX_STRUCT | -0.02 (280) | -0.03 (84) | -0.03 (85) | -0.07 (80) | -0.13 (63) | -0.09* (1288) |
| LQ_APPROACH | -0.01 (623) | -0.02 (198) | +0.03 (177) | -0.11* (180) | -0.01 (154) | -0.13* (3352) |
| LQ_POST_CONT | -0.05 (366) | +0.16 (116) | +0.08 (100) | -0.01 (105) | -0.25 (81) | -0.27* (1472) |
| LQ_POST_REV | -0.00 (362) | -0.01 (113) | -0.20 (91) | -0.14 (102) | -0.10 (83) | -0.36* (1427) |
| B_TREND | +0.07 (207) | -0.01 (61) | -0.03 (68) | -0.09 (91) | -0.29 (50) | -0.05 (947) |
| B_MOM | +0.02 (478) | +0.01 (144) | -0.00 (156) | +0.19* (181) | -0.10 (111) | -0.08* (2674) |
| B_MR | -0.03 (560) | -0.01 (172) | -0.01 (164) | -0.10 (174) | +0.08 (116) | -0.22* (2457) |
| B_PDHL | -0.15* (280) | -0.01 (98) | -0.22 (89) | -0.04 (96) | -0.00 (58) | -0.22* (1971) |

### T.2 TEST · net R per trade by instrument, 5m (n); * = CI excludes 0 (only marked when n >= 30)

| Setup | NQL_5m | ES_5m | NQ_5m | YM_5m | RTY_5m | CL_5m |
|---|---|---|---|---|---|---|
| TC_PULLBACK | -0.00 (1295) | -0.02 (101) | +0.00 (108) | -0.18 (93) | +0.06 (102) | +0.12 (107) |
| TC_BREAKOUT | -0.10* (2348) | -0.03 (186) | +0.05 (200) | -0.07 (175) | -0.25* (189) | -0.28* (173) |
| TC_RETEST | -0.13* (2171) | -0.28* (177) | -0.03 (164) | -0.03 (166) | -0.26* (156) | -0.40* (161) |
| TC_MOMENTUM | -0.03 (170) | -0.14 (15) | -0.10 (14) | +0.01 (13) | +0.04 (14) | -0.54 (8) |
| RV_SWEEP | -0.09* (2851) | -0.36 (216) | -0.38* (236) | -0.05 (225) | -0.31* (220) | -0.29* (182) |
| RV_FAILBO | -0.12* (2539) | -0.07 (189) | -0.09 (217) | -0.02 (186) | -0.20* (190) | +0.03 (195) |
| RV_EXHAUST | +0.05 (146) | +0.33 (6) | +0.11 (8) | +0.54 (10) | +0.05 (10) | -0.23 (10) |
| RV_CHOCH | -0.08* (1884) | -0.08* (135) | -0.07 (148) | -0.05 (148) | -0.06 (135) | -0.06 (127) |
| RV_DIVERG | -0.04 (707) | -0.00 (52) | -0.00 (56) | -0.04 (49) | +0.02 (56) | -0.01 (52) |
| RG_REJECT | -0.20* (574) | -0.30 (37) | -0.77* (36) | -0.38 (43) | -0.05 (38) | -0.21 (24) |
| RG_VWAP | -0.13* (1338) | -0.08 (99) | -0.16 (97) | -0.16 (104) | -0.27* (93) | +0.29 (82) |
| RG_VAROT | -0.08 (231) | -0.42 (15) | -0.31 (16) | -0.10 (12) | -0.14 (18) | -0.29 (10) |
| RG_FAILEXT | -0.12 (206) | -0.53 (8) | +0.10 (18) | -0.08 (9) | +0.13 (19) | -0.60 (7) |
| EX_COMPRESS | -0.04 (968) | +0.08 (72) | -0.16 (79) | -0.12 (69) | -0.17 (74) | -0.15 (54) |
| EX_VOLEXP | -0.09* (1546) | -0.42* (116) | -0.19 (120) | -0.24* (143) | -0.28 (132) | -0.08 (115) |
| EX_ORB | +0.04 (218) | -0.01 (17) | -0.12 (19) | -0.15 (15) | -0.05 (17) | +0.29 (18) |
| EX_STRUCT | -0.09* (1101) | -0.25* (93) | -0.08 (89) | -0.25 (102) | -0.18 (94) | -0.06 (84) |
| LQ_APPROACH | -0.06* (3985) | -0.07 (290) | -0.10* (286) | -0.07* (295) | -0.07 (305) | +0.00 (290) |
| LQ_POST_CONT | -0.09* (1927) | +0.00 (131) | +0.18 (143) | -0.29* (145) | +0.02 (156) | +0.02 (132) |
| LQ_POST_REV | -0.14* (1900) | -0.45* (128) | -0.28* (139) | -0.21* (139) | -0.19* (151) | -0.33* (131) |
| B_TREND | +0.01 (1133) | -0.14 (86) | -0.06 (93) | -0.13* (98) | -0.26* (95) | -0.21 (84) |
| B_MOM | -0.06* (3008) | -0.15* (224) | -0.07 (229) | -0.12 (238) | -0.15 (240) | -0.02 (208) |
| B_MR | -0.13* (2815) | -0.27* (217) | -0.12 (221) | -0.01 (214) | -0.22* (216) | -0.00 (205) |
| B_PDHL | -0.28* (69) | -0.10 (6) | +0.59 (5) | -1.11 (4) | +0.12 (6) | -0.16 (4) |

### T.2 TEST · net R per trade by instrument, 15m (n); * = CI excludes 0 (only marked when n >= 30)

| Setup | NQL_15m | ES_15m | NQ_15m | YM_15m | RTY_15m | CL_15m |
|---|---|---|---|---|---|---|
| TC_PULLBACK | +0.00 (382) | +0.19 (35) | +0.27 (35) | -0.11 (30) | +0.11 (34) | -0.15 (36) |
| TC_BREAKOUT | -0.10* (811) | +0.03 (61) | -0.02 (67) | -0.24 (55) | -0.01 (62) | -0.13 (56) |
| TC_RETEST | -0.10 (767) | -0.08 (47) | -0.14 (59) | -0.15 (50) | -0.10 (53) | -0.20 (47) |
| TC_MOMENTUM | +0.22 (86) | -0.02 (10) | +0.35 (9) | -0.57 (9) | -0.27 (11) | +0.44 (5) |
| RV_SWEEP | -0.13* (958) | -0.49* (80) | +0.02 (66) | +0.17 (79) | -0.03 (76) | -0.16 (60) |
| RV_FAILBO | -0.16* (910) | -0.23 (58) | -0.02 (60) | +0.04 (55) | -0.09 (64) | -0.15 (61) |
| RV_EXHAUST | -0.08 (66) | -0.60 (2) | -0.61 (2) | -0.30 (1) | +0.11 (2) | -0.00 (3) |
| RV_CHOCH | -0.01 (616) | -0.06 (38) | +0.07 (36) | -0.06 (52) | -0.07 (39) | -0.11 (36) |
| RV_DIVERG | -0.10 (217) | -0.07 (23) | +0.15 (20) | -0.16 (20) | -0.23 (11) | -0.22 (14) |
| RG_REJECT | -0.03 (210) | -0.16 (14) | -0.22 (15) | -0.22 (27) | -0.09 (10) | -0.67 (8) |
| RG_VWAP | -0.14* (685) | -0.37* (52) | -0.37* (47) | -0.22 (51) | -0.26* (44) | -0.15 (33) |
| RG_VAROT | +0.02 (191) | +0.12 (16) | -0.15 (16) | -0.14 (8) | -0.20 (13) | +0.10 (10) |
| RG_FAILEXT | +0.13 (79) | -0.75 (5) | -0.69 (5) | -0.48 (12) | -0.81 (5) | +0.11 (6) |
| EX_COMPRESS | -0.09 (350) | -0.45* (30) | -0.15 (32) | -0.14 (26) | -0.20 (31) | +0.09 (24) |
| EX_VOLEXP | +0.05 (634) | -0.13 (51) | +0.06 (55) | -0.05 (52) | -0.07 (51) | +0.25 (41) |
| EX_ORB | +0.01 (201) | +0.11 (13) | -0.04 (16) | -0.43 (12) | +0.07 (15) | +0.38 (15) |
| EX_STRUCT | +0.03 (406) | +0.00 (27) | +0.06 (42) | -0.23* (31) | -0.04 (30) | -0.03 (29) |
| LQ_APPROACH | -0.01 (1195) | -0.09 (93) | +0.03 (90) | -0.00 (93) | -0.03 (98) | -0.15* (99) |
| LQ_POST_CONT | -0.11* (634) | +0.18 (45) | +0.24 (35) | -0.17 (45) | -0.00 (48) | -0.01 (43) |
| LQ_POST_REV | -0.19* (628) | +0.11 (38) | -0.45* (37) | +0.10 (43) | -0.04 (46) | +0.05 (42) |
| B_TREND | -0.05 (403) | -0.34 (29) | -0.37 (24) | -0.24 (32) | -0.04 (25) | -0.24 (37) |
| B_MOM | -0.03 (1015) | -0.15 (66) | +0.16 (67) | -0.04 (73) | +0.01 (81) | -0.12 (75) |
| B_MR | -0.11* (940) | +0.03 (77) | -0.17* (71) | +0.08 (69) | -0.29* (74) | +0.05 (62) |
| B_PDHL | -0.25* (104) | +0.13 (7) | +0.64 (6) | -0.71 (6) | -0.19 (9) | -1.00 (3) |

### T.2 TEST · net R per trade by instrument, 1h (n); * = CI excludes 0 (only marked when n >= 30)

| Setup | NQL_1h | ES_1h | YM_1h | RTY_1h | CL_1h | BTC_1h |
|---|---|---|---|---|---|---|
| TC_PULLBACK | -0.03 (95) | +0.19 (43) | -0.32 (31) | +0.00 (35) | -0.19 (26) | -0.25* (449) |
| TC_BREAKOUT | +0.04 (194) | +0.05 (70) | -0.35* (56) | -0.27 (60) | +0.18 (30) | -0.20* (697) |
| TC_RETEST | -0.17 (177) | -0.05 (51) | +0.11 (54) | +0.05 (50) | -0.31 (32) | -0.44* (688) |
| TC_MOMENTUM | +0.14 (38) | +0.08 (16) | -0.18 (14) | -0.37 (15) | -0.02 (8) | -0.22* (95) |
| RV_SWEEP | -0.29* (277) | -0.14 (86) | +0.05 (75) | -0.22 (86) | -0.19 (42) | -0.31* (1124) |
| RV_FAILBO | +0.06 (210) | -0.05 (71) | -0.05 (66) | -0.20 (58) | -0.14 (31) | -0.12* (717) |
| RV_EXHAUST | +0.01 (15) | -0.13 (5) | -0.10 (8) | +0.16 (8) | -0.90 (3) | -0.19 (88) |
| RV_CHOCH | -0.03 (161) | +0.07 (41) | +0.04 (44) | +0.25* (39) | -0.21 (32) | -0.12* (672) |
| RV_DIVERG | -0.09 (64) | -0.02 (23) | -0.01 (22) | +0.00 (22) | -0.41 (12) | -0.20* (250) |
| RG_REJECT | -0.10 (63) | -0.64 (7) | +0.72 (6) | +0.04 (14) | -0.25 (6) | -0.18 (175) |
| RG_VWAP | -0.08 (212) | +0.03 (73) | -0.13 (75) | -0.44* (75) | +0.35 (28) | -0.37* (917) |
| RG_VAROT | -0.09 (133) | -0.18 (42) | -0.14 (41) | -0.00 (45) | +0.03 (32) | -0.16* (590) |
| RG_FAILEXT | -0.00 (18) | -0.74 (5) | +0.76 (2) | +0.35 (4) | -1.05 (3) | +0.07 (42) |
| EX_COMPRESS | -0.14 (101) | +0.07 (9) | +0.01 (9) | -0.31 (11) | +0.87 (10) | -0.16* (328) |
| EX_VOLEXP | +0.00 (235) | -0.15 (83) | +0.11 (79) | -0.32* (86) | -0.16 (35) | -0.31* (874) |
| EX_ORB | – | – | – | – | – | – |
| EX_STRUCT | -0.20* (114) | +0.14 (44) | -0.17 (39) | -0.28* (40) | -0.20 (22) | -0.15* (618) |
| LQ_APPROACH | -0.02 (260) | +0.02 (108) | +0.04 (83) | +0.00 (90) | -0.11 (59) | -0.19* (1436) |
| LQ_POST_CONT | +0.06 (146) | -0.29* (56) | -0.11 (58) | +0.04 (52) | +0.17 (28) | -0.50* (673) |
| LQ_POST_REV | -0.11 (144) | -0.07 (54) | -0.23 (57) | -0.21 (51) | -0.24 (28) | -0.31* (643) |
| B_TREND | -0.18 (100) | +0.08 (32) | +0.39 (34) | -0.03 (36) | -0.20 (25) | -0.26* (445) |
| B_MOM | -0.02 (230) | +0.06 (79) | -0.19 (77) | -0.09 (72) | -0.24 (49) | -0.19* (1265) |
| B_MR | +0.12 (229) | -0.37* (87) | -0.18 (83) | -0.06 (79) | -0.10 (44) | -0.26* (1076) |
| B_PDHL | -0.12 (124) | -0.28* (34) | -0.16 (37) | +0.01 (38) | -0.11 (20) | -0.24* (888) |

### T.3 DEV · edge vs matched random (net R) by volreg, pooled over 5m/15m/1h (n); * = CI excludes 0

| Setup | U | C | N | E |
|---|---|---|---|---|
| TC_PULLBACK | -0.07 (330) | -0.01 (2094) | -0.03 (3054) | -0.00 (1747) |
| TC_BREAKOUT | -0.12* (658) | -0.03 (3493) | +0.02 (5616) | -0.02 (3338) |
| TC_RETEST | -0.06 (551) | -0.08* (3114) | +0.00 (5040) | -0.05 (2862) |
| TC_MOMENTUM | -0.11 (99) | +0.04 (183) | +0.01 (538) | +0.03 (478) |
| RV_SWEEP | -0.29* (727) | -0.03 (4376) | -0.03 (6670) | +0.00 (3820) |
| RV_FAILBO | +0.03 (668) | +0.03 (3460) | -0.02 (5928) | -0.00 (3784) |
| RV_EXHAUST | +0.02 (61) | +0.01 (129) | -0.04 (445) | +0.06 (309) |
| RV_CHOCH | -0.00 (467) | -0.02 (3043) | -0.00 (4268) | -0.01 (2168) |
| RV_DIVERG | +0.03 (179) | -0.07* (893) | -0.00 (1650) | +0.01 (1191) |
| RG_REJECT | – (0) | +0.07 (803) | +0.05 (1420) | +0.01 (949) |
| RG_VWAP | -0.05 (529) | -0.03 (2577) | -0.04 (4346) | +0.03 (2348) |
| RG_VAROT | +0.05 (231) | +0.06 (862) | -0.01 (1438) | +0.10* (880) |
| RG_FAILEXT | – (0) | +0.16 (220) | +0.12 (510) | +0.02 (369) |
| EX_COMPRESS | – (0) | +0.01 (3563) | +0.01 (1600) | +0.02 (73) |
| EX_VOLEXP | -0.05 (574) | -0.07* (2493) | +0.03 (4561) | -0.03 (2407) |
| EX_ORB | -0.15 (61) | – (16) | +0.01 (352) | +0.02 (1008) |
| EX_STRUCT | +0.04 (359) | +0.01 (2042) | +0.02 (3028) | -0.03 (1585) |
| LQ_APPROACH | +0.02 (939) | -0.01 (5918) | -0.01 (9058) | -0.02* (5277) |
| LQ_POST_CONT | -0.01 (472) | +0.02 (2886) | +0.01 (4521) | -0.07* (2542) |
| LQ_POST_REV | -0.02 (476) | -0.03 (2888) | -0.03 (4419) | +0.02 (2486) |

### T.3 DEV · edge vs matched random (net R) by trreg, pooled over 5m/15m/1h (n); * = CI excludes 0

| Setup | U | RANGE | TRANS | TREND |
|---|---|---|---|---|
| TC_PULLBACK | -0.07 (336) | -0.06* (2517) | -0.00 (3032) | +0.01 (1340) |
| TC_BREAKOUT | -0.12* (667) | -0.04 (2532) | -0.01 (4291) | +0.02 (5615) |
| TC_RETEST | -0.08 (566) | -0.07* (3420) | -0.02 (4354) | -0.02 (3227) |
| TC_MOMENTUM | -0.11 (99) | – (3) | -0.02 (32) | +0.02 (1164) |
| RV_SWEEP | -0.29* (733) | -0.02 (5311) | +0.01 (5460) | -0.07 (4089) |
| RV_FAILBO | +0.02 (680) | -0.04 (2829) | +0.04 (4537) | -0.01 (5794) |
| RV_EXHAUST | +0.02 (61) | -0.07 (43) | +0.06 (182) | -0.01 (658) |
| RV_CHOCH | -0.01 (477) | -0.02 (4443) | -0.00 (3794) | +0.00 (1232) |
| RV_DIVERG | +0.04 (183) | +0.01 (1359) | -0.01 (1500) | -0.06 (871) |
| RG_REJECT | – (0) | +0.04 (3172) | – (0) | – (0) |
| RG_VWAP | -0.05 (535) | -0.02 (1939) | +0.03 (3223) | -0.05 (4103) |
| RG_VAROT | +0.04 (237) | +0.06 (1251) | +0.00 (1201) | +0.07 (722) |
| RG_FAILEXT | – (0) | +0.09 (779) | +0.10 (211) | +0.07 (109) |
| EX_COMPRESS | – (0) | +0.04 (1893) | -0.00 (2417) | -0.02 (926) |
| EX_VOLEXP | -0.06 (583) | -0.05 (2789) | -0.02 (3519) | +0.03 (3144) |
| EX_ORB | -0.15 (61) | +0.04 (445) | +0.04 (496) | -0.04 (435) |
| EX_STRUCT | +0.04 (365) | +0.00 (2136) | +0.00 (2644) | +0.00 (1869) |
| LQ_APPROACH | +0.02 (962) | -0.00 (8541) | -0.03* (7350) | -0.00 (4339) |
| LQ_POST_CONT | -0.01 (475) | -0.06* (3249) | +0.00 (3798) | +0.04 (2899) |
| LQ_POST_REV | -0.01 (481) | +0.01 (3121) | -0.01 (3761) | -0.06* (2906) |

### T.3 DEV · edge vs matched random (net R) by sess, pooled over 5m/15m/1h (n); * = CI excludes 0

| Setup | ASIA | LONDON | NY_AM | NY_PM | THIN |
|---|---|---|---|---|---|
| TC_PULLBACK | -0.00 (2650) | -0.04 (1905) | +0.01 (1110) | -0.03 (1256) | -0.16* (304) |
| TC_BREAKOUT | -0.05 (3819) | +0.01 (3691) | +0.04 (3085) | -0.05 (2200) | +0.09 (310) |
| TC_RETEST | -0.04 (3757) | -0.02 (3225) | -0.06 (2282) | -0.03 (1911) | -0.04 (392) |
| TC_MOMENTUM | +0.03 (420) | -0.05 (316) | +0.02 (259) | +0.08 (233) | -0.10 (70) |
| RV_SWEEP | +0.01 (4725) | -0.04 (4304) | -0.12* (3627) | +0.02 (2500) | +0.00 (437) |
| RV_FAILBO | +0.00 (3934) | +0.01 (3882) | -0.01 (3138) | +0.01 (2450) | -0.08 (436) |
| RV_EXHAUST | -0.00 (161) | +0.01 (283) | -0.00 (343) | +0.00 (127) | +0.00 (30) |
| RV_CHOCH | -0.00 (3247) | +0.01 (2859) | -0.01 (1938) | -0.05* (1622) | -0.05 (280) |
| RV_DIVERG | +0.04 (1027) | -0.03 (1048) | -0.03 (898) | -0.01 (771) | -0.13* (169) |
| RG_REJECT | +0.00 (654) | +0.08 (910) | -0.02 (982) | +0.14 (534) | +0.11 (92) |
| RG_VWAP | -0.07* (2808) | +0.01 (3222) | -0.05 (2112) | +0.03 (1426) | +0.15 (232) |
| RG_VAROT | +0.13* (1114) | +0.01 (1033) | +0.03 (659) | -0.03 (488) | -0.19* (117) |
| RG_FAILEXT | +0.13 (209) | +0.08 (321) | +0.11 (373) | +0.03 (160) | +0.10 (36) |
| EX_COMPRESS | -0.03 (2609) | +0.08* (1669) | +0.02 (647) | -0.08 (254) | -0.10 (57) |
| EX_VOLEXP | -0.05 (1796) | -0.07 (2923) | +0.02 (3980) | +0.02 (1116) | +0.18 (220) |
| EX_ORB | – (0) | – (0) | +0.01 (1437) | – (0) | – (0) |
| EX_STRUCT | -0.02 (1754) | +0.02 (2211) | +0.03 (1936) | -0.01 (962) | -0.02 (151) |
| LQ_APPROACH | +0.00 (6452) | -0.01 (6168) | -0.00 (4297) | -0.04* (3652) | -0.02 (623) |
| LQ_POST_CONT | -0.03 (2726) | +0.04 (3095) | +0.01 (2661) | -0.05 (1707) | -0.02 (232) |
| LQ_POST_REV | -0.00 (2721) | -0.02 (3065) | -0.06 (2574) | +0.02 (1678) | +0.00 (231) |

### T.3 TEST · edge vs matched random (net R) by volreg, pooled over 5m/15m/1h (n); * = CI excludes 0

| Setup | U | C | N | E |
|---|---|---|---|---|
| TC_PULLBACK | +0.01 (115) | +0.07 (894) | +0.00 (1337) | +0.04 (691) |
| TC_BREAKOUT | -0.00 (162) | -0.03 (1517) | -0.08* (2425) | +0.01 (1386) |
| TC_RETEST | -0.07 (134) | -0.11* (1393) | -0.06 (2323) | +0.04 (1220) |
| TC_MOMENTUM | -0.03 (37) | +0.12 (53) | -0.03 (230) | +0.04 (230) |
| RV_SWEEP | -0.08 (213) | -0.03 (1968) | -0.04 (3123) | -0.04 (1635) |
| RV_FAILBO | -0.06 (165) | -0.07 (1503) | +0.01 (2679) | -0.05 (1530) |
| RV_EXHAUST | – (16) | +0.39 (49) | -0.06 (154) | -0.04 (174) |
| RV_CHOCH | -0.00 (117) | -0.00 (1344) | -0.06* (1969) | -0.01 (953) |
| RV_DIVERG | -0.13 (53) | -0.05 (435) | +0.01 (730) | +0.00 (452) |
| RG_REJECT | – (0) | -0.11 (360) | +0.01 (593) | -0.16* (354) |
| RG_VWAP | +0.05 (135) | -0.05 (1195) | -0.03 (1795) | -0.00 (980) |
| RG_VAROT | +0.03 (73) | -0.01 (332) | -0.05 (665) | -0.01 (369) |
| RG_FAILEXT | – (0) | +0.00 (97) | +0.11 (202) | -0.20* (154) |
| EX_COMPRESS | – (0) | -0.02 (1501) | -0.03 (745) | +0.23 (31) |
| EX_VOLEXP | -0.08 (159) | -0.01 (1108) | +0.02 (2069) | -0.02 (1112) |
| EX_ORB | – (6) | – (8) | +0.23* (188) | -0.01 (374) |
| EX_STRUCT | -0.14 (89) | -0.06 (880) | -0.03 (1399) | -0.04 (637) |
| LQ_APPROACH | +0.07 (235) | -0.00 (2689) | -0.01 (4024) | -0.01 (2207) |
| LQ_POST_CONT | +0.22 (134) | -0.02 (1289) | +0.03 (1973) | +0.04 (1101) |
| LQ_POST_REV | -0.10 (127) | -0.11* (1275) | -0.06 (1931) | +0.02 (1066) |

### T.3 TEST · edge vs matched random (net R) by trreg, pooled over 5m/15m/1h (n); * = CI excludes 0

| Setup | U | RANGE | TRANS | TREND |
|---|---|---|---|---|
| TC_PULLBACK | +0.00 (117) | +0.06 (1056) | -0.00 (1322) | +0.05 (542) |
| TC_BREAKOUT | +0.00 (163) | -0.04 (1088) | +0.01 (1846) | -0.08* (2393) |
| TC_RETEST | -0.07 (137) | -0.07 (1623) | -0.04 (1872) | -0.03 (1438) |
| TC_MOMENTUM | -0.03 (37) | – (0) | – (7) | +0.01 (506) |
| RV_SWEEP | -0.09 (217) | -0.08 (2297) | +0.01 (2486) | -0.04 (1939) |
| RV_FAILBO | -0.06 (168) | -0.00 (1221) | -0.02 (1941) | -0.05 (2547) |
| RV_EXHAUST | – (19) | – (29) | -0.21* (64) | +0.03 (281) |
| RV_CHOCH | -0.00 (121) | -0.04* (1970) | -0.01 (1728) | -0.03 (564) |
| RV_DIVERG | -0.16 (54) | -0.05 (583) | -0.00 (654) | +0.04 (379) |
| RG_REJECT | – (0) | -0.07 (1307) | – (0) | – (0) |
| RG_VWAP | +0.07 (143) | -0.07 (887) | +0.03 (1293) | -0.06 (1782) |
| RG_VAROT | +0.02 (74) | +0.00 (517) | +0.03 (513) | -0.16* (335) |
| RG_FAILEXT | – (0) | -0.01 (316) | -0.17 (96) | +0.25 (41) |
| EX_COMPRESS | – (0) | -0.04 (831) | -0.02 (1009) | +0.01 (437) |
| EX_VOLEXP | -0.10 (167) | +0.02 (1277) | -0.01 (1602) | +0.02 (1402) |
| EX_ORB | – (6) | +0.08 (165) | +0.02 (229) | +0.10 (176) |
| EX_STRUCT | -0.13 (90) | -0.02 (998) | -0.07* (1141) | -0.04 (776) |
| LQ_APPROACH | +0.08 (240) | -0.00 (3808) | -0.00 (3176) | -0.02 (1931) |
| LQ_POST_CONT | +0.20 (138) | -0.02 (1381) | +0.06 (1663) | -0.00 (1315) |
| LQ_POST_REV | -0.09 (130) | -0.03 (1334) | -0.10* (1633) | -0.02 (1302) |

### T.3 TEST · edge vs matched random (net R) by sess, pooled over 5m/15m/1h (n); * = CI excludes 0

| Setup | ASIA | LONDON | NY_AM | NY_PM | THIN |
|---|---|---|---|---|---|
| TC_PULLBACK | +0.05 (1092) | +0.02 (799) | -0.03 (514) | +0.07 (521) | -0.05 (111) |
| TC_BREAKOUT | -0.07 (1646) | -0.00 (1427) | -0.09 (1248) | +0.03 (1021) | -0.17 (148) |
| TC_RETEST | -0.16* (1636) | +0.02 (1323) | -0.01 (1009) | -0.02 (939) | +0.03 (163) |
| TC_MOMENTUM | +0.03 (198) | -0.15 (146) | +0.01 (99) | +0.19 (86) | – (21) |
| RV_SWEEP | -0.10* (2080) | +0.03 (1801) | +0.02 (1707) | -0.09 (1151) | -0.08 (200) |
| RV_FAILBO | -0.05 (1661) | -0.03 (1561) | +0.00 (1295) | -0.04 (1133) | -0.00 (227) |
| RV_EXHAUST | +0.12 (90) | +0.02 (91) | -0.04 (143) | +0.00 (53) | – (16) |
| RV_CHOCH | -0.05* (1397) | -0.00 (1199) | -0.02 (973) | -0.04 (709) | -0.10 (105) |
| RV_DIVERG | -0.08 (511) | +0.07 (426) | +0.04 (356) | -0.06 (321) | +0.03 (56) |
| RG_REJECT | +0.01 (308) | -0.17 (330) | -0.04 (372) | -0.14 (246) | +0.18 (51) |
| RG_VWAP | -0.04 (1268) | -0.05 (1266) | -0.01 (805) | +0.06 (635) | -0.09 (131) |
| RG_VAROT | -0.02 (566) | +0.05 (379) | -0.11 (259) | -0.09 (181) | +0.00 (54) |
| RG_FAILEXT | +0.18 (73) | +0.00 (127) | -0.04 (141) | -0.10 (98) | – (14) |
| EX_COMPRESS | -0.03 (1045) | -0.00 (731) | +0.07 (319) | -0.17 (144) | -0.26* (38) |
| EX_VOLEXP | +0.02 (874) | -0.09 (1084) | +0.10* (1839) | -0.12* (543) | -0.16 (108) |
| EX_ORB | – (0) | – (0) | +0.07 (576) | – (0) | – (0) |
| EX_STRUCT | -0.03 (770) | -0.07 (861) | -0.03 (890) | -0.06 (424) | -0.07 (60) |
| LQ_APPROACH | +0.01 (2791) | -0.01 (2623) | -0.02 (1935) | +0.00 (1544) | -0.02 (262) |
| LQ_POST_CONT | +0.07 (1185) | +0.02 (1226) | -0.02 (1189) | -0.01 (787) | +0.23 (110) |
| LQ_POST_REV | -0.12* (1178) | -0.08 (1205) | -0.00 (1142) | +0.03 (765) | -0.19 (109) |

---

## Red-team verification (R10)

R10 · red-team verifier. Brief: do not trust E16; reproduce its key computations, look for leakage, overfitting, statistical
errors, cost errors and overclaims; fix what can be fixed.

Three passes:
- **Pass 1 (2026-11-30):** R10.1 #1-#11, R10.2-R10.4 and the first verdict.
- **Pass 2 (2026-12-01):** an interrupted re-run. It wrote four more scripts and their logs but never updated this report.
- **Pass 3 (2026-12-03):**
  - re-ran every script of passes 1 and 2; all logs are identical apart from timing lines;
  - reports pass 2 (#12-#15) and adds four checks (#16-#19);
  - adds R10.5 and P10-P14, and revises the verdict (R10.6).

Code and outputs:
- R10's code is in `apex/validation/python/experiments/E16_setups/r10/`. `run_all.sh` runs all 15 scripts in about 10 minutes
  with numba.
- Logs and outputs go to `out/r10/` (git-ignored), one `<script>.log` per script, plus:
  - `r10_headline.json` and `r10_{dev,test}_cells.csv`;
  - `r10_rand_all{,_m50}.pkl` and `r10_rand_all{,_m50}_cells.csv`;
  - the pass-2 logs as first written, in `prev_20261201/`.

R10 did not re-tune or re-decide anything. The test split was already spent, so every R10 analysis of it is descriptive.

### R10.1 What was reproduced

| # | Check | How (R10's own code unless stated) | Result |
|---|---|---|---|
| 1 | Pre-registration and test hygiene | SHA-256 of `out/prereg_frozen.md`; body of Part A diffed against it; SHA-256 of `out/dev_decisions.json`; file times; git history of the report | Part A hash `5006b682…c75a7` matches `out/prereg.sha256`. The Part A text is identical; only the title lines and the closing rule differ. `dev_decisions.json` hashes to `0f5829af…a755a7`, the value written at 20:31:31.606 UTC. Every `test_*.csv` was written later (20:31:42-20:32:09). The code used for the test was last changed at 20:28-20:29. No committed version of the report contains results before the freeze. Consistent with a single, frozen test read |
| 2 | Pipeline determinism | The unchanged `e16run.run()` re-run on 7 of the 18 datasets (ES_1h, CL_15m, RTY_5m, NQL_1h, CL_1h, BTC_1h, NQL_15m) into `out/r10/rerun/` and compared column by column | Development and TEST event tables are **bit-identical** in every column: 12 variants, matched-random columns, abstention flags and ledger. This covers the two dominant datasets (NQL, BTC) |
| 3 | No lookahead (extended) | Prefix test on **all 61 feature arrays** of `e16feat.compute()` (pivots, structure, pools and targets, percentiles, regimes, VWAP, value area, opening range, HTF proxy, …) plus every raw trigger; 6 datasets (CL_1h, RTY_1h, ES_15m, CL_5m, NQL_5m, BTC_1h); 21 random cuts | **0 mismatches**. E16's own test compared events only, on 4 datasets |
| 4 | Headline aggregates | Recomputed from the event pickles with R10 code; CIs from a day-level **stationary** bootstrap (B = 2,000; E16 uses a circular block bootstrap) | All point estimates match `out/{dev,test}_setups.csv` exactly (max abs diff 0): trades 160,517 + 42,476 / 69,070 + 18,256; mean gross R −0.010 / −0.029; net R −0.091 / −0.105; edge +0.000 / −0.018; net-R CI < 0 in 38 / 32 cells and > 0 in 0 / 0; positive net R 7 / 8; positive gross R 20 / 14; edge p < 0.05 in 3 / 3; test gross-edge CI > 0 in 1 cell, < 0 in 5-6; stress-positive cells 4 on test; hit diff within ±0.03 in 53 / 52 cells; cost 0.02-0.19 / 0.01-0.29 R per trade; 66% of trades exit within 6 bars; raw triggers 303,127 → 230,866; no rule-baseline edge CI excludes 0 |
| 5 | Multiple testing | BH (q = 0.10, m = 59) on three p-value versions: E16's bootstrap, R10's stationary bootstrap, and a day-clustered z-test | **0 of 59 pass under all three.** The smallest dev p is 0.008-0.010; the first BH step needs ≤ 0.0017 |
| 6 | DSR / PBO | T × N daily matrix rebuilt independently; `apexstats.deflated_sharpe_ratio` / `pbo_cscv` / `effective_number_of_trials` | Reproduced: T, N, the variants with SR > 0 (17/81/34 and 36/85/32), the best variant per family and split, max primary DSR 0.0007 (dev) / 0.0015 (test), DSR with null variance 0.015-0.28, and PSR(0) of the best variants 0.75-0.99. Effective number of trials 218-229, close to N. PBO depends on the trimming: see B.4 |
| 7 | TC_RETEST 1h, end to end | Independent re-implementation from the Part A text: ATR, percentile and hysteresis regime, p = 3 pivots, structure, retest rule, cooldown, risk bounds, the A.4 engine and its own matched random draws. Only the data loader is reused | All 3,619 events are identical (bar, direction, stop; max stop difference 0). R10's simulator reproduces E16's gross R on all 3,611 trades for both targets (max diff 0). With its own random draws: gross edge −0.122 [−0.182, −0.061] dev and −0.111 [−0.217, −0.010] test (E16: −0.132 / −0.116) |
| 8 | Splits and ledger | Purge/embargo audit over all 12 variants and 19 datasets; AB_TRACK / AB_HISTORY ledger recomputed from scratch (resolved = exit bar < t) on BTC_1h, NQL_15m, CL_5m | 0 purge or embargo violations. 0 ledger mismatches in 97,611 rows (the ledger is causal) |
| 9 | Walk-forward (B.5) | Selection on folds < f, applied to fold f | Reproduced exactly: n 1,862 / 834 / 845; net R −0.118 / +0.011 / −0.034; edge −0.024 / +0.031 / +0.057 |
| 10 | Costs | Recomputed from tick, tick value, commission, spread and slip, and checked against E12 A3 | ES 0.615, NQ 0.913, YM 3.15, RTY 0.340, CL 0.026, BTC 12.5 bp (stress 17 bp) all match. Costs are charged once per round trip, in price units divided by the planned risk; BTC is charged as a share of the entry price. Correct |
| 11 | Report tables | Appendix diffed against `out/report_tables.md`; B.3, B.6, B.7, B.9, B.10 and final decisions checked against `out/*.csv` | The appendix is identical apart from heading names. Every quoted number in B.1-B.10 matches its CSV, including the 605 regime/session cells (7.9% / 9.4% significant, 5 replicate, all negative), the 258 instrument cells and BALANCED preferred in 27 of 59 |
| 12 | (pass 2) Lookahead AT the last bar | E16's prefix test and #3 compare triggers only at t < cut − 1, so a detector that read bar t + 1 would escape at t = cut − 2. `r10_lastbar.py` compares, at t = cut − 1 exactly: the 61 feature arrays except the calendar flatten flag, the raw triggers and the finalized events. 150 cuts, each placed on a bar that carries a trigger, in CL_1h, RTY_1h, ES_15m, NQ_5m, NQL_15m and BTC_1h | 287 raw triggers and 239 events at t = cut − 1: **0 differences** |
| 13 | (pass 2) Trade engine, every setup and variant | `r10_resim.py`: an independent pure-Python engine written from A.4 / A.6 (confirmation, fills, gap exits, ties, flatten, EX_ORB 16:00 exit, costs). 6 random events per setup, dataset and split: 852 strata (20 setups and 4 baselines × 18 datasets × 2 splits) × 12 variants | 60,768 simulations. Status identical in **60,768 / 60,768**: 34,170 traded, 26,396 unconfirmed, 10 invalid fills, 192 flattened before entry. Exit bar, gross, net and stress R identical (max difference 0) |
| 14 | (pass 2) A.10 re-applied from the Part A text | `r10_decisions.py`: R10's own BH, E1-E5, CONTEXT, BALANCED and abstention rules, applied to the stored tables | 60 / 60 rows agree with `final_decisions.csv`: 58 DROP, 1 INVERSE_CONTEXT, 1 N/A. BH gives 0 rejections with m = 59 and with m = 60 (A.9 says "60 primary tests"). E1 and E3 fail in 59 / 59 cells. BALANCED preferred in 27 / 59. No abstention filter is adopted. The regime/session and instrument replication counts of B.10 reproduce |
| 15 | (pass 2) B.7 table | `r10_b7_coverage.py` recomputes every B.7 entry from `out/*_fast_balanced.csv` | Every entry matches. Paired cost of waiting: family means −0.38 to −0.41 R (unweighted over setups; trade-weighted −0.40 to −0.45). CI < 0 in 59 / 59 cells in both splits |
| 16 | (pass 3) Matched random baseline, every cell | `r10_rand_all.py`, which shares no code with E16: ATR, percentile and C/N/E regime (from `r10_retest`); session buckets; split / purge / embargo; candidate draws (seed 20261203); engine and costs. Covers every traded primary-variant event: 290,319 setup and baseline trades, both splits | Split, vol regime and session agree with E16 at **all 290,319 event bars**. Cell means: edge +0.000 / −0.015 (E16 +0.000 / −0.018); gross edge −0.001 / −0.016 (E16 −0.001 / −0.019). Cell gross edges correlate 0.938 / 0.925; max cell edge difference 0.059 / 0.065. BH: 0 of 59, smallest dev p 0.011. On test, no baseline edge CI excludes 0 |
| 17 | (pass 3) Low-noise random baseline | Same as #16 with M = 50 matches per event (seed 20261204) | Edge −0.000 / −0.017; gross edge −0.001 / −0.018; cell gross edges correlate 0.963 / 0.945. BH: 0 of 59, smallest dev p 0.024. No development cell has a gross-edge CI above 0 (E16: 3). CONTEXT: see R10.5 |
| 18 | (pass 3) GC exclusion evidence | `r10_gc_coverage.py` reads the raw 1h CSVs with pandas only. Controls: the other CME symbols from the same vendor over the same span | **GC_1h vs the controls (ES, NQ, YM, RTY, CL):** 369 in-out bars (6.1% vs 0-0.4%); 441 one-print bars (7.3% vs ≤ 0.6%); 33 jump-and-back gaps > 4 ATR (vs 0). **Interleaving:** the in and out gaps cancel (median residual 3.8% of the gap), so prints from a contract 100-120 points away are mixed in. Example, 2025-03-25 05:00 UTC: close 3048.2, a bar at 3166.5, next open 3050.7. **Conclusion:** the A.1 numbers match and the exclusion is justified |
| 19 | (pass 3) Coverage, unnamed cell, freeze | B.0 coverage recounted per dataset and split for k = 1 and 2. The test instrument cell that B.10 counted but did not name. SHA-256 of `out/prereg_frozen.md` and `out/dev_decisions.json` | **Coverage:** B.0's k = 1 figures (3.6-10.0%, 31 with none) are correct for the development split, setups and baselines. The k = 2 shortfall (about 23%) was missing and has been added. **Unnamed cell:** RTY_1h RV_CHOCH, now named. **Freeze:** both hashes match (`5006b682…c75a7`, `0f5829af…a743`) |

### R10.2 Leakage and overfitting hunt

- **Future pivots:** none. Pivots are used from their confirmation bar; the extended prefix test (R10.1 #3) covers them.
- **Incomplete HTF bars:** none. There is no HTF request. The HTF proxy is the EMA80 slope on the same timeframe; PDH/PDL and
  PWH/PWL come from completed days and weeks.
- **Full-sample normalisation:** none in the features. Percentiles use past values only, within the segment.
  - One full-sample item exists in **data cleaning**: the E2 guard_v2 detector. It uses the full-sample median bar range, and it
    marks a bar using the *next* bar's open (in-out and stale bars; CL gaps > 8σ / 10σ).
  - The effect: a trade is flattened one bar before a corrupt or interleaved print or a large CL gap.
  - Exposure: **11 of 290,319** primary-variant trades, so it is immaterial. It is acceptable as data repair, and it is now documented here.
- **Target overlap across splits:** handled. The purge of 27 bars exceeds the maximum holding of 26 bars, there is a 30-bar embargo,
  and the random draws stay in the event's own split. Audited: 0 violations.
- **Feature selection or tuning on test:** none found.
  - The thresholds and the 708-variant family were declared in Part A.
  - The three bug fixes in C.1 predate the freeze. Fix (b) could only have made EMIT easier.
  - The decisions were applied mechanically by `e16test.py`. R10 re-applied A.10 to the stored CSVs and obtained the same 0 / 0 / 1 / 57.
- **Undisclosed search:** none found. The best variant per family is reported with its deflation.
- **ML / `deploy_candidate.json`:** not applicable. E16 has no ML model and no deploy candidate.

### R10.3 TC_RETEST on 1h: correct decision, narrower meaning

The decision INVERSE_CONTEXT is mechanically correct under A.10. The dev gross-edge CI excludes 0, with z ≈ 4, and the test shows the
same sign with one-sided p ≈ 0.02. It is also reproduced by fully independent code (R10.1 #7). R10 then looked at where the effect
lives. Every analysis below is post-test and EXPLORATORY; none changes a decision.

| Slice (gross edge vs matched random, R; stationary bootstrap 95% CI) | development | test |
|---|---|---|
| All 1h, primary variant (FAST, nearest-pool target, H = 24) | −0.132 [−0.192, −0.072] (n 2,559) | −0.116 [−0.220, −0.011] (n 1,052) |
| BTC_1h only (67% / 65% of the trades) | −0.158 [−0.233, −0.083] | −0.142 [−0.279, −0.004] |
| Without BTC (NQL + CME 1h) | −0.081 [−0.181, +0.018] | −0.067 [−0.248, +0.137] |
| CME 1h only (ES, YM, RTY, CL) | −0.097 [−0.230, +0.036] | +0.099 [−0.173, +0.412] |
| Same entry and stop, **2R target** (k0_R2_24) | −0.033 [−0.083, +0.020] | −0.046 [−0.129, +0.038] |
| Same entry and stop, 2R target, H = 12 (k0_R2_12) | −0.050 [−0.099, +0.000] | −0.056 [−0.135, +0.023] |
| R10 control COLOUR: random bars of the same colour as the trade, ATR-copied geometry | −0.133 [−0.192, −0.071] | −0.084 [−0.187, +0.022] |
| R10 control ANCHOR: same-colour random bars, stop anchored below their own low by the event's ATR offset, same reward:risk | −0.129 [−0.185, −0.067] | −0.072 [−0.173, +0.031] |

Decomposition against 10 geometry-matched random entries per event:
- On BTC, retest trades hit the stop more often: 0.691 vs 0.655 in development, 0.664 vs 0.643 on test.
- Their target hits pay less: +1.74 vs +1.92 R in development, +1.78 vs +1.88 R on test.
- Without BTC, the shares are close: stop 0.640 vs 0.630, and 0.615 vs 0.613.

Reading:
- (i) The effect belongs to BTC 1h. Without BTC there is no significant effect in either split.
- (ii) It depends on the nearest-pool target. It disappears with a 2R target and the identical stop, which contradicts the
  "stop next to a liquidity magnet" mechanism proposed in X3.
- (iii) On test, the effect against random bars of the same bar colour, or with anchored stops, is no longer significant.

The finding is real in development but narrow and fragile. The reason code in Part D.2 is now scoped to BTC 1h (corrected).

### R10.4 Problems found and corrections

| # | Severity | Problem | Correction |
|---|---|---|---|
| P1 | medium (interpretation) | B.1, X3 and D.2 presented TC_RETEST inverse context as a property of "1h" and suggested a stop-placement mechanism. The effect is BTC-driven and specific to the target choice (R10.3). | B.1 qualified; X3 annotated as not supported; D.2 scoped to BTC 1h, with "no edge either way" on CME 1h; headline annotated |
| P2 | low (overclaim) | B.7 cited "paired cost of waiting CI < 0 in all 59 cells" as evidence. It is largely mechanical: on a confirmed event the FAST entry is better by construction. | Annotated in B.7; the A.10 per-signal comparison remains the decision basis |
| P3 | low (precision) | "Per-trade net R changes by at most 0.05 R" holds only for family averages. Single cells move up to 0.32 R. | Reworded in B.7 |
| P4 | low (precision) | "Median MFE and MAE about 2.0 ATR for almost every setup" is only approximately true. | Ranges added in B.2 |
| P5 | low (robustness) | PBO depends on which T mod 16 days are dropped. Example, 5m test: 0.32 vs 0.44. | Sensitivity added to B.4; every value is < 0.5, and E3 fails through DSR regardless |
| P6 | low (robustness) | CI classes within about ±0.01 of 0 depend on the bootstrap variant. The development gross-edge CIs of the "winners" RG_FAILEXT 5m and RV_EXHAUST 15m include 0 under a stationary bootstrap. A non-circular moving-block bootstrap is too narrow at small n (B_PDHL 5m test). | Caveat added to Part E. (Pass 3: the original claim here, "no A.10 decision changes under either variant", was wrong. One decision changes under the stationary bootstrap: EX_STRUCT 15m, see P10.) |
| P7 | low (leakage, immaterial) | The data-cleaning guard looks one bar ahead and uses a full-sample median range. | Quantified: 11 of 290,319 trades. Left unchanged as data repair, documented in R10.2 |
| P8 | low (feasibility) | D.2's per-chart ledger label "not better than random entries so far" cannot be computed in Pine without a placebo ledger. | Feasibility note added to D.2: show count, hit rate and net R with a normal-approximation CI; claim "vs random" only with a causal placebo ledger |
| P9 | documentation | Part C described the cooldown as counting from the previous *raw* trigger; the code counts from the previous trigger that passed the cooldown. The `e16test.py` docstring listed an output file that is never written. | Part C wording fixed; docstring fixed (no code path changed) |
| P10 | medium (robustness of a decision) | EX_STRUCT 15m is a knife-edge DROP. The pre-registered implementation misses the hit-rate CONTEXT route by 0.0008 on the development CI bound, and three alternative implementations pass it (R10.5). The headline and Part D said "0 positive context" without qualification. | The decision is unchanged, because the seed and bootstrap were pre-registered. Headline, B.1, D.2 and Part E qualified; R10.5 added. For future CONTEXT rules, use M ≥ 50 matches or several seeds, and carry development-significant cells to the test with a multiplicity correction |
| P11 | low (arithmetic) | The headline said "57 dropped", but 59 cells = 1 INVERSE_CONTEXT + 58 DROP (B.1, `final_decisions.csv`). The E16 hand-off summary repeated "57". | Headline corrected |
| P12 | low (disclosure) | B.0 reported random-match coverage only for k = 1. At k = 2, 20-30% of traded events have fewer than the 10 matches A.5 asks for, and 185 have none: `rand_batch` draws 40 candidates and only about a quarter confirm | Added to B.0. It adds noise to the k = 2 edges, which no decision uses |
| P13 | low (overclaim) | The headline and D.1 said every setup behaves like a random entry before costs. TC_RETEST 1h is worse, and it is the one cell-route whose development evidence survives a family-wide correction. | "except TC_RETEST 1h" added to both |
| P14 | low (completeness and process) | B.10 counted one test instrument cell with net R CI > 0 without naming it. Pass 2's checks existed only as logs, and `run_all.sh` did not run them. | B.10 names RTY_1h RV_CHOCH (dev +0.016, n = 105; one of 258, against about 6.5 under a zero-mean null). Pass 2 is reported as #12-#15. `run_all.sh` now runs all 15 scripts |

No problem was found with any of the following:
- the costs, the purge and embargo, the abstention ledger and the walk-forward;
- the BH / Holm / DSR formulas;
- the matched-random construction: the k = 0 coverage of 10 valid matches was confirmed through the reproduced tables, and in pass 3
  the whole construction was rebuilt independently for every cell (#16, #17);
- the frozen test read, the A.10 mechanics and the GC exclusion.

### R10.5 CONTEXT decisions under four implementations (pass 3; post-test, descriptive)

A.10's CONTEXT rule: the development CI of the gross edge or of the hit-rate difference vs matched random excludes 0, and the test
estimate has the same sign with one-sided p < 0.05. `r10_context_robustness.py` applies it to four implementations of the same
pre-registered quantities:
- **E16:** E16's draws (seed 20261128, M = 10) and a circular day-block bootstrap (B = 1,000). This is the pre-registered run.
- **STAT:** E16's draws and R10's day-level stationary bootstrap (B = 2,000).
- **IND10:** R10's independent draws (#16).
- **IND50:** R10's independent draws with M = 50 (#17).

| Implementation | cell-routes carried to the test | P(≥ 1 chance pass) | CONTEXT | EX_STRUCT 15m hit-rate difference: dev [CI] / test (one-sided p) | TC_RETEST 1h gross edge: dev [CI] / test (one-sided p) |
|---|---|---|---|---|---|
| E16 (pre-registered) | 15 | 0.54 | TC_RETEST 1h (inverse) | +0.0255 [−0.0008, +0.0495] / +0.027 (0.040): DROP | −0.133 [−0.192, −0.070] / −0.116 (0.018) |
| STAT | 13 | 0.49 | TC_RETEST 1h (inverse), **EX_STRUCT 15m** | +0.0255 [+0.0014, +0.0492] / +0.027 (0.046) | −0.133 [−0.192, −0.072] / −0.116 (0.019) |
| IND10 | 17 | 0.58 | TC_RETEST 1h (inverse), **EX_STRUCT 15m** | +0.0299 [+0.0070, +0.0531] / +0.039 (0.013) | −0.126 [−0.181, −0.066] / −0.127 (0.0085) |
| IND50 | 19 | 0.62 | TC_RETEST 1h (inverse), **EX_STRUCT 15m** | +0.0238 [+0.0010, +0.0459] / +0.038 (0.0115) | −0.1265 [−0.180, −0.069] / −0.120 (0.0105) |

The "P(≥ 1 chance pass)" column assumes the carried routes are independent and each passes the test with probability 0.05.

Reading:
- **TC_RETEST 1h (INVERSE_CONTEXT) is robust to the implementation.** Its development evidence (z = −4.2 to −4.5) is the only one
  of the 118 development cell-routes (59 cells × 2 routes) that survives BH (q = 0.10) and Holm (0.05). For that correction the
  normal approximation from the CI is used, because B = 1,000 cannot resolve p < 0.002. R10.3's narrowing to BTC 1h with the
  nearest-pool target still applies.
- **EX_STRUCT 15m is the knife edge.** Under three of the four implementations it would be positive CONTEXT through the hit-rate
  route. Its development z of 2.0-2.5 fails BH and Holm over the 118 routes. The rule carries 13-19 routes to the test without a
  multiplicity correction, so one marginal test pass is about as likely as not by chance. The effect itself is a 2-4 pp higher hit
  rate with no R edge: gross edge +0.039 [−0.026, +0.107] / +0.003 [−0.070, +0.081]; net R +0.012 / +0.009, CIs including 0.
- The pre-registered decision (DROP) stands, and D.1-D.7 do not change. The honest statement is "0 or 1 positive-context cells,
  depending on Monte-Carlo noise in the random baseline, with no expectancy edge either way".

### R10.6 Verdict

**Confirmed with corrections.** The null result of E16 reproduces exactly and is robust:
- No setup qualifies as BUY/SELL on 5m, 15m or 1h.
- Before costs, the setups behave like geometry-matched random entries; after costs they are negative.
- 0 of 59 cells pass BH under three p-value methods.
- DSR stays far below 0.95, even with lenient deflation.
- No abstention filter is adopted.
- BALANCED only changes participation.

The single INVERSE_CONTEXT cell (TC_RETEST 1h) is a correct pre-registered decision and is reproduced by independent code, but it is
a BTC 1h, nearest-pool-target effect. It is not evidence about retests on CME futures, and the stop-placement mechanism suggested in
X3 is not supported. Recommendations D.1 and D.3-D.7 stand unchanged. D.2 is narrowed as above.

**Pass 3 (2026-12-03): still confirmed with corrections.**

What reproduced:
- Every script of passes 1 and 2 re-ran with identical results.
- The pass-2 checks hold:
  - no lookahead even at the last bar before a cut;
  - an independent engine agrees on all 60,768 sampled simulations, across every setup, baseline and variant;
  - the A.10 rules re-applied from the text agree on 60 / 60 rows.
- The core quantity, the edge vs matched random entries, was rebuilt for every cell with independent code and independent draws.
  The cell means match: +0.000 / −0.015 vs E16's +0.000 / −0.018. With either 10 or 50 matches per event, 0 of 59 cells pass BH.
- The GC exclusion is supported by the raw data: contract months are interleaved in 6% of the GC 1h bars.

Corrections:
- **Decision robustness (P10):** "0 positive context" is a knife edge. EX_STRUCT 15m passes the hit-rate CONTEXT route under three
  of four implementations. That is a 2-4 pp hit-rate difference with no R edge, from evidence that fails a family-wide correction.
  A sentence by the first R10 pass claiming that no decision changes under its bootstrap variant was wrong and is corrected.
- **Arithmetic (P11):** the headline count "57 dropped" is 58.
- **Disclosure (P12-P14):** the k = 2 random-match shortfall, the unnamed test instrument cell, and the overclaim "every setup is
  random before costs".

None of these corrections changes the conclusion. No setup is a BUY/SELL signal on any timeframe, there is no expectancy edge,
and no-trade is the default.
