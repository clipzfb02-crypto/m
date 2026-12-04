# E11 · Multi-timeframe alignment and intermarket context (R7)

Role: R7, MTF and intermarket researcher. Spec: APEX_ULTIMATE_SPEC §11 (MTF), §12 (intermarket), §13.2 (evidence weighting), §19.1 and §21 (repaint and conflicting-HTF red team), §20 (research standard), §25. APEX ∞ (governing): §15 (macro and intermarket: "optional reference symbols only when supported", "rolling correlations and stability checks", no permanent relationships), Module 13 (Higher-Timeframe Engine, "safely confirmed MTF context") and Module 14 (Intermarket Engine).

Code: `apex/validation/python/experiments/E11_mtf_intermarket/` (outputs in `out/`, git-ignored).
Pre-registration: `prereg.md`, sha256 `aa8b5dc8ac538899e3aa4554d70ed31516c27d88ab7889279037e449166eca64`, hashed 2026-11-30 14:51 UTC. That was before any outcome was computed (`out/prereg_sha256.txt`). The no-lookahead prefix test ran at 14:53 and the first outcome run started at 14:55.
Addendum C6 (SMT at a sweep): `prereg_addendum_c6.md`, sha256 `d558865fb3a95f0b853774b56bbf2592b63c4d07439d5292d5e3e7bff255c8ac`, hashed 2026-12-03 10:07 UTC before any C6 outcome was computed (`out/prereg_c6_sha256.txt`).

---

## 0. Summary

| # | Question | Answer (out of sample) | Verdict |
|---|---|---|---|
| A1 | Does full D/4H agreement raise the 12-bar direction accuracy of the 1H chart's structure call? | ALIGNED − rest **−1.0 pp [−3.5, +1.6]**, n 16,356 / 24,846, 165 weeks, Holm p 0.96 | not supported |
| A2 | …the hit rate of the DOL target on the bias side (1H chart)? | **+3.7 pp [+0.5, +6.9]**, raw p 0.030, **Holm p 0.12**. It is entirely BTC: futures alone +0.4 [−5.3, +6.0]; BTC +5.5 [+1.4, +9.6] (post hoc) | not supported in general; BTC-only candidate |
| A3 | Does full 1H/15m agreement raise 5m-chart direction accuracy? | **−1.3 pp [−2.6, −0.0]**, wrong sign (IS −1.8 [−2.7, −0.9]), Holm p 0.13. [R10] The OOS CI excludes 0 only with day blocks; with 1-week blocks it is −1.3 [−2.7, +0.2], p 0.086 (IS stays negative) | not supported (agreement is slightly *worse* IS; OOS sign negative, not significant under week blocks) |
| A4 | …the DOL target hit (5m chart)? | +0.5 pp [−1.0, +1.9], Holm p 0.96 | not supported |
| L | How much does a provisional/leaked HTF read inflate accuracy? | Leaked structure rows +0.7 to +1.9 pp; leaked HTF candle direction **+4.8 to +18.5 pp** (all CIs exclude 0). A leak **flips** the A1 and A3 conclusions: DAY −1.0 → **+3.1 [+0.6, +5.4]**; SCALP −1.3 → **+2.0 [+0.9, +3.2]**. [R10] Under the leak all four primaries would pass the complete pre-registered rule (honest read: 0 of 4) | leak is large and detectable |
| L′ | Does the causal developing (realtime) HTF value help? | DEV − CONF ≈ 0 for structure (−0.1 to 0.0 pp); −1.2 to +0.7 pp for candle direction | no benefit, only repaint |
| C1 | Does a reference symbol's last return predict the chart's next return (NQ→ES, ES→NQ, ES→YM/RTY, BTC↔NQ)? | 10 pairs × TF: OOS R²_rel −0.0012 to +0.0032; smallest Holm p 0.16; the reference moves the prediction by 0.07-0.08 ticks for ES/NQ at 1m (0.1-1.2 ticks at 5m) | not supported |
| C2 | Does smt_inter's "persistent sister-swept state" (sister took its twin 2-31 bars ago, chart pool intact) survive a chronological split? | OOS refit **+0.138 logit [+0.058, +0.218]** (n 168,321 pool-bars, 19,787 in state); placebo −0.035 [−0.168, +0.099]. The IS-fitted model improves OOS log-loss by 0.115 milli-nats/row [0.038, 0.187] (about +1 pp hit rate). But IS alone is +0.047 [−0.030, +0.125]. The OOS result survives every data-quality filter: without YM/RTY 1h +0.128 [+0.044, +0.212]; without GC's excluded window +0.133 [+0.051, +0.214]; strict (no symbol-day with any data-lab-dropped bar) +0.132 [+0.040, +0.225]. Under the strict filter IS shrinks to +0.018 [−0.067, +0.103]. [R10] **Not an independent confirmation.** smt_inter chose this state and its 2-31 age bucket on all dates, and E11's OOS rows are 40% of that discovery sample (38% of its state rows). Refitting B's model on exactly E11's IS + embargo + OOS rows reproduces the study's +0.078 [+0.023, +0.133]. So this is a re-split of the discovery sample, not fresh data, and the earlier 60% alone is null | **pre-registered rule met, evidence still weak** ([R10] downgraded from "supported (small)"): the sign holds in both parts of the discovery sample, the size is unstable, and there is no fresh-data test yet |
| C3 | Does the reference symbol's structure bias agreeing with the chart's raise accuracy? | 1h −2.0 pp [−7.0, +3.1]; 5m +2.5 pp [−3.2, +8.7]; Holm 0.77 | not supported |
| C4 | Is correlation stable? | Index complex: sign stable (W100 p10 0.55-0.92), but window dispersion is 2.6-3.9× iid and monthly ρ is heterogeneous (Q p < 0.01 in 11 of 12 index pair×TF cells). BTC-NQ 3 years: ρ 0.39, quarterly **0.19 → 0.61**, Q p 1e-23, CUSUM break 2024-04 (p 0.0004). ES-CL and GC-CL: 31-65% of windows have the opposite sign | unstable except as "same complex, same sign" |
| C5 | How often is reference data missing or stale? | Same-complex index refs: ≤ 0.01%. YM, RTY, 6E, GC, CL refs at 1m: 0.7-2.6% of bars, mostly 1-4 minutes stale. CL 1h vendor holes of 3-10 days. BTC chart / NQ ref: **32.6%** of bars (weekends 96.6%, weekdays 7.1%, US holidays 35-38%) | measured |
| C6 | Does an SMT divergence at a liquidity sweep (chart sweeps, sister fails to take its twin) predict reversal or the opposite pool, out of sample? (addendum; extends smt_inter Q1) | Adjusted for overshoot and raid class, OOS SMT coefficient: 1-ATR reversal race **−0.074 [−0.182, +0.033]**, opposite-pool-first **−0.061 [−0.191, +0.068]**, Holm p 0.35 both (13,448 / 10,295 events). Raw OOS reversal rate SMT 49.5% vs joint 51.0%. At L5 H30 the IS-fitted SMT term makes OOS log-loss worse. [R10] Unchanged without the corrupt GC 1h events (−0.082, −0.057) and with a true Pine `[1]` sister read (−0.022, −0.065) | not supported (both OOS signs negative) |

**Design consequences** (§9):
1. MTF agreement gets **zero weight** in the Directional Bias Score. It is shown as a consensus readout only.
2. No accuracy-based confidence penalty is justified. The pre-declared ratio rule is undefined because the chart call's own OOS excess is negative.
3. The spec's "reduce confidence or remain neutral" is implemented as a BALANCED-mode abstention on full opposition. It is labelled accuracy-neutral (OOS it neither helps nor hurts).
4. HTF reads must be `[1]` + `lookahead_on` (the default). The clock-based HTF-close fresh read is also causal, but its Pine early-final test is unverified offline (E14 R-12). A leaked read would manufacture the "alignment works" result.
5. Intermarket context gets **zero weight in direction** (bias score, signal state, raid classification); correlation, lead-lag, reference structure and SMT-at-sweep are display-only (C1, C3, C6 fail). The one exception earned by the pre-declared rule (C2 passed) is target-specific: a small **PoT logit shift of +0.05** for a pool whose sister twin was taken 2-31 bars ago. That is about +1 pp. It is gated by reference freshness and calibrated on the live ledger, which may shrink it to 0 (§9.4). [R10] The term is **provisional**. The C2 pass came from inside smt_inter's discovery sample (see C2 above), so the term is not validated until it is re-tested on bars after 2026-04-15.
6. Default references: ES↔NQ, YM→ES, RTY→ES (GC↔SI and 6E↔6B from KB evidence); none by default for CL and BTC.

---

## 1. What existed and what this extends

| Prior work | What it found | What E11 adds |
|---|---|---|
| KB atlas 14 R7-T2/T2b/T3 (exploratory, one split, not pre-registered): 5 CME futures 1H 2025-03..2026-04, BTC 1H 2019-01..2025-01, ±1.5 ATR race | All-three-agree −4.3 pp [−8.2, −0.6] (CME), +1.3 [−0.7, +3.6] (BTC). Leak gain +1.1 to +2.2 pp for slow structure states. n_eff 2.0-2.2 of 3 | Pre-registered, chronological IS/OOS, purged. **New periods**: NQ 2022-12..2025-12 (NQL, 3 years) and BTC to 2026-11. Scalping hierarchy 1H/15m/5m. Conditioning on the chart signal ("beyond chart TF alone"). A DOL-target outcome. A causal developing-bar variant. Leak shown to flip conclusions |
| KB atlas 15 R7-T1/T1b-d and R10: 1h correlations, lead-lag, fat-tail nulls | Correlation dispersion 1.3-2.7× fat-tail nulls. No Holm-significant bar-scale lead-lag | OOS **predictive** test of lead-lag (not just in-sample correlation). BTC-NQ over 3 years with break tests. Re-check of R7-T1's ES-YM/ES-RTY on the vendor files now excluded by the data lab. Misalignment measured |
| E3 H3 (R2): target proximity × single-HTF alignment | No OOS value (ΔBrier CIs include 0) | Two HTF rows plus the chart row; agreement levels; direction outcome as well as target race |
| E7 Q6_HTF (R1): HTF structure direction | No edge | Same conclusion on a different construction (clock-aligned session bins, not 4-bar index blocks) |
| study smt_inter §2.3 (researcher B): persistent sister-swept state | Δlogit +0.078 [+0.023, +0.133] (L3 H12), pooled, no time split | Chronological split of B's own panels, OOS-only refit, placebo under the same split, and data-quality sensitivities (without the excluded YM/RTY 1h vendor data, GC's excluded window, and every symbol-day with a data-lab-dropped bar) |
| study smt_inter §1.1/§2.2 Q1 (A's events, B's re-analysis): SMT at a sweep | Reversal race SMT 49.7-50.5% vs joint 50.7-51.0%; the raw "opposite pool first" tilt (+0.140 logit) falls to +0.016 [−0.064, +0.096] once the chart's own overshoot and raid class are controlled. Pooled, no time split | C6: the same events under a pre-registered chronological split, coefficient fitted on IS and OOS separately, OOS log-loss of the IS-fitted model, Holm, placebo, data-quality sensitivities |

---

## 2. Pre-registration and deviations

`prereg.md` fixes definitions, datasets, splits, outcomes, baselines, the four primary tests (Holm), the leak measurement, the C families and the design rules. Deviations and clarifications, all disclosed:

