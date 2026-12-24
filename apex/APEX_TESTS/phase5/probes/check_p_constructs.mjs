#!/usr/bin/env node
// check_p_constructs.mjs: runs probes/p_constructs.pine in PineTS (through apex/validation/pine/run_pinets.mjs)
// and compares every plot with an independent JavaScript reference computed from the same bars.
//
//   node apex/APEX_TESTS/phase5/probes/check_p_constructs.mjs [--data FILE] [--tf 60] [--symbol NQ] [--out REPORT.json]
//
// Verdicts per construct: RUNS+MATCH (runs and equals the reference), RUNS+MISMATCH, FAILS (transpile/runtime error),
// INFO (documented behaviour is ambiguous; the PineTS value is recorded, not judged).
// Exit 0 when the script ran; the verdict table is the result (a MISMATCH is a finding, not a harness error).
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '../../../..');
const H = await import(path.join(ROOT, 'apex/validation/pine/run_pinets.mjs'));

const a = H.parseArgs(process.argv.slice(2));
const dataFile = a.data || path.join(ROOT, 'apex/validation/data/NQ_1h.csv.gz');
const tf = H.normTf(a.tf || '60');
const symbolInfo = H.loadSymbolInfo({ symbol: a.symbol || 'NQ' });
const agg = H.parseSession(symbolInfo.session) ? 'session' : 'grid';
const scriptFile = path.join(HERE, 'p_constructs.pine');
const src = fs.readFileSync(scriptFile, 'utf8');
const chart = H.loadCandles(dataFile, tf);

async function run(inputs, bars) {
  const built = H.buildSeries({ chart, chartTf: tf, bars });
  try {
    const res = await H.runScript({ src, series: built, symbolInfo, chartTf: tf, inputs, agg });
    const ex = H.extractPlots(res.ctx);
    return { ok: true, ms: res.ms, ...ex, drawings: H.summarizeDrawings(res.ctx), warnings: H.summarizeWarnings(res.ctx), rows: built.series[tf] };
  } catch (e) {
    return { ok: false, error: String(e && e.message ? e.message : e) };
  }
}

