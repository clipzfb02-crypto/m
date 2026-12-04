#!/usr/bin/env node
// compare_runs.mjs: bar-for-bar comparison of two run_pinets.mjs output files (behavioural identity checks,
// e.g. S0 vs the v2 run, S1 vs S0).
//
//   node apex/APEX_TESTS/phase5/compare_runs.mjs --ref REF.json --test TEST.json
//        [--plots "A,B"]   compare only these plot titles (default: every plot present in either file)
//        [--alerts]        also compare alert events (type, id/title, message, bar time)
//        [--drawings]      also compare the drawings alive at the end
//        [--tol 0]         relative tolerance for numbers (default 0 = exact)
//
// Exit 0 = identical on everything compared, 1 = a difference, 2 = usage or input error.
import fs from 'node:fs';

const args = {}; const av = process.argv.slice(2);
for (let i = 0; i < av.length; i++) { const k = av[i]; if (!k.startsWith('--')) continue; const n = av[i + 1];
  if (n === undefined || n.startsWith('--')) args[k.slice(2)] = true; else { args[k.slice(2)] = n; i++; } }
if (!args.ref || !args.test) { console.error('usage: compare_runs.mjs --ref REF.json --test TEST.json [--plots A,B] [--alerts] [--drawings] [--tol 0]'); process.exit(2); }
const R = JSON.parse(fs.readFileSync(args.ref, 'utf8')), T = JSON.parse(fs.readFileSync(args.test, 'utf8'));
const tol = args.tol ? Number(args.tol) : 0;
const iso = (t) => new Date(t).toISOString().replace('.000Z', 'Z');
const same = (a, b) => (a === null || b === null) ? a === b
  : (typeof a === 'number' && typeof b === 'number') ? (a === b || Math.abs(a - b) <= tol * Math.max(1, Math.abs(a), Math.abs(b))) : JSON.stringify(a) === JSON.stringify(b);

let diff = 0;
console.log(`ref : ${R.meta.script} (sha256 ${R.meta.script_sha256.slice(0, 16)}…) on ${R.meta.data} (${R.meta.bars} bars, inputs ${JSON.stringify(R.meta.inputs)})`);
console.log(`test: ${T.meta.script} (sha256 ${T.meta.script_sha256.slice(0, 16)}…) on ${T.meta.data} (${T.meta.bars} bars, inputs ${JSON.stringify(T.meta.inputs)})`);
if (R.meta.data_sha256 !== T.meta.data_sha256) { console.log('  DATA DIFFERS (sha256)'); diff++; }
if (R.times.length !== T.times.length || R.times.some((t, i) => t !== T.times[i])) { console.log(`  BAR TIMES DIFFER (${R.times.length} vs ${T.times.length})`); process.exit(1); }

const titles = args.plots ? String(args.plots).split(',').map(s => s.trim()).filter(Boolean)
  : [...new Set([...Object.keys(R.plots), ...Object.keys(T.plots)])];
for (const t of titles) {
  const a = R.plots[t], b = T.plots[t];
  if (!a || !b) { console.log(`  PLOT ${JSON.stringify(t)}: missing in ${!a ? 'ref' : 'test'}`); diff++; continue; }
  let bad = 0, first = -1;
  for (let i = 0; i < a.length; i++) if (!same(a[i], b[i])) { bad++; if (first < 0) first = i; }
  const nn = a.filter(x => x !== null).length;
  if (bad) { diff++; console.log(`  PLOT ${JSON.stringify(t)}: ${bad} of ${a.length} bars differ; first bar ${first} ${iso(R.times[first])}: ref ${a[first]} test ${b[first]}`); }
  else console.log(`  PLOT ${JSON.stringify(t)}: identical on ${a.length} bars (${nn} non-na)`);
}
if (args.alerts) {
  const key = (e) => JSON.stringify([e.time, e.type, e.id ?? null, e.title ?? null, e.message ?? null, e.freq ?? null]);
  const ka = R.alerts.map(key), kb = T.alerts.map(key);
  const sb = new Set(kb), sa = new Set(ka);
  const onlyR = ka.filter(k => !sb.has(k)), onlyT = kb.filter(k => !sa.has(k));
  if (ka.length !== kb.length || onlyR.length || onlyT.length) {
    diff++; console.log(`  ALERTS: ${ka.length} vs ${kb.length} events; ${onlyR.length} only in ref, ${onlyT.length} only in test${onlyR.length ? '; first ref-only ' + onlyR[0] : ''}${onlyT.length ? '; first test-only ' + onlyT[0] : ''}`);
  } else console.log(`  ALERTS: identical (${ka.length} events, messages included)`);
}
if (args.drawings) {
  const a = JSON.stringify(R.drawings), b = JSON.stringify(T.drawings);
  if (a !== b) { diff++; console.log(`  DRAWINGS at end differ: ref ${a} test ${b}`); } else console.log(`  DRAWINGS at end identical: ${a}`);
}
console.log(diff ? `RESULT: DIFFERENT (${diff} item(s))` : 'RESULT: IDENTICAL');
process.exit(diff ? 1 : 0);
