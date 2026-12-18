export const meta = {
  name: 'apex-s16-prebuild',
  description: 'Pre-build the independent S16 (DOL alerts) reference + tests ahead of the build writer, then verify+fix it',
  phases: [
    { title: 'Build', detail: 'ref_s16_alerts.py + .md + tests from the S16 card and rulings' },
    { title: 'Verify', detail: 'independent check against the card, ARCH rulings and VP DEV entries; fix in place' },
  ],
}
const SP = '/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad'
const COMMON = `
Repo: /home/user/m, branch claude/determined-lovelace-erktyz. Python: ${SP}/apexvenv/bin/python -I.
CONTEXT: APEX_ULTIMATE.pine (Pine v6, DOL-only under ARCH §20.2 R-106) is built step by step from apex/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/BUILD_PLAN.md. The build workflow is now on S12; S16 (card at BUILD_PLAN "### S16 · M24 DOL alerts", about lines 608-724) comes next. You pre-build the step's independent Python reference so the S16 writer can use it for parity, exactly like the existing refs in apex/APEX_TESTS/phase5/ref/ (study ref_s12_calib.py/.md, ref_s11_cone.py/.md, refcommon.py, tests/ and README.md for conventions: CLI, usage card, real-data runs, PineTS twin fixture style if used).
Sources for S16: the S16 card; ARCH (apex/APEX_ARCHITECTURE.md) R-106 items (alert classes 8-15, item 12 data-quality subsystems, DOL side plot), R-111 (non-standard chart: classes 8-12 and 15 off, 13/14 stay), R-116 (L-WORDS from S16), the 2026-12-17 user decision (class 8 "New DOL target" defaults OFF; class 9 "DOL target reached" ON), and the alert sections of ARCH; VALIDATION_PLAN DEV-56/57/58 (scope rules R1: no repeat within 10 engine bars; R2: no class on 4 of 5 bars; class 8 keyed by (side, key)) and DEV-59..DEV-71 (DEV-71 = class 8 OFF). Derive behaviour from these documents; do NOT copy logic from apex/APEX_ULTIMATE.pine (independence).
HARD LIMITS: write ONLY these new files: apex/APEX_TESTS/phase5/ref/ref_s16_alerts.py, apex/APEX_TESTS/phase5/ref/ref_s16_alerts.md, apex/APEX_TESTS/phase5/ref/tests/test_ref_s16_alerts.py, and scratch under ${SP}. Do not edit refcommon.py, README.md, any other phase5 file, the .pine, ARCH, BUILD_PLAN, VP (frozen; head -n 482 hash 95f9b2dae7d58277199ae9505d7bfd342f89f5418bb3aeb363fe23cd2b3a47f3) or dev-notes. If the card is ambiguous, implement the most literal reading, and list the ambiguity in the .md under "Open questions for the S16 writer" with the exact card/ARCH lines.
Commit only your files with a pathspec: git add <files> && git commit -m "<msg>" -- <files>, message ending with
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01LHSxJrY7ayMCWKn7R95Bj9
then git push -u origin claude/determined-lovelace-erktyz (on rejection: git fetch origin claude/determined-lovelace-erktyz && git merge --no-edit FETCH_HEAD, push; on index.lock wait 5s, retry). No model names in commits. Be token-efficient: read sections by line range, no whole-file dumps of big docs.`
const RESULT = { type: 'object', properties: { status: { type: 'string', enum: ['done', 'partial', 'blocked'] }, commit: { type: 'string' }, checks_run: { type: 'string' }, open_questions: { type: 'string' } }, required: ['status', 'commit', 'checks_run', 'open_questions'] }
const VERDICT = { type: 'object', properties: { verdict: { type: 'string', enum: ['pass', 'pass_with_fixes', 'fail'] }, fixes_commit: { type: 'string' }, findings: { type: 'string' }, open_questions: { type: 'string' } }, required: ['verdict', 'fixes_commit', 'findings', 'open_questions'] }

phase('Build')
const b = await agent(`ROLE: S16 REFERENCE BUILDER. ${COMMON}
TASK: Write ref_s16_alerts.py: a pure-Python reference that, given per-bar engine inputs (DOL target state: side, key, level, formation/reach events, data-quality flags, chart type standard/non-standard, toggles with their defaults), emits per bar which alert classes 8-15 fire and their message text, applying the scope rules (R1, R2, class 8 keying), defaults (class 8 OFF), R-111 gating, and the data-quality subsystems the card lists. Include a CLI (input: CSV/JSON of per-bar states or a synthetic scenario name; output: JSON of fires + rates) and a usage card ref_s16_alerts.md (inputs, outputs, every rule with its source line, how the S16 behavioural script should call it). Write thorough unit tests (each class, each rule boundary incl. 9/10/11-bar repeat spacing and 3/4/5-of-5 windows, toggles off/on, non-standard charts, data-quality cases, message text). Run them; also run a synthetic stress scenario to report fire rates per class. Commit+push.`, { label: 's16:ref-build', phase: 'Build', schema: RESULT })

phase('Verify')
const v = b && await agent(`ROLE: S16 REFERENCE VERIFIER (adversarial). ${COMMON}
The builder reported: ${JSON.stringify(b).slice(0, 2500)}
TASK: Without trusting the builder, re-derive each S16 rule from the card/ARCH/DEV sources and check ref_s16_alerts.py against it: hand-work at least 10 bar sequences (boundaries of R1/R2, class 8 keying by (side,key), class 8 OFF default vs ON, class 9 ON, R-111 non-standard gating, each data-quality subsystem), compare with the ref's output, check the message texts against the card verbatim, run the tests. Fix real defects in place (minimal) and add a test for each, rerun, commit+push. Keep the .md's "Open questions for the S16 writer" accurate.`, { label: 's16:ref-verify', phase: 'Verify', schema: VERDICT })

return { build: b, verify: v }
