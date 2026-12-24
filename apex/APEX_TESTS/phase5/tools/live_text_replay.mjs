#!/usr/bin/env node
// live_text_replay.mjs: the S17b live-bar text rule (BUILD_PLAN S17 acceptance "the live-tick replay showing no text
// change without 'live · provisional'"; ARCH §15 rule 8; briefs/S17.md item 23). Not TradingView realtime.
//
//   node apex/APEX_TESTS/phase5/tools/live_text_replay.mjs --script apex/APEX_ULTIMATE.pine --data FILE --tf 5
//        --symbol ES [any run_pinets.mjs data option] [--inputs JSON] [--live-bars 8] [--ticks 4] [--live-window 1200]
//        [--out REPORT.json]
//
// The last K bars of the window are replayed as intrabar ticks with repaint_test.mjs's FRESH engine: every tick is a
// complete PineTS run on the closed bars plus the partial bar, with a simulated clock inside the bar (so
// barstate.isconfirmed is false until the bar's close update), the synthetic colour-rule path (bull O → L → H → C,
// bear O → H → L → C) and the closed bars [W − K … N) before them. After each tick the alive drawings are read
// (run_pinets.mjs summarizeDrawings): every label's text and tooltip, every table cell's text and tooltip.
// Rule (ARCH §15 rule 8: every text is built from the last confirmed bar's state): while a bar is live, a text may
// change only when either version carries "live · provisional". That covers every pair of consecutive live updates
// of a bar AND the step from the previous bar's close update to this bar's first live tick (the live bar must show
// exactly the confirmed state it follows). The close update itself (barstate.isconfirmed; the bar's own confirmed
// state replaces the previous one) is the one place rule 8 changes the state: its changes are listed separately as
// "confirm_changes" and are not forbidden. Each change is listed with the object, the bar and both texts. Exit 0
// PASS, 1 FAIL, 2 harness error. (S17b, 2026-12-20: the first version also forbade the close-update changes, which
// rule 8 itself requires; STEP_LOG "S17b".)
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const VP = path.resolve(HERE, '..', '..', '..', 'validation', 'pine');
const RP = await import(pathToFileURL(path.join(VP, 'run_pinets.mjs')).href);
const { parseArgs, loadRunSpec, buildSeries, buildOthers, runScript, summarizeDrawings } = RP;

const MARK = 'live · provisional';

function ticksFor(bar, n) {
  const bull = bar.close >= bar.open;
  const p = bull ? [bar.open, bar.low, bar.high, bar.close] : [bar.open, bar.high, bar.low, bar.close];
  const pts = [];
  for (let k = 1; k <= n; k++) { const f = k / n * 3; const s = Math.min(2, Math.floor(f)); const w = f - s; pts.push(p[s] + (p[s + 1] - p[s]) * w); }
  const dur = bar.closeTime - bar.openTime; let h = bar.open, l = bar.open;
  return pts.map((px, k) => { h = Math.max(h, px); l = Math.min(l, px); const last = k === pts.length - 1;
    return { open: bar.open, high: last ? bar.high : h, low: last ? bar.low : l, close: last ? bar.close : px,
      volume: Number.isFinite(bar.volume) ? bar.volume * (k + 1) / pts.length : NaN, at: bar.openTime + dur * (k + 1) / (pts.length + 1) }; });
}

function texts(ctx) {
  // { "label#i": text, "label#i tip": tooltip, "table#t r,c": text, ... } of the alive drawings, in creation order
  const d = JSON.parse(JSON.stringify(summarizeDrawings(ctx, { full: true })));
  const out = {};
  (d.labels || []).forEach((o, i) => { out[`label#${i}`] = o.text ?? ''; out[`label#${i} tip`] = o.tooltip ?? ''; });
  (d.tables || []).forEach((t, ti) => (t.cells || []).forEach((row, r) => (row || []).forEach((c, k) => {
    if (c) { out[`table#${ti} ${r},${k}`] = c.text ?? ''; out[`table#${ti} ${r},${k} tip`] = c.tooltip ?? ''; }
  })));
  return out;
}

