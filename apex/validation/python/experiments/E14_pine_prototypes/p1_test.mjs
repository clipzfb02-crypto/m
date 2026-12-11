// p1_test.mjs: P1 forward-path checks (PREREG P1 b-e) on NQ 1h in PineTS 0.13.1.
//   nice -n 10 node p1_test.mjs
import { spec, run, liveFresh, same, writeJson, pinetsVersion } from './e14lib.mjs';

const SCRIPT = 'P1_forward_path.pine';
const pathAt = (c, t, k, h, drift) => drift ? c + (t - c) * (1 - Math.exp(-3 * k / h)) : c;
const out = { pinets: pinetsVersion(), configs: [], prefix: [], live: null };
let allPass = true;
const check = (cond, msg, bag) => { bag.push({ ok: !!cond, msg }); if (!cond) allPass = false; };

/** Check the drawing of a run against the path recomputed from that run's own data at the anchor bar. */
function checkDrawing(r, sp, H, drift, band, bag, label) {
  const N = r.n, a = N - 1;                           // historical run: the anchor is the last (confirmed) bar
  const pl = r.drawings.polylines, lb = r.drawings.labels;
  check(pl.length === (band ? 2 : 1), `${label}: live polylines = ${pl.length} (expected ${band ? 2 : 1})`, bag);
  check(lb.length <= 1, `${label}: live labels = ${lb.length} (<= 1)`, bag);
  const builds = r.plots['P1 builds'].at(-1);
  check(builds === 1, `${label}: polyline builds in the whole historical run = ${builds} (expected 1)`, bag);
  const path = pl[0], pts = path.points;
  check(pts.length === H + 1, `${label}: path points = ${pts.length} (expected ${H + 1})`, bag);
  const C = sp.chart[sp.chart.length - 1 - (sp.chart.length - N)].close;   // close of the anchor bar
  const T = r.plots['P1 target'][a];
  let maxErr = 0, idxOk = true;
  pts.forEach((p, k) => {
    const want = pathAt(C, T, k, H, drift);
    maxErr = Math.max(maxErr, Math.abs(p.price - want) / Math.max(1, Math.abs(want)));
    if (p.index !== a + k) idxOk = false;
  });
  check(idxOk, `${label}: point k has bar_index anchor + k (anchor ${a})`, bag);
  check(maxErr <= 1e-9, `${label}: max relative price error vs recomputed path = ${maxErr.toExponential(2)}`, bag);
  check(pts.at(-1).index - (N - 1) <= 500, `${label}: farthest point is ${pts.at(-1).index - (N - 1)} bars ahead (docs limit 500)`, bag);
  check(same(pts[Math.floor(H / 2)].price, r.plots['P1 path mid'][a]) && same(pts[H].price, r.plots['P1 path end'][a]),
    `${label}: drawn mid/end equal the plotted series at the anchor`, bag);
  if (band) {
    const b = pl[1];
    check(b.points.length === 2 * (H + 1) && b.closed === true, `${label}: band polygon has ${b.points.length} points (expected ${2 * (H + 1)}), closed = ${b.closed}`, bag);
  }
  return { path_points: pts.length, line_style: path.line_style, line_color: path.line_color, xloc: path.xloc, first: pts[0], last: pts.at(-1),
    time_null_points: pts.filter(p => p.time === null || p.time === undefined || Number.isNaN(p.time)).length, max_rel_err: maxErr, label_text: lb[0]?.text };
}

const configs = [
  { name: 'default H60 dotted target', inputs: {}, H: 60, drift: true, band: false },
  { name: 'H20', inputs: { 'Horizon (bars)': 20 }, H: 20, drift: true, band: false },
  { name: 'H120', inputs: { 'Horizon (bars)': 120 }, H: 120, drift: true, band: false },
  { name: 'band on', inputs: { 'Uncertainty band (placeholder: m x ATR x sqrt k)': true }, H: 60, drift: true, band: true },
  { name: 'zero drift dashed', inputs: { 'Path mode': 'Zero drift', 'Line style': 'Dashed' }, H: 60, drift: false, band: false },
  { name: 'xloc bar_time', inputs: { 'x-coordinates': 'bar_time' }, H: 60, drift: true, band: false },
];
for (const c of configs) {
  const sp = spec(SCRIPT, { inputs: c.inputs });
  const r = await run(sp);
  const bag = [];
  const info = checkDrawing(r, sp, c.H, c.drift, c.band, bag, c.name);
  out.configs.push({ name: c.name, inputs: c.inputs, ms: r.ms, warnings: r.warnings, counts: r.counts, info, checks: bag });
  console.log(`[${c.name}] ${bag.every(x => x.ok) ? 'PASS' : 'FAIL'} | ${r.ms} ms | style ${info.line_style} xloc ${info.xloc} | time-null points ${info.time_null_points}/${info.path_points}`);
  for (const x of bag) if (!x.ok) console.log('   FAIL: ' + x.msg);
}
// The bar_time configuration is informational (PREREG P1 e): in PineTS, time(tf, bars_back = -k) is na, so its points carry
// no time. It must not count against the pass verdict, which concerns the default bar_index mechanics.
const tb = out.configs.find(c => c.name === 'xloc bar_time');

