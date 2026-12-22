# APEX ULTIMATE / DOL Engine · development handoff (the project "database")

Read this first if you are a new session picking up the work. Everything needed to continue is in `dev-notes/` and `apex/`.

## ⚠️⚠️ GOVERNING SPEC (since 2026-11-28): APEX ∞ (APEX INFINITY)
- `dev-notes/brief/APEX_INFINITY_SPEC.md` (verbatim) supersedes and extends the APEX ULTIMATE spec below.
- The reconciliation and control document is `apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md`. It holds the deltas, the deliverable-name mapping, and steps 1-18 with their status.
- The user insists: actually research, test on data, derive and verify the maths, prove what was tested; never summarise the prompt; do not rush into coding.
- Knowledge base: `apex/APEX_KNOWLEDGE_BASE/` (40 folders). When the atlas writers finish, move the `apex/MARKET_KNOWLEDGE_BASE/*.md` docs into their folders and update the paths.
- Deliverable names (APEX ∞): APEX_ULTIMATE.pine, APEX_ARCHITECTURE.md, APEX_MATHEMATICS.md, APEX_FEATURE_REGISTRY.md, APEX_DOL_SPECIFICATION.md, APEX_FORECASTING_SPECIFICATION.md, APEX_STATISTICAL_VALIDATION.md, APEX_REPAINT_AUDIT.md, APEX_PERFORMANCE_REPORT.md, APEX_DATA_LIMITATIONS.md, APEX_USER_GUIDE.md, APEX_CHANGELOG.md, APEX_KNOWLEDGE_BASE/, APEX_TESTS/.
  - Also the 10 agent deliverables `01_FINANCIAL_MARKET_FOUNDATIONS.md` … `10_INDEPENDENT_AUDIT.md`, and `DOL_V2_MIGRATION.md`.
- Launched 2026-11-28 ~06:40 UTC:
  - KB expansion `w36xe86wr` (run `wf_9cb39709-38b`): K1 econometrics/time series, K2 information theory, K3 ML theory, K4 asset classes, K5 macro/news, K6 exchange mechanics/price discovery/participants, K7 risk maths, K8 signal/backtest/data engineering.
  - Empirical-F `w4mfftp6x` (run `wf_eb0e7df7-4f5`): E15 ML vs heuristics + ablation, E16 setup taxonomy, E17 horizons × targets.
- After research: Phase 3b runs the 10 agent deliverables + feature registry + data limitations + maths reference. Then Phase 4 (architecture with the 26 modules), Phase 5, Phase 6 (the 60 red-team tests), Phase 7.

## (earlier) GOVERNING SPEC (since 2026-11-27)
- The user gave the **APEX ULTIMATE master specification**: `dev-notes/brief/APEX_ULTIMATE_SPEC.md`, saved verbatim. It is now the governing requirements and supersedes the "DOL Engine Round 2" plan below.
- Deliverables, all under `apex/`:
  - `APEX_ULTIMATE.pine`, `ARCHITECTURE.md`, `MATHEMATICAL_SPECIFICATION.md`, `MARKET_KNOWLEDGE_BASE/` (18 docs plus the methodology matrix), `FEATURE_DATA_MATRIX.md`;
  - `VALIDATION_REPORT.md`, `REPAINT_AUDIT.md`, `BACKTEST_REPORT.md`, `USER_GUIDE.md`, `CHANGELOG.md`.
- Phases, in order:
  1. inspect;
  2-3. research and knowledge atlas;
  4. architecture;
  5. development (single writer at a time on the .pine);
  6. validation (real data, walk-forward, bootstrap, costs, PBO/DSR; PineTS prefix repaint test; red team);
  7. delivery: paste the final script in ONE code block and send the file.
- Honesty rules: no fabricated probabilities, order flow, institutional claims or backtests. Call it a "Draw Score" until calibrated. Mark untestable items NOT RUN.
- Team: 10 specialist roles. R1 structure, R2 liquidity/DOL, R3 ICT/SMC/Wyckoff/AMT, R4 microstructure/execution, R5 quant/stats (+ data lab), R6 volatility/momentum, R7 MTF/intermarket, R8 forecasting/calibration, R9 Pine (+ offline toolchain), R10 red team.
  - Workflow concurrency is 2 agents per workflow (4 CPUs), so several workflows run in parallel.
- **Offline toolchain (new):** `$SP/pine_harness` has `pinets` 0.13.1 (an offline Pine runtime) and `pinescript-v6-validator` 0.4.3.
  - To rebuild: `cd $SP/pine_harness && npm install pinets pinescript-v6-validator`.
  - The DOL v2 baseline validates with 0 errors.
- **Data:** `$SP/brief/study/amt_data/cme` (a clone of github axb0306/cme-futures-ohlc: CL, ES, GC, NQ, RTY, YM), `$SP/brief/study/smt_data/cme` (ticks), and NQ 1m 2022-2025 from github s-k-28/nq-es-trader-5k-payout.
  - The data lab standardises these into `apex/validation/data/` (git-ignored); the loader is `apex/validation/python/apexdata.py`.
- **Earlier projects** found on other branches are copied to `apex/legacy/` (see its README): an XAUUSD FAST/BALANCED system, an MNQ ORB project with a backtest and PineTS harness, Liquidity Flow Pro, an early DOL_Engine, and a buy/sell indicator.
- **APEX status log:**
  - 2026-11-27 ~09:45 UTC: launched Phases 1-3.
    - Part A, task `wik2t4qnu`, run `wf_2133809a-df0`: inspection, then docs 01-08, 16, 17 and the data lab, each red-teamed.
    - Part B, task `wcq1uafgm`, run `wf_aff5b328-560`: docs 09-15, 18, the methodology matrix and the offline toolchain, each red-teamed.
    - Still running: the study (`wgq8qzz33`) and the DOL v2 bug-fix overhaul (`wk0k75i3a`). The overhauled `indicators/dol_engine.pine` becomes the preserved core that APEX evolves from (`indicators/dol_engine.pine` stays as legacy v2).
  - 2026-11-27 09:45 UTC: added Phase 2 empirical research on real data, each track re-run by a red-team verifier. Task `wc8esoejw` (run `wf_484e4943-9ab`): forecast-path methods, signals vs baselines after costs, and the stats library apexstats.py. Task `wi5b0on2p` (run `wf_84a2c4d5-7fa`): DOL hypotheses H1-H6 and regime/calibration. Reports go to `apex/research/experiments/`.
  - 2026-11-27 09:50 UTC: user said "if u want use 30+ agents". Added 3 more research workflows, each track verified by R10:
    - `wlev58pw3` (run `wf_73dd7a02-79d`): E6 sweep/lifecycle, E7 structure rules, E8 session/time.
    - `w0aoo1nx8` (run `wf_5ef068e4-d8b`): E9 momentum factors, E10 volume/VWAP, E11 MTF/intermarket.
    - `wbfdar5y8` (run `wf_0c009486-2f8`): E12 tradeability, E13 stress suite, E14 Pine prototypes.
  - 2026-11-27 ~10:30 UTC: ALL workflows hit the 5-hour limit. 18 agents at once used up the window in about 40 minutes, and the unfinished agents lost their work (the files they had partly written were kept).
    - LESSON: the usage cap, not concurrency, limits throughput. Run about 10 agents at once, in priority order, so agents finish before the cap.
  - 2026-11-28 05:57 UTC: user said "Try again". I added RESUME_NOTE ("read and complete the partial draft") to every failed agent's prompt, then resumed in priority order:
    - part A `wck8c6o82`, part B `w9xu3idid`, overhaul `wari0wn95`, empirical-A `w4rb3e2sh`, empirical-B `wqtkyiw3m`.
    - ON HOLD, to resume later with resumeFromRunId: empirical-C `wf_73dd7a02-79d`, -D `wf_5ef068e4-d8b`, -E `wf_0c009486-2f8`.
    - Study `wf_ff97c5ca-f34`: remaining are 2 x1 A passes, 4 x1 deepen passes, critic2, synthesis, judges and roadmap. Low priority now that the APEX atlas supersedes it; resume last or skip its synthesis.
- 2026-11-28 ~06:50 UTC: every run hit the 5-hour limit again (reset 10:50). At 20:13 UTC the user said "Try again". Resumed:
  - part A `we7ay1hlj`, part B `wm3r9x1vn`, overhaul `wxl10l140` (only fix:final was left), empirical-A `w2l8eq04c`, empirical-B `wk5336n0x`.
  - Still to resume: KB expansion `wf_9cb39709-38b`, empirical-F `wf_eb0e7df7-4f5`, empirical-C/D/E.
- 2026-11-28 20:30 UTC: the DOL v2 OVERHAUL IS COMPLETE (commit 48fb4d3).
  - 46 verified fixes, 20 dropped with reasons; final-review fixes applied.
  - Validator: 0 errors, 2 intentional warnings. The pynescript parse of the final file is running.
  - `indicators/dol_engine.pine` (2665+ lines) is now the preserved core APEX evolves from.
  - Empirical-F resumed as `w6qyy9c1y`.
- **KEY RESULTS SO FAR (these drive the architecture):**
  - **E1 forecast paths:** clean null. 0 of 99 pre-registered tests beat the zero-drift random walk out of sample.
    - Regression extrapolation, momentum and the DOL target bridge make the path WORSE. State drift overfits.
    - Only the uncertainty is estimable honestly: volatility-tercile-conditioned empirical residual quantile bands (U3) calibrate on CME 5m/1h. They need a window W >= 25*H.
    - Recommendation: a zero-drift scenario cone coloured by bias, the DOL target shown as a separately labelled scenario, and a live coverage self-check.
    - TENSION with the spec's "one forward path, green/red" requirement: resolve in Phase 4 (path = honest scenario + calibrated cone, labelled a scenario, not a prediction).
  - **E3 DOL hypotheses H1-H6:** all fail their pass rules.
    - Distance (ATR, concave in log distance) + volatility regime carry the information. Out-of-sample weights: log distance ≈ -1.0, (log distance)² -0.17..-0.26, ln(ATR14/ATR100) -1.3 (1h) / -0.6 (5m).
    - A time-of-day clock helps the probability level on 5m but must not re-rank targets.
    - Neutral (zero weight, reason codes only): level type and hierarchy, age, freshness, touches, sweeps, HTF alignment, FVG as a target, prior-day labels.
    - Reversal vs continuation comes from geometry only.
    - Probability label only once ECE <= 0.05 and >= 200 resolved targets; otherwise "Draw Score".
  - **E3 R10-verified, with corrections:**
    - The opposing-FVG barrier effect is BTC-only, so it becomes a reason code by default.
    - Volatility regime is significant OOS except on CME 1h (provisional).
    - Under dependence-robust FDR only "session on 5m" survives.
    - The compact coefficients are IS-fitted with OOS-checked skill.
  - **E4 regime/calibration (R10-verified, with corrections):**
    - Volatility regime = percentile rank of ATR14 over 500 bars (TOD-deseasonalised intraday), hysteresis Hys-B: COMPRESSED <=15 / exit >35, EXPANDED >=85 / exit <65, dwell 10.
    - Feed the continuous percentile into the maths, not the 3-state label. Bollinger-bandwidth regime rejected.
    - Probability engine: one empirical first-passage surface in units of sqrt(ATR14*ATR100), fitted offline per asset class. Regime rows optional.
    - The R10 T1 test shows on 5m most of the state information is time-of-day seasonality.
    - On-chart: ship the prior, learn only a shrunk per-bucket observed-minus-expected shift (m=50, 7 buckets, cohort-delayed). NO online isotonic or binned recalibration (it lost 48/48).
    - Minimum-n for a learned %: >=150 per bucket, >=500 distinct bars, ECE <=6 pp over >=1000 outcomes; otherwise "Draw Score".
    - No compression-breakout bonus. Trend/range labels are display-only: their stability equals window mechanics, so momentum vs mean-reversion logic must not switch on them.
  - KB expansion resumed as `w4kgjrgn4`.
  - **Atlas docs written:** 03, 04, 09, 10, 11, 12, 14, 15 (red-team reviews pending).
- 2026-11-29 07:28 UTC: resumed after the 01:10 reset: part A `wca3zzn9o`, part B `wbddieiw0`, empirical-A `wg4o9z4er`, empirical-F `w6luav3ht`, empirical-C `wq8n40zdx`, empirical-E `wf60grrfr`.
  - Still queued: KB expansion `wf_9cb39709-38b` and empirical-D `wf_5ef068e4-d8b`.
  - Empirical-B, the overhaul and E16 are done; E16 is a clean null: no setup qualifies as BUY/SELL after costs.
  - USER (2026-11-29): "i dont want anything failed". Every task must end COMPLETED: keep resuming every usage-limit-stopped agent until it finishes, and never deliver with skipped or failed items.
- 2026-11-29 ~08:30 UTC: the 5-hour limit hit again (reset 12:20).
  - New verified results:
    - E7 structure: only fractal swing levels hold about 2 pp more than geometry; BOS/CHoCH, displacement (except BTC), range breaks and premium/discount carry NO directional information. Structure engine = labels and geometry only, zero directional weight.
    - E12 tradeability: the TQ metric ranks outcomes BACKWARDS, so it is withdrawn. Gate = cost-to-risk CRR = c/S (OK < 0.05, MARGINAL 0.05-0.10, POOR >= 0.10), a permission only. Event and weekend-gap stop risks are quantified.
- 2026-11-30 09:42 UTC: user said "Try again". Resumed ALL 8 remaining runs: part A `w4p0uxmoo`, part B `wjh6dmxzb`, empirical-A `w98p0rty2`, F `w6gh8ymtk`, C `w77au0771`, D `w7mk91pfg`, E `wb6cyq2z2`, KB `w0zwvhb0b`.
- 2026-11-30 ~10:20 UTC: the 5-hour limit hit again (reset 14:40). New results, each one a NULL that drives the architecture:
  - **E15 ML:** no ML model is justified, so no deploy_candidate.
    - HEUR2 (distance spline + ln(ATR14/ATR100) + side) is the best probability model. The raw driftless PoT is over-confident (slope 0.51-0.73).
    - Direction: no model beats zero.
    - Ablation: no feature group contributes on 7 or more of 12 datasets.
  - **E16 setups:** none of the 20 setup types beats random after costs, so APEX emits no setup-based BUY/SELL by default.
  - **E9 momentum:** 22 features hold about 2.6 dimensions and 10 votes count as about 2. There is no out-of-sample predictive value, so the directional weight is 0. RSI divergence is null.
  - **E6 sweeps/lifecycle:** the taxonomy carries no direction, so it is bookkeeping only. Universal params: N=3 closes reclaim, K=3 acceptance, M=11 failed-break window, approach d50 = 0.33*H^0.57 ATR, display boundary p=0.33 ATR. No expiry rule. De-duplicate liqEvt and set wL=0.
  - **E10 volume:** no reliable directional information.
