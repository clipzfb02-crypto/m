#!/usr/bin/env node
// repaint_test.mjs: offline no-repaint, start-point-parity and realtime-approximation tests in PineTS.
//
//   node repaint_test.mjs --script FILE.pine --data CHART.json --tf 60 [--symbol NQ] [any run_pinets.mjs data option]
//        [--mode prefix|start|live|all]            (default prefix)
//        [--signals "Title A,Title B"]             (plots to compare; default every plot)
//        [--tol 1e-9] [--alerts] [--raw-offsets] [--out REPORT.json] [--quiet]
//        prefix/start compare plots where the chart DISPLAYS them (bar + plot offset), so offset = -k back-dating is
//        caught; --raw-offsets compares the computing bar instead. live always uses the computing bar.
//        prefix ALSO compares every plot that has an offset at its computing bar (R10 third pass, H-17): with offset = +k
//        the newest k values before a cut are displayed beyond it and a display-only comparison never sees them.
//   node repaint_test.mjs --self-test --data CHART.json --tf 60 [--symbol NQ] [--with-live]
//        built-in controls (no --script needed); --with-live also runs the live approximation on them
//   prefix: [--cuts -500,-250]   prefix lengths, negative = N-k, positive = absolute (the full run N is always added)
//           [--ncuts 6] [--cut-span 500]  default when --cuts is absent: 6 cuts spread over the last 500 bars
//           [--last-k 0]          also exclude the last k bars of each prefix from the comparison
//   start:  [--skips 250,500]     chart start offsets compared with the run that starts at bar 0
//           [--min-agree 1] [--converge-within B]  pass rule (defaults: exact identity after the later start)
//           [--tail W]            also report agreement over the last W bars; --min-agree then applies to that window
//                                 (PENG-10 rule: --tail 1000 --min-agree 0.98 --converge-within 2*H)
//   live:   [--live-bars 20] [--ticks 4] [--ticks-from FILE@TF] [--live-window W] [--live-engine fresh|stream]
//           last K bars replayed as intrabar ticks; W = closed bars kept before them (speed); stream = experimental
//
// PREFIX = no-repaint test. The script runs on bars [0,n) for each prefix n and on all N bars. Every bar of a prefix
//   run is a closed historical bar, and each higher timeframe ends with a PARTIAL bar (aggregated from the chart
//   series), exactly what a live chart sees at that moment. A plotted value on bar i that differs between the prefix
//   run and the full run means bar i's output depends on data after bar i: lookahead or repainting. PASS = identical.
// START = start-point parity (pine_eng PENG-10). The chart begins at bar s (higher timeframes keep their earlier
//   history). Path-dependent state (ledgers, learned weights, calc windows tied to last_bar_index) makes outputs
//   differ; the report gives agreement % and the bar after which the runs become identical (convergence).
// LIVE = realtime approximation, NOT TradingView's realtime engine or Bar Replay. The last K bars are replayed as
//   intrabar ticks with a simulated clock, so barstate.isconfirmed is false until each bar's close and higher
//   timeframes are re-aggregated from the partial bar. It checks that each bar's final (confirmed) values equal the
//   historical run's, and counts provisional intrabar churn and alert events per bar (duplicates, unconfirmed).
//   --live-engine fresh (default): each tick is a fresh run (exact w.r.t. PineTS history; no var rollback tested).
//   --live-engine stream: PineTS stream() with var rollback between ticks; EXPERIMENTAL (a PineTS 0.13.1 rollback
//   defect in request.security contexts is patched; residual HTF differences at session boundaries remain).
//   Ticks come from a lower-timeframe file (--ticks-from) or from a synthetic colour-rule path (bull bar O -> L -> H -> C,
//   bear bar O -> H -> L -> C; see ticksFor). It is not the 'nearer extreme first' path. [R10: header corrected to match the code]
//
// --alerts compares events by (bar, type, title/id) and by their message text; both must match.
// Exit code 0 = every selected comparison passed, 1 = a difference was found, 2 = harness error.
// R10 red-team review (2026-12-03; second and third passes 2026-12-04): fixes are marked "R10" in the code; see
// OFFLINE_TOOLCHAIN.md, "Red-team review (R10)".

import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { parseArgs, loadRunSpec, loadCandles, buildSeries, buildOthers, runScript, extractPlots, LocalProvider, normTf, pinetsVersion }
  from './run_pinets.mjs';
import { PineTS, Indicator } from 'pinets';

const list = (v) => (v === undefined || v === true ? [] : String(v).split(',').map(s => s.trim()).filter(Boolean));
const iso = (t) => new Date(t).toISOString().replace('.000Z', 'Z');

function same(a, b, tol) {
  if (a === null || a === undefined) return b === null || b === undefined;
  if (b === null || b === undefined) return false;
  if (typeof a === 'number' && typeof b === 'number') return Math.abs(a - b) <= tol * Math.max(1, Math.abs(a), Math.abs(b));
  return JSON.stringify(a) === JSON.stringify(b);
}

