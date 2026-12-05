#!/usr/bin/env node
// run_stress.mjs: run a Pine v6 script in PineTS over the E13 stress suite and save the raw per-scenario results
// (plots, alert events, final drawings, warnings, errors) for check_stress.py. No pass/fail logic lives here: the
// pre-registered checks are implemented once, in Python (check_stress.py), so the PineTS results and the Python
// reference outputs are judged by the same code.
//
// Usage:
//   node run_stress.mjs --script FILE.pine --contract contracts/X.json --tag NAME
//        [--manifest out/manifest.json] [--only S01,S47] [--skip S45,S46] [--jobs 2]
//        [--no-repaint] [--no-realtime] [--results out/results] [--timeout-s 3600]
//
// Per scenario it performs:
//   full      one historical run on all bars (alert mode 'all', so alerts fire on every historical bar);
//   prefix    (C6) a second run on the first N - repaint_cut bars, when the manifest gives a repaint_cut;
//   realtime  (C7) for scenarios with a ticks file: one fresh run per tick on [confirmed bars] + [partial bar],
//             with Date.now() pinned inside the partial bar so PineTS reports it unconfirmed
//             (PineTS: barstate.isconfirmed = closeTime <= Date.now()). A fresh run per tick is what TradingView's
//             rollback model computes for a script without varip (state = committed state of the previous bar,
//             then one execution on the partial bar). It cannot detect varip or PineTS-rollback defects.
//
// PineTS is an emulator (native v6 support is "experimental" in its README). A clean run proves the script runs in
// PineTS; it does not prove TradingView compiles it or behaves identically.

import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { createRequire } from 'node:module';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const HARNESS = path.resolve(HERE, '../pine/run_pinets.mjs');
const H = await import(pathToFileURL(HARNESS).href);
const req = createRequire(HARNESS);
const PINETS_ES = path.join(path.dirname(req.resolve('pinets')), 'pinets.min.es.js');
const { PineTS, Indicator } = await import(pathToFileURL(PINETS_ES).href);

const REAL_NOW = Date.now.bind(Date);

function parseArgs(argv) { return H.parseArgs(argv); }
const list = (v) => (v === undefined || v === true ? [] : [].concat(v).flatMap(s => String(s).split(',')).map(s => s.trim()).filter(Boolean));

function enc(v) {
  if (v === undefined || v === null) return null;
  if (typeof v === 'number') {
    if (Number.isNaN(v)) return null;          // Pine na
    if (v === Infinity) return 'Inf';
    if (v === -Infinity) return '-Inf';
    return v;
  }
  if (typeof v === 'boolean') return v ? 1 : 0;
  return typeof v === 'object' ? null : v;
}

function extract(ctx, { drawings = true } = {}) {
  const times = Array.from(ctx.marketData, r => r.openTime);
  const idx = new Map(times.map((t, i) => [t, i]));
  const plots = {}, offsets = {};
  for (const [title, p] of Object.entries(ctx.plots || {})) {
    if (title.startsWith('__')) continue;
    const arr = new Array(times.length).fill(null);
    for (const d of (p.data || [])) {
      const i = idx.get(d.time);
      if (i !== undefined) arr[i] = enc(d.value);
      // PineTS keeps a plot's `offset=` as a display option only (the value stays on the bar that computed it);
      // TradingView displays it at bar + offset. Recorded so check_stress.py can flag back-dated signal plots.
      const off = Number(d.options?.offset) || 0;
      if (off) offsets[title] = off;
    }
    plots[title] = arr;
  }
  const alerts = (ctx.alerts || []).map(a => ({ type: a.type, id: a.id, title: a.title ?? null, message: a.message ?? '', freq: a.freq ?? null, bar: a.bar_index, time: a.time }));
  let dr = null;
  if (drawings) {
    dr = {};
    const pick = {
      __lines__: o => ({ id: o.id, x1: o.x1, y1: enc(o.y1), x2: o.x2, y2: enc(o.y2), xloc: o.xloc }),
      __boxes__: o => ({ id: o.id, left: o.left, top: enc(o.top), right: o.right, bottom: enc(o.bottom), xloc: o.xloc }),
      __labels__: o => ({ id: o.id, x: o.x, y: enc(o.y), yloc: o.yloc, xloc: o.xloc, text: String(o.text ?? '').slice(0, 80) }),
      __polylines__: o => ({ id: o.id, points: (o.points || []).map(p => ({ index: p.index, time: p.time, price: enc(p.price) })) }),
    };
    for (const [key, f] of Object.entries(pick)) {
      const p = ctx.plots?.[key];
      const last = p?.data?.length ? p.data[p.data.length - 1].value : [];
      dr[key.replace(/_/g, '')] = (Array.isArray(last) ? last : []).filter(o => o && !o._deleted).map(f);
    }
    const tp = ctx.plots?.__tables__;
    const tl = tp?.data?.length ? tp.data[tp.data.length - 1].value : [];
    dr.tables = (Array.isArray(tl) ? tl : []).filter(o => o && !o._deleted).length;
  }
  return { times, plots, offsets, alerts, drawings: dr, warnings: H.summarizeWarnings(ctx) };
}

