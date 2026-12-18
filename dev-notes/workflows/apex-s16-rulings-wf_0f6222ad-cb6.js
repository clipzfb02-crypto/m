export const meta = {
  name: 'apex-s16-rulings',
  description: 'Rule on the 16 S16 card ambiguities found by the S16 reference build (R-121+), route them into the S16 card, align the reference, then verify+fix',
  phases: [
    { title: 'Rule', detail: 'architect rules Q1-Q16, edits ARCH §20.2 + S16 card, aligns ref_s16_alerts' },
    { title: 'Verify', detail: 'independent check of rulings, card text and ref; fix in place' },
  ],
}
const SP = '/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad'
const COMMON = `
Repo: /home/user/m, branch claude/determined-lovelace-erktyz. Python: ${SP}/apexvenv/bin/python -I.
CONTEXT: APEX_ULTIMATE.pine (Pine v6, DOL-only, ARCH §20.2 R-106) is built step by step from apex/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/BUILD_PLAN.md; the build workflow is on S12 now, and S16 (DOL alerts, milestone; card "### S16 · M24 DOL alerts", about L608-724) is next. A pre-build produced and verified an independent reference apex/APEX_TESTS/phase5/ref/ref_s16_alerts.py (+ .md usage card, tests/test_ref_s16_alerts.py; commits efbc20a, 40ef109). Its .md §8 lists 16 open questions (Q1-Q16) where the card/ARCH are ambiguous; the ref implements the most literal reading.
HARD LIMITS: You may edit ONLY: apex/APEX_ARCHITECTURE.md (§20.2 new rulings R-121+, plus in-place notes in the alert sections), BUILD_PLAN.md's S16 card (and only S16-S20 cards if a ruling needs it; NEVER the S12 card or §1/§2 common gate), and the three ref_s16_alerts files. Never touch apex/APEX_ULTIMATE.pine, apex/APEX_TESTS/phase5/** other than those three ref files, VALIDATION_PLAN (frozen; head -n 482 sha256 must stay 95f9b2dae7d58277199ae9505d7bfd342f89f5418bb3aeb363fe23cd2b3a47f3; if a ruling needs a VP change, list it in vp_routes instead), dev-notes/**. Binding user decisions: BUY/SELL removed; chart default DOL only; class 8 "New DOL target" defaults OFF, class 9 ON (2026-12-17); plain trader-facing wording; never "edge"; every target message carries "not a trade signal" per R-108 where the card says so.
Commit only your files with a pathspec: git add <files> && git commit -m "<msg>" -- <files>, message ending with
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01LHSxJrY7ayMCWKn7R95Bj9
then git push -u origin claude/determined-lovelace-erktyz (on rejection: git fetch origin claude/determined-lovelace-erktyz && git merge --no-edit FETCH_HEAD, push; on index.lock wait 5s, retry). No model names in commits. Token-efficient: read by line range; no whole-file dumps.`
const RULE = { type: 'object', properties: { commit: { type: 'string' }, rulings: { type: 'string', description: 'one line per Q: Q#: R-### decision' }, ref_changed: { type: 'string' }, vp_routes: { type: 'string' }, tests: { type: 'string' } }, required: ['commit', 'rulings', 'ref_changed', 'vp_routes', 'tests'] }
const VERDICT = { type: 'object', properties: { verdict: { type: 'string', enum: ['pass', 'pass_with_fixes', 'fail'] }, fixes_commit: { type: 'string' }, findings: { type: 'string' }, vp_routes: { type: 'string' } }, required: ['verdict', 'fixes_commit', 'findings', 'vp_routes'] }

phase('Rule')
const r = await agent(`ROLE: LEAD ARCHITECT, S16 rulings. ${COMMON}
TASK: Read ref_s16_alerts.md §8 (Q1-Q16) and the cited card/ARCH/VP lines. For EACH question make a decision as a numbered ruling (R-121 onward) in ARCH §20.2 (same row format as R-107..R-120: decision, reason, evidence/lines, step that builds it, numbers cited or "no new number"). Prefer the literal reading unless it is wrong for the user or contradicts another binding text. Fix the alert message texts for classes 9-15 VERBATIM (Q1) in plain trader English, consistent with class 8's worked example, R-108 and the L-WORDS lint (no "edge", no buy/sell advice). Resolve Q11 so R1 keying of classes 10-12 is implementable: name the exact probe/key the S16 writer must expose. Then write the decisions into the S16 card as exact text (so the S16 writer has no open choice), and add a card line pointing the writer to the pre-built reference for parity (path + how behavioural/S16.sh should call it). Align ref_s16_alerts.py/.md/tests to every ruling that differs from its current literal reading (update §8 to "resolved by R-1xx"), rerun the tests (all must pass), check the VP hash, commit+push.`, { label: 's16:rulings', phase: 'Rule', schema: RULE })

phase('Verify')
const v = r && await agent(`ROLE: VERIFIER of the S16 rulings (adversarial, independent). ${COMMON}
The architect reported: ${JSON.stringify(r).slice(0, 3500)}
TASK: For each R-121+ ruling, check: it answers its Q fully (no open choice left for the writer); it does not contradict binding user decisions, R-106/R-108/R-111/R-116, DEV-56..DEV-71, or other card text; the S16 card text now matches the ruling exactly; message texts pass the L-WORDS banned-word list and "not a trade signal" rules; the probe/key for Q11 exists in the card's probe list; the ref code/tests implement each ruling (hand-check at least 6 cases touched by rulings, rerun all ref tests). Check the S12 card is byte-identical to HEAD~ before these commits (git diff on that card range) and the VP hash. Fix real defects in place (minimal), rerun, commit+push. Keep vp_routes for anything the VP owner must append.`, { label: 's16:rulings-verify', phase: 'Verify', schema: VERDICT })
return { rule: r, verify: v }
