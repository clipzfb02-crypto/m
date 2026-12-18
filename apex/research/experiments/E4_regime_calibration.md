# E4 · Volatility regime, trend regime and probability calibration (R6 + R8)

Key: `E4_regime_calibration`. Code: `apex/validation/python/experiments/E4_regime_calibration/`. Outputs: `.../out/` (git-ignored).

Status: PRE-REGISTRATION written 2026-11-27 ~09:55 UTC, before any result of this experiment was computed. The results section is appended below it later; nothing in this section is edited after the results are seen (any later change is listed in "Deviations from the pre-registration").

Status update 2026-11-28: the first attempt was interrupted by a usage limit after its scripts had run once. On resume the code was audited, two data defects were handled, the unregistered R4 changes were listed, the missing pre-registered pieces were added (R4 cross-market prior and grid design, Holm tables, OOS persistence), and everything was re-run. Sections 2-8 below hold the deviations, the results, the design implications, the caveats and the reproduction steps. Section 1 is unchanged.

**Summary.**
- Volatility states are real, persistent states. ATR-percentile states last 1.6-3.9× longer than in shuffled data. *(R10: the 3.9× is the raw ATR14 state on 5m, which partly follows the intraday session cycle; the time-of-day-deseasonalised state lasts 2.5-2.7× the null.)*
- Bollinger-bandwidth "compression" is barely more persistent than chance.
- The states carry only small out-of-sample information about the absolute next-20-bar range (best Hys-A definition per family R² 0.018-0.076; for the recommended ATR-percentile state 0.024 on 1h with a CI including 0, 0.071 on 5m and 0.000 on BTC), and none at 60 bars on 1h and BTC (5m keeps 0.028-0.037). *(R10 correction: the draft said "R² ≤ 0.085, none at 60 bars"; 0.085 was the raw, non-hysteresis 5m classifier.)* **R10 correction (second pass): on 5m this information is time-of-day seasonality, not a regime.** A table of the mean next-H range per 30-minute bucket alone gives R²(Ya) 0.27, and the state adds nothing reliable beyond it (incremental R² −0.005 to +0.017, all CIs include 0). On 1h at H = 20 the ATR and RV states do add 0.035-0.043 beyond the clock (unadjusted CIs exclude 0, Holm 0.27 / 0.06); at H = 60 nothing. See R10.2.
- Conditioning the hit-probability surface on the volatility state removes most of a ±4-8 pp state-specific bias on CME (about half of a larger one on BTC) and lowers log loss by 0.4-1.5%. It fails the pre-registered "marginal reliability falls" leg, because that metric cannot see state-specific bias, so R2 is **mixed**. *(R10: on intraday CME the regime rows and a time-of-day clock carry the same information. On 5m the clock alone (P1b) lowers log loss by 1.53% / 1.41% vs P0, at least as much as the regime rows, and adding regime rows on top of the clock changes log loss by −0.04% [−0.12, +0.04] / +0.07% [−0.08, +0.20].)*
- A single surface in a blended volatility unit, sqrt(ATR14·ATR100), does as well as or better than regime rows on 1h and BTC, and is simpler.
- Compression breakouts do not behave differently from expansion extensions in failure rate or follow-through (R3 **not supported**).
- On-chart calibration is feasible only with a shipped prior: per-bucket frequencies need about 100-150 resolved outcomes for ±10 pp when probes are sparse (random design), but about 400 or more when the ledger tracks fixed levels every bar (the pre-registered grid design, design effect 3.8-12.5), so sample size must be counted in bars, not probes. *(R10 correction: the draft gave only the sparse-probe figure.)* *(R10, second pass: the R4 log-loss CIs are bootstraps over streams, which treats the 4-6 CME symbols of one calendar period as independent. Resampled by calendar period, 1h has only 2 periods, so no 1h CI can be given, and several "CI excludes 0" counts in 5.4 shrink; see R10.3.)*
- Trend/range labels are no more persistent than on direction-randomised data, and do not set the sign of momentum vs reversion on CME. BTC ER is a near-miss after Holm (R5 **not supported**).

---

## 1. Pre-registration (frozen before results)

### 1.0 Common setup

Data (raw files; `apexdata.py` did not exist when this started):

- `1h` family: ES, NQ, RTY, YM 1-hour bars, 2025-03-21 to 2026-04-15, UTC timestamps (the daily halt is the missing 21:00/22:00 UTC hour).
  - GC 1H is excluded (the study found it corrupted).
  - CL 1H is included only if its roll-jump count passes the integrity check below; otherwise it is excluded and the check result is reported.
- `5m` family: ES, NQ, RTY, YM, CL, GC 1-minute bars (2026-01-20 to 2026-04-15) resampled to 5-minute bars, subject to the same integrity check.
- `btc` family: BTC 1-hour bars, 2016-2025.
- Integrity check: the count of bars with |open − previous close| > 4 × ATR14 or |close − previous close| > 6 × ATR14. A file with > 0.5% of bars flagged, or with any single jump > 15 × ATR14, is reported and excluded from that family.
- Time of day: the America/New_York clock (exact DST via zoneinfo) for CME, and UTC for BTC.

Indicators (all use bars ≤ t only):

