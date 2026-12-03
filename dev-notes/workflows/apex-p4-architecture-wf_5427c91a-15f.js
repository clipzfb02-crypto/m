export const meta = {
  name: 'apex-p4-architecture',
  description: 'APEX ∞ Phase 4: evidence ledger → 3 independent architecture drafts → judge panel → lead-architect synthesis + specification documents → red-team review',
  phases: [
    { title: 'Evidence', detail: 'one ledger of every candidate feature with its tested verdict' },
    { title: 'Drafts', detail: 'three independent architecture drafts (Pine-first, quant-first, trader-first)' },
    { title: 'Judge', detail: 'quant, Pine engineer and trader/red-team judges score the drafts' },
    { title: 'Synthesis', detail: 'lead architect writes the architecture; specialists write the specs' },
    { title: 'Red-team', detail: 'maths/statistics and Pine-feasibility reviewers check and correct' },
  ],
}

const SP = '/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad'
const REPO = '/home/user/m'
const APEX = `${REPO}/apex`
const KB = `${APEX}/APEX_KNOWLEDGE_BASE`
const ATLAS = `${APEX}/MARKET_KNOWLEDGE_BASE`
const EXP = `${APEX}/research/experiments`
const ARCH = `${KB}/36_APEX_ARCHITECTURE`
const DRAFTS = `${ARCH}/drafts`
const SPEC_INF = `${REPO}/dev-notes/brief/APEX_INFINITY_SPEC.md`
const SPEC_ULT = `${REPO}/dev-notes/brief/APEX_ULTIMATE_SPEC.md`

const CONTEXT = `PROJECT: APEX ∞, an honest, evidence-driven universal Draw-on-Liquidity and market-intelligence indicator in TradingView Pine Script v6. You are on the Phase 4 (architecture) team.

GOVERNING SPECS: ${SPEC_INF} (APEX ∞, governs) and ${SPEC_ULT} (earlier, still in force where not overridden). Read APEX ∞ Parts I, XIII-XVIII, XXV-XXVII and the deliverable list in Part XXIX.
Control document: ${KB}/00_PROJECT_CONSTITUTION/SPEC_RECONCILIATION.md.

EVIDENCE (read; do not re-run):
- Experiments ${EXP}/E1..E17*.md (pre-registered, real data). Each may end with "## Red-team verification (R10)". Some verifications are still pending: treat unverified results as provisional and flag the decisions that depend on them.
- Knowledge atlas ${ATLAS}/*.md and the APEX ∞ knowledge base ${KB}/*/ (each doc has recommendations).
- Workspace inspection ${APEX}/research/WORKSPACE_INSPECTION.md (DOL v2 inventory; PRESERVE/REWORK/DROP; 15 user-preference conflicts).
- Data catalog ${APEX}/research/DATA_CATALOG.md; offline toolchain ${APEX}/research/OFFLINE_TOOLCHAIN.md; Pine prototypes in ${APEX}/research/prototypes/ if present.
- The production base: ${REPO}/indicators/dol_engine.pine. This is DOL Engine v2 after a verified 46-fix overhaul; it passes pinescript-v6-validator with 0 errors. The pre-overhaul original is in ${APEX}/legacy/.
- The Pine v6 docs mirror: ${SP}/docsrc/.

HEADLINE RESULTS (verify in the reports; do not rely on this summary alone):
- E1: no forward-path method beats a zero-drift random walk out of sample. Only uncertainty (volatility-tercile empirical residual quantiles, W >= 25·H) is estimable honestly.
- E3/E4/E15: target reach is explained by distance in ATR (concave in log distance) and the volatility regime. A HEUR2-type surface (distance spline + ln(ATR14/ATR100) + side) is the best probability model. The raw driftless PoT is over-confident (slope 0.51-0.73). Probability labels are allowed only after calibration gates pass; otherwise show "Draw Score".
- E6: sweep and lifecycle subtypes are bookkeeping with no directional content. Universal parameters: N=3, K=3, M=11, approach d50 = 0.33·H^0.57 ATR.
- E7: structure has no directional value; fractal swing levels hold about 2 pp more than geometry.
- E9: trend/momentum features hold about 2.6 dimensions and carry zero directional weight.
- E10: volume has no directional value.
- E12: tradeability = cost-to-risk CRR = c/S (OK < 0.05, MARGINAL 0.05-0.10, POOR >= 0.10), a permission only; event windows and weekend gaps are quantified.
- E16: no setup beats random after costs.
- E15: no ML model is justified.
- E2, E8, E11, E13, E14, E17: read their reports.

USER DECISIONS (binding):
1. BUY/SELL markers are "rare + qualified": markers appear only when the liquidity draw, volatility and cost checks all line up; NEUTRAL most of the time; each marker states its tested track record. Nothing claims an edge that was not measured.
2. Default chart: clean (one marker type, one forward path, minimal DOL info). The bias table is OFF by default. Add a 1-click preset ("Classic DOL look") that restores the old look: a "Timeframe | Bias" table D/4H/1H, ONE dashed neon target zone with a glow core, a dashed tether to the label "Target: <type> / <Draw Score or calibrated PoT>", and dark-green iFVG boxes.
3. Marker colours: green/red by default; blue/red as a setting.

HONESTY RULES:
- Every displayed number is typed: K1 feature score, K2 rank, K3 uncalibrated model estimate, K4 calibrated probability, R realised rate.
- Every output carries its evidence level (L1-L5).
- Level-5 ideas are never shown as fact.
- No fabricated probabilities, order flow or edges.
- Remove features that failed; consolidate duplicates.
- When the evidence is weak, stay NEUTRAL.

PINE REALITY:
- Must compile in v6 and run within TradingView limits (request calls, loop and time limits, drawing-object limits, compiled size).
- Non-repainting: confirmed-bar logic; HTF reads via [1] + lookahead_on; no backdated pivots.
- Preserve valuable DOL v2 logic where the evidence supports it.`

