# phase6/sim: P6-P1 / P6-P1b K4-gate simulator

VALIDATION_PLAN ("VP") §7 names this directory as the home of the P6-P1 / P6-P1b simulator, its truth table and its
seeds. It serves VP §3.4 P6-P1 and P6-P1b (frozen), Falsifier W4 as amended by DEV-61 (R-113), §2.3 as amended by
DEV-56 (P6-P1 is the only pre-registered adjustment), §5 items 5 and 15, AC-11, ARCH §10 and R-113, MATH F-48 / F-53.

| file | what |
|---|---|
| `p6p1_sim.py` | stream generator, truth Monte Carlo, the M21 harness, false-label bookkeeping, P6-P1b veto, control gate, W4 grid, aggregation, CLI (run / w4 / report / occupancy), checkpoint and resume |
| `patterns.py` | the 25 injected-miscalibration patterns of VP §3.4 |
| `tests/test_sim.py` | unit tests (28) |

Python: the APEX venv, always with `-I`:

```
PY=$SP/apexvenv/bin/python
$PY -I apex/APEX_TESTS/phase6/sim/tests/test_sim.py -v                       # ~10 s
$PY -I apex/APEX_TESTS/phase6/sim/p6p1_sim.py run --out OUT --H 12 --wcal-input 1200 --bars 2000 \
        --seeds 1-20 --patterns all --jobs 3 --truth-paths 200000                    # the SMOKE below
$PY -I apex/APEX_TESTS/phase6/sim/p6p1_sim.py report --out OUT                  # re-aggregate a (partial) run
```

**The decisive run is not run here.** Any run above the SMOKE size (20 streams x 2,000 bars per pattern) stops
unless `--full` is given; `--full` belongs to Phase 6's pre-registered run only. The decisive call is

```
$PY -I p6p1_sim.py run --out OUT --H <H> --bars 20000 --seeds 1-1000 --patterns all --truth-paths 1000000 \
        --occupancy OCC.json --jobs N --full
```

and W4 (only when the falsifier fires): `p6p1_sim.py w4 --out OUT --H <H> --bars 20000 --seeds 1-500
--confirm-seeds 501-1000 --truth-paths 1000000 --occupancy OCC.json --jobs N --full`. Every run prints a run-time
estimate (one timed 1,500-bar stream, scaled, x1.3) before it starts; `--estimate-only` stops there.
A run above the SMOKE size also stops when `--truth-paths` < 10^6 (VP §5 item 15), and its label (`meta.json`,
`report.txt`) is `DECISIVE` only with >= 400 streams per pattern, 20,000 bars, >= 10^6 truth paths and an
`--occupancy` file; otherwise it reads `FULL (not decisive: <reasons>)`. An occupancy file with a NaN (unmeasured),
out-of-range or unknown cell is refused, never read as 0.

## Engine harness (SUT-R M21, read-only)

`sutr_calibration` and `sutr_types` are imported from `../ref` and never edited. Per bar the harness calls M21's
public step API in engine order: `resolve_m21` (E2) and, on warm issue bars (bar >= 513, tau mod S_p = 0),
`issue_m21` (E15). It builds only the inputs M21 reads:

