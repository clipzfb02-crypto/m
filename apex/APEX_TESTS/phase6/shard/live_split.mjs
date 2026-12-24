#!/usr/bin/env node
// live_split.mjs: repaint_test.mjs --mode live, one live bar at a time (DEV-84).
//
//   node live_split.mjs part K --store DIR --part-out FILE -- <repaint_test.mjs arguments>    the ticks of live bar K (from 0)
//   node live_split.mjs join --parts FILE... -- <the same arguments>                          the tool's own report from the parts
//
// In the tool's fresh engine each tick is a complete PineTS run of its own, so ticks can be made in any order and process.
// This file loads the tool's own source and changes four places of it in memory (never on disk): the reference run is left
// out in `part`; a tick's run is made (part) or read (join) through a store; `part` stops before the tool's evaluation. The
// tool's evaluation code runs unchanged in `join`, over the reference run and every tick. A changed anchor stops with rc 2.
// A finished tick is stored at once, so a restart loses one tick and not the task.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { registerHooks } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const TOOL = path.resolve(HERE, '../../../validation/pine/repaint_test.mjs');
const die = (m) => { console.error(`live_split: ${m}`); process.exit(2); };
const argv = process.argv.slice(2), cut = argv.indexOf('--');
if (cut < 0) die('no -- before the arguments of repaint_test.mjs');
const own = argv.slice(0, cut), rest = argv.slice(cut + 1), mode = own[0];
if (!['part', 'join'].includes(mode)) die('part or join');
const val = (k) => { const i = own.indexOf(k); return i < 0 ? null : own[i + 1]; };
if (rest[rest.indexOf('--mode') + 1] !== 'live' || rest.includes('--live-engine') || rest.includes('--signals')) die('only --mode live with the fresh engine and all signals can be split');

const sha = (f) => crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex');
// what a tick depends on: every argument (files by content) but the report path, the two tools and PineTS
const ident = () => {
  const o = [];
  for (let i = 0; i < rest.length; i++) {
    if (rest[i] === '--out') { i++; continue; }
    const f = rest[i].split('@')[0];
    o.push(fs.existsSync(f) && fs.statSync(f).isFile() ? `${sha(f)}${rest[i].slice(f.length)}` : rest[i]);
  }
  for (const f of [TOOL, path.join(path.dirname(TOOL), 'run_pinets.mjs'), fileURLToPath(import.meta.url)]) o.push(sha(f));
  o.push(JSON.parse(fs.readFileSync(path.join(path.dirname(TOOL), 'node_modules/pinets/package.json'), 'utf8')).version, process.version);
  return crypto.createHash('sha256').update(JSON.stringify(o)).digest('hex');
};
const id = ident();
const S = globalThis.__live = { mode, ran: 0, read: 0 };
if (mode === 'part') {
  const k = Number(own[1]), store = val('--store'), out = val('--part-out');
  if (!Number.isInteger(k) || k < 0 || !store || !out) die('part K --store DIR --part-out FILE');
  fs.mkdirSync(store, { recursive: true });
  const file = (n) => path.join(store, `tick_${n}.json`);
  S.tick = async (bar, n, histN, N, run) => {
    if (bar !== histN + k) return null;
    let d = null;
    try { d = JSON.parse(fs.readFileSync(file(n), 'utf8')); } catch { d = null; }
    if (!d || d.id !== id || d.bar !== bar) {
      const r = await run(); S.ran++;
      d = { id, bar, n, ...r };
      fs.writeFileSync(file(n) + '.tmp', JSON.stringify(d)); fs.renameSync(file(n) + '.tmp', file(n));
    }
    (S.rows ||= []).push({ bar, n, log: d.log, alerts: d.alerts });
    return null;
  };
  S.finish = (histN, N, counts) => {
    const bar = histN + k, want = bar < N ? counts[bar] : 0, rows = S.rows || [];
    if (rows.length !== want) die(`bar ${bar}: ${rows.length} of ${want} ticks`);
    fs.mkdirSync(path.dirname(out), { recursive: true });
    fs.writeFileSync(out + '.tmp', JSON.stringify({ schema: 'live-part/1', id, k, bar: bar < N ? bar : null, hist_bars: histN, bars: N, ticks: rows }));
    fs.renameSync(out + '.tmp', out);
    console.log(`PART ${k}: live bar ${bar < N ? bar : 'none'}, ${rows.length} ticks (${S.ran} run now)`);
    process.exit(0);
  };
} else {
  const files = own.slice(own.indexOf('--parts') + 1), at = new Map(), ks = new Set(), metas = [];
  for (const f of files) {
    let d; try { d = JSON.parse(fs.readFileSync(f, 'utf8')); } catch (e) { die(`part ${f}: ${e.message}`); }
    if (d.schema !== 'live-part/1' || d.id !== id) die(`part ${path.basename(f)} belongs to other inputs or tools`);
    if (ks.has(d.k)) die(`part ${d.k} twice`);
    ks.add(d.k); metas.push(d);
    for (const t of d.ticks) at.set(`${t.bar}|${t.n}`, t);
  }
  S.begin = (histN, N, counts) => {
    for (const d of metas) if (d.hist_bars !== histN || d.bars !== N) die(`part ${d.k} is of another replay`);
    let want = 0;
    for (let i = histN; i < N; i++) for (let n = 0; n < counts[i]; n++) { want++; if (!at.has(`${i}|${n}`)) die(`tick ${n} of live bar ${i} is in no part`); }
    if (want !== at.size) die(`${at.size} ticks in the parts, ${want} in the replay`);
  };
  S.tick = async (bar, n) => { S.read++; const t = at.get(`${bar}|${n}`); return { log: t.log, alerts: t.alerts }; };
}