/** Compare two aligned plot sets over chart bar indices [from, to). Returns per-signal stats. */
function comparePlots(ref, test, signals, { from, to, tol, refOffset = 0, testOffset = 0 }) {
  const out = {};
  for (const s of signals) {
    const A = ref.plots[s], B = test.plots[s];
    if (!A || !B) { out[s] = { error: `plot '${s}' missing in ${!A ? 'reference' : 'test'} run` }; continue; }
    let n = 0, bad = 0, first = null, last = null;
    for (let i = from; i < to; i++) {
      const a = A[i - refOffset], b = B[i - testOffset];
      n++;
      if (!same(a, b, tol)) { bad++; const d = { bar: i, time: iso(ref.times[i - refOffset]), ref: a ?? null, test: b ?? null }; if (!first) first = d; last = d; }
    }
    out[s] = { compared: n, mismatches: bad, agree_pct: n ? +(100 * (n - bad) / n).toFixed(4) : null, first_mismatch: first, last_mismatch: last };
  }
  return out;
}
function alertKey(e, withMsg = false) { return `${e.time}|${e.type}|${e.title || e.id || ''}` + (withMsg ? `|${e.message ?? ''}` : ''); }
// differing_keys compares (bar time, type, title/id); differing_messages also compares the message text, which carries
// the target price/score in alert() calls (R10: before, an alert whose payload changed with the same key passed).
function compareAlerts(refAlerts, testAlerts, t0, t1) {
  const inWin = (e) => e.time >= t0 && e.time < t1;
  const diff = (withMsg) => {
    const R = new Map(), T = new Map();
    for (const e of refAlerts.filter(inWin)) R.set(alertKey(e, withMsg), (R.get(alertKey(e, withMsg)) || 0) + 1);
    for (const e of testAlerts.filter(inWin)) T.set(alertKey(e, withMsg), (T.get(alertKey(e, withMsg)) || 0) + 1);
    return { R, T, onlyRef: [...R.keys()].filter(k => R.get(k) !== T.get(k)), onlyTest: [...T.keys()].filter(k => T.get(k) !== R.get(k)) };
  };
  const k = diff(false), m = diff(true);
  return { ref_events: [...k.R.values()].reduce((s, v) => s + v, 0), test_events: [...k.T.values()].reduce((s, v) => s + v, 0),
    differing_keys: k.onlyRef.length + k.onlyTest.length, differing_messages: m.onlyRef.length + m.onlyTest.length,
    examples: [...k.onlyRef.slice(0, 3).map(x => 'ref only: ' + x), ...k.onlyTest.slice(0, 3).map(x => 'test only: ' + x),
      ...(k.onlyRef.length + k.onlyTest.length === 0 ? [...m.onlyRef.slice(0, 2).map(x => 'ref message: ' + x), ...m.onlyTest.slice(0, 2).map(x => 'test message: ' + x)] : [])] };
}

async function runOnce(spec, { bars, skip = 0, alertMode = 'all', rawOffsets = false }) {
  const built = buildSeries({ chart: spec.chart, chartTf: spec.chartTf, lower: spec.lower, nativeHtf: spec.nativeHtf, bars, skip });
  const rows = built.series[spec.chartTf];
  const cut = bars && bars < spec.chart.length ? rows.at(-1).closeTime : undefined;
  const r = await runScript({ src: spec.src, series: built, symbolInfo: spec.symbolInfo, chartTf: spec.chartTf, inputs: spec.inputs, agg: spec.agg, alertMode, others: buildOthers(spec.others, cut, spec.chartTf) });
  // values are compared where the chart DISPLAYS them (plot offset applied), so a value back-dated with a negative
  // offset after confirmation is a changed past value (--raw-offsets compares the computing bar instead)
  const p = extractPlots(r.ctx, { displayOffset: !rawOffsets && spec.displayOffset !== false });
  // R10 (third pass, H-17): the computing-bar values too. With a POSITIVE offset the values of the last k bars before a
  // prefix cut are displayed beyond the cut and dropped, so a display-only comparison never sees them (control C3:
  // lookahead_off shown with offset = 3 gave 0 mismatches at 6 cuts). testPrefix compares offset plots at both positions.
  const raw = Object.keys(p.offsets || {}).length ? extractPlots(r.ctx, { displayOffset: false }).plots : p.plots;
  return { ...p, rawPlots: raw, alerts: r.ctx.alerts || [], ms: r.ms, n: rows.length, skip };
}

