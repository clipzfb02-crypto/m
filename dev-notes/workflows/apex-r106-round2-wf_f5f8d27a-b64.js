export const meta = {
  name: 'apex-r106-round2',
  description: 'APEX R-106 re-plan: finish the interrupted round-1 fixer, one more independent verification round (two lenses), fix what it confirms',
  phases: [
    { title: 'Finish', detail: 'close every round-1 finding the interrupted fixer left open; commit' },
    { title: 'Verify', detail: 'round 2: two independent verifiers with different lenses' },
    { title: 'Fix', detail: 'apply confirmed round-2 findings, commit, push' },
  ],
}

const REPO = '/home/user/m'
const APEX = `${REPO}/apex`
const ARCH = `${APEX}/APEX_ARCHITECTURE.md`
const PLAN = `${APEX}/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/BUILD_PLAN.md`
const VP = `${APEX}/APEX_KNOWLEDGE_BASE/33_VALIDATION/VALIDATION_PLAN.md`
const RECON = `${APEX}/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md`
const PINE = `${APEX}/APEX_ULTIMATE.pine`
const R1 = `${REPO}/dev-notes/runs/r106_round1_results.json`
const LOG = `${APEX}/APEX_TESTS/phase5/STEP_LOG.md`

const CONTEXT = `PROJECT: APEX ∞ (repo ${REPO}, branch claude/determined-lovelace-erktyz). One Pine v6 indicator, ${PINE}, is built step by step from ${PLAN}. Steps S0-S11 are built and reviewed (the .pine is at sha256 3f8d214db6c133ee…; the build is PAUSED before S12 and nobody is writing the .pine). Governing spec: ${REPO}/dev-notes/brief/APEX_INFINITY_SPEC.md (extends APEX_ULTIMATE_SPEC.md). Control document: ${RECON}. Project memory: ${REPO}/dev-notes/HANDOFF.md. Step log: ${LOG}.

USER DECISION 2026-12-16 (~21:50 UTC), recorded as ARCH §20.2 R-106; it SUPERSEDES the 2026-12-01 "rare + qualified BUY/SELL markers" decision:
- User, verbatim: "u dont neeed to show buy sell only the DOL needed to show". Answers: BUY/SELL "Remove completely" (markers, stop / reward-to-risk maths, track record all go); chart default "DOL only" (only the DOL target shown by default; extras — forecast cone / path, sessions, structure, liquidity map, imbalances — stay in settings but default OFF). Still in force: bias table OFF by default with a 1-click "Classic DOL look" preset.
- The re-plan (commit 4f8e898 plus sync commits 470a17d, da4e1ae) removed steps S13, S14, S15; the steps still to build are S12, S16, S17, S18, S19, S20 (S16 is the new milestone with user compile checkpoint 2; S20 the final hardening milestone). VALIDATION_PLAN DEV-56 records it.
- Round 1: two independent verifiers reviewed it and returned FAIL (11 blocking + 18 minor findings). Their full results, and the architect's result, are in ${R1} (keys "architect:R-106", "verify:completeness", "verify:dol-dependencies"). A fixer then worked from 2026-12-16 22:54 to 23:10 UTC and was STOPPED BY A USAGE LIMIT at its last step: its edits are saved (ARCH and BUILD_PLAN in sync commit b88ad43; the last BUILD_PLAN tidy and VALIDATION_PLAN DEV-57 in sync commit c09638b), but it never returned its report and may have left findings open. Its last tool calls were: appending DEV-57 and re-checking the hash.

HARD RULES:
- NEVER edit ${PINE} and NEVER edit ${REPO}/indicators/dol_engine.pine. READ the .pine to check dependencies (cite line numbers). Problems that only the .pine can fix (stale comments, tooltips) are assigned to a named build step card with exact text.
- ${VP}: its first 482 lines are FROZEN (sha256 of \`head -n 482\` must stay 95f9b2dae7d58277199ae9505d7bfd342f89f5418bb3aeb363fe23cd2b3a47f3). Change it only in its Deviations appendix. DEV-57 was appended by the interrupted pass and no Phase 6 run has been made, so DEV-57 may be amended in place by this pass (say so in its text); anything else is a new appended DEV entry with old/new quotes, reason, UTC time and "results seen". Check the hash after every edit.
- No fabricated numbers. Every displayed number stays typed (K1-K4/R) and "%" only via the single formatter. The honesty rules of the architecture apply to everything kept.
- Other agents may be editing knowledge-base files at the same time: re-read a file immediately before each edit, use small targeted edits (never rewrite a shared file from a stale copy), and stage ONLY your own files with explicit pathspecs.
- GIT: commit with an explicit pathspec; the message ends with exactly these two trailer lines:
  Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
  Claude-Session: https://claude.ai/code/session_01LHSxJrY7ayMCWKn7R95Bj9
  Then: git push -u origin claude/determined-lovelace-erktyz (retry up to 4 times with backoff; if .git/index.lock exists, wait and retry; if the push is rejected, git fetch origin claude/determined-lovelace-erktyz && git merge --no-edit FETCH_HEAD, then push). Never force-push, never rebase.`

