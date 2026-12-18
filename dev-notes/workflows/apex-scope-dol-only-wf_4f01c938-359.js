export const meta = {
  name: 'apex-scope-dol-only',
  description: 'APEX: re-plan the remaining build (S12-S20) and the validation plan after the user removed BUY/SELL markers (DOL only); two independent verifiers; one fixer',
  phases: [
    { title: 'Rule', detail: 'architect ruling R-106 + BUILD_PLAN S12-S20 rewrite + DEV entry + spec reconciliation' },
    { title: 'Verify', detail: 'two independent verifiers with different lenses' },
    { title: 'Fix', detail: 'apply confirmed findings, commit, push' },
  ],
}

const REPO = '/home/user/m'
const APEX = `${REPO}/apex`
const ARCH = `${APEX}/APEX_ARCHITECTURE.md`
const PLAN = `${APEX}/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/BUILD_PLAN.md`
const VP = `${APEX}/APEX_KNOWLEDGE_BASE/33_VALIDATION/VALIDATION_PLAN.md`
const RECON = `${APEX}/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md`
const PINE = `${APEX}/APEX_ULTIMATE.pine`
const DATE = (args && args.date) || '2026-12-16'

const CONTEXT = `PROJECT: APEX ∞ (repo ${REPO}, branch claude/determined-lovelace-erktyz). One Pine v6 indicator, ${PINE}, is being built step by step from ${PLAN} (steps S0-S20). Steps S0-S11 are built (S11 = M20 forecast cone, committed 0aa2517; its independent review may still be running and is the ONLY writer of the .pine). Governing spec: ${REPO}/dev-notes/brief/APEX_INFINITY_SPEC.md (extends APEX_ULTIMATE_SPEC.md). Control document: ${RECON}. Project memory: ${REPO}/dev-notes/HANDOFF.md.

NEW USER DECISION (${DATE} ~21:50 UTC; it SUPERSEDES user decision 1 of 2026-12-01 "BUY/SELL markers are rare + qualified", recorded in ARCH line ~9 and HANDOFF):
- User, verbatim: "u dont neeed to show buy sell only the DOL needed to show".
- AskUserQuestion answers: (a) BUY/SELL: "Remove completely" — the markers, their stop/reward-to-risk maths and their track record all go. (b) Chart default: "DOL only" — just the DOL target is shown by default; extras (forecast cone / expected path, sessions, structure, liquidity map, imbalances, ...) stay available in settings but are OFF by default.
- Still in force: user decision 2 (bias table OFF by default, with a 1-click "Classic DOL look" preset restoring the old look). User decision 3 (marker colours green/red default, blue/red option) has no markers left to colour; if you reuse that palette for the DOL's up/down direction, label it an ARCHITECT choice, not a user decision.

HARD RULES:
- NEVER edit ${PINE} (the build's single writer may be running) and NEVER edit ${REPO}/indicators/dol_engine.pine. You may READ the .pine to find dependencies (cite line numbers).
- ${VP}: its first 482 lines are FROZEN (sha256 of \`head -n 482\` must stay 95f9b2dae7d58277199ae9505d7bfd342f89f5418bb3aeb363fe23cd2b3a47f3, see ${APEX}/APEX_TESTS/phase6/prereg.sha256). Change it ONLY by appending a dated DEV entry in its Deviations appendix that quotes old and new text, gives reason and UTC time, and says whether results had been seen (no Phase 6 run has been made). Check the hash after editing.
- No fabricated numbers. Every remaining displayed number stays typed (K1-K4/R) and "%" only via the single formatter. Honesty rules of the architecture still apply to everything kept.
- Other agents may be editing ${RECON} and knowledge-base files at the same time: re-read a file immediately before each edit, use small targeted edits (never rewrite a whole shared file from a stale copy), and stage ONLY your own files with explicit pathspecs.
- GIT: commit with an explicit pathspec; the message ends with exactly these two trailer lines:
  Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
  Claude-Session: https://claude.ai/code/session_01LHSxJrY7ayMCWKn7R95Bj9
  Then: git push -u origin claude/determined-lovelace-erktyz (retry up to 4 times with backoff; if .git/index.lock exists, wait and retry). Never force-push.`

