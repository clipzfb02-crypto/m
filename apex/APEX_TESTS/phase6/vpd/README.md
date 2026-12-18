# vpd: the VP-D, P6-F1 and §3.7 forecast analyser (Phase 6 gap G8)

`vpd.py` reads SUT-R runs and computes the validation-plan families that need only the engine's own records:
§3.4 P6-F1, §3.5 VP-D1..VP-D12 and the §3.7 forecast metrics, with the DEV-59..72 amendments. The plan is
`apex/APEX_KNOWLEDGE_BASE/33_VALIDATION/VALIDATION_PLAN.md`. Its frozen head (482 lines, SHA-256
`95f9b2da…a47f3`) is hashed into every report header and checked against `phase6/prereg.sha256`.

Files:

| file | content |
|---|---|
| `vpd.py` | loading, the families, the report, the CLI and a synthetic dump generator with known answers |
| `vpdstats.py` | Hazen quantiles, anchors, the strict O1 label, HAC and week-block bootstrap intervals, rates with n and a CI, calibration metrics, Kupiec and Christoffersen tests, Benjamini-Hochberg (BH). It builds on `apex/validation/python/apexstats.py`. |
| `tests/test_vpd.py` | 46 unittest cases, synthetic only, each with a known answer |

## Usage

```
PY=<venv>/bin/python
$PY -I apex/APEX_TESTS/phase6/vpd/vpd.py --dumps R1.json.gz R2.json.gz ... --out OUTDIR
$PY -I apex/APEX_TESTS/phase6/vpd/vpd.py --dumps STREAM_DIR --out OUT.json
APEX_VPD_DUMPS=R1.json.gz:R2.json.gz $PY -I apex/APEX_TESTS/phase6/vpd/vpd.py --out OUT.json
$PY -I apex/APEX_TESTS/phase6/vpd/vpd.py --dry-run --out OUT.json
$PY -I apex/APEX_TESTS/phase6/vpd/tests/test_vpd.py -v          # about 60 s
```

- Inputs come from `ref/tests/run_plain.py --dump PATH`, which writes `{meta, records, ohlc}` (the format of
  `tools/start_point_check.sutr_dump`, gzip if `.gz`). `--stream-dir DIR` output is also accepted: `manifest.json`
  plus one pickle per field. A stream dir has no OHLC and no meta, so every family that needs prices reads NOT
  COMPUTABLE for it.
- One dump holds one run (dataset, TF, H, inputs). VP-D4 and P6-F1 need one run per H in {20, 60, 120}.
- For the §3.7 ablation, pass a second dump of the same window (same symbol, tf, H, bar count and first bar), run
  with `levelLearner=Off` (OE50 off) or with `m17_prior_cell=none`. Such an arm feeds only the ablation. If two
  default runs share a window, only the first counts in the families.
- `--out DIR` writes `DIR/vpd.json` (the runner families plus the full report), `DIR/vpd_report.json` and
  `DIR/vpd_report.md`. `--out X.json` writes `X.json`, `X_report.json` and `X_report.md`.
- Options: `--boot` (week-block bootstrap replicates, default 2000 per VP §5), `--seed` (default 20261218),
  `--ece-sims` (calibrated streams for the ECE noise floor, default 500), `--slope-boot` (default 200).
- The report header records the UTC time, the command, the Python, numpy and scipy versions, the SHA-256 of
  `vpd.py`, `vpdstats.py` and `apexstats.py`, the VP head hash against the prereg, B and the seed, and per run: the
  path, its SHA-256, symbol, tf, H, bar count, first and last bar, D11 bars and levelLearner.
- **Data-touch rule (VP §2.2).** The tool refuses any `--dumps` path inside `apex/validation/data/` (rc 4). It
  computes only on the dumps it is given. Every number in this README and in the tests comes from synthetic streams
  or from SUT-R runs on the synthetic walk of `ref/tests/test_r67_export`. No D1-D10 file was opened.

### Runner registration

`runner/suite.json` already has the `vpd` plug-in slot:

