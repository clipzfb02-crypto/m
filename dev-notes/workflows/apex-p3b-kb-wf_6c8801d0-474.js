export const meta = {
  name: 'apex-p3b-kb',
  description: 'APEX ∞ Phase 3b: architect rulings on the round-2 critic issues; fill the 19 empty knowledge-base folders (A-K template); write the 10 specialist agent deliverables; adversarial verification in pairs; lead-architect synthesis and KB index; completeness critic',
  phases: [
    { title: 'Rule', detail: 'architect rulings on the SUT-R round-2 critic archIssues' },
    { title: 'Write', detail: '6 KB folder groups + 10 agent deliverables' },
    { title: 'Verify', detail: 'one adversarial verifier per pair of written items' },
    { title: 'Synthesis', detail: 'lead architect synthesis, KB index, spec reconciliation status' },
    { title: 'Critic', detail: 'completeness critic and fixes' },
  ],
}

const DATE = (args && args.date) || '2026-12-11'
const REPO = '/home/user/m'
const APEX = `${REPO}/apex`
const KB = `${APEX}/APEX_KNOWLEDGE_BASE`
const AGENTS_DIR = `${KB}/00_PROJECT_CONSTITUTION/agents`
const ATLAS = `${APEX}/MARKET_KNOWLEDGE_BASE`
const EXP = `${APEX}/research/experiments`
const STUDY = `${REPO}/dev-notes/study`
const TEAM = `${APEX}/research/team`
const SPEC = `${REPO}/dev-notes/brief/APEX_INFINITY_SPEC.md`
const ARCH = `${APEX}/APEX_ARCHITECTURE.md`
const VP = `${KB}/33_VALIDATION/VALIDATION_PLAN.md`

const CONTEXT = `PROJECT: APEX ∞ (git repo ${REPO}, branch claude/determined-lovelace-erktyz). Governing spec: ${SPEC} (Part XXII §30 ten research agents; Part XXIII §31 the 40-folder knowledge base and the A-K documentation template; §1.3 evidence levels 1-5). Control document: ${KB}/00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md. This is PHASE 3b: consolidate research that already exists into the knowledge base and the ten agent deliverables. A separate build workflow is editing apex/APEX_ULTIMATE.pine, apex/APEX_TESTS/phase5/** and appending to apex/APEX_TESTS/phase5/STEP_LOG.md at the same time: NEVER edit those, and never edit indicators/dol_engine.pine.

SOURCES ON DISK (read before writing; cite by path and section):
- Verified knowledge atlas (18 docs + methodology matrix, red-teamed): ${ATLAS}/ (00_METHODOLOGY_OBJECTIVITY_MATRIX.md, 01_market_mechanics … 18_pine_v6_implementation.md). The atlas STAYS where it is: frozen pre-registrations, hashes and many documents cite these paths. Do not move, rename or edit atlas files. KB documents index, synthesise and extend them; they do not copy them.
- Pre-registered experiments on real data: ${EXP}/E1 … E17 reports (and their code/outputs under apex/validation/). Existing KB track documents (K1-K8) in ${KB}/01,02,04,16-19,21,23-27,29,31-33,35 folders.
- DOL research study: ${STUDY}/ and lens reports in ${TEAM}/*.final.md.
- Architecture and maths: ${ARCH} (incl. §20 errata and rulings R-1…R-94), apex/APEX_MATHEMATICS.md, apex/APEX_DOL_SPECIFICATION.md, apex/APEX_FORECASTING_SPECIFICATION.md, apex/APEX_FEATURE_REGISTRY.md, apex/APEX_DATA_LIMITATIONS.md, ${KB}/36_APEX_ARCHITECTURE/ (BUILD_PLAN, EVIDENCE_LEDGER, DOL_V2_MIGRATION), ${VP}.
- Inventory: apex/research/WORKSPACE_INSPECTION.md, DATA_CATALOG.md, OFFLINE_TOOLCHAIN.md.

QUALITY RULES (from the spec; non-negotiable):
- Every major topic follows the A-K template: A Concept, B Foundation, C Mechanism, D Mathematics, E Data, F Implementation, G Reliability, H Failure, I Validation, J APEX integration (name the module M01-M26 or say "not used, because…"), K Sources.
- Real knowledge only: definitions, equations, worked examples, measured results, implementation implications, limitations. No filler, no padding to a length. Prefer cross-references to repeating text that exists elsewhere.
- Never invent a source. External citations must be ones you can name precisely (author, year, title, venue or official URL). Label each source class: peer-reviewed / official documentation / educational / practitioner hypothesis. If you cannot verify a citation, drop it or mark it "unverified".
- Never claim a test you did not run. Numbers come from an experiment report, a KB track or the atlas, with the tag (e.g. [E6], [K1-T3], [atlas 03 §F05]); or you run a small check yourself and say exactly what you ran (code under ${KB}/<folder>/checks/ or a scratch dir, with the command).
- Tag every claim's evidence level 1-5 (spec §1.3). Level-5 items are hypotheses, never facts.
- Never silently disagree on a fundamental definition: where your reading differs from ${ARCH} / the DOL spec / the atlas, state both and which governs (the architecture governs the engine).
- Web research is allowed only to verify or fill a real gap. Search queries must be GENERIC: never include personal information, the repository name, or the product names (APEX, DOL Engine). Do not copy any vendor's branding, and never copy other scripts' code.
- Plain, precise English. Markdown. Tables where they help.

GIT: commit only the files you created or changed (git add <paths>; git commit -m "<msg>" -- <paths>), never git add -A, never reset, stash or rebase others' work. Commit message ends with exactly these two lines:
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01LHSxJrY7ayMCWKn7R95Bj9
Then git push -u origin claude/determined-lovelace-erktyz (retry up to 4 times with backoff; if rejected because the remote moved: git fetch origin claude/determined-lovelace-erktyz && git merge --no-edit FETCH_HEAD, then push). Never put a model name in a file or commit.`

