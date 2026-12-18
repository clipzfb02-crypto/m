export const meta = {
  name: 'apex-r106-tail',
  description: 'APEX R-106: fix the two round-2 findings the round-2 fixer never saw (V2-M4 Reach values, V2-M5 alert toggle count), then an independent S12-readiness check',
  phases: [
    { title: 'Fix', detail: 'V2-M4 and V2-M5 in BUILD_PLAN (and ARCH if needed)' },
    { title: 'Check', detail: 'independent S12/S16 readiness check of the final plan' },
    { title: 'Mend', detail: 'apply confirmed check findings' },
  ],
}

const REPO = '/home/user/m'
const APEX = `${REPO}/apex`
const ARCH = `${APEX}/APEX_ARCHITECTURE.md`
const PLAN = `${APEX}/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/BUILD_PLAN.md`
const VP = `${APEX}/APEX_KNOWLEDGE_BASE/33_VALIDATION/VALIDATION_PLAN.md`
const PINE = `${APEX}/APEX_ULTIMATE.pine`
const R2 = `${REPO}/dev-notes/runs/r106_round2_results.json`

const CONTEXT = `PROJECT: APEX ∞ (repo ${REPO}, branch claude/determined-lovelace-erktyz). One Pine v6 indicator, ${PINE}, is built step by step from ${PLAN}. S0-S11 are built (the .pine is at sha256 3f8d214db6c133ee…; the build is PAUSED before S12). The user removed BUY/SELL on 2026-12-16 (ARCH §20.2 R-106: DOL only; steps still to build S12, S16, S17, S18, S19, S20). Two review rounds have been applied: round 1 (commit a620f04) and round 2 (commit 96ab8d1, VALIDATION_PLAN DEV-58). Round-2 results: ${R2} (keys verify2:documents, verify2:buildability, fix2:R-106). The round-2 fixer's prompt was truncated, so it never saw buildability findings V2-M4, V2-M5 and V2-M6 (V2-M6 = R2-M7, already fixed).

HARD RULES:
- NEVER edit ${PINE} or ${REPO}/indicators/dol_engine.pine (read them freely, cite line numbers).
- ${VP}: first 482 lines FROZEN (sha256 of \`head -n 482\` = 95f9b2dae7d58277199ae9505d7bfd342f89f5418bb3aeb363fe23cd2b3a47f3). Change only by appending a DEV entry, or amending DEV-57/DEV-58 in place (no Phase 6 run has been made). Check the hash after any edit.
- No fabricated numbers; typed numbers (K1-K4/R); "%" only via the single formatter.
- Other agents edit knowledge-base files at the same time: re-read before each edit, small targeted edits, stage ONLY your own files by explicit pathspec.
- GIT: commit with explicit pathspec; message ends with exactly:
  Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
  Claude-Session: https://claude.ai/code/session_01LHSxJrY7ayMCWKn7R95Bj9
  then git push -u origin claude/determined-lovelace-erktyz (retry up to 4 times; on rejection: git fetch origin claude/determined-lovelace-erktyz && git merge --no-edit FETCH_HEAD, push again). Never force-push or rebase.`

const OUT = { type: 'object', properties: {
  summary: { type: 'string' },
  closure: { type: 'array', items: { type: 'object', properties: { id: { type: 'string' }, status: { type: 'string', enum: ['fixed_now', 'fixed_before', 'not_real'] }, where: { type: 'string' } }, required: ['id', 'status', 'where'] } },
  commit: { type: 'string' }, hashOk: { type: 'boolean' } },
  required: ['summary', 'closure', 'commit', 'hashOk'] }
const VER_OUT = { type: 'object', properties: {
  verdict: { type: 'string', enum: ['pass', 'pass_with_issues', 'fail'] },
  findings: { type: 'array', items: { type: 'object', properties: {
    id: { type: 'string' }, severity: { type: 'string', enum: ['blocking', 'minor'] }, where: { type: 'string' }, problem: { type: 'string' }, fix: { type: 'string' } },
    required: ['id', 'severity', 'where', 'problem', 'fix'] } } },
  required: ['verdict', 'findings'] }

