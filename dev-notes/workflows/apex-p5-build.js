export const meta = {
  name: 'apex-p5-build',
  description: 'APEX ∞ Phase 5: sequential single-writer build of apex/APEX_ULTIMATE.pine per BUILD_PLAN step cards; each step = writer (implements + runs the step gate + commits) → independent reviewer (Pine v6 + maths + repaint; fixes and re-gates) → one fixer retry; stops at the first step that cannot pass its gate',
  phases: [
    { title: 'Build', detail: 'one writer per step, gated by validator, parser, lints, PineTS smoke and prefix tests' },
    { title: 'Review', detail: 'independent reviewer per step' },
    { title: 'Fix', detail: 'only when a gate or review fails' },
  ],
}

const SP = '/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad'
const REPO = '/home/user/m'
const APEX = `${REPO}/apex`
const PLAN = `${APEX}/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/BUILD_PLAN.md`
const ARCH = `${APEX}/APEX_ARCHITECTURE.md`
const FILE = `${APEX}/APEX_ULTIMATE.pine`
const STEPS = (args && args.steps) || ['S0']

const CONTEXT = `PROJECT: APEX ∞ Phase 5. You are building ${FILE}, ONE Pine Script v6 indicator, step by step.
- CONTRACT: ${ARCH} (canonical architecture) and ${PLAN} (the step cards). Where they disagree, the architecture wins; record the discrepancy in the step log.
- Specs to consult as the card says: ${APEX}/APEX_MATHEMATICS.md, ${APEX}/APEX_DOL_SPECIFICATION.md, ${APEX}/APEX_FORECASTING_SPECIFICATION.md, ${APEX}/APEX_FEATURE_REGISTRY.md, the evidence ledger ${APEX}/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md, and the experiment reports in ${APEX}/research/experiments/.
- Pine v6 docs mirror: ${SP}/docsrc/. Never invent a function; check every signature there.
- Offline tools:
  - node harness in ${APEX}/validation/pine/ (validate.cjs, run_pinets.mjs, repaint_test.mjs; node_modules in ${SP}/pine_harness, see the README there);
  - the pynescript parser: dev-notes/tools/pine_parse.sh;
  - Python venv ${SP}/apexvenv.
- The step gate script (created in S0): ${APEX}/APEX_TESTS/phase5/step_gate.sh <k>.
- HARD RULES:
  - Pine v6; non-repainting (confirmed-bar logic; HTF via [1] + lookahead_on; no backdated pivots);
  - no forward references; within TradingView limits;
  - NEVER edit ${REPO}/indicators/dol_engine.pine;
  - honour the user decisions in the architecture (rare + qualified markers, Classic DOL look preset OFF by default, green/red default with a blue/red option);
  - no placeholder logic; no fabricated numbers;
  - every displayed number typed K1-K4/R, and "%" only via the single formatter.
- GIT: commit only your step's files with an explicit pathspec. Message: "APEX Phase 5 S<k>: <title>", ending with exactly these two trailer lines:
  Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
  Claude-Session: https://claude.ai/code/session_01LHSxJrY7ayMCWKn7R95Bj9
  Then push: git push -u origin claude/determined-lovelace-erktyz (retry up to 4 times with backoff; if .git/index.lock exists, wait and retry).
- RESUME NOTE: if a partial attempt at this step already changed the file (check git log and git diff against the previous step's snapshot), verify it and continue from it rather than starting over.`

const STEP_OUT = { type: 'object', properties: {
  step: { type: 'string' }, gatePassed: { type: 'boolean' }, gateSummary: { type: 'string' }, commit: { type: 'string' },
  changedLines: { type: 'integer' }, deviations: { type: 'array', items: { type: 'string' } }, notes: { type: 'string' } },
  required: ['step', 'gatePassed', 'gateSummary', 'commit', 'changedLines', 'deviations', 'notes'] }
const REV_OUT = { type: 'object', properties: {
  step: { type: 'string' }, verdict: { type: 'string', enum: ['pass', 'pass_with_fixes', 'fail'] }, gatePassed: { type: 'boolean' },
  fixes: { type: 'array', items: { type: 'string' } }, residual: { type: 'array', items: { type: 'string' } }, commit: { type: 'string' }, summary: { type: 'string' } },
  required: ['step', 'verdict', 'gatePassed', 'fixes', 'residual', 'commit', 'summary'] }

