export const meta = {
  name: 'apex-p3c-residuals',
  description: 'APEX Phase 3c: act on the Phase 3b synthesis residuals — architect rulings (EP-1/2/8/9/12/14/15, X19, CR-4, X18), Phase 6 pre-registered deviations (V-1..V-15, CR-1..3, CR-5, EP-11, EP-16), KB citation/durability pass (CR-6, CR-7, X13); two verifiers each with a fixer',
  phases: [
    { title: 'Rule', detail: 'architect rulings + card routing (parallel with the KB pass)' },
    { title: 'KB', detail: 'citations CR-6, [PR] tag audit X13, durable references CR-7' },
    { title: 'VP', detail: 'pre-registered deviations before any Phase 6 result; MATH figures' },
    { title: 'Verify', detail: 'two verifiers, each followed by its fixer' },
  ],
}

const REPO = '/home/user/m'
const APEX = `${REPO}/apex`
const KB = `${APEX}/APEX_KNOWLEDGE_BASE`
const ARCH = `${APEX}/APEX_ARCHITECTURE.md`
const MATH = `${APEX}/APEX_MATHEMATICS.md`
const PLAN = `${KB}/36_APEX_ARCHITECTURE/BUILD_PLAN.md`
const VP = `${KB}/33_VALIDATION/VALIDATION_PLAN.md`
const RECON = `${KB}/00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md`
const SYN = `${KB}/00_PROJECT_CONSTITUTION/agents/00_LEAD_ARCHITECT_SYNTHESIS.md`
const KBREADME = `${KB}/README.md`
const PINE = `${APEX}/APEX_ULTIMATE.pine`

const CONTEXT = `PROJECT: APEX ∞ (repo ${REPO}, branch claude/determined-lovelace-erktyz). One honest, non-repainting Pine v6 indicator, ${PINE}, with Draw-on-Liquidity as its core, is being built step by step from ${PLAN}. Governing spec: ${REPO}/dev-notes/brief/APEX_INFINITY_SPEC.md (extends APEX_ULTIMATE_SPEC.md). Control document: ${RECON}. Project memory: ${REPO}/dev-notes/HANDOFF.md.
- USER DECISION 2026-12-16 (ARCH §20.2 R-106): no BUY/SELL markers at all; by default only the DOL target is shown; extras OFF but available; bias table OFF with a 1-click "Classic DOL look". Steps still to build: S12 (BEING BUILT RIGHT NOW by the build workflow), S16 (milestone + user compile checkpoint 2), S17, S18, S19, S20.
- Phase 3b just finished: the ten agent deliverables, the 40-folder knowledge base, the lead-architect synthesis ${SYN} (read §4 disagreement register, §5 proposals EP-*, §5.4 V-*, §6 research questions, §6.1 completeness pass with residuals CR-1…CR-8) and the KB index ${KBREADME}. The synthesis's residual list routes items to owners; you are now those owners.

HARD RULES:
- The build workflow is the ONLY writer of ${PINE}, ${APEX}/APEX_TESTS/phase5/ (STEP_LOG.md, tools, lints, gates, briefs) and of the S12 card in ${PLAN}. NEVER edit those. You may edit the S16-S20 cards and §1/§2 of ${PLAN} with small targeted edits (re-read the file right before each edit; other agents may be editing). If a ruling needs a change to code already built at S12 or earlier, put it on the S16 (or a later) card as an explicit carried item with exact text.
- NEVER edit ${REPO}/indicators/dol_engine.pine.
- ${VP}: first 482 lines FROZEN (sha256 of \`head -n 482\` = 95f9b2dae7d58277199ae9505d7bfd342f89f5418bb3aeb363fe23cd2b3a47f3). Change only by appending dated DEV entries (next free number after the highest DEV-n) that quote old and new text, give reason, UTC time and "results seen" (no Phase 6 run has been made). Check the hash after each edit.
- Decisions that belong to the USER stay open and are not decided by you: EP-5 (class 8 default at checkpoint 2) and EP-13 (compile the current file now). Do not change the class 8 default.
- No fabricated numbers: every number you write comes from a file you read or a check you ran (cite it). Typed numbers (K1-K4/R) and "%" only via the single formatter still apply to anything the indicator displays. Evidence levels L1-L5 as the spec defines.
- Web searches (if needed for citations) must be GENERIC: never include the project name, the repository, the user's name or email, or any personal detail in a query.
- GIT: commit only your own files with explicit pathspecs; message ends with exactly:
  Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
  Claude-Session: https://claude.ai/code/session_01LHSxJrY7ayMCWKn7R95Bj9
  then git push -u origin claude/determined-lovelace-erktyz (retry up to 4 times; if .git/index.lock exists wait and retry; on rejection: git fetch origin claude/determined-lovelace-erktyz && git merge --no-edit FETCH_HEAD, then push). Never force-push, never rebase.`

