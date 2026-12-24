export const meta = {
  name: 'apex-p6-prep',
  description: 'APEX ∞ Phase 6 preparation in parallel with the build: VP-0b data-touch audit, VP-0c/d harness controls, and the independent Python reference engine SUT-R (architect + liquidity, lifecycle, ranking, signal/alert modules, each verified) written from the architecture without reading the .pine',
  phases: [
    { title: 'Pre-flight', detail: 'VP-0b data-touch audit, VP-0c/d controls' },
    { title: 'SUT-R design', detail: 'types, engine skeleton, adapter points for the phase5 references' },
    { title: 'SUT-R modules', detail: 'one writer per module group' },
    { title: 'Verify', detail: 'independent verifier per item' },
  ],
}

const SP = '/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad'
const REPO = '/home/user/m'
const APEX = `${REPO}/apex'`.slice(0, -1)
const P6 = `${APEX}/APEX_TESTS/phase6`
const SUTR = `${P6}/ref`
const VPLAN = `${APEX}/APEX_KNOWLEDGE_BASE/33_VALIDATION/VALIDATION_PLAN.md`
const PLAN = `${APEX}/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/BUILD_PLAN.md`

const CONTEXT = `PROJECT: APEX ∞ Phase 6 PREPARATION, running while Phase 5 builds ${APEX}/APEX_ULTIMATE.pine in another workflow.
- The validation plan ${VPLAN} is FROZEN (hash in ${P6}/prereg.sha256). Never edit it; anything that must change goes to a "Deviations" appendix entry quoting old and new text, reason and UTC time, and whether results had been seen. Do NOT compute or look at the pre-registered statistics (P6-M1, M2, M3, P1, F1, B1, R1, S1, VP-D) now: preparation only. Smoke runs on fixtures or short real windows are fine.
- CONTRACT: ${APEX}/APEX_ARCHITECTURE.md ("ARCH"; its red-team sections RT_pine and RT_math at the end, including RT_math's second pass, correct earlier sections), ${APEX}/APEX_MATHEMATICS.md (F-nn, EX-nn, AI-n), ${APEX}/APEX_DOL_SPECIFICATION.md, ${APEX}/APEX_FORECASTING_SPECIFICATION.md, ${APEX}/APEX_FEATURE_REGISTRY.md, ${PLAN} (step cards define the interfaces and what will be compared), the evidence ledger ${APEX}/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md, experiment code ${APEX}/validation/python/experiments/ and reports ${APEX}/research/experiments/, the math reference ${APEX}/APEX_TESTS/math/apex_math_reference.py.
- INDEPENDENCE (VALIDATION_PLAN §1.1, hard rule for SUT-R work): NEVER open or read ${APEX}/APEX_ULTIMATE.pine, ${APEX}/APEX_TESTS/phase5/snapshots/ or ${REPO}/indicators/dol_engine.pine. Write from ARCH and the maths. The Phase 5 Python references in ${APEX}/APEX_TESTS/phase5/ref/ (being written now by a test-support workflow, also from ARCH) may be imported or adapted.
- Data: ${APEX}/validation/data/<SYM>_<TF>.csv.gz via ${APEX}/validation/python/apexdata.py (DATA_CATALOG in ${APEX}/research/). Python: ${SP}/apexvenv/bin/python -I (insert sys.path entries explicitly). Node harness: ${APEX}/validation/pine/ and the stress suite ${APEX}/validation/stress/ (see its README). *.csv.gz and out/ are git-ignored; commit code, tests, docs and small summaries only.
- GIT: commit only your own files with an explicit pathspec. Message "APEX Phase 6 prep: <what>", ending with exactly these two trailer lines:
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

const verify = (label, what, w) => agent(`${CONTEXT}