// ------------------------------------------------------------------------------------------------
// PREFIX
// ------------------------------------------------------------------------------------------------
async function testPrefix(spec, a, log) {
  const N = spec.chart.length;
  // Default: --ncuts (6) prefix ends spread evenly over the last --cut-span (500) bars. Several cuts are needed: a
  // lookahead leak is invisible at a cut where the forming HTF bar already shows its final value (observed on GC 1h:
  // the day's high was already in at both of two cuts, so a leak passed; see OFFLINE_TOOLCHAIN.md §4.3).
  let cutsRaw = list(a.cuts);
  if (!cutsRaw.length) { const k = Number(a.ncuts || 6), span = Math.min(Number(a['cut-span'] || 500), N - 2); cutsRaw = Array.from({ length: k }, (_, j) => String(-Math.max(1, Math.round(span * (k - j) / k) - (j % 2 ? 7 : 0)))); }
  const cuts = [...new Set(cutsRaw.map(Number).map(c => c < 0 ? N + c : c).filter(c => c > 0 && c < N))].sort((x, y) => x - y);
  const lastK = Number(a['last-k'] || 0), tol = Number(a.tol ?? 1e-9);
  log(`prefix test: full N=${N}, prefixes ${cuts.join(', ')}, excluding the last ${lastK} bar(s) of each prefix`);
  const full = await runOnce(spec, {});
  log(`  full run: ${full.ms} ms, ${Object.keys(full.plots).length} plots`);
  const signals = list(a.signals).length ? list(a.signals) : Object.keys(full.plots);
  const res = { mode: 'prefix', N, cuts, last_k: lastK, signals, runs: [] };
  for (const n of cuts) {
    const pr = await runOnce(spec, { bars: n });
    const cmp = comparePlots(full, pr, signals, { from: 0, to: n - lastK, tol });
    // H-17 (R10 third pass): a plot with a non-zero offset is ALSO compared at its computing bar, because a positive
    // offset pushes the newest values past the cut, where the display comparison drops them. Both must match.
    const offSig = spec.displayOffset === false ? [] : signals.filter(s => full.offsets?.[s] || pr.offsets?.[s]);
    if (offSig.length) {
      const raw = comparePlots({ ...full, plots: full.rawPlots }, { ...pr, plots: pr.rawPlots }, offSig, { from: 0, to: n - lastK, tol });
      for (const s of offSig) if (cmp[s] && !cmp[s].error) { cmp[s].computing_bar_mismatches = raw[s].error ? NaN : raw[s].mismatches; cmp[s].computing_bar_first_mismatch = raw[s].first_mismatch ?? null; }
    }
    const lastBar = comparePlots(full, pr, signals, { from: n - 1, to: n, tol });
    const r = { prefix: n, ms: pr.ms, last_bar_time: iso(spec.chart[n - 1].openTime), signals: cmp, last_bar_only: Object.fromEntries(Object.entries(lastBar).map(([k, v]) => [k, v.mismatches === 0])) };
    if (a.alerts) r.alerts = compareAlerts(full.alerts, pr.alerts, -Infinity, spec.chart[n - 1 - lastK + 1]?.openTime ?? Infinity);
    r.pass = Object.values(cmp).every(v => !v.error && v.mismatches === 0 && (v.computing_bar_mismatches === undefined || v.computing_bar_mismatches === 0)) && (!r.alerts || (r.alerts.differing_keys === 0 && r.alerts.differing_messages === 0));
    res.runs.push(r);
    log(`  prefix ${n} (${r.last_bar_time}): ${r.pass ? 'IDENTICAL' : 'DIFFERS'} | ` + Object.entries(cmp).map(([k, v]) => v.error ? `${k}: ${v.error}` : `${k}: ${v.mismatches}/${v.compared}${v.first_mismatch ? ` first@${v.first_mismatch.bar}` : ''}${v.computing_bar_mismatches !== undefined ? ` (computing bar: ${v.computing_bar_mismatches})` : ''}`).join(' | ') + (r.alerts ? ` | alerts differ: ${r.alerts.differing_keys} keys, ${r.alerts.differing_messages} with message` : ''));
  }
  res.pass = res.runs.every(r => r.pass);
  return res;
}

