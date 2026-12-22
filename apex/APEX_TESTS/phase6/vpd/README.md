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
| `tests/test_vpd_vpdx.py` | 23 unittest cases for the families that read the SUT-R vpd export (VP-D2, D3, D6, D7, D12, §3.7 O5 and CRPS): known answers on synthetic exports, plus a SUT-R run of the synthetic walk with the export on |

## Usage

```
PY=<venv>/bin/python
$PY -I apex/APEX_TESTS/phase6/vpd/vpd.py --dumps R1.json.gz R2.json.gz ... --out OUTDIR
$PY -I apex/APEX_TESTS/phase6/vpd/vpd.py --dumps STREAM_DIR --out OUT.json
APEX_VPD_DUMPS=R1.json.gz:R2.json.gz $PY -I apex/APEX_TESTS/phase6/vpd/vpd.py --out OUT.json
$PY -I apex/APEX_TESTS/phase6/vpd/vpd.py --dry-run --out OUT.json
$PY -I apex/APEX_TESTS/phase6/vpd/tests/test_vpd.py -v          # about 70 s
$PY -I apex/APEX_TESTS/phase6/vpd/tests/test_vpd_vpdx.py -v     # about 60 s
# the inputs, with the vpd export (ref/sutr_vpdx.py; --vpdx is on by default with --dump / --stream-dir)
$PY -I apex/APEX_TESTS/phase6/ref/tests/run_plain.py --data <DATASET> --dump R1.json.gz
$PY -I apex/APEX_TESTS/phase6/ref/tests/run_plain.py --data <DATASET> --stream-dir STREAM_DIR
```