const TYPED = { type: 'object', properties: {
  files: { type: 'array', items: { type: 'string' } }, summary: { type: 'string' },
  decisions: { type: 'array', items: { type: 'string' } }, openQuestions: { type: 'array', items: { type: 'string' } } },
  required: ['files', 'summary', 'decisions', 'openQuestions'] }

// ---------- Evidence ledger ----------
phase('Evidence')
const ledger = await agent(`${CONTEXT}

ROLE: EVIDENCE CLERK (lead architect's assistant). Build ${ARCH}/EVIDENCE_LEDGER.md: the single source of truth that every later step uses.
1. One table row per candidate feature, concept or module from both specs and DOL v2 (aim for completeness, 100+ rows). Columns:
   feature | spec section | DOL v2 status (exists / partial / missing, with line ref) | tested? (experiment id and finding id, or atlas doc) | result (with key numbers and n) | R10 verification status (verified / with corrections / pending) | evidence level L1-L5 | DECISION (CORE / CONTEXT-ONLY (display or reason code, zero weight) / OPTIONAL-OFF / EXCLUDE) | rationale.
2. A list of CONFLICTS between sources with a recommended resolution. Examples:
   - volatility-state rule: E4 Hys-B percentile vs the R6 z-hysteresis;
   - probability-surface keying: time-of-day rows or not;
   - E3 vs E15 coefficients;
   - the user preferences vs the spec.
3. The minimal-sufficient model: what actually carries information. Spell out the exact formulas and coefficients from E3/E4/E15/E6/E12, citing the report sections.
4. "What APEX can honestly claim" and "what it cannot".
Read the reports themselves; do not invent numbers. Return the summary.`, { label: 'evidence:ledger', phase: 'Evidence', schema: TYPED })