function symbolInfoOf(sc) {
  const base = H.SYMBOL_PRESETS[String(sc.symbol).toUpperCase()];
  if (!base) throw new Error(`unknown symbol preset ${sc.symbol}`);
  return { ...base, ...(sc.symbol_info || {}) };
}

async function runOnce({ src, inputs, chart, chartTf, lower, symbolInfo, fakeNow }) {
  const cut = chart.length ? chart[chart.length - 1].closeTime : -Infinity;
  const series = { [H.normTf(chartTf)]: chart };
  for (const l of lower) series[H.normTf(l.tf)] = l.candles.filter(r => r.openTime < cut);
  const provider = new H.LocalProvider({ series, symbolInfo });
  const pine = new PineTS(provider, symbolInfo.tickerid, H.normTf(chartTf));
  pine.setAlertMode('all');
  const t0 = REAL_NOW();
  if (fakeNow !== undefined) Date.now = () => fakeNow;
  try {
    const ctx = await pine.run(new Indicator(src, inputs));
    return { ctx, provider, ms: REAL_NOW() - t0 };
  } finally {
    Date.now = REAL_NOW;
  }
}

function errInfo(e) { return { message: String(e && e.message ? e.message : e).slice(0, 4000), stack: String(e && e.stack ? e.stack : '').split('\n').slice(0, 12).join('\n') }; }

