# rt: Phase 6 research-test runners (gap G10)

`rt` runs the research rows of VALIDATION_PLAN §3.6 that readiness gap G10 covers (P6_READINESS: "RT-1…RT-7
research runners", 3c notes V-3, V-11, V-14), plus the DOL-P rows RT-12…RT-14 that DEV-67 added. It also runs RT-15
(DEV-68, the V-14 row) and the shown-target rows RT-21 (DEV-73, DEV-74) and RT-22 (DEV-74). Every research row is **non-blocking** (VP §3.6). The runner never reports FAIL for them.

Files:

| file | content |
|---|---|
| `rt.py` | CLI, the registry of all twenty-two §3.6 rows, report header, runner plug-in contract |
| `rtcore.py` | data-touch guard, OHLC reader, `Series`, bar maths, the rt pool model, statistics |
| `rt_vol.py` | RT-1 VOL-X11 (Hys-B vs the z-hysteresis axis, DEV-11) |
| `rt_liq.py` | RT-2 LIQ-E3 (DEV-68 merge definition + lineage arm), RT-3 LIQ-E12, RT-4 LIQ-E13, RT-12/13/14 DOL-P1/P2/P4 |
| `rt_cal.py` | RT-5 P3/P4: OE50, gated online Platt, OE50 with m = 50·deff (DEV-68), DEV-61's level-error bound |
| `rt_struct.py` | RT-6 STR-X7 (FIX vs ENG protected rule, whipsaw); STR-X12b NOT RUN |
| `rt_clock.py` | RT-7 E15 D3.3 (HEUR2 + session clock, fresh windows only) |
| `rt_sweep.py` | RT-15 LIQ-E11 / VX-02-4 (post-sweep vs large-bar effect, range-keyed) |
| `rt_dol.py` | RT-21 DOL-H (R-142 against R-19 on SUT-R runs) and RT-22 DOL-HTF (opposed bias rows, matched on distance) |
| `tests/test_rt.py` | 56 known-answer tests on synthetic data |
| `tests/test_rt_dol.py` | 38 known-answer tests of RT-21 and RT-22 on hand-made fixtures and toy walks |

Python: `scratchpad/apexvenv/bin/python -I` (numpy, pandas, scipy). Imports `apex/validation/python/apexstats.py` for
Holm and Wilson.

## Usage

```
PY=/path/to/apexvenv/bin/python
# tests (synthetic only, about 30 s)
$PY -I -m unittest discover -s apex/APEX_TESTS/phase6/rt/tests

# plumbing on three seeded random walks; reads no file; always NOT RUN
$PY -I apex/APEX_TESTS/phase6/rt/rt.py --dry-run --out /tmp/rt_dry/rt.json

# the Phase 6 run (data lab: only in the run itself, VP §2.2)
$PY -I apex/APEX_TESTS/phase6/rt/rt.py --data-lab \
    --series apex/validation/data/<file>.csv,NQ,1h,D1 \
    --series apex/validation/data/<file>.csv,ES,5m,D2 \
    --fresh "ES/5m=2027-01-04:new download, DATA_TOUCH class FRESH" \
    --dumps /path/to/sutr/ES_5m_H60_BALANCED.json.gz,D2 \
    --out apex/APEX_TESTS/phase6/out/rt/rt.json
```

- `--series PATH,SYMBOL,TF[,DS]` (repeatable). CSV, CSV.gz or parquet with a time column (`time`, `ts`,
  `timestamp`, `datetime` or `date`; epoch s or ms or ISO text) and open/high/low/close. SYMBOL picks the root
  (`NQ1!`, `NQ_SK` → NQ) and so the asset class and the CME rules. DS is the plan dataset id (D1…D11).
- `--dumps PATH[,DS]` (repeatable; also `$APEX_RT_DUMPS`, entries separated by `:`): the SUT-R runs RT-21 and RT-22
  read, one per (dataset, TF, H, mode): a `ref/tests/run_plain.py --dump` file or a `--stream-dir` directory. A path
  inside `apex/validation/data/` is refused. DS is the plan dataset id; bars from 2026-12-17 00:00 UTC on are always
  D11, whatever DS says. Only the columns the two rows read are kept in memory after a file is loaded.
- `--manifest FILE.json` (or `$APEX_RT_MANIFEST`): `{"series": [{"path", "symbol", "tf", "ds", "fresh_from",
  "fresh_reason"}], "dumps": [{"path", "ds"}]}`; relative paths resolve against the manifest's folder. This is how the Phase 6 runner, which
  calls the plug-in without arguments, gets the series.
- `--fresh SYMBOL/TF=DATE[:reason]` marks a window FRESH (DATA_TOUCH class). Bars at or after 2026-12-17 00:00 UTC
  are D11 (DEV-70) and are fresh with no flag; a mark that starts later than that cut never un-freshens D11 bars
  (`rt.mark_fresh`: the window starts at the earlier of the two). The same holds for a manifest's `fresh_from`.
- `--only RT-1,RT-13` runs some rows; the others are listed as SKIPPED. `--step N` is the sample stride (default 5).
- `--out X.json` writes the report and `X.md`. The header holds the UTC time, the command, package versions, the
  SHA-256 of every rt script, the VP head-482 SHA-256 against `prereg.sha256`, and per series: bars, first/last bar,
  file SHA-256, fresh window and its reason.

Exit codes (runner contract, `runner/suite.json`, slot `rt`, family `RT-1..7`): 0 = every RT-1…RT-7 row ran
(family "PASS" in the sense *complete*: no hypothesis verdict is implied); 3 = NOT RUN (no input, a dry run, or an
RT-1…RT-7 row could not run, e.g. RT-7 without a fresh window); 2 = usage; 4 = a data-lab path without
`--data-lab`; 5 = an RT-1…RT-7 row raised (family "ERROR", so a crash is never reported as NOT RUN). The `--out` JSON carries `{"families": {"RT-1..7": ...}}` for the runner. The runner finds `rt.py`
through the slot's entry list; no runner file was changed.

Runtime (synthetic, 50,000 5m bars): RT-1 17 s, RT-5 11 s, RT-15 2 s, RT-2 1 s.

## Data touch

`rtcore.read_ohlc` refuses any path inside `apex/validation/data/` unless the CLI got `--data-lab`. `--dry-run`
reads no file at all. No real-data result was computed while building rt: the tests and smoke runs used seeded
synthetic series only. No D1-D10 window is fresh (DATA_TOUCH.md), so RT-7 and RT-14 run only on D11 or on a window
the caller marks FRESH; RT-5's FRESH leg likewise.

## The rows

| row | rt status | what rt computes | decision rule in the report |
|---|---|---|---|
| RT-1 VOL-X11 | built | Hys-B (MATH F-18, E4 §6.1) and the z-axis (DEV-11, ±0.43/±0.30, dwell 3; no-dwell sensitivity): state shares, flips/1,000, κ at lag H minus a random-walk κ, incremental R² over the time-of-day mean of ln(R_{t,H}/A100) with a day-block CI (H 12, 20, 60), OOS reach log-loss gain of the state (H 20, 60); paired R² difference, Holm over RT-1 | VOL-X11 chooser per series and H; "Hys-B dominated" verdict |
| RT-2 LIQ-E3 | built | eqCount by the engine's merge (EXACT and INSIDE pairs within 0.10·A_t merge; BEYOND = sweep + fresh pool) and the lineage arm (BEYOND's fresh pool inherits count + 1); lift = logistic coefficient of 1{eq ≥ 1} with offset logit S(d) fitted IS, OOS, week-cluster SE; Holm per count definition; H 30, 60 | lift > 0, Holm p < 0.05 OOS on 1h and 5m and ≥ 5/7 datasets |
| RT-3 LIQ-E12 | built | CME 1h/5m: BASE + lvr + side + momentum + stack + nopp (opposing FVGs between price and target) + nphantom (beyond it), IS and OOS, per series and pooled per TF | nopp CI < 0 IS and OOS on both TFs and phantom OOS CI ∋ 0 |
| RT-4 LIQ-E13 | built | NEAREST, DS γ = 1, DS γ = 2, RUNNER-UP per bar-side: ATR delivered and edge vs p₀, paired week-block CI against NEAREST; H 20, 60 | ATR delivered above NEAREST (CI) and edge ≥ NEAREST − 1 pp on ≥ 4/6 series |
| RT-5 P3/P4 | built | O5 probes (stride S_p, bar ≥ 513, nearest pool per side and bucket, p_prior = p₀); arms (a) OE50 m = 50 with PAV, (b) gated ONS Platt (A0 = 100·I, γ = 0.1, box, gate ≥ 200 updates and C_OPS < C_raw − 1), (c) OE50 m = 50·deff; DEV = first 70% of the non-fresh bars, TEST = last 30% after an embargo of H + 513 bars (VP §2.2) + FRESH; log-loss gain where the prior is right / wrong; DEV-61 bound ½c²/E[p(1−p)] | an arm replaces OE50 only if it wins (gain over (a), day-block CI > 0) on DEV, TEST and FRESH |
| RT-6 STR-X7 | built | p = 5 swing machine; FIX P_L = min L[bar(R^H), t_break] vs ENG P_L = min L[t_prevbreak, t_break]; CHoCH flips, flip advance, 10-bar flip-back rate, week-block CI of the difference | earlier-flip median > 0 and whipsaw increase ≤ 2 pp (upper CI). STR-X12b: NOT RUN (TradingView) |
| RT-7 E15 D3.3 | built, fresh only | HEUR2 (RCS ln d + lvr + side) vs HEUR2 + session bucket (MATH F-45), coefficients frozen per asset class on bars before the fresh window, scored on fresh samples; day-block CI of the log-loss gain; H 20, 60 | clock term enters the level only if the CI lies above 0 at both H |
| RT-8 | DEFERRED | VP: needs CME 1h after 2026-04-15 | — |
| RT-9 | NOT RUN | VP: offline impossible; user Bar Replay | — |
| RT-10 | covered by §4 | the red team, not an rt row | — |
| RT-11 | NOT BUILT here | DEV-12's descriptive statistics come from `experiments/E1_forecast_paths/e1_r10_clean.py` (no hypothesis) | — |
| RT-12 DOL-P1 | built | region-membership churn per 1,000 bars (M05 regions, span 0.75·A, bounded on the first member) and merge share, overall and by lvr tercile; one row per series (so per TF) | report only |
| RT-13 DOL-P2 | built | realised O1 rate within ±0.10 ATR of 0.42156·√H and of 0.33·H^0.57, H 20 and 120, CME 5m/15m/1h; rows labelled blind (YM, RTY, CL; D11 bars of any root), "not blind" (ES, NQ, NQL, GC), "outside the plan set" (others); decision pools the blind rows per TF | E6 adopted on NONE cells only if closer to 0.5 at both H on each of 5m, 15m, 1h; a missing blind cell gives "NOT DECIDABLE … p₀'s threshold stays" |
| RT-14 DOL-P4 | built, fresh only | 5m only; PD and PW levels (CME day roll 17:00 Chicago, whole periods, inserted only if untraded on the insertion bar); deficit = mean(y − S(d)), S(d) fitted on the fresh window's swing samples; day-block CI | report only |
| RT-15 LIQ-E11 | built | x = TR/A_{t−1}; probes within 3 bars of the window's largest x; band coverage (nominal 80%) and pBase CITL by x decile, with and without an x term; sweep and closed-through terms over x, Holm over RT-15 | report only |
| RT-16 | NOT BUILT here | V-13, outside G10's notes | — |
| RT-17, RT-18 | NOT RUN | VP: no cash-index data / no limit day offline | — |
| RT-19, RT-20 | NOT BUILT here | CR-1 volume rows, outside G10 | — |
| RT-21 DOL-H | built, on SUT-R runs | DEV-74's columns for the shown target under R-142 and under R-19 on the same run: changes per 100 engine bars, per-bar reach within H, candidate share (pPrior ≥ shown + 0.20), mean prior shortfall, reached while shown, abandoned then reached, ping-pong by R-148 key, cause shares; each with n and a VP §5 item 4 interval; the paired difference; ARCH R-149's synthetic values beside them. D1-D4 rows carry "design-in-sample (DATA_TOUCH §5 item 1)"; D11 bars are a separate part | report only |
| RT-22 DOL-HTF | built, on SUT-R runs | 5m runs whose bias rows are D/4H/1H: reach within H of the shown target with ≥ 2 of 3 rows opposed against the rest, matched on d in 0.5-ATR bins; week-block bootstrap (2,000) or HAC, whichever SE is larger; per run and pooled over D1-D4 and over D11 | report only |