// ------------------------------------------------------------------------------------------------
// START-POINT PARITY
// ------------------------------------------------------------------------------------------------
async function testStart(spec, a, log) {
  const N = spec.chart.length;
  const skips = (list(a.skips).length ? list(a.skips) : ['250', '500']).map(Number).filter(s => s > 0 && s < N - 1);
  const tol = Number(a.tol ?? 1e-9), minAgree = Number(a['min-agree'] ?? 1), within = a['converge-within'] !== undefined ? Number(a['converge-within']) : null;
  // --tail W: also measure agreement over the last W bars only (pine_eng PENG-10 Step 1: >= 98% agreement over the last
  // 1,000 confirmed bars). When given, the --min-agree rule is applied to the tail window instead of all common bars.
  const tail = a.tail !== undefined ? Number(a.tail) : null;
  log(`start-point test: reference starts at bar 0; test runs start at ${skips.join(', ')}${tail ? `; tail window = last ${tail} bars` : ''}`);
  const ref = await runOnce(spec, {});
  const signals = list(a.signals).length ? list(a.signals) : Object.keys(ref.plots);
  const res = { mode: 'start', N, skips, signals, min_agree: minAgree, converge_within: within, tail, runs: [] };
  for (const s of skips) {
    const t = await runOnce(spec, { skip: s });
    const cmp = comparePlots(ref, t, signals, { from: s, to: N, tol, testOffset: s });
    const tcmp = tail ? comparePlots(ref, t, signals, { from: Math.max(s, N - tail), to: N, tol, testOffset: s }) : null;
    for (const [k, v] of Object.entries(cmp)) {
      if (v.error) continue;
      v.converged_after_bar = v.last_mismatch ? v.last_mismatch.bar + 1 : s;
      v.bars_to_converge = v.last_mismatch ? v.last_mismatch.bar + 1 - s : 0;
      if (tcmp) { v.tail_compared = tcmp[k].compared; v.tail_mismatches = tcmp[k].mismatches; v.tail_agree_pct = tcmp[k].agree_pct; }
    }
    const agreeOf = (v) => (tail ? v.tail_agree_pct : v.agree_pct);
    const pass = Object.values(cmp).every(v => !v.error && agreeOf(v) >= 100 * minAgree && (within === null ? v.mismatches === 0 || minAgree < 1 : v.bars_to_converge <= within));
    res.runs.push({ skip: s, start_time: iso(spec.chart[s].openTime), ms: t.ms, signals: cmp, pass });
    log(`  start ${s} (${iso(spec.chart[s].openTime)}): ${pass ? 'PASS' : 'FAIL'} | ` + Object.entries(cmp).map(([k, v]) => v.error ? `${k}: ${v.error}` : `${k}: agree ${v.agree_pct}%${tail ? ` (last ${v.tail_compared}: ${v.tail_agree_pct}%)` : ''} converged after ${v.bars_to_converge} bars`).join(' | '));
  }
  res.pass = res.runs.every(r => r.pass);
  return res;
}

// ------------------------------------------------------------------------------------------------
// LIVE (realtime approximation with a simulated clock)
// ------------------------------------------------------------------------------------------------
/** Intrabar tick states for one bar: an array of partial candles, the last one equal to the full bar. */
function ticksFor(bar, sub, nSynth) {
  if (sub && sub.length) {
    const out = []; let o = sub[0].open, h = -Infinity, l = Infinity, v = 0;
    for (const s of sub) { h = Math.max(h, s.high); l = Math.min(l, s.low); v += Number.isFinite(s.volume) ? s.volume : 0; out.push({ open: o, high: h, low: l, close: s.close, volume: v, at: s.closeTime }); }
    const last = out[out.length - 1];   // force exact agreement with the chart bar (sub-bars may be inconsistent)
    Object.assign(last, { open: bar.open, high: bar.high, low: bar.low, close: bar.close, volume: bar.volume });
    return out;
  }
  // synthetic path, colour rule: bull bar O -> L -> H -> C, bear bar O -> H -> L -> C
  const bull = bar.close >= bar.open;
  const path = bull ? [bar.open, bar.low, bar.high, bar.close] : [bar.open, bar.high, bar.low, bar.close];
  const pts = [];
  for (let k = 1; k <= nSynth; k++) { const f = k / nSynth * 3; const seg = Math.min(2, Math.floor(f)); const w = f - seg; pts.push(path[seg] + (path[seg + 1] - path[seg]) * w); }
  const dur = bar.closeTime - bar.openTime; let h = bar.open, l = bar.open;
  return pts.map((px, k) => { h = Math.max(h, px); l = Math.min(l, px); const last = k === pts.length - 1;
    return { open: bar.open, high: last ? bar.high : h, low: last ? bar.low : l, close: last ? bar.close : px, volume: Number.isFinite(bar.volume) ? bar.volume * (k + 1) / pts.length : NaN, at: bar.openTime + dur * (k + 1) / (pts.length + 1) }; });
}

class LiveProvider extends LocalProvider {
  constructor(opts, { chartTf, chart, histN, ticks, lowerAll, simClock }) {
    super(opts);
    this.chartTf = normTf(chartTf); this.chart = chart; this.histN = histN; this.ticks = ticks; this.lowerAll = lowerAll; this.simClock = simClock;
    this.exhausted = false;
    this.cur = histN - 1; this.tick = ticks[histN - 1] ? ticks[histN - 1].length - 1 : 0;  // bar histN-1 complete
    this.done = false; this.events = [];
    this._setVisible(chart.slice(0, histN), chart[histN - 1].closeTime);
  }
  _setVisible(rows, now) {
    this.series[this.chartTf] = rows;
    for (const { tf, candles } of this.lowerAll) this.series[tf] = candles.filter(c => c.closeTime <= now + 1);
    this._aggCache = new Map();
    this.simClock.now = now;
  }
  _advance() {
    // next tick state; returns false when the replay is finished
    const lastIdx = this.chart.length - 1;
    if (this.cur === lastIdx && this.tick === this.ticks[lastIdx].length - 1) {
      if (this.finalConfirmSent) { this.exhausted = true; return false; }
      this.finalConfirmSent = true;                            // the last bar's own close (confirmation) update
      this._setVisible(this.chart.slice(0, lastIdx + 1), this.chart[lastIdx].closeTime);
      return true;
    }
    if (this.tick < this.ticks[this.cur].length - 1 && this.cur >= this.histN) this.tick++;
    else { this.cur++; this.tick = 0; }
    const b = this.chart[this.cur], t = this.ticks[this.cur][this.tick];
    const partial = { openTime: b.openTime, closeTime: b.closeTime, open: t.open, high: t.high, low: t.low, close: t.close, volume: t.volume };
    this._setVisible([...this.chart.slice(0, this.cur), partial], Math.min(t.at, b.closeTime - 1));
    return true;
  }
  async getMarketData(tickerId, timeframe, limit, sDate, eDate) {
    const isChart = normTf(timeframe) === this.chartTf && (this._route(tickerId) === this);
    if (isChart && sDate != null) {                            // a streaming poll by the main context: one tick
      if (!this._advance()) return [];
      this.events.push({ bar: this.cur, tick: this.tick, now: this.simClock.now });
    }
    return super.getMarketData(tickerId, timeframe, limit, sDate, eDate);
  }
}