- entry `{P6}/vpd/run_vpd.py | vpd.py | __main__.py`
- cmd `{PY} -I {entry} --out {OUTD}/plugins/vpd.json`
- families P6-F1, VP-D1, VP-D4, VP-D-other, S3.7-FORECAST and S5-PROTECT

`vpd.py` matches that slot, so the runner was not edited.

The slot passes no dump paths. A runner call therefore reads the dumps from `APEX_VPD_DUMPS` (an `os.pathsep`
list). With the variable unset, every family is NOT RUN and the exit code is 3. A runner dry run appends
`--dry-run`. That mode exercises the plumbing on synthetic streams, reads no dump and reports every family as NOT
RUN (rc 3).

Exit codes (runner contract):

| rc | meaning |
|---|---|
| 0 | P6-F1, VP-D1 and VP-D4 all PASS |
| 1 | any FAIL |
| 3 | NOT RUN |
| 4 | input error |

Statuses map to the runner as follows. PASS, FAIL and NOT RUN pass through unchanged. REPORTED and NOT COMPUTABLE
members are rolled up into the runner's NOT RUN, with the reason kept.

## Families

| family (runner id) | what is computed | pass rule used |
|---|---|---|
| P6-F1 (P6-F1) | Rebuilds the M20 anchor rings from close, ATR14, tercile and HOLE (capacity 33H). Cross-check: the rebuilt k = H ring sizes must equal nH0..nH2 on every bar, and their Hazen q10/q90 must equal q10H/q90H. At origins (τ % S = 0, the tercile's k = H ring at n_eff ≥ 25) it computes ĉ_interp over every non-anchor k (√k interpolation between Hazen anchors) and ĉ_anchor over every anchor on the same origins. Also reported: the 0.8c/(c+1) reference (V-10) and a Wilson CI on n_eff. | §3.4 clauses \|ĉ_interp − 0.80\| ≤ 0.02 and \|ĉ_interp − ĉ_anchor\| ≤ 0.01, per H. Fail routing: if ĉ_anchor misses 0.80 by at least as much, route to W5 / AC-13; otherwise "anchors only". V-10 label when ĉ_interp is within 0.02 of 0.8c/(c+1), still a FAIL. PASS needs H 20, 60 and 120 all to pass. |
| VP-D1 (VP-D1) | r_q per DS decile (rate, n, Wilson CI with deff, HAC interval); Spearman ρ(q, r_q) per dataset; pooled OLS slope of r_q on q with a week-block bootstrap and an influence-function HAC SE. V-1 arm (DEV-60): 5 placebo origins per target from the same tercile, \|t′ − t\| ≥ H, seed 20261217, level C_t′ ± d·ATR14_t′. Reports r_q^rand, the difference per decile and overall, and the NONE-cell note. | ρ > 0 on every dataset and pooled CI lower bound > 0. A pooled CI on fewer than 30 week blocks gives NOT RUN, not PASS (DEV-22: no non-protective verdict before a same-shape null calibration, which the plan does not specify). FAIL is not gated. The V-1 arm is report only (BH flag). |
| VP-D4 (VP-D4) | Self-check coverage origins (τ % S = 0, bar ≥ 513, status NORMAL or PROVISIONAL, z = (C_{t+H} − C_t)/A_t against q10H/q90H, no HOLE in the window). Groups: NORMAL, PROVISIONAL, and CAPPED (DEV-16: PROVISIONAL with nEffH ≥ 25). Cells per tercile and overall, with ĉ, n_eff = count·S/H, Wilson CI and the 0.8c/(c+1) reference. PROVISIONAL is compared with the E1 0.74-0.80 band (BH flag). D11 rows are kept separate (V-5: bars ≥ 2026-12-17 00:00 UTC). DEV-16 cap-lift reading on D11 only. V-9 UTC-hour split on 5m, 15m and 1h. Pooled by H and group. | W5 on NORMAL and CAPPED cells with n_eff ≥ 25: ĉ ≥ 0.74, otherwise RELABEL, which is a FAIL. PASS needs H 20, 60 and 120. |
| VP-D5 (VP-D-other) | Hys-B switches per 1,000 engine bars out of WARMUP. Run-length ratio against a shuffle, exact: (E[changes] + 1)/(switches + 1). Both get §5 intervals and are compared with E4 R1 (17-22; 2.5-2.7×) as BH flags. | report |
| VP-D9 (VP-D-other) | K4-ON share over engine bars ≥ 513 (rate, n, CI); first K4 bar and the days to reach it | report |
| VP-D10 (VP-D-other) | Bars and days to the six DEV-56 events (bar 513, Hys-B out of WARMUP, cone PROVISIONAL, cone NORMAL, first DS rank, first K4 ON); medians per TF; flag when more than half of a TF's runs never leave WARMUP | report |
| VP-D2, D3, D6, D7, D12 (VP-D-other) | NOT COMPUTABLE (field missing), see below | — |
| §3.7 (S3.7-FORECAST) | **O1**: Brier, log loss, CITL = mean(y − p) with its §5 interval, calibration slope (§5 interval: max(week-block bootstrap SE, influence-function HAC SE), with the iid SE and the percentile week-boot CI beside it), ECE (10 bins), ECE noise floor and ECE_deb. Computed for K3 p_prior, p_disp and K4 reach (k4On bars), per run and pooled. **O6**: coverage by H and tercile. **V-12** on greedy non-overlapping origins: Kupiec against 0.20 and against 1 − 0.8c/(c+1), plus Christoffersen independence and conditional coverage. **Path**: MAE and RMSE against the random walk. **Ablation**: Δ log loss of p_disp, arm A − arm B, on targets at the same price. **O5** and **CRPS** are not computable. | report only (no pass rule); the runner shows NOT RUN, partial, with the reason |
| §5 audit (S5-PROTECT) | Every rate dict has n and a CI. Every coverage has n_eff and a CI. Every interval has se_boot, se_hac and an MDE. Every descriptive flag has a BH-adjusted p and, when not flagged, its MDE. | PASS when no item is missing |

Intervals (VP §5 item 4) use SE = max(week-block bootstrap SE, HAC SE). The HAC SE uses Newey-West with a Bartlett
kernel and Andrews lags, computed through an FFT and checked against `apexstats.newey_west_lrv`. The CI is
est ± 1.96·SE, and MDE = 2.80·SE. A row is labelled approximate when it has fewer than 30 weekly blocks (DEV-22,
which tightens §5 items 4 and 8) or n_eff < 30. Such an interval supports no non-protective verdict: VP-D1 gives no
PASS on it, and a BH flag that is not raised on it is marked `cleared: false`.

BH is applied at q = 0.10 within each family (VP §5 item 6: "within VP-D families"): VP-D1 V-1, VP-D4
(PROVISIONAL band), VP-D5 (E4 bands), and the §3.7 O1 CITL flags. The report lists m and the flagged count per family.

## Fields SUT-R does not emit (NOT COMPUTABLE)

| family / item | missing field |
|---|---|
| VP-D2, VP-D3, §3.7 O5 metrics | Per-probe O5 records (issue bar, side, OE50 bucket, level or d, p_prior, p_disp, outcome). M21 exports only per-bar aggregates (qH/qS/qE, sH/sS/sE, calN..calG). |
| VP-D6 (= DOL-P5, DEV-67) | Per-object M06 lifecycle events. lifeEvUp/lifeEvDn carry one code per side per bar. |
| VP-D7 (DEV-63) | Session highs and lows per session, the EXACT/APPROX flag and r7From. The record has only sessIn. |
| VP-D12 (CR-2 arm) | The first-touch triple Π(a,b;H), Π(b,a;H), N and P_up per bar. M17 computes them on the last confirmed bar only. |
| §3.7 O6 CRPS (V-12) | The M20 ring values per bar. Only q10H/q50H/q90H, nH0..nH2 and nEffH are exported. |
| §3.7 path | The Expected Path is not exported. ARCH §1 item 7 says it is flat at the last confirmed close, so it equals the random walk; the row says so. |
| ablation, prior arm | The dump meta does not record `m17_prior_cell`. When the arms cannot be told apart, the pair reads NOT COMPUTABLE. A run that shows RESEARCH-cell bars is taken as the ARCH arm. |
| any family needing prices or times on a `--stream-dir` run | The OHLC and bar times |

DEV-61 EP-11 and the DEV-67 RT-12..14 DOL-P rows belong to the sim and rt gaps (G7 and G10), not to vpd. DOL-P5 is
VP-D6 here, which is NOT COMPUTABLE. R-106 / DEV-56 (DOL only): no BUY/SELL, marker, cost or trade family is
computed.

## Open interpretations

Where the plan does not define a choice, the most literal reading was used. No pass threshold was invented.

1. **DS decile.** q = min(10, ⌊DS/10⌋ + 1) from the DS value (DS is the 0-100 percentile score), not from the
   within-dataset rank of DS.
2. **VP-D1 observations.** Every engine bar gives one observation per side whose displayed target exists, labelled
   with O1 (strict trade-through within H). A window cut by the end of the data is censored whether or not it
   hit in its observed part (keeping only cut windows that hit would select on the outcome). The pooled slope is OLS of the decile
   rates r_q on q = 1..10.
3. **V-1 placebo origins.** Origins come from engine bars of the same run with a valid tercile and ATR. Origins whose
   window would run past the data are not drawn. A target with fewer than 5 eligible origins uses what exists, and
   the count of such targets is reported.
4. **P6-F1 coverage.**
   - ĉ_interp pools the cover indicators of every non-anchor k at every origin.
   - ĉ_anchor pools every anchor, including k = 1 and 3, on the same origins.
   - n_eff = origins·S/H.
   - An origin needs the current tercile's k = H ring at n_eff ≥ 25, matching the §3.4 "n_eff ≥ 25 cells" rule.
   - The verdict is per H, pooled over the datasets of that H.
   - Fail routing follows §3.4: if ĉ_anchor misses 0.80 by at least as much as ĉ_interp (and clause 1 fails), the
     result goes to W5 / AC-13; otherwise it goes to "anchors only".
5. **P6-F1 cross-check.** The rebuilt rings must reproduce SUT-R's nH0..nH2 and q10H/q90H exactly (tolerance
   1e-9), or the run is NOT COMPUTABLE, because the per-anchor ring quantiles are not exported.
