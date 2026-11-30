// p6_test.mjs: P6 safe-HTF checks (PREREG P6 + Addendum B3) in PineTS 0.13.1.
//   nice -n 10 node p6_test.mjs
// Static checks and the prefix test (repaint_test.mjs, with ES data) are run separately.
import path from 'node:path';
import { spec, run, liveCheck, writeJson, pinetsVersion, LocalProvider, same, CME, SP, DATA } from './e14lib.mjs';

const SCRIPT = 'P6_safe_htf.pine';
const ES = { 'symbol-data': `ES=${DATA.ES60}@60` };
const out = { pinets: pinetsVersion(), runs: {}, provider_tests: {}, guard: {}, other_markets: {}, live: [] };
let allPass = true;
const fail = (msg) => { allPass = false; console.log('   FAIL: ' + msg); };

/** A provider that throws for every ticker except the chart's (Addendum B3): an "invalid symbol" as TradingView reports it. */
class ThrowingProvider extends LocalProvider {
  async getMarketData(tickerId, ...a) { if (this._route(tickerId) !== this) throw new Error(`symbol not found: ${tickerId}`); return super.getMarketData(tickerId, ...a); }
  async getSymbolInfo(tickerId) { if (this._route(tickerId) !== this) throw new Error(`symbol not found: ${tickerId}`); return super.getSymbolInfo(tickerId); }
}

const REF_PLOTS = ['P6 refC', 'P6 refT', 'P6 refOk', 'P6 refW'];
const nonRef = (plots) => Object.keys(plots).filter(k => !REF_PLOTS.includes(k));
function diffPlots(a, b, keys) { let n = 0; for (const k of keys) for (let i = 0; i < a[k].length; i++) if (!same(a[k][i], b[k][i])) n++; return n; }
function summary(r) {
  const P = r.plots, N = r.n;
  const firstRef = P['P6 refOk'].findIndex(v => v === 1);
  const refGaps = firstRef < 0 ? N : P['P6 refOk'].slice(firstRef).filter(v => v !== 1).length;
  return { bars: N, ms: r.ms, warnings: r.warnings, checks: P['P6 checks'].at(-1), mismatches: P['P6 mism'].at(-1),
    new_periods: P['P6 newP'].filter(v => v === 1).length, status2_bars: P['P6 status'].filter(v => v === 2).length,
    conf_ok_bars: P['P6 conf ok'].filter(v => v === 1).length, ref_ok_bars: P['P6 refOk'].filter(v => v === 1).length,
    first_ref_ok_bar: firstRef, ref_not_ok_after_first: refGaps,
    provider_requests: Object.fromEntries((r.provider?.requests || []).map(q => [`${q.ticker} ${q.tf}`, q.n])), unknown_tickers: [...(r.provider?.unknownTickers || [])] };
}

// ---- 1. reference symbol available (ES)
const spES = spec(SCRIPT, { extra: ES });
const rES = await run(spES);
out.runs.with_es = summary(rES);
console.log('[with ES]', JSON.stringify(out.runs.with_es));
if (out.runs.with_es.mismatches !== 0) fail('consistency mismatches with ES run');
{ // refOk after warm-up: every exception must be a chart bar with no reference bar at the same time (data, not script)
  const esTimes = new Set(spES.others[0].series[0].candles.map(c => c.openTime));
  const first = out.runs.with_es.first_ref_ok_bar, ex = [];
  for (let i = Math.max(0, first); i < rES.n; i++) if (rES.plots['P6 refOk'][i] !== 1)
    ex.push({ bar: i, time: new Date(rES.times[i]).toISOString(), es_bar_at_same_time: esTimes.has(rES.times[i]) });
  out.runs.with_es.ref_exceptions = ex;
  out.runs.with_es.ref_exceptions_unexplained = ex.filter(e => e.es_bar_at_same_time).length;
  console.log('[refOk exceptions after warm-up]', JSON.stringify(ex));
  if (first < 0 || out.runs.with_es.ref_exceptions_unexplained !== 0) fail('refOk not 1 after warm-up (unexplained)');
}

