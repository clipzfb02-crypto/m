export const meta = {
  name: 'apex-s9-t5-ruling',
  description: 'APEX ∞: resolve the S9 milestone T5 failure (ES 5m strict target class: untraded pre-start registry levels with no age cap make later-start runs disagree for up to 2,290 bars) and the DOL Dist ATR [L2] class question: two independent analyses, an architect ruling, and an adversarial check with a planted start-dependence defect',
  phases: [
    { title: 'Analyse', detail: 'attribution design + measurement; adversarial alternatives + honesty review' },
    { title: 'Rule', detail: 'lead architect ruling across ARCH / VP Deviation / BUILD_PLAN / STEP_LOG' },
    { title: 'Check', detail: 'consistency + planted-defect control' },
  ],
}

const SP = '/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad'
const REPO = '/home/user/m'
const APEX = REPO + '/apex'
const P5 = APEX + '/APEX_TESTS/phase5'
const VPLAN = APEX + '/APEX_KNOWLEDGE_BASE/33_VALIDATION/VALIDATION_PLAN.md'
const PLAN = APEX + '/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/BUILD_PLAN.md'

const CONTEXT = `PROJECT: APEX ∞ (governing spec ${REPO}/dev-notes/brief/APEX_INFINITY_SPEC.md). Phase 5 builds ${APEX}/APEX_ULTIMATE.pine step by step; the build is PAUSED at S9 because of the problem below. Another workflow is completing the SUT-R Python engine in ${APEX}/APEX_TESTS/phase6/ref/ (do not edit its files).
THE PROBLEM (read ${P5}/STEP_LOG.md from the line "S9" writer entry to the end: the S9 writer's failure record and the "S9 independent review · 2026-12-11" entry):
- S9's code passes G1-G5 and all behavioural checks. The S9 MILESTONE T5 (start-point convergence; BUILD_PLAN milestone gate; ARCH R-24/R-61, R-65; VALIDATION_PLAN P6-S1 with DEV-47..DEV-49) fails on ES 5m (16,786 bars) in the STRICT target class: 'DOL Price' bars_to_converge 188 (skip 250) and 2,289 (skip 1,000); 'Swept DOL Price' 2,290 (skip 1,000); the limit is 2·H = 120. Tail agreement is 100 %, the longest disagreement episode is 21 bars, NQ 1h passes.
- The failure is inherited from S8 (snapshots/S8.pine gives identical disagreements). Root cause: DOL spec §3.4 ('Age cap: none by default') and §5.1 ('Expiry: none') keep an untraded registry level forever; e.g. the NY PM session low 6,853.5 formed at bar 310 / final at bar 336 on 2026-01-21 is never traded through up to bar 3,288 and is still the target later; a run starting at bar 1,000 cannot know it. At skip 1,000, 60 of 61 differing bars carry a full-run target confirmed before the later start; at skip 250 the rest are the later run's own ATR warm-up (bars 7-17) and knock-on effects of pre-start zone history.
- Second question (writer deviation D2): 'DOL Dist ATR [L2]' was classed 'reported' instead of strict because under the strict class it fails NQ 1h at 282/273 bars purely from the ATR14 RMA seed residue ((13/14)^n against the harness's 1e-9 relative tolerance; the formula property R-24 records for ATR100).
- On TradingView the same issue is real for users: the number of loaded history bars depends on the account plan and chart, so two users can see a different target when an old untraded level exists in one history and not the other.
CONTRACT: ${APEX}/APEX_ARCHITECTURE.md (ARCH; §20 / §20.1 / §20.2 rulings R-1..R-66 override earlier text), ${APEX}/APEX_MATHEMATICS.md, ${APEX}/APEX_DOL_SPECIFICATION.md, ${PLAN}, ${VPLAN} (FROZEN: hash in ${APEX}/APEX_TESTS/phase6/prereg.sha256; changes only via a Deviations entry appended after the last DEV-n, stating results seen: yes/no honestly), the evidence ledger ${APEX}/APEX_KNOWLEDGE_BASE/36_APEX_ARCHITECTURE/EVIDENCE_LEDGER.md and E6 (${APEX}/research/experiments/).
TOOLS: the Phase 5 gate (${P5}/step_gate.sh, gate_steps.conf, gate_eval.mjs, the milestone mode), PineTS harness ${APEX}/validation/pine/run_pinets.mjs (start-mode / --skip runs), data ${APEX}/validation/data/. Python ${SP}/apexvenv/bin/python -I. Work in a scratch directory under ${SP}/t5_<your role>/ for any probe copies of the .pine; NEVER edit ${APEX}/APEX_ULTIMATE.pine, the snapshots or the gate tools in this workflow (the S9 fixer applies the ruling afterwards). NEVER edit ${REPO}/indicators/dol_engine.pine.
GIT: commit only your own files with an explicit pathspec; message ends with exactly:
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01LHSxJrY7ayMCWKn7R95Bj9
then git push -u origin claude/determined-lovelace-erktyz (retry up to 4 times; if .git/index.lock exists wait and retry; if rejected, git pull --no-rebase --no-edit first; never force).
RESUME NOTE: if a partial attempt already created files for your task, verify and complete them.`