const BRIEF_OUT = { type: 'object', properties: {
  step: { type: 'string' }, briefFile: { type: 'string' }, items: { type: 'integer' }, compileErrorsOpen: { type: 'integer' },
  conflicts: { type: 'array', items: { type: 'string' } }, commit: { type: 'string' }, summary: { type: 'string' } },
  required: ['step', 'briefFile', 'items', 'compileErrorsOpen', 'conflicts', 'commit', 'summary'] }
// Steps S0-S9 were built before carry-forward briefs existed; keep their call sequence unchanged so a resume of that run still hits the cache.
const LEGACY = ['S0', 'S1', 'S2', 'S3', 'S4', 'S5', 'S6', 'S7', 'S8', 'S9']
const FEEDBACK = `${APEX}/APEX_TESTS/phase5/COMPILE_FEEDBACK.md`
// User scope decision 2026-12-16 (ARCH §20.2 R-106). It is added only to steps built after it, so the prompts of
// S0-S11 (and the resume cache) stay byte-identical.
const SCOPE_DONE = [...LEGACY, 'S10', 'S11']
const SCOPE_NOTE = `

USER DECISION 2026-12-16 (ARCH §20.2 R-106; it SUPERSEDES the "rare + qualified markers" item in the HARD RULES above):
- The user said "u dont neeed to show buy sell only the DOL needed to show", then chose "Remove completely" for BUY/SELL and "DOL only" for the chart default.
- The indicator has NO BUY/SELL markers at all: no signal state machine, no marker ledgers, no placebo, no verdict, no trade-risk (stop / CRR / costs) and no marker alerts. Build none of them and leave none behind.
- By default the chart shows ONLY the DOL target. Extras (forecast cone / expected path, sessions, structure, liquidity map, imbalances, table, ...) stay available in settings but are OFF by default. The bias table stays OFF by default, with the 1-click "Classic DOL look" preset.
- Build exactly the card as rewritten under R-106. If a card, brief item, FOLLOW-UP or ruling still asks for something R-106 removed, do not build it: record it in STEP_LOG.md as "REMOVED by R-106".`