### RT-21 checked against ARCH R-149's synthetic values

All on the four synthetic walks of `checks/r142_dol_hold_sim.py` (12,000 5m bars, NQ preset, H 60). No market data.

| check (2026-12-22) | result |
|---|---|
| The simulation's own replays, written as R-148 records and scored by RT-21 (seeds 1-4, BALANCED and FAST) | R-142: all 8 columns identical to the simulation's `score()` on every seed |
| The Phase 5 S17 script's PineTS output on the walks (`h …` columns read as the `t5 …` titles) | R-142 BALANCED: 14.737 / 0.699 / 0.094 / 0.054 / 0.585 / 0.175 / 0.035 (changes, per-bar reach, candidate share, shortfall, reached while shown, abandoned, ping-pong) against ARCH's 14.7 / 0.699 / 0.094 / 0.054 / 0.585 / 0.175 / 0.035 |
| SUT-R's own hold (1.3-r142, uncommitted at the time), through the dump file and rt's loader, BALANCED | the same per-seed values as the script's in every column |
| R-19 arm on the same SUT-R runs | 23.958 / 0.745 / 0.031 / 0.019 / 0.444 / 0.312 / 0.172 against ARCH's 23.9 / 0.745 / 0.031 / 0.019 / 0.443 / 0.312 / 0.172 |

