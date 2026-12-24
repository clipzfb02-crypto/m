# E6 · Liquidity lifecycle and sweep taxonomy, parameterised from data (R2)

Role: R2 Liquidity engineer. Key: `E6_sweep_lifecycle`. Spec: §4.5 (lifecycle), §4.6 (sweep intelligence), §20, §21, §25.
Code: `apex/validation/python/experiments/E6_sweep_lifecycle/` (outputs in `out/`, git-ignored).

Status: **COMPLETE** (2026-11-30). R10 red-team verified 2026-12-04: **confirmed with corrections**.
- History:
  - 2026-11-27: an interrupted attempt wrote Part A.
  - 2026-11-29: a second attempt froze Part A's hash, wrote the code, ran every pre-registered estimand and drafted
    Part B; it was stopped before the report was assembled.
  - 2026-11-30 (this run): every stage was re-verified with an independent plain-Python re-derivation (Part C, C0).
    One defect in a real-vs-placebo contrast was corrected (C11). Three exploratory checks were added (C9, C10, C11),
    and Parts B-G were written.
  - 2026-11-30 and 2026-12-01 (R10 red team): a from-scratch re-implementation and independent statistics reproduce
    the headline numbers.
    - Two code defects were fixed and the pipeline re-run: a small lookahead in the race target O, and i.i.d. CIs in
      the UNC table. The re-run moved some displayed T4 values by one unit in the last digit; they are updated in place.
    - One undisclosed deviation from Part A was found and quantified: the reach baseline S pools both sides instead of
      the pre-registered side-specific S_up (C14). It moves no edge by more than 0.35 pp. (2026-12-04: after the BTC
      fix below it does change one decision. With the pre-registered S, the 1h expiry rule returns 5-9 days instead
      of none, on a knife edge; see C14 and B.6.)
    - Roll interleaving in YM / RTY 1h was found.
    - Ten statements were corrected in place (marked "R10").
  - 2026-12-03 (R10, second pass):
    - A daylight-saving defect in the BTC loader was fixed (R10.4 P1). It dropped one of the two 01:00 ET bars at each
      US fall-back: 9 bars.
    - The pipeline was re-run.
    - Three sensitivity checks were added: placebo-draw (10 draws), sampling-phase (5 phases) and an independent
      re-check of the headline numbers.
    - The matched-only failure contrast (C11) was carried into the K = 3 window M (C9).
  - 2026-12-04 (R10, third pass):
    - A clean end-to-end re-run from the raw CSVs reproduced every output.
    - The from-scratch build now covers all 21 series.
    - A bootstrap-seed knife-edge test (`r10_knife.py`) and the failure-hazard curves (`r10_hazard.py`) were added.
    - Statements that the 12-03 re-run had made stale, or that were overclaims, were corrected in place (marked
      "R10, 12-04"). The main ones:
      - the 1h expiry decision under the pre-registered S, and the 5m expiry knife edge;
      - two universality flags;
      - the 1h approach-band values;
      - the K = 3 failure hazard;
      - the WP-vs-SR family wording.
  - Verdict: **confirmed with corrections**; see "Red-team verification (R10)" at the end.
- Part A below is unchanged; its SHA-256 matches `out/prereg.sha256`.
- Results are in Part B, deviations / corrections / exploratory work in Part C, **the state-transition table in
  Part D**, design implications in Part E, reproduction in Part F and limitations in Part G.

## Summary of results (read this first)

**Data.** 21 dataset × TF series:
- 1h: ES, NQ, YM, RTY, CL, NQL, BTC;
- 15m: NQL, ES, NQ, YM, RTY, CL;
- 5m: those six plus 6E and 6B.

They hold 84,580 first trade-throughs of engine-faithful liquidity levels and 126,853 matched placebo events (R10: was
84,578 / 126,852 before the BTC daylight-saving fix, R10.4 P1). GC is
excluded (corrupt file).

1. **Sweep frequencies are almost identical across instruments and timeframes.** Of all first trade-throughs (pooled,
   1h / 15m / 5m):
   - gap-through: 1.2 / 1.3 / 1.1%;
   - wick probe (WP): 35.0 / 34.7 / 34.7%;
   - sweep and reclaim (SR): 35.5 / 34.7 / 34.8%;
   - unresolved after 3 closes (UR): 28.3 / 29.4 / 29.4%.
   - UR splits into:
     - late reclaim: 7.1 / 7.8 / 8.0%;
     - accepted beyond (6 closes): 21.1 / 21.5 / 21.4%.
   - Accepted events split into:
     - failed breakout: 7.8 / 9.0 / 8.9%;
     - accepted and held: 13.3 / 12.5 / 12.5%.
   - About half of all sweeps (48.5-50.9%) close back inside on the sweep bar itself.
2. **No subtype carries directional information.**
   - Every subtype's P(continuation first) tracks the driftless race geometry of where its classification bar closes,
     within about ±5 pp. (R10 correction: it does not *equal* it in every cell. 8 of 42 subtype × TF × split cells
     have an excess vs geometry whose CI excludes 0, and 2 survive BH: 15m WP OOS +4.0 and 5m WP OOS +2.2 pp. The
     residual is mostly a small continuation lean of reclaims on 15m / 5m.)
   - It also matches the same subtype at a matched random (placebo) price.
   - 0 of 42 subtype × TF × split real-minus-placebo tests pass the pre-registered rule (|Δ| ≥ 2 pp, Holm p < 0.05
     OOS, same sign IS). The smallest family-Holm p is 0.084 (15m WP OOS +4.6 pp, IS +0.2 pp). This cell meets every
     other A.8 condition, so it is a near miss, not a clean null (R10).
     - R10, 12-04: the pipeline's placebo draw is the most favourable of 11. Over 10 alternative draws this Δ is +2.3
       to +4.0 pp (mean +3.4) and the best Holm is 0.193 (R10.3).
   - This replicates E3 H2, `ict_liq` B7, `ict_struct` and `skeptic` C4 with a different design (placebo levels
     rather than a race surface).
3. **Calibrated thresholds** (IS estimate [95% day-block CI]; OOS checked):
   - **Reclaim window N = 3 closes**, including the sweep bar. It is universal and stable across the pooled TF
     families: 83 / 80 / 80% of the reclaims that happen within 20 bars happen by the 3rd close. (R10: on 15m and 5m the
     pooled CDF passes 80% at the 3rd close by only 0.1-0.2 pp, and the per-dataset IS value is 4 for NQL 5m, which is
     68% of the 5m pool, and for 6B 5m. N = 3 is a defensible pooled choice on the 3-vs-4 edge.)
   - **Wick-probe depth p = 0.32 [0.31, 0.33] / 0.33 [0.32, 0.35] / 0.34 [0.34, 0.35] ATR** (1h / 15m / 5m).
     - It is per-TF, not universal, and the 1h OOS value (0.331) is just outside the IS CI. (R10, 12-04: this holds
       for all 30 bootstrap seeds tested; the IS CI upper bound ranges 0.327-0.329.)
     - The penetration at which a same-bar close back inside is a coin flip is **p50x ≈ 0.38 ATR** (universal,
       stable).
     - WP and SR behave identically, so p is a cosmetic boundary.
   - **Acceptance K.**
     - The pre-registered estimand is Youden J for "K closes beyond" against "still beyond 20 bars later". It rises
       monotonically to the grid edge, and keeps rising to k = 12 (C9). **K = 6 on every TF, so K is not identified.**
     - Real J equals placebo J for every rule (−0.029 to +0.023), so acceptance is not level-specific.
     - EXPLORATORY, with the target aligned to each rule's own decision bar: J is flat from k ≈ 3. The "not worse than
       the best count rule" plateau starts at k = 2-5 (1h 2 / 3, 15m 3 / 4, 5m 5 / 3 for IS / OOS).
     - **The state table adopts K = 3 = N**, which removes the unresolved state.
     - A distance rule (any of the first three closes ≥ 0.25 ATR beyond) has the highest J on 1h (+0.036 over the best
       count rule, CI excludes 0 IS and OOS) and ties elsewhere.
   - **Failed-breakout window M** after acceptance:
     - **M = 11** bars for K = 3: 1h 11 [11, 12], 15m 11 [10, 13], 5m 11 [11, 12]; OOS 12 / 11 / 11.
     - M = 15 / 14 / 13 for the pre-registered K = 6.
     - R10: time to failure is counted from 1 (the first bar after acceptance), so the pre-registered M = q80 + 1 is
       one bar wider than the 80% window. M = 11 covers 82.6-84.7% of the failures within 20 bars. The q80 itself is
       10 on every TF IS (OOS 11 at 1h, 10 at 15m and 5m). The estimand is kept as pre-registered.
     - The failure hazard falls with time since acceptance. It equals the matched-placebo hazard (C10, C11), so M is
       bookkeeping, not a behavioural boundary.
       - K = 3 (R10, 12-04, `out/r10/hazard.txt`): 11.0-13.4% at the first bar after acceptance, falling to 2.9-4.5%
         by the 10th bar. Matched real minus placebo at bar 1 is +0.0 to +1.1 pp, and every CI includes 0.
       - K = 6: from 5.9-7.3% to 1.8-3.1%.
       - The earlier "5-7% to 2-3%" was the K = 6 curve.
4. **Approaching band.**
   - Reach probability within H falls smoothly with distance; there is no knee.
   - Real levels are reached like a random price at the same distance, within about ±2 pp beyond 1 ATR. Levels under
     1 ATR away are reached 2-6 pp less over H ≤ 5 bars (IS; mixed OOS). (R10, 12-04: was "2-5"; 1h 0-0.5 ATR at
     H = 3 is −5.8.)
   - **d50(H) ≈ c · H^β ATR with c = 0.31-0.36 and β = 0.55-0.59** (H = 10: 1.18-1.28 ATR); **d80(H = 10) = 0.41-0.45
     ATR**. (R10, 12-04: the 1h values after the BTC fix; was 0.32-0.36 · H^0.55-0.58 and 0.41-0.47.)
   - These values are close across 5m-1h. Under the operational "universal" rule (C4: the three IS CIs share a value),
     6 of the 8 d50 / d80 × H estimands and β are universal (R10, 12-04: was "universal" without exception).
     - d50(H = 5) misses by 0.013 ATR. It fails in all 30 bootstrap seeds tested, but passes in 3 of the 5 sampling
       phases.
     - d80(H = 20) misses by 0.005 ATR. It passes in 7 of 30 seeds and 4 of 5 phases.
     - d50(H = 10) is universal at the pipeline phase but fails in 3 of 5 phases (R10.3).
     - So the per-TF values are close but not interchangeable at every H.
   - The √H law is rejected: the β CIs (0.52-0.63) exclude 0.5.
5. **Expiry.** No level age, in trading days untouched or in bars, is robustly reached less than a random level in
   both IS and OOS.
   - The one robust pre-registered hit, 15m age 1 day (−5.6 / −3.5 pp), vanishes when the baseline is matched on hour of day
     (EXPLORATORY: +0.4 / +1.6 pp). It was clock-time composition, not ageing.
   - R10, 12-04: a second, knife-edge hit is 1h age 5-9 days (IS −2.7 pp, OOS −5.6 to −5.7 pp).
     - With the pre-registered side-specific S, the A.4-6 rule returns 5-9 days: the IS CI upper bound is −0.00 pp.
       With the pooled S it returns none: the upper bound is +0.04 pp.
     - Over 30 bootstrap seeds the bucket passes in 20 / 30 with the side-specific S and 14 / 30 with the pooled S.
       It also passes in 2 of 5 sampling phases.
     - It fails the side × hour control (IS −2.5 [−5.0, +0.3]). It fails the "from that bucket on" reading of A.4-6,
       because ≥ 10 days IS is +1.7 to +1.8. Its family-Holm p IS (pooled S) is 0.24.
     - This is not robust evidence of ageing.
   - R10, 12-04: 5m age 1 day is a similar knife edge (OOS upper bound −0.10 to +0.25 pp over 30 seeds). The rule
     returns it in 14 / 30 seeds with the pooled S and 7 / 30 with the side-specific S, and it vanishes with the hour
     control (+1.1 / +1.4 pp). 15m age 1 day passes in 30 / 30 seeds and all 5 phases, and is removed by the hour
     control (above).
   - The only level effect is in *reaction*. Fresh levels are closed back inside on the sweep bar 2-3 pp more often
     than matched placebos: 5m IS +3.3 pp at age 0, +2.9 at 1 day, gone from 2 days. It is not significant OOS
     (+1.7, p = 0.054) and has no directional consequence. (R10: the OOS p is a placebo-draw knife edge. It is
     < 0.05 in 6 of 10 alternative placebo draws, with mean +1.8 pp. The 5m reaction effect may therefore replicate
     OOS at age 0; it remains small and non-directional.)
   - **Expiry should be a resource rule (age cap / object budget), not an evidence rule.**
6. **Unconfirmed sweep (intrabar).**
   - A live bar that pierces a level closes back inside 49-51% of the time, whether the breach came early or late in
     the bar (thirds 46.8-53.6% across TFs, IS and OOS; R10 corrected "±3 pp", since 1h OOS first third is 53.6%).
   - Only the penetration reached in the breach minute shifts it:
     - < 0.1 ATR → 54 / 60 / 70% close back inside (1h / 15m / 5m);
     - ≥ 1 ATR → 36 / 33 / 26%.
   - Overall, real levels exceed matched placebos by only +0.7 to +2.3 pp.
7. **Double counting.**
   - 23.9 / 19.5 / 16.6% of raid bars sweep ≥ 2 pools, and 7.4 / 4.9 / 3.7% sweep ≥ 3. So 44 / 37 / 32% of all swept
     pools are swept together with another pool on the same bar.
   - Only 21-25% of the multi-hits lie within 0.25 ATR of each other.
   - DOL v2's `liqEvt` sum (unchanged in the overhauled core) over-counts the raw increments by 1.15 / 1.10 / 1.10×,
     and the realised change by 1.05 / 1.03 / 1.05× (the ±1 clamp absorbs the rest).
   - The sum and one-event-per-side versions differ on 14-23% of raid bars. The 99th percentile of the induced |ΔD|
     is 0.45 / 0.38 / 0.31 summed vs 0.28 / 0.27 / 0.24 de-duplicated.
   - **Either way, `liqEvt` flips sign on about 25% of raid bars.** With finding 2, the recommendation is to
     de-duplicate *and* set `wL` to 0 (reason codes only).
   - 40 / 39 / 23% of level candidates are duplicates (≤ 0.10 ATR) of a live level and are merged at creation.
8. **State machine (Part D).** The data support a simple, mostly bookkeeping lifecycle:
   - N = K = 3 closes, M = 11 bars;
   - the approach band is read from the reach surface;
   - no evidence-based expiry;
   - one event per pool (its first trade-through), and one event per side per bar.

   None of the transitions is a directional signal.

---

## Part A · Pre-registration (frozen 2026-11-27 ~10:05 UTC, BEFORE any outcome of this experiment was computed)