const AN_OUT = { type: 'object', properties: {
  role: { type: 'string' }, recommendation: { type: 'string' }, rule: { type: 'string' },
  evidence: { type: 'array', items: { type: 'string' } }, risks: { type: 'array', items: { type: 'string' } },
  toolingChanges: { type: 'array', items: { type: 'string' } }, d2: { type: 'string' }, files: { type: 'array', items: { type: 'string' } } },
  required: ['role', 'recommendation', 'rule', 'evidence', 'risks', 'toolingChanges', 'd2', 'files'] }
const ITEM_OUT = { type: 'object', properties: {
  item: { type: 'string' }, files: { type: 'array', items: { type: 'string' } }, findings: { type: 'array', items: { type: 'string' } },
  followUps: { type: 'array', items: { type: 'string' } }, commit: { type: 'string' }, notes: { type: 'string' } },
  required: ['item', 'files', 'findings', 'followUps', 'commit', 'notes'] }
const VER_OUT = { type: 'object', properties: {
  item: { type: 'string' }, verdict: { type: 'string', enum: ['pass', 'pass_with_fixes', 'fail'] },
  checks: { type: 'array', items: { type: 'string' } }, fixes: { type: 'array', items: { type: 'string' } },
  residual: { type: 'array', items: { type: 'string' } }, commit: { type: 'string' } },
  required: ['item', 'verdict', 'checks', 'fixes', 'residual', 'commit'] }