- Inputs come from `ref/tests/run_plain.py --dump PATH`, which writes `{meta, records, ohlc}` (the format of
  `tools/start_point_check.sutr_dump`, gzip if `.gz`) plus, with `--vpdx` (on by default with `--dump`), the key
  `vpdx` (SUT-R's vpd export, `ref/sutr_vpdx.py`; ref README "vpd exports") and `meta.m17_prior_cell`.
  `--stream-dir DIR` output is also accepted: `manifest.json` plus one pickle per field and, from run_plain with
  the export, `meta.json`, `ohlc.json.gz`, `vpdx.json` and `vpdx_*.pkl`. An older stream dir without them has no
  OHLC, no meta and no export, so every family that needs them reads NOT COMPUTABLE for it.
- A dump without the `vpdx` key (made with `--vpdx off`, or before the export existed) reads NOT COMPUTABLE
  ("field missing: the SUT-R vpd export") for VP-D2, D3, D6, D7, D12, §3.7 O5 and CRPS; the other families are
  unchanged.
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
| VP-D2 (VP-D-other) | On the kept O5 probes of the export (status 0; the engine's own y), p_prior's Brier, log loss, CITL, slope and ECE per dataset and pooled; cells per tercile g, session bucket s (MATH F-49), distance bucket (d < 1, 1-2, 2-3, ≥ 3 ATR; DEV-69 V-9), vState, prior cell (RESEARCH, NONE = p0) and vState × g. On 1h runs the NONE-cell probes by UTC hour of origin and by session bucket (V-9). The RESEARCH cell's CITL beside E3 B.7's ±4.3 pp band (BH flag, family VP-D2). D11 probes apart (V-5). Label check: the engine's y against vpd's own strict O5 reach on the dump's bars. | report |
| VP-D3 (VP-D-other) | Δ = LL(p_disp) − LL(p_prior) per kept probe (negative: OE50 helps), overall and per OE50 bucket b (V-9), with §5 intervals | report |
| VP-D6 (VP-D-other; = DOL-P5, DEV-67) | The DOL §6.1 shares from the per-object M06 rows (first trade-through episodes of point pools: rejected, reclaimed k = 1 / 2 / all, accepted, failed breakout, accepted-held, consumed, gap), each a rate with n and a CI, set against E6's value at the TF and E6's cross-TF range (BH flag, family VP-D6, on the shares E6 reports by TF) | report; outside E6's range the plan asks for a written explanation (not automated) |
| VP-D7 (VP-D-other; DEV-63) | Per run k, r7From and the share of bars before it. Every session level M12 finalised (Asia, London, NY AM, NY PM) against a reference built from the dump's bars and the shipped R7 intrabars; counts of EXACT / APPROX, aligned / straddled windows, levels in and before coverage, verified, unverifiable, errors. PD / PW / PM levels checked the same way, apart. | DEV-63: 0 errors at or after r7From (every window when k = 1), no EXACT level on a straddled window before r7From, and no EXACT level that differs from the reference. Any breach is FAIL, which makes VP-D-other FAIL. The DEV-59 (h) display sentence is NOT COMPUTABLE. |
| VP-D12 (VP-D-other; CR-2) | On every engine bar with both targets, the exported F-34 triple (Π(a,b;H), Π(b,a;H), neither, P_up) against O2a labels from the dump's bars: calibration of P_up on decided races (ties excluded) and of "neither within H" on uncensored races; a formula check against vpd's own F-34. CR-2 arm: prequential σ_t (s ∈ [0.50, 2.00] step 0.01, σ = s·0.625, MLE on races resolved before t, ≥ 200 races) with F-34(σ_t) beside F-34(0.625). | report; never K4 in v1 |
| §3.7 (S3.7-FORECAST) | **O1**: Brier, log loss, CITL = mean(y − p) with its §5 interval, calibration slope (§5 interval: max(week-block bootstrap SE, influence-function HAC SE), with the iid SE and the percentile week-boot CI beside it), ECE (10 bins), ECE noise floor and ECE_deb. Computed for K3 p_prior, p_disp and K4 reach (k4On bars), per run and pooled. **O6**: coverage by H and tercile. **V-12** on greedy non-overlapping origins: Kupiec against 0.20 and against 1 − 0.8c/(c+1), plus Christoffersen independence and conditional coverage. **Path**: MAE and RMSE against the random walk. **Ablation**: Δ log loss of p_disp, arm A − arm B, on targets at the same price. **O5** (from the export's probes): Brier, log loss, CITL, slope, ECE of K3 p_prior and p_disp, per run and pooled, and of p_disp on probes issued with K4 on; CITL flags in BH family "S3.7 O5". **CRPS** (V-12): on the greedy non-overlapping cone origins, the CRPS of the tercile's k = H ring (replayed from the export's push log) and of the pooled ring, per tercile and overall, with the replay cross-check against nH0..nH2 and q10H/q90H. | report only (no pass rule); the runner shows PASS when O1, O5, O6 coverage, V-12, CRPS, path and the ablation are all reported, otherwise NOT RUN (partial) with the reason |
| §5 audit (S5-PROTECT) | Every rate dict has n and a CI. Every coverage has n_eff and a CI. Every interval has se_boot, se_hac and an MDE. Every descriptive flag has a BH-adjusted p and, when not flagged, its MDE. | PASS when no item is missing |

Intervals (VP §5 item 4) use SE = max(week-block bootstrap SE, HAC SE). The HAC SE uses Newey-West with a Bartlett
kernel and Andrews lags, computed through an FFT and checked against `apexstats.newey_west_lrv`. The CI is
est ± 1.96·SE, and MDE = 2.80·SE. A row is labelled approximate when it has fewer than 30 weekly blocks (DEV-22,
which tightens §5 items 4 and 8) or n_eff < 30. Such an interval supports no non-protective verdict: VP-D1 gives no
PASS on it, and a BH flag that is not raised on it is marked `cleared: false`.

BH is applied at q = 0.10 within each family (VP §5 item 6: "within VP-D families"): VP-D1 V-1, VP-D2 (RESEARCH
cell vs E3 B.7), VP-D4 (PROVISIONAL band), VP-D5 (E4 bands), VP-D6 (E6 range), and the §3.7 O1 and O5 CITL flags
(families "S3.7" and "S3.7 O5"). The report lists m and the flagged count per family.

## What is still not computable

SUT-R's vpd export (`ref/sutr_vpdx.py`, 2026-12-18) supplies what this table used to list: per-probe O5 records
(VP-D2, VP-D3, §3.7 O5), per-object M06 rows (VP-D6), session levels with EXACT/APPROX and r7From (VP-D7), the
per-bar first-touch triple (VP-D12), the M20 k = H ring push log (CRPS), `m17_prior_cell` in the meta, and OHLC and
meta in `--stream-dir` output. What remains:

| family / item | missing field |
|---|---|
| VP-D7, DEV-59 (h) | The display sentence shown on the bars before r7From is not exported; the check reads NOT COMPUTABLE inside VP-D7 (the other VP-D7 checks run). |
| VP-D2, V-9 clause (e′) | Whether the K4 gate's clause (e′) keeps K4 off while an hour bias persists is not computed: it needs the gate's own per-clause state (open interpretation 26). |
| §3.7 path | The Expected Path is not exported. ARCH §1 item 7 says it is flat at the last confirmed close, so it equals the random walk; the row says so. |
| a dump or stream dir made without the export | everything listed above as from the export |

DEV-61 EP-11 and the DEV-67 RT-12..14 DOL-P rows belong to the sim and rt gaps (G7 and G10), not to vpd. DOL-P5 is
VP-D6 here, computed from the export. R-106 / DEV-56 (DOL only): no BUY/SELL, marker, cost or trade family is
computed.

## Open interpretations

Where the plan does not define a choice, the most literal reading was used. No pass threshold was invented.

1. **DS decile.** q = min(10, ⌊DS/10⌋ + 1) from the DS value (DS is the 0-100 percentile score), not from the
   within-dataset rank of DS.
2. **VP-D1 observations.** Every engine bar gives one observation per side whose leading target T₊ / T₋ exists, labelled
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
17. **Ablation.** Pairs are runs of the same window. Δ is taken over (bar, side) pairs whose leading target T is
    the same price in both arms, because a different selection is not a like-for-like comparison.
18. **Duplicate windows.** An arm with levelLearner = Off or prior none feeds only the ablation. Of several default
    runs of one window, only the first counts in the families.

Readings for the families that read the SUT-R vpd export (2026-12-18):

19. **Distance buckets (VP-D2, V-9).** d < 1, 1 ≤ d < 2, 2 ≤ d < 3 and d ≥ 3 ATR, from the probe's own d at
    issue; V-9 asks only that d ≥ 3 be its own bucket.
20. **Split cells.** Every VP-D2 split cell (tercile, session, distance, vState, prior cell, vState × g, the 1h
    NONE-cell hours) uses at most 100 Bernoulli streams for its ECE noise floor and no slope bootstrap (the slope
    interval there is the HAC one); the overall and pooled rows use the CLI's `--ece-sims` and `--slope-boot`.
21. **O5 label.** VP-D2, VP-D3 and §3.7 O5 score the kept probes (status 0) with the engine's own y (the probe's
    level traded through within H, M21's resolution). Late (> 400 bars) and HOLE probes are counted, never scored;
    probes pending at the end of the run are censored. vpd recomputes the strict reach on the dump's bars for each
    kept probe and reports the mismatches (`label_check`); a mismatch is reported, it does not replace y.
22. **VP-D6 episodes and band.** An episode is a first trade-through of a point pool (the rule of
    `sutr_lifecycle.lifecycle_shares`, re-implemented): it starts at L6 or L7 and follows its key through L8, L9,
    L10, L11 and HOLE; zone kinds (FVG, OB) count only as watch rows. Shares are of all episodes, E6's denominator.
    "Within E6's range" is read as E6's cross-TF min-max of that share; whether a difference outside it "is
    explained by the candidate set" is a written reading, not automated (`pass_rule_reading`).
23. **VP-D7 partial first instances.** A session window that opens before the run's first engine bar is outside
    the checks and listed apart (`partial_first_instances`). SUT-R builds a session from engine bars only, so such
    a window can be flagged EXACT (method GRID) while the bars before the first engine bar are missing; on the
    synthetic walk one such window (14:30-17:00 UTC, first engine bar 16:00) would otherwise read as an EXACT level
    on a straddled window.
24. **VP-D7 reference and the before-r7From rule.** The reference H/L of [S, E) takes chart bars wholly inside the
    window and, for a chart bar that straddles S or E, the shipped R7 intrabars whose open lies in the window; with
    no intrabars for a straddling bar the window is unverifiable (counted). DEV-63 forbids EXACT before r7From; read
    as "no EXACT level on a straddled window", because a window aligned to chart bars is exact from the chart's
    own bars without R7 (k = 1 is then every window). The literal count (every EXACT before r7From) is reported
    beside it (`exact_before_r7From`).
25. **O2a for VP-D12.** Strict trade-through of T+ (high > T+) or T- (low < T-) on bars t+1..t+H; the first bar
    decides; both on the same bar is a tie, excluded from P_up's calibration and counted as decided (not
    "neither"); a window cut by the end of the data before any barrier is censored. HOLE bars are not excluded.
    P_up is scored on races decided up or down.
26. **V-9 clause (e′).** The NONE-cell split by UTC hour and session is computed on every 1h run (V-9 names CME 1h,
    D1 and D3 1h). Whether the K4 gate's clause (e′) keeps K4 off while an hour bias persists is not computed.
27. **CR-2.** σ_t = s·0.625 with s on the grid 0.50..2.00 step 0.01 (s = 1 is F-34's 0.625); at each origin t
    the s that maximises the multinomial log-likelihood (up first, down first, neither) of the races resolved
    strictly before t (resolution bar < t; ties and censored races not fitted), on an expanding window, first used
    once 200 races are resolved. F-34(σ_t) and F-34(0.625) are scored on the same origins.
28. **CRPS (V-12).** Origins are the greedy non-overlapping cone origins (one every ≥ H bars) of the V-12 Kupiec
    rows. z = (C_{t+H} − C_t)/ATR14_t, scored against the empirical k = H ring of the origin's tercile
    (CRPS = mean|X − z| − (1/m²) Σ (2i − m − 1) x_(i)) and against the pooled ring, read as the merge of the three
    tercile rings (ARCH §20.2 R-36). The rings are replayed from the export's push log; the run is NOT COMPUTABLE
    unless the replay reproduces nH0..nH2 on every engine bar and q10H/q90H on every NORMAL/PROVISIONAL bar.
29. **Runner roll-ups.** VP-D-other is FAIL when any member FAILs (only VP-D7 has a check that can), NOT RUN when
    any member is not fully REPORTED, and PASS otherwise. S3.7-FORECAST, which has no pass rule, is PASS when every
    §3.7 item (O1, O5, O6 coverage, V-12 LR tests, CRPS, path, ablation) is reported, and NOT RUN (partial)
    otherwise; the ablation needs a second-arm dump of the same window.
30. **The shown target and the per-side targets (ARCH R-142, R-146; DEV-73, DEV-74).** The hold of R-142 decides the
    one DOL target the chart shows (dolLv). It leaves T₊ and T₋, their distances, Draw Scores, reaches and O1's
    population unchanged and per side. vpd scores T₊ and T₋ (plots "Target ▲/▼ price") and never the shown target, so
    no family changes with the hold. Audit 2026-12-22: no family read "DOL side" or a hold field before the hold
    either; only the word "displayed target" was wrong and is now "leading target". Two consequences for the wording:
    - VP-D1 ranks T of each side. The Draw Score on the label of a held target uses the same ring but that target's
      own prior (R-146); vpd does not score it.
    - The K4 reach row covers T of each side on k4On bars. The chart prints K4 only while the shown target is that T.
    The shown target's own reach, changes and causes are RT-21 (`phase6/rt/rt_dol.py`).

## Verification record (synthetic only)

- `tests/test_vpd.py` (48 tests, OK, about 70 s) covers:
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
  - no family reads the shown side or a hold field (R-142): the full result is identical when they change, and an
    observation exists for T₊ and T₋ whatever is shown
  - VP-D5 switch rate and ratio on known blocks; VP-D9 and VP-D10 event indices
  - NOT COMPUTABLE for deleted fields and for stream dirs
  - the ablation sign
  - the CLI exit codes, the data-lab refusal and the dry run
  - the ring cross-check on a real SUT-R run of a synthetic walk, which gave 0 size and 0 quantile mismatches
- `tests/test_vpd_vpdx.py` (23 tests, OK, about 60 s) covers:
  - probes: rows and the label check; p_prior calibrated by construction gives CITL ≈ 0 and slope ≈ 1 in VP-D2;
    a shifted p_disp makes VP-D3's Δ positive; §3.7 O5; the RESEARCH-cell flag against ±4.3 pp; D11 rows apart
  - VP-D6: planted episodes give the planted counts and shares, E6's value at 1h and its cross-TF band; zone-kind
    pool rows are skipped and a zone-kind watch episode counts
  - VP-D7: a clean synthetic export reads REPORTED with 0 errors; planted defects (a wrong level in coverage, an
    EXACT level on a straddled window before r7From, a wrong EXACT level) are each detected and give FAIL; the
    reference built by hand for an aligned and a straddled window
  - VP-D12: vpd's F-34 grid against phase5 `ref_s10_prior.race_pi` (max difference 2.2e-16); O2a labels by hand
    (up, down, neither, tie, censored); CR-2 recovers s within 0.08 of a true 1.30 on 3,000 races (1.29 in a
    development check), returns −1 before 200 resolved races and fits only races resolved before t; the family on
    a synthetic export
  - CRPS: the formula against numerical integration and the pair form; on a Gaussian walk with ring-derived
    bands the replay reproduces nH and q10H/q90H and the mean CRPS is within 12 % of √(H/π) = 2.52 for H = 20
    (2.59 in a development check); with bands the rings do not hold, the replay check refuses (NOT COMPUTABLE)
  - plumbing: a dump without the export reads NOT COMPUTABLE; with it every family computes and the §5 audit
    passes; the dump file and a stream dir both load
  - a SUT-R run of the synthetic walk (1,600 bars, H20) with the export on: VP-D2, D3, D6, D7, D12, O5 and CRPS
    all REPORTED, S5 PASS; probe rows + pending = issued; 0 label mismatches; the formula check below 1e-12; ring
    replay with 0 size and 0 quantile mismatches; VP-D6 counts and shares equal `sutr_lifecycle.lifecycle_shares`
    on the engine's own event log; VP-D7 k = 2, no r7From (no lower-TF data), 0 EXACT errors
  - VP-D7 end to end with R7 intrabars (verifier, 2026-12-18): SUT-R on a 1h chart aggregated from a synthetic 30m
    walk (NQ template, k = 2), its second half shipped as the R7 30m series. Known answers: the records are
    digest-identical with and without the export; r7From = the open time of chart bar 600 of 1,200 (share before
    0.5); every session level from r7From on is EXACT and equals the bar/intrabar reference (0 errors, 0 APPROX,
    0 unverifiable); before r7From only aligned windows are EXACT; one shipped intrabar of a covered straddled
    window raised by 1,000 gives exactly 1 error and FAIL
- CLI on SUT-R runs of the synthetic walk (H20 3,000 bars, plus its levelLearner = Off twin, and H60 1,500 bars),
  B = 200:
  - P6-F1 H20: ĉ_interp 0.790, ĉ_anchor 0.780, 0.8c/(c+1) 0.775, PASS at H20. The ring check found 0 mismatches
    over 1,860 bars.
  - VP-D1: PASS at the time. Under the verifier's DEV-22 fix (fewer than 30 week blocks: no PASS) this run, which
    spans about 18 weeks, now reads NOT RUN.
  - Ablation (OE50 on − off): Δ log loss +0.0035, CI [0.0009, 0.0060], 19 blocks, approximate.
  - S5-PROTECT: PASS.
  - Exit code 3, because H 60 and 120 lack verdicts.
