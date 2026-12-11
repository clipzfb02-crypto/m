export const meta = {
  name: 'apex-sutr-integration',
  description: 'APEX ∞ Phase 6 prep: build the 10 missing SUT-R provider files (M01/M02, M12/M13/M14, M03/M08/M18, M09/M10/M16, M20/M22, M21, M25/M26) from ARCH and the verified Phase 5 references, verify each independently, wire a plain end-to-end engine run, then rulings, the R-65 start-point checker and a completeness critic',
  phases: [
    { title: 'Modules', detail: 'one writer per provider group, from ARCH + Phase 5 refs' },
    { title: 'Verify', detail: 'independent verifier per group (recompute from ARCH)' },
    { title: 'Integrate', detail: 'wire the plain engine run end to end; real windows and stress completion' },
    { title: 'Rulings', detail: 'architect rulings on residual ambiguities; R-65 start-point checker; R-40' },
    { title: 'Critic', detail: 'apply follow-ups and close gaps' },
  ],
}

const SP = '/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad'
const REPO = '/home/user/m'
const APEX = REPO + '/apex'
const P6 = APEX + '/APEX_TESTS/phase6'
const SUTR = P6 + '/ref'
const P5REF = APEX + '/APEX_TESTS/phase5/ref'
const VPLAN = APEX + '/APEX_KNOWLEDGE_BASE/33_VALIDATION/VALIDATION_PLAN.md'
const PLAN = APEX + '/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/BUILD_PLAN.md'

const CONTEXT = `PROJECT: APEX ∞ Phase 6 PREPARATION: completing SUT-R, the independent Python implementation of APEX (VALIDATION_PLAN §1.1), while Phase 5 builds ${APEX}/APEX_ULTIMATE.pine in another workflow (do not touch the .pine, its snapshots, the phase5 gate tools or STEP_LOG).
- START by reading ${SUTR}/README.md completely: the independence rule, the execution model, the module map, "Function signatures the provider files must implement", the per-bar record, the parity contract, Open items, Design rulings and "Rules for module writers". Then the types and engine: ${SUTR}/sutr_types.py and ${SUTR}/sutr_engine.py, and the already-written module files sutr_liquidity.py, sutr_lifecycle.py, sutr_ranking.py, sutr_signal.py (they read your outputs; the fields they read are your contract).
- CONTRACT: ${APEX}/APEX_ARCHITECTURE.md ("ARCH"; §20 design rulings R-1..R-66 and §20.1 errata override earlier text; the RT_pine / RT_math red-team sections correct earlier sections), ${APEX}/APEX_MATHEMATICS.md (F-nn), ${APEX}/APEX_DOL_SPECIFICATION.md, ${APEX}/APEX_FORECASTING_SPECIFICATION.md, ${APEX}/APEX_FEATURE_REGISTRY.md, ${PLAN} (step cards), ${APEX}/APEX_TESTS/math/apex_math_reference.py.
- INDEPENDENCE (hard rule): NEVER open or read ${APEX}/APEX_ULTIMATE.pine, ${APEX}/APEX_TESTS/phase5/snapshots/, ${REPO}/indicators/dol_engine.pine or the Pine harness outputs of the .pine. The Phase 5 Python references in ${P5REF}/ (ref_s3_atr, ref_s4_htf_levels, ref_s5_structure, ref_s6_sessions, ref_s9_vol, ref_s10_prior, ref_s11_cone, ref_s12_calib, ref_s13_risk, ref_s15_o7, refcommon; each has a .md usage card; all verified, all written from ARCH) MAY be imported or adapted. Where ARCH is silent or self-contradictory, pick a reading from ARCH (never from Pine output), state it, and record it.
- The validation plan ${VPLAN} is FROZEN (${P6}/prereg.sha256). Never edit it. Do NOT compute or look at the pre-registered statistics (P6-M1, M2, M3, P1, F1, B1, R1, S1, VP-D): preparation only. Unit tests, operation counts, invariant counters and run-to-completion checks are fine.
- Pine semantics (README "Common contract"): na = NaN / None; pine_round = floor(x + 0.5); tau for every modulo rule; Wilder RMA seeding as Pine; tick rounding per MATH §0.3; nine-digit operator rounding where the Phase 5 reference documents it; HTF via run_pinets.mjs --agg session with [1] + lookahead_on; keys (kind, keyTk, formT); deterministic iteration order.
- Data: ${APEX}/validation/data/<SYM>_<TF>.csv.gz via ${APEX}/validation/python/apexdata.py or ${P5REF}/refcommon.py; stress scenarios in ${APEX}/validation/stress/out/. Python: ${SP}/apexvenv/bin/python -I (insert sys.path entries explicitly; use nice -n 10 for long runs). *.csv.gz and out/ are git-ignored.
- SHARED FILES (another agent works in parallel in the same checkout): do NOT edit sutr_engine.py, README.md or the four module-writer files unless your role says so; put engine/README change requests in your report. sutr_types.py: only small additive changes if indispensable (prefer subclassing in your own file, README rule 2); re-read the file immediately before each edit; never reformat. Write your open items (ARCH ambiguities with the reading chosen, interface gaps, engine change requests) to ${SUTR}/notes/<your group>.md (create the notes dir if needed).
- GIT: commit only your own files with an explicit pathspec. Message "APEX Phase 6 prep: SUT-R <what>", ending with exactly these two trailer lines:
  Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
  Claude-Session: https://claude.ai/code/session_01LHSxJrY7ayMCWKn7R95Bj9
  Then git push -u origin claude/determined-lovelace-erktyz (retry up to 4 times with backoff; if .git/index.lock exists, wait and retry; if rejected, git pull --no-rebase --no-edit first; never force).
- RESUME NOTE: if a partial attempt already created files for this task (check git log and the working tree), verify and complete them rather than starting over.`