// PineTS 0.13.1 defect found by this harness (OFFLINE_TOOLCHAIN.md, parity register R-6): during streaming updates a
// request.security() secondary context rolls back its market data but not its plain-array `params`, so values are
// read from stale slots (51 of 60 live bars wrong on a D high[1] probe). This patch truncates them; 3 of 60 bars
// (each session's last bar) still differ, so the stream engine is diagnostic only.
let streamPatched = false;
function patchStreamRollback() {
  if (streamPatched) return;
  const orig = PineTS.prototype._popLastBar;
  if (typeof orig !== 'function') throw new Error('PineTS internals changed: _popLastBar not found; run --live-engine fresh');
  PineTS.prototype._popLastBar = function (context) {
    orig.call(this, context);
    const L = context.data.close.data.length;
    for (const k in (context.params || {})) { const v = context.params[k]; if (Array.isArray(v) && v.length > L) v.length = L; }
  };
  streamPatched = true;
}

function liveValues(plots, signals, barTime) {
  const vals = {};
  for (const s of signals) {
    const d = plots[s]?.data; let v = null;
    if (d) for (let k = d.length - 1; k >= 0; k--) if (d[k].time === barTime) { v = d[k].value ?? null; break; }
    if (typeof v === 'number' && !Number.isFinite(v)) v = null;
    vals[s] = v;
  }
  return vals;
}

// FRESH engine: every tick is a complete, fresh PineTS run on (closed bars + the partial bar) with the simulated clock
// inside the partial bar, so the last bar is unconfirmed (barstate.isconfirmed = false) until its final tick. It is
// exact with respect to PineTS's historical engine but does not exercise var rollback between ticks.
// Approximations: lower-timeframe arrays hold only completed intrabars; other symbols (--symbol-data) are served with
// their complete bars up to the current bar, so intermarket values on an unconfirmed tick may see that symbol's close.
async function liveFresh(spec, ctx) {
  const { first, N, ticks, signals, clock } = ctx; const tickLog = [], alerts = [];
  for (let i = ctx.histN; i < N; i++) {
    const bar = spec.chart[i];
    const states = ticks[i].map((t, k) => ({ t, now: Math.min(t.at, bar.closeTime - 1), last: false }));
    states.push({ t: { open: bar.open, high: bar.high, low: bar.low, close: bar.close, volume: bar.volume }, now: bar.closeTime, last: true });  // close update
    for (const st of states) {
      const partial = { openTime: bar.openTime, closeTime: bar.closeTime, open: st.t.open, high: st.t.high, low: st.t.low, close: st.t.close, volume: st.t.volume };
      // the chart starts at `first`, but higher timeframes keep the earlier history (as in the reference run)
      const rows = [...spec.chart.slice(0, i), partial];
      const lower = spec.lower.map(l => ({ tf: l.tf, candles: l.candles.filter(c => c.closeTime <= st.now + 1) }));
      const built = buildSeries({ chart: rows, chartTf: spec.chartTf, lower, skip: first });
      clock.now = st.now;
      const r = await runScript({ src: spec.src, series: built, symbolInfo: spec.symbolInfo, chartTf: spec.chartTf, inputs: spec.inputs, agg: spec.agg, alertMode: 'realtime', others: buildOthers(spec.others, st.now + 1, spec.chartTf) });
      tickLog.push({ bar: i, now: st.now, confirmed: st.now >= bar.closeTime, vals: liveValues(r.ctx.plots, signals, bar.openTime) });
      for (const e of r.ctx.alerts || []) if (e.bar_index === i - first) alerts.push({ ...e, bar_index: i, simNow: st.now, confirmed: st.now >= bar.closeTime });
    }
  }
  return { tickLog, alerts };
}