phase('Analyse')
const [attrib, adv] = await parallel([
  () => agent(`${CONTEXT}

ROLE: ANALYST A — ATTRIBUTION DESIGN AND MEASUREMENT. Design the exact rule that R-65 already points to for targets: a target disagreement between the full run and a later-start run is ATTRIBUTED when it is caused by information the later run cannot have (a target, or a pool member that changed the ranking, whose formation / confirmation bar lies before the later run's start bar, or the later run's own warm-up), and UNATTRIBUTED otherwise; unattributed disagreements must still converge within 2·H, attributed ones are reported (count, longest episode, tail agreement).
1. Define it precisely and mechanically from fields a probe can export per bar (e.g. the displayed target's key (kind, keyTk, formT) and confT, the later run's start time, the warm-up flags), including the knock-on case (the later run picks a different target because a pre-start level is missing from its pool: how do you detect that from per-bar exports without reading internal state? e.g. the full run's target or the full run's rank-1 key has formT/confT < later start; or the disagreement window intersects the lifetime of any pre-start pool member — choose the narrowest rule that still explains the data), the ATR warm-up case, and a cap so the rule cannot excuse unbounded disagreement (e.g. attribution ends once every pre-start level involved has left the full run's pool).
2. Measure it: in a scratch copy of the S9 file (${P5}/snapshots/S8.pine plus the S9 working file are fine to READ and copy into scratch), add transient probe plots for the needed fields, run full vs skip 250 / skip 1,000 on ES 5m and NQ 1h (and GC 1h, BTC 1h if time allows) with the harness, and report how many disagreeing bars are attributed vs unattributed and the unattributed bars_to_converge. Also count probe plot slots needed (the S9 file uses 38/64 plots, 30/31 transient).
3. List the exact gate tooling changes (gate_eval.mjs milestone class 'strict-attributed' or similar, gate_steps.conf fields, step_gate.sh) and the SUT-R / start_point_check needs.
4. Also give your recommendation on D2 (DOL Dist ATR [L2] class): e.g. strict with a tolerance stated in ticks or a seed-residue bound, or tail-only, with numbers.
Save your scratch scripts and a short report to ${APEX}/APEX_TESTS/phase5/t5_analysis/attribution.md (+ scripts) and commit them ("APEX Phase 5 S9 T5 analysis: attribution"). Return the structured analysis.`, { label: 'analyse:attribution', phase: 'Analyse', schema: AN_OUT }),
  () => agent(`${CONTEXT}

ROLE: ANALYST B — ADVERSARIAL ALTERNATIVES AND HONESTY. Your job is to stress-test the obvious fix (attribution) and the alternatives before the architect rules.
1. Attribution risks: could an attribution rule hide a REAL start-dependence defect (a value that depends on bar_index, on the first bar, on an uninitialised var, on array order after a restart)? Construct concrete hypothetical defects and say whether a pre-start-level attribution would wrongly excuse them; propose safeguards (e.g. attribution only when the full-run target itself or a named pool member is pre-start; a planted-defect positive control that must stay unattributed; a cap on attributed episode length; a requirement that disagreements end exactly when the pre-start level leaves the pool).
2. Alternatives, judged against the documents and evidence (DOL §3.4, §5.1, E6 B.6 and any evidence on very old untraded levels in the EVIDENCE_LEDGER, ARCH §10.4 'parity is measured by P6-S1, not guaranteed by construction'): (a) an age cap or a lookback cap on registry levels (what evidence supports or contradicts it; what it would change for users; it would contradict the spec unless evidence supports it); (b) the episode reading; (c) a 'history-length' rule: measure convergence only from the first bar at which both runs hold the same pool; (d) doing nothing but declaring the T5 strict class N/A for targets. Do NOT mine new hit-rate statistics from data to justify a design change (the data are all fitted; VP-0b): argue from existing evidence ids only.
3. User honesty: on TradingView, loaded history depends on the plan, so the displayed target can legitimately differ between users. Recommend how the indicator and docs should disclose it (e.g. the target tooltip states the level's age and 'formed before the first loaded bar' is impossible to know, so state 'levels formed earlier than the loaded history are not known'; a USER_GUIDE / LIMITATIONS line; the data window), within ARCH's honesty rules (typed numbers, no L5 as fact).
4. D2 (DOL Dist ATR [L2]): review the seed-residue argument independently; is 1e-9 relative the right tolerance for an ATR-normalised distance after an RMA seed difference? Recommend a principled class / tolerance with the maths ((13/14)^n decay, how many bars to reach 1e-9 relative given typical ATR / distance magnitudes).
Write ${APEX}/APEX_TESTS/phase5/t5_analysis/adversarial.md and commit it ("APEX Phase 5 S9 T5 analysis: adversarial review"). Return the structured analysis.`, { label: 'analyse:adversarial', phase: 'Analyse', schema: AN_OUT }),
])

