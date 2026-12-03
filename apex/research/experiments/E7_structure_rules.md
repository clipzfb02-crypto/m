# E7 · Market-structure rules: pivots, BOS/CHoCH, displacement, ranges, premium/discount (R1)

Role: R1 market-structure analyst. Key: `E7_structure_rules`. Spec: sections 3, 20, 21, 25.
Code: `apex/validation/python/experiments/E7_structure_rules/` (outputs in `out/`, git-ignored).

Status: COMPLETE (2026-11-29). **Red-team verified by R10 (2026-11-30 / 2026-12-01 / 2026-12-03): CONFIRMED WITH CORRECTIONS.** Every headline number reproduces, including through an independent reimplementation re-executed on 2026-12-03; no lookahead or leakage was found. Readings narrowed:
- Q1 is carried by BTC.
- Q3 DB2.0 is bar-size momentum.
- "Breaks fail more often than they extend" (Q2, Q4) is BTC-only out of sample.

One reading is strengthened: the below-drift hit rate of the structure state (Q6) also holds on CME alone. One intraday reading line was wrong. See "Red-team verification (R10)" at the end; inline corrections are marked **R10**. Pre-registration written 2026-11-27 ~10:00 UTC, before any outcome was computed (only format checks had been run). The SHA-256 of section A is in `out/prereg.sha256`, stamped 2026-11-27T09:56:07Z. A pre-results addendum (A11) was written on resume, 2026-11-29, and hashed in `out/prereg_addendum.sha256` (07:34:28Z) before the first outcome run. Results are in section B, post-hoc checks in C, deviations in D, the recommended rule set in E, limitations in F.

**Summary.** 39 pre-registered tests; 6 pass the registered rule.
- 4 are real and small: fractal swing levels hold about 2 pp more than geometry (F2, F3, F5, ZP1.5).
  - **R10:** that is 0.9-1.7 pp beyond the sign-flip null. The pooled pass is carried by BTC (71% of pivots).
  - Each CME market lies below its own null mean, but inside its own band, and the CME-only pool does not pass.
- 1 is asset-specific: displacement with body ≥ 2·ATR follows through about +0.5 ATR at 20 bars, in BTC only.
  - **R10:** matched to bars with the same 1-bar return, it is +0.17 [−0.11, +0.47] ATR (BTC alone +0.11 [−0.24, +0.51]).
  - So it is momentum after a large 1-bar move, not a property of the displacement definition.
- 1 is a geometry artefact: NR7 range breaks follow the prior trend less often than the geometric null.

Null results:
- BOS/CHoCH, close vs wick, the structure state, premium/discount and range-break follow-through carry no directional information out of sample.
- The structure state's 20-bar hit rate is 2-4 pp below drift (**R10:** on CME and on BTC separately).
- "Breaks fail more often than they extend" is BTC-only out of sample (**R10**).
- The study's 'structure does not predict the first-touched side' replicates (−0.8 pp).

Recommendation: the structure engine is geometry and labels with zero directional weight; BOS confirmation by close; fractal pivots with p = 3 (internal) and p = 5 (swing); see section E.

---

## A. PRE-REGISTRATION (frozen)

### A0. What the study already found (the prior)
- `ict_struct.final.md` §0, §2.3 (8 markets + 8 random walks, 1H, ±1.5 ATR / 30 bars first-touch label):
  - the engine draw vector `D` called the first-touched side 47.4-52.7% (random walks 48.4-52.1%);
  - internal CHoCH 50.1% (n 2,467), swing (protected) CHoCH 53.7% (n 1,016; random walk 50.1%), chosen after looking;
  - all displacement bars 51.3% continuation (n 4,347; random walk 50.6%);
  - ICT premium/discount rule 49.5% / 49.1%;
  - weak-before-protected race = gambler's-ruin geometry (65.3% vs 65.8%, n 12,148).
- `ict_pd.final.md` §2.6: a small reversion at the pivot-range scale on CME 1H, momentum at the 20-day (IPDA20) scale.
- `bias_dol.final.md` §1.10: continuation vs reversal after a level cross is asset/timescale dependent.
- E4 (parallel) tests Donchian-channel breakouts by volatility state; E2 (parallel) tests structure+momentum signals after costs. E7 does not repeat them: E7 tests structure-defined objects (pivots, protected levels, range boxes) and their rule choices.

**Prior expectation (stated before testing):** no structure rule predicts direction beyond drift and geometry. Close-confirmed breaks should have fewer false breaks than wick breaks by construction, but neither should show follow-through. Location in the dealing range should not predict reversion. A null result is an acceptable outcome.

### A1. Data
Loaded with the E2 loader (`E2_signals/e2data.py`, reused unchanged; `apexdata.py` did not exist).

| ID | Data | Period | Bars | Notes |
|---|---|---|---|---|
| NQ_1h | NQ 1-min (back-adjusted continuous) resampled | 2022-12-26 → 2025-12-11 | 17,488 | ET, open-labelled |
| ES_1h, YM_1h, RTY_1h | CME 1h | 2025-03-21 → 2026-04-15 | 6,270 each | roll guard (4 roll bars) |
| CL_1h | CME 1h | 2025-06-01 → 2026-04-15 | 4,520 | jump/hole guard; LOW QUALITY, reported but flagged |
| BTC_1h | spot | 2016-01-01 → 2025-01-07 | 79,057 | UTC |
| NQ_5m, NQ_15m | NQ 1-min resampled | 2022-12-26 → 2025-12-11 | 209,752 / 69,920 | timeframe-robustness family |

GC is excluded: its 1H file interleaves two contract months (E1/E3 QC: 747 jumps > 1.5%, 290 jump-and-back). No repair attempted.

**Families.** The primary family is `1h` = {NQ_1h, ES_1h, YM_1h, RTY_1h, CL_1h, BTC_1h}. The secondary family is `intraday` = {NQ_5m, NQ_15m} (the same instrument as NQ_1h, so it is a timeframe check, not independent evidence). The index futures overlap in time and are correlated, so the effective number of independent markets is below 6.

### A2. Common definitions
- Decision at the close of bar t. Every feature uses bars ≤ t.
- ATR = Wilder ATR(14) at t. Unit of all moves.
- Warm-up: the first 600 bars of each series are excluded.
- **Split:** chronological per dataset. In-sample (IS) = the first 60% of post-warm-up bars, out-of-sample (OOS) = the last 40%. IS events whose 60-bar horizon reaches into OOS are purged. Any parameter chosen from data is chosen on IS only.
- **Guard:** an event is dropped if its window [t, t+60] contains a guard bar (roll / data hole).
- **Horizons:** H ∈ {5, 20, 60} bars. **Primary H = 20.**
- **Follow-through outcome:** `y_H = dir · (C_{t+H} − C_t)/ATR_t`, dir ∈ {+1, −1}.
- **Random-time baseline (drift control):** for a set of events with direction shares f₊, f₋ in a split, the baseline is `(f₊ − f₋)·μ_H`, where μ_H is the mean of (C_{t+H} − C_t)/ATR_t over all eligible bars of that split. The reported **excess** = mean(y_H) − baseline. The hit-rate analogue uses P(up at H) of the split.
- **Matched baseline (bar-size control), for events defined by the event bar's own move:** the mean y_H of all non-event bars with the same direction and the same decile of the 1-bar signed return in ATR (deciles from IS). Excess_matched = mean(y_H − matched cell mean).
- **Sign-flip null:** 20 synthetic copies per dataset, each bar's close-to-close move and bar shape mirrored with a random sign (keeps volatility clustering, removes direction dependence). The whole event pipeline is re-run; the null band is the 2.5-97.5% range of the pooled OOS statistic.
- **Uncertainty:** circular block bootstrap over calendar session days (pooled families cluster by calendar date across symbols), block length = max(2, ceil(60 / bars-per-session) + 1) days, 2,000 replicates, percentile 95% CI. p-values from the bootstrap SE (normal). Proportions also get Wilson CIs with the effective n = n / design effect (design effect from the bootstrap variance ratio).
- **Multiple testing:** Holm within each question's primary family; Benjamini-Hochberg across all primary tests of E7. Every variant run is reported.
- **Common pass rule:** a primary test passes only if (1) the pooled `1h`-family OOS estimate has a 95% CI excluding 0, (2) the IS estimate has the same sign, (3) the Holm-adjusted OOS p < 0.05, and (4) the OOS estimate lies outside the sign-flip null band.

### A3. Pivot methods (Q1)
| ID | Rule | Confirmation bar |
|---|---|---|
| F2, F3, F5 | Fractal p/p: swing high at i if H_i > max(H_{i−p..i−1}) and H_i ≥ max(H_{i+1..i+p}) (leftmost-wins ties, study ICTS-9); lows mirror | i + p |
| ZA1.5, ZA3 | ATR ZigZag k ∈ {1.5, 3}: in an up-leg track the running max high; a bar that makes a new max cannot confirm; the high pivot is confirmed at the first bar t with L_t ≤ maxH − k·ATR_t; mirror for lows | t |
| ZP1.5, ZP3 | Percentage ZigZag: same, with a constant threshold pct·price, pct = the IS median of k·ATR_t/C_t (k ∈ {1.5, 3}) | t |

Measures (descriptive; no direction claim):
- confirmation lag = confirmation bar − pivot bar (mean, median, p90);
- density = confirmed pivots (highs + lows) per session day;
- alternation violations (two same-type pivots in a row) and mean swing size in ATR;
- **stability (supersede rate)** S_N = share of confirmed swing highs (lows) traded through (H > level, resp. L < level) within N ∈ {5, 10, 20} bars after confirmation. Primary N = 10.
- **distance-matched random level:** for each pivot, d = |level − C_conf|/ATR_conf; the baseline is the probability that a level at d ATR above (below) a random bar's close in the same split is traded through within N bars (20 random bars per pivot). Q1 primary test: S_10 − baseline ≠ 0 (a pivot that "holds" more than geometry gives a negative difference). Holm over 7 methods.

### A4. BOS / CHoCH: close vs wick (Q2)
- **Protected reference:** the most recent swing high (low) confirmed at bar ≤ t−1 and not yet broken under the rule. A break consumes it until a newer swing is confirmed (engine/LuxAlgo convention).
- **Close rule:** C_t > ref (up), C_t < ref (down). **Wick rule:** H_t > ref, L_t < ref. If both sides break on one bar, the bar is skipped.
- **State:** the direction of the last break under the same rule. A break with the state is a **BOS**; against it a **CHoCH**; the first break is unlabelled.
- **Wick-only events:** wick rule breaks whose close is back inside (a failed break / sweep). Reported as a subset.
- **Outcomes:** y_H (primary H = 20); **false5** = a close back on the other side of the level within bars t..t+5 (for close breaks bar t cannot qualify); its mirror null **ext5** = a close ≥ C_t + (C_t − ref) within t+1..t+5 (close breaks only, as in E4 R3); **flip10** = an opposite break under the same rule within 10 bars.
- **Variants:** 5 pivot methods {F2, F3, F5, ZA1.5, ZA3} × 2 rules = 10 primary tests of excess y_20 (Holm over 10). Paired test close − wick on the same pivot method (5 tests).
- **Pass:** common pass rule. "Close better than wick" needs the paired OOS difference CI to exclude 0.

### A5. Displacement (Q3)
Direction = sign(C − O).
| ID | Rule |
|---|---|
| DB1.0, DB1.5, DB2.0 | |C−O| ≥ k·ATR_{t−1} and |C−O|/(H−L) ≥ 0.6 |
| DR90, DR95 | range (H−L) percentile rank vs the previous 100 bars ≥ q, and close location in the direction ≥ 0.75 ((C−L)/(H−L) for up) |
| DCL | close location in the direction ≥ 0.85 and H−L ≥ ATR_{t−1} |
| DENG | the engine's rule: body ≥ 1.2·ATR_{t−1} with ratio ≥ 0.6, or two same-direction candles with both ratios ≥ 0.5 and combined body ≥ 1.8·ATR_{t−1} |