// ---------- Drafts ----------
phase('Drafts')
const LENSES = [
  { key: 'D1_pine', title: 'Pine-engineering-first (R9 senior Pine engineer + R2 DOL engineer)', focus: `Start from the post-overhaul DOL v2 file. Design the concrete 26-module architecture of APEX ∞ Part XIII as it would live in ONE Pine v6 file:
- section order and declaration order (no forward references);
- the UDTs and arrays for the liquidity candidate database (spec 7.2) and the 14-state lifecycle (7.4);
- the request.security plan (count, tuples, [1] + lookahead_on), the drawing-object budget and object pools;
- loop and time budgets; the inputs plan (FAST/BALANCED, Scalping/Day/Swing/Custom, display Clean/Detailed/Debug, the "Classic DOL look" preset, marker colour option);
- the alert plan; the repaint plan.
Map every DOL v2 component to KEEP / IMPROVE / REPLACE / REMOVE / RESEARCH, with line refs.` },
  { key: 'D2_quant', title: 'Quant-first (R5 statistician + R8 forecasting/calibration engineer)', focus: `Design the mathematical spine:
- the Feature Registry (14 attributes per feature, spec 22) restricted to evidence-supported features, with normalisation and missing-data states;
- group scores (22.2) with zero weights where the evidence says so;
- the typed-number system (K1-K4, R);
- the target-reach probability surface (HEUR2-type, offline coefficients per asset class and TF group, frozen) and the online calibration gates (E4 minimum-n, ECE, cohort-delayed updates; no isotonic);
- the forecast: ONE path as a labelled scenario plus the empirical uncertainty band (E1 U3 rule, W >= 25·H) with a live coverage self-check and invalidation rules (E17);
- the Draw Score for buy-side and sell-side;
- the direction logic: what "bias" can honestly mean given E3/E7/E9/E16 (e.g. the draw side by reachability, with confidence from calibration only);
- the rare+qualified BUY/SELL gate (exact conditions);
- the regime engine (E4 Hys-B);
- tradeability (E12 CRR).
Give exact formulas with symbols defined.` },
  { key: 'D3_trader', title: 'Trader-UX-first (R1 professional futures trader + UX)', focus: `Design what the trader sees and does, honouring the user decisions:
- the default clean chart: rare BUY/SELL markers (when, how they look, what tooltip track record they carry), ONE forward path (colour, style, length 20-120 default 60, how it is labelled as a scenario and how it is visibly invalidated), minimal DOL info (the leading buy-side and sell-side target with type, distance and Draw Score or calibrated PoT);
- the Detailed and Debug display modes;
- the "Classic DOL look" preset;
- FAST vs BALANCED (concrete, non-cosmetic differences backed by evidence);
- the Scalping/Day/Swing/Custom templates (reference TFs, horizons, lookbacks);
- the alert set (spec 18) with dedupe;
- the abstention reasons shown to the user;
- the data-quality status;
- how every number's type and evidence level is visible without clutter (tooltips/data window).
Use the user preferences in WORKSPACE_INSPECTION §5-6.` },
]
const drafts = await parallel(LENSES.map(L => () => agent(`${CONTEXT}

ROLE: ARCHITECT ${L.title}. Read ${ARCH}/EVIDENCE_LEDGER.md first; it is binding unless you justify a deviation with evidence. Write a complete architecture draft to ${DRAFTS}/${L.key}.md. It must cover all 26 modules of APEX ∞ Part XIII at least briefly (inputs, outputs, state, dependencies, no circular dependencies), but go deep on your lens:
${L.focus}
End with: risks, open questions, and what would make this design wrong. Return the summary.`, { label: `draft:${L.key}`, phase: 'Drafts', schema: TYPED })))

// ---------- Judges ----------
phase('Judge')
const JUDGE = { type: 'object', properties: {
  scores: { type: 'array', items: { type: 'object', properties: { draft: { type: 'string' }, evidenceFidelity: { type: 'number' }, pineFeasibility: { type: 'number' }, traderValue: { type: 'number' }, honesty: { type: 'number' }, simplicity: { type: 'number' }, notes: { type: 'string' } }, required: ['draft', 'evidenceFidelity', 'pineFeasibility', 'traderValue', 'honesty', 'simplicity', 'notes'] } },
  bestIdeas: { type: 'array', items: { type: 'string' } }, defects: { type: 'array', items: { type: 'string' } }, recommendation: { type: 'string' } },
  required: ['scores', 'bestIdeas', 'defects', 'recommendation'] }
const JUDGES = [
  { key: 'J_quant', who: 'a sceptical quantitative researcher/statistician: check every formula, every probability claim and every use of the evidence' },
  { key: 'J_pine', who: 'a senior Pine Script v6 engineer: check compile safety, TradingView limits, repaint safety and execution-time risk; open the docs mirror for anything doubtful' },
  { key: 'J_trader', who: 'a professional futures trader AND an independent red-team reviewer: check usefulness, clarity, the honesty of the signals and forecast, clutter, and failure modes' },
]
const judgements = await parallel(JUDGES.map(J => () => agent(`${CONTEXT}

ROLE: JUDGE, ${J.who}. Read ${ARCH}/EVIDENCE_LEDGER.md and the three drafts: ${DRAFTS}/D1_pine.md, ${DRAFTS}/D2_quant.md, ${DRAFTS}/D3_trader.md.
Score each draft 0-10 on evidenceFidelity, pineFeasibility, traderValue, honesty and simplicity. List the best ideas worth grafting (with draft ids), the concrete defects (with draft ids and why), and your recommendation for the synthesis. Be specific and adversarial.`, { label: `judge:${J.key}`, phase: 'Judge', schema: JUDGE })))

