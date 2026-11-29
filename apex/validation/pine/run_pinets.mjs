#!/usr/bin/env node
// run_pinets.mjs: execute a Pine Script v6 file offline in PineTS on local OHLCV data and export
// every plot series to JSON. It is both a CLI and a small library (repaint_test.mjs imports it).
//
// PineTS is NOT TradingView. It is an independent transpiler/runtime whose native-v6 support its
// own README calls "experimental". A clean run here proves the script executes in PineTS and lets
// us compare series; it does not prove the script compiles or behaves identically on TradingView.
// See ../../research/OFFLINE_TOOLCHAIN.md for the runtime-parity register.
//
// CLI:
//   node run_pinets.mjs --script FILE.pine --data CHART.(json|csv) --tf 60 \
//        [--symbol NQ | --symbol-info FILE.json] [--lower FILE@1 ...] [--native-htf FILE@D ...] \
//        [--bars N] [--inputs JSON|FILE.json] [--append SNIPPET.pine] [--alert-mode all|realtime] \
//        [--colors] [--drawings] [--out OUT.json] [--quiet]
//
// Data: JSON = array of {open, high, low, close, volume, openTime, closeTime} (epoch ms, UTC).
//       CSV  = header datetime,open,high,low,close,volume (ISO time, UTC by default; --csv-tz to change),
//              or the first column in epoch seconds/ms. Bars are labelled by their OPEN time.
// Higher timeframes requested by the script are AGGREGATED from the finest native series that divides
// them (PineTS aggregateCandles). This keeps prefix runs leak-free: the last HTF bar is the partial one.

import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { PineTS, BaseProvider, Indicator, aggregateCandles, localTimeToUTC, TIMEFRAME_SECONDS } from 'pinets';

// ---------------------------------------------------------------------------------------------
// Symbol presets. Contract specs (tick, point value) are exchange specifications; the session and
// timezone strings approximate what TradingView reports and are NOT verified against TradingView
// (tradingview.com is unreachable here). Pass --symbol-info FILE.json to override any field.
// ---------------------------------------------------------------------------------------------
const BASE_INFO = {
  current_contract: '', description: '', isin: '', main_tickerid: '', prefix: '', root: '', ticker: '', tickerid: '',
  type: 'futures', basecurrency: '', country: 'US', currency: 'USD', timezone: 'America/Chicago', employees: 0, industry: '',
  sector: '', shareholders: 0, shares_outstanding_float: 0, shares_outstanding_total: 0, expiration_date: 0,
  session: '1700-1600', volumetype: 'base', mincontract: 1, minmove: 1, mintick: 0.25, pointvalue: 1, pricescale: 4,
  recommendations_buy: 0, recommendations_buy_strong: 0, recommendations_date: 0, recommendations_hold: 0,
  recommendations_sell: 0, recommendations_sell_strong: 0, recommendations_total: 0, target_price_average: 0,
  target_price_date: 0, target_price_estimates: 0, target_price_high: 0, target_price_low: 0, target_price_median: 0,
};
const fut = (prefix, root, desc, mintick, minmove, pricescale, pointvalue, extra = {}) => ({
  ...BASE_INFO, prefix, root, ticker: `${root}1!`, tickerid: `${prefix}:${root}1!`, main_tickerid: `${prefix}:${root}1!`,
  description: desc, mintick, minmove, pricescale, pointvalue, ...extra,
});
export const SYMBOL_PRESETS = {
  NQ: fut('CME_MINI', 'NQ', 'E-mini Nasdaq-100 (continuous)', 0.25, 25, 100, 20),
  MNQ: fut('CME_MINI', 'MNQ', 'Micro E-mini Nasdaq-100 (continuous)', 0.25, 25, 100, 2),
  ES: fut('CME_MINI', 'ES', 'E-mini S&P 500 (continuous)', 0.25, 25, 100, 50),
  MES: fut('CME_MINI', 'MES', 'Micro E-mini S&P 500 (continuous)', 0.25, 25, 100, 5),
  YM: fut('CBOT_MINI', 'YM', 'E-mini Dow (continuous)', 1, 1, 1, 5),
  RTY: fut('CME_MINI', 'RTY', 'E-mini Russell 2000 (continuous)', 0.1, 1, 10, 50),
  GC: fut('COMEX', 'GC', 'Gold (continuous)', 0.1, 1, 10, 100, { timezone: 'America/New_York', session: '1800-1700' }),
  CL: fut('NYMEX', 'CL', 'Crude oil WTI (continuous)', 0.01, 1, 100, 1000, { timezone: 'America/New_York', session: '1800-1700' }),
  BTC: { ...BASE_INFO, prefix: 'BINANCE', root: 'BTCUSDT', ticker: 'BTCUSDT', tickerid: 'BINANCE:BTCUSDT', main_tickerid: 'BINANCE:BTCUSDT',
    description: 'Bitcoin / TetherUS (spot)', type: 'crypto', basecurrency: 'BTC', currency: 'USDT', country: '', timezone: 'Etc/UTC',
    session: '24x7', mintick: 0.01, minmove: 1, pricescale: 100, pointvalue: 1 },
  EURUSD: { ...BASE_INFO, prefix: 'FX', root: 'EURUSD', ticker: 'EURUSD', tickerid: 'FX:EURUSD', main_tickerid: 'FX:EURUSD',
    description: 'Euro / US dollar', type: 'forex', basecurrency: 'EUR', currency: 'USD', country: '', timezone: 'America/New_York',
    session: '1700-1700', mintick: 0.00001, minmove: 1, pricescale: 100000, pointvalue: 1, volumetype: 'tick' },
};