const RULE_OUT = { type: 'object', properties: {
  ruling: { type: 'string' },
  newSteps: { type: 'array', items: { type: 'string' } },
  removedSteps: { type: 'array', items: { type: 'string' } },
  rehomed: { type: 'array', items: { type: 'object', properties: { item: { type: 'string' }, from: { type: 'string' }, to: { type: 'string' } }, required: ['item', 'from', 'to'] } },
  dropped: { type: 'array', items: { type: 'string' } },
  deadCode: { type: 'array', items: { type: 'object', properties: { what: { type: 'string' }, where: { type: 'string' }, removeAt: { type: 'string' } }, required: ['what', 'where', 'removeAt'] } },
  dev: { type: 'string' },
  docsChanged: { type: 'array', items: { type: 'string' } },
  commit: { type: 'string' },
  openQuestions: { type: 'array', items: { type: 'string' } } },
  required: ['ruling', 'newSteps', 'removedSteps', 'rehomed', 'dropped', 'deadCode', 'dev', 'docsChanged', 'commit', 'openQuestions'] }

const VER_OUT = { type: 'object', properties: {
  verdict: { type: 'string', enum: ['pass', 'pass_with_issues', 'fail'] },
  findings: { type: 'array', items: { type: 'object', properties: {
    id: { type: 'string' }, severity: { type: 'string', enum: ['blocking', 'minor'] }, where: { type: 'string' }, problem: { type: 'string' }, fix: { type: 'string' } },
    required: ['id', 'severity', 'where', 'problem', 'fix'] } } },
  required: ['verdict', 'findings'] }

