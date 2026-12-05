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

const results = []
for (const k of STEPS) {
  const w = await agent(`${CONTEXT}

ROLE: STEP WRITER for ${k}. You are the ONLY agent editing ${FILE} right now.
1. Read the ${k} card in ${PLAN} and every architecture section it lists. Read the code it touches.
2. Implement exactly the card's scope and interfaces.
3. Run the step gate (G1-G6 as the card and plan §1 define; the milestone gate if the card says so). Fix until it passes.
4. Write the gate log to STEP_LOG.md and the snapshot, then commit and push.
If you cannot make the gate pass, do NOT commit broken code. Say exactly what fails and why, and propose the split.
Return the structured result.`, { label: `build:${k}`, phase: 'Build', schema: STEP_OUT })
  if (!w) { results.push({ step: k, status: 'writer failed (no result)' }); break }

  let r = await agent(`${CONTEXT}

ROLE: INDEPENDENT REVIEWER for step ${k}. You did not write it. Writer's report (JSON): ${JSON.stringify(w).slice(0, 6000)}
1. Review the step's diff (git diff between the previous snapshot and the current file, or the step commit) against the ${k} card and the architecture:
   - Pine v6 correctness against the docs mirror: signatures, types and qualifiers, na handling, scope, declaration order, history references inside functions, request.security usage;
   - the maths and parameters against the specs and evidence ids;
   - repaint safety; resource budgets; honesty (typed numbers, labels, no L5 as fact).
2. Re-run the step gate yourself.
3. Fix real defects in place: minimal, scoped to this step. Then re-run the gate, append to STEP_LOG.md, and commit and push ("APEX Phase 5 ${k} review fixes").
4. Verdict "fail" only if the step cannot pass even after your fixes.
Return the structured verdict.`, { label: `review:${k}`, phase: 'Review', schema: REV_OUT })

  if (!r || !r.gatePassed || r.verdict === 'fail') {
    const f = await agent(`${CONTEXT}

ROLE: STEP FIXER for ${k}. The writer and reviewer could not get this step through its gate.
Writer (JSON): ${JSON.stringify(w).slice(0, 4000)}
Reviewer (JSON): ${JSON.stringify(r || {}).slice(0, 4000)}
Diagnose the root cause and fix it. If the step is too large, apply the card's split point: do part a now, commit it, and record part b as pending in STEP_LOG.md. Re-run the gate, then commit and push.
Return the structured result (gatePassed true only if the gate really passes).`, { label: `fix:${k}`, phase: 'Fix', schema: STEP_OUT })
    results.push({ step: k, writer: w.gateSummary.slice(0, 400), review: r ? r.verdict : 'none', fix: f ? { gate: f.gatePassed, notes: f.notes.slice(0, 600) } : 'failed' })
    if (!f || !f.gatePassed) { log(`Stopping: ${k} could not pass its gate`); break }
  } else {
    results.push({ step: k, writer: w.gateSummary.slice(0, 400), review: r.verdict, fixes: r.fixes.slice(0, 6), residual: r.residual.slice(0, 6) })
  }
}
return results