// ---------------------------------------------------------------------------------------------
// Timeframes
// ---------------------------------------------------------------------------------------------
// Pine timeframe strings: '1'..'1440' minutes, 'nS' seconds, 'D'/'nD', 'W'/'nW', 'M'/'nM'.
// Also accepted: '1h'/'4h' (hours) and '5m' with a LOWER-case m (minutes). Upper-case 'M' is months, as in Pine.
export function normTf(tf) {
  const raw = String(tf).trim();
  let m;
  if (/^\d+$/.test(raw)) return String(Number(raw));
  if ((m = /^(\d+)h$/i.exec(raw))) return String(Number(m[1]) * 60);
  if ((m = /^(\d+)m$/.exec(raw))) return String(Number(m[1]));
  if ((m = /^(\d*)([SDWM])$/i.exec(raw))) {
    const n = m[1] === '' ? 1 : Number(m[1]); const u = m[2].toUpperCase();
    if (u === 'S') return `${n}S`;
    return n === 1 ? u : `${n}${u}`;
  }
  throw new Error(`unknown timeframe ${tf}`);
}
export function tfSeconds(tf) {
  const s = normTf(tf);
  if (TIMEFRAME_SECONDS[s]) return TIMEFRAME_SECONDS[s];
  let m;
  if ((m = /^(\d+)$/.exec(s))) return Number(m[1]) * 60;
  if ((m = /^(\d+)S$/.exec(s))) return Number(m[1]);
  if ((m = /^(\d+)D$/.exec(s))) return Number(m[1]) * 86400;
  if ((m = /^(\d+)W$/.exec(s))) return Number(m[1]) * 7 * 86400;
  if ((m = /^(\d+)M$/.exec(s))) return Number(m[1]) * 30 * 86400;
  throw new Error(`unknown timeframe ${tf}`);
}
// Calendar timeframes (weeks, months, multi-day) are built from daily bars; 'D' itself from intraday bars.
const isCalendarTf = (tf) => { const s = normTf(tf); return /[WM]$/.test(s) || /^\d+D$/.test(s); };