const ITEM_OUT = { type: 'object', properties: {
  item: { type: 'string' }, files: { type: 'array', items: { type: 'string' } }, testsPassed: { type: 'boolean' },
  findings: { type: 'array', items: { type: 'string' } }, archIssues: { type: 'array', items: { type: 'string' } },
  commit: { type: 'string' }, notes: { type: 'string' } },
  required: ['item', 'files', 'testsPassed', 'findings', 'archIssues', 'commit', 'notes'] }
const VER_OUT = { type: 'object', properties: {
  item: { type: 'string' }, verdict: { type: 'string', enum: ['pass', 'pass_with_fixes', 'fail'] },
  checks: { type: 'array', items: { type: 'string' } }, fixes: { type: 'array', items: { type: 'string' } },
  residual: { type: 'array', items: { type: 'string' } }, commit: { type: 'string' } },
  required: ['item', 'verdict', 'checks', 'fixes', 'residual', 'commit'] }

const GROUPS = [
  { k: 'foundation', files: 'sutr_foundation.py', ref: 'ref_s3_atr.py', scope: `M01 Data Integrity and M02 Instrument Normalisation (ARCH §3.1 rows 01-02, §4.2 E0, RT_pine P-15/P-20; MATH F-01..F-03, F-06; BUILD_PLAN S3 card). M01: series_m01 (dataOK, warm, gapBar, holeBar: HOLE = unscheduled part of a gap strictly > 4 h net, R-25 as corrected by R-60; the CME holiday halt 12:00-17:00 CT and a 13:00 ET equity early close are NOT holes), init_m01, step_m01 (dq states, warm-up counter text, integrity ring; M01Out.stdChart from the scenario's chart_is_standard, R-47). M02: series_m02 (tr, atr14, atr100, atr200, atrE via the atr_e helper R-53, lvr, uBl; Wilder RMA seeded as Pine), step_m02 (binds the bar's units; asset class per R-22: root sets only when type == futures; tick value; tf group).` },
  { k: 'sessions_htf', files: 'sutr_sessions.py and sutr_htf.py', ref: 'ref_s6_sessions.py and ref_s4_htf_levels.py', scope: `M12 Session Engine, M14 Intermarket & Events (sutr_sessions.py) and M13 Higher-Timeframe Engine (sutr_htf.py) (ARCH §3.1 rows 12-14, §4.2 E1, §11.2, §16.1; BUILD_PLAN S4 and S6 cards; R-1, R-11, R-14, R-26, R-27, R-47, R-60, R-66). M12: session trackers finalise at the containing bar; slots; scheduled breaks with the boundary bar defined explicitly (a bar with time_close == 17:00 ET belongs to the halt correctly, E12 defect class); tdIdx and tdTpl via trading_day_index (templates "CME", "FX", "EQUITY", "CRYPTO" or None; R-14), and state your reading of a level confirmed exactly at a day roll (AI-K27: instant vs time_close - 1 ms) in the notes; the break-in-horizon rule of R-66 (a break belongs only if its reopen bar is held, k_b <= H-1). M14: event state for t, the entry bar(s) and (t, t+H]; evPoor / evPoorEntry2 / evMarginal (R-47); malformed event lines rejected. M13: series_m13 (the eight requests of ARCH §16.1, aggregated like run_pinets.mjs --agg session, [1] + lookahead_on), init_m13, step_m13 (new-period flags from time[1]; q_k; D/W/M levels with pdT/pwT/pmT, R-11; HTF and STF pivots each carrying PivotEvent.row, R-11; HTF FVGs; the R-1 HTF arrival form).` },
  { k: 'structure', files: 'sutr_structure.py', ref: 'ref_s5_structure.py', scope: `M03 Market Structure, M08 Trend Engine and M18 Directional Engine (ARCH §3.1 rows 03, 08, 18, §4.2 E4/E8/E11; MATH F-08 and the structure F-nn; BUILD_PLAN S5 card). M03: series_m03 (p = 3 and p = 5 fractal pivots in MATH F-08's form), init_m03, step_m03 (confirm pivots; close-rule events; protH / protL; the range box and rangeFreeze; EQ marks). M08: ER20 hysteresis (descriptive, weight 0). M18: structure state and A_c.` },
  { k: 'volatility', files: 'sutr_volatility.py', ref: 'ref_s9_vol.py', scope: `M09 Volatility Engine, M10 Volume Engine and M16 Regime Engine (ARCH §3.1 rows 09, 10, 16, §3.3 edge E-6, §4.2 E8/E9; BUILD_PLAN S9 card and its rulings, e.g. the vState T5 gate, pct_ds and the wV warm-up). M09: series_m09, pre_bar_m09 (pct_ds, its RMA14 and percentrank from the slot table as of t-1, E-6), init_m09, step_m09 (TR slot update, Hys-B states incl. EXPANDED / WARMUP, shock clock, tercile). M10: pre_bar_m10 (RVOL from the t-1 table, E-6), init_m10, step_m10 (volume trust and slot table). M16: the regime label.` },
  { k: 'forecast_risk', files: 'sutr_forecast.py and sutr_risk.py', ref: 'ref_s11_cone.py, ref_s13_risk.py (and ref_s9_vol.py for cone inputs)', scope: `M20 Forecast Engine (sutr_forecast.py) and M22 Risk Assessment (sutr_risk.py) (ARCH §3.1 rows 20 and 22, §10, §11, §4.2 E12/E13, §11.2 breaks; MATH cone / risk F-nn incl. F-24, F-58; BUILD_PLAN S11 and S13 cards; R-26, R-27, R-42, R-66; the reconciliation decisions: cone capped PROVISIONAL on EQIDX / ENERGY 5m-1h at H >= 40, the CME cap, status text codes, cost presets by syminfo.type and exchange prefix). M20: cone ring appends, the k = H mirror, coverage, FQS, EM_H, cone status (incl. 'Range needed'). M22: stop per side, costs, CRR, CRR', CMR, RR, BE, drag, tradeState, gapUnknown (R-42), the break-in-horizon rule (R-66), and the read API f_crrP (CRR'_fix under fixed-contract sizing) that sutr_signal already calls through ctx.api.` },
  { k: 'calibration', files: 'sutr_calibration.py', ref: 'ref_s12_calib.py', scope: `M21 Calibration Engine (ARCH §3.1 row 21, §10.2 as corrected by R-64, §4.2 E2/E15, edge E-1; MATH calibration F-nn (PAV, OE50 shift, K4 gate, deff); BUILD_PLAN S12 card). series_m21 (hiH = ta.highest(high, H), loH = ta.lowest(low, H)), init_m21, resolve_m21 at E2, issue_m21 at E15 (probe roles; the role-1 probe is T_sigma in its own bucket whenever T_sigma is eligible, challenger periods included, R-64), and the read APIs f_shift(es, outcome, b) (OE50 shift after PAV as of the E2 resolutions), f_isK4(es, outcome), k4_half(es, outcome, b) = max(5 pp, 1.96 sqrt(deff p (1-p) / n_b)). f_pPrior already lives in sutr_ranking.py: call it through ctx.api, never duplicate it.` },
  { k: 'visual_debug', files: 'sutr_visual.py and sutr_debug.py', ref: 'none (ARCH §13, §4.3, §6.2; DOL §5.5; VALIDATION_PLAN §1.2 drawing sets and the X-* diagnostics)', scope: `M25 Visual Engine (sutr_visual.py) and M26 Debug & Diagnostics (sutr_debug.py). M25: init_m25, events_m25 (V4: marker and outcome-tag pools at the event bar), v1_m25 (V1: cone sort, path and cone polylines on signature change), v23_m25 (V2-V3 on the last bar; tables are not compared), drawings_m25 (end-of-run object sets for the parity contract: markers, outcome tags, target lines, path and cone points as (type, x, y, text); label text with f_fmtProb / f_fmtR per R-41; the Green/Red default and the Blue/Red setting do not change compared fields). Pool sizes and eviction order per ARCH §6.4 / §13 (Pine 500-object limits). M26: init_m26, step_m26 (log ring; the invariant counters of ARCH §6.2 and DOL §5.5 and any X-* counters VALIDATION_PLAN defines).` },
]

