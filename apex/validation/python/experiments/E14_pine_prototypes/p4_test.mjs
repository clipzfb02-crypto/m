// p4_test.mjs: P4 regime hysteresis checks (PREREG P4 + Addendum B1) on NQ 1h in PineTS 0.13.1.
//   nice -n 10 node p4_test.mjs
// Static checks, the Python parity (e14ref.py p4) and the prefix test (repaint_test.mjs) are run separately.
import { spec, run, liveCheck, writeJson, pinetsVersion } from './e14lib.mjs';

const SCRIPT = 'P4_regime_hysteresis.pine';
const out = { pinets: pinetsVersion(), full: null, stats: null, live: [] };
const sp = spec(SCRIPT);
const full = await run(sp);
const st = full.plots['P4 state'], raw = full.plots['P4 raw'], N = full.n;
out.full = { bars: N, ms: full.ms, warnings: full.warnings, counts: full.counts };

/** Switches per 1,000 valid bars and the mean length of completed runs (first and last runs are censored, so dropped). */
function runStats(s) {
  const idx = s.map((v, i) => [v, i]).filter(([v]) => v !== null && v >= 0);
  const runs = []; let cur = null, len = 0, sw = 0;
  for (const [v] of idx) { if (cur === null) { cur = v; len = 1; continue; } if (v === cur) len++; else { runs.push(len); sw++; cur = v; len = 1; } }
  runs.push(len);
  const done = runs.slice(1, -1);
  const mean = done.length ? done.reduce((a, b) => a + b, 0) / done.length : NaN;
  const sorted = [...done].sort((a, b) => a - b);
  return { valid_bars: idx.length, switches: sw, switches_per_1000: 1000 * sw / idx.length, completed_runs: done.length,
    mean_run_bars: mean, median_run_bars: sorted.length ? sorted[Math.floor(sorted.length / 2)] : NaN, min_run_bars: sorted[0] ?? NaN,
    share_by_state: [0, 1, 2].map(k => idx.filter(([v]) => v === k).length / idx.length) };
}
out.stats = { hysB: runStats(st), raw_20_80: runStats(raw) };
console.log('Hys-B', JSON.stringify(out.stats.hysB));
console.log('raw  ', JSON.stringify(out.stats.raw_20_80));

// Live windows (Addendum B1): the data's last 6 bars, and a window ending 3 bars after the last Hys-B switch.
const switches = []; for (let i = 1; i < N; i++) if (st[i] !== st[i - 1] && st[i - 1] >= 0) switches.push(i);
const sw = switches.filter(i => i + 4 <= N && i + 4 < N - 6).at(-1);
const windows = [{ name: 'last 6 bars', end: N }, { name: `ends 3 bars after the switch at bar ${sw}`, end: sw + 4, switchBar: sw }];
for (const w of windows) {
  const spw = { ...sp, chart: sp.chart.slice(0, w.end) };
  const r = await liveCheck(spw, { K: 6, nTicks: 4, window: 100000, carry: ['P4 state', 'P4 dwell', 'P4 switches'], provisional: ['P4 pr', 'P4 raw'] });
  const states = r.bars.map(b => full.plots['P4 state'][b.bar]);   // window covers all bars (first = 0), so the reference is the full run
  out.live.push({ ...w, ...r, hist_states: states });
  console.log(`[live ${w.name}] ${r.pass ? 'PASS' : 'FAIL'} | executions ${r.executions} | confirmed mismatches ${r.confirmed_mismatches} | state churn ${r.confirmed_churn} | provisional churn ${r.provisional_churn} | states ${states.join(',')}`);
}
out.pass_live = out.live.every(l => l.pass);
writeJson('p4_test.json', out);
console.log(`P4 live VERDICT: ${out.pass_live ? 'PASS' : 'FAIL'}`);