- Measures: base rate (share of bars, events per session), y_H vs random-time baseline (primary), vs matched baseline (does bar quality add anything beyond the bar's own return?), sign-flip band.
- Secondary: split by the F3 close-rule structure state (with / against).
- 7 primary tests, Holm over 7.

### A6. Compression and range formation (Q4)
- Bandwidth BBW = 4·stdev(C,20)/SMA(C,20); percentile rank vs the previous 500 values (Pine `ta.percentrank` convention, as E4).
- **Detector BW:** a range starts when BBW pct ≤ 20 and no range is active. **Detector NR7:** a range starts on an NR7 bar (the smallest H−L of the last 7) when no range is active.
- **Box:** at the start bar t0 the box is [min L, max H] of bars t0−9..t0. While the detector stays on (hysteresis: BW pct ≤ 35; NR7: within 7 bars of the latest NR7 bar) the box extends to include each non-breaking bar; then it freezes.
- **Break:** C_t > top_{t−1} (up) or C_t < bot_{t−1} (down). A range with no break within 100 bars expires.
- Measures: number of ranges, duration, break rate within 20 / 50 / 100 bars, P(up break), P(break in the direction of the 20-bar trend before t0), P(break at the edge nearer to C_t0) vs the geometric expectation, y_H after the break, false5 vs ext5, and the post-break 20-bar realised range / ATR vs random bars.
- Primary tests (2 detectors × 2): **H4a** P(break with the prior 20-bar trend) − 0.5; **H4b** excess y_20 after the break. Holm over 4. Secondary H4c: false5 − ext5.

### A7. Premium / discount in the dealing range (Q5)
pos = (C_t − L)/(Hi − L) for a range [L, Hi] known at t; primary analysis on bars with 0 ≤ pos ≤ 1.
| ID | Range |
|---|---|
| PD_F3, PD_F5 | the last confirmed swing high and the last confirmed swing low (fractal p = 3, 5) |
| PD_ICT | ICT [protected, weak] of the current leg from the F3 close-rule state machine: bull [protL, legH], bear [legL, protH] |
| PD_ZA3 | the last confirmed ATR-ZigZag(3) high and low |
| PD_N20 | IPDA-style rolling range: max H / min L of the last 20 sessions' bars (20 × bars-per-session) |

- Outcome: up-frame R_20 = (C_{t+20} − C_t)/ATR_t, demeaned by the split mean. Statistic: the OLS slope of R_20 on (pos − 0.5) (positive = momentum, negative = reversion). Secondary: the slope controlling for z20 = (C_t − C_{t−20})/(ATR_t·√20); quintile means; H = 60.
- 5 primary tests (H = 20), Holm over 5.

### A8. Which side first vs direction (Q6)
- State s_t from the Q2 state machine (primary F3 close rule; secondary F5, ZA3, and the HTF state = F3 close-rule state on 4×-aggregated bars, mapped only from completed HTF bars).
- **Replication:** first touch of C_t ± 1.5·ATR_t within 30 bars (both on one bar, or neither: dropped). Accuracy = P(first side = s_t) vs the drift baseline f₊·p_up + f₋·(1 − p_up).
- **Direction:** excess y_20 of s_t (state as a direction call every bar), and the hit rate P(sign R_20 = s_t) vs its drift baseline.
- Primary: 4 direction tests (F3, F5, ZA3, HTF-F3), Holm over 4; the replication is 1 test (F3).

### A9. Declared variants
Q1 7 methods × 3 N; Q2 10 primary + 5 paired + subsets; Q3 7; Q4 2 detectors × 4 outcomes; Q5 5 ranges × 2 horizons × 2 models; Q6 4 + 1. Primary tests: 7 + 10 + 7 + 4 + 5 + 5 = 38. All are reported; none is dropped for its result.

### A10. Recommendation rule (decided before results)
- A structure rule enters the APEX score only if it passes. Otherwise it is kept as a **descriptive / geometric** object (drawn, labelled, used for invalidation and target geometry) with zero directional weight.
- Pivot methods are chosen for the engine by lag and density (Q1) and by Q2 false-break rates, not by follow-through unless one passes.
- Close vs wick: the default confirmation rule is the one with the lower false5 rate unless the paired follow-through test favours the other.

### A11. Addendum written on resume, 2026-11-29 07:40 UTC, BEFORE any outcome was computed
The first attempt stopped after the pre-registration and the shared library (`e7lib.py`); `out/` held only `prereg_frozen.md` and `prereg.sha256`, so no outcome had been computed. This addendum is hashed in `out/prereg_addendum.sha256` before the first outcome run. Section A0-A10 is unchanged (its hash still matches).

1. **Data repair sensitivity (R-v2).** After A was frozen, E2 (resume, 2026-11-28) found interleaved other-month bars and stale bars in the CME equity-index 1h files (guard v2), and E15 built a repaired loader (`E15_ml_models/e15data.py`: Panama adjustment at the 4 roll bars, `bad` = roll ∪ guard v2; CL jump/hole guard). The **primary analysis stays as registered** (E2 loader, guard v1). Every primary test is re-run on the repaired 1h family (ES/YM/RTY/CL from e15data; NQ and BTC are identical in both), with pivots whose pivot bar is `bad` discarded. Any verdict that differs between the two is reported as fragile.
2. **Sign-flip null in log space.** `e7lib.signflip` mirrored additive price moves and then shifted the series. For BTC (price ×200 over the sample) additive moves make percentage rules (ZP, BBW) meaningless. The sign flip is applied to log prices instead (log-return and log bar shape mirrored), which keeps prices positive without a shift. This changes only the null generator, not any statistic.
3. **A-SCHOCH (confirmatory test of the study's post-hoc hint).** The study flagged "swing CHoCH (close through the protected extreme) continued 53.7% (n 1,016)" as a hypothesis chosen after looking (`ict_struct` §0.8, B6). Event: the engine's swing state machine (`f_structure`, pivot length 3, faithful port: BOS on a close beyond the latest unbroken swing when the swing bias agrees or is 0; swing CHoCH only on a close through the protected extreme `protL = loPH` / `protH = hiPL`). Outcome: first touch of C ± 1.5·ATR within 30 bars in the CHoCH direction minus the drift baseline (the study's label). Pass: the common pass rule. Its own family (m = 1); it is added to the BH set (39 tests). Secondary: excess y_20; the engine swing bias as an every-bar direction call (excess y_20), descriptive.
4. **Prefix (no-lookahead) test.** Pivots, both state machines, the range detector, BBW percentile and every P/D range are recomputed on data truncated at random cut points; all values at bars < cut must equal the full-sample values (ZP uses a fixed pct in this test). A failure invalidates the run.
5. **Added descriptive outputs (no tests):** pivot density per 100 bars by ET session segment (Asia 18:00-03:00, London 03:00-09:30, NY 09:30-16:00, post 16:00-18:00) on the NQ series; for Q4, the post-break realised range is also compared with random bars in the same ATR14-percentile decile (E4 found an ATR14-unit artefact after compression); per-dataset OOS estimates for every primary test (sign consistency); a drift-adjusted expectation for H4a, f_up,break·f_up,trend + (1 − f_up,break)(1 − f_up,trend), reported beside the registered 0.5 reference.
6. **Implementation choices fixed now:** NR7 = H−L ≤ min of the previous 6 ranges; percent rank = share of the previous `len` values ≤ current (Pine `ta.percentrank`); stdev is the population stdev (Pine `ta.stdev`); the 4× HTF bars are consecutive blocks of 4 chart bars by index, and a block's state is used from its last bar's close; the paired close − wick test bootstraps both event sets with the same day resampling; Holm uses `apexstats.holm`, BH `apexstats.benjamini_hochberg` (cross-checked against `e7lib`).

---

## B. RESULTS (run 2026-11-29, 07:40-08:30 UTC)

Run: `e7run.py real` (8 datasets + 4 repaired), `e7run.py null 1h|id` (20 sign-flip copies each), `e7stats.py`, `e7checks.py`, `e7acf.py`. The prefix test (`test_e7.py`, A11.4) passed before any outcome was computed: 0 mismatches at 18 random cut points on ES_1h, NQ_1h and BTC_1h for every pivot method, both state machines, the BBW percentile, the range-percentile, the HTF state, the P/D range ends and the range boxes. The toy unit tests (tie rule, close vs wick, range box, percent rank, sign flip) pass. Holm uses `apexstats.holm` and BH uses `apexstats.benjamini_hochberg`; both are asserted equal to the `e7lib` versions.

### B0. Headline

**6 of 39 primary tests pass the registered rule.** Two of those six need reading, so after the checks in section C **4 effects are real and small, 1 is asset-specific, and 1 is a geometry artefact.** BH over all 39 keeps the same 6 (plus Q1_ZP3, which fails its null band).

1. **Pivots (Q1). Fractal levels hold slightly more than geometry (PASS: F2, F3, F5, ZP1.5).**
   - Within 10 bars of confirmation, a fractal swing level is traded through 2.1-2.4 pp less often than a random level at the same ATR distance. For F3 that is 48.1% vs 50.3% (n 9,038 OOS).
   - That is 0.9-1.7 pp beyond the sign-flip null.
   - The sign is the same in 6/6 markets, in 8 of 9 BTC years and in every index year (C4). On NQ 5m, F3/F5 show 0.7-1.4 pp.
   - ATR-ZigZag levels show no such effect.
   - **R10 correction.** Zero is the wrong reference for sign consistency, because the null mean is itself negative on CME (−0.4 to −5.1 pp per market).
     - Against each market's own null, all 24 market × method cells (F2/F3/F5/ZP1.5) lie below the null mean. Only BTC is outside its own band, for F2, F3 and ZP1.5; for F5 no single market is.
     - The CME 1h pool (F3) is −2.3 pp, against a null mean of −1.2 pp and a band of [−3.0, −0.0]: inside.
     - On NQ 5m, a null rounded to the same tick grid absorbs F3 (tick ties); F5 survives.
     - Reading: established on BTC 1h; directionally consistent on CME and NQ but not significant there.
2. **BOS / CHoCH (Q2). 0/10 follow-through tests pass.**
   - IS was positive (+0.14 to +0.40 ATR at 20 bars) but did not hold OOS (−0.07 to +0.08, every CI includes 0). Per market, CME is negative and BTC positive.
   - Close and wick confirmation have the same follow-through (paired Δ within ±0.04 ATR, all n.s.).
   - The close rule has 21-23 pp fewer 5-bar false breaks and 36-59% fewer opposite breaks within 10 bars. **Close confirmation is the default (A10).**
   - After a close break, a re-close through the level within 5 bars is 4.5-7.6 pp more frequent than an equal-size extension (**R10:** was "7.7"; 4.8-7.7 pp beyond the null mean). This is outside the pooled null. **R10:** OOS it is BTC-only.
     - BTC: +8.2 to +12.0 pp, above its band.
     - CME pool: −1.7 to −4.0 pp (F3 −2.9 [−8.2, +2.4]), inside its band. CME IS was +4.5 [−0.5, +9.8], also n.s.
   - **R10 (post-hoc, leave-one-market-out).** Without BTC, 5 of 39 tests meet the registered rule on the CME pool.
     - Two are post-break *reversal*: Q2 F3 wick −0.30 [−0.50, −0.11] and ZA1.5 close −0.34 [−0.56, −0.12] ATR. CME IS is ≈ 0 for both.
     - Q6_HTF: the HTF structure state as a 20-bar call, −0.311 [−0.550, −0.065] ATR. Its IS has the same sign (−0.235); on repaired data IS is −0.227 [−0.412, −0.030] and OOS −0.283 [−0.506, −0.051].
     - Q1_ZP3, and Q4a_NR7 (geometry).
     - The repaired data give the same result.
     - These are 5 of 234 post-hoc comparisons (39 tests × 6 left-out markets), and none survives a correction for that search. The Q2 reversal depends on the period (it matches the CME OOS reversion in C3). The CME contrarian HTF reading is a lead for a fresh pre-registration in Phase 6, not a signal. Both reinforce the zero weight.
3. **Displacement (Q3). 1/7 passes: DB2.0, body ≥ 2·ATR14[1] with body/range ≥ 0.6.**
   - Follow-through is +0.47 ATR at 20 bars OOS [+0.19, +0.78] (IS +0.40), with a dose-response across k: +0.09 / +0.21 / +0.47 for k = 1.0 / 1.5 / 2.0.
   - **The effect is BTC's (C2).** BTC is +0.62 IS and OOS and positive in all 9 years. Without BTC it is +0.15 [−0.23, +0.55]. Against a finer size-matched baseline it is +0.21 [−0.27, +0.68].
   - **R10.** The C2 match kept only 218 of 1,043 OOS events, the smaller bars. R10 instead matched every event to the 50 non-event bars with the nearest signed 1-bar return.
     - All events: +0.17 [−0.11, +0.47] ATR. BTC: +0.11 [−0.24, +0.51].
     - The body/range "displacement" quality adds nothing measurable beyond the 1-bar move. The PASS is BTC momentum after a large 1-bar return.
   - The engine's own rule (DENG) does not pass: +0.13 [−0.01, +0.28].
4. **Ranges (Q4). H4a for NR7 "passes" but is geometry.**
   - 63.1% of NR7 range breaks go with the prior 20-bar trend. Sign-flipped data with no direction dependence give 66-70% (null mean 67.8%), so real breaks go with the trend **4.7 pp less** often than geometry.
   - Criterion 4 of the registered rule is two-sided, so this registers as PASS. The reading is **not supported**.
   - Follow-through after range breaks is n.s.
   - Post-break range expansion vs random bars (+0.63 ATR for BW) is the ATR14-unit artefact E4 found: ATR-decile-matched it is +0.20, equal to the null's +0.16.
5. **Premium / discount (Q5). 0/5 pass.**
   - IS slopes are positive (momentum, +0.26 to +0.93 ATR per unit of range position). OOS they are −0.35 to +0.35 and every CI includes 0.
   - CME OOS reverts (−0.85 to −1.4 per dataset); BTC OOS is ≈ 0; BTC's yearly slope falls from +0.7 (2016-17) to ≈ 0 (2021-24) (C3).
   - The sign of the effect depends on the regime, so location gets no weight.
6. **Which side first vs direction (Q6).**
   - The study's null replicates: the F3 state calls the first-touched side −0.8 pp vs drift [−2.1, +0.5], n 43,833 bars.
   - Direction: 0/4 mean tests pass (excess y20 from −0.03 to −0.09 ATR).
   - The state's 20-bar **hit rate is 2.1-3.7 pp BELOW the drift baseline**. That is outside the null for all four states. For F3 it is negative in 6/6 markets both OOS and IS.
   - **R10.** Unlike Q1, this is not BTC-only.
     - The CME pool alone (NQ, ES, YM, RTY, CL) is below its own sign-flip band for F3 (−3.9 pp [−6.9, −0.7]), F5 (−3.1), HTF (−5.2) and the engine swing bias (−3.7). ZA3 (−1.8) is inside.
     - CME IS has the same sign: F3 −2.5 [−4.5, −0.5]. The repaired data give the same result (F3 OOS −3.9, IS −2.2 pp).
     - Each single CME market is inside its own (wide) band; only the pools resolve it.
   - The structure state is not a directional probability. If anything it is a mild contrarian sign call, with no mean edge.
7. **A11.3, swing CHoCH (the study's post-hoc 53.7% hint): not confirmed.**
   - 52.0% continuation vs 50.0% drift: +2.0 pp [−1.6, +5.3], n 834 OOS (IS +1.6 pp). NQ 15m shows +4.8 pp [+0.2, +9.3]; NQ 5m shows −0.3 pp.
   - Swing BOS shows −2.6 pp [−5.3, +0.2], which is outside the null.

The repaired-data rerun (A11.1) changes **no** verdict.

### B0.1 Verdict table (OOS estimate relative to the sign-flip null)

| Test | OOS estimate | null mean | estimate − null mean | side of band | registered verdict | reading |
|---|---|---|---|---|---|---|
| Q1_F2 | -0.021 | -0.004 | -0.016 | below | PASS | holds more than geometry |
| Q1_F3 | -0.023 | -0.005 | -0.017 | below | PASS | holds more than geometry |
| Q1_F5 | -0.023 | -0.014 | -0.009 | below | PASS | holds more than geometry |
| Q1_ZA1.5 | +0.001 | +0.011 | -0.011 | below | fail |  |
| Q1_ZA3 | +0.015 | +0.015 | -0.000 | inside | fail |  |
| Q1_ZP1.5 | -0.024 | -0.010 | -0.013 | below | PASS | holds more than geometry |
| Q1_ZP3 | -0.028 | -0.017 | -0.011 | inside | fail |  |
| Q2_F2_close | -0.039 | +0.010 | -0.048 | inside | fail |  |
| Q2_F2_wick | -0.066 | +0.005 | -0.071 | inside | fail |  |
| Q2_F3_close | -0.050 | +0.010 | -0.061 | inside | fail |  |
| Q2_F3_wick | -0.044 | +0.002 | -0.046 | inside | fail |  |
| Q2_F5_close | +0.025 | -0.004 | +0.028 | inside | fail |  |
| Q2_F5_wick | -0.011 | -0.002 | -0.009 | inside | fail |  |
| Q2_ZA1.5_close | -0.023 | +0.001 | -0.023 | inside | fail |  |
| Q2_ZA1.5_wick | +0.010 | -0.009 | +0.019 | inside | fail |  |
| Q2_ZA3_close | +0.083 | -0.011 | +0.093 | inside | fail |  |
| Q2_ZA3_wick | +0.072 | +0.008 | +0.064 | inside | fail |  |
| Q3_DB1.0 | +0.088 | +0.002 | +0.086 | inside | fail |  |
| Q3_DB1.5 | +0.214 | -0.011 | +0.225 | above | fail |  |
| Q3_DB2.0 | +0.473 | -0.019 | +0.492 | above | PASS | continuation; BTC-specific (C2) |
| Q3_DR90 | +0.110 | -0.024 | +0.133 | inside | fail |  |
| Q3_DR95 | +0.159 | -0.037 | +0.196 | above | fail |  |
| Q3_DCL | +0.010 | +0.011 | -0.001 | inside | fail |  |
| Q3_DENG | +0.134 | +0.002 | +0.133 | above | fail |  |
| Q4a_BW | +0.012 | +0.056 | -0.044 | below | fail |  |
| Q4b_BW | -0.049 | +0.016 | -0.065 | inside | fail |  |
| Q4a_NR7 | +0.131 | +0.178 | -0.047 | below | PASS | below the geometric null: NOT trend continuation |
| Q4b_NR7 | -0.066 | -0.017 | -0.050 | inside | fail |  |
| Q5_PD_F3 | -0.351 | +0.023 | -0.374 | below | fail |  |
| Q5_PD_F5 | -0.144 | -0.010 | -0.133 | inside | fail |  |
| Q5_PD_ICT | -0.027 | -0.005 | -0.022 | inside | fail |  |
| Q5_PD_ZA3 | +0.354 | +0.032 | +0.322 | inside | fail |  |
| Q5_PD_N20 | +0.168 | -0.136 | +0.304 | inside | fail |  |
| Q6_F3 | -0.085 | -0.001 | -0.084 | below | fail |  |
| Q6_F5 | -0.063 | -0.018 | -0.045 | inside | fail |  |
| Q6_ZA3 | -0.029 | -0.008 | -0.021 | inside | fail |  |
| Q6_HTF | -0.053 | +0.013 | -0.066 | inside | fail |  |
| Q6R_F3 | -0.008 | -0.001 | -0.007 | inside | fail |  |
| A_SCHOCH | +0.020 | +0.000 | +0.019 | inside | fail |  |

"Side of band" is where the OOS estimate falls relative to the 2.5-97.5% band of 20 sign-flip copies. For Q1 the null itself is not 0 (pivot selection geometry); for Q4a it is far above 0 (box geometry). That is why the null, not 0, is the right reference for those two questions.

#### Primary tests (pooled 1h family; OOS = last 40%; 95% circular day-block bootstrap CI, block 4 days, 2,000 reps)

Pass = (1) OOS CI excludes 0, (2) IS same sign, (3) Holm-adjusted OOS p < 0.05 within the question, (4) OOS estimate outside the 20-copy sign-flip null band. Units: Q1 share (S10 − distance-matched baseline); Q2/Q3/Q4b/Q6 excess y20 in ATR; Q4a P(with trend) − 0.5; Q5 OLS slope of demeaned R20 (ATR) on (pos − 0.5); Q6R/A first-touch accuracy − drift baseline.

| Test | n IS / OOS | IS estimate [CI] | OOS estimate [CI] | p OOS | Holm | BH | sign-flip band | criteria 1-4 | PASS | repaired-data OOS [CI] · Holm · pass |
|---|---|---|---|---|---|---|---|---|---|---|
| Q1_F2 | 19245 / 12654 | -0.019 [-0.025, -0.013] | -0.021 [-0.028, -0.013] | 5.87e-08 | 4.11e-07 | 1.14e-06 | [-0.012, +0.004] | YYYY | **PASS** | -0.020 [-0.028, -0.013] · 4.86e-07 · PASS |
| Q1_F3 | 13743 / 9038 | -0.022 [-0.030, -0.016] | -0.023 [-0.032, -0.014] | 9.64e-07 | 4.82e-06 | 9.4e-06 | [-0.015, +0.003] | YYYY | **PASS** | -0.023 [-0.032, -0.014] · 6.15e-06 · PASS |
| Q1_F5 | 8815 / 5790 | -0.026 [-0.034, -0.017] | -0.023 [-0.034, -0.012] | 3.81e-05 | 0.000152 | 0.000297 | [-0.022, -0.004] | YYYY | **PASS** | -0.022 [-0.033, -0.012] · 0.0002 · PASS |
| Q1_ZA1.5 | 11956 / 8203 | -0.006 [-0.014, +0.003] | +0.001 [-0.008, +0.009] | 0.892 | 0.892 | 0.899 | [+0.005, +0.019] | nnnY | no | +0.002 [-0.007, +0.011] · 0.67 · no |
| Q1_ZA3 | 3422 / 2549 | -0.018 [-0.031, -0.005] | +0.015 [-0.000, +0.030] | 0.0504 | 0.101 | 0.218 | [+0.005, +0.026] | nnnn | no | +0.016 [-0.000, +0.031] · 0.0949 · no |
| Q1_ZP1.5 | 13650 / 7692 | -0.010 [-0.017, -0.003] | -0.024 [-0.033, -0.015] | 5.45e-07 | 3.27e-06 | 7.08e-06 | [-0.018, -0.002] | YYYY | **PASS** | -0.025 [-0.034, -0.015] · 1.76e-06 · PASS |
| Q1_ZP3 | 5510 / 2935 | -0.009 [-0.020, +0.003] | -0.028 [-0.041, -0.014] | 5.11e-05 | 0.000153 | 0.000332 | [-0.031, -0.001] | YYYn | no | -0.022 [-0.036, -0.008] · 0.00562 · no |
| Q2_F2_close | 6537 / 4263 | +0.136 [+0.041, +0.234] | -0.039 [-0.151, +0.078] | 0.502 | 1 | 0.709 | [-0.066, +0.106] | nnnn | no | -0.040 [-0.154, +0.077] · 1 · no |
| Q2_F2_wick | 9063 / 5949 | +0.135 [+0.060, +0.212] | -0.066 [-0.160, +0.030] | 0.176 | 1 | 0.459 | [-0.085, +0.107] | nnnn | no | -0.068 [-0.162, +0.029] · 1 · no |
| Q2_F3_close | 4865 / 3161 | +0.169 [+0.058, +0.289] | -0.050 [-0.189, +0.094] | 0.478 | 1 | 0.709 | [-0.087, +0.119] | nnnn | no | -0.049 [-0.188, +0.095] · 1 · no |
| Q2_F3_wick | 6520 / 4277 | +0.142 [+0.049, +0.237] | -0.044 [-0.156, +0.072] | 0.443 | 1 | 0.709 | [-0.101, +0.100] | nnnn | no | -0.042 [-0.153, +0.074] · 1 · no |
| Q2_F5_close | 3220 / 2124 | +0.232 [+0.088, +0.378] | +0.025 [-0.148, +0.192] | 0.774 | 1 | 0.898 | [-0.103, +0.110] | nYnn | no | +0.027 [-0.146, +0.192] · 1 · no |
| Q2_F5_wick | 4184 / 2793 | +0.165 [+0.039, +0.285] | -0.011 [-0.152, +0.134] | 0.877 | 1 | 0.899 | [-0.128, +0.107] | nnnn | no | -0.007 [-0.146, +0.141] · 1 · no |
| Q2_ZA1.5_close | 4148 / 2838 | +0.209 [+0.079, +0.335] | -0.023 [-0.177, +0.144] | 0.783 | 1 | 0.898 | [-0.091, +0.132] | nnnn | no | -0.024 [-0.179, +0.144] · 1 · no |
| Q2_ZA1.5_wick | 5678 / 3893 | +0.196 [+0.094, +0.311] | +0.010 [-0.109, +0.140] | 0.879 | 1 | 0.899 | [-0.107, +0.108] | nYnn | no | +0.010 [-0.114, +0.138] · 1 · no |
| Q2_ZA3_close | 1317 / 993 | +0.400 [+0.200, +0.637] | +0.083 [-0.144, +0.333] | 0.502 | 1 | 0.709 | [-0.152, +0.218] | nYnn | no | +0.104 [-0.130, +0.352] · 1 · no |
| Q2_ZA3_wick | 1575 / 1213 | +0.385 [+0.212, +0.564] | +0.072 [-0.138, +0.293] | 0.515 | 1 | 0.709 | [-0.101, +0.228] | nYnn | no | +0.079 [-0.123, +0.300] · 1 · no |
| Q3_DB1.0 | 5849 / 4299 | +0.224 [+0.126, +0.323] | +0.088 [-0.037, +0.211] | 0.171 | 0.342 | 0.459 | [-0.134, +0.158] | nYnn | no | +0.088 [-0.037, +0.211] · 0.344 · no |
| Q3_DB1.5 | 2599 / 2026 | +0.308 [+0.154, +0.473] | +0.214 [+0.029, +0.401] | 0.0206 | 0.124 | 0.1 | [-0.145, +0.103] | YYnY | no | +0.214 [+0.030, +0.400] · 0.125 · no |
| Q3_DB2.0 | 1327 / 1043 | +0.401 [+0.186, +0.625] | +0.473 [+0.187, +0.782] | 0.00176 | 0.0123 | 0.0098 | [-0.173, +0.240] | YYYY | **PASS** | +0.473 [+0.186, +0.782] · 0.0125 · PASS |
| Q3_DR90 | 4280 / 3142 | +0.096 [-0.017, +0.217] | +0.110 [-0.006, +0.240] | 0.0837 | 0.324 | 0.251 | [-0.101, +0.124] | nYnn | no | +0.109 [-0.008, +0.240] · 0.344 · no |
| Q3_DR95 | 2441 / 1782 | +0.125 [-0.019, +0.276] | +0.159 [-0.013, +0.338] | 0.068 | 0.324 | 0.223 | [-0.191, +0.122] | nYnY | no | +0.158 [-0.014, +0.338] · 0.344 · no |
| Q3_DCL | 8242 / 5841 | +0.065 [-0.027, +0.157] | +0.010 [-0.093, +0.111] | 0.852 | 0.852 | 0.899 | [-0.057, +0.086] | nYnn | no | +0.009 [-0.095, +0.111] · 0.868 · no |
| Q3_DENG | 4938 / 3672 | +0.335 [+0.203, +0.465] | +0.134 [-0.007, +0.279] | 0.0647 | 0.324 | 0.223 | [-0.125, +0.094] | nYnY | no | +0.133 [-0.008, +0.276] · 0.344 · no |
| Q4a_BW | 1850 / 1173 | +0.042 [+0.020, +0.066] | +0.012 [-0.020, +0.041] | 0.457 | 1 | 0.709 | [+0.037, +0.081] | nYnY | no | +0.010 [-0.022, +0.038] · 1 · no |
| Q4b_BW | 1853 / 1174 | +0.307 [+0.099, +0.533] | -0.049 [-0.334, +0.248] | 0.744 | 1 | 0.898 | [-0.133, +0.131] | nnnn | no | -0.047 [-0.333, +0.278] · 1 · no |
| Q4a_NR7 | 2700 / 1671 | +0.163 [+0.143, +0.180] | +0.131 [+0.108, +0.155] | 0 | 0 | 0 | [+0.164, +0.197] | YYYY | **PASS** | +0.130 [+0.107, +0.154] · 0 · PASS |
| Q4b_NR7 | 2701 / 1672 | +0.294 [+0.118, +0.476] | -0.066 [-0.260, +0.145] | 0.528 | 1 | 0.709 | [-0.157, +0.145] | nnnn | no | -0.055 [-0.243, +0.160] · 1 · no |
| Q5_PD_F3 | 47802 / 31117 | +0.328 [+0.050, +0.609] | -0.351 [-0.740, +0.020] | 0.0687 | 0.343 | 0.223 | [-0.281, +0.313] | nnnY | no | -0.340 [-0.729, +0.028] · 0.389 · no |
| Q5_PD_F5 | 46924 / 31031 | +0.264 [-0.081, +0.616] | -0.144 [-0.579, +0.309] | 0.529 | 1 | 0.709 | [-0.389, +0.303] | nnnn | no | -0.122 [-0.556, +0.325] · 1 · no |
| Q5_PD_ICT | 68321 / 45068 | +0.397 [+0.074, +0.716] | -0.027 [-0.457, +0.395] | 0.899 | 1 | 0.899 | [-0.328, +0.297] | nnnn | no | -0.007 [-0.432, +0.407] · 1 · no |
| Q5_PD_ZA3 | 45980 / 30216 | +0.929 [+0.492, +1.375] | +0.354 [-0.180, +0.904] | 0.199 | 0.795 | 0.484 | [-0.252, +0.356] | nYnn | no | +0.415 [-0.112, +0.948] · 0.52 · no |
| Q5_PD_N20 | 68793 / 45480 | +0.679 [+0.175, +1.153] | +0.168 [-0.375, +0.722] | 0.546 | 1 | 0.709 | [-0.560, +0.335] | nYnn | no | +0.157 [-0.391, +0.704] · 1 · no |
| Q6_F3 | 68793 / 45480 | +0.057 [-0.038, +0.163] | -0.085 [-0.224, +0.049] | 0.212 | 0.849 | 0.487 | [-0.070, +0.104] | nnnY | no | -0.084 [-0.223, +0.052] · 0.875 · no |
| Q6_F5 | 68793 / 45480 | +0.081 [-0.021, +0.195] | -0.063 [-0.200, +0.070] | 0.374 | 1 | 0.709 | [-0.108, +0.075] | nnnn | no | -0.063 [-0.201, +0.070] · 1 · no |
| Q6_ZA3 | 68793 / 45480 | +0.011 [-0.101, +0.127] | -0.029 [-0.173, +0.122] | 0.699 | 1 | 0.879 | [-0.119, +0.093] | nnnn | no | -0.029 [-0.170, +0.120] · 1 · no |
| Q6_HTF | 68793 / 45480 | +0.030 [-0.084, +0.150] | -0.053 [-0.199, +0.091] | 0.475 | 1 | 0.709 | [-0.115, +0.090] | nnnn | no | -0.044 [-0.184, +0.100] · 1 · no |
| Q6R_F3 | 66362 / 43833 | -0.005 [-0.017, +0.006] | -0.008 [-0.021, +0.005] | 0.249 | 0.249 | 0.539 | [-0.009, +0.010] | nYnn | no | -0.008 [-0.021, +0.005] · 0.253 · no |
| A_SCHOCH | 1155 / 812 | +0.016 [-0.013, +0.044] | +0.020 [-0.016, +0.053] | 0.263 | 0.263 | 0.539 | [-0.039, +0.033] | nYnn | no | +0.018 [-0.017, +0.052] · 0.294 · no |

#### Per-dataset OOS point estimates (n) — sign consistency

| Test | NQ_1h | ES_1h | YM_1h | RTY_1h | CL_1h | BTC_1h | same sign as pooled |
|---|---|---|---|---|---|---|---|
| Q1_F2 | -0.015 (1769) | -0.013 (559) | -0.024 (563) | -0.034 (544) | -0.035 (325) | -0.021 (8894) | 6/6 |
| Q1_F3 | -0.015 (1249) | -0.020 (391) | -0.022 (399) | -0.040 (377) | -0.029 (234) | -0.023 (6388) | 6/6 |
| Q1_F5 | -0.039 (777) | -0.037 (244) | -0.074 (241) | -0.040 (241) | -0.039 (144) | -0.014 (4143) | 6/6 |
| Q1_ZA1.5 | +0.002 (1111) | +0.039 (372) | +0.016 (367) | +0.001 (367) | +0.003 (233) | -0.003 (5753) | 5/6 |
| Q1_ZA3 | -0.017 (368) | +0.037 (120) | +0.023 (126) | +0.031 (138) | +0.006 (62) | +0.019 (1735) | 5/6 |
| Q1_ZP1.5 | -0.024 (1343) | -0.022 (478) | -0.029 (419) | -0.031 (414) | -0.028 (439) | -0.022 (4599) | 6/6 |
| Q1_ZP3 | -0.032 (597) | -0.015 (211) | -0.038 (197) | -0.031 (184) | -0.059 (252) | -0.021 (1494) | 6/6 |
| Q2_F2_close | +0.044 (664) | -0.316 (204) | -0.086 (210) | -0.189 (189) | -0.328 (111) | -0.014 (2885) | 5/6 |
| Q2_F2_wick | -0.063 (886) | -0.198 (270) | -0.340 (275) | -0.408 (265) | -0.472 (158) | -0.002 (4095) | 6/6 |
| Q2_F3_close | -0.123 (483) | -0.370 (153) | -0.122 (151) | -0.323 (136) | -0.485 (76) | +0.026 (2162) | 5/6 |
| Q2_F3_wick | -0.181 (630) | -0.242 (196) | -0.324 (193) | -0.501 (186) | -0.707 (109) | +0.069 (2963) | 5/6 |
| Q2_F5_close | -0.075 (306) | -0.417 (103) | -0.296 (92) | -0.170 (91) | -0.600 (53) | +0.130 (1479) | 1/6 |
| Q2_F5_wick | -0.083 (386) | -0.132 (124) | -0.279 (114) | -0.371 (122) | -0.858 (70) | +0.078 (1977) | 5/6 |
| Q2_ZA1.5_close | -0.149 (404) | -0.631 (140) | -0.248 (131) | -0.626 (134) | -0.452 (79) | +0.121 (1950) | 5/6 |
| Q2_ZA1.5_wick | -0.057 (545) | -0.329 (191) | -0.138 (175) | -0.505 (182) | -0.472 (112) | +0.112 (2688) | 1/6 |
| Q2_ZA3_close | -0.099 (155) | +0.424 (48) | -0.436 (50) | -0.343 (56) | -0.525 (26) | +0.200 (658) | 2/6 |
| Q2_ZA3_wick | +0.019 (176) | +0.406 (57) | -0.205 (61) | -0.169 (69) | -0.971 (28) | +0.137 (822) | 3/6 |
| Q3_DB1.0 | -0.118 (672) | -0.274 (202) | -0.012 (207) | -0.278 (205) | -0.046 (115) | +0.199 (2898) | 1/6 |
| Q3_DB1.5 | +0.195 (299) | +0.212 (100) | -0.023 (104) | -0.189 (104) | +0.519 (43) | +0.257 (1376) | 4/6 |
| Q3_DB2.0 | +0.228 (168) | +0.164 (40) | +0.316 (46) | -0.106 (58) | -0.118 (19) | +0.622 (712) | 4/6 |
| Q3_DR90 | +0.270 (490) | -0.286 (150) | -0.082 (136) | -0.027 (143) | -0.178 (82) | +0.133 (2141) | 2/6 |
| Q3_DR95 | +0.059 (269) | -0.249 (92) | +0.196 (89) | -0.008 (86) | -0.905 (45) | +0.262 (1201) | 3/6 |
| Q3_DCL | +0.066 (992) | -0.072 (268) | +0.153 (279) | -0.023 (272) | -0.256 (163) | +0.004 (3867) | 3/6 |
| Q3_DENG | -0.024 (592) | -0.084 (179) | -0.111 (173) | -0.465 (186) | +0.082 (88) | +0.253 (2454) | 2/6 |
| Q4a_BW | +0.028 (229) | +0.071 (56) | +0.009 (57) | +0.100 (70) | +0.042 (24) | -0.007 (737) | 5/6 |
| Q4b_BW | -0.286 (229) | -0.128 (56) | -0.100 (57) | -0.468 (70) | -0.481 (24) | +0.088 (738) | 5/6 |
| Q4a_NR7 | +0.212 (288) | +0.076 (99) | +0.062 (89) | +0.179 (84) | +0.200 (40) | +0.114 (1071) | 6/6 |
| Q4b_NR7 | -0.055 (288) | -0.560 (99) | -0.679 (89) | -0.675 (85) | -0.438 (40) | +0.089 (1071) | 5/6 |
| Q5_PD_F3 | -1.196 (4216) | -1.163 (1324) | -0.845 (1320) | -1.375 (1374) | -1.067 (805) | +0.025 (22078) | 5/6 |
| Q5_PD_F5 | -0.697 (4239) | -0.878 (1331) | -0.799 (1408) | -1.158 (1412) | -2.236 (806) | +0.227 (21835) | 5/6 |
| Q5_PD_ICT | -0.623 (6560) | -1.088 (2083) | -1.129 (2053) | -1.176 (2058) | -1.174 (1203) | +0.427 (31111) | 5/6 |
| Q5_PD_ZA3 | +0.636 (4111) | +0.456 (1262) | -0.784 (1347) | -1.343 (1352) | -3.158 (770) | +0.649 (21374) | 3/6 |
| Q5_PD_N20 | -0.307 (6696) | -1.858 (2086) | -2.046 (2086) | -1.430 (2086) | -5.999 (1203) | +0.644 (31323) | 1/6 |
| Q6_F3 | -0.095 (6696) | -0.418 (2086) | -0.261 (2086) | -0.136 (2086) | -0.661 (1203) | -0.024 (31323) | 6/6 |
| Q6_F5 | -0.060 (6696) | -0.480 (2086) | -0.385 (2086) | +0.007 (2086) | -0.589 (1203) | +0.002 (31323) | 4/6 |
| Q6_ZA3 | -0.097 (6696) | -0.114 (2086) | -0.185 (2086) | -0.079 (2086) | -0.279 (1203) | +0.015 (31323) | 5/6 |
| Q6_HTF | -0.212 (6696) | -0.229 (2086) | -1.020 (2086) | +0.008 (2086) | -0.326 (1203) | +0.064 (31323) | 4/6 |
| Q6R_F3 | -0.011 (6614) | -0.003 (2042) | +0.010 (2015) | -0.012 (2036) | -0.050 (1185) | -0.007 (29941) | 5/6 |
| A_SCHOCH | +0.036 (140) | +0.000 (46) | +0.142 (39) | -0.025 (40) | -0.050 (20) | +0.014 (527) | 4/6 |

Reading: for every test except Q1 (6/6) and Q4a_NR7 (6/6, geometric), the per-market signs disagree or BTC (≈ 70% of OOS events) sets the pooled sign.

#### Intraday timeframe family (NQ_5m, NQ_15m; same instrument as NQ_1h; block 2 days)

| Test | NQ_15m IS | NQ_15m OOS [CI] | band | NQ_5m IS | NQ_5m OOS [CI] | band |
|---|---|---|---|---|---|---|
| Q1_F2 | -0.003 | +0.000 [-0.010, +0.010] | [-0.003, +0.012] | -0.005 | -0.005 [-0.010, +0.000] | [-0.002, +0.005] |
| Q1_F3 | -0.010 | -0.008 [-0.020, +0.003] | [-0.005, +0.011] | -0.010 | -0.007 [-0.013, -0.000] | [-0.004, +0.005] |
| Q1_F5 | -0.022 | -0.014 [-0.029, +0.002] | [-0.018, +0.004] | -0.017 | -0.014 [-0.022, -0.006] | [-0.010, +0.004] |
| Q1_ZA1.5 | +0.057 | +0.042 [+0.030, +0.054] | [+0.042, +0.068] | +0.024 | +0.012 [+0.005, +0.018] | [+0.020, +0.029] |
| Q1_ZA3 | +0.041 | +0.037 [+0.018, +0.058] | [+0.032, +0.064] | +0.023 | +0.021 [+0.011, +0.032] | [+0.017, +0.036] |
| Q1_ZP1.5 | +0.027 | +0.010 [-0.000, +0.020] | [+0.010, +0.029] | +0.003 | -0.007 [-0.013, -0.001] | [-0.001, +0.008] |
| Q1_ZP3 | +0.025 | +0.016 [-0.001, +0.034] | [+0.013, +0.039] | +0.008 | +0.000 [-0.008, +0.010] | [-0.004, +0.008] |
| Q2_F2_close | -0.060 | +0.025 [-0.133, +0.184] | [-0.067, +0.130] | +0.028 | -0.037 [-0.116, +0.042] | [-0.054, +0.064] |
| Q2_F2_wick | -0.010 | +0.040 [-0.080, +0.158] | [-0.053, +0.130] | +0.001 | -0.053 [-0.115, +0.010] | [-0.044, +0.053] |
| Q2_F3_close | -0.003 | +0.072 [-0.114, +0.263] | [-0.071, +0.160] | +0.048 | -0.079 [-0.175, +0.014] | [-0.059, +0.059] |
| Q2_F3_wick | +0.015 | +0.105 [-0.048, +0.257] | [-0.060, +0.161] | +0.020 | -0.059 [-0.133, +0.019] | [-0.058, +0.068] |
| Q2_F5_close | -0.032 | +0.130 [-0.090, +0.357] | [-0.086, +0.223] | +0.045 | -0.016 [-0.128, +0.098] | [-0.078, +0.089] |
| Q2_F5_wick | +0.050 | +0.201 [+0.014, +0.390] | [-0.130, +0.179] | +0.034 | -0.011 [-0.101, +0.078] | [-0.060, +0.087] |
| Q2_ZA1.5_close | -0.008 | +0.115 [-0.089, +0.324] | [-0.143, +0.141] | +0.065 | -0.049 [-0.151, +0.053] | [-0.037, +0.048] |
| Q2_ZA1.5_wick | -0.038 | +0.072 [-0.093, +0.232] | [-0.071, +0.134] | +0.039 | +0.021 [-0.062, +0.109] | [-0.043, +0.060] |
| Q2_ZA3_close | -0.011 | -0.054 [-0.391, +0.302] | [-0.164, +0.243] | -0.077 | +0.097 [-0.089, +0.290] | [-0.104, +0.202] |
| Q2_ZA3_wick | +0.018 | -0.001 [-0.302, +0.310] | [-0.113, +0.178] | -0.029 | +0.140 [-0.027, +0.311] | [-0.103, +0.136] |
| Q3_DB1.0 | +0.116 | +0.033 [-0.127, +0.193] | [-0.060, +0.143] | +0.095 | +0.028 [-0.073, +0.134] | [-0.099, +0.083] |
| Q3_DB1.5 | +0.112 | +0.179 [-0.102, +0.461] | [-0.244, +0.177] | +0.124 | +0.016 [-0.149, +0.193] | [-0.164, +0.166] |
| Q3_DB2.0 | +0.134 | +0.215 [-0.191, +0.662] | [-0.250, +0.436] | +0.134 | +0.329 [+0.013, +0.654] | [-0.137, +0.313] |
| Q3_DR90 | +0.026 | +0.047 [-0.127, +0.216] | [-0.086, +0.178] | +0.092 | +0.068 [-0.036, +0.168] | [-0.074, +0.074] |
| Q3_DR95 | +0.118 | -0.024 [-0.329, +0.259] | [-0.160, +0.266] | +0.123 | +0.043 [-0.080, +0.168] | [-0.116, +0.086] |
| Q3_DCL | +0.099 | +0.053 [-0.082, +0.185] | [-0.052, +0.128] | +0.056 | +0.058 [-0.019, +0.136] | [-0.049, +0.075] |
| Q3_DENG | +0.171 | +0.053 [-0.148, +0.243] | [-0.131, +0.205] | +0.122 | +0.070 [-0.046, +0.193] | [-0.105, +0.094] |
| Q4a_BW | +0.062 | +0.087 [+0.043, +0.127] | [+0.041, +0.088] | +0.076 | +0.047 [+0.027, +0.068] | [+0.052, +0.096] |
| Q4b_BW | -0.120 | +0.048 [-0.318, +0.437] | [-0.194, +0.287] | +0.014 | -0.048 [-0.238, +0.136] | [-0.140, +0.144] |
| Q4a_NR7 | +0.169 | +0.173 [+0.141, +0.202] | [+0.160, +0.205] | +0.154 | +0.142 [+0.128, +0.155] | [+0.155, +0.184] |
| Q4b_NR7 | +0.013 | -0.101 [-0.375, +0.168] | [-0.174, +0.202] | +0.065 | -0.004 [-0.140, +0.130] | [-0.101, +0.122] |
| Q5_PD_F3 | +0.061 | +0.413 [-0.010, +0.800] | [-0.311, +0.361] | +0.155 | +0.017 [-0.202, +0.238] | [-0.257, +0.213] |
| Q5_PD_F5 | -0.086 | +0.512 [-0.003, +1.006] | [-0.427, +0.604] | +0.241 | +0.193 [-0.069, +0.449] | [-0.162, +0.290] |
| Q5_PD_ICT | +0.047 | +0.107 [-0.325, +0.508] | [-0.264, +0.568] | +0.199 | +0.035 [-0.204, +0.284] | [-0.192, +0.185] |
| Q5_PD_ZA3 | +0.102 | +0.296 [-0.515, +1.108] | [-0.456, +0.853] | +0.037 | +0.449 [+0.106, +0.791] | [-0.371, +0.271] |
| Q5_PD_N20 | +0.065 | -0.203 [-1.001, +0.521] | [-0.479, +0.567] | +0.124 | -0.062 [-0.481, +0.330] | [-0.588, +0.249] |
| Q6_F3 | +0.035 | +0.057 [-0.101, +0.206] | [-0.083, +0.135] | +0.073 | -0.021 [-0.105, +0.061] | [-0.034, +0.063] |
| Q6_F5 | +0.092 | +0.120 [-0.049, +0.292] | [-0.065, +0.179] | +0.039 | +0.020 [-0.072, +0.117] | [-0.049, +0.081] |
| Q6_ZA3 | +0.105 | -0.088 [-0.282, +0.098] | [-0.173, +0.148] | -0.003 | +0.096 [+0.007, +0.195] | [-0.090, +0.080] |
| Q6_HTF | +0.042 | -0.054 [-0.270, +0.157] | [-0.195, +0.178] | +0.044 | +0.068 [-0.025, +0.171] | [-0.080, +0.072] |
| Q6R_F3 | +0.009 | +0.006 [-0.010, +0.022] | [-0.012, +0.016] | +0.007 | -0.002 [-0.011, +0.007] | [-0.006, +0.007] |
| A_SCHOCH | -0.007 | +0.048 [+0.002, +0.093] | [-0.026, +0.031] | -0.009 | -0.003 [-0.028, +0.024] | [-0.018, +0.027] |

Reading: on NQ 5m/15m only Q1 F3/F5 (5m), Q3 DB2.0 (5m, +0.33 ATR) and A_SCHOCH (15m) clear their bands, and none of them does on both timeframes. NQ_5m, NQ_15m and NQ_1h are one instrument: this is a timeframe check, not new evidence.

**R10 correction of the reading above (recomputed from `out/results.json`).** 21 of the 78 OOS estimates lie outside their 20-copy bands. With a band this coarse, roughly 8-11 would by chance.
- **NQ_15m (6):** below the band are Q1_F3 and Q1_ZP1.5 (by 0.0001); above are Q2_F5_wick, Q3_DB1.5, Q5_PD_F3 and A_SCHOCH.
- **NQ_5m (15):**
  - below the band: Q1_F2, F3, F5, ZP1.5 and ZA1.5; Q2_F2_wick, F3_close, F3_wick and ZA1.5_close (post-break reversal); Q4a_BW and Q4a_NR7 (geometry);
  - above the band: Q2_ZA3_wick, Q3_DB2.0, Q5_PD_ZA3 and Q6_ZA3.
- So Q1_F3 *does* clear its band on both timeframes.
- With a null rounded to the same tick grid (R10, see the R10 section), NQ_5m Q1_F3 falls inside its band (tick ties); Q1_F5 stays outside.

### B1. Q1 pivot methods: lag, density, stability

#### Q1 pivots: lag, density, alternation, swing size (descriptive; all eligible confirmed pivots)

| Method | family | pivots | lag mean / median / p90 (bars) | pivots per session day | per 100 bars | same-type repeats | swing size mean / median (ATR) |
|---|---|---|---|---|---|---|---|
| F2 | 1h | 31899 | 2.0 / 2 / 2.0 | 6.55 | 27.88 | 20.6% | 2.38 / 2.06 |
| F2 | NQ_15m | 18570 | 2.0 / 2 / 2.0 | 24.43 | 26.84 | 18.8% | 2.36 / 2.04 |
| F2 | NQ_5m | 55908 | 2.0 / 2 / 2.0 | 73.18 | 26.75 | 18.5% | 2.40 / 2.10 |
| F3 | 1h | 22781 | 3.0 / 3 / 3.0 | 4.68 | 19.91 | 20.8% | 2.86 / 2.52 |
| F3 | NQ_15m | 13302 | 3.0 / 3 / 3.0 | 17.50 | 19.22 | 19.1% | 2.80 / 2.45 |
| F3 | NQ_5m | 39684 | 3.0 / 3 / 3.0 | 51.94 | 18.98 | 18.1% | 2.85 / 2.51 |
| F5 | 1h | 14605 | 5.0 / 5 / 5.0 | 3.00 | 12.76 | 20.6% | 3.66 / 3.25 |
| F5 | NQ_15m | 8302 | 5.0 / 5 / 5.0 | 10.92 | 12.00 | 18.9% | 3.58 / 3.12 |
| F5 | NQ_5m | 25429 | 5.0 / 5 / 5.0 | 33.28 | 12.17 | 17.7% | 3.59 / 3.18 |
| ZA1.5 | 1h | 20159 | 2.4 / 1 / 5.0 | 4.14 | 17.64 | 0.0% | 3.14 / 2.71 |
| ZA1.5 | NQ_15m | 11904 | 2.3 / 1 / 5.0 | 15.66 | 17.20 | 0.0% | 3.25 / 2.72 |
| ZA1.5 | NQ_5m | 36801 | 2.2 / 2 / 4.0 | 48.17 | 17.61 | 0.0% | 3.10 / 2.65 |
| ZA3 | 1h | 5971 | 8.2 / 6 / 16.8 | 1.23 | 5.24 | 0.2% | 6.04 / 5.22 |
| ZA3 | NQ_15m | 3634 | 8.2 / 5 / 19.0 | 4.78 | 5.25 | 0.0% | 6.66 / 5.11 |
| ZA3 | NQ_5m | 10357 | 7.9 / 6 / 16.0 | 13.56 | 4.95 | 0.0% | 6.27 / 5.05 |
| ZP1.5 | 1h | 21342 | 2.1 / 1 / 4.6 | 4.38 | 18.70 | 0.1% | 2.82 / 2.35 |
| ZP1.5 | NQ_15m | 13656 | 1.9 / 1 / 4.0 | 17.97 | 19.73 | 0.0% | 2.77 / 2.31 |
| ZP1.5 | NQ_5m | 45267 | 1.8 / 1 / 3.0 | 59.25 | 21.66 | 0.0% | 2.54 / 2.08 |
| ZP3 | 1h | 8445 | 5.0 / 2 / 12.9 | 1.73 | 7.42 | 0.1% | 4.37 / 3.52 |
| ZP3 | NQ_15m | 5789 | 4.1 / 2 / 10.0 | 7.62 | 8.37 | 0.0% | 4.23 / 3.35 |
| ZP3 | NQ_5m | 20153 | 3.7 / 1 / 8.0 | 26.38 | 9.64 | 0.0% | 3.65 / 2.84 |

#### Q1 stability: share traded through within N bars (S_N), distance-matched random level (B_N), difference D_N (pooled 1h, OOS)

| Method | n OOS | S5 | B5 | D5 [CI] | S10 | B10 | D10 [CI] | S20 | B20 | D20 [CI] | median distance d (ATR) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| F2 | 12654 | 0.411 | 0.436 | -0.025 [-0.033, -0.017] | 0.545 | 0.566 | -0.021 [-0.028, -0.013] | 0.678 | 0.691 | -0.013 [-0.020, -0.006] | 1.02 |
| F3 | 9038 | 0.346 | 0.372 | -0.026 [-0.035, -0.018] | 0.481 | 0.503 | -0.023 [-0.032, -0.014] | 0.624 | 0.636 | -0.013 [-0.022, -0.004] | 1.25 |
| F5 | 5790 | 0.264 | 0.287 | -0.024 [-0.035, -0.013] | 0.392 | 0.414 | -0.023 [-0.034, -0.012] | 0.540 | 0.557 | -0.016 [-0.028, -0.006] | 1.63 |
| ZA1.5 | 8203 | 0.293 | 0.291 | +0.002 [-0.007, +0.011] | 0.436 | 0.436 | +0.001 [-0.008, +0.009] | 0.582 | 0.593 | -0.010 [-0.019, -0.002] | 1.50 |
| ZA3 | 2549 | 0.102 | 0.099 | +0.003 [-0.008, +0.015] | 0.213 | 0.197 | +0.015 [-0.000, +0.030] | 0.328 | 0.341 | -0.013 [-0.031, +0.004] | 2.94 |
| ZP1.5 | 7692 | 0.325 | 0.340 | -0.014 [-0.024, -0.005] | 0.453 | 0.477 | -0.024 [-0.033, -0.015] | 0.597 | 0.619 | -0.022 [-0.031, -0.013] | 1.37 |
| ZP3 | 2935 | 0.195 | 0.211 | -0.017 [-0.030, -0.004] | 0.301 | 0.329 | -0.028 [-0.041, -0.014] | 0.422 | 0.473 | -0.051 [-0.066, -0.035] | 2.19 |

Same, intraday OOS (D10 [CI]): NQ_15m F3: -0.008 [-0.020, +0.003]; NQ_15m F5: -0.014 [-0.029, +0.002]; NQ_15m ZA3: +0.037 [+0.018, +0.058]; NQ_5m F3: -0.007 [-0.013, -0.000]; NQ_5m F5: -0.014 [-0.022, -0.006]; NQ_5m ZA3: +0.021 [+0.011, +0.032]

#### Q1 pivot density by ET session segment (pivots per 100 bars; NQ; added descriptive A11.5)

| Series | Method | Asia 18-03 | London 03-09:30 | NY 09:30-16 | post 16-18 |
|---|---|---|---|---|---|
| NQ_1h | F3 | 18.33 | 18.13 | 21.45 | 15.74 |
| NQ_1h | F5 | 11.57 | 10.07 | 13.44 | 15.32 |
| NQ_1h | ZA1.5 | 7.89 | 18.32 | 29.94 | 10.92 |
| NQ_1h | ZA3 | 2.89 | 6.58 | 9.44 | 3.40 |
| NQ_15m | F3 | 18.88 | 19.60 | 18.08 | 27.51 |
| NQ_15m | F5 | 12.02 | 11.79 | 12.22 | 11.71 |
| NQ_15m | ZA1.5 | 11.01 | 22.31 | 21.95 | 9.20 |
| NQ_15m | ZA3 | 3.82 | 6.10 | 6.82 | 2.54 |
| NQ_5m | F3 | 19.37 | 19.11 | 18.26 | 19.38 |
| NQ_5m | F5 | 12.37 | 12.06 | 11.83 | 13.17 |
| NQ_5m | ZA1.5 | 16.10 | 20.34 | 18.34 | 8.31 |
| NQ_5m | ZA3 | 4.52 | 5.48 | 5.31 | 3.09 |

Reading:
- **Lag.**
  - Fractal lag is exactly p bars.
  - ATR-ZigZag lag varies: ZA1.5 has mean 2.4, median 1, p90 5; ZA3 has mean 8.2, median 6, p90 17.
  - Percentage ZigZag lags less on 5m: the percentage threshold is fixed while ATR is high during RTH.
- **Density.**
  - F3 gives about 19 pivots per 100 bars on every timeframe, F5 about 12. That is 4.7 and 3.0 per session day on 1h.
  - About 19-21% of consecutive fractal pivots repeat the same type (two highs in a row). ZigZag alternates by construction.
- **Sessions.**
  - Fractal density is flat across ET sessions (NQ 5m F3: 18.3-19.4 per 100 bars), so Asia produces as many fractal pivots as New York.
  - **R10:** on 1h it is only roughly flat. NQ_1h F3 is 18.3 / 18.1 / 21.5 / 15.7 per 100 bars, so NY is about 17% denser than Asia. The 15m "post" cell (27.5) covers 4 bars a day.
  - ATR-ZigZag density follows the session: NQ 1h ZA1.5 gives 7.9 in Asia vs 29.9 in NY. ATR14 is not time-of-day deseasonalised, so it carries New York's ranges into Asia.
- **Stability.**
  - Fractal levels are taken out within 5-20 bars 1.3-2.6 pp less often than distance-matched random levels. In C1 every fractal D5/D10/D20 is outside its null band.
  - ZigZag levels match their null at N = 10. The random-level baseline is biased upward for ZigZag (null mean +1.1 pp for ZA1.5 at N = 10, +2.5 pp at N = 5), so for ZigZag only the null comparison is meaningful.
  - The effect is small: about 4% of the base rate. It decays from N = 5 to N = 20.

### B2. Q2 BOS / CHoCH: close vs wick

#### Q2 BOS / CHoCH: close vs wick (pooled 1h, OOS)

| Pivots | Rule | n | ex5 | ex20 [CI] | ex60 | false5 [Wilson, deff] | ext5 | flip10 | BOS n · ex20 | CHoCH n · ex20 | wick-only n · ex20 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| F2 | close | 4263 | +0.001 | -0.039 [-0.151, +0.078] | +0.076 | 0.577 [0.562, 0.592; 1.00] | 0.501 | 0.315 | 2052 · -0.121 | 2211 · +0.038 | 0 · +nan |
| F2 | wick | 5949 | -0.025 | -0.066 [-0.160, +0.030] | +0.065 | 0.782 [0.772, 0.793; 1.00] | nan | 0.493 | 2704 · -0.139 | 3245 · -0.006 | 2875 · -0.037 |
| F3 | close | 3161 | +0.023 | -0.050 [-0.189, +0.094] | +0.013 | 0.568 [0.551, 0.586; 1.00] | 0.497 | 0.212 | 1496 · -0.136 | 1665 · +0.026 | 0 · +nan |
| F3 | wick | 4277 | -0.007 | -0.044 [-0.156, +0.072] | +0.076 | 0.776 [0.763, 0.788; 1.00] | nan | 0.349 | 1944 · -0.151 | 2333 · +0.045 | 2085 · +0.024 |
| F5 | close | 2124 | +0.056 | +0.025 [-0.148, +0.192] | -0.146 | 0.539 [0.518, 0.560; 1.02] | 0.494 | 0.123 | 1003 · +0.096 | 1121 · -0.039 | 0 · +nan |
| F5 | wick | 2793 | -0.006 | -0.011 [-0.152, +0.134] | -0.069 | 0.760 [0.744, 0.776; 1.00] | nan | 0.213 | 1328 · -0.091 | 1465 · +0.061 | 1367 · -0.016 |
| ZA1.5 | close | 2838 | +0.023 | -0.023 [-0.177, +0.144] | -0.057 | 0.547 [0.528, 0.565; 1.00] | 0.483 | 0.209 | 1351 · -0.102 | 1487 · +0.049 | 0 · +nan |
| ZA1.5 | wick | 3893 | +0.004 | +0.010 [-0.109, +0.140] | +0.059 | 0.763 [0.750, 0.777; 1.00] | nan | 0.354 | 1783 · -0.021 | 2110 · +0.036 | 1895 · +0.083 |
| ZA3 | close | 993 | +0.053 | +0.083 [-0.144, +0.333] | -0.037 | 0.493 [0.462, 0.525; 1.00] | 0.459 | 0.046 | 462 · -0.036 | 531 · +0.186 | 0 · +nan |
| ZA3 | wick | 1213 | +0.074 | +0.072 [-0.138, +0.293] | +0.133 | 0.725 [0.699, 0.749; 1.02] | nan | 0.112 | 552 · +0.006 | 661 · +0.127 | 576 · +0.145 |

#### Q2 paired close − wick (same pivots; joint day bootstrap; Holm over 5)

| Pivots | Δ ex20 close − wick [CI] | p | Holm | Δ false5 close − wick [CI] | close false5 − ext5 [CI] | BOS − CHoCH ex20 (close) [CI] |
|---|---|---|---|---|---|---|
| F2 | +0.027 [-0.041, +0.092] | 0.416 | 1 | -0.206 [-0.216, -0.196] | +0.076 [+0.053, +0.101] | -0.159 [-0.407, +0.095] |
| F3 | -0.006 [-0.082, +0.077] | 0.878 | 1 | -0.207 [-0.219, -0.195] | +0.072 [+0.043, +0.100] | -0.162 [-0.451, +0.129] |
| F5 | +0.036 [-0.061, +0.127] | 0.457 | 1 | -0.221 [-0.237, -0.206] | +0.045 [+0.010, +0.079] | +0.135 [-0.202, +0.482] |
| ZA1.5 | -0.033 [-0.111, +0.049] | 0.44 | 1 | -0.217 [-0.230, -0.203] | +0.064 [+0.034, +0.094] | -0.151 [-0.468, +0.165] |
| ZA3 | +0.011 [-0.123, +0.153] | 0.879 | 1 | -0.231 [-0.256, -0.207] | +0.034 [-0.018, +0.086] | -0.222 [-0.729, +0.292] |

Reading:
- **No break definition shows follow-through OOS.** BOS and CHoCH subsets do not differ (BOS − CHoCH for the close rule: −0.22 to +0.14 ATR, all CIs include 0).
- **Close vs wick.**
  - Follow-through is the same.
  - The wick rule's false-break rate is higher mostly by construction: bar t itself can close back, and 2,085 of the 4,277 F3 wick breaks are wick-only.
  - The close rule also flips less (F3: 21.2% vs 34.9% opposite breaks within 10 bars).
  - Both false-break rates are at or slightly below their null values (C1). The difference is mechanical, not market information, but it still means fewer flips on the chart.
- **Failure vs extension.**
  - close false5 − ext5 is +4.5 to +7.6 pp (**R10:** was "+7.7"; F2 is +0.0758) for F2/F3/F5/ZA1.5, outside the null (null ≈ 0). By year (C4) it is BTC +0.02 to +0.16 in every year, and index futures +0.03 to +0.06 in 2023-24 and ≈ 0 in 2025-26.
  - This matches E4: BTC breakouts fail more often than they extend.
  - **R10:** OOS this is BTC-only. The CME pool is −1.7 to −4.0 pp, inside its own null band; BTC is +8.2 to +12.0 pp (`out/r10c_secondary_by_pool.md`).

### B3. Q3 displacement

#### Q3 displacement (pooled 1h, OOS)

| Definition | share of bars (1h / 15m / 5m) | per day (1h) | n OOS | ex5 | ex20 [CI] | ex60 | matched ex20 [CI] | hit20 − drift | with prior F3 state: n · ex20 | against: n · ex20 |
|---|---|---|---|---|---|---|---|---|---|---|
| DB1.0 | 8.9% / 10.1% / 10.0% | 2.08 | 4299 | +0.010 | +0.088 [-0.037, +0.211] | -0.012 | +0.012 [-0.112, +0.135] | -1.3 pp | 2189 · +0.140 | 2110 · +0.034 |
| DB1.5 | 4.0% / 4.0% / 3.3% | 0.95 | 2026 | +0.102 | +0.214 [+0.029, +0.401] | +0.129 | +0.173 [-0.012, +0.360] | -0.3 pp | 1072 · +0.312 | 954 · +0.104 |
| DB2.0 | 2.1% / 1.9% / 1.3% | 0.49 | 1043 | +0.249 | +0.473 [+0.187, +0.782] | +0.698 | +0.442 [+0.158, +0.751] | +2.3 pp | 568 · +0.636 | 475 · +0.279 |
| DR90 | 6.5% / 6.3% / 9.6% | 1.52 | 3142 | +0.033 | +0.110 [-0.006, +0.240] | +0.081 | +0.060 [-0.057, +0.188] | -0.9 pp | 1528 · +0.230 | 1614 · -0.004 |
| DR95 | 3.7% / 3.5% / 5.8% | 0.87 | 1782 | +0.118 | +0.159 [-0.013, +0.338] | +0.168 | +0.105 [-0.063, +0.282] | +0.1 pp | 871 · +0.327 | 911 · -0.001 |
| DCL | 12.3% / 14.9% / 15.1% | 2.89 | 5841 | -0.001 | +0.010 [-0.093, +0.111] | -0.043 | -0.018 [-0.119, +0.084] | -1.2 pp | 2759 · -0.040 | 3082 · +0.054 |
| DENG | 7.5% / 8.4% / 7.9% | 1.77 | 3672 | +0.026 | +0.134 [-0.007, +0.279] | +0.030 | +0.085 [-0.056, +0.229] | -1.0 pp | 1956 · +0.225 | 1716 · +0.031 |

With − against prior structure, ex20 OOS [CI] (joint bootstrap): DB1.0 +0.107 [-0.251, +0.472]; DB1.5 +0.208 [-0.227, +0.621]; DB2.0 +0.357 [-0.223, +0.949]; DR90 +0.234 [-0.121, +0.637]; DR95 +0.328 [-0.116, +0.754]; DCL -0.094 [-0.428, +0.259]; DENG +0.194 [-0.156, +0.559]

Reading:
- **Base rates are timeframe-stable.** DB1.0 fires on about 9-10% of bars, DB1.5 on about 4%, DB2.0 on 1.3-2.1%, and the engine's DENG on about 8%.
- **Follow-through.**
  - It rises with body size, but only DB2.0 survives Holm. The size-matched comparison (C2) says most of it is the bar's own size, i.e. time-series momentum after a big bar in BTC.
  - "With prior structure" beats "against" in 6 of 7 definitions (+0.11 to +0.36 ATR), but no difference has a CI that excludes 0.
  - Hit rates are at drift (−1.3 to +2.3 pp). The excess sits in the magnitude, not the sign.

### B4. Q4 compression and range formation

#### Q4 compression and range formation

| Detector | family | ranges | per day | broken ≤20 / ≤50 / ≤100 bars | P(up break) | median bars to break | median box width (ATR) |
|---|---|---|---|---|---|---|---|
| BW | 1h | 3034 | 0.62 | 86.3% / 98.2% / 99.8% | 0.557 | 4 | 2.66 |
| BW | NQ_15m | 1859 | 2.45 | 90.9% / 99.5% / 99.9% | 0.548 | 5 | 2.46 |
| BW | NQ_5m | 4931 | 6.45 | 87.4% / 98.2% / 99.8% | 0.544 | 6 | 2.71 |
| NR7 | 1h | 4503 | 0.92 | 71.2% / 90.6% / 97.2% | 0.580 | 11 | 4.21 |
| NR7 | NQ_15m | 2842 | 3.74 | 75.3% / 87.8% / 97.8% | 0.596 | 7 | 3.75 |
| NR7 | NQ_5m | 10127 | 13.26 | 79.3% / 93.7% / 97.4% | 0.571 | 7 | 3.55 |

| Detector | n OOS | P(break with prior 20-bar trend) [CI] | drift-adjusted expectation | nearer edge first − geometry [CI] | ex5 | ex20 [CI] | ex60 | false5 | ext5 | false5 − ext5 [CI] | post-break range/ATR − random [CI] | − ATR-decile matched [CI] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BW | 1174 | 0.512 [0.480, 0.541] | 0.506 | -0.094 [-0.122, -0.065] | -0.009 | -0.049 [-0.334, +0.248] | +0.077 | 0.539 | 0.468 | +0.071 [+0.017, +0.125] | +0.63 [+0.35, +0.95] | +0.20 [-0.09, +0.51] |
| NR7 | 1672 | 0.631 [0.608, 0.655] | 0.504 | -0.065 [-0.088, -0.042] | +0.026 | -0.066 [-0.260, +0.145] | -0.052 | 0.522 | 0.466 | +0.056 [+0.015, +0.093] | -0.11 [-0.27, +0.06] | +0.08 [-0.10, +0.26] |

Reading:
- **BW boxes are not ranges.** Their median life is 4 bars and 86% break within 20 bars. NR7 boxes last a median 11 bars and 71% break within 20.
- **Edges.**
  - "Nearer edge first" is 6.5-9.4 pp below the static gambler's-ruin value. The sign-flip null shows the same deficit (C1: −8.1 / −5.9 pp), because the box extends during the detector's on-phase and so invalidates the static geometry. Relative to the null the difference is −1.3 / −0.5 pp: nothing.
- **Direction.** With-trend break shares are below their null (above).
- **Failure vs extension.** Breaks fail (re-close inside within 5 bars) 5.6-7.1 pp more often than they extend by the same distance, which is outside the null. **R10:** BTC only. BTC is +10.6 (BW) / +10.9 (NR7) pp, above its band; the CME pool is +1.1 / −4.0 pp, inside.
- **Expansion.** Post-break realised range is at the null once the ATR level is matched.

### B5. Q5 premium / discount

#### Q5 premium / discount (pooled 1h; slope of demeaned R_H in ATR on pos − 0.5; + = momentum, − = reversion)

| Range | share of bars inside | n OOS | slope H20 OOS [CI] | slope H20 | z20 | slope H60 OOS [CI] | H60 | z20 | IS slope H20 | quintile means of y20 OOS (Q1 discount … Q5 premium) |
|---|---|---|---|---|---|---|---|---|---|---|
| PD_F3 | 69% | 31117 | -0.351 [-0.740, +0.020] | | -0.368 [-0.771, +0.027] | +0.014 [-0.642, +0.683] | | -0.188 [-0.893, +0.477] | +0.328 | +0.125 / +0.062 / -0.056 / -0.043 / -0.141 |
| PD_F5 | 69% | 31031 | -0.144 [-0.579, +0.309] | | -0.058 [-0.540, +0.419] | -0.131 [-0.970, +0.762] | | -0.475 [-1.352, +0.489] | +0.264 | +0.018 / +0.058 / +0.059 / -0.142 / +0.022 |
| PD_ICT | 99% | 45068 | -0.027 [-0.457, +0.395] | | -0.021 [-0.445, +0.405] | +0.377 [-0.462, +1.300] | | +0.339 [-0.519, +1.227] | +0.397 | +0.055 / +0.017 / -0.005 / -0.145 / +0.081 |
| PD_ZA3 | 67% | 30216 | +0.354 [-0.180, +0.904] | | +0.638 [-0.002, +1.243] | +0.560 [-0.679, +1.833] | | +0.354 [-1.044, +1.844] | +0.929 | -0.201 / -0.168 / +0.098 / -0.066 / +0.101 |
| PD_N20 | 100% | 45480 | +0.168 [-0.375, +0.722] | | +0.202 [-0.373, +0.786] | +0.479 [-1.024, +2.110] | | +0.432 [-1.236, +2.128] | +0.679 | -0.087 / -0.196 / +0.187 / -0.134 / +0.127 |

Intraday Q5 slope H20 OOS [CI] (raw / controlling z20): NQ_15m PD_F3: +0.413 [-0.010, +0.800] / +0.208 [-0.263, +0.666]; NQ_15m PD_F5: +0.512 [-0.003, +1.006] / +0.433 [-0.198, +1.029]; NQ_15m PD_ICT: +0.107 [-0.325, +0.508] / -0.048 [-0.536, +0.426]; NQ_15m PD_ZA3: +0.296 [-0.515, +1.108] / +0.190 [-0.733, +1.154]; NQ_15m PD_N20: -0.203 [-1.001, +0.521] / -0.254 [-1.065, +0.505]; NQ_5m PD_F3: +0.017 [-0.202, +0.238] / -0.127 [-0.324, +0.080]; NQ_5m PD_F5: +0.193 [-0.069, +0.449] / -0.010 [-0.278, +0.270]; NQ_5m PD_ICT: +0.035 [-0.204, +0.284] / -0.032 [-0.296, +0.235]; NQ_5m PD_ZA3: +0.449 [+0.106, +0.791] / +0.491 [+0.120, +0.875]; NQ_5m PD_N20: -0.062 [-0.481, +0.330] / -0.071 [-0.494, +0.329]

Reading:
- No range definition has an OOS slope whose CI excludes 0, with or without the z20 momentum control, at either horizon.
- Quintile means are not monotone except PD_F3 OOS (+0.13 → −0.14 ATR, reversion), and PD_F3 IS has the opposite sign.
- Only 67-69% of bars sit inside the last-pivot range, against 99-100% for the ICT leg range and IPDA20.

**Extension of the study:**
- The study reported "a small reversion at the pivot-range scale on CME 1H, momentum at IPDA20". Here CME OOS 2025-26 shows reversion at the pivot scale too (C3: NQ OOS −1.20 [−2.22, −0.27]).
- The IS halves of the same series (ES IS −0.73, YM +1.03, RTY ≈ 0) and BTC (positive 2016-20, ≈ 0 since) show the sign changes with the period.
- IPDA20 has no OOS momentum (+0.17 [−0.38, +0.72]).
- Location in the dealing range is regime-dependent, not a stable predictor of direction or reversal.

### B6. Q6 which side first vs direction

#### Q6 which side first vs direction (pooled 1h, OOS)

Replication (F3 close-rule state calls the first-touched side of C ± 1.5 ATR within 30 bars): accuracy 0.4923, minus drift baseline -0.0078 [-0.0214, +0.0055], n 43833 bars (heavily overlapping).

| State | n OOS bars | ex5 | ex20 [CI] | ex60 | hit20 − drift [CI] |
|---|---|---|---|---|---|
| F3 | 45480 | -0.027 | -0.085 [-0.224, +0.049] | +0.059 | -3.7 [-5.2, -2.2] pp |
| F5 | 45480 | -0.031 | -0.063 [-0.200, +0.070] | -0.066 | -3.5 [-5.0, -2.0] pp |
| ZA3 | 45480 | -0.005 | -0.029 [-0.173, +0.122] | -0.124 | -2.1 [-3.7, -0.5] pp |
| HTF | 45480 | -0.018 | -0.053 [-0.199, +0.091] | +0.067 | -2.8 [-4.4, -1.2] pp |

### B7. A11.3 engine swing machine

#### A11.3 engine swing machine (f_structure port, pivot length 3)

| Event | n IS / OOS | first-touch continuation OOS | − drift [CI] | IS − drift | ex20 OOS [CI] |
|---|---|---|---|---|---|
| A_SCHOCH | 1184 / 834 | 0.520 | +0.020 [-0.016, +0.053] | +0.016 | -0.057 [-0.260, +0.154] |
| A_SBOS | 2545 / 1573 | 0.474 | -0.026 [-0.053, +0.002] | -0.012 | -0.073 [-0.299, +0.168] |
| A_SBIAS (every bar) | – / 45480 | – | – | – | -0.043 [-0.188, +0.106] |

Reading:
- The study's swing-CHoCH hint (53.7%, chosen after looking) shrinks to 52.0% on these data (+2.0 pp vs drift, n.s.).
- The engine's swing bias as an every-bar call has the same below-drift hit rate as the internal state (−2.8 pp, outside the null) and no mean edge.

---

## C. POST-HOC CHECKS (chosen after seeing section B; diagnostics, not verdicts)

#### C1. Sign-flip null bands for secondary statistics (pooled 1h OOS; 20 copies)

| Frame | Statistic | real OOS [CI] | null mean | null 2.5-97.5% | real − null mean | outside band |
|---|---|---|---|---|---|---|
| Q1_F2 | D5 | -0.025 [-0.033, -0.017] | -0.005 | [-0.011, +0.001] | -0.019 | yes |
| Q1_F2 | D20 | -0.013 [-0.020, -0.006] | -0.004 | [-0.008, +0.000] | -0.009 | yes |
| Q1_F3 | D5 | -0.026 [-0.035, -0.018] | -0.005 | [-0.015, +0.003] | -0.021 | yes |
| Q1_F3 | D20 | -0.013 [-0.022, -0.004] | -0.004 | [-0.009, -0.000] | -0.009 | yes |
| Q1_F5 | D5 | -0.024 [-0.035, -0.013] | -0.014 | [-0.023, -0.002] | -0.010 | yes |
| Q1_F5 | D20 | -0.016 [-0.028, -0.006] | -0.005 | [-0.014, +0.001] | -0.011 | yes |
| Q1_ZA1.5 | D5 | +0.002 [-0.007, +0.011] | +0.025 | [+0.019, +0.033] | -0.023 | yes |
| Q1_ZA1.5 | D20 | -0.010 [-0.019, -0.002] | +0.000 | [-0.007, +0.006] | -0.011 | yes |
| Q1_ZA3 | D5 | +0.003 [-0.008, +0.015] | +0.024 | [+0.012, +0.034] | -0.021 | yes |
| Q1_ZA3 | D20 | -0.013 [-0.031, +0.004] | +0.003 | [-0.010, +0.015] | -0.016 | yes |
| Q1_ZP1.5 | D5 | -0.014 [-0.024, -0.005] | +0.005 | [-0.003, +0.013] | -0.020 | yes |
| Q1_ZP1.5 | D20 | -0.022 [-0.031, -0.013] | -0.016 | [-0.023, -0.010] | -0.006 | no |
| Q1_ZP3 | D5 | -0.017 [-0.030, -0.004] | +0.003 | [-0.007, +0.015] | -0.019 | yes |
| Q1_ZP3 | D20 | -0.051 [-0.066, -0.035] | -0.030 | [-0.041, -0.014] | -0.021 | yes |
| Q2_F2_close | false5 | +0.577 [+0.563, +0.591] | +0.562 | [+0.547, +0.579] | +0.015 | no |
| Q2_F2_close | fme | +0.076 [+0.053, +0.101] | -0.002 | [-0.024, +0.027] | +0.077 | yes |
| Q2_F2_close | flip10 | +0.315 [+0.301, +0.329] | +0.316 | [+0.304, +0.334] | -0.002 | no |
| Q2_F2_wick | false5 | +0.782 [+0.772, +0.792] | +0.779 | [+0.769, +0.787] | +0.003 | no |
| Q2_F2_wick | flip10 | +0.493 [+0.478, +0.507] | +0.488 | [+0.474, +0.503] | +0.005 | no |
| Q2_F3_close | false5 | +0.568 [+0.552, +0.585] | +0.558 | [+0.545, +0.569] | +0.010 | no |
| Q2_F3_close | fme | +0.072 [+0.043, +0.100] | -0.003 | [-0.025, +0.017] | +0.075 | yes |
| Q2_F3_close | flip10 | +0.212 [+0.198, +0.225] | +0.219 | [+0.211, +0.229] | -0.007 | no |
| Q2_F3_wick | false5 | +0.776 [+0.764, +0.788] | +0.779 | [+0.768, +0.789] | -0.003 | no |
| Q2_F3_wick | flip10 | +0.349 [+0.334, +0.363] | +0.360 | [+0.349, +0.379] | -0.011 | no |
| Q2_F5_close | false5 | +0.539 [+0.517, +0.560] | +0.551 | [+0.528, +0.566] | -0.012 | no |
| Q2_F5_close | fme | +0.045 [+0.010, +0.079] | -0.003 | [-0.035, +0.020] | +0.048 | yes |
| Q2_F5_close | flip10 | +0.123 [+0.110, +0.137] | +0.127 | [+0.117, +0.142] | -0.005 | no |
| Q2_F5_wick | false5 | +0.760 [+0.745, +0.776] | +0.776 | [+0.765, +0.792] | -0.016 | yes |
| Q2_F5_wick | flip10 | +0.213 [+0.198, +0.227] | +0.220 | [+0.208, +0.231] | -0.007 | no |
| Q2_ZA1.5_close | false5 | +0.547 [+0.528, +0.564] | +0.545 | [+0.533, +0.563] | +0.001 | no |
| Q2_ZA1.5_close | fme | +0.064 [+0.034, +0.094] | +0.002 | [-0.023, +0.030] | +0.062 | yes |
| Q2_ZA1.5_close | flip10 | +0.209 [+0.193, +0.224] | +0.214 | [+0.206, +0.226] | -0.006 | no |
| Q2_ZA1.5_wick | false5 | +0.763 [+0.751, +0.776] | +0.772 | [+0.762, +0.785] | -0.009 | no |
| Q2_ZA1.5_wick | flip10 | +0.354 [+0.340, +0.370] | +0.372 | [+0.360, +0.387] | -0.017 | yes |
| Q2_ZA3_close | false5 | +0.493 [+0.461, +0.525] | +0.532 | [+0.513, +0.556] | -0.038 | yes |
| Q2_ZA3_close | fme | +0.034 [-0.018, +0.086] | +0.001 | [-0.040, +0.031] | +0.033 | yes |
| Q2_ZA3_close | flip10 | +0.046 [+0.035, +0.059] | +0.059 | [+0.046, +0.075] | -0.013 | no |
| Q2_ZA3_wick | false5 | +0.725 [+0.699, +0.750] | +0.771 | [+0.752, +0.784] | -0.046 | yes |
| Q2_ZA3_wick | flip10 | +0.112 [+0.094, +0.129] | +0.129 | [+0.115, +0.146] | -0.017 | yes |
| Q3_DB1.0 | exm20 | +0.012 [-0.112, +0.135] | -0.017 | [-0.192, +0.217] | +0.029 | no |
| Q3_DB1.0 | exh20 | -0.013 [-0.028, +0.002] | +0.001 | [-0.014, +0.019] | -0.014 | no |
| Q3_DB1.5 | exm20 | +0.173 [-0.012, +0.360] | -0.027 | [-0.133, +0.159] | +0.200 | yes |
| Q3_DB1.5 | exh20 | -0.003 [-0.024, +0.018] | +0.000 | [-0.018, +0.019] | -0.003 | no |
| Q3_DB2.0 | exm20 | +0.442 [+0.158, +0.751] | -0.033 | [-0.214, +0.330] | +0.475 | yes |
| Q3_DB2.0 | exh20 | +0.023 [-0.009, +0.056] | -0.001 | [-0.028, +0.026] | +0.024 | no |
| Q3_DR90 | exm20 | +0.060 [-0.057, +0.188] | -0.045 | [-0.165, +0.090] | +0.105 | no |
| Q3_DR90 | exh20 | -0.009 [-0.026, +0.008] | -0.001 | [-0.018, +0.018] | -0.008 | no |
| Q3_DR95 | exm20 | +0.105 [-0.063, +0.282] | -0.054 | [-0.242, +0.116] | +0.160 | no |
| Q3_DR95 | exh20 | +0.001 [-0.021, +0.024] | -0.002 | [-0.026, +0.025] | +0.003 | no |
| Q3_DCL | exm20 | -0.018 [-0.119, +0.084] | +0.001 | [-0.097, +0.122] | -0.019 | no |
| Q3_DCL | exh20 | -0.012 [-0.024, +0.000] | +0.002 | [-0.006, +0.014] | -0.014 | yes |
| Q3_DENG | exm20 | +0.085 [-0.056, +0.229] | -0.013 | [-0.196, +0.174] | +0.098 | no |
| Q3_DENG | exh20 | -0.010 [-0.026, +0.007] | +0.001 | [-0.015, +0.021] | -0.011 | no |
| Q4_BW | hitnear | -0.094 [-0.122, -0.065] | -0.081 | [-0.105, -0.064] | -0.013 | no |
| Q4_BW | fme | +0.071 [+0.017, +0.125] | -0.000 | [-0.044, +0.048] | +0.071 | yes |
| Q4_BW | rrx | +0.633 [+0.351, +0.951] | +0.600 | [+0.439, +0.739] | +0.033 | no |
| Q4_BW | rrxm | +0.202 [-0.086, +0.508] | +0.161 | [+0.000, +0.285] | +0.041 | no |
| Q4_NR7 | hitnear | -0.065 [-0.088, -0.042] | -0.059 | [-0.072, -0.045] | -0.005 | no |
| Q4_NR7 | fme | +0.056 [+0.015, +0.093] | +0.003 | [-0.036, +0.036] | +0.053 | yes |
| Q4_NR7 | rrx | -0.110 [-0.274, +0.057] | +0.070 | [-0.028, +0.147] | -0.180 | yes |
| Q4_NR7 | rrxm | +0.080 [-0.099, +0.262] | +0.141 | [+0.049, +0.206] | -0.061 | no |
| Q6_F3 | exh20 | -0.037 [-0.052, -0.022] | -0.001 | [-0.010, +0.010] | -0.036 | yes |
| Q6_F5 | exh20 | -0.035 [-0.050, -0.020] | -0.002 | [-0.015, +0.010] | -0.032 | yes |
| Q6_ZA3 | exh20 | -0.021 [-0.037, -0.005] | -0.001 | [-0.015, +0.015] | -0.019 | yes |
| Q6_HTF | exh20 | -0.028 [-0.044, -0.012] | +0.001 | [-0.014, +0.012] | -0.028 | yes |
| A_SCHOCH | ex20 | -0.057 [-0.260, +0.154] | +0.002 | [-0.168, +0.170] | -0.059 | no |
| A_SBOS | exft | -0.026 [-0.053, +0.002] | +0.003 | [-0.020, +0.028] | -0.029 | yes |
| A_SBIAS | ex20 | -0.043 [-0.188, +0.106] | -0.033 | [-0.173, +0.055] | -0.010 | no |
| A_SBIAS | exh20 | -0.028 [-0.042, -0.013] | -0.003 | [-0.019, +0.007] | -0.025 | yes |

#### C2. Robustness of Q3 DB2.0 (body ≥ 2·ATR[1], body/range ≥ 0.6)

- all 1h: IS +0.401 [+0.186, +0.625] (n 1327); OOS +0.473 [+0.187, +0.782] (n 1043)
- 1h without BTC: IS +0.085 [-0.214, +0.396] (n 556); OOS +0.154 [-0.229, +0.548] (n 331)
- BTC only: IS +0.628 [+0.331, +0.945] (n 771); OOS +0.622 [+0.270, +1.015] (n 712)
- winsorised at ±10 ATR, OOS: +0.434 [+0.185, +0.697]; hit20 − drift OOS +0.023 [-0.009, +0.056]
- size-matched (same sign and |1-bar return| bin of 0.5 ATR width among non-DB2.0 bars): IS +0.282 [-0.137, +0.707]; OOS +0.213 [-0.271, +0.675] (n 218)

| Year | BTC n | BTC mean ex20 | NQ_1h n | NQ_1h mean ex20 | CME 1h (ES/YM/RTY/CL) n | mean ex20 |
|---|---|---|---|---|---|---|
| 2016 | 117 | +0.227 | 0 | – | 0 | – |
| 2017 | 140 | +0.910 | 0 | – | 0 | – |
| 2018 | 184 | +0.747 | 0 | – | 0 | – |
| 2019 | 136 | +0.748 | 0 | – | 0 | – |
| 2020 | 157 | +0.552 | 0 | – | 0 | – |
| 2021 | 131 | +0.449 | 0 | – | 0 | – |
| 2022 | 187 | +0.595 | 0 | – | 0 | – |
| 2023 | 215 | +0.250 | 149 | +0.301 | 0 | – |
| 2024 | 216 | +1.035 | 167 | +0.196 | 0 | – |
| 2025 | 0 | – | 130 | +0.088 | 306 | +0.006 |
| 2026 | 0 | – | 0 | – | 135 | +0.054 |

#### C3. Q5 PD_F3 slope by dataset and split, and by year (H = 20)

| Dataset | IS slope [CI] | OOS slope [CI] |
|---|---|---|
| NQ_1h | -0.093 [-0.773, +0.582] | -1.196 [-2.223, -0.267] |
| ES_1h | -0.726 [-1.552, +0.096] | -1.163 [-2.803, +0.375] |
| YM_1h | +1.034 [-0.144, +2.332] | -0.845 [-2.707, +0.980] |
| RTY_1h | -0.007 [-1.344, +1.283] | -1.375 [-2.899, +0.076] |
| CL_1h | -0.117 [-1.865, +1.594] | -1.067 [-2.638, +0.485] |
| BTC_1h | +0.502 [+0.167, +0.878] | +0.025 [-0.361, +0.411] |

| Year | BTC slope | NQ_1h slope | CME (ES/YM/RTY/CL) slope |
|---|---|---|---|
| 2016 | +0.74 [+0.02, +1.44] (n 6043) | – | – |
| 2017 | +0.81 [+0.22, +1.42] (n 5847) | – | – |
| 2018 | +0.50 [-0.32, +1.44] (n 6312) | – | – |
| 2019 | +0.28 [-0.75, +1.21] (n 6546) | – | – |
| 2020 | +0.23 [-0.47, +1.01] (n 6374) | – | – |
| 2021 | -0.15 [-0.69, +0.33] (n 5815) | – | – |
| 2022 | +0.02 [-0.76, +0.76] (n 6257) | – | – |
| 2023 | +0.09 [-0.68, +0.87] (n 6415) | -0.12 [-1.12, +0.87] (n 3516) | – |
| 2024 | -0.17 [-0.83, +0.43] (n 6035) | -0.10 [-1.13, +0.93] (n 3820) | – |
| 2025 | – | -1.38 [-2.47, -0.38] (n 3469) | +0.10 [-0.59, +0.71] (n 8576) |
| 2026 | – | – | -1.48 [-2.96, +0.23] (n 3854) |

#### C4. Per-year stability (all bars, fixed rules): Q1 F3 D10 and Q2 F3-close false5 − ext5

| Year | Q1 F3 D10 BTC (n) | Q1 F3 D10 NQ+CME (n) | Q2 F3-close fme BTC (n) | fme NQ+CME (n) |
|---|---|---|---|---|
| 2016 | -0.079 (1661) | – | +0.163 (541) | – |
| 2017 | -0.028 (1681) | – | +0.024 (628) | – |
| 2018 | -0.012 (1841) | – | +0.115 (637) | – |
| 2019 | -0.011 (1868) | – | +0.136 (582) | – |
| 2020 | -0.023 (1770) | – | +0.083 (591) | – |
| 2021 | +0.004 (1785) | – | +0.072 (628) | – |
| 2022 | -0.032 (1798) | – | +0.134 (613) | – |
| 2023 | -0.024 (1813) | -0.019 (1050) | +0.120 (591) | +0.034 (412) |
| 2024 | -0.025 (1735) | -0.019 (1103) | +0.110 (602) | +0.055 (417) |
| 2025 | -0.128 (16) | -0.011 (3548) | -0.333 (6) | +0.006 (1370) |
| 2026 | – | -0.026 (1112) | – | -0.005 (408) |

### C5. Linear return autocorrelation (is the 1h "failure / below-drift" pattern plain autocorrelation?)

| Dataset | split | n | ac1 | ac2 | ac3 | ac5 | VR(5) | VR(20) |
|---|---|---|---|---|---|---|---|---|
| NQ_1h | IS | 10132 | +0.011 | -0.008 | -0.011 | -0.013 | 1.005 | 1.029 |
| NQ_1h | OOS | 6755 | +0.005 | +0.025 | +0.004 | -0.001 | 1.052 | 1.099 |
| ES_1h | IS | 3398 | +0.017 | -0.030 | -0.003 | -0.022 | 0.987 | 0.820 |
| ES_1h | OOS | 2263 | +0.026 | -0.029 | +0.006 | +0.022 | 1.011 | 0.965 |
| YM_1h | IS | 3398 | -0.082 | -0.040 | +0.003 | +0.005 | 0.815 | 0.712 |
| YM_1h | OOS | 2263 | +0.027 | -0.045 | +0.015 | +0.017 | 1.006 | 1.001 |
| RTY_1h | IS | 3398 | -0.058 | +0.019 | -0.010 | +0.001 | 0.914 | 0.826 |
| RTY_1h | OOS | 2263 | +0.038 | -0.030 | +0.010 | +0.016 | 1.028 | 0.952 |
| CL_1h | IS | 2343 | -0.025 | -0.010 | +0.032 | +0.005 | 0.964 | 0.894 |
| CL_1h | OOS | 1557 | -0.018 | +0.001 | -0.005 | -0.063 | 0.988 | 1.076 |
| BTC_1h | IS | 47074 | -0.048 | -0.037 | +0.005 | -0.009 | 0.880 | 0.872 |
| BTC_1h | OOS | 31382 | -0.001 | -0.007 | -0.010 | -0.002 | 0.984 | 0.992 |
| NQ_5m | IS | 125491 | -0.011 | -0.002 | +0.006 | -0.003 | 0.984 | 0.998 |
| NQ_5m | OOS | 83660 | +0.001 | -0.017 | +0.002 | -0.016 | 0.984 | 1.006 |
| NQ_15m | IS | 41592 | +0.010 | -0.007 | +0.004 | +0.007 | 1.016 | 1.039 |
| NQ_15m | OOS | 27727 | -0.019 | -0.022 | +0.030 | -0.045 | 0.977 | 1.016 |

- **Not a linear-autocorrelation effect.** BTC OOS has ac1 −0.001 and VR(20) 0.99, yet BTC carries the Q1, Q2-fme and Q6-hit effects OOS. The pattern is not explained by linear return autocorrelation; it is a sign / skew effect: below-drift hit rates with mean excess ≈ 0.
- **Data-quality note.**
  - The pre-registered (v1) YM/RTY 1h IS series have ac1 −0.082 / −0.058.
  - On the repaired data (E15 loader, guard v2) the same windows give +0.016 / +0.022: the negative autocorrelation is made by interleaved other-month bars.
  - No E7 verdict changed (A11.1), but any autocorrelation-type statistic on the raw CME 1h files is contaminated.

---

## D. DEVIATIONS

- **D1 (A11.1, registered before results).** Repaired-data rerun of every primary test. No verdict changes. The largest moves are 0.6 pp in Q1 (ZP3, −2.8 → −2.2 pp, still a fail), 0.02 ATR in Q2, 0.01 in Q4, 0.06 in Q5 (PD_ZA3 +0.35 → +0.42, CI still includes 0) and ≤ 0.01 elsewhere.
- **D2 (A11.2, before results).** The sign-flip null runs in log space.
- **D3 (A11.3, before results).** A_SCHOCH was added as the 39th primary test, in its own Holm family, and included in BH.
- **D4 (interpretation).** Criterion 4 ("outside the null band") is two-sided as written. For Q4a_NR7 (and Q4a_BW, Q1_ZA1.5, Q5_PD_F3, Q6_F3) the estimate falls *below* the band. Q4a_NR7 is reported as a registered PASS that, read against its null, contradicts the hypothesis.
  - Future pre-registrations should state the side of the band.
- **D5 (power).** The Q1 random-level baseline is biased for ZigZag pivots (their null mean is +1.1 pp). The registered D10 vs 0 test is reported as registered, and the null comparison is given beside it.
- **D6 (Q4).** The static gambler's-ruin "nearer edge" reference is invalid for an extending box, so the null is used for interpretation (C1).
  - Ranges still open at the end of a series are censored.
  - Break-rate denominators are ranges whose start bar is eligible.
- **D7 (sessions).** CME session = ET date of (bar open + 6 h). BTC = UTC date (E2 convention).
- **D8.** Post-hoc checks C1-C5 were added after the results. They inform the reading and recommendations, not the registered verdicts.
- No test was dropped. Every registered variant is in the tables.
- **Count.** 39 primary tests. About 230 secondary and diagnostic statistics: Q1 21 stability cells, Q2 50, Q3 49, Q4 22, Q5 20, Q6 13, A 5, intraday 78, C1 74 null comparisons, C2-C5.

---

## E. RECOMMENDED STRUCTURE-ENGINE RULE SET (spec §3), with parameters

**Principle (from A10 and the results).** The structure engine supplies:
- **geometry**: levels, legs, ranges, invalidation points and first-passage inputs;
- **labels**: the events a trader expects to see, each stamped at the bar where it became knowable.

It supplies **no directional probability**. Of 39 pre-registered tests, the only rules that predict anything are:
- fractal levels holding about 2 pp more than geometry;
- large-body displacement in BTC.

Every event below is evaluated on confirmed bars only (`barstate.isconfirmed`). Alerts fire at the knowable bar. Drawings may start at the pivot bar but are labelled with the confirmation bar.

| # | Object | Formal rule | Parameters (default) | Knowable at | E7 evidence | Weight in APEX score |
|---|---|---|---|---|---|---|
| S1 | **Developing pivot** | Running extreme since the last confirmed same-type pivot, not yet confirmed | – | every bar (changes) | – | none. Display only (dashed), never a reference |
| S2 | **Confirmed swing high / low** (fractal, leftmost-wins) | H_i > max(H_{i−p..i−1}) and H_i ≥ max(H_{i+1..i+p}); lows mirror. Count exact ties, which feed EQH/EQL (study ICTS-9) | internal p = 3, swing p = 5 | bar i + p (fixed lag p) | Lag exactly p. 1h density 4.7 (p=3) / 3.0 (p=5) per day, about 19 / 12 per 100 bars on every TF and session. Levels hold 2.1-2.4 pp more than geometry at 10 bars (pooled PASS, 0.9-1.7 pp beyond the null). **R10:** significant on BTC 1h only; every CME market lies below its own null mean, but inside its band | Level source for DOL (geometry). Optional −2 pp first-passage offset for fractal levels at ≤ 10 bars, **only if** Phase 6 calibration confirms it (E3 found level type neutral at the DOL horizon). **R10:** calibrate it per asset class; on CME the evidence alone does not support it |
| S3 | ATR-ZigZag (optional leg display) | High confirmed at the first bar with L_t ≤ maxH − k·ATR_t; a bar making a new extreme cannot confirm | k = 3. Use a time-of-day-deseasonalised ATR (E4) | confirming bar (median 6, p90 17 bars on 1h) | ZA levels: no hold effect beyond null. Raw-ATR ZigZag density depends on the session (NQ 1h: 7.9 Asia vs 29.9 NY per 100 bars) | none. Display of major legs only |
| S4 | **HH / HL / LH / LL, EQH / EQL** | Compare each new confirmed swing (S2, p = 5) with the previous confirmed swing of the same type. Within 0.1·ATR = EQH/EQL | tolerance 0.1·ATR14 | confirmation bar | not tested for direction (Q6 covers the states they imply) | none. Labels; EQH/EQL are liquidity pools for DOL |
| S5 | **Protected reference** | Latest confirmed swing (conf ≤ t−1) not yet broken. Consumed by a break, re-armed by the next confirmation | – | – | – | – |
| S6 | **BOS / CHoCH (internal)** | **Close** beyond the protected reference. BOS if with the current state, CHoCH if against; the first break is unlabelled; a bar breaking both sides is skipped | p = 3 pivots, close rule | close of the break bar | 0/10 follow-through. Close = wick on follow-through. Close has 21-23 pp fewer false breaks and 36-59% fewer flips → **close rule** | **0**. Label plus invalidation geometry |
| S7 | **Sweep / wick-only break** | H_t > ref and C_t ≤ ref (mirror for lows) | – | bar close | ex20 n.s. (−0.04 to +0.15 ATR) | 0 here. Liquidity event for the DOL lifecycle (E6) |
| S8 | **Failed breakout / breakdown** | Close-rule break at t, then a close back through the same level at t+1..t+5 | F = 5 bars | the re-close bar | Base rate 49-58% of close breaks (the modal outcome). Fails more often than it extends: +4.5 to +7.6 pp raw, +4.8 to +7.7 pp vs the null mean (R10 fix). **R10:** BTC only OOS (CME pool −1.7 to −4.0 pp, inside null) | 0. Label; an asset note for BTC only |
| S9 | **Swing (external) structure** | Engine `f_structure` port: bias flips by a BOS with bias or a close through the protected extreme (protL = lowest low since the latest swing-high pivot bar; protH mirrors) | p = 3 (engine `biasLen`) | break-bar close | Swing CHoCH +2.0 pp [−1.6, +5.3] (study hint not confirmed). Swing BOS −2.6 pp | 0. Label. The leg ends feed S13 |
| S10 | **MSS (ICT)** | A raid of a prior swing, then a close through the swing formed before the run, within 8 bars | 8 bars | close | study B1: 49.4% (n 4,032) | 0. Reason code |
| S11 | **Structure state / trend label** (internal, swing, HTF) | Direction of the last S6 break; S9 bias; HTF = the same on completed HTF bars (`request.security(..., expr[1], lookahead_on)`) | – | bar close; HTF on its completed bar | Direction 0/4. **Hit rate 2.1-3.7 pp below drift** (outside null; **R10:** also on CME alone, IS and OOS) | **0**. Must be labelled "structure", never shown as or mapped to P(up) |
| S12 | **Displacement** | body ≥ k·ATR14[1] and body/range ≥ 0.6 (engine two-candle variant allowed for FVG quality) | k = 1.2 (DENG, descriptive); "strong" k = 2.0 | bar close | DENG +0.13 (fail). k = 2.0 +0.47 ATR at 20 bars (PASS) but BTC-only (BTC +0.62 every year; index +0.15 n.s.) and largely bar size | 0 for index futures / CME. Crypto: optional continuation term ≈ +0.5 ATR at 20 bars after a k = 2.0 bar, **provisional** until Phase 6 re-tests it on new BTC data and other crypto. **R10:** the effect belongs to the 1-bar return, not to displacement quality (size-matched BTC +0.11 [−0.24, +0.51]). Any such term must be keyed on the signed 1-bar return in ATR, not on the displacement label |
| S13 | **Dealing range, premium / discount, equilibrium** | ICT range of the current leg from S6/S9: bull [protL, legH], bear [legL, protH]. pos = (C − L)/(H − L). Discount < 0.5 < premium. Equilibrium = 0.5 | ranges: ICT leg (default); last-pivot (p = 5) as an alternative | every bar close | 0/5 OOS. Sign changes with the period (CME OOS reversion, BTC ≈ 0, IS momentum). Price is inside the ICT range on 99% of bars vs 69% for the last-pivot range | 0 for direction. Display; the geometric "weak extreme first" probability (study ICTS-4, calibrated geometry) may be shown |
| S14 | IPDA 20-session range | max H / min L over 20 × bars-per-session | 20 sessions | bar close | 0 (+0.17 n.s.) | 0. Naming of targets only |
| S15 | **Compression / range formation** | Regime: E4 ATR-percentile Hys-B (not BBW). Range box (display): start on an NR7 bar (H−L ≤ min of the previous 6); box = [min L, max H] of the last 10 bars; extends with non-breaking bars while within 7 bars of the latest NR7, then freezes; break = close beyond; expires after 100 bars | NR7, 10-bar box, 7-bar hysteresis, 100-bar life | detector bar close; break-bar close | 0.92 boxes per day (1h), median 11 bars to break, P(up) 0.58. With-trend breaks = geometry (−4.7 pp vs null). Follow-through n.s. Expansion = ATR artefact. Fails > extends +5.6 pp (**R10:** BTC only) | 0. Box edges are DOL levels. No breakout-direction, expansion or failed-break bonus |
| S16 | Expansion | E4 EXPANDED regime (ATR percentile ≥ 85, exit < 65) | – | bar close | E4 | regime input only (E4) |
| S17 | Trend continuation / exhaustion / transitions | Continuation = S6 BOS with state. Exhaustion = S8 failed break or S9 swing CHoCH. Transition = an S11 state flip | – | as their parts | all n.s. | 0. Labels |

**Rejected or not recommended:**
- BBW-percentile ranges: they break within a median 4 bars, and E4 rejects BBW as a regime.
- Wick-confirmed BOS: same information, more flips.
- Percentage ZigZag: same as the ATR version, but its threshold drifts with price.
- Any structure-derived side vote in the draw vector: the study and E7 Q6 both say no.
- Treating a range break or a BOS as evidence of continuation.

**Pine implementation notes:**
- `ta.pivothigh`'s tie behaviour is undocumented, so hand-code leftmost-wins (S2).
- Keep the protected/leg state in `var` variables updated on confirmed bars.
- HTF structure comes only from `request.security` with `[1]` and `lookahead_on` (or the engine's final-bar pattern).
- Every label carries its confirmation time.
- The prefix test in `test_e7.py` is the off-platform reference for the repaint audit (Phase 6).

---

## F. LIMITATIONS AND REPRODUCTION

**Limitations:**
- **BTC dominates the pooled 1h family:** about 70% of OOS events, 2016-2025. The four CME index files overlap in time (13 months; OOS about 5 months) and are correlated, so the effective number of independent markets is well below 6, and per-market CME claims have low power.
- **One chronological 60/40 split.** Walk-forward stability is shown only for the effects that passed or nearly passed (C2-C4, by calendar year, fixed rules). The rules have no fitted parameters except the ZP percentage, which is IS-only.
- **The sign-flip null has 20 copies**, so its 2.5/97.5% band is coarse. It keeps volatility clustering and time-of-day structure but removes every sign dependence, including genuine drift.
- **Outcomes are in ATR14 units, without costs.** These are event studies, not strategies. E16 covers costed setups: RV_CHOCH, the CHoCH reversal setup, was dropped there.
- **The HTF state uses index blocks of 4 bars**, not clock-aligned sessions.
- **Two baselines are imperfect:** the Q1 random-level baseline is biased for ZigZag pivots, and the Q4 static geometry is invalid for an extending box. The null is the reference in both cases.
- **Excluded data:** GC (interleaved contract months). CL is low quality (holes) but is included and flagged; it never decides a verdict.

**Reproduction.** Python: `$SP/venv_E7_structure_rules` (numpy 2.5.5, pandas 3.1.1, scipy 1.18.1, numba 0.68.1). From `apex/validation/python/experiments/E7_structure_rules/`, run:
- `python test_e7.py` (prefix + toy tests);
- `python e7run.py real`;
- `python e7run.py null 1h`;
- `python e7run.py null id`;
- `python e7stats.py` → `out/tables.md`, `out/results.json`;
- `python e7checks.py` → `out/checks.md`;
- `python e7acf.py` → `out/acf.md`.

The full run takes about 15 minutes on 3 cores.

**Pre-registration hashes:**
- `out/prereg_frozen.md`: SHA-256 06cdcf26…cc63, stamped 2026-11-27T09:56:07Z.
- `out/prereg_addendum.md`: SHA-256 91cc182f…b407, stamped 2026-11-29T07:34:28Z.

---

## Red-team verification (R10)

Verifier: R10 red team. Passes on 2026-11-30, 2026-12-01 and 2026-12-03; the third pass completed the verification and wrote this section. Scripts are `r10_*.py`, `r10b_*.py` and `r10c_*.py` beside the E7 code; outputs are `out/r10*`.

**Verdict: CONFIRMED WITH CORRECTIONS.**
- The 6/39 registered passes and every registered null reproduce exactly.
- No lookahead, leakage, timezone error or undisclosed variant was found.
- Several readings were too broad and are narrowed: they hold on BTC 1h only.
- One reading is strengthened.
- The recommendation in section E (structure = geometry and labels, zero directional weight) stands, and the corrections reinforce it.

### R1. What was reproduced
1. **Independent reimplementation** (`r10_independent.py`).
   - It shares only the raw loader `e2data.py` with E7. ATR, split and purge, guard window, leftmost-wins fractals, the close-rule state machine, NR7 boxes, P/D ranges, first-touch labels and the circular day-block bootstrap were rewritten from the text of section A.
   - The Q1 baseline is computed exactly (the empirical excursion survival over all eligible bars), not with 20 random bars.
   - It was re-executed on 2026-12-03 into a scratch directory, and the output is identical to the stored `out/r10_independent.json`.

   | statistic (pooled 1h OOS) | E7 report | R10 independent |
   |---|---|---|
   | Q1_F3 D10 (n 9,038) | −0.023 [−0.032, −0.014] | −0.0230 [−0.0318, −0.0145]; S10 0.4805 vs B10 0.5036 |
   | Q1_F3 IS (n 13,743) | −0.022 [−0.030, −0.016] | −0.0233 [−0.0304, −0.0163] |
   | Q2_F3_close ex20 (n 3,161) | −0.050 [−0.189, +0.094] | −0.0505 [−0.1835, +0.0871] |
   | Q3_DB2.0 ex20 (n 1,043) | +0.473 [+0.187, +0.782] | +0.4733 [+0.2066, +0.7647]; BTC +0.6216, without BTC +0.1542 |
   | Q4a_NR7 (n 1,671) | +0.131 [+0.108, +0.155] | +0.1314 [+0.1075, +0.1558] |
   | Q5_PD_F3 slope (n 31,117) | −0.351 [−0.740, +0.020] | −0.3507 [−0.7072, +0.0163] |
   | Q6_F3 ex20 / hit20 − drift (n 45,480) | −0.085 / −3.7 pp | −0.0853 / −3.67 pp [−5.09, −2.19] |
   | Q6R_F3 (n 43,833) | −0.008 [−0.021, +0.005] | −0.0078 [−0.0213, +0.0065] |

   Every n matches exactly. Q1 differs in the third decimal because R10 uses the exact baseline instead of 20 random bars per pivot. The other estimates match to 3-4 decimals, and the CIs differ only through the bootstrap seed.
2. **No-lookahead prefix test** (`test_e7.py`, A11.4).
   - It was re-run on 2026-11-30, 2026-12-01 and 2026-12-03: 0 mismatches at 18 cut points (ES_1h, NQ_1h, BTC_1h), and the toy tests pass.
   - R10 extended it to the NR7 range detector that E7 recommends (S15), including the box edges at start and break.
3. **Tables.** All 159 rows of `out/tables.md` and `out/verdict_table.md` appear verbatim in sections B0.1-B7.
4. **Pre-registration.**
   - `prereg_frozen.md` and `prereg_addendum.md` match their stored SHA-256.
   - The addendum (07:34:28Z) predates the first outcome frame (`frames_v1_NQ_1h.pkl`, 07:38:55Z).
   - Section A of this report equals the frozen file apart from whitespace.

### R2. Lookahead, leakage and data audit (code read of `e7lib.py` and `e7run.py`)
- **Pivots.**
  - Fractal pivots are confirmed at i+p, and the state machine reads only pivots with conf ≤ t−1.
  - The engine swing port reads conf ≤ t. That is legitimate: the pivot is known at t's close, and a just-confirmed fractal high cannot be closed through on its confirmation bar.
  - ZigZag confirms at the threshold bar with ATR_t, and a new-extreme bar cannot confirm.
  - Q1 outcomes use bars cf+1..cf+N.
- **HTF state.** It maps from completed 4-bar blocks only: `kk = (t+1)//4 − 1`.
- **Ranges and percentiles.** The range break compares C_t with the box as of t−1. `percentrank` excludes the current bar. NR7 uses the previous 6 ranges.
- **Displacement.** It uses ATR[t−1]. The matched-baseline deciles are fitted on IS.
- **Normalisation.** Nothing is normalised over the full sample.
  - The ZP percentage and the r1 deciles come from IS.
  - The drift baseline uses the mean of the same split, a disclosed control (A2), not a feature.
  - `bars_per_sess` (full-sample count) only sets the PD_N20 window length, a constant (about 23-24 bars per session on 1h).
- **Splits.** Chronological 60/40. IS events whose 60-bar window reaches OOS are purged. Every event window containing a guard bar is dropped.
- **Timezones and DST.**
  - The CME 1h files are UTC, converted to America/New_York. NQ 1-minute is ET-stamped (close-label shifted to open).
  - NQ_1h and ES_1h have no bars in the 17:00 ET maintenance hour, in both summer and winter (checked 2023-07-12, 2023-12-13, 2024-03-13, 2024-11-06).
  - CME session = ET date of (open + 6 h). BTC = UTC.
- **Rolls and data defects.**
  - The 4 CME roll bars are guarded.
  - The repaired-data rerun (Panama plus guard v2) changes no verdict, and R10's leave-one-out tables on the repaired data agree.
  - GC exclusion is confirmed: 747 hourly jumps > 1.5%, of which 289 jump and come back.
- **Dependence.** The CIs are circular day-block bootstraps that cluster across symbols by calendar date, not i.i.d.
  - The Wilson CIs in B2 use the bootstrap design effect.
  - Block-length sensitivity (`r10b_blocklen.md`, L = 4/10/20/40 days): no PASS changes. The largest Holm p of a pass is DB2.0 at 0.019 (L = 40). The Q6 hit-rate and Q2 failure-minus-extension CIs barely move.
- **Variants.** Every frame `e7run.analyze` builds is reported. There is no hidden variant. R10's own post-hoc comparisons are counted in R4.

### R3. Corrections and narrowed readings
1. **Q1 fractal levels hold more than geometry: established on BTC 1h only** (`r10_lomo.md`, `r10_q1_controls.md`, `r10_q1_ties.md`).
   - BTC is 71% of OOS pivots.
   - Each CME market's null mean is itself negative (−0.4 to −5.1 pp). All 24 market × method cells lie below their null mean, but only BTC is outside its own band (F2, F3, ZP1.5).
   - The CME-only pool fails the registered rule for F2/F3/F5/ZP1.5. F3: −2.2 pp, null −1.2 [−3.0, +0.1].
   - The CME D5/D20 secondary statistics are all inside the CME null (`r10c_secondary_by_pool.md`).
   - Pooled, the effect survives an hour-of-day-matched baseline (F3 −1.9 pp vs null −0.3 [−1.0, +0.5]) and an ATR-percentile-matched baseline (−2.3 vs −0.6).
   - It also survives tick ties: 1h tie shares are 0.05-0.19%; D_mid is −1.96 to −2.47 pp.
   - On NQ 5m, F3 falls inside a tick-rounded null (D_ge −0.31 [−0.92, +0.35]); F5 survives (−1.49 [−2.26, −0.71] vs [−1.20, +0.12]).
2. **Q3 DB2.0 is 1-bar-return momentum** (`r10_db2_sizematch.md`).
   - The C2 bin match kept only 218 of 1,043 OOS events. Matching every event to its 50 nearest non-event bars by signed 1-bar return gives:
     - all events +0.17 [−0.11, +0.47] ATR;
     - BTC +0.11 [−0.24, +0.51];
     - without BTC +0.31 [−0.08, +0.70].
   - The body/range "displacement" quality adds nothing measurable. Any crypto continuation term must be keyed on the 1-bar return, not on the label.
3. **"Breaks fail more often than they extend" is BTC-only OOS** (new, `r10c_secondary_by_pool.md`).
   - Q2 close rule, false5 − ext5:
     - CME pool −1.7 (F2), −2.9 (F3), −4.0 (F5) and −3.2 (ZA1.5) pp, all inside the CME null;
     - BTC +12.0, +11.8, +8.2 and +10.7 pp, all above its band.
     - CME F3 IS is +4.5 [−0.5, +9.8], n.s.
   - Q4: BTC +10.6 (BW) / +10.9 (NR7) pp, above; CME +1.1 / −4.0 pp, inside.
   - The report said "mostly BTC"; that is corrected in B0, B2, B4 and E (S8, S15).
4. **Q6 below-drift hit rate: strengthened** (new). Unlike Q1, it holds on the CME pool alone.
   - The CME pool is below its own band for F3 −3.9 pp [−6.9, −0.7], F5 −3.1, HTF −5.2 and the engine swing bias −3.7.
   - The same sign holds IS (F3 −2.5 [−4.5, −0.5]) and on the repaired data (F3 OOS −3.9, IS −2.2).
   - BTC is below its band too. It cannot be a tie bias: bars with R20 = 0 are 0.00-0.29%.
   - The state is a mildly contrarian *sign* call with no stable mean edge. That confirms the S11 rule: it must never be shown as or mapped to P(up).
5. **Leave-one-market-out** (`r10_lomo.md`, 234 post-hoc comparisons).
   - Without BTC, 5 tests meet the registered rule on CME: Q2 F3 wick and ZA1.5 close (post-break reversal; IS ≈ 0), Q6_HTF, Q1_ZP3, and Q4a_NR7 (geometry).
   - Q6_HTF has the same sign IS: −0.235 ATR, and on repaired data IS −0.227 [−0.412, −0.030], OOS −0.283 [−0.506, −0.051]. It is a lead for a fresh Phase 6 pre-registration (CME HTF structure state as a contrarian 20-bar call), not a signal: about 1 in 234.
   - Without NQ, ES, YM, RTY or CL, the 6 registered passes keep (F5 drops without ES).
6. **Intraday reading line.**
   - The original "Q1 F3 clears its band on 5m only / none on both timeframes" was wrong: 21 of 78 intraday OOS estimates lie outside their bands, and Q1_F3 does on both timeframes.
   - A 20-copy interpolated 2.5-97.5% band is missed by an exchangeable draw 12.75% of the time (simulated), so about 10 of 78 would be outside by chance.
7. **Numbers.**
   - Close-break false5 − ext5 is +4.5 to +7.6 pp, not "+7.7" (fixed in B0 and B2); it is +4.8 to +7.7 pp beyond the null mean.
   - The 1h fractal session density is only roughly flat; a note is added in B1.

### R4. Remaining limitations found by R10 (not fixable in this experiment)
- **The coarse null.** Criterion 4 of the pass rule uses a 20-copy band with a ~13% two-sided miss rate, not 5%. On its own it is weak. Here it is always combined with criteria 1-3.
- **Secondary cells outside their null.** In the 1h by-pool breakdown 13 of 69 CME cells are outside, against about 9 expected by chance, and 41 of 69 BTC cells. Most E7 "structure effects" are therefore a BTC 2016-2025 phenomenon; the CME cluster is the Q6 hit-rate deficit.
- **The CME OOS window.** It is about 5 months for ES/YM/RTY (2025-11 → 2026-04). Every CME-specific statement above has low power.
- **R10 post-hoc comparisons.** About 640 in total:
  - leave-one-out 234; Q1 baseline controls 6; 1h ties 80;
  - DB2.0 matching 12; block lengths 108 (CIs of 27 statistics at 4 lengths); intraday ties 4; by-pool 138; Q6 per market 60.
  - None creates a new claim. They only narrow or confirm E7's readings.

### R5. Reproduction (R10)
From `apex/validation/python/experiments/E7_structure_rules/`, with `$SP/venv_E7_structure_rules`:
- `python test_e7.py`;
- `python r10_independent.py` (about 1 min);
- `python r10_q1_controls.py`;
- `python r10_q1_ties.py`;
- `python r10_db2_sizematch.py`;
- `python r10_lomo.py`;
- `python r10_q6hit.py`;
- `python r10b_blocklen_intraday.py`;
- `python r10c_secondary_by_pool.py` (needs `out/frames_v1_*.pkl` and `out/null_sec_1h.pkl` from `e7run.py` / `e7checks.py`).

`E7_OUT=<dir>` redirects outputs for an isolated rerun.