// STREAM engine: PineTS stream() polls a provider that replays ticks; var state is rolled back between ticks.
async function liveStream(spec, ctx) {
  patchStreamRollback();
  const { first, N, ticks, signals, clock, histN, a } = ctx; const tickLog = [], alerts = []; let error = null;
  const chart = spec.chart.slice(first);
  const off = first;
  const built = buildSeries({ chart, chartTf: spec.chartTf, lower: spec.lower, nativeHtf: [] });
  const lowerAll = spec.lower.map(l => ({ tf: normTf(l.tf), candles: l.candles }));
  const provider = new LiveProvider({ series: built.series, symbolInfo: spec.symbolInfo, agg: spec.agg, others: buildOthers(spec.others) },
    { chartTf: spec.chartTf, chart, histN: histN - off, ticks: ticks.slice(off), lowerAll, simClock: clock });
  const pine = new PineTS(provider, spec.symbolInfo.tickerid, normTf(spec.chartTf));
  pine.setAlertMode('realtime');
  await pine.ready();
  await new Promise((resolve) => {
    const st = pine.stream(new Indicator(spec.src, spec.inputs), { live: true, interval: 0 });
    let lastSeen = histN - off - 1;
    st.on('data', (c) => {
      // a page may hold several executions: the previous bar's final (close) update and the new bar's first tick
      const hi = c.idx, lo = Math.max(histN - off, Math.min(lastSeen, hi));
      for (let j = lo; j <= hi; j++) tickLog.push({ bar: j + off, now: clock.now, confirmed: clock.now >= chart[j].closeTime, vals: liveValues(c.plots, signals, chart[j].openTime) });
      lastSeen = hi;
    });
    st.on('alert', (e) => alerts.push({ ...e, bar_index: e.bar_index + off, simNow: clock.now }));
    st.on('error', (e) => { error = e; st.stop(); resolve(); });
    const iv = setInterval(() => { if (provider.exhausted) { clearInterval(iv); clearTimeout(to); st.stop(); resolve(); } }, 20);
    const to = setTimeout(() => { clearInterval(iv); error = error || new Error('live replay timed out'); st.stop(); resolve(); }, Number(a['live-timeout-ms'] || 30 * 60 * 1000));
  });
  if (error) throw error;
  return { tickLog, alerts };
}

