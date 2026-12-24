export const meta = {
  name: 'apex-p6-prep',
  description: 'Phase 6 prep in parallel with the build: readiness map of the DOL-only validation, then build+verify the missing Phase 6 tooling that does not depend on Phase 3c',
  phases: [
    { title: 'Readiness', detail: 'map VP test families (DOL-only scope) to tools; list gaps with file ownership' },
    { title: 'Build', detail: 'one builder per independent gap, disjoint files' },
    { title: 'Verify', detail: 'one verifier+fixer per builder' },
  ],
}

const SP = '/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad'
const COMMON = `
Repo: /home/user/m, branch claude/determined-lovelace-erktyz. Python: ${SP}/apexvenv/bin/python -I (create nothing outside the repo except scratch under ${SP}).
HARD LIMITS (other agents are working in this same checkout right now):
- You may write ONLY under apex/APEX_TESTS/phase6/ref/**, apex/APEX_TESTS/phase6/runner/** (new), apex/APEX_TESTS/phase6/stress/**, and apex/APEX_TESTS/phase6/P6_READINESS.md. Never touch apex/APEX_ULTIMATE.pine, apex/APEX_TESTS/phase5/**, apex/APEX_ARCHITECTURE.md, apex/APEX_KNOWLEDGE_BASE/** (including VALIDATION_PLAN.md, BUILD_PLAN.md, SPEC_RECONCILIATION.md), apex/APEX_TESTS/phase6/DATA_TOUCH.md, indicators/dol_engine.pine, dev-notes/**.
- VALIDATION_PLAN (apex/APEX_KNOWLEDGE_BASE/33_VALIDATION/VALIDATION_PLAN.md) is frozen and read-only: \`head -n 482 <it> | sha256sum\` must stay 95f9b2dae7d58277199ae9505d7bfd342f89f5418bb3aeb363fe23cd2b3a47f3. Never weaken any check, threshold or test to make something pass.
- SUT-R (apex/APEX_TESTS/phase6/ref/) must stay independent of the Pine code: derive behaviour from ARCH/MATH/DOL spec/VP, never by reading APEX_ULTIMATE.pine logic.
- Commit ONLY your own files with a pathspec: git add <files> && git commit -m "<msg>" -- <files>. Message ends with two lines:
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01LHSxJrY7ayMCWKn7R95Bj9
Then git push -u origin claude/determined-lovelace-erktyz (on rejection: git fetch origin claude/determined-lovelace-erktyz && git merge --no-edit FETCH_HEAD, then push; on index.lock, wait 5s and retry). No model names in commits.
- Be token-efficient: read only the sections you need (grep/sed -n ranges), no full-file dumps of large docs, terse notes.`

const GAPS = {
  type: 'object',
  properties: {
    summary: { type: 'string' },
    gaps: { type: 'array', items: { type: 'object', properties: {
      id: { type: 'string' }, title: { type: 'string' },
      vp_refs: { type: 'string', description: 'VP sections/test ids this serves' },
      task: { type: 'string', description: 'precise build instructions incl. inputs, outputs, acceptance check' },
      files: { type: 'array', items: { type: 'string' }, description: 'exact files this gap may create/edit; disjoint from every other gap' },
      depends_on_phase3c: { type: 'boolean', description: 'true if it needs rulings/DEV entries not yet written (V-1..V-15, EP-*, CR-*, R-107+, S16-S20 card changes)' },
      size: { type: 'string', enum: ['S', 'M', 'L'] },
    }, required: ['id', 'title', 'vp_refs', 'task', 'files', 'depends_on_phase3c', 'size'] } },
  },
  required: ['summary', 'gaps'],
}
const RESULT = { type: 'object', properties: {
  status: { type: 'string', enum: ['done', 'partial', 'blocked'] },
  commit: { type: 'string' }, files: { type: 'array', items: { type: 'string' } },
  checks_run: { type: 'string' }, open_items: { type: 'string' } },
  required: ['status', 'commit', 'files', 'checks_run', 'open_items'] }
const VERDICT = { type: 'object', properties: {
  verdict: { type: 'string', enum: ['pass', 'pass_with_fixes', 'fail'] },
  fixes_commit: { type: 'string' }, findings: { type: 'string' }, open_items: { type: 'string' } },
  required: ['verdict', 'fixes_commit', 'findings', 'open_items'] }