const OUT = { type: 'object', properties: {
  summary: { type: 'string' },
  items: { type: 'array', items: { type: 'object', properties: {
    id: { type: 'string' }, decision: { type: 'string' }, where: { type: 'string' }, step: { type: 'string' } },
    required: ['id', 'decision', 'where', 'step'] } },
  openForUser: { type: 'array', items: { type: 'string' } },
  docsChanged: { type: 'array', items: { type: 'string' } },
  commit: { type: 'string' }, hashOk: { type: 'boolean' } },
  required: ['summary', 'items', 'openForUser', 'docsChanged', 'commit', 'hashOk'] }
const VER_OUT = { type: 'object', properties: {
  verdict: { type: 'string', enum: ['pass', 'pass_with_issues', 'fail'] },
  findings: { type: 'array', items: { type: 'object', properties: {
    id: { type: 'string' }, severity: { type: 'string', enum: ['blocking', 'minor'] }, where: { type: 'string' }, problem: { type: 'string' }, fix: { type: 'string' } },
    required: ['id', 'severity', 'where', 'problem', 'fix'] } } },
  required: ['verdict', 'findings'] }

const ARCH_TASK = `${CONTEXT}

ROLE: LEAD ARCHITECT. Rule on every synthesis item routed to the architect, with reasons and evidence, and route each decision to the step that builds it.
Items (read each in ${SYN} §4-§6.1, then the sources it cites, ARCH, MATH, the DOL spec ${APEX}/APEX_DOL_SPECIFICATION.md, and the .pine read-only):
- EP-1: the R-106 item 5 tooltip sentence on E3 H1b must state what H1b actually tested (read E3 §A.1 yourself). Amend R-106 item 5's verbatim text and the S17 card that copies it; keep VALIDATION_PLAN's VP-H3 exact-match clause in mind (tell the VP owner, below, which DEV text must follow).
- EP-2: visible honesty words in the Clean DOL label vs correcting ARCH §23.1's R-6/R-13 notes. Decide one, consistent with the user's "DOL only" clean view; route to S17.
- EP-8 (agent 09 decision 10): hide the DOL target on non-standard charts or keep it with a warning. Decide with the Pine manual facts agent 09 cites; route to S17.
- EP-9 (agent 09 decision 9): R7 intrabar coverage without calc_bars_count. Decide (const calc_bars_count on R7 with an L-LBI exception, or a recorded APPROX/EXACT class in T5, plus a coverage probe on the user checklist); route to S20 and the T5 tools, and to the S16 milestone tools if they read R7.
- EP-3, EP-6, EP-7, EP-10: confirm they are on the right cards (S17/S18/S20) with exact text; add them where missing.
- EP-12: ARCH §16.5 size estimate → the measured size; S20 header re-count.
- EP-14: ARCH §3.1 row 16 (drop M10 from M16's inputs, as R-86 ruled). EP-15: the roll-marker sentence precision, and whether a data-quality text says "use a back-adjusted continuous chart".
- X19: RVOL slot definition (ARCH R-33 30-minute home-zone slots vs atlas 08/E10 per-bar slots): confirm the engine rule and how research numbers must be quoted.
- CR-4: agent 05 §7 C ("blocks ≥ 4H") at a user-set W_cal below the default — S12 now adds a Custom W_cal input (5,000-20,000). Check the block arithmetic for W_cal below H_WCAL on the timeframes the plan supports; if the input range or block size needs a rule, write it and carry the code change to S16 (S12 is being built now).
- X18: lint_apex.sh's header still says L-WORDS blocks from S15 and the plan says S16: put a one-line tools item on the S16 card.
- Any other synthesis row marked for the architect (O-D or O-P with owner "Architect") that is not listed here: rule on it too.
Write rulings as ARCH §20.2 R-107, R-108, … (next free numbers; dated 2026-12-17), each with the decision, reason, evidence, the step that builds it, and "no new number" or the cited source of every number. Update the routed cards (S16-S20) and BUILD_PLAN §1/§2 if needed. Mark each synthesis row you closed (a short "→ R-1xx" note in ${SYN} §5/§6.1, small edits). Commit ("APEX Phase 3c: architect rulings R-107+ on the synthesis residuals") and push.
In items, list EVERY item with its decision, where it is written, and the step that builds it. In summary, list exactly which VALIDATION_PLAN texts must change because of your rulings (for the VP owner).`

