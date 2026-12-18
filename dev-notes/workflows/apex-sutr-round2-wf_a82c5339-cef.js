export const meta = {
  name: 'apex-sutr-round2',
  description: 'APEX ∞ Phase 6 prep, SUT-R round 2: codify the R-67 near-set and wT0 in ARCH, add the native R-67 start-point export and a later-start option, implement R-67/R-68 (DEV-50/DEV-52) in start_point_check.attribute_targets, convert the remaining modules to the R-72 nine-digit comparison default, add a streaming/digest-only run mode; verify each independently, then a completeness critic and fixer',
  phases: [
    { title: 'Define', detail: 'architect: near-set membership, cap K and wT0 into ARCH §20.2 (codify the S9 FOLLOW-UP)' },
    { title: 'Build', detail: 'lane 1: R-67 export + later-start option → attribute_targets; lane 2: R-72 tv9 conversion in three file groups → digest-only mode' },
    { title: 'Verify', detail: 'independent verifiers: export + checker; tv9 conversion (raw mode must be bit-identical to before)' },
    { title: 'Critic', detail: 'completeness critic, then fixer for real gaps' },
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

const CONTEXT = `PROJECT: APEX ∞ Phase 6 PREPARATION, SUT-R round 2. SUT-R is the independent Python implementation of APEX in ${SUTR} (VALIDATION_PLAN §1.1); it is integrated (689+ tests, plain runs, stress suite) and its open items are in ${SUTR}/notes/followups.md §4. Phase 5 builds ${APEX}/APEX_ULTIMATE.pine in another workflow right now (the S9 fixer is adding R-67 test tooling to the phase5 gate): do not touch the .pine, its snapshots, the phase5 gate/lint/probe tools, phase5/t5_analysis or STEP_LOG.
- START by reading ${SUTR}/README.md (independence rule, execution model, module map, per-bar record, parity contract, Open items, Design rulings, "Rules for module writers"), ${SUTR}/notes/followups.md and ${SUTR}/notes/rulings.md.
- CONTRACT: ${APEX}/APEX_ARCHITECTURE.md ("ARCH"; §20.2 rulings R-1..R-92 override earlier text; R-67/R-68/R-69 are the start-point rulings, R-72 the comparison rule), ${APEX}/APEX_MATHEMATICS.md, ${APEX}/APEX_DOL_SPECIFICATION.md, ${APEX}/APEX_FEATURE_REGISTRY.md, ${PLAN}, VALIDATION_PLAN ${VPLAN} including every Deviations entry (DEV-50, DEV-51, DEV-52 matter here).
- INDEPENDENCE (hard rule): NEVER open ${APEX}/APEX_ULTIMATE.pine, ${APEX}/APEX_TESTS/phase5/snapshots/, ${REPO}/indicators/dol_engine.pine, Pine harness outputs of the .pine, the phase5 gate/evaluator/probe code or ${APEX}/APEX_TESTS/phase5/t5_analysis/ (the SUT-R start-point checker must be a second, independent implementation of R-67 written from the ARCH and VALIDATION_PLAN text). The Phase 5 Python references ${P5REF}/ may be imported.
- The validation plan is FROZEN (${P6}/prereg.sha256): never edit it. Do NOT compute or look at pre-registered statistics (P6-M1, M2, M3, P1, F1, B1, R1, S1, VP-D). In particular: NEVER run the start-point checker on real data, and NEVER compare a SUT-R full run with a later-start SUT-R run on real data (that is P6-S1 / VP-R3). Real data may be used only for single-run checks (exports well-formed, invariants 0, digests, determinism, run time). Start-point logic is tested on SYNTHETIC record pairs and synthetic bar series only.
- Python: ${SP}/apexvenv/bin/python -I (insert sys.path entries explicitly; nice -n 10 for long runs). Data via ${APEX}/validation/python/apexdata.py or ${P5REF}/refcommon.py. Test loop: as README "Run instructions" says; all unit tests must pass before you commit.
- SHARED FILES: each role names the files it may edit; edit nothing else (put change requests in your report). sutr_types.py: only small additive changes, re-read right before editing, never reformat. Another process may auto-commit work-in-progress files ("dev-notes: sync ..."); that is fine, but commit your own files yourself with an explicit pathspec.
- GIT: message "APEX Phase 6 prep: <what>", ending with exactly these two trailer lines:
  Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
  Claude-Session: https://claude.ai/code/session_01LHSxJrY7ayMCWKn7R95Bj9
  Then git push -u origin claude/determined-lovelace-erktyz (retry up to 4 times with backoff; if .git/index.lock exists wait and retry; if rejected, git pull --no-rebase --no-edit first; never force).
- RESUME NOTE: if a partial attempt already changed files for your task (git log, git diff), verify and complete them.`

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
const brief = (x) => JSON.stringify(x || {}).slice(0, 5000)

phase('Define')
const def = await agent(`${CONTEXT}

ROLE: ARCHITECT — two definitions R-67 needs and ARCH lacks (${SUTR}/notes/followups.md §4 item 2):
(a) the per-side NEAR-SET of the R-67 export: membership and cap K. Phase 5 already uses a definition: the "FOLLOW-UP for the S9 fixer" in ${APEX}/APEX_TESTS/phase5/STEP_LOG.md item 3 (as corrected by the "S9 T5 ruling check" entry after it): per side, members with state st in {4,5,6,11} and d <= RETAIN_HI, K >= 32 slots plus a count, overflow = unrecorded; and BUILD_PLAN's S9 / S10 cards. You may READ STEP_LOG for this text (this role only). CODIFY that definition in ARCH so both systems implement the same set; change it only if it contradicts ARCH/DOL (then say so loudly in your report, because the S9 fixer is implementing it now, and add a STEP_LOG-free note in your report for the orchestrator).
(b) wT0 / wT1, the formation window of NR7 range edges and of registry, session, prior-period, STF and HTF levels (the Liq record field; DOL spec and the S7/S8 cards define a window [wT0, wT1)): state exactly which bar's open time wT0 is for each kind.
Also define precisely, if ARCH leaves them open: the "nearest in-band live candidate" (band 0.25 <= d <= 6, tie-break), the "2-bar challenger" export (key and bar count), and the decision-record fields (object key, rule code, raw quantity abs(P - C), unit atrE, ran flags; cap M >= 16 per bar plus a count).
Write it as the next free ruling R-n in ARCH §20.2 (check the highest number right before writing), same format, with cross-references from R-67. Fix SUT-R's README "Design rulings" with one short paragraph. Do not edit VALIDATION_PLAN (frozen) unless a Deviations entry is truly needed (then append after the last DEV-n, results seen: state honestly). Commit and push ("APEX Phase 4: R-67 near-set and wT0 definitions"). Return the structured report (findings = the definitions verbatim).`, { label: 'define:r67-terms', phase: 'Define', schema: ITEM_OUT })

phase('Build')
const lane1 = async () => {
  const exp = await agent(`${CONTEXT}

ROLE: SUT-R EXPORT WRITER — the native R-67 start-point export and a later-start option.
Definitions (from the architect, also in ARCH §20.2): ${brief(def)}
Files you may edit: ${SUTR}/sutr_liquidity.py (M04: record the R-53 ejection and re-entry decisions), ${SUTR}/sutr_ranking.py (M17: selection inputs and near-sets), ${SUTR}/sutr_engine.py (RECORD_FIELDS, the later-start option), ${SUTR}/sutr_types.py (small additive only), ${SUTR}/README.md (record table rows, run instructions), tests under ${SUTR}/tests/.
1. Export natively, per side, exactly the fields R-67 lists: the selection inputs (displayed target, nearest in-band live candidate, 2-bar challenger) with (key, wS, kind, state, price, src); the near-set per side (src, kind, state, price of each member; K slots + count; overflow flagged); the decision records (object key, rule, raw quantity, engine unit, ran flags; M slots + count); ATR14, ATR200, atrE (exist). Record-only fields (plot=False) unless ARCH says otherwise. wS per R-67 and the new ruling.
2. ECR-1: a later-start option (skip the first s bars: the run starts at bar s as if the chart's first bar were bar s, matching run_pinets.mjs --skip / --mode start semantics; read ${APEX}/validation/pine/README or run_pinets.mjs for the exact semantics, which is allowed: it is the harness, not the .pine).
3. Tests: unit tests for every field on hand-built cases; the later-start option on a synthetic series (first bar semantics, ATR seeding from the new first bar). Single-run real-data checks only: NQ 1h and ES 5m full runs complete with invariants 0, exports well-formed (K/M overflow counts reported), digests of all PRE-EXISTING record fields unchanged versus before your change (prove it), run time. Do NOT run a later-start run against a full run on real data.
Commit and push ("APEX Phase 6 prep: SUT-R R-67 export and later-start option"). Return the structured report (findings = field names and types, so the checker writer can read them).`, { label: 'build:export', phase: 'Build', schema: ITEM_OUT })
  const chk = await agent(`${CONTEXT}

ROLE: START-POINT CHECKER WRITER — implement R-67 / R-68 in ${P6}/tools/start_point_check.py attribute_targets() (today the strict placeholder; TARGET_RULE_FINAL = False).
Export writer's report: ${brief(exp)}
Definitions: ${brief(def)}
Files you may edit: ${P6}/tools/start_point_check.py, ${P6}/tools/tests/, ${P6}/tools/README.md, and the R-65 bullet of ${SUTR}/README.md (point it to the tool).
Implement from the ARCH R-67 / R-68 text and VALIDATION_PLAN DEV-50 + DEV-52 exactly: causes W (j < 13), P (selection input of either run on j or j-1 with wS < T0; (i) differs between runs — presence matched on (src, kind, price), never on the key; a chart-sourced object with wS < T0 in the later run is a defect, never P; (ii) live by the holding run's own bars: point not traded through, zone not delivered at CE, from its arrival or that run's first bar to j, checked from OHLC), U (recorded R-53 ejection / re-entry decision on the same raw quantity, outcomes differing only by the units; units recomputed from OHLC per run from that run's first bar, exported unit within 1e-9 relative; then a cause on every later bar where the object is a selection input of either run while the run that kept it still holds it), S (<= 2 bars after a W/P/U bar of the same episode; never from an S bar); Swept lag (iff DOL Price on j-1); fail-closed (unrecorded decision or near-set overflow = unattributed); cap (non-W attributed <= 2 % of compared bars j >= 13, per plot and run pair); tail >= 98 % on all disagreements; 2·H on unattributed. R-68 seed-law class for ATR-unit float plots (target agrees; per-run numerator identity X = abs(P - C)/U within 1e-9·max(1,|X|); unit recomputed equals exported; RMA seed law Δ_j = α·Δ_{j-1} within 1e-9·U_F,j with α 13/14 from later bar 14 for ATR14 and 0.995 from 200 for ATR200, atrE by its active branch; j < n*, ceilings 324 / 4,793), else the target's verdict. The marker clause from S14 (a marker disagreement attributed when its side's target disagreement is P/U/S on q or e). Report by cause with episodes, bars_to_converge and cap share; set TARGET_RULE = 'R-67/R-68 (DEV-50, DEV-52)', TARGET_RULE_FINAL = True.
Tests (SYNTHETIC ONLY): every cause and its boundary; S non-chaining; key vs (src,kind,price) matching (a synthetic analogue of defect D1: same level, different formT, dropped from the later run's selection, must stay unattributed); chart-sourced pre-start object in the later run = unattributed; liveness violated = unattributed; overflow = unattributed; the cap edge; the seed law (a synthetic ATR pair that obeys it and one that breaks it by one bar); planted-control analogues (a bar_index-parity defect, a phantom pre-start level, a sticky-state defect) each FAIL while the clean pair PASSES; CLI. Never run it on real data.
Commit and push ("APEX Phase 6 prep: R-67/R-68 start-point attribution"). Return the structured report.`, { label: 'build:checker', phase: 'Build', schema: ITEM_OUT })
  return { exp, chk }
}
const TV9_COMMON = `R-72 says the references default to TradingView's rule: float comparison OPERATORS (<, <=, >, >=, ==, !=) compare operands rounded to nine fractional digits; BUILT-INS (ta.*, math.*, percentrank, array sort, ...) compare raw doubles. SUT-R already has the switch in M01 (m01_compare), M06 (m06_compare), M09/M10, M13 (m13_compare), M17, M20, M21, M22, defaulting to tv9 with raw as the PineTS diagnostic, and sutr_engine.RAW_COMPARE flips every key to raw for the class (c) re-run (DEV-51). Read how an existing module does it (helpers such as rc.cmp9 / a cmp(mode, a, op, b) helper) and follow the SAME pattern. Convert EVERY operator comparison between float operands that Pine would evaluate with an operator (not built-ins, not integer/bool/string comparisons, not sort keys R-72 keeps raw) in your files, adding one compare key per module (e.g. m04_compare) read from the scenario options with default 'tv9'. Do NOT edit sutr_engine.py: list the keys you added in your report and in ${SUTR}/notes/r72_coverage.md (append a section for your files: key, file:function, number of sites converted, sites deliberately left raw with reason). PROOF REQUIRED: (1) with every key set to raw, the plain-run digests on NQ 1h full, ES 5m full, BTC 1h last 10,000 and GC 1h must equal the digests from before your change bit for bit (compute the "before" digests first from git HEAD in a scratch worktree or before editing); (2) with the default tv9, report which record fields change and on how many bars, and trace at least 3 changed bars to an operand pair within 5e-10 of each other after nine-digit rounding; (3) all unit tests pass; add tests with constructed near-tie operands for each converted module.`
const lane2 = async () => {
  const a = await agent(`${CONTEXT}

ROLE: R-72 CONVERTER, GROUP A — files you may edit: ${SUTR}/sutr_foundation.py (M02 part; M01 already switched), ${SUTR}/sutr_structure.py (M03 if unswitched, M08, M18), ${SUTR}/sutr_sessions.py (M12, M14), their tests, and ${SUTR}/notes/r72_coverage.md.
${TV9_COMMON}
Commit and push ("APEX Phase 6 prep: SUT-R R-72 coverage, group A"). Return the structured report (findings must list the compare keys added).`, { label: 'build:tv9-A', phase: 'Build', schema: ITEM_OUT })
  const b = await agent(`${CONTEXT}

ROLE: R-72 CONVERTER, GROUP B — files you may edit: ${SUTR}/sutr_lifecycle.py (M07 and any unswitched M06 site), ${SUTR}/sutr_signal.py (M23, M24), ${SUTR}/sutr_visual.py (M25), ${SUTR}/sutr_debug.py (M26 oracles: decide per oracle whether it mirrors a Pine operator; state the reading), their tests, and ${SUTR}/notes/r72_coverage.md. Group A (${brief(a).slice(0, 1500)}) finished first; follow the same helper pattern.
${TV9_COMMON}
Commit and push ("APEX Phase 6 prep: SUT-R R-72 coverage, group B"). Return the structured report (findings must list the compare keys added).`, { label: 'build:tv9-B', phase: 'Build', schema: ITEM_OUT })
  return { a, b }
}
const [l1, l2] = await parallel([lane1, lane2])
const exp = l1 && l1.exp, chk = l1 && l1.chk, ga = l2 && l2.a, gb = l2 && l2.b

const gc = await agent(`${CONTEXT}

ROLE: R-72 CONVERTER, GROUP C + ENGINE REGISTRY + DIGEST-ONLY MODE — files you may edit: ${SUTR}/sutr_liquidity.py (M04, M05; the export writer already edited it for R-67, so re-read it first and keep its export intact), ${SUTR}/sutr_engine.py (RAW_COMPARE: register EVERY key groups A, B and C added; the default scenario keeps tv9), ${SUTR}/tests/run_plain.py, tests, ${SUTR}/README.md (run instructions, Design rulings, test totals) and ${SUTR}/notes/r72_coverage.md.
Group A: ${brief(ga).slice(0, 2000)}
Group B: ${brief(gb).slice(0, 2000)}
Export writer: ${brief(exp).slice(0, 1500)}
1. ${TV9_COMMON}
2. Register all keys in RAW_COMPARE; test that RAW_COMPARE flips every switched module (a scenario test asserting each key is present), and that RAW_COMPARE reproduces the pre-round-2 digests of the pre-existing record fields on NQ 1h full and ES 5m full bit for bit.
3. followups §4 item 5: add a streaming record writer (records written to disk in chunks) and a --digest-only mode to run_plain.py, so BTC 5m 2017-2026 runs in bounded memory; prove the digest equals the in-memory digest on NQ 1h full and ES 5m full, and report peak RSS for BTC 5m full with --digest-only (one run, nice -n 10; if it would exceed about 4 GB RSS, stop it and report).
4. Update ${SUTR}/notes/followups.md §4 items 1, 2 and 5 to their new status.
Commit and push ("APEX Phase 6 prep: SUT-R R-72 coverage group C, registry, digest-only mode"). Return the structured report.`, { label: 'build:tv9-C', phase: 'Build', schema: ITEM_OUT })

phase('Verify')
const [v1, v2] = await parallel([
  () => agent(`${CONTEXT}

ROLE: INDEPENDENT VERIFIER — the R-67 export, the later-start option and the R-67/R-68 checker. You wrote none of it.
Definitions: ${brief(def).slice(0, 2500)}
Export: ${brief(exp).slice(0, 2500)}
Checker: ${brief(chk).slice(0, 2500)}
1. Read ARCH R-67 / R-68, the new definitions ruling and VALIDATION_PLAN DEV-50 / DEV-52 yourself, then read attribute_targets() line by line against them; list every clause and where the code implements it. Hunt for widening (anything that attributes more than the text allows) and for fail-open paths (overflow, missing fields, na).
2. Write your OWN synthetic adversarial cases (at least 12, in a new test file) that the writer's tests do not cover: e.g. S after S, P on j-2 only, P with the object traded through on the holding run, U with the unit off by 2e-9, a chart-sourced pre-start object in the later run, the cap at exactly 2 %, Swept lag at the episode edge, a seed-law break at n*-1, overflow on one side only. Every case must give the verdict the text gives.
3. Export: on NQ 1h (first 2,000 bars, single run), recompute by hand/script from raw bars for 5 bars: the nearest in-band candidate, the near-set membership and count, wS of each selection input, and one R-53 decision record; check pre-existing record digests are unchanged. Later-start option: synthetic series only.
Fix real defects in place (minimal), with tests; commit and push ("APEX Phase 6 prep: verify R-67 export and checker"). Return the structured verdict.`, { label: 'verify:export-checker', phase: 'Verify', schema: VER_OUT }),
  () => agent(`${CONTEXT}

ROLE: INDEPENDENT VERIFIER — the R-72 nine-digit comparison conversion (groups A, B, C) and the digest-only mode. You wrote none of it.
Group A: ${brief(ga).slice(0, 1800)}
Group B: ${brief(gb).slice(0, 1800)}
Group C: ${brief(gc).slice(0, 2500)}
1. Re-derive the "before" digests yourself from the commit before round 2 (git worktree in ${SP}/verify_r2_before) and check that RAW_COMPARE now reproduces them bit for bit on NQ 1h full, ES 5m full, BTC 1h last 10,000, GC 1h (pre-existing record fields).
2. Audit coverage: grep every comparison operator between floats in sutr_*.py; for each module list converted vs raw sites; flag any operator comparison still raw without a stated R-72 reason, and any BUILT-IN that was wrongly converted (R-72 keeps built-ins raw).
3. With the default tv9, take 5 bars where a record field differs from raw and trace each to its nine-digit tie.
4. Digest-only mode: digest equals in-memory on NQ 1h; memory bounded.
5. Full unit-test run.
Fix real defects in place (minimal), with tests; commit and push ("APEX Phase 6 prep: verify R-72 coverage"). Return the structured verdict.`, { label: 'verify:tv9', phase: 'Verify', schema: VER_OUT }),
])

phase('Critic')
const crit = await agent(`${CONTEXT}

ROLE: COMPLETENESS CRITIC for SUT-R round 2. Results: definitions ${brief(def).slice(0, 1200)}; export ${brief(exp).slice(0, 1200)}; checker ${brief(chk).slice(0, 1200)}; tv9 A/B/C ${brief(ga).slice(0, 800)} ${brief(gb).slice(0, 800)} ${brief(gc).slice(0, 1200)}; verifiers ${brief(v1).slice(0, 2000)} ${brief(v2).slice(0, 2000)}.
Ask what is still missing for Phase 6 to run P6-S1 / VP-R3 / AC-5 and the parity contract (VALIDATION_PLAN §1.2-§1.3) on SUT-R without further code: every R-67 field exported with the same semantics as the ARCH text; the checker reading SUT-R records AND the PineTS probe export (field-name mapping documented); the offsets 0 / 5,000 / 20,000 / prime 5,003 runnable; R-68 for every ATR-unit float field SUT-R exports (S10/S11/S13 analogues: list them); R-72 coverage complete; README, notes and followups current; tests green. Do NOT run anything that computes a pre-registered statistic.
Fix every real gap you can within SUT-R / tools (minimal, with tests), list what needs another owner, update ${SUTR}/notes/followups.md, commit and push ("APEX Phase 6 prep: SUT-R round 2 critique fixes"). Return the structured report.`, { label: 'critic:round2', phase: 'Critic', schema: ITEM_OUT })

return {
  def: def && { item: def.item, commit: def.commit, findings: def.findings },
  exp: exp && { commit: exp.commit, tests: exp.testsPassed }, chk: chk && { commit: chk.commit, tests: chk.testsPassed },
  tv9: [ga, gb, gc].map(x => x && { commit: x.commit, tests: x.testsPassed }),
  verify: [v1, v2].map(v => v && { verdict: v.verdict, residual: v.residual }),
  critic: crit && { findings: crit.findings, notes: crit.notes },
}