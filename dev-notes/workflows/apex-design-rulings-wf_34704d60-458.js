export const meta = {
  name: 'apex-design-rulings',
  description: 'Settle the design-silent and conflicting points found by the parity-reference verifiers, the SUT-R module writers and the build reviewers, before the build steps they affect (S6-S15): one lead-architect ruling pass, then an independent check',
  phases: [
    { title: 'Rule', detail: 'lead architect rules on every open design point and writes the rulings into the documents' },
    { title: 'Check', detail: 'independent check of the rulings against the evidence and the documents' },
  ],
}

const REPO = '/home/user/m'
const APEX = REPO + '/apex'
const J = '/root/.claude/projects/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/subagents/workflows'
const SP = '/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad'

const CONTEXT = `PROJECT: APEX ∞. The Phase 5 build of ${APEX}/APEX_ULTIMATE.pine runs in another workflow, one step at a time per ${APEX}/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/BUILD_PLAN.md. S0-S4 are built and reviewed, and S5 (M03 structure, M08 trend, M18 directional) is being built NOW. Next: S6 M12 sessions + M14 events, S7 M04 liquidity + M05 clustering, S8 M06 lifecycle + M07 imbalance, S9 volatility/volume/regime/auction/registry (milestone), S10 M17 ranking, S11 M20 cone, S12 M21 calibration, S13 M22 risk, S14 M23 signal, S15 ledgers.
Independent Python parity references (${APEX}/APEX_TESTS/phase5/ref/ref_s*.py, each with a usage card ref_s*.md) and the Phase 6 reference engine SUT-R (${APEX}/APEX_TESTS/phase6/ref/, README.md with its AI-R* list, sutr_*.py) were written from the design documents without reading the .pine. Their writers and verifiers found places where the design is SILENT or where documents CONFLICT. If these are not ruled once, the Pine and the references will each guess, and Phase 6 parity will fail or, worse, pass on a shared wrong guess.
Sources of the open points (JSON lines, one {"type":"result"} per agent; look at "residual", "archIssues", "fixes" and any text marked [architect], [S10], [lead], DESIGN-SILENT):
- ${J}/wf_6e2d2b75-6a4/journal.jsonl (parity-reference writers and verifiers S3-S15),
- ${J}/wf_3790a21e-49e/journal.jsonl (SUT-R architect and the liquidity, lifecycle, ranking module writers: R-L1..R-L6, AI-L1..AI-L5 and more),
- ${J}/wf_9a63cde8-36d/journal.jsonl (build writers and reviewers S0-S4: residuals tagged for the architect or for later steps),
- ${APEX}/APEX_TESTS/phase6/ref/README.md (AI-R1..AI-R8 …) and each ref_s*.md usage card ("design-silent", "ARCH residual", "the step writer must decide").
Design documents: ${APEX}/APEX_ARCHITECTURE.md (ARCH; §20 errata — the reconciliation of 2026-12-04/06 used §20.1 A-23..A-45), ${APEX}/APEX_MATHEMATICS.md, ${APEX}/APEX_DOL_SPECIFICATION.md, ${APEX}/APEX_FORECASTING_SPECIFICATION.md, ${APEX}/APEX_FEATURE_REGISTRY.md, ${APEX}/APEX_DATA_LIMITATIONS.md, BUILD_PLAN.md, ${APEX}/APEX_KNOWLEDGE_BASE/33_VALIDATION/VALIDATION_PLAN.md (FROZEN: hash in ${APEX}/APEX_TESTS/phase6/prereg.sha256; changes only as new DEV-n entries appended after the existing Deviations, with old/new text, reason, UTC time, "results seen: no"). Research evidence: ${APEX}/research/experiments/E*.md, ${APEX}/MARKET_KNOWLEDGE_BASE/*.md, ${APEX}/EVIDENCE_LEDGER.md (never edited).
Hard rules: never edit ${APEX}/APEX_ULTIMATE.pine or ${REPO}/indicators/dol_engine.pine. Do not edit the BUILD_PLAN S0-S5 cards (built or being built): a ruling that changes a built step goes into ${APEX}/APEX_TESTS/phase5/STEP_LOG.md as a dated "FOLLOW-UP for step Sk" note (the S20 hardening step and the reviewers read it). Before editing the S6 card, check git log and STEP_LOG for an "S6" writer commit or entry; if S6 has started, put S6 items as a FOLLOW-UP note for the S6 reviewer instead. The user decisions stand (rare + qualified markers; Classic DOL look preset OFF by default; green/red default with a blue/red option). Never weaken honesty. Python venv: ${SP}/apexvenv/bin/python -I. Git: commit only the files you changed (explicit pathspec); message ends with exactly:
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01LHSxJrY7ayMCWKn7R95Bj9
then git push -u origin claude/determined-lovelace-erktyz (retry up to 4 times; if .git/index.lock exists wait and retry; if rejected, git pull --no-rebase --no-edit first; never force).`

const RULE_OUT = { type: 'object', properties: {
  rulings: { type: 'array', items: { type: 'object', properties: {
    id: { type: 'string' }, question: { type: 'string' }, ruling: { type: 'string' }, reason: { type: 'string' },
    affects: { type: 'array', items: { type: 'string' } }, docsChanged: { type: 'array', items: { type: 'string' } },
    codeFollowUps: { type: 'array', items: { type: 'string' } } },
    required: ['id', 'question', 'ruling', 'reason', 'affects', 'docsChanged', 'codeFollowUps'] } },
  notRuled: { type: 'array', items: { type: 'string' } },
  stepFollowUps: { type: 'array', items: { type: 'string' } },
  commit: { type: 'string' }, summary: { type: 'string' } },
  required: ['rulings', 'notRuled', 'stepFollowUps', 'commit', 'summary'] }