const writer = (g) => agent(`${CONTEXT}

ROLE: SUT-R PROVIDER WRITER, group "${g.k}". Write ${g.files} in ${SUTR}/.
SCOPE: ${g.scope}
PHASE 5 REFERENCE(S) you may import or adapt: ${g.ref} in ${P5REF}/ (read the .md usage card first; it records the rulings already applied and the parity status). Prefer importing a verified reference function over re-deriving it; where you adapt, keep its documented float order.
DO:
1. Implement EXACTLY the signatures README lists for your file(s), returning the declared sutr_types output dataclasses (extend by subclassing only). Fill every field the existing module files read from your outputs (grep sutr_liquidity / sutr_lifecycle / sutr_ranking / sutr_signal and the smoke stand-ins for bo.<mXX>.<field> and ctx.api(...) uses) and the "Interfaces the integrator files must now fill" list. Anything genuinely not implementable raises NotImplementedError naming it; never return a placeholder.
2. Tests: ${SUTR}/tests/test_<file stem>.py (stdlib unittest, python -I) with hand-computed fixtures citing the ARCH / MATH section each assertion checks, edge cases (warm-up, na inputs, session boundaries, gaps / holes, day rolls, DST where relevant), and, where you adapted (not imported) a Phase 5 reference, a cross-check against that reference on a real window (bit-identical or within 1e-9 relative, else explain).
3. Smoke: ${SUTR}/tests/smoke_<file stem>.py running your module(s) bar by bar on 2,000 NQ 1h bars and one other dataset (ES 5m or BTC 1h), with real upstream providers where their files exist and clearly labelled stand-ins otherwise; print operation counts and invariants only.
4. Write ${SUTR}/notes/${g.k}.md: readings chosen for ARCH ambiguities (with ARCH section), interface gaps, engine change requests for the integrator (exact function / field), and anything left NotImplemented with the reason.
5. Run all SUT-R unit tests (tests/test_*.py) to make sure nothing else broke; commit and push.
Return the structured report (archIssues = the ambiguities you recorded; notes = engine change requests and NotImplemented items).`, { label: `write:${g.k}`, phase: 'Modules', schema: ITEM_OUT })