async function runScenario(sc, opts) {
  const outDir = opts.resultsDir;
  const dataDir = path.dirname(opts.manifest);
  const chartTf = sc.tf;
  const chart = H.loadCandles(path.join(dataDir, sc.files.json), chartTf);
  const lower = (sc.lower || []).map(l => ({ tf: l.tf, candles: H.loadCandles(path.join(dataDir, l.json), l.tf) }));
  const symbolInfo = symbolInfoOf(sc);
  const res = {
    id: sc.id, tag: opts.tag, script: opts.script, script_sha256: H.sha256Text(opts.src), contract: opts.contractPath,
    data_sha256: H.sha256File(path.join(dataDir, sc.files.json)), pinets: H.pinetsVersion(), node: process.version,
    chart_tf: chartTf, symbol: symbolInfo.tickerid, mintick: symbolInfo.mintick, n_bars: chart.length, started_utc: new Date(REAL_NOW()).toISOString(),
  };
  // ---- full run
  try {
    const { ctx, provider, ms } = await runOnce({ src: opts.src, inputs: opts.inputs, chart, chartTf, lower, symbolInfo });
    res.full = { ok: true, ms, ...extract(ctx), provider_requests: provider.requests.reduce((m, r) => (m[`${r.ticker} ${r.tf}${r.native ? '' : '(agg)'}`] = r.n, m), {}),
      missing_tfs: [...(provider.missing || [])], unknown_tickers: [...provider.unknownTickers] };
  } catch (e) {
    res.full = { ok: false, error: errInfo(e) };
  }
  // ---- prefix run (C6)
  if (!opts.noRepaint && sc.repaint_cut && res.full.ok && chart.length > sc.repaint_cut + 1) {
    const nb = chart.length - sc.repaint_cut;
    try {
      const { ctx, ms } = await runOnce({ src: opts.src, inputs: opts.inputs, chart: chart.slice(0, nb), chartTf, lower, symbolInfo });
      const x = extract(ctx, { drawings: false });
      res.prefix = { ok: true, ms, bars: nb, times: x.times, plots: x.plots, alerts: x.alerts };
    } catch (e) {
      res.prefix = { ok: false, bars: nb, error: errInfo(e) };
    }
  }
  // ---- real-time replay (C7)
  if (!opts.noRealtime && sc.ticks) {
    const ticks = JSON.parse(fs.readFileSync(path.join(dataDir, sc.ticks.json), 'utf8'));
    const recs = [];
    const keep = (x, i) => ({ plots: Object.fromEntries(Object.entries(x.plots).map(([k, v]) => [k, v[i] ?? null])),
      alerts: x.alerts.filter(a => a.bar === i) });
    const runTick = async (bars, fakeNow, label) => {
      try {
        const { ctx, ms } = await runOnce({ src: opts.src, inputs: opts.inputs, chart: bars, chartTf, lower, symbolInfo, fakeNow });
        const x = extract(ctx, { drawings: false });
        const n = bars.length;
        return { ok: true, ms, n, last: keep(x, n - 1), prev: n > 1 ? keep(x, n - 2) : null, confirmed_last: x.plots['_p confirmed']?.[n - 1] ?? null };
      } catch (e) {
        return { ok: false, error: errInfo(e), label };
      }
    };
    for (const t of ticks) {
      const base = chart.slice(0, t.bar);
      const partial = { open: t.open, high: t.high, low: t.low, close: t.close, volume: t.volume == null ? NaN : t.volume, openTime: t.openTime, closeTime: t.closeTime };
      const r = await runTick([...base, partial], t.openTime + 1000, `bar ${t.bar} seq ${t.seq}`);
      recs.push({ bar: t.bar, seq: t.seq, final: t.final, close: t.close, high: t.high, low: t.low, ...r });
      if (!opts.quiet) process.stdout.write('.');
    }
    // the last replayed bar, confirmed (no next bar exists to confirm it)
    const lastBar = Math.max(...ticks.map(t => t.bar));
    const post = await runTick(chart.slice(0, lastBar + 1), chart[lastBar].closeTime + 1000, `post ${lastBar}`);
    res.realtime = { ticks: recs, post: { bar: lastBar, ...post } };
    if (!opts.quiet) process.stdout.write('\n');
  }
  res.finished_utc = new Date(REAL_NOW()).toISOString();
  fs.mkdirSync(outDir, { recursive: true });
  fs.writeFileSync(path.join(outDir, `${sc.id}.json`), JSON.stringify(res));
  return res;
}

function summaryLine(r) {
  const f = r.full || {};
  if (!f.ok) return `${r.id}: FULL RUN FAILED: ${f.error?.message?.split('\n')[0]}`;
  const nn = Object.entries(f.plots).map(([k, v]) => `${k}:${v.filter(x => x !== null).length}`).join(' ');
  const pre = r.prefix ? (r.prefix.ok ? ` prefix ${r.prefix.ms}ms` : ' prefix FAILED') : '';
  const rt = r.realtime ? ` realtime ${r.realtime.ticks.filter(t => t.ok).length}/${r.realtime.ticks.length} ticks ok` : '';
  return `${r.id}: ok ${f.ms}ms bars=${f.times.length} alerts=${f.alerts.length} warn=${f.warnings.reduce((s, w) => s + w.count, 0)} drawings=${JSON.stringify(Object.fromEntries(Object.entries(f.drawings).map(([k, v]) => [k, Array.isArray(v) ? v.length : v])))}${pre}${rt} | ${nn}`;
}