phase('Rule')
const rule = await agent(`${CONTEXT}

ROLE: LEAD ARCHITECT — DESIGN RULINGS. You are the only agent editing the design documents now.
1. Collect EVERY open design point from the sources above (be exhaustive: read every verify/review/write result, every usage card and the SUT-R README). Merge duplicates. Skip points already settled by the 2026-12-04/06 reconciliation (ARCH §20.1 A-23..A-45) unless a new finding contradicts it.
2. For each point, rule: pick the reading that is (a) supported by the research evidence, (b) consistent across ARCH, MATH, the DOL/FORECAST specs and the REGISTRY, (c) implementable in Pine v6 within the TradingView limits and testable offline, and (d) the more conservative and honest when the evidence is silent. Where documents conflict, say which governs and fix the other. Examples you must cover (not exhaustive): origin lockout scope (all candidates vs zones only); dead-key push scope (which terminal states push; re-entry of ejected/trimmed levels); the insert order of new liquidity objects; RC_REENTRY and the registry path; the one-event-per-side-per-bar selection rule; zone partial consumption and delivery; touch on states 3 and 11; the FVG quality gate (fvgQMin 0.45 with no formula: define it from the evidence or remove the gate); HTF zone maxAway at arrival; the break-straddling bar rule (a bar that straddles a break start: ahead_rule); slotIdx with no session template; PineTS tuple-form request.security_lower_tf aborting (three scalar calls as a recorded deviation from ARCH §16.1, or a harness patch); the S9 milestone T5 gate on vState (history-dependent, tail agreement only?) and the 'pct_ds matches E4' bullet; wV warm-up and na volume; the S11 coverage acceptance at NQ 1h H=60 (0.736) and what plots 13-14 show in U0; the EM_H fallback constant (0.42156, not 0.4216); the S2 residual on retaining a target only while 0 < d (equal close drops it); the S10 challenger rule needing a pure function for SUT-R; ARCH/E-numbers residuals the ref verifiers raised for S12, S13, S15.
3. Write the rulings: a new ARCH §20 block "Design rulings 2026-12-06" (ids R-1, R-2, …: question, ruling, reason, affected modules/steps), and fix the governing text in ARCH/MATH/DOL/FORECAST/REGISTRY where it is silent or wrong (cite the ruling id). Update the BUILD_PLAN cards S6 (only if not started) through S20 wherever a ruling changes an interface, rule, constant, acceptance bullet or gate (e.g. S9's T5 gate, S11's coverage bullet). Add a "Design rulings" section to ${APEX}/APEX_TESTS/phase6/ref/README.md mapping each AI-R*/AI-L*/R-L* item to its ruling. Update a parity-reference usage card (ref_s*.md) where a ruling fixes which parameter setting is the governing one. VALIDATION_PLAN: append DEV-n entries only if a pre-registered test definition is affected (results seen: no).
4. Do NOT change code (.py/.pine). List every code change a ruling needs in codeFollowUps (file, function, what) so the owners apply it. Record follow-ups for built steps S0-S5 in STEP_LOG.md.
5. Commit and push ("APEX Phase 4: design rulings for parity and SUT-R open points" + the trailer lines). Return the structured result.`, { label: 'rule:lead-architect', phase: 'Rule', schema: RULE_OUT })

phase('Check')
const CHK_OUT = { type: 'object', properties: {
  verdict: { type: 'string', enum: ['pass', 'pass_with_fixes', 'fail'] }, checks: { type: 'array', items: { type: 'string' } },
  missedPoints: { type: 'array', items: { type: 'string' } }, fixes: { type: 'array', items: { type: 'string' } },
  residual: { type: 'array', items: { type: 'string' } }, commit: { type: 'string' } },
  required: ['verdict', 'checks', 'missedPoints', 'fixes', 'residual', 'commit'] }
const check = await agent(`${CONTEXT}

ROLE: INDEPENDENT RULINGS CHECKER. The lead architect's report: ${JSON.stringify(rule || {}).slice(0, 20000)}
1. Read the commit (git log -5; git show). For every ruling, check against the research evidence and the documents that it is (a) consistent across ARCH, MATH, the DOL/FORECAST specs, REGISTRY and the BUILD_PLAN cards, (b) implementable in Pine v6 and testable offline by both the parity references and SUT-R, (c) never less honest or less conservative than the evidence allows, and (d) not in conflict with the user decisions, the frozen VALIDATION_PLAN body or ARCH §20.1 A-23..A-45.
2. Re-scan the sources yourself for open design points the architect missed or left unruled; rule on the clear ones the same way, and list the rest.
3. Check the S0-S5 cards were not edited, that S6 was handled per the started/not-started rule, that FOLLOW-UP notes exist in STEP_LOG for built steps, and that the VALIDATION_PLAN frozen prefix still hashes to the value in prereg.sha256.
4. Fix real defects in place, minimally; commit and push ("APEX Phase 4: design rulings check fixes" + the trailer lines). Return the structured verdict.`, { label: 'check:rulings', phase: 'Check', schema: CHK_OUT })

return {
  rule: rule ? { n: rule.rulings.length, ids: rule.rulings.map(r => `${r.id}: ${r.question.slice(0, 80)} -> ${r.ruling.slice(0, 120)}`), notRuled: rule.notRuled, stepFollowUps: rule.stepFollowUps, codeFollowUps: rule.rulings.flatMap(r => r.codeFollowUps), commit: rule.commit } : 'failed',
  check: check ? { verdict: check.verdict, missed: check.missedPoints, fixes: check.fixes, residual: check.residual, commit: check.commit } : 'failed',
}