async function testLive(spec, a, log) {
  const N = spec.chart.length, K = Math.min(Number(a['live-bars'] || 20), N - 2), nSynth = Number(a.ticks || 4), tol = Number(a.tol ?? 1e-9);
  const histN = N - K, engine = String(a['live-engine'] || 'fresh');
  const W = a['live-window'] ? Number(a['live-window']) : null;              // closed bars kept before the live section
  const first = W ? Math.max(0, histN - W) : 0;
  let subAll = null, subTf = null;
  if (a['ticks-from']) {
    const at = String(a['ticks-from']).lastIndexOf('@'); subTf = normTf(String(a['ticks-from']).slice(at + 1));
    subAll = loadCandles(String(a['ticks-from']).slice(0, at), subTf);
  }
  const ticks = spec.chart.map((b, i) => i < histN - 1 ? null : ticksFor(b, subAll ? subAll.filter(s => s.openTime >= b.openTime && s.openTime < b.closeTime) : null, nSynth));
  log(`live test (${engine} engine): bars [${first}, ${histN}) closed, then ${K} bars replayed as ticks (${subAll ? `${subTf} sub-bars from ${a['ticks-from']}` : `${nSynth} synthetic ticks per bar`}), simulated clock`);
  // historical run on the same window; values at the computing bar, like the live ticks (liveValues)
  const ref = await runOnce(spec, { skip: first, rawOffsets: true });
  const refPlots = Object.fromEntries(Object.entries(ref.plots).map(([k, v]) => [k, (i) => v[i - first]]));
  const signals = list(a.signals).length ? list(a.signals) : Object.keys(ref.plots);
  const realNow = Date.now; const clock = { now: spec.chart[histN - 1].closeTime };
  Date.now = () => clock.now;                                               // barstate.isconfirmed, isrealtime and request.* read Date.now()
  let out;
  try {
    const ctx = { first, N, histN, ticks, signals, clock, a };
    out = engine === 'stream' ? await liveStream(spec, ctx) : await liveFresh(spec, ctx);
  } catch (e) { Date.now = realNow; return { mode: 'live', engine, pass: false, error: String(e && e.stack || e) }; }
  finally { Date.now = realNow; }
  const { tickLog, alerts } = out;
  const finalByBar = new Map(), provByBar = new Map();
  for (const t of tickLog) { if (t.confirmed) finalByBar.set(t.bar, t.vals); else { const arr = provByBar.get(t.bar) || []; arr.push(t.vals); provByBar.set(t.bar, arr); } }
  const per = {};
  for (const s of signals) {
    let n = 0, bad = 0, missing = 0, churnTicks = 0, provTicks = 0, intraTicks = 0, firstMm = null;
    for (let i = histN; i < N; i++) {
      const fin = finalByBar.get(i);
      if (!fin) { missing++; continue; }
      n++;
      const h = refPlots[s] ? refPlots[s](i) : undefined;
      if (!same(h ?? null, fin[s], tol)) { bad++; if (!firstMm) firstMm = { bar: i, time: iso(spec.chart[i].openTime), historical: h ?? null, live_confirmed: fin[s] }; }
      // churn: provisional value differs from this bar's final value (also counts values that only change at the close)
      // intrabar: provisional value already differs from the PREVIOUS bar's confirmed value, i.e. the plot moved before
      // the bar closed. 0 intrabar ticks = the plot behaves as a confirmed-only value on these bars.
      // a confirmed live na on the previous bar is a value (na), not a reason to fall back to history (R10)
      const prevFin = finalByBar.has(i - 1) ? finalByBar.get(i - 1)[s] : (refPlots[s] ? refPlots[s](i - 1) : undefined);
      for (const pv of provByBar.get(i) || []) {
        provTicks++;
        if (!same(pv[s], fin[s], tol)) churnTicks++;
        if (!same(prevFin ?? null, pv[s], tol)) intraTicks++;
      }
    }
    per[s] = { live_bars: n, bars_without_confirmed_update: missing, confirmed_mismatches: bad, first_mismatch: firstMm, provisional_ticks: provTicks,
      provisional_ticks_differing_from_final: churnTicks, provisional_ticks_moved_intrabar: intraTicks };
  }
  const perBar = {};
  for (const e of alerts) { const k = `${e.bar_index}|${e.type}|${e.title || e.id}`; perBar[k] = (perBar[k] || 0) + 1; }
  const dup = Object.entries(perBar).filter(([, v]) => v > 1);
  const unconfirmedAlerts = alerts.filter(e => e.confirmed === false).length;
  const pass = Object.values(per).every(v => v.confirmed_mismatches === 0 && v.bars_without_confirmed_update === 0);
  // In the fresh engine every tick is an independent run, so an alert whose condition holds on several ticks of a bar is
  // recorded once per tick; TradingView's freq_once_per_bar would fire only the first. The duplicate count is therefore
  // an upper bound on duplicates (ticks on which the condition held), not a count of alerts TradingView would send.
  log(`  live: ${tickLog.length} executions recorded, ${alerts.length} alert events (${unconfirmedAlerts} on unconfirmed ticks), ${dup.length} (bar, alert) keys true on more than one tick${engine === 'fresh' ? ' (upper bound: freq_once_per_bar dedup is not emulated)' : ''}`);
  for (const [s, v] of Object.entries(per)) log(`  ${s}: confirmed mismatches ${v.confirmed_mismatches}/${v.live_bars}${v.first_mismatch ? ' first ' + JSON.stringify(v.first_mismatch) : ''} | provisional churn ${v.provisional_ticks_differing_from_final}/${v.provisional_ticks} ticks, moved intrabar ${v.provisional_ticks_moved_intrabar}/${v.provisional_ticks} | bars without confirmed update ${v.bars_without_confirmed_update}`);
  return { mode: 'live', engine, window_first_bar: first, hist_bars: histN, live_bars: K, tick_source: subAll ? `${a['ticks-from']}` : `synthetic x${nSynth}`, signals: per,
    alerts: { events: alerts.length, on_unconfirmed_ticks: unconfirmedAlerts, keys_fired_more_than_once: dup.slice(0, 20), sample: alerts.slice(0, 5) }, pass,
    caveat: engine === 'stream'
      ? 'EXPERIMENTAL: PineTS stream() with a simulated clock and a harness patch for a PineTS secondary-context rollback defect; residual HTF differences at session boundaries are known. Not TradingView realtime or Bar Replay.'
      : 'Each tick is a fresh PineTS run with the last bar unconfirmed (simulated clock). Tests confirmed-bar gating, provisional churn and final-value parity; does not exercise var rollback. Not TradingView realtime or Bar Replay.' };
}