// ---------- Synthesis ----------
phase('Synthesis')
const arch = await agent(`${CONTEXT}

ROLE: LEAD ARCHITECT. Synthesise the final architecture from ${ARCH}/EVIDENCE_LEDGER.md, the drafts in ${DRAFTS}/ and the judges' verdicts below. Write:
1. ${APEX}/APEX_ARCHITECTURE.md, the canonical architecture:
   - the 26 modules with inputs/outputs/state/dependencies (an acyclic dependency graph) and the data flow per confirmed bar and on the last bar;
   - the UDTs and state models, including the 14-state liquidity lifecycle with transitions;
   - the typed-number system and evidence levels; the signal pipeline (8 stages, spec 19.1) including the rare+qualified gate and abstention reasons;
   - the forecast and uncertainty design; the calibration gates;
   - the visual layer (Clean / Detailed / Debug, the Classic DOL look preset, marker colours), the alert layer, the repaint design, and the resource budgets (request calls, objects, loops);
   - modes (FAST/BALANCED; Scalping/Day/Swing/Custom) with concrete parameters;
   - what was removed and why (cite evidence ids), and what is provisional pending verification.
2. ${ARCH}/BUILD_PLAN.md, the Phase 5 plan: the ordered list of build steps, each step = one module group edited by ONE writer agent into ${APEX}/APEX_ULTIMATE.pine (built by evolving a copy of ${REPO}/indicators/dol_engine.pine). For each step give:
   - the exact scope, the functions and UDTs to add, change or remove, and the interfaces;
   - acceptance tests: validator 0 errors; pynescript parse; PineTS smoke run where supported; specific behavioural checks on real data;
   - a rollback note.
   Steps must be small enough for one agent (about 300-600 changed lines each).
Return the summary and decisions.

JUDGE VERDICTS (JSON): ${JSON.stringify(judgements).slice(0, 30000)}`, { label: 'synth:architecture', phase: 'Synthesis', schema: TYPED })

const SPECS = [
  { key: 'math', file: `${APEX}/APEX_MATHEMATICS.md`, task: `Every formula APEX uses, with symbols, units, normalisation, edge cases (na, zero, warm-up), the confirmation bar (when it is knowable), worked numeric examples recomputed in Python, and the evidence id for each parameter. Also the foundations section required by APEX ∞ Part V (returns, robust standardisation, probability, Bayes, regression, time series, information theory), limited to what APEX uses or rejects and why.` },
  { key: 'dol', file: `${APEX}/APEX_DOL_SPECIFICATION.md`, task: `The complete Draw-on-Liquidity model (APEX ∞ Part IV + ULTIMATE section 4):
- the candidate database (all types, identity, de-duplication);
- clustering (tolerances, constituents);
- the 14-state lifecycle with exact transitions (E6 parameters);
- sweep bookkeeping;
- target attractiveness vs path resistance (kept separate);
- the Draw Score and the calibrated reach probability (surface, gates);
- the outputs per target (price, direction, ticks, ATR, score/probability type, reason codes, state, competing destination, invalidation);
- destination vs reversal as separate processes;
- what was dropped and why.` },
  { key: 'forecast', file: `${APEX}/APEX_FORECASTING_SPECIFICATION.md`, task: `The forecast:
- the six separate targets (16.2) and which ones APEX displays;
- the scenario path construction (one path, colour, length 20-120, default 60);
- the empirical uncertainty band (E1 U3; window rule; per-horizon quantiles) and the coverage self-check;
- the invalidation rules (E17) and visible invalidation;
- the per-style defaults;
- the honest labelling;
- the multi-horizon behaviour (never transfer a 5-bar calibration to 60).` },
  { key: 'registry', file: `${APEX}/APEX_FEATURE_REGISTRY.md`, also: `${APEX}/APEX_DATA_LIMITATIONS.md`, task: `TWO files.
- APEX_FEATURE_REGISTRY.md: every feature APEX computes, with the 14 attributes of APEX ∞ 22: name, category, formula, inputs, lookback, type, normalisation, validity, warm-up, missing-data behaviour, directional interpretation, reliability, correlation with other features, validation status. Add the number type (K1-K4/R) and the evidence level, plus the redundancy groups.
- APEX_DATA_LIMITATIONS.md: the feature-to-data matrix (what each module can observe on TradingView for futures/FX/equities/ETFs/crypto); proxy limitations; data coverage used in the research (from DATA_CATALOG); what was not testable.` },
  { key: 'migration', file: `${ARCH}/DOL_V2_MIGRATION.md`, also: `${KB}/33_VALIDATION/VALIDATION_PLAN.md`, task: `TWO files.
- DOL_V2_MIGRATION.md (APEX ∞ Part XXIV): every DOL v2 feature classified Keep / Improve / Replace / Remove / Research further, with line refs, evidence and the migration action.
- VALIDATION_PLAN.md: the pre-registered Phase 6 plan:
  - the hypotheses/tests to run on the built Pine indicator and on its Python reference (offline parity), with the PineTS prefix-repaint test and real-data checks;
  - all 60 red-team tests of APEX ∞ Part XXI, mapped to concrete procedures and datasets (use ${APEX}/validation/stress/ if present); mark tests that cannot run here (Bar Replay, live ticks, TradingView compile) as NOT RUN with the reason;
  - the statistical protections;
  - the acceptance criteria.` },
]
const specs = await pipeline(SPECS, (S) => agent(`${CONTEXT}

ROLE: SPECIFICATION WRITER (${S.key}). The canonical architecture is ${APEX}/APEX_ARCHITECTURE.md (just written). You must be 100% consistent with it and with ${ARCH}/EVIDENCE_LEDGER.md. If you find an inconsistency, record it in an "Architecture issues" section rather than diverging silently.
Write ${S.file}${S.also ? ' and ' + S.also : ''}:
${S.task}
Substance over length; exact formulas; cite evidence ids. Return the summary.`, { label: `spec:${S.key}`, phase: 'Synthesis', schema: TYPED }))