async function main() {
  const a = parseArgs(process.argv.slice(2));
  if (a.help || !a.script || !a.contract || !a.tag) {
    console.log(fs.readFileSync(fileURLToPath(import.meta.url), 'utf8').split('\n').slice(1, 25).map(l => l.replace(/^\/\/ ?/, '')).join('\n'));
    process.exit(a.help ? 0 : 2);
  }
  const manifest = path.resolve(a.manifest || path.join(HERE, 'out', 'manifest.json'));
  const man = JSON.parse(fs.readFileSync(manifest, 'utf8'));
  const contractPath = path.resolve(a.contract);
  const contract = JSON.parse(fs.readFileSync(contractPath, 'utf8'));
  let src = fs.readFileSync(a.script, 'utf8');
  if (contract.probe) src += '\n' + fs.readFileSync(path.resolve(path.dirname(contractPath), '..', contract.probe), 'utf8');
  const only = list(a.only), skip = list(a.skip);
  const scen = man.scenarios.filter(s => (!only.length || only.some(o => s.id.startsWith(o))) && !skip.some(o => s.id.startsWith(o)));
  const resultsDir = path.resolve(a.results || path.join(HERE, 'out', 'results'), a.tag);
  const jobs = Number(a.jobs || 1);
  const opts = { tag: a.tag, script: path.resolve(a.script), src, contractPath, inputs: contract.inputs || {}, manifest, resultsDir,
    noRepaint: !!a['no-repaint'], noRealtime: !!a['no-realtime'], quiet: !!a.quiet };
  fs.mkdirSync(resultsDir, { recursive: true });
  if (jobs > 1 && scen.length > 1) {
    // fan out: one child process per scenario (isolates crashes, enforces a timeout)
    const timeout = Number(a['timeout-s'] || 3600) * 1000;
    const queue = [...scen].sort((x, y) => y.n_bars - x.n_bars);   // longest first
    const pass = process.argv.slice(2).filter((s, i, arr) => !['--only', '--jobs'].includes(s) && !['--only', '--jobs'].includes(arr[i - 1]));
    let active = 0;
    await new Promise((resolve) => {
      const next = () => {
        if (!queue.length && !active) return resolve();
        while (active < jobs && queue.length) {
          const sc = queue.shift(); active++;
          const t0 = REAL_NOW();
          const child = spawn(process.execPath, [fileURLToPath(import.meta.url), ...pass, '--only', sc.id, '--jobs', '1', '--quiet'], { stdio: ['ignore', 'pipe', 'pipe'] });
          let out = '', err = '';
          child.stdout.on('data', d => (out += d)); child.stderr.on('data', d => (err += d));
          const timer = setTimeout(() => { child.kill('SIGKILL'); }, timeout);
          child.on('close', (code, sig) => {
            clearTimeout(timer); active--;
            const line = out.trim().split('\n').filter(Boolean).pop() || '';
            if (code !== 0) {
              const msg = sig ? `killed (${sig}) after ${Math.round((REAL_NOW() - t0) / 1000)} s` : `exit ${code}: ${err.trim().split('\n').slice(-3).join(' | ')}`;
              fs.writeFileSync(path.join(resultsDir, `${sc.id}.json`), JSON.stringify({ id: sc.id, tag: a.tag, full: { ok: false, error: { message: `runner process ${msg}` } } }));
              console.log(`${sc.id}: RUNNER ${msg}`);
            } else console.log(line);
            next();
          });
        }
      };
      next();
    });
    return;
  }
  for (const sc of scen) {
    const r = await runScenario(sc, opts);
    console.log(summaryLine(r));
  }
}

main().catch(e => { console.error(e && e.stack ? e.stack : e); process.exit(1); });