// ---- (d) drawing-level prefix test: the drawing of a prefix run equals the path recomputed from the FULL run at bar n-1
const spD = spec(SCRIPT);
const full = await run(spD);
const N = full.n;
for (const n of [N - 500, N - 250, N - 13]) {
  const pr = await run(spD, { bars: n });
  const pts = pr.drawings.polylines[0].points, a = n - 1;
  const C = spD.chart[a].close, T = full.plots['P1 target'][a];
  let maxErr = 0, idxOk = true;
  pts.forEach((p, k) => { const want = pathAt(C, T, k, 60, true); maxErr = Math.max(maxErr, Math.abs(p.price - want) / Math.max(1, Math.abs(want))); if (p.index !== a + k) idxOk = false; });
  let plotMism = 0;
  for (const [title, arr] of Object.entries(pr.plots)) {
    if (title === 'P1 builds') continue;           // a last-bar counter: 1 on each run's own last bar by design
    for (let i = 0; i < n; i++) if (!same(arr[i], full.plots[title][i])) plotMism++;
  }
  const ok = idxOk && maxErr <= 1e-9 && pts.length === 61 && plotMism === 0;
  if (!ok) allPass = false;
  out.prefix.push({ n, anchor: a, points: pts.length, idxOk, max_rel_err: maxErr, plot_mismatches_excl_builds: plotMism, pass: ok });
  console.log(`[prefix ${n}] ${ok ? 'PASS' : 'FAIL'} | drawing vs full-run recompute max rel err ${maxErr.toExponential(2)} | plot mismatches ${plotMism}`);
}

// ---- live (fresh-engine approximation): the drawing must stay anchored at the last CONFIRMED bar on every unconfirmed tick
const ticks = [];
await liveFresh(spD, { K: 6, nTicks: 4, window: 1200, onTick: (r, s) => {
  const pl = r.drawings.polylines[0];
  ticks.push({ ...s, polylines: r.drawings.polylines.length, anchor: pl ? pl.points[0].index + r.first : null,
    sig: pl ? JSON.stringify(pl.points.map(p => [p.index, p.price])) : null });
} });
let liveOk = true; const liveRows = [];
const byBar = new Map(); for (const t of ticks) { const a = byBar.get(t.bar) || []; a.push(t); byBar.set(t.bar, a); }
let prevFinalSig = null;
for (const [bar, arr] of byBar) {
  const unconf = arr.filter(t => !t.confirmed), fin = arr.find(t => t.confirmed);
  const anchorsOk = unconf.every(t => t.anchor === bar - 1) && fin && fin.anchor === bar;
  const noChurn = unconf.every(t => t.sig === unconf[0].sig);
  const carry = prevFinalSig === null || unconf.every(t => t.sig === prevFinalSig);   // unconfirmed drawing = previous bar's final drawing
  const oneObj = arr.every(t => t.polylines === 1);
  const ok = anchorsOk && noChurn && carry && oneObj;
  if (!ok) liveOk = false;
  liveRows.push({ bar, ticks: arr.length, anchors: arr.map(t => t.anchor), noChurn, carry, oneObj, ok });
  prevFinalSig = fin ? fin.sig : null;
}
if (!liveOk) allPass = false;
out.live = { method: 'fresh-engine tick replay (approximation), 6 bars x (4 synthetic ticks + close update)', pass: liveOk, bars: liveRows };
console.log(`[live approx] ${liveOk ? 'PASS' : 'FAIL'} | ${ticks.length} executions | anchors ${liveRows.map(r => r.anchors.join(',')).join(' / ')}`);

out.pass_default_mechanics = allPass || (out.configs.filter(c => c !== tb).every(c => c.checks.every(x => x.ok)) && out.prefix.every(p => p.pass) && liveOk);
out.bar_time_note = `xloc.bar_time: ${tb.info.time_null_points} of ${tb.info.path_points} points have no time in PineTS (time(tf, bars_back=-k) returns na); checks above for that config: ${tb.checks.filter(x => !x.ok).length} failed`;
writeJson('p1_test.json', out);
console.log(`P1 VERDICT (default bar_index mechanics): ${out.pass_default_mechanics ? 'PASS' : 'FAIL'}`);
console.log(out.bar_time_note);