ROLE: INDEPENDENT VERIFIER of ${what}. You did not write it. Writer's report: ${JSON.stringify(w || {}).slice(0, 5000)}
1. Check it against the contract documents (not against the writer's reasoning): pick concrete cases, including edge cases, and recompute them by an independent route.
2. Run its tests and any CLI it provides.
3. Fix real defects in place (minimal); re-run; commit and push ("APEX Phase 6 prep: ${label} verification").
Return the structured verdict ("fail" only if it cannot be made correct).`, { label: `verify:${label}`, phase: 'Verify', schema: VER_OUT })

const sutrModules = [
  { k: 'liquidity', file: 'sutr_liquidity.py', scope: `M04 Liquidity Database, M05 Clustering and M07 Imbalance (ARCH §3.1 rows 04, 05, 07; §6.1 Liq/Ext/Region; §6.4; §8.1; BUILD_PLAN S7 and S8 (M07 part) cards; DOL spec): the Liq record with src, kind, formT, confT, confBar, the key triple and the frozen creation key keyTk (oTop, oBot, lastTouch); one insert function per source (chart swings p = 5, internal p = 3 attribute-only, HTF/STF pivots, PD/PW/PM, sessions, OR, range edges, EQ regions) behind the style source switches; merge-at-creation within 0.10·A with eqCount; the arrival guards (a level already traded through on its arrival bar is not inserted; its key goes to the dead-keys ring of 64); registry re-entry within 10·atrE on tau mod 5 = 0 or a new entry, ejection beyond 15·atrE; budget trim farthest first (pool <= 40, registry <= 60); bounded-span Regions per side (span <= 0.75·A) with primary member, nIndep, srcMask; FVG void merge (nMerged), CE, formAtr, mitigation 0-3, iFVG; OB and breaker default OFF.` },
  { k: 'lifecycle', file: 'sutr_lifecycle.py', scope: `M06 Lifecycle (ARCH §6.2 whole, §3.3 edge E-5, §4.2 engine step E3; E6 Part D; BUILD_PLAN S8 card): the 14-state machine with N = 3, K = 3, M = 11, WP/SR at 0.33·A, GAP = no sweep evidence; the Watch records (<= 32) for 7b → 9/10/12; one event per side per bar; terminal removal plus dead-key push; Partially consumed via zone fill; the lifecycle runs before this bar's inserts; E3 starts with the HOLE (segment-break) invalidation so a trade-through inside a data hole is never a sweep; the 7a live flag; the four invariants as counters. Event flags per side: evSweep, evReject, evReclaim, evAccept, evConsume. Include a function that reports per-TF shares of rejected/reclaimed/accepted/consumed among swept pools (the S8 acceptance compares them with E6's ranges).` },
  { k: 'ranking', file: 'sutr_ranking.py', scope: `M17 DOL Ranking (ARCH §8 whole incl. §8.2 prior hierarchy, §8.3 ranking on frozen inputs, §8.4 Draw Score ring and tie rule, §8.5 first-touch geometry as corrected by RT_math M-23 (joint triple, conditional Debug-only), §17.3 horizon; BUILD_PLAN S10 card): candidate set, per-candidate dAtr, dTk, pPrior (f_p0 uncapped and the RESEARCH coefficient curve), within-side rank, best target per side, the challenger rule (FAST 1 bar / BALANCED 2), the leading destination, the Approaching derived state (pPrior >= 0.5, or the d_app fallback during lvr warm-up), the Classic zone challenger counter, ETA50. Import ${APEX}/APEX_TESTS/phase5/ref/ref_s10_prior.py if it exists for the prior formulas; otherwise implement them and note it.` },
  { k: 'signal', file: 'sutr_signal.py', scope: `M23 signal pipeline and M24 alerts (ARCH §12.1-§12.6 incl. §12.3 evaluation order and abstention reason codes N0-N19, §6.3 signal machine, §9.5 scenario lifecycle, §14 alerts, §15 rule 10; BUILD_PLAN S14 and S16 cards): the qualified state Q per side with checks D/V/C/Q/M in the ARCH order, the reason code of the first failing check for the leading side; persistence (marked-level set of 200 keys, 6-bar cooldown per side, no new marker while that side's scenario is live); FAST emits at t; BALANCED PENDING → the E16 A.6 confirmation at t+1 (close beyond C_t in direction s; T and I untouched; Q and V still hold; tier-A check on t+2) → emit at t+1, plus A_c != -1; the Scen record with TARGET (one-tick trade-through) / INVALIDATED (touch) / EXPIRED / REPLACED; the "Range needed for markers" input; the bundled alert() per confirmed bar in priority order with ARCH §14 message templates and the per-class dedupe key, the 15 alertcondition flags, and the opt-in provisional sweep alert. Inputs come from the other modules (tradeState, cone status, k4On, pDisp, etc.): define them as plain fields of a per-bar input record so the integrator can wire them.` },
]