The two gaps, both explained:

- **R-19, 23.96 against 23.94 (printed as 23.9).** The simulation keys an R-19 hold by (side, `keyTk`). DEV-74 uses the
  R-148 key (kind, `keyTk`, `formT`), so a level replaced by a new one on the same tick starts a new hold: 4, 3, 1 and 2
  extra holds of about 2,700 per seed, and no other difference. RT-21's hold counts (2,730, 2,727, 2,773, 2,695) equal
  those `dol_hold_eval.py` counts on the S16 script.
- **R-142 FAST, 21.0 against 19.4.** ARCH's FAST value replays N_hold = 1 on a BALANCED engine run. A real FAST run also
  shortens F-30b's challenger within a side to 1 bar, so T changes more often. RT-21 gives 21.029 on the script's FAST
  output, the same as `dol_hold_eval.py`. The report prints this note beside the FAST reference.

RT-22 on the same four walks (a null: the bias rows cannot predict a zero-drift walk) gave differences of −0.011, −0.087,
+0.019 and −0.026. One of the four intervals lay below 0, on 7 week blocks, so a row with fewer than 30 week blocks
reads "no claim" (DEV-22).

## Open interpretations (rt readings, stated before any real run)

1. **Pool model.** SUT-R exports no per-candidate rows with outcomes, so rt rebuilds pools itself (`rtcore.walk_pools`):
   fractal pivots p = 5 (leftmost wins), merge at creation within 0.10·A_t (the nearest live same-side pool, ties
   to the earliest), strict trade-through, ejection beyond 15 ATR, 40-candidate trim (farthest first). No M06
   lifecycle states, no v2 score, no registry sources except PD/PW (RT-14). The VP's "engine" counts are counts of
   this model, which implements the engine's stated merge rule (DOL §3.3) but is not the engine.