const KB_TASK = `${CONTEXT}

ROLE: KNOWLEDGE-BASE OWNER, citation and durability pass (synthesis §6.1 residuals CR-6, CR-7, X13; README known gaps).
- CR-6: for each citation listed in CR-6 (Lee & Ready wording; Huth & Abergel venue; Chordia et al. 2005 table; Kupiec issue number; Diebold-Mariano last page; the Kurth et al. 2026 break year and figures; Marshall, Cahan & Cahan 2008; Ge & Liu authors; arXiv/SSRN items seen only in search results; the Gu, Kelly & Xiu figure; the Bouchaud pages; Hosking's primary record), verify it with GENERIC web searches (paper title / author names only) and fix the KB text: confirmed (with venue, volume, issue, pages, year), corrected, or marked "unverified" with what is missing. Never invent bibliographic data.
- X13: audit the [PR] tag meaning KB-wide (what [PR] stands for per the spec / KB conventions) and fix misuses.
- CR-7: make the evidence durable. Find KB checks that read data or docs only present in a scratchpad or /tmp (e.g. the i2 check needing --data-root, the Pine docs mirror): copy small inputs into the repo under the folder's checks/ (or data/), or record exact provenance and a regeneration command; update the check and its .out.txt only if the output is unchanged (diff it).
- Re-sync the README index word counts if you change documents.
Touch only files under ${KB} except 33_VALIDATION, 36_APEX_ARCHITECTURE and 00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md. Commit ("APEX Phase 3c: KB citation and durability pass") and push.`

const VP_TASK = (rule) => `${CONTEXT}

ROLE: VALIDATION-PLAN OWNER (pre-registration). No Phase 6 run has been made; everything you write is pre-registered.
Architect rulings just made (JSON): ${JSON.stringify(rule).slice(0, 9000)}
Do:
1. Append dated DEV entries (next free numbers) to ${VP} for: the synthesis's V-1 … V-15 (read ${SYN} §5.4 and the sources each cites); CR-1 (breakout-volume hold-out; ES VWAP band coverage); CR-2 (prequential per-chart sigma scale for F-34, agent 04 §16 item 6); CR-3 (VR1 at 15m); EP-11 (no K4 "%" in release wording until P6-P1 passes and a real-stream false-label rate is reported); and every VALIDATION_PLAN text the architect's rulings change (e.g. VP-H3's exact tooltip sentence after EP-1). Each entry quotes the frozen or earlier-DEV text it changes, states the new text, reason, UTC time, and results seen (none for Phase 6). Group related items in one entry where natural; do not weaken any existing test or threshold; adding tests is allowed. Check the frozen hash after every edit.
2. CR-5: ${APEX}/APEX_TESTS/phase6/DATA_TOUCH.md (VP-0b) — add the LD checks' scan roots to the audit scope; re-run ${APEX}/APEX_TESTS/phase6/data_touch_audit.py if it supports it and record the result honestly.
3. EP-16 (MATH owner): put the QM1/QM4 figures and the CME 1h Approaching/ETA50 bias notes into ${MATH} F-28/F-32/F-35 and EX-06 (and KB15 if it lacks them), each number cited to its check output; fix the MATH §A4 "50/deff independent outcomes" wording (07-D15).
4. Update ${RECON} only if a row's status changes (small edit).
Commit ("APEX Phase 3c: pre-registered deviations and MATH notes") and push.`

phase('Rule')
const [rule, kb] = await parallel([
  () => agent(ARCH_TASK, { label: 'architect:residuals', phase: 'Rule', schema: OUT }),
  () => agent(KB_TASK, { label: 'kb:citations-durability', phase: 'KB', schema: OUT }),
])
if (!rule) log('Architect returned nothing; the VP owner works from the synthesis alone')
if (!kb) log('KB pass returned nothing')

phase('VP')
const vp = await agent(VP_TASK(rule || { note: 'architect failed; work from the synthesis' }), { label: 'vp:deviations', phase: 'VP', schema: OUT })