const WRITE_OUT = { type: 'object', properties: {
  item: { type: 'string' }, files: { type: 'array', items: { type: 'string' } }, words: { type: 'integer' },
  topics: { type: 'array', items: { type: 'string' } }, experimentsCited: { type: 'array', items: { type: 'string' } },
  externalSources: { type: 'integer' }, checksRun: { type: 'array', items: { type: 'string' } },
  definitionConflicts: { type: 'array', items: { type: 'string' } }, gaps: { type: 'array', items: { type: 'string' } },
  commit: { type: 'string' }, notes: { type: 'string' } },
  required: ['item', 'files', 'words', 'topics', 'experimentsCited', 'externalSources', 'checksRun', 'definitionConflicts', 'gaps', 'commit', 'notes'] }
const VER_OUT = { type: 'object', properties: {
  items: { type: 'array', items: { type: 'object', properties: {
    item: { type: 'string' }, verdict: { type: 'string', enum: ['pass', 'pass_with_fixes', 'fail'] },
    checked: { type: 'array', items: { type: 'string' } }, fixes: { type: 'array', items: { type: 'string' } }, residual: { type: 'array', items: { type: 'string' } } },
    required: ['item', 'verdict', 'checked', 'fixes', 'residual'] } },
  commit: { type: 'string' }, summary: { type: 'string' } },
  required: ['items', 'commit', 'summary'] }
const RULE_OUT = { type: 'object', properties: {
  rulings: { type: 'array', items: { type: 'string' } }, dev: { type: 'string' }, followUps: { type: 'array', items: { type: 'string' } },
  commit: { type: 'string' }, summary: { type: 'string' } },
  required: ['rulings', 'dev', 'followUps', 'commit', 'summary'] }
const SYN_OUT = { type: 'object', properties: {
  files: { type: 'array', items: { type: 'string' } }, disagreements: { type: 'array', items: { type: 'string' } },
  kbWords: { type: 'integer' }, emptyFolders: { type: 'array', items: { type: 'string' } }, commit: { type: 'string' }, summary: { type: 'string' } },
  required: ['files', 'disagreements', 'kbWords', 'emptyFolders', 'commit', 'summary'] }
const CRIT_OUT = { type: 'object', properties: {
  missing: { type: 'array', items: { type: 'string' } }, fixed: { type: 'array', items: { type: 'string' } },
  residual: { type: 'array', items: { type: 'string' } }, commit: { type: 'string' }, summary: { type: 'string' } },
  required: ['missing', 'fixed', 'residual', 'commit', 'summary'] }