const [audit, controls, sutr] = await parallel([
  async () => {
    const w = await agent(`${CONTEXT}

TASK: VP-0b data-touch audit (VALIDATION_PLAN §2.2). Write a script ${P6}/data_touch_audit.py that lists, for every E1-E17 script and every R10 verification script under ${APEX}/validation/python/experiments/ (and any script they import that filters data), the datasets it reads and the date filters it applies (static analysis plus reading the report sections that state the windows), and classifies each dataset window as FITTED (a design decision was fitted on it), DESCRIPTIVE-ONLY (read by a pass that fitted nothing) or FRESH (never read). Then write ${P6}/DATA_TOUCH.md: one table per dataset (D1-D10 of the plan), the evidence for each classification (file:line or report section), and the final list of windows that count as fresh for Phase 6 (VALIDATION_PLAN §2.2 rule). Be conservative: if a script could have read a window and you cannot prove it did not, mark it touched and say why. Commit and push.`, { label: 'write:VP0b_data_touch', phase: 'Pre-flight', schema: ITEM_OUT })
    const v = await verify('VP0b_data_touch', `the VP-0b data-touch audit (${P6}/DATA_TOUCH.md and data_touch_audit.py)`, w)
    return { w, v }
  },
  async () => agent(`${CONTEXT}

TASK: VP-0c and VP-0d harness controls (VALIDATION_PLAN §3.0). These test the harness, not APEX.
1. VP-0c: run node ${APEX}/validation/pine/repaint_test.mjs --self-test --with-live (see its README/usage for the exact flags) on NQ 1h, GC 1h, ES 5m and BTC 1h from ${APEX}/validation/data/. Pass = 12/12 on each.
2. VP-0d: run the stress suite self-test selftest.py in ${APEX}/validation/stress/ (read its README). Pass = all 13 planted defects detected and the clean model passing C1, C2, C4-C8.
3. Write ${P6}/VP0_CONTROLS.md with the exact commands, tool versions, input SHA-256, outputs and pass/fail per control. If a control fails, diagnose whether the harness or the data is at fault and say exactly what that voids (the plan says a failed VP-0c control voids T4-T7 on that dataset). Do not edit the harness to make a control pass unless you find a real harness bug; if you do, fix it minimally, document it, and re-run.
Commit and push. Return the structured result.`, { label: 'run:VP0cd_controls', phase: 'Pre-flight', schema: ITEM_OUT }),
  async () => {
    const arch = await agent(`${CONTEXT}

ROLE: SUT-R ARCHITECT. SUT-R is the independent Python implementation of ARCH §3-§14 that Phase 6 uses for the multi-year statistics and for Pine ↔ Python parity (VALIDATION_PLAN §1.1-§1.3).
1. Read VALIDATION_PLAN §1, ARCH §3 (module contracts, same-bar DAG, the six previous-bar edges), §4 (data flow: Phase A every bar, Phase B confirmed-bar engine steps E1…, Phase C last bar), §6 (UDTs and state models), §13.6 (data-window plot names), §15, and the phase5 ref README ${APEX}/APEX_TESTS/phase5/ref/README.md (references for S3 ATR, S4 HTF levels, S5 structure, S6 sessions, S9 volatility, S10 prior, S11 cone, S12 calibration, S13 risk, S15 O7 are being written now; some may not exist yet).
2. Write ${SUTR}/README.md (purpose, independence rule, module map: which ARCH module is provided by which file, which phase5 ref it adapts, and the parity contract of VALIDATION_PLAN §1.2), ${SUTR}/sutr_types.py (Python dataclasses mirroring ARCH §6.1 UDTs and §6.3 state enums with ARCH names and units), and ${SUTR}/sutr_engine.py: the bar loop in ARCH §4 order (Phase A globals, the confirmed-bar engine steps in order, Phase C), with one clearly named call site per module, a per-bar output record whose fields are named after the ARCH §13.6 data-window plots and the VALIDATION_PLAN §1.3 contract/probe names, and an interface run(candles, scenario=None, confirmed=True) compatible with ${APEX}/validation/stress/run_python_ref.py. Module call sites whose module is not written yet must raise NotImplementedError naming the module and the file that will provide it (this is test scaffolding, filled by the module writers and the integrator; never return fake values).
3. Write ${SUTR}/tests/test_types.py (constructors, enums, key functions) and run it.
The module writers that follow will implement: ${sutrModules.map(m => m.file + ' (' + m.k + ')').join(', ')}. Define the exact function signatures they must implement in sutr_engine.py and list them in README.md.
Commit and push. Return the structured result.`, { label: 'design:SUTR_architect', phase: 'SUT-R design', schema: ITEM_OUT })
    const archNote = arch ? `SUT-R architect's report (types, engine skeleton and the signatures you must implement): ${JSON.stringify(arch).slice(0, 3500)}` : `The SUT-R architect step failed; read ${SUTR}/ for whatever exists and define your module's public functions with ARCH names.`
    const mods = await pipeline(sutrModules,
      m => agent(`${CONTEXT}

${archNote}

ROLE: SUT-R MODULE WRITER for ${m.k}. Implement ${SUTR}/${m.file} exactly to ARCH, using the types in sutr_types.py and the signatures in sutr_engine.py (update the engine call site to call your module instead of raising).
SCOPE: ${m.scope}
Write unit tests ${SUTR}/tests/test_${m.k}.py with hand-checkable fixtures built from ARCH's own examples and rules (state transitions, ties, boundaries, na/warm-up, HOLE/GAP). Run them, plus a smoke run of your module over 2,000 bars of NQ 1h through whatever the engine can already run (report what it could and could not run). List every place ARCH is ambiguous or inconsistent in archIssues (do not silently resolve; pick the reading most consistent with the rest of ARCH and say so in the docstring). Commit and push. Return the structured result.`, { label: `write:SUTR_${m.k}`, phase: 'SUT-R modules', schema: ITEM_OUT }),
      (w, m) => verify(`SUTR_${m.k}`, `the SUT-R module ${SUTR}/${m.file} (${m.k})`, w).then(v => ({ k: m.k, w, v })),
    )
    return { arch, mods }
  },
])