phase('Rule')
const rule = await agent(`${CONTEXT}

ROLE: LEAD ARCHITECT. Re-plan the rest of the build and the validation plan for the new user decision. Work from the documents, not memory.

1. INVENTORY (read-only first). Read ${PLAN} cards S12-S20 in full, ${ARCH} (user decisions at the top; §11 M22 risk; §12 M23 signals, ledgers, placebo, verdict; §13 visuals and defaults; §14 alerts; §16 budgets; §20 errata and rulings up to R-105), the STEP_LOG FOLLOW-UPs (${APEX}/APEX_TESTS/phase5/STEP_LOG.md), ${VP} (all acceptance items and DEV entries that touch markers, ledgers, placebo, verdict, O7, trade risk, CRR, marker alerts), and ${RECON}. Grep ${PINE} (read-only) for code already built that exists only to feed markers or trade risk (e.g. Q-checks, directional consensus, cost/stop pieces, marker-only exports or inputs) and for anything a DOL feature reads from M22/M23/M19.
2. DECIDE, with reasons, for every module and every open obligation:
   - REMOVED: BUY/SELL markers and everything that exists only for them — M23 (signal state machine, scenario-for-markers, reason codes, marker pools, ledgers, mirror, placebo, three-way verdict, marker text), M19 setup tags if marker-only, M22 risk assessment (structural stop, CRR, tradeState, costs) unless a DOL feature genuinely needs a piece (then keep only that piece and say why), marker alert classes, marker colours/styling.
   - KEPT: everything the DOL needs (ranking M17, calibration of the DOL's own probabilities if S12 is about that — check S12's card line by line and strip any marker-only parts), the DOL target lifecycle display if it is DOL-related (target reached / invalidated / expired / replaced), DOL alerts (new target, target reached, swept/invalidated, data/BLOCKED, events) with the formation-date rule R-69, the clean view, Classic DOL look, Detailed layers, debug, the random-level baseline, invariants, hardening (S20) including R-96/R-97 and the R-102…R-105 obligations.
   - DEFAULTS (user decision b): by default the chart shows ONLY the DOL target (define exactly what that is from the architecture's DOL display: line/zone + label contents, typed numbers). The forecast cone and expected path (built in S11), sessions, structure, liquidity map, imbalances, table, etc. default OFF but remain in settings. The Classic DOL look preset stays 1-click. Re-specify any built default that contradicts this (say which step changes it). S11's path colour was "grey until S17's scenario colour": re-specify without marker scenarios.
3. WRITE:
   a. ${ARCH}: a new ruling R-106 in §20.2 (dated ${DATE}) stating the decision, the removed/kept lists, re-homed obligations, the new defaults, and the updated plot / request / drawing budgets if they change; mark the 2026-12-01 decision 1 at the top as superseded (keep its text, add the supersession note); add "see R-106" to the sections that describe removed features (do not delete large sections; mark them REMOVED by R-106 so history stays auditable).
   b. ${PLAN}: keep step IDs (other documents cite them). Mark each removed step "REMOVED by R-106 (user decision ${DATE})" with a one-line reason; rewrite kept/changed cards S12-S20 so each is buildable on its own (Read, scope, interfaces, acceptance, split, rollback), and RE-HOME every obligation that sat on a removed step and still matters: S14's milestone role (milestone gate, T5 on the target plots per R-67/R-68/R-94, the R-102…R-105 planted-control re-runs on the whole NQ_1h/ES_5m files, user compile checkpoint 2), S15's removal of v2 Trial/f_openTrial/f_step/f_book, any M01Out/M14 exports S14 was to add that a kept feature needs, and the removal of already-built marker-only code (dead code costs budget and compile risk). Name the new milestone step. Keep S20 as the final hardening + release-candidate milestone.
   c. ${VP}: one appended DEV entry (next free DEV number) that quotes every frozen item it changes, and states: the marker/ledger/placebo/verdict/O7/trade-risk/marker-alert tests are OUT OF SCOPE by user decision (not "not applicable → pass"; the release makes no claim about markers), which acceptance criteria are restated and how, and any P6 test that moves to other plots. Results seen: none. Verify the frozen hash after the edit.
   d. ${RECON}: one new row for the user-directed deviation from the governing spec's signal/marker requirements (cite the spec lines), status, and where it is handled.
   e. Any other spec under ${APEX}/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/ that lists marker features as deliverables (e.g. FEATURE_REGISTRY, DOL spec, DOL_V2_MIGRATION): add a short "REMOVED by R-106" note where they do; do not rewrite them.
4. Commit only the files you changed ("APEX: R-106 user scope decision — DOL only, BUY/SELL removed; re-plan S12-S20") and push.
Return: the ruling summary, the new ordered list of steps STILL TO BUILD starting with S12 (newSteps, e.g. ["S12","S14","S16",...]), removedSteps, rehomed obligations, dropped obligations (with reason), deadCode (already-built marker-only code with line refs and the step that removes it), the DEV entry id + summary, docsChanged, commit sha, and openQuestions (only real design questions for the user, in plain words; prefer deciding yourself with stated reasons).`, { label: 'architect:R-106', phase: 'Rule', schema: RULE_OUT })

if (!rule) { log('Architect failed; stopping'); return { error: 'architect failed' } }
log(`R-106 committed ${rule.commit}; new steps ${rule.newSteps.join(', ')}; removed ${rule.removedSteps.join(', ')}`)