// ---------- Rulings on the SUT-R round-2 critic's architecture issues ----------
const ARCH_ISSUES = `1. VALIDATION_PLAN (frozen): R-67's offset 20,000 cannot run on ES 5m (16,786 bars) or NQL 1h (17,488 bars). At 5,000 / 5,003 those sets meet W_cal + H + 513 = 10,573 bars, but DEV-48's K4 identity needs 2·W_cal + H + 513 = 20,573 bars before the tail, so K4 is NOT RUN there and the checker returns INCOMPLETE. Only BTC 1h (86,469 bars) runs every offset with K4. State which offsets bind on which data set.
2. The S20 probe (apex_probe.pine / contracts/apex.json) must export η*+, η*-, the engine flag and ETA50 per side (titles etaStarUp / etaStarDn / engine / eta50Up / eta50Dn, or a --title-map), and the R-93 tuples flattened per apex/APEX_TESTS/phase6/tools/README.md "Probe export contract"; without them --ring on and R-67 P/U raise an input error on SUT-P.
3. R-93 sets the same-print window to [wT0, wT1) for STF/HTF pivots and HTF FVGs, and SUT-R now uses it. If the Pine engine keeps formT + tfSec, the two differ wherever a row bar is not tfSec long: parity class (d) until fixed. Check apex/APEX_ULTIMATE.pine READ-ONLY (grep the same-print / merge window code) and say what the build must change and in which step.
4. First touch is not exported by SUT-R; ARCH §8.5 evaluates it on the last bar only. DEV-53 judges it through the target and distance verdicts on the last bar. Confirm whether any field comparison is required.
5. Reading SP-31 of the checker: ETA50's "otherwise identical" is gated as an identity breach even inside 2·H. Confirm or correct.
6. R-94 C2 needs the prior cell's static clause (asset class / TF / H). The checker reads it from --prior-static, meta.priorStatic or an exported priorCell and fails closed when unknown. Should the SUT-P probe export priorCell?
7. Reading SP-34: DOL §9's tv9_fix count differs from raw only when the ranked value is not itself in the ring; the own slot always is, so a C1/C4 raw/tv9 split can arise only from a slot whose presence differs (reported as class (c), never attributed). Should R-94 state this?`

phase('Rule')
const rulingP = agent(`${CONTEXT}

ROLE: ARCHITECT. Rule on the seven architecture issues raised by the SUT-R round-2 completeness critic (its full report is the last result in /root/.claude/projects/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/subagents/workflows/wf_a82c5339-cef/journal.jsonl; the checker is apex/APEX_TESTS/phase6/tools/start_point_check.py and its README; SUT-R is apex/APEX_TESTS/phase6/ref/):
${ARCH_ISSUES}
Read ${ARCH} §20.2 (R-24, R-61, R-65, R-67, R-68, R-93, R-94 especially), ${VP} DEV-48, DEV-50, DEV-52, DEV-53 and the BUILD_PLAN cards S11-S20. Decide each on the merits: fail-closed, checkable offline, no loophole fitted to one dataset, no new number unless forced (then say why). Write new rows R-95 onward in the ARCH §20.2 rulings table (same style, dated ${DATE}; add "see R-xx" to any row they complete). The frozen VALIDATION_PLAN changes only through a new dated DEV entry (next free number after DEV-53; same Old/New/Reason/Time/Results-seen format; re-check that the frozen prefix still matches prereg.sha256). Where a ruling creates build work (issue 3, issue 2, issue 6), add a one-sentence citation to the owning BUILD_PLAN card (the next unbuilt step that owns it; the build is currently on S10, so S11 or later) so the step's carry-forward brief picks it up. Do NOT edit STEP_LOG.md, the .pine or any phase5 file. Commit only ARCH, VALIDATION_PLAN and BUILD_PLAN ("APEX Phase 6 prep: architect rulings R-95+ on SUT-R round-2 issues") and push.
Return: each ruling in one or two lines, the DEV number, the build follow-ups with their owning step, the commit.`, { label: 'rule:round2-issues', phase: 'Rule', schema: RULE_OUT })