// ---- independent references ----------------------------------------------------------------------------------
// Wall-clock time in a zone -> UTC epoch ms, via Intl (not PineTS): iterate offset = local(guess) - guess.
function zonedToUtc(tz, y, mo, d, h, mi) {
  const want = Date.UTC(y, mo - 1, d, h, mi);
  let t = want;
  for (let k = 0; k < 3; k++) {
    const p = Object.fromEntries(new Intl.DateTimeFormat('en-US', { timeZone: tz, hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' })
      .formatToParts(new Date(t)).map(x => [x.type, x.value]));
    const local = Date.UTC(+p.year, +p.month - 1, +p.day, +p.hour, +p.minute);
    t += want - local;
  }
  return t;
}
const eq = (x, y, tol = 1e-9) => (x === null || x === undefined) ? (y === null || y === undefined)
  : (y === null || y === undefined) ? false : Math.abs(x - y) <= tol * Math.max(1, Math.abs(x), Math.abs(y));

function compareSeries(res, title, refFn) {
  const v = res.plots[title];
  if (!v) return { title, verdict: 'FAILS', detail: 'plot missing from the PineTS output' };
  let bad = 0, first = null, n = 0;
  for (let i = 0; i < v.length; i++) {
    const r = refFn(i);
    if (r === undefined) continue; // not checked on this bar
    n++;
    if (!eq(v[i], r)) { bad++; if (first === null) first = { bar: i, pinets: v[i], ref: r }; }
  }
  return { title, verdict: bad ? 'RUNS+MISMATCH' : 'RUNS+MATCH', checked: n, mismatches: bad, ...(first ? { first } : {}) };
}

const out = { meta: { script: path.relative(ROOT, scriptFile), data: path.relative(ROOT, dataFile), data_sha256: H.sha256File(dataFile), script_sha256: H.sha256Text(src), pinets: H.pinetsVersion(), node: process.version, tf, symbol: symbolInfo.tickerid, agg }, runs: {}, checks: [] };

// Run A: default inputs, every bar.
const A = await run({}, undefined);
out.runs.default = A.ok ? { ok: true, bars: A.times.length, ms: A.ms, warnings: A.warnings, drawings: A.drawings } : A;
if (!A.ok) {
  out.checks.push({ construct: 'all', verdict: 'FAILS', detail: A.error });
} else {
  const N = A.times.length, C = A.rows.map(r => r.close), T = A.rows.map(r => r.openTime);
  const evRef = [zonedToUtc('America/New_York', 2026, 1, 28, 14, 0), zonedToUtc('America/New_York', 2026, 2, 6, 8, 30),
    zonedToUtc('America/New_York', 2026, 2, 11, 8, 30), zonedToUtc('America/New_York', 2026, 6, 17, 14, 0)];
  // P5 reference: brute-force window of the previous 50 closes
  const below = [], size5 = [], s25 = [];
  for (let i = 0; i < N; i++) {
    const prev = C.slice(Math.max(0, i - 50), i); // previous closes still in the window before this bar's insert
    // the mirror holds the last min(i, 50) closes before the insert (the oldest is dropped after inserting)
    below.push(prev.filter(x => x < C[i]).length);
    const win = C.slice(Math.max(0, i - 49), i + 1).sort((x, y) => x - y);
    size5.push(win.length); s25.push(win.length > 25 ? win[25] : null);
  }
  const hourCnt = new Map(), p6c = [], p6s = [];
  for (let i = 0; i < N; i++) { const h = new Date(T[i]).getUTCHours(); hourCnt.set(h, (hourCnt.get(h) || 0) + 1); p6c.push(hourCnt.get(h)); p6s.push(hourCnt.size); }
  const p7n = [], p7m = [];
  for (let i = 0; i < N; i++) { const w = C.slice(Math.max(0, i - 4), i + 1); p7n.push(w.length); p7m.push(w.reduce((s, x) => s + x, 0) / w.length); }
  const last = N - 1;
  const groups = [
    ['input.enum (default)', [['P1 enum is fast', () => 0], ['P1 enum title code', () => 0]]],
    ['input.string(options = ...) (default)', [['P2 string option is FAST', () => 0]]],
    ['input.text_area + str.split + str.tonumber + timestamp(tz, ...)', [
      ['P3 events parsed', () => 4], ['P3 rows rejected', () => 1],
      ['P3 event 1 ms', () => evRef[0]], ['P3 event 2 ms', () => evRef[1]], ['P3 event 3 ms', () => evRef[2]], ['P3 event 4 ms', () => evRef[3]],
      ['P3 tiers 3 and 4', () => 21], ['P3 tonumber of junk is na', () => 1]]],
    ['polyline.new(array<chart.point>)', [
      ['P4 points path*1000+cone', (i) => (i === last ? 21042 : null)], ['P4 last path index offset', (i) => (i === last ? 20 : null)]]],
    ['array.binary_search_leftmost + insert/remove on a sorted array', [
      ['P5 previous closes below close', (i) => below[i]], ['P5 mirror size', (i) => size5[i]], ['P5 sorted 25', (i) => s25[i]],
      ['P5 doc example', () => 2], ['P5 doc repeats', () => 1], ['P5 above last', () => 4]]],
    ['map<int, int>', [['P6 count this UTC hour', (i) => p6c[i]], ['P6 map size', (i) => p6s[i]]]],
    ['UDT with an array<float> field (method mutation)', [['P7 ring size', (i) => p7n[i]], ['P7 ring mean', (i) => p7m[i]]]],
  ];
  for (const [construct, series] of groups) {
    const res = series.map(([t, f]) => compareSeries(A, t, f));
    const verdict = res.some(r => r.verdict === 'FAILS') ? 'FAILS' : res.some(r => r.verdict === 'RUNS+MISMATCH') ? 'RUNS+MISMATCH' : 'RUNS+MATCH';
    out.checks.push({ construct, verdict, series: res });
  }
  // documented-ambiguous case: target below the first element
  const bf = A.plots['P5 below first'];
  out.checks.push({ construct: 'array.binary_search_leftmost, target below the first element', verdict: 'INFO',
    detail: `PineTS returns ${bf ? JSON.stringify([...new Set(bf)]) : 'nothing'}; docs mirrors disagree (jabez reference/array.md: 0; mmmy Functions.md: "next smallest element to the left", i.e. none). APEX code must guard this case explicitly.` });
  out.checks.push({ construct: 'drawings at the end (polylines alive)', verdict: A.drawings.polylines === 2 ? 'RUNS+MATCH' : 'RUNS+MISMATCH', detail: `drawings ${JSON.stringify(A.drawings)}; expected 2 polylines (path + cone)` });
  out.checks.push({ construct: 'runtime warnings', verdict: A.warnings.length ? 'RUNS+MISMATCH' : 'RUNS+MATCH', detail: A.warnings.length ? JSON.stringify(A.warnings) : '0 warnings' });
}

// Overrides: can the harness drive a dropdown input (as --inputs does for the smoke matrix)?
const variants = [
  ['by variable name, enum by title', { opE: 'FAST', opS: 'FAST' }],
  ['by variable name, enum by field name', { opE: 'fast', opS: 'FAST' }],
  ['by input title, enum by title', { 'Mode enum': 'FAST', 'Mode string': 'FAST' }],
  ['by variable name, enum as OpMode.fast', { opE: 'OpMode.fast', opS: 'FAST' }],
];
for (const [label, inputs] of variants) {
  const R = await run(inputs, 300);
  if (!R.ok) { out.checks.push({ construct: `override ${label}`, verdict: 'FAILS', detail: R.error }); continue; }
  const e = R.plots['P1 enum is fast'], et = R.plots['P1 enum title code'], s = R.plots['P2 string option is FAST'];
  const allOne = (v) => v && v.every(x => x === 1);
  out.checks.push({ construct: `override ${label}`, verdict: 'INFO', inputs,
    enum_overridden: allOne(e) && allOne(et), string_overridden: allOne(s),
    detail: `enum is fast: ${JSON.stringify([...new Set(e)])}, enum title code: ${JSON.stringify([...new Set(et)])}, string is FAST: ${JSON.stringify([...new Set(s)])}` });
}

const enumRuns = out.checks.find(c => c.construct === 'input.enum (default)');
const enumOverride = out.checks.some(c => c.construct.startsWith('override') && c.enum_overridden);
const stringOverride = out.checks.some(c => c.construct.startsWith('override') && c.string_overridden);
out.decision = {
  enum_runs: !!enumRuns && enumRuns.verdict === 'RUNS+MATCH',
  enum_override_works: enumOverride,
  string_options_runs: out.checks.find(c => c.construct.startsWith('input.string'))?.verdict === 'RUNS+MATCH',
  string_override_works: stringOverride,
};
out.decision.dropdowns = (out.decision.enum_runs && out.decision.enum_override_works) ? 'input.enum' : 'input.string(options = ...)';

if (a.out) { fs.mkdirSync(path.dirname(path.resolve(a.out)), { recursive: true }); fs.writeFileSync(a.out, JSON.stringify(out, null, 1)); }
console.log(`probe ${out.meta.script} | PineTS ${out.meta.pinets} | ${out.meta.data} (${A.ok ? A.times.length : 0} bars) | script sha256 ${out.meta.script_sha256.slice(0, 16)}…`);
for (const c of out.checks) {
  console.log(`  ${c.verdict.padEnd(14)} ${c.construct}${c.detail ? ' :: ' + c.detail : ''}`);
  for (const s of c.series || []) if (s.verdict !== 'RUNS+MATCH') console.log(`        ${s.verdict} ${s.title} ${JSON.stringify(s.first || s.detail || '')} (${s.mismatches ?? '-'} of ${s.checked ?? '-'})`);
}
console.log(`DECISION: dropdowns use ${out.decision.dropdowns} (${JSON.stringify(out.decision)})`);