// time_close(htf) probe (Addendum B3): on the last chart bar of each CME session (the bar before a newP bar),
// TradingView documents time_close("D") as the daily bar's close, i.e. this bar's own time_close.
{
  const P = rES.plots; let n = 0, eqBarClose = 0, eqHtfOpen = 0; const ex = [];
  for (let i = 1; i < rES.n; i++) if (P['P6 newP'][i] === 1) {
    const j = i - 1; n++;
    if (P['P6 htf close'][j] === P['P6 bar close'][j]) eqBarClose++;
    if (P['P6 htf close'][j] === P['P6 cT'][i]) eqHtfOpen++;
    if (ex.length < 3) ex.push({ bar: j, bar_close: new Date(P['P6 bar close'][j]).toISOString(), time_close_htf: new Date(P['P6 htf close'][j]).toISOString(), htf_bar_open: new Date(P['P6 cT'][i]).toISOString() });
  }
  out.time_close_probe = { session_last_bars: n, time_close_htf_equals_bar_close: eqBarClose, time_close_htf_equals_htf_open: eqHtfOpen, examples: ex,
    note: 'PineTS returns the HTF bar OPEN for time_close(htf); TradingView documents the HTF bar CLOSE. Status 2 (early-final) is therefore never reached offline: NOT RUN.' };
  console.log('[time_close probe]', JSON.stringify(out.time_close_probe));
}

// ---- 2. reference symbol without data (unknown ticker, empty series), ignore = true
const spNo = spec(SCRIPT);
const rNo = await run(spNo);
out.provider_tests.empty_ignore_true = { ...summary(rNo),
  non_ref_plots_differing_from_es_run: diffPlots(rES.plots, rNo.plots, nonRef(rES.plots)) };
console.log('[no ES data, ignore=true]', JSON.stringify(out.provider_tests.empty_ignore_true));
if (out.provider_tests.empty_ignore_true.ref_ok_bars !== 0) fail('refOk should be 0 without ES data');
if (out.provider_tests.empty_ignore_true.non_ref_plots_differing_from_es_run !== 0) fail('a missing reference changed non-reference outputs');

// ---- 3. throwing provider, ignore = true: must continue with refOk = 0
try {
  const r = await run(spNo, { providerClass: ThrowingProvider });
  out.provider_tests.throw_ignore_true = { ran: true, ...summary(r), non_ref_plots_differing_from_es_run: diffPlots(rES.plots, r.plots, nonRef(rES.plots)) };
  if (out.provider_tests.throw_ignore_true.ref_ok_bars !== 0 || out.provider_tests.throw_ignore_true.non_ref_plots_differing_from_es_run !== 0) fail('throwing provider, ignore=true');
} catch (e) { out.provider_tests.throw_ignore_true = { ran: false, error: String(e.message || e).slice(0, 300) }; fail('throwing provider with ignore=true halted'); }
console.log('[throwing provider, ignore=true]', JSON.stringify({ ...out.provider_tests.throw_ignore_true, provider_requests: undefined }));

// ---- 4. control: throwing provider, ignore = false: must halt
const spHalt = spec(SCRIPT, { inputs: { 'Ignore an invalid reference symbol (false = halt; control only)': false } });
try {
  const r = await run(spHalt, { providerClass: ThrowingProvider });
  out.provider_tests.throw_ignore_false = { halted: false, ref_ok_bars: r.plots['P6 refOk'].filter(v => v === 1).length };
  fail('control did not halt');
} catch (e) { out.provider_tests.throw_ignore_false = { halted: true, error: String(e.message || e).slice(0, 300) }; }
console.log('[control: throwing provider, ignore=false]', JSON.stringify(out.provider_tests.throw_ignore_false));

// ---- 5. informational: empty data, ignore = false (PineTS has no "symbol not found" for an empty series)
try {
  const r = await run(spHalt);
  out.provider_tests.empty_ignore_false = { halted: false, ref_ok_bars: r.plots['P6 refOk'].filter(v => v === 1).length,
    note: 'PineTS serves an empty series as na and does not halt. TradingView halts on an invalid symbol when ignore_invalid_symbol = false; an existing symbol with no data in range is a different case (NOT RUN offline).' };
} catch (e) { out.provider_tests.empty_ignore_false = { halted: true, error: String(e.message || e).slice(0, 300) }; }
console.log('[empty data, ignore=false]', JSON.stringify(out.provider_tests.empty_ignore_false));