// ---------- Work items ----------
const KB_GROUPS = [
  { key: 'kb-micro-exec-volume', folders: ['03_MARKET_MICROSTRUCTURE', '22_EXECUTION', '11_VOLUME_ANALYSIS'],
    src: `atlas 02_market_microstructure, 16_futures_execution, 17_risk_transaction_costs, 08_volume_vwap; experiments E10, E12; study/team orderflow_micro; KB 02_EXCHANGE_MECHANICS, 21_RISK_MANAGEMENT (cross-reference, do not repeat)` },
  { key: 'kb-liquidity-ict-wyckoff', folders: ['07_LIQUIDITY_THEORY', '08_ICT_AND_SMC', '09_WYCKOFF'],
    src: `atlas 03_liquidity_theory, 05_ict_smc, 06_wyckoff, 00_METHODOLOGY_OBJECTIVITY_MATRIX; experiments E3, E6, E7; team ict_liq, ict_pd, ict_struct, ict_time, bias_dol; apex/APEX_DOL_SPECIFICATION.md (governs the engine's definitions)` },
  { key: 'kb-auction-structure-pa', folders: ['05_AUCTION_THEORY', '06_MARKET_STRUCTURE', '10_PRICE_ACTION'],
    src: `atlas 07_auction_market_theory, 04_market_structure, 14_multi_timeframe; experiments E7, E2, E16; team amt_profile, price_action, classic_levels, academic_sr` },
  { key: 'kb-vol-momentum-intermarket-session', folders: ['12_VOLATILITY', '13_MOMENTUM_AND_TREND', '28_INTERMARKET', '30_SESSION_RESEARCH'],
    src: `atlas 09_volatility, 10_momentum, 15_intermarket, 14_multi_timeframe; experiments E4, E8, E9, E11; team ict_time, asset_specific, quant_pot; KB 17_TIME_SERIES (GARCH/EWMA: cross-reference)` },
  { key: 'kb-stats-prob-forecast', folders: ['14_STATISTICS', '15_PROBABILITY', '20_FORECASTING'],
    src: `atlas 11_statistical_mathematics, 13_probability_calibration, 12_forecasting; experiments E1, E5, E15, E17; team calib_ml, quant_pot; KB 16_ECONOMETRICS, 17_TIME_SERIES, 18_INFORMATION_THEORY, 19_MACHINE_LEARNING (cross-reference); apex/APEX_FORECASTING_SPECIFICATION.md` },
  { key: 'kb-pine-experiments-failure-audit', folders: ['34_PINE_SCRIPT_V6', '37_EXPERIMENTS', '38_FAILURE_ANALYSIS', '39_FINAL_AUDIT'],
    src: `34: atlas 18_pine_v6_implementation, experiment E14, team pine_eng, apex/research/OFFLINE_TOOLCHAIN.md, the Phase 5 lints and step gates (read-only). 37: an index of every experiment E1-E17 and KB track K1-K8 with question, data, pre-registration hash, verdict, what entered the engine, and the path to code/outputs (read each report; do not re-run). 38: failure analysis from the DOL v2 overhaul findings, the red-team/stress suite E13, ARCH §20 errata and rulings R-1…R-94 (lessons: what failed, why, what rule now prevents it). 39: an honest FINAL_AUDIT plan/index only: Phase 6 validation and Phase 7 delivery have not run, so state status as pending and list exactly what the final audit will check (spec Part XXIX deliverables, 60 red-team tests, repaint audit) and where each result will land; claim nothing as done that is not done` },
]
const AGENTS = [
  { n: '01', file: '01_FINANCIAL_MARKET_FOUNDATIONS.md', role: 'FINANCIAL MARKET SCIENTIST', brief: 'exchange mechanics, futures, price discovery, order types, contract structure and market participants', src: 'atlas 01, 16; KB 01, 02, 04, 23-27, 29' },
  { n: '02', file: '02_MARKET_MICROSTRUCTURE.md', role: 'MARKET MICROSTRUCTURE SPECIALIST', brief: 'order books, liquidity, bid/ask, market impact (Kyle λ, square-root, Almgren-Chriss, implementation shortfall), VPIN, execution, order flow and what OHLCV-only Pine data cannot see', src: 'atlas 02, 08, 16, 17; KB 03, 11, 22 (new this phase), 35; E10, E12; apex/APEX_DATA_LIMITATIONS.md' },
  { n: '03', file: '03_LIQUIDITY_DOL_RESEARCH.md', role: 'LIQUIDITY AND DOL SPECIALIST', brief: 'liquidity pools, BSL, SSL, structural levels, equal highs/lows, sweeps, reclaim and target ranking, as the engine now defines and tests them', src: 'atlas 03, 05; KB 07, 08 (new this phase); E3, E6, E7; APEX_DOL_SPECIFICATION.md; study reports; ARCH rulings on targets (R-15…R-23, R-62, R-67, R-93, R-94)' },
  { n: '04', file: '04_PRICE_ACTION_METHODOLOGIES.md', role: 'ICT, SMC, WYCKOFF AND AUCTION SPECIALIST', brief: 'methodology definitions, objective implementations, disputed concepts, structural patterns and auction theory; the objectivity matrix verdict for each concept', src: 'atlas 00, 04-07; KB 05, 06, 08, 09, 10 (new this phase); E2, E7, E16; team ict_* / amt_profile / price_action' },
  { n: '05', file: '05_QUANTITATIVE_MATHEMATICS.md', role: 'MATHEMATICS AND STATISTICS SPECIALIST', brief: 'probability, regression, statistics, econometrics, time-series analysis, information theory and uncertainty, tied to the formulas the engine uses (APEX_MATHEMATICS.md F-numbers)', src: 'atlas 11, 13; KB 14, 15 (new), 16, 17, 18; E5; APEX_MATHEMATICS.md' },
  { n: '06', file: '06_VOLATILITY_REGIME_RESEARCH.md', role: 'VOLATILITY AND REGIME SPECIALIST', brief: 'volatility estimators, trend/range classification, volatility clustering and market-state transitions, and the engine\'s M09/M10/M16 choices', src: 'atlas 09, 10; KB 12, 13 (new), 17; E4, E9; ARCH M09/M10/M16 and their rulings' },
  { n: '07', file: '07_FORECASTING_AND_MODELLING.md', role: 'QUANTITATIVE MODELLING SPECIALIST', brief: 'feature engineering, model selection, forecasting, probability calibration, machine learning and validation; why the engine ships only frozen lightweight inference; the four kinds of number', src: 'atlas 12, 13; KB 19, 20 (new), 31, 32, 33; E1, E15, E17; APEX_FORECASTING_SPECIFICATION.md; APEX_FEATURE_REGISTRY.md' },
  { n: '08', file: '08_FUTURES_EXECUTION_AND_RISK.md', role: 'FUTURES AND EXECUTION SPECIALIST', brief: 'futures, contracts, session behaviour, fees, spreads, slippage, execution and risk mathematics (EV, VaR/CVaR, Kelly, risk of ruin; informational only)', src: 'atlas 16, 17; KB 21, 22 (new), 23, 30 (new); E8, E12; ARCH risk module M22' },
  { n: '09', file: '09_PINE_SCRIPT_ENGINEERING.md', role: 'PINE SCRIPT ARCHITECT', brief: 'the official Pine Script v6 execution model, MTF / request.security behaviour and non-repainting rules, drawing objects and their limits, performance and language constraints, and the offline toolchain that checks them', src: 'atlas 18; KB 34 (new); E14; OFFLINE_TOOLCHAIN.md; the Phase 5 lints/gates (read-only); official Pine v6 documentation (verify claims against it)' },
  { n: '10', file: '10_INDEPENDENT_AUDIT.md', role: 'RED-TEAM QUANT REVIEWER', brief: 'independently challenge the project\'s assumptions, mathematics, signals, forecast logic, repainting and backtest integrity. You did not write any of it. Read the architecture, maths, DOL and forecasting specs, the evidence ledger, VALIDATION_PLAN and the current apex/APEX_ULTIMATE.pine (read-only). Find real weaknesses: untested assumptions, leakage, multiple-testing exposure, look-ahead or repaint risk, overfit thresholds, claims stronger than their evidence. Run cheap checks yourself where possible (e.g. the repo\'s repaint test or lints on a COPY in a scratch dir) and say exactly what you ran. Rank findings by severity with evidence, and say which Phase 6 test would settle each', src: 'everything; especially ARCH §20, EVIDENCE_LEDGER, VALIDATION_PLAN, E13, apex/APEX_TESTS (read-only)' },
]

