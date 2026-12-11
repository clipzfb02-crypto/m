export const meta = {
  name: 'apex-ref-rulings-followups',
  description: 'Apply the design rulings (ARCH §20 R-1..R-59) to the Phase 5 parity references that the build steps use (S6 first, then S9, S10, S3, S13 and the maths reference), re-run their tests and real-data hashes, then verify every change independently',
  phases: [
    { title: 'Apply', detail: 'one agent per reference file, S6 first' },
    { title: 'Verify', detail: 'independent check of every change against the rulings' },
  ],
}

const REPO = '/home/user/m'
const APEX = REPO + '/apex'
const REF = APEX + '/APEX_TESTS/phase5/ref'
const J = '/root/.claude/projects/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/subagents/workflows/wf_34704d60-458/journal.jsonl'
const SP = '/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad'

const CONTEXT = `PROJECT: APEX ∞. The Phase 5 build of ${APEX}/APEX_ULTIMATE.pine runs in another workflow (S6 M12 sessions + M14 events is being built/reviewed now; then S7, S8, S9 milestone, S10 ranking, S11 cone, S12 calibration, S13 risk). Each build step checks the Pine against an independent Python parity reference in ${REF}/ (ref_s*.py + usage card ref_s*.md + tests/; shared refcommon.py, compare_pinets.py; README.md). The references are written from the design documents ONLY — never read ${APEX}/APEX_ULTIMATE.pine, ${APEX}/APEX_TESTS/phase5/snapshots/ or ${REPO}/indicators/dol_engine.pine.
The lead architect just ruled on 59 open design points: ARCH ${APEX}/APEX_ARCHITECTURE.md §20 "Design rulings 2026-12-06" (R-1..R-55) and §20.2 (R-56..R-59), with the governing text fixed in MATH/DOL/FORECAST/REGISTRY and the BUILD_PLAN cards (commits 1d88d63, 22dc926). Each ruling's codeFollowUps are in ${J} (the {"type":"result"} lines: rule:lead-architect → rulings[].codeFollowUps; check:rulings → fixes/missedPoints). The SUT-R follow-ups (phase6/ref/sutr_*.py) are NOT yours — another workflow applies them later.
Rules: Python venv ${SP}/apexvenv/bin/python -I. Keep each change minimal and exactly as ruled; when a ruling changes a default, keep the old behaviour available as a named parameter value if a test or card depends on it. Re-run the reference's tests and its usage card's real-data runs, and update the recorded hashes/numbers in the card (with a dated "Rulings 2026-12-06" note citing R-ids). Never edit APEX_ULTIMATE.pine, BUILD_PLAN, ARCH or another reference's files (except a shared-file fix you must make, stated in your result). Git: commit only your files (explicit pathspec), message "APEX Phase 5 test support: <ref> rulings follow-ups (R-…)" ending with exactly:
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01LHSxJrY7ayMCWKn7R95Bj9
then git push -u origin claude/determined-lovelace-erktyz (retry up to 4 times; if .git/index.lock exists wait and retry; if rejected, git pull --no-rebase --no-edit first; never force).`