const PLAN_OUT = { type: 'object', properties: {
  summary: { type: 'string' },
  newSteps: { type: 'array', items: { type: 'string' } },
  closure: { type: 'array', items: { type: 'object', properties: {
    id: { type: 'string' }, lens: { type: 'string' }, status: { type: 'string', enum: ['fixed_before', 'fixed_now', 'not_real', 'assigned_to_step'] }, where: { type: 'string' } },
    required: ['id', 'lens', 'status', 'where'] } },
  docsChanged: { type: 'array', items: { type: 'string' } },
  commit: { type: 'string' },
  hashOk: { type: 'boolean' },
  openQuestions: { type: 'array', items: { type: 'string' } } },
  required: ['summary', 'newSteps', 'closure', 'docsChanged', 'commit', 'hashOk', 'openQuestions'] }

const VER_OUT = { type: 'object', properties: {
  verdict: { type: 'string', enum: ['pass', 'pass_with_issues', 'fail'] },
  findings: { type: 'array', items: { type: 'object', properties: {
    id: { type: 'string' }, severity: { type: 'string', enum: ['blocking', 'minor'] }, where: { type: 'string' }, problem: { type: 'string' }, fix: { type: 'string' } },
    required: ['id', 'severity', 'where', 'problem', 'fix'] } } },
  required: ['verdict', 'findings'] }

phase('Finish')
const fin = await agent(`${CONTEXT}

ROLE: ARCHITECT FIXER, finishing the interrupted round-1 fix pass.
1. Read ${R1}: every finding of both verifiers (dol-dependencies B1-B5, M1-M7; completeness B1-B6, M1-M11).
2. Read what the interrupted pass changed: git show 4f8e898..HEAD -- ${ARCH.replace(REPO + '/', '')} ${PLAN.replace(REPO + '/', '')} ${VP.replace(REPO + '/', '')} (ignore other files), and DEV-57 at the end of ${VP}.
3. For EACH finding, decide its status from the documents and the .pine (read-only), with evidence:
   - fixed_before: the interrupted pass already fixed it (cite the doc and section/line);
   - fixed_now: it was still open (or half-fixed, or inconsistent across ARCH / BUILD_PLAN / DEV-57) and you fix it now;
   - assigned_to_step: only the .pine can fix it (comments, tooltips, lint findings); make sure a named card (S12, S16, S17, S18, S19 or S20) carries it with the exact text or rule, and that the card's lint step can pass after it;
   - not_real: it is wrong (say why, with line refs).
   Pay particular attention to: class 9 vs class 10 (sweepAlert), the M20 length-condition source after S20 removes the parity plots, the data-quality subsystem list (R-106 item 12) used identically by class 14, the alert suffix, the chip and SUT-R's dqCode, R-94's disclosure carriers, L-WORDS at S16 and L-TAG at S17 (each blocking lint must be passable: list every current finding and the card that removes or fixes it), the N0 warming text after M23's removal, EM_H's role, the open architect questions (leadSide on target-agreeing bars; the events subsystem under an empty event list).
4. Keep the three documents consistent with each other: ARCH §20.2 R-106 (items), BUILD_PLAN §1 + cards S12, S16-S20 + the dead-code register, VALIDATION_PLAN DEV-56/DEV-57. Check plot / alertcondition / request / drawing budgets agree everywhere.
5. Re-verify the frozen hash. Commit only the files you changed ("APEX: R-106 re-plan — round-1 verifier fixes completed") and push.
Return: summary, the FINAL newSteps (ordered, starting with S12, one line each like the architect's), the closure table (one row per round-1 finding, lens = "dol-dependencies" or "completeness"), docsChanged, commit sha (or "none" if nothing changed), hashOk, and openQuestions (only real questions for the user, in plain words; prefer deciding yourself with stated reasons).`, { label: 'finish:R-106', phase: 'Finish', schema: PLAN_OUT })

if (!fin) { log('Finisher failed; stopping'); return { error: 'finisher failed' } }
log(`finisher commit ${fin.commit}; open after closure: ${fin.closure.filter(c => c.status === 'fixed_now').length} fixed now, ${fin.closure.filter(c => c.status === 'assigned_to_step').length} assigned`)

