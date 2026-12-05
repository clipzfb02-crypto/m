// e14lib.mjs: shared helpers for the E14 Pine-prototype test drivers.
// They wrap the generic harness in apex/validation/pine (run_pinets.mjs). Every run uses PineTS 0.13.1 on local data.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { loadRunSpec, buildSeries, buildOthers, runScript, extractPlots, summarizeDrawings, summarizeWarnings, pinetsVersion, LocalProvider }
  from '../../../pine/run_pinets.mjs';

export const HERE = path.dirname(fileURLToPath(import.meta.url));
export const REPO = path.resolve(HERE, '../../../../..');
export const PROTO = path.join(REPO, 'apex/research/prototypes');
export const SP = process.env.SP || '/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad';
export const CME = path.join(SP, 'brief/study/amt_data/cme');
export const DATA = {
  NQ60: path.join(CME, 'NQ/NQ_1h_20250321_20260415.csv'),
  ES60: path.join(CME, 'ES/ES_1h_20250321_20260415.csv'),
  GC60: fs.existsSync(path.join(CME, 'GC')) ? path.join(CME, 'GC', fs.readdirSync(path.join(CME, 'GC')).find(f => f.includes('_1h_')) || '') : '',
};
export { LocalProvider, pinetsVersion, summarizeWarnings };

/** Build a run spec the way the CLI does. extra may hold symbol-data, lower, agg ... (CLI keys). */
export function spec(script, { data = DATA.NQ60, tf = '60', symbol = 'NQ', inputs = {}, extra = {} } = {}) {
  const a = { script: path.isAbsolute(script) ? script : path.join(PROTO, script), data, tf, symbol, inputs: JSON.stringify(inputs), ...extra };
  return loadRunSpec(a);
}

/** One historical run on chart bars [skip, bars). Returns plots, drawings (full objects), alerts, warnings, ctx, ms. */
export async function run(sp, { bars, skip = 0, alertMode = 'all', providerClass } = {}) {
  const built = buildSeries({ chart: sp.chart, chartTf: sp.chartTf, lower: sp.lower, nativeHtf: sp.nativeHtf, bars, skip });
  const rows = built.series[sp.chartTf];
  const cut = bars ? rows.at(-1).closeTime : undefined;
  const r = await runScript({ src: sp.src, series: built, symbolInfo: sp.symbolInfo, chartTf: sp.chartTf, inputs: sp.inputs, alertMode,
    agg: sp.agg, others: buildOthers(sp.others, cut), ...(providerClass ? { providerClass } : {}) });
  const { times, plots } = extractPlots(r.ctx);
  return { times, plots, drawings: summarizeDrawings(r.ctx, { full: true }), counts: summarizeDrawings(r.ctx), alerts: r.ctx.alerts || [],
    warnings: summarizeWarnings(r.ctx), ms: r.ms, provider: r.provider, n: rows.length };
}

/** Relative-tolerance equality, na-aware (null/undefined/NaN all mean na). */
export function same(a, b, tol = 1e-9) {
  const na = (v) => v === null || v === undefined || (typeof v === 'number' && !Number.isFinite(v));
  if (na(a) || na(b)) return na(a) && na(b);
  if (typeof a === 'number' && typeof b === 'number') return Math.abs(a - b) <= tol * Math.max(1, Math.abs(a), Math.abs(b));
  return a === b;
}

/** Fresh-engine tick replay of the last K bars (the same method as repaint_test.mjs --mode live --live-engine fresh):
 *  every tick is a full PineTS run on (closed bars + the partial bar) with Date.now inside the bar, so the last bar is
 *  unconfirmed until its close update. onTick(result, {bar, tick, confirmed}) is called for each execution. */
export async function liveFresh(sp, { K = 6, nTicks = 4, window = 1200, onTick }) {
  const N = sp.chart.length, histN = N - K, first = Math.max(0, histN - window);
  const realNow = Date.now; const clock = { now: 0 };
  Date.now = () => clock.now;
  try {
    for (let i = histN; i < N; i++) {
      const bar = sp.chart[i];
      const bull = bar.close >= bar.open, pathPx = bull ? [bar.open, bar.low, bar.high, bar.close] : [bar.open, bar.high, bar.low, bar.close];
      const states = []; let h = bar.open, l = bar.open;
      for (let k = 1; k <= nTicks; k++) {
        const f = k / nTicks * 3, seg = Math.min(2, Math.floor(f)), w = f - seg, px = pathPx[seg] + (pathPx[seg + 1] - pathPx[seg]) * w;
        h = Math.max(h, px); l = Math.min(l, px);
        states.push({ o: bar.open, h, l, c: px, now: bar.openTime + (bar.closeTime - bar.openTime) * k / (nTicks + 1), confirmed: false });
      }
      states.push({ o: bar.open, h: bar.high, l: bar.low, c: bar.close, now: bar.closeTime, confirmed: true });
      for (let t = 0; t < states.length; t++) {
        const st = states[t];
        const partial = { openTime: bar.openTime, closeTime: bar.closeTime, open: st.o, high: st.h, low: st.l, close: st.c, volume: bar.volume };
        const rows = [...sp.chart.slice(first, i), partial];
        const built = buildSeries({ chart: rows, chartTf: sp.chartTf, lower: [] });
        clock.now = st.now;
        const r = await runScript({ src: sp.src, series: built, symbolInfo: sp.symbolInfo, chartTf: sp.chartTf, inputs: sp.inputs, agg: sp.agg,
          alertMode: 'realtime', others: buildOthers(sp.others, st.now + 1) });
        const { plots } = extractPlots(r.ctx);
        await onTick({ plots, drawings: summarizeDrawings(r.ctx, { full: true }), alerts: r.ctx.alerts || [], first }, { bar: i, tick: t, confirmed: st.confirmed });
      }
    }
  } finally { Date.now = realNow; }
  return { histN, first };
}