const ITEMS = [
  { k: 'S6', file: 'ref_s6_sessions.py', hint: 'R-26 default ahead_rule -> "end" (a break belongs to the plan iff B_e >= time_close and B_s < horizon end; in-progress break k = 0); R-27 k_b in trading time; R-25 HOLE net of the template\'s scheduled breaks; R-28 slotIdx na with no template; R-30 parse_events: count valid lines beyond 200 in evRejected, trim/collapse, case-insensitive tier, unknown tier / malformed lines rejected and counted, STALE vs the bar\'s open; re-run its section-6 hashes. The S6 reviewer needs this soon: do it first and fast. ALSO re-run ref_s13_risk\'s recorded hashes that read break_offsets and report (do not edit S13 files; the S13 item does).' },
  { k: 'S9', file: 'ref_s9_vol.py', hint: 'R-34 wV = 0 (INSUFFICIENT) until bar 99 and on an na-volume bar; R-28 no template -> pi = pctRaw, RVOL/THIN na; R-31 vState/Vol percentile history-dependent (tail agreement only) and R-32 pct_ds parity replaces the E4 bullet — update the card\'s acceptance guidance; R-33 RVOL slot storage.' },
  { k: 'S10', file: 'ref_s10_prior.py', hint: 'R-16 retention includes d = 0 (0 <= d <= 6.6, st in {4,5,6,11}, d na not retained); default eta_form -> "dol"; R-23 add challenger_step(incumbent, cand, chKey, ch, nCh) as a pure function per MATH F-30b plus a replay check; R-15/R-17/R-18/R-20/R-21/R-22/R-24 as they touch the reference.' },
  { k: 'S3', file: 'ref_s3_atr.py', hint: 'R-53 atrE = A while ATR200 is na; R-25 HOLE fallback documentation (no template branch); fix the shared refcommon.git_info first-character bug (dirty_ref_paths "pex/...") flagged by the S4 verifier, since it is a shared provenance defect.' },
  { k: 'S13', file: 'ref_s13_risk.py', hint: 'R-42/R-43 D7: no template -> tradeState INCOMPLETE with crrP, crrPfix and gapR na ("gap risk unknown: no session template"); computed every engine bar; R-26/R-27 via ref_s6 break_offsets; re-run its section-6 hashes after the S6 item has committed (check git log; if not yet, wait by working on the rest first).' },
  { k: 'MATH', file: 'apex_math_reference.py (find it under apex/; and ref_s12_calib.py if it carries the same constant)', hint: 'R-40 B_max = ceil(W_cal/W_blk) + 3 with the W_blk >= ceil(W_cal/250) floor (MATH F-48); R-37 the 0.42156 constant everywhere (EM_H fallback, p0 crossing d1/2, asserts) — grep every reference for 0.4216; R-39 S12 T5 guidance in ref_s12_calib.md.' },
]

const APPLY_OUT = { type: 'object', properties: {
  k: { type: 'string' }, applied: { type: 'array', items: { type: 'string' } }, notApplied: { type: 'array', items: { type: 'string' } },
  tests: { type: 'string' }, hashesChanged: { type: 'array', items: { type: 'string' } }, commit: { type: 'string' } },
  required: ['k', 'applied', 'notApplied', 'tests', 'hashesChanged', 'commit'] }

phase('Apply')
const applied = await pipeline(ITEMS, it => agent(`${CONTEXT}

ROLE: REFERENCE MAINTAINER for ${it.k} (${it.file}).
Rulings to apply (start from the codeFollowUps in the journal and the ARCH §20 text; this list is a guide, not the source): ${it.hint}
1. Read the governing ruling text in ARCH §20 and the fixed MATH/DOL/FORECAST/REGISTRY text for each item before changing code.
2. Apply, test (unit tests + the card's real-data runs), update the usage card, commit and push. Report anything you could not apply and why.`, { label: `apply:${it.k}`, phase: 'Apply', schema: APPLY_OUT }))

phase('Verify')
const VER_OUT = { type: 'object', properties: {
  verdict: { type: 'string', enum: ['pass', 'pass_with_fixes', 'fail'] }, checks: { type: 'array', items: { type: 'string' } },
  fixes: { type: 'array', items: { type: 'string' } }, residual: { type: 'array', items: { type: 'string' } }, commit: { type: 'string' } },
  required: ['verdict', 'checks', 'fixes', 'residual', 'commit'] }
const ver = await agent(`${CONTEXT}

ROLE: INDEPENDENT VERIFIER of the rulings follow-ups. Maintainers' reports: ${JSON.stringify(applied.filter(Boolean)).slice(0, 20000)}
${applied.some(a => !a) ? `Items whose maintainer failed: ${ITEMS.filter((_, i) => !applied[i]).map(i => i.k).join(', ')} — apply them yourself.` : ''}
1. For every code follow-up in the journal that targets a phase5 reference (not SUT-R, not the .pine), confirm it was applied exactly as ruled (read the ruling text, then the diff), or that its reason for not applying holds.
2. Re-run every reference's unit tests (pytest over ${REF}/tests) and spot-check two real-data runs per changed reference against the recorded numbers in its card.
3. Fix real defects minimally; commit and push ("APEX Phase 5 test support: rulings follow-ups verification" + the trailer lines). Return the structured verdict.`, { label: 'verify:followups', phase: 'Verify', schema: VER_OUT })

return { applied: applied.map((a, i) => a ? { k: a.k, n: a.applied.length, not: a.notApplied, tests: a.tests.slice(0, 200), commit: a.commit } : { k: ITEMS[i].k, failed: true }), verify: ver ? { verdict: ver.verdict, fixes: ver.fixes, residual: ver.residual, commit: ver.commit } : 'failed' }
