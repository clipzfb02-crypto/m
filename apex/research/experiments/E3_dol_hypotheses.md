# E3 · DOL hypotheses H1-H6 (spec §20): pre-registered tests

Role: R2 Liquidity / DOL researcher. Key: `E3_dol_hypotheses`.
Code: `apex/validation/python/experiments/E3_dol_hypotheses/` (outputs in `out/`, git-ignored).

## Part A · Pre-registration (written 2026-11-27, BEFORE any outcome was computed)

Only data-structure QC (timestamps, gaps, price jumps) was run before this section was written. No hit rate, race, or
model result had been computed in this experiment when this section was fixed. Any later deviation is listed in Part C
with both versions.

### A.0 Data, splits and common definitions

**Datasets.**

| TF | Datasets | Source | Span |
|---|---|---|---|
| 1h | NQ, ES, YM, RTY, CL | `amt_data/cme/<SYM>/<SYM>_1h_*.csv` (UTC stamps, bar-open labels) | ES/NQ/YM/RTY Mar 2025-Apr 2026; CL Jun 2025-Apr 2026 |
| 1h | BTC | `classic_tools/btc_1h.csv` (UTC) | Jan 2016-Jan 2025 |
| 5m | NQL | `i2/dl/data_src/data/Dataset_NQ_1min_2022_2025.csv` (ET bar-END stamps, shifted -1 min), resampled to 5m | Dec 2022-Dec 2025 |
| 5m | NQ, ES, YM, RTY, CL | `amt_data/cme/<SYM>/<SYM>_1min_*.csv` resampled to 5m | Jan 20-Apr 15 2026 |

- **GC is excluded on both timeframes.** QC (`out/qc_data.txt`): GC 1h has 173 open gaps > 4 ATR, 80 of them
  jump-and-back; GC 1min has 221 and 101. That is the signature of two contract months interleaved. No repair was attempted.
- **Holes.** A step > 80 h (CME) or > 3 h (BTC) starts a new segment. No outcome window may cross a segment boundary.
  CL 1h has two multi-week holes (Jun 20-Jul 13 and Jul 31-Aug 10 2025).
- **Trading day.** CME: Globex day starting 18:00 ET. BTC: UTC calendar day. **Week:** CME weeks start at Sunday 18:00 ET; BTC weeks start Monday 00:00 UTC.
- **Sessions** (ET clock, by bar open): ASIA [18:00, 02:00), LON [02:00, 08:00), NY [08:00, 18:00).
- **ATR** = Wilder RMA(14) of true range on the chart TF. `lvr = ln(ATR14/ATR100)` is the volatility regime.
- **Split.** Chronological on trading days: in-sample (IS) = first 60% of days, out-of-sample (OOS) = the rest.
  - Embargo: the first `ceil(H in days)+1` OOS days are dropped.
  - Purge: IS decision bars whose outcome window reaches the OOS start are dropped.
  - Baselines and models are fitted on IS only and evaluated on OOS.
  - IS and OOS are reported separately.
- **Pool trade-through** is strict: `high > level` for highs, `low < level` for lows, on the tick grid. An exact touch is not a hit.
- **Distance-matched random-level baseline (RaceSurface).**
  - Take random IS start bars (up to 6,000 per dataset, seed 0). Measure the running max up and down excursion in ticks over the next H bars.
  - A phantom level at distance d (in ATR at the start bar) sits at `round(d*ATR/tick)` ticks and is hit when the excursion exceeds it: the same strict rule as real pools.
  - This gives, for any (d_up, d_dn):
    - P(up level first | resolved);
    - P(neither within H);
    - single-level P(reach within H).
- **CIs.**
  - Wilson 95% for proportions.
  - Moving-block bootstrap over trading days for means and differences: 2,000 reps; block = ceil(H in days)+1 days.
  - Holm within each hypothesis' primary family, and BH over all primary tests.
  - Every variant tried is counted and listed.

**Level definitions** (each has an `avail` bar: the bar at whose close it is first known).

| Kind | Rank | Definition | Life |
|---|---|---|---|
| SW | internal | Confirmed pivot, L = R = 5. `avail` = pivot + 5. | 500 bars |
| SES | 1 | High and low of each completed ASIA / LON / NY session instance. `avail` = last bar of the session. | 2 trading days |
| PD | 2 | Prior trading-day high and low. `avail` = last bar of the day. | The next trading day only |
| PW | 3 | Prior trading-week high and low. | The next week only |
| FVG | n/a | 3-bar gap of size ≥ 0.10 ATR. A bullish FVG is a downside target with near edge = top; a bearish FVG is an upside target with near edge = bottom. "Untouched" until price re-enters the near edge; "filled" when price trades to the far edge. | 500 bars |

A pool is active at decision bar t if `avail ≤ t`, it has not been traded through on bars `avail+1..t`, and t is before expiry.

### A.1 H1 · Prior-day extremes and directional travel

**Decision points.** Two per trading day, provided PDH and PDL are both still untaken and the close is inside (PDL, PDH):
- E_open: close of the first bar of the trading day;
- E_ny: close of the bar that contains 09:30 ET.

`d_up = (PDH-close)/ATR` and `d_dn = (close-PDL)/ATR`.

**H1a (race).**
- Hypothesis: the nearer prior-day extreme is reached first more often than a distance-matched random pair of levels implies.
- Outcome: which of PDH or PDL is traded through first within H_race = 2 trading days (46 bars on CME 1h, 48 on BTC 1h, 552 on 5m). Ties (both on one bar) and unresolved cases are reported, then excluded from the race rate.
- Baselines:
  - (i) RaceSurface P(near first | d_up, d_dn), from IS random starts with the same H_race;
  - (ii) driftless Brownian geometry, `d_far/(d_up+d_dn)`;
  - (iii) 0.5.
- Metric: OOS edge = observed near-first rate minus the mean baseline probability, with a block-bootstrap CI; plus the Brier score of P(PDH first) for the surface, geometry and 0.5.
- Pass: the pooled OOS edge vs the RaceSurface is > 0 with the 95% CI excluding 0 on BOTH timeframes, and the sign is consistent in at least 4 of 6 datasets per timeframe.

**H1b (directional travel).**
- Hypothesis: the direction toward the nearer prior-day extreme predicts the sign of the close-to-close move better than naive baselines.
- Outcome: the sign of (last close of the trading day minus the decision close), excluding zero.
- Baselines:
  - (i) 50%;
  - (ii) the prior-day candle direction (sign of PD close minus PD open).
- Metric: OOS accuracy, with a Wilson CI and a paired block-bootstrap difference vs (ii).
- Pass: accuracy > 50% with the CI excluding 50%, AND accuracy > baseline (ii) with the paired-difference CI excluding 0, pooled per timeframe.
- Note: toward-nearest is the exact opposite of "toward the prior-day mid", so its complement tests the mid-reversion reading.

**H1c (single-level reach).**
- Hypothesis: PDH/PDL are reached within H_race more often than a distance-matched random level.
- Metric: OOS mean of (hit minus RaceSurface single-level P(reach)), with a block-bootstrap CI.
- Pass: CI excludes 0 and the edge is positive.

**Primary family (Holm):** H1a at E_open on both TFs, plus H1a at E_ny on both TFs: 4 tests.

### A.2 H2 · Confirmed sweep-and-reclaim and reversal

**Pools.** PD, PW, SES and SW (not FVG).

**Event.** The first bar t on which a pool is traded through by at least k: k = 1 tick (primary) or k = 0.10 ATR (variant).

**Classes, by decision bar** (N = 3 bars):

| Class | Name | Rule | Decision bar |
|---|---|---|---|
| W | wick-only / unconfirmed sweep | Every event, whatever the close | t |
| R0 | same-bar reclaim | `close[t]` back inside the level | t |
| R3 | confirmed sweep-and-reclaim | The first close back inside within bars t..t+3 | That reclaim bar j |
| ACC | acceptance | `close` beyond the level on every bar t..t+3 | t+3 |
| R3M | reclaim + MSS | R3, then within 12 bars of j a close beyond the most recent confirmed opposite swing (the CHoCH/MSS idea) | That close |

**Outcome race from the decision bar** (H_race = 60 bars):
- REV: the opposite-side liquidity is traded through first. It is the nearest active opposite-side pool (PD/PW/SES/SW) at decision time, 0.25-8 ATR away; events with none in that band are dropped.
- CONT: a new extreme beyond the event extreme (max high or min low over t..decision bar) comes first.
- Ties and unresolved cases are reported separately.

**Baseline.** RaceSurface P(opposite first | d_opp, d_ext) for the same distances in the same direction. Also compared:
- wick-only (W) vs R3, as a difference in edges;
- unconditional random starts (the baseline itself).

**Metric.** OOS REV-rate edge vs the RaceSurface, with a block-bootstrap CI, for each class. CONT is reported too (CONT = 1 − REV among resolved non-ties).

**Pass for "confirmed sweep-and-reclaim improves reversal".**
- R3 edge > 0 with the CI excluding 0 pooled on both TFs;
- AND R3 edge − W edge > 0 (bootstrap CI excludes 0) on at least one TF with the same sign on the other.

**Secondary (exploratory, flagged).** R3 split by the event's relation to HTF bias (with / against).

**Primary family (Holm):** R3 edge on 1h and 5m, plus (R3 − W) on 1h and 5m: 4 tests.

### A.3 H3 · Target proximity × HTF alignment

**Rows.** Every 4th bar on 1h and every 12th bar on 5m, with each active pool (PD/PW/SES/SW) at distance 0.25-6 ATR.