2. **Lineage pairing (RT-2).** A print pairs with the nearest pool of the same side within 0.10·A_t that was live
   at the start of its pivot bar (LD2's rule); EXACT is equality within 1e-9 relative.
3. **IS/OOS** (RT-1 reach gain, RT-2, RT-3, RT-15) follow the atlas 03 register's pre-registration rule: a
   chronological 60/40 split of the sampled bar span, with IS samples whose outcome window t+1..t+H reaches the cut
   purged (train precedes test, so the purge is the embargo). RT-5's DEV/TEST is VP §2.2's own split (see 7).
   p-values are two-sided, with the sign required by the rule.
4. **RT-2's "≥ 5/7 datasets"** is read as a share of the datasets given; with fewer than 7 the verdict says so.
5. **RT-3.** "touched" is not modelled (rt pools are untraded by construction); "phantom" = opposing FVGs beyond
   the target within 6 ATR. FVGs: three-candle gaps ≥ 0.15·A_t, dead on first touch.
6. **RT-4.** The v2 hand score and GEO are not rebuilt; the comparison is against NEAREST (= DS γ 0), and the edge
   is against p₀(d, H).
7. **RT-5.** Probes come from the rt pool model, not from SUT-R's M21 (no per-probe O5 export). "Win" = log-loss
   gain over arm (a) with the day-block CI above 0. "Prior right / wrong" splits buckets by whether the week-block
   CI of CITL(p_prior) contains 0. deff uses arm (a)'s p̂ and issue blocks of W_blk bars. DEV and TEST are VP §2.2's
   (frozen): DEV = the first 70% of the dataset (the bars before the fresh window, in bar order), TEST = the last 30%
   after an embargo of H + 513 bars; old probes whose outcome window reaches the fresh window are dropped. Without
   fresh probes the verdict is "cannot replace OE50".
8. **RT-1.** The slot clock is America/Chicago for CME roots and UTC otherwise; the R² bootstrap holds slot means at
   their full-sample values. "Dominated" = on every series and H the z-axis wins the paired R² test (Holm), has a
   κ excess ≥ Hys-B's, and a reach gain ≥ Hys-B's.
9. **RT-6.** ENG's first BOS (no previous break) uses the FIX window. A CHoCH sets the new protected level to the
   failed leg's extreme (same in both rules). The advance is measured on ENG's flips that FIX had already made.
10. **RT-7.** Session buckets per MATH F-45 (Asia 09–13 Tokyo, London 07–10, NY 09:30–12 and 13:30–16, other);
    fit samples must resolve before the fresh window starts.
11. **RT-13.** The blind set is pooled per TF before the decision; per-series rows are reported beside it. D11
    membership is the date cut (bar time >= 2026-12-17 00:00 UTC), not the series' fresh mark, and applies to CME
    roots only (the estimand is CME 5m/15m/1h). D11 bars of ES/NQ/NQL/GC count as blind because they lie outside
    LD3's period (R-118: "outside LD3's series and period"); this is rt's reading of DEV-67's "D11 where it holds
    them".
12. **RT-14.** CI by UTC-day blocks (fresh windows are short); PD/PW levels never merge with swing pools.
13. **RT-15.** The engine's forecast band and pBase are not exported per probe, so the band is
    |ΔC| ≤ q·A·√H with q fitted IS (and z/x^γ for the x arm) and pBase is the S(d) reach curve.
14. **Family status.** "PASS" for `RT-1..7` means *all seven rows ran*. A row that is NOT COMPUTABLE on some series
    still counts as run; RT-6's STR-X12b half is NOT RUN by plan.

15. **RT-21/RT-22 inputs.** The R-142 arm is read, never rebuilt: key, side, price, prior, cause, hold start and the
    candidates' priors come from SUT-R under the R-148 titles (`t5 czSide`, `t5 T …`, `t5 dolWhy`, `t5 hStartB`,
    `t5 dolP1`, `t5 cP pPrior`, `t5 cM pPrior`). A run without them, or with fields that contradict each other or the
    bars, is NOT RUN with the counts, in RT-21 and in RT-22. The contradictions are:
    - a new key without a new hold start, a hold start on another bar, or a cause that does not fit;
    - a "reached" that R-144's one-tick rule does not confirm, or misses;
    - a shown target without price, prior or d, or whose price is not `t5 dolP1`;
    - a hold that starts on a target that is not its side's candidate (R-142 steps 3 and 4 start on c_σ);
    - a candidate that leads by more than 0.20 on N_hold consecutive engine bars of one hold (step 3 replaces there).

    This is a guard, not DEV-74's replay (i): `dol_hold_eval.py` decides whether SUT-R's hold is right, and RT-21 is
    quotable only after it agrees. On the PineTS outputs of S17's planted controls (synthetic walk 1) the guard refuses
    PC-HOLD2, 4, 5, 6 and 7 and lets PC-HOLD3 (Δ 0.15) and PC-HOLD8 through.