phase('Verify')
const LENSES = [
  { key: 'documents', text: `LENS: DOCUMENTS AND VALIDATION COHERENCE.
- Independently re-check EVERY round-1 finding in ${R1}: is it really resolved in the documents now (do not trust the finisher's table; it is given below only so you can challenge it)? An unresolved round-1 blocking finding is BLOCKING.
- Cross-document consistency of the R-106 plan: ARCH §20.2 R-106 (every item), the ARCH sections it marks REMOVED or changed (§11-§14 especially the alert table and message templates, §9 cone/path tooltips, §6.3 data quality), BUILD_PLAN §1 + S12, S16-S20 + dead-code register, VALIDATION_PLAN DEV-56 + DEV-57 (+ any later DEV), SPEC_RECONCILIATION's R-106 row. Same numbers, same names, same class list (8-15), same subsystem list, same plot count (14 plots / 22 plot counts / 8 alertconditions unless the docs justify otherwise), same probe fields.
- The validation plan leaves the release making no claim about markers; no Phase 6 test still needs a removed plot, module or interface; the frozen hash holds (check it yourself).
- The defaults match the user's decision exactly (only the DOL target by default; extras OFF but available; Classic DOL look 1-click; bias table OFF).` },
  { key: 'buildability', text: `LENS: BUILDABILITY AGAINST THE REAL CODE (you are the next builder).
- Read the S12 card, then the S16 card, then S17-S20, and for each plan how you would implement it in ${PINE} (read-only): every variable, function, plot, input or export a card names must exist in the .pine or be created by an earlier kept step; nothing may read a removed module (M22 costs/stop, M23 state/scenario, M19 marker tags, Trial/ledger pieces) after the step that removes it; the dead-code register's line refs must match the real .pine.
- Every acceptance check must be runnable: name the tool (apex/APEX_TESTS/phase5/step_gate.sh, lint_apex.sh --step N, gate_steps.conf, behavioural/S<k>.sh, the refs ref_s12_calib.py etc., t5 tools) and confirm it exists or that the card says which step builds it. Run \`bash ${APEX}/APEX_TESTS/phase5/lint_apex.sh --help\` or read it to see which lint rules switch on at which step, then run the lints that will be blocking at S12, S16 and S17 on a COPY of the .pine in your own scratch directory (never the original) and check that every current finding is removed or fixed by a named card before that step's gate.
- Budgets: plot counts, request.* calls, drawings, transient parity plots (≤ 42) at each step are feasible.
- S12 must be safe to start right now: its card is complete, self-contained and consistent with R-106 (no marker or trade-risk work, no reference to S13-S15 interfaces).` },
]
const verdicts = await parallel(LENSES.map(L => () => agent(`${CONTEXT}

ROLE: INDEPENDENT VERIFIER, round 2 of the R-106 re-plan. You did not write it. Do NOT edit any repository file (scratch copies outside the repo are fine); report findings only.
Finisher result (JSON): ${JSON.stringify(fin).slice(0, 9000)}
${L.text}
Be adversarial: try to find what is wrong, missing or inconsistent, but report only real problems (a finding needs a location and evidence). Each finding: id, severity (blocking = the build or validation would be wrong, incomplete or fail; minor = wording/clarity), exact location, the problem, and the concrete fix.
Return the structured verdict.`, { label: `verify2:${L.key}`, phase: 'Verify', schema: VER_OUT })))

const findings = verdicts.filter(Boolean).flatMap((v, i) => v.findings.map(f => ({ ...f, lens: LENSES[i].key })))
const missing = verdicts.map((v, i) => v ? null : LENSES[i].key).filter(Boolean)
if (missing.length) log(`Verifier(s) returned nothing: ${missing.join(', ')}`)
log(`round 2: ${findings.length} findings (${findings.filter(f => f.severity === 'blocking').length} blocking)`)

phase('Fix')
let fix = null
if (findings.length) {
  fix = await agent(`${CONTEXT}

ROLE: ARCHITECT FIXER for round 2. Two independent verifiers reviewed the R-106 plan after the round-1 fixes (finisher commit ${fin.commit}).
Finisher result (JSON): ${JSON.stringify(fin).slice(0, 6000)}
Round-2 findings (JSON): ${JSON.stringify(findings).slice(0, 16000)}
For EACH finding: check it against the documents and the .pine (read-only). If it is real, fix it in the right document (ARCH R-106 / BUILD_PLAN / DEV-57 amended in place or a new appended DEV entry; never touch the frozen prefix). If only the .pine can fix it, put it on the named build step card with exact text. If it is not real, say why with evidence. Re-verify the frozen hash. Commit ("APEX: R-106 re-plan — round-2 verifier fixes") and push.
Return the same structure as the finisher: the FINAL newSteps, a closure table for the ROUND-2 findings (lens = "documents" or "buildability"), docsChanged, commit, hashOk, openQuestions.`, { label: 'fix2:R-106', phase: 'Fix', schema: PLAN_OUT })
}
const final = fix || fin
return {
  newSteps: final.newSteps, commitFinish: fin.commit, commitFix2: fix ? fix.commit : null, hashOk: final.hashOk,
  summary: final.summary.slice(0, 3000), openQuestions: [...fin.openQuestions, ...(fix ? fix.openQuestions : [])],
  round1Closure: fin.closure, round2Closure: fix ? fix.closure : [],
  verifierVerdicts: verdicts.map((v, i) => ({ lens: LENSES[i].key, verdict: v ? v.verdict : 'none' })),
  findings: findings.map(f => ({ id: f.id, lens: f.lens, severity: f.severity, problem: f.problem.slice(0, 300) })),
}