const verifier = (w, g) => agent(`${CONTEXT}

ROLE: INDEPENDENT VERIFIER of the SUT-R provider group "${g.k}" (${g.files}). You did not write it. Writer's report: ${JSON.stringify(w || {}).slice(0, 5000)}
SCOPE it must implement: ${g.scope}
1. Check it against ARCH / MATH / the BUILD_PLAN card, not against the writer's reasoning: choose at least 8 concrete cases incl. edge cases (warm-up, na, boundaries, gaps / holes, day rolls, ties) and recompute each by an independent route (hand calculation, a small independent script, or the verified Phase 5 reference ${g.ref} in ${P5REF}/ when the writer did NOT import it).
2. Check Pine semantics: na propagation, Wilder RMA seeding, pine_round, tau-based modulo, tick rounding, [1] + lookahead_on HTF reads, previous-bar edges (ARCH §3.3: In(t-1) read from es), no call to a module that runs later in the schedule, deterministic order.
3. Check the interface: every field the other module files and the smoke stand-ins read from these outputs is filled with the right unit and code numbers (ARCH numbers for states, codes, classes); every README signature exists with the right arguments and return type.
4. Check independence: grep the files for any read of the forbidden paths.
5. Run its tests and smoke; run all SUT-R unit tests.
6. Fix real defects in place (minimal), add regression tests, re-run; append your residuals to ${SUTR}/notes/${g.k}.md under a "Verification" heading; commit and push ("APEX Phase 6 prep: SUT-R ${g.k} verification").
Return the structured verdict ("fail" only if it cannot be made correct).`, { label: `verify:${g.k}`, phase: 'Verify', schema: VER_OUT })