// ---------------------------------------------------------------------------------------------
// Data loading
// ---------------------------------------------------------------------------------------------
export function sha256File(p) { return crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex'); }
export function sha256Text(t) { return crypto.createHash('sha256').update(t).digest('hex'); }

export function loadCandles(file, tf, { csvTz = 'UTC' } = {}) {
  const durMs = tfSeconds(tf) * 1000;
  const text = fs.readFileSync(file, 'utf8');
  let rows;
  if (file.endsWith('.json')) {
    rows = JSON.parse(text).map(r => ({ open: +r.open, high: +r.high, low: +r.low, close: +r.close, volume: r.volume == null ? NaN : +r.volume,
      openTime: +r.openTime, closeTime: r.closeTime == null ? +r.openTime + durMs : +r.closeTime }));
  } else {
    const lines = text.trim().split(/\r?\n/);
    const hdr = lines[0].toLowerCase().split(',').map(s => s.trim());
    const ix = (n) => hdr.indexOf(n);
    const it = [ix('datetime'), ix('time'), ix('timestamp'), ix('date')].find(i => i >= 0) ?? 0;
    const io = ix('open'), ih = ix('high'), il = ix('low'), ic = ix('close'), iv = ix('volume');
    rows = lines.slice(1).map(l => {
      const v = l.split(',');
      const raw = v[it].trim();
      let t;
      if (/^\d{9,13}$/.test(raw)) t = raw.length <= 10 ? Number(raw) * 1000 : Number(raw);
      else if (csvTz === 'UTC' || /[zZ]|[+-]\d\d:?\d\d$/.test(raw)) t = Date.parse(/[zZ]|[+-]\d\d:?\d\d$/.test(raw) ? raw : raw.replace(' ', 'T') + 'Z');
      else { const [d, tm] = raw.replace('T', ' ').split(' '); t = localTimeToUTC(d, (tm || '00:00').slice(0, 5), csvTz); }
      return { open: +v[io], high: +v[ih], low: +v[il], close: +v[ic], volume: iv >= 0 ? +v[iv] : NaN, openTime: t, closeTime: t + durMs };
    });
  }
  rows = rows.filter(r => Number.isFinite(r.openTime) && Number.isFinite(r.close)).sort((a, b) => a.openTime - b.openTime);
  // drop exact duplicate timestamps (keep the last)
  const out = [];
  for (const r of rows) { if (out.length && out[out.length - 1].openTime === r.openTime) out[out.length - 1] = r; else out.push(r); }
  return out;
}

// ---------------------------------------------------------------------------------------------
// Provider: native series by timeframe; everything else aggregated from the finest dividing series.
// ---------------------------------------------------------------------------------------------
export class LocalProvider extends BaseProvider {
  /**
   * @param {object} o
   * @param {Record<string, any[]>} o.series native candles keyed by normalised timeframe ('1','5','60','D',...)
   * @param {object} o.symbolInfo syminfo object
   * @param {boolean} [o.calendarGrid] aggregate on the UTC calendar grid (24/7 markets); default false
   */
  constructor({ series, symbolInfo, calendarGrid = false, others = {} }) {
    super({ requiresApiKey: false, providerName: 'LocalProvider' });
    this.series = Object.fromEntries(Object.entries(series).map(([k, v]) => [normTf(k), v]));
    this.symbolInfo = symbolInfo;
    this.calendarGrid = calendarGrid;
    this.requests = [];        // log of (ticker, tf, rows) served, for the report
    this.unknownTickers = new Set();
    this._aggCache = new Map();
    // other symbols for intermarket requests: { tickerid: LocalProvider }
    this.others = {};
    for (const [tid, o] of Object.entries(others)) this.others[tid] = new LocalProvider({ series: o.series, symbolInfo: o.symbolInfo, calendarGrid: o.calendarGrid ?? calendarGrid });
  }
  getSupportedTimeframes() { return new Set(Object.keys(this.series)); }
  aggregatesOnCalendarGrid() { return this.calendarGrid; }
  configure() {}
  _route(tickerId) {
    if (tickerId == null) return this;
    const t = String(tickerId);
    const names = (si) => [si.tickerid, si.ticker, `${si.prefix}:${si.ticker}`];
    if (names(this.symbolInfo).includes(t)) return this;
    for (const [tid, p] of Object.entries(this.others)) if (tid === t || names(p.symbolInfo).includes(t)) return p;
    // ticker.new()/modifier strings ("={...}CME_MINI:NQ1!") end with the plain id
    for (const p of [this, ...Object.values(this.others)]) if (names(p.symbolInfo).some(n => n && t.endsWith(n))) return p;
    return null;
  }
  async getSymbolInfo(tickerId) { const p = this._route(tickerId); return p ? p.symbolInfo : { ...this.symbolInfo, tickerid: String(tickerId), ticker: String(tickerId) }; }
  async _getMarketDataNative(tickerId, tf) { return this.series[normTf(tf)] || []; }

  _pickSub(tf) {
    const t = tfSeconds(tf);
    const natives = Object.keys(this.series).map(k => [k, tfSeconds(k)]).filter(([, s]) => s < t);
    if (isCalendarTf(tf)) return natives.some(([k]) => k === 'D') ? 'D' : 'D*';  // D* = aggregate D first
    const div = natives.filter(([, s]) => t % s === 0).sort((a, b) => b[1] - a[1]);
    return div.length ? div[0][0] : null;
  }
  _full(tf) {
    const k = normTf(tf);
    if (this.series[k]) return this.series[k];
    if (this._aggCache.has(k)) return this._aggCache.get(k);
    let sub = this._pickSub(k), subData;
    if (sub === 'D*') { subData = this._full('D'); sub = 'D'; } else if (sub) subData = this._full(sub);
    if (!sub) throw new Error(`LocalProvider: no native series can build timeframe ${tf} (natives: ${Object.keys(this.series)})`);
    const agg = aggregateCandles(subData, k, sub, { calendarGrid: this.calendarGrid });
    this._aggCache.set(k, agg);
    return agg;
  }
  async getMarketData(tickerId, timeframe, limit, sDate, eDate) {
    const p = this._route(tickerId);
    if (p === null) { this.unknownTickers.add(String(tickerId)); this.requests.push({ ticker: String(tickerId), tf: normTf(timeframe), n: 0, native: false }); return []; }
    if (p !== this) { const r = await p.getMarketData(tickerId, timeframe, limit, sDate, eDate); this.requests.push(...p.requests.splice(0)); return r; }
    let rows = this._full(timeframe);
    if (sDate != null) rows = rows.filter(r => r.openTime >= sDate);
    if (eDate != null) rows = rows.filter(r => r.openTime <= eDate);
    if (limit) rows = rows.slice(-limit);
    this.requests.push({ ticker: this.symbolInfo.tickerid, tf: normTf(timeframe), n: rows.length, native: !!this.series[normTf(timeframe)] });
    return rows.map(r => ({ ...r }));   // copies: PineTS may mutate
  }
}

/** Cut every native series of another symbol at the chart's last close (prefix runs stay leak-free). */
export function buildOthers(others, cut) {
  const out = {};
  for (const o of others) {
    const series = {};
    for (const s of o.series) series[normTf(s.tf)] = cut === undefined ? s.candles : s.candles.filter(r => r.openTime < cut);
    out[o.symbolInfo.tickerid] = { series, symbolInfo: o.symbolInfo };
  }
  return out;
}

/** Build per-run native series: the chart series (optionally truncated to the first `bars` bars) plus lower
 *  series cut at the same instant, plus native HTF series (only for full runs; they leak in prefix runs). */
export function buildSeries({ chart, chartTf, lower = [], nativeHtf = [], bars }) {
  const ch = bars ? chart.slice(0, bars) : chart;
  const cut = ch.length ? ch[ch.length - 1].closeTime : -Infinity;
  const series = { [normTf(chartTf)]: ch };
  for (const { tf, candles } of lower) series[normTf(tf)] = candles.filter(r => r.openTime < cut);
  for (const { tf, candles } of nativeHtf) {
    if (bars && bars < chart.length) throw new Error('native HTF series are not allowed in truncated runs (they would leak future data); let the provider aggregate them');
    series[normTf(tf)] = candles;
  }
  return series;
}

// ---------------------------------------------------------------------------------------------
// Running
// ---------------------------------------------------------------------------------------------
export function pinetsVersion() {
  try {
    const req = createRequire(import.meta.url);
    let dir = path.dirname(req.resolve('pinets'));
    for (let i = 0; i < 5; i++) {
      const pj = path.join(dir, 'package.json');
      if (fs.existsSync(pj)) { const j = JSON.parse(fs.readFileSync(pj, 'utf8')); if (j.name === 'pinets') return j.version; }
      dir = path.dirname(dir);
    }
  } catch { /* ignore */ }
  return 'unknown';
}

/** Run a script. Returns { ctx, pine, provider, ms }. Throws on transpile/runtime errors. */
export async function runScript({ src, series, symbolInfo, chartTf, inputs = {}, alertMode = 'all', calendarGrid = false, maxLoops, others = {} }) {
  const provider = new LocalProvider({ series, symbolInfo, calendarGrid, others });
  const pine = new PineTS(provider, symbolInfo.tickerid, normTf(chartTf));
  pine.setAlertMode(alertMode);
  if (maxLoops) pine.setMaxLoops(maxLoops);
  const ind = new Indicator(src, inputs);
  const t0 = Date.now();
  const ctx = await pine.run(ind);
  return { ctx, pine, provider, ms: Date.now() - t0 };
}

/** Plot series aligned to the chart bars: { times:[openTime...], plots:{title:[v...]}, colors?:{title:[c...]} }.
 *  Drawing collections (titles starting with "__") are excluded. Missing entries are null. */
export function extractPlots(ctx, { colors = false } = {}) {
  const times = Array.from(ctx.marketData, r => r.openTime);
  const idx = new Map(times.map((t, i) => [t, i]));
  const plots = {}, cols = {};
  for (const [title, p] of Object.entries(ctx.plots || {})) {
    if (title.startsWith('__')) continue;
    const arr = new Array(times.length).fill(null), carr = colors ? new Array(times.length).fill(null) : null;
    for (const d of (p.data || [])) {
      const i = idx.get(d.time);
      if (i === undefined) continue;
      let v = d.value;
      if (typeof v === 'number' && !Number.isFinite(v)) v = null;
      arr[i] = v === undefined ? null : v;
      if (carr) carr[i] = d.options?.color ?? null;
    }
    plots[title] = arr;
    if (carr) cols[title] = carr;
  }
  return colors ? { times, plots, colors: cols } : { times, plots };
}

export function summarizeDrawings(ctx, { full = false } = {}) {
  const out = {};
  for (const key of ['__labels__', '__lines__', '__boxes__', '__linefills__', '__polylines__', '__tables__']) {
    const p = ctx.plots?.[key];
    const last = p?.data?.length ? p.data[p.data.length - 1].value : [];
    const alive = (Array.isArray(last) ? last : []).filter(o => !o._deleted);
    out[key.replace(/_/g, '')] = full ? alive : alive.length;
  }
  return out;
}

export function summarizeWarnings(ctx) {
  const m = new Map();
  for (const w of ctx.warnings || []) {
    const k = `${w.method || ''}: ${w.message}`;
    const e = m.get(k) || { message: k, count: 0, firstBar: w.bar };
    e.count++; m.set(k, e);
  }
  return [...m.values()];
}

// ---------------------------------------------------------------------------------------------
// CLI helpers (shared with repaint_test.mjs)
// ---------------------------------------------------------------------------------------------
export function parseArgs(argv) {
  const a = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const s = argv[i];
    if (!s.startsWith('--')) { a._.push(s); continue; }
    const key = s.slice(2);
    const nxt = argv[i + 1];
    const val = (nxt === undefined || nxt.startsWith('--')) ? true : (i++, nxt);
    if (a[key] === undefined) a[key] = val; else a[key] = [].concat(a[key], val);
  }
  return a;
}
const list = (v) => (v === undefined ? [] : [].concat(v));
const parseAt = (spec) => { const i = spec.lastIndexOf('@'); if (i < 0) throw new Error(`expected FILE@TF, got ${spec}`); return { file: spec.slice(0, i), tf: spec.slice(i + 1) }; };