const kbPrompt = g => `${CONTEXT}

ROLE: KNOWLEDGE-BASE WRITER for folders ${g.folders.join(', ')} (all currently empty).
Primary sources: ${g.src}.
For EACH folder write one substantive document ${KB}/<folder>/<FOLDER_NAME_WITHOUT_NUMBER>.md (e.g. 12_VOLATILITY/VOLATILITY.md) in the style of the existing KB documents (read ${KB}/16_ECONOMETRICS/ECONOMETRICS.md as the model: header with role and source tags, executive summary, scope and modules fed, then topics). Every major topic follows A-K. Synthesise and extend: point to the atlas section for what it already established, add what the experiments and study found since, state what is still unknown. Each document ends with a "Sources" section split by source class and a "Open questions" list. If a check of your own adds real value, put its code under ${KB}/<folder>/checks/ and report its command and output.
Commit ("APEX KB: ${g.folders.join(', ')}") and push. Return the structured result (item = "${g.key}").`

const agentPrompt = a => `${CONTEXT}

ROLE: AGENT ${a.n} — ${a.role} (spec Part XXII §30). Deliverable: ${AGENTS_DIR}/${a.file} (create the folder if missing).
Scope: ${a.brief}.
Primary sources: ${a.src}.
Write the definitive consolidated document for this role: executive summary (what is established, at which evidence level, and what the engine does with it); then each major topic in A-K form; then "Decisions for APEX" (each with the module and the evidence that supports it), "Disagreements" (with the atlas, other KB documents or the architecture, stated openly with which governs), "What remains unknown" and "Sources" by class. Consolidate, do not copy: cite KB/atlas sections and experiment tags instead of repeating them, and add the cross-cutting synthesis only this role can give. Other agents are writing the other nine deliverables and some KB folders in parallel; if a KB folder you would cite does not exist yet, cite the atlas/experiment source directly.
Commit ("APEX agent deliverable ${a.n}: ${a.file}") and push. Return the structured result (item = "agent-${a.n}").`