export function writeJson(name, obj) {
  const p = path.join(HERE, 'out', name);
  fs.mkdirSync(path.dirname(p), { recursive: true });
  fs.writeFileSync(p, JSON.stringify(obj, null, 1));
  return p;
}

/** Wilson 95% interval for k successes in n trials. */
export function wilson(k, n, z = 1.96) {
  if (!n) return [NaN, NaN, NaN];
  const p = k / n, d = 1 + z * z / n, c = (p + z * z / (2 * n)) / d, hw = z * Math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d;
  return [p, c - hw, c + hw];
}

/** Historical run on exactly these closed chart rows (no earlier history), with other symbols cut at the last close. */
export async function runRows(sp, rows, { alertMode = 'all', providerClass } = {}) {
  const built = buildSeries({ chart: rows, chartTf: sp.chartTf, lower: [] });
  const r = await runScript({ src: sp.src, series: built, symbolInfo: sp.symbolInfo, chartTf: sp.chartTf, inputs: sp.inputs, alertMode,
    agg: sp.agg, others: buildOthers(sp.others, rows.at(-1).closeTime), ...(providerClass ? { providerClass } : {}) });
  const { times, plots } = extractPlots(r.ctx);
  return { times, plots, alerts: r.ctx.alerts || [], drawings: summarizeDrawings(r.ctx, { full: true }), ms: r.ms };
}

/** Live (fresh-engine) approximation over the last K bars of sp.chart, compared with a historical run on the same rows.
 *  Every listed plot must equal the historical value at the bar's close (confirmed tick). In addition:
 *   carry:  updated at bar close only, so every unconfirmed tick shows the PREVIOUS bar's final value;
 *   stable: known at the bar's open, so every tick of the bar shows the same value (it may differ from the previous bar);
 *   provisional: allowed to churn intrabar; churn is counted, not failed.
 *  Alerts: per bar, the events fired on the replayed bar (unconfirmed ticks must fire none; at most one per bar). */
export async function liveCheck(sp, { K = 6, nTicks = 4, window = 1200, carry = [], stable = [], provisional = [], alertFilter = () => true } = {}) {
  const N = sp.chart.length, histN = N - K, first = Math.max(0, histN - window);
  const ref = await runRows(sp, sp.chart.slice(first));
  const ticks = [];
  await liveFresh(sp, { K, nTicks, window, onTick: (r, s) => {
    const li = s.bar - first;                                   // index of the replayed bar inside the tick run
    const vals = {};
    for (const t of [...carry, ...stable, ...provisional]) vals[t] = r.plots[t] ? r.plots[t][li] : undefined;
    const al = r.alerts.filter(a => a.bar_index === li && alertFilter(a));
    ticks.push({ ...s, vals, alerts: al.map(a => a.message || a.title) });
  } });
  const bars = []; let confMism = 0, confChurn = 0, provChurn = 0, unconfAlerts = 0, dupBars = 0, alertMism = 0, prevFinal = null;
  const byBar = new Map(); for (const t of ticks) { const a = byBar.get(t.bar) || []; a.push(t); byBar.set(t.bar, a); }
  for (const [bar, arr] of byBar) {
    const fin = arr.find(t => t.confirmed), un = arr.filter(t => !t.confirmed), ri = bar - first;
    const row = { bar, time: sp.chart[bar].openTime, ticks: arr.length, conf_mismatch: [], conf_churn: [], prov_churn: {}, alerts_unconfirmed: 0, alerts_close: 0 };
    for (const t of [...carry, ...stable, ...provisional]) if (!same(fin.vals[t], ref.plots[t][ri])) { row.conf_mismatch.push({ plot: t, live: fin.vals[t], hist: ref.plots[t][ri] }); confMism++; }
    for (const t of carry) {
      const want = prevFinal ? prevFinal[t] : ref.plots[t][ri - 1];
      for (const u of un) if (!same(u.vals[t], want)) { row.conf_churn.push({ plot: t, tick: u.tick, live: u.vals[t], prev_final: want }); confChurn++; }
    }
    for (const t of stable) for (const u of un) if (!same(u.vals[t], fin.vals[t])) { row.conf_churn.push({ plot: t, tick: u.tick, live: u.vals[t], at_close: fin.vals[t] }); confChurn++; }
    for (const t of provisional) { const n = un.filter(u => !same(u.vals[t], fin.vals[t])).length; row.prov_churn[t] = n; provChurn += n; }
    row.alerts_unconfirmed = un.reduce((s, u) => s + u.alerts.length, 0); unconfAlerts += row.alerts_unconfirmed;
    row.alerts_close = fin.alerts.length;
    const histAlerts = ref.alerts.filter(a => a.bar_index === ri && alertFilter(a)).length;
    row.alerts_hist = histAlerts; if (row.alerts_close !== histAlerts) alertMism++;
    if (row.alerts_unconfirmed + row.alerts_close > 1) dupBars++;
    row.alert_messages = fin.alerts;
    bars.push(row);
    prevFinal = fin.vals;
  }
  const pass = confMism === 0 && confChurn === 0 && unconfAlerts === 0 && dupBars === 0 && alertMism === 0;
  return { method: `fresh-engine tick replay (approximation): ${K} bars x (${nTicks} synthetic ticks + close update), window ${window}`,
    first, executions: ticks.length, confirmed_mismatches: confMism, confirmed_churn: confChurn, provisional_churn: provChurn,
    alerts_on_unconfirmed_ticks: unconfAlerts, bars_with_duplicate_alerts: dupBars, bars_alert_count_differs_from_history: alertMism, pass, bars };
}