// Built-in controls (--self-test): known-good and known-bad constructs. The harness must flag every bad one and pass
// every good one on the given data before its PASS verdicts on a real script mean anything.
const CONTROL_SRC = `//@version=6
indicator("repaint_test controls", overlay=true)
safeHTF = request.security(syminfo.tickerid, "D", high[1], lookahead = barmerge.lookahead_on)
leakHTF = request.security(syminfo.tickerid, "D", high, lookahead = barmerge.lookahead_on)
offHTF  = request.security(syminfo.tickerid, "D", high)
ph = ta.pivothigh(5, 5)
var float lastPH = na
if not na(ph)
    lastPH := ph
winDep = bar_index >= last_bar_index - 300 ? ta.sma(close, 10) : na
var float cumUp = 0.0
cumUp += close > open ? 1 : 0
plot(ta.highest(high, 11), "backHi", offset = -5)
plot(safeHTF, "safeHTF")
plot(leakHTF, "leakHTF")
plot(offHTF, "offHTF")
plot(lastPH, "lastPH")
plot(winDep, "winDep")
plot(cumUp, "cumUp")
`;
async function selfTest(spec, a, log) {
  spec.src = CONTROL_SRC; spec.meta.script = '(built-in controls)'; spec.meta.script_sha256 = null;
  const pre = await testPrefix(spec, { ...a, signals: undefined, alerts: false }, log);
  const st = await testStart(spec, { ...a, signals: undefined }, log);
  // --with-live: also run the live approximation on the controls (slower: one fresh run per tick)
  const lv = a['with-live'] ? await testLive(spec, { ...a, signals: undefined, 'live-bars': a['live-bars'] || 24, ticks: a.ticks || 3, 'live-window': a['live-window'] || 600 }, log) : null;
  // a missing or errored control plot yields NaN, so both its "passes" and its "flags" assertion fail (R10: a missing
  // plot used to count as 0 mismatches / 100% agreement, i.e. a silent pass)
  const bad = (v) => !v || v.error;
  const pm = (sig) => pre.runs.some(r => bad(r.signals[sig])) ? NaN : pre.runs.reduce((s, r) => s + r.signals[sig].mismatches, 0);
  const sm = (sig) => !st.runs.length || st.runs.some(r => bad(r.signals[sig])) ? NaN : Math.min(...st.runs.map(r => r.signals[sig].agree_pct));
  const lm = (sig) => lv?.signals?.[sig]?.confirmed_mismatches;
  const checks = [
    ['prefix passes [1]+lookahead_on', pm('safeHTF') === 0],
    ['prefix passes a late-confirmed pivot', pm('lastPH') === 0],
    ['prefix flags lookahead_on without offset', pm('leakHTF') > 0],
    ['prefix flags lookahead_off (realtime repaint)', pm('offHTF') > 0],
    ['prefix flags a last_bar_index window', pm('winDep') > 0],
    // a centred 11-bar high shown with offset = -5: the back-dated pivot / zigzag pattern (spec APEX-inf §26)
    ['prefix flags a value back-dated with offset = -5', spec.displayOffset === false || pm('backHi') > 0],
    ['start passes [1]+lookahead_on', sm('safeHTF') === 100],
    ['start flags cumulative state', sm('cumUp') < 100],
  ];
  if (lv) checks.push(
    ['live passes [1]+lookahead_on', lm('safeHTF') === 0],
    ['live passes a late-confirmed pivot', lm('lastPH') === 0],
    ['live flags lookahead_off (realtime value differs from history)', lm('offHTF') > 0],
    ['live flags lookahead_on without offset', lm('leakHTF') > 0]);
  for (const [name, ok] of checks) log(`  control: ${ok ? 'OK  ' : 'FAIL'} ${name}`);
  return { mode: 'self-test', checks: checks.map(([name, ok]) => ({ name, ok })), prefix: pre, start: st, ...(lv ? { live: lv } : {}), pass: checks.every(([, ok]) => ok) };
}

async function main() {
  const a = parseArgs(process.argv.slice(2));
  if (a['self-test'] && !a.script) a.script = new URL(import.meta.url).pathname;   // placeholder; replaced by CONTROL_SRC
  if (a.help || !a.script) {
    const hdr = fs.readFileSync(new URL(import.meta.url), 'utf8').split('\n').slice(1);
    console.log(hdr.slice(0, hdr.findIndex(l => !l.startsWith('//'))).map(l => l.replace(/^\/\/ ?/, '')).join('\n'));
    process.exit(a.help ? 0 : 2);
  }
  const quiet = !!a.quiet; const log = (m) => { if (!quiet) console.log(m); };
  const spec = loadRunSpec(a);
  spec.displayOffset = !a['raw-offsets'];
  spec.meta.display_offsets = spec.displayOffset;
  const modes = a['self-test'] ? ['self-test'] : a.mode === 'all' ? ['prefix', 'start', 'live'] : [String(a.mode || 'prefix')];
  const report = { meta: { ...spec.meta, bars: spec.chart.length, modes, pinets: pinetsVersion(), started: new Date().toISOString() }, results: [] };
  for (const m of modes) {
    if (m === 'self-test') report.results.push(await selfTest(spec, a, log));
    else if (m === 'prefix') report.results.push(await testPrefix(spec, a, log));
    else if (m === 'start') report.results.push(await testStart(spec, a, log));
    else if (m === 'live') report.results.push(await testLive(spec, a, log));
    else throw new Error(`unknown --mode ${m}`);
  }
  report.pass = report.results.every(r => r.pass);
  // R10 third pass: a live-mode exception is caught and returned as { pass: false, error }; it is a harness error
  // (exit 2, as the header says), not a detected difference (exit 1). Before, it exited 1 and read as FAIL.
  const harnessError = report.results.some(r => r.error || r.live?.error);
  report.meta.finished = new Date().toISOString();
  if (a.out) { fs.mkdirSync(path.dirname(path.resolve(a.out)), { recursive: true }); fs.writeFileSync(a.out, JSON.stringify(report, null, 1)); log(`wrote ${a.out}`); }
  console.log(`RESULT: ${harnessError ? 'HARNESS ERROR' : report.pass ? 'PASS' : 'FAIL'} (${report.results.map(r => `${r.mode} ${r.error || r.live?.error ? 'error' : r.pass ? 'pass' : 'fail'}`).join(', ')}) | PineTS ${pinetsVersion()} | offline approximation, not TradingView`);
  process.exit(harnessError ? 2 : report.pass ? 0 : 1);
}

if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  main().catch(e => { console.error(e && e.stack ? e.stack : e); process.exit(2); });
}