const groupResults = await pipeline(GROUPS, (g) => writer(g), (w, g) => verifier(w, g).then(v => ({ k: g.k, writer: w, verify: v })))
const ok = groupResults.filter(Boolean)
const failed = GROUPS.filter((g, i) => !groupResults[i] || !groupResults[i].verify).map(g => g.k)
if (failed.length) log(`groups without a completed write+verify: ${failed.join(', ')}`)

phase('Integrate')
const integ = await agent(`${CONTEXT}

ROLE: SUT-R INTEGRATOR. All provider files should now exist (group reports: ${JSON.stringify(ok.map(r => ({ k: r.k, verdict: r.verify && r.verify.verdict, notes: r.writer && r.writer.notes, residual: r.verify && r.verify.residual }))).slice(0, 9000)}). Groups without a completed write + verify: ${JSON.stringify(failed)} (if any, finish their files first to the same standard: README signatures, tests, notes).
You MAY edit sutr_engine.py, README.md and any sutr_*.py for wiring. Independence still holds.
DO:
1. Read every ${SUTR}/notes/*.md; apply the engine change requests; make a PLAIN engine run (no stand-ins) work end to end: E0-E17, the per-bar record and plots exactly as README "The per-bar record" specifies (all 18 data-window plots of ARCH §13.6, the probe fields, kinds persist / event / series / engine), alerts and drawings.
2. Runs (operation counts, invariant counters, runtime per bar, determinism: two identical runs give identical records): NQ 1h full file, ES 5m (at least 20,000 bars), BTC 1h (last 10,000 bars), GC 1h; FAST and BALANCED; the default prior mode and NONE. Every invariant counter must be 0; investigate and fix any non-zero counter or exception at its root (in the module that owns it).
3. Stress suite: run ${SUTR}/run_stress_sutr.py over every scenario in ${APEX}/validation/stress/out/ and confirm each runs to completion (C1) with invariant counters 0. Do not compute or interpret the pre-registered statistics.
4. Update the older smoke scripts (tests/smoke_*.py) so each also runs with real providers (a --plain flag), and add tests/test_engine_plain.py (unittest: a 500-bar plain run on NQ 1h completes, records have every field, invariants 0, determinism).
5. Merge the notes into README: Files table and module map status (no "not yet written"), the status paragraph, Open items (keep the notes files as the detailed record), and the run instructions; record runtime per bar per dataset.
6. Commit and push ("APEX Phase 6 prep: SUT-R integration").
Return the structured report (archIssues = every ARCH ambiguity still open across all groups, deduplicated, each with the reading currently implemented and its file:function).`, { label: 'integrate', phase: 'Integrate', schema: ITEM_OUT })