export function loadSymbolInfo(a) {
  let info;
  if (a['symbol-info']) info = JSON.parse(fs.readFileSync(a['symbol-info'], 'utf8'));
  else {
    const k = String(a.symbol || 'NQ').toUpperCase();
    if (!SYMBOL_PRESETS[k]) throw new Error(`unknown --symbol ${k}; presets: ${Object.keys(SYMBOL_PRESETS).join(', ')}`);
    info = SYMBOL_PRESETS[k];
  }
  return { ...BASE_INFO, ...info };
}
export function loadInputs(a) {
  if (!a.inputs) return {};
  const s = String(a.inputs);
  return JSON.parse(fs.existsSync(s) ? fs.readFileSync(s, 'utf8') : s);
}
export function loadScript(a) {
  if (!a.script) throw new Error('--script is required');
  let src = fs.readFileSync(a.script, 'utf8');
  for (const ap of list(a.append)) src += '\n' + fs.readFileSync(ap, 'utf8');
  return src;
}
/** Common setup used by both CLIs. */
export function loadRunSpec(a) {
  if (!a.data || !a.tf) throw new Error('--data and --tf are required');
  const chartTf = normTf(a.tf);
  const csvTz = a['csv-tz'] || 'UTC';
  const chart = loadCandles(a.data, chartTf, { csvTz });
  const lower = list(a.lower).map(parseAt).map(({ file, tf }) => ({ tf: normTf(tf), file, candles: loadCandles(file, tf, { csvTz }) }));
  const nativeHtf = list(a['native-htf']).map(parseAt).map(({ file, tf }) => ({ tf: normTf(tf), file, candles: loadCandles(file, tf, { csvTz }) }));
  const symbolInfo = loadSymbolInfo(a);
  const calendarGrid = a['calendar-grid'] === true || a['calendar-grid'] === 'true' || (a['calendar-grid'] === undefined && symbolInfo.session === '24x7');
  // --symbol-data PRESET=FILE@TF (repeatable): another symbol for intermarket request.security() calls.
  // PRESET is a key of SYMBOL_PRESETS (ES, GC, ...) or a path to a symbol-info JSON. Several files per symbol are allowed.
  const othersMap = new Map();
  for (const spec of list(a['symbol-data'])) {
    const eq = spec.indexOf('=');
    if (eq < 0) throw new Error(`--symbol-data expects PRESET=FILE@TF, got ${spec}`);
    const key = spec.slice(0, eq), { file, tf } = parseAt(spec.slice(eq + 1));
    const info = SYMBOL_PRESETS[key.toUpperCase()] ? { ...SYMBOL_PRESETS[key.toUpperCase()] } : { ...BASE_INFO, ...JSON.parse(fs.readFileSync(key, 'utf8')) };
    const o = othersMap.get(info.tickerid) || { symbolInfo: info, series: [] };
    o.series.push({ tf: normTf(tf), file, candles: loadCandles(file, tf, { csvTz }) });
    othersMap.set(info.tickerid, o);
  }
  const others = [...othersMap.values()];
  const src = loadScript(a);
  const meta = {
    script: a.script, script_sha256: sha256Text(src), data: a.data, data_sha256: sha256File(a.data),
    lower: lower.map(l => ({ file: l.file, tf: l.tf, sha256: sha256File(l.file) })),
    native_htf: nativeHtf.map(l => ({ file: l.file, tf: l.tf, sha256: sha256File(l.file) })),
    other_symbols: others.map(o => ({ tickerid: o.symbolInfo.tickerid, files: o.series.map(s => ({ file: s.file, tf: s.tf, sha256: sha256File(s.file) })) })),
    chart_tf: chartTf, symbol: symbolInfo.tickerid, calendar_grid: calendarGrid, inputs: loadInputs(a),
    pinets: pinetsVersion(), node: process.version, appended: list(a.append),
  };
  return { chartTf, chart, lower, nativeHtf, others, symbolInfo, calendarGrid, src, inputs: meta.inputs, meta };
}