const ITEMS = [
  ...KB_GROUPS.map(g => ({ id: g.key, prompt: kbPrompt(g), label: `kb:${g.key}` })),
  ...AGENTS.map(a => ({ id: `agent-${a.n}`, prompt: agentPrompt(a), label: `agent:${a.n}` })),
]
// Pairs of related items, one verifier per pair.
const PAIRS = [
  ['kb-micro-exec-volume', 'agent-02'],
  ['kb-liquidity-ict-wyckoff', 'agent-03'],
  ['kb-auction-structure-pa', 'agent-04'],
  ['kb-vol-momentum-intermarket-session', 'agent-06'],
  ['kb-stats-prob-forecast', 'agent-05'],
  ['agent-07', 'agent-08'],
  ['kb-pine-experiments-failure-audit', 'agent-09'],
  ['agent-01', 'agent-10'],
]
const byId = Object.fromEntries(ITEMS.map(i => [i.id, i]))
log(`Phase 3b: ${ITEMS.length} writers in ${PAIRS.length} verified pairs, plus 1 architect, 1 synthesis, 1 critic`)

const verifyPrompt = (pair, outs) => `${CONTEXT}

ROLE: ADVERSARIAL VERIFIER. You wrote none of this. Items: ${pair.join(' and ')}.
Writers' reports (JSON): ${JSON.stringify(outs).slice(0, 7000)}
For each item, try to break it:
1. Sources: every on-disk citation resolves (path and section exist and say what is claimed); external citations are real and correctly attributed (spot-check at least 5 per document with generic web searches; drop or mark "unverified" any you cannot confirm); source classes are labelled correctly.
2. Numbers: re-check at least 8 numbers per document against the cited experiment report / atlas section / KB track; any mismatch is fixed.
3. Tests: no claim of a test that was not run; any "checks" code the writer added runs and gives the stated output (run it).
4. Evidence levels: present, and no level-5 hypothesis stated as fact.
5. Definitions: no silent disagreement with ${ARCH}, the DOL spec or the atlas on a fundamental definition; where they differ the text says so and which governs.
6. Template: every major topic has A-K; J names real modules (M01-M26) consistent with the architecture.
7. Substance: flag filler, repetition of the atlas instead of cross-reference, or a topic the scope demands that is missing; add it if small, else list it as residual.
Fix real defects in place (minimal edits), commit only the files you changed ("APEX Phase 3b verify: ${pair.join(', ')}") and push. Verdict "fail" only if an item is unfit and cannot be fixed in place.
Return the structured result.`