phase('Readiness')
const ready = await agent(`ROLE: Phase 6 READINESS MAPPER for the APEX indicator. ${COMMON}
CONTEXT: The build (Phase 5) is at step S12; steps left S12, S16-S20. Under ARCH §20.2 R-106 (user decision 2026-12-16) the indicator is DOL-only: BUY/SELL signals removed, S13/S14/S15 removed (M22 risk, M23/M24 signals out of scope), chart default "DOL only", bias table off. VP DEV-56/57/58 record the scope change and alert scope rules. A separate Phase 3c workflow is now writing ARCH R-107+ and VP DEV-59+ (V-1..V-15 Phase 6 deviations, CR-1..3/5, EP-11, EP-16) — anything depending on those is "depends_on_phase3c".
TASK: Map every Phase 6 test family in VALIDATION_PLAN (frozen part + DEV entries up to the last one present) under the DOL-only scope to the tooling that exists: apex/APEX_TESTS/phase6/{ref (SUT-R + notes/followups.md), tools, vp0, stress, data, pine, python, ref/README.md}, apex/validation/**, apex/APEX_TESTS/phase5 tools (read-only). For each family: applies / NOT APPLICABLE under R-106 (cite DEV), tool exists+works (run cheap smoke checks: unit tests of SUT-R, one tiny run), or gap. Also note open SUT-R followups still relevant to DOL-only scope (e.g. stale stress BTC scenarios run before fix H-9, SUT-R integration dataset runs, stress C1 + invariants, R-72 group B leftovers that still matter, SUT-R alignment with the final S12 card: W_cal input, reachUp/reachDn = pDisp while k4On && k4G, ledger removal).
Write apex/APEX_TESTS/phase6/P6_READINESS.md (concise table + gap list) and commit+push it.
Return gaps: at most 8, each independently buildable with DISJOINT file sets (no two gaps edit the same file), excluding anything that needs the finished S16-S20 Pine (that runs in Phase 6 itself). Mark depends_on_phase3c honestly. Prefer the gaps that shorten Phase 6 wall time most (a single orchestrating runner that executes the whole DOL-only VP suite against a given .pine snapshot + datasets and emits one pass/fail report is a strong candidate if missing; dry-run target = apex/APEX_TESTS/phase5/snapshots/S11.pine).`,
  { label: 'p6:readiness', phase: 'Readiness', schema: GAPS })

const todo = (ready && ready.gaps || []).filter(g => !g.depends_on_phase3c)
const deferred = (ready && ready.gaps || []).filter(g => g.depends_on_phase3c)
log(`readiness: ${todo.length} gaps to build now, ${deferred.length} deferred until Phase 3c lands: ${deferred.map(g => g.id).join(', ') || 'none'}`)

const built = await pipeline(todo,
  (g) => agent(`ROLE: Phase 6 TOOL BUILDER, gap ${g.id}: ${g.title}. ${COMMON}
Serves: ${g.vp_refs}.
YOU MAY EDIT ONLY THESE FILES: ${g.files.join(', ')} (other builders own other files in parallel).
TASK: ${g.task}
Do it fully: implement, add/extend unit tests, run them plus a small real-data smoke run, record any honest limitation in the gap's README/notes file within your file set, commit+push with a pathspec. If something cannot be done without Phase 3c rulings or the finished Pine, implement everything else and list the rest in open_items.`,
    { label: `p6:build:${g.id}`, phase: 'Build', schema: RESULT }),
  (r, g) => r && agent(`ROLE: Phase 6 TOOL VERIFIER for gap ${g.id}: ${g.title}. ${COMMON}
YOU MAY EDIT ONLY: ${g.files.join(', ')}.
The builder reported: ${JSON.stringify(r).slice(0, 3000)}
Spec of the gap: ${g.task}
Independently verify against VALIDATION_PLAN (${g.vp_refs}) and the ARCH/MATH/DOL sources: rerun the tests and smoke run yourself, hand-check at least 5 concrete cases/numbers, look for weakened checks, wrong thresholds, silent caps, independence breaches (SUT-R reading Pine logic), and crashes on edge inputs. Fix real defects in place (minimal), rerun, commit+push with a pathspec. Do not gold-plate minor style.`,
    { label: `p6:verify:${g.id}`, phase: 'Verify', schema: VERDICT }).then(v => ({ gap: g.id, build: r, verify: v }))
)

return { readiness: ready && ready.summary, deferred: deferred.map(g => ({ id: g.id, title: g.title, files: g.files, task: g.task })), results: built.filter(Boolean) }