// ---------------------------------------------------------------------------------------------
// CLI
// ---------------------------------------------------------------------------------------------
async function main() {
  const a = parseArgs(process.argv.slice(2));
  if (a.help || !a.script) {
    console.log(fs.readFileSync(fileURLToPath(import.meta.url), 'utf8').split('\n').slice(1, 22).map(l => l.replace(/^\/\/ ?/, '')).join('\n'));
    process.exit(a.help ? 0 : 2);
  }
  const spec = loadRunSpec(a);
  const bars = a.bars ? Number(a.bars) : undefined;
  const series = buildSeries({ chart: spec.chart, chartTf: spec.chartTf, lower: spec.lower, nativeHtf: spec.nativeHtf, bars });
  const cut = bars ? series[spec.chartTf].at(-1).closeTime : undefined;
  let res;
  try {
    res = await runScript({ src: spec.src, series, symbolInfo: spec.symbolInfo, chartTf: spec.chartTf, inputs: spec.inputs,
      alertMode: a['alert-mode'] || 'all', calendarGrid: spec.calendarGrid, maxLoops: a['max-loops'] ? Number(a['max-loops']) : undefined,
      others: buildOthers(spec.others, cut) });
  } catch (e) {
    console.error(`RUNTIME/TRANSPILE ERROR in PineTS ${pinetsVersion()}: ${e && e.message ? e.message : e}`);
    if (a.verbose && e && e.stack) console.error(e.stack);
    process.exit(1);
  }
  const { ctx, provider, ms } = res;
  const { times, plots, colors } = extractPlots(ctx, { colors: !!a.colors });
  const warnings = summarizeWarnings(ctx);
  const out = {
    meta: { ...spec.meta, bars: times.length, ms, provider_requests: provider.requests, unknown_tickers: [...provider.unknownTickers] },
    times, plots, ...(colors ? { colors } : {}),
    alerts: ctx.alerts || [], warnings, drawings: summarizeDrawings(ctx, { full: !!a.drawings }),
  };
  if (a.out) { fs.mkdirSync(path.dirname(path.resolve(a.out)), { recursive: true }); fs.writeFileSync(a.out, JSON.stringify(out)); }
  if (!a.quiet) {
    const nonNull = Object.entries(plots).map(([k, v]) => `${k}:${v.filter(x => x !== null).length}`);
    console.log(`OK PineTS ${out.meta.pinets} | ${times.length} bars | ${ms} ms | ${Object.keys(plots).length} plots | ${out.alerts.length} alert events | ${warnings.reduce((s, w) => s + w.count, 0)} runtime warnings`);
    console.log(`  non-null values per plot: ${nonNull.join(', ')}`);
    console.log(`  live drawings at end: ${JSON.stringify(summarizeDrawings(ctx))}`);
    console.log(`  provider requests: ${JSON.stringify(provider.requests.reduce((m, r) => (m[`${r.ticker} ${r.tf}${r.native ? '' : '(agg)'}`] = r.n, m), {}))}`);
    if (provider.unknownTickers.size) console.log(`  UNKNOWN tickers (served empty data): ${[...provider.unknownTickers].join(', ')}`);
    for (const w of warnings.slice(0, 10)) console.log(`  WARN x${w.count} (first bar ${w.firstBar}): ${w.message}`);
    if (a.out) console.log(`  wrote ${a.out}`);
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  main().catch(e => { console.error(e && e.stack ? e.stack : e); process.exit(1); });
}