// ---- appended 2026-12-06 20:40 UTC: design rulings (ARCH §20 R-1..R-59) follow-ups ----
const GIT = `Git: commit only your files (explicit pathspec); the message ends with exactly:
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01LHSxJrY7ayMCWKn7R95Bj9
then git push -u origin claude/determined-lovelace-erktyz (retry up to 4 times; if .git/index.lock exists wait and retry; if rejected, git pull --no-rebase --no-edit first; never force).`
const RJ = '/root/.claude/projects/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/subagents/workflows'
const residualRuling = await agent(`${CONTEXT}

ROLE: LEAD ARCHITECT — RESIDUAL RULINGS. On 2026-12-06 the lead architect ruled R-1..R-59 (ARCH §20 "Design rulings 2026-12-06" and §20.2; journal ${RJ}/wf_34704d60-458/journal.jsonl). The parity-reference maintainers and their verifier then applied them (journal ${RJ}/wf_ccd3048d-a2f/journal.jsonl) and left these points for you. Rule on each, the same way (evidence first, consistent across ARCH/MATH/DOL/FORECAST/REGISTRY, implementable in Pine v6 and testable offline, the more conservative and honest reading when the evidence is silent):
(a) R-25: CME holiday early closes net exactly 4.0 h of non-scheduled gap, so the strict "> 4 h" does not flag them as HOLE (7 bars on NQ 1h), while R-25's text says early closes are HOLEs. Decide (> or ≥, or an explicit early-close rule) and make the text match.
(b) R-24: the S10 T5 bound depends on the stream; only "skip ≥ 1,000 AND compare from bar 1,349" holds on all three streams (ref_s10_prior.md). Fix the S10 card's T5 wording.
(c) R-16 vs R-21: a state exit of the incumbent — code 5 ("band") or codes 2/3/4 (lifecycle/ejected/trimmed)? ref_s10 card D11 reads 2/3/4 for a state exit and 5 for the d band only.
(d) The rulings check's residuals: AI-K13 the coding of a censored ETA50 '>120'; ARCH §10.2 "none during a challenger period unless T_σ is the bucket's probe" against R-20; VALIDATION_PLAN P6-S1 (state and markers vanish within 2·H) against DEV-47 (markers history-dependent via vState) — resolve with a new DEV-n entry appended after the last one (results seen: no) if a pre-registered definition must change.
(e) BUILD_PLAN S6 still carries the pre-R-26 "starts at or after" wording: S6 is built, so do not edit the card; add a dated FOLLOW-UP note in ${APEX}/APEX_TESTS/phase5/STEP_LOG.md for the S6 reviewer/S20, and make sure the S13 card (not built) uses the R-26 wording.
Write the rulings as R-60, R-61, … in ARCH §20.2 with the governing text fixed elsewhere; update the BUILD_PLAN cards S7 and later only (check git log/STEP_LOG first: a card whose step has started gets a STEP_LOG FOLLOW-UP instead), the affected ref usage cards (.md only) and ${SUTR}/README.md's rulings map. Do not change code. ${GIT}
Message: "APEX Phase 4: residual design rulings (R-60+)". Return the structured result (findings = the rulings; testsPassed true if the documents are consistent).`, { label: 'rule:residuals', phase: 'Rulings follow-ups', schema: ITEM_OUT })