async function main() {
  const a = parseArgs(process.argv.slice(2));
  const spec = loadRunSpec(a);
  const N = spec.chart.length, K = Math.min(Number(a['live-bars'] || 8), N - 2), nT = Number(a.ticks || 4);
  const W = Number(a['live-window'] || 1200), histN = N - K, first = Math.max(0, histN - W);
  const realNow = Date.now; const clock = { now: spec.chart[histN - 1].closeTime };
  Date.now = () => clock.now;
  const log = [], changes = [], confirmChanges = [];
  let runs = 0;
  let prev = null;                      // carried across bars: the previous bar's close update vs this bar's first tick
  try {
    {                                   // the confirmed state before the first live bar seeds prev
      const st0 = spec.chart[histN - 1].closeTime;
      const lower0 = spec.lower.map(l => ({ tf: l.tf, candles: l.candles.filter(c => c.closeTime <= st0 + 1) }));
      const built0 = buildSeries({ chart: spec.chart.slice(0, histN), chartTf: spec.chartTf, lower: lower0, skip: first });
      clock.now = st0;
      const r0 = await runScript({ src: spec.src, series: built0, symbolInfo: spec.symbolInfo, chartTf: spec.chartTf, inputs: spec.inputs, agg: spec.agg, alertMode: 'realtime', others: buildOthers(spec.others, st0 + 1, spec.chartTf) });
      runs++;
      prev = texts(r0.ctx);
    }
    for (let i = histN; i < N; i++) {
      const bar = spec.chart[i];
      const states = ticksFor(bar, nT).map(t => ({ t, now: Math.min(t.at, bar.closeTime - 1) }));
      states.push({ t: { open: bar.open, high: bar.high, low: bar.low, close: bar.close, volume: bar.volume }, now: bar.closeTime });
      for (const [k, st] of states.entries()) {
        const partial = { openTime: bar.openTime, closeTime: bar.closeTime, open: st.t.open, high: st.t.high, low: st.t.low, close: st.t.close, volume: st.t.volume };
        const rows = [...spec.chart.slice(0, i), partial];
        const lower = spec.lower.map(l => ({ tf: l.tf, candles: l.candles.filter(c => c.closeTime <= st.now + 1) }));
        const built = buildSeries({ chart: rows, chartTf: spec.chartTf, lower, skip: first });
        clock.now = st.now;
        const r = await runScript({ src: spec.src, series: built, symbolInfo: spec.symbolInfo, chartTf: spec.chartTf, inputs: spec.inputs, agg: spec.agg, alertMode: 'realtime', others: buildOthers(spec.others, st.now + 1, spec.chartTf) });
        runs++;
        const tx = texts(r.ctx);
        const confirmed = st.now >= bar.closeTime;
        if (prev) {
          for (const key of new Set([...Object.keys(prev), ...Object.keys(tx)])) {
            const x = prev[key] ?? null, y = tx[key] ?? null;
            if (x === y) continue;
            const ok = (x && x.includes(MARK)) || (y && y.includes(MARK));
            const row = { bar: i - first, tick: k, confirmed, object: key, before: x, after: y, allowed: !!ok };
            if (confirmed) confirmChanges.push(row); else changes.push(row);
          }
        }
        log.push({ bar: i - first, tick: k, confirmed, n_texts: Object.keys(tx).length, provisional: Object.values(tx).some(v => v.includes(MARK)) });
        prev = tx;
      }
    }
  } catch (e) {
    Date.now = realNow;
    console.error(String(e && e.stack || e));
    process.exit(2);
  }
  Date.now = realNow;
  const bad = changes.filter(c => !c.allowed);
  const rep = { script: spec.meta.script, data: spec.meta.data, inputs: spec.inputs, window_first_bar: first, closed_bars: histN - first,
    live_bars: K, ticks_per_bar: nT, runs, text_changes: changes.length, allowed_changes: changes.length - bad.length,
    forbidden_changes: bad.length, forbidden: bad.slice(0, 20), allowed_sample: changes.filter(c => c.allowed).slice(0, 5),
    confirm_changes: confirmChanges.length, confirm_sample: confirmChanges.slice(0, 4), per_tick: log,
    pass: bad.length === 0,
    caveat: 'Each tick is a fresh PineTS run with the last bar unconfirmed (simulated clock); not TradingView realtime or Bar Replay.' };
  if (a.out) fs.writeFileSync(a.out, JSON.stringify(rep, null, 1));
  console.log(`live text replay: ${K} bars x ${nT + 1} updates (${runs} runs, window ${histN - first} closed bars): ` +
    `${changes.length} text changes on live updates, ${changes.length - bad.length} carry "${MARK}", ${bad.length} do not; ` +
    `${confirmChanges.length} at close updates (rule 8's new confirmed state) -> ${rep.pass ? 'PASS' : 'FAIL'}`);
  for (const c of bad.slice(0, 10)) console.log('  ', JSON.stringify(c).slice(0, 400));
  process.exit(rep.pass ? 0 : 1);
}
main();