16. **RT-21, R-19 arm.** R-19's side hold replayed on the run's `leadSide` and T₊/T₋. T within a side keeps F-30b's
    challenger, so it follows the run's mode. R-19 has no cause codes: an ended hold is "reached" when price traded one
    tick through the near price as of the previous engine bar while shown, otherwise "not reached". Its candidates are
    T₊ and T₋.
17. **RT-21 windows.** Scoring starts at bar 600, as in the R-149 simulation. "Within H" counts chart bars. Per-bar
    columns drop bars whose window passes the end of the data. "Abandoned then reached" follows the simulation (a
    cut window counts as not reached); `ended_holds_with_cut_window` gives how many. Ping-pong counts engine bars
    (DEV-74); the simulation counts chart bars, the same thing on its gap-free walks.
18. **RT-21 parts.** A hold belongs to the part (plan dataset or D11) its start lies in.
19. **RT-22 rows.** SUT-R's M13 fields qH/qS/qE (row valid) and sH/sS/sE (row state) are used under SUT-R's names:
    the T5 probe has no plot of them. An invalid row names no side; a valid row without a state makes the run NOT RUN. Bars with fewer than 2 valid rows cannot be
    opposed, so they are left out and counted. "Not opposed" is every other bar (0 or 1 row against).
20. **RT-22 estimate.** Σ n_opp(b)·(reach_opp(b) − reach_not(b)) / Σ n_opp(b) over the bins that hold both groups. The
    bootstrap resamples whole calendar weeks and recomputes it. Mean d per bin and group is reported, because a 0.5-ATR
    bin leaves some distance difference inside it. The pools take each window (symbol, H, mode, first bar, length)
    once, and never an ablation arm (levelLearner Off or prior none), as vpd reading 18 does; the `pooling` field of a
    run says which.

## Gap status

G10 scope (RT-1…RT-7) is built and tested; RT-12…RT-14 (DEV-67) and RT-15 (DEV-68 V-14) are built as well. RT-21
and RT-22 are built too; they need SUT-R runs with the R-148 hold fields, and RT-21 is quotable only after replay (i)
of `dol_hold_eval.py` agrees with SUT-R's hold (DEV-74). Until then P6-S1's shown-target fields stay NOT RUN. The other
rows do not depend on Pine steps S16-S20. Real-data results do not exist yet: they are the Phase 6 run's job.