- ATR14 = Wilder RMA of the true range. ATR100 is the same with length 100.
- RV20 = population std of 20 log close-to-close returns.
- BBW = 4·stdev(C, 20)/SMA(C, 20).
- Percentile rank uses the Pine `ta.percentrank` convention: 100 × (# of the previous W values ≤ current)/W, with **W = 500**.
- TOD-deseasonalised ATR (intraday families only, the 4th definition): TR_t / mean(TR at the same TOD bucket over the trailing 20 sessions, excluding t), smoothed by RMA 14, then percentile-ranked. The buckets are 30 minutes (5m) or 1 hour (1h).

Hysteresis classifier (3 states: C = compressed, N = normal, E = expanded) on a percentile series p:

- Raw (no hysteresis): C if p < 20, E if p > 80, else N.
- Hys-A (the default, pre-registered as the APEX candidate): enter C at p ≤ 20, leave C at p > 30; enter E at p ≥ 80, leave E at p < 70; minimum dwell 5 bars.
- Hys-B (wide): enter 15/85, exit 35/65, dwell 10.

Splits:

- Chronological: in-sample (IS) is the first 60% of each series after a 600-bar warm-up; out-of-sample (OOS) is the remaining 40%.
- IS samples whose horizon reaches into OOS are purged (embargo H bars).
- All model fitting uses IS only. All headline numbers are OOS; IS numbers are reported separately.

Horizons: **H = 20 and H = 60 bars** for every family (spec 14: 20-120 bars, default 60).

Uncertainty:

- Moving-block bootstrap over calendar-day blocks for intraday CME (pooled CME families cluster by calendar day across symbols, the conservative choice), and over 24-bar blocks for BTC. Block length is at least H. 2,000 replicates; 95% percentile CIs.
- Wilson CIs for proportions.
- Holm correction within each research question's primary family of tests.

Random-walk nulls:

- Sign-flip null: random signs on close-to-close returns, bar shapes kept. It keeps volatility clustering and destroys direction.
- Shuffle null: bars permuted. It destroys both.

### R1 · Volatility-regime classification

- Hypothesis R1: all three volatility definitions (ATR-pct, RV-pct, BBW-pct; plus TOD-deseasonalised ATR-pct intraday) give persistent states that carry OOS information about the next-H realised range, and hysteresis cuts switching with little information loss.
- Outcomes:
  - Y = log(FwdRange_H / ATR14_t), primary (engine units).
  - Ya = log(FwdRange_H / ATR100_t), secondary (absolute level).
  - FwdRange_H = max(High[t+1..t+H]) − min(Low[t+1..t+H]).
- Metrics:
  - Persistence: mean dwell (bars), switches per 1,000 bars, P(state_{t+H} = state_t).
  - Information: OOS R² = 1 − MSE(state-mean model)/MSE(pooled IS mean), with means fitted IS. A continuous comparator is a linear fit on the raw percentile.
  - Persistence and information are compared with the shuffle null.
- Baseline: the pooled IS mean.
- Pass: OOS R² > 0 with the 95% block-bootstrap CI excluding 0 (Holm over the 3-4 definitions × 2 horizons per family). Hysteresis "costs little" if Hys-A keeps ≥ 80% of the Raw R² while cutting switches by ≥ 50%.
- Variants: 4 definitions × 3 classifiers × 2 horizons × 2 outcomes per family.

### R2 · Does the volatility regime improve calibration of "level reached within H"?

- Probes: at every bar t (stride 1 for 1h and BTC, stride 2 for 5m), levels at d ∈ {0.5, 1, 1.5, 2, 3, 4, 6} × ATR14_t above and below C_t.
  - Outcome y = 1 if max(High[t+1..t+H]) ≥ C_t + d·ATR14_t (up), or min(Low) ≤ C_t − d·ATR14_t (down).
  - Sides are pooled (direction-free).
- Models (empirical first-passage surfaces fitted IS):
  - P0 pooled: survival of the normalised excursion e = excursion/ATR14_t.
  - P1 regime: one survival per Hys-A ATR-pct state, partially pooled toward P0 with m = 200 bar-equivalents.
  - P2 regime + TOD clock: as P1, with distances in clock-scaled units d/s_t.
    - s_t = sqrt(mean_{j=1..H} c[b(t+j)] / mean_{j=0..13} c[b(t−j)]).
    - c[b] = (IS mean of TR/ATR100_{t−1} in bucket b)², normalised to an IS mean of 1. Future bucket times are the real next bar timestamps, which Pine knows via `time(..., bars_back = -j)`.
  - Exploratory comparators: P1b (TOD clock alone), P3 (blended unit u = sqrt(ATR14·ATR100), the study's best non-clock design), P4 (blended + TOD).
- Metrics (OOS):
  - Brier score.
  - Log loss.
  - ECE (10 equal-width bins).
  - Reliability slope and intercept (logistic fit of y on logit p).
  - Murphy decomposition BS = REL − RES + UNC (10 bins).
  - ΔLL% and ΔBrier vs P0 with block-bootstrap CIs.
- Baseline: P0 (itself the study's distance-matched baseline, which is already near-calibrated).
- Pass:
  - P1 "improves calibration" if the pooled-family OOS ΔLL < 0 with the CI excluding 0 in ≥ 2 of 3 families at both horizons, AND the REL component falls.
  - The same rule applies to P2 vs P0 and P2 vs P1.
  - Holm over 3 comparisons × 3 families × 2 horizons.

### R3 · Breakout from compression vs extension in an expanded regime (spec 9)

- Event: the first close beyond the 20-bar Donchian channel.
  - Up break: C_t > max(High[t−20..t−1]) while C_{t−1} ≤ max(High[t−21..t−2]). Down breaks mirror this.
  - The state is the Hys-A ATR-pct state at t−1.
  - Secondary: a 50-bar channel.
- Outcomes (in the break direction):
  - fail5: a close back inside the channel (beyond the broken level) within 5 bars. Its distance-matched mirror null, ext5, is a close ≥ C_t + (C_t − level) within 5 bars, which is equally likely under a symmetric random walk.
  - failH: re-entry within H.
  - asym = (MFE_dir − MFE_opp)/u over H, with null 0.
  - net = dir·(C_{t+H} − C_t)/u.
  - u = ATR14_{t−1} (primary); u = sqrt(ATR14·ATR100) (secondary).
- Hypotheses:
  - R3a: fail5 differs between C and E states.
  - R3b: asym differs between C and E states.
  - R3c: in either state, fail5 − ext5 ≠ 0 (no edge = 0).
- Horizons: H = 20 primary, H = 60 secondary. IS and OOS reported separately.
- Pass: the C − E difference with the 95% CI excluding 0 in OOS for the pooled family, the same sign in IS, Holm over 3 families × 2 primary outcomes.

### R4 · Online calibration feasibility for Pine

- Stream simulation:
  - Independent streams of 3,000 bars (1h CME, 5m CME) or 5,000 bars (BTC), started at non-overlapping offsets.
  - Each bar issues probes at the R2 distance grid (sides pooled; one probe per side per bucket per bar, as an on-chart ledger would).
  - The forecast is made at t. The outcome resolves at the touch bar (hit) or at t+H (miss), and is applied only then.
- Pipelines:
  - (a) Beta-Binomial per distance bucket. Prior Beta(m0·p0(d), m0·(1 − p0(d))) with the Brownian reflection prior p0(d) = 2Φ(−d/(0.625·√H)) (σ_bar = ATR/1.6, the Brownian range constant). m0 ∈ {0 (raw, 0.5 until data), 10, 50}.
  - (b) The pooled surface from OTHER symbols of the same family (cross-market prior), then online binned recalibration (10 bins) or isotonic (PAV) in a bounded buffer of the last N = 1,000 resolved probes, applied once the buffer holds ≥ 200.
- Truth: the leave-stream-out hit rate per bucket (same symbol excluded period, plus same-family other symbols).
- Metrics vs the resolved-sample count n:
  - CE_truth(n) = the probe-weighted mean |p_model − p_truth| over buckets.
  - The prequential ECE.
  - The empirical 95% half-width of the per-bucket estimate across streams (1.96 × SD) vs the nominal Beta half-width.
- Readouts:
  - The n at which the median and the 90th-percentile CE_truth < 5 pp.
  - The n at which the empirical half-width < 10 pp.
  - The design effect.
- Recommendation: minimum-n rules for showing "probability" vs "Draw Score".

### R5 · Trend / range / transition classification

- Measures:
  - ER20 (Kaufman).
  - ADX14.
  - VR(q = 4, w = 96), with the Hurst proxy h = 0.5 + ln(VR)/(2 ln 4).
  - Each is percentile-ranked (W = 500). TREND: enter > 70, exit < 60. RANGE: enter < 30, exit > 40. Otherwise TRANSITION. Dwell 5. A Raw variant has no hysteresis.
  - Secondary: the absolute thresholds ER ≥ 0.40 and ADX ≥ 25.
- Stability: dwell, switches per 1,000 bars, P(same at t+H), each vs the sign-flip null.
- Outcome: y_h = sign(C_t − C_{t−20}) · (C_{t+h} − C_t)/ATR14_t. Positive is momentum; negative is mean reversion. h = 20 primary, h = 60 secondary.
- Hypothesis R5: E[y | TREND] − E[y | RANGE] > 0 OOS.
- Pass: the OOS difference > 0 with the CI excluding 0 in the pooled family, the same sign IS, and beyond the sign-flip null band (20 seeds). Holm over 3 measures × 3 families × 2 horizons.

### Number of variants (declared)

- R1: 4 × 3 × 2 × 2 per family.
- R2: 6 models × 2 horizons.
- R3: 3 states × 2 channels × 2 horizons × 2 units.
- R4: 3 priors + 2 recalibrators.
- R5: 3 measures × 2 classifiers (+ 2 absolute) × 2 horizons.
- All are reported; none is dropped for its result.

---

## 2. Deviations from the pre-registration, and exploratory additions

Each item below says what changed, why, and where both versions are reported. Nothing was dropped for its result.

| # | Pre-registered | What was done | Why | Effect |
|---|---|---|---|---|
| D1 | Integrity rule: exclude a file if > 0.5% of bars are flagged **or any single jump > 15 × ATR14** | GC 1H and CL 1H are excluded as registered. The 5m files and BTC are **kept**, although the 15 × ATR rule flags every one of them. | Each flagged 5m/BTC bar was inspected (`out/data_check2.txt`). They are Sunday 18:00 NY reopen gaps (2026-02-01, 03-01, 03-08, 04-12), one simultaneous 07:05 NY move on 2026-03-23 in five independent contract files, and two documented BTC events (2019-04-02 04:00 and 2023-08-29 14:00 UTC). Measured in 5-minute ATRs, a weekend gap is naturally > 15 ATR. The rule was miscalibrated for 5m bars, not the data. | **Strict-rule reading:** apply the registered rule literally and only the 1h family survives. Every result is reported per family, so the 1h rows are the strict-rule results. |
| D2 | (none) | **Bad-print repair** (`e4lib.repair_spikes`). An open or close more than 10 × ATR14 away from both the previous close and the next open, with those two prices within 3 × ATR14 of each other, is replaced by its neighbour; the high/low is clipped to match. | Two YM and two RTY overnight 5m bars carried single prints 305 and 313 points (YM) and 16 and 15.5 points (RTY) away while ES/NQ were flat and price was back on the next bar. This is a data error, not a market move. | 4 bars repaired in the used files (RTY_5m 2, YM_5m 2) and 5 in the excluded GC_1H. The log is in `out/repairs.json`. Only 5m results move, and only in the third decimal. Set `E4_NOREPAIR=1` to reproduce the unrepaired run. |
| D3 | R4 probes on the R2 grid (14 per bar) | **Both** designs are reported: the grid design (pre-registered, `--grid`) and a random design (2 probes per bar at log-uniform d ∈ [0.3, 6] ATR). | The draft had switched to the random design without recording it. Both are now run. The grid design reveals the within-bar correlation problem (5.4). | 5.4 reports both. |
| D4 | R4 pipeline (b): cross-market prior + online recalibration | Implemented as registered (XP, XP_BIN, XP_ISO). The draft had used only the analytic Brownian prior; that is kept as RAW/BIN/ISO. To avoid leaking common shocks, the cross-market prior uses only other-symbol streams whose issue span does not overlap the target stream. BTC uses the CME 1h family as a cross-asset prior. | Complete the registration. | 5.4. |
| D5 | R4 truth: leave-stream-out | Leave-stream-out (`pt_pop`) is primary. In-stream hindsight (`pt_in`) is secondary. The metric is the registered probe-weighted mean \|p − p_truth\|. | (as registered) | 5.4. |
| D6 | R1 persistence "out of sample" | Persistence is reported on all post-warm-up bars and on the OOS segment alone. | Thresholds are fixed percentiles, so nothing is fitted. Both are shown. | 5.1. |
| D7 | Dwell "minimum 5 bars" | The implementation blocks a new switch for 5 bars after a switch, so the shortest state lasts 6 bars, counting the entry bar. | Implementation detail | Hys-A dwell = 5 (10 for Hys-B) as coded. |

**Exploratory additions** (not pre-registered; labelled as such wherever they appear):
- E-a. **Conditional reliability REL_cond.** REL within volatility-state × probability-bin cells, with block-bootstrap CIs for ΔREL and ΔREL_cond (R2).
- E-b. **P5.** Blended unit plus regime rows (R2), and the P1-vs-P3 and P5-vs-P3 comparisons.
- E-c. **Extra online learners in R4.**
  - BB50c: cohort-delayed updates, where every outcome is applied at t + H.
  - BB50s: online split by volatility state.
  - OE50 / XP_OE50: a continuous prior shifted by a shrunk observed-minus-expected count per bucket.
- E-d. **R3 sign-flip null** for the fail-vs-extension mirror (`r3b_null.py`).
- E-e. **R5 robustness** (`r5b_robust.py`): a drift-adjusted outcome, the sign balance between states, and BTC by calendar year.

**Variants tried in total** (all reported):
- R1: 4 definitions × 3 classifiers × 2 horizons × 2 outcomes × 3 families = 144, plus 144 shuffle-null twins.
- R2: 7 models × 2 horizons × 3 families, with 11 pairwise comparisons per cell (3 primary).
- R3: 3 states × 2 channels × 2 horizons × 2 units × 3 families, 9 outcomes each.
- R4: 13 pipelines × 2 designs × 2 horizons × 3 families.
- R5: (3 measures × 2 classifiers + 2 absolute) × 2 horizons × 3 families = 48, plus 20 sign-flip seeds.
- Holm is applied only within each question's pre-registered primary family. Everything else is shown with unadjusted 95% CIs and must be read as exploratory.

## 3. Data used (after the audit)

| Family | Files | Period (UTC) | Bars per file | Notes |
|---|---|---|---|---|
| 1h | ES, NQ, RTY, YM 1H | 2025-03-21 → 2026-04-15 | 6,270 | 0 repairs. One 3.1-day hole (Easter 2025) in all four. |
| 5m | ES, NQ, RTY, YM, CL, GC (1-min resampled to 5-min, left-labelled) | 2026-01-20 → 2026-04-15 | 13,892-16,787 | 4 repairs. GC has fewer bars per day (190 vs 227). |
| btc | BTC 1H | 2016-01-01 → 2025-01-07 | 79,057 | 0 repairs. 616 jump-and-back pairs above 1.5% out of 4,312 big gaps; that is normal for BTC volatility, unlike GC's 452 of 747. |
| excluded | GC 1H | — | 6,067 | 747 gaps > 1.5%, 452 of them jump-and-back (two contract months interleaved), 2.1% of bars flagged. |
| excluded | CL 1H | — | 4,520 | Holes of 23.2, 10.0, 7.0 and 4.1 days, 28 jump-and-back pairs, and a 17.7 × ATR roll-like gap on 2025-08-10. |

*R10 addition (red team, 2026-11-28).* The "0 repairs" entries above are incomplete. The used files also contain **roll-week contract-month interleaving**: prints from two contract months alternate, so the price jumps by one calendar spread and back. The spread is only 0.6-0.8% of price, so neither the 4/6/15 × ATR rule nor the 1.5% jump scan sees it.
- YM 1H: 29 pairs of ±330-350 pts on 2025-06-08..10 and 2025-09-01..10.
- RTY 1H: 31 pairs of ±17-19 pts in the same weeks.
- GC 1-min (5m family): ~310 pairs of ±35 pts on 2026-01-20..27.
- RTY 1-min: 13 pairs of ±16 pts on 2026-03-15..18; YM 1-min: 3 pairs of ±305 pts on 2026-03-16..18 (the 4 "bad prints" repaired under D2 are part of these).

All the 1H episodes fall in IS. The GC episode falls mostly in the warm-up (Jan 20-22), with its last days (Jan 23 and 26) in IS. *(R10 second-pass correction: the RTY/YM 1-min episode of 2026-03-15..18 falls in the 5m **OOS** segment, which starts on 2026-03-13.)* `r10_roll_scan.py` lists them. A cleaned re-run (`E4_ROLLCLEAN=1`, R1/R2 on 1h and 5m, plus R3/R5 in the second pass) changes no research-question verdict. One tally changes: R1 on 1h goes from 0/8 to 1/8 passing cells (H = 60 ATR, R²(Y) 0.151 [0.036, 0.246], Holm 0.038). See R10.3.

- Split: IS = the first 60% after a 600-bar warm-up, OOS = the last 40%. IS samples whose horizon reaches OOS are purged.
- In calendar terms, OOS is roughly:
  - 1h: 2025-11 → 2026-04;
  - 5m: 2026-03-04 (GC) or 2026-03-12/13 (others) → 04-15;
  - BTC: 2021-06 → 2025-01.
- Time zones: CME timestamps are UTC; time-of-day buckets use America/New_York with exact DST (zoneinfo). BTC uses UTC.

## 4. Verification of the draft code (what was checked)

- **Lookahead.** Checked line by line:
  - `pct_rank` excludes the current value (Pine `ta.percentrank` convention).
  - The TOD-deseasonalised ATR uses only earlier same-bucket bars.
  - Every state used for an event at t is the state at t (R1, R2, R4) or t−1 (R3).
  - Outcomes use bars t+1..t+H only.
  - The R2 clock uses only the future bucket *schedule*, which Pine can read with `time(..., bars_back = -j)`. *(R10 note: the code takes the schedule from the realised next-H timestamps, so it also knows future holidays, early closes and data holes, which a session-based Pine projection may not. This is a mild lookahead in P2/P1b/P4 only. Those models are not recommended, so no conclusion depends on it.)*
  - The R4 learners use only probes whose resolution bar ≤ t.
- **Bugs fixed on resume.**
  - The integrity rule had been silently overridden (now D1).
  - R4 differed from the registration without saying so (now D3/D4).
  - The draft R4 isotonic truth did not pool ties: harmless for random distances, wrong for the grid design. It now pools ties.
  - No Holm tables or pass/fail evaluation existed; `summarize.py` now applies the registered rules mechanically.
- **Unit tests.** `rel_cond` and `boot_drel` were tested on a synthetic case. A state-blind forecast with correct mean gives REL_cond = 0.0088 and a state-aware one gives 0.0002, with CI(ΔREL_cond) = [−0.0097, −0.0077].

## 5. Results

### 5.1 R1: volatility-regime classification

**Persistence** (H = 20, OOS P(state at t+20 = state at t); shuffle null in brackets). The shuffle null destroys volatility clustering, so the excess over it is the market's contribution.

| Definition | 1h dwell / sw per 1,000 / P(same) | 5m | BTC |
|---|---|---|---|
| ATR14 pct, Hys-A | 20.1 (12.8) / 50.7 (78.0) / 0.646 (0.430) | 47.9 (12.4) / 21.3 (80.6) / 0.650 (0.420) | 30.8 (13.7) / 32.5 (73.1) / 0.602 (0.459) |
| ATR14 pct, Hys-B | 28.6 (20.2) / 35.5 (49.2) / 0.648 (0.400) | 60.5 (19.4) / 16.7 (51.6) / 0.681 (0.389) | 44.6 (21.2) / 22.4 (47.2) / 0.620 (0.428) |
| RV20 pct, Hys-A | 22.6 (18.1) / 44.2 (55.3) / 0.515 (0.374) | 34.5 (17.7) / 29.5 (56.6) / 0.571 (0.376) | 25.9 (18.4) / 38.6 (54.3) / 0.484 (0.384) |
| BBW pct, Hys-A | 16.0 (15.3) / 62.5 (65.6) / 0.464 (0.372) | 21.0 (15.0) / 47.9 (66.8) / 0.469 (0.391) | 18.8 (15.2) / 53.2 (65.9) / 0.453 (0.391) |
| TOD-deseasonalised ATR pct, Hys-A | 33.9 (13.1) / 29.5 (76.1) / 0.636 (0.433) | 33.9 (12.5) / 29.6 (79.7) / 0.616 (0.417) | 34.1 (13.7) / 29.4 (73.0) / 0.610 (0.454) |

- ATR-based Hys-A states (plain and TOD-deseasonalised) persist 1.6-3.9× longer than in the shuffle null (Hys-B ATR on 1h: 1.4×; RV Hys-A: 1.25-1.95×). *(R10: the shuffle destroys the intraday session cycle as well as volatility clustering. On 5m the raw ATR14 state (dwell 47.9, 3.9×) partly follows the session clock. The deseasonalised state's 2.5-2.7× is the cleaner measure of regime persistence.)*
- **Bollinger-bandwidth "compression" is barely more persistent than shuffled data**: dwell 16.0 vs 15.3 on 1h, 18.8 vs 15.2 on BTC. Its persistence comes mostly from the 20-bar window, not from the market.
- OOS P(same) differs from the full-sample value by a median 0.02 (max 0.07).

**Information about the next-H realised range** (OOS R² of the 3-state mean model vs the pooled IS mean, with day-block bootstrap CIs):
- Y = log(range_H / ATR14_t), the pre-registered primary in engine units.
- Ya = log(range_H / ATR100_t), the absolute level.

| Family, H | Best Hys-A R²(Y) [CI] | Shuffle-null R²(Y), same definition | Best Hys-A R²(Ya) [CI] | Null R²(Ya) |
|---|---|---|---|---|
| 1h, 20 | ATR 0.039 [−0.016, 0.091], Holm p 0.92 | 0.104 | TOD-ATR 0.053 [0.021, 0.081]; RV 0.039 [0.012, 0.064] | ≈ 0 |
| 1h, 60 | ATR 0.132 [0.009, 0.232], Holm p 0.16 | 0.149 | ≈ 0 (all CIs include 0) | ≈ 0 |
| 5m, 20 | ATR 0.064 [0.030, 0.094], Holm p 0.0007 | 0.113 | RV 0.076 [0.025, 0.121]; ATR 0.071 [0.021, 0.115] | 0.002-0.010 |
| 5m, 60 | ATR 0.119 [0.042, 0.188], Holm p 0.003 | 0.137 | RV 0.037 [0.010, 0.062] | 0.002-0.011 |
| BTC, 20 | ATR 0.060 [0.048, 0.073], Holm p < 1e-20 | 0.082 | TOD-ATR 0.018 [0.006, 0.030] | ≈ 0.001 |
| BTC, 60 | ATR 0.139 [0.116, 0.161] | 0.102 | ATR −0.025 [−0.039, −0.012] (IS state means do not transfer) | ≈ 0 |

**Verdicts (pre-registered rule: Hys-A R²(Y) > 0, CI > 0, Holm < 0.05):**
- R1 passes in 7/8 cells on 5m, 8/8 on BTC and 0/8 on 1h (four symbols over one year: 72 or 36 day-blocks).
- **That pass is not evidence of market regimes.** On shuffled bars, where no clustering exists, the same state model explains *as much or more* of Y in most cells (0.08-0.15). ATR14 is a noisy 14-bar estimate, so a high ATR14 percentile mechanically predicts fewer ATR14 units of future range. That is useful for the engine (its distances are in ATR14 units), but it is a statement about the unit, not about regimes. *(R10 qualification: the shuffle null here is one random draw per symbol. Over 10 shuffle seeds (`r10_null_seeds.py`) the null R²(Y) of one cell spans e.g. 0.055-0.134 (1h H=20 ATR). Real R²(Y) is below the 10-seed null mean in all 6 ATR/RV Hys-A cells at H = 20. It exceeds every null draw in 3 of the 6 cells at H = 60: 5m H=60 RV (0.111 vs max 0.074), BTC H=60 ATR (0.139 vs 0.127) and BTC H=60 RV (0.138 vs 0.081). So the pass is mostly mechanical at H = 20 and on 1h, but not entirely at H = 60.)*
- The genuinely regime-borne information is the absolute range Ya, where the null is ≈ 0. At H = 20 the best Hys-A definition reaches R² 0.053 (1h, TOD-ATR), 0.076 (5m, RV) and 0.018 (BTC, TOD-ATR); the ATR-percentile state that section 6 recommends gives 0.024 [−0.009, 0.055] on 1h, 0.071 on 5m and 0.000 [−0.012, 0.012] on BTC. At H = 60 it is gone on 1h and BTC (BTC ATR −0.025), but 5m keeps 0.028-0.037 (CIs exclude 0). These best-of-four figures are not multiplicity-adjusted. *(R10 correction: the draft said "R² 0.02-0.085 at H = 20, gone at H = 60"; 0.085 is the raw 5m classifier, and 5m H = 60 is not zero.)*
  - **R10 correction (second pass, pre-registered test T1, R10.2): "regime-borne" is wrong for intraday CME.** The shuffle null destroys time-of-day seasonality too, so beating it does not separate regime from session. Against a time-of-day baseline (the IS mean of Ya per bucket):
    - 5m: the baseline alone gives R²(Ya) 0.27 at both horizons, far above any state model. The ATR/RV state adds −0.005 to +0.017 (all CIs include 0), so the 5m Ya figures above are seasonal.
    - 1h at H = 60: seasonal (the baseline gives 0.022; the state adds −0.006 to +0.000).
    - 1h at H = 20: the only intraday cells with information beyond the clock. Incremental R² is 0.043 [0.000, 0.081] (ATR) and 0.035 [0.008, 0.060] (RV), unadjusted; Holm over the 8 T1 tests gives 0.27 and 0.06, so these fail the pre-registered rule.
    - BTC (UTC clock, weak seasonality) was not part of T1; its Ya information is ≈ 0 anyway.
- A linear fit on the raw percentile (column `lin R2(Y)` in `out/summary.txt`) beats the 3-state model in most cells (e.g. 1h H=60 ATR: 0.187 vs 0.132). Discretising costs information.
- **Hysteresis costs little: partly supported.**
  - Hys-A cuts switches by only 17-51%, against the registered ≥ 50%; only the TOD-ATR definition reaches it. Hys-A keeps 0.92-1.31 of the raw R²(Y) on 5m and BTC, but only −0.27 to 0.87 on 1h (where defined; −0.27 is BBW at H = 20).
  - Hys-B (15/85 enter, 35/65 exit, dwell 10) cuts switches by 54-68% for ATR, RV and TOD-ATR on 5m/BTC, and passes the registered rule in 11 of those 12 cells, keeping 0.91-1.46 of the raw R². The exception is 5m H=60 TOD-ATR, which keeps 0.70. On 1h Hys-B keeps only 0.23-0.67 and cuts 40-60%.
  - BBW never reaches a 50% cut (40-42%).
  - *(R10 addition.)* All of the "keeps x of the raw R²" figures above are on Y, which this section shows is mostly the mechanical ATR14-unit effect. On the regime-borne outcome Ya, Hys-B keeps only 0.30-0.72 of the raw R² for ATR and RV on 5m (e.g. 5m H20 ATR 0.085 → 0.052, H60 0.035 → 0.011) and 0.41-0.55 for RV and TOD-ATR on BTC H = 20; on 1h it keeps 0.77-1.38. Hysteresis does cost regime information. *(R10 second-pass corrections: on 1h the 0.77-1.38 covers ATR and RV at H = 20 and TOD-ATR at H = 20 (0.85); TOD-ATR at H = 60 keeps only 0.47. Per T1, the 5m Ya information is time-of-day seasonality, so on 5m this is lost session information, not lost regime information.)*

### 5.2 R2: does the volatility regime improve calibration of "level reached within H"?

Probes: 125,902 (1h), 262,500 (5m) and 439,082 (BTC) OOS probe-outcomes per horizon, each over 7 distances × 2 sides. Blocks: 72 / 37 / 1,308 day-blocks at H = 20.

**Primary comparisons, OOS** (ΔLL% with day-block bootstrap CI; Holm over the 18 primary tests; ΔREL and ΔREL_cond with bootstrap CIs, in 1e-4):

| Family, H | P1 regime vs P0 pooled | P2 regime+clock vs P0 | P2 vs P1 |
|---|---|---|---|
| 1h, 20 | −0.44% [−0.91, +0.03], Holm 0.41; ΔREL −0.02 [−1.6, +1.9]; **ΔREL_cond −10.1 [−20.4, −0.5]** | −0.72% [−1.49, +0.08], Holm 0.41 | −0.28% [−0.98, +0.42] |
| 1h, 60 | −0.87% [−1.70, −0.05], Holm 0.28; ΔREL −2.0 [−7.4, +2.3]; **ΔREL_cond −19.0 [−36.6, −0.6]** | −0.52% [−1.34, +0.36] | +0.35% [−0.21, +0.88] |
| 5m, 20 | **−0.81% [−1.22, −0.38], Holm 0.002**; ΔREL −0.2 [−0.7, +0.5]; **ΔREL_cond −16.2 [−23.8, −8.1]** | **−1.57% [−2.22, −0.92], Holm 2e-5**; ΔREL +1.3 [+0.2, +2.5] | −0.77% [−1.40, −0.13], Holm 0.16 |
| 5m, 60 | **−1.48% [−2.18, −0.82], Holm 2e-4**; ΔREL +0.2 [−1.7, +2.9]; **ΔREL_cond −36.3 [−52.3, −20.5]** | −1.35% [−2.54, −0.12], Holm 0.24 | +0.14% [−0.96, +1.36] |
| BTC, 20 | **−0.76% [−0.94, −0.58], Holm 2e-15**; ΔREL **+2.0 [+1.1, +2.9]**; **ΔREL_cond −14.7 [−18.1, −11.3]** | **−0.96% [−1.14, −0.78]** | **−0.20% [−0.24, −0.17]** |
| BTC, 60 | **−1.31% [−1.52, −1.07], Holm 2e-28**; ΔREL **+3.8 [+2.0, +6.0]**; **ΔREL_cond −31.8 [−37.7, −26.3]** | **−1.42% [−1.64, −1.19]** | **−0.11% [−0.14, −0.09]** |

**Calibration-in-the-large by volatility state, OOS** (observed − predicted, pp; C / N / E):

| Family, H | P0 pooled | P1 regime | P3 blended unit |
|---|---|---|---|
| 1h, 20 | +4.1 / +0.3 / −5.6 | −0.7 / +1.5 / −1.6 | −0.4 / +0.3 / −2.0 |
| 1h, 60 | +4.6 / −1.1 / −6.3 | −0.8 / −0.1 / −1.1 | +0.6 / −1.3 / −3.2 |
| 5m, 20 | +3.8 / +1.2 / −6.1 | +0.5 / +0.2 / −1.1 | −1.7 / +1.4 / −0.6 |
| 5m, 60 | +6.4 / +2.2 / −8.3 | +1.1 / +0.3 / −0.1 | +1.5 / +2.2 / −3.5 |
| BTC, 20 | +8.3 / +2.1 / −3.1 | +4.8 / +3.1 / −0.5 | +4.0 / +2.0 / +0.7 |
| BTC, 60 | +11.2 / +3.0 / −4.7 | +7.4 / +3.7 / −1.2 | +7.2 / +2.8 / −1.1 |

**Verdicts against the pre-registered rule:**
- **P1 vs P0: MIXED.**
  - The log-loss leg passes: dLL < 0 with Holm < 0.05 in 2/3 families at both horizons; 1h is in the right direction for all 4/4 symbols but underpowered.
  - The "REL component falls" leg fails. Marginal 10-bin REL fell in only 3/6 family-horizons, and rose significantly on BTC.
  - The exploratory conditional REL fell in **6/6 with every CI excluding 0**: by 71-95% on CME and 52-55% on BTC.
  - Reading: the pooled surface is calibrated on average but biased *within* volatility states. In 1h and 5m the bias is +3.8 to +6.4 pp in compression and −5.6 to −8.3 pp in expansion, replicating the study's tercile finding with hysteresis states. Regime conditioning removes 71-95% of that state-conditional bias on CME and about half on BTC. A 10-bin marginal reliability diagram averages states inside each bin and cannot see this, so the gain shows up as resolution (ΔRES +1.9e-4 to +2.8e-3).
  - Lesson for APEX: **audit calibration per regime, not only marginally.**
- **P2 vs P0 (regime + TOD clock): not supported.** It passes 2/3 at H = 20 but only 1/3 at H = 60.
- **P2 vs P1 (does the clock add to the regime?): not supported.** It wins only on BTC, by −0.1 to −0.2%. On 5m H = 20 the clock gains −0.77% but with lower slopes (0.92) and a large IS/OOS gap (IS LL 0.521 vs OOS 0.539), a sign of overfitting.
- *(R10 addition: the reverse question, "does the regime add to the clock?", read from the registered outputs; exploratory, unadjusted.)*
  - P2 vs P1b (regime rows added to the clock-only surface): 5m −0.04% [−0.12, +0.04] (H20) and +0.07% [−0.08, +0.20] (H60); 1h −0.04% [−0.34, +0.24] and −0.23% [−0.81, +0.33]; BTC −0.74% and −1.27% (CIs exclude 0).
  - P1b vs P0 (clock alone): 5m −1.53% [−2.15, −0.91] and −1.41% [−2.57, −0.18], at least as large as P1 vs P0 (−0.81%, −1.48%). On 5m H = 20, P1b and P2 have the best OOS log loss of the seven models (0.5390 / 0.5388 vs P1 0.5430, P3 0.5462), despite the IS/OOS gap.
  - The clock alone also removes 76-82% of the 5m state-conditional bias (REL_cond 17.2 → 4.1 and 38.4 → 7.1, in 1e-4), against 94-95% for P1.
  - Reading: on intraday CME, the volatility-state rows and the time-of-day clock carry largely the same information. The regime adds nothing measurable beyond the clock on CME and adds clearly only on BTC. This agrees with T1 (R10.2). "The clock adds nothing reliable" is true only given the regime rows; the converse holds equally on 5m.
- **Persistent BTC miscalibration.** BTC keeps a level error of +2.2 to +3.5 pp under every model: the 2021-2025 OOS period travels further, in ATR units, than 2016-2020. No static surface fixes this; it needs online recalibration (5.4).

**Exploratory (E-b): is a regime row better than a better unit?** ΔLL%, with CIs:

| Family, H | P1 regime vs P3 blended unit | P5 (unit + regime rows) vs P3 |
|---|---|---|
| 1h, 20 | +0.36 [+0.05, +0.68] (P3 better) | +0.19 [+0.01, +0.39] |
| 1h, 60 | +0.18 [−0.29, +0.64] | −0.06 [−0.56, +0.45] |
| 5m, 20 | −0.60 [−0.88, −0.31] (P1 better) | −0.12 [−0.24, −0.01] |
| 5m, 60 | −0.47 [−0.81, −0.14] (P1 better) | −0.27 [−0.60, +0.03] |
| BTC, 20 | +0.29 [+0.10, +0.50] (P3 better) | +0.09 [+0.01, +0.17] |
| BTC, 60 | +0.64 [+0.43, +0.86] (P3 better) | −0.10 [−0.18, −0.01] |

- The single-surface blended unit P3 is the better choice on 1h and BTC, and P1 on 5m.
- Adding regime rows on top of the unit (P5) changes log loss by only −0.27% to +0.19%.
- Following spec 25 ("prefer the simpler model"), **P3 is the default**, and regime rows are an option worth at most about 0.3%.

### 5.3 R3: breakout from compression vs extension in an expanded regime

Event: the first close beyond the 20-bar (secondary: 50-bar) Donchian channel. State = Hys-A ATR-percentile state at t−1. OOS events, N = 20: 683 (1h), 2,819 (5m), 1,899 (BTC).

**Primary, OOS, N = 20, H = 20, C − E** (Holm over 3 families × 2 outcomes):

| Family | fail5 C − E [CI], Holm | asym C − E (ATR) [CI], Holm | IS sign agrees? |
|---|---|---|---|
| 1h (C 186, E 164) | +0.021 [−0.120, +0.174], 1.0 | +0.36 [−1.04, +1.64], 1.0 | fail yes, asym no |
| 5m (C 897, E 608) | −0.008 [−0.093, +0.077], 1.0 | −0.31 [−1.11, +0.52], 1.0 | fail yes, asym no |
| BTC (C 645, E 363) | −0.005 [−0.068, +0.057], 1.0 | +0.72 [−0.14, +1.64], 0.68 | yes (IS −0.133 [−0.181, −0.088] for fail5) |

- **R3a and R3b are not supported.** No family shows an OOS difference between compression breakouts and expansion extensions in the 5-bar failure (re-entry) rate or in follow-through asymmetry.
- BTC's in-sample "compression breaks fail less" (−13 pp) did not replicate OOS (−0.5 pp).
- Across the 24 secondary variants (N = 50, H = 60, the blended unit, failH, net, mfe_x), only scattered cells exclude 0 (e.g. 5m N=50 H=60 failH +0.111 [+0.029, +0.184]), with inconsistent signs between IS and OOS.
- Raw MFE in ATR14 units is always larger after compression (e.g. +1.04 to +1.79 ATR at H=20). That is the ATR14-unit artefact from 5.1: it shrinks in the blended unit (mfe_b) and disappears against the same-state random-bar baseline (mfe_x CIs include 0).

**R3c, fail5 − ext5 within state** (mirror null = 0; OOS; Holm over 9):

| Family | C | N | E |
|---|---|---|---|
| 1h | +0.022 [−0.151, +0.238] | −0.051 [−0.194, +0.083] | +0.037 [−0.122, +0.211] |
| 5m | −0.079 [−0.160, +0.012] | +0.046 [−0.027, +0.124] | −0.015 [−0.104, +0.089] |
| BTC | **+0.090 [+0.033, +0.147], Holm 0.013** | **+0.098 [+0.041, +0.151], Holm 0.004** | **+0.165 [+0.071, +0.257], Holm 0.004** |

- **R3c is supported for BTC only.**
  - BTC Donchian breaks fail (close back inside within 5 bars) more often than they extend by the same distance, in every state OOS.
  - In the expanded state this replicates IS (+0.148 [+0.089, +0.212]); in the N state as well (+0.091). In the C state it does not (IS +0.007).
  - So "an extension in an already-expanded market tends to fail" holds for BTC IS and OOS, but OOS the compressed state fails too, so the C-vs-E difference is not reliable.
- The sign-flip check (E-d, 5 seeds) puts the BTC null at −0.076 to +0.042, so the mirror null is unbiased and the BTC excess is real.
- CME 1h and 5m show no breakout-failure excess.

### 5.4 R4: online calibration feasibility for Pine

Streams: non-overlapping 3,000-bar (CME) or 5,000-bar (BTC) segments, giving 8 (1h), 29 (5m) and 15 (BTC) streams.

**Error vs truth before any learning:**

| Prior | 1h | 5m | BTC |
|---|---|---|---|
| Analytic Brownian prior p0(d) = 2Φ(−d/(0.625√H)) (RAW), CE vs leave-stream-out truth | 4.2-5.9 pp | 1.2-2.4 pp | 0.9-2.5 pp |
| Cross-market prior (XP; other CME symbols, non-overlapping periods), CE vs leave-stream-out / vs in-stream truth | 0.3-1.1 / 0.8-2.8 pp | 0.3-0.6 / 1.2-2.3 pp | — |
| Cross-asset prior for BTC (CME 1h) | — | — | **4.4-5.7 pp** off |

**Resolved probes needed before the median (and 90th-percentile) stream error stays below 5 pp** (leave-stream-out truth; random design / pre-registered grid design):

| Pipeline | design | 1h H20 | 1h H60 | 5m H20 | 5m H60 | BTC H20 | BTC H60 |
|---|---|---|---|---|---|---|---|
| BB0 | random | 800 (1,600) | 800 (800) | 800 (1,600) | 800 (800) | 800 (6,400) | 800 (6,400) |
| BB0 | grid | 3,200 (3,200) | 3,200 (6,400) | 3,200 (3,200) | 3,200 (6,400) | 1,600 (51,200) | 3,200 (51,200) |
| BB50 | random | 25 (400) | 0 (25) | 0 (200) | 0 (400) | 0 (6,400) | 0 (6,400) |
| BB50 | grid | 1,600 (3,200) | 3,200 (3,200) | 1,600 (3,200) | 3,200 (6,400) | 800 (51,200) | 3,200 (51,200) |
| BB50c | random | 25 (400) | 0 (800) | 0 (0) | 0 (0) | 0 (6,400) | 0 (6,400) |
| BB50c | grid | 800 (3,200) | 3,200 (6,400) | 800 (3,200) | 3,200 (6,400) | 800 (51,200) | 1,600 (51,200) |
| OE50 | random | 0 (0) | 0 (0) | 0 (0) | 0 (200) | 0 (0) | 0 (0) |
| OE50 | grid | 1,600 (3,200) | 3,200 (3,200) | 1,600 (3,200) | 3,200 (6,400) | 800 (51,200) | 3,200 (51,200) |
| BIN | random | 800 (1,600) | 800 (800) | 800 (1,600) | 800 (3,200) | 800 (6,400) | 800 (6,400) |
| BIN | grid | never (never) | never (never) | never (never) | never (never) | never (never) | never (never) |
| ISO | random | 400 (1,600) | 800 (800) | 800 (1,600) | 800 (3,200) | 800 (3,200) | 800 (never) |
| ISO | grid | never (never) | never (never) | never (never) | never (never) | never (never) | never (never) |
| XP | random | 0 (0) | 0 (0) | 0 (0) | 0 (0) | 0 (100) | never (never) |
| XP | grid | 0 (0) | 0 (0) | 0 (0) | 0 (0) | never (never) | never (never) |
| XP_OE50 | random | 0 (0) | 0 (0) | 0 (0) | 0 (400) | 100 (200) | 400 (1,600) |
| XP_OE50 | grid | 1,600 (3,200) | 3,200 (3,200) | 1,600 (3,200) | 3,200 (6,400) | 800 (51,200) | 3,200 (51,200) |

Entries: resolved probes after which the median (90th-percentile) stream error stays below 5 pp. "never" = not reached within the stream (3,000 or 5,000 bars). In the random design a bar resolves 2 probes; in the grid design 14. Full tables, including the in-stream truth, are in `out/summary_r4.txt`.

**Key readouts:**

1. **Count bars, not probes.**
   - In the grid design (14 correlated probes per bar), every learner passes through a bad patch at 100-3,200 resolved probes (bars ~20-200), with CE 5.5-12.7 pp, before converging. One move resolves all 14 levels at once, and early hits resolve faster than misses. Even XP_OE50, which starts from a near-perfect prior, is pushed above 5 pp there.
   - In bar terms both designs agree. A learner needs **~200-600 bars** of resolved history to settle below 5 pp, and ~2,400 bars to reach ~1-2 pp.
   - When the prior is already within ~2 pp (5m, and BTC with the Brownian prior), learning barely helps within a 3,000-5,000-bar chart. At H = 60 no learner beats it reliably: OE50 vs RAW is +0.58%/+0.85% log loss on 5m and +0.08%/+0.23% on BTC (random/grid); the only point-estimate gains are BB50c −0.04% and BB50s −0.08% [−0.80, +0.40] on BTC in the grid design *(R10 second-pass wording fix)*. At H = 20 OE50 beats it modestly: −0.15%/−0.67% on 5m and −0.34%/−1.03% on BTC, with CE 0.3-0.5 pp below RAW only after ~2,300-4,100 bars (random design). Bucket-constant learners such as BB50 plateau at 2.7-3.7 pp, because they ignore distance inside a bucket. *(R10 correction: the draft said "no learner beats it".)*
   - The "~200-600 bars" figure is for the **median** stream. The 90th-percentile stream on BTC needs 3,200-3,700 bars (BB0/BB50, both designs).
   - A 1,000-*probe* recalibration buffer spans only ~70 bars in the grid design, which drives isotonic/binned recalibration to 15-30 pp error. **Buffers and minimum-n rules must be defined in bars, or in independent events.**
2. **Online isotonic or 10-bin recalibration is not worth it on-chart.**
   - It is worse than its own prior in log loss in **48 of 48 comparisons** (4 recalibrators × 6 family-horizons × 2 designs), by +0.14% to +20%. *(R10: 48/48 are point estimates. In 3 of them, all BTC random-design XP-based cells, the CI includes 0: XP_BIN H20 +0.41 [−0.18, +0.89], XP_BIN H60 +0.14 [−0.86, +0.93], XP_ISO H60 +0.87 [−0.30, +1.80]. The 48 comparisons share data and are not independent.)*
   - It never drops below ~3.6 pp CE (random design) or ~5-10 pp (grid design).
3. **A shrunk observed-minus-expected shift on a continuous prior (OE50) is the robust learner.**
   - It is never worse than its prior by more than 0.85% log loss.
   - It beats a bucketed Beta-Binomial (BB50) by 0.44-0.75% log loss in the random design (CIs exclude 0), and ties it in the grid design. *(R10: with the period-cluster bootstrap the CIs still exclude 0 on 5m (5 periods) and BTC (15); 1h has only 2 calendar periods, so its −0.69% / −0.52% is a point estimate.)*
   - It repairs a wrong prior: for BTC with the cross-asset prior, XP_OE50 vs XP is −0.93% / −1.39% log loss (random) and −1.25% / −1.18% (grid).
4. **A good shipped prior beats any amount of on-chart learning available in practice.**
   - On CME, XP (no learning) has the best log loss of all pipelines in both designs. The online shift costs +0.33% to +1.32% there, because it adds noise to an already-right prior.
   - When the prior is wrong (BTC), the shift is essential.
   - Implication: ship research surfaces per asset class, and enable the online shift only when the chart's asset class has no validated surface, or when the on-chart audit flags drift.
5. **Cohort-delayed updates (BB50c)** remove the early-resolution bias: Δ log loss vs BB50 = −0.01% to −0.33% in the grid design (CIs exclude 0 in 5/6 cells), −0.09% to +0.05% in the random design. They halve n* on 1h/5m H=20 (grid 800 vs 1,600). Cheap; adopt. *(R10: the "5/6" uses a bootstrap over streams. Over calendar periods the CI excludes 0 in 3 of the 4 testable grid cells: 5m H60 −0.33 [−0.40, −0.27], BTC H20 −0.02 [−0.04, −0.00] and BTC H60 −0.27 [−0.32, −0.22]. 5m H20 is −0.01 [−0.04, +0.02], and the 1h cells cannot be tested. The adoption advice stands, since the change is free.)*
6. **Online regime split (BB50s)** improves log loss over the state-blind BB50 by −0.12% to −0.51% over all probes (CIs exclude 0 in 6/12 cells), and by −0.19% to −0.69% after 800 resolved probes (10/12). *(R10: with the period-cluster bootstrap this is 4 of the 8 testable cells over all probes and 6 of 8 after 800 resolved probes; the 4 1h cells cannot be tested.)* This is consistent with R2, but every cell needs ~3× the samples, and on BTC it is the best pipeline in the grid design.

**Per-bucket uncertainty** (raw frequency of n_b consecutive resolved probes in one bucket):

| n_b | Nominal Beta half-width | Empirical half-width (1h / 5m / BTC, H20) | Design effect (range over families and H) |
|---|---|---|---|
| 25 | 15-17 pp | 18.7 / 20.3 / 19.0 | 1.35-2.09 |
| 50 | 10.7-11.7 pp | 13.2 / 13.6 / 13.3 | 1.30-1.86 |
| 100 | 7.5-8.3 pp | **9.6 / 9.4 / 9.6** (H60: 9.8 / 10.5 / 10.3) | 1.32-1.76 |
| 200 | 5.2-5.9 pp | 6.7 / 6.8 / 6.9 | 1.32-1.71 |
| 400 | 2.7-4.1 pp | 4.3 / 4.8 / 5.7 | 1.27-1.94 |

- A raw bucket frequency needs **≈ 100 (H = 20) to ≈ 150 (H = 60) resolved outcomes** for a ±10 pp 95% half-width. The design effect is 1.3-2.1, so a nominal Beta interval understates the width by 10-45%.
- *(R10 addition.)* The table above is the **random design** only, where a bucket receives a probe only every ~3.5 bars. In the **pre-registered grid design**, which is what a ledger tracking fixed levels every bar looks like, consecutive outcomes in a bucket overlap in time and the per-bucket design effect is **3.8-12.5**:

  | n_b | Nominal | Empirical half-width, grid design (range over families; H20 / H60) | Design effect |
  |---|---|---|---|
  | 100 | 8.2-8.5 pp | 17.8-21.4 / 22.7-30.2 | 4.9-11.4 |
  | 200 | 5.8-6.0 pp | 12.3-15.3 / 15.3-22.5 | 4.8-12.5 |
  | 400 | 4.1-4.3 pp | 7.9-8.5 / 11.0-12.9 | 3.8-8.4 |

  With a fixed-level ledger, ±10 pp therefore needs about **400 resolved outcomes per bucket (≈ 200 bars) at H = 20**, and more than 400 at H = 60. The "≈ 100-150" rule holds only for sparse probing.
- With an m0 = 50 prior the half-width against the population truth is about ±8-10.6 pp from n_b = 10.
- It is still ±3.6-7.5 pp (1.96·RMSE) at n_b = 400, and largest for BTC (6.6-7.5). That residual is real chart-to-chart and period-to-period variation; no per-chart estimate can beat it.

**Observed ECE readout on chart.** A perfectly calibrated forecast scored on a 500-probe window shows a median ECE of 4.4-4.8 pp (90th percentile 6.4-7.2) in the random design, and 8-11.5 pp in the grid design. Medians at other window sizes (random design):

| Window | Median ECE of a perfect forecast | 90th percentile |
|---|---|---|
| 1,000 probes | 2.8-3.3 pp | 3.7-4.8 pp |
| 2,000 probes | 1.5-2.4 pp | 2.0-3.8 pp |
| 4,000 probes | 0.8-1.5 pp | 1.1-2.4 pp |

An on-chart "calibration error" number below ~2,000 resolved outcomes (≈ 1,000 bars) is mostly noise.

*(R10 addition.)* The window table is for the random design (2 probes per bar). In the grid design (14 probes per bar) the floor of a perfect forecast is: 1,000 probes, median 5.5-8.7 pp (p90 8.8-18.0); 2,000 probes, 3.4-5.6 (6.3-11.4); 4,000 probes, 2.3-3.6 (4.0-6.6). An ECE gate must therefore be defined in bars (≥ 1,000 bars), not in resolved outcomes.

### 5.5 R5: trend / range / transition classification

**Stability vs the sign-flip null** (H = 20; 5 null replicates × all symbols). The real classifiers are **indistinguishable from direction-randomised data** for every measure, family and classifier:

| Classifier | Dwell, real (null) | Switches per 1,000, real (null) | P(same@20), real (null) |
|---|---|---|---|
| ER20 hysteresis | 8.6-9.1 (8.7-9.2) | 110-116 (108-115) | 0.32-0.33 (0.32-0.33) |
| ADX14 hysteresis | 19.1-20.3 (19.4-20.1) | 49-52 (50-51) | 0.43-0.45 (0.44-0.46) |
| VR(4, 96) hysteresis | 24.7-27.5 (26.8-27.8) | 36-41 (36-37) | 0.62-0.63 (0.63) |
| ER ≥ 0.40 / ADX ≥ 25 (absolute) | 4.2 / 14.3-14.7 | 231-241 / 68-70 | (all within ±0.03 of null) |

- **The persistence of a trend/range label is entirely produced by the indicator's own window and smoothing, not by the market.** Hysteresis lengthens dwell by the same amount on real and on randomised data. This extends the study's finding to hysteresis classifiers.

**Conditioning of momentum vs reversion.** Outcome: y = sign(C_t − C_{t−20})·(C_{t+h} − C_t)/ATR14; positive = momentum. Primary OOS TREND − RANGE, Holm over 18:

| Family | ER h20 | ADX h20 | VR h20 | ER h60 | ADX h60 | VR h60 |
|---|---|---|---|---|---|---|
| 1h | −0.09 [−0.55, +0.37] | −0.43 [−0.97, +0.12] | +0.23 [−0.34, +0.80] | −0.99 [−1.84, −0.09] | −1.13 [−2.03, −0.26] | +0.21 [−0.70, +1.18] |
| 5m | +0.01 [−0.31, +0.29] | +0.27 [−0.14, +0.64] | −0.32 [−0.72, +0.09] | +0.10 [−0.50, +0.70] | +0.53 [−0.29, +1.37] | −0.20 [−0.77, +0.33] |
| BTC | +0.35 [+0.09, +0.60], Holm 0.11 | +0.21 [−0.07, +0.48] | +0.10 [−0.18, +0.36] | +0.82 [+0.27, +1.38], Holm 0.06 | +0.68 [+0.04, +1.28], Holm 0.44 | +0.16 [−0.53, +0.86] |

- **R5 is not supported.** No cell passes Holm with IS sign agreement and clearance of the null band.
- CME 1h at h = 60 goes the *opposite* way OOS: trend states revert more, at −0.99 (ER) and −1.13 (ADX) ATR, Holm 0.40 / 0.20. The IS sign disagrees for ER (+0.23) and agrees but is not significant for ADX (−0.40 [−1.29, +0.49]).
- **BTC ER is a near-miss worth recording.**
  - The OOS effect clears the null band ([−0.18, +0.14] at h20) and the IS effect agrees (+0.33 [+0.13, +0.53]; h60 IS +0.83).
  - It survives the drift adjustment (OOS +0.34 / +0.78; E-e).
  - It is positive in 7 of 9 calendar years at h20 and negative in the bear years 2018 (−0.24) and 2022 (−0.38).
  - Holm p is 0.11 / 0.06, so it does not pass.
  - It is consistent with the literature (multi-hour trend persistence in crypto), but not strong enough to drive a forecast.

## 6. Design implications for APEX

**6.1 Volatility regime (descriptive state, for display, the ledger and calibration audits)**
- **Definition:** the percentile rank of ATR14 over the last W = 500 bars (`ta.percentrank(ta.atr(14), 500)`).
  - On intraday charts the TOD-deseasonalised variant is slightly better: TR / mean TR of the same time-of-day bucket over the last 20 sessions, RMA 14, then percentile. It has the longest dwell (34 bars vs a null of 13) and the best absolute-range R² on 1h. *(R10: on intraday charts this variant is the one that measures a regime rather than the session clock. The raw ATR14 percentile on 5m largely follows the session (T1, R10.2). If the label is meant to say "volatility regime", prefer the deseasonalised variant intraday.)*
- **Thresholds and hysteresis:** **Hys-B**. Enter COMPRESSED at ≤ 15th percentile and leave above the 35th; enter EXPANDED at ≥ 85th and leave below the 65th; minimum dwell 10 bars.
  - This halves switching relative to raw 20/80 cuts (to 17-22 switches per 1,000 bars on 5m/BTC) at no OOS cost in R²(Y) on 5m/BTC. *(R10 correction: R²(Y) is mostly the mechanical ATR14-unit effect. On the regime-borne absolute range Ya, Hys-B keeps only 0.30-0.72 of the raw R² on 5m ATR/RV and 0.41-0.55 on BTC RV/TOD-ATR, so the stability is bought with real information. Hys-B remains a reasonable display default, but this is not "free".)* *(R10 second pass: on 5m that Ya information is time-of-day seasonality (T1), so what Hys-B gives up there is session information.)*
  - On 1h-like samples Hys-A (20/30, 80/70, dwell 5) loses less information.
  - Expose these as inputs, with Hys-B as the default.
- **Do not use Bollinger-bandwidth compression as a regime**: it is barely more persistent than shuffled data and carries the least information.
- **Treat the state as weak forecasting information.** It predicts the *absolute* range only at short horizons. The recommended ATR-percentile Hys-A state gives R²(Ya) 0.024 (1h, CI includes 0), 0.071 (5m) and 0.000 (BTC) at H = 20, and ≤ 0.03 at H = 60. A continuous percentile beats the 3-state discretisation. Feed the continuous percentile, not the label, into anything quantitative. *(R10 correction of "R² ≤ 0.085 at H = 20, ≈ 0 at H = 60".)* *(R10 second pass: the 5m 0.071 is session seasonality; a time-of-day table alone gives 0.27, and the state adds nothing beyond it. Beyond the clock, the state's absolute-range information is ≈ 0 everywhere except 1h at H = 20, where it is 0.035-0.043 but not Holm-significant. Any forecasting use should condition on time of day first.)*

**6.2 Probability engine ("level reached within H")**
- **Default:** one empirical first-passage surface in the **blended unit u = sqrt(ATR14 · ATR100)**, fitted offline per asset class and shipped as a table.
  - It removes most of the ATR14-unit state bias. Expansion-state CITL drops from −5.6 / −6.3 / −8.3 pp (1h H20 / 1h H60 / 5m H60) to −2.0 / −3.2 / −3.5.
  - It beats regime rows on 1h and BTC.
  - *(R10 caveats.)* P3 was an exploratory comparator, so choosing it as the default is a post-hoc choice. It loses to regime rows on 5m by 0.47-0.60% log loss, with CIs excluding 0. On three of four CME cells it leaves 2-4× the state-conditional reliability error of P1 (REL_cond 1h H60 7.6 vs 3.5, 5m H20 3.6 vs 1.1, 5m H60 8.4 vs 2.1, in 1e-4), and it still runs −3.2/−3.5 pp in the expansion state at H = 60. "Removes most" is accurate at H = 20; at H = 60 it removes about half.
- **Optional:** regime rows (Hys-A/B states, shrunk with m = 200), worth ≤ 0.3% log loss on top of the unit. Not recommended as default (spec 25).
- **Do not add the time-of-day volatility clock to the surface:** no consistent gain over the regime model, plus signs of overfitting on 5m. *(R10 caveat: this is one-sided. On 5m the clock-only surface P1b matches or beats the regime rows OOS (log loss 0.5390 vs 0.5430 at H = 20; 0.5514 vs 0.5510 at H = 60), and the regime rows add nothing on top of it (5.2). On intraday CME, either a regime row or a clock captures the same intraday effect. P3 alone captures neither on 5m (0.5462). The recommendation rests on simplicity and the slope/IS-OOS-gap argument, not on OOS log loss.)*
- **Calibration auditing:** split the on-chart ledger by volatility state, i.e. a conditional reliability table. A single marginal reliability diagram hides ±4-8 pp state biases (5.2).

**6.3 On-chart calibration (Pine pipeline)**
- **Prior:** the shipped research surface for the chart's asset class. Where no validated surface exists, use the analytic Brownian prior 2Φ(−d/(0.625·√H)) with d in ATR14 units, as tested here: it is within 1-6 pp of the truth before any learning. Using it with blended-unit distances is untested.
- **Learner:** a per-bucket shrunk observed-minus-expected shift, p = p_prior(d) + (K_b − E_b)/(m + n_b), with m = 50 and 7 distance buckets (edges 0.3, 0.75, 1.25, 1.75, 2.5, 3.5, 5, 6 ATR).
  - Apply each outcome only at t + H, even for early hits (cohort-delayed update).
  - Enable the shift by default only for asset classes without a validated surface, or after the drift audit fires. On CME with the shipped prior, the shift costs 0.3-1.3% log loss.
- **Do not implement online isotonic or 10-bin recalibration:** it was worse than its prior in 48/48 comparisons.
- **Count samples in bars:** n_eff = resolved outcomes ÷ levels tracked per bar, and keep at most one probe per bucket per bar.

**6.4 Minimum-n rules for "probability" vs "Draw Score"** (all counts are *resolved* outcomes, applied at t + H):

| Display | Condition |
|---|---|
| **Draw Score** (rank, no %) | Always available. It is the default whenever any rule below fails. |
| **"PoT ≈ xx%"** from the shipped surface | The chart's asset class and timeframe band have a validated surface (here: CME index futures intraday). The label shows the shipped number and a fixed uncertainty of **±8 pp** (conservative; the measured stream-to-population spread is ±3.6-7.5 pp at n_b = 400). |
| PoT from on-chart learning, other assets | n_b ≥ 150 resolved outcomes in the bucket (±10 pp at a design effect up to 2.1) **and** ≥ 500 distinct issue bars in the ledger (past the 200-600-bar instability) **and** observed ECE ≤ 6 pp over the last ≥ 1,000 resolved outcomes (noise floor median 2.8-3.3, p90 3.7-4.8). *(R10 correction: these figures assume sparse probing, about one probe per bucket every ~3.5 bars. For a ledger that tracks fixed levels every bar (grid design, design effect 3.8-12.5) use n_b ≥ 400 resolved outcomes spanning ≥ 200 bars per bucket at H = 20, more at H = 60, and compute the ECE gate over ≥ 1,000 bars: a perfect grid forecast shows a median ECE of 5.5-8.7 pp over 1,000 outcomes.)* |
| Calibration readout ("calibrated: ECE x pp") | Only with ≥ 2,000 resolved outcomes spanning ≥ 1,000 bars. Below that, show "not enough history". (The ≥ 1,000-bar clause is the binding one for a fixed-level ledger.) |
| Interval shown next to any % | ±1.96·sqrt(2·p(1−p)/n_b), using design effect 2, floored at ±5 pp. *(R10: design effect 2 is right only for sparse probing. A fixed-level ledger needs about 8 at H = 20 and 12 at H = 60, or n_b counted as distinct bars ÷ H.)* |

**6.5 Breakouts and trend regimes**
- No "compression breakout" bonus and no "expansion extension" penalty in the Draw Score: R3 found no OOS difference.
- An optional, asset-specific note is defensible only for BTC: 20-bar breakouts fail more often than they extend in every volatility state. It was measured on one asset, so it is a context note, not a signal.
- Trend/range labels are display-only, with stability equal to their window mechanics. Do not use them to switch between momentum and mean-reversion logic.
- If a trend measure is shown, prefer ER20 with hysteresis (enter > 70th percentile, exit < 60th, dwell 5), and do not claim it forecasts.

## 7. Caveats and limits

- **Sample sizes are small in calendar time.**
  - 1h CME: four correlated index futures over 13 months; OOS is ~5 months, giving 36-72 day-blocks.
  - 5m: six contracts over 12 weeks; OOS is ~5.5 weeks, 37 blocks.
  - Index futures are highly correlated, so the effective number of independent symbols is about 1.5-2.
  - BTC has 9 years but is one asset.
  - Results may not transfer to FX, single stocks or other timeframes, which were not tested here.
- **R4 depends on stream assumptions.** Streams are 3,000-5,000 bars. Longer charts would reach the large-n rows of the tables; shorter charts (e.g. 5,000 bars of 1-minute data) sit in the unstable 300-700-bar zone for longer.
- **Simplified R4 truth.** The truth curves depend on distance only, so the R4 CE does not measure state-conditional calibration. That question is covered by R2 and by the R4 log-loss comparisons (BB50s).
- **Optimistic cross-market prior.** XP on CME uses other index futures from non-overlapping periods, so it is still optimistic compared with shipping one surface for all CME products (CL/GC behave differently).
- **Repair log and strict-rule reading.** The bad-print repair changed 4 bars; the unrepaired run is reproducible (`E4_NOREPAIR=1`). The strict-integrity-rule reading of all results is the 1h rows.
- **Bootstrap limits.** Day-block bootstraps with 36-37 blocks give approximate CIs only. Holm p-values computed from normal approximations to bootstrap CIs are approximate too.
- *(R10 additions.)*
  - **Block length.** Blocks are the minimum length covering one outcome window (1-4 days), but volatility clusters for weeks. With blocks merged 5× and 10× (`r10_block_sens.py`):
    - The R2 log-loss leg is unchanged: P1 vs P0 passes in 2/3 families at both horizons at 1× and 10×, and 3/3 at H20 with 5×.
    - The R1 tally moves on 5m only: 7/8 at 1× and 5×, 5/8 at 10× (6 blocks). 1h stays 0/8 and BTC 8/8.
    - With only 4-10 blocks the bootstrap itself becomes unreliable.
  - **R4 independence.** R4 CIs resample streams, but on CME the 4-6 symbols of one calendar period share market days. A period-cluster bootstrap is now in `summary_r4.txt`. 1h has only 2 periods, so no 1h R4 CI is supportable.
  - **Time of day.** On intraday CME the volatility state is confounded with the session clock (R10.2). Any intraday "regime" effect must be shown beyond a time-of-day baseline.
  - **Roll weeks.** The source files interleave contract months in roll weeks (section 3). The roll-cleaned re-runs change no verdict, but the cleaning rule is heuristic. A continuous back-adjusted series from the data lab would be the proper fix.

## 8. Reproduction

From `apex/validation/python/experiments/E4_regime_calibration/` (system `python3`, numpy 2.5 and pandas 3.0; outputs in `out/`, git-ignored):

```
python3 check_data.py && python3 check_data2.py && E4_NOREPAIR=1 python3 check_data2.py   # data audit, repairs
for f in 1h 5m btc; do python3 r1_vol_regime.py $f; python3 r2_calibration.py $f; python3 r5_trend_regime.py $f; done
python3 r3_breakout.py
for f in 1h 5m btc; do python3 r4_online.py $f; python3 r4_online.py --grid $f; done
python3 r3b_null.py; python3 r5b_robust.py                       # exploratory checks
python3 summarize.py; python3 summarize_r4.py                    # out/summary.txt, out/summary_r4.txt
# R10 red-team checks (outputs in out/; roll-cleaned runs in out/rollclean/)
python3 r10_roll_scan.py                                          # contract-month interleaving scan
python3 r10_independent.py 1h 5m btc                              # independent re-implementation of R1/R2 headlines
python3 r10_tod_confound.py 1h 5m                                 # T1: state vs time-of-day baseline (R10.2)
python3 r10_null_seeds.py 1h 5m btc                               # 10-seed shuffle null for R1
python3 r10_block_sens.py                                         # block-length sensitivity of R1/R2 CIs
python3 r10_spot_btc.py                                           # independent BTC R3c / R5-ER check
for f in 1h 5m; do E4_ROLLCLEAN=1 python3 r1_vol_regime.py $f; E4_ROLLCLEAN=1 python3 r2_calibration.py $f; E4_ROLLCLEAN=1 python3 r5_trend_regime.py $f; done
E4_ROLLCLEAN=1 python3 r3_breakout.py 1h 5m; python3 r10_compare.py
```

Total run time is about 15 minutes on one core (`nice -n 10`). The Holm-adjusted tables and the full per-model metrics are in `out/summary.txt` and `out/summary_r4.txt`.

---

## Red-team verification (R10)

Verifier: R10 red team, second pass (2026-11-28). An earlier R10 pass was interrupted. It left inline "R10 correction/addition" notes in sections 0-6, three `r10_*` scripts, a roll-clean option (`E4_ROLLCLEAN=1`) and a period-cluster bootstrap in `r4_online.py` that had never been run. Its section was never written. This pass treats that work as unverified, re-checks it, and completes it.

### R10.0 Pre-registration of the extension test (written 2026-11-28 20:19 UTC, before it was run)

The existing outputs suggested the test: on 5m, the time-of-day-deseasonalised state carries almost no absolute-range information (R²(Ya) 0.017 vs 0.071 for raw ATR), and in R2 the clock-only model P1b is as good as regime + clock (P2). That makes it a confirmatory check of a hypothesis generated from the data, and it is labelled as such.

- **T1 hypothesis.** On intraday CME, the OOS information that the Hys-A ATR14- and RV20-percentile states carry about the absolute next-H range Ya = log(range_H/ATR100_t) is mostly time-of-day seasonality, not a volatility regime.
- **Models**, fitted IS per symbol exactly as in R1 (same splits, purge, validity mask):
  - M_S: the R1 state-mean model.
  - M_T: the IS mean of Ya per time-of-day bucket (NY clock; 30-minute buckets on 5m, 60-minute buckets on 1h).
  - M_TS: additive OLS on IS, Ya ~ TOD-bucket dummies + state dummies.
- **Metrics:** OOS R² vs the pooled IS mean for M_S, M_T and M_TS, and the incremental R²_inc = 1 − MSE(M_TS)/MSE(M_T), with the R1 day-block bootstrap (2,000 replicates).
- **Cells:** families 1h and 5m × H ∈ {20, 60} × definitions {ATR14-pct (primary, the state section 6 recommends), RV20-pct}, Hys-A. That is 8 cells, with Holm over the 8 R²_inc tests.
- **Decision rule:** the "regime-borne information" reading of R1 survives in a cell if R²_inc > 0 with its CI excluding 0 and Holm < 0.05. If instead R²(M_T) ≥ R²(M_S) and the R²_inc CI includes 0, the cell's Ya information is called seasonal.
- **No-lookahead:** TOD buckets are known at t; all coefficients are IS only.

### R10.1 What was reproduced

| Item | Registered | R10 reproduction | How |
|---|---|---|---|
| R1 OOS R²(Y), R²(Ya), Hys-A ATR-pct, 3 families × 2 H | e.g. 1h H20 0.039 [−0.016, 0.091]; 5m H20 0.064 / Ya 0.071; BTC H60 0.139 / Ya −0.025 | 0.039 [−0.016, 0.090]; 0.064 / 0.071; 0.139 / −0.025, all 12 values equal to 3 decimals | `r10_independent.py`: own Wilder ATR, percentile rank, hysteresis, outcomes and cluster bootstrap; only the raw loader is shared |
| R2 P1 vs P0 ΔLL%, LL levels, state CITL | 1h H20 −0.44 [−0.91, +0.03]; 5m H60 −1.48 [−2.18, −0.82]; BTC H20 −0.76 [−0.94, −0.58]; P0 CITL 1h H20 +4.1/+0.3/−5.6 | −0.44 [−0.90, +0.03]; −1.48 [−2.14, −0.79]; −0.76 [−0.94, −0.57]; +4.1/+0.3/−5.6; all 6 cells agree | same script; probe counts identical (125,902 / 262,500 / 439,082 at H = 20) |
| R3c BTC fail5 − ext5 by state, OOS | C/N/E +0.090 / +0.098 / +0.165, n 645/891/363 | identical n and estimates; CIs [+0.032, +0.151], [+0.041, +0.154], [+0.079, +0.256] | `r10_spot_btc.py` (independent event code) |
| R5 BTC ER TREND − RANGE | OOS +0.352 (h20), +0.823 (h60); IS +0.326, +0.834 | identical. With the pre-registration's strict inequalities (> 70 / < 30; the code uses ≥ / ≤): +0.345 / +0.839 | `r10_spot_btc.py` |
| R4, all 13 pipelines × 2 designs × 6 family-horizons | `out/r4*_*.json` | re-run from the seeded RNG; all six JSON files **bit-identical** to the registered ones (apart from the new period-bootstrap fields) | `r4_online.py` |
| Report tables 5.1-5.5 | — | checked cell by cell against `summary.txt`/`summary.json` and the R4 JSON: R1 headline and persistence tables, R2 primary, CITL and E-b tables, R3 and R5 tables, R4 n* table, half-width and design-effect tables (random and grid), ECE floors, 48/48 recalibrator losses. No discrepancy beyond 0.1 rounding (VR dwell). | |
| Pre-registration | "byte-identical" | identical to the first commit (c467eff, 2026-11-27 09:50 UTC) except one blank line after the closing `---` | `git show` + diff |
| Data claims | UTC timestamps; GC 1H 747 gaps / 452 jump-and-back; 5m 15×ATR flags are reopen gaps | confirmed: the daily halt is the missing 21:00 UTC (DST) or 22:00 UTC (winter) hour; 747/452 in the unrepaired audit; flags as listed in `data_check2.txt` | direct inspection |
| Roll-week interleaving (first R10 pass) | YM/RTY 1H, GC/RTY/YM 1-min | confirmed in raw bars, e.g. YM 1H 2025-06-09 02:00-10:00 UTC alternates between ~42,760 and ~43,120 | direct inspection |

**Leakage review (code read line by line).**
- Features use bars ≤ t: `pct_rank` excludes the current value; the TOD-deseasonalised ATR uses only earlier same-bucket bars; RV, BBW, ER, ADX and VR windows end at t.
- Outcomes use t+1..t+H, and IS ends at cut − H, so no IS outcome window reaches OOS.
- R2 surfaces are fitted on each symbol's own IS. The R2 clock is fitted on IS but reads realised future timestamps (already noted in section 4).
- R4 learners use only probes with resolution bar ≤ t; recalibration uses r ≤ t0 ≤ t; BB50c applies outcomes at t + H.
- No feature uses full-sample statistics. The R5b drift adjustment uses segment means, but it is labelled a diagnostic.
- No HTF data is used.

**No new lookahead or coding bug was found in the registered pipeline.**

### R10.2 Result of the pre-registered test T1 (time of day vs volatility state, absolute range Ya)

OOS R² vs the pooled IS mean; incremental R² = state added to the time-of-day baseline; day-block bootstrap; Holm over the 8 tests. The M_S column equals the registered R1 R²(Ya) in every cell, a consistency check.

| Family, H, state | M_S state only (R1) | M_T time of day only | M_TS both | Incremental R² of the state [CI] | Holm | Decision (pre-registered rule) |
|---|---|---|---|---|---|---|
| 1h, 20, ATR | 0.024 | 0.050 | 0.090 | +0.043 [+0.000, +0.081] | 0.27 | inconclusive (CI > 0, Holm fails) |
| 1h, 20, RV | 0.039 | 0.050 | 0.083 | +0.035 [+0.008, +0.060] | 0.064 | inconclusive (CI > 0, Holm fails) |
| 1h, 60, ATR | −0.005 | 0.022 | 0.022 | +0.000 [−0.027, +0.024] | 1 | seasonal |
| 1h, 60, RV | −0.006 | 0.022 | 0.016 | −0.006 [−0.023, +0.007] | 1 | seasonal |
| 5m, 20, ATR | 0.071 | **0.271** | 0.278 | +0.010 [−0.007, +0.028] | 1 | seasonal |
| 5m, 20, RV | 0.076 | **0.271** | 0.283 | +0.017 [−0.001, +0.036] | 0.44 | seasonal |
| 5m, 60, ATR | 0.028 | **0.269** | 0.265 | −0.005 [−0.021, +0.009] | 1 | seasonal |
| 5m, 60, RV | 0.037 | **0.269** | 0.271 | +0.003 [−0.010, +0.015] | 1 | seasonal |

- **No cell passes the survival rule.** Six of eight are seasonal; the two 1h H = 20 cells are suggestive but fail Holm.
- On 5m a 30-minute time-of-day table explains the absolute next-H range far better than any volatility state: R² 3.6× higher at H = 20 and 7× higher at H = 60. The "regime-borne" information that section 5.1 reported for 5m is the session cycle.
- On 1h, conditioning on time of day first sharpens the state's H = 20 information (0.024 → +0.043 incremental). This is the one place where a volatility regime may add to the clock.
- n OOS: 1h 8,993 / 8,833 bars; 5m 37,497 / 37,257 bars (H = 20 / 60); 72 / 36 / 37 blocks. Code: `r10_tod_confound.py`; output: `out/r10_tod_confound.json`.

### R10.3 Other checks

1. **R4 period-cluster bootstrap.** The registered R4 CIs resample streams, but on CME the streams of one calendar period share market days. The first R10 pass added `cluster_boot_diff`; it has now been run (`out/summary_r4.txt`, last block of each design).
   - 1h has only 2 periods, so no 1h R4 CI can be supported. 5m has 5 periods, BTC 15 (one stream each, so its period CIs equal the stream CIs). On 5m a "period" is a common start-bar index; GC has fewer bars per day, so its streams drift a few days ahead in calendar time, and the clustering is approximate.
   - These survive: OE50 better than BB50 (random design, 5m and BTC); XP_OE50 repairing the BTC cross-asset prior; ISO and BIN worse than their priors (all CME cells testable at the period level exclude 0).
   - These shrink:
     - BB50c vs BB50 (grid) goes from 5/6 to 3 of 4 testable cells.
     - BB50s vs BB50 goes from 6/12 to 4 of 8 (all probes) and from 10/12 to 6 of 8 (after 800).
   - Text amended in 5.4.
2. **Roll-cleaned re-runs** (`E4_ROLLCLEAN=1`; the first pass ran R1/R2 on 1h and 5m, and this pass re-ran them and added R3 and R5).
   - Every registered verdict is unchanged. The R1 1h tally goes from 0/8 to 1/8 (H = 60 ATR, R²(Y) 0.151 [0.036, 0.246], Holm 0.038), still on the mechanical outcome Y.
   - **Fixed in `e4lib.rollclean`:** the first-pass heuristic also deleted a GC 1-min cluster on 2026-03-31..04-07 (inside GC's 5m OOS) whose jumps vary from 18 to 86 pts. That is not a calendar spread. A spread-consistency rule now excludes it while keeping all the true episodes, and the 5m roll-clean results were regenerated. They are unchanged in the second decimal.
3. **Shuffle-null spread** (`r10_null_seeds.py`, 10 seeds). The registered R1 null is a single draw.
   - The null R²(Y) of one cell varies by up to ±0.045 across seeds (e.g. 0.075-0.165 for 1h H = 60 ATR).
   - Real R²(Y) is below the null mean in all 6 ATR/RV H = 20 cells, so it is mechanical there.
   - At H = 60, real R²(Y) exceeds every null draw for 5m RV, BTC ATR and BTC RV.
   - The null R²(Ya) is ≈ 0 for every seed (−0.015 to +0.011).
   - Text amended in 5.1.
4. **Block-length sensitivity** (`r10_block_sens.py`; blocks merged ×5 and ×10).
   - R2: the P1 vs P0 log-loss leg passes 2/3 families at both horizons at ×1 and ×10 (3/3 at H = 20 with ×5).
   - R1 tallies: 1h 0/8 and BTC 8/8 at every length; 5m 7/8 at ×1 and ×5, 5/8 at ×10 (6 blocks).
   - Verdicts are unchanged. Caveat added to section 7.
5. **R2 read against the clock** (registered outputs, exploratory). Regime rows add nothing to the clock-only surface on intraday CME (P2 vs P1b, 5m −0.04% / +0.07%, CIs include 0), and the clock alone matches or beats the regime rows on 5m. Text added to 5.2 and 6.2.

### R10.4 Corrections made

- **Code.**
  - `e4lib.rollclean` now has the spread-consistency rule (R10.3, item 2).
  - New scripts: `r10_tod_confound.py` (T1), `r10_null_seeds.py`, `r10_block_sens.py`, `r10_spot_btc.py`.
  - From the interrupted first pass, reviewed and run here: `r10_roll_scan.py`, `r10_independent.py`, `r10_compare.py`, and the period bootstrap in `r4_online.py`/`summarize_r4.py`.
  - R4 re-run, so `summary_r4.txt` now holds the period-cluster CIs.
  - No registered pipeline code was changed: no bug was found in it.
- **Report** (each edit marked "R10" in place):
  - The summary bullets on persistence, absolute-range information, R2 and R4.
  - Section 3: the RTY/YM 1-min roll episode is in OOS; the R1 1h tally under roll-cleaning.
  - Section 5.1:
    - The 5m persistence ratio partly reflects the session cycle.
    - Shuffle-null spread.
    - "Regime-borne" corrected to time-of-day seasonality on 5m and on 1h at H = 60.
    - The 1h Hys-B Ya ratio range (TOD-ATR H = 60 keeps 0.47).
  - Section 5.2: the P2 vs P1b and P1b vs P0 reading.
  - Section 5.4:
    - "No learner beats it" becomes "no learner beats it reliably".
    - 48/48 noted as point estimates (3 CIs include 0).
    - Period-cluster counts for OE50, BB50c and BB50s.
  - Sections 6.1 and 6.2: prefer the deseasonalised state intraday if it is to mean "regime"; the no-clock advice is one-sided.
  - Section 7: block length, R4 independence, time of day, roll weeks.
  - Section 8: R10 reproduction commands.
- **Inline notes from the first R10 pass:** all checked against the outputs. They are correct except two, both fixed:
  - "A cleaned re-run changes no verdict" did not mention the R1 1h tally.
  - The section 3 note omitted that the RTY/YM 1-min episode falls in OOS.

### R10.5 Verdict

**Confirmed with corrections.**
- Every registered number re-run here reproduces: R1/R2 by an independent re-implementation, R4 bit for bit, and R3c and R5 on BTC independently.
- No lookahead, leakage or coding bug was found, and no pre-registered definition was changed silently.
- The per-question verdicts stand:
  - R1 mixed.
  - R2 mixed.
  - R3 not supported (BTC R3c real).
  - R4 recommendations unchanged.
  - R5 not supported (BTC ER near-miss).
- The corrections are about interpretation and inference:
  1. **The intraday "regime" information is mostly time of day** (pre-registered T1: 0/8 cells survive, 6/8 seasonal). On 5m both the R1 absolute-range information and the R2 regime-row gain match what a session clock gives. Only 1h at H = 20 hints at regime information beyond the clock (not Holm-significant).
  2. **R4 confidence intervals on CME were too narrow** because they treated same-period symbols as independent. 1h R4 comparisons are point estimates only, and some "CI excludes 0" counts shrink. The design recommendations (ship a prior, learn only a shrunk observed-minus-expected shift, cohort-delayed updates, no online isotonic/binned recalibration, count bars) are unaffected.
  3. **The R1 shuffle null was a single draw.** The "pass is mechanical" reading holds at H = 20 but not entirely at H = 60.
  4. **Roll-week interleaving** in the source files was missed by the original audit. Cleaning it changes only the R1 1h tally (0/8 → 1/8).
- **Implications for APEX:**
  - An intraday volatility-state label should use the time-of-day-deseasonalised ATR if it is meant to describe a regime.
  - Any probability surface or forecast that conditions on volatility state intraday must be validated against a time-of-day baseline, not only against a pooled surface.