const sutrFollow = await agent(`${CONTEXT}

ROLE: SUT-R MAINTAINER — RULINGS FOLLOW-UPS. The lead architect ruled R-1..R-59 (ARCH §20) and possibly R-60+ just now (${JSON.stringify(residualRuling || {}).slice(0, 3000)}). ${SUTR}/README.md lists every SUT-R code follow-up (section "Design rulings" and the codeFollowUps; also journal ${RJ}/wf_34704d60-458/journal.jsonl, rule:lead-architect rulings[].codeFollowUps and check:rulings missedPoints, e.g. R-56 window extremes in every E3 price test, R-57 per-member families, R-10 the F-11b FVG quality gate, R-13 region centre and families, R-14 RC bit owners, R-16 retention 0 ≤ d ≤ 6.6, R-23 the pure challenger function and rank-1 key export, the M13Out pdT/pwT/pmT, asset_class futures clause, KD/SRC renumbering to the built S3 constants, M01Out.stdChart, the M14 POOR/MARGINAL split, the placebo permission f_crrP(side, S), the marker text tags, atrE = A while ATR200 is na).
1. For every follow-up that targets ${SUTR}/sutr_*.py, check whether the module writers/verifiers already applied it; apply the rest exactly as ruled (read the ruling text in ARCH first). SUT-R stays independent: never read ${APEX}/APEX_ULTIMATE.pine, the phase5 snapshots or ${REPO}/indicators/dol_engine.pine.
2. Run every SUT-R test (${SUTR}/tests) and a smoke run of the engine over 2,000 bars of NQ 1h; report what runs end to end and what still raises NotImplementedError (and which module provides it).
3. Update ${SUTR}/README.md (each follow-up: applied/where, or why not). ${GIT}
Message: "APEX Phase 6 prep: SUT-R rulings follow-ups". Return the structured result.`, { label: 'apply:SUTR_rulings', phase: 'Rulings follow-ups', schema: ITEM_OUT })
const sutrFollowV = await verify('SUTR_rulings_followups', `the SUT-R rulings follow-ups (every code follow-up for ${SUTR}/sutr_*.py in ${SUTR}/README.md and the rulings journal is applied exactly as ruled in ARCH §20, the SUT-R tests pass, and no module reads the .pine)`, sutrFollow)

return {
  rulingsFollowUps: { residual: residualRuling ? { findings: residualRuling.findings.slice(0, 10) } : 'failed', sutr: sutrFollow ? { passed: sutrFollow.testsPassed, findings: sutrFollow.findings.slice(0, 8) } : 'failed', verify: sutrFollowV ? { verdict: sutrFollowV.verdict, residual: sutrFollowV.residual.slice(0, 6) } : 'failed' },
  audit: audit ? { tests: audit.w && audit.w.testsPassed, verdict: audit.v && audit.v.verdict, findings: audit.w ? audit.w.findings.slice(0, 8) : [] } : 'failed',
  controls: controls ? { passed: controls.testsPassed, findings: controls.findings.slice(0, 8) } : 'failed',
  sutr: sutr ? { architect: sutr.arch ? sutr.arch.testsPassed : 'failed', modules: (sutr.mods || []).filter(Boolean).map(r => ({ k: r.k, verdict: r.v ? r.v.verdict : 'verifier failed', archIssues: r.w ? r.w.archIssues.slice(0, 6) : [], residual: r.v ? r.v.residual.slice(0, 4) : [] })) } : 'failed',
}