const integV = await agent(`${CONTEXT}

ROLE: INDEPENDENT VERIFIER of the SUT-R integration. You did not write it. Integrator's report: ${JSON.stringify(integ || {}).slice(0, 6000)}
1. Re-run tests/test_*.py and the plain runs (NQ 1h, ES 5m, BTC 1h, GC 1h; FAST and BALANCED); confirm invariants 0, determinism, and that every README record field and plot title is present with the declared kind.
2. Pick 10 bars across datasets (incl. a session open, a day roll, a hole, a sweep, a marker if any, a cone resolution, a calibration resolution) and recompute the recorded values for that bar from ARCH by an independent route (small script reading only the input data and ARCH formulas or the Phase 5 references); report each comparison.
3. Check the schedule against ARCH §3.2/§4.2 (E0-E17 order, the six previous-bar edges, Phase A series vs Phase B), and that no module reads a later module's output of the same bar.
4. Independence audit: grep all of ${SUTR}/ for reads of the forbidden paths.
5. Confirm the stress suite runs to completion for every scenario.
6. Fix real defects in place (minimal) with regression tests; commit and push ("APEX Phase 6 prep: SUT-R integration verification").
Return the structured verdict.`, { label: 'verify:integration', phase: 'Integrate', schema: VER_OUT })

phase('Rulings')
const RJ = '/root/.claude/projects/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/subagents/workflows'
const [rulings, spc] = await parallel([
  () => agent(`${CONTEXT}

ROLE: LEAD ARCHITECT — SUT-R INTEGRATION RULINGS. You own ${APEX}/APEX_ARCHITECTURE.md §20.2 (design rulings) and may edit ARCH, MATH, the DOL / FORECASTING specs, FEATURE_REGISTRY, BUILD_PLAN cards of steps NOT yet built (check ${APEX}/APEX_TESTS/phase5/STEP_LOG.md for which steps are built; for built steps add a dated FOLLOW-UP note at the end of STEP_LOG for the reviewer / S20 instead of editing the card), the Phase 5 ref .md cards, and ${SUTR}/README.md (Design rulings section). Never edit VALIDATION_PLAN except through a new Deviations entry appended after the last DEV-n (results seen: no; the frozen prefix hash must still match ${P6}/prereg.sha256).
Inputs: the integrator's open ARCH issues ${JSON.stringify((integ && integ.archIssues) || []).slice(0, 7000)}; the verifier residuals ${JSON.stringify((integV && integV.residual) || []).slice(0, 3000)}; every ${SUTR}/notes/*.md; plus these known residuals: (1) AI-K27 RC_FRESH: trading_day_index(confT) for a level confirmed by a bar closing exactly at a day roll (crypto 00:00 UTC, FX 17:00 NY): instant vs 'time_close - 1 ms' attribution; (2) R-1 HTF zone arrival after skipped (non-engine) bars: arrival bar's own high/low vs the R-56 max-high / min-low window since the last engine bar; (3) the README 'Open items' still marked unresolved.
For each item: decide ONE reading from the documents and the maths (never from Pine output), with reasons; write it with the next free R-numbers after the highest R-n in ARCH §20.2 (same format as R-60..R-66; another workflow writes the S9 milestone T5 ruling there concurrently, so re-read the section right before writing and again before committing, and renumber yours if a collision appears); fix every document it touches; list the exact code follow-ups for SUT-R (file:function) and for Phase 5 (step + card or STEP_LOG FOLLOW-UP). Do not edit sutr_*.py code yourself.
Also apply R-40 to ${APEX}/APEX_TESTS/math/apex_math_reference.py (B_max + 3 and the W_blk floor; see ARCH R-40 and the README note) with a test, since its owner workflow has finished.
Commit and push ("APEX Phase 4: SUT-R integration rulings (R-67+)"). Return the structured report (findings = one line per ruling with its id; notes = the code follow-up list).`, { label: 'rule:integration', phase: 'Rulings', schema: ITEM_OUT }),
  () => agent(`${CONTEXT}

ROLE: TOOL WRITER — the start-point checker for P6-S1 / VP-R3 under ARCH R-65 and VALIDATION_PLAN DEV-49 (read both, and VALIDATION_PLAN §1.2-§1.3 and the P6-S1 / VP-R3 / AC-5 text, including every Deviations entry). Write ${P6}/tools/start_point_check.py: given two run outputs of the same system on the same data (the later run started at a later bar; SUT-R records or the PineTS probe export, same field names as README "The per-bar record"), compute per output (marker event, state, stop, CRR', targets) the agreement over the last 1,000 bars (>= 98% gated) and bars_to_converge, applying the R-65 attribution rule exactly (attributed marker disagreements via plot 17 codes N0, N5, N7, N8, N15, N16, N19 on q or e with q = e in FAST and e-1 in BALANCED, Hys-B EXPANDED / WARMUP or 'Range needed' cone-status differences; state disagreements attributed when a marker disagreement lies in [t-H-1, t]; stop / CRR' likewise but only when a run is LIVE on t; bars before the later run's start count as marker disagreements; N18 never attributes), reporting attributed disagreements separately. TARGETS: the S9 milestone T5 ruling (being written now by another workflow; it amends R-65 / DEV-49 for the target plots 'DOL Price', 'Swept DOL Price' and 'DOL Dist ATR [L2]' with a pre-start provenance / warm-up attribution rule, a cap and a seed-residue bound; see ${APEX}/APEX_TESTS/phase5/t5_analysis/ and the ruling in ARCH §20.2 / the newest VALIDATION_PLAN DEV-n) replaces the plain strict 2·H rule for targets. If that ruling is in ARCH when you start, implement it exactly; if not yet, implement the target class behind one clearly named function with the strict rule as a placeholder, mark it TODO in the README, and say so in followUps so the critic stage picks it up. Tests: ${P6}/tools/tests/test_start_point_check.py with SYNTHETIC record fixtures only (hand-built cases for every attribution branch and the boundaries [t-H-1, t], 2·H, the 98% threshold). Do NOT run it on real data: that would compute P6-S1. Also write ${P6}/tools/README.md (usage, inputs, outputs). Commit and push ("APEX Phase 6 prep: R-65 start-point checker"). Return the structured report.`, { label: 'tool:start_point_check', phase: 'Rulings', schema: ITEM_OUT }),
])