phase('Verify')
const LENSES = [
  { key: 'rulings-vp', fixTarget: 'ARCH / BUILD_PLAN S16-S20 / VALIDATION_PLAN appended DEV / MATH / DATA_TOUCH',
    text: `LENS: RULINGS AND PRE-REGISTRATION. Check the architect's R-107+ (commit ${rule ? rule.commit : 'n/a'}) and the VP owner's DEV entries (commit ${vp ? vp.commit : 'n/a'}):
- every routed synthesis item (EP-1/2/3/6/7/8/9/10/12/14/15, X18, X19, CR-4, and every V-n, CR-1/2/3/5, EP-11, EP-16) is decided with evidence, written where it says, and carried by a named step card that can build it (S16-S20; nothing edits the S12 card or built code outside the build);
- rulings agree with R-106 and earlier rulings, ARCH text and BUILD_PLAN cards agree with each other, VALIDATION_PLAN DEV texts agree with the rulings (e.g. VP-H3's exact sentence), no test or threshold was weakened, results-seen statements are honest, the frozen hash holds (check it yourself);
- every number is cited to a file or a check output you can find (spot-check at least 10); EP-5 and EP-13 were left to the user.` },
  { key: 'kb-index-synthesis', fixTarget: 'files under apex/APEX_KNOWLEDGE_BASE (not 33_VALIDATION or 36_APEX_ARCHITECTURE)',
    text: `LENS: KNOWLEDGE BASE, INDEX AND SYNTHESIS (the verify pass Phase 3b did not run). Check:
- ${KBREADME}: every listed file exists, word counts match \`wc -w\` (POSIX locale), the 40 folders are all present and non-empty, known gaps are accurate;
- ${SYN}: spot-check at least 15 claims (disagreement rows, X-items, EP/V proposals, numbers) against the documents and checks they cite; its routing statuses reflect the Phase 3c rulings now made (→ R-1xx notes);
- the KB pass (commit ${kb ? kb.commit : 'n/a'}): citations it confirmed or corrected are right (re-search a sample of at least 6 with GENERIC queries), nothing invented; the CR-7 durability changes keep every check's output identical (run at least 5 KB checks and diff with their .out.txt).` },
]
const ctxJson = JSON.stringify({ rule, kb, vp }).slice(0, 12000)
const res = await pipeline(LENSES,
  L => agent(`${CONTEXT}

ROLE: INDEPENDENT VERIFIER (you wrote none of it). Do NOT edit repository files (scratch copies outside the repo are fine). Results of the writers (JSON): ${ctxJson}
${L.text}
Be adversarial; report only real problems with evidence and a concrete fix. Return the structured verdict.`, { label: `verify:${L.key}`, phase: 'Verify', schema: VER_OUT }),
  (v, L) => (v && v.findings.length) ? agent(`${CONTEXT}

ROLE: FIXER for the "${L.key}" verifier. Findings (JSON): ${JSON.stringify(v.findings).slice(0, 15000)}
For EACH finding: check it against the documents (and the .pine read-only); fix it if real, in ${L.fixTarget} only, following the hard rules (VALIDATION_PLAN: appended DEV entries or an amendment of a DEV entry written in this same Phase 3c pass; check the hash); if it is not real, say why with evidence. Commit ("APEX Phase 3c: ${L.key} verifier fixes") and push. In items, give one row per finding (id, decision fixed/not real, where, step).`, { label: `fix:${L.key}`, phase: 'Verify', schema: OUT }).then(f => ({ verdict: v, fix: f })) : { verdict: v, fix: null })

return {
  rule: rule ? { commit: rule.commit, summary: rule.summary.slice(0, 2500), items: rule.items, openForUser: rule.openForUser } : null,
  kb: kb ? { commit: kb.commit, summary: kb.summary.slice(0, 1500) } : null,
  vp: vp ? { commit: vp.commit, summary: vp.summary.slice(0, 2000), hashOk: vp.hashOk } : null,
  verify: res.map((r, i) => r ? { lens: LENSES[i].key, verdict: r.verdict ? r.verdict.verdict : 'none', findings: r.verdict ? r.verdict.findings.length : 0, fixCommit: r.fix ? r.fix.commit : null, fixItems: r.fix ? r.fix.items : [] } : { lens: LENSES[i].key, verdict: 'none' }),
}