phase('Rule')
const ruling = await agent(`${CONTEXT}

ROLE: LEAD ARCHITECT — S9 MILESTONE T5 RULING. You own ARCH §20.2. Two independent analyses:
A (attribution): ${JSON.stringify(attrib || {}).slice(0, 7000)}
B (adversarial): ${JSON.stringify(adv || {}).slice(0, 7000)}
Read both reports in ${APEX}/APEX_TESTS/phase5/t5_analysis/ and the STEP_LOG entries yourself. The analyses differ on one point you must settle explicitly: A attributes the later run's whole ATR200 warm-up window (W = 199) plus a tenure clause; B traces skip-250 bars 185-187 to mechanism M2 (a post-start zone ejected at later bar 151 because atrE is the ATR14 fallback under R-53 while the full run uses ATR200) and offers (i) admit it as attributed with exported ejection evidence and user disclosure, or (ii) a design change (park, not eject, while atrE is in the R-53 fallback). Choose the narrowest rule that the planted controls in adversarial.md (PC-1, PC-3, PC-5, PC-HD5, PC-HD7, PC-HD8) still FAIL, and say which of A's / B's clauses you adopt and why. Another workflow (SUT-R integration) may write rulings in ARCH §20.2 concurrently: take the next free R-number right before writing, re-read the section just before committing, and renumber yours if a collision appears. Decide, with reasons, from the documents and the maths (never to make a number pass):
1. The start-point rule for the target class (P6-S1 / milestone T5 / AC-5 / VP-R3): the exact attribution (or other) rule, its safeguards (a planted-defect positive control that must stay unattributed; caps), the probe fields it needs, and how it reads for SUT-R. Write it as the next free ruling number(s) after the highest R-n in ARCH §20.2 (check the file right before writing; another workflow may add rulings), in the same format as R-60..R-66.
2. D2: the class / tolerance of 'DOL Dist ATR [L2]' (and any other ATR-normalised float plot affected by the RMA seed residue).
3. User disclosure of history-dependent targets (tooltip / data window / USER_GUIDE / DATA_LIMITATIONS wording), consistent with ARCH's honesty rules; assign it to the step that owns the text (S17 clean view or the S15/S20 docs) via its card if not built, else STEP_LOG FOLLOW-UP.
Then fix every document it touches: ARCH (incl. R-65 cross-reference and §10.4), BUILD_PLAN (milestone gate text, S9 / S14 / S20 cards; S9 is NOT yet recorded so its card may be clarified), VALIDATION_PLAN via a new Deviations entry appended after the last DEV-n (quote old and new text, reason, UTC time, and 'Results seen: yes — the S9 milestone runs on ES 5m / NQ 1h' because they were), verify the frozen-prefix hash still matches ${APEX}/APEX_TESTS/phase6/prereg.sha256, DATA_LIMITATIONS if relevant, ${APEX}/APEX_TESTS/phase6/ref/README.md Design rulings section (one short paragraph; do not edit SUT-R code), and append a dated "FOLLOW-UP for the S9 fixer" to ${P5}/STEP_LOG.md listing EXACTLY what the fixer must implement (probe plot(s), gate_eval / gate_steps.conf / step_gate.sh changes, the planted-defect control, the re-run of the S9 gate + milestone, the D2 class) and what later steps must carry.
Commit and push ("APEX Phase 4: S9 milestone T5 ruling"). Return the structured report (findings = one line per ruling with its id; followUps = the exact implementation list).`, { label: 'rule:t5', phase: 'Rule', schema: ITEM_OUT })

phase('Check')
const check = await agent(`${CONTEXT}

ROLE: INDEPENDENT CHECKER of the S9 T5 ruling. You did not write it. Ruling report: ${JSON.stringify(ruling || {}).slice(0, 6000)}
1. Consistency: read the new ARCH ruling(s), the VP Deviations entry, the BUILD_PLAN changes and the STEP_LOG FOLLOW-UP; check they agree with each other and with R-24, R-61, R-65, DEV-47..DEV-49, DOL §3.4 / §5.1, and ARCH's honesty rules; check the VP frozen-prefix hash (sha256 of the prefix as defined in ${APEX}/APEX_TESTS/phase6/prereg.sha256) still matches.
2. Adversarial control: in a scratch copy under ${SP}/t5_check/ of the current S9 working file, plant a genuine start-dependence defect in the target path (e.g. a tie-break or eligibility that depends on bar_index parity, or on a var initialised from the first bar's close) and show with the harness that the ruled rule, applied by hand or with a small script, leaves the planted disagreements UNATTRIBUTED (fails), while the unmodified file passes under the ruled rule on ES 5m and NQ 1h at skip 250 and 1,000. Also run the planted controls defined in ${APEX}/APEX_TESTS/phase5/t5_analysis/adversarial.md (PC-1, PC-3, PC-5, PC-HD5, PC-HD7, PC-HD8; PC-5 needs the report-only prime skip 1,009 if the ruling adopts it): each must FAIL under the ruled rule. If the rule would excuse any planted defect, the ruling is not safe: fix the ruling text (minimal) and say so.
3. Check the follow-up list is complete and implementable within the plot budget.
Fix real defects in the documents in place (minimal); commit and push ("APEX Phase 4: S9 T5 ruling check"). Return the structured verdict.`, { label: 'check:t5', phase: 'Check', schema: VER_OUT })

return { attribution: attrib && { rec: attrib.recommendation, rule: attrib.rule, d2: attrib.d2 }, adversarial: adv && { rec: adv.recommendation, risks: adv.risks, d2: adv.d2 }, ruling: ruling && { findings: ruling.findings, followUps: ruling.followUps }, check: check && { verdict: check.verdict, residual: check.residual, fixes: check.fixes } }