// ---------- Red team ----------
phase('Red-team')
const REV = { type: 'object', properties: {
  verdict: { type: 'string', enum: ['pass', 'pass_with_fixes', 'major_issues'] }, changes: { type: 'array', items: { type: 'string' } },
  inconsistencies: { type: 'array', items: { type: 'string' } }, residualConcerns: { type: 'array', items: { type: 'string' } }, summary: { type: 'string' } },
  required: ['verdict', 'changes', 'inconsistencies', 'residualConcerns', 'summary'] }
const ALLDOCS = `${APEX}/APEX_ARCHITECTURE.md, ${ARCH}/BUILD_PLAN.md, ${APEX}/APEX_MATHEMATICS.md, ${APEX}/APEX_DOL_SPECIFICATION.md, ${APEX}/APEX_FORECASTING_SPECIFICATION.md, ${APEX}/APEX_FEATURE_REGISTRY.md, ${APEX}/APEX_DATA_LIMITATIONS.md, ${ARCH}/DOL_V2_MIGRATION.md, ${KB}/33_VALIDATION/VALIDATION_PLAN.md`
const REVIEWERS = [
  { key: 'RT_math', who: 'MATHS AND STATISTICS red team', check: `Recompute formulas and worked examples numerically (Python). Check units, normalisation, edge cases, the honesty of every probability or score label, consistency with the experiment reports (numbers and coefficients), calibration-gate logic, the forecast band maths, and the pre-registration quality of the validation plan.` },
  { key: 'RT_pine', who: 'PINE v6 FEASIBILITY AND CONSISTENCY red team', check: `Check that the architecture and build plan can be implemented in ONE Pine v6 file within the documented limits (request calls, tuple elements, loops and execution time, line/box/label/polyline counts, compiled size, max_bars_back, future-bar drawing via xloc/bars_back limits), the repaint safety of every HTF read and pivot, declaration order, and cross-document consistency (names, parameters, module ids, user decisions honoured).` },
]
const reviews = await parallel(REVIEWERS.map(R => () => agent(`${CONTEXT}

ROLE: ${R.who}. You did not write these documents: ${ALLDOCS}. Try to break them. ${R.check}
Fix errors IN PLACE. Append "## Red-team review (${R.key})" to APEX_ARCHITECTURE.md listing your changes and residual concerns. Return the verdict.`, { label: `redteam:${R.key}`, phase: 'Red-team', schema: REV })))

return {
  ledger: ledger ? ledger.summary.slice(0, 2000) : 'failed',
  drafts: drafts.filter(Boolean).map(d => d.summary.slice(0, 600)),
  judges: judgements.filter(Boolean).map(j => ({ rec: j.recommendation.slice(0, 600), scores: j.scores })),
  arch: arch ? { summary: arch.summary.slice(0, 2500), decisions: arch.decisions, open: arch.openQuestions } : 'failed',
  specs: specs.filter(Boolean).map(s => s.summary.slice(0, 500)),
  reviews: reviews.filter(Boolean).map(r => ({ verdict: r.verdict, inconsistencies: r.inconsistencies.slice(0, 8), concerns: r.residualConcerns.slice(0, 8) })),
}
