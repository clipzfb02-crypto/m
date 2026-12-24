export const meta = {
  name: 'apex-p5-testsupport',
  description: 'APEX ∞ Phase 5 test support (BUILD_PLAN rule 6): independent Python parity references for steps S3-S15, each written from the architecture/maths/research code (never from the .pine) and then independently verified',
  phases: [
    { title: 'Common', detail: 'shared loader, Pine ta.* helpers and the PineTS comparator' },
    { title: 'Write', detail: 'one reference per build step' },
    { title: 'Verify', detail: 'independent verifier per reference' },
    { title: 'Index', detail: 'link the ready references from the build plan' },
  ],
}

const SP = '/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad'
const REPO = '/home/user/m'
const APEX = `${REPO}/apex`
const REF = `${APEX}/APEX_TESTS/phase5/ref`
const PLAN = `${APEX}/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/BUILD_PLAN.md`

const CONTEXT = `PROJECT: APEX ∞ Phase 5 TEST SUPPORT (BUILD_PLAN process rule 6). Another workflow is building ${APEX}/APEX_ULTIMATE.pine step by step (one writer at a time). Your job is an INDEPENDENT Python reference that a build step's behavioural acceptance will compare the Pine output against.
- INDEPENDENCE (hard rule): NEVER open, read or edit ${APEX}/APEX_ULTIMATE.pine, ${APEX}/APEX_TESTS/phase5/snapshots/ or ${REPO}/indicators/dol_engine.pine. Your reference must come from the architecture, the maths spec and the research code, so it can catch the Pine writer's mistakes.
- CONTRACT: ${APEX}/APEX_ARCHITECTURE.md ("ARCH"; its red-team sections at the end correct earlier sections), the step card in ${PLAN} (its "behavioural" acceptance bullets say exactly what will be compared), ${APEX}/APEX_MATHEMATICS.md (F-nn formulas, AI-n items), ${APEX}/APEX_DOL_SPECIFICATION.md, ${APEX}/APEX_FORECASTING_SPECIFICATION.md, ${APEX}/APEX_KNOWLEDGE_BASE/33_VALIDATION/VALIDATION_PLAN.md §1 (Phase 6 will assemble these references into a full Python engine SUT-R, so write library-quality modules with pure function APIs and ARCH names), the experiment code in ${APEX}/validation/python/experiments/<E..>/ and the reports in ${APEX}/research/experiments/.
- Where ARCH and the experiment code differ (a tie rule, a red-team correction), ARCH wins: implement ARCH and document the difference in the module docstring and the usage card.
- Pine semantics: check every ta.* definition you mirror (rma seeding, percentrank, highest/lowest windows, na rules) against the docs mirror ${SP}/docsrc/. Never guess.
- Harness facts: ${APEX}/validation/pine/run_pinets.mjs (read its code for the output JSON format and how --bars/--skip select bars), ${APEX}/research/OFFLINE_TOOLCHAIN.md (--agg session semantics), data lab files ${APEX}/validation/data/<SYM>_<TF>.csv.gz loaded by ${APEX}/validation/python/apexdata.py (see ${APEX}/research/DATA_CATALOG.md).
- Python: ${SP}/apexvenv/bin/python -I (isolated mode: insert sys.path entries explicitly inside scripts). *.csv.gz and out/ dirs are git-ignored: never commit data or large outputs; commit code, tests, usage cards and small summaries.
- Do not overwrite a file someone else created (check git log -- <file>). If the build's step writer already made a reference for this step, review it and add only what is missing.
- GIT: commit only your own files under ${REF}/ with an explicit pathspec. Message "APEX Phase 5 test support: <name>", ending with exactly these two trailer lines:
  Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
  Claude-Session: https://claude.ai/code/session_01LHSxJrY7ayMCWKn7R95Bj9
  Then git push -u origin claude/determined-lovelace-erktyz (retry up to 4 times with backoff; if .git/index.lock exists, wait and retry; if the push is rejected, git pull --no-rebase --no-edit first, never force).
- RESUME NOTE: if a partial attempt already created files for this task (check git log and the working tree), verify and complete them rather than starting over.`

const COMMON_OUT = { type: 'object', properties: {
  files: { type: 'array', items: { type: 'string' } }, selfTestsPassed: { type: 'boolean' },
  apiSummary: { type: 'string' }, commit: { type: 'string' }, notes: { type: 'string' } },
  required: ['files', 'selfTestsPassed', 'apiSummary', 'commit', 'notes'] }
const REF_OUT = { type: 'object', properties: {
  ref: { type: 'string' }, files: { type: 'array', items: { type: 'string' } }, selfTestsPassed: { type: 'boolean' },
  realDataRuns: { type: 'array', items: { type: 'string' } }, deviationsFromArch: { type: 'array', items: { type: 'string' } },
  writerInterface: { type: 'string' }, commit: { type: 'string' }, notes: { type: 'string' } },
  required: ['ref', 'files', 'selfTestsPassed', 'realDataRuns', 'deviationsFromArch', 'writerInterface', 'commit', 'notes'] }
const VER_OUT = { type: 'object', properties: {
  ref: { type: 'string' }, verdict: { type: 'string', enum: ['pass', 'pass_with_fixes', 'fail'] },
  checks: { type: 'array', items: { type: 'string' } }, fixes: { type: 'array', items: { type: 'string' } },
  residual: { type: 'array', items: { type: 'string' } }, commit: { type: 'string' } },
  required: ['ref', 'verdict', 'checks', 'fixes', 'residual', 'commit'] }

phase('Common')
const common = await agent(`${CONTEXT}

TASK: build the shared test-support layer that every reference below will import.
1. ${REF}/refcommon.py:
   - load(path_or_sym_tf, bars=None, skip=None) returning exactly the bars run_pinets.mjs feeds for the same --data/--bars/--skip (read run_pinets.mjs to match the selection), as a DataFrame with time (epoch ms, bar open, UTC), open, high, low, close, volume; plus file SHA-256.
   - Pine-exact helpers: rma (Pine seeding), atr, tr, sma, highest/lowest (window incl. current bar), percentrank (docs definition), pivot helpers only if generic; na handled as NaN with Pine propagation rules. Each helper's docstring cites the docs-mirror file it follows.
   - write_outputs(df, path, meta): csv.gz plus a sidecar .meta.json (input SHA-256, exact command line, params, git HEAD, python/pandas/numpy versions).
2. ${REF}/compare_pinets.py: CLI --pinets OUT.json --ref REF.csv.gz --map "Pine plot title=ref_column" (repeatable) [--tol-rel 1e-9] [--exact col,...] [--warmup N] [--report FILE.md]. Align by bar time; count value mismatches and na mismatches separately; print the first 20; exit 1 on any mismatch. Also a library function for the same.
3. ${REF}/tests/test_refcommon.py: hand-computed fixtures for rma/atr/percentrank/highest; a synthetic PineTS JSON for the comparator (a match, a value mismatch, an na mismatch). Run it; all must pass.
4. Append to ${REF}/README.md a short "How to use" section (load → compute → write_outputs → compare_pinets) and the rule "each ready reference has a usage card ref_sK_*.md next to it".
Commit and push. Return the structured result.`, { label: 'common:refcommon', phase: 'Common', schema: COMMON_OUT })

const API = common ? `Shared layer already built (use it; do not fork it): ${JSON.stringify(common).slice(0, 2500)}` : `The shared layer ${REF}/refcommon.py may be missing; if so, write minimal private helpers in your module.`

const ITEMS = [
  { k: 'S3', name: 'ref_s3_atr', what: `Pine-exact ATR14, ATR100 (RMA) and lvr = ln(ATR14/ATR100), plus whatever else the S3 card's behavioural acceptance compares (read the S3 card). Run on NQ 1h, ES 5m (last 8000 bars) and BTC 1h (last 8000 bars).` },
  { k: 'S4', name: 'ref_s4_htf_levels', what: `session-aggregated D/W/M OHLC as run_pinets --agg session builds them (CME trading date: the 17:00 CT open counts as the next day; W = ISO week of the trading date; M = month) and grid aggregation for 24x7 (BTC), and the prior-period levels (PDH/PDL, PWH/PWL, PMH/PML and anything else the S4 card compares) as a chart bar sees them with request.security(...[1], lookahead_on) semantics, including the run-end rule (OFFLINE_TOOLCHAIN H-9/R-12). Run on NQ 1h, ES 5m and BTC 1h.` },
  { k: 'S5', name: 'ref_s5_structure', what: `chart pivots p = 3 and p = 5 with the hand-coded leftmost-wins rule of MATH F-08 (high[p] > ta.highest(high, p)[p+1] and high[p] >= ta.highest(high, p), mirrored for lows), events stamped at the confirmation bar i+p with (price, formT, confT, p); close-rule BOS/CHoCH against protected references; protH/protL; EQH/EQL within 0.10·A; failed-break and MSS reason codes; the ER20 trend hysteresis (enter > 70th pct, exit < 60th, dwell 5). Wrap or port the E7 code (experiments/E7_structure_rules) where it matches ARCH; ARCH wins on ties. Report tie cases. Run on NQ 1h and ES 5m.` },
  { k: 'S6', name: 'ref_s6_sessions', what: `home-zone sessions (Asia 0900-1300 Asia/Tokyo; London 0700-1000 Europe/London; NY AM 0930-1200 and NY PM 1330-1600 America/New_York) with per-day bounds in each zone's own tz (DST-correct), the exactness test per TF, session H/L final at the close of the chart bar that contains the session end, 30-min slot index (60 on 1h), THIN_WINDOW (CME 16:00-18:00 ET), the scheduled-break calendar per template (CME daily halt, weekends, FX weekend, crypto none) giving bar offsets of breaks in (t, t+H], and the event list parser ("YYYY-MM-DD HH:MM T" in America/New_York, tiers A-FOMC 5/120 min, A 5/45, B 2/15) with evDecision/evEntry1/evEntry2/evInH and a three-event fixture with its expected bars. Port E8 (experiments/E8_session_time) where it matches ARCH. Include a check that predicted CME halts/weekends match observed > 30-min gaps on NQ 1h (list unpredicted holidays). Run on ES 5m and NQ 1h, including March and November DST weeks.` },
  { k: 'S9', name: 'ref_s9_vol', what: `M09/M16/M10 references: the TR slot table (48 slots × 20 sessions; slot mean uses min(n_j, 20) previous sessions and needs >= 5, else ratio 1.0; the global ratio reads the table as of t-1, ARCH §3.3 E-6), deseasonalised RMA14 → percentrank(·, 500) = pct_ds (above 1h: percentrank(A, 500)), WARMUP rule (every slot used in the last 500 bars has >= 5 sessions, ARCH §6.3 as corrected by RT_pine), the Hys-B state machine (COMPRESSED <= 15 / exit > 35, EXPANDED >= 85 / exit < 65, dwell 10) equal to e4lib.classify (E4), the tercile g from percentrank(A/C, 500) at 33.33/66.67 (equal to E1's tercile code), the shock clock (TR >= 3·A[1]), wV per syminfo.type (E10 G1 table) and RVOL (same-slot median). Run on NQ 1h and ES 5m and report agreement with e4lib/E1 code.` },
  { k: 'S10', name: 'ref_s10_prior', what: `the frozen prior and Draw Score: f_p0(d, H) = 2·Phi(-d/(0.625·sqrt(H))) (uncapped), f_pPrior(d, lvr) with the RESEARCH coefficients (E3 B.7; ARCH §8.2), the card's unit asserts (RESEARCH curve crosses 0.5 at 3.40 ATR at lvr = 0; p0 crosses at 0.4216·sqrt(H); p0(0.25, 60) = 0.959; Pi(1, 2; 20) = 0.659 ± 0.002), ETA50 from p0 over the grid, and a Draw Score brute force (count over the last 500 confirmed bars × 2 sides, ties per ARCH §8.4) that takes an exported per-bar value stream. Define and document the CSV export format the S10 writer must produce for the DS check.` },
  { k: 'S11', name: 'ref_s11_cone', what: `the U3 cone (ARCH §9): QBuf rings per anchor × tercile with capacity 33·H, appends with the HOLE skip (GAP windows kept), Hazen quantiles q10/q50/q90 at k = H, sqrt(k) interpolation for other anchors, cone status NORMAL/PROVISIONAL/NONE/U0 (U0 = current tercile ring n_eff < 10 while pooled >= 10), the tau-keyed coverage ring (origins every S, frozen q10/q90, scored at t+H), M_{H,g} and EM_H with the 0.4216·sqrt(H) fallback. Must equal E1's U3 band code (experiments/E1_forecast_paths/e1_eval.py) given the same ring contents; include an incremental-vs-full-resort parity check (A-19) over 3,000 bars, and full-history coverage on NQ 1h (expect within 3 pp of 0.80).` },
  { k: 'S12', name: 'ref_s12_calib', what: `M21 calibration references (ARCH §10): probe outcome brute force (y = max high or min low over (t0, t0+H] vs the level, H in bars), late resolution after skipped engine bars (read hi/lo shifted by j'-H, <= 400 else discard), HOLE windows discarded and counted, GAP kept; the window statistics n, k, S, V recomputed from an exported probe stream (define and document the CSV export format the S12 writer must produce); the block ring semantics (stride 144, W_blk floor, B_max <= 253, eviction); OE50 shifts with m = 50 and the weighted PAV (weights 50 + n_b) over the seven buckets; the gate clauses (a)-(g), the off-hysteresis, deff, the normal-mixture confidence sequence u(v) (rho = 10, alpha = 0.05), the binned logistic slope (20 logit bins, IRLS), the K4 interval max(5 pp, 1.96·sqrt(deff·p(1-p)/n_b)), and the ECE readout. Cross-check against ${APEX}/APEX_TESTS/math/apex_math_reference.py and rt_math_gate_sim.py.` },
  { k: 'S13', name: 'ref_s13_risk', what: `M22 risk references (ARCH §11; E12 C1-C5): cost presets by root (ES 2.46, MES 3.46, NQ 3.65, MNQ 6.14, YM 3.15, RTY 3.40, GC 3.13, CL 2.60 ticks round trip BASE; crypto 12.5 bp; others INCOMPLETE) with LOW/BASE/STRESS, the structural stop (nearest opposite pool with b in [0.5, 8], else INCOMPLETE), CRR = c/S, survival N(k) via the race with mu = 0 and sigma1 = 0.625 over scheduled breaks, CRR', CRR'_fix = (c + S·sum N·g)/(1.9·A), CMR, CMR_H, RR gross/net, BE, drag, and the tradeState ladder with reasons. Unit assert: a = b = 2, sigma1 = 0.625, k = 24 gives N ≈ 0.07 ± 0.02. Port E12 code (experiments/E12_tradeability) where it matches ARCH.` },
  { k: 'S15', name: 'ref_s15_o7', what: `the O7 trade re-simulation (ARCH §12.7-§12.8): entry at the next open (FAST O_{t+1}, BALANCED O_{t+2}), invalid fill skipped and counted, stop by touch (gap at the open), target by a one-tick trade-through (gap at the open), stop first when both on one bar, time exit at emission + H, cost charged once, R unit S = abs(C_decision - I); the placebo every H bars (tau mod H = 0) with the direction from MATH F-65's two-round quadratic hash modulo P_h = 67,108,859 (every intermediate < 2^53) and median geometry (2.0 / 1.9 ATR until 30 markers exist); the overlap-aware intervals and the three-way verdict (anytime CS on block-aggregated marker - placebo net R; ±0.02 R materiality; MDE; no words before 30 markers and 20 blocks). Follow E17 T6 / R10_E16_setups/r10_resim.py conventions. Define and document the CSV export format (bar, side, C, T, I, mode) the S15 writer must produce.` },
]

phase('Write')
const results = await pipeline(ITEMS,
  it => agent(`${CONTEXT}

${API}

ROLE: REFERENCE WRITER for build step ${it.k}. Read the ${it.k} card in ${PLAN} first (and every ARCH/MATH section it lists).
BUILD: ${REF}/${it.name}.py (library + CLI: --data/--tf/--symbol/--bars/--skip/--params JSON/--out), tests in ${REF}/tests/test_${it.name}.py, and a usage card ${REF}/${it.name}.md that tells the ${it.k} step writer exactly: what Pine plots/exports to produce (titles, units, na rules, warm-up), the exact commands to generate the reference and compare (via compare_pinets.py or a step-specific comparator), and the tolerances from the card.
SCOPE: ${it.what}
Then run it on the real datasets named above, record the summary (row counts, input SHA-256, key statistics) in the usage card, run the tests, and commit and push. Return the structured result.`, { label: `write:${it.k}`, phase: 'Write', schema: REF_OUT }),
  (w, it) => agent(`${CONTEXT}

ROLE: INDEPENDENT VERIFIER of the ${it.k} reference ${REF}/${it.name}.py. You did not write it. Writer's report: ${JSON.stringify(w || {}).slice(0, 5000)}
1. Re-derive the reference's behaviour from the ${it.k} card, ARCH and MATH (not from the writer's code): pick at least 5 bars or cases (including warm-up edges, ties, na, DST or gaps where relevant) and compute the expected values by an independent route (hand calculation, a second short implementation, or the experiment code). Compare.
2. Check the Pine semantics it mirrors against ${SP}/docsrc/.
3. Run its tests and its CLI on one real dataset.
4. Check the usage card gives the step writer everything needed (plot titles, units, export formats, commands, tolerances).
5. Fix real defects in place (minimal), re-run, and commit and push ("APEX Phase 5 test support: ${it.name} verification").
Return the structured verdict ("fail" only if it cannot be made correct).`, { label: `verify:${it.k}`, phase: 'Verify', schema: VER_OUT }).then(v => ({ k: it.k, name: it.name, writer: w ? { tests: w.selfTestsPassed, dev: w.deviationsFromArch, notes: (w.notes || '').slice(0, 400) } : null, verifier: v })),
)

phase('Index')
const ok = results.filter(Boolean)
const idx = await agent(`${CONTEXT}

TASK: index the ready references. Results: ${JSON.stringify(ok).slice(0, 9000)}
1. In ${REF}/README.md, replace the table with one that adds a "Ready" column (file + usage card + verifier verdict) per step.
2. In ${PLAN} §3 "Parallel work that never touches the .pine", add one line per ready reference: "ready: apex/APEX_TESTS/phase5/ref/<name>.md (verified <verdict>)". Change nothing else in the plan.
3. Any reference whose verifier said fail, or that is missing, list as "NOT READY: <reason>" in both places.
Commit and push only those two files. Return a short plain summary.`, { label: 'index:refs', phase: 'Index' })

return { common: common ? common.selfTestsPassed : 'failed', refs: ok.map(r => ({ k: r.k, verdict: r.verifier ? r.verifier.verdict : 'verifier failed', residual: r.verifier ? r.verifier.residual.slice(0, 4) : [] })), missing: ITEMS.length - ok.length, index: idx }