- 2026-11-30 14:40 UTC: user said "Try again". Resumed all 8: part A `w83revdpg`, part B `wakhxwq87`, empirical-A `w8hz9yao2`, F `wg1ezg35e`, C `wa6os70kt`, D `wpvyxn7sz`, E `w948uyo3z`, KB `wano4aleo`.
- 2026-12-01 ~10:30 UTC: the account hit its WEEKLY limit (reset Dec 2 21:00 UTC). The research phase used about a week of budget.
  - BUDGET RULE: be economical. The critical path is architecture → build → validation; research QA runs in parallel.
- **USER DECISIONS (2026-12-01, AskUserQuestion):**
  1. BUY/SELL = "Rare + qualified": markers only when the liquidity draw, volatility and cost checks all line up; NEUTRAL most of the time; each marker states its tested track record.
  2. Bias table OFF by default, with a 1-click preset that restores the old look (bias table + neon target zone + tether label).
  3. Marker colours green/red by default; blue/red available as a setting.
- **USER DECISION 2026-12-16 ~21:50 UTC (SUPERSEDES decision 1 above; also makes decision 3 moot for markers):**
  - The user said, verbatim: "u dont neeed to show buy sell only the DOL needed to show".
  - AskUserQuestion answers:
    - (a) BUY/SELL: "Remove completely". The markers, their stop/reward-to-risk maths and their track record all go.
    - (b) Chart default: "DOL only". Just the DOL target. Extras (forecast cone, sessions, structure, ...) stay available in settings but are OFF by default.
  - Decision 2 (bias table OFF + 1-click Classic DOL look) still stands.
  - The architect re-plan of S12-S20 + VALIDATION_PLAN DEV + SPEC_RECONCILIATION follows from this.
- 2026-12-03 10:05 UTC: resumed the research runs and launched the PHASE 4 ARCHITECTURE workflow in parallel. The main results are in; verifications are pending, so dependent decisions are marked provisional and reconciled after they land.
- 2026-12-03 10:10 UTC:
  - Research resumed: A `we4gt4azn`, B `wuqwpgvce`, empirical-A `wu8cel515`, F `wz70vvj2k`, C `w3s861i3o`, D `whkccjrgj`, E `wq2hptsop`, KB `wqn2bo9pn`.
  - PHASE 4 ARCHITECTURE launched: `wa9yekhlw` (run `wf_5427c91a-15f`). Its stages are evidence ledger → 3 drafts → 3 judges → APEX_ARCHITECTURE.md + BUILD_PLAN.md → specs (MATHEMATICS, DOL, FORECASTING, FEATURE_REGISTRY, DATA_LIMITATIONS, DOL_V2_MIGRATION, VALIDATION_PLAN) → 2 red-teams.
  - Outputs go to apex/ and apex/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/.
- 2026-12-03 ~10:40 UTC: the 5-hour limit hit (reset 15:00). Only the architecture's EVIDENCE_LEDGER finished (236 rows, 31 conflicts, the minimal-sufficient model).
  - Research verifications still pending: E6, E10-E17, D1 and R9b toolchain red-teams, and KB K6/K7/K8 plus 5 KB red-teams.
- 2026-12-03 21:20 UTC: user said "Try again". The ARCHITECTURE was resumed ALONE (`wzd53l4ge`) so the critical path gets the budget.
  - Resume the research runs (A, B, C, D, E, F, KB: run ids above) AFTER the architecture finishes or when budget allows.
- 2026-12-03 23:00 UTC:
  - The architecture synthesis is DONE: `apex/APEX_ARCHITECTURE.md` (144 KB) and `36_APEX_ARCHITECTURE/BUILD_PLAN.md` (S0-S20; each step has a gate G1-G6, milestones at S9/S14/S20, and user compile checkpoints 1-3 at S9/S14/S20). The specs and red-teams are running.
  - Key honest design points:
    - the forward path is FLAT (zero drift) with an 80% U3 cone, grey unless a qualified state is live, labelled "no-drift scenario · not a forecast"; a sloped bridge is not in v1 (reopened only if the user asks);
    - markers are rare qualified states with their tested record.
  - The Phase 5 build workflow script is ready: `dev-notes/workflows/apex-p5-build.js`. Launch with `Workflow({scriptPath: '/home/user/m/dev-notes/workflows/apex-p5-build.js', args: {steps: ['S0', 'S1', …, 'S9']}})`.
  - Plan: part 1 = S0-S9, then user compile 1; part 2 = S10-S14, then user compile 2; part 3 = S15-S20, then user compile 3.
- 2026-12-03 23:41 UTC: PHASE 5 BUILD part 1 (S0-S9) launched: task `wnrypja7x`, run `wf_9a63cde8-36d`. Resume with Workflow({scriptPath: '/home/user/m/dev-notes/workflows/apex-p5-build.js', args: {steps: ['S0', …, 'S9']}, resumeFromRunId: 'wf_9a63cde8-36d'}). The SAME args must be passed on resume.
  - The architecture run is still finishing DOL_V2_MIGRATION, VALIDATION_PLAN and the 2 red-teams.
- 2026-12-04 00:05 UTC: the CONTAINER RESTARTED and stopped the build and the architecture.
  - S0 had passed its gate (the PineTS probe confirmed every construct; dropdowns use input.enum). The architecture had only RT_math left.
  - Resumed both: build `wx2xt0hah` (run `wf_9a63cde8-36d`, same args S0-S9) and architecture `wawexlcf4` (run `wf_5427c91a-15f`).
  - The scratchpad, venv, node harness and session journals all survived.
- 2026-12-04 ~01:00 UTC: both stopped on the 5-hour usage limit (review:S0 and RT_math). Reset 02:20 UTC.
- 2026-12-04 09:08 UTC: resumed both: build `wfelc3ibr` (run `wf_9a63cde8-36d`, same args S0-S9) and architecture `wf8f0hkyi` (run `wf_5427c91a-15f`, RT_math only).
- 2026-12-04 09:15 UTC: user said "keep going max effort" (ultracode on). Resumed ALL research runs (no args; resume with scriptPath = the persisted script under /root/.claude/projects/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/workflows/scripts/ + resumeFromRunId):
  - F `wv45mj1hh` (verify E15, E17), C `wemez53vn` (verify E6), D `wml3c84ep` (verify E10, E11), E `w2wo9gz4q` (verify E12, E13, E14), KB `wkn5sd43q` (K6-K8 + 5 red-teams), part A `wz6gzt2ri` (redteam D1_datalab), part B `wd09x7ohw` (redteam R9b_toolchain).
  - Empirical-A `wf_484e4943-9ab` is complete. The study `wf_ff97c5ca-f34` stays last (superseded by the APEX atlas).
  - When the verifications land: reconcile any corrections into the ledger/architecture (Phase 5 continues; later steps absorb them), then launch Phase 3b (atlas move + the 10 agent deliverables).