1. **HTF completion flag (clarification, before any outcome).** The pre-registration says "HTF bar k completes at the last chart bar of bin k". My first code took this from "the next bar starts a new bin", which uses the future. I replaced it with a clock rule before computing any outcome: the chart bar's close ≥ the bin's nominal end (bin start + HTF length, capped at the session segment end). The prefix test (§4) verifies it.
2. **C5 revised after its first run.** The first version mixed coverage differences with session effects (GC's clean series ends 2026-03-26, which made ES/GC look 23% missing). The revised C5 (`e11_c5.py`) uses each pair's common coverage window and classifies staleness. A holiday-matching bug (dates vs timestamps) was also fixed. Both versions are kept (`out/inter.json` C5 = first, `out/c5.json` = revised). Only the revised one is reported.
3. **The pre-declared confidence-reduction rule is undefined** (§9.2): it divides by the chart call's own OOS excess, which is negative in all four cells. I report this instead of inventing a substitute ratio.
4. **One post-hoc analysis**, labelled as such: the DAY-DOL statistic split into futures and BTC (`e11_posthoc.py`). The pooled data are about two-thirds BTC.
5. Dataset notes: GC's clean 1m-derived series ends 2026-03-26, not 04-15 (the data lab drops later bars), so GC SCALP runs 2026-01-20..03-26.
6. **C2 cluster unit (clarification).** The pre-registration says "symbol-day clusters". B's panels carry a cluster id of asset class × UTC day (`b_sync.py`: `clu = ac + '_' + day`), and `e11_smt.py` used it. That unit is coarser than symbol-day (pairs of the same class on the same day share a cluster). Not re-run with symbol-day clusters. [R10 correction: a coarser unit is not automatically conservative. R10 re-estimated the C2 CIs with asset class × week and week-only clusters; the OOS CI narrows rather than widens and every conclusion holds (R10 section, item C2).]
7. **C2 data-quality sensitivity (added after the C2 primary run, disclosed).** B built the panels from the raw vendor files in `study/smt_data`. Since then the data lab has flagged some of those series, and one flagged stretch lies inside C2's OOS period: GC's declared excluded window from 2026-03-26 22:00 UTC (a thin expiring-contract segment). The pre-registered sensitivity covered only the YM/RTY 1h vendor files. `e11_c2_dq.py` adds two filters (GC window; strict "no data-lab-dropped bar that UTC day on either symbol"). They are reported as sensitivities, not as a new primary test. The GC 1h vendor file itself is not in the panels: B excluded metals 1h.
8. **Resumed run (twice).** This report was drafted before an interruption and completed afterwards. On the first resumption (2026-12-01) every table in §5-§7 was re-checked against `out/*.json`, the completion-flag check in §4 was run inline, and the C2 data-quality sensitivity was started. That attempt was interrupted after the GCwin filter; the strict filter had not run, and two placeholders remained in this report. On the second resumption (2026-12-03):
   - the prereg hash was re-verified (unchanged) and every table in §3-§7 was re-checked against `out/*.json` (`e11_summary.py`, plus `c5.json`, `posthoc_daydol.json`, `bh.json`, `datacheck.json`); all numbers matched except one wording error in the C1 summary row (tick sizes), now corrected;
   - `e11lib.py` was re-read against the pre-registration (pivot confirmation at i + R, CONF from completed bins only, LEAK = final state of the current bin, DEV from the previous bin's levels, purge of IS rows within the maximum horizon of the split);
   - the C2 strict filter was run (`e11_c2_dq.py` made resume-aware; the 3 GCwin runs were kept, not recomputed);
   - the completion-flag check was turned into a script (`e11_flagcheck.py`, `out/flagcheck.json`) and extended to CL 1h, NQL 5m and BTC 5m;
   - addendum C6 was pre-registered and run (deviation 9).
9. **Addendum C6 (added on the second resumption, pre-registered before computing).** The assignment asks explicitly about SMT divergence at liquidity sweeps. The original pre-registration re-tested only smt_inter Q2 (C2). `prereg_addendum_c6.md` was written and hashed before any C6 outcome was computed. I had seen the study's pooled Q1 numbers (§1) but no split-specific number. C6 is reported as its own Holm family of 2. [R10 correction: the addendum's description of the primary file, "the sister read with Pine's one-bar delay", is wrong. In researcher A's `smt_study.build` the `d1` argument only affects the Q2 events; the Q1 smt/joint label reads the sister through the decision bar itself. R10 relabelled the events with a true `[1]` read; the primary stays null (R10 section, item C6).]
10. **`oos_ll` scoring restriction (C2 strict filter only).** The strict filter leaves no IS rows for crypto and FX (MET is flagged on all 29 of its days; the flagged 6E/6B days fall in early March). An IS-fitted model cannot score OOS rows of a class it has never seen, so `e11_smt.oos_ll` now scores only OOS rows whose asset class occurs in IS. This is a no-op for every other run: there all four asset classes have IS rows (IS class counts in `out/smt.json` and in the GCwin kept table of `out/smt_dq.json`), so no OOS row can be unscorable. Those runs predate the change and were not recomputed. Under the strict filter, 26,349 OOS rows (L3 H12) are unscorable; the OOS refit coefficient still uses every kept OOS row.

---

## 3. Data

All data come through the data lab (`apexdata.load(..., clean=True)`: off-contract, excluded and stale bars dropped). Time is UTC bar-open.

| Hierarchy | Chart TF | Datasets (span; IS/OOS split at 60% of each span) |
|---|---|---|
| DAY (rows D, 4H, chart 1H) | 1h | NQL 2022-12-26..2025-12-12 (split 2024-10-05; 17,488 bars); ES and SI 2025-03-21..2026-04-15 (split 2025-11-10; 6,268 each); CL 2025-06-01..2026-04-15 (split 2025-12-09; 4,520); BTC 2019-01-01..2026-11-29 (split 2023-09-30; 68,943) |
| SCALP (rows 1H, 15m, chart 5m) | 5m | NQL 2022-12-26..2025-12-12 (209,752 bars); ES, NQ, YM, RTY, CL 2026-01-20..04-15 (split 2026-03-12; about 16,700 each); GC 2026-01-20..03-26 (split 2026-02-28; 12,978); BTC 2023-01-01..2026-11-29 (split 2025-05-06; 406,648) |

**Exclusions, with evidence** (`out/datacheck.json`, data-lab catalog):
- **GC 1h** (vendor file): 780 off-contract bars of 6,067 (12.9%) plus 347 level shifts. Excluded. Its 1m-derived 1h covers only 2026-01-20..03-26, too short for daily structure, so GC is in SCALP only.
- **YM, RTY 1h** (vendor): off-contract shares 1.13% and 1.08%, over the data lab's pre-declared 1% rule. Their 1m-derived 1h covers 12 weeks only, so they are in SCALP only.
- **NQ 1h** is left out of DAY because it overlaps NQL; NQL is the longer NQ series.

**Timezone check.** On weekdays the emptiest UTC hour of NQL 1m is 21:00 in June-July 2024 and 22:00 in December-January. That is the CME 17:00 New York halt under EDT and EST, so the timestamps are UTC. ES 1m 2026 shows the same pattern. BTC (Bitstamp, 24/7) has 28.5% weekend bars.

**Session bins.** CME 4H and 1H bins are anchored at the 18:00 New York session open (the data lab's assumption of TradingView alignment, not verified against TradingView). D is the CME trading day. For BTC, D is the UTC day and 4H are UTC blocks.

---

## 4. Methods

- **Structure bias** (every TF; pivots L = R = 3, with 2 and 5 as sensitivities). Pivots count only from their confirmation bar (pivot + R). s_t = +1 after a close above the last confirmed swing high, −1 after a close below the last confirmed swing low, otherwise carried. This is the close rule of E3 A.3 and E7 F3.
- **HTF bars** are aggregated from the chart bars with the data lab's session bins, so they nest exactly.
- **HTF reads:**
  - **CONF** (decision value): the state of the latest HTF bar completed by the clock at or before chart bar t.
  - **LEAK** (`lookahead_on` without `[1]`): the current HTF bar's final state.
  - **DEV** (realtime developing value, causal): the previous completed state, updated by the current close against the swing levels confirmed through the previous HTF bar.
  - **Candle direction**: sign(close − open) of the HTF bar, under the same three reads.
- **No-lookahead proof** (`test_e11_prefix.py`, `out/test_prefix.txt`). For 24 random cut points on ES 1h, BTC 1h, ES 5m and NQL 5m, every causal column (chart state, ATR, target distances, CONF and DEV rows, candle CONF and DEV) computed on data[:cut] equals the full-series value on all earlier bars: **0 mismatches**. The LEAK columns differ in **42** places, so the test has power.
- **Completion-flag check** (`e11_flagcheck.py`, `out/flagcheck.json`). The prefix test proves CONF is causal, but not that the clock rule fires. If it never fired, CONF would silently become the one-bar-late `[1]` read. Share of HTF bins in which the flag fires on the bin's final chart bar:
  - ES 1h: D 95.7%, 4H 99.5%; NQL 1h: D 95.8%, 4H 99.5%; BTC 1h: D 99.8%, 4H 100.0%; CL 1h: D 94.5%, 4H 99.2%;
  - ES 5m: 1H 99.9%, 15m 100%; NQL 5m: 1H 99.9%, 15m 100.0%; BTC 5m: 1H 100.0%, 15m 100%;
  - it never fires more than once per bin and never on any other chart bar (0 cases in 14 dataset × row cells);
  - the rest (about 4-5% of CME days) are bins whose last chart bar closes before the nominal session end (early closes, missing final bars). There CONF falls back to the previous HTF bar until the next bin starts, which is the conservative `[1]` read.
  - The structure state under CONF equals LEAK on 96.3-97.7% of chart bars. For structure, the whole leak of §6 therefore comes from the 2-4% of bars where they differ. Candle direction under CONF equals LEAK on only 49-66% of chart bars (D rows 49-51%, 15m rows 64-66%), because it is decided inside the HTF bar.
- **Outcomes:**
  - **DIR**: sign(close[t+12] − close[t]), chart bars.
  - **DOL**: nearest intact confirmed chart-TF swing high above and swing low below (age ≤ 300 bars, 0 < d ≤ 5 ATR). First touch within 24 bars, credited to the side of the chart call. Same-bar double touches (0.1-0.9%) and undecided races (10-14%) are dropped.
- **Baselines:**
  - DIR: a drift-matched baseline, p_up (or 1 − p_up) of the same dataset and segment. It uses the realised up-share, so it is conservative for the signal.
  - DOL: a per-dataset IS logistic of "upper target first" on log(d_dn / d_up), applied to the bias side.
  - "Excess" = hit − baseline.
- **Agreement**: ALIGNED (both HTF rows = chart call), OPPOSED (both = −call), MIXED (anything else, including neutral rows).
- **Inference**: block bootstrap with calendar weeks (DAY) or days (SCALP), one block drawn for all datasets covering it, 2,000 draws, seed 11, percentile CI and two-sided p (floor 0.0005). Holm over the 4 primaries. BH over the secondary families (`out/bh.json`).

---

## 5. Results A: does MTF agreement add anything beyond the chart-TF signal?

### 5.1 Primary tests (pivots L = 3)

| Test | IS Δ (ALIGNED − rest) | OOS Δ | OOS n (aligned / rest), blocks | raw p | Holm p | Pass? |
|---|---|---|---|---|---|---|
| A1 DAY-DIR | +0.7 [−1.7, +2.8] | **−1.0 [−3.5, +1.6]** | 16,356 / 24,846, 165 wk | 0.502 | 0.960 | no |
| A2 DAY-DOL | +2.8 [−0.0, +5.4] (p 0.054) | **+3.7 [+0.5, +6.9]** | 9,942 / 17,654, 165 wk | 0.030 | 0.120 | no (Holm) |
| A3 SCALP-DIR | −1.8 [−2.7, −0.9] | **−1.3 [−2.6, −0.0]** | 118,057 / 162,479, 709 d | 0.044 | 0.132 | no (wrong sign) |
| A4 SCALP-DOL | +0.2 [−1.1, +1.3] | **+0.5 [−1.0, +1.9]** | 71,766 / 115,730, 709 d | 0.480 | 0.960 | no |

[R10 block-length check, `r10/r10b_verify.py`, `r10/out/r10b_A.json`; not pre-registered] The D state flips only every 3-5 weeks (§5.4), so the ALIGNED/rest label is persistent and may be dependent beyond one block.
- **DAY, 4-week / 13-week blocks** (OOS): A1 −1.0 [−3.5, +1.7] / [−4.0, +2.5]; A2 +3.7 [+0.4, +7.4] p 0.025 / [+0.3, +7.7] p 0.040. The DAY rows hardly change.
- **SCALP, 1-week / 4-week blocks** (OOS): A3 −1.3 [−2.7, +0.2] p 0.086 / [−2.9, +0.2] p 0.10; A4 +0.5 [−0.99, +2.00] / [−1.09, +2.05].
- The OOS "significant wrong sign" of A3 therefore depends on day blocks; IS A3 stays negative under every block length (−1.8 [−2.6, −1.1] with 1-week blocks).
- Holm with 4-week blocks: 0.98 / 0.10 / 0.31 / 0.98, so still 0 of 4 pass.

### 5.2 Excess by agreement level (OOS, all datasets pooled; pp; raw hit rates with block-bootstrap 95% CIs)

[R10 correction] The first version showed the pre-registered Wilson intervals here (ALIGNED: DAY-DIR [47.8, 49.3], DAY-DOL [53.4, 55.4], SCALP-DIR [47.6, 48.2], SCALP-DOL [53.5, 54.3]). Those are iid intervals on chart bars with overlapping 12/24-bar outcomes and persistent states, and they are **2.6-3.6× too narrow**: the Wilson interval for DAY-DIR ALIGNED excluded 50%, the block interval does not. The intervals below use the same week (DAY) / day (SCALP) block bootstrap as the A tests (`r10/r10_ci.py`, `r10/out/r10_ci.json`).

| Cell | Chart call alone | ALIGNED: share / hit / excess | MIXED: share / excess | OPPOSED: share / hit / excess |
|---|---|---|---|---|
| DAY-DIR | −2.4 [−3.6, −1.0] | 40% / 48.5 [46.3, 50.5] / −2.9 | 38% / −2.6 | 22% / 48.0 [45.4, 50.8] / −1.0 |
| DAY-DOL | −2.0 [−3.5, −0.5] | 36% / 54.4 [51.6, 57.0] / +0.4 | 40% / −2.4 | 24% / 49.4 [46.1, 52.9] / −4.9 |
| SCALP-DIR | −1.5 [−2.1, −1.0] | 42% / 47.9 [46.9, 48.9] / −2.3 | 37% / −1.2 | 21% / 49.3 [48.2, 50.4] / −0.6 |
| SCALP-DOL | −0.5 [−1.1, +0.2] | 38% / 53.9 [52.6, 55.2] / −0.1 | 38% / −0.6 | 23% / 55.0 [53.5, 56.4] / −0.8 |

Per-dataset tables (IS and OOS, all levels) are in `out/mtf_L3.json` (printed by `e11_summary.py`). Points to note:

- **The chart TF's structure call is itself below its drift-matched baseline OOS** in DIR on both hierarchies (BH q 0.007). The HTF rows used alone are no better:
  - DAY D −0.4 [−1.6, +1.0], 4H −1.5 [−2.7, −0.3];
  - SCALP 1H −0.8 [−1.5, −0.2], 15m −0.8 [−1.4, −0.3].
  - So a close-rule BOS state is not a 12-bar direction forecast on any of these timeframes, which agrees with E7 and E3. Agreement among weak, slightly mean-reverting signals cannot create accuracy.
- **SCALP-DIR alignment is significantly negative per dataset only on BTC** (−2.2 [−3.7, −0.9], BH q 0.026). On BTC 5m, a 5m break that agrees with the 1H and 15m breaks tends to mean-revert. None of the seven futures datasets is significant either way (per-dataset CIs span about ±7 pp).
- **DAY-DOL**: the pooled positive Δ is driven by OPPOSED, i.e. the bias-side target is hit less when both D and 4H oppose (−4.9). ALIGNED adds little (+0.4).
  - **Post-hoc split** (`out/posthoc_daydol.json`). BTC: IS +4.4 [+1.2, +7.6], OOS **+5.5 [+1.4, +9.6]**. Futures (NQL, ES, SI, CL): IS −0.7 [−5.7, +4.1], OOS **+0.4 [−5.3, +6.0]**.
  - At L = 2 / 5 the pattern repeats. BTC OOS +5.0 [+1.6, +8.5] and +6.2 [+0.8, +11.8]; futures −3.0 [−7.4, +1.5] and −0.4 [−7.4, +6.5].
  - This is a crypto-specific candidate that was found after the pre-registered test failed. It needs a fresh confirmatory sample before any use.
- **OOS log-loss** of y_up ~ c + r_D + r_4H vs y_up ~ c (IS-fitted, dataset intercepts):
  - DAY −0.12 milli-nats [−0.60, +0.34];
  - SCALP +0.07 [−0.22, +0.36] milli-nats per prediction.
  - Coefficients on the HTF rows are within ±0.04 logit. No incremental information.

### 5.3 Sensitivity

| Variant (OOS Δ, ALIGNED − rest) | DAY-DIR | DAY-DOL | SCALP-DIR | SCALP-DOL |
|---|---|---|---|---|
| L = 2 | −2.1 [−4.3, +0.2] | +2.4 [−0.4, +5.1] | **−2.2 [−3.3, −1.0]** | −0.4 [−1.5, +0.7] |
| L = 3 (primary) | −1.0 [−3.5, +1.6] | +3.7 [+0.5, +6.9] | −1.3 [−2.6, −0.0] | +0.5 [−1.0, +1.9] |
| L = 5 | +0.2 [−2.3, +2.7] | +4.2 [−0.4, +8.9] | −0.5 [−1.8, +0.7] | +1.3 [−0.4, +3.1] |
| DIR horizon 6 / 24 bars | +0.1 [−1.7, +1.9] / −1.2 [−4.8, +2.3] | – | −0.7 [−1.6, +0.2] / −1.8 [−3.5, −0.1] | – |

No variant produces a positive DIR effect. The DAY-DOL sign is stable but its source is BTC (5.2).

### 5.4 Redundancy of timeframe rows (replicates R7-T3 on 13 datasets)

Correlation of ±1 states (bars with all three rows non-zero), median [range]:

- **DAY:**
  - ρ(D, 4H) 0.22 [0.03, 0.39], ρ(4H, 1H) 0.31 [0.25, 0.36], ρ(D, 1H) 0.06 [0.05, 0.13];
  - **n_eff (equal weights) 2.14 [1.94, 2.45] of 3**;
  - P(all agree) 0.44 vs 0.28 under independence with the observed marginals.
- **SCALP:**
  - ρ(1H, 15m) 0.25, ρ(15m, 5m) 0.36, ρ(1H, 5m) 0.08;
  - **n_eff 2.03 [2.01, 2.12]**;
  - P(all agree) 0.43 vs 0.25.
- **State changes per 100 chart bars:**
  - DAY: chart 3.1-4.0, 4H 0.85-1.19, D 0.08-0.15 (a D flip roughly every 3-5 weeks);
  - SCALP: 15m 1.0-1.3, 1H 0.22-0.33.

---

## 6. Results L: provisional and leaked HTF reads

Each HTF row's own call is scored on DIR (12 bars), excess over the drift-matched baseline, on identical samples (all three reads non-zero), in pp. OOS is shown; IS is within 0.8 pp of OOS in every cell, and within 0.63 pp for LEAK − CONF (`out/mtf_L3.json`; [R10] corrected from "within 0.6 pp").

| Row · feature | n OOS | CONF | DEV (realtime) | LEAK | **LEAK − CONF** | DEV − CONF |
|---|---|---|---|---|---|---|
| DAY · D structure | 41,202 | −0.4 | −0.5 | +1.5 | **+1.9 [+1.4, +2.4]** | −0.1 [−0.3, +0.1] |
| DAY · 4H structure | 41,202 | −1.5 | −1.6 | −0.5 | **+1.0 [+0.8, +1.2]** | −0.0 [−0.2, +0.2] |
| DAY · D candle direction | 41,150 | −0.9 | −2.1 | +17.6 | **+18.5 [+16.9, +20.2]** | −1.2 [−3.0, +0.7] |
| DAY · 4H candle direction | 40,971 | −0.9 | −1.4 | +6.0 | **+6.8 [+6.3, +7.4]** | −0.6 [−1.2, +0.1] |
| SCALP · 1H structure | 280,536 | −0.8 | −1.0 | +0.8 | **+1.7 [+1.5, +1.9]** | −0.1 [−0.2, +0.0] |
| SCALP · 15m structure | 280,536 | −0.8 | −0.9 | −0.2 | **+0.7 [+0.6, +0.7]** | −0.0 [−0.1, +0.0] |
| SCALP · 1H candle direction | 278,143 | −1.6 | −0.9 | +14.3 | **+15.9 [+15.3, +16.5]** | +0.7 [+0.1, +1.3] |
| SCALP · 15m candle direction | 276,439 | −1.0 | −0.9 | +3.8 | **+4.8 [+4.6, +4.9]** | +0.1 [−0.2, +0.3] |

**The leak changes the alignment verdict.** The same A statistic (OOS Δ, ALIGNED − rest) computed with the three HTF reads:

| | CONF (honest) | DEV (realtime provisional, causal) | LEAK (backtest artefact) |
|---|---|---|---|
| DAY-DIR | −1.0 [−3.5, +1.6] | −0.8 [−3.4, +1.7] | **+3.1 [+0.6, +5.4]**, p 0.011 |
| DAY-DOL | +3.7 [+0.5, +6.9] | +4.0 [+0.8, +7.1] | +7.1 [+4.2, +10.1] |
| SCALP-DIR | −1.3 [−2.6, −0.0] | −1.4 [−2.7, −0.1] | **+2.0 [+0.9, +3.2]**, p 0.001 |
| SCALP-DOL | +0.5 [−1.0, +1.9] | +0.5 [−0.9, +2.0] | +3.5 [+2.2, +4.8] |

The provisional-but-causal read (DEV) reproduces the honest conclusions; only the leaked read (the provisional HTF bar's *final* value, which a backtest sees and a live chart does not) manufactures an edge.

**Readings:**

- All 8 leak cells are > 0 with CIs excluding 0 (Holm p 0.008 each), as pre-registered. Candle direction leaks 4-18× more than structure.
- **Why so different.** The leak is roughly (the share of the outcome window the unseen part of the HTF bar overlaps) × (how often the feature changes inside one HTF bar). A candle's direction is decided inside the bar and often by the same move the 12-bar outcome measures. A structure state flips rarely (D 0.08-0.15 per 100 bars). The higher row leaks more because one D bar spans 23 one-hour bars and covers the whole 12-bar outcome window.
- This replicates the earlier magnitudes:
  - KB R7-T2b: +1.1 to +2.2 pp for structure, on a different outcome and an earlier period;
  - study pine_eng §2.2: +10 pp for a daily candle-direction read on a 1-ATR race.
- It adds that an honest null (A1, A3) becomes a "significant alignment edge" under the leak. **A passing MTF-alignment backtest is therefore not evidence until the HTF read is proven safe** (repaint audit item).
- **DEV (provisional, causal) gives no gain** for structure. For candle direction it ranges from −1.2 to +0.7 pp, mixed in sign. Showing the developing HTF value in realtime buys nothing measurable and adds intrabar repaint.

---

## 7. Results C: intermarket

### 7.1 C1: lead-lag, out-of-sample predictive value (`out/inter.json`)

OLS r_F(t+1) = a + b·r_F(t) + g·r_L(t), fitted on IS (first 60% of time), tested OOS against the own-lag model. Diebold-Mariano uses HAC (Bartlett) with the HLN correction and is one-sided. Holm is over 10 tests.

| Follower ← leader | TF | n IS / OOS | g (IS) | OOS R²_rel | DM p | Holm p | OOS sign hit: model / own-lag | mean \|Δprediction\| (ticks) |
|---|---|---|---|---|---|---|---|---|
| ES ← NQ | 1m | 51,067 / 32,713 | +0.040 | −0.0009 | 0.78 | 1.00 | 51.6 / 51.3 | 0.08 |
| NQ ← ES | 1m | 51,065 / 32,708 | +0.011 | +0.0003 | 0.13 | 1.00 | 51.7 / 51.6 | 0.07 |
| ES ← NQ | 5m | 10,155 / 6,505 | −0.028 | +0.0004 | 0.23 | 1.00 | 48.8 / 49.8 | 0.11 |
| NQ ← ES | 5m | 10,155 / 6,506 | +0.102 | +0.0013 | 0.17 | 1.00 | 49.9 / 50.8 | 1.23 |
| YM ← ES | 5m | 10,154 / 6,504 | −0.041 | −0.0008 | 0.89 | 1.00 | 48.9 / 49.5 | 0.30 |
| RTY ← ES | 5m | 10,149 / 6,497 | +0.122 | +0.0032 | 0.19 | 1.00 | 51.8 / 49.9 | 0.56 |
| NQ ← BTC | 5m | 125,120 / 82,921 | +0.002 | +0.0001 | 0.016 | 0.16 | 50.8 / 50.8 | 0.18 |
| BTC ← NQ | 5m | 125,583 / 83,228 | +0.048 | +0.0003 | 0.21 | 1.00 | 50.2 / 49.8 | 1.85 |
| NQ ← BTC | 1h | 9,588 / 6,351 | −0.001 | −0.0001 | 0.99 | 1.00 | 52.5 / 52.4 | 0.29 |
| BTC ← NQ | 1h | 10,048 / 6,657 | +0.065 | −0.0012 | 0.93 | 1.00 | 50.9 / 51.3 | 8.95 (BTC tick = $1) |

**No pair passes.** "NQ leads ES" is not even the IS sign at 5m. The best OOS improvement, RTY ← ES at 5m, explains 0.3% of the residual variance, and its sign-hit gain (+1.9 pp) is not significant. For ES and NQ at 1m, the reference changes the prediction by 0.07-0.08 ticks on average, two orders of magnitude below a one-tick spread. This agrees with KB atlas 15 I6 and smt_inter §1.11: tick-scale lead-lag exists but is not usable on bars.

### 7.2 C2: smt_inter's persistent sister-swept state, chronological split (`out/smt.json`, `out/smt_dq.json`)

**What is tested.** smt_inter §2.3 (researcher B) found one cross-asset effect that survived own-path controls: a pooled panel of intact pool-bars, pooled over all dates. While the sister symbol has taken its matching liquidity 2-31 bars ago and the chart's pool is still intact (state sP), the chart's pool is hit within H bars a little more often: Δlogit +0.078 [+0.023, +0.133] (L3 H12). Details of the panel:
- Pairs: ES/NQ, ES/YM, NQ/YM, ES/RTY both ways, GC/SI, 6E/6B and MBT/MET.
- Timeframes: 5m, 15m, 1h. Pools have 0 < d ≤ 4 ATR and age ≤ 300 bars.
- The sister state is known with Pine's one-bar delay.

E11 refits B's own specification (`hit ~ C(dbin)*C(tf) + C(ac) + ret3 + ret12 + vr + nmc + sF + sP + sO`, logit, clustered). The split is chronological, per timeframe at 60% of its date range, with the cut day and the next day embargoed:
- 5m/15m: IS 2026-01-20..03-11, OOS 2026-03-14..04-15;
- 1h: IS 2025-03-24..11-10, OOS 2025-11-13..2026-04-15.

Base rate: 34.9% of OOS pool-bars hit at L3 H12 (51.3% at L5 H30), so +0.1 logit is about +2.3 pp.

| Panel | IS sP Δlogit (n; sP rows) | **OOS sP Δlogit, refit on OOS rows** (n; sP rows) | OOS Δlog-loss of the IS-fitted model, with − without sP (milli-nats per row) | OOS hit of sP rows / IS model without sP |
|---|---|---|---|---|
| **L3 H12 (primary)** | +0.047 [−0.030, +0.125] (233,468; 30,721) | **+0.138 [+0.058, +0.218]**, p 0.0007 (168,321; 19,787) | **−0.115 [−0.187, −0.038]**, p 0.003 | 1.028 |
| L3 H12 placebo (sister shifted 500 bars) | +0.041 [−0.066, +0.147] | −0.035 [−0.168, +0.099] | +0.061 [−0.104, +0.237] | 0.951 |
| L5 H30 (secondary) | +0.065 [−0.042, +0.171] | +0.124 [+0.003, +0.246], p 0.044 | −0.141 [−0.313, +0.028], p 0.051 | 0.999 |
| L5 H30 placebo | −0.038 [−0.168, +0.091] | −0.034 [−0.224, +0.155] | −0.018 [−0.276, +0.235] | 0.963 |
| L3 H12 without YM/RTY 1h | +0.032 [−0.050, +0.114] | +0.128 [+0.044, +0.212], p 0.003 | −0.073 [−0.128, −0.022] | 1.026 |
| L5 H30 without YM/RTY 1h | +0.060 [−0.058, +0.177] | +0.113 [−0.016, +0.242], p 0.085 | −0.109 [−0.277, +0.060] | 0.997 |

Lift by asset class (hit / prediction of a model fitted within the segment on sister-untracked rows; descriptive), L3 H12:

| Segment | index | metals | FX | crypto |
|---|---|---|---|---|
| IS | 1.004 (n 22,586) | 1.123 (6,368) | 0.721 (376) | 1.096 (1,391) |
| OOS | 1.071 (13,283) | 1.051 (1,956) | 1.103 (3,041) | 1.080 (1,507) |

**Data-quality sensitivity** (`e11_c2_dq.py`, `out/smt_dq.json`; added after the primary run, deviations 7 and 10). The panels carry only the UTC day, so the filters work on (symbol, timeframe, UTC day) and are applied after the split is fixed:
- **GCwin** drops GC/SI rows from 2026-03-26 on (GC's declared excluded window). This removes 4,342 of 13,254 OOS metals rows (676 sP rows); IS is unchanged.
- **strict** drops every row on a UTC day on which the chart or the sister has at least one bar the data lab drops under `clean=True` (off-contract, excluded, stale), at the panel's timeframe (5m/15m: flags of the 1m base file; 1h: the 1h file the panel used, i.e. the vendor file for YM, RTY, GC). It removes 13% of IS and 16% of OOS rows: all IS crypto (MET is flagged on 29 of 29 days) and all IS FX (the 6E/6B flagged days fall in early March), 26% of IS metals, 85% of OOS crypto and 9% of OOS index rows.

| Panel | IS sP Δlogit (n; sP rows) | **OOS sP Δlogit, refit on OOS rows** (n; sP rows) | OOS Δlog-loss of the IS-fitted model (milli-nats per row) | Placebo, OOS refit |
|---|---|---|---|---|
| L3 H12, primary (for reference) | +0.047 [−0.030, +0.125] | +0.138 [+0.058, +0.218] | −0.115 [−0.187, −0.038] | −0.035 [−0.168, +0.099] |
| L3 H12, GCwin | +0.047 [−0.030, +0.125] (233,468; 30,721) | **+0.133 [+0.051, +0.214]**, p 0.001 (163,979; 19,111) | −0.109 [−0.185, −0.036], p 0.004 | −0.033 [−0.169, +0.104] |
| L3 H12, strict | +0.018 [−0.067, +0.103] (203,291; 26,635) | **+0.132 [+0.040, +0.225]**, p 0.005 (141,496; 16,277) | −0.044 [−0.082, −0.009], p 0.006 (index and metals rows only; 26,349 unscorable) | −0.040 [−0.183, +0.102] |
| L5 H30, GCwin | +0.065 [−0.042, +0.171] | +0.124 [+0.000, +0.248], p 0.049 | −0.141 [−0.327, +0.035] | – |
| L5 H30, strict | +0.041 [−0.076, +0.158] | +0.088 [−0.044, +0.219], p 0.19 | −0.083 [−0.204, +0.031] | – |

Under the strict filter the OOS lift by class (hit / IS-segment model without the sister term, descriptive) is index 1.070 (n 11,911), FX 1.104 (3,041), metals 1.018 (1,142), crypto 0.908 (183).

**Readings:**
- **The pre-registered criterion is met.** On L3 H12 the sP coefficient fitted on OOS rows alone is +0.138 with a CI excluding 0, and the placebo's OOS CI includes 0. L5 H30 agrees in sign, with its lower bound just above 0. The YM/RTY-1h sensitivity keeps the L3 H12 result.
- **It survives the data-quality filters.** The OOS refit is +0.128 to +0.138 under every filter, with every CI excluding 0, and every placebo stays null. The IS-fitted model still lowers OOS log-loss under the strict filter, on index and metals rows only. The secondary L5 H30 loses significance under the strict filter (+0.088, CI includes 0). The weak link is unchanged and slightly worse: the IS coefficient, never significant, falls to +0.018 under the strict filter.
- [R10 correction] **The OOS rows are not fresh data.** smt_inter found the state, and chose its 2-31 age bucket from finer age bins (§2.3 of the study), on all dates. The rows of E11's OOS window are 40.4% of the rows B fitted (37.8% of the state rows). Refitting B's model on exactly E11's IS + embargo + OOS rows gives +0.0777 [+0.023, +0.133], the study's number (`r10/out/r10b_c2.json`). The discovery estimate is therefore a mixture of a null earlier 60% (+0.047) and a strong later 40% (+0.138). The split confirms that the sign holds in both parts of that sample. It cannot confirm the effect on data the discovery never saw. Item C2 of the R10 section has the details.
- **It is also an out-of-sample prediction relative to E11's IS fit, but a tiny one** ([R10]: within the discovery sample, see above). The model fitted on IS rows only, with its small IS coefficient (+0.047), lowers the OOS log-loss by 0.115 milli-nats per pool-bar (CI excludes 0). That is under 0.02% of the 0.647-nat entropy of a 35% outcome. In hit-rate terms, OOS pool-bars in the persistent state are hit 2.8% (relative) more often than the IS model without the term predicts, about +1.0 pp. The placebo shows no gain.
- **The sign is stable across the split; the size is not.** IS alone is not significant (+0.047 [−0.030, +0.125]), and the OOS refit is about three times larger. The pooled study value (+0.078) sits between them. By class, index pairs moved from no effect IS (1.004) to 1.071 OOS. FX has almost no IS rows (6E/6B data start 2026-03-08).
  - The OOS window is short on 5m/15m (about 4.5 weeks), so this cannot be read as "the effect is growing".
  - The honest summary: a small, positive, persistent-state effect that held its sign out of sample. The best forward estimate is the IS-fitted value, not the OOS refit (which was estimated on the test period itself).
- **Size in practice**:
  - +0.047 logit ≈ +1.1 pp at a 35% base;
  - +0.078 (study, pooled) ≈ +1.8 pp;
  - +0.138 (OOS refit) ≈ +3.1 pp.
  - It refines the probability of reaching one specific pool. It is not a direction forecast: C1 and C3 found no directional value in the reference symbol.
- smt_inter's fresh (age 0-1) sister effect is explained by the chart's own path. That does not change: the fresh-state coefficient sF is again null in both segments (IS −0.043 [−0.114, +0.027], OOS +0.033 [−0.061, +0.127]). SMT at a sweep is re-tested in §7.6.

### 7.3 C3: reference-symbol structure agreement

Same construction as A, with the reference's chart-TF structure state as the "row"; DIR outcome, OOS:

- **1h (NQ ref ES, ES ref NQ, 2025-03..2026-04):** Δ(agree − disagree) **−2.0 pp [−7.0, +3.1]** (IS −4.8 [−9.6, +0.3]); agreement on 85% of bars.
- **5m (NQ, ES, YM, RTY charts, 2026):** **+2.5 pp [−3.2, +8.7]** (IS +4.1 [−0.3, +8.6]); agreement 84-87%.
- Holm p 0.77 for both. **Not supported.**

Sister states agree on about 85% of bars, so "disagreement" is a rare state with wide CIs, and its sign differs between 1h and 5m.

### 7.4 C4: correlation stability

Log returns between consecutive aligned bars only. Columns:
- iid = Fisher-z 95% CI;
- block = moving-block bootstrap with 24-bar blocks;
- ratio = block CI width / iid CI width;
- W100 = non-overlapping 100-bar windows (p10 / p50 / p90 and % of windows with the opposite sign);
- sd z = standard deviation of window Fisher-z (iid value 0.102);
- CUSUM = constancy test on EWMA-standardised cross-products (HAC, Kolmogorov p);
- Q = heterogeneity of quarterly or monthly z with block-bootstrap SEs.

| Pair | n | Pearson / Spearman | iid CI → block CI (ratio) | W100 p10 / p50 / p90, % opp | sd z | CUSUM p (max at) | Q (df), p |
|---|---|---|---|---|---|---|---|
| BTC-NQ 1h, 2022-12..2025-12 | 16,706 | +0.391 / +0.323 | [0.378, 0.404] → [0.366, 0.418] (2.0) | 0.16 / 0.39 / 0.57, 1% | 0.204 | **0.0004** (2024-04) | 135.6 (11), **1e-23** |
| BTC-NQ 5m, same | 208,812 | +0.342 / +0.277 | (3.2) | 0.05 / 0.27 / 0.55, 5% | 0.224 | **8e-11** (2024-12) | 658 (12), 3e-133 |
| NQ-ES 5m, 2026 Q1 | 16,723 | +0.957 / +0.948 | (4.4) | 0.92 / 0.96 / 0.98, 0% | 0.297 | 0.63 | 6.1 (3), 0.11 |
| ES-NQ 1h vendor, 2025-03..2026-04 | 5,989 | +0.966 / +0.939 | (5.9) | 0.89 / 0.95 / 0.98, 0% | 0.365 | 0.996 | 27.0 (4), 2e-5 |
| ES-YM 5m | 16,721 | +0.906 / +0.868 | (9.3) | 0.77 / 0.91 / 0.97, 0% | 0.399 | 0.43 | 38.8 (3), 2e-8 |
| ES-RTY 5m | 16,710 | +0.879 / +0.834 | (7.6) | 0.70 / 0.87 / 0.94, 0% | 0.360 | 0.40 | 48.1 (3), 2e-10 |
| NQ-RTY 5m | 16,710 | +0.814 / +0.774 | (7.1) | 0.62 / 0.82 / 0.92, 0% | 0.350 | 0.26 | 38.0 (3), 3e-8 |
| NQ-YM 5m | 16,721 | +0.798 / +0.762 | (8.3) | 0.55 / 0.81 / 0.93, 0% | 0.389 | 0.24 | 23.5 (3), 3e-5 |
| YM-RTY 5m | 16,710 | +0.866 / +0.815 | (8.5) | 0.67 / 0.86 / 0.94, 0% | 0.356 | 0.50 | 25.3 (3), 1e-5 |
| ES-GC 5m (1m-derived, to 03-26) | 12,878 | +0.310 / +0.259 | (4.7) | 0.01 / 0.25 / 0.46, 10% | 0.202 | **1e-4** (03-09) | 13.6 (2), 0.001 |
| ES-CL 5m | 16,521 | −0.446 / −0.245 | (9.3) | −0.65 / −0.24 / +0.22, 31% | 0.401 | 0.009 | 201 (3), 2e-43 |
| GC-CL 5m | 12,876 | −0.086 / +0.023 | (5.3) | −0.29 / +0.07 / +0.29, 65% | 0.254 | 1e-8 | 34.2 (2), 4e-8 |
| ES-CL 1h vendor, 2025-06..2026-04 | 4,304 | −0.267 / −0.074 | (3.8) | −0.64 / +0.06 / +0.29, 53% | 0.395 | 5e-9 | 139 (4), 4e-29 |
| ES-SI 1h vendor, 2025-03..2026-04 | 5,973 | +0.245 / +0.256 | (2.2) | −0.02 / +0.25 / +0.54, 12% | 0.273 | 0.004 | 38.1 (4), 1e-7 |

The 1h versions of the 2026 pairs agree (`out/inter.json`). Readings:

- **BTC-NQ (new, 3 years).** Quarterly ρ: 2023Q1 0.44, 2023Q2-2024Q1 0.19-0.29, 2024Q2-Q4 0.36-0.43, 2025Q1-Q2 0.49-**0.61**, 2025Q3 0.43, 2025Q4 0.50.
  - Quarterly 95% CIs are about ±0.06-0.10, so the swings are real.
  - A weight fitted on one year would be wrong the next.
  - On 10% of 100-hour windows ρ is below 0.16.
- **Index complex.** The sign never flips. The magnitude is not constant at the monthly scale (Q rejects for 5 of 6 index pairs at 5m), but the CUSUM finds no single break. The p10 of the 100-bar windows stays ≥ 0.55 (5m) and ≥ 0.63 (1h).
- **Cross-asset (ES-GC, ES-CL, GC-CL, ES-SI).** These are unstable in sign. ES-CL Pearson −0.45 vs Spearman −0.25 shows the KB's jump-bar effect again. 31-65% of windows flip sign for the CL pairs.
- **The iid Fisher interval is 2.0-9.3× too narrow.** Never display it as the uncertainty.
- **R7-T1 re-check (the YM/RTY vendor 1h files are now excluded):**
  - Same 13 months: ES-YM 0.887 (raw, which is what R7-T1 read) vs **0.915** (clean), W100 p10 0.61 vs 0.67. ES-RTY 0.856 vs **0.874**, p10 0.56 vs 0.61.
  - On the 2026 window, raw, clean and 1m-derived agree to 0.001.
  - The off-contract prints biased R7-T1's ES-YM and ES-RTY full-sample ρ **down by about 0.02-0.03** and made the windows look more dispersed. The qualitative KB conclusion (stable sign, dispersion beyond iid) is unchanged.

### 7.5 C5: misalignment and staleness of the reference (`out/c5.json`; common coverage window only)

| Chart / ref | TF | Bars without a same-time ref bar | of which 1-4 bars stale | 5-59 | ≥ 60 | Max stale | Weekday / weekend / US holiday |
|---|---|---|---|---|---|---|---|
| NQ / ES, ES / NQ | 1m | 0.00-0.01% | all | 0 | 0 | 1 | – |
| ES / YM | 1m | 0.67% | 0.67% | 0 | 0 | 5 | 0.67% / 0.4% / 4.8% |
| ES / RTY | 1m | 1.32% | 1.32% | 0 | 0 | 6 | 1.32% / 1.4% / 4.5% |
| ES / 6E | 1m | 1.97% | 1.92% | 0.05% | 0 | 15 | 1.98% / 1.3% / 12.8% |
| ES / GC | 1m | 0.73% | 0.48% | 0.18% | 0.07% | 104 | – / – / 0.5% |
| ES / CL | 1m | 2.63% | 1.47% | 0.06% | 1.10% | 2,943 (Good Friday 2026, CL closed 3 days) | 2.65% / 1.1% / 37.9% |
| ES / CL | 1h vendor | **12.3%** | 0.3% | 2.2% | 9.8% | 506 h (CL vendor holes of 10.0, 7.0, 4.1 and 3.1 days) | – |
| ES / SI | 1h vendor | 0.26% | 0.05% | 0.21% | 0 | 17 | – |
| NQ / BTC | 1m-1h | 0.00-0.08% | – | – | – | 14 h (a gap in the Bitstamp BTC file) | – |
| **BTC / NQ** | 1h | **32.6%** | 5.1% | 27.3% | 0.3% | 73 h | **weekday 7.1% / weekend 96.6% / holiday 37.6%** |
| BTC / NQ | 1m / 5m | 32.5-32.7% | 0.2-1.0% | 2.7-4.7% | 27-30% | 3 days (Good Friday weekend), 1.2 days (Christmas) | weekday 6.9-7.2% / weekend 96.6% |

Readings:

- Inside one CME complex, a reference bar is essentially always present.
- Thinner references (YM, RTY, 6E, GC) miss **0.5-2%** of 1m bars. Those are minutes with no trade: Pine carries the last value forward (gaps_off), so the reference is 1-4 minutes stale. These gaps cluster at 03-05 UTC.
- Products with different holiday schedules (CL on Good Friday) and vendor holes (CL 1h) produce multi-day staleness that a naive `request.security` would hide.
- A crypto chart with an equity-index reference has **no fresh reference on a third of its bars**: weekends, the daily CME halt and Friday after the close.

### 7.6 C6 (addendum): SMT divergence at a liquidity sweep, chronological split (`e11_c6.py`, `out/c6.json`)

**What smt_inter found** (§1.1, §2.2; A's events, B's re-analysis). The chart sweeps (trades through) a confirmed pivot; "SMT" if the sister has not taken its time-matched twin by the decision bar, "joint" if it has. Pooled over all dates, the 1-ATR reversal race was 49.7-50.5% after SMT and 50.7-51.0% after joint sweeps. SMT sweeps did take the opposite pool first more often (+0.140 logit raw at L3 H12 g1), but that fell to +0.016 [−0.064, +0.096] once the chart's own overshoot beyond the level (exA: 0.60 ATR for SMT vs 1.06 for joint) and the raid class were controlled. A shallow sweep simply leaves the opposite pool relatively closer.

**What C6 adds** (`prereg_addendum_c6.md`). The same event files (`study/smt_tools/E_*.pkl`) under the C2 split rule: per timeframe at 60% of its day range, 1-day embargo. 5m/15m: IS 2026-01-20..03-11, OOS 2026-03-15..04-15; 1h: IS 2025-03-24..11-10, OOS 2025-11-13..2026-04-15. Model: logit y ~ smt + exA + C(cls) + C(tf) + C(ac), fitted separately on IS and on OOS rows, clustered by asset class × UTC day. Primary: L3 H12, decision one bar after the sweep (g1). Holm over the two outcomes. [R10 correction: this used to say "with the sister read one bar late (Pine-realistic)". It is not: the file's smt/joint label reads the sister through the decision bar itself (a causal same-bar read, since both bars close together, but not `[1]`). 3,523 of the 20,086 "joint" events in the file are joint only because the sister took its twin on the decision bar. With a true `[1]` read the primary is OOS −0.022 [−0.126, +0.083] and −0.065 [−0.206, +0.076], Holm 0.73: still null.]

| Config · outcome | IS β_smt (events; SMT) | **OOS β_smt** (events; SMT) | OOS raw rate: SMT vs joint (Wilson 95%, iid: too narrow, see the note below the table) | OOS Δlog-loss of the IS model, with − without smt (milli-nats) |
|---|---|---|---|---|
| **L3 H12 g1 · reversal race (C6a)** | −0.034 [−0.131, +0.064] (18,306; 7,817) | **−0.074 [−0.182, +0.033]**, p 0.18, Holm 0.35 (13,448; 4,751) | 49.5 [48.1, 51.0] vs 51.0 [50.0, 52.1] | −0.09 [−0.29, +0.11] |
| **L3 H12 g1 · opposite pool first (C6b)** | +0.066 [−0.036, +0.167] (14,411; 6,168) | **−0.061 [−0.191, +0.068]**, p 0.35, Holm 0.35 (10,295; 3,783) | 45.8 [44.3, 47.4] vs 44.1 [42.9, 45.4] | +0.33 [−0.18, +0.82] |
| L5 H30 g1 · reversal race | +0.043 [−0.073, +0.158] | −0.138 [−0.271, −0.005], p 0.042 | 48.8 [47.1, 50.6] vs 51.9 [50.5, 53.4] | **+0.33 [+0.01, +0.66]** (worse; [R10] upper bound corrected from 0.67, exact 0.665) |
| L5 H30 g1 · opposite pool first | +0.119 [−0.040, +0.277] | −0.133 [−0.318, +0.051] | 42.2 [40.2, 44.1] vs 43.5 [41.9, 45.2] | **+1.33 [+0.03, +2.75]** (worse) |
| L3 H12 g0 · reversal race | −0.017 [−0.104, +0.070] | +0.005 [−0.109, +0.120] | 50.1 [48.9, 51.4] vs 50.9 [49.7, 52.0] | +0.01 [−0.12, +0.13] |
| L3 H12 g0 · opposite pool first | −0.014 [−0.115, +0.086] | −0.002 [−0.144, +0.140] | 39.2 [37.9, 40.6] vs 37.1 [35.8, 38.3] | +0.01 [−0.11, +0.14] |
| L3 H12 g0 placebo (sister shifted 500) · reversal | −0.214 [−0.383, −0.045] | −0.022 [−0.230, +0.187] | 51.8 vs 52.3 | – |
| L3 H12 g0 placebo · opposite pool | +0.005 [−0.216, +0.226] | −0.084 [−0.336, +0.168] | 40.6 vs 42.5 | – |
| L3 H12 g1 **unadjusted** (no exA, no class) · opposite pool | **+0.181 [+0.083, +0.279]** | +0.087 [−0.051, +0.224] | (as C6b) | +0.18 [−1.44, +1.78] |

Sensitivities (L3 H12 g1, adjusted, OOS β_smt): without the YM/RTY 1h pairs, reversal −0.069 [−0.181, +0.044] and opposite pool −0.098 [−0.233, +0.038]; without GC's excluded window, −0.086 [−0.196, +0.023] and −0.070 [−0.203, +0.063]. [R10 fix] Researcher A's event builder, unlike B's panel builder, did not skip metals at 1h, so 1,126 events (446 OOS) were built from the corrupt GC 1h vendor file. Without them (`noGC1h`, now in `e11_c6.py`): −0.082 [−0.193, +0.028] and −0.057 [−0.190, +0.077]. With every data-quality filter at once (`allDQ`): −0.087 [−0.204, +0.031] and −0.101 [−0.245, +0.043]. Neither IS-fitted model improves OOS log-loss.

[R10 note on the raw rates] One chart sweep appears once per sister (ES with NQ, YM and RTY), so the 13,448 OOS reversal events are about 9,350 distinct sweeps, and sweeps cluster by day. Asset class × day cluster-bootstrap CIs: reversal SMT 49.5 [47.5, 51.6] vs joint 51.0 [48.5, 53.6], difference −1.5 pp [−4.3, +1.3]; opposite pool SMT 45.8 [43.1, 48.6] vs joint 44.1 [40.5, 47.9], difference +1.7 [−1.9, +5.4]. The model coefficients above already use clustered SEs.

**Readings:**
- **Neither primary test passes; both OOS coefficients are negative.** Out of sample, an SMT sweep reverses slightly *less* often than a joint sweep (49.5% vs 51.0%), and no configuration shows a positive OOS coefficient with a CI excluding 0.
- **The raw "SMT → opposite liquidity" tilt is real but geometric.** Unadjusted, it is significant in IS (+0.181) and halves OOS (+0.087, CI includes 0). Adjusted for the chart's own overshoot and raid class it is +0.066 IS and −0.061 OOS. This confirms B's explanation out of sample: the engine already sees the overshoot without a second symbol.
- **At L5 H30 the noise points the other way.** SMT sweeps continued more often OOS (−0.138, raw p 0.042, one of 12 secondary OOS coefficients, not significant after any correction), and the IS-fitted SMT term made OOS log-loss significantly *worse* on both outcomes. A model that learned "SMT means reversal" from IS data would have lost accuracy.
- **The placebo is a weak control in this design.** With the sister shifted 500 bars, almost every sweep is "SMT" (10,893 of 11,758 IS events) and the few remaining "joint" events are a selected group, which explains the IS placebo coefficient of −0.214. The OOS placebo is null.
- **FX subgroup.** smt_inter flagged "FX: SMT continues more" as noise. It appears again OOS (reversal: SMT 46.2% vs joint 55.1%, n 1,790), but the 6E/6B data start 2026-03-08, so the study's FX events lay almost entirely inside this OOS window. This is not an independent replication. It is recorded, not used.

---

## 8. Multiple testing and variants tried

| Family | Tests | Correction | Surviving |
|---|---|---|---|
| A primary | 4 | Holm | 0 |
| A per-dataset Δ (secondary) | 26 | BH | 1: SCALP-DIR-BTC **negative** (q 0.026) |
| A other secondary (A−O, chart alone, horizons, log-loss, rows alone, L = 2/5) | 26 | BH | 8, all "chart or rows below baseline" or negative alignment, plus DAY-DOL A−O +5.3 (q 0.045, BTC-driven) |
| L leak | 8 LEAK − CONF + 8 DEV − CONF | Holm / BH | 8 of 8 LEAK (all positive, Holm 0.008). DEV: 1 small (+0.7, q 0.048) |
| C1 lead-lag | 10 | Holm | 0 |
| C2 sister state | 1 primary (L3H12 OOS) + placebo + L5H30 (+ placebo) + 2 pre-registered sensitivities + 2 data-quality filters × 3 panels (added) | none beyond the stated pass rule (a single primary) | primary passes (p 0.0007); placebos null; L5H30 p 0.044; all 3 L3H12 sensitivities (no YM/RTY 1h, GCwin, strict) keep a CI excluding 0 (p ≤ 0.005); L5H30 strict p 0.19. [R10] All of this is inside smt_inter's discovery sample (§7.2) |
| C3 reference agreement | 2 | Holm | 0 |
| C6 SMT at a sweep (addendum) | 2 primary (reversal, opposite pool; L3H12 g1) + 12 secondary OOS coefficients (L5H30, g0, placebo, 2 data-quality filters, unadjusted; × 2 outcomes) | Holm over the 2 primaries | 0; both primary OOS coefficients negative; 1 secondary raw p < 0.05, **negative** (L5H30 reversal) |
| Post hoc | 6 (futures / BTC × L 2, 3, 5) | reported as exploratory | BTC 3/3 OOS positive, futures 0/3 |

Variants: 1 structure definition × 3 pivot lengths, 3 DIR horizons, 2 outcomes, 3 HTF reads, 2 HTF features; C2 × 3 data filters; C6 × 7 event sets/specifications. In total about 175 inferential statistics were computed (about 120 in families A, L, C1-C5; 18 in the C2 data-quality runs; 38 in C6). Every one is in `out/*.json`.

---

## 9. Design implications

### 9.1 MTF weight in the decision engine
- **Directional Bias Score: MTF agreement weight = 0.** A1 and A3 fail; A3 is even negative. The pre-declared rule therefore withholds a positive weight. No HTF row has positive excess on its own either.
- **DOL ranking: no default HTF-opposition term for futures.** On BTC, both HTF rows opposing the chart lowered the bias-side target hit by about 4-6 pp OOS (post hoc). That is a **candidate** for a crypto-only live-ledger test (spec 15 calibration), not a shipped weight. Roughly, it would be a logit shift of about −0.2 when both HTF rows oppose, to be estimated live and kept only if the ledger confirms it.

### 9.2 How confidence should be reduced when timeframes disagree (the formula)

**The pre-declared rule fails to apply.** It sets λ from the ratio of the MIXED/OPPOSED excess to the chart call's own excess. That ratio is undefined because the chart call's own OOS excess is negative in all four cells (DAY-DIR −2.4, DAY-DOL −2.0, SCALP-DIR −1.5, SCALP-DOL −0.5 pp). The level table (5.2) also shows that OPPOSED is *not* worse than ALIGNED for direction (−1.0 vs −2.9; −0.6 vs −2.3). The measured accuracy-based reduction is therefore **λ = 0**.

The formula to implement (separating consensus from probability):

- Rows k (chart plus HTF rows), states s_k ∈ {−1, 0, +1} from **CONF** reads only.
- Data quality q_k ∈ [0, 1]:
  - q_k = 0 while a row warms up, when its HTF ≤ the chart TF, when the request returns na, or when the HTF value is older than one HTF bar;
  - otherwise q_k = 1.
- Weights w_k equal (no row earned more).
- **Consensus toward the chart call c:** A_c = c · Σ_k w_k q_k s_k / Σ_k w_k q_k, in [−1, 1].
  - 1 = ALIGNED;
  - −1 = OPPOSED;
  - with three equal rows and all non-zero, A_c ∈ {1, 1/3, −1/3, −1}.
- **Effective rows (display):** n_eff = (Σ w_k q_k)² / Σ_j Σ_k w_j q_j w_k q_k ρ_jk.
  - Priors from §5.4: ρ(top, mid) = 0.22, ρ(mid, chart) = 0.31, ρ(top, chart) = 0.06 (DAY); 0.25 / 0.36 / 0.08 (SCALP).
  - These give n_eff ≈ 2.1 / 2.0 of 3. Show "consensus X over about 2 effective timeframes", never a percentage.
- **Directional Bias Score:** D_final = D_chart × m_MTF with **m_MTF = 1 + λ·A_c and λ = 0**. No MTF term enters the score or any probability.
- **Signal state (the spec's "reduce confidence or remain neutral"):**
  - BALANCED emits NEUTRAL when A_c = −1 (all available HTF rows oppose).
  - FAST ignores MTF.
  - Measured cost/benefit OOS: this removes 21-22% of chart-signal bars whose excess was −1.0 (DAY) and −0.6 pp (SCALP), versus −2.9 and −2.3 for ALIGNED bars. **It does not improve accuracy.** Document it as a conservative product choice ("do not trade against both higher timeframes"), not as an edge.
- The HTF developing value (DEV) may be **displayed** with a "provisional" tag. It must never feed A_c, alerts or scores (§6: no gain, repaints).

### 9.3 Repaint and red-team items
- HTF state must come from `request.security(sym, htf, expr[1], lookahead = barmerge.lookahead_on)` (KB atlas 14 F2/F3; E14 prototype P6, prefix-identical). This is required, not optional: §6 shows a leak manufactures a significant "alignment edge" out of a null.
- E11's CONF used the clock-based "fresh" read: the completed HTF bar is used from its last chart bar on, one chart bar earlier than `[1]`. Both are causal; they differ only on that last chart bar (1 of 23 chart bars per D bin, 1 of 4 per 4H bin on a 1h chart). Given the nulls in §5, this does not change any conclusion. [R10 computed it rather than assuming it. Under the `[1]` read the HTF rows differ from CONF on 0.14-1.2% of chart bars, and the primaries become A1 −1.0 [−3.6, +1.6], A2 +3.7 [+0.4, +6.8] (p 0.033), A3 −1.3 [−2.6, +0.0] (p 0.051), A4 +0.5 [−1.0, +1.9]; Holm 0.99 / 0.13 / 0.15 / 0.99, so 0 of 4 pass.]
  - In Pine the fresh read needs an "early-final" test (`time_close == time_close(htf)`). E14 (R-12) could not verify it offline, because PineTS returns the HTF bar's open for `time_close(htf)`.
  - **Ship `[1]` + `lookahead_on` as the default**, with E14 P6's "HTF time change" rule for new-period detection (`timeframe.change("240")` disagreed with the request on 1,693 of 1,699 checks in E14).
  - Offer the fresh read only after it has been verified on TradingView.
- Add to APEX_REPAINT_AUDIT / red team:
  - (a) the prefix test of `test_e11_prefix.py` ported to PineTS (0 mismatches for CONF, > 0 for a deliberately leaked build);
  - (b) a "too-good HTF" alarm. If an HTF-candle-direction feature shows > +4 pp excess at a 12-bar horizon, treat it as a probable leak. Honest values here were −0.9 to −1.6.

### 9.4 Intermarket: weight or display?
- **Display-only** for rolling correlation, lead-lag and reference-structure agreement (C1 and C3 fail; C4 unstable). **Weight 0** for any intermarket term in the Directional Bias Score and the signal state.
- **SMT divergence at a sweep: weight 0 everywhere** (C6 fails; both OOS coefficients negative). It stays out of D, the signal state and the raid classification, and gets no PoT term. smt_inter SMT-5 stands: "SMT" may be shown as a label and recorded in the ledger (SMT-3's SMT-vs-joint race), and a reversal reading is unlocked only if the user's own ledger shows SMT-REV − JOINT-REV > 0 with z ≥ 2.5. The reason code should say what the evidence says: "SMT: sister did not confirm; historically no reversal edge (OOS 49.5% vs 51.0%)".
- **One small weight is earned: the persistent sister-swept PoT shift** (study SMT-4, C2 passed). The pre-declared rule allows a non-zero weight only for a term whose test passed, so this is the only one. [R10] The rule is met as written, but the test ran inside the discovery sample (§7.2). Ship the term as **provisional**:
  - its label in the Terminal and in APEX_STATISTICAL_VALIDATION should say "provisional, not yet confirmed on fresh data";
  - the ledger's sign guard below is the operative protection;
  - re-run C2 unchanged on bars after 2026-04-15 before the evidence grade is raised.

  Implementation:
  - **Where.** Only in the Buy-/Sell-Side Draw scores and the active target's PoT. Not in D, not in the signal state, not in the raid classification (smt_inter SMT-5 stands).
  - **When.**
    - The chart pool is intact.
    - Its twin on the reference was traded through 2-31 chart bars ago. The reference is read with `[1]` + `lookahead_on`.
    - The reference is fresh: q_ref = 1, i.e. its last bar is < 5 chart bars old (§7.5).
    - Ages 0-1 (fresh sweep) contribute **0**: sF is null in both segments (§7.2) and in the study.
    - Ages 32-47 taper linearly to 0. This is smt_inter's `f_sisW` design choice, not tested here (sO is null).
    - Intraday chart TFs only (5m-1h, the tested range).
  - **Size.** PoT_logit += β · f_sisW(age) · q_ref, with **prior β = +0.05**. That is the IS-fitted coefficient, the value whose OOS log-loss gain was validated, and about +1 pp at a 35% base. It is deliberately below the study's pooled +0.08 and the OOS refits (+0.13 to +0.14 under every data filter). Across the data-quality variants the IS estimate ranges from +0.018 (strict) to +0.047, so 0.05 is the top of the IS range, not a conservative floor; the ledger guard below matters. Clamp the live estimate to [0, +0.15].
  - **Calibration.** Spec §15 ledger: re-estimate β on the user's own symbol pair from resolved pool outcomes, offset by the engine's own PoT logit.
    - Combine it with the prior by precision weighting: β_live = (β_prior/0.04² + β̂/se²) / (1/0.04² + 1/se²). Here 0.04 is the IS standard error, from about 30,000 state pool-bars.
    - A single chart cannot resolve a 0.05 effect quickly. On 5m it takes many months of resolved state bars for se to approach 0.04. The ledger is mainly a guard against a sign reversal: switch the term off if β̂ < 0 with its 95% CI excluding 0.
    - Show the live β, its se and n in the Terminal.
  - **Score.** As study SMT-4: multiply the pool score by clamp(1 + 0.5 · β · f_sisW, 0.95, 1.10). At β = 0.05 that is ×1.025: it breaks near-ties only.
  - **Default.** On when the chart has a default reference (§9.5) and the request resolves; otherwise silently off (q_ref = 0, contribution exactly 0, Terminal shows "n/a").
- Correlation display: rolling W = 100 ρ (Spearman-like robust variant per KB I3), sign and stability status. Do not show an iid Fisher-z band; it is 2-9× too narrow. If a band is needed, widen it by the measured dispersion ratio (sd z / 0.102 ≈ 2-4).
- Data quality (spec 13.2): q_ref = 0, so the module returns na and contributes nothing, when:
  - the reference's last bar is ≥ 5 chart bars old (closed market, halt, holiday, vendor hole), or
  - fewer than 100 aligned bars are in the window.
- A 1-4-bar staleness (thin minutes; 0.5-2% of 1m bars for YM, RTY, 6E, GC, CL) is tolerated but flagged.

### 9.5 Default reference symbols
Rule (pre-declared): a same-complex sister with rolling W100 p10 ≥ 0.5, no sign flips, and fresh on ≥ 95% of chart bars.

| Chart | Default ref | Evidence |
|---|---|---|
| ES | NQ | ρ 0.96, p10 0.92 (5m) / 0.89 (1h, 13 months); 0.00% missing |
| NQ | ES | same |
| YM | ES | 0.91, p10 0.77; ES ref fresh on 99.99% of YM bars |
| RTY | ES | 0.88, p10 0.70 |
| GC | SI | KB atlas 15 R7-T1d (15m: 0.80, p10 0.69, inside fat-tail nulls); not re-tested here |
| 6E | 6B | KB R7-T1d (0.88, p10 0.82) |
| CL | **none** (user-configurable) | ES-CL and GC-CL flip sign in 31-65% of windows |
| BTC | **none by default**; ETH if available (KB T1d MBT-MET 0.87, 5 weeks) | BTC-NQ ρ 0.39 with quarterly 0.19-0.61 (p10 0.16), and NQ is stale on 33% of BTC bars |

### 9.6 What this changes in the knowledge base
- Atlas 14 F8 (agreement): the KB's exploratory null is now a pre-registered OOS null on new periods. The "all three agree" sign is negative on CME in both studies and positive on BTC only for target races.
- Atlas 14 F2 (leak): add the flip result. Add candle-direction leak sizes of +4.8 to +18.5 pp.
- Atlas 15 I4 (correlation): add BTC-NQ quarterly instability and the R7-T1 YM/RTY contamination note (ρ biased about 0.02-0.03 low).
- Atlas 15 I6 (lead-lag): now an OOS predictive null.
- Atlas 15 / study smt_inter grade for the persistent sister state: ~~from "weak (pooled, no split)" to "weak-to-moderate: sign confirmed out of sample and robust to data-quality filters, size unstable"~~ [R10 correction] **stays "weak"**. The sign is the same in the earlier 60% and the later 40% of the discovery sample. The later part carries the effect, and the effect is robust to the data-quality filters. But no data unseen by the discovery has been tested, and the earlier 60% alone is null. Record the IS / OOS / pooled triplet (+0.047 / +0.138 / +0.078) rather than a single number. Note IS +0.018 under the strict data filter, and that the pooled +0.078 is exactly the fit on the union of E11's IS, embargo and OOS rows.
- Atlas 15 / study smt_inter grade for "SMT at a sweep predicts reversal": from "against, moderate" (pooled) to **"against, moderate-to-strong: null under a pre-registered time split, both OOS coefficients negative, the raw next-liquidity tilt explained by the chart's own overshoot out of sample"**.

---

## 10. Caveats

- **One bias definition** (close-rule BOS with symmetric pivots). EMA-slope or swing-sequence biases were not tested here (E2 and E9 cover EMA-type trend proxies).
- **Accuracy only, no costs.** All effects are hit-rate excesses. None was large enough to warrant a P&L test.
- **CME intraday futures cover only 12 weeks** (2026Q1) for YM, RTY, GC, CL and NQ at 5m. Per-dataset CIs are about ±7 pp. The pooled SCALP and DAY statistics are dominated by NQL (3 years) and BTC (4-8 years). Equal-weight-by-dataset pooling would change the weights but not the conclusion, because no futures dataset shows a significant positive Δ.
- **One chronological 60/40 split per dataset**, not a walk-forward. The OOS periods differ by dataset, from 2023-09 (BTC 1h) to 2026-03 (CME 1m).
- **BTC** is Bitstamp spot, not CME futures. Its D and 4H are UTC blocks, a convention that changes where daily structure forms.
- The CME 4H session anchoring is the data lab's assumption, not checked against TradingView.
- **The drift-matched DIR baseline uses the realised up-share of the same segment.** That is an oracle for drift, so "chart call below baseline" means worse than a random call with the same long/short mix. It does not mean worse than buy-and-hold.
- The pre-registration was written and run by the same agent; the hash is local, with no external timestamp.
- **C2** reuses researcher B's panels, which were built from the raw smt_data vendor files. Those include the now-excluded YM and RTY 1h vendor series and GC's thin-contract tail. The sensitivities without them are in §7.2. The data-quality filters work at the day level (the panels carry no bar times), so a flagged bar removes its whole UTC day; the strict filter therefore also removes nearly all crypto rows.
- [R10] **C2's and C6's OOS rows were part of the study's discovery samples.** smt_inter fitted its pooled Q1 and Q2 models on all dates (2026-01-20..04-15 intraday; 1h from 2025-03-24). E11's OOS windows are therefore not data the hypotheses had never seen. For C2 (which passed its rule) the result is a within-sample split, not a confirmation (§7.2). For C6 (null) this bias would have favoured finding an effect, so the null stands.
- **C2's and C6's OOS periods are short on intraday timeframes.** For 5m/15m it is 2026-03-14..04-15 (about 4.5 weeks); for 1h it is 2025-11-13..2026-04-15. The asset-class mix also differs between IS and OOS: FX (6E/6B) starts 2026-03-08, so it is almost entirely OOS.
- **C6** was pre-registered on the second resumption, after the study's pooled Q1 numbers were known (but before any split-specific number). It reuses researcher A's event files, built from the raw vendor bars (same data caveat as C2; the YM/RTY 1h and GC-window sensitivities do not change it). [R10] Unlike B's panels, A's files include GC/SI 1h events built from the corrupt GC 1h vendor file. Removing them, or applying all data-quality filters at once, does not change the result (§7.6). The 500-bar placebo is a weak control for SMT-vs-joint comparisons (§7.6).
- **Not tested, for lack of data:** DXY, Treasury yields, market breadth and sector ETFs (spec §12 / ∞ §15). Also not tested: the Swing hierarchy (W/D/4H), because too few weekly swings exist in ≤ 3 years of futures data.

---

## 11. Reproducibility

Python: `scratchpad/venv_E11_mtf_intermarket` (numpy 2.5.5, pandas 3.1.1, scipy 1.18.1, statsmodels 0.15.0, numba 0.68.1). Run from the experiment folder:

```
python test_e11_prefix.py   # no-lookahead proof           -> out/test_prefix.txt
python e11_mtf.py 3         # families A + L (also 2, 5)    -> out/mtf_L{2,3,5}.json, frames_*.pkl
python e11_inter.py         # C1, C3, C4 (C5 first version) -> out/inter.json
python e11_c5.py            # C5 revised                    -> out/c5.json
python e11_smt.py           # C2                            -> out/smt.json
python e11_c2_dq.py         # C2 data-quality sensitivity   -> out/smt_dq.json (resume-aware: keeps finished runs)
python e11_c6.py            # C6 addendum, SMT at a sweep   -> out/c6.json
python e11_flagcheck.py     # HTF completion-flag check     -> out/flagcheck.json
python e11_posthoc.py       # post-hoc DAY-DOL split        -> out/posthoc_daydol.json
python e11_bh.py            # BH / Holm over secondaries    -> out/bh.json
python e11_datacheck.py     # timezone and exclusion checks -> out/datacheck.json
python e11_summary.py       # prints every table above (sections: mtf inter smt smt_dq c6 flag)
# R10 red-team verification (r10/; outputs r10/out/)
python r10/r10_mtf.py       # frame rebuild, independent HTF stream re-impl, A/L recompute, [1] read, panama -> r10_mtf.json
python r10/r10_inter.py     # independent C1 / C4 / C5 / flag shares, CI types, data checks   -> r10_inter.json
python r10/r10_ci.py        # block / cluster CIs for the raw hit rates of 5.2 and 7.6          -> r10_ci.json
python r10/r10_c2.py        # C2 reproduce, cluster-unit robustness, decomposition              -> r10_c2.json
python r10/r10_c2_age.py    # C2 with a pool-age control (not pre-registered)                    -> r10_c2_age.json
python r10/r10_c2_roll.py   # C2 without roll windows (not pre-registered)                       -> r10_c2_roll.json
python r10/r10_c6.py        # C6 reproduce, rebuild of A's Q1 events, true [1] sister read       -> r10_c6.json
python r10/r10b_verify.py A     # 2nd pass: independent A1-A4 code, block-length sensitivity       -> r10b_A.json
python r10/r10b_verify.py ROLL  # 2nd pass: NQL roll jumps, BTC holes                               -> r10b_roll.json
python r10/r10b_verify.py C2    # 2nd pass: C2 rows vs smt_inter's discovery sample, pooled refit   -> r10b_c2.json
python r10/r10b_verify.py MISC  # 2nd pass: BTC hole rows, BTC A3 with week blocks, C5 / leak spot  -> r10b_misc.json
```

Runtime under load (about 40 on 4 CPUs): A + L about 3 min per pivot length; C1-C5 about 3 min; C2 about 30-40 min (cluster-robust logits on about 290-430k rows). On a lightly loaded machine (2026-12-03, run concurrently): the C2 data-quality script with its 3 strict runs 14 min, C6 under 1 min, the flag check under 1 min.

---

## Red-team verification (R10)

R10 ran in two passes. **Pass 1** (`r10/r10_*.py`, 2026-12-03 21:20 to 2026-12-04 09:46 UTC):
- wrote the inline `[R10]` corrections above and the `e11_c6.py` data-quality fix;
- was interrupted by a machine restart before it could write this section;
- left its last job unfinished: the C2 L5H30 run under alternative cluster units (`r10/out/r10_c2.log` stops after L5H30 OOS, and `r10_c2.json` holds L3H12 and its placebo only).

**Pass 2** (`r10/r10b_verify.py`, 2026-12-04):
- did not take pass 1 on trust: it re-read pass 1's outputs against the code, re-ran the prefix test and re-implemented the A family independently;
- added the checks pass 1 lacked;
- wrote this section.

Python: `scratchpad/venv_E11_mtf_intermarket`. Everything R10 adds is a red-team robustness check, not a pre-registered test, and none of it is counted in the §8 total of about 175 statistics.

### R1. What was reproduced

| Item | How | Result |
|---|---|---|
| Pre-registration hashes | `sha256sum` (pass 2) | `prereg.md` aa8b5dc8…eca64 and `prereg_addendum_c6.md` d558865f…c8ac, both identical to `out/prereg*_sha256.txt` |
| No-lookahead prefix test | re-run (pass 1 and pass 2) | 0 causal mismatches, 42 LEAK mismatches; `out/test_prefix.txt` byte-identical to the 2026-11-30 file |
| Frames (all A/L inputs) | rebuilt from the data lab (pass 1) | DAY 103,487 × 28 and SCALP 713,118 × 28: identical in every column |
| HTF reads CONF / LEAK / candle CONF | independent stream re-implementation, 26 dataset × row cells (pass 1) | 0 mismatches in every cell |
| Completion flag | recomputed, 6 cells (pass 1) | fires on 94.5-99.9% of bins, never twice per bin, never off the final bar (as §4) |
| A1-A4 | pass 1 with the E11 library; **pass 2 with independent code** (own drift baseline, own Newton-Raphson logistic for the DOL baseline, own multinomial block bootstrap, seed 2026) | Point estimates and n identical in all 8 IS/OOS cells. Pass 2 OOS: A1 −0.95 [−3.44, +1.61]; A2 +3.75 [+0.65, +6.94], p 0.016; A3 −1.29 [−2.63, −0.06], p 0.034; A4 +0.50 [−0.97, +1.91]. Holm 0.92 / 0.06 / 0.10 / 0.92 vs stored 0.96 / 0.12 / 0.13 / 0.96; the difference is bootstrap seed noise in the tails. 0 of 4 pass either way |
| Leak family (8 LEAK − CONF, 8 DEV − CONF; A with LEAK / DEV) | recomputed (pass 1); Holm values read from `out/bh.json` (pass 2) | all match §6; Holm 0.008 = 16 tests × the 0.0005 p floor |
| L = 2 / 5, DIR H 6 / 24, post-hoc DAY-DOL split, BH secondaries | recomputed (pass 1: `r10_inter.json` SENS, `rerun_posthoc.log`, `rerun_bh.log`) | identical to §5.2-5.3 and `out/bh.json` |
| C1 lead-lag | independent recompute of 5 of 10 pairs: ES←NQ 1m, NQ←ES 5m, RTY←ES 5m, NQ←BTC 5m, BTC←NQ 1h (pass 1) | n, γ, R²_rel and DM p identical |
| C4 BTC-NQ 1h | recomputed (pass 1) | ρ 0.391, quarterly 0.185 to 0.610 |
| C5 BTC / NQ 1h | independent recompute (pass 1); stored JSON read (pass 2) | pass 1's own definition: 32.7% (weekdays 7.3%); stored: 32.61% (7.1%). The difference is the window definition; the report quotes the stored value correctly |
| C2 L3H12 primary, placebo, OOS log-loss | refit (pass 1) | identical to `out/smt.json` (IS +0.047, OOS +0.138, placebo −0.035, ΔLL −0.115 milli-nats) |
| C6 primary | refit (pass 1); A's Q1 events rebuilt from raw bars (48,221 events, every field identical) | identical to `out/c6.json` |
| Timezone | emptiest UTC hour of ES and MBT 5m (pass 1) | 22:00 in Jan-Feb, 21:00 after mid-March, with 0 bars in it: UTC timestamps |

### R2. Leakage and data hunt

| Check | Finding |
|---|---|
| Future pivots | Pivots are usable only from their confirmation bar: i + R in `e11lib` (chart and HTF series). In B's `b_sync.panel`, sampling starts at T + L + 1 and the sister cross must be ≤ s − 1. In A's `smt_study`, events start after confirmation. None found |
| Incomplete HTF bars | CONF uses bin k's state only once the clock says bin k has closed; otherwise it uses bin k − 1. The prefix test and the independent stream agree. LEAK is measured, not used. The `[1]` read was computed rather than assumed (§9.3): the HTF rows differ from CONF on 0.14% (D) / 0.90% (4H) / 0.31% (1H) / 1.23% (15m) of chart bars, and no conclusion changes |
| Centred windows | None. ATR (Wilder), B's `vr`, `hh3` and returns are all trailing |
| Full-sample normalisation | (i) The DIR baseline uses the segment's realised up-share. That is a disclosed oracle (§10), it applies to both sides of Δ, and it is conservative for the signal. (ii) The DOL baseline is IS-fitted. (iii) The C4 EWMA starts from the variance of the first 100 returns: a 100-bar look-ahead in initialisation, in a descriptive measurement only. Negligible |
| Purge and embargo | A purges max(H) = 24 bars before each split. C2/C6 leave two full UTC days between IS and OOS, which covers the longest outcome window (1h, H = 30 bars) |
| i.i.d. CIs on overlapping samples | (i) §5.2 used Wilson intervals: corrected in pass 1. (ii) The §7.6 raw rates used Wilson intervals: corrected in pass 1. (iii) A3 used day blocks for a persistent 1H state: see R3, item A3. (iv) The C2 cluster unit: see R4. C1 uses HAC; C4 shows block CIs |
| Timezones | UTC verified (§3 and pass 1) |
| Roll gaps | (i) The unadjusted vendor futures (ES, SI, CL 1h; ES, NQ, YM, RTY, CL 5m) were Panama-adjusted in pass 1. The chart state changes on 0.05% (DAY) / 0.005% (SCALP) of rows; OOS A1 −0.93, A2 +3.73, A3 −1.26, A4 +0.49. (ii) NQL (back-adjusted, method undocumented) was **not** in that set. Pass 2 checked it directly (`r10/out/r10b_roll.json`). Each of the 8 largest NQL open gaps (1h and 5m) follows a ≥ 49 h weekend closure or the daily halt, and 0 gaps over 3 ATR occur within an hour of the previous bar. On the 23 quarterly roll Thursdays and expiry Sundays in the data, 21 gaps are ≤ 0.4% with mixed signs, whereas an unadjusted calendar roll would add about +0.9% (carry) every quarter. The exceptions are 2025-06-22 (expiry Sunday, **−1.0%**, 2.65 ATR) and 2025-12-11 (−0.5%), both with the opposite sign to a carry roll gap. No systematic roll jumps; at worst one or two quarters affect at most 12 DIR rows each. (iii) C2 without the 7 roll days (pass 1): OOS +0.119 [+0.034, +0.205] |
| GC corruption | (i) The GC 1h vendor file is excluded from A. (ii) B's panels skip metals at 1h (`b_sync.py` line 155, verified). (iii) A's C6 event files did **not** skip it: 1,126 GC/SI 1h events (446 OOS). Fixed in pass 1 (`noGC1h`, `allDQ` in `e11_c6.py`); C6 is still null. (iv) The 1m-derived GC 5m clean series (to 2026-03-26) has 31 consecutive-bar moves > 1% (max 2.86%, p99.9 1.39%); R10 did not investigate them further |
| BTC holes (new, pass 2) | The Bitstamp file has a 13.1-day hole from 2026-09-30 and several 17-28 h holes. 48 (DAY) and 60 (SCALP) OOS DIR rows span a hole. Dropping them: A1 −0.98 [−3.48, +1.60], A3 −1.28 [−2.62, −0.05]. Negligible |
| Undisclosed variants | None found. Every file in `out/` maps to a family in §8. The first C5 version, the interrupted C2-DQ attempt (`run_c2_dq_attempt1.log`, `smt_dq_gcwin_only_backup.json`) and the post-hoc split are disclosed (deviations 2, 4 and 8). `out/c6.json` now holds 9 runs; 2 of them (`noGC1h`, `allDQ`) were added by R10 and are not in the §8 count of 7 |
| Discovery-sample reuse (new, pass 2) | **Found for C2 (and C6).** See R3, item C2 |

### R3. Corrections

Pass 1 (already inline above, marked `[R10]`):
1. **§5.2:** the Wilson intervals on raw hit rates were 2.6-3.6× too narrow and are replaced by block-bootstrap CIs. The Wilson interval for DAY-DIR ALIGNED had excluded 50%.
2. **§6:** "IS within 0.6 pp of OOS" is corrected to 0.8 pp (0.63 for LEAK − CONF).
3. **§2, deviation 6:** "the coarser C2 cluster unit is conservative" is withdrawn; it was checked instead (R4).
4. **§2, deviation 9, and §7.6, item C6:** the addendum said the primary file reads the sister "with Pine's one-bar delay". It does not: in `smt_study.build`, `bTook = u <= s` reads through the decision bar, and `dly` affects only the Q2 events. Relabelled with a true `[1]` read, 3,523 of 20,086 joint events become SMT. OOS reversal −0.022 [−0.126, +0.083], opposite pool −0.065 [−0.206, +0.076], Holm 0.73; the IS-fitted OOS log-loss is about 0. Still null.
5. **§7.6:** GC/SI 1h events built from the corrupt GC 1h vendor file. Code fixed, and both filters were run; still null.
6. **§7.6:** the raw SMT/joint rates had i.i.d. Wilson intervals on events that are duplicated across sisters and clustered by day (13,448 events = about 9,350 distinct sweeps). Cluster-bootstrap intervals were added.
7. **§7.6:** the L5H30 log-loss upper bound is +0.665, so it reads 0.66, not 0.67.
8. **§0, item L:** under the leak, all four primaries would pass the complete pre-registered rule, including Δ_IS > 0 (IS +4.6, +5.9, +1.4 pp, …).
9. **§9.3:** the `[1]` read was computed rather than assumed.

Pass 2 (new):
- **C2 (important).** The report called C2 "supported (small)", said the effect "survives a chronological split", described the IS-fitted model's log-loss gain as "a genuine out-of-sample prediction", and raised the KB grade to "weak-to-moderate". **That overstates it.**
  - smt_inter §2.3 found the persistent state on **all dates** and chose its 2-31 age bucket from finer age bins on the same data.
  - E11's C2 rows are exactly that discovery sample. Refitting B's specification on E11's IS + embargo + OOS rows (416,330) gives sP +0.0777 [+0.023, +0.133], sF −0.007 and sO +0.035: the study's "+ both" row (`r10/out/r10b_c2.json`).
  - E11's OOS rows are 40.4% of the discovery rows (37.8% of the state rows).
  - So the pooled discovery estimate is a mixture of a null earlier 60% (+0.047 [−0.030, +0.125]) and a strong later 40% (+0.138). The time split shows that the sign holds in both parts and that the size is unstable. It cannot show that the effect holds on data the hypothesis was not chosen on.
  - The pre-registered pass rule is still met as written; the flaw lies in the pre-registration, which ignored the overlap.
  - Corrected:
    - §0 verdict: "pre-registered rule met, evidence still weak";
    - the §7.2 readings, the §8 C2 row and the §10 caveat;
    - the §9.4 term: still allowed by the pre-declared rule, but labelled **provisional** until C2 is re-run unchanged on bars after 2026-04-15;
    - the §9.6 KB grade: **stays weak**.
  - The prior β = +0.05 (×1.025 on the pool score) is small enough that, with the ledger's sign guard, shipping it as provisional is acceptable.
  - The same reuse applies to C6. There it would have favoured finding an effect, so the C6 null stands.
- **A3 (minor).** With day blocks for a 5m chart whose 1H state persists for hours to days, the OOS "wrong sign, CI excludes 0" is fragile. With 1-week blocks it is −1.3 [−2.7, +0.2], p 0.086, and with 4-week blocks [−2.9, +0.2], p 0.10. IS stays negative under every block length (−1.8 [−2.6, −1.1] with 1-week blocks). DAY is insensitive to block length: A2 OOS p 0.025 with 4-week and 0.040 with 13-week blocks, Holm 0.10. The per-dataset BTC SCALP-DIR effect (−2.2) survives 1-week blocks ([−3.8, −0.6], p 0.007). Corrected in §0 and §5.1; the verdict is unchanged.
- **Reproducibility (§11):** the pass-2 commands were added.

### R4. Additional robustness (R10's own, not pre-registered)

- **C2 cluster unit** (pass 1, Wald CIs with the stated cluster):
  - OOS, by cluster unit:
    - asset class × day: +0.138 [+0.058, +0.218] (stored);
    - asset class × week: [+0.073, +0.203];
    - week, with t critical values on G = 23: [+0.083, +0.193].
  - IS: [−0.023, +0.118] with asset class × week clusters; [+0.000, +0.094], p 0.048, with week clusters.
  - Coarser clusters *narrow* both intervals. With 23-55 clusters the sandwich estimator tends to be optimistic, so R10 does not rely on the week-cluster IS p.
  - The OOS log-loss gain of the IS-fitted model keeps excluding 0: [−0.188, −0.050] milli-nats with asset class × week clusters, and [−0.165, −0.065] with week clusters.
- **C2 by timeframe, OOS** (asset class × day clusters): 5m +0.111 [+0.006, +0.217]; 15m +0.210 [+0.023, +0.396]; 1h +0.176 [−0.030, +0.382]. Without FX: +0.127 [+0.040, +0.214].
- **C2 with a pool-age control:** IS +0.032 [−0.052, +0.115]; OOS +0.136 [+0.049, +0.223].
- **C2 L5H30 OOS** (pass 1, interrupted after this step):
  - asset class × day clusters: +0.124 [+0.003, +0.246] (= stored);
  - asset class × week: [+0.011, +0.238];
  - week clusters with t_G: [−0.019, +0.268], p 0.085.
- **A under the `[1]` read and Panama adjustment:** see §9.3 and R2. 0 of 4 pass in every variant.
- **A block length:** §5.1 and R3.

### R5. Not verified by R10

- The C2 data-quality runs (`out/smt_dq.json`, §7.2 second table) were not re-run.
- C3 was not recomputed. R10 read its code: the reference state comes from a backward `merge_asof` on the bar-open time, i.e. a same-time read of a bar that closes with the chart bar. That is causal and equals Pine's `lookahead_off`.
- Coverage of the other recomputations:
  - C1: 5 of the 10 pairs;
  - C4: only BTC-NQ;
  - C5: only BTC / NQ 1h;
  - C6: only the primary, the event rebuild, the `[1]` relabel and the two data-quality filters; the L5H30, g0 and placebo secondaries were not recomputed.
- The L = 2 / 5 frames were not rebuilt; their statistics were checked against `out/mtf_L2.json` and `out/mtf_L5.json`.
- The Pine-side early-final test for the fresh HTF read (E14 R-12) remains unverified offline. It is out of E11's scope, and §9.3 already ships `[1]` + `lookahead_on`.

### R6. Verdict: **confirmed with corrections**

- **Confirmed:**
  - The headline nulls (A1-A4, C1, C3, C6) and the leak measurement reproduce exactly. A1-A4 were reproduced with two independent implementations.
  - No lookahead was found in E11's own code: the prefix test, an independent HTF re-implementation and a code read of all three event and panel builders agree.
  - The results survive the `[1]` read, Panama adjustment, the NQL roll check, removal of the BTC hole rows and longer bootstrap blocks.
  - The design conclusions stand:
    - MTF weight λ = 0;
    - HTF reads with `[1]` + `lookahead_on`;
    - the leak alarm;
    - intermarket context display-only for direction;
    - SMT-at-sweep weight 0;
    - the default reference table.
- **Corrected:**
  - Pass 1:
    - the iid intervals on dependent samples (§5.2, §7.6);
    - the mislabelled sister timing in C6;
    - the corrupt GC 1h events in C6;
    - three small numeric or wording errors.
  - Pass 2:
    - **the C2 overclaim.** Its out-of-sample window lies inside the sample that discovered the effect. C2 meets its rule but is not an independent confirmation; the grade stays weak, and the one intermarket weight is provisional pending fresh data;
    - the fragile significance of A3's OOS sign.
- **Residual risks:**
  - C2's short intraday OOS (about 4.5 weeks);
  - the oracle drift baseline (disclosed);
  - the unverified items in R5.