6. **VP-D4 origin rule.** This is the engine's own self-check rule (sutr_forecast step 4; FORECAST §4.1), scored
   with the displayed q10H/q90H.
   - CAPPED (DEV-16) means a PROVISIONAL bar with nEffH ≥ 25, which is how a capped bar shows in the records.
   - W5 applies to NORMAL and CAPPED cells with n_eff ≥ 25, per tercile and overall.
   - PROVISIONAL cells are only compared with 0.74-0.80.
   - PASS needs every H in {20, 60, 120}.
7. **DEV-16 cap lift.** Read on D11 only, and only when the pooled and every tercile cell have n_eff ≥ 25. The
   reading is |ĉ − 0.80| ≤ 0.05 pooled and ≤ 0.08 per tercile, around the 0.80 target.
8. **V-9 time-of-day slot.** The UTC hour of the origin bar, on every 5m, 15m and 1h run. At S > 1 only some hours
   hold origins.
9. **V-5 / D11.** Rows with origin time ≥ 2026-12-17 00:00 UTC are reported apart and never pooled with D1-D10
   rows. With none present, VP-D4 says NOT RUN for D11 and gives no wording upgrade.
10. **§3.7 O1.** The K3 forecast is p_prior. p_disp is scored on all bars. K4 reach is scored on k4On bars only.
    CITL is mean(y − p). ECE uses 10 equal-width bins. Its noise floor is the median ECE of `--ece-sims` Bernoulli
    streams drawn at the same p, and ECE_deb = ECE − floor.