const pairsP = pipeline(PAIRS,
  pair => parallel(pair.map(id => () => agent(byId[id].prompt, { label: byId[id].label, phase: 'Write', schema: WRITE_OUT }))),
  (outs, pair) => agent(verifyPrompt(pair, (outs || []).map((o, i) => o || { item: pair[i], failed: true })), { label: `verify:${pair.join('+')}`, phase: 'Verify', schema: VER_OUT })
    .then(v => ({ pair, writers: outs, verify: v })))

const [ruling, pairResults] = await parallel([() => rulingP, () => pairsP])
const written = (pairResults || []).filter(Boolean)
const failedWriters = written.flatMap(p => (p.writers || []).map((w, i) => w ? null : p.pair[i])).filter(Boolean)
if (failedWriters.length) log(`Writers with no result: ${failedWriters.join(', ')}`)

phase('Synthesis')
const synth = await agent(`${CONTEXT}

ROLE: LEAD ARCHITECT (spec §30: "The lead architect must synthesize all results").
Writers and verifiers (JSON): ${JSON.stringify(written.map(p => ({ pair: p.pair, writers: (p.writers || []).map(w => w && { item: w.item, files: w.files, words: w.words, conflicts: w.definitionConflicts, gaps: w.gaps }), verify: p.verify && p.verify.items.map(x => ({ item: x.item, verdict: x.verdict, residual: x.residual })) }))).slice(0, 14000)}
Architect rulings (JSON): ${JSON.stringify(ruling || {}).slice(0, 2500)}
1. Read the ten agent deliverables in ${AGENTS_DIR}/ and write ${AGENTS_DIR}/00_LEAD_ARCHITECT_SYNTHESIS.md: what the ten agree on; every disagreement between agents, or between an agent and the architecture/atlas, with the resolution and which document governs; what changes for the engine (if anything: as proposals with evidence, routed to the owning BUILD_PLAN step; you may not change the architecture's rules here) and what stays a research question.
2. Write ${KB}/README.md: the KB index. For each of the 40 folders: its documents with word counts and one-line scope, the atlas docs it indexes, its experiments, and status. State plainly that the atlas stays at ${ATLAS}/ (cited by frozen pre-registrations) and that the KB indexes and extends it. List any folder still empty with the reason.
3. Update the status rows for spec items 30 and 31 in ${KB}/00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md (honestly: done only where the file exists and was verified).
Commit only these three files ("APEX Phase 3b: lead architect synthesis and KB index") and push. Return the structured result.`, { label: 'synthesis', phase: 'Synthesis', schema: SYN_OUT })

phase('Critic')
const critic = await agent(`${CONTEXT}

ROLE: COMPLETENESS CRITIC for Phase 3b. You wrote none of it.
Synthesis (JSON): ${JSON.stringify(synth || {}).slice(0, 4000)}
Verifier residuals (JSON): ${JSON.stringify(written.map(p => p.verify && p.verify.items.map(x => ({ item: x.item, verdict: x.verdict, residual: x.residual })))).slice(0, 5000)}
Ask what is missing: a spec §30 role scope item not covered; a §31 folder empty or thin; an A-K slot left blank on a major topic; an experiment (E1-E17) or KB track (K1-K8) that no document cites; a verifier residual left open; an external source never verified; a definition conflict not resolved in the synthesis; the README index out of date. Check by reading, not by trusting the reports (count A-K headings, grep citations, run any checks/ code). Fix what you can in place (minimal, sourced), commit only the files you changed ("APEX Phase 3b: completeness fixes") and push. List what remains with the owner who should do it.
Return the structured result.`, { label: 'critic:p3b', phase: 'Critic', schema: CRIT_OUT })

return {
  ruling: ruling ? { rulings: ruling.rulings, dev: ruling.dev, followUps: ruling.followUps, commit: ruling.commit } : 'failed',
  pairs: written.map(p => ({ pair: p.pair, words: (p.writers || []).map(w => w ? w.words : null), commits: (p.writers || []).map(w => w ? w.commit : null),
    verify: p.verify ? p.verify.items.map(x => ({ item: x.item, verdict: x.verdict, residual: x.residual.slice(0, 4) })) : 'failed' })),
  synthesis: synth ? { files: synth.files, kbWords: synth.kbWords, emptyFolders: synth.emptyFolders, disagreements: synth.disagreements.slice(0, 10), commit: synth.commit } : 'failed',
  critic: critic ? { fixed: critic.fixed.slice(0, 10), residual: critic.residual.slice(0, 10), commit: critic.commit } : 'failed',
}