phase('Critic')
const critic = await agent(`${CONTEXT}

ROLE: SUT-R FOLLOW-UPS + COMPLETENESS CRITIC. You may edit any sutr_*.py, tests, README and notes.
1. Apply every SUT-R code follow-up of the new rulings (${JSON.stringify((rulings && { findings: rulings.findings, notes: rulings.notes }) || {}).slice(0, 7000)}; also read ARCH §20.2 R-67+ directly) exactly as ruled, with tests.
2. Then ask what is still missing for SUT-R to serve Phase 6 (VALIDATION_PLAN §1.1-§1.3, §4.1, AC-3 parity; README contract): any NotImplementedError left on a default-input path, any record field / plot / alert / drawing set the parity contract needs that is not produced, any module of the README map without tests, any input combination Phase 6 will run (styles, FAST / BALANCED, prior modes, provisional-sweep input, 'Range needed for markers', 'Classic DOL look' preset) that raises or is unmodelled, the probe-field mapping (AI-R2 / AI-R6) status, runtime too slow for the multi-year statistics (measure ms/bar on the NQ 1h full file and estimate the NQL 2022-2025 1m-derived and BTC 2017-2026 runs). Fix what is fixable now; list the rest precisely.
3. Re-run all tests, the plain runs (NQ 1h, ES 5m) and the stress completion check; update README status; commit and push ("APEX Phase 6 prep: SUT-R rulings follow-ups and completeness").
Return the structured report (findings = what you fixed; notes = what remains, precisely).`, { label: 'critic:sutr', phase: 'Critic', schema: ITEM_OUT })

return {
  groups: ok.map(r => ({ k: r.k, tests: r.writer && r.writer.testsPassed, verdict: r.verify && r.verify.verdict, residual: r.verify && r.verify.residual })),
  failed,
  integration: integ && { tests: integ.testsPassed, findings: integ.findings, archIssues: integ.archIssues, notes: integ.notes },
  integrationVerify: integV && { verdict: integV.verdict, residual: integV.residual },
  rulings: rulings && { findings: rulings.findings, notes: rulings.notes },
  startPointChecker: spc && { tests: spc.testsPassed, findings: spc.findings },
  critic: critic && { findings: critic.findings, notes: critic.notes },
}