11. **V-12.** Non-overlapping origins are chosen greedily, one every ≥ H bars. Kupiec runs against 0.20 and against
    1 − 0.8·c̄/(c̄ + 1), with c̄ the mean nEffH of those origins. Christoffersen is computed at 0.20.
12. **BH flag p-value.** The two-sided normal p of the distance from the estimate to the nearer edge of the
    reference band, in SE units (1 inside the band). BH runs within each family (VP-D1 V-1, VP-D4, VP-D5, §3.7).
13. **Rate intervals.** Wilson on n/deff, with deff = max(1, (SE_HAC/SE_iid)²), shown next to the §5 HAC/bootstrap
    interval.
14. **VP-D5.** Switches are counted on the sequence of engine bars out of WARMUP. A state change across a WARMUP
    gap counts. The run-length ratio = mean run length observed / expected mean run length of a uniform shuffle of
    the same states = (E[changes] + 1)/(changes + 1).
15. **VP-D9.** The share is taken over engine bars at bar_index ≥ 513.
16. **VP-D10.** "Typical history never leaves WARMUP" means more than half of the TF's runs never leave it.
17. **Ablation.** Pairs are runs of the same window. Δ is taken over (bar, side) pairs whose displayed target is
    the same price in both arms, because a different selection is not a like-for-like comparison.