const swap = (s, a, b) => { if (s.split(a).length !== 2) die(`repaint_test.mjs has changed: anchor not found once: ${a.slice(0, 60)}`); return s.replace(a, () => b); };
registerHooks({
  load(url, context, next) {
    const r = next(url, context);
    if (url !== pathToFileURL(TOOL).href) return r;
    let s = r.source.toString();
    // 1. the reference run: not needed by a part
    s = swap(s, 'const ref = await runOnce(spec, { skip: first, rawOffsets: true });\n  const refPlots',
      "const ref = __live.mode === 'part' ? { plots: {} } : await runOnce(spec, { skip: first, rawOffsets: true });\n  const refPlots");
    // 2. before the replay: is every tick there?   3. a tick through the store   4. a part ends here
    s = swap(s, 'const { first, N, ticks, signals, clock } = ctx; const tickLog = [], alerts = [];\n',
      'const { first, N, ticks, signals, clock } = ctx; const tickLog = [], alerts = [];\n'
      + '  const __counts = ticks.map((t) => (t ? t.length + 1 : 0)); if (__live.begin) __live.begin(ctx.histN, N, __counts);\n');
    s = swap(s, '    for (const st of states) {\n', '    for (const [__n, st] of states.entries()) {\n      const __d = await __live.tick(i, __n, ctx.histN, N, async () => {\n');
    s = swap(s, 'tickLog.push({ bar: i, now: st.now, confirmed: st.now >= bar.closeTime, vals: liveValues(r.ctx.plots, signals, bar.openTime) });\n      for (const e of r.ctx.alerts || []) if (e.bar_index === i - first) alerts.push({ ...e, bar_index: i, simNow: st.now, confirmed: st.now >= bar.closeTime });\n    }\n  }\n  return { tickLog, alerts };',
      'return { log: { bar: i, now: st.now, confirmed: st.now >= bar.closeTime, vals: liveValues(r.ctx.plots, Object.keys(r.ctx.plots), bar.openTime) },\n'
      + '        alerts: (r.ctx.alerts || []).filter((e) => e.bar_index === i - first).map((e) => ({ ...e, bar_index: i, simNow: st.now, confirmed: st.now >= bar.closeTime })) };\n'
      + '      });\n      if (!__d) continue;\n'
      + '      tickLog.push({ ...__d.log, vals: Object.fromEntries(signals.map((s) => [s, __d.log.vals[s] ?? null])) }); alerts.push(...__d.alerts);\n    }\n  }\n'
      + '  if (__live.finish) __live.finish(ctx.histN, N, __counts);\n  return { tickLog, alerts };');
    return { ...r, source: s };
  },
});
process.argv = [process.argv[0], TOOL, ...rest];
await import(pathToFileURL(TOOL).href);