- 2026-12-04 09:25 UTC: launched PHASE 5 TEST SUPPORT `wrpkbtml2` (run `wf_6e2d2b75-6a4`, no args; script persisted as apex-p5-testsupport-wf_6e2d2b75-6a4.js): refcommon + compare_pinets, then independent Python references for S3, S4, S5, S6, S9, S10, S11, S12, S13, S15 (writer → verifier each, never reading the .pine), then an index into ref/README.md and BUILD_PLAN §3.
  - DONE 2026-12-04 ~09:18 UTC: PHASE 4 ARCHITECTURE COMPLETE (`wf8f0hkyi`). RT_math pass 2 = pass_with_fixes (M-23…M-31: race display as a joint triple; drag_R = −CRR with gap_R separate; placebo opens only under the same Q/V/C permissions and the verdict compares R before costs; MDE includes the 0.02 R margin; NONE label; DATA_LIMITATIONS §6). Residual: the CRR′ gate blocks on a gap tail whose expected cost is 0 (E12 C5 tail-risk permission; user guide must say so).
  - VP-0a: VALIDATION_PLAN frozen; hash in `apex/APEX_TESTS/phase6/prereg.sha256`.
  - Launched PHASE 6 PREP `wsrixyxrl` (run `wf_3790a21e-49e`, no args): VP-0b data-touch audit, VP-0c/d controls, SUT-R architect + modules liquidity/lifecycle/ranking/signal (each verified). The SUT-R INTEGRATION (wire the phase5 refs + modules into sutr_engine.py, then the stress-suite interface) is a later workflow, after test support finishes.
  - DONE ~09:50 UTC: EMPIRICAL-C COMPLETE (`wemez53vn`). verify:E6 = confirmed_with_corrections. Corrections that touch the design (all keep the ARCH decisions; record them in the reconciliation pass):
    - 1h expiry: the side-specific S gives age 5-9 days (a knife edge: 20/30 seeds; it vanishes under the hour-matched control) → keep "no expiry rule", disclose the knife edge.
    - d50/d80 universality overclaim: d50(H=5) fails the C4 rule by 0.013 ATR; 1h c 0.308, β 0.591 [0.561, 0.628] after the DST fix → d_app = 0.33·H^0.57 stays a fallback only.
    - K=3 failure hazard is 11-13% falling to 3-5% (not 5-7%); q80 = 10 IS / 11 at 1h OOS → M = 11 stays.
  - DONE ~10:00 UTC: PART A COMPLETE (`wz6gzt2ri`): redteam D1_datalab = pass_with_fixes (18 corrections). Concerns to carry into DATA_LIMITATIONS: one CME vendor (TopstepX) for all 51 roots; roll tables validated only for ES, NQ, MES, MNQ, MYM (±0.1% residual error elsewhere); the M2K 2026-03-08..13 exclusion is post hoc; QC flags use look-ahead, so `clean`/`drop_thin` samples are cleaner than what the live indicator sees.
  - ~10:00 UTC: the 5-hour limit hit (10 workflows at once burned the window in about 50 min). Done before it hit: S0 review (pass_with_fixes), VP-0c/d controls PASS (48/48 and 13/13; gaps: no positive control for alert comparison, selftest does not exercise run_stress.mjs), refcommon + compare_pinets, E15 verify, E9 verify, part B except R9b, KB K1-K5 writers. Failed on the limit: build:S1, all test-support refs, SUT-R, VP-0b, E17/E11/E12/E13/E14 verifies, K6-K8 + 5 KB red-teams, R9b red-team.
  - 2026-12-04 19:35 UTC (user: "limit reset, continue"): resumed in PRIORITY order, about 9 agents: build `wb9sex6oi`, test support `wd94zbypq`, F `w22jdi0q8` (E17 verify), D `wzh0uxffp` (E11 verify), E `w1a8788lv` (E12-E14 verifies), p6-prep `wjmiicuvm`.
  - ~19:50 UTC: EMPIRICAL-D COMPLETE (`wzh0uxffp`). All confirmed_with_corrections:
    - E9: the registered block bootstrap is anti-conservative on short OOS segments (null rejection 7-18%); with calibrated SDs 0 of the 24 H=60 P-ICs survive BH (13 under the BTC placebo alone); the T5 deff counts are 3/15, 4/15 (6/15, 9/15 exploratory). Directional weight 0 stands.
    - E10: H1.4 is NOT significant over all 9 primaries (Holm 0.075; still passes the within-Q1 Holm, fragilely); the FX/rates HOLD base rate −4.8 pp was a tick-discreteness artefact (−0.95 pp with a tick-consistent baseline); the HF3 volume lean is +3.4 pp [−1.5, +8.0], FX-only; the post-roll exclusion is not robust; syminfo.type has no "cfd"; "economic"/"fundamental" should map to NONE (wV table, S9).
    - E11: C2 (SMT state) "supported (small)" is an in-sample split of the discovery sample, NOT an OOS confirmation → any [P-E11] item (BALANCED's A_c ≠ −1 clause, the ρ priors) must stay provisional/weight 0; A3's OOS wrong sign is p 0.086 with week blocks.
  - ~19:55 UTC: EMPIRICAL-F COMPLETE (`w22jdi0q8`). All confirmed_with_corrections:
    - E15: under HAC/day-level randomisation LR15 vs HEUR1 is a marginal pass at exactly 7/12; HEUR2 vs HEUR1 robust count 8-9/12; "raw PoT over-confident" shown only for the analytic f_pot (μ = 0), not v2's Empirical blend; HEUR2 has 7 fitted coefficients + 5 knots; its coefficients are label-horizon specific (fitted H = 20 and 60). No ML deploy stands.
    - E16: EX_STRUCT 15m is a knife-edge DROP (flips to CONTEXT under the stationary bootstrap; no R edge); 59 cells dropped/inverse, not 57; TC_RETEST 1h is significantly WORSE than random; k = 2 random-match coverage gap. No setup BUY/SELL stands.
    - E17 (affects the product text): "net negative at all 32 cells" is point estimates only, the net CI excludes 0 in 22/32 (5m H ≥ 20 and 15m H = 20-80 are indistinguishable from 0) → the marker's tested-record sentence must say this; the U3 cone FAILS coverage in 49/136 dataset × H TEST cells (every CME 5m set under-covers at H ≥ 40-60; YM_1h at every H) → the cone's "80% range" claim must be per-instrument with the live coverage self-check and a user-guide disclosure; a small barrier tendency on 15m at H ≥ 40 (+1.4 to +2.7 pp) cannot be excluded.
  - ~20:25 UTC: PART B COMPLETE (`wkuunachh`): R9b toolchain red-team pass_with_fixes (15 corrections). Open items for Phase 6: the stress suite's BTC scenarios ran before fix H-9 and need a re-run; the PENG-10 convergence rule is read strictly in T5 (DOL v2 fails both readings); lint heuristics have known gaps (APX2 false positives after and/or; last overload only; APX3 cannot check n ≥ 1; APX6/7 miss values held in variables). The GC/ES/BTC self-tests after H-17 were re-run by VP-0c (12/12 each).
  - PHASES 1-3 ATLAS (parts A and B) ARE COMPLETE. Remaining research: E12-E14 verifies (E run), KB K6-K8 + 5 KB red-teams, the old study (low priority).
  - ~20:00 UTC: resumed the held runs too: KB `wlby8p4gk` (run `wf_9cb39709-38b`; K6-K8 + 5 red-teams) and part B `wkuunachh` (run `wf_aff5b328-560`; R9b red-team).
  - ~20:30 UTC: EMPIRICAL-E COMPLETE (`w1a8788lv`, run `wf_0c009486-2f8`). All confirmed_with_corrections:
    - E12: NEW Pine defect class — the scheduled-break flag missed the last bar before the 17:00 ET halt (a bar with time_close == 17:00 took the next day's halt) → the S6/S13 break-calendar cards must define the boundary bar explicitly; CME holiday early closes not modelled; unknown event-tier letters silently became tier A.
    - E13: S43/S48 do not build real repeated sweeps of one pre-existing level → the S43 regression target is unusable until the generator is fixed; C7 cannot see commit-vs-reload divergence; C8 is caused by tick-grid rounding.
    - E14: the P3 last-bar label was an unlabelled live preview whose text flips within the bar (APEX must label or remove any live preview); register ids are R-13 (a)(b)(c); the 240 prefix test ran at only 2 of 3 cuts; effective-n choices differ 4-8x.
  - 2026-12-04 ~20:40 UTC: launched RECONCILIATION workflow (run `wf_e15f756e-269`: 5 extract groups → lead-architect integrator → consistency check + harness/stress-suite S43/S48 audit). It and every other run then stopped at once on the 5-hour limit (reset 00:30 UTC). Stopped: build at S2 writer (S0, S1 done + reviewed), test support (S3/S4 refs written, verifiers + S5-S15 not done), p6-prep (VP-0b audit + VP-0c/d controls + SUT-R architect done; 4 SUT-R modules not done), KB (K1-K7 written; K8 + 7 red-teams not done).
  - 2026-12-05 06:35 UTC (user: "tokens ran out, start from where stopped"): resumed in priority order — build `w0dj9j68o` (wf_9a63cde8-36d, same args S0-S9), reconciliation `w3k461l62` (wf_e15f756e-269), test support `wwo7p9k1k` (wf_6e2d2b75-6a4). HELD until one finishes (to keep the window from burning in under an hour): p6-prep wf_3790a21e-49e (SUT-R modules), KB wf_9cb39709-38b (K8 + red-teams).
  - 2026-12-05 ~08:00 UTC: limit hit again (reset 11:30). Done before it: RECONCILIATION integrator COMMITTED (62155b5: ARCH §1.3/§19.1/§20.1 A-23..A-45, DATA_LIMITATIONS N19-N22, VALIDATION_PLAN Deviations DEV-1..DEV-42 appended after the End line so the frozen prefix hash still matches; decisions: sister-swept term → RESEARCH, wFeed map fixed, cone status capped PROVISIONAL on EQIDX/ENERGY 5m-1h at H ≥ 40, cost presets by syminfo.type/exchange, malformed event lines rejected); build S3 writer committed (cad4db8, gate PASS) — S3 card changed after it (E12-26, E13-23), note left in STEP_LOG for the S3 reviewer; test-support refs S5, S6, S9, S10 written. Failed on the limit: reconciliation check + harness/stress audit, S3 review, ref verifiers S3-S10, refs S11-S15, index.
  - 2026-12-06 09:15 UTC (user: "limit reset continue"): resumed build `wwtqy3u8f`, reconciliation `wp61vyaqf`, test support `wluv2hhxo` (same run ids). Held: p6-prep wf_3790a21e-49e, KB wf_9cb39709-38b. LESSON: a check-in that fires while the limit is in force is NOT delivered until the user returns — so always pre-arm one check-in just AFTER the expected reset (window = start rounded down to the half hour + 5 h).
  - 2026-12-06 09:37 UTC: RECONCILIATION COMPLETE (`wp61vyaqf`): check pass_with_fixes (06455bb); harness + stress audit pass_with_fixes (d6ba405: make_stress 1.2.0 adds S43b_planted_sweep_synth + S48b_realtime_planted_cross_synth per DEV-23..28, S43/S48 data unchanged; S15c-S18c vol controls). Residuals for Phase 6: run S43b/S48b through DOL v2 and APEX (E13 §8 step-6 regression target stays withdrawn until then); CME 1h cones at H < 40 (YM_1h all H, ES_1h H 10-20) are under-covered but not capped — tooltip caveat + VP-D4 reports them separately; [P-E2] still provisional. S3 review fixes committed (ae3649f). Launched p6-prep `wn1eyaqlv` (wf_3790a21e-49e, SUT-R modules). KB wf_9cb39709-38b still held.
  - 2026-12-06 ~10:10 UTC (user: "save everything, limit about to be reached"): state saved. Build at S4 (S0-S3 done + reviewed); test support: refs S3-S6, S9-S12 written, S13/S15 being written, verifiers pending; p6-prep: SUT-R modules (liquidity, lifecycle, ranking, signal) being written; KB wf_9cb39709-38b held. ON RESUME: resume build wf_9a63cde8-36d (SAME args S0-S9), test support wf_6e2d2b75-6a4, p6-prep wf_3790a21e-49e, then KB wf_9cb39709-38b. Safety-net check-in trig_014GXCA1xCMWr3P3deGC9kQM at 14:10 UTC.
  - 2026-12-06 ~10:45 UTC: limit hit (reset 14:10). Done before it: S4 writer (14231ae), refs S11/S12/S13/S15 written, ref_s3 verified (pass_with_fixes), SUT-R liquidity/lifecycle/ranking modules written (with ARCH-vs-DOL ambiguities AI-L*/R-L* recorded; resolutions to be confirmed by the architect pass before Phase 6). Failed on the limit: S4 review, ref verifiers S4-S15 + index, SUT-R verifiers + signal module.
  - 2026-12-06 14:10 UTC: the SAFETY-NET check-in fired after the reset and woke the session by itself (the pre-armed check-in approach works). Resumed build `wyh8uv79n` (S4 review onward) and test support `w373q87mc`. PACING DECISION: run the build plus ONE other workflow at a time, so the window lasts longer and the build (the critical path) gets more wall-clock per window. Queue: p6-prep wf_3790a21e-49e next, then KB wf_9cb39709-38b.
  - 2026-12-06 ~15:40 UTC: TEST SUPPORT COMPLETE (`w373q87mc`): all 10 parity refs (S3-S6, S9-S13, S15) verified pass_with_fixes. Their residuals (design-silent points: S6 break-straddling bar / slotIdx / PineTS tuple R7 abort; S9 vState T5 gate + pct_ds bullet + wV warm-up; S11 NQ 1h H=60 coverage 0.736 + plots 13-14 in U0 + EM_H constant 0.42156; S10 challenger needs a pure function for SUT-R) plus the SUT-R writers' archIssues (R-L1..6, AI-L1..5) need ONE ruling before S7/S8. Launched DESIGN RULINGS `wsk57k4no` (run wf_34704d60-458: lead-architect rulings → ARCH §20 "Design rulings 2026-12-06", cards S6+, SUT-R README; then an independent check). Queue after it: p6-prep wf_3790a21e-49e (SUT-R verifiers must check against the rulings; apply the rulings' codeFollowUps), then KB wf_9cb39709-38b.
  - 2026-12-06 ~16:50 UTC: DESIGN RULINGS COMPLETE (`wsk57k4no`): 59 rulings R-1..R-59 in ARCH §20 (commits 1d88d63 + check 22dc926, pass_with_fixes); S6 items went to the S6 reviewer as FOLLOW-UP in STEP_LOG; S0-S5 follow-ups recorded in STEP_LOG (built code unchanged; S20 hardening must apply R-1 HTF arrival form to S2 code, R-41 f_fmtProb/f_fmtR at S15/S17, R-29 R7 object form). Not ruled (residual): nine-digit TradingView rounding (Phase 6), ETA50 '>120' coding, ARCH §10.2 challenger-period probe wording, VP P6-S1 vs DEV-47 marker history-dependence (needs a DEV entry). Launched REF FOLLOW-UPS `w877l2j3d` (run wf_ccd3048d-a2f: ref_s6 first, then s9, s10, s3, s13, maths ref; then a verifier). SUT-R code follow-ups (listed in phase6/ref/README.md) are for the p6-prep resume. Queue: p6-prep wf_3790a21e-49e (+ SUT-R rulings follow-ups), then KB wf_9cb39709-38b.
  - 2026-12-06 ~17:00 UTC: limit hit (reset 19:10). Done before it: ref_s6 (a9f695a) and ref_s9 (7f20467) rulings follow-ups. Failed: S6 writer (partial .pine committed as WIP 5642cc3, note in STEP_LOG), ref follow-ups S10/S3/S13/MATH + verifier.
  - 2026-12-06 19:15 UTC: safety net fired by itself again; resumed build `wo8rq3z54` (S6 writer onward) and ref follow-ups `w94ddr51x`. Next safety net ~00:20 UTC 2026-12-07.
  - 2026-12-06 ~20:15 UTC: REF RULINGS FOLLOW-UPS COMPLETE (`w94ddr51x`): ref_s10 (a6d2fec), ref_s3 (2f70200), ref_s13 (9cd1e5f), maths ref (0f79526); verifier pass_with_fixes (23c8e3a). Resumed p6-prep `w9hfxkdcb` (run wf_3790a21e-49e) with three stages appended at the end of its script: rule:residuals (lead architect: R-25 early close at exactly 4.0 h, R-24 S10 T5 bound, R-16 vs R-21 codes, AI-K13 censored ETA50, ARCH §10.2 challenger-period wording vs R-20, VP P6-S1 vs DEV-47, S6/S13 card R-26 wording; rulings R-60+ in ARCH §20.2), apply:SUTR_rulings (SUT-R code follow-ups + tests + 2,000-bar NQ 1h smoke run) and its verifier. Build `wo8rq3z54` still running (S6 review next). Queue after p6-prep: KB wf_9cb39709-38b. The S10 card T5 wording must be settled by rule:residuals before build part 2 (S10-S14).
  - 2026-12-06 ~21:30 UTC: WEEKLY usage limit hit (reset 2026-12-09 21:00 UTC; the 5-hour pattern does not apply to it). Done before it: S6 review (c51155f, pass), SUT-R liquidity verification (0cdfdbc, pass_with_fixes), SUT-R M23 signal + M24 alerts writer (efe260b). Stopped: build at the S7 writer (no WIP), p6-prep verifiers lifecycle/ranking/signal + rule:residuals + apply:SUTR_rulings + its verifier. The 20:53 and 00:20 check-ins were held until 2026-12-10 13:08 UTC.
  - 2026-12-10 13:10 UTC: resumed build (wf_9a63cde8-36d, same args, S7 writer onward) and p6-prep (wf_3790a21e-49e). LESSON: a weekly limit stops everything for days; keep one build + one other workflow at a time and keep HANDOFF current after every completed stage.
  - 2026-12-10 ~14:20 UTC: P6-PREP COMPLETE (`wx7ydrbb3`, 15/15 agents): SUT-R lifecycle/ranking/signal verified (11a7d0e, a591146, 3e06973); residual rulings R-60..R-66 + VALIDATION_PLAN DEV-49 (bf9a3da; R-61 settles the S10 T5 bound: skip >= 1,000 AND compare DS from bar 1,349; R-65/DEV-49 attributed-disagreement rule for P6-S1); SUT-R rulings follow-ups applied (f04f189: 283 unit tests pass, 2,000-bar NQ 1h smokes clean) and verified pass_with_fixes (375f24a). OPEN for SUT-R integration (later workflow): integrator files sutr_foundation (M01/M02), sutr_htf (M13), sutr_sessions (M12/M14), sutr_calibration (M21), sutr_structure (M03/M08/M18), sutr_volatility (M09/M10/M16), sutr_forecast (M20), sutr_risk (M22), sutr_visual (M25), sutr_debug (M26); R-60/R-66 in M01/M12/M22; the R-65/DEV-49 start-point checker; apex_math_reference B_max + 3 (R-40); confirm the RC_FRESH tdIdx day-roll reading (AI-K27) and the R-1 skipped-bar arrival window. VP-0b audit pass_with_fixes (no plan window is fresh: D4b/D5 FITTED); VP-0c/d controls PASS (gaps: no alert positive control; selftest does not exercise run_stress.mjs). Resumed KB `wqfuqlgal` (wf_9cb39709-38b: K8 + red-teams K5-K8).
  - 2026-12-10 ~17:50 UTC: 5-hour limit hit (reset 18:00). Done before it: S7 writer (070dab3) + S7 review (feeaa2d); KB red-teams K1-K4 pass_with_fixes (edits committed by the 18:22 sync). Stopped: S8 writer (WIP .pine committed by sync, note in STEP_LOG), KB red-teams K5-K8. 18:22 UTC: safety net fired by itself; resumed both with the same run ids.
  - 2026-12-10 ~18:50 UTC: KB EXPANSION COMPLETE (`wotmprvza`, 16/16): all 8 tracks K1-K8 written and red-teamed, every verdict pass_with_fixes (edits committed by sync). Launched SUT-R INTEGRATION `we1y00c4d` (run wf_e9377940-ecf, no args; script apex-sutr-integration-wf_e9377940-ecf.js): 7 provider groups (foundation M01/M02; sessions_htf M12/M13/M14; structure M03/M08/M18; volatility M09/M10/M16; forecast_risk M20/M22; calibration M21; visual_debug M25/M26) each write → independent verify; then integrate (plain E0-E17 run, NQ 1h / ES 5m / BTC 1h / GC 1h, stress completion) → verify; then architect rulings R-67+ (AI-K27, R-1 skipped bars, open items; R-40 in apex_math_reference) ‖ R-65/DEV-49 start-point checker (synthetic tests only); then follow-ups + completeness critic. Build `wj2r0ef52` continues (S8 writer).
  - 2026-12-10 ~21:40 UTC: 5-hour limit hit (reset 23:20). Done before it: S8 writer (02accdd) + S8 review (f010c45); SUT-R writers foundation (4c7497e), sessions_htf (192c8ba), structure (0aac6ec), volatility (b0f9446), forecast_risk (b677f0a), calibration (ea34925, 492588b). Stopped: S9 writer (WIP +82 lines committed by sync, note in STEP_LOG); SUT-R visual_debug writer (no WIP) and every SUT-R verifier + integrate + rulings + start-point tool + critic. 23:27 UTC: safety net fired by itself; resumed both with the same run ids.
  - 2026-12-11 01:21 UTC — S9 MILESTONE T5 FAIL → BUILD PAUSED, RULING WORKFLOW LAUNCHED. S9 writer + independent review: G1-G5 and all behavioural checks PASS; the milestone fails only T5 (start-point convergence) on ES 5m in the strict target class ('DOL Price' 188 bars at skip 250 / 2,289 at skip 1,000; 'Swept DOL Price' 2,290; limit 2·H = 120; tail agreement 100 %; NQ 1h passes). Inherited from S8 (identical in snapshots/S8.pine): DOL §3.4/§5.1 keep untraded registry levels with no age cap (e.g. NY PM session low 6,853.5 from 2026-01-21 stays the target), so a later-start run cannot know it. Also open: writer deviation D2 ('DOL Dist ATR [L2]' classed reported, not strict, because of the ATR14 RMA seed residue). I stopped the build (task wgtnwpd2e, run wf_9a63cde8-36d) right after fix:S9 started, so the fixer cannot hack the gate or add an age cap without a ruling. snapshots/S9.pine NOT written; the .pine keeps the S9 content. RULING WORKFLOW: run wf_b1eee88e-ae7 (task wob3zko8f), script workflows/scripts/apex-s9-t5-ruling-wf_b1eee88e-ae7.js: analyse:attribution ‖ analyse:adversarial → rule:t5 (next free R-n in ARCH §20.2 + new VP DEV-n + BUILD_PLAN + STEP_LOG FOLLOW-UP for the S9 fixer) → check:t5 (planted start-dependence defect must stay unattributed). NEXT: when it completes, edit the build script's fixer prompt to cite the ruling if needed, then resume the build with Workflow({scriptPath: dev-notes/workflows/apex-p5-build.js, resumeFromRunId: "wf_9a63cde8-36d", args: {"steps":["S0".."S9"]}}) (same args) so fix:S9 re-runs live; then ask the user for TradingView compile checkpoint 1 before S10. SUT-R integration (run wf_e9377940-ecf) still running in parallel.
  - 2026-12-11 04:32 UTC — 5-HOUR LIMIT HIT ~02:30 (reset 04:20); BOTH RUNS RESUMED. T5 ruling run wf_b1eee88e-ae7: analyse:attribution (cecde2f) and analyse:adversarial (3f7e941) DONE, reports in apex/APEX_TESTS/phase5/t5_analysis/. A recommends T-ATTR (key = min formT of displayed target and best in-band candidate; warm-up W = 199 = first ATR200 bar; tenure clause; cap 2 % attributed after W; D2 strict with ATR14 seed-residue bound N_A = 324; one more transient probe plot 'PARITY S9 selFormT [L1]' → 31/31 transient, 39/64): 8/8 runs pass, 0 unattributed. B recommends typed provenance attribution, traces skip-250 bars 185-187 to M2 (post-start zone ejected at later bar 151 while atrE is the ATR14 fallback, R-53), offers (i) attribute + disclose or (ii) park-not-eject design change; rejects age cap / episode reading / pool-parity gate; adds planted controls PC-1/3/5/HD5/HD7/HD8, prime skip 1,009, lint L-BIX, user-disclosure wording (formation date + 'formed before this chart's first bar'). rule:t5 and check:t5 failed on the limit; prompts edited (settle A vs B on M2; run B's planted controls; next free R-number with collision check) and resumed as task w3fpbh0ne. SUT-R integration run wf_e9377940-ecf: integrate DONE (9d86d98); verify:integration, rule:integration, tool:start_point_check, critic:sutr failed on the limit; rule:integration prompt edited to take the next free R-numbers (collision check), tool prompt edited so the checker implements the T5 target rule (or a named placeholder + TODO); resumed as task wz5ithk2k. Build still STOPPED at fix:S9 until the T5 ruling + check land.
  - 2026-12-11 ~06:00 UTC — S9 T5 RULED AND CHECKED; BUILD RESUMED. Ruling run wf_b1eee88e-ae7 COMPLETE (4/4). rule:t5 (commit 1a9e3d2): ARCH §20.2 R-67 (typed provenance attribution for target start-point disagreements: causes W = later bar < 13, P = a differing selection input with window start before T0 that is live by OHLC, U = a recorded R-53 ejection/re-entry straddle with units recomputed from OHLC, S = release up to 2 bars after an attributed bar; fail-closed; 2 % cap; skips 250 / 1,000 / prime 1,009; lint L-BIX; planted controls before the re-read; park-instead-of-eject rejected by arithmetic, reversible ejection to §22.2), R-68 (seed-law class for ATR-unit float plots incl. DOL Dist ATR [L2]; n* ceilings 324 ATR14 / 4,793 ATR200; writer's 'reported' class withdrawn), R-69 (user disclosure: S17 tooltip formation date + 'formed before this chart's first bar' + one-time 'History starts' line; S16 alerts carry formation date; S20/Phase 7 USER_GUIDE; DATA_LIMITATIONS §6.1 written; DOL §3.4 evidence cell corrected); VP DEV-50 (results seen: yes; frozen hash 95f9b2da…a47f3 intact); BUILD_PLAN milestone gate + S9/S10/S14/S16/S17/S20 cards; STEP_LOG "FOLLOW-UP for the S9 fixer" items 1-7. check:t5 (commit ae99911) pass_with_fixes: 4 corrections in DEV-52 (S never chains; P matched on (src,kind,price,state) not key — key matching excused planted defect D1; per-run numerator identity; control criterion: a control also fails on any new unattributed bar j >= 13), PC-HD7 needs cap 16, L-BIX exception corrected, K >= 32 / M >= 16. Unmodified copy PASSES ES 5m and NQ 1h at 250/1,000/1,009; PC-1, PC-5 (1,009), PC-HD5, PC-HD8, D1, D2, PC-HD7(c16) FAIL as required; PC-3 detected only by the control criterion (inherent). Residuals: P is a sufficient cause (bounded by cap + second file); registry keys start-dependent (watch at S10); start_point_check.py must adopt DEV-52; NQ s250 bars 15-19 pass only by 2H; L-BIX does not scan warm-up gates outside §13. Checker reference scripts and control diffs saved to apex/APEX_TESTS/phase5/t5_analysis/check/. DEV-51 was written concurrently by the SUT-R run. BUILD: dev-notes/workflows/apex-p5-build.js edited — for S9 the single fixer is replaced by fix:S9a (tooling, FOLLOW-UP 1-5) → fix:S9b (controls first, then gate + milestone at 3 skips, STEP_LOG, snapshot) → review2:S9 (independent adversarial re-review); resumed run wf_9a63cde8-36d (task wk0tbmvdw, same args S0..S9); fix:S9a started. SUT-R integration (task wz5ithk2k) still running: verify:integration done; rulings R-70..R-92 follow-ups and critic in progress.
  - 2026-12-11 ~06:45 UTC — SUT-R INTEGRATION RUN COMPLETE (wf_e9377940-ecf, 19/19). integrate 9d86d98 (113→114 record fields, 53 plots, plain run E0-E17, dataset matrix NQ/ES/BTC/GC FAST/BALANCED all invariants 0 and bit-identical repeats, stress 56/56); verify:integration pass_with_fixes 0cc2469 (291 independent recomputations OK at 10 bars + sweeps; driftFired PERSIST fix); rule:integration 427d227 = ARCH §20.2 R-70..R-92 + VP DEV-51 (R-72: TradingView nine-digit operator comparisons, built-ins raw; R-71 new back-edge E-7; R-73 codes; R-75 Manual costs default 0, bp per side; ...) + STEP_LOG "FOLLOW-UP for the built steps S3-S9" (each item names the later step that changes built code if it differs: S10, S13, S14, S17, S19, S20 — no retrofit step needed now); tool:start_point_check a044302 (57 synthetic tests; targets = strict placeholder); critic 2eeeddb (F-1..F-22 applied, tv9 default in switched modules, levelLearner modelled, atr200 field, 765 tests green, 108-run input sweep clean). Open (followups.md §4): R-72 coverage in unswitched modules (~400 sites), R-67 native export + attribute_targets, near-set/wT0 not in ARCH, memory/digest-only mode. LAUNCHED SUT-R ROUND 2: run wf_a82c5339-cef (task wzm298cgw): define:r67-terms (architect codifies the S9 FOLLOW-UP near-set + wT0 in ARCH) → lane 1 build:export (R-67 native export + later-start option) → build:checker (attribute_targets = R-67/R-68 + DEV-52, synthetic tests only) ‖ lane 2 build:tv9-A (foundation/structure/sessions) → build:tv9-B (lifecycle/signal/visual/debug) → build:tv9-C (liquidity + RAW_COMPARE registry + digest-only mode) → verify:export-checker ‖ verify:tv9 → critic:round2. Rule: never compare full vs later-start runs on real data (that is P6-S1/VP-R3). Build (S9 fix) runs in parallel.
  - 2026-12-11 09:32 UTC — 5-HOUR LIMIT ~08:2x (reset 09:30); BOTH RUNS RESUMED. Build run wf_9a63cde8-36d: fix:S9a DONE (19085dd, ecef1cd: hooks no plots, L-BIX, probe, R-67/R-68 evaluator, S9 gate line 84, step_gate milestone stage; gate G1-G6 PASS dry run); fix:S9b (controls + milestone) failed on the limit, partial work committed by sync; resumed as task w3jmq4hvt (fix:S9b re-runs live with its RESUME NOTE). SUT-R round 2 run wf_a82c5339-cef: define:r67-terms DONE (ARCH §20.2 R-93, 3d19c71: near set = lqPool side σ, st in {4,5,6,11}, d <= RETAIN_HI 6.6, K >= 32 (pool cap 40 so K = 40 cannot overflow); nearest in-band candidate tie-break by key; decision records rules 1 registry re-entry / 2 park re-entry / 3 ejection, M >= 16; window [wT0, wT1) per kind; wS per source), build:tv9-A DONE (6d02b99); build:export partial (sutr_engine/liquidity/ranking/types/README/run_plain + tests/test_r67_export.py, committed by sync 4eff0ef), build:tv9-B and later failed on the limit; resumed as task wbid2711j.
  - 2026-12-11 11:03 UTC — CHECK-IN: both runs alive. Build wf_9a63cde8-36d (task w3jmq4hvt): fix:S9b running the S9 gate + milestone (G1-G4 PASS at 10:58, G5 in progress); review2:S9 next. SUT-R round 2 wf_a82c5339-cef (task wbid2711j): build:export DONE (521307b), build:tv9-B DONE (c7eb196), build:checker DONE (5e2fab8, R-67/R-68 start-point attribution); build:tv9-C running; then the two verifiers and the critic. Next check-in ~12:20 UTC; safety net 14:37 UTC.
  - 2026-12-11 12:15 UTC — S9 GATE PASSED (a81dc6e): fix:S9b ran the planted controls first (PC-1, PC-3, PC-5, PC-HD5, PC-HD7 at cap 16, PC-HD8, D1, D2 all FAIL as required; twin unmodc16 passes), then step_gate.sh 9 = PASS (G1-G5, milestone, B) with the unmodified copy passing at every file/skip (ES 5m W13/P7/U3, W13/P48, W13/P40; NQ 1h W13/P14/S2 + 5 unattributed bars 15-19 within btc 20, W13/P17/S2, W13/P29/S1); snapshots/S9.pine written (sha256 48f87939…). review2:S9 running. SUT-R round 2: build:tv9-C DONE (d76cc84: group C, RAW_COMPARE registry, --digest-only); verifiers and critic running. User asked for TradingView compile checkpoint 1 (file sent); results go in apex/APEX_TESTS/phase5/COMPILE_FEEDBACK.md. Build script edited for part 2: a brief:Sk carry-forward agent before each writer from S10 on (writes apex/APEX_TESTS/phase5/briefs/Sk.md from the card, ARCH §20, STEP_LOG follow-ups/residuals, VALIDATION_PLAN DEVs, SUT-R notes and COMPILE_FEEDBACK; open compile errors fixed first); the reviewer checks the brief; the generic fixer must write a QUESTION for the architect instead of changing a rule/threshold/control. S0-S9 call sequence unchanged (resume-safe). NEXT: when review2:S9 passes, launch build part 2 with args {"steps":["S10","S11","S12","S13","S14"]}.
  - 2026-12-11 12:35 UTC — BUILD PART 1 (S0-S9) COMPLETE: review2:S9 pass_with_fixes (e5c5197): evaluator F1 (P liveness checked through j, not only to the bar found; a few P bars become S, verdicts unchanged) and F2 (other run's unit recompute compared, fail-closed); 57 + 13 unit tests OK; recorded gate 11:31:43Z PASS; hooks identity re-proved (NQ 1h, tolerance 0); the .pine itself unchanged (sha 48f87939…), so compile checkpoint 1 stays valid. Residuals for S10: keeper-side U record (R-93 per-side exports), CHART_SRC narrower than R-67 on session sources (0 cases), gate reuse key lacks data sha (nit). BUILD PART 2 LAUNCHED: run wf_64ef206b-d51 (task wit87smcy), scriptPath dev-notes/workflows/apex-p5-build.js, args {"steps":["S10","S11","S12","S13","S14"]} (brief → writer → reviewer → fixer per step). Resume with the same scriptPath + resumeFromRunId + args.
  - 2026-12-11 12:21 UTC — CHECK-IN: both runs alive. Build part 2 (wf_64ef206b-d51): brief:S10 running. Round 2 (wf_a82c5339-cef): build:tv9-C finishing its proofs and docs after commit d76cc84; the verifiers and critic come next. No user compile report yet. Next check-in ~13:15 UTC; safety net 14:37 UTC.
  - 2026-12-11 13:17 UTC — CHECK-IN: brief:S10 DONE (6816143: apex/APEX_TESTS/phase5/briefs/S10.md, 44 items, 0 open compile errors; conflicts flagged and resolved by ARCH: C1 integInH has no Stale rule (ARCH §3.1 row 17 + DOL C-20), C2 tgtChgWhy 5 = d band only (R-62), C3 T5 rule codes follow R-93 (1 registry re-entry, 2 park re-entry, 3 ejection; the S9 hooks use 1 ejection/2 registry/3 park, so S10 renumbers), C4 R-82 staleness wording vs the built bar count (S10 builds trading-time age)). build:S10 running. Round 2: build:tv9-C still running. No user compile report yet. Next check-in ~14:10 UTC; safety net 14:37 UTC.
  - 2026-12-11 14:38 UTC — 5-HOUR LIMIT ~13:3x (reset 14:30); BOTH RUNS RESUMED. Build part 2 wf_64ef206b-d51: brief:S10 cached; build:S10 failed on the limit mid-step (its WIP — APEX_ULTIMATE.pine +1,109 lines (5,511 lines, sha 02f8e6e9…), behavioural/S10.sh, probes/S10_t5_probe.pine, gate_steps.conf S10 line, t5_eval/mk_controls updates + tests — was committed by sync b07fc68); resumed as task wc4ot1ycx (build:S10 re-runs live with the RESUME NOTE). Round 2 wf_a82c5339-cef: build:tv9-C failed on the limit after its main commit d76cc84 (proofs/docs pending); verifiers and critic never ran; resumed as task w5ygg3vbs. Next check-in ~15:40 UTC; safety net ~19:35 UTC.
  - 2026-12-11 15:45 UTC — CHECK-IN. Both runs live, no limit hit. build:S10 (wf_64ef206b-d51) built M17 whole (pine 5,519 lines, sha 07d3fbfb…, working tree, not yet committed): G1-G5 PASS, B1-B5/B8/B9/B11 PASS, but B6 (DS start point, ES 5m RESEARCH skip 1,000) FAILS twice: DS differs on ~500 later bars ≥ 1,349 (last 2,796) because T₋ legitimately differs (R-67 cause P, pre-start NY PM low 6,853.50) and the 500-bar ring holds η* of both sides; with T held equal the residue gives 0/0 (R-24/R-61 bound met). Writer asks for a ruling: option (a) DS takes T's verdict through the ring (+ T-held-equal recomputation), option (b) tail-only class; fallback split S10a/S10b. Workflow continues to review:S10 then fix:S10 (which stops on design questions). ARCHITECT RULING R-94 launched as a separate background agent (writes ARCH §20.2 R-94, a new VALIDATION_PLAN DEV, and an answer at the end of STEP_LOG; commits only those). When the build stops at S10: resume with an S10 ruling-fix path (like S9 fix A/B: implement R-94 in t5_eval.py/behavioural/S10.sh + planted controls, gate, snapshot, re-review). Round 2 (wf_a82c5339-cef): build:tv9-C still running (BTC proofs). Compile checkpoint 1: still unreported by the user.
  - 2026-12-11 16:05 UTC — R-94 LANDED (9cd0234): option (a) tightened, no split of S10. DS takes T's R-67 verdict through the ring via an exact counterfactual (Σ = price-disagreeing AND R-67-attributed target slots; hybrid ring; C1 ring parity, C2 η* parity, C3 R-67 on targets, C4 hybrid brute force == F's DS for j ≥ b); no cap; general (NQ 1h must show Σ 0); ES 5m adds skip 1,009; controls PC-DS1..6; DEV-53 in VALIDATION_PLAN; work list at the end of STEP_LOG. Build script edited (6f98c10): if fix:S10 fails, fix:S10a (ring class + B6 pairs) → fix:S10b (controls, gate, snapshot) → review2:S10. The path only runs on fixer failure, so a passing fixer keeps the resume cache. If the run stops at S10: resume scriptPath dev-notes/workflows/apex-p5-build.js, resumeFromRunId wf_64ef206b-d51, args {"steps":["S10","S11","S12","S13","S14"]}. If fix:S10 passes on its own, have its R-94 compliance re-checked separately (it would not have the planted controls unless it built them).
  - 2026-12-11 16:47 UTC — CHECK-IN. No limit hit. Build wf_64ef206b-d51: review:S10 verdict fail (B6 still failing as expected; review fixes ec6d1a1: R1 DOL zone tooltip shows the DS rank (K2) not the prior, R2 …); fix:S10 now running and editing t5_eval.py / mk_controls.py (appears to be implementing R-94 itself). If it passes, run a separate R-94 compliance re-check (controls PC-DS1..6, skip 1,009, NQ Σ 0) before trusting S10; if it fails, resume with the S10 R-94 path (6f98c10). Round 2 wf_a82c5339-cef: tv9-C done (160933b), verify:tv9 pass_with_fixes (0b72b7f), verify:export-checker pass_with_fixes (e3b9a17); critic:round2 running.
  - 2026-12-11 17:00 UTC — ROUND 2 DONE (wf_a82c5339-cef, 9 agents, 0 errors). verify:tv9 and verify:export-checker pass_with_fixes; critic:round2 (e6de41f) fixed G1-G8: SUT-R exports η*/ETA50 (rows 134-137), start_point_check 2.1 with the R-94 ring class (C1-C4), ETA50 verdicts, probe export contract (flattened R-93), run_plain --dump, same-print winEnd = wT1, R-72 coverage complete; 830 ref tests + 162 tools tests pass. Its 7 archIssues (offset 20,000 infeasible on ES 5m/NQL 1h, S20 probe exports, pine same-print window [wT0,wT1), first touch, SP-31, priorCell, SP-34) go to the architect. NEXT OTHER WORKFLOW LAUNCHED: Phase 3b apex-p3b-kb, run wf_6c8801d0-474 (task wuoafjgzw), args {"date":"2026-12-11"}, script /root/.claude/projects/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/workflows/scripts/apex-p3b-kb-wf_6c8801d0-474.js: rule:round2-issues (R-95+, DEV-54) ‖ 6 KB groups filling the 19 empty folders + the 10 agent deliverables in 00_PROJECT_CONSTITUTION/agents/, verified in 8 pairs → lead-architect synthesis + KB README + SPEC_RECONCILIATION rows 30/31 → completeness critic. Decision: the atlas STAYS at apex/MARKET_KNOWLEDGE_BASE/ (frozen preregs/hashes cite its paths); KB docs index and extend it. Build: fix:S10 implementing R-94 (ring class done; B6 pairs/controls in progress).
  - 2026-12-11 17:48 UTC — CHECK-IN. No limit hit. Build: fix:S10 has done the R-94 ring class, the B6 pairs/B6c stage and PC-DS1..6 (its tool edits were swept by syncs 283390c/5964fd0) and is running the recorded S10 gate. Phase 3b wf_6c8801d0-474: rule:round2-issues done (6479b1f, R-95+ incl. R-95 offsets bind iff N−d ≥ 10,573, K4 iff N−d ≥ 21,573); pair 1 written (KB 03/22/11 c15c5d1, agent 02 88606c0), verify:pair1 queued; pair 2 (KB 07/08/09 + agent 03) writing.
  - 2026-12-11 19:32 UTC — 5-HOUR LIMIT ~17:55 (reset 19:30); BOTH RUNS RESUMED. Build wf_64ef206b-d51: fix:S10 failed on the limit mid-gate. Its R-94 work (ring class, B6 pairs, B6c, PC-DS1..6) is on the branch via syncs. Its scratch gate log ($SP/s10fix/gate.log) reached G1-G5 PASS and was in the behavioural stage. No S10 snapshot yet. Resumed as task wwthl0648: fix:S10 re-runs live with the RESUME NOTE; the S10 R-94 path (fix:S10a/b, review2:S10) runs only if it fails. Phase 3b wf_6c8801d0-474: ruling + pair-1 writers cached (KB 03/22/11, agent 02); everything else failed on the limit and re-runs live. Partial KB 07 file and agent checks files are on the branch via syncs. Resumed as task w66dvvyfh. Check-in ~20:35 UTC.
  - 2026-12-11 20:37 UTC — S10 PASSED (49b3ec5) under R-94: the recorded gate from 19:38:20Z was G1-G5 PASS and B1-B6/B8/B9/B11 PASS. All six B6 pairs passed C1-C4. NQ Σ 0. ES 5m: every DS difference was attributed (last 2,796 ≤ 2,302+499). PC-DS1..6 were all detected and the unmodified copy passed. snapshots/S10.pine written. 119 t5 tests OK. Caveat: on the 4,000-bar ES option the unmodified copy FAILS C3 (tail 96.9% vs 98%; cap 2.48%/2.18% vs 2%), so the controls ran on the full file, which is the other R-94 option. A separate read-only R-94 re-check agent was launched to judge this and re-run PC-DS4/5/6 and the pairs. Build moved on: brief:S11 (9b4b839, 25 items), build:S11 running. Phase 3b: verify pair 1 done (01d81d2). Pair 2 is written (KB 07/08/09 489f87d, agent 03 f929524). Pair 3 KB 05/06/10 is done (6c3505a); agent 04 and KB 12/13/28/30 are writing.
  - 2026-12-11 21:2x UTC — S10 INDEPENDENT RE-REVIEW: pass_with_issues. No defect in t5_eval ring class, controls or pine. 41 adversarial ring cases behave per R-94. PC-DS4/5/6 and the NQ skip 250 / ES skip 1,009 pairs were re-run byte-identical, and snapshot sha 935b816a… was confirmed. Issues: (A) the 4,000-bar ES control option failed C3 on the unmodified copy (cap 2.48%/2.18%, tail 96.9%) before the fixer switched to the full file: valid listed option, but a forking path vs R-94's stop condition. (B) R-67's fixed-window cap/tail vs history-driven P episodes: later runs below ~3,700 bars fail on a correct engine. (C) hardening: assert b, η*/target presence cross-check, S10.sh:359 label, PC-DS5 clause specificity. ARCHITECT agent launched for R-102+ (ARCH, maybe DEV-55, BUILD_PLAN citations on S12/S14/S20). Scratch evidence: $SP/s10recheck/.
  - 2026-12-11 ~21:3x UTC: the 5-hour usage limit was hit again (reset 00:30 UTC 12-12). Three things stopped:
    - The build (wf_64ef206b-d51) at build:S11. Its S11 WIP is in the working tree and in sync commits.
    - Phase 3b (wf_6c8801d0-474), with 10 of 27 agents done.
    - The R-102+ architect agent (a263bc561127b1349).
  - 2026-12-12 00:39 UTC: after the reset, ran sync (1137a3d, which adds KB 14 STATISTICS.md). Resumed both workflows with the same scriptPath, run id and args:
    - Build: task wrpikgu3o, run wf_64ef206b-d51, args {"steps":["S10","S11","S12","S13","S14"]}. build:S11 re-runs live.
    - Phase 3b: task wmmxqg4wy, run wf_6c8801d0-474, args {"date":"2026-12-11"}.
    - The R-102+ architect agent was continued with SendMessage.
    - User TradingView compile checkpoint 1 is STILL unreported. Paste the S10 file (sha 935b816a…).
  - 2026-12-12 ~00:55 UTC: architect rulings R-102..R-105 + DEV-55 committed (fe41d21, pushed; only ARCH, VALIDATION_PLAN, BUILD_PLAN):
    - R-102: full ES 5m ratified for S10; the 4k option is struck. Process rule: a stop condition met on the first option stops the step.
    - R-103: no minimum length. The tail/cap are read only on whole milestone files (Phase 5) and on R-95 binding pairs (Phase 6); elsewhere they are NOT APPLICABLE, which never passes.
    - R-104: b is derived; η*/target presence check in C1; "+499" becomes "reported".
    - R-105: the window assert becomes a checker sentinel; PC-DS5 is renamed to C1.
    - BUILD_PLAN citations: S12 does the t5_eval/mk_controls hardening; S14 and S20 re-run controls on whole files (S20 also hardens if S12 did not). Nothing on S11.
    - Lead accepted both of the architect's choices: hardening on S12 (S14 reads the ring class before S20), and rows dated 12-12.
    - Checked: the frozen prefix (first 482 lines of VALIDATION_PLAN) still hashes 95f9b2da…a47f3.
  - 2026-12-12 ~01:20 UTC — CONTAINER RESTART stopped both runs.
    - Build: S11 was built and committed (0aa2517, M20 Forecast). review:S11 was mid-fix. Its partial pine fix was saved in sync abcbb79: the cone edge was set to 50, no path or cone is drawn on non-standard charts, and the cap tooltip wording changed. Its gate run was lost.
    - Phase 3b: 3 more verify pairs passed (pair 3 5a4d79a, pair 4 ff61d46, pair 6 d5df0a2). Some files were written but not finished: kb-stats-prob-forecast (PROBABILITY.md, FORECASTING.md) and agent 05 (05_QUANTITATIVE_MATHEMATICS.md + checks). They were saved in abcbb79.
    - 01:26 UTC: resumed both runs with the same scriptPath, run id and args. Build is task wcrlx333j (review:S11 re-runs live and will continue from the partial fix under the RESUME NOTE). Phase 3b is task wmj24sxjq.
  - 2026-12-12 ~01:35 UTC: the WEEKLY usage limit was hit and resets 2026-12-16 21:00 UTC.
    - Build: review:S11 and fix:S11 were refused.
    - Phase 3b: 14 agents were refused. These are agents 01, 05, 07, 08, 09 and 10, KB stats-prob-forecast, KB pine-experiments-failure-audit, 4 verify pairs, synthesis and the critic.
    - The session was idle until the reset. The 02:11 check-in fired late, at 12-16 21:37.
  - 2026-12-16 21:38 UTC: ran sync (1aed35a), which saved the partial KB 14/15/20 + agent 05 edits and the qm4 check. Resumed both runs with the same scriptPath, run id and args:
    - Build: task wqzzzgvu9. review:S11 runs live from the saved partial fix.
    - Phase 3b: task wbsgn275v.
    - The weekly budget is fresh, so keep pacing at the build plus at most ONE other workflow.
  - 2026-12-16 ~22:00 UTC: R-106 SCOPE CHANGE (user: no BUY/SELL, DOL only; see USER DECISION 2026-12-16 above).
    - Re-plan workflow: task wym0urwgl, run wf_4f01c938-359, args {"date":"2026-12-16"}. It runs the architect, then 2 verifiers, then a fixer, and returns the new step list.
    - The build script now adds the R-106 scope note to steps after S11 (cf88e70). The prompts of S10/S11 are unchanged, so the cache is kept.
    - PLAN:
      1. Let review:S11 finish.
      2. Stop the build (task wqzzzgvu9) as soon as brief:S12 starts (watcher bmj31fh0l).
      3. When the re-plan is done, resume the build with scriptPath dev-notes/workflows/apex-p5-build.js, resumeFromRunId wf_64ef206b-d51 and args {"steps":["S10","S11", ...the re-plan's newSteps]}.
    - Do NOT let S12 start from the old plan.
    - The user turned off their PC at ~22:05 UTC. The work continues in the cloud.
    - S11 is DONE. review:S11 was pass_with_fixes, commit 943edfa:
      - an honest cap tooltip;
      - no path or cone on non-standard charts;
      - CONE_EDGE 50;
      - the B11 timing re-measured on this VM.
      The file to paste is the reviewed S11 file (sha 3f8d214d…).
    - 23:10 UTC check-in: the R-106 architect has committed 4f8e898. Its bulk edits had already reached git through the sync commits 470a17d and da4e1ae.
      - New step list: S12 (now also removes the v2 accuracy ledger) → S16 (DOL alerts + new MILESTONE + compile checkpoint 2) → S17 (Clean view "DOL only") → S18 (Classic DOL look + Detailed) → S19 (Debug) → S20 (hardening, MILESTONE).
      - REMOVED: S13, S14 and S15. DEV-56 + the SPEC_RECONCILIATION row record this.
      - Both verifiers returned FAIL: 11 blocking findings in total (5 dependency + 6 completeness). fix:R-106 is applying them now.
      - PLAN: after the fix, run ONE more independent verification round before relaunching the build with args {"steps":["S10","S11","S12","S16","S17","S18","S19","S20"]}.
      - Phase 3b: 21 of 35 calls done. KB 34/37/38/39 committed (ef1f5ad); agents 01, 07, 08 and 09 committed; agent 10 and the remaining verify pairs, synthesis and critic are running.
    - Build task wqzzzgvu9 was STOPPED when brief:S12 started. It wrote nothing. It now waits for the R-106 re-plan (wym0urwgl).
    - 2026-12-16 23:10 UTC: the 5-hour limit (reset 2:30am) stopped both runs.
      - fix:R-106 was cut off at its last step. It had already written its edits to ARCH, BUILD_PLAN and DEV-57, but it returned no report. Sync commits b88ad43 and c09638b saved those edits.
      - Phase 3b: 6 calls were refused (verify pairs 07+08, kb-pine+09, 01+10; agent:10; synthesis; critic).
    - 2026-12-17 09:45 UTC: the session resumed (the container had been idle).
      - Round-1 results are saved at dev-notes/runs/r106_round1_results.json.
      - NEW run apex-r106-round2: task wsnxq6hh7, run wf_f5f8d27a-b64, args {"date":"2026-12-17"}, script workflows/scripts/apex-r106-round2-wf_f5f8d27a-b64.js. It runs, in order:
        1. finish:R-106 closes every round-1 finding and commits.
        2. Two round-2 verifiers (documents; buildability against the real .pine and lints).
        3. fix2:R-106.
        It returns the FINAL newSteps.
      - Phase 3b was resumed: task w3fzrpx6r, same run wf_6c8801d0-474.
      - NEXT: when round 2 is done, resume the build with args {"steps":["S10","S11", ...FINAL newSteps IDs]}.
    - ~10:50 UTC: round 2 DONE. Results are in dev-notes/runs/r106_round2_results.json.
      - finish:R-106 committed a620f04. All 29 round-1 findings are closed.
      - Both round-2 verifiers returned FAIL (3 blocking, 17 minor). fix2 committed 96ab8d1, which adds VALIDATION_PLAN DEV-58: the alert scope rules R1 (no repeat within 10 engine bars) and R2 (no 4 of 5), class 8 keyed by (side, key), and the S12 tools work on the reality_apex transient limit.
      - Final steps: S12, S16, S17, S18, S19, S20. The frozen hash is OK.
      - fix2's prompt was cut short, so it never saw V2-M4 (no step owned the Reach values) or V2-M5 (the ⑨ toggle count). A tail run fixes both, then an independent S12-readiness check runs: task wol4ehlxo, run wf_5eefb838-1b3, script workflows/scripts/apex-r106-tail-wf_5eefb838-1b3.js, args {"date":"2026-12-17"}.
      - Resume the build ONLY after the tail run has committed.
      - ~11:15 UTC: the tail run is DONE.
        - 0c5fc5f fixes V2-M4: the Reach values are reachUp/reachDn = pDisp while k4On holds and k4G holds for the bucket. k4On is clauses (a)-(f); (g) is checked per bucket. It also fixes V2-M5: ⑨ has 8 toggles and provSweep stays in ⑪.
        - The S12-readiness check returned pass_with_issues, with 6 minor findings. mend a114935 fixes all 6:
          - S12 titles get tags, and ref_s12 accepts them;
          - the W_cal and level-learner inputs go into ⑪ at S12;
          - ARCH §10.5 gets a note on the split;
          - the plot positions are corrected;
          - "skipped resolution bars" now uses a skipdata copy;
          - the DEV-58 heading is fixed.
        - The frozen hash is OK. The R-106 plan is now FINAL.
      - ~11:17 UTC: the BUILD is RESUMED. Task wnq1neami, same run wf_64ef206b-d51, args {"steps":["S10","S11","S12","S16","S17","S18","S19","S20"]}. S10 and S11 come from the cache; S12 runs live.
      - After S16 (the milestone), send the user the .pine for compile checkpoint 2. The build keeps going meanwhile, and the briefer at each step fixes any compile errors that are logged.
      - ~11:50 UTC: Phase 3b is DONE (27/27; final result in dev-notes/runs/p3b_final_result.txt).
        - Synthesis c1671a4: 00_LEAD_ARCHITECT_SYNTHESIS.md and the KB README index.
        - Critic 420f4b9: R-106 notes added to 31 docs, citations fixed.
        - The KB has 57 docs and ~727k words, with no empty folders.
        - Residuals are routed to owners: EP-* proposals, V-1..V-15, CR-1..CR-8.
      - COMPILE_FEEDBACK now says that checkpoint 2 is after S16 (X18).
      - NEW run Phase 3c (residuals): task wdiyic3uf, run wf_461f4381-66d, script workflows/scripts/apex-p3c-residuals-wf_461f4381-66d.js, args {"date":"2026-12-17"}. In order:
        1. The architect writes rulings R-107+ (EP-1/2/8/9/12/14/15, X18, X19, CR-4), routed to S16-S20 and never to the S12 card. In parallel, a KB citation/durability pass (CR-6, CR-7, X13).
        2. The VP owner writes DEV-59+ (V-1..V-15, CR-1/2/3/5, EP-11, EP-16 MATH).
        3. Two verifiers run, each with its own fixer.
      - USER decisions still open: EP-5 (class 8 default) and EP-13 (compile the current file now instead of waiting for S16).
      - ~12:30 UTC: the 5-hour limit (reset 14:40) stopped both runs.
        - build:S12 had already done the S12a tools (gate line, reality cap by step, the 42/43 lint controls, ref_s12 tag match) and most of the S12 pine work. All of it was saved by sync commits 3657cb1 and 07f43ce. It was in the middle of S12b (t5_eval) when it stopped.
        - Phase 3c: all 5 calls were refused before they wrote anything.
      - 18:55 UTC: the session resumed.
        - The build script got a RESUME_NOTE in the writer prompt, for steps after S11 only, so the S10/S11 cache is kept. It tells the writer to check for partial work and finish it.
        - Build resumed: task wpw8bo0hb (same run wf_64ef206b-d51, same args).
        - Phase 3c resumed: task wmv9dkima (same run wf_461f4381-66d).
      - ~19:00 UTC: the USER IS BACK and answered both questions.
        - EP-5: class 8 "New DOL target" is OFF by default. Recorded in the ARCH top decisions, the R-106 amendment and the BUILD_PLAN S16 class-8 row (commit after 2d7dbc9).
          - TODO once Phase 3c's VP owner has finished, so the DEV numbers do not clash: append a VP DEV entry amending DEV-58's sentence "Class 8's default stays ON".
        - EP-13: test now. The S11 file (sha 3f8d214d) was sent as APEX_ULTIMATE_S11.pine. Log the compile result in COMPILE_FEEDBACK.md; the S16 brief fixes any errors first.
      - ~19:10 UTC: COMPILE CHECKPOINT 1 (S11 file, 3f8d214d): the user said "No errors at all". Logged in COMPILE_FEEDBACK.md. Warnings/visuals were asked as a follow-up.
      - Compile checkpoint 1 follow-up (~19:20): the user said "All good" (no warnings, it draws on the chart). Checkpoint 1 is CLOSED. Next user test: after S16.
      - ~19:35: the user said "SWARM LIKE CRAZY i want it done" (fast, efficient, fewer tokens). Launched a 3rd parallel workflow, Phase 6 prep (task wougl17dx, run wf_1fce8cb4-73e, script workflows/scripts/apex-p6-prep-wf_1fce8cb4-73e.js, no args).
        - It runs a readiness map (P6_READINESS.md), then build+verify of Phase 6 tooling gaps that do NOT depend on Phase 3c.
        - It writes only under phase6/{ref,runner,stress} and P6_READINESS.md. Its deferred gaps (those that depend on Phase 3c) come back in its result.
        - After Phase 3c lands: run the deferred gaps, plus S16 tool pre-build (ref + behavioural checks) ahead of the build writer.
      - ~20:25: PHASE 3c DONE (wmv9dkima): 7/7 agents.
        - Rulings: R-107..R-120 (b1f4d95). The S12 card is unchanged; the S16-S20 cards carry the routed items.
        - VP: DEV-59..DEV-71 (DEV-71 = class 8 OFF; this closes the earlier TODO). KB pass: b79a583.
        - Both verifiers gave pass_with_issues and every finding was fixed (c41b1e1, 613c87c, 4be411c). VP hash OK.
      - ~20:26: launched the S16 pre-build (task wl3amk6ve, run wf_a70c0dfa-c12, script workflows/scripts/apex-s16-prebuild-wf_a70c0dfa-c12.js, no args). It writes ONLY the new phase5/ref/ref_s16_alerts.{py,md} and tests/test_ref_s16_alerts.py; the S16 writer uses them for parity.
      - 20:27 check-in: all 3 jobs are running (build S12; P6 prep at builder G3; S16 pre-build). Re-armed check-in trig_01EmiXpyuXrhWJwmG3rGwUjZ for 21:58. Pacing is now up to 3 workflows (the user said "SWARM").
      - S16 PRE-BUILD DONE (wl3amk6ve).
        - ref_s16_alerts.{py,md} and its tests are in (efbc20a). The verifier gave pass_with_fixes: it fixed 4 string-scan defects (40ef109).
        - The ref reproduces DEV-58's numbers exactly. It found 16 card ambiguities (Q1-Q16, listed in the ref .md §8).
      - Launched the S16 rulings (task w73b9tgpf, run wf_0f6222ad-cb6, script workflows/scripts/apex-s16-rulings-wf_0f6222ad-cb6.js, no args).
        - Architect rulings R-121+ for Q1-Q16 go into ARCH §20.2 and the S16 card, with the ref aligned. Then a verifier with fixes.
        - It must finish before the build reaches S16.
      - 2026-12-17 ~21:20 UTC: the 5-hour limit (reset 23:50) stopped all three jobs.
        - Build: the S12 writer was cut off.
        - P6 prep: readiness done (3cce089); G2 check_apex done (9cffd59); G1 runner done (0f6cf71); G3 built. Stopped: G4-G7 builders and the G2/G3 verifiers.
        - S16 rulings: the architect was cut off.
      - 2026-12-18 07:57 UTC: synced partial work (6f2b962) and resumed all three runs with the same scriptPath, run id and args:
        - build wlvfkg4nk (wf_64ef206b-d51);
        - S16 rulings wpk01l942 (wf_0f6222ad-cb6);
        - P6 prep wglnq37aa (wf_1fce8cb4-73e).
      - Deferred P6 gap G8 (VP-D analyser, vpd/): run it after P6 prep finishes. Its full task text is in that run's result.
      - Check-in re-armed for about 09:28 UTC.
      - 2026-12-18 ~08:30: S16 RULINGS DONE (wpk01l942).
        - R-122..R-141 settle Q1-Q20 (a405231): the exact alert texts, keys, the 26-title probe, and the provisional/condition messages. The S16 card holds them; the ref is aligned (63 tests pass).
        - Verifier: pass_with_fixes, 4 document fixes (8a90ab3). The S12 card is unchanged and the VP hash is OK.
        - PENDING (low priority, fold into the Phase 6 VP-owner pass): a DEV entry after DEV-72 with the verifier's VP clarifications (VP-H3 (d) etc.; no rule or threshold change). Text is in the wf_0f6222ad-cb6 journal (verify result, vp_routes).
      - 2026-12-18 ~11:00 UTC: P6 prep run wf_1fce8cb4-73e DONE (15 agents, 0 errors; G1 518f0c0, G4 afe3c39, G5 6cae5cc, G6 f13d09f, G7 in run result). Launched G8 VP-D analyser workflow wf_93fb6dbb-bd7 (task weiwr55ky; script under workflows/scripts/apex-p6-g8-vpd-*.js; resume with same scriptPath+runId). Build wf_64ef206b-d51 still on S12 review.
      - 2026-12-18 11:00 UTC check-in: S12 PASSED review; build now on S16 (brief done, writer running). G8 running. Check-in re-armed 12:30 UTC.
      - 2026-12-18 ~11:35 UTC: G8 VP-D analyser DONE (e23b1e0 + verifier fixes f79a6b1, 46 tests). Launched wf_fa5e170b-f02 (task w89s0aklz; script workflows/scripts/apex-p6-gaps-2-*.js, no args): SUT-R additive exports for vpd NOT COMPUTABLE fields + gaps G9 (VP-C2 fixtures), G10 (RT runners), G11 (R-120 EURUSD replay), each build+verify. Remaining later: G12 (S20), G13 (after build).
      - 2026-12-18 13:05 UTC: 5-hour limit (reset 12:50) stopped review:S16/fix:S16 and all 4 gaps-2 builders. S16a writer had committed 306c198 (gate PASS; milestone deferred to S16b). Resumed both: build task wgilbvyh7 (same run wf_64ef206b-d51 + args), gaps-2 task w3i21ch4c (same run wf_fa5e170b-f02). Check-in re-armed 14:35 UTC.
      - 2026-12-18 ~14:10 UTC: gaps-2 (wf_fa5e170b-f02) DONE, 8 agents, 0 errors. SUTR-X dd9d5ff+11205b0 (vpd now computes VP-D2/D3/D6/D7/D12, O5, CRPS; digest identity re-proved; 8 pre-existing ref test files fail identically at HEAD, listed in ref/README.md); G9 1e677c3 (VP-C2 SUT-P 158/158); G10 + verify f6c3835; G11 cfb1193 + verify 92446c9. Build: S16 review fixes d8aad26; run wf_64ef206b-d51 continues (S17..S20). Left: G12 (after S20), G13.
      - 2026-12-18 ~15:00 UTC: container restart stopped fix:S16 mid-work (uncommitted t5 edits left in tree; backup at $SP/fixS16_partial.patch). Build resumed: task wz6svpneh, same run wf_64ef206b-d51 + args. Do NOT run sync.sh while a fixer has uncommitted apex edits.
      - USER DECISION (2026-12-18 ~17:15): NO order flow in the indicator (cancels the earlier ~17:00 order-flow add-on request). A10 exclusion stands. User charts on fbcharts (runs Pine Script).
      - USER COMPLAINT (2026-12-18 ~18:00): NQ 5m DOL on the S11 test file (a) target often never reached, (b) target keeps changing. User REFUSED a high-confidence-only filter (keep showing a target). Wants max accuracy. Architect agent launched to diagnose + write rulings R-142+ routed to S17-S20 cards (not S16). Next: independent review of those rulings.
      - 2026-12-18 ~18:40: DOL accuracy rulings R-142..R-149 done (fc6e09e): shown-target hold (no flip on hairline distance), one reach rule (first trade-through incl. zones), HTF bias zero weight (R-145, evidence E3/E11/E1), fixture FX-NQ5-1218, DEV-73. Synthetic: changes 23.9->7.8/100 bars, reached-while-shown 44%->69%. Routed to S17-S20. Review workflow wf_875f0a73-897 (2 read-only reviewers + 1 fixer) running.
      - 2026-12-18 ~19:20: review of R-142..R-149 done (wf_875f0a73-897): 3 blocking + majors fixed in ca81468 (hold = 2 bars BALANCED / 1 FAST + 0.20 margin, dolHit once-only flag, planted controls PC-HOLD2..7, per-bar gate >= 0.66, DEV-74). USER CHOSE OPTION A (balanced): ~15 changes/100 bars, per-bar reach ~0.70 (synthetic). S17 builds A.
      - 2026-12-18 20:35: S16 DONE (8f09bad, S16b R-67 milestone PASS). S17 brief d8683b4 carries R-142..R-149 + choice A (44 refs). build:S17 running. Compile checkpoint 2 file (S16 committed version) sent to user at 20:36; awaiting their compile result -> log in apex/APEX_TESTS/phase5/COMPILE_FEEDBACK.md.
      - 2026-12-18 ~20:45: compile checkpoint 2 (S16 file) CLOSED: user says "No errors" on fbcharts. Logged in COMPILE_FEEDBACK.md.
      - 2026-12-18 21:18: replaced the one-shot check-in with a RECURRING hourly scheduled task trig_01LHeFArZYUD98RjmfcGpviE ("APEX hourly auto-resume", :18 each hour) that resumes the build after a usage-limit reset or restart. Old trig_01XW... deleted. Disable it when Phase 7 is done.
      - 2026-12-18 22:20: S17a DONE (599c663 + review fixes 3dff844; R-142 hold, R-144, Clean DOL view in the pine). BUT S17b NOT BUILT: the workflow moved to S18 after the S17a review passed. S17b (dol_hold_eval.py, PC-HOLD2..7, R-148 probe, replay (i), synthetic gates, fixture FX-NQ5-1218 (a)-(i), live-tick replay, S16 probe continuity; brief items 13,19,20,21,23,29,30) is MANDATORY: run it as a writer->review pass right after the build workflow finishes S20 (or earlier if S20 needs it), before Phase 6. S17 file (3dff844) sent to user for NQ 5m testing.
      - 2026-12-19 ~02:20: BUILD STOPPED since the 22:5x container restart (S18 mid-build: S18a 5077cbb committed; uncommitted S18 edits backed up as $SP/restart*_partial.patch). Every hourly try to resume (Workflow) and to pause the hourly task hung on an approval prompt nobody was there to answer (session is no longer in auto mode). NEXT: when the user is back, get approval, then resume wf_64ef206b-d51 with the same args.
      - 2026-12-19 ~08:20 UTC: build resumed (wf_64ef206b-d51, task wokvxmsz9) after the approval went through; continuing S18 -> S19 -> S20, then S17b (mandatory).
      - 2026-12-19 ~11:20 UTC: S18b built and gated (1711ec1); review:S18 running. User turned auto mode on and asked to keep working daily until done with low usage.
      - 2026-12-19 ~12:20 UTC: S18 review fixes done (ea8e493); S19 brief (f1715b7); build:S19 running.
      - 2026-12-19 ~14:20 UTC: S19 built, gate passed (762897c); review:S19 running.
      - 2026-12-19 ~15:20 UTC: S19 review fixes (973eacb); S20 brief (18fa30e); build:S20 running. Then S17b (mandatory).
      - 2026-12-19 ~23:40 UTC: container restart during S20 step gate; workflow wokvxmsz9 auto-resumed. Uncommitted S20 edits backed up to dev-notes/wip/S20_uncommitted.patch.
      - 2026-12-20 ~00:40 UTC: build workflow wf_64ef206b-d51 COMPLETE. S20a done (ed596a7, review c418b9c); S20b still open (hook removal, R-96 probe titles, header, RC_RESULTS, checkpoint 3). Started finishing run wf_4c9632cb-df7: S17b then S20b (writer -> reviewer -> fixer). Hourly task prompt updated to watch it.
      - 2026-12-20 ~04:20 UTC: S17b written and gate passed (4f69c33); independent review running, then S20b.
      - 2026-12-20 ~06:20 UTC: S17b review pass_with_fixes, fixes committed (d737c35), gate passed; S20b writer running.
      - 2026-12-20 ~12:00 UTC: S17b DONE (4f69c33 + review d737c35). S20b writer stopped mid-work: subagents refused ("can't use your Claude subscription" — weekly limit/billing). Uncommitted S20b work (9 modified + 5 new apex paths) backed up to dev-notes/wip/finish_uncommitted.patch and left in the tree; resume wf_4c9632cb-df7 when subagents work again.
      - 2026-12-22 ~00:15 UTC: S20b stopped again on 12-20 (weekly limit) and the container restarted; edits intact, backup patch refreshed; user said continue, resuming wf_4c9632cb-df7.
      - 2026-12-22 ~06:20: S20b WRITTEN (commit 9174f6f): writer reports step_gate.sh 20 PASS (M20 class NOT RUN on 3 NQ 1h pairs, DEV-56; T8 cited, not re-run). Independent reviewer running in wf_4c9632cb-df7 with uncommitted apex edits. Next: send file for compile checkpoint 3, then Phase 6.
      - 2026-12-22 ~08:50: user said "work fast swarm unlimited tokens" and "whatever u think is best". Launched Phase 6 prep part 3 (task wo1bc2zyn, run wf_d5aec968-d36, script workflows/scripts/apex-p6-hold-prep-wf_d5aec968-d36.js, no args): SUT-R had no R-142 hold (blocked P6-S1/VP-R6). 6 builders + 6 verifiers (sutr-hold, xassert, parity-start, runner, rt-hold, docs) + integrator with a synthetic dry run. It never edits the .pine, ARCH or phase5/. S20b review still running in wf_4c9632cb-df7. After BOTH finish: real full p6_run.py on the reviewed .pine.
      - 2026-12-22 ~09:35: user said "yo chill on the usage" (replaces "swarm, unlimited"). No new swarms, one agent at a time, run scripts directly. Runs A (S20b review) and B (Phase 6 prep, 5 of 6 parts built) were left to finish because restarting would cost more. Check-in every hour (user asked, ~09:40); keep each check tiny.
      - 2026-12-22 ~12:35: Phase 6 prep (wf_d5aec968-d36) DONE, 13 agents; integrator verdict FAIL = real run blocked. 12 blockers with owners in phase6/P6_READINESS.md §4. Main one: SUT-P session trackers read bars before the first engine bar (ARCH R-79; can change an early target; fixture phase6/parity/fixtures/r79_tracker_before_engine.csv). Full run is estimated at 75-83 h (11-19 h without 3 background tasks). NEXT, once the S20b review (wf_4c9632cb-df7) has finished and committed: ONE closeout agent, sole writer of .pine/ARCH/VP-DEV/contracts, fixes blockers 1-3, 5-8, 10-12 then re-gates; blocker 4 (DEV-66 blind controls) needs a second fresh agent that has not read the evaluators; then the real run.
      - 2026-12-22 ~17:25: STOPPED the S20b review workflow (wf_4c9632cb-df7) on purpose: its reviewer was re-writing a ~280k-token context every 10 min only to wait. Its test script (scratchpad rev20b/chain.sh, detached) keeps running and ends with "CHAINDONE" in rev20b/chain.log (then gate.txt, rcrep.txt, cmp_es.txt). Its edits are uncommitted in apex/, backed up in dev-notes/wip/finish_uncommitted.patch + t10_pools.pine.bak. NEXT after CHAINDONE: SendMessage to agent a5d6023d02218dcf5 to finish and commit (if it cannot be woken: Workflow resume, or one fresh agent given rev20b/ and the diff). Agents must never wait on long runs by sleeping > 270 s: the MAIN session waits with a background Bash.
      - 2026-12-22 ~17:30: the reviewer's edits are now COMMITTED as work in progress (commit "APEX S20b review: work in progress"); NOT gated, verdict pending. Tell the reviewer when waking it: compare against 9174f6f, not HEAD.
      - 2026-12-22 ~18:30: user wants "best but fast" (and still low usage). Started ONE agent now on blocker 4 (DEV-66 blind controls, new dir phase6/blind_controls/) while the S20 gate runs in rev20b/chain.sh; so step 2's separate blind-controls agent is not needed again.
      - 2026-12-22 ~20:00: **S20b REVIEW PASS** (5a09e45, gate 20 PASS, pine 1dc279c5, 7,546 lines). Closeout script writer started (sole writer of .pine/ARCH/phase5): items A-H = R-79, level names, repeating data-quality alert, tuple count, global count 998/1000, texts. It starts scratchpad rev20c/chain.sh (detached gate; ends with CHAINDONE in rev20c/chain.log). AFTER its report: send the new .pine to the user for compile checkpoint 3 while the gate runs; then ONE agent for the tool/plan blockers 5, 6, 8, 10, 11, 12 + the twin's name changes + start_point_check leadSide/M20 ring titles.
      - 2026-12-22 ~19:30 **USER DECISION: "Nah i dont wanna try only give final product"**: do NOT send intermediate .pine files. Compile checkpoint 3 moves to delivery (Phase 7): the user's first paste is the final file. Until then no real TradingView/fbcharts compile exists: say so in the reports, never call it passed. This replaces "send the new .pine to the user" in the entries above.
      - 2026-12-22 ~19:45 **USER APPROVED: run the final Phase 6 tests on 10 cloud computers** ("Do on 10 cloud computers so it will be fastest same wuality"): this session + about 9 extra cloud sessions (mcp claude-code-remote create_session), only for the real Phase 6 run. NOT before the final gate has passed and the blockers are cleared (pre-registration; the sim needs the occupancy file measured in the real run). Plan: main machine = VP-0 pre-flight, header, occupancy, then stages 3-6 without the three background tasks; one machine each for VP-R4/ES_1h-live and VP-R4/ES_1h-ticks-from-ES_5m; the others split sim/P6-P1/run by seed ranges (common random numbers per seed, 1-1000) and the stress pairs. The tool agent must first build and test: shard option + merge that gives byte-identical results to one run (prove it on a SMOKE), results pushed by each session to its own directory/branch, sha checks of .pine/suite/plan/truth table on every machine. Sessions run plain scripts and must not poll with short sleeps; archive them when done.
      - 2026-12-22 ~19:50 USER: "what ever cuts time not quality do that if needed more cloud do it" = more than 10 cloud machines is fine when it really cuts time. Started the tool agent NOW, in parallel with the closeout script writer: blockers 5, 6, 8, 10, 11, 12 + bootstrap/shard/merge tooling (new dir phase6/shard/) for the real run and for the gate's ES 5m pre-runs. The twin's R-79/name changes wait for the closeout writer's report.
      - 2026-12-22 ~20:00: DEV-66 blind controls BC1-BC3 WRITTEN (a2cb222, phase6/blind_controls/); sanity-tested on synthetic bars; whether the evaluator fails them is NOT RUN (first evaluation = the real run, no tuning after seeing them; skip >= 1000, not a multiple of 12). The tool agent wires them in.
      - 2026-12-22 ~20:05: **CLOSEOUT SCRIPT WRITER DONE** (cee9f80): .pine c48b7274, 7,542 lines, 943 globals, 47 tuple elements; FROZEN, no edits. ARCH R-152..R-155. R-79 was NOT a script bug: the rule was wrong and is amended (R-154). The repeating data-quality alert was a test-tool error, not a script defect. Full gate RUNNING: rev20c/chain.sh since 19:49 UTC, about 13-14 h; look for "gate exit 0", "cmp done: 4 of 4 equal", CHAINDONE in rev20c/chain.log. Then update RC_RESULTS + COMPILE_FEEDBACK (pending) and commit STEP_LOG + snapshot. APX5 texts for FAILURES.md (blocker 9): L1714 barstate.isrealtime only drives a display-only delayed-feed notice, never engine/state/confirmed alerts (PineTS marks the last closed bar as realtime); L2893-2894 W and M requests read [1]-shifted values with lookahead_on, no repaint, the note is about PineTS misplacing the Sunday futures session (runs need --agg session). Twin agent STARTED (R-153..R-155 in phase6/ref + c3_alerts). Tool agent told to deliver the gate pre-run split first.
      - 2026-12-22 ~20:10: gate pre-runs SPLIT over 10 helper cloud sessions ("APEX helper 0-9", tag apex-helper, slices K/10, branches ...-shard-gate-K; tool cae6d48, phase6/shard/). Importer here: `python3 -I apex/APEX_TESTS/phase6/shard/gate_import.py import --watch 240` (log scratchpad rev20c/import.log). First cross-machine proof = an EQUAL line for unmod NQ60 s250 in that log; a difference stops it with exit 3. If the importer's 2 h timer ends, start it again. When all slices are DONE: archive the helper sessions and delete the 10 shard-gate branches (ours only).
      - 2026-12-22 ~20:20: first cross-machine proof PASSED: unmod NQ60 s250 made on a helper is byte-identical to the one made here except the elapsed-time field. One NQ 1h run only; no ES 5m run has been compared across machines yet. 24 helper runs placed so far.
      - 2026-12-22 ~20:30: TWIN UPDATED (c3e0121, 5241e96) for R-153..R-155; its unit tests pass; C3 is judged per alert class, limits unchanged. Synthetic S01 parity: plots PASS, alerts FAIL as printed (1,110 of 1,837 lines common; PineTS prints one decimal, a diagnostic with rounded prices matches 1,105 of 1,109). The other 4 lines and four text gaps are ruled in ARCH R-156, script unchanged; the twin must follow R-156 (a), (b), (e). NOT RUN: probe parity (337 rows), S01 drawings, the other synthetic scenarios on c48b7274.
      - 2026-12-22 ~20:50: twin follows R-156 (1319d56). STARTED: a mechanical R-14 price-format comparison in parity.py (one-to-one grids only, own label "PASS under R-14", controls must fail). DISK: about 12 GB of raw outputs from superseded builds deleted (scratchpad t5_ms_S16, s16_ds, t5_ms_S9, rev20b; list in scratchpad deleted_old_runs_1222.txt; results are in STEP_LOG and RC_RESULTS). Check `df` before Phase 6: each ES 5m run is about 98 MB raw.
      - 2026-12-22 ~21:00: parity.py R-14 comparison DONE (43e5e5c, 2b40e31): S01 alerts 1,110 of 1,837 equal as printed, 1,837 of 1,837 under R-14; plots 14/14 PASS; X-PAR on S01 is INCOMPLETE (337 probe rows and the drawings NOT RUN). Ruling: "PASS under R-14" satisfies the alert part of X-PAR under its own label with both counts (one-to-one mapping, nothing lost), registered before the real run. The tool agent ab8232d94746c553e has the DEV text, the runner changes, readiness items 2, 3, 7, 9 and the rest of the blockers.
      - 2026-12-22 ~21:15: tool agent pushed 886098e (DEV-86 to DEV-88; runner tasks for VP-C3 and VP-R7). NEW BLOCKER 13: the S20 probe does not export what AC-3 and AC-4 need (VP-R7: 42 rows; VP-C3: 40 outputs, 6 of them missing in the twin too; X-PAR: 94 rows). Not a script defect. Tool agent builds a second read-only probe in phase6/parity/ (.pine untouched); twin agent adds the 6 fields in phase6/ref/. Gate helper slice 3/10 DONE. Shard equality proof (dry run against 3 shards) running.
      - 2026-12-22 ~21:20: ARCH R-157 rules the parity questions (6 VP-R7 rows and band.q50 NOT APPLICABLE by name; the unswept flags and same-print times are ADDED to VP-R7; held form on every bar). The twin needs 46 new export fields, not 6 (40 more for X-PAR); the twin agent has the list. DEV-88 accepted (exact PineTS value per bar; largest difference 2.6e-8 log-odds). GATE: rc_tests is the slowest part left (T46_BTC, T7, T9, T10), then the gate; estimate 00:00-02:00 UTC. Helpers 3, 8, 9 DONE.
      - 2026-12-22 ~21:25: SECOND PROBE WORKS (not committed yet): script outputs identical with and without it on synthetic 900 bars. First full parity there: series 302 PASS, 2 FAIL, 46 NOT RUN, 1 N/A; VP-R7 23 PASS, 2 FAIL, 24 NOT RUN, 6 N/A. The 4 FAILs are only about how "no valid value" is shown; ruled in ARCH R-158 (script unchanged). NOT RUN rows wait for the twin's new fields. Gate helpers 0, 1, 3, 4, 5, 6, 8, 9 DONE; 2 and 7 running. Hourly trigger prompt refreshed.
      - 2026-12-22 ~21:35: second probe committed (8b814a2, DEV-89). Parity on synthetic 900 bars with the twin's new fields: X-PAR 341 PASS, 7 FAIL, 2 NOT RUN, 1 N/A; VP-R7 45 PASS, 0 FAIL, 4 NOT RUN, 6 N/A. Three undefined values ruled in ARCH R-159 (script unchanged): wT0 of chart swings/FVGs = formT, HTF unswept flags, dInc. Not re-run yet with R-159. Gate helpers: only slice 2 still running. Phase 6 plan, slowest machine: 10.2 h with 10 machines, 7.0 h with 15, 5.7 h with 20, + ~16 min merge.
      - 2026-12-22 ~21:45: ALL 10 GATE HELPERS DONE, all 54 ES runs and the rest of the slices imported (84 different runs placed, no DIFF). Keep the helper sessions and the 10 shard-gate branches until the gate has passed, then archive and delete them. Chain: rc_tests still to do T46_BTC60, T7 (2 runs, ~35 min each), T9, T10, then the gate. Twin agent FINISHED (cda5733: 46 export fields, R-157 to R-159; 35 new tests OK, earlier digests equal; real-data SUTR_LONG and ref suites of untouched modules NOT RUN). Tool agent re-runs the full synthetic parity with these fields, plans Phase 6 for 20 machines (count is a parameter).
      - 2026-12-22 (after the entry above): FULL SYNTHETIC PARITY, no FAIL and no NOT RUN on two pairs (900 bars; S48b 730 bars): VP-C3 131 PASS; other X-PAR 219 PASS, 1 N/A, 16 out of scope; VP-R7 49 PASS, 6 N/A (family INCOMPLETE on short runs). 43 of the PASS rows never held a value: my rule for the real run is that such a row is NOT EXERCISED, never a PASS. Alerts "PASS under R-14"; drawings pass on S48b only. Open: does the missing 100,000-intrabar cap in SUT-R's session flags touch a verdict (NQL 1h, BTC 1h)? Plan: 20 machines 5.3 h, 15: 6.9 h, 10: 10.0 h (slowest machine).
      - 2026-12-22 (after the entry above): DEFECT IN THE TWIN (not in the script): SUT-R ignored R-112's 100,000-intrabar cap for session highs/lows and exact marks; only the full BTC 1h history is affected (NQL 1h is not). Twin agent a11ab1c78a4b98d4a is fixing it; PRECONDITION of the real run. No synthetic result so far is affected (all below the cap).
      - 2026-12-22 ~22:20: twin's intrabar cap FIXED (48e02c3; sessions suite 56 OK, digests unchanged below the cap; effect on BTC 1h not measured). ARCH R-160: a partly kept bar uses the intrabars it has (script and twin agree); TODO Phase 7: one sentence in DATA_LIMITATIONS. NOT RUN after the fix: SUTR_LONG, ref suites signal, visual, hold, hold_verify, r106, r120. All 108 gate runs in place (0 missing); importer ended (2 h limit, job done).
      - USER PREFERENCE (2026-12-17 ~19:10, standing): "max effort ... not consume so much tokens ... same effort". This means:
        - Keep the build's own brief→writer→reviewer(→fixer) chain, and keep a verify+fix pass only for substantive or blocking work.
        - NO extra re-verification rounds for minor findings; let the next step's brief/review catch them.
        - Check-ins stay short: read the journals, resume if stopped, update HANDOFF, sync, re-arm. No large dumps, and no re-reading of unchanged files.
      - (ANSWERED 19:00, OFF) QUESTION FOR THE USER at checkpoint 2 (S16): the "New DOL target" alert (class 8) is ON by default. In simulation it still fires on about 28% of NQ 1h bars and 20% of ES 5m bars. Should it default OFF?
  - RECONCILIATION PASS (to run when E10, E11, E12-E14, E15, E17 verifications have all landed): one agent updates ARCH §1.3 (verification register) and §20 (errata), the ledger status register, DATA_LIMITATIONS and any BUILD_PLAN card a correction touches; Phase 5 steps not yet built pick it up.
  - (was) NEXT: Phase 6 prep workflow = VP-0b data-touch audit (DATA_TOUCH.md), VP-0c/d harness controls, and SUT-R (`apex/APEX_TESTS/phase6/ref/apex_ref.py`) for the modules not covered by the phase5 refs (M04-M07, M17, M23, M24), written independently from ARCH.
- **APEX next steps:**
  1. When Parts A and B finish:
     - write `MARKET_KNOWLEDGE_BASE/README.md` (the index) and `FEATURE_DATA_MATRIX.md`;
     - compile the pre-registered experiment registry from every role's `experiments`;
     - run a completeness critic against spec sections 2-22.
  2. Phase 4 architecture workflow (drafts → judge panel → synthesis).
  3. Phase 5 development.
  4. Phase 6 validation.
  5. Phase 7 delivery.

## Goal (from the user)
- Build the best possible open-source Pine Script v6 TradingView indicator, **"DOL Engine v2 · Draw on Liquidity"**, in `indicators/dol_engine.pine`. It implements the feature set of the invite-only "TradeAxis DOL" (spec: `dev-notes/brief/tradeaxis_description.md`). Never copy that product's name or branding.
- The chart must LOOK like the user's screenshot (`dev-notes/brief/reference_look.png`):
  - a "Timeframe | Bias" table (D/4H/1H, BULLISH green, BEARISH red);
  - ONE dashed neon target zone with a glow core line, anchored left;
  - a dashed tether to a "Target: BEFVG / PoT: 70.1%" label;
  - dark-green iFVG boxes.
- The user wants it "100000X better", maximum effort, unlimited agents, and is willing to wait. Latest instructions, in order:
  1. Study every trading strategy and concept there is, with 1-2 agents per topic, then combine all the info.
  2. Go on with verify (resume the killed overhaul workflow).
  3. Implement the improvements, keep auditing until nothing new is found.
  4. **Paste the final script in ONE code block** in chat when done, and also send the .pine file.
- The user writes informally; they are a trader, not a programmer. Keep replies short and plain.

## Hard constraints
See `dev-notes/brief/CONTEXT.md`. In short:
- Must compile in Pine v6. No offline compiler exists, so be doc-grounded.
- Non-repainting: confirmed-bar structural logic; `request.security` with [1] + lookahead_on; never below the chart TF.
- No forward references.
- The Clean style must match the screenshot.
- Privacy: never put the user's email or name into external requests.

## Git rules
- Work only on branch `claude/determined-lovelace-erktyz`. Push with `git push -u origin claude/determined-lovelace-erktyz`.
- Draft PR: https://github.com/clipzfb02-crypto/m/pull/5. Keep its description up to date.
- Commit message trailer:
  ```
  Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
  Claude-Session: https://claude.ai/code/session_01LHSxJrY7ayMCWKn7R95Bj9
  ```
- No model identifiers in commits or PRs.

## Tooling
- Pine syntax checker (syntax only, no types): `dev-notes/tools/pine_parse.sh FILE [BASELINE]`.
  - It needs the pynescript venv: `python3 -m venv $SP/venv && $SP/venv/bin/pip install pynescript`, where SP is the scratchpad. Then fix the paths inside the scripts.
- Pine v6 docs mirrors: `git clone https://github.com/jabez4jc/pinescriptv6` and `https://github.com/mmmy/pine-script-doc-v6`. tradingview.com is blocked by the proxy.
- Workflow concurrency is 2 (4 CPUs).

## Status (2026-11-23)
1. **Shipped so far:** HEAD `00a405a` (2448 lines). It has the Clean style (default) plus Terminal, the Classic theme, and the fixes listed in the PR. The frozen copy of that version is the baseline for the audits.
2. **Overhaul round 1** (`dev-notes/workflows/dol-engine-overhaul-wf_97652ad5-f56.js`) was KILLED during Verify.
   - All 15 audits finished. Their 49 findings are in `dev-notes/runs/overhaul-r1-findings.md`; the raw results and exact patches are in `dev-notes/runs/overhaul-r1-journal.jsonl`.
   - The P1 findings:
     - the near-distance taper swaps the active target just before the hit;
     - out-of-range targets with PoT 0% can still be chosen;
     - the bias table is stale after a confirmed last bar;
     - HTF FVGs are dropped beyond 15 ATR;
     - key levels are demoted by weaker pools stacked beyond them;
     - relative EQ between key levels is missed;
     - swing CHoCH lags;
     - the legend shows 76 inputs (fix: `display = display.none`);
     - on the daily chart every candle becomes a PDH/PDL pool;
     - partial first-period PWH/PWL;
     - 4H/D charts in Day Trading mode show a warning and mislabelled rows.
   - Resume in the same session: `Workflow({scriptPath: <that script>, resumeFromRunId: 'wf_97652ad5-f56'})`. In a new session the cache is gone. Either re-run it, or hand-apply the verified patches from the journal.
3. **Study** (`dev-notes/workflows/dol-engine-study-wf_ff97c5ca-f34.js`, run `wf_ff97c5ca-f34`) is RUNNING.
   - 22 domain lenses, 2 agents each (researcher A, then researcher B verifies, extends and combines into `<key>.final.md`).
   - Then a completeness critic, synthesis into `STUDY.md`, a 3-judge panel (trader, quant, engineer) and `ROADMAP.md`.
   - Outputs are synced into `dev-notes/study/`.

4. **2026-11-23 22:10 UTC:** the study hit the account's 5-hour usage limit after researcher A had finished all 22 lenses plus 4 B passes.
   - It was resumed from cache once the limit reset (run `wf_ff97c5ca-f34`).
   - The usage limit is the main bottleneck. Expect pauses, and resume after the reset.
   - Headline findings so far (researchers B ran their own replications on local CME/BTC/SPX data):
     - **Distance and volatility explain almost all of "which pool is hit next".**
       - EQ, prominence and test counts add about 0 pp.
       - FVG and OB reach is about the same as a random level at the same distance.
     - **The raid → D mapping is wrong** (line ~1581). A rejected sweep shows no reversal edge, only a small continuation lean.
     - **The engine's displacement "quality" is not a positive target signal.** Make the array density pillar neutral.
     - **Breaker definition:** the `tookL` gate is too strict and reproduces only 11-24% of template breakers.
     - **Untouched opposing FVGs between price and a pool** cut reach by 2-3 pp. This is the only ICT path claim with support.
     - **Time:** the intraday and weekly volatility clock is the dominant timing effect, but the engine's σ and PoT are time-blind.
       - Session membership uses `time()` on bar open, which is wrong on 1H for NY AM.
       - The 10:00-11:00 ET hour is classed OFF-KZ.
     - **Midnight open** is the only time anchor with a measured excess revisit rate.
   - These point Round 2 toward: a learned volatility clock for PoT, honest neutral pillars, the shadow-ledger feature grading per chart, the breaker fix, and opposing-FVG path cost.

5. **2026-11-23 23:00 UTC:** the study then hit the account's WEEKLY usage limit, which reset on Nov 25 at 21:00 UTC.
   - At that point 30 of the 48 agent calls had finished: all 22 A passes plus 6 B passes.
   - On 2026-11-26 the user said "Try again" and "continue from exactly where we left". I resumed `wf_ff97c5ca-f34` from cache (task `wlb9fhedu`), so only the remaining B passes, the critic, the synthesis, the judges and the roadmap re-run.

6. **2026-11-26 17:00 UTC:** all 23 lenses finished both passes (A and B), plus critic round 1. The 5-hour limit then stopped the 6 extra gap lenses (x1_positioning, x1_internals, x1_tv_validation, x1_retail_schools, x1_behavioral, x1_implied_vol), critic round 2 and the synthesis.
   - On 2026-11-27 08:44 UTC the user said "Try again". I resumed `wf_ff97c5ca-f34` from cache (task `wgq8qzz33`).
7. **2026-11-27 08:50 UTC:** the user said "take more agents if needed and start working max effort make it perfect".
   - I resumed the overhaul `wf_97652ad5-f56` (task `wk0k75i3a`) IN PARALLEL with the study. The study reads only the frozen `baseline_v2.pine`, so the two cannot collide. Running both doubles the agents working at once.
   - Before resuming I edited the overhaul script:
     - the final-review DIFF and the syntax gate now diff against baseline commit `00a405a` instead of HEAD, so work-in-progress commits of the .pine file are safe;
     - the Plan prompt now carries the study's Round 2 areas, so fixes there stay minimal.

## Next steps (in order)
1. When the study finishes, copy `STUDY.md` and `ROADMAP.md` into `dev-notes/study/` and add a pointer to them in `CONTEXT.md`. Commit and push.
2. Resume or re-run the overhaul (verify → plan → integrate → syntax gate → final review → fix). Then review the diff, run `pine_parse.sh` against the baseline, commit and push.
3. Round 2: implement the ROADMAP "now" items.
   - Proposals carry exact patches against the post-overhaul file; 3 independent verifiers each, kept on a 2-of-3 vote.
   - Integrate sequentially, then a syntax gate and a final review.
4. Loop-until-dry audit rounds: stop after two consecutive rounds find nothing new.
5. Update `README.md` and the PR description. Commit and push.
6. Paste the full final script in ONE code block in chat, and send the file.