phase('Verify')
const LENSES = [
  { key: 'completeness', text: `LENS: COMPLETENESS AND BUILDABILITY OF THE PLAN.
- Enumerate EVERY obligation that sat on the old S12-S20 cards (git show ${rule.commit}^:${PLAN.replace(REPO + '/', '')}), on ARCH §20 rulings that name those steps (R-1…R-105), on STEP_LOG FOLLOW-UPs and review residuals naming S12-S20, and on VALIDATION_PLAN DEV entries naming them. For each, check the new plan either keeps it on a named step, or drops it with a valid reason tied to R-106. Anything silently lost is BLOCKING.
- Each kept/changed card must be buildable on its own: no reference to a removed module's interface (stopUp, crr*, tradeState*, sgState, markEvt, scen, ledMark, verdictTxt, markerTip, ...), no acceptance check that needs markers, consistent plot/request/drawing budgets, a named milestone step carrying the milestone gate + R-102…R-105 control re-runs + user compile checkpoint 2, and S20 still carrying R-96/R-97 and hardening.
- The new defaults match the user decision exactly: only the DOL target visible by default; extras OFF but available; Classic DOL look 1-click; bias table OFF.` },
  { key: 'dol-dependencies', text: `LENS: HIDDEN DEPENDENCIES AND VALIDATION COHERENCE.
- Read ${PINE} (read-only) and the architecture: does any KEPT feature (M17 ranking and Draw Score, M20 cone/path colour, M21 calibration, DOL label contents, DOL alerts, debug/invariants, random-level baseline) read anything from a REMOVED module (M22 costs/stop, M23 scenario/state, M19 tags)? Every such dependency must be resolved in the new plan (kept piece, replacement, or removal) — unresolved is BLOCKING.
- Check the deadCode list against the actual .pine: missing marker-only code, or code wrongly marked dead that a kept feature uses.
- ${VP}: the new DEV entry quotes the frozen text it changes, gives reason/time/results-seen, and leaves the release making no claim about markers; no Phase 6 acceptance item still requires a removed plot or module; verify the frozen hash yourself (head -n 482 | sha256sum must be 95f9b2da…a47f3).
- ${RECON} row and the ARCH supersession note are present and accurate; the honesty rules (typed numbers, single % formatter, no edge/accuracy wording) still hold for everything kept.` },
]
const verdicts = await parallel(LENSES.map(L => () => agent(`${CONTEXT}

ROLE: INDEPENDENT VERIFIER of the R-106 re-plan. You did not write it. Do NOT edit any file; report findings only.
Architect result (JSON): ${JSON.stringify(rule).slice(0, 9000)}
The changes are in commit ${rule.commit} (git show ${rule.commit}).
${L.text}
Be adversarial: try to find what is wrong, missing or inconsistent. Each finding: id, severity (blocking = the build or validation would be wrong, incomplete or would fail; minor = wording/clarity), exact location, the problem, and the concrete fix.
Return the structured verdict.`, { label: `verify:${L.key}`, phase: 'Verify', schema: VER_OUT })))

const findings = verdicts.filter(Boolean).flatMap((v, i) => v.findings.map(f => ({ ...f, lens: LENSES[i] ? LENSES[i].key : String(i) })))
const missing = verdicts.map((v, i) => v ? null : LENSES[i].key).filter(Boolean)
if (missing.length) log(`Verifier(s) returned nothing: ${missing.join(', ')} (treated as unverified)`)
log(`${findings.length} findings (${findings.filter(f => f.severity === 'blocking').length} blocking)`)

phase('Fix')
let fix = null
if (findings.length) {
  fix = await agent(`${CONTEXT}

ROLE: ARCHITECT FIXER for R-106. Two independent verifiers reviewed the re-plan (commit ${rule.commit}).
Architect result (JSON): ${JSON.stringify(rule).slice(0, 6000)}
Findings (JSON): ${JSON.stringify(findings).slice(0, 14000)}
For EACH finding: check it against the documents and the .pine (read-only). If it is real, fix it in the right document (ARCH R-106 / BUILD_PLAN / a NEW appended DEV entry or an amendment note appended after the R-106 DEV entry — never touch the frozen prefix / RECON / spec notes). If it is not real, say why. Re-verify the frozen hash. Commit ("APEX: R-106 re-plan — verifier fixes") and push.
Return the same structure as the architect (with the FINAL newSteps list, updated rehomed/dropped/deadCode, commit = your commit sha) and put, in openQuestions, any remaining real question for the user.`, { label: 'fix:R-106', phase: 'Fix', schema: RULE_OUT })
}
const final = fix || rule
return {
  newSteps: final.newSteps, removedSteps: final.removedSteps, commitRule: rule.commit, commitFix: fix ? fix.commit : null,
  ruling: final.ruling.slice(0, 3000), dev: final.dev.slice(0, 1500), rehomed: final.rehomed, dropped: final.dropped, deadCode: final.deadCode,
  openQuestions: final.openQuestions, verifierVerdicts: verdicts.map((v, i) => ({ lens: LENSES[i].key, verdict: v ? v.verdict : 'none' })),
  findings: findings.map(f => ({ id: f.id, lens: f.lens, severity: f.severity, problem: f.problem.slice(0, 300) })),
}