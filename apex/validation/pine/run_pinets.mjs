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
//   node run_pinets.mjs --script FILE.pine --data CHART.(json|csv) --tf 60
//        [--symbol NQ | --symbol-info FILE.json] [--lower FILE@1 ...] [--native-htf FILE@D ...]
//        [--symbol-data ES=FILE@60 ...] [--agg session|grid|pinets] [--bars N] [--skip K]
//        [--inputs JSON|FILE.json] [--append SNIPPET.pine] [--alert-mode all|realtime] [--max-loops N]
//        [--colors] [--drawings] [--display-offsets] [--out OUT.json] [--quiet] [--verbose]
// --display-offsets: place each plot value where the chart shows it (bar + plot offset); the default keeps the bar
//        that computed it. Non-zero offsets are always listed under "offsets" in the output.
// Data: JSON = array of {open, high, low, close, volume, openTime, closeTime} (epoch ms, UTC);
//       CSV  = header datetime|time,open,high,low,close,volume (ISO time, UTC unless --csv-tz), or epoch s/ms;
//       separate date and time columns are joined. Rows whose time or close does not parse are dropped with a
//       warning; a file in which no row parses is an error (R10 third pass: both used to be silent);
//       either may be gzipped (FILE.csv.gz, FILE.json.gz), e.g. the data lab's apex/validation/data/*.csv.gz.
// Higher timeframes the script requests are AGGREGATED from the finest native series that divides them,
// by exchange trading session (--agg session, the default unless the session is 24x7). A truncated run
// (--bars) therefore ends with a partial HTF bar, exactly like a live chart: no future data can leak. In every
// mode that partial bar closes at its last sub-bar, so the chart's last bar sees the forming HTF value (realtime).
// --bars N keeps chart bars [0, N); --skip K drops the first K chart bars (HTFs keep the earlier history).
// --symbol-data series must be at the chart timeframe or lower in truncated runs (a coarser native series would leak).
// R10 red-team review (2026-12-03; third pass 2026-12-04): fixes are marked "R10" in the code; see OFFLINE_TOOLCHAIN.md,
// "Red-team review (R10)".

import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import zlib from 'node:zlib';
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
  // .gz files (the data lab's apex/validation/data/*.csv.gz) are decompressed transparently
  const buf = fs.readFileSync(file);
  const text = file.endsWith('.gz') ? zlib.gunzipSync(buf).toString('utf8') : buf.toString('utf8');
  const base = file.replace(/\.gz$/, '');
  let rows;
  if (base.endsWith('.json')) {
    // missing volume (null, absent or "") stays NaN; `+""` would silently give 0 (R10)
    rows = JSON.parse(text).map(r => ({ open: +r.open, high: +r.high, low: +r.low, close: +r.close, volume: r.volume == null || r.volume === '' ? NaN : +r.volume,
      openTime: +r.openTime, closeTime: r.closeTime == null ? +r.openTime + durMs : +r.closeTime }));
  } else {
    const lines = text.trim().split(/\r?\n/);
    const hdr = lines[0].toLowerCase().split(',').map(s => s.trim());
    const ix = (n) => hdr.indexOf(n);
    const it = [ix('datetime'), ix('time'), ix('timestamp'), ix('date')].find(i => i >= 0) ?? 0;
    // R10 third pass: a split `date,time` header (no datetime column) used to read only the time-of-day column, so every
    // row failed to parse and was dropped silently; the two columns are now joined.
    const split = ix('datetime') < 0 && ix('timestamp') < 0 && ix('date') >= 0 && ix('time') >= 0 ? [ix('date'), ix('time')] : null;
    const io = ix('open'), ih = ix('high'), il = ix('low'), ic = ix('close'), iv = ix('volume');
    rows = lines.slice(1).map(l => {
      const v = l.split(',');
      const raw = split ? `${v[split[0]].trim()} ${v[split[1]].trim()}` : v[it].trim();
      let t;
      if (/^\d{9,13}$/.test(raw)) t = raw.length <= 10 ? Number(raw) * 1000 : Number(raw);
      else if (csvTz === 'UTC' || /[zZ]|[+-]\d\d:?\d\d$/.test(raw)) t = Date.parse(/[zZ]|[+-]\d\d:?\d\d$/.test(raw) ? raw : raw.replace(' ', 'T') + 'Z');
      else { const [d, tm] = raw.replace('T', ' ').split(' '); t = localTimeToUTC(d, (tm || '00:00').slice(0, 5), csvTz); }
      // an empty volume cell is missing volume (NaN), not zero volume (R10: `+''` gave 0, which defeats spec §20.1 test 12)
      const vol = iv >= 0 && v[iv] !== undefined && v[iv].trim() !== '' ? +v[iv] : NaN;
      return { open: +v[io], high: +v[ih], low: +v[il], close: +v[ic], volume: vol, openTime: t, closeTime: t + durMs };
    });
  }
  // R10 third pass: rows whose time or close does not parse used to vanish without a word, so an unparseable file gave
  // an empty series (an intermarket symbol then silently returned na). All dropped = error; some dropped = warning.
  const nIn = rows.length;
  rows = rows.filter(r => Number.isFinite(r.openTime) && Number.isFinite(r.close)).sort((a, b) => a.openTime - b.openTime);
  if (nIn > 0 && rows.length === 0) throw new Error(`${file}: none of ${nIn} rows has a parseable time and close (check the time column and --csv-tz)`);
  if (rows.length < nIn) console.warn(`WARNING ${file}: dropped ${nIn - rows.length} of ${nIn} rows with an unparseable time or close`);
  // drop exact duplicate timestamps (keep the last)
  const out = [];
  for (const r of rows) { if (out.length && out[out.length - 1].openTime === r.openTime) out[out.length - 1] = r; else out.push(r); }
  return out;
}

// ---------------------------------------------------------------------------------------------
// Session-aware aggregation (default for exchange-session symbols such as CME futures)
// ---------------------------------------------------------------------------------------------
// PineTS's own aggregation groups intraday/D bars by count with gap detection and groups W/M bars on the UTC
// calendar of each daily bar's OPEN time. For a futures session that opens the evening before (CME 17:00 CT),
// the Sunday-evening session then lands in the PREVIOUS UTC week, so weekly highs/lows are wrong (probe
// P2 in research/OFFLINE_TOOLCHAIN.md: 3,579 of 6,071 NQ 1h bars mismatched). The 'session' mode below groups
// by the exchange trading date instead:
//   D  = one trading session (bars from session open to session close; overnight sessions belong to the
//        next calendar date, e.g. Sunday 17:00 CT -> Monday);
//   nD = n consecutive trading dates; W = the ISO week (Mon..Fri) of the trading date; M = its calendar month;
//   intraday HTF (e.g. 240) = fixed buckets anchored at the session open, so a missing bar cannot shift them.
// TradingView's exact bar alignment for every exchange is NOT verified here (tradingview.com is unreachable).
const _fmtCache = new Map();
export function localParts(ms, tz) {
  let f = _fmtCache.get(tz);
  if (!f) {
    f = new Intl.DateTimeFormat('en-CA', { timeZone: tz, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' });
    _fmtCache.set(tz, f);
  }
  const o = {};
  for (const p of f.formatToParts(ms)) o[p.type] = p.value;
  return { y: +o.year, m: +o.month, d: +o.day, hh: +o.hour % 24, mm: +o.minute };
}
/** Parse the first range of a syminfo.session string ('1700-1600', '0930-1600:23456', '24x7'). */
export function parseSession(session) {
  const s = String(session || '').trim();
  if (s === '' || s === '24x7') return null;
  const m = /^(\d{2})(\d{2})-(\d{2})(\d{2})/.exec(s);
  if (!m) return null;
  const start = +m[1] * 60 + +m[2], end = +m[3] * 60 + +m[4];
  return { start, end, overnight: start >= end, startStr: `${m[1]}:${m[2]}` };
}
const DAY_MS = 86400000;
/** Trading date (as UTC-midnight ms) and session-open instant (UTC ms) of the session containing `ms`. */
export function makeSessionClock(symbolInfo) {
  const sess = parseSession(symbolInfo.session);
  if (!sess) return null;
  const tz = symbolInfo.timezone || 'UTC';
  const openCache = new Map();
  const dateStr = (dms) => new Date(dms).toISOString().slice(0, 10);
  return {
    tz, sess,
    tradingDate(ms) {
      const p = localParts(ms, tz);
      let d = Date.UTC(p.y, p.m - 1, p.d);
      if (sess.overnight && p.hh * 60 + p.mm >= sess.start) d += DAY_MS;
      return d;
    },
    sessionOpen(ms) {
      const td = this.tradingDate(ms);
      let o = openCache.get(td);
      if (o === undefined) {
        o = localTimeToUTC(dateStr(sess.overnight ? td - DAY_MS : td), sess.startStr, tz);
        openCache.set(td, o);
      }
      return o;
    },
  };
}
function isoWeekMonday(dms) { return dms - ((new Date(dms).getUTCDay() + 6) % 7) * DAY_MS; }

function mergeGroup(g) {
  const first = g[0], last = g[g.length - 1];
  let high = first.high, low = first.low, volume = 0;
  for (const c of g) { if (c.high > high) high = c.high; if (c.low < low) low = c.low; volume += Number.isFinite(c.volume) ? c.volume : 0; }
  const anyVol = g.some(c => Number.isFinite(c.volume));
  return { openTime: first.openTime, open: first.open, high, low, close: last.close, volume: anyVol ? volume : NaN, closeTime: last.closeTime };
}
/** Aggregate sub-candles into `tf` by the session clock. Returns null when the tf is not handled here. */
export function aggregateBySession(sub, tf, clock) {
  const k = normTf(tf);
  let keyOf;
  if (k === 'D') keyOf = (c) => clock.tradingDate(c.openTime);
  else if (/^\d+D$/.test(k)) {
    // n trading dates per bar, counted from the first trading date in the data
    const n = Number(k.slice(0, -1)); let idx = -1, lastTd = null;
    keyOf = (c) => { const td = clock.tradingDate(c.openTime); if (td !== lastTd) { idx++; lastTd = td; } return Math.floor(idx / n); };
  } else if (k === 'W' || /^\d+W$/.test(k)) {
    const n = k === 'W' ? 1 : Number(k.slice(0, -1));
    keyOf = (c) => Math.floor(isoWeekMonday(clock.tradingDate(c.openTime)) / (7 * DAY_MS * n));
  } else if (k === 'M' || /^\d+M$/.test(k)) {
    const n = k === 'M' ? 1 : Number(k.slice(0, -1));
    keyOf = (c) => { const d = new Date(clock.tradingDate(c.openTime)); return Math.floor((d.getUTCFullYear() * 12 + d.getUTCMonth()) / n); };
  } else if (/^\d+$/.test(k)) {
    const step = Number(k) * 60000;
    keyOf = (c) => { const so = clock.sessionOpen(c.openTime); return so + Math.floor((c.openTime - so) / step) * step; };
  } else return null;   // seconds etc.: fall back to PineTS
  const out = [];
  let group = [], key = null;
  for (const c of sub) {
    const kk = keyOf(c);
    if (group.length && kk !== key) { out.push(mergeGroup(group)); group = []; }
    key = kk; group.push(c);
  }
  if (group.length) out.push(mergeGroup(group));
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
   * @param {'session'|'grid'|'pinets'} [o.agg] aggregation mode: 'session' (exchange trading date; default unless
   *        the session is 24x7), 'grid' (UTC calendar grid, right for 24/7 crypto), 'pinets' (PineTS count/gap rule)
   */
  constructor({ series, history = {}, symbolInfo, agg, others = {} }) {
    super({ requiresApiKey: false, providerName: 'LocalProvider' });
    this.series = Object.fromEntries(Object.entries(series).map(([k, v]) => [normTf(k), v]));
    // Longer versions of native series (same end, earlier start) used ONLY to build higher timeframes, so an HTF
    // series has history before the chart's first bar, as on TradingView. Used by start-point (suffix) runs.
    this.history = Object.fromEntries(Object.entries(history).map(([k, v]) => [normTf(k), v]));
    this.symbolInfo = symbolInfo;
    this.clock = makeSessionClock(symbolInfo);
    this.agg = agg || (this.clock ? 'session' : 'grid');
    if (this.agg === 'session' && !this.clock) this.agg = 'grid';
    this.requests = [];        // log of (ticker, tf, rows) served, for the report
    this.unknownTickers = new Set();
    this.missing = new Set();  // timeframes the script asked for that no native series can build
    this._aggCache = new Map();
    // other symbols for intermarket requests: { tickerid: LocalProvider }
    this.others = {};
    for (const [tid, o] of Object.entries(others)) this.others[tid] = new LocalProvider({ series: o.series, symbolInfo: o.symbolInfo, agg: o.agg ?? agg });
    // An sDate earlier than every native series' first bar is an initial request.security() load (ignored, see
    // getMarketData); a later one is a streaming update. The latest first bar is the safe threshold.
    const firsts = Object.values(this.series).filter(v => v.length).map(v => v[0].openTime);
    this.firstOpen = firsts.length ? Math.max(...firsts) : -Infinity;
  }
  getSupportedTimeframes() { return new Set(Object.keys(this.series)); }
  aggregatesOnCalendarGrid() { return this.agg === 'grid'; }
  configure() {}
  _route(tickerId) {
    if (tickerId == null) return this;
    const t = String(tickerId);
    const names = (si) => [si.tickerid, si.ticker, `${si.prefix}:${si.ticker}`];
    if (t === '' || names(this.symbolInfo).includes(t)) return this;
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
    if (sub === 'D*') {
      subData = this._full('D'); sub = 'D';
      if (!subData.length) sub = null;
    } else if (sub) subData = this.history[sub] || this._full(sub);
    if (!sub) { this.missing.add(k); this._aggCache.set(k, []); return []; }
    let agg = null;
    if (this.agg === 'session') agg = aggregateBySession(subData, k, this.clock);
    if (agg === null) agg = aggregateCandles(subData, k, sub, { calendarGrid: this.agg === 'grid' });
    // The last aggregated bar is partial when the data stops inside its period (a truncated prefix run, a live tick,
    // or simply the end of the file). Its closeTime is clamped to the last sub-bar's close, so PineTS treats it as
    // closing on the chart's last bar: lookahead_off reads then see the forming HTF value there, as a realtime bar does
    // on TradingView. 'session' and 'pinets' aggregation already do this; PineTS's 'grid' mode sets the calendar end,
    // which made the prefix and live tests blind to lookahead_off on 24x7 data (OFFLINE_TOOLCHAIN.md, H-9).
    if (agg.length && subData.length) {
      const lastSub = subData[subData.length - 1], lb = agg[agg.length - 1];
      if (lb.closeTime > lastSub.closeTime && lb.openTime <= lastSub.openTime) agg[agg.length - 1] = { ...lb, closeTime: lastSub.closeTime };
    }
    this._aggCache.set(k, agg);
    return agg;
  }
  async getMarketData(tickerId, timeframe, limit, sDate, eDate) {
    const p = this._route(tickerId);
    if (p === null) { this.unknownTickers.add(String(tickerId)); this.requests.push({ ticker: String(tickerId), tf: normTf(timeframe), n: 0, native: false }); return []; }
    if (p !== this) { const r = await p.getMarketData(tickerId, timeframe, limit, sDate, eDate); this.requests.push(...p.requests.splice(0)); for (const m of p.missing) this.missing.add(`${p.symbolInfo.tickerid} ${m}`); return r; }
    let rows = this._full(timeframe);
    // PineTS asks a request.security() context for data from (chart start - max(30 days, 2 HTF bars)). TradingView
    // gives an HTF context its own full history, so an sDate before the chart's first bar is ignored here. An sDate
    // at or after it is a streaming update ("bars since the last candle") and is honoured.
    if (sDate != null && sDate >= this.firstOpen) rows = rows.filter(r => r.openTime >= sDate);
    if (eDate != null) rows = rows.filter(r => r.openTime <= eDate);
    if (limit) rows = rows.slice(-limit);
    this.requests.push({ ticker: this.symbolInfo.tickerid, tf: normTf(timeframe), n: rows.length, native: !!this.series[normTf(timeframe)] });
    return rows.map(r => ({ ...r }));   // copies: PineTS may mutate
  }
}

/** Cut every native series of another symbol at the chart's last close (prefix runs stay leak-free).
 *  With `chartTf`, a cut run refuses another symbol's native series that is COARSER than the chart: its last bar
 *  (openTime < cut) is the complete file bar and holds data from after the cut. That leak is invisible to the prefix
 *  test, because the full run reads the same complete bar. Same rule as buildSeries() for the chart symbol's native
 *  HTFs (R10). Supply other symbols at the chart timeframe or lower and let the provider aggregate. */
export function buildOthers(others, cut, chartTf) {
  const out = {};
  const chartSec = chartTf ? tfSeconds(chartTf) : null;
  for (const o of others) {
    const series = {};
    for (const s of o.series) {
      if (cut !== undefined && chartSec !== null && tfSeconds(s.tf) > chartSec)
        throw new Error(`--symbol-data ${o.symbolInfo.tickerid} ${normTf(s.tf)}: a native series coarser than the chart timeframe is not allowed in truncated or live runs (its last bar would leak data from after the cut); supply it at the chart timeframe or lower`);
      series[normTf(s.tf)] = cut === undefined ? s.candles : s.candles.filter(r => r.openTime < cut);
    }
    out[o.symbolInfo.tickerid] = { series, symbolInfo: o.symbolInfo, agg: o.agg };
  }
  return out;
}

/** Build per-run native series.
 *  - chart: bars [skip, bars) of the chart series (bars = end index, exclusive; default all);
 *  - lower series: cut at the chart's last close, keeping their earlier history;
 *  - native HTF series: only allowed when the run ends at the data's end (a truncated run would leak the final
 *    value of the still-forming HTF bar); otherwise the provider aggregates HTFs from the lower series.
 *  Returns { series, history }: history holds the uncut-at-start chart series, used only to aggregate HTFs. */
export function buildSeries({ chart, chartTf, lower = [], nativeHtf = [], bars, skip = 0 }) {
  const end = bars ? Math.min(bars, chart.length) : chart.length;
  const ch = chart.slice(skip, end);
  const cut = ch.length ? ch[ch.length - 1].closeTime : -Infinity;
  const k = normTf(chartTf);
  const series = { [k]: ch };
  for (const { tf, candles } of lower) series[normTf(tf)] = candles.filter(r => r.openTime < cut);
  for (const { tf, candles } of nativeHtf) {
    if (end < chart.length) throw new Error('native HTF series are not allowed in truncated runs (they would leak future data); let the provider aggregate them');
    series[normTf(tf)] = candles;
  }
  const history = skip > 0 ? { [k]: chart.slice(0, end) } : {};
  return { series, history };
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
export async function runScript({ src, series, history = {}, symbolInfo, chartTf, inputs = {}, alertMode = 'all', agg, maxLoops, others = {}, providerClass = LocalProvider }) {
  // `series` may also be the { series, history } object returned by buildSeries()
  if (series && series.series && !Array.isArray(series.series)) { history = series.history || {}; series = series.series; }
  const provider = new providerClass({ series, history, symbolInfo, agg, others });
  const pine = new PineTS(provider, symbolInfo.tickerid, normTf(chartTf));
  pine.setAlertMode(alertMode);
  if (maxLoops) pine.setMaxLoops(maxLoops);
  const ind = new Indicator(src, inputs);
  const t0 = Date.now();
  const ctx = await pine.run(ind);
  return { ctx, pine, provider, ms: Date.now() - t0 };
}

/** Plot series aligned to the chart bars: { times:[openTime...], plots:{title:[v...]}, offsets:{title:n}, colors?:{title:[c...]} }.
 *  Drawing collections (titles starting with "__") are excluded. Missing entries are null.
 *  PineTS stores a plot's `offset=` only as a display option: the value stays on the bar that computed it (probe P11).
 *  displayOffset = true places each value where the chart DISPLAYS it (bar + offset), so a pivot back-dated with
 *  offset = -5 after its confirmation shows up as a changed past value in a prefix test. Values shifted outside the
 *  data are dropped. `offsets` reports every non-zero offset seen, per title. */
export function extractPlots(ctx, { colors = false, displayOffset = false } = {}) {
  const times = Array.from(ctx.marketData, r => r.openTime);
  const idx = new Map(times.map((t, i) => [t, i]));
  const plots = {}, cols = {}, offsets = {};
  for (const [title, p] of Object.entries(ctx.plots || {})) {
    if (title.startsWith('__')) continue;
    const arr = new Array(times.length).fill(null), carr = colors ? new Array(times.length).fill(null) : null;
    for (const d of (p.data || [])) {
      let i = idx.get(d.time);
      if (i === undefined) continue;
      const off = Number(d.options?.offset) || 0;
      if (off) offsets[title] = off;
      if (displayOffset && off) { i += off; if (i < 0 || i >= times.length) continue; }
      let v = d.value;
      if (typeof v === 'number' && !Number.isFinite(v)) v = null;
      arr[i] = v === undefined ? null : v;
      if (carr) carr[i] = d.options?.color ?? null;
    }
    plots[title] = arr;
    if (carr) cols[title] = carr;
  }
  return colors ? { times, plots, offsets, colors: cols } : { times, plots, offsets };
}

export function summarizeDrawings(ctx, { full = false } = {}) {
  const out = {};
  // PineTS 0.13.1 copies a table into ctx.plots.__tables__ only on table.new / delete / rollback, so cells written later
  // (table.cell, cell_set_tooltip, clear) are missing from that copy: resync the table helper once before reading it
  // (APEX S18: the bias table's cells and tooltips are checked by behavioural/S18.sh).
  const th = (ctx._drawingHelpers || []).find(h => h && Array.isArray(h._tables) && typeof h.syncToPlot === 'function');
  if (th) th.syncToPlot();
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
  // --symbol picks a preset (default NQ); --symbol-info FILE.json overrides any of its fields (or of the generic
  // base when given without --symbol).
  let info = {};
  if (a.symbol || !a['symbol-info']) {
    const k = String(a.symbol || 'NQ').toUpperCase();
    if (!SYMBOL_PRESETS[k]) throw new Error(`unknown --symbol ${k}; presets: ${Object.keys(SYMBOL_PRESETS).join(', ')}`);
    info = SYMBOL_PRESETS[k];
  }
  if (a['symbol-info']) info = { ...info, ...JSON.parse(fs.readFileSync(a['symbol-info'], 'utf8')) };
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
  const agg = a.agg ? String(a.agg) : (parseSession(symbolInfo.session) ? 'session' : 'grid');
  if (!['session', 'grid', 'pinets'].includes(agg)) throw new Error(`--agg must be session, grid or pinets (got ${agg})`);
  // --symbol-data PRESET=FILE@TF (repeatable): another symbol for intermarket request.security() calls.
  // PRESET is a key of SYMBOL_PRESETS (ES, GC, ...) or a path to a symbol-info JSON. Several files per symbol are allowed.
  const othersMap = new Map();
  for (const spec of list(a['symbol-data'])) {
    const eq = spec.indexOf('=');
    if (eq < 0) throw new Error(`--symbol-data expects PRESET=FILE@TF, got ${spec}`);
    const key = spec.slice(0, eq), { file, tf } = parseAt(spec.slice(eq + 1));
    const info = SYMBOL_PRESETS[key.toUpperCase()] ? { ...SYMBOL_PRESETS[key.toUpperCase()] } : { ...BASE_INFO, ...JSON.parse(fs.readFileSync(key, 'utf8')) };
    const o = othersMap.get(info.tickerid) || { symbolInfo: info, series: [], agg: a.agg ? String(a.agg) : undefined };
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
    chart_tf: chartTf, symbol: symbolInfo.tickerid, aggregation: agg, inputs: loadInputs(a),
    pinets: pinetsVersion(), node: process.version, appended: list(a.append),
  };
  return { chartTf, chart, lower, nativeHtf, others, symbolInfo, agg, src, inputs: meta.inputs, meta };
}

// ---------------------------------------------------------------------------------------------
// CLI
// ---------------------------------------------------------------------------------------------
async function main() {
  const a = parseArgs(process.argv.slice(2));
  if (a.help || !a.script) {
    const hdr = fs.readFileSync(fileURLToPath(import.meta.url), 'utf8').split('\n').slice(1);
    console.log(hdr.slice(0, hdr.findIndex(l => !l.startsWith('//'))).map(l => l.replace(/^\/\/ ?/, '')).join('\n'));
    process.exit(a.help ? 0 : 2);
  }
  const spec = loadRunSpec(a);
  const bars = a.bars ? Number(a.bars) : undefined;
  const skip = a.skip ? Number(a.skip) : 0;
  const built = buildSeries({ chart: spec.chart, chartTf: spec.chartTf, lower: spec.lower, nativeHtf: spec.nativeHtf, bars, skip });
  const chartRows = built.series[spec.chartTf];
  if (!chartRows.length) throw new Error('no chart bars left after --skip/--bars');
  const cut = bars && bars < spec.chart.length ? chartRows.at(-1).closeTime : undefined;
  let res;
  try {
    res = await runScript({ src: spec.src, series: built, symbolInfo: spec.symbolInfo, chartTf: spec.chartTf, inputs: spec.inputs,
      alertMode: a['alert-mode'] || 'all', agg: spec.agg, maxLoops: a['max-loops'] ? Number(a['max-loops']) : undefined,
      others: buildOthers(spec.others, cut, spec.chartTf) });
  } catch (e) {
    console.error(`RUNTIME/TRANSPILE ERROR in PineTS ${pinetsVersion()}: ${e && e.message ? e.message : e}`);
    if (a.verbose && e && e.stack) console.error(e.stack);
    process.exit(1);
  }
  const { ctx, provider, ms } = res;
  const { times, plots, offsets, colors } = extractPlots(ctx, { colors: !!a.colors, displayOffset: !!a['display-offsets'] });
  const warnings = summarizeWarnings(ctx);
  const out = {
    meta: { ...spec.meta, bars: times.length, skip, ms, display_offsets: !!a['display-offsets'], provider_requests: provider.requests, unknown_tickers: [...provider.unknownTickers], missing_timeframes: [...provider.missing] },
    times, plots, offsets, ...(colors ? { colors } : {}),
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
    if (provider.missing.size) console.log(`  MISSING timeframes (no native series can build them; served empty data): ${[...provider.missing].join(', ')}`);
    for (const w of warnings.slice(0, 10)) console.log(`  WARN x${w.count} (first bar ${w.firstBar}): ${w.message}`);
    if (a.out) console.log(`  wrote ${a.out}`);
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  main().catch(e => { console.error(e && e.stack ? e.stack : e); process.exit(1); });
}