Only data-structure QC (E3's `out/qc_data.txt`, timestamps / gaps / jumps) had been looked at when this part was written.
No reach rate, reclaim rate, race, penetration quantile or placebo comparison had been computed in this experiment.
Any later change is listed in Part C with both versions. The SHA-256 of this Part A is stored in `out/prereg.sha256`.

### A.0 What is already known (the prior; cited, not re-tested)

- Distance and volatility explain "which pool is reached"; labels add ≈ 0 (`ict_liq` B1: +0.1 ± 0.4 pp 1H, +0.8 ± 0.6 pp 5m).
- No reversal edge after a same-bar REJECT; at most a 0-2 pp continuation lean (`ict_liq` B7, `ict_struct`, `skeptic` C4).
- Multi-bar RECLAIM(1-3) leans reversal by −1.5 ± 0.7 pp, sign-unstable (`orderflow_micro` §1.8, 9 datasets).
- Shares of sweeps: same-bar REJECT 36-50%, RECLAIM +1/+2/+3 = 12-15 / 4.5-9.7 / 2.4-6.3%, still beyond after 3 bars 27-37%.
- REJECT penetration q50 0.23-0.28 ATR, q80 0.51-0.64 ATR (`ict_liq` B10, `orderflow_micro` T1).
- Stale pools: reached 5-14 pp less than a random level beyond ~24-72 h (1m/5m) and beyond ~72 h (1H) (`academic_sr` §2.3).
- DOL v2 `liqEvt` adds `±tier` for EVERY pool hit on a bar (baseline lines 1580-1582) (`ict_liq` §0.8b).
- E3 (parallel track) tests the formal hypothesis "confirmed sweep-and-reclaim improves reversal" with N = 3. E6 does NOT
  re-test that pass criterion; it calibrates thresholds, measures frequencies / outcome distributions / times, and compares
  real levels with matched placebo levels.

### A.1 Data

| TF | Datasets | Source | Span |
|---|---|---|---|
| 1h | ES, NQ, YM, RTY, CL | `amt_data/cme/<SYM>/<SYM>_1h_*.csv` (UTC, bar-open) | Mar 2025 (CL Jun 2025) - Apr 2026 |
| 1h | NQL | `i2/dl/data_src/data/Dataset_NQ_1min_2022_2025.csv` (ET bar-END stamps −1 min) resampled | Dec 2022 - Dec 2025 |
| 1h | BTC | `classic_tools/btc_1h.csv` (UTC) | 2016 - Jan 2025 |
| 15m | NQL; ES, NQ, YM, RTY, CL | 1-minute files resampled | NQL 3 y; others Jan 20 - Apr 15 2026 |
| 5m | NQL; ES, NQ, YM, RTY, CL; 6E, 6B | 1-minute files resampled (6E/6B from `smt_data/cme`) | NQL 3 y; CME 2026 Q1; 6E/6B Mar 8 - Apr 15 2026 |

- **GC is excluded** on all TFs: E3's QC shows GC 1h 173 open gaps > 4 ATR (80 jump-and-back) and GC 1min 221 (101);
  `ict_liq` found two contract months interleaved. No repair is attempted (repair would need the contract calendar).
- Holes: a step > 80 h (CME) / 3 h (BTC) starts a new segment; no level or outcome window crosses a segment boundary.
- Gap bars: `|open − close[t−1]| > 2·ATR[t−1]`. A first trade-through on a bar whose OPEN is already beyond the level is a
  **gap-through** (its own class, excluded from the sweep taxonomy and counted).
- Trading day: CME Globex day from 18:00 ET; BTC UTC day. Sessions (ET, bar-open time, engine defaults):
  Asia [20:00, 24:00), London [02:00, 05:00), NY AM [09:30, 12:00).
- 1-minute paths (intrabar analysis) come from the same 1-minute files.

### A.2 Common definitions

- ATR = Wilder RMA(14) of the chart-TF true range (engine `atrLen` 14). Every normalisation at bar t uses ATR[t−1] (known at
  the bar open), written A.
- **Liquidity levels (engine-faithful, Day-Trading mode):**
  - chart swings: pivot with 5 bars each side (left strict, right ≥), available at the confirmation bar (pivot + 5);
  - STF swings: 4H bars, 3 each side; HTF swings: D bars, 3 each side; available at the chart bar that completes the
    confirming HTF bar (only completed HTF bars; skipped when the chart TF ≥ that HTF);
  - PDH/PDL, PWH/PWL: completed prior day / week; Asia, London, NY-AM session high/low: available at the window's last bar.
  - Tier (engine `f_tierW`): chart 0.25, STF 0.45, HTF 0.65, Asia 0.55, London 0.60, NY 0.60, PD 0.80, PW 0.92.
  - Merge: a new level within 0.10·A of a live same-side level is merged into it (tier = max), as the engine does.
  - A level is live from the bar after `avail` until its first strict trade-through (`high > P` for BSL, `low < P` for
    SSL), its ejection (chart swings only: distance > 15 ATR at a close, engine `ejectD`), 2,000 bars, or segment end.
- **Matched placebo level (the random-level baseline for event outcomes).** For each real sweep at bar t with offset
  `a = (P − close[t−1])/A` (BSL; mirrored for SSL) and penetration `pen0 = (high[t] − P)/A`, draw up to 3 bars t′ from the
  same dataset, same split, same side and same session bucket (Asia / London / NY / other; BTC: 8-hour UTC bucket) such
  that the phantom level `P′ = close[t′−1] + a·A′` satisfies (i) `max(high[t′−10..t′−1]) < P′` (untouched 10 bars, like
  a real level, which is restricted to levels whose origin is ≥ 10 bars before t) and (ii) `(high[t′] − P′)/A′` falls in
  the same penetration bin (0.05 ATR wide up to 1 ATR, 0.25 wide to 2 ATR, then one bin), and `open[t′] ≤ P′`.
  The placebo is then run through exactly the same lifecycle code. A real-vs-placebo difference is a "level effect".
- **Distance-matched reach baseline S(d)** (for approach / expiry): over all bars of the dataset's split,
  `S_up(d, H) = P(max(high[t+1..t+H]) − close[t] > d·ATR[t])`, mirrored for SSL (the `ict_liq` / engine `f_potBase` idea).

### A.3 Sweep subtypes (formal; BSL shown, SSL mirrored). `ts` = first trade-through bar, A = ATR[ts−1]

| Code | Subtype | Rule | Classification bar |
|---|---|---|---|
| UNC | unconfirmed sweep | the CURRENT bar is beyond intrabar and not closed (measured on 1-minute paths) | live |
| GAP | gap-through | `open[ts] > P` | ts |
| WP | wick probe | first close ≤ P within N bars (k = 0..N−1), max penetration over ts..reclaim < p | reclaim bar |
| SR | sweep and reclaim | as WP but max penetration ≥ p | reclaim bar |
| BA | breakout and acceptance | K consecutive closes > P starting at ts (variant BA2: `close[ts] > P` and `low[ts+1] > P`) | ts+K−1 |
| UR | unresolved | neither (only possible when K > N) | ts+N−1 |
| FB | failed breakout | BA, then a close ≤ P within M bars after the acceptance bar | failure bar |
| AH | accepted and held | BA without failure in M bars (the level is consumed) | ts+K−1+M |
| CONT / REV | sweep then continuation / reversal | from the classification bar, the path reaches U = P + X·A first (CONT) or the opposite-side liquidity O first (REV) | resolution bar |

- O = the nearest live opposite-side level (any source) at least 0.25·A beyond the classification close; if none within
  6·A, O = P − 3·A. X = 1 (primary), 0.5 and 2 (secondary). Race horizon 60 bars; both barriers on one bar = tie
  (excluded, counted); if the classification close is already ≥ U, it is CONT at time 0.
- Driftless geometry per event: `g = (close_td − O)/(U − O)` clipped to [0, 1]. Reported: P(CONT), mean g, excess = P − g,
  and the real-minus-placebo difference.
- Time to resolution = bars from ts to the classification bar, and from the classification bar to the race resolution.

### A.4 Calibration estimands (each: IS estimate, OOS estimate, 95% CI, IS-vs-OOS stability)

1. **p (wick-probe depth)**, primary: the IS median of the max penetration (ATR) of sweeps reclaimed within N bars
   (equal-frequency split of reclaims into WP / SR). Secondary: p50x = the penetration at which P(same-bar close ≤ P)
   = 0.5 (isotonic fit). Also reported: penetration q25/q50/q80/q90 for all sweeps and for same-bar rejects.
   Behavioural test: does WP differ from SR in CONT excess (vs geometry and vs placebo)? If not, p is a cosmetic boundary.
2. **N (reclaim window)**, primary: the q80 of time-to-first-close-inside (bars after ts, k = 0 is the sweep bar) among
   sweeps reclaimed within 20 bars, as a count of bars (N = q80 + 1). Secondary: the excess reclaim hazard (real − placebo)
   per k = 0..10.
3. **K (acceptance)**, primary: the k ∈ {1..6} maximising Youden J = TPR − FPR of the rule "c0 ≥ k" (c0 = consecutive
   closes beyond starting at ts) for the target Z = `close[ts+20] > P` (still beyond 20 bars later). Compared rules:
   BA2 (close + next bar holds) and distance rules (`close[ts+j] ≥ P + a·A` for some j ≤ 2, a ∈ {0.10, 0.25, 0.50}).
   Reported also for the placebo; K is "level-specific" only if J_real − J_placebo has a CI excluding 0.
4. **M (failed-breakout window)**, primary: the q80 of time-to-failure (bars after the acceptance bar) among accepted
   events that fail within 20 bars (M = q80 + 1). Also the failure hazard per bar for real and placebo.
5. **Approaching band**: for live levels sampled every 5 bars at distances 0-6 ATR, P(reach within H | d) in 0.1-ATR
   bins (isotonic decreasing fit). d50(H) = the distance where it crosses 0.5, d80(H) where it crosses 0.8, for
   H ∈ {3, 5, 10, 20}; compared with the S(d) version. Scaling: fit `d50 = c·H^β`; the √H law holds if the β CI ∋ 0.5.
6. **Expiry**: (a) reach edge = hit within H = 20 minus S(d), pools 0.25-4 ATR, sampled every 5 bars, by age in sessions
   untouched since `avail` (0, 1, 2, 3-4, 5-9, ≥ 10 trading days) and by age in bars; expiry age (reach) = the first
   bucket from which the edge is ≤ −2 pp with the 95% CI below 0 in BOTH IS and OOS (on the pooled TF family).
   (b) reaction: the real-minus-placebo difference in same-bar reclaim and in reclaim within N, by the same age buckets;
   expiry age (reaction) = the first bucket where a difference that is significant in the youngest bucket is no longer
   significant. If no bucket shows a level effect, the report says so and expiry falls back to (a).

### A.5 Double counting (spec §4.5 "prevent consumed pools from being counted repeatedly")

- Per bar, the number of live levels traded through (all sources, after the 0.10-ATR merge). Reported: share of raid bars
  with ≥ 2 and ≥ 3 pools, the share of multi-hits whose pools lie within 0.25 ATR of each other.
- `liqEvt` replay with the engine's own mapping (HOLD: close > P + 0.20·A_creation → +1; REJECT: close < P → −1;
  else 0; × tier; decay half-life 24; clamp ±1) under (i) the engine sum over every hit pool and (ii) one event per side
  per bar using the strongest tier (ICT-9's de-duplication). Reported: over-count ratio Σ|Δ_sum| / Σ|Δ_dedup| on raid
  bars, the share of raid bars where they differ, clamp-saturation share, single-bar sign flips of liqEvt, and the
  induced change in D (= 0.30·Δ liqEvt with the default weights 0.5 / 0.2 / 0.3).

### A.6 Splits and statistics

- Chronological 60/40 on trading days per dataset; events assigned by ts; IS events whose 60-bar race reaches OOS are
  purged; the first 2 OOS days are embargoed. Calibration is done on IS; OOS reports the same estimand to check stability.
- CIs: Wilson for single proportions; moving-block bootstrap over trading days (pooled TF families cluster by calendar
  day across symbols), 1,000 reps, block 2 days (1h/15m) or 1 day (5m); percentile CIs for quantiles and argmax estimands.
- Multiple testing: Holm within each family (real-vs-placebo by subtype; WP-vs-SR; expiry buckets), BH across all.
- Primary families are pooled per TF; per-dataset results are reported for heterogeneity (sign counts).

### A.7 Declared variants (counted in the report)

X ∈ {0.5, 1, 2}; K ∈ {1..6} + BA2 + 3 distance rules; H ∈ {3, 5, 10, 20} for d50; 2 age axes for expiry; 3 TFs;
15 datasets. Anything added later is flagged EXPLORATORY.

### A.8 Pass / decision rules (decided now)

- A calibrated threshold is reported as **stable** if its OOS point estimate lies inside its IS 95% CI on the pooled TF
  family, and as **universal** if per-TF estimates differ by less than the width of their CIs (otherwise per-TF values).
- A subtype is said to **carry directional information** only if its CONT excess vs placebo has |Δ| ≥ 2 pp,
  Holm-adjusted p < 0.05 on OOS, the same sign IS, on at least one TF. Otherwise it is a label, not a signal.
- The state table uses the stable, data-derived values; unstable ones are flagged with both values.

---

## Part B · Results

Every number below is produced by the scripts in Part F, all under `apex/validation/python/experiments/E6_sweep_lifecycle/`:
- `out/res_<tf>.json`, `out/unc_<tf>.json`, `out/expiry_tod_1h_15m_5m.json` and `out/expiry_hetero_1h_15m_5m.json`;
- tables are printed by `report_tables.py` (`out/report_tables.txt`), decision flags by `flags.py` (`out/flags.txt`).

Conventions:
- pp = percentage points;
- CIs are 95% moving-block day bootstraps (1,000 reps; block 2 days at 1h/15m, 1 day at 5m) unless marked Wilson;
- IS / OOS = the chronological 60/40 trading-day split with purge and a 2-day embargo (A.6).

### B.0 Data actually used and QC (`qc.py`, `out/qc.txt`)

- **Timezones verified.**
  - The CME clone's 1h file matches its own 1-minute file resampled on the ET clock: exact high/low/close matches
    0.994-1.000 over 1,385-1,401 overlapping hours. Shifted ±1 h, the matches are 0.002-0.017. Both files are UTC stamps.
  - The first bar after each daily break is 18:00 ET for NQL, ES, 6E and 6B. So the NQL "timestamp ET" stamps are bar
    ends (shifted −1 min, as E3 found), and 6E/6B are UTC.
  - BTC is a gap-free hourly UTC series.
- **GC excluded** (as pre-registered). Own re-check: 128 open gaps > 4 ATR on the 1h file, of which 66 jump back within
  one bar; 220 / 96 on the 1-minute file. These are interleaved contract months; no repair was attempted.
- **R10 correction: YM and RTY 1h have the same defect on a small scale** (`r10_islands.py`, `out/r10/islands.txt`).
  - Around the June and September 2025 rolls they contain 20 and 18 "island" bars: the bar opens > 2 ATR away and the
    next bar opens back within 0.5 ATR of the pre-island close. Example: YM 2025-09-01 10:00 ET opens 338 points
    (−4.9 ATR) below the prior close, and 11:00 opens back.
  - ES 1h has 1 island bar, and RTY 15m / 5m have 1-3 bars in March 2026. GC 1h has 640.
  - Events with an island bar between level origin and ts + 19: 169 (0.43%) on 1h, 16 on 15m, 13 on 5m.
  - They are not repaired. Excluding them moves no real-minus-placebo Δ by more than 0.5 pp and changes no A.8
    decision (`r10_stats.py`).
- **NQL truncation (new finding).** `Dataset_NQ_1min_2022_2025.csv` has exactly 1,048,575 rows, the spreadsheet row
  limit. It ends 2025-12-11 20:51 ET, mid-session, so the file is truncated. The incomplete last day is excluded by
  construction.
- CL 1h has 5 segments (data holes > 80 h). No level or outcome window crosses a hole.

**T1 · Coverage**

| TF | Dataset | Bars | Live levels | Merged candidates | First trade-throughs | Gap-through | Placebo-eligible | Matched (≥1) | Placebos |
|---|---|---|---|---|---|---|---|---|---|
| 1h | ES | 6270 | 2061 | 1384 | 1982 | 3.5% | 787 | 604 | 1405 |
| 1h | NQ | 6271 | 2056 | 1364 | 1979 | 3.0% | 768 | 577 | 1318 |
| 1h | YM | 6270 | 2072 | 1378 | 1989 | 4.4% | 752 | 588 | 1407 |
| 1h | RTY | 6270 | 2063 | 1404 | 1995 | 3.3% | 820 | 619 | 1463 |
| 1h | CL | 4520 | 1461 | 999 | 1329 | 1.7% | 515 | 340 | 745 |
| 1h | NQL | 17488 | 5724 | 3880 | 5530 | 1.1% | 2244 | 2041 | 5586 |
| 1h | BTC | 79057 | 25325 | 17031 | 24113 | 0.4% | 10804 | 10560 | 31004 |
| 15m | NQL | 69920 | 9654 | 6280 | 8932 | 0.9% | 6212 | 6043 | 17591 |
| 15m | ES / NQ / YM / RTY / CL | ≈5,590 each | 761-799 | 460-494 | 704-733 | 2.1-2.6% | 454-473 | 281-313 | 604-673 |
| 5m | NQL | 209752 | 25448 | 7617 | 22630 | 0.7% | 16374 | 16194 | 48083 |
| 5m | ES / NQ / YM / RTY / CL | ≈16,600-16,790 each | 2017-2059 | 563-597 | 1780-1816 | 1.3-2.1% | 1193-1224 | 1026-1047 | 2650-2728 |
| 5m | 6E | 7674 | 920 | 263 | 806 | 2.4% | 521 | 376 | 864 |
| 5m | 6B | 7654 | 891 | 298 | 769 | 6.4% | 471 | 325 | 737 |

- The pooled families are dominated by BTC (62% of 1h events) and NQL (71% of 15m and 68% of 5m events). Per-dataset
  results are given for heterogeneity.
- Placebo eligibility requires a non-gap event, a level origin ≥ 10 bars before the sweep, and a non-purged split. The
  matched shares are 77-98% of eligible events, except the small 15m CME sets (62-68%).
- All real-vs-placebo contrasts use only matched real events, and each real event's placebos carry a total weight of 1.

### B.1 The taxonomy as implemented (A.3)

For a BSL level P (SSL mirrored), ts is the first strict trade-through bar and A = ATR14[ts−1]. With the IS-calibrated
values N = 3, p (per TF) and K = 6 (> N), the A.3 branch for K > N applies:

| Code | Rule (bar-close, causal) | Classification bar |
|---|---|---|
| UNC | intrabar high > P on the live, unclosed bar (B.4) | live |
| GAP | open[ts] > P | ts |
| WP | first close ≤ P at k ∈ {0, 1, 2}, max penetration up to that bar < p | ts+k |
| SR | as WP, max penetration ≥ p | ts+k |
| UR | closes > P at k = 0, 1, 2 (no reclaim within N = 3, not yet accepted) | ts+2 |
| LR | UR, then a close ≤ P before K = 6 consecutive closes beyond ("late reclaim"; the K > N path of A.3) | ts+c0 |
| BA | 6 consecutive closes > P from ts | ts+5 |
| FB | BA, then a close ≤ P within M bars after the acceptance bar | failure bar |
| AH | BA with no close ≤ P for M bars (consumed / mitigated) | ts+5+M |
| CONT / REV | from the classification bar, U = P + X·A is hit first / the nearest live opposite-side level O (≥ 0.25 A beyond the close, else P − 3A) is hit first, within 60 bars | resolution |

**T2 · Frequencies (% of all first trade-throughs; pooled and per dataset)**

| TF | Dataset | n | GAP | WP | SR | UR | LR | BA | FB | AH |
|---|---|---|---|---|---|---|---|---|---|---|
| 1h | ES | 1982 | 3.5 | 37.7 | 31.8 | 26.9 | 8.2 | 18.7 | 7.3 | 11.4 |
| 1h | NQ | 1979 | 3.0 | 37.8 | 31.9 | 27.2 | 7.4 | 19.7 | 8.2 | 11.4 |
| 1h | YM | 1989 | 4.4 | 36.1 | 32.1 | 27.4 | 7.3 | 20.0 | 7.4 | 12.6 |
| 1h | RTY | 1995 | 3.3 | 36.8 | 33.1 | 26.8 | 7.7 | 19.0 | 7.5 | 11.5 |
| 1h | CL | 1329 | 1.7 | 36.3 | 34.6 | 27.2 | 6.8 | 20.2 | 8.4 | 11.5 |
| 1h | NQL | 5530 | 1.1 | 38.0 | 32.8 | 28.1 | 7.0 | 21.0 | 7.6 | 13.4 |
| 1h | BTC | 24113 | 0.4 | 33.5 | 37.3 | 28.8 | 7.0 | 21.7 | 7.8 | 13.9 |
| **1h** | **pooled** | 38917 | 1.2 | 35.0 | 35.5 | 28.3 | 7.1 | 21.1 | 7.8 | 13.3 |
| 15m | NQL | 8932 | 0.9 | 34.9 | 34.5 | 29.7 | 8.2 | 21.5 | 8.9 | 12.6 |
| 15m | ES | 706 | 2.5 | 36.0 | 34.3 | 27.2 | 5.7 | 21.5 | 8.4 | 13.2 |
| 15m | NQ | 710 | 2.4 | 33.1 | 32.0 | 32.5 | 7.3 | 25.1 | 10.3 | 14.8 |
| 15m | YM | 733 | 2.6 | 34.5 | 35.6 | 27.3 | 6.3 | 21.0 | 9.7 | 11.3 |
| 15m | RTY | 704 | 2.1 | 37.1 | 34.5 | 26.3 | 7.1 | 19.2 | 7.5 | 11.6 |
| 15m | CL | 725 | 2.2 | 29.7 | 38.8 | 29.4 | 8.1 | 21.2 | 10.2 | 10.9 |
| **15m** | **pooled** | 12510 | 1.3 | 34.7 | 34.7 | 29.4 | 7.8 | 21.5 | 9.0 | 12.5 |
| 5m | NQL | 22630 | 0.7 | 35.4 | 34.3 | 29.7 | 8.0 | 21.7 | 9.2 | 12.5 |
| 5m | ES | 1783 | 1.4 | 35.6 | 35.6 | 27.4 | 7.5 | 19.9 | 7.5 | 12.4 |
| 5m | NQ | 1816 | 1.3 | 35.8 | 34.1 | 28.7 | 7.4 | 21.3 | 7.9 | 13.3 |
| 5m | YM | 1780 | 2.1 | 34.5 | 34.6 | 28.9 | 8.5 | 20.3 | 8.8 | 11.6 |
| 5m | RTY | 1785 | 2.0 | 33.6 | 35.4 | 29.0 | 8.2 | 20.8 | 8.1 | 12.7 |
| 5m | CL | 1784 | 1.6 | 31.8 | 37.5 | 29.1 | 8.2 | 20.9 | 8.4 | 12.4 |
| 5m | 6E | 806 | 2.4 | 30.5 | 38.7 | 28.4 | 6.6 | 21.8 | 8.6 | 13.2 |
| 5m | 6B | 769 | 6.4 | 23.8 | 40.1 | 29.8 | 7.5 | 22.2 | 9.1 | 13.1 |
| **5m** | **pooled** | 33153 | 1.1 | 34.7 | 34.8 | 29.4 | 8.0 | 21.4 | 8.9 | 12.5 |

How to read T2:
- UR = LR + BA; BA = FB + AH plus < 0.2% censored. WP and SR split the reclaims roughly 50/50, because p is their median
  penetration.
- The shares agree across 21 series to within a few pp. The exceptions are the FX pair 6B (more gap-throughs, deeper
  reclaims) and BTC (deeper reclaims).
- This is a property of bar mechanics, not of markets.
- Comparison with the study (`ict_liq` B10 / `orderflow_micro` T1): a same-bar reject is 50.7 / 50.1 / 49.0% (IS) of
  non-gap sweeps (the reclaim hazard at k = 0 in T5b). That is at the top of the study's 36-50% range.

**T5 · Time to resolution (bars).** The first column runs from ts to the classification bar; the second from the
classification bar to the race resolution (X = 1, decided events only).

| Subtype | 1h: ts→class q50/q80/q90 | 1h: →race q50/q80/q90 | 15m: →race | 5m: →race | decided share (1h / 15m / 5m) |
|---|---|---|---|---|---|
| WP | 0/0/0 | 4/12/19 | 6/16/25 | 6/16/26 | 97.8 / 93.6 / 95.5% |
| SR | 0/1/2 | 4/12/20 | 4/11/18 | 5/14/22 | 97.6 / 94.9 / 96.5% |
| UR | 2/2/2 | 0/2/6 | 0/2/7 | 0/2/7 | 99.1 / 98.8 / 99.3% |
| LR | 4/5/5 | 4/11/17 | 4/11/19 | 5/14/23 | 97.9 / 95.3 / 96.7% |
| BA | 5/5/5 | 0/1/2 | 0/1/4 | 0/1/3 | 99.2 / 99.2 / 99.5% |
| FB | 10/15/17 (15m 9/14/16, 5m 9/13/16) | 4/10/15 | 4/11/23 | 5/12/22 | 97.7 / 94.7 / 97.1% |
| AH | 20 (15m 19, 5m 18) | 0/0/0 | 0/0/0 | 0/0/0 | ≥ 99.3% |

- A reclaim (WP/SR) resolves its ±1 ATR race in a median of 4-6 bars, with 80% done in 11-16 bars.
- UR, BA and AH are usually already beyond U = P + 1 ATR when classified, so their race is decided at once.
- Ties (both barriers on one bar) are 0.0-2.3%, and undecided races are 0-6.6% of each cell.

### B.2 Outcomes: continuation vs reversal (A.3, A.8)

P(CONT) is P(U = P ± X·A before O) among decided races. g is the driftless first-passage probability given the
classification close, U and O. The excess is P(CONT) − mean g. Δ is the matched real excess minus the placebo excess
(placebos are classified by exactly the same rules).

**T4 · X = 1 (pooled)**

| TF | Subtype | split | n | P(CONT) [CI] | g | excess vs geometry [CI] | placebo excess | Δ real − placebo [CI] | p(Δ) |
|---|---|---|---|---|---|---|---|---|---|
| 1h | WP | IS / OOS | 8064 / 5410 | 53.8 [52.5, 55.1] / 54.8 [53.2, 56.4] | 52.8 / 53.9 | +1.0 [−0.3, +2.3] / +0.9 [−0.7, +2.4] | +0.9 / +0.6 | +1.4 [−0.9, +3.5] / +1.6 [−1.5, +4.6] | 0.21 / 0.30 |
| 1h | SR | IS / OOS | 8056 / 5656 | 54.6 / 54.5 | 54.2 / 55.1 | +0.4 [−0.9, +1.8] / −0.5 [−2.1, +1.1] | +1.3 / −0.4 | −1.1 [−3.5, +1.2] / −2.2 [−5.0, +0.3] | 0.35 / 0.10 |
| 1h | UR | IS / OOS | 6438 / 4441 | 90.9 / 91.6 | 91.0 / 91.2 | −0.1 / +0.4 | +0.8 / +0.3 | −0.5 / +0.1 | 0.33 / 0.91 |
| 1h | LR | IS / OOS | 1571 / 1173 | 50.1 / 47.3 | 49.2 / 48.0 | +1.0 / −0.8 | +4.8 / +1.3 | −1.7 [−7.3, +3.9] / −3.5 [−10.0, +3.0] | 0.56 / 0.27 |
| 1h | BA | IS / OOS | 4867 / 3261 | 93.9 / 94.5 | 93.8 / 94.5 | +0.0 / −0.1 | +0.3 / +0.5 | −0.1 / −1.0 [−2.1, +0.1] | 0.89 / 0.067 |
| 1h | FB | IS / OOS | 1760 / 1232 | 52.8 / 49.3 | 49.4 / 50.5 | +3.4 [+0.7, +6.2] / −1.3 [−4.5, +2.2] | +5.0 / +1.6 | −0.4 / −4.1 [−10.2, +1.8] | 0.87 / 0.19 |
| 1h | AH | IS / OOS | 3103 / 2027 | 98.3 / 97.6 | 98.3 / 98.1 | +0.1 / −0.6 | −0.3 / −0.1 | +0.7 [+0.1, +1.3] / −0.6 | 0.021 / 0.17 |
| 1h | ALL (from ts) | IS / OOS | 22560 / 15510 | 68.3 / 69.3 | 68.1 / 69.0 | +0.3 [−0.5, +1.0] / +0.3 [−0.5, +1.2] | +0.7 / +0.0 | +0.1 / +0.2 | 0.91 / 0.77 |
| 15m | WP | IS / OOS | 2514 / 1734 | 69.7 / 71.0 | 66.9 / 67.0 | +2.8 [+0.6, +5.0] / +4.0 [+1.4, +6.8] | +2.5 / +1.3 | +0.2 [−2.5, +2.9] / +4.6 [+0.9, +8.2] | 0.90 / 0.012 |
| 15m | SR | IS / OOS | 2508 / 1749 | 65.0 / 66.1 | 63.9 / 64.1 | +1.2 / +2.0 | +0.5 / +2.4 | −0.3 / −0.1 | 0.85 / 0.95 |
| 15m | UR | IS / OOS | 2153 / 1463 | 93.7 / 95.6 | 94.2 / 94.5 | −0.6 / +1.1 | −0.3 / +1.7 | −1.0 / −0.8 | 0.20 / 0.33 |
| 15m | LR | IS / OOS | 577 / 384 | 56.4 / 67.2 | 61.4 / 64.0 | −5.0 [−9.6, −0.3] / +3.2 | +0.3 / −0.8 | −7.4 [−13.3, −1.1] / −1.1 | 0.017 / 0.77 |
| 15m | BA | IS / OOS | 1576 / 1078 | 96.7 / 96.6 | 96.8 / 96.7 | −0.0 / −0.0 | −0.1 / −0.1 | −0.9 / +0.5 | 0.19 / 0.48 |
| 15m | FB | IS / OOS | 673 / 426 | 63.3 / 55.2 | 60.8 / 60.3 | +2.5 / −5.1 [−11.0, +0.4] | −0.7 / +0.4 | +3.2 / −7.3 [−15.6, +1.1] | 0.31 / 0.085 |
| 15m | AH | IS / OOS | 903 / 651 | 97.8 / 98.3 | 98.3 / 98.2 | −0.5 / +0.1 | −0.3 / −0.4 | −0.3 / −0.2 | 0.64 / 0.80 |
| 15m | ALL | IS / OOS | 7175 / 4946 | 78.9 / 79.5 | 77.1 / 77.4 | +1.8 [+0.6, +3.0] / +2.1 [+0.8, +3.6] | +1.2 / +1.2 | +0.2 / +1.7 [+0.0, +3.5] | 0.77 / 0.063 |
| 5m | WP | IS / OOS | 6866 / 4438 | 68.6 / 69.9 | 67.5 / 67.7 | +1.1 [−0.1, +2.3] / +2.2 [+0.8, +3.6] | +1.8 / +0.3 | −0.7 / +1.8 [−0.3, +3.7] | 0.44 / 0.079 |
| 5m | SR | IS / OOS | 6862 / 4454 | 66.1 / 67.2 | 65.7 / 65.2 | +0.4 / +2.0 [+0.3, +3.7] | +0.6 / +0.4 | −0.4 / +1.9 [−0.3, +4.1] | 0.68 / 0.10 |
| 5m | UR | IS / OOS | 5752 / 3808 | 94.2 / 94.2 | 94.6 / 94.5 | −0.3 / −0.3 | +0.2 / −0.0 | −0.4 / +0.2 | 0.32 / 0.72 |
| 5m | LR | IS / OOS | 1545 / 1052 | 64.1 / 65.0 | 64.9 / 64.3 | −0.7 / +0.7 | −0.3 / +0.1 | −0.1 / +1.7 | 0.98 / 0.41 |
| 5m | BA | IS / OOS | 4207 / 2756 | 96.7 / 96.9 | 96.6 / 96.9 | +0.1 / −0.0 | −0.2 / +0.3 | +0.2 / +0.1 | 0.65 / 0.81 |
| 5m | FB | IS / OOS | 1794 / 1096 | 61.0 / 63.8 | 63.8 / 63.7 | −2.9 [−5.4, −0.1] / +0.1 | −0.3 / −0.5 | −4.1 [−7.6, −0.5] / +1.6 | 0.026 / 0.47 |
| 5m | AH | IS / OOS | 2413 / 1658 | 98.5 / 98.4 | 98.5 / 98.6 | +0.1 / −0.2 | −0.2 / +0.2 | +0.2 / −0.4 | 0.45 / 0.24 |
| 5m | ALL | IS / OOS | 19480 / 12700 | 78.3 / 79.1 | 77.6 / 77.7 | +0.7 [+0.0, +1.4] / +1.5 [+0.6, +2.3] | +0.9 / +0.3 | −0.4 / +1.3 [+0.1, +2.3] | 0.40 / 0.026 |

R10: T4 shows the values after both R10 code fixes.
- The as-of O fix (R10.4 P2) moved 13 displayed numbers by one unit in the last digit (`out/r10/diff_Ofix.txt`).
- The BTC daylight-saving fix (R10.4 P1) adds 9 BTC bars. That changes BTC's bar lists, so its seeded placebo draw and
  its 5-bar sampling phase change. The 1h placebo columns therefore moved by up to 1.6 pp, e.g. 1h SR OOS Δ −2.7
  (p 0.044) → −2.2 (p 0.10) and FB IS +1.1 → −0.4 (`out/r10/diff_dst.txt`). This is placebo-draw noise, quantified in
  R10.3; the real-event columns moved by ≤ 0.1 pp.
- No A.8 decision changed. 15m and 5m are bit-identical.

- **The raw rates are pure geometry.**
  - A reclaim (WP/SR/LR/FB) has P(CONT) of 47-71%: the race restarts from inside the level.
  - An acceptance (UR/BA/AH) has P(CONT) of 91-99%: price is already at or past U.
  - g reproduces each of these rates to within a few pp. This is the same reading as E3 H2 ("the reversal is the
    geometry of where the decision bar closes").
- **Placebo contrast (A.8 rule).**
  - No subtype has |Δ| ≥ 2 pp with family-Holm p < 0.05 OOS and the same sign IS on any TF. **Verdict: every subtype is
    a label, not a signal.**
  - The nominal p < 0.05 cells change sign or vanish between IS and OOS:
    - 15m WP OOS +4.6 (IS +0.2);
    - 15m LR IS −7.4 (OOS −1.1);
    - 5m FB IS −4.1 (OOS +1.6);
    - 1h AH IS +0.7 (OOS −0.6).
    - R10 note on 15m WP: its IS value is ≈ 0 but has the same sign, so it meets every A.8 condition except Holm (family
      Holm 0.084). Under an i.i.d. calendar-week bootstrap, or with placebos clustered on their own date, Holm is
      0.062-0.063. It still fails, but it is a near miss. R10.3 adds the placebo-draw spread: over 10 alternative
      draws Δ is +2.3 to +4.0 (mean +3.4) and the best Holm 0.193, so part of the +4.6 is a favourable draw.
    - Before the BTC daylight-saving fix, 1h SR OOS (−2.7, p 0.044) was also a nominal cell. With the corrected data
      and its re-drawn placebos it is −2.2 (p 0.10).
- **WP vs SR (the behavioural test of p).** The difference in excess is +0.5 [−1.1, +2.1] / +1.4 [−0.5, +3.4] (1h IS /
  OOS), +1.6 / +2.0 (15m), and +0.7 / +0.2 (5m). All p ≥ 0.15 (smallest 0.156, 1h OOS; R10 corrected "≥ 0.16").
**p is a cosmetic boundary**: wick probes and sweeps
  with reclaim behave alike.
- **A small continuation lean exists, but it is not a level property.**
  - The excess vs geometry of all sweeps from ts is positive (1h +0.3 / +0.3, 15m +1.8 / +2.1, 5m +0.7 / +1.5). This
    matches `ict_liq` B7 (+1.1 ± 0.5 pp at 1h).
  - Placebo prices show the same lean (+0.0 to +1.2). It is a short-horizon path property, not a level effect.
- **X sensitivity (T4b, OOS Δ for X = 0.5 / 1 / 2).** No subtype has a consistent Δ across the three X. The largest,
  15m WP (+3.3 / +4.6 / +1.1), fails IS.
- **Per dataset (T4c).** The sign of the OOS excess vs geometry splits within every cell (e.g., WP 2/7 positive at 1h,
  5/8 at 5m). No subtype is consistent across instruments.

### B.3 Calibrated thresholds (A.4 1-4)

**T3 · Point estimates, CIs and A.8 flags.** "Stable" means the OOS point estimate lies inside the IS 95% CI.
"Universal" means the three per-TF IS CIs share a common value (operational definition, Part C).

| Estimand | 1h IS [CI] | 1h OOS | 15m IS [CI] | 15m OOS | 5m IS [CI] | 5m OOS | Stable | Universal |
|---|---|---|---|---|---|---|---|---|
| N = q80 of first-close-inside + 1 | 3 [3, 3] | 3 | 3 [3, 4] | 3 | 3 [3, 4] | 3 | yes, all | **yes: 3** |
| p = median max penetration of reclaims within N (ATR) | 0.319 [0.311, 0.328] | 0.331 | 0.333 [0.319, 0.349] | 0.335 | 0.343 [0.335, 0.351] | 0.344 | **no at 1h** (0.331 > 0.328), yes at 15m and 5m | **no** (per TF) |
| p50x = pen0 where P(same-bar close inside) = 0.5 (isotonic) | 0.440 [0.372, 0.479] | 0.414 | 0.414 [0.324, 0.449] | 0.383 | 0.375 [0.354, 0.393] | 0.373 | yes, all | **yes: 0.372-0.393** |
| K = argmax over k ∈ 1..6 of Youden J ("c0 ≥ k" vs close[ts+20] beyond) | 6 [6, 6] | 6 | 6 [6, 6] | 6 | 6 [6, 6] | 6 | yes | at the grid edge: **not identified** |
| M = q80 of failure time after acceptance + 1 | 15 [14, 16] | 15 | 14 [13, 15] | 13 | 13 [13, 14] | 13 | yes, all | **yes: 14** |

**T5b · Hazards, real − placebo.** h0 is the reclaim hazard at k = 0 (same-bar close back inside). The failure
hazard is at j = 1 after acceptance with K = 6. Matched real events are used for h0. For the failure columns, `est_M`
used all real events; see C11 for the matched-only correction.

| TF | split | h0 real | h0 placebo | h0 excess [CI] | fail j = 1 real | placebo | excess [CI] | P(fail ≤ 20 \| accepted) all real / placebo |
|---|---|---|---|---|---|---|---|---|
| 1h | IS | 50.7 | 50.2 | +0.5 [−0.8, +1.7] | 6.2 | 4.4 | +1.8 [+0.7, +2.8] | 43.0 / 37.8 |
| 1h | OOS | 51.1 | 49.4 | +1.7 [+0.2, +3.3] | 5.9 | 4.8 | +1.0 [−0.1, +2.3] | 44.9 / 39.1 |
| 15m | IS | 50.1 | 47.8 | +2.2 [+0.6, +3.8] | 7.2 | 5.7 | +1.6 [−0.1, +3.1] | 49.6 / 44.1 |
| 15m | OOS | 48.8 | 47.6 | +1.1 [−1.1, +3.4] | 6.5 | 8.9 | −2.4 [−4.7, −0.2] | 46.8 / 46.0 |
| 5m | IS | 49.0 | 45.9 | +3.1 [+2.2, +4.0] | 6.9 | 6.6 | +0.2 [−0.7, +1.2] | 50.6 / 48.1 |
| 5m | OOS | 48.6 | 47.4 | +1.2 [−0.4, +2.7] | 7.3 | 7.4 | −0.1 [−1.3, +1.1] | 47.5 / 46.8 |

**T3b · Acceptance rules, Youden J (IS, pooled).** The pre-registered target is close[ts+20] beyond. The EXPLORATORY
aligned target is 20 bars after each rule's decision bar (C5).

| TF | Rule | J pre-registered [CI] | J matched − placebo [CI] | J aligned [CI] | aligned matched − placebo [CI] |
|---|---|---|---|---|---|
| 1h | c0>=1 | 0.173 [0.158, 0.188] | -0.002 [-0.029, +0.027] | 0.173 [0.158, 0.188] | -0.002 [-0.029, +0.027] |
| 1h | c0>=2 | 0.218 [0.203, 0.234] | -0.010 [-0.040, +0.019] | 0.204 [0.189, 0.219] | -0.008 [-0.036, +0.019] |
| 1h | c0>=3 | 0.232 [0.217, 0.247] | -0.012 [-0.039, +0.016] | 0.210 [0.194, 0.226] | -0.016 [-0.043, +0.012] |
| 1h | c0>=4 | 0.235 [0.220, 0.250] | -0.010 [-0.036, +0.016] | 0.211 [0.197, 0.226] | -0.017 [-0.043, +0.008] |
| 1h | c0>=5 | 0.244 [0.230, 0.259] | -0.007 [-0.031, +0.019] | 0.214 [0.199, 0.229] | -0.003 [-0.030, +0.022] |
| 1h | c0>=6 | 0.249 [0.235, 0.263] | -0.006 [-0.029, +0.017] | 0.213 [0.198, 0.227] | -0.008 [-0.033, +0.016] |
| 1h | BA2 | 0.169 [0.155, 0.183] | -0.003 [-0.026, +0.020] | 0.163 [0.150, 0.177] | -0.000 [-0.024, +0.023] |
| 1h | dist0.10 | 0.252 [0.237, 0.267] | -0.005 [-0.031, +0.021] | 0.238 [0.222, 0.253] | -0.006 [-0.034, +0.020] |
| 1h | dist0.25 | 0.273 [0.258, 0.288] | -0.015 [-0.044, +0.012] | 0.250 [0.234, 0.265] | -0.018 [-0.045, +0.008] |
| 1h | dist0.50 | 0.269 [0.253, 0.286] | -0.034 [-0.061, -0.006] | 0.243 [0.226, 0.259] | -0.039 [-0.065, -0.012] |
| 15m | c0>=1 | 0.130 [0.101, 0.158] | +0.008 [-0.030, +0.046] | 0.130 [0.101, 0.158] | +0.008 [-0.030, +0.046] |
| 15m | c0>=2 | 0.164 [0.138, 0.191] | -0.006 [-0.042, +0.031] | 0.155 [0.127, 0.184] | -0.002 [-0.037, +0.033] |
| 15m | c0>=3 | 0.181 [0.157, 0.208] | -0.010 [-0.042, +0.024] | 0.175 [0.151, 0.202] | +0.001 [-0.029, +0.036] |
| 15m | c0>=4 | 0.192 [0.167, 0.219] | -0.004 [-0.034, +0.030] | 0.178 [0.153, 0.208] | +0.000 [-0.034, +0.037] |
| 15m | c0>=5 | 0.207 [0.184, 0.232] | +0.003 [-0.027, +0.035] | 0.190 [0.167, 0.218] | -0.001 [-0.031, +0.035] |
| 15m | c0>=6 | 0.214 [0.192, 0.239] | +0.004 [-0.024, +0.037] | 0.195 [0.168, 0.225] | +0.006 [-0.026, +0.043] |
| 15m | BA2 | 0.127 [0.104, 0.150] | +0.003 [-0.026, +0.035] | 0.126 [0.104, 0.151] | +0.012 [-0.018, +0.041] |
| 15m | dist0.10 | 0.204 [0.176, 0.229] | +0.023 [-0.009, +0.058] | 0.201 [0.176, 0.229] | +0.035 [+0.002, +0.068] |
| 15m | dist0.25 | 0.212 [0.185, 0.239] | +0.011 [-0.022, +0.047] | 0.213 [0.185, 0.241] | +0.026 [-0.011, +0.061] |
| 15m | dist0.50 | 0.209 [0.182, 0.236] | +0.012 [-0.022, +0.049] | 0.213 [0.186, 0.242] | +0.029 [-0.008, +0.064] |
| 5m | c0>=1 | 0.114 [0.099, 0.130] | -0.004 [-0.024, +0.017] | 0.114 [0.099, 0.130] | -0.004 [-0.024, +0.017] |
| 5m | c0>=2 | 0.148 [0.133, 0.164] | -0.021 [-0.042, +0.003] | 0.151 [0.135, 0.167] | -0.012 [-0.032, +0.011] |
| 5m | c0>=3 | 0.164 [0.151, 0.179] | -0.020 [-0.041, +0.001] | 0.161 [0.147, 0.176] | -0.008 [-0.027, +0.012] |
| 5m | c0>=4 | 0.173 [0.160, 0.186] | -0.024 [-0.042, -0.005] | 0.164 [0.151, 0.178] | -0.010 [-0.029, +0.009] |
| 5m | c0>=5 | 0.180 [0.167, 0.195] | -0.024 [-0.042, -0.006] | 0.173 [0.159, 0.188] | -0.011 [-0.029, +0.008] |
| 5m | c0>=6 | 0.188 [0.174, 0.201] | -0.023 [-0.042, -0.005] | 0.168 [0.154, 0.183] | -0.014 [-0.032, +0.005] |
| 5m | BA2 | 0.118 [0.104, 0.132] | -0.014 [-0.033, +0.006] | 0.118 [0.103, 0.131] | -0.005 [-0.023, +0.013] |
| 5m | dist0.10 | 0.183 [0.167, 0.197] | +0.002 [-0.019, +0.022] | 0.172 [0.158, 0.187] | +0.008 [-0.013, +0.029] |
| 5m | dist0.25 | 0.198 [0.183, 0.214] | -0.001 [-0.022, +0.020] | 0.187 [0.172, 0.204] | +0.003 [-0.019, +0.025] |
| 5m | dist0.50 | 0.212 [0.196, 0.229] | +0.008 [-0.014, +0.030] | 0.199 [0.182, 0.217] | +0.007 [-0.014, +0.031] |

Supporting distributions (IS, pooled):
- **Reclaims.** The cumulative share of reclaims-within-20 completed by k = 0, 1, 2, 3 is:
  - 1h: 59.8, 76.3, 83.2, 86.8%;
  - 15m: 56.8, 73.4, 80.1, 84.7%;
  - 5m: 55.8, 72.7, 80.2, 84.4%.
  - 85.9 / 87.4 / 87.9% of non-gap sweeps close back inside within 20 bars.
  - The 15m and 5m CDFs cross 80% exactly at k = 2, hence their N CIs of [3, 4].
- **Penetration (ATR, IS).** q25 / q50 / q80 / q90 of the first-bar penetration:
  - all sweeps: 0.17 / 0.41 / 1.08 / 1.81 (1h), 0.19 / 0.42 / 1.05 / 1.65 (15m), 0.20 / 0.43 / 0.97 / 1.48 (5m);
  - same-bar rejects: 0.09 / 0.22 / 0.54 / 0.84 (1h), 0.10 / 0.22 / 0.52 / 0.82 (15m), 0.11 / 0.23 / 0.50 / 0.75 (5m).
  - This replicates `ict_liq` B10 (REJECT q50 0.23-0.28, q80 0.51-0.64) and supports the engine's 0.20-ATR zone as
    about the median reject depth.
- **Reclaim hazard, real vs placebo (T5b).** The only excess is at k = 0 (same-bar close back inside):
  - 1h: +0.5 [−0.8, +1.7] IS, +1.7 [+0.2, +3.3] OOS;
  - 15m: +2.2 [+0.6, +3.8] IS, +1.1 [−1.1, +3.4] OOS;
  - 5m: +3.1 [+2.2, +4.0] IS, +1.2 [−0.4, +2.7] OOS.
  - From k = 1 the hazards match the placebo within ±2.5 pp (IS and OOS).
  - So real levels are rejected on the sweep bar slightly more often than random prices with the same first-bar
    penetration (6 of 6 cells positive, 3 significant). After that, levels behave like random prices.
- **Acceptance (T3b).**
  - The pre-registered J rises with k on every TF: 1h 0.173 → 0.218 → 0.232 → 0.235 → 0.244 → 0.249 for k = 1..6; 15m
    0.130 → 0.214; 5m 0.114 → 0.188.
  - The target close[ts+20] overlaps the rule window: c0 ≥ 6 has already seen 6 of the 20 bars. Larger k therefore uses
    up part of the horizon mechanically, and the argmax sits on the grid edge. **K is not identified by this estimand.**
  - The level-specific part is nil. The matched-real J minus the placebo J is −0.029 to +0.023 for every rule, TF and
    split;
    the 5m k ≥ 4 cells are nominally −0.02 (p ≈ 0.02) IS and +0.00 OOS.
  - Among the compared rules, the distance rules (some close at k ≤ 2 at least a·ATR beyond) match or beat the best
    count rule while deciding by bar +2: 1h dist0.25 J 0.273 vs c0≥6 0.249; 15m 0.212 vs 0.214; 5m dist0.50 0.212 vs
    0.188.
  - EXPLORATORY (Part C · C5): with the target re-aligned to 20 bars after each rule's own decision bar, J is flat from
    k = 3:
    - 1h 0.204 / 0.210 / 0.212 / 0.214 / 0.213 for k = 2..6;
    - 15m 0.155 → 0.195;
    - 5m 0.151 → 0.173 (max at k = 5).
    - The bootstrap argmax is k = 5-6 in 64-98% of replicates and k = 3-4 in up to 36% (1h OOS). The J differences
      behind it are below 0.02, which is why C9 uses a plateau rule instead of the argmax.
    - dist0.25 is still the best or tied: 1h 0.251, 15m 0.213, 5m 0.187.
- **Failure after acceptance (K = 6, T5b).**
  - As pre-registered (`est_M`), P(close back inside within 20 bars) is 43.0 / 49.6 / 50.6% IS for all real accepted
    events vs 37.8 / 44.1 / 48.1% for placebos. The hazard at j = 1 is 6-7% per bar, with excess +1.8 [+0.7, +2.8]
    (1h IS), +1.0 (1h OOS), +1.6 / −2.4 (15m) and +0.2 / −0.1 (5m).
  - **Correction (C11): that contrast compared unmatched populations.** Placebos exist only for matched real events.
    - On matched events only, the 1h gap shrinks to 39.3 vs 37.8% (IS) and 40.6 vs 39.1% (OOS).
    - The j = 1 excess becomes +0.7 [−0.6, +1.9] (IS) and +0.1 [−1.2, +1.6] (OOS); 15m is +1.9 / −2.5 and 5m
      +0.2 / −0.4, all CIs including 0.
  - With K = 3 and the placebo re-weighted to the same distance beyond at acceptance (C10), the real-minus-placebo
    failure rate is +0.4 / +1.4 (1h), +2.0 / −2.1 (15m) and +1.4 / +0.5 pp (5m, IS / OOS), all CIs including 0.
    **Failed breakouts are not more frequent at real levels.**
  - After j = 1 the hazard declines slowly, from 5-7% to 2-3% per bar by j = 10. M (q80 = 14 / 13 / 12) mostly
    reflects the 20-bar truncation of a near-geometric failure-time distribution.
- **Per-dataset IS calibration (N, p, K, M):**
  - 1h: N = 3 everywhere; p 0.28-0.34; K 5-6; M 15-17.
  - 15m: N 3-4; p 0.31-0.43; K 2 (YM, CL) or 6; M 11-15.
  - 5m: N 3-4; p 0.32-0.45 (6B deepest); K 4-6; M 12-15.

### B.4 Unconfirmed sweep: the live intrabar state (`unc.py`)

The data are the 1-minute paths inside the chart bar that first trades through the level. They cover CME 1h only for Jan
20 - Apr 15 2026 (all of NQL), and 15m/5m in full (BTC has no 1-minute data). Real events: 7,673 / 12,348 / 32,784.

**T6** (P = share of breaches that end with a close back inside on the same bar)

| TF | population | n | P(close back inside) | breach in 1st / 2nd / 3rd third of the bar | breach-minute penetration < 0.1 / 0.1-0.25 / 0.25-0.5 / 0.5-1 / ≥ 1 ATR |
|---|---|---|---|---|---|
| 1h | real (all) | 7673 | 50.6 | 51.6 / 50.4 / 49.3 | 53.8 / 47.5 / 43.0 / 43.8 / 35.6 |
| 1h | real (matched) vs placebo | 2687 / 6959 | 51.1 vs 50.4 | 52.6 / 50.2 / 50.6 vs 50.7 / 50.4 / 49.9 | 56.6 / 49.3 / 38.4 / 35.5 / 24.2 vs 54.4 / 45.6 / 44.0 / 40.0 / 31.2 |
| 15m | real (all) | 12348 | 49.5 | 50.2 / 49.3 / 48.6 | 59.5 / 50.5 / 41.3 / 35.1 / 33.4 |
| 15m | real (matched) vs placebo | 7536 / 20783 | 49.6 vs 47.8 | 49.8 / 49.4 / 49.5 vs 48.0 / 46.9 / 48.4 | 60.4 / 50.9 / 42.1 / 32.3 / 33.8 vs 54.9 / 47.6 / 41.1 / 32.3 / 36.5 |
| 5m | real (all) | 32784 | 49.1 | 49.4 / 49.4 / 47.3 | 69.7 / 56.6 / 42.2 / 30.4 / 26.2 |
| 5m | real (matched) vs placebo | 22076 / 63141 | 48.8 vs 46.5 | 49.1 / 49.2 / 47.2 vs 46.3 / 47.0 / 46.0 | 69.9 / 57.1 / 42.5 / 30.1 / 25.1 vs 58.9 / 53.0 / 40.9 / 30.0 / 25.0 |

- **R10: CIs for T6.** 31-42% of real events share their sweep bar with another pool, so their outcomes are identical,
  and i.i.d. Wilson CIs are too narrow. `unc.py` now also writes day-block bootstrap CIs (`ci_block` in
  `out/unc_<tf>.json`, same scheme as B.2). Real (all), 1h / 15m / 5m:
  - P(close back inside): 50.6 [49.2, 52.1] / 49.5 [48.4, 50.6] / 49.1 [48.3, 49.7];
  - breach-minute penetration < 0.1 ATR: 53.8 [52.2, 55.5] / 59.5 [58.0, 61.0] / 69.7 [68.6, 70.9];
  - breach-minute penetration ≥ 1 ATR: 35.6 [26.6, 44.5] / 33.4 [26.5, 40.9] / 26.2 [23.4, 29.0];
  - breach in the last third: 49.3 [46.8, 51.9] / 48.6 [46.8, 50.5] / 47.3 [45.9, 48.7].

  The block CIs are up to 1.9× as wide as Wilson (15m, ≥ 1 ATR). No point estimate and no conclusion changes.
- **An unconfirmed sweep is a coin flip whose odds do not improve as the bar ages.** IS vs OOS by third: 1h 48.5 / 51.2
  / 49.5 vs 53.6 / 49.7 / 49.2; 5m 49.0 / 49.5 / 47.9 vs 49.9 / 49.1 / 46.8.
- The only live predictor is how far the breach has gone. In the breach minute, the median first-bar penetration is 4×
  the breach-minute penetration at 1h, so most of the penetration comes later in the bar.
- The level effect is small. Real levels close back inside +0.7 / +1.8 / +2.3 pp more often than matched placebos,
  consistent with the k = 0 hazard excess in B.3.
- The penetration bins are not matched between real and placebo events. Compare the gradients only.

### B.5 Approaching band (A.4-5)

The sample is live levels every 5 bars at 0-6 ATR (ATR at the decision close). Reach means a strict trade-through within
H bars; the curves are isotonic fits. S is the distance-matched random-level curve from all bars of the same split.
(R10: S pools up and down excursions, whereas Part A pre-registered a side-specific S. The side-specific S moves no
edge by more than 0.35 pp; see C14.)

**T7 · d50 and d80 (ATR), IS [CI] and OOS**

| TF | H | d50 level IS [CI] | d50 OOS | d50 random (S) IS / OOS | d80 level IS [CI] | d80 OOS | d80 S IS / OOS |
|---|---|---|---|---|---|---|---|
| 1h | 3 | 0.598 [0.570, 0.624] | 0.617 | 0.629 / 0.623 | 0.156 [0.108, 0.187] | 0.204 | 0.229 / 0.224 |
| 1h | 5 | 0.776 [0.738, 0.807] | 0.837 | 0.827 / 0.833 | 0.233 [0.208, 0.276] | 0.321 | 0.307 / 0.301 |
| 1h | 10 | 1.212 [1.172, 1.262] | 1.286 | 1.217 / 1.265 | 0.448 [0.399, 0.483] | 0.443 | 0.463 / 0.457 |
| 1h | 20 | 1.806 [1.708, 1.954] | 2.027 | 1.817 / 1.969 | 0.702 [0.647, 0.759] | 0.717 | 0.695 / 0.721 |
| 15m | 3 | 0.591 [0.561, 0.615] | 0.554 | 0.630 / 0.640 | 0.198 [0.128, 0.265] | 0.187 | 0.214 / 0.224 |
| 15m | 5 | 0.779 [0.659, 0.835] | 0.789 | 0.826 / 0.837 | 0.271 [0.217, 0.362] | 0.271 | 0.288 / 0.300 |
| 15m | 10 | 1.178 [1.022, 1.255] | 1.206 | 1.199 / 1.211 | 0.409 [0.337, 0.551] | 0.466 | 0.416 / 0.437 |
| 15m | 20 | 1.715 [1.657, 1.837] | 1.864 | 1.796 / 1.779 | 0.595 [0.546, 0.642] | 0.675 | 0.612 / 0.638 |
| 5m | 3 | 0.640 [0.600, 0.682] | 0.644 | 0.676 / 0.673 | 0.197 [0.156, 0.229] | 0.283 | 0.233 / 0.240 |
| 5m | 5 | 0.876 [0.820, 0.907] | 0.824 | 0.886 / 0.884 | 0.259 [0.224, 0.295] | 0.338 | 0.314 / 0.321 |
| 5m | 10 | 1.283 [1.180, 1.354] | 1.226 | 1.276 / 1.269 | 0.412 [0.334, 0.469] | 0.462 | 0.459 / 0.469 |
| 5m | 20 | 1.822 [1.776, 1.882] | 1.875 | 1.831 / 1.828 | 0.622 [0.535, 0.729] | 0.647 | 0.661 / 0.681 |

Scaling d50 = c·H^β, with β [CI]:

| TF | level, IS | level, OOS | random S, IS | random S, OOS |
|---|---|---|---|---|
| 1h | c 0.308, β 0.591 [0.561, 0.628] | β 0.627 [0.582, 0.670] | β 0.559 [0.554, 0.566] | β 0.607 |
| 15m | c 0.317, β 0.565 [0.532, 0.620] | β 0.636 [0.539, 0.686] | β 0.551 | β 0.539 |
| 5m | c 0.356, β 0.550 [0.516, 0.583] | β 0.566 [0.526, 0.599] | β 0.525 | β 0.526 |

- **There is no "steep climb" threshold.**
  - The reach curve declines smoothly from about 0.93-0.95 at d ≈ 0 by about 3-5 pp per 0.1 ATR through d50. The IS
    H = 10 curve at 1h, level vs S: 0.85 / 0.89 at 0.25 ATR, 0.72 / 0.72 at 0.65, 0.55 / 0.56 at 1.05, 0.45 / 0.43 at
    1.45, 0.28 / 0.29 at 2.05.
  - "Approaching" is therefore a probability statement (P_reach(H) ≥ ½ or ≥ 0.8), not a fixed ATR distance.
- **The values are close across TFs and track the random-level curve.**
  - Under the operational universality rule (C4), 6 of the 8 d50(H) / d80(H) and β have a common IS CI across 1h,
    15m and 5m (`flags.txt`). d50(H = 5) and d80(H = 20) do not.
  - R10, 12-04 correction: the text said "every d50(H) and d80(H)".
  - These flags are themselves noisy (`out/r10/knife.txt`, `out/r10/phase.txt`).
    - d50(H = 5) fails in all 30 bootstrap seeds, but passes in 3 of 5 sampling phases.
    - d80(H = 20) passes in 7 / 30 seeds.
    - d50(H = 10) and d80(H = 3 or 10) fail in 1-3 of the 5 phases.
    - β is universal in every phase.
  - Several OOS values sit outside the IS CI (e.g., 1h d50 at H = 5 and H = 20). The random-level S shifts by a similar
    amount (1h d50_S at H = 20: 1.817 → 1.969), so the drift is a market-wide volatility-scaling change, not a level
    effect.
  - Operationally, read the band off the live first-passage surface (E4) rather than freezing constants.
- **The √H law is rejected.** The β CIs exclude 0.5 on every TF for levels and for S. Reach distances in ATR units grow
  about as H^0.55-0.6, consistent with volatility clustering and lagging ATR14.
- **Level vs random.**
  - The reach edge (level − S) is −2.0 to +1.2 pp for 1-6 ATR at every H, TF and split. Levels within 1 ATR are reached less at
    H ≤ 5: 1h 0-0.5 ATR −5.8 [−7.4, −4.1] at H = 3 IS, −3.2 OOS; 5m −2.8 IS, +0.3 OOS. Reach is consistently lower
    only at 0.5-1 ATR on 15m (−3.5 / −3.0).
  - This is the wicks-stop-short effect (`orderflow_micro` T2: −4.2 pp). A live level is also untouched by
    construction, so the current bar's high is ≤ P. The unconditional S does not impose that constraint (Part G).
  - Neither effect justifies a level-specific reach model, which is consistent with `ict_liq` B1 and E3.

### B.6 Expiry (A.4-6)

**(a) Reach edge by age.** Hit within 20 bars minus S(d), for pools 0.25-4 ATR, by age since availability.
(R10: the pre-registered side-specific S gives the same edges within 0.3 pp. It flips one knife-edge decision, 1h
5-9 days, listed below; C14. Corrected 12-04: was "the same decisions".)

| TF | age (trading days) | IS edge vs S [CI] | IS vs hour-matched S (EXPLORATORY) | OOS edge vs S [CI] | OOS vs hour-matched |
|---|---|---|---|---|---|
| 1h | 0 | −1.6 [−2.5, −0.8] | −1.5 [−2.4, −0.6] | −0.6 [−1.8, +0.6] | −0.2 [−1.4, +0.9] |
| 1h | 1 | −0.8 [−2.1, +0.4] | −1.1 | +1.0 [−0.4, +2.4] | +0.4 |
| 1h | 2 | +0.3 | +0.3 | +3.2 [+0.4, +6.1] | +3.0 |
| 1h | 3-4 | +0.5 | +0.7 | −2.2 [−5.9, +1.2] | −1.7 |
| 1h | 5-9 | −2.7 [−5.2, +0.04] | −2.4 [−4.9, +0.3] | −5.7 [−9.4, −2.2] | −5.3 [−8.9, −1.9] |
| 1h | ≥ 10 | +1.8 | +2.3 | −3.4 [−6.8, +0.5] | −2.7 |
| 15m | 0 | +4.0 [+2.6, +5.3] | −0.2 [−1.5, +1.1] | +3.5 [+2.0, +5.1] | +0.3 [−1.1, +1.7] |
| 15m | 1 | **−5.6 [−7.5, −3.5]** | +0.4 [−1.4, +2.5] | **−3.5 [−6.2, −0.6]** | +1.6 [−1.1, +4.8] |
| 15m | 2 | −6.3 [−10.3, −1.8] | −1.1 | −0.8 [−6.4, +4.7] | +3.4 |
| 15m | 3-4 | −10.5 [−15.6, −5.1] | −4.9 [−9.5, +0.6] | −3.5 | +1.5 |
| 15m | 5-9 | −12.5 [−16.7, −7.6] | −5.8 [−9.7, −1.2] | −3.1 | −0.2 |
| 15m | ≥ 10 | −7.0 [−12.8, −0.9] | −1.2 | −2.5 | +2.3 |
| 5m | 0 | +0.6 [−0.0, +1.2] | −0.2 | +0.4 | −0.2 |
| 5m | 1 | −2.7 [−4.4, −1.0] | +1.1 [−0.7, +2.9] | −2.2 [−4.3, +0.2] | +1.4 |
| 5m | 2 | −2.9 | −0.6 | −1.4 | +1.7 |
| 5m | 3-4 | −5.8 [−10.7, −0.8] | −2.7 | −1.6 | −0.2 |
| 5m | 5-9 | −3.5 | −1.7 | +3.0 | +3.8 |

- Pre-registered rule: expiry age = the first bucket with edge ≤ −2 pp and its CI below 0 in both IS and OOS.
  - **1h: none with the pooled S; 5-9 days with the pre-registered side-specific S. This is a knife edge.**
    - Pooled S: IS −2.7 [−5.2, +0.04], OOS −5.7 [−9.4, −2.2].
    - Side-specific S: IS −2.7 [−5.2, −0.00], OOS −5.6 [−9.2, −2.0] (`out/r10/sideS.txt`).
    - The IS upper bound sits on 0. Over 30 bootstrap seeds the rule returns 5-9 in 20 / 30 (side-specific S) and
      14 / 30 (pooled S) (`out/r10/knife.txt`). It returns 5-9 in 2 of the 5 sampling phases (`out/r10/phase.txt`).
    - The bucket fails the side × hour control (IS −2.5 [−5.0, +0.3]; C14). It fails a "from that bucket on" reading
      of A.4-6, because ≥ 10 days IS is +1.8. Its family-Holm p is 0.24 IS.
    - (R10, 12-04: the previous text "5-9 days: OOS −5.9 but IS −2.3 [−4.9, +0.4]" predates the BTC daylight-saving
      fix.)
  - **15m: age 1 trading day** (−5.6 / −3.5). It does not hold "from" that bucket on: the OOS buckets ≥ 2 days are not
    significant.
  - **5m: none**. R10, 12-04: this is also a knife edge.
    - Age 1 day is IS −2.7 [−4.4, −1.0] and OOS −2.2 [−4.3, +0.2].
    - The rule returns 1 day in 14 / 30 bootstrap seeds (pooled S), 7 / 30 (side-specific S) and in 1 of 5 sampling
      phases.
    - Like 15m age 1, it vanishes with the hour-matched baseline (+1.1 / +1.4).
- On the bar axis (8 buckets, 0-9 … 1000-2000 bars) no bucket meets the rule on any TF. The closest are 1h 100-249 bars
  (−2.2 IS, −4.2 OOS) and 15m 250-499 bars (−10.9 IS, −1.0 OOS).
- **EXPLORATORY (C8).** S(d) ignores clock time, but age buckets have characteristic clock-time compositions: a level of
  age 0 is sampled later on its own creation day, in the active hours.
  - Matching the baseline on the ET hour of the sample bar **removes the 15m pattern entirely** (age 0: +4.0 → −0.2;
    age 1: −5.6 → +0.4). The 5m age 1 day goes from −2.7 to +1.1.
  - It barely changes 1h, where 20 bars span most of a day.
  - With the hour-matched baseline, no bucket on any TF meets the both-splits rule.
- The per-dataset heterogeneity check (`expiry_hetero.py`) shows the same thing. The 15m age-0 effect is present in
  NQL, ES, NQ, YM and RTY (+3.8 to +6.2 IS) but not CL (−0.6), as expected for a session-clock effect.
- After the source-label fix (C3d), the by-source split at age 0 (hour-matched) is within ±3 pp on every TF, e.g.
  1h session −1.7 / −0.4 (IS / OOS), PD/PW −0.9 / −2.4, swing −0.9 / +1.2.
  - The exceptions are the tiny PD/PW age-0 cells on 15m and 5m (n = 41-119): +5 to +9 pp with CIs spanning 0.
- **Conclusion (a): no data-supported age or session count after which a level stops behaving differently from a random
  level.** There are two knife-edge exceptions (R10, 12-04):
  - the 1h 5-9 day bucket under the pre-registered S. It is not monotone (≥ 10 days IS +1.8) and is not robust to the
    bootstrap seed, the sampling phase or the hour control;
  - the 5m 1 day bucket, which passes in some bootstrap seeds and is removed by the hour control.
  On the reach dimension a level is never robustly different from a random price at the same distance and clock time.

**(b) Reaction by age.** Real minus placebo, same-bar close back inside, by age in trading days (T8b).

| TF | age 0 IS / OOS | age 1 IS / OOS | age 2 IS / OOS | ≥ 3 days |
|---|---|---|---|---|
| 1h | +2.6 [+0.4, +5.1] (p 0.025) / −0.5 (p 0.73) | +0.0 / +2.4 (p 0.048) | −0.0 / +3.4 (p 0.082) | −0.8 … +3.5, all p ≥ 0.15 |
| 15m | **+2.9 [+1.0, +4.8] (p 0.003)** / +1.6 (p 0.26) | +2.4 (p 0.13) / +2.5 (p 0.16) | +2.0 / −8.5 (p 0.038) | −5.2 … +0.2, all p ≥ 0.18 |
| 5m | **+3.3 [+2.3, +4.2] (p < 0.001)** / +1.7 [−0.0, +3.3] (p 0.054) | **+2.9 [+0.5, +5.2] (p 0.017)** / −1.7 (p 0.27) | −1.3 / +0.7 | −1.0 … +2.6, all p ≥ 0.60 |

Pre-registered rule: expiry age (reaction) = the first bucket where a level effect that is significant in the youngest
bucket stops being significant.
- 1h: there is no effect in the youngest bucket, so it falls back to (a).
- 15m: 1 trading day, IS only.
- 5m: 2 trading days IS; OOS the youngest bucket is not significant (p 0.054), so it falls back to (a).
  - R10, 12-04: both halves are draw-dependent.
  - Over 10 alternative placebo draws (`out/r10/seeds.txt`), 5m age 0 OOS is p < 0.05 in 6 of 10 (mean +1.8 pp).
  - 5m age 1 IS is p < 0.05 in only 3 of 10, which gives 1 day IS in most draws.
  - The reaction-expiry age on 5m is therefore 1-2 trading days, with partial OOS support.
- Reclaim within N shows the same pattern, weaker: 5m IS age 0 is +2.2 [+1.3, +3.1].
- **Conclusion (b).** Real levels of 0-1 trading days old are closed back inside on the sweep bar about 2-3 pp more often
  than random prices (5m and 15m IS; OOS the same sign but not significant). The effect is gone by 2 days. B.2 shows
  that this reaction carries no directional consequence.

### B.7 Double counting and DOL v2 `liqEvt` (A.5)

Every level hit on a bar is counted after the 0.10-ATR merge, gap-throughs included, as the engine counts them.
`liqEvt` is replayed exactly as in `baseline_v2.pine` lines 1535 and 1580-1582. That code is unchanged in the overhauled
`indicators/dol_engine.pine` (lines 1663 and 1708-1710):
- decay 0.5^(1/24) per bar;
- per hit pool, newest first: HOLD (close beyond P + 0.20·ATR at creation) → +side, REJECT (close back inside) →
  −side, else 0;
- `liqEvt = clamp(liqEvt + evt × tier, −1, 1)` sequentially.

The de-duplicated variant adds one event per side per bar (the largest |evt × tier|; ICT-9).

**T9**

| TF | raid bars | ≥ 2 pools | ≥ 3 pools | same side ≥ 2 | of multi-hits, all within 0.25 ATR | over-count raw Σ\|Δ\| | over-count realised | bars where sum ≠ dedup | \|ΔD\| q99 sum / dedup | single-bar sign flips of `liqEvt` sum / dedup |
|---|---|---|---|---|---|---|---|---|---|---|
| 1h | 28513 | 23.9% | 7.4% | 22.6% | 21.4% | 1.151 | 1.050 | 23.4% | 0.450 / 0.276 | 24.6% / 24.6% |
| 15m | 9869 | 19.5% | 4.9% | 19.2% | 24.6% | 1.104 | 1.031 | 19.5% | 0.384 / 0.272 | 25.6% / 26.3% |
| 5m | 27071 | 16.6% | 3.7% | 16.5% | 25.2% | 1.096 | 1.049 | 14.2% | 0.308 / 0.240 | 24.7% / 24.8% |

- Multi-pool raids are common: one in four 1h raid bars and one in six 5m raid bars. They are almost always on one side;
  both sides on one bar is 0.2-2%.
- Three quarters of the co-swept pools are more than 0.25 ATR apart, so they are distinct levels, not near-duplicates
  the merge missed.
- **The over-count is real but bounded by the clamp.** The summed raw increments are 10-15% larger than the
  de-duplicated ones, and up to 7.1 tier units on one BTC bar. Because of the ±1 clamp, the realised `liqEvt` change is
  only 3-5% larger.
- The visible damage is in the tail. The 99th-percentile single-bar move in D is 0.31-0.45 summed vs 0.24-0.28
  de-duplicated, and the engine's D gate is 0.35.
- **`liqEvt` itself is noise.** It changes sign on about a quarter of raid bars in both versions. Per B.2 the REJECT and
  HOLD labels it accumulates carry no directional information beyond geometry.
- The clamp saturates (|`liqEvt`| = 1) on raid bars, summed vs de-duplicated:
  - 1h: 26.7-29.1% vs 23.6-26.9%;
  - 15m: 15.9-20.3% vs 13.9-16.7%;
  - 5m: 5.7-7.8% vs 4.1-5.0%.
- Candidate-level duplicates are a separate issue. 40.2% (1h), 39.0% (15m) and 22.9% (5m) of all new candidates lie
  within 0.10 ATR of a live same-side level and are merged at creation (tier = max, price = outer edge). Typical cases:
  the PDH printed by the London high; a 4H or daily swing that is also a chart swing. Without the merge each would be a
  separate pool and a separate raid event.

### B.8 Multiple testing and variants

- **Pre-registered p-values: 124.** The families are:
  - real-vs-placebo excess per TF × split (7 subtypes each);
  - excess vs geometry per TF × split;
  - WP vs SR per split, with the three TFs in one family (R10, 12-04: was "per TF × split"; `summarize.py` forms 2
    families of 3, which gives the 20 families);
  - expiry by trading-day bucket per TF × split (6 buckets).
  - Holm is applied within each family, BH across all 124.
- **BH survivors (q = 0.05): 10.**
  - 8 are expiry-bucket edges vs the unconditional S: 15m age 0 IS and OOS, ages 1, 3-4 and 5-9 IS; 1h age 0 IS and
    5-9 OOS; 5m age 1 IS. (R10: 15m age 2 IS, BH 0.061, is borderline and is not one of the 8.)
  - The 15m ones are removed by hour-of-day matching (exploratory).
  - 2 are WP excess vs geometry OOS (5m +2.2, 15m +4.0). Neither survives the placebo contrast: Holm 0.55 and 0.084.
  - **No real-vs-placebo test survives Holm or BH.**
- **Variants tried:**
  - X ∈ {0.5, 1, 2};
  - 10 acceptance rules × 2 targets (pre-registered + aligned);
  - H ∈ {3, 5, 10, 20} × 2 thresholds (d50, d80);
  - 2 age axes × 2 baselines (S, hour-matched);
  - 7 subtypes + ALL;
  - 3 TFs, 21 series, 2 splits;
  - placebo up to 3 per event.
  - Exploratory analyses (Part C, not in the 124):
    - aligned K, the extended K grid, K_plateau and M for K = 3 (C5, C9);
    - hour-matched, by-source and per-dataset expiry (C8, C12);
    - UNC breach-time and penetration bins;
    - geometry-reweighted and matched-only failure contrasts (C10, C11).

## Part C · Deviations, corrections and exploratory additions

Everything here is either an implementation choice that Part A did not spell out, a correction, or an analysis added
after Part A. Exploratory results are labelled and are **not** part of the 124 pre-registered p-values.

**C0 · Independent verification (this run).** `verify_independent.py` and `verify_numbers.py` (outputs
`out/verify_*.txt`) re-derive the pipeline's outputs with plain Python loops, independently of the numba code, on ES 1h and ES 5m:
- Level status. 0 of 1,982 (1h) and 0 of 1,783 (5m) events have a strict trade-through between `avail + 1` and `ts − 1`,
  and every event trades through at `ts`. No level is born already crossed.
- Event features (gap, pen0, c0, first close inside, max penetration to reclaim): 0 mismatches.
- Prior-day levels equal the prior trading day's extreme and become available on its last bar: 232 / 23 checked,
  0 bad (merged or shifted levels skipped).
- Race outcomes (C1 classification bar, X = 1) on 400 random events per TF. The opposite level is rebuilt from scratch
  and the race walked bar by bar: 0 mismatches.
- `liqEvt` replay. An independent loop reproduces the raid-bar count, the over-count ratio (1.1183 / 1.1004) and the
  sign-flip share (0.2206 / 0.2547) exactly.
- Placebos. All 1,405 (ES 1h) and 48,083 (NQL 5m) placebos satisfy "untouched for the previous 10 bars, open not beyond,
  traded through on the bar, same penetration bin, same side, split and session bucket".

The engine semantics replayed were checked against the source. In `baseline_v2.pine` (lines 623-624, 1535, 1580-1582,
1762, 1774, 1848):
- a BSL level has `bottom = price` and `top = price + zoneATR·ATR` at creation;
- `touched` is strict (`high > bottom`);
- HOLD is `close > top`; REJECT is `close < price`;
- pools are iterated newest first, and the clamp is applied sequentially.

The overhauled `indicators/dol_engine.pine` keeps the same lines (1663, 1708-1710).

R10 caveat on C0: `verify_independent.py` re-reads the pipeline's own level set (`obj['lv']`) and its final level
prices. So it checks the event features and the race walk, but it could not detect a level-construction error or the
O-pricing lookahead (R10.2-1). The red-team section below closes that gap with a from-scratch build.

**C1 · Resume and freeze.** The 2026-11-27 attempt wrote Part A but stored no hash. On 2026-11-29 `out/` was empty and
no E6 code existed, so no outcome had been computed. The hash of Part A was then stored (`out/prereg.sha256`,
`out/prereg_snapshot.md`). This run re-checked it: the snapshot equals Part A apart from the report title lines and the
trailing rule.

**C2 · Taxonomy branch for K > N.** With the IS-calibrated N = 3 < K = 6, A.3's "UR (only possible when K > N)" applies.
The pipeline resolves each UR event at a second level:
- LR (late reclaim): a close back inside before K closes beyond;
- BA: K closes beyond, then FB / AH at a third level (`analyze.classify`).

LR is a new label for the K > N path; A.3 left that path implicit. The adopted state table (Part D) uses K = N = 3,
which removes UR and LR.

**C3 · Implementation choices not spelled out in Part A.**
- (a) **Merge.** A merge keeps the outer price (the higher of two BSL prices) and the higher tier.
- (b) **Placebo eligibility.** Placebos are drawn only for non-gap events whose level origin is ≥ 10 bars before ts, in
  the IS or OOS split (not purged or embargoed). Each real event's placebos carry a total weight of 1.
- (c) **Race edge cases.**
  - Ties (both barriers on one bar) and races cut by a data hole are excluded from P(CONT) and counted.
  - A classification close already beyond U is CONT at time 0 (g = 1).
  - A close already through O is REV at time 0 (g = 0).
- (d) **Bug fixed before the final run (2026-11-29).**
  - The first build labelled sampled live levels with their *final* source, after later merges. That leaks the future
    into the by-source expiry split.
  - `simulate` now records the source at sample time (`s_src`). All reported outputs come from the fixed build.

**C4 · "Universal" (A.8), operational definition.** The per-TF IS 95% CIs share a common value, i.e. max(lower) ≤
min(upper) (`flags.py`). This is a slightly stricter reading than "per-TF estimates differ by less than the width of
their CIs".

**C5 · EXPLORATORY: horizon-aligned acceptance target.** The pre-registered target `close[ts+20]` overlaps the
acceptance window, which favours large k mechanically. The aligned target scores each rule 20 bars after its own
decision bar (B.3, T3b last two columns).

**C6 · UNC coverage.**
- The intrabar analysis needs 1-minute data. It covers:
  - NQL in full;
  - the CME 15m and 5m series in full;
  - CME 1h only from 2026-01-20 to 04-15 (the span of the 1-minute clone).
- BTC has no 1-minute data.
- A bar is analysed only if at least half its minutes are present.

**C7 · New data finding.** `Dataset_NQ_1min_2022_2025.csv` has exactly 1,048,575 rows (the spreadsheet row limit) and
ends mid-session on 2025-12-11 20:51 ET, so it is truncated. The last day is incomplete, and its levels and outcomes
are censored by construction.

**C8 · EXPLORATORY: hour-matched reach baseline for expiry** (`expiry_tod.py`). S(d) is unconditional on clock time, but
age buckets have characteristic clock-time mixes. The hour-matched baseline S_hod(d, H) uses the same dataset, split, H
and ET hour of the sample bar (B.6).

**C9 · EXPLORATORY: K identification and the adopted K (this run; `explore_K.py`, `out/explore_K.txt`).**
- **Pre-registered target, extended to k = 1..12.** J keeps rising on every TF and split, e.g. 1h IS 0.173 → 0.249
  (k = 6) → 0.269 (k = 12); 5m OOS levels off at about 0.22 from k = 7. **K is not identified**: the estimand rewards
  using up the horizon.
- **Aligned target: J_k − J_best(count rule), with bootstrap CI.**

  | TF / split | c0 ≥ 2 | c0 ≥ 3 | c0 ≥ 4 | best count k | dist0.25 − best | K_plateau |
  |---|---|---|---|---|---|---|
  | 1h IS | −0.010 [−0.023, +0.002] | −0.005 [−0.015, +0.004] | −0.003 [−0.011, +0.004] | 5 | +0.036 [+0.020, +0.051] | 2 |
  | 1h OOS | −0.021 [−0.036, −0.006] | −0.001 [−0.014, +0.012] | −0.003 [−0.014, +0.006] | 6 | +0.037 [+0.018, +0.056] | 3 |
  | 15m IS | −0.040 [−0.066, −0.016] | −0.019 [−0.041, +0.000] | −0.017 [−0.031, −0.002] | 6 | +0.018 [−0.014, +0.046] | 3 |
  | 15m OOS | −0.035 [−0.061, −0.009] | −0.025 [−0.048, −0.002] | −0.008 [−0.027, +0.010] | 6 | +0.009 [−0.028, +0.046] | 4 |
  | 5m IS | −0.022 [−0.036, −0.009] | −0.012 [−0.022, −0.002] | −0.009 [−0.017, −0.001] | 5 | +0.014 [−0.002, +0.031] | 5 |
  | 5m OOS | −0.028 [−0.044, −0.012] | −0.012 [−0.025, +0.001] | −0.007 [−0.017, +0.003] | 5 | +0.014 [−0.003, +0.034] | 3 |

  - K_plateau is the smallest k whose CI of J_k − J_best includes 0.
  - J levels: c0 ≥ 3 has J 0.210 / 0.175 / 0.161 (IS) against best-count J 0.214 / 0.195 / 0.173. The loss from
    stopping at k = 3 is 0.1-2.5 Youden points (IS and OOS).
  - R10, 12-04: the 1h rows are updated to the current `out/explore_K.txt` (after the BTC daylight-saving fix).
    Before, they differed by ≤ 0.001: in the CI bounds, the two c0 ≥ 3 points and the OOS dist0.25 point. The lower end
    of the loss range was 0.2.
    No K_plateau changed.
- **Decision for the state table: K = 3.**
  - Reasons:
    - (i) K_plateau ranges over 2-5 with no stable value;
    - (ii) the loss at k = 3 is ≤ 0.025 J;
    - (iii) no rule is level-specific (J real ≈ J placebo);
    - (iv) K = N gives a complete, simple partition (reclaimed or accepted by the third close);
    - (v) a lifecycle should resolve as early as the data allow.
  - The distance rule is reported as the best-J alternative. It has a high FPR (0.40-0.49 against 0.18-0.22 for c0 ≥ 3)
    and was not adopted, because a lifecycle that marks a pool consumed should be conservative about consumption.
- **M recomputed for K = 3** (A.4-4 estimand, q80 + 1 of the time to failure):
  - 1h 11 [11, 12] IS, 12 [11, 12] OOS;
  - 15m 11 [10, 13], 11 [10, 12];
  - 5m 11 [11, 12], 11 [11, 12].
  - **It is universal and stable at 11.**
- **Frequencies with K = N = 3** (all first trade-throughs, pooled 1h / 15m / 5m):
  - reclaimed within 3 closes: 70.5 / 69.3 / 69.5%. Of these, 50.9 / 48.9 / 48.5 points close back inside on the sweep
    bar, 13.9 / 14.6 / 14.7 at k = 1 and 5.7 / 5.9 / 6.3 at k = 2.
  - accepted: 28.3 / 29.4 / 29.4%, split into failed within 11 bars (12.9 / 14.8 / 15.1%) and held (15.4 / 14.6 /
    14.3%);
  - gap-through: 1.2 / 1.3 / 1.1%.

**C10 · EXPLORATORY: do accepted breaks of real levels fail more often than at random prices?** (this run;
`explore_fail.py`)
- Setup:
  - acceptance K = 3; outcome = a close back inside within 20 bars after the acceptance bar;
  - matched real events only;
  - placebo weights re-weighted within each dataset so that the distance of the acceptance close beyond the level
    (bins 0 / 0.25 / 0.5 / 1 / 2 ATR) matches the real distribution.
- Results (fail rates real vs re-weighted placebo, then the difference):

  | TF | IS | OOS |
  |---|---|---|
  | 1h | 47.1 vs 46.7%, **+0.4 [−2.7, +3.3]** | 49.7 vs 48.3%, +1.4 [−2.3, +5.1] |
  | 15m | +2.0 [−2.0, +5.6] | −2.1 [−7.3, +3.4] |
  | 5m | +1.4 [−1.0, +3.8] | +0.5 [−2.5, +3.4] |

- Per-dataset signs are mixed (e.g. 1h IS: ES −4.3, CL −9.5, NQ +8.9).
- **No level effect on failed breakouts.**

**C11 · Correction: the A.4-4 real-vs-placebo failure contrast compared unmatched populations** (this run;
`explore_Mmatched.py`).
- The defect. `analyze.est_M` compares ALL real accepted events with the placebos. But placebos exist only for matched
  real events (origin ≥ 10 bars before ts, a match found). Young, unmatched levels fail more often, which inflated the
  real side: 1h IS P(fail ≤ 20 | accepted) 43.0% vs placebo 37.8%.
- Recomputed on matched events only:

  | TF | split | P(fail ≤ 20) matched real vs placebo | hazard excess at j = 1 |
  |---|---|---|---|
  | 1h | IS | 39.3 vs 37.8% | +0.7 [−0.6, +1.9] (was +1.8 [+0.7, +2.8]) |
  | 1h | OOS | 40.6 vs 39.1% | +0.1 [−1.2, +1.6] (was +1.0) |
  | 15m | IS | — | +1.9 [−0.1, +3.8] |
  | 15m | OOS | — | −2.5 [−5.3, +0.2] |
  | 5m | IS | — | +0.2 [−0.8, +1.3] |
  | 5m | OOS | — | −0.4 [−1.7, +1.0] |

- The calibrated M (a property of real levels only) is unaffected: 16 / 14 / 13 on matched-only events vs 15 / 14 / 13.
- The other contrasts (outcomes, reclaim hazard, J, reaction expiry, UNC "matched") already used matched events.

**C12 · EXPLORATORY: per-dataset expiry heterogeneity** (`expiry_hetero.py`). Each dataset gets its own day-block
bootstrap (500 reps). Results are in B.6.

**C13 · Variants actually tried.**
- Pre-registered:
  - X ∈ {0.5, 1, 2};
  - 10 acceptance rules;
  - H ∈ {3, 5, 10, 20} × {d50, d80};
  - 2 age axes;
  - 7 subtypes + ALL;
  - 3 TFs, 21 series, 2 splits.
- Exploratory:
  - aligned K target;
  - K grid to 12;
  - K_plateau rule;
  - M for K ∈ {2, 3, 5};
  - hour-matched expiry;
  - per-dataset and by-source expiry;
  - UNC breach-time and penetration bins;
  - geometry-reweighted failure;
  - matched-only failure hazard.
- Nothing exploratory enters the A.8 pass/fail decisions.

**C14 · Deviation found by R10: the reach baseline S pools both sides** (`build.py`; check in `r10_sideS.py`,
`out/r10/sideS.txt`, `out/r10/sideS.json`).
- Part A (A.2) pre-registers a side-specific baseline: `S_up(d, H)` for BSL, mirrored (down excursions) for SSL.
- `build.py` concatenates the up and down excursions of every bar into one side-symmetric S. The code comment says so,
  but the report did not.
- With drift (BTC 2016-2025, the 2025-26 index rally), the up and down curves differ. Also, the BSL share of sampled
  live levels varies with age: 48-61% by age bucket, and 70% for 15m OOS ≥ 10 days. So the pooled S could bias the
  expiry and approach edges.
- R10 recomputed both with the pre-registered side-specific S, and with a side × ET-hour version of the C8 control:
  - **Expiry (a).** Every age-bucket edge moves by ≤ 0.28 pp.
    - With the side-specific S, the A.4-6 decisions are 1h **5-9 days**, 15m 1 day and 5m none. With the side ×
      hour baseline they are none on every TF.
    - R10, 12-04 correction: this bullet said "decisions unchanged: 1h none". That was true before the BTC
      daylight-saving fix (R10.4 P1).
    - After the fix the 1h 5-9 bucket sits on the threshold:
      - IS upper bound −0.00 (side-specific S) vs +0.04 (pooled S);
      - over 30 bootstrap seeds it passes in 20 (side-specific S) and 14 (pooled S);
      - the 0.3 pp shift between the two baselines is smaller than the bootstrap's own Monte-Carlo error.
  - **Approach band.** Every level-minus-S distance-band edge moves by ≤ 0.33 pp.
  - d50 / d80 of the level curve do not depend on S.
- Conclusion: an undisclosed deviation that is immaterial to every estimate (≤ 0.35 pp).
  - It flips one decision that is on a knife edge under either baseline: 1h expiry 5-9 days.
  - The reported pooled-S numbers in B.5, B.6 and Part D are kept.
  - The pre-registered-S decision is reported next to them (B.6, D.1).
  - Every other conclusion holds under the pre-registered side-specific S.

## Part D · Liquidity lifecycle state-transition table (deliverable)

**Scope.** These rules apply to point liquidity levels (swing highs/lows, session, prior-day / prior-week extremes)
with BSL shown; SSL is mirrored. Every transition is evaluated at a **confirmed bar close**, except the display-only
UNC flag.
- A = ATR14 (Wilder) of the chart TF, taken at the previous close, i.e. known at the bar open.
- P = the level price; d = (P − close) / A.
- ts = the first bar with `high > P`.
- The states are the 14 of APEX ∞ §7.4; the APEX ULTIMATE §4.5 names are in brackets.

**D.1 · Parameters** (IS estimate [95% day-block CI], OOS in braces; source table in brackets)

| Parameter | 1h | 15m | 5m | Adopted | Status |
|---|---|---|---|---|---|
| Reclaim window N (closes incl. the sweep bar) [T3] | 3 [3, 3] {3} | 3 [3, 4] {3} | 3 [3, 4] {3} | **3** | stable, universal |
| Acceptance K (consecutive closes beyond) [C9] | plateau starts at 2 (IS) / 3 (OOS) | 3 / 4 | 5 / 3 | **3 (= N)** | pre-registered estimand not identified (6 = grid edge); exploratory plateau 2-5 |
| Failed-breakout window M (bars after the acceptance bar), K = 3 [C9] | 11 [11, 12] {12} | 11 [10, 13] {11} | 11 [11, 12] {11} | **11** | stable, universal |
| (M for the pre-registered K = 6) [T3] | 15 [14, 16] {15} | 14 [13, 15] {13} | 13 [13, 14] {13} | (14) | stable, universal |
| Wick-probe depth p (ATR) [T3] | 0.319 [0.311, 0.328] {0.331} | 0.333 [0.319, 0.349] {0.335} | 0.343 [0.335, 0.351] {0.344} | **0.33** (label only) | per TF; 1h OOS just outside the IS CI; behaviourally cosmetic (WP = SR) |
| Coin-flip penetration p50x (ATR) [T3] | 0.440 [0.372, 0.479] {0.414} | 0.414 [0.324, 0.449] {0.383} | 0.375 [0.354, 0.393] {0.373} | (0.38) | stable, universal |
| Approaching, d50(H) = c·H^β [T7] | c 0.308, β 0.591 [0.561, 0.628] | c 0.317, β 0.565 [0.532, 0.620] | c 0.356, β 0.550 [0.516, 0.583] | **c 0.33, β 0.57** | β universal; √H rejected. d50 / d80 universal at 6 of 8 H (not d50 H = 5, d80 H = 20; B.5) |
| d50 at H = 10 (ATR) [T7] | 1.212 [1.172, 1.262] {1.286} | 1.178 [1.022, 1.255] {1.206} | 1.283 [1.180, 1.354] {1.226} | **≈ 1.22** | universal (common CI 1.180-1.255) |
| d80 at H = 10 (ATR) [T7] | 0.448 [0.399, 0.483] {0.443} | 0.409 [0.337, 0.551] {0.466} | 0.412 [0.334, 0.469] {0.462} | **≈ 0.43** | universal (common CI 0.399-0.469) |
| d80 at H = 3 (ATR) [T7] | 0.156 [0.108, 0.187] {0.204} | 0.198 [0.128, 0.265] {0.187} | 0.197 [0.156, 0.229] {0.283} | **≈ 0.18** | universal; OOS drifts up on 1h / 5m |
| Expiry age (evidence) [T8, B.6] | none with the pooled S; 5-9 days with the pre-registered side-specific S (knife edge: IS CI upper −0.00; 20 / 30 bootstrap seeds; none with side × hour) | 1 day with S (clock-time; none hour-matched) | none (knife edge: 1 day in 14 / 30 seeds; none hour-matched) | **none** | → resource cap. The 1h and 5m hits are not robust (R10, 12-04) |
| Merge tolerance at creation (ATR) | 0.10 (engine) | 0.10 | 0.10 | **0.10** | not calibrated by E6; 40 / 39 / 23% of candidates merge |

R10, 12-04: the 1h approach-band rows now show the T7 values after the BTC daylight-saving fix.
- They were c 0.317, β 0.582; d50(10) 1.223; d80(10) 0.466; d80(3) 0.149.
- The adopted d80(H = 10) moves from 0.44 to 0.43, the midpoint of the common CI.
- The expiry row now states the pre-registered-S decision.

**D.2 · States and transitions**

| # | State [§4.5] | Entry condition (on a confirmed close unless noted) | Exits → next state | Observed share / timing (pooled 1h / 15m / 5m) |
|---|---|---|---|---|
| 1 | Discovered [Candidate] | The running extreme of an open window (session / day / week so far), or the high of a bar that may become a pivot. Not scored. | Window closes, or pivot gets R right bars → 2/3; superseded by a new extreme → dropped | — |
| 2 | Provisional [Candidate] | A pivot with 1..R−1 right-side bars (R = 5 chart, 3 HTF), or an HTF swing whose confirming HTF bar is still open. Not scored, may vanish. | R right bars complete / HTF bar closes → 3; violated → dropped | — |
| 3 | Confirmed [Confirmed] | At `avail` (the pivot confirmation bar; the last bar of the completed HTF bar, session, day or week). **De-dup:** if within 0.10·A of a live same-side level, merge into it (outer price, max tier); no new pool. | Next bar → 4 | 40.2 / 39.0 / 22.9% of candidates are merged here |
| 4 | Active [Active] | Live from `avail + 1`. | d ≤ d_app → 5; `high > P` → 6/7; d > 15 (chart swings) or a data hole → 13; budget / age cap → 14 | — |
| 5 | Approaching [Approaching] | d ≤ d_app(H) = 0.33·H^0.57 (≈ 1.22 ATR at H = 10), i.e. P(reach within H) ≥ ½ on the random-level surface. Preferred: read P_reach(H) from the live first-passage surface (E4) and enter at ≥ 0.5. Optional sub-flag "imminent": d ≤ d80(H = 3) ≈ 0.18 ATR. | d > d_app → 4 (no hysteresis calibrated); touch → 6; trade-through → 7 | Reach rate equals the random-level rate within ±2 pp beyond 1 ATR; −2 to −6 pp under 1 ATR at H ≤ 5 (R10, 12-04: was −2 to −5) |
| 6 | Touched | `high ≥ P − 1 tick` and `high ≤ P` (equal high, no trade-through). Display / reason code only. | Trade-through → 7; d > d_app → 4 | Not measured by E6 (definition only) |
| 7a | Swept, unconfirmed (UNC) | **Intrabar, display only:** the live bar has `high > P`. Never used in scoring or alerts (it repaints by design). | The bar closes → 7b / 8 / 9 | P(close back inside) = 50.6 / 49.5 / 49.1%, independent of when in the bar the breach came. Breach-minute penetration < 0.1 A: 53.8 [52.2, 55.5] / 59.5 [58.0, 61.0] / 69.7 [68.6, 70.9]%; ≥ 1 A: 35.6 [26.6, 44.5] / 33.4 [26.5, 40.9] / 26.2 [23.4, 29.0]% (R10: day-block CIs; the earlier Wilson CIs were too narrow) |
| 7b | Swept [Swept] | Bar ts closed beyond (`close[ts] > P`), after `high[ts] > P`. Flag GAP if `open[ts] > P` (1.1-1.3%; excluded from all E6 statistics). Record pen = max(high − P)/A. | Close ≤ P at k = 1 or 2 → 9; closes > P at k = 0, 1, 2 → 10 | 47.9 / 49.8 / 50.4% of all first trade-throughs close beyond on ts (R10: 15m was 49.9; exact 49.84%) |
| 8 | Rejected [Rejected] | Same-bar close back inside: `close[ts] ≤ P`. Label WP if pen < p, else SR. | Terminal for this pool (it was traded through); it may be reborn only as a new level from a new pivot | 50.9 / 48.9 / 48.5% of all first trade-throughs. Real minus placebo: +0.5 / +2.2 / +3.1 pp IS, +1.7 / +1.1 / +1.2 OOS |
| 9 | Reclaimed [Reclaimed] | First close ≤ P at k = 1 or 2 (within N = 3 closes), or the failed-breakout path from 10 (label FB). WP / SR by max penetration up to the reclaim bar. | Terminal for this pool | k = 1: 13.9 / 14.6 / 14.7%; k = 2: 5.7 / 5.9 / 6.3% of all first trade-throughs. FB: 12.9 / 14.8 / 15.1% |
| 10 | Accepted beyond [Accepted beyond] | K = 3 consecutive closes > P (k = 0, 1, 2); acceptance bar = ts + 2. Alternative (best J, not adopted): any close ≥ P + 0.25·A at k ≤ 2. | A close ≤ P within M = 11 bars after the acceptance bar → 9 (FB); no such close for 11 bars → 12 | 28.3 / 29.4 / 29.4%. Time to failure (K = 3): hazard 11-13% at the first bar after acceptance, falling to 3-5% by bar 10; equal to the matched placebo (bar-1 excess +0.0 to +1.1 pp, all CIs include 0). R10, 12-04: was "flat hazard 3-7% per bar" (`out/r10/hazard.txt`) |
| 11 | Partially consumed | Clusters / zones only: some constituents traded through, the outer edge not. (E6 tested point levels; not calibrated.) | Outer edge traded through → 7 | Not measured |
| 12 | Consumed [Mitigated] | Accepted and held for M = 11 bars (AH). Removed from the target set. | Terminal | 15.4 / 14.6 / 14.3% |
| 13 | Invalidated | Non-price removal: ejected (chart swing more than 15 ATR away at a close), data hole / roll / symbol change (segment break), or merged into another level at creation (3). | Terminal | Ejected: 0.2-0.5% (1h), 1.8-3.0% (15m), 6.8-7.8% (5m) of candidates; E6's 2,000-bar analysis cap ended 0-2.2% |
| 14 | Expired [Expired] | **Resource rule, not evidence:** the pool budget is exceeded (engine `poolMax` 40: the lowest-ranked pools leave first) or an optional age cap is reached (E6 analysed levels up to 2,000 bars old). E6 found no age (0 to ≥ 10 trading days, 0 to 2,000 bars) at which a level is robustly reached differently from a random price at the same distance and hour. The one knife-edge exception is 1h 5-9 days under the pre-registered side-specific S (B.6); it fails the hour control. | Terminal | Optional "fresh" reason code for age ≤ 1 trading day: the same-bar rejection excess (+2-3 pp IS) disappears from 2 days |

**D.3 · Invariants (double counting).**
- (i) A pool produces at most **one** sweep event: its first strict trade-through ends its life (states 8, 9, 12). It is
  never re-counted on later bars.
- (ii) Candidates within 0.10·A of a live same-side level merge at creation (state 3).
- (iii) If several pools are swept on one bar (23.9 / 19.5 / 16.6% of raid bars; 44 / 37 / 32% of swept pools), any
  aggregate (`liqEvt`, alerts, reason codes) takes **one event per side per bar** (the highest tier).
- (iv) No transition carries a directional weight. Every subtype's continuation rate equals its race geometry and its
  placebo (B.2). Subtypes are reason codes and display only.

## Part E · Design implications (for APEX_DOL_SPECIFICATION / the DOL core)

1. **Implement the lifecycle as bookkeeping and display, not as evidence.** WP / SR / FB / AH / Accepted are reason
   codes. None may move the Draw Score or the bias (A.8 fails on all 42 cells; WP = SR; J real = J placebo; failure
   rates real = placebo, C10 / C11).
2. **Use N = K = 3 closes and M = 11 bars on every TF.** They are universal in ATR / bar units across the pooled
   5m-1h families, so per-TF tuning is not supported. Per instrument, N is 3-4 (4 for NQL 5m and 6B 5m; R10), which is
   no reason to tune: the 3-vs-4 boundary moves the reclaim coverage by about 3 pp. Keep p = 0.33 ATR only as the
   WP / SR display boundary.
3. **The approach band is a probability, not a distance.**
   - Enter "Approaching" at P_reach(H) ≥ 0.5 on the E4 first-passage surface.
   - Fallback constant: d ≤ 0.33·H^0.57 ATR.
   - Real levels need no level-specific reach model (`ict_liq` B1, E3).
4. **Expiry is a resource rule.** Keep the engine's pool budget (`poolMax`) and its 15-ATR ejection; an age cap is
   optional (E6 found no robust ageing up to 2,000 bars). Do not add "stale level" penalties.
   - The pre-registered 15m signal is a clock-time artefact (C8).
   - The 1h 5-9 day hit under the pre-registered S is a knife edge that fails the hour control and is not monotone in
     age (B.6; R10, 12-04).
5. **The unconfirmed sweep is display-only.** It is a coin flip that does not sharpen as the bar ages. Show it as a
   transient tag, never in scoring or alerts (repaint rule §19.1).
6. **Fix `liqEvt` double counting.** De-duplicate to one event per side per bar. Better still, set `wL = 0` and keep
   HOLD / REJECT as reason codes:
   - `liqEvt` flips sign on about 25% of raid bars;
   - it encodes labels with no directional content;
   - its summed form moves D by up to 0.45 (q99) in one bar, against the 0.35 D gate.
7. **Count each pool once.** First trade-through ends the pool. Merge at 0.10·A at creation. Never let a merged or
   consumed pool re-enter ranking or the confluence counts (APEX ∞ §7.3, "do not count correlated or duplicate levels as
   independent evidence").

## Part F · Reproduction

- Environment: `scratchpad/venv_E6_sweep_lifecycle` (numpy, pandas, numba, scipy) plus `apex/validation/python/apexstats.py`
  (Wilson CI, moving-block bootstrap indices, Holm, BH).
- Pipeline: `bash run_all.sh` in `apex/validation/python/experiments/E6_sweep_lifecycle/`. The steps, in order:
  - `qc.py`;
  - `build.py 1h 15m 5m` (levels, events, placebos, samples, `liqEvt` replay; about 30 s);
  - `analyze.py` (about 7 min);
  - `unc.py`;
  - `expiry_hetero.py`;
  - `expiry_tod.py`;
  - `summarize.py` (multiple-testing table).
- Then (also in `run_all.sh`): `flags.py`, `report_tables.py`, and this run's `explore_K.py`, `explore_fail.py` and
  `explore_Mmatched.py` (about 3 min each), and the verification scripts.
- Outputs are in `out/` (git-ignored):
  - `res_<tf>.json`, `unc_<tf>.json`;
  - `expiry_tod_*.json`, `expiry_hetero_*.json`;
  - `explore_K.json/.txt`, `explore_fail.json/.txt`, `explore_Mmatched.txt`;
  - `summary_1h_15m_5m.txt`, `report_tables.txt`, `flags.txt`, `qc.txt`;
  - the event and placebo frames `E_<tf>.pkl` / `P_<tf>.pkl`.
- Seeds: placebo group shuffle 12345, placebo draw 777, bootstrap 0 (expiry_hetero 1).
- Verification scripts: `verify_independent.py <SYM> <TF>` and `verify_numbers.py` (both run at the end of
  `run_all.sh`).
- R10 red-team scripts (also run by `run_all.sh`; outputs in `out/r10/`):
  - `r10_independent.py <SYM> <TF>`: from-scratch build, no `e6lib` import (run on all 21 series since 2026-12-04);
  - `r10_samples.py <SYM> <TF>`: sampled live levels;
  - `r10_islands.py`: contract-interleaving scan;
  - `r10_stats.py`: T4, A.8, Holm/BH, block, clustering and island sensitivity;
  - `r10_stats2.py [frames_dir]`: positive level effects under different dependence models;
  - `r10_diff.py`: outputs before (`out/pre_r10/`) vs after the R10 code fixes.
  - `r10_sideS.py [tf ...]`: reach baseline S pooled vs side-specific vs side × hour; own d50 / d80 / β (C14);
  - `r10_dst.py`: daylight-saving duplicate-hour audit of every raw source (R10.4 P1);
  - `r10_recheck.py`: independent re-check of the headline numbers (calendar-week bootstrap A.8, multiple-testing
    recount, availability audit);
  - `r10_seeds.py [tf ...]`: 10 alternative placebo draws;
  - `r10_phase.py [tf ...]`: the 5 possible 5-bar sampling phases;
  - `r10_knife.py [nseed]`: bootstrap-seed sweep of the knife-edge decisions: expiry (a), universality of d50 / d80
    and stability of p (`out/r10/knife.txt`);
  - `r10_hazard.py [tf ...]`: failure hazard by bar after acceptance for K = 3 and K = 6 (`out/r10/hazard.txt`).
- R10, 12-04: a clean end-to-end re-run from the raw CSVs, in an isolated copy with no cached pickles, reproduces
  every output. That covers `res_<tf>.json`, `unc_<tf>.json`, the expiry JSONs, `flags.txt`, `report_tables.txt`, the
  `explore_*` outputs and the event and placebo frames; all are bit-identical.

## Part G · Limitations and caveats

- **Short CME histories.**
  - The CME 15m and 5m series span 63 trading days (OOS about 25 days).
  - 6E and 6B span 29 days.
  - The pooled 15m and 5m results are about 70% NQL (2022-2025), and the 1h results are 62% BTC.
  - Per-dataset results (T4c, B.6) show that the CME cells are noisy.
- **The level set is the engine's, not the spec's full list.** It covers chart 5/5 swings, 4H / D 3/3 swings, PDH/PDL,
  PWH/PWL, and the Asia / London / NY-AM session extremes. It does not cover:
  - equal-high clusters, monthly levels, opening-range levels;
  - FVG or imbalance boundaries, internal or retracement liquidity.
- **Point levels only.** "Partially consumed" and cluster states are defined but not calibrated.
- **Placebo matching.**
  - Placebos are matched on the sweep bar's own penetration bin, offset and session. That makes the bar-close contrasts
    fair.
  - It does **not** make intrabar contrasts fair. The UNC real-vs-placebo gap in the shallowest breach bin (5m:
    69.7 vs 58.9%) conditions on the final-bar penetration and should not be read as a level effect.
- **The S(d) baseline is unconditional.** A live level is untouched by construction (the current bar's high is ≤ P),
  and S does not impose that. This probably explains part of the −2 to −6 pp reach edge under 1 ATR (B.5).
- **The S(d) baseline pools both sides** (C14), whereas Part A pre-registered a side-specific S_up. R10 checked that the
  side-specific version changes no edge by more than 0.35 pp. It does flip the knife-edge 1h expiry decision (none →
  5-9 days); see B.6. (R10, 12-04: was "and no decision".)
- **Knife-edge decisions (R10, 12-04).** Several A.4 / A.8 decisions sit within the Monte-Carlo error of a 1,000-rep
  percentile bootstrap, or within the variation from the placebo draw and the sampling phase. Each is reported with how
  often it passes (R10.3):
  - 1h expiry 5-9 days and 5m expiry 1 day;
  - the universality of d50(H = 5) and d80(H = 20);
  - 5m reaction age 0 OOS;
  - 15m WP OOS.
  None of them changes a design implication.
- **Race definition.**
  - U = P ± X·A against the nearest live opposite level O (fallback P ∓ 3A), within 60 bars.
  - Other targets (e.g. structural BOS / CHoCH, displacement) were not tested here. E7 covers structure.
- **What was not measured.** "Touched" (equal-high) frequency, volume context and wick-to-body ratios beyond the
  recorded wick share were not analysed. Spec §4.6 lists them; E10 covers volume.
- **Data quality.**
  - GC is excluded.
  - The CME clone's roll handling is unknown. Gap bars (|O − C₁| > 2 ATR) are counted, and gap-throughs are flagged
    and excluded.
  - R10: the index files show no quarterly roll jump. But YM and RTY 1h interleave contract months around the June and
    September 2025 rolls (20 / 18 island bars; B.0). The affected events (0.43% of 1h) are kept; excluding them changes
    no conclusion.
  - The NQL file is truncated (C7).
- **Multiple testing.** 124 pre-registered p-values (Holm within 20 families, BH across all). The exploratory analyses
  (Part C) are not FDR-controlled and are used only to choose bookkeeping conventions (K) or to check claims, never to
  claim an effect.
- **No costs, no trading test.** E6 calibrates state definitions. It does not evaluate a strategy.

---

## Red-team verification (R10)

Verifier: R10 (red team). The E6 report and code were not trusted: every headline number was reproduced from
independently written code or from a clean re-run, and the decision rules were stress-tested. Three passes:
- **2026-11-30 / 12-01.**
  - A from-scratch re-implementation on 5 series and independent statistics code.
  - Two code fixes: the as-of race target O, and day-block CIs for the UNC table.
  - The side-pooled S deviation (C14) and the YM / RTY island scan.
- **2026-12-03.**
  - The BTC daylight-saving fix (R10.4 P1) and a full re-run.
  - Placebo-draw and sampling-phase sensitivity.
  - An independent re-check of the headline numbers.
- **2026-12-04 (final).**
  - A clean end-to-end re-run from the raw CSVs.
  - The from-scratch build extended to all 21 series.
  - A bootstrap-seed knife-edge test and the failure-hazard curves.
  - Correction of the statements that the 12-03 re-run had left stale.

Scripts are `r10_*.py` in the E6 folder (Part F); outputs are in `out/r10/`. Corrections in Parts B-G are marked
"R10" (11-30 to 12-03) or "R10, 12-04".

### R10.1 What was reproduced

| Check | How | Result |
|---|---|---|
| Pre-registration | git history and hash | Part A of the current report is identical to Part A in commit `0b8c3c9` (2026-11-28 05:57 UTC). The first E6 code commit is `30ee4d6` (2026-11-29). `out/prereg_snapshot.md` (SHA-256 `54bfc85b…` = `out/prereg.sha256`) is contained verbatim in both. **Genuine.** |
| End-to-end reproducibility | `qc → build → analyze → unc → expiry_hetero → expiry_tod → summarize → flags → report_tables → explore_*`, re-run from the raw CSVs in an isolated copy with no cached pickles | **Bit-identical.** Every `res_<tf>.json`, `unc_<tf>.json`, expiry and `explore_*` JSON matches leaf for leaf (0 differences). `qc.txt`, `flags.txt`, `report_tables.txt`, `summary_1h_15m_5m.txt` and `explore_*.txt` are byte-identical, as are all 21 level / event objects and the 6 event / placebo frames. The pipeline is deterministic. |
| Levels, events, taxonomy, races | `r10_independent.py` on **all 21 series**: own CSV loaders, ATR, pivots, 4H / D swings, sessions, PD / PW, merge lifecycle, features, classification and as-of race; no `e6lib` import | Identical on every series: bars and ATR (max diff 3e-14); candidates by source (e.g. BTC 42,361); end reasons; first trade-throughs on (ts, side, price), **84,580 of 84,580**; subtype labels and race codes (0 mismatches; max \|g\| diff 7e-15). Per-dataset IS N and K are identical on 21 / 21 and M on 17 / 21. The 4 M differences (6E 5m, NQ 5m, NQL 1h, YM 15m) are all series whose own K ≠ 6. The pipeline evaluates their M at their own K, the R10 script at K = 6: a definitional difference, not a defect. |
| Sampled live levels (approach band, expiry) | `r10_samples.py`, from-scratch lifecycle | ES 1h (8,159 samples) and CL 1h (6,034; 5 data segments): identical level, bar, as-of price, d, reach at H = 3 / 5 / 10 / 20, split and age. |
| Classification, T2, T3 | `r10_recheck.py`: own classification from the raw event features | 0 label mismatches at levels 1 / 2 / 3, real and placebo, on every TF. T2 shares and the T3 point estimates (N 3 / 3 / 3, p 0.319 / 0.333 / 0.343, K 6 / 6 / 6, M 15 / 14 / 13; K = 3: M 11 / 11 / 11) reproduce. |
| T4 contrasts, A.8 | `r10_stats.py`: own moving-block day bootstrap (seed 2026). `r10_recheck.py`: i.i.d. calendar-week bootstrap, placebos clustered on their own date. Independent pandas point estimates. | All 42 Δ identical (to 0.01 pp); p within 0.033 of the pipeline. **A.8 fails in all 42 cells under every dependence model.** The smallest OOS family-Holm is 0.062-0.089, always 15m WP. |
| Multiple testing | recount from `res_<tf>.json` and `summarize.py` | 124 p-values in 20 families: 6 placebo and 6 geometry (TF × split), 6 expiry (TF × split), 2 WP-vs-SR (per split, 3 TFs each). 10 BH survivors (B.8). No real-vs-placebo test survives: min Holm 0.084, min BH 0.123. |
| `liqEvt` replay | against the Pine source | Decay 0.5^(1/24); pools iterated newest first; HOLD `close > top`, REJECT `close < price` (SSL mirrored); sequential clamp to ±1; D = 0.30 · Δ`liqEvt`. Matches `baseline_v2.pine` (strict `touched` 622-623, 1535, 1559, 1580-1582) and `dol_engine.pine` (1663, 1688, 1708-1710, 2088). |
| Lookahead / availability | `r10_recheck.py` (6): explicit availability rules re-derived and checked on every series | 0 violations: chart pivots at origin + 5 (65,152), 4H swings (9,441) and D swings (1,413) at the last chart bar of the 3rd confirming HTF bar, PD (15,090), PW (2,606), sessions (45,262); no trade-through between origin and avail (125,954); event = first strict trade-through at the as-of price (84,580). Event features use ATR[ts − 1]; sampled features use bars ≤ t; IS events within 140 bars (samples within 20 bars) of the OOS start are purged; 2-day embargo. |
| Data: timezones, DST, rolls, GC | `qc.py`, `r10_dst.py`, `r10_islands.py` | CME 1h / 1-min sources: 0 duplicate naive-ET stamps. BTC: 9 fall-back duplicates (fixed, R10.4 P1). GC 1h: 128 gaps > 4 ATR and 640 island bars against ≤ 20 in any other file, so **the exclusion is justified**. NQL is truncated at 1,048,575 rows. YM / RTY 1h roll interleaving (20 / 18 island bars) touches 0.43% of 1h events and is immaterial. |
| Report tables | the report against the current outputs | T1-T9, T3b, T4, T5b, T6, T7, T8, T8b and C9-C11 match `report_tables.txt`, `flags.txt` and `explore_*.txt`, apart from the stale statements corrected in R10.2 (8). |

### R10.2 Defects found and corrected

Code (fixed; outputs regenerated):
1. **(R10.2-1) Lookahead in the race's opposite level O** (2026-11-30).
   - `analyze.races` priced each live opposite level at its *final* price, after any later 0.10-ATR merge that had
     moved it outward. A decision at bar td therefore used merges that happened after td.
   - Fix: `e6lib.simulate` logs every merge-driven shift, and `build.py` stores the log and the creation price.
     `e6lib.opp_level`, `analyze.races` and `verify_independent.py` now price O as of td.
   - Impact: R10.4 P2.
2. **BTC daylight-saving duplicate hour** (2026-12-03): see R10.4 P1.
3. **i.i.d. CIs on clustered events** (2026-11-30).
   - 31.5 / 35.9 / 42.3% of real events (5m / 15m / 1h) share their sweep bar and side with another pool, so their
     outcomes are identical.
   - `unc.py` now also reports day-block bootstrap CIs (`ci_block`; T6, D.2 row 7a). They are up to 1.9× as wide as
     Wilson. No point estimate changed.
4. **Unmatched failure contrast carried into C9** (2026-12-03). `explore_K.py` compared all real accepted events with
   placebos that exist only for matched events (the C11 defect). It now also reports the matched-only contrast for
   K = 3, and the K = 3 failure excess vanishes (C9, C11).

Undisclosed deviation and data:

5. **The reach baseline S pools both sides** (C14), whereas Part A pre-registered a side-specific S_up.
   - It moves no edge by more than 0.35 pp.
   - After P1 it flips one knife-edge decision: 1h expiry 5-9 days (R10.3).
6. **Roll interleaving in YM / RTY 1h** (flagged, not repaired).
   - 20 / 18 island bars around the June and September 2025 rolls.
   - Excluding the 169 affected events (0.43%) moves no Δ by more than 0.5 pp and changes no decision.

Text corrected on 2026-11-30 to 12-03 (marked "R10"):

7. (a) Subtype rates *track* geometry within about ±5 pp; they do not equal it.
     - 8 of 42 excess-vs-geometry CIs exclude 0, and 2 survive BH: 15m WP OOS +4.0 and 5m WP OOS +2.2 pp.
   (b) 15m WP OOS (+4.6, IS +0.2) meets every A.8 condition except Holm (0.084). It is a near miss, not a clean null.
   (c) UNC: "all thirds within ±3 pp" → 46.8-53.6%.
   (d) M = q80 + 1 is one bar wider than an 80% window.
   (e) N = 3 is a pooled choice on the 3-vs-4 edge. The per-dataset N is 4 for NQL 5m and 6B 5m.
   (f) C0's verification reused the pipeline's level set; R10.1 closes the gap.
   (g) B.8's BH list wrongly included 15m expiry age 2. D.2 row 7b's 15m share is 49.8%.
   (h) T4 1h after P1: SR OOS −2.7 (p 0.044) → −2.2 (p 0.10).

Text corrected on 2026-12-04 (marked "R10, 12-04"). These are statements the 12-03 re-run left stale, plus overclaims:

8. (a) **1h expiry (A.4-6 a).** B.6, C14, the History, Summary item 5, D.1, D.2 row 14, Part E item 4 and Part G
       said or implied "1h: none" and "the side-specific S changes no decision". After P1:
       - with the pre-registered side-specific S the rule returns **5-9 days** (IS −2.7 [−5.2, −0.00], OOS −5.6
         [−9.2, −2.0]);
       - with the pooled S it returns none (IS upper bound +0.04);
       - B.6 also showed the pre-fix numbers (IS −2.3 [−4.9, +0.4], OOS −5.9).

       The report now states both decisions and their fragility (R10.3). The 5m "none" was found to be a knife edge
       as well (1 day in 14 / 30 seeds), and is flagged in B.6 and D.1.
   (b) **Universality of the approach band.** B.5 said "every d50(H) and d80(H) has overlapping IS CIs", and the
       Summary said "universal". `flags.txt` shows that d50(H = 5) and d80(H = 20) fail the operational rule, by
       0.013 and 0.005 ATR.
   (c) **1h approach-band values in the Summary and D.1** were pre-P1:
       - c 0.317 → 0.308;
       - β 0.582 [0.550, 0.612] → 0.591 [0.561, 0.628];
       - d50(10) 1.223 → 1.212;
       - d80(10) 0.466 → 0.448;
       - d80(3) 0.149 → 0.156;
       - common d50(10) CI 1.190-1.255 → 1.180-1.255;
       - β CI range 0.52-0.62 → 0.52-0.63;
       - adopted d80(10) 0.44 → 0.43.
   (d) **Failure hazard.** D.2 row 10 ("flat hazard 3-7% per bar") and Summary item 3 ("5-7% to 2-3%") described the
       K = 6 curve, or no curve. For the adopted K = 3 the hazard falls from 11.0-13.4% at bar 1 to 2.9-4.5% at bar
       10. It equals the matched placebo at bar 1 (+0.0 to +1.1 pp, all CIs include 0; `out/r10/hazard.txt`).
   (e) **The q80 of the K = 3 failure time** is 10 on every TF IS, but 11 at 1h OOS (was "10 on every TF").
   (f) **B.8 family wording.** WP-vs-SR is tested per split with the three TFs in one family, not "per TF × split".
   (g) **Approach reach edge under 1 ATR** is −2 to −6 pp (1h 0-0.5 ATR at H = 3: −5.8), not −2 to −5 (Summary,
       D.2 row 5, Part G).
   (h) **C9 1h rows** were pre-P1. They differed by ≤ 0.001, and the loss range is now 0.1-2.5 Youden points.

No other code defect was found. In particular, the following were checked and are free of lookahead:
- pivots (available at pivot + 5);
- HTF swings from completed HTF bars only;
- session, day and week extremes;
- ATR at ts − 1 and sampled features;
- the purge and embargo;
- the placebo construction (same split, side and session bucket, untouched for 10 bars).

Normalisation is per event (ATR at ts − 1), never full-sample.

### R10.3 Stress tests and knife edges

- **Dependence model (`r10_stats.py`, `r10_recheck.py`).**
  - Block length 5 and 10 trading days instead of 1-2: every T4 p below 0.25 moves by ≤ 0.04. Larger p move by up to
    0.13 (5m FB OOS 0.47 → 0.34). The 11-30 text said "every p ≤ 0.04".
  - i.i.d. calendar-week bootstrap: 15m WP OOS Holm 0.062.
  - Placebos clustered on their own date: Holm 0.063.
  - A.8 passes 0 of 42 in every case.
- **Placebo draw (`r10_seeds.py`, 10 alternative group-shuffle / draw seed pairs).**
  - A.8 passes 0 cells in every draw.
  - 15m WP OOS Δ: pipeline +4.57; the 10 alternative draws give mean +3.37, range +2.29 to +3.99. The best
    alternative-draw Holm is 0.193.
    - The pipeline's draw is the most favourable of the 11, so **the "near miss" is partly a lucky draw**.
  - 1h SR OOS: pipeline −2.24, alternative mean −2.07, min Holm 0.429.
  - The 5m reaction effect at age 0 OOS (B.6 b, pipeline +1.7, p 0.054) is p < 0.05 in **6 of 10** alternative draws
    (mean +1.8). "OOS not significant" is therefore itself draw-dependent.
    - The 5m reaction-expiry reading (2 days IS, fall back to (a) OOS) is fragile.
    - The effect stays small and non-directional.
  - 15m LR IS is Holm < 0.05 in 4 of 10 draws. It is IS only, and A.8 requires OOS.
  - J real − placebo: OOS no rule has a CI excluding 0 in any draw.
    - IS, the 5m count rules c0 ≥ 4-6 are about −0.02 (real *below* placebo) with a CI excluding 0 in 7-8 of 10 draws.
      The pipeline draw shows the same.
    - Elsewhere at most 2 of 10 draws exclude 0 for any single rule.
    - Acceptance is not more informative at real levels.
- **Sampling phase (`r10_phase.py`; levels sampled every 5 bars, phases 0-4).**
  - 1h expiry returns 5-9 days in phases 0 and 4 under the side-specific S, and in phase 4 under the pooled S.
  - 15m returns age 1 in all 5 phases (both baselines).
  - 5m returns none in phases 0-3 and age 1 day in phase 4.
  - Universality flags flip with the phase. d50(H = 5) is N in phases 0 and 2. d50(H = 10) is N in phases 1, 3 and
    4. d80(H = 3) is N in phase 1. d80(H = 10) is N in phase 3. d80(H = 20) is N only in phase 0. β is universal in
    every phase.
- **Bootstrap seed (`r10_knife.py`; 30 seeds × 1,000 reps).** A decision taken at a 95% percentile bound carries the
  Monte-Carlo error of the bootstrap itself.
  - **1h expiry 5-9 days**: the rule returns 5-9 in **20 / 30** seeds with the side-specific S and **14 / 30** with
    the pooled S. The IS CI upper bound ranges −0.18 to +0.31 pp (side-specific) and −0.13 to +0.33 pp (pooled).
    - The OOS bound is below 0 in 30 / 30 seeds.
    - No other 1h bucket passes in any seed.
  - **15m expiry age 1 day**: 30 / 30 seeds, both baselines.
  - **5m expiry age 1 day** (pipeline: none) is also a knife edge.
    - The rule returns it in 14 / 30 seeds with the pooled S and 7 / 30 with the side-specific S.
    - The OOS upper bound ranges −0.10 to +0.25 pp across the two baselines.
    - It vanishes with the hour-matched baseline (+1.1 / +1.4 pp), like 15m age 1.
  - **p stability**:
    - 1h is stable in 0 / 30 seeds: OOS 0.3305 lies above the IS upper bound, 0.3274-0.3287, in every seed. "1h
      unstable" is robust.
    - 15m and 5m are stable in 30 / 30.
  - **Universality** (the three per-TF IS CIs share a value):
    - d50 and d80 at H = 3 and 10, d80(H = 5) and d50(H = 20) are universal in 30 / 30 seeds.
    - d50(H = 5) is universal in 0 / 30 (gap −0.015 to −0.005 ATR).
    - d80(H = 20) is universal in 7 / 30 (−0.013 to +0.008 ATR).
- **Lookahead audit.** The from-scratch build with explicit availability rules gives the identical level set, and the
  audit has 0 violations (R10.1).
- **Roll gaps.** The index futures show no quarterly roll jump; their largest gaps are weekend and holiday opens. CL's
  three largest gaps (−17.7, −11.5 and +13.0 ATR) are two segment breaks (data holes > 80 h) and one weekend open.
  Gap-throughs are excluded as pre-registered.

**Reading.** Every directional and level-specific conclusion survives all of these perturbations:
- A.8 fails in every cell;
- J real = J placebo;
- failure rates real = placebo;
- WP = SR;
- no robust ageing.

What does not survive are claims of the form "exactly this decision" on the threshold-type estimands:
- the 1h 5-9 day and 5m 1 day expiry;
- the universality of single d50 / d80 cells;
- the significance of the 5m OOS reaction at age 0;
- the size of the 15m WP near miss.

The report now reports these as knife edges.

### R10.4 Code fixes: impact of the re-runs

- **P1 · BTC daylight-saving duplicate hour (2026-12-03; `r10_dst.py`, `out/r10/dst.txt`, `out/r10/diff_dst.txt`).**
  - The defect.
    - The loaders convert UTC to naive ET and de-duplicated on the naive-ET stamp.
    - BTC trades through the US fall-back hour, so its two 01:00 ET bars collided at every fall-back from 2016 to
      2024, and one was dropped (9 bars, 0.011%).
    - The unstable sort kept an arbitrary copy.
    - The CME sources have 0 duplicates: the market is closed at the Sunday 02:00 ET switch.
  - The fix: `e6lib._finish` orders and de-duplicates BTC on UTC.
  - Impact on the data:
    - BTC bars 79,048 → 79,057;
    - events 84,578 → 84,580 and placebos 126,852 → 126,853;
    - 499 BTC events (2.07%) have a fall-back hour in their window.
  - 15m and 5m outputs are bit-identical.
  - On 1h the changed bar list re-drew BTC's seeded placebos and shifted its 5-bar sampling phase. That moved:
    - 1h placebo columns by up to 1.6 pp (SR OOS Δ −2.7 → −2.2);
    - the 1h approach band (d50(10) 1.223 → 1.212, β 0.582 → 0.591);
    - the 1h 5-9 day expiry IS edge (−2.3 [−4.9, +0.4] → −2.7 [−5.2, +0.04]).
  - T4's real-event columns moved by ≤ 0.1 pp.
  - The 12-03 pass updated T4 and T7 but left the items in R10.2 (8). They are corrected here.
- **P2 · As-of opposite level O (2026-11-30; R10.2-1; `out/r10/diff_Ofix.txt`).**
  - No real-event race code changed. At most 2 placebo race codes per TF and X changed (15m, 5m).
  - g changed on ≤ 385 of 38,915 1h events and on ≤ 29 events per race on 15m / 5m.
  - 13 displayed numbers moved by one unit in the last digit.
  - No decision changed.

### R10.5 Verdict

**CONFIRMED WITH CORRECTIONS.**
- **The pipeline is engine-faithful and, after the fixes, free of lookahead.**
  - Two code defects were found and fixed: a small lookahead in the as-of race target (P2) and the BTC
    daylight-saving duplicate hour (P1).
  - A clean re-run from the raw CSVs reproduces every output bit for bit.
  - A from-scratch build of all 21 series reproduces every level, event, label and race (84,580 / 84,580).
- **Every headline result reproduces and survives the stress tests:**
  - the taxonomy frequencies;
  - **A.8 fails on all 42 subtype cells**, so every subtype is a label, not a signal. There are 0 passes under every
    dependence model tried, in all 11 placebo draws and under the block-length variants;
  - WP = SR;
  - J real = J placebo;
  - failed breakouts no more frequent than at random prices;
  - N = 3, per-TF p (1h unstable), K not identified at the grid edge, M = 11 for K = 3;
  - the `liqEvt` over-count and the de-duplicate / `wL = 0` recommendation.
- **The corrections:**
  - (i) The 1h expiry decision under the pre-registered side-specific S is **5-9 days**, not none.
    - It is a knife edge: 20 / 30 bootstrap seeds, 2 / 5 sampling phases, fails the hour control, not monotone.
    - It does not change the design implication (expiry is a resource rule), but the report no longer says that no
      pre-registered age rule fires on 1h.
    - The 5m "none" is a knife edge too: 1 day in 14 / 30 seeds, removed by the hour control.
  - (ii) The approach band is close across TFs but not universal in every cell.
  - (iii) The stale post-P1 1h values, the K = 3 hazard, the WP-vs-SR family wording and smaller wording fixes are
    corrected.
  - (iv) Two further results are reported with their draw dependence: the 15m WP near miss is partly a favourable
    placebo draw, and the 5m OOS reaction at age 0 is significant in 6 of 10 alternative draws.
- **None of the corrections changes a design implication in Part E.**