// ---- 6. HTF guard: htf at the chart TF is disabled; 240 and W are smoke runs, with both new-period detection rules.
// timeframe.change (pre-registered) vs "HTF time change" (added after the first 240 run showed an anchor disagreement:
// PineTS's timeframe.change("240") fires on a UTC 4-hour grid while the harness builds 4-hour bars from the session open).
const DET = 'New-period detection';
for (const [tf, det] of [['60', 'timeframe.change'], ['240', 'timeframe.change'], ['240', 'HTF time change'], ['W', 'timeframe.change'], ['W', 'HTF time change'], ['D', 'HTF time change']]) {
  const r = await run(spec(SCRIPT, { inputs: { 'Higher timeframe': tf, [DET]: det }, extra: ES }));
  const P = r.plots;
  const hrs = {}; for (let i = 0; i < r.n; i++) if (P['P6 newP'][i] === 1) { const h = new Date(r.times[i]).getUTCHours(); hrs[h] = (hrs[h] || 0) + 1; }
  const s = { ...summary(r), detection: det, enabled: P['P6 htf enabled'].at(-1), cH_non_na: P['P6 cH'].filter(v => v !== null).length,
    dH_non_na: P['P6 dH'].filter(v => v !== null).length, new_period_utc_hours: hrs };
  out.guard[`${tf} | ${det}`] = s;
  console.log(`[htf ${tf} | ${det}]`, JSON.stringify({ enabled: s.enabled, cH_non_na: s.cH_non_na, dH_non_na: s.dH_non_na, checks: s.checks, mismatches: s.mismatches, ref_ok_bars: s.ref_ok_bars, new_period_utc_hours: hrs }));
  if (tf === '60' && (s.enabled !== 0 || s.cH_non_na !== 0 || s.dH_non_na !== 0 || s.ref_ok_bars !== 0)) fail('guard did not disable htf = chart TF');
  if (det === 'HTF time change' && s.mismatches !== 0) fail(`consistency mismatches for htf ${tf} with HTF time change detection`);
  if (tf === 'W' && s.mismatches !== 0) fail(`consistency mismatches for htf W (${det})`);
}

// ---- 7. other markets (session alignment): GC 1h (New York session preset), ES 1h, BTC 1h (24x7, last 6,000 bars)
const others = [
  { name: 'GC 1h, htf D, ref ES', sp: spec(SCRIPT, { data: DATA.GC60, symbol: 'GC', extra: ES }) },
  { name: 'ES 1h, htf D, ref ES (= chart symbol)', sp: spec(SCRIPT, { data: DATA.ES60, symbol: 'ES', inputs: { 'Reference symbol': 'CME_MINI:ES1!' } }) },
  { name: 'BTC 1h, htf D, ref ES (absent)', sp: spec(SCRIPT, { data: path.join(SP, 'brief/study/classic_tools/btc_1h.csv'), symbol: 'BTC' }), skipTail: 6000 },
];
for (const o of others) {
  const r = await run(o.sp, o.skipTail ? { skip: o.sp.chart.length - o.skipTail } : {});
  out.other_markets[o.name] = summary(r);
  console.log(`[${o.name}]`, JSON.stringify({ bars: r.n, checks: out.other_markets[o.name].checks, mismatches: out.other_markets[o.name].mismatches, ref_ok_bars: out.other_markets[o.name].ref_ok_bars }));
}

// ---- 8. live approximation: the data's last 6 bars and a window whose replayed bars include a new HTF period
const P = rES.plots, N = rES.n;
const newBars = []; for (let i = 0; i < N; i++) if (P['P6 newP'][i] === 1) newBars.push(i);
const nb = newBars.filter(i => i < N - 30).at(-1);
for (const w of [{ name: 'last 6 bars', end: N }, { name: `ends 3 bars after the new period at bar ${nb}`, end: nb + 4, newBar: nb }]) {
  const spw = { ...spES, chart: spES.chart.slice(0, w.end) };
  const lr = await liveCheck(spw, { K: 6, nTicks: 4, window: 1200,
    stable: ['P6 cH', 'P6 cL', 'P6 cC', 'P6 cT', 'P6 conf ok', 'P6 refC', 'P6 refT', 'P6 refOk', 'P6 htf enabled', 'P6 newP', 'P6 dValid'],
    carry: ['P6 checks', 'P6 mism'], provisional: ['P6 dH', 'P6 dL', 'P6 dC', 'P6 status'] });
  out.live.push({ ...w, ...lr });
  if (!lr.pass) fail(`live ${w.name}`);
  console.log(`[live ${w.name}] ${lr.pass ? 'PASS' : 'FAIL'} | confirmed mismatches ${lr.confirmed_mismatches} | churn in confirmed outputs ${lr.confirmed_churn} | provisional churn ${lr.provisional_churn}`);
}

out.pass = allPass;
writeJson('p6_test.json', out);
console.log(`P6 VERDICT: ${allPass ? 'PASS' : 'FAIL'} (pre-registered criteria; the 240 timeframe.change smoke run is reported, not scored; early-final status 2: NOT RUN offline, see the time_close probe)`);