**Outcome.** Traded through within H = 60 bars (the spec's default horizon). H = 20 is secondary.

**HTF bias.**
- HTF = trading day for 1h charts, clock hour for 5m charts.
- HTF pivots use L = R = 2.
- Bias = +1 after an HTF close above the last confirmed HTF swing high, −1 after a close below the last confirmed HTF swing low.
- It is taken from the last HTF bar completed before the current HTF bar (Pine `[1]` + `lookahead_on`).
- Alignment = side × bias: aligned, counter, or none.
- Secondary: the HTF close vs HTF EMA20, on the same completed-bar basis.

**Model.**
- Pooled logistic regression per TF: `hit ~ natural spline(log d, 4 df) + lvr + side + dataset intercepts` (the BASE model) + alignment dummies.
- Fit on IS; OOS skill vs BASE: Brier skill score, Δlog-loss, ΔAUC, with day-block bootstrap CIs.
- IS coefficients with day-clustered SEs.

**Pass.** OOS ΔBrier > 0 with the CI excluding 0 on both TFs, AND the aligned coefficient > 0 in IS with p < 0.05 (Holm over the 2 TFs).

### A.4 H4 · FVGs beyond structure

**(a) As targets.**
- Near-edge touch rate of untouched FVGs within H = 60 bars vs the RaceSurface single-level baseline (edge in pp), from the same row sampling as H3.
- Split: FVGs within 0.25 ATR of an active pool (overlapping structure) vs isolated.
- Also compared with swing pools in the same distance band, through a logistic `hit ~ BASE + is_FVG`.
- Pass: isolated FVG edge > 0 with the CI excluding 0 on both TFs.

**(b) As barriers.** On pool-target rows (H3 rows):
- the count of untouched opposing FVGs whose near edge lies between price and the target;
- added to BASE + momentum (12-bar return toward the target, in ATR) + the stack count of intermediate same-side pools;
- control: the count of already-touched opposing FVGs in the same path, formed within 500 bars.
- Pass: the untouched-barrier coefficient < 0 in IS (p < 0.05), with OOS ΔBrier > 0 (CI excluding 0) on both TFs, and still < 0 with the control in the model.

**(c)** The distance-matched comparison is part of (a).

### A.5 H5 · Lifecycle: repeated touches

- **Touch.** An episode start where the bar extreme comes within 0.10 ATR of the pool without trading through. Episodes are separated by more than 3 bars.
- **(i) Reach model** on H3 rows:
  - BASE + touch-count dummies (0, 1, 2, 3+) + log age;
  - pass = an OOS ΔBrier CI excluding 0 on both TFs, with a monotone sign.
- **(ii) Conditional break.**
  - Unit: the k-th touch episode of a pool (SW/PD/PW/SES).
  - Outcome: the pool is traded through within 12 bars after the touch bar.
  - Model: logistic `break ~ touch_k dummies + log age + lvr + kind + dataset`; IS coefficients plus OOS check.
  - Hypothesis direction is not assumed (two-sided).
  - Pass = the coefficient for 3+ vs 1 is significant after Holm, with the same sign IS and OOS on both TFs.

### A.6 H6 · Ranking factors

**Rows.** H3 rows plus FVG rows.

**BASE.** `spline(log d) + lvr + side + dataset`.

**Candidate factors, each added alone to BASE:**
- kind hierarchy (SES / PD / PW / SW / FVG dummies);
- log age;
- freshness (log bars since the last touch, or age if never touched);
- touch count;
- prior sweeps (same-side pools traded in the last 24 bars);
- opposing untouched FVG barriers in the path;
- intermediate same-side pools (stack);
- volatility regime beyond BASE (lvr²);
- time of day (session of the decision bar);
- momentum toward the target (12-bar return in ATR);
- HTF alignment.

Then ALL factors together.

**Metric.** OOS (fitted IS) Brier skill score vs BASE, ΔAUC, and Δlog-loss per TF, with day-block bootstrap CIs (500 reps for AUC and 2,000 for Brier).

**Pass for a factor.** OOS ΔBrier CI excluding 0 on BOTH TFs after Holm across the 11 factors × 2 TFs.

**Reported regardless:** BASE's own OOS calibration (reliability by decile) and Brier skill vs the climatological hit rate.

### A.7 Variant count (declared up front)

| Test | Variants |
|---|---|
| H1 | 2 TFs × 6 datasets × 2 decision points × 3 outcomes |
| H2 | 2 TFs × 6 datasets × 5 classes × 2 penetration rules |
| H3 | 2 TFs × 2 HTF definitions × 2 horizons |
| H4 | 2 TFs × 3 sub-tests |
| H5 | 2 TFs × 2 sub-tests |
| H6 | 2 TFs × 12 models |

Only the primary families above decide pass or fail. Everything else is descriptive.

## Part B · Results (computed 2026-11-27/28, after Part A was frozen)

Part A above is byte-identical to `out/prereg_snapshot.md` (SHA-256 `5bec90bb…083b`, stamped 2026-11-27T09:53:18Z,
before the first outcome file was written at 09:54). Every number below comes from the files named in Part F. Units:
pp = percentage points; ΔBrier in units of 1e-4 (positive = the larger model is better); CIs are 95%. "Day-block CI" =
the pre-registered moving-block bootstrap over (dataset, trading day); "calendar CI" = the same over calendar dates, so
that NQ/ES/YM/RTY on one date are resampled together (robustness, Part C D2). The verdict always applies the
pre-registered pass rule mechanically.

### B.0 Verdict summary

| Hypothesis | Pre-registered pass rule met? | One-line result |
|---|---|---|
| H1a race: nearer PD extreme first beyond distance | **No** | Near-first 72-74% OOS, but a random level pair at the same distances gives 69-76%. Edge +0.8 / +2.4 pp (1h), −2.2 / +0.1 pp (5m); all CIs include 0. Min Holm p = 0.70. |
| H1b directional travel to the close | **No** | Toward-nearest accuracy 49.4-53.0% OOS; never beats 50% or the PD-candle baseline. |
| H1c single PD level reach vs random level | No (sign-unstable) | +1.5 / +5.3 pp OOS on 1h, but −2.0 to −3.2 pp IS. The 5m deficits vanish under a time-of-day-matched baseline. |
| H2 confirmed sweep-and-reclaim → reversal | **No** | R3 edge +1.2 pp (1h OOS, CI +0.2/+2.3) but −1.0 pp (5m OOS, CI −1.9/−0.2). R3 − W = +0.55 / −0.10 pp. Min Holm p = 0.11. The raw reversal gap (R3 30% vs wick-only 19%) is entirely geometry. |
| H3 proximity × HTF structure alignment | **No** | ΔBrier +0.26 (1h) and −1.87 (5m), both CIs include 0. Aligned-vs-counter coefficient −0.009 (1h, p = 0.90) and +0.064 (5m, p = 0.34). |
| H4a FVG as target (isolated, beyond structure) | **No** | Edge vs random level +1.4 pp (1h OOS, CI −0.6/+3.2) and −1.7 pp (5m OOS, CI −3.4/−0.1). IS was −1.5 / −0.9 pp. |
| H4b opposing untouched FVGs as path barriers | **No** (pooled 1h coefficient yes, BTC only; skill no) | 1h coefficient −0.105 per FVG (p = 0.0014, Holm 0.003; week-clustered p = 0.010). It survives the touched-FVG control and has the same sign in an OOS refit. **R10: it comes entirely from BTC. CME-only 1h is +0.053 (p = 0.36).** OOS ΔBrier +0.58 [−3.42, +4.51]. 5m coefficient −0.028 (p = 0.32). |
| H5 lifecycle: repeated touches | **No** | Touch counts add no OOS skill (ΔBrier −0.16 / −0.27). Break-after-touch rates are flat in k (73-88% where n ≥ 16), and the signs flip between IS and OOS. Touches ≥ 3 are rare (n = 20 / 16 IS). |
| H6 ranking factors beyond distance + volatility | **No factor passes on both TFs** | Only session (time of day) is large, and only on 5m (+55.7, ΔAUC +0.018, Holm p < 1e-4); on 1h it is +0.98 (p = 0.039, Holm 0.63). On 5m, lvr² (+4.3) and stack (+2.1) are positive while their 1h signs are wrong. Kind, age and freshness slightly HURT on 1h. |

A null result here is the finding. Distance in ATR plus the volatility regime carries the information. The structural
labels the DOL literature emphasises (prior-day extremes, sweep-and-reclaim, HTF alignment, FVGs, touch counts, the
session < day < week hierarchy) add nothing measurable out-of-sample beyond a random level at the same distance.

### B.1 H1 · Prior-day extremes

Decision points that qualified (PDH and PDL both untaken, close inside) are listed below. The race horizon is 2
trading days. Splits are 60/40 by trading day with purge and embargo. RaceSurface = P(near first | d_up, d_dn) from
≤ 6,000 IS random starts per dataset.

**H1a race (OOS pooled; IS edge in the last column)**

| TF | Event | Decisions / resolved | Near-first | RaceSurface | Geometry | Edge, day-block CI | Calendar CI | p | IS edge [CI] |
|---|---|---|---|---|---|---|---|---|---|
| 1h | E_open | 1476 / 1357 | 72.8% [70.4, 75.1] | 72.0% | 71.1% | **+0.85** [−1.31, +2.97] | [−1.58, +3.22] | 0.44 | −2.47 [−4.30, −0.68] |
| 1h | E_ny | 617 / 525 | 71.6% [67.6, 75.3] | 69.2% | 67.4% | **+2.43** [−1.02, +6.12] | [−1.00, +6.04] | 0.17 | +0.53 [−2.58, +3.70] |
| 5m | E_open | 342 / 324 | 73.8% [68.7, 78.3] | 75.9% | 75.1% | **−2.16** [−6.91, +1.87] | [−7.94, +2.49] | 0.34 | +0.94 [−2.17, +4.38] |
| 5m | E_ny | 126 / 111 | 71.2% [62.1, 78.8] | 71.1% | 70.7% | **+0.11** [−8.92, +8.27] | [−7.90, +8.88] | 0.98 | −2.37 [−9.51, +4.45] |

- Brier of P(PDH first), OOS. In every cell the surface and driftless geometry are within 0.002 of each other and ~0.07 better than 0.5:
  - 1h E_open: surface 0.1800, geometry 0.1795, 0.5 rule 0.2500.
  - 1h E_ny: 0.1814 / 0.1830.
  - 5m E_open: 0.1694 / 0.1694.
  - 5m E_ny: 0.1871 / 0.1885.
- **The "nearest-level-first" rule is right ~72% of the time. A random pair at the same distances is right just as often.**
  The rule is pure geometry; the PD label adds nothing to it.
- Sign consistency (OOS, 1h E_open): 5 of 6 datasets are positive (NQ −4.5, ES +1.4, YM +6.1, RTY +4.7, CL +5.7, BTC +0.2 pp), but none is individually significant.
  - 1h E_ny: 3 of 5 positive (CL had < 20 decisions).
  - 5m: only NQL has ≥ 20 OOS decisions per event (E_open −4.1, E_ny +1.1). The CME 5m files span 85 days, which leaves about 22 OOS days, so the 4-of-6 criterion cannot be met on 5m.
- Holm over the 4 primary tests: adjusted p = 1.00 / 1.00 / 0.70 / 1.00. **H1a: not supported.**
- Unresolved within 2 days, OOS observed vs surface: 7.9% vs 7.1% (1h E_open); 14.6% vs 18.3% (1h E_ny).
- The 1h pool is BTC-heavy: 981 of 1,357 resolved E_open decisions.

**H1b directional travel (sign of the move to the day's last close, toward the nearer extreme), OOS:**

| TF | Event | n | Accuracy [Wilson] | Calendar CI | vs PD-candle direction (paired diff) |
|---|---|---|---|---|---|
| 1h | E_open | 1476 | 50.2% [47.7, 52.8] | [47.3, 52.8] | +0.47 pp [−1.76, +2.71] |
| 1h | E_ny | 611 | 53.0% [49.1, 57.0] | [49.2, 57.3] | −0.16 pp [−5.56, +5.07] |
| 5m | E_open | 342 | 49.4% [44.2, 54.7] | [42.4, 55.3] | −1.17 pp [−5.56, +3.22] |
| 5m | E_ny | 126 | 52.4% [43.7, 60.9] | [41.8, 61.8] | +6.35 pp [−3.97, +16.67] |

- IS: 1h E_open 46.8% [44.7, 48.9], so in-sample the close moved AWAY from the nearer extreme (toward the mid) 53.2% of the time. This did not replicate OOS (50.2%).
- Other IS cells: 1h E_ny 47.5%, 5m E_open 50.5%, 5m E_ny 49.8%.
- **H1b: not supported.** Neither the toward-nearest reading nor its complement (mid-reversion) predicts direction.

**H1c single-level reach within 2 days (both levels of each decision; edge = hit − random-level P(reach)):**

| TF | Event | IS edge [CI] | OOS edge [CI] | Time-matched baseline (Part C D3), IS / OOS |
|---|---|---|---|---|
| 1h | E_open | −3.23 [−4.22, −2.14] | +1.47 [+0.19, +2.70] | −1.96 [−3.00, −0.96] / +2.66 [+1.43, +3.86] |
| 1h | E_ny | −0.02 [−1.61, +1.63] | +5.32 [+3.18, +7.19] | −0.39 [−2.05, +1.26] / +4.99 [+2.91, +6.92] |
| 5m | E_open | −2.74 [−4.79, −0.76] | −3.89 [−6.48, −1.18] | +1.67 [−0.39, +3.53] / +0.52 [−2.11, +3.14] |
| 5m | E_ny | −7.01 [−10.91, −3.20] | −9.82 [−14.18, −5.64] | +2.10 [−1.36, +5.79] / −0.23 [−4.62, +3.73] |

- The 5m deficits are a volatility-clock artifact of the all-hours random-start baseline: they disappear once the starts are taken at the same clock time.
- The 1h OOS excess is BTC-driven (BTC E_ny OOS +5.6 [+3.4, +7.9]) and has the opposite sign in-sample.
- **H1c: not supported** (sign-unstable).

### B.2 H2 · Sweep-and-reclaim and reversal (spec 4.6, 4.8)

Events are the first trade-through of a PD/PW/SES/SW pool, one per (bar, side), keeping the highest-ranked pool.

REV = the nearest opposite-side pool (0.25-8 ATR) is traded first within 60 bars; CONT = a new extreme beyond the
event extreme comes first; CONT = 1 − REV among resolved non-ties. The baseline is the RaceSurface probability that a
random-start path at the same (d_ext, d_opp) reaches the opposite distance first.

**Penetration rule = 1 tick (primary). Pooled.**

| TF | Class | OOS n / resolved | OOS REV [Wilson] | Baseline | OOS edge, day-block CI | Calendar CI | IS edge [CI] |
|---|---|---|---|---|---|---|---|
| 1h | W wick-only | 6931 / 6744 | 19.0% [18.1, 20.0] | 18.4% | +0.65 [−0.09, +1.46] | [−0.26, +1.47] | +0.14 [−0.50, +0.74] |
| 1h | R0 same-bar reclaim | 4015 / 3887 | 26.0% [24.6, 27.4] | 25.4% | +0.55 [−0.72, +1.72] | [−0.79, +1.94] | −0.39 [−1.41, +0.51] |
| 1h | **R3 confirmed reclaim** | 5495 / 5318 | 30.4% [29.1, 31.6] | 29.2% | **+1.20 [+0.16, +2.31]** | [+0.04, +2.42] | +0.24 [−0.58, +1.11] |
| 1h | R3M reclaim + MSS | 1349 / 1265 | 66.9% [64.2, 69.4] | 68.7% | −1.79 [−4.48, +1.00] | [−4.77, +1.20] | −1.18 [−3.53, +1.34] |
| 1h | ACC acceptance | 1450 / 1398 | 15.2% [13.4, 17.1] | 16.9% | −1.78 [−3.53, +0.01] | [−3.77, +0.26] | −0.47 [−2.09, +1.15] |
| 1h | **R3 − W** | | | | **+0.55 [−0.05, +1.20]** | [−0.11, +1.21] | +0.10 [−0.46, +0.66] |
| 5m | W | 9514 / 9314 | 11.8% [11.1, 12.4] | 12.7% | −0.89 [−1.47, −0.33] | [−1.47, −0.27] | −0.04 [−0.52, +0.45] |
| 5m | R0 | 5208 / 5074 | 16.5% [15.5, 17.6] | 17.8% | −1.23 [−2.22, −0.33] | [−2.18, −0.29] | +0.02 [−0.77, +0.78] |
| 5m | **R3** | 7511 / 7253 | 20.4% [19.5, 21.3] | 21.4% | **−0.98 [−1.86, −0.16]** | [−1.86, −0.10] | +0.00 [−0.69, +0.71] |
| 5m | R3M | 1465 / 1335 | 67.6% [65.0, 70.0] | 67.9% | −0.37 [−3.03, +2.14] | [−2.91, +2.45] | +0.74 [−1.39, +2.76] |
| 5m | ACC | 2081 / 1995 | 14.1% [12.7, 15.7] | 13.6% | +0.57 [−1.00, +2.14] | [−1.22, +2.30] | +0.79 [−0.32, +2.00] |
| 5m | **R3 − W** | | | | **−0.10 [−0.69, +0.45]** | [−0.65, +0.46] | +0.05 [−0.36, +0.48] |

- **Penetration ≥ 0.10 ATR variant (OOS):**
  - 1h: R3 +1.45 [+0.26, +2.61]; R3 − W +0.72 [+0.02, +1.46] (calendar CI [−0.03, +1.45]).
  - 5m: R3 −0.95 [−1.85, −0.04]; R3 − W −0.20 [−0.81, +0.41].
- **Per dataset, R3 (OOS, 1 tick):**
  - 1h: all 6 positive (NQ +3.5, ES +1.8, YM +4.3, RTY +2.4, CL +1.3, BTC +0.6), but none individually significant.
  - 1h IS: 4 of 6 positive, and CL is −4.9 [−8.7, −0.8].
  - 5m OOS: 5 of 6 negative (YM +3.3 [+1.5, +4.7] is the exception).
- **Exploratory split by HTF bias, R3 (1h):**
  - OOS: with-bias +1.76 [+0.11, +3.67], against-bias +0.65.
  - IS: with-bias −0.01, against-bias +0.80. The ordering reverses between IS and OOS.
  - On 5m both splits are −1.0 OOS.
- Holm over the 4 primary tests: adjusted p = 0.106 (R3 1h), 0.106 (R3 5m, wrong sign), 0.166 (R3 − W 1h), 0.74 (R3 − W 5m). **H2: not supported.**
- **Key reading (spec 4.8).** Raw reversal rates look like a strong confirmation effect: on 1h OOS, W 19.0% → R0 26.0% → R3 30.4% → R3M 66.9%.
  - They are almost exactly what a random path does at the same distances (baseline 18.4 → 25.4 → 29.2 → 68.7%).
  - A reclaim close puts price farther from the new extreme and closer to the opposite pool. An MSS close does so much more (median d_ext 3.3 ATR, d_opp 1.3 ATR).
  - The "reversal" is the geometry of where the decision bar closes, not information in the pattern.
  - Acceptance (ACC) shows a 1.8 pp continuation lean on 1h OOS (p = 0.053), but +0.6 on 5m. Inconsistent.

### B.3 H3 · Target proximity × HTF alignment

Rows are pool targets (SW/SES/PD/PW) at 0.25-6 ATR, sampled every 4th bar on 1h and every 12th on 5m.

BASE = natural spline of log d (4 df) + lvr + side + dataset intercepts. HTF bias comes from the last completed HTF
bar (trading day for 1h charts, clock hour for 5m), using L = R = 2 HTF pivots. Calendar block = 4 days (1h) and 2 days (5m).

| TF | H | IS n (hit rate) | OOS n (hit rate) | ΔBrier vs BASE [CI] | ΔAUC [CI] | IS aligned-vs-counter b (SE, p) | OOS raw hit: aligned vs counter |
|---|---|---|---|---|---|---|---|
| 1h | 60 | 160,154 (53.9%) | 99,798 (57.8%) | **+0.26 [−0.79, +1.31]**, p = 0.62 | −0.0002 [−0.0004, +0.0001] | −0.009 (0.073, 0.90) | 59.4% (d̄ 3.09) vs 56.3% (d̄ 3.24) |
| 5m | 60 | 68,852 (53.0%) | 45,128 (52.2%) | **−1.87 [−4.26, +0.45]**, p = 0.12 | −0.0008 [−0.0016, +0.0000] | +0.064 (0.067, 0.34) | 52.6% (d̄ 3.33) vs 51.8% (d̄ 3.50) |

- **Raw gap vs distance.** The raw aligned-vs-counter gap of +3.1 pp on 1h is explained by distance and side: aligned targets are closer, and with a mostly bullish bias they are mostly upside targets. Once distance is in the model, alignment carries nothing.
  - *R10:* the i.i.d. Wilson CIs printed for these raw rates in `models_results_*.txt` are about 6× too narrow for overlapping rows. For aligned on 1h, Wilson gives [58.96, 59.85]% and a 4-day calendar block gives [56.39, 62.27]%.
  - The raw gap is therefore not significant on its own. The report does not rely on those Wilson CIs.
- **Literal parametrisation (reference = "no bias"; Part C D5).**
  - 1h: aligned +0.468 (p = 0.027), counter +0.477 (p = 0.021).
  - 5m: −1.38 and −1.45.
  - The "no bias" group is the warm-up rows (1.15% of 1h IS, 0.06% of 5m IS), so these coefficients measure warm-up, not alignment.
- **Distance × alignment interaction:** ΔBrier −0.26 (1h) and −0.01 (5m). Proximity does not interact with alignment.
- **Per dataset (1h, 6 sets; 5m, 6 sets):** no ΔBrier CI excludes 0.
- **Secondary HTF definition (HTF close vs HTF EMA20, completed bar):**
  - 1h ΔBrier +4.65 [−0.04, +9.22] (p = 0.050), ΔAUC +0.0014 [+0.0000, +0.0026], IS coefficient +0.095 (p = 0.19).
  - 5m −0.03 [−0.36, +0.32].
  - Borderline on 1h only. It is secondary and not multiplicity-protected.
- **Secondary H = 20 bars:**
  - 1h ΔBrier +0.49 [+0.11, +0.86], but the aligned-vs-counter coefficient is −0.007 (p = 0.92). The gain comes from the warm-up dummy shifting the intercept toward the higher OOS base rate, not from alignment.
  - 5m +0.21 [−0.81, +1.18].
- **H3: not supported.**

### B.4 H4 · FVGs beyond structure

**(a) FVGs as targets** (untouched FVGs, near edge 0.25-6 ATR, outcome within 60 bars). Edge = rate − distance-matched
random level. "Touch" (≥ near edge, the pre-registered outcome) is compared with a ≥-rule surface. "Strict" (>) is
compared with the strict surface.

| TF | Split | IS n | IS touch edge [CI] | OOS n | OOS touch rate | OOS touch edge [CI] | OOS strict edge [CI] |
|---|---|---|---|---|---|---|---|
| 1h | all FVG | 25,717 | −1.94 [−3.79, −0.18] | 19,519 | 59.0% | +1.15 [−0.79, +3.12] | +1.03 [−0.90, +2.99] |
| 1h | overlapping a pool (≤ 0.25 ATR) | 4,733 | −3.80 [−7.45, −0.34] | 3,236 | 54.0% | +0.11 [−4.75, +4.51] | −0.04 [−4.93, +4.36] |
| 1h | **isolated** | 20,984 | −1.52 [−3.39, +0.28] | 16,283 | 60.0% | **+1.36 [−0.59, +3.19]** | +1.25 [−0.71, +3.09] |
| 1h | SW reference (strict) | 65,727 | +0.27 [−1.07, +1.58] | 42,001 | 54.5% | | +2.63 [+0.65, +4.32] |
| 5m | all FVG | 30,231 | −0.89 [−2.11, +0.29] | 19,462 | 57.4% | −1.62 [−3.26, −0.11] | −1.39 [−3.01, +0.12] |
| 5m | overlapping | 2,934 | −0.92 [−3.94, +2.00] | 1,689 | 51.5% | −0.84 [−4.60, +3.05] | −0.55 [−4.27, +3.35] |
| 5m | **isolated** | 27,297 | −0.89 [−2.15, +0.38] | 17,773 | 58.0% | **−1.69 [−3.38, −0.11]** | −1.47 [−3.16, +0.09] |
| 5m | SW reference (strict) | 54,488 | +0.65 [−0.25, +1.58] | 35,752 | 53.6% | | −0.00 [−1.20, +1.14] |

- Logistic on SW + FVG rows with the strict outcome, `BASE + is_FVG + is_FVG_isolated`:
  - IS coefficients: 1h is_FVG −0.084 (p = 0.23), isolated +0.066 (p = 0.36); 5m +0.000 (p = 1.00), −0.061 (p = 0.36).
  - OOS ΔBrier: −0.22 [−1.00, +0.60] (1h) and +0.39 [−0.70, +1.44] (5m).
- An FVG near edge is reached like a random price at the same distance. It is never better than a swing pool. **H4a: not supported.**

**(b) Opposing untouched FVGs as path barriers** (pool rows).

The reference model is BASE + 12-bar momentum + stack. The test adds the count of untouched opposing FVGs whose near
edge lies between price and the target. In IS, 31% (1h) and 38% (5m) of rows have at least one; the 95th percentile is 2.

| TF | IS coef per FVG (SE, p) | With touched-FVG control | OOS-refit coef (p) | OOS ΔBrier [CI] | ΔAUC [CI] |
|---|---|---|---|---|---|
| 1h | **−0.105 (0.033, 0.0014)**, Holm 0.003 | −0.099 (p = 0.003); touched −0.023 (p = 0.0002) | −0.090 (0.022) | +0.58 [−3.42, +4.51] | +0.0004 [−0.0008, +0.0016] |
| 5m | −0.028 (0.028, 0.32) | −0.024 (p = 0.38) | −0.037 (0.30) | +0.37 [−0.78, +1.57] | +0.0001 [−0.0003, +0.0006] |

- On pooled 1h the barrier coefficient is significant. Near p ≈ 0.55 it is about −2.5 pp per opposing FVG, in line with the study's −2 to −3 pp.
  - *R10 correction:* the pooled 1h rows are 78% BTC, and the coefficient comes from BTC alone.
    - BTC-only: IS −0.179 (p = 4e-6); OOS refit −0.094 (date-clustered p = 0.033, week-clustered p = 0.088).
    - CME-only 1h: IS +0.053 (p = 0.36), OOS refit −0.077 (p = 0.37). Every CME dataset alone is between −0.02 and +0.07.
    - With week clusters the pooled p is 0.010; a 20-day-block refit bootstrap gives [−0.189, −0.030].
    - So the effect is real on BTC 1h, and nothing supports it on CME index or energy futures. "Replicated" applied only to BTC.
- It is too small, and too collinear with distance (more FVGs lie in longer paths), to add measurable OOS skill. On 5m it is not significant.
- **H4b: not supported** under the pre-registered rule (both TFs, OOS skill). A direction-consistent weak effect exists on 1h.

### B.5 H5 · Lifecycle: repeated touches

A touch is an episode in which the bar extreme comes within 0.10 ATR without trading through. Episodes are separated by > 3 bars.

**(i) Reach model** (pool rows; reference = BASE + log age; touch dummies vs 0 touches):

| TF | IS coefs touch = 1 / 2 / 3+ (p) | OOS ΔBrier [CI] | OOS raw hit by touches 0 / 1 / 2 (mean d) |
|---|---|---|---|
| 1h | −0.03 (0.61) / −0.11 (0.67) / −0.16 (0.86) | −0.16 [−0.41, +0.08] | 57.2% (3.20) / 68.0% (2.60) / 65.4% (2.36), n = 94,785 / 4,886 / 127 |
| 5m | −0.04 (0.52) / −0.48 (0.09) / +0.32 (0.74) | −0.27 [−1.03, +0.56] | 51.7% (3.45) / 61.3% (2.85) / 55.9% (3.08), n = 42,839 / 2,149 / 136 |

The raw "touched levels get hit more" pattern is distance: touched levels are closer.

**(ii) Conditional break within 12 bars after the k-th touch** (6,230 1h events and 7,660 5m events with finite lvr):

| TF | Split | k = 1 | k = 2 | k = 3+ | Coef k = 2 (p) | Coef k = 3+ (p) |
|---|---|---|---|---|---|---|
| 1h | IS | 77.0% [75.6, 78.3], n = 3,761 | 73.0% [66.6, 78.7], n = 204 | 75.0% [53.1, 88.8], n = 20 | −0.19 (0.33) | −0.01 (0.99) |
| 1h | OOS | 79.1% [77.3, 80.8], n = 2,154 | 83.9% [72.8, 91.0], n = 62 | n = 1 (not estimable) | +0.37 (0.36) | not estimable* |
| 5m | IS | 81.6% [80.4, 82.7], n = 4,466 | 83.3% [78.2, 87.4], n = 252 | 87.5% [64.0, 96.5], n = 16 | +0.16 (0.35) | +0.56 (0.48) |
| 5m | OOS | 82.2% [80.7, 83.6], n = 2,709 | 77.5% [69.2, 84.1], n = 120 | 50% [15, 85], n = 4 | −0.30 (0.18) | −1.38 (0.14) |

\*The fitted value of +18.75 is quasi-separation on one event and is not a result.

- OOS predictive check (IS model with vs without the k dummies, scored on OOS touch events): ΔBrier −0.63 [−2.69, +1.48] (1h) and −2.02 [−4.62, −0.05] (5m). The k dummies make predictions slightly worse.
- Break rates are flat in k: 73-88% wherever n ≥ 16.
- **H5: not supported in either direction.** Repeated touches neither strengthen nor weaken a level measurably.
- Most levels never get a second touch: 77-82% of first near-touches are followed by a trade-through within 12 bars. The spec's warning (4.4) is borne out: touch count must not raise strength.

### B.6 H6 · Ranking factors beyond distance + volatility

Rows are pools plus FVGs. The calendar-date bootstrap uses 2,000 reps for Brier and 500 for AUC. Holm is applied across 22 tests.

**References first:**
- BASE vs per-dataset IS climatology: Brier skill **+17.3%** (1h, ΔAUC +0.229) and **+14.5%** (5m, ΔAUC +0.207).
- BASE vs a distance-only spline: ΔBrier **+59.8 [+33.1, +84.9]** (1h, BSS 2.9%, ΔAUC +0.017) and **+31.5 [+20.7, +41.8]** (5m, BSS 1.5%, ΔAUC +0.011). The volatility regime (lvr) is the second real factor.
  - *R10 check:* adding lvr is what produces this gain. Distance + lvr vs distance alone gives +57.8 (1h) and +31.2 (5m). Dataset intercepts and side add about 0.
  - Within data groups, OOS ΔBrier of BASE vs BASE without lvr:
    - 5m: NQL +30.1 [+20.7, +40.3] and CME 5m +34.7 [+6.4, +62.0].
    - 1h: BTC +77.0 [+58.9, +95.5], but CME 1h only +16.3 [−33.9, +57.2] (not significant on ~13 months of data).
  - The CME 1h IS coefficient (−1.52, se 0.24) has the same sign and size. The lvr factor is established on 5m and on BTC 1h; on CME 1h it is plausible but not yet confirmed OOS.
  - The lvr coefficient is −1.36 (1h) and −0.55 (5m). When ATR14 is high relative to ATR100, a target a given number of ATR14 away is reached LESS often, because volatility mean-reverts.
- BASE OOS AUC: 0.742 (1h) and 0.719 (5m).

| Factor (added alone to BASE) | 1h ΔBrier [CI] | 1h ΔAUC | 5m ΔBrier [CI] | 5m ΔAUC | Holm p (1h / 5m) | Pass both TFs? |
|---|---|---|---|---|---|---|
| Level-type hierarchy (SES/PD/PW/FVG vs SW) | −0.83 [−1.38, −0.23] | −0.0003 | +0.99 [−0.46, +2.34] | +0.0003 | 0.10 / 1.00 | No (1h worse) |
| log age | −1.19 [−2.14, −0.22] | −0.0003 | +1.23 [−0.59, +3.11] | +0.0004 | 0.29 / 1.00 | No |
| Freshness (log bars since last touch) | −1.14 [−2.03, −0.24] | −0.0003 | +1.18 [−0.64, +3.04] | +0.0004 | 0.27 / 1.00 | No |
| Touch count (0/1/2/3+) | −0.04 [−0.19, +0.10] | −0.0000 | −0.10 [−0.52, +0.35] | −0.0000 | 1.00 / 1.00 | No |
| Prior sweeps (24 bars) | +1.53 [−2.72, +5.73] | +0.0008 | +0.10 [−1.73, +2.16] | −0.0001 | 1.00 / 1.00 | No |
| Opposing untouched FVGs in path | −0.34 [−4.84, +4.16] | +0.0001 | +0.41 [−0.94, +1.99] | +0.0001 | 1.00 / 1.00 | No |
| Intermediate same-side pools (stack) | −1.90 [−4.59, +0.86] | −0.0002 | +2.11 [+0.63, +3.54] | +0.0007 | 1.00 / 0.088 | No |
| Volatility regime beyond BASE (lvr²) | −0.88 [−3.64, +1.61] | −0.0002 | +4.27 [+1.61, +6.73] | +0.0015 | 1.00 / 0.022 | No (5m only) |
| Time of day (session of decision bar) | +0.98 [+0.03, +1.90] | +0.0002 | **+55.71 [+37.83, +71.43]** | **+0.0178** | 0.63 / < 1e-4 | No (5m only) |
| Momentum toward target (12 bars) | −0.15 [−0.29, +0.01] | −0.0001 | −0.17 [−1.64, +1.56] | −0.0001 | 0.81 / 1.00 | No |
| HTF structure alignment | +0.18 [−0.65, +0.98] | −0.0002 | −1.44 [−3.12, +0.40] | −0.0006 | 1.00 / 1.00 | No |
| **ALL together** | −1.12 [−8.19, +5.50] | +0.0000 | +52.74 [+34.89, +68.49] | +0.0170 | n/a | n/a |

**IS coefficients worth noting** (date-clustered SE):
- Kind on 1h: PD −0.080 (p = 0.003).
- Kind on 5m: SES +0.136 (p < 1e-4), PD −0.145 (p = 0.02), PW −0.429 (p = 0.002).
  - The pre-supposed hierarchy session < day < week is not supported. On 5m, week and day levels are reached LESS than their distance implies, and session levels slightly more. On 1h it is a weak PD deficit.
- Prior sweeps: 1h −0.086 (p = 0.007) and 5m +0.063 (p = 0.04). Opposite signs.
- Stack: 1h +0.097 (p = 0.001), against the "intermediate pools block" story.
- Session on 5m: London +1.18, NY +0.54 vs Asia (logit). This is the intraday volatility clock: a 60-bar (5 h) window that starts in London or early NY contains the NY open, so an ATR14-scaled distance understates the coming range.
- *R10 robustness of these IS coefficients* (`out/r10/r10_coefs*.txt`):
  - Coarser clusters do not change the pooled conclusions. Under date, week and 20-day clusters, 1h PD, prior sweeps and stack keep p ≤ 0.01, and the 5m SES/PD/PW coefficients keep p ≤ 0.02.
  - On 1h, refit on CME rows only (no BTC), none is significant: PD −0.051 (p = 0.46), prior sweeps −0.160 (p = 0.07), stack +0.102 (p = 0.19). The 1h IS coefficients above describe BTC.
  - On 5m, the level-type signs (SES +, PD −, PW −) appear in both NQL and CME 5m. PD is reached less often than BASE predicts OOS in both groups: NQL 40.9% vs 46.3% (n = 1,369), CME 39.6% vs 48.5% (n = 472).
  - The 5m prior-sweeps coefficient is fragile (week-clustered p = 0.052).

**Stability and calibration:**
- ALL vs BASE per dataset is mixed on 1h: CL +38 and YM +27 are significant; RTY −19, NQ −8, ES −4 and BTC −3 are not.
- On 5m, ES +120, YM +100 and NQL +52 are significant, and CL −45 is significant. The 5m gain is the session clock.
- BASE OOS reliability: 1h ECE 0.035. Every decile is under-predicted by 1-6 pp, because the OOS base rate is 57.8% vs 53.9% IS (BTC 2021-25 vs 2016-21). 5m ECE 0.009 (well calibrated).
- By level type OOS (obs vs BASE prediction): 5m PD 40.6% vs 46.8% (n = 1,841); 1h SES 61.3% vs 56.9% (n = 41,835). The 1h gap matches the overall drift, so one curve serves all types within the drift, except 5m PD.

**Ranking vs probability.** Session and lvr are the same for every candidate at a given bar. They move the absolute
probability but cannot reorder simultaneous targets. Among candidates at one bar, the ordering information is distance
(and side); no per-target factor tested here adds to it OOS.

### B.7 Extension (exploratory): can one universal curve earn a probability label?

This is `transfer.py`, run after H1/H2 but before any H3-H6 transfer output was seen. Rows are pool targets; the
outcome is a strict trade-through within 60 bars. Each instrument's OOS rows are scored with four models:
- RAND: its own IS random-level surface, distance only.
- U2 leave-one-out: a compact curve `logit p = a + b1·ln d + b2·(ln d)² + c·lvr + e·side`, fitted on the OTHER instruments' IS rows.
- U2own: the same compact form on its own IS rows.
- BASEown: the spline BASE on its own IS rows.

| TF | Held-out | OOS n | Obs | Brier: RAND / U2-LOO / U2own / BASEown | CITL of U2-LOO | ECE of U2-LOO | AUC: U2-LOO vs BASEown | Brier U2-LOO − BASEown [CI] |
|---|---|---|---|---|---|---|---|---|
| 1h | BTC | 75,700 | 56.9% | 0.2112 / 0.2047 / 0.2035 / 0.2036 | +0.051 | 0.051 | 0.745 vs 0.746 | +0.0011 [−0.0024, +0.0043] |
| 1h | CL | 3,540 | 58.2% | 0.2082 / 0.1885 / 0.2035 / 0.2033 | −0.068 | 0.081 | 0.796 vs 0.739 | −0.0149 [−0.0294, −0.0037] |
| 1h | ES | 5,539 | 60.4% | 0.2145 / 0.2176 / 0.2176 / 0.2180 | −0.091 | 0.091 | 0.710 vs 0.679 | −0.0004 [−0.0177, +0.0149] |
| 1h | NQ | 5,150 | 61.8% | 0.2164 / 0.2188 / 0.2100 / 0.2099 | −0.104 | 0.104 | 0.709 vs 0.698 | +0.0089 [−0.0059, +0.0217] |
| 1h | RTY | 5,136 | 57.4% | 0.2252 / 0.2241 / 0.2231 / 0.2233 | −0.066 | 0.066 | 0.689 vs 0.677 | +0.0009 [−0.0134, +0.0132] |
| 1h | YM | 4,733 | 63.4% | 0.2070 / 0.2147 / 0.2089 / 0.2091 | −0.105 | 0.105 | 0.712 vs 0.703 | +0.0057 [−0.0050, +0.0165] |
| 5m | CL | 2,454 | 47.0% | 0.2206 / 0.2206 / 0.2194 / 0.2190 | +0.043 | 0.049 | 0.696 vs 0.705 | +0.0016 [−0.0006, +0.0033] |
| 5m | ES | 2,387 | 53.5% | 0.2229 / 0.2212 / 0.2244 / 0.2258 | +0.003 | 0.030 | 0.687 vs 0.682 | −0.0046 [−0.0098, +0.0008] |
| 5m | NQ | 2,296 | 53.1% | 0.2215 / 0.2196 / 0.2203 / 0.2202 | −0.001 | 0.034 | 0.694 vs 0.692 | −0.0006 [−0.0030, +0.0027] |
| 5m | NQL | 33,324 | 52.1% | 0.2188 / 0.2170 / 0.2161 / 0.2161 | +0.020 | 0.020 | 0.708 vs 0.710 | +0.0009 [−0.0007, +0.0022] |
| 5m | RTY | 2,267 | 55.1% | 0.2185 / 0.2146 / 0.2150 / 0.2149 | −0.022 | 0.034 | 0.713 vs 0.711 | −0.0003 [−0.0047, +0.0028] |
| 5m | YM | 2,400 | 53.4% | 0.2237 / 0.2202 / 0.2212 / 0.2209 | −0.008 | 0.022 | 0.695 vs 0.692 | −0.0007 [−0.0096, +0.0082] |

- **Ranking transfers across instruments.** The leave-one-out AUC is above the instrument's own model in 9 of 12 cases and within 0.01 in the other 3 (BTC 1h, CL 5m, NQL 5m).
- **Level does not reliably transfer.**
  - On 5m, the universal curve is calibrated within ±4.3 pp in level (ECE 0.02-0.05).
  - On 1h, it misses by 5-10 pp, because the pool is dominated by BTC 2016-21 and the base rate drifts across eras and assets.
  - Even an instrument's own 1h model misses its later period by 1-5 pp in level: BTC −4.7, YM −2.8 and CL −2.1 pp under; ES, NQ and RTY +1 to +2 pp over.
- **RAND, a pure distance-matched random-level lookup with no fitting to pools, differs from BASEown by −0.0035 to +0.0076 Brier.** It is significantly worse only on BTC 1h (+0.0076) and NQL 5m (+0.0027). Pools behave like random levels at the same distance; lvr adds the rest.

**Pooled compact coefficients** (IS, all instruments of the TF, date-clustered SE). H = 60 bars, d in chart-TF ATR14 units:

| TF | a | b1 (ln d) | b2 (ln d)² | c (lvr) | e (side) |
|---|---|---|---|---|---|
| 1h | +1.494 (0.038) | −1.019 (0.052) | −0.259 (0.031) | −1.341 (0.097) | +0.110 (0.037) |
| 5m | +1.548 (0.037) | −1.053 (0.058) | −0.174 (0.032) | −0.573 (0.045) | −0.007 (0.035) |

Illustrative values at side = 0 and lvr = 0:

| TF | d = 0.5 | d = 1 | d = 2 | d = 4 ATR |
|---|---|---|---|---|
| 1h | 0.89 | 0.82 | 0.66 | 0.40 |
| 5m | 0.90 | 0.83 | 0.68 | 0.44 |

At lvr = +0.3, the 1h values become 0.84 / 0.75 / 0.57 / 0.31.

### B.8 Multiple testing (all 44 primary tests; `out/primary_tests.txt`)

- **BH q < 0.05 across all 44 primary tests:**
  - H6 5m session (q < 1e-4);
  - H4b 1h barrier coefficient (q = 0.021);
  - H6 5m lvr² (q = 0.021);
  - H6 5m stack (q = 0.044);
  - H6 1h kind (q = 0.044, wrong sign: it hurts).
- Each of these is significant on one timeframe only. Every pre-registered pass rule requires both timeframes, or both a coefficient and OOS skill, so **no hypothesis passes**.
- *R10 sensitivity* (`out/r10/r10_blocks.txt`): I recomputed the BH list with week-clustered SEs for the H4b coefficient (p 0.0014 → 0.010) and 10-day calendar blocks for the 22 H6 tests.
  - Only **H6 5m session** stays below q = 0.05.
  - 5m lvr² (p = 0.0034) and 5m stack (p = 0.0041) move to q = 0.060. The 1h H4b coefficient (p = 0.010) and 1h kind (p = 0.013) move to q = 0.111.
  - Their effects are still there; they are marginal under the dependence correction. No verdict depends on them.
- Variants actually computed (descriptive, outside the primary families):
  - H1: 2 TFs × 2 decision points × 3 outcomes × (pooled + ≤ 6 datasets) × IS/OOS, plus 8 time-matched cells.
  - H2: 2 TFs × 2 penetration rules × 5 classes × IS/OOS × (pooled + ≤ 6 datasets), plus R3 − W and 2 bias splits per cell.
  - H3: 2 TFs × 2 HTF definitions × 2 horizons, plus an interaction and 12 per-dataset fits.
  - H4: 2 TFs × (3 splits × 2 outcome rules × IS/OOS + SW reference + 1 logit + 3 barrier models + 1 OOS refit).
  - H5: 2 TFs × (1 reach model + 2 break fits + 1 predictive check).
  - H6: 2 TFs × (11 single factors + ALL + 2 references + ≤ 6 per-dataset).
  - Extension: 2 TFs × ≤ 6 held-out sets × 4 models.

## Part C · Deviations from the pre-registration (both versions reported)

- **D1. RaceSurface grid floor (bug fix, 2026-11-28).**
  - v1 clipped distances below 0.05 ATR. That affected 7.1% of wick-only (W) and 2.8% of ACC sweep events whose close sat at or near the extreme, and it overstated their baseline REV.
  - v2 extends the grid to 1e-4 ATR (90 log-spaced points).
  - Effect: H1 changed by ≤ 0.03 pp. H2 changed by ≤ 0.1 pp, e.g. 1h OOS R3 − W went from v1 +0.60 [−0.00, +1.25] (p = 0.058) to v2 +0.55 [−0.05, +1.20] (p = 0.083).
  - The v1 outputs are kept as `out/*_v1.*`. No verdict changed.
- **D2. Calendar-date block bootstrap.** Added as a robustness CI alongside the pre-registered (dataset, day) blocks for H1/H2, so correlated index futures on the same date are resampled together.
  - H3-H6 use calendar-date blocks only. This is more conservative; for H1/H2 the two CIs differ by ≤ 0.4 pp.
- **D3. H1c time-of-day-matched baseline** (`h1_tm.py`). Added after the all-hours H1c result was seen (flagged by the interrupted first attempt). Both are reported; neither passes.
- **D4. H2 embargo.** Implemented as 60 bars + (ceil(60 / bars-per-day) + 1) days instead of ceil(H days) + 1 days. This is slightly larger, i.e. conservative.
- **D5. H3 coefficient parametrisation.**
  - Read literally, the pre-registration's "aligned coefficient" is against a "no bias" reference. That group is only the HTF warm-up (1.15% / 0.06% of IS rows), so the literal coefficient is uninformative.
  - The primary coefficient test was therefore taken as aligned vs counter. Both are reported in B.3.
  - The predictions and ΔBrier are identical under both parametrisations.
- **D6. H4a baselines.**
  - A.0 defined only a strict (>) random-level surface, but the pre-registered FVG outcome is a touch (≥). The touch outcome is now compared with a ≥-rule surface.
  - A strict FVG outcome against the strict surface is reported alongside. The FVG-vs-SW logistic uses the strict outcome for both, so the rules match; A.4 did not specify one.
- **D7. H5(ii).**
  - 25 of 6,255 (1h) and 9 of 7,669 (5m) touch events fall in the ATR100 warm-up (lvr undefined) and were dropped.
  - The OOS k = 3+ cell has n = 1 (1h) and n = 4 (5m), so the "same sign IS and OOS" check is not estimable for 3+. It fails regardless, on IS significance.
- **D8. H5(i) reference.** The ΔBrier reference is BASE + log age, so touch counts are tested "controlling for distance and age". A.5 did not name the reference.
- **D9. Feature transforms fixed at coding time, before any model output.** These are: log1p for prior sweeps, stack, age and freshness; momentum clipped to ±6 ATR; touch count capped at 3; the opposing-FVG count raw (as pre-registered).
- **D10. Data.**
  - 5m CME sets cover only Jan 20-Apr 15 2026, about 22 embargoed OOS days, so 5m OOS is ~74% NQL (Oct 2024-Dec 2025).
  - 1h pooled rows are ~76% BTC.
  - GC was excluded (not repaired), as pre-registered.
- **D11. Extensions not in Part A, all labelled exploratory:** the B.7 universal-curve transfer test; distance × alignment interaction; per-dataset skill; BASE vs distance-only and vs climatology; ALL-model calibration; per-kind calibration.

## Part D · Design implications for APEX (Draw Score and target-reach model)

1. **Draw Score core = distance in ATR (monotone, concave in ln d) plus the volatility regime.** The weights below are
   fitted in-sample (pooled compact fit, B.7), and their out-of-sample skill was checked. They are not themselves
   out-of-sample estimates (R10 wording correction):
   - distance: strongly negative, curved in ln d (b1 ≈ −1.0, b2 ≈ −0.17 to −0.26);
   - lvr = ln(ATR14/ATR100): negative, −1.3 on 1h and −0.6 on 5m.
     - The 1h value is ~78% BTC.
     - On CME 1h the IS coefficient is similar (−1.5), but its OOS gain was not significant (R10, B.6). Treat the CME 1h weight as provisional until more data confirm it.
   - on intraday charts with horizons that cross session boundaries: a **time-of-day volatility clock** (5m ΔAUC +0.018).

   The clock and lvr change the probability level of all candidates together; they do not reorder targets at one bar.
2. **Factors that must be NEUTRAL (zero weight; reason codes only):**
   - level-type hierarchy (session < day < week is not supported; on 5m PD/PW are reached less than distance implies);
   - age; freshness;
   - touch count (do not let repeated touches add strength, spec 4.4);
   - prior sweeps; stack of intermediate pools;
   - 12-bar momentum;
   - HTF structure alignment and HTF EMA alignment (the latter is borderline on 1h only, not replicated on 5m);
   - FVG-as-target type;
   - the "prior-day extreme" label;
   - side. The +0.11 on 1h is sample drift (BTC/indices bull market) and must not be hard-coded.

   The opposing-untouched-FVG barrier count has a negative coefficient on pooled 1h (about −2.5 pp per FVG) but no
   OOS skill.
   - *R10 correction:* that coefficient comes from BTC 1h only. On CME 1h it is +0.05 (p = 0.36), and on 5m −0.03 (p = 0.32).
   - Default: a reason code only (zero weight).
   - A tiny weight (logit −0.1 per FVG, capped at 2) is defensible only for crypto on ≥ 1h charts.
3. **Destination vs reversal (spec 4.8).**
   - A sweep, a sweep-and-reclaim (R0/R3) and reclaim + MSS earn **no reversal credit** beyond the race geometry. The
     post-event probability of reaching the opposite pool before a new extreme is what a random path does at the same
     (d_ext, d_opp).
   - The engine should compute post-sweep reversal odds from that geometry (the RaceSurface or the same compact curve
     applied to both legs), not from a pattern bonus.
   - The DOL v2 `liqEvt` reversal mapping must stay neutral.
   - Acceptance beyond the level is also neutral: its continuation lean is not consistent across TFs.
4. **Bias.** Prior-day levels give no directional-travel signal (H1b ≈ 50%). The DOL target must not set the
   directional bias, consistent with spec 25 ("Do not confuse a likely destination with an immediate entry").
5. **How the target-reach model can earn a probability label (spec 15):**
   - **Outcome.** Strict trade-through of the level price within H chart bars (default 60), from the close of the decision bar.
   - **Candidates.** Active pools (not yet traded) at 0.25-6 ATR.
   - **Model.** `logit p = a + b1·ln d + b2·(ln d)² + c·lvr` (+ a session-clock term on intraday TFs), with per-TF-group coefficients estimated offline (B.7 table).
   - **Ranking transfers; level does not.** The leave-one-out AUC matches own-instrument models, but the 1h level was off by 5-10 pp on unseen instruments, and an instrument's own model was off by 1-5 pp on its later period.
   - **Required before displaying "P(reach ≤ H)":**
     - an online calibration-in-the-large correction from the chart's own resolved candidates (a rolling intercept over the last N resolved targets);
     - a displayed rolling Brier/ECE;
     - if the rolling ECE exceeds a threshold (suggested 0.05) or fewer than ~200 targets have resolved, the label stays **"Draw Score"**.
   - On 5m-type intraday charts the universal compact curve was within ±4 pp (ECE ≤ 0.05) on all six held-out instruments, which is the strongest case for an earned label.
6. **Simplest adequate baseline.** A distance-only random-level lookup (RaceSurface) is within −0.004 to +0.008 Brier
   of the fitted model. Spec 25 ("when a simpler model performs better, prefer the simpler model") favours the compact curve over
   any multi-factor score. The ALL-factor model gave no OOS gain on 1h.

## Part E · Caveats

- **Sample.**
  - CME 1h covers ~13 months and CME 5m ~3 months.
  - The BTC 1h pool dominates 1h results, and NQL dominates 5m OOS.
  - Effects of 1-2 pp in per-dataset cells are below detection.
- **Dependence.** One row per (level, sampled bar) gives heavily autocorrelated rows. Calendar-date block bootstrap
  (4-day blocks on 1h, 2-day blocks on 5m) handles dependence up to the block length; longer-memory dependence would widen
  the CIs further.
- **Definitions are one reasonable choice each.** Untested alternatives:
  - pivots L = R = 5; FVG ≥ 0.10 ATR; touch band 0.10 ATR; break window 12 bars;
  - HTF pivots L = R = 2 on day/hour bars;
  - session boundaries ASIA [18, 02), LON [02, 08), NY [08, 18) ET.
- **Continuous-contract rolls** in the CME clone can create artificial sweeps. Segments are cut only on > 80 h holes; the index QC showed few > 4 ATR open gaps, and GC was excluded.
  - *R10:* the > 4 ATR QC misses interleaved contract months whose spread is smaller. A finer scan (`r10/r10_rollscan.py`: open jump > 1.5× median TR on 1h, > 3× on 1min, reversed within 3 bars) finds:
    - YM and RTY 1h: Jun 6-12 and Aug 29-Sep 12 2025 (IS);
    - ES 1h: Sep 3 2025;
    - YM and RTY 1min: Mar 15-18 2026, single minutes printed about 300 YM points / 16 RTY points below the market (the Jun-Mar spread), inside the 5m OOS window. RTY also has an event on Apr 3 2026.
    - The CL 1min hits are 1-4-tick noise, not rolls.
  - Excluding these windows changes no verdict:
    - H1 changes by ≤ 0.35 pp;
    - H2 changes by ≤ 0.06 pp pooled; YM 5m R3 goes from +3.3 to +3.8;
    - the H4b 1h coefficient goes from −0.105 to −0.112.
- **H1 race horizon** is 2 days; the 5m H1 sample is small (111-324 resolved OOS).
- **No trading costs apply.** These are outcome-prediction tests, not strategies.
- **Not run:**
  - equal highs/lows and cluster-level tests (E6 and the study cover parts of these);
  - monthly levels;
  - order-block targets;
  - walk-forward with more than one split (a single chronological 60/40 split was used).
    - *R10* re-ran H1/H2 with a 50/50 split; no verdict changes.
    - One cell moves: 1h R3 − W becomes +0.81 [+0.24, +1.38], excluding 0. H2 still fails, because 5m R3 stays negative (−1.50 [−2.34, −0.76]).
- **Pooled splits are chronological per dataset, not globally** (R10).
  - Pooled 5m IS contains CME rows from Jan-Mar 2026, while NQL OOS is Oct 2024-Dec 2025. Pooled 1h IS contains CME 2025, while BTC OOS is 2021-2025.
  - Refits within one data group (BTC, CME 1h, NQL, CME 5m) keep the lvr result on 5m and BTC, and the session result on 5m (NQL +54.7, CME 5m +60.5).

## Part F · Reproduction

- **Code:** `apex/validation/python/experiments/E3_dol_hypotheses/`.
- **Python:** `$SP/venv_E3_dol_hypotheses`, where `$SP` is the session scratchpad.
- **Run order:**
  1. `qc_data.py`
  2. `common_load.py` (caches levels)
  3. `check_levels.py` (asserts)
  4. `h1.py`
  5. `h1_tm.py`
  6. `h2.py`
  7. `cands.py`
  8. `models.py 1h`
  9. `models.py 5m`
  10. `transfer.py`
  11. `summarize.py`
- **Outputs in `out/`:**
  - `h1_results.{txt,json}`, `h1_tm_results.txt`, `h2_results.{txt,json}`;
  - `models_results_{1h,5m}.{txt,json}`;
  - `transfer_results.{txt,json}`;
  - `primary_tests.{txt,json}`;
  - v1 (pre-fix) copies as `*_v1.*`.
- Every random draw is seeded. Total runtime is about 10 minutes on one core.

## Red-team verification (R10)

- **Verifier and date:** R10 red team, 2026-11-28.
- **Scope:** every claim in Parts B-D and all the code in `apex/validation/python/experiments/E3_dol_hypotheses/`.
- **R10 files:** scripts in `r10/`; outputs in `out/r10/` (git-ignored).
- **Interpreter:** `$SP/venv_E3_dol_hypotheses`.
- **What R10 edited:**
  - Part A is untouched.
  - Corrections in Parts B-E are marked *R10*.
  - `qc_data.py` got a comment only. No E3 output changes.

### R10.1 What was reproduced

1. **Full re-run.** I re-ran pipeline steps 2-11 of Part F (every step except `qc_data.py`) from a clean copy, changing only the output path.
   - `h1_results`, `h1_tm_results`, `h2_results`, `transfer_results` and `primary_tests` are byte-identical to `out/`.
   - `models_results_{1h,5m}` differ only in their timing lines.
2. **Independent re-implementation** (`r10/r10lib.py`, `r10levels.py`, `r10_h1.py`, `r10_h2.py`; no import of `e3lib`).
   - It differs from E3 on purpose: its own loaders; ATR via `ewm` instead of an SMA-seeded loop; pivots by explicit loop; its own level construction and race.
   - Its random-level baseline is a Monte Carlo at the exact decision distances: 3,000 IS starts, a different seed, no grid and no interpolation.

   | Test (OOS, pooled; edges in pp) | E3 | R10 independent |
   |---|---|---|
   | H1a 1h E_open edge (decisions / resolved) | +0.85 [−1.31, +2.97] (1476 / 1357) | +0.81 [−1.31, +3.01] (1476 / 1357) |
   | H1a 1h E_ny | +2.43 [−1.02, +6.12] (617 / 525) | +2.34 [−1.20, +5.95] (617 / 525) |
   | H1a 5m E_open | −2.16 [−6.91, +1.87] (342 / 324) | −2.11 [−6.75, +2.02] (342 / 324) |
   | H1a 5m E_ny | +0.11 [−8.92, +8.27] (126 / 111) | +0.07 [−9.18, +8.43] (126 / 111) |
   | H1b accuracy: 1h E_open / E_ny / 5m E_open / E_ny | 50.2 / 53.0 / 49.4 / 52.4% | 50.2 / 53.0 / 49.4 / 52.4% |
   | H1c: 1h E_open / E_ny | +1.47 / +5.32 | +1.45 / +5.28 |
   | H1c: 5m E_open / E_ny | −3.89 / −9.82 | −2.99 / −9.18 |
   | H2 W edge: 1h / 5m | +0.65 / −0.89 | +0.60 / −0.90 |
   | H2 R3 edge, 1h (resolved n) | +1.20 [+0.16, +2.31] (5318) | +1.12 [+0.03, +2.25] (5318) |
   | H2 R3 edge, 5m | −0.98 [−1.86, −0.16] (7253) | −1.03 [−1.91, −0.19] (7253) |
   | H2 R3 − W: 1h / 5m | +0.55 / −0.10 | +0.52 / −0.13 |

   - Every count matches exactly. Edges agree within 0.1 pp, except the 5m H1c cells (0.6-0.9 pp).
   - That gap is of the order of the random baseline's own sampling noise (R10.3), and R10 used half as many starts. It changes no sign and no significance.
3. **Feature and outcome audit of the H3-H6 table** (`r10_features.py`).
   - I recomputed 2,000 rows from raw bars with explicit loops: 400 each from NQ 1h, YM 1h, BTC 1h, NQL 5m and ES 5m. Features used only bars ≤ t; the outcome used bars t+1..t+60.
   - Mismatches were 0 for: distance; hit60; the level existing by independent construction, with avail ≤ t and untraded at t; touch count; freshness; opposing-FVG count; stack; prior sweeps; and the 1h HTF bias.
4. **HTF on 5m** (`r10_htf5m.py`).
   - I recomputed the clock-hour bias from the last completed hour. It matches E3 on every bar of NQL, ES and CL.
   - A lookahead (current-hour) version agrees with it on only about 95% of bars, so the check would have caught a lookahead.
5. **Code read for leakage** (`e3lib`, `cands`, `h1`, `h2`, `models`, `transfer`).
   - Pivots enter at their confirmation bar (i + 5). Session, day and week levels enter at the last bar of their instance. FVGs enter at the close of their third bar.
   - A level is active from its avail bar up to, not including, its first trade-through.
   - Touches, freshness and prior sweeps count bars ≤ t only. The MSS check uses swings confirmed by the bar being tested.
   - HTF values come from the previous completed HTF bar.
   - ATR and lvr are causal, with no full-sample normalisation. Spline knots are IS quantiles.
   - Random-level surfaces use IS starts whose windows end before the OOS start.
   - IS rows are purged (t + H < OOS start) and OOS rows are embargoed. Outcome windows start at t + 1; momentum looks back 12 bars.
   - **No lookahead or leakage found.**
6. **Pre-registration.**
   - Part A is byte-identical to `out/prereg_snapshot.md`; I re-computed the SHA-256 (`5bec90bb…083b`).
   - Git commit `0b8c3c9` (2026-11-28 05:57 UTC) holds exactly that snapshot. It predates the first H3-H6 output (06:01), so git confirms that H3-H6 were pre-registered.
   - For H1/H2, the 2026-11-27 timing rests on `out/prereg_stamp.txt` alone, because those outputs were regenerated on 28 Nov.
7. **Deviation D1** is as stated: v1 to v2 moved pooled H1 edges by ≤ 0.03 pp and H2 edges by ≤ 0.09 pp.
8. **Data.**
   - The CME 1h and 1min files use UTC bar-open labels. The CME halt hour is empty at 21:00 UTC in EDT and at 22:00 UTC in EST, and the first minute after the halt is :00.
   - NQL stamps are ET bar-end times: the first stamp after the halt is 18:01 and the last before it is 17:00. E3's −1 min shift is correct.
   - The GC exclusion is supported: 173 (1h) and 221 (1min) open gaps > 4 ATR, of which 80 and 101 jump and come back.
   - Contract interleaving that E3's QC missed is in R10.2, item 5.
9. **Transfer claims (B.7)**, checked against `transfer_results.txt`, are correct:
   - the leave-one-out AUC is higher in 9 of 12 sets;
   - the level error is within ±4.3 pp on 5m and 5-10 pp on 1h;
   - RAND minus BASEown ranges from −0.0035 to +0.0076 Brier, and is significant only for BTC 1h and NQL 5m.
10. **Medians in B.2:** the 1h R3M decision bar has median d_ext 3.30 and d_opp 1.28 ATR, as stated.

### R10.2 Issues found and corrections

| # | Issue | Evidence (`out/r10/`) | Effect on verdicts | Corrected in |
|---|---|---|---|---|
| 1 | The "real, replicated" H4b 1h barrier coefficient comes from BTC only | CME-only IS +0.053 (p = 0.36), OOS refit −0.077 (p = 0.37); each CME set −0.02 to +0.07. BTC-only IS −0.179, OOS refit −0.094 (week-clustered p = 0.088). (`r10_models.txt`, `r10_coefs.txt`) | None; H4b already fails | B.0, B.4, D.2 |
| 2 | "lvr is the second real factor" holds on 5m and BTC 1h but is not shown on CME 1h | OOS ΔBrier from lvr: BTC +77.0 [+58.9, +95.5]; CME 1h +16.3 [−33.9, +57.2]; NQL +30.1 [+20.7, +40.3]; CME 5m +34.7 [+6.4, +62.0]. (`r10_models2.txt`) | None | B.6, D.1 |
| 3 | The 1h IS coefficients in B.6 (PD, prior sweeps, stack) come from BTC | CME-only: PD −0.051 (p = 0.46), sweeps −0.160 (p = 0.07), stack +0.102 (p = 0.19). (`r10_coefs.txt`) | None; descriptive only | B.6 |
| 4 | Date clusters and 2-4-day blocks are short for levels that persist for days; the marginal BH survivors are fragile | Week clusters move the H4b p from 0.0014 to 0.010. With 10-day blocks for H6, the BH survivors fall from 5 to 1 (5m session). (`r10_blocks.txt`) | None | B.8 |
| 5 | E3's QC (> 4 ATR gaps) missed contract interleaving with a smaller spread | YM/RTY 1h in Jun and Sep 2025 (IS). YM/RTY 1min on Mar 15-18 2026 (5m OOS): single minutes about 300 YM / 16 RTY points off. (`r10_rollscan.txt`) | None. H1 ≤ 0.35 pp, H2 ≤ 0.06 pp pooled, H4b −0.105 → −0.112 | Part E, `qc_data.py` comment |
| 6 | One 60/40 split only | With a 50/50 split no verdict changes. 1h R3 − W becomes +0.81 [+0.24, +1.38], but 5m R3 is −1.50. (`r10_h1_results.txt`, `r10_h2_results.txt`) | None | Part E |
| 7 | Edge CIs treat the random-level baseline as fixed | Surface bootstrap, R10.3 | See R10.3 | R10.3 |
| 8 | Pooled splits are chronological per dataset, not globally | Refits within one data group keep the lvr result (5m, BTC 1h) and the session result (NQL +54.7, CME 5m +60.5) | None | Part E |
| 9 | i.i.d. Wilson CIs printed for raw hit rates on overlapping rows | 1h aligned: Wilson width 0.9 pp vs calendar block 5.9 pp (6.6×); 3-4× on 5m | None; the tests use block bootstraps | B.3 |
| 10 | Wording: "weights justified by out-of-sample evidence" | They are IS-fitted coefficients whose OOS skill was checked | None | D.1 |
| 11 | The experiment's JSON summary (not this report) says the transfer Brier CI "includes 0 in 10 of 12 sets" | It is 11 of 12. Only CL 1h excludes 0, in favour of the transferred curve. | None | Noted here |

- No code bug changes any reported number.
- I found no centred windows, future pivots, unfinished HTF bars, full-sample normalisation, or overlap between feature and outcome windows.
- The variant list in B.8 matches the code paths.
- The post-hoc additions are disclosed: D3 (time-matched baseline), D5 (reparametrisation) and B.7 (transfer).

### R10.3 Uncertainty of the random-level baseline (new test)

E3's CIs resample the OOS decisions and events but treat the RaceSurface as fixed.
- **Method** (`r10_surface_unc.py`):
  - Rebuild each dataset's surface 30 times from a 3-day moving-block bootstrap of IS trading days, with the same ≤ 6,000-start rule and the same `RaceSurface` code.
  - Re-score the 8 primary H1a/H2 tests.
  - Combine the event SE (E3's bootstrap, recomputed exactly) and the surface SD in quadrature.

| Test (OOS pooled, pp) | E3 edge | E3 p | Event SE | Surface SD | Mean edge, bootstrapped surfaces | Total SE | p with surface |
|---|---|---|---|---|---|---|---|
| H1a 1h E_open | +0.85 | 0.444 | 1.10 | 0.20 | +0.82 | 1.12 | 0.451 |
| H1a 1h E_ny | +2.43 | 0.175 | 1.79 | 0.27 | +2.37 | 1.81 | 0.180 |
| H1a 5m E_open | −2.16 | 0.339 | 2.26 | 0.40 | −2.01 | 2.30 | 0.347 |
| H1a 5m E_ny | +0.11 | 0.980 | 4.37 | 0.36 | +0.26 | 4.39 | 0.980 |
| H2 R3 1h | +1.20 | 0.029 | 0.55 | 0.12 | +1.08 | 0.56 | 0.033 |
| H2 R3 5m | −0.98 | 0.027 | 0.44 | 0.15 | −0.90 | 0.47 | 0.035 |
| H2 R3 − W 1h | +0.55 | 0.083 | 0.32 | 0.02 | +0.53 | 0.32 | 0.084 |
| H2 R3 − W 5m | −0.10 | 0.740 | 0.29 | 0.04 | −0.08 | 0.29 | 0.742 |

- The baseline adds 0.02-0.40 pp of SD, which is small next to the event SE.
- With the surface uncertainty included, Holm within H2 is 0.131 for R3 on both 1h and 5m (E3: 0.106), and min Holm within H1a is 0.718 (E3: 0.699). No threshold is crossed.
- With bootstrapped surfaces the edges move slightly toward 0, so the fixed-surface estimates hide no effect.
- The 0.6-0.9 pp gap between E3 and R10 in the 5m H1c cells is of the same order as this sampling noise. R10 used half as many starts, and it does not change a sign or a verdict.

### R10.4 Verdict

**Confirmed with corrections.**

- **The headline is reproduced** two ways: exactly, by the full re-run; and independently, by the re-implementation (identical counts, edges within 0.1 pp).
  - No pre-registered pass rule for H1-H6 is met.
  - The main conclusion survives every R10 check. Distance in ATR carries the ranking information and the volatility regime shifts the level. Prior-day labels, sweep-and-reclaim, HTF alignment, FVGs, touch counts and the level hierarchy add nothing out-of-sample beyond a random level at the same distance.
  - The R10 checks were: a leakage audit of code and rows, roll-window exclusion, a second split, coarser dependence corrections, baseline uncertainty and refits within each data group.
- **Time of day on 5m is the most robust secondary result.** It holds on NQL alone (+54.7), on CME 5m alone (+60.5), in windows with no clock gap (+86.9), and at every block length tested.
- **The corrections narrow three secondary claims:**
  1. The H4b barrier coefficient and the 1h IS coefficients in B.6 describe BTC, not CME futures.
  2. The lvr gain is established on 5m and on BTC 1h, but not yet on CME 1h.
  3. Four of the five BH-significant secondary results are marginal under coarser dependence corrections. Only the 5m session effect survives all of them.
- **APEX design after R10:**
  - The Draw Score is distance (concave in ln d) plus lvr; treat the CME 1h lvr weight as provisional.
  - On intraday charts, add a session clock to the probability level only.
  - The opposing-FVG barrier count is a reason code; a tiny weight is defensible only for crypto on ≥ 1h charts.
  - Every other factor stays neutral, as Part D says.
  - On 5m, PD levels sit 5-9 pp below the curve OOS in both NQL and CME. That is a candidate for a later pre-registered test, not a weight now.

### R10.5 Reproduction (R10)

- Run from `r10/` with `$SP/venv_E3_dol_hypotheses/bin/python`, after the E3 pipeline (Part F).
- Independent re-implementation: `r10_h1.py` and `r10_h2.py` (they use `r10lib.py` and `r10levels.py`).
- Audits:
  - `r10_features.py`: feature and outcome audit;
  - `r10_htf5m.py`: 5m HTF bias;
  - `r10_rollscan.py`: roll and timestamp scan.
- Robustness:
  - `r10_models.py`: lvr decomposition, H4b clusters and subsets, the session effect in no-gap windows, Wilson vs block CIs;
  - `r10_models2.py`: lvr within data groups;
  - `r10_coefs.py` and `r10_coefs5m.py`: cluster-robust coefficients, and CME-only and NQL-only fits;
  - `r10_blocks.py`: block-length sensitivity and the BH list;
  - `r10_surface_unc.py 30`: baseline-surface bootstrap.
- Outputs go to `out/r10/*.txt`.