phase('Fix')
const fix = await agent(`${CONTEXT}

ROLE: ARCHITECT FIXER. Read V2-M4 and V2-M5 (and confirm V2-M6) in ${R2} under "verify2:buildability".
- V2-M4: no card names the per-bar, per-side Reach values (T₊, T₋) or who computes them. Read ARCH (§8, §10 M21 calibration, §13.6 rows 9-10, R-106 items) and the .pine (f_shift, f_isK4, pDisp*, k4On, pPrior) and decide the exact definition and owning step; write it into the S12 interfaces (and ARCH if ARCH lacks it), and make S16b's probe and S17's "Reach ▲/▼ H" plot reference those names. Do not invent a new formula if ARCH already defines one: cite it.
- V2-M5: reword S16's toggle line so group ⑨ has exactly 8 toggles (classes 8-15) and the provisional sweep keeps its existing ⑪ input provSweep (.pine L831), matching ARCH §17.5.
- V2-M6: confirm the L2619 correction is in place.
Commit ("APEX: R-106 re-plan — V2-M4 Reach values, V2-M5 alert toggles") and push. Return the closure table.`, { label: 'fix:tail', phase: 'Fix', schema: OUT })
if (!fix) return { error: 'fixer failed' }

phase('Check')
const chk = await agent(`${CONTEXT}

ROLE: INDEPENDENT CHECKER (did not write any of it). Do NOT edit repository files (scratch copies outside the repo are fine).
The next builder starts S12 right after you. Read the S12 card in full, then the S16 card, against the real .pine (read-only) and the tools under ${APEX}/APEX_TESTS/phase5/ (step_gate.sh, gate_steps.conf, lint_apex.sh, reality_apex.mjs, behavioural/, refs such as ref_s12_calib.py). Check:
1. S12 is complete, self-contained and consistent with ARCH R-106 and the latest fixes (a620f04, 96ab8d1, ${fix.commit}): every name it uses exists in the .pine or is created by S12 itself; nothing reads M22/M23/M19 or S13-S15 interfaces; the tools work it lists first (reality_apex.mjs step-dependent limit, lint self-test controls, PARITY S12 titles, gate_steps.conf S12 line) is precise enough to implement; its acceptance checks are runnable; its removal list (v2 accuracy ledger: Trial, openT, f_openTrial, f_step, f_book, steps 2/20, useLedger, warmup, the 'Accuracy Engine' group, the 'Ledger hit rate [R]' plot, dead helpers) matches the real .pine line refs and removes nothing a kept feature reads.
2. The fix for V2-M4/V2-M5 is correct and consistent across ARCH, BUILD_PLAN and VALIDATION_PLAN.
3. DEV-58 (and the DEV-57 amendment) quote the frozen text they change, keep X-ALERT's frozen wording, state reason / UTC time / results seen honestly, and the frozen hash holds (check it).
Report only real problems with evidence. Return the structured verdict.`, { label: 'check:S12-ready', phase: 'Check', schema: VER_OUT })

phase('Mend')
let mend = null
if (chk && chk.findings.length) {
  mend = await agent(`${CONTEXT}

ROLE: ARCHITECT FIXER. An independent checker reviewed the plan for S12/S16 readiness after commit ${fix.commit}.
Findings (JSON): ${JSON.stringify(chk.findings)}
For each: verify against the documents and the .pine (read-only); fix it in the right document if real, or say why not. Re-check the frozen hash. Commit ("APEX: R-106 re-plan — S12 readiness fixes") and push. Return the closure table.`, { label: 'mend:tail', phase: 'Mend', schema: OUT })
}
return { fix, check: chk, mend }