- `RunContext`: 1h bars (tfSec 3600, so clause (e') applies), `hc = derive_constants(H, 3600, 1.0, input, mode)`
  ("Auto", or "Custom" for a W_cal input: R-113, effective `max(input, 100 H)`), Phase A series `hiH` / `loH` from
  `series_m21`, `holeBar` all False, `m09_terc` = the stream's level index, `warm`;
- `BarOutputs`: `M01Out.warm`, `M12Out.sessBucket` (the session clock), `M09Out.g` (the level index) and, on issue
  bars, `M17Out(probeCands, bestUp, bestDn)` with real `Liq` objects (state ACTIVE, `dAtr` = d, `price` =
  C +- d A, `pPrior` = the pattern's prior, unique keys).

The K4 gate is M21's `k4On` (clauses (a)-(g) as built, R-72 nine-digit comparisons, OE50 + PAV as built). Nothing
in this directory decides the gate. Two readouts use M21's exported gate statistics (`M21StateX.lastGate`) and are
labelled as comparators: the CONTROL gate and the P6-P1b veto (ECE_obs = M21's F-54 readout).

## Synthetic stream (VP §3.4)

- **Price.** Close increments N(0, (0.625 A)^2) per bar. High and low: 12 Brownian-bridge sub-steps per bar, pinned at
  the open and the close (`bridge_bars`; H >= max(O, C), L <= min(O, C), tested).
- **A.** Three levels (0.5, 1.0, 2.0) switched by a persistent Markov chain: each bar keeps its level with probability
  1 - 1/200, else jumps to one of the other two (mean dwell 200 bars). The level index is the tercile g that M21 sees
  (clause (e), probe g).
- **Session clock.** 4 buckets from the bar's UTC hour: Asia 00-05, London 06-10, NY 11-20, other 21-23 (25 / 21 /
  42 / 12.5 %); bar i opens at 2024-01-01 00:00 UTC + i h.
- **Candidates.** At every issue bar each (side, bucket) cell is occupied with probability `occ[side, b]`, at a
  distance uniform inside the bucket (BUCKET_EDGES, open interval); role 1 = one occupied cell per side (`--role1
  random` default, or `nearest`).
- **Truth.** `p_true(d, H | g)` = P(max high over bars t+1..t+H > C_t + d A_t | level g at t), strict, from a Monte
  Carlo of the same generator (`truth_mc`: same chain, same bridge), up- and down-excursions pooled by symmetry,
  tabulated on d = 0.25..6.00 step 0.0025 and interpolated linearly. The table is saved as
  `truth_H{H}_P{paths}_S20261218.npy` with a JSON beside it holding its SHA-256; `meta.json` of every run repeats the
  hash (VP §5 item 15). The decisive run needs `--truth-paths 1000000` (>= 10^6 paths per level; label "DECISIVE");
  smaller tables are labelled SMOKE.
- **Prior.** `p_prior = clamp(p_true + delta, 0.01, 0.99)`; M21 freezes `pDisp = clamp(p_prior + shift_b)` itself.
- **Seeds.** Stream s draws its path from `default_rng([6061, s, 0])`, its candidates from `[6061, s, 1]` and its
  ECE_0 simulations from `[6061, s, 2]`: the same path and candidates under every pattern and configuration (common
  random numbers; the McNemar pairs are exact pairs). Selection seeds 1-500, confirmation seeds 501-1000.

## Outputs

- **False label** (per resolution bar = a bar on which M21 resolved >= 1 record and evaluated the gate): the gate is ON
  and |CITL_true| > 0.05, overall or in the current tercile cell (g of bar t) or the current session cell (s of bar
  t), CITL_true = mean(p_true - p_disp) over the records in M21's window (the blocks in `M21StateX.ring`, open and
  closed; records grouped by their issue-time g / s, as the gate groups them). A cell with no record is not tested.
- **FLR_ever** per pattern = share of streams with >= 1 false-label bar, with `apexstats.wilson_ci`. Also: the
  final-bar rate, the first-firing test (all / tercile / session), and FLR_ever against the number of windows
  elapsed (VP §5 item 5; `report`).
- **Availability** = share of resolution bars with K4 ON among those at bar >= W_cal, at N = 5k / 10k / 20k bars (and
  at the stream length when shorter): "na" when no resolution bar lies in [W_cal, N). Reported for every pattern; VP
  reads it for delta = 0 and |delta| = 0.02.
- **P6-P1b.** ECE_deb = ECE_obs - ECE_0 with ECE_obs = M21's F-54 ECE of the window (10 bins floor(10 p)), ECE_0 = the
  median ECE of 500 Bernoulli(p_disp) resamples of the window's own displayed values (same bins, same n). Veto when
  ECE_deb > 0.05. FLR_ever with the veto applied; ever-false-veto on calibrated streams; exact McNemar
  (`apexstats.binomial_test` on the discordant pairs) of FL-ever without vs with the veto, paired over all
  miscalibrated streams of the configuration; adopt iff false veto <= 2% and b > c and p < 0.05.
- **CONTROL** (never shipped): clauses (e) / (e') written as "no proven bias" (ARCH's first text, as in
  `apex/APEX_TESTS/math/rt_math_gate_sim.py` Part 2): blocks only when |S_c|/n_c - u(V_c)/n_c > 0.05 in the current
  cell; clauses (a), (c), (d), (f) and the hysteresis taken from M21's own evaluation of the bar. Its FLR_ever and its
  final-bar rate are reported next to the amended gate.
- **W4 hooks** (`w4`). The grid W_cal input {5,000, 10,000, 20,000} x off-threshold {0.05, 0.06, 0.07}, each cell run
  at its effective window (R-113) and identified by (H, effective W_cal, off), so coinciding cells are run and counted
  once (DEV-61). Per configuration on the selection seeds: FLR_ever per decisive pattern, calibrated availability,
  pass = every decisive FLR <= 2% and availability > 0; the passing configuration with the highest availability is
  chosen and checked once on the confirmation seeds; PBO = `apexstats.pbo_cscv(M, 16, metric='mean')` with rows =
  selection seeds and the per-seed utility u = availability - 49 x (share of decisive patterns false-labelled)
  (49 = 0.98 / 0.02: the penalty equals the best availability exactly at the 2% boundary); PBO > 0.5 rejects; no
  confirmed configuration -> `k4_disabled`. PBO needs >= 32 complete seed rows (16 blocks x 2) and is "n/a" otherwise.
- **Engineering.** `--jobs` (fork pool, deterministic per stream: the parallel and serial outputs are identical,
  tested); per-stream checkpoint `OUT/streams.jsonl` (one fsynced JSON line per finished stream; a rerun skips the
  keys present, a torn last line is closed and redone; tested); `meta.json` holds every parameter, the truth hash and
  the package versions.
- **Occupancy** (`occupancy`): runs the full SUT-R engine on a real window (`sutr_engine.run_df`) with M21 replaced by a
  pass-through wrapper that records `bo.m17.probeCands` at every E15 issue bar (the engine's provider override; M21
  runs unchanged), and writes `{"occupancy": {"side,b": share}}` for `--occupancy`.

## Readings chosen where VP is silent (each a SIM-n note for the Phase 6 report)

- **SIM-1 p_true is conditioned on the level at issue.** VP writes p_true(d, H). With switching levels, the hit rate of
  a distance in units of the current A depends on the current level (a low level can only switch up), so a table
  pooled over levels would be miscalibrated inside each tercile by construction, and "calibrated" streams would carry
  a tercile bias. The table is p_true(d, H | g).
- **SIM-2 the level index is the tercile.** M09's tercile is a rank of ATR over a trailing window; the simulator feeds
  M21 the true level index as `m09_terc` and the probe g (VP: "A switches between three levels ... so terciles
  exist").
- **SIM-3 the session clock** is the UTC-hour map above (VP: "a 4-bucket session clock", shares not given).
- **SIM-4 levels and persistence** (0.5 / 1 / 2, switch 1/200 per bar) are not in VP; they are module constants
  recorded in `meta.json`.
- **SIM-5 occupancy** defaults to 1.0 in all 14 cells until the SUT-R measurement on D1/D2 exists (VP: "the occupancy
  measured by SUT-R on D1/D2"); the decisive run must pass `--occupancy` with that measurement.
- **SIM-6 role 1** is one occupied cell per side drawn at random (DOL's best target is not modelled).
- **SIM-7 ECE_0 refresh.** ECE_0 is recomputed whenever the window's block membership or its closed-block count
  changes, and held between (the window then differs only by the records of the open block); it is computed only on
  bars where the gate is ON, since the veto changes nothing otherwise. "False veto" = the veto fires on a calibrated
  stream while the gate is ON.
- **SIM-8 McNemar pairs** = every miscalibrated stream (all non-calibrated patterns) of the configuration; per-pattern
  b / c are in the table.
- **SIM-9 W4 utility** for PBO (VP names `pbo_cscv` but no per-seed performance): the u above.
- **SIM-10 availability window**: VP's "after the first W_cal bars" is read as bar index >= W_cal of the stream.
- **SIM-11 the 0.05 tie.** CITL_true is a floating-point sum; a cell mean exactly at 0.05 (e.g. 28 records at
  -0.10 and 28 at 0) can land 1 ulp above it. The test is `|s|/n - 0.05 > 1e-12` (`citl_over`), i.e. VP's strict
  "> 0.05" on the exact value (found by the verifier's independent re-count: session2_p10 seed 5, gate forced ON,
  first label at bar 528 vs 529; tested).

## Change requests to SUT-R (not made here; SUT-R is read-only for this builder)

- **CR-SIM-1** M21's off-hysteresis threshold is the module constant `ref_s12_calib.DELTA_OFF` (0.06). W4 needs it per
  run: the simulator sets it for the duration of one stream (`off_threshold`, restored after; tested). A scenario key
  (e.g. `m21_off`) read by `sutr_calibration.evaluate_gate` would remove the patch.
- **CR-SIM-2** M21 exports no per-cell window statistics of p_prior / p_true, so CITL_true is kept by the simulator in
  parallel, keyed by M21's block index (tau0 // W_blkTau) and pruned to `M21StateX.ring`. An exported per-record
  block id (or a hook on `_add_record`) would make this a read instead of a mirror.
- **CR-SIM-3** a public "window records" read (p_disp of the records in the window) would let ECE_0 be resampled from
  M21's own window instead of the mirror.
- **CR-SIM-4** `M21StateX.lastGate` is a private readout; the CONTROL gate and the veto read it (n_g, S_g, V_g, n_s,
  S_s, V_s, clause bits, ece). A documented read API for the last gate evaluation would freeze that contract.

## SMOKE run (2026-12-18; engineering check, NOT a P6-P1 result)

All sizes are within the SMOKE limit; nothing here is read as a verdict.

- **Unit tests:** 26 tests, OK in ~9 s (28 after the verifier's fixes) (stream moments, the Markov persistence, bridge H/L bounds and pinning, the
  session clock, the truth table against the reflection formula, its monotonicity and SHA-256 cache, patterns, Wilson
  wiring against VP's "20 of 1,000 -> [1.3%, 3.1%]", exact McNemar, ECE / ECE_0 against the analytic noise floor,
  the control clause logic, false-label bookkeeping on a hand-built case (CITL_true equals the mean over the window's
  block suffix; a forced-ON gate labels a uniform +0.10 stream at the first resolution bar), counts on a small run,
  R-113 windows and the 9 / 6 W4 configurations, the off-threshold hook, occupancy input, checkpoint and resume
  (torn line), serial = parallel, the P6-P1 / P6-P1b / W4 aggregations).
- **Main smoke:** `run --H 12 --wcal-input 1200 --bars 2000 --seeds 1-20 --patterns all --jobs 3 --truth-paths
  200000`: 25 patterns x 20 streams = 500 streams in **7 min 41 s** wall (estimate printed 6.2 min; 3 of 4 cores, the
  machine shared). H = 12 and the Custom W_cal 1,200 (= 100 H) are chosen so the gate can open inside 2,000 bars:
  clause (a) needs >= 500 distinct issue bars, G >= 20 closed blocks and a 1,000-bar span, so at H = 60 (S_p = 5) no
  stream shorter than ~2,600 bars can ever show K4. Truth table SHA-256 `598130a6...d15369` (200,000 paths per level,
  SMOKE). Results (FLR_ever, 20 streams each):
  - amended gate (M21 as built): 0/20 on every pattern except tercile1 +0.10 (1/20); calibrated availability 0.27
    over bars 1,200-2,000 (18 of 20 streams ON at some bar);
  - CONTROL ("no proven bias"): session-only +-0.10: 0.40-1.00 (7 of 8 patterns >= 0.85); tercile-only +-0.10:
    0.15-0.50; uniform +-0.10 and calibrated: 0-0.05. The direction of the recorded RT_math prediction (the first
    ARCH text false-labels one-cell bias, the amended text blocks it) is reproduced; the magnitudes are not comparable
    (H 12, 2,000 bars, ~800 bars of possible ON time, vs RT_math's H 60 at 10k / 20k bars), and the recorded 72-86% /
    96-99% are for the decisive size, which only Phase 6 runs;
  - P6-P1b: the veto never fired (no false veto on calibrated streams; no discordant pair: McNemar p = 1, not
    adopted at this size).
- **H = 60 engineering smoke:** `run --H 60 --bars 2000 --seeds 1-3 --patterns calibrated,uniform_p10`: runs, gate
  never ON (as clause (a) requires), availability "na" (no resolution bar at or past W_cal = 10,000).
- **W4 engineering smoke:** `w4 --H 12 --bars 1200 --seeds 1-2 --confirm-seeds 3-4 --patterns
  calibrated,uniform_p10`: 9 configurations (effective W_cal 5,000 / 10,000 / 20,000 x off 0.05-0.07), 72 streams in
  27 s; every configuration "incomplete" (2 of 16 decisive patterns), PBO "n/a" (4 seed rows < 32), K4 disabled.
- **Real-data smoke (occupancy):** `occupancy --symbol NQ --tf 1h --bars 2000` (D1 window, the harness loader): the
  full SUT-R engine in 14 s, 297 issue bars; occupancy BSL b1..b7 = 0.20, 0.28, 0.30, 0.38, 0.34, 0.33, 0.13 and SSL
  = 0.18, 0.28, 0.31, 0.46, 0.52, 0.72, 0.54. One window only: it shows the measurement path works, it is not the
  D1/D2 occupancy table. A 5-stream H = 12 run with `--occupancy` set from it ran (13 s): CONTROL 0.8 / 0.6 FLR on
  session3 +0.10 / tercile0 -0.10, amended gate 0.

Outputs stay under the scratchpad (`p6p1_smoke/`); nothing generated is committed.

## Limitations and open items

- The decisive configuration (1,000 streams x 20,000 bars, >= 10^6 truth paths, occupancy from SUT-R on D1/D2) is
  not run: Phase 6's pre-registered run.
- The horizon H of the decisive run is an input (`--H`, default 60 as in RT_math); VP does not fix it.
- Later add-ons (not this gap): V-11 (the per-stream level-error bound and the minimum log-loss beside each
  calibrator) and EP-11 (held-out real-stream FLR) once DEV-59+ exist; the real-stream descriptive arm of P6-P1.