// Resume note (added 2026-12-17 after a usage limit stopped build:S12 mid-step). Only for steps after S11, so the
// cached prompts of S10/S11 stay byte-identical.
const RESUME_NOTE = `
RESUME CHECK (do this first): an earlier attempt of this step may have been stopped by a usage limit after it had already edited files. Some of those edits may be committed by automatic "dev-notes: sync research and workflow state" commits, and some may be uncommitted in the working tree. Compare ${FILE} and this step's tools (apex/APEX_TESTS/phase5/: tools, lints, gates, refs, t5, behavioural) against the previous step's snapshot in apex/APEX_TESTS/phase5/snapshots/ and against git log/diff since the last step commit. Keep what is correct and finish the rest. Never redo, duplicate or silently revert work that is already done; if something done earlier is wrong, fix it and say so in STEP_LOG.md.`
const results = []
for (const k of STEPS) {
  const sn = SCOPE_DONE.includes(k) ? '' : SCOPE_NOTE
  const rn = SCOPE_DONE.includes(k) ? '' : RESUME_NOTE
  let briefNote = ''
  if (!LEGACY.includes(k)) {
    const b = await agent(`${CONTEXT}${sn}

ROLE: CARRY-FORWARD BRIEFER for ${k}. You do NOT edit ${FILE}. Your job is to make sure the writer of ${k} misses no obligation that was assigned to this step outside its card.
Collect, with exact source references (file + heading or line), every open item that names ${k} (or "S${k.slice(1)}a"/"S${k.slice(1)}b", or "the step that builds" the module ${k} builds), from:
  (a) the ${k} card in ${PLAN} (list its acceptance bullets as the baseline checklist);
  (b) ${ARCH} §20 (errata and rulings R-1 … the highest R-number) and §1.3;
  (c) ${APEX}/APEX_TESTS/phase5/STEP_LOG.md: every "FOLLOW-UP" entry, every review "residual", every "deferred to S…" / "pending" note;
  (d) ${APEX}/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/VALIDATION_PLAN.md deviations (DEV-*) that name ${k} or its plots;
  (e) the SUT-R reference notes in ${APEX}/APEX_TESTS/phase6/ref/ (README, followups / r72_coverage notes) that ask the Pine build for an export, hook or plot at ${k};
  (f) ${FEEDBACK}: every OPEN TradingView compile error or warning the user reported (these are fixed FIRST, before any new code).
Check each item against the current ${FILE} and git log: drop only what is verifiably already done (say where). Flag any two sources that conflict (the architecture wins; say which text). Do not invent obligations.
Write ${APEX}/APEX_TESTS/phase5/briefs/${k}.md: a numbered checklist (item, source, what done looks like), open compile errors first. Commit only that file ("APEX Phase 5 ${k} brief: carry-forward checklist") with the trailers, and push.
Return the structured result.`, { label: `brief:${k}`, phase: 'Build', schema: BRIEF_OUT })
    if (b) briefNote = `
CARRY-FORWARD BRIEF: ${b.briefFile} (${b.items} items; ${b.compileErrorsOpen} open user compile errors, which you fix FIRST and then mark fixed in ${FEEDBACK}). Every item in it is in scope for this step: do it, or record in STEP_LOG.md exactly why not (already done / belongs to a named later step per the architecture). Conflicts the briefer flagged: ${JSON.stringify(b.conflicts).slice(0, 1500)}`
  }
  const w = await agent(`${CONTEXT}${sn}
${briefNote}
ROLE: STEP WRITER for ${k}. You are the ONLY agent editing ${FILE} right now.${rn}
1. Read the ${k} card in ${PLAN} and every architecture section it lists. Read the code it touches.
2. Implement exactly the card's scope and interfaces.
3. Run the step gate (G1-G6 as the card and plan §1 define; the milestone gate if the card says so). Fix until it passes.
4. Write the gate log to STEP_LOG.md and the snapshot, then commit and push.
If you cannot make the gate pass, do NOT commit broken code. Say exactly what fails and why, and propose the split.
Return the structured result.`, { label: `build:${k}`, phase: 'Build', schema: STEP_OUT })
  if (!w) { results.push({ step: k, status: 'writer failed (no result)' }); break }

  let r = await agent(`${CONTEXT}${sn}
${briefNote}
ROLE: INDEPENDENT REVIEWER for step ${k}. You did not write it. Writer's report (JSON): ${JSON.stringify(w).slice(0, 6000)}
1. Review the step's diff (git diff between the previous snapshot and the current file, or the step commit) against the ${k} card and the architecture:
   - Pine v6 correctness against the docs mirror: signatures, types and qualifiers, na handling, scope, declaration order, history references inside functions, request.security usage;
   - the maths and parameters against the specs and evidence ids;
   - repaint safety; resource budgets; honesty (typed numbers, labels, no L5 as fact);
   - if a carry-forward brief exists for this step, that every item in it is done or has a recorded, valid reason in STEP_LOG.md.
2. Re-run the step gate yourself.
3. Fix real defects in place: minimal, scoped to this step. Then re-run the gate, append to STEP_LOG.md, and commit and push ("APEX Phase 5 ${k} review fixes").
4. Verdict "fail" only if the step cannot pass even after your fixes.
Return the structured verdict.`, { label: `review:${k}`, phase: 'Review', schema: REV_OUT })

  if ((!r || !r.gatePassed || r.verdict === 'fail') && k === 'S9') {
    // S9: the milestone T5 failure was settled by an architect ruling (ARCH §20.2 R-67/R-68/R-69, VALIDATION_PLAN DEV-50 as corrected by DEV-52).
    const RULED = `ARCHITECT RULING IN FORCE: ${ARCH} §20.2 R-67 (typed provenance attribution of target start-point disagreements: causes W / P / U / S, fail-closed, 2 % cap, skips 250 / 1,000 / 1,009, lint L-BIX, planted controls before the re-read), R-68 (seed-law class for ATR-unit float plots, incl. 'DOL Dist ATR [L2]'), R-69 (user disclosure, owned by later cards), VALIDATION_PLAN DEV-50 and DEV-52 (the ruling check's four corrections: S counts only from a W/P/U bar and never chains; P presence matched on (src, kind, price, state), never on the key; R-68 numerator identity per run within 1e-9*max(1,|X|); a control also FAILS when it leaves an unattributed disagreement j >= 13 on a bar where the unmodified copy has none). The exact work list is the dated "FOLLOW-UP for the S9 fixer" in ${APEX}/APEX_TESTS/phase5/STEP_LOG.md (items 1-7, corrected in place by the "S9 T5 ruling check" entry after it). Reference implementations by the ruling checker (scratch quality, read them, then build proper committed tools): ${APEX}/APEX_TESTS/phase5/t5_analysis/check/ (probe2.pine = the appended probe, r67_eval.py = a literal R-67/R-68 evaluator, mk.py / controls.py = planted-control builder, *.diff = hooks and each planted control against the S9 file), plus ${APEX}/APEX_TESTS/phase5/t5_analysis/lead/. NO engine behaviour change for T5: no age cap, no park-instead-of-eject, no shipped probe plot; every shipped plot must stay identical. If a control is NOT EXERCISED, a control passes, or the unmodified copy fails, STOP and report it for the architect: do not change the rule, the thresholds or the controls to get a pass.`
    const fa = await agent(`${CONTEXT}

ROLE: S9 FIXER, PART A — TOOLING (FOLLOW-UP items 1-5). The S9 code itself passed G1-G5 and the behavioural checks; only milestone T5 failed and has now been ruled.
${RULED}
Writer (JSON): ${JSON.stringify(w).slice(0, 2500)}
Reviewer (JSON): ${JSON.stringify(r || {}).slice(0, 2500)}
Do items 1-5 exactly: (1) transient record hooks in ${FILE} (arrays, no plots) and the proof that all shipped plots are identical with and without them on NQ 1h and ES 5m; (2) lint L-BIX in lint_apex.sh (blocking from S9) with the corrected named exception and a planted bar_index % 5 case in lint_controls / lint_selftest.sh; (3) the test-time probe ${APEX}/APEX_TESTS/phase5/probes/S9_t5_probe.pine appended with --append, with the export sizes the check measured (K >= 32 near set, M >= 16 records, counts, overflow = unrecorded); (4) the R-67/R-68 evaluator (venv Python tool called by step_gate.sh, or gate_eval.mjs) with unit tests on synthetic pairs, including an S-chain test and the (src,kind,price,state) matching test; (5) a NEW S9 line appended to gate_steps.conf (do not edit the old one) and step_gate.sh taking the last line for a step, appending the probe, calling the evaluator and running the control stage before the verdict. Run the S9 step gate G1-G6 (without the milestone) and the new unit tests; they must pass. Append a STEP_LOG entry ("S9 fix part A"), commit and push ("APEX Phase 5 S9 fix A: R-67/R-68 tooling").
Return the structured result (gatePassed true only if items 1-5 are done and G1-G6 + the unit tests pass).`, { label: 'fix:S9a', phase: 'Fix', schema: STEP_OUT })
    if (!fa || !fa.gatePassed) { results.push({ step: k, fixA: fa ? fa.notes.slice(0, 600) : 'failed' }); log('Stopping: S9 fix part A did not complete'); break }
    const fb = await agent(`${CONTEXT}

ROLE: S9 FIXER, PART B — CONTROLS, MILESTONE, RECORD (FOLLOW-UP items 6-7).
${RULED}
Part A (JSON): ${JSON.stringify(fa).slice(0, 3000)}
(6) Run the planted controls FIRST on the full milestone files: PC-1, PC-3, PC-5, PC-HD5, PC-HD7 (cap lowered to 16 in the control and its twin, as verified), PC-HD8, plus the checker's D1 and D2 defects; build them by extending t5_analysis/lead/mk_controls.py (or from t5_analysis/check/*.diff) into a committed control script. Each must FAIL and the unmodified copy must PASS, per the corrected control criterion. (7) Re-run step_gate.sh 9 (G1-G6) and the milestone on full NQ 1h and ES 5m at skips 250 / 1,000 / 1,009; ES skip-250 bars 185-187 must come out as U from the recorded ejection at later bar 151. Record causes, cap share, n* and every control verdict in STEP_LOG.md, write snapshots/S9.pine, commit and push ("APEX Phase 5 S9: volatility, regime and milestone under R-67").
Return the structured result (gatePassed true only if every control fails as required, the unmodified copy passes, G1-G6 and the milestone pass, and the snapshot is written).`, { label: 'fix:S9b', phase: 'Fix', schema: STEP_OUT })
    if (!fb || !fb.gatePassed) { results.push({ step: k, fixA: fa.notes.slice(0, 400), fixB: fb ? fb.notes.slice(0, 600) : 'failed' }); log('Stopping: S9 fix part B did not pass'); break }
    const r2 = await agent(`${CONTEXT}

ROLE: INDEPENDENT RE-REVIEWER of the S9 fix. You wrote none of it.
${RULED}
Part A (JSON): ${JSON.stringify(fa).slice(0, 2500)}
Part B (JSON): ${JSON.stringify(fb).slice(0, 2500)}
Check adversarially: (1) the evaluator implements R-67 / R-68 exactly as corrected by DEV-52 (read the code against the ARCH text line by line; S never chains; P matching on (src,kind,price,state); fail-closed on overflow / unrecorded; 2 % cap on non-W attributed bars of compared bars j >= 13; tail >= 98 % on all disagreements; unattributed btc <= 120; seed-law class with n* ceilings 324 / 4,793); (2) the hooks change no shipped plot (re-run the identity check yourself on one file); (3) re-run step_gate.sh 9 and at least PC-1, PC-HD8 and the prime-skip PC-5 yourself; (4) L-BIX catches its planted case; (5) snapshots/S9.pine equals the committed file; (6) STEP_LOG numbers match the runs. Fix real defects in place (minimal), re-run, append to STEP_LOG.md, commit and push ("APEX Phase 5 S9 fix review"). Verdict "fail" only if the step cannot pass.
Return the structured verdict.`, { label: 'review2:S9', phase: 'Review', schema: REV_OUT })
    results.push({ step: k, writer: w.gateSummary.slice(0, 300), fixA: fa.gateSummary.slice(0, 300), fixB: fb.gateSummary.slice(0, 400), review2: r2 ? { verdict: r2.verdict, gate: r2.gatePassed, residual: r2.residual.slice(0, 6) } : 'failed' })
    if (!r2 || !r2.gatePassed || r2.verdict === 'fail') { log('Stopping: S9 fix re-review did not pass'); break }
  } else if (!r || !r.gatePassed || r.verdict === 'fail') {
    const f = await agent(`${CONTEXT}${sn}

ROLE: STEP FIXER for ${k}. The writer and reviewer could not get this step through its gate.
Writer (JSON): ${JSON.stringify(w).slice(0, 4000)}
Reviewer (JSON): ${JSON.stringify(r || {}).slice(0, 4000)}
Diagnose the root cause and fix it. If the step is too large, apply the card's split point: do part a now, commit it, and record part b as pending in STEP_LOG.md. Re-run the gate, then commit and push.
DESIGN QUESTIONS GO TO THE ARCHITECT: if a milestone or acceptance check fails because the rule itself looks wrong (not the code), do NOT change a rule, threshold, cause list, control or acceptance criterion to get a pass. Write a dated "QUESTION for the architect" entry in STEP_LOG.md with the evidence (files, bars, numbers, the planted-control verdicts), commit it, and return gatePassed false.${briefNote}
Return the structured result (gatePassed true only if the gate really passes).`, { label: `fix:${k}`, phase: 'Fix', schema: STEP_OUT })
    results.push({ step: k, writer: w.gateSummary.slice(0, 400), review: r ? r.verdict : 'none', fix: f ? { gate: f.gatePassed, notes: f.notes.slice(0, 600) } : 'failed' })
    if ((!f || !f.gatePassed) && k === 'S10') {
      // S10: behavioural check B6 (Draw Score start point) was settled by an architect ruling (ARCH §20.2 R-94, VALIDATION_PLAN DEV-53), commit 9cd0234.
      // Only runs when the generic fixer did not pass, so a passing fixer leaves the call sequence (and the resume cache) unchanged.
      const RULED10 = `ARCHITECT RULING IN FORCE: ${ARCH} §20.2 R-94 and VALIDATION_PLAN DEV-53 (commit 9cd0234). The Draw Score (DS) takes the target's R-67 verdict through its 500-bar ring, proved by an exact counterfactual. For each B6 pair (full run F, later run L; b = 1,013 on NONE charts, 1,349 on RESEARCH charts with skip >= 1,000): Σ = slots (u, σ), u >= 513, where "Target σ price [L1]" disagrees AND R-67 attributes it (P, U or S); a key-only difference at an equal price is NOT in Σ. Hybrid ring = F's exported η* and presence on Σ slots, L's elsewhere (copied, never recomputed). C1 ring parity: each run's DS ▲/▼ equals the brute force over its own exported η* on every bar (0 mismatches). C2 η* parity: ref_s10_prior.py check PASSES on both runs with lvr_source "docs". C3: R-67 PASSES on both target price plots. C4: on every later bar j >= b the brute force over the hybrid ring equals F's exported DS ▲ and ▼ exactly. PASS iff C1-C4; assert every DS difference at j >= b has a Σ slot in [j-499, j]; no cap of its own; exact integer compare. Attribution is general: NQ 1h (NONE) skip 250 must show 0 DS differences from 1,013, Σ 0, attributed 0, both modes. S10 is NOT split. NO engine, probe or gate_steps.conf behaviour change for B6. Required planted controls PC-DS1 (binary_search_leftmost insert -> C1), PC-DS2 (rank drops equality fix -> C1), PC-DS3 (window [t-500, t] -> C1), PC-DS4 (lvr ATR100 = ta.rma(ta.tr(true), 1000), ES 5m only -> C4), PC-DS5 (no push on bar_index % 7 == 0 -> an unattributed DS bar with no Σ slot in its ring), PC-DS6 (BALANCED challenger count advances only when bar_index % 7 != 0 -> C4 via unattributed target slots); each DETECTED by its named clause; the unmodified twins and the unmodified copy PASS C1-C4 on every pair (NQ 1h skip 250; ES 5m skips 1,000 and 1,009; BALANCED and FAST). ETA50 reported, not gated (Target verdict, else Dist ATR verdict per R-68, else identical); first touch last bar only. The exact work list is the entry "ARCHITECT RULING R-94 (2026-12-11)" at the end of ${APEX}/APEX_TESTS/phase5/STEP_LOG.md. STOP CONDITIONS (record and return gatePassed false for the architect; do NOT change the rule, a skip, a bound, a cap or a control to get a pass): the unmodified copy fails C1-C4 on any pair; a control passes or is NOT EXERCISED; Σ on NQ 1h is not empty.`
      const fa = await agent(`${CONTEXT}

ROLE: S10 FIXER, PART A — R-94 TOOLING. The S10 engine passed G1-G5 and every behavioural check except B6, which has now been ruled. Earlier S10 agents in this run may have started some of this; check git log and the working tree and build on what is correct.
${RULED10}
Writer (JSON): ${JSON.stringify(w).slice(0, 2000)}
Reviewer (JSON): ${JSON.stringify(r || {}).slice(0, 2000)}
Generic fixer (JSON): ${JSON.stringify(f || {}).slice(0, 2000)}
Do work-list items 1 and 2 of the R-94 STEP_LOG entry exactly: (1) t5/t5_eval.py: export every attributed target bar with its cause (lift the att[:400] truncation), the "ring" class (Σ, hybrid ring, C1, C3, C4, the Σ-window assertion, reporting) with a standard-library brute force, and the unit tests listed there (incl. the stdlib brute force against ref_s10_prior.draw_score_bruteforce on real S10 logits: 0 mismatches); (2) behavioural/S10.sh B6: the pairs NQ 1h skip 250 and ES 5m skips 1,000 and 1,009 in BALANCED and FAST, C2 on every later run, the ring-class verdict replacing the T-held-equal diagnostic, and a hook for the control stage B6c. Run all t5 unit tests and the B6 pairs on the unmodified engine: they must PASS C1-C4 (else STOP as above). Append a STEP_LOG entry ("S10 fix part A (R-94)"), commit only your files and push ("APEX Phase 5 S10 fix A: R-94 ring class").${briefNote}
Return the structured result (gatePassed true only if items 1-2 are done, the unit tests pass and every unmodified pair passes C1-C4).`, { label: 'fix:S10a', phase: 'Fix', schema: STEP_OUT })
      if (!fa || !fa.gatePassed) { results.push({ step: k, fixA: fa ? fa.notes.slice(0, 600) : 'failed' }); log('Stopping: S10 fix part A (R-94) did not complete'); break }
      const fb = await agent(`${CONTEXT}

ROLE: S10 FIXER, PART B — CONTROLS, GATE, SNAPSHOT (R-94 work-list item 3 and the step record).
${RULED10}
Part A (JSON): ${JSON.stringify(fa).slice(0, 3000)}
(3) Build PC-DS1 to PC-DS6 in t5/mk_controls.py on S10's anchors (each anchor occurs exactly once; manifest), run them in BALANCED with the probe on NQ 1h (full; skips 0 and 250) and ES 5m (full or first 4,000 bars; skips 0, 1,000 and 1,009) beside their unmodified twins, 0 runtime warnings. Each must be DETECTED by its named clause; twins PASS. Wire them into B6c. Then run the full S10 step gate (bash ${APEX}/APEX_TESTS/phase5/step_gate.sh 10: G1-G6 + behavioural) on the final files; every B check must pass or be a recorded REPORTED item. Record Σ per side, the last Σ slot, attributed DS bars per side with share, the last attributed bar, the raw/tv9 split and every control verdict in STEP_LOG.md; write snapshots/S10.pine (equal to the committed pine); commit and push ("APEX Phase 5 S10: horizon, prior, ranking, Draw Score under R-94").${briefNote}
Return the structured result (gatePassed true only if every control is detected as required, the unmodified copy and twins pass, the step gate passes and the snapshot is written).`, { label: 'fix:S10b', phase: 'Fix', schema: STEP_OUT })
      if (!fb || !fb.gatePassed) { results.push({ step: k, fixA: fa.notes.slice(0, 400), fixB: fb ? fb.notes.slice(0, 600) : 'failed' }); log('Stopping: S10 fix part B (R-94) did not pass'); break }
      const r2 = await agent(`${CONTEXT}

ROLE: INDEPENDENT RE-REVIEWER of the S10 R-94 fix. You wrote none of it.
${RULED10}
Part A (JSON): ${JSON.stringify(fa).slice(0, 2500)}
Part B (JSON): ${JSON.stringify(fb).slice(0, 2500)}
Check adversarially: (1) the ring class implements R-94 exactly (read t5_eval.py against the ARCH row line by line: Σ needs a price disagreement AND an R-67 attribution P/U/S; key-only differences excluded; hybrid ring copies values, never recomputes; C4 covers every j >= b and both sides; the Σ-window assertion; exact integer compare; no cap; no truncation of attributed bars); (2) the engine, the probe's behaviour and gate_steps.conf are unchanged for B6 (diff against the R-94 commit 9cd0234); (3) re-run step_gate.sh 10 and at least PC-DS4, PC-DS5 and PC-DS6 yourself, plus the ES 5m skip 1,009 pair; (4) NQ 1h shows Σ 0 and 0 DS differences from 1,013; (5) snapshots/S10.pine equals the committed file; (6) every item of the carry-forward brief is done or validly deferred to a named later step; (7) STEP_LOG numbers match the runs. Fix real defects in place (minimal), re-run, append to STEP_LOG.md, commit and push ("APEX Phase 5 S10 fix review"). Verdict "fail" only if the step cannot pass.${briefNote}
Return the structured verdict.`, { label: 'review2:S10', phase: 'Review', schema: REV_OUT })
      results.push({ step: k, fixA: fa.gateSummary.slice(0, 300), fixB: fb.gateSummary.slice(0, 400), review2: r2 ? { verdict: r2.verdict, gate: r2.gatePassed, residual: r2.residual.slice(0, 6) } : 'failed' })
      if (!r2 || !r2.gatePassed || r2.verdict === 'fail') { log('Stopping: S10 fix re-review did not pass'); break }
    } else if (!f || !f.gatePassed) { log(`Stopping: ${k} could not pass its gate`); break }
  } else {
    results.push({ step: k, writer: w.gateSummary.slice(0, 400), review: r.verdict, fixes: r.fixes.slice(0, 6), residual: r.residual.slice(0, 6) })
  }
}
return results