18. **Duplicate windows.** An arm with levelLearner = Off or prior none feeds only the ablation. Of several default
    runs of one window, only the first counts in the families.

## Verification record (synthetic only)

- `tests/test_vpd.py` (46 tests, OK, about 70 s) covers:
  - Hazen and anchors against `phase5/ref/ref_s11_cone`
  - the FFT Newey-West against apexstats
  - Kupiec and Christoffersen by hand
  - the exact shuffled-changes value against brute force
  - the coin-walk reach probability against simulation
  - VP-D1 PASS with an informative DS on 95 weekly blocks, NOT RUN (DEV-22) on 24 blocks, and not PASS with a
    random DS
  - the censoring of cut windows, the DEV-22 label at 29 vs 30 blocks, BH within each family against a pooled
    BH that would not flag, and the slope's HAC SE (≈ the inverse-Hessian SE on iid data; recovers the true SE
    on 10× duplicated rows where the iid SE is ≈ √10 too small)
  - the V-1 difference ≈ 0 on a coin walk
  - CITL ≈ 0 and slope ≈ 1 for calibrated p, and CITL ≈ −0.08 for p + 0.08
  - VP-D4 ĉ ≈ 0.80 with W5 PASS on an exact Gaussian band, and W5 RELABEL / FAIL on a 0.6× band
  - D11 rows after the cut
  - P6-F1: on a Gaussian walk with ring-derived bands, the cross-check holds, clause 2 holds and ĉ_interp is
    within 0.025 of 0.8c/(c+1); on a drift walk, clause 2 fails and the route is "anchors only"
  - VP-D5 switch rate and ratio on known blocks; VP-D9 and VP-D10 event indices
  - NOT COMPUTABLE for deleted fields and for stream dirs
  - the ablation sign
  - the CLI exit codes, the data-lab refusal and the dry run
  - the ring cross-check on a real SUT-R run of a synthetic walk, which gave 0 size and 0 quantile mismatches
- CLI on SUT-R runs of the synthetic walk (H20 3,000 bars, plus its levelLearner = Off twin, and H60 1,500 bars),
  B = 200:
  - P6-F1 H20: ĉ_interp 0.790, ĉ_anchor 0.780, 0.8c/(c+1) 0.775, PASS at H20. The ring check found 0 mismatches
    over 1,860 bars.
  - VP-D1: PASS at the time. Under the verifier's DEV-22 fix (fewer than 30 week blocks: no PASS) this run, which
    spans about 18 weeks, now reads NOT RUN.
  - Ablation (OE50 on − off): Δ log loss +0.0035, CI [0.0009, 0.0060], 19 blocks, approximate.
  - S5-PROTECT: PASS.
  - Exit code 3, because H 60 and 120 lack verdicts.
