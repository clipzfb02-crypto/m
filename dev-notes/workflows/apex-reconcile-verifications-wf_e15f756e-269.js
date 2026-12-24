export const meta = {
  name: 'apex-reconcile-verifications',
  description: 'Fold every landed research verification (E6-E17 R10 passes, atlas red-teams) into the APEX design documents before the affected build steps: per-group change lists, one integrator, then an independent consistency check and a harness/stress-suite audit',
  phases: [
    { title: 'Extract', detail: 'one read-only agent per verification group produces exact change items' },
    { title: 'Integrate', detail: 'one lead-architect agent applies them' },
    { title: 'Check', detail: 'independent consistency check; harness and stress-suite audit' },
  ],
}

const SP = '/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad'
const REPO = '/home/user/m'
const APEX = REPO + '/apex'
const J = '/root/.claude/projects/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/subagents/workflows'
const DOCS = `${APEX}/APEX_ARCHITECTURE.md (ARCH: §1.3 verification register, §19.1 provisional items, §20 errata — the EVIDENCE_LEDGER is never edited, ARCH §20 supersedes it), ${APEX}/APEX_MATHEMATICS.md, ${APEX}/APEX_DOL_SPECIFICATION.md, ${APEX}/APEX_FORECASTING_SPECIFICATION.md, ${APEX}/APEX_FEATURE_REGISTRY.md, ${APEX}/APEX_DATA_LIMITATIONS.md, ${APEX}/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/BUILD_PLAN.md (only cards S3 and later: S0-S2 are built or being built), ${APEX}/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/DOL_V2_MIGRATION.md, ${APEX}/APEX_KNOWLEDGE_BASE/33_VALIDATION/VALIDATION_PLAN.md (FROZEN: hash in ${APEX}/APEX_TESTS/phase6/prereg.sha256; changes only as entries in its "Deviations" appendix quoting old and new text, reason, UTC time, and "results seen: no")`

const CONTEXT = `PROJECT: APEX ∞. The Phase 4 design documents were written while several research verifications (R10 red-team re-runs) were still pending and flagged [P-E10] [P-E11] [P-E14] [P-E17] [NR-E13] and similar. All of them have now landed. The Phase 5 build of ${APEX}/APEX_ULTIMATE.pine is running in another workflow (currently around steps S1-S3); later steps read the design documents, so corrections must be in the documents before those steps run.
- Design documents: ${DOCS}.
- Research reports: ${APEX}/research/experiments/E*.md (each has its R10 verification sections); atlas docs ${APEX}/MARKET_KNOWLEDGE_BASE/*.md with their red-team notes; ${APEX}/research/DATA_CATALOG.md, OFFLINE_TOOLCHAIN.md.
- Verification results (JSON, one {"type":"result"} line per agent; the verify:* entries hold "problems"): ${J}/wf_73dd7a02-79d/journal.jsonl (E6, E7, E8), ${J}/wf_5ef068e4-d8b/journal.jsonl (E9, E10, E11), ${J}/wf_0c009486-2f8/journal.jsonl (E12, E13, E14), ${J}/wf_eb0e7df7-4f5/journal.jsonl (E15, E16, E17), ${J}/wf_2133809a-df0/journal.jsonl and ${J}/wf_aff5b328-560/journal.jsonl (atlas red-teams incl. D1 data lab and R9b toolchain).
- Hard rules: the user decisions stand (rare + qualified markers, Classic DOL look preset OFF by default, green/red default with a blue/red option). Never weaken honesty: no number may be shown with more confidence than its verification supports. Never edit ${APEX}/APEX_ULTIMATE.pine or ${REPO}/indicators/dol_engine.pine.
- Python venv for any recomputation: ${SP}/apexvenv/bin/python -I.`

const CHANGE_OUT = { type: 'object', properties: {
  group: { type: 'string' },
  items: { type: 'array', items: { type: 'object', properties: {
    id: { type: 'string' }, kind: { type: 'string', enum: ['number', 'wording', 'decision', 'flag-resolution', 'build-card', 'validation-deviation', 'data-limitation'] },
    doc: { type: 'string' }, location: { type: 'string' }, oldText: { type: 'string' }, newText: { type: 'string' },
    reason: { type: 'string' }, source: { type: 'string' } },
    required: ['id', 'kind', 'doc', 'location', 'oldText', 'newText', 'reason', 'source'] } },
  noChangeNeeded: { type: 'array', items: { type: 'string' } } },
  required: ['group', 'items', 'noChangeNeeded'] }

const GROUPS = [
  { g: 'E6-E7-E8', what: 'E6 sweep/lifecycle (1h expiry knife edge; d50/d80 universality overclaim; post-DST-fix 1h values c 0.308, beta 0.591; K = 3 failure hazard 11-13% falling to 3-5%, q80 10 IS / 11 OOS), E7 structure (Q1 fractal-level pass carried by BTC, CME-only fails; Q3 displacement is 1-bar momentum; break-failure claim BTC-only OOS; 1h session density), E8 session/time (DST-class bug at 00:00 UTC; day-iid bootstrap; front-loading is what the variance clock predicts; power overstated, per-type effects up to about 5 pp not excluded; calc_bars_count wording)' },
  { g: 'E9-E10-E11', what: 'E9 momentum (anti-conservative block bootstrap; 0 H=60 P-ICs survive; deff counts), E10 volume (H1.4 not significant over 9 primaries; tick-discreteness artefact in the FX/rates HOLD base rate; HF3 lean FX-only; post-roll exclusion not robust; syminfo.type has no "cfd", "economic"/"fundamental" must map to NONE in the wV table; interleave detector fires one bar late), E11 MTF/intermarket (C2 SMT state is an in-sample split, not OOS; A3 wrong sign p 0.086 with week blocks). Resolve every [P-E10] and [P-E11] item in ARCH §1.3/§19.1: keep, demote to OFF/weight 0, or remove, with the reason.' },
  { g: 'E12-E13-E14', what: 'E12 tradeability (NEW Pine defect: the scheduled-break flag missed the last bar before the 17:00 ET halt because a bar with time_close == 17:00 took the next day\'s halt — check the ARCH §11/M12/M14 break-calendar definition and the S6/S13 cards so the APEX implementation cannot repeat it; MBT cost note; holiday early closes not modelled; unknown event tier letters/malformed lines handling), E13 stress suite (S43/S48 do not construct repeated sweeps of one level, so the S43 regression target is unusable; FM6/FM10/FM4/FM8 wording; C7 cannot see commit-vs-reload divergence; C8 cause = tick-grid rounding), E14 Pine prototypes (n_eff CI includes 0.80; far-bucket prior ratios 1.87 and 2.92; register IDs R-13 (a)(b)(c) not R-11..13; P3 last-bar label was an unlabelled live preview whose text flips within the bar — APEX must label or remove any live preview; the 240 prefix test exercised at only 2 of 3 cuts; effective-n choices differ 4-8x). Resolve [P-E14] and [NR-E13].' },
  { g: 'E15-E16-E17', what: 'E15 ML (LR15 vs HEUR1 marginal 7/12 under robust tests; HEUR2 vs HEUR1 8-9/12; raw-PoT over-confidence shown only for analytic f_pot μ = 0; HEUR2 has 7 coefficients + 5 knots; coefficients are label-horizon specific, fitted at H = 20 and 60 only), E16 setups (EX_STRUCT 15m knife edge; 59 not 57 dropped; TC_RETEST 1h significantly worse than random; k = 2 match coverage), E17 horizons (net negative CI excludes 0 in only 22 of 32 cells — fix every marker "tested record" sentence and tooltip text that says or implies "all 32"; the U3 cone fails coverage in 49 of 136 TEST cells, every CME 5m set under-covers at H ≥ 40-60 and YM_1h at every H — the "80% range" wording, the cone status and the live coverage self-check must not overclaim; GEN_bias tolerance cannot exclude a 2-3 pp pool effect, small 15m barrier tendency at H ≥ 40; slope-only vs full P3 wording; TEST evaluated twice). Resolve every [P-E17] item (T6 sentence, horizon rules, shock window).' },
  { g: 'atlas-and-data', what: 'atlas red-team concerns that bear on the design or the validation: D1 data lab (single CME vendor for all 51 roots; roll tables validated only for ES, NQ, MES, MNQ, MYM, about ±0.1% residual elsewhere; post-hoc M2K exclusion; QC flags use look-ahead so clean samples are cleaner than live), R5 statistics (CME stats computed on unrepaired files; W ≥ 25·H rule is post hoc on a seen holdout with 1-2 pp under-coverage at k = 120; drift-monitor thresholds need calibration on real overlapping placebo ledgers), R6 (volatility-state design conflict z-hysteresis vs Hys-B, already decided for Hys-B — check ARCH says why), R7 (all MTF/intermarket tests exploratory), R9b toolchain (stress-suite BTC scenarios ran before fix H-9 and need a re-run; PENG-10 convergence read strictly in T5; lint heuristic gaps). These mostly go to APEX_DATA_LIMITATIONS.md and VALIDATION_PLAN Deviations; touch ARCH only where a design statement is now wrong.' },
]

phase('Extract')
const lists = await pipeline(GROUPS, gr => agent(`${CONTEXT}

ROLE: VERIFICATION RECONCILER for group ${gr.g} (READ-ONLY: do not edit any file).
Corrections to fold in: ${gr.what}
1. Read the verification results for these experiments (journal entries above) and the R10 sections of their reports, so you work from the verifier's exact numbers, not from this summary.
2. Search every design document for each place that quotes a corrected number, repeats a corrected claim, depends on a corrected decision, or carries a provisional flag for these experiments (grep for the experiment id, the old numbers and the flag, e.g. "[P-E17]", "32", "0.80", "80% range").
3. For each place, produce one change item with the exact old text (verbatim, unique enough to find) and the exact new text. kind "decision" when a design decision should change (say what, why, and the evidence), "flag-resolution" when a [P-…]/[NR-…] flag is resolved, "build-card" for a BUILD_PLAN card S3+, "validation-deviation" for a VALIDATION_PLAN deviation entry (never edit the plan body), "data-limitation" for APEX_DATA_LIMITATIONS.md.
4. List in noChangeNeeded each correction you checked that needs no document change, with why.
Be exhaustive and precise; do not invent problems the verifiers did not find.`, { label: `extract:${gr.g}`, phase: 'Extract', schema: CHANGE_OUT }))

const ok = lists.filter(Boolean)
const failed = GROUPS.filter((g, i) => !lists[i]).map(g => g.g)
if (failed.length) log(`Extract failed for: ${failed.join(', ')} (integrator will cover them from the journals directly)`)
const allItems = ok.flatMap(l => l.items.map(it => ({ ...it, group: l.group })))
log(`${allItems.length} change items from ${ok.length} groups`)

phase('Integrate')
const INT_OUT = { type: 'object', properties: {
  applied: { type: 'array', items: { type: 'string' } }, rejected: { type: 'array', items: { type: 'string' } },
  decisions: { type: 'array', items: { type: 'string' } }, filesChanged: { type: 'array', items: { type: 'string' } },
  commit: { type: 'string' }, summary: { type: 'string' } },
  required: ['applied', 'rejected', 'decisions', 'filesChanged', 'commit', 'summary'] }
const integ = await agent(`${CONTEXT}

ROLE: LEAD ARCHITECT, integrating the verification corrections. You are the only agent editing the design documents now.
Change items (JSON): ${JSON.stringify(allItems).slice(0, 60000)}
${failed.length ? `Groups whose extraction failed (cover them yourself from the journals): ${failed.join(', ')}` : ''}
1. Apply every item whose old text you find and whose correction you confirm against the verifier's result. Merge overlapping items. Reject an item only with a written reason.
2. For "decision" items, decide as lead architect, consistent with the evidence and the user decisions; prefer the more conservative, more honest option. Record each decision.
3. Update ARCH §1.3 (every verification now landed: mark each V/VC with its date and the corrections), §19.1 (resolve or keep each provisional item, with the reason), and add an ARCH §20 errata block "Verification reconciliation, 2026-12-04". Keep cross-document numbers consistent.
4. VALIDATION_PLAN: append Deviations entries only (results seen: no).
5. BUILD_PLAN: edit only cards S3 and later, and only where an interface, rule, text constant or acceptance check changes (e.g. the break-calendar bar at time_close == halt start in S6/S13; the wV syminfo.type map in S9; the cone wording and coverage reporting in S11; the marker tested-record sentences in S15; the A_c clause in S14).
6. Commit with an explicit pathspec of the files you changed, message "APEX Phase 4: reconcile landed verifications (E6-E17, atlas red-teams)" ending with exactly:
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01LHSxJrY7ayMCWKn7R95Bj9
Then git push -u origin claude/determined-lovelace-erktyz (retry up to 4 times; if .git/index.lock exists, wait and retry; if rejected, git pull --no-rebase --no-edit first; never force).
Return the structured result.`, { label: 'integrate:lead-architect', phase: 'Integrate', schema: INT_OUT })

phase('Check')
const CHK_OUT = { type: 'object', properties: {
  verdict: { type: 'string', enum: ['pass', 'pass_with_fixes', 'fail'] }, checks: { type: 'array', items: { type: 'string' } },
  fixes: { type: 'array', items: { type: 'string' } }, residual: { type: 'array', items: { type: 'string' } }, commit: { type: 'string' } },
  required: ['verdict', 'checks', 'fixes', 'residual', 'commit'] }
const [check, audit] = await parallel([
  () => agent(`${CONTEXT}

ROLE: INDEPENDENT CONSISTENCY CHECKER. The integrator's report: ${JSON.stringify(integ || {}).slice(0, 8000)}
1. Read the integrator's commit diff (git log -3; git show). For a sample of at least 15 changes spread over all groups, confirm against the verifier's own result that the new text is right.
2. Check that every verification problem in the journals that bears on a design document is either applied or listed with a reason (find any that were missed).
3. Check cross-document consistency of the changed numbers and statements (ARCH vs MATH vs DOL/FORECAST specs vs REGISTRY vs DATA_LIMITATIONS vs BUILD_PLAN cards), and that VALIDATION_PLAN's body is unchanged (only the Deviations appendix grew).
4. Fix real defects in place, minimally; commit and push ("APEX Phase 4: reconciliation check fixes" + the two trailer lines above; explicit pathspec; same push rules).
Return the structured verdict.`, { label: 'check:consistency', phase: 'Check', schema: CHK_OUT }),
  () => agent(`${CONTEXT}

ROLE: HARNESS AND STRESS-SUITE AUDITOR.
A. The shared offline harness (${APEX}/validation/pine/validate.cjs, run_pinets.mjs, repaint_test.mjs, README.md) was edited by other agents on 2026-12-03/04 (the E14 verifier saw changes at 19:55-20:05 UTC). Use git log -p on these files since 2026-12-03 to list every change, who made it (commit message), and whether it is sound. Re-run the harness self-tests after the latest change: repaint_test.mjs --self-test --with-live on NQ 1h (12/12 expected) and validate.cjs on indicators/dol_engine.pine (0 errors expected), and the lint self-test ${APEX}/APEX_TESTS/phase5/lint_selftest.sh. Report and fix any regression minimally (never weaken a check).
B. Stress suite ${APEX}/validation/stress/: per the E13 verification, S43 and S48 do not construct repeated sweeps of one pre-existing level (no bar trades at 20,000.00 before bar 45), so the S43 regression target is unusable. Fix the generator so S43 builds a real pre-existing level that is swept repeatedly and S48 is its truncation; regenerate only those scenarios; update their manifest entries and the expected-target notes; re-run selftest.py (13/13 planted defects detected expected). Also re-run the BTC scenarios that ran before fix H-9 if the suite records their outputs. Document everything in ${APEX}/validation/stress/README.md (a dated changelog entry) and add a VALIDATION_PLAN Deviations entry only if a pre-registered test definition changes (results seen: no).
Commit only the files you changed (explicit pathspec), message "APEX validation: harness audit and stress-suite S43/S48 rebuild" + the two trailer lines above; same push rules. Return the structured verdict.`, { label: 'audit:harness-stress', phase: 'Check', schema: CHK_OUT }),
])

return { groups: ok.map(l => ({ g: l.group, items: l.items.length, noChange: l.noChangeNeeded.length })), failedGroups: failed, integrate: integ ? { applied: integ.applied.length, rejected: integ.rejected, decisions: integ.decisions, commit: integ.commit } : 'failed', check: check ? { verdict: check.verdict, residual: check.residual } : 'failed', audit: audit ? { verdict: audit.verdict, fixes: audit.fixes, residual: audit.residual } : 'failed' }
