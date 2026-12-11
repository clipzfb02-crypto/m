#!/usr/bin/env node
// gate_eval.mjs: pass/fail evaluation of the Phase 5 step gate (BUILD_PLAN §1) from tool outputs.
//
//   node gate_eval.mjs g1 VALIDATE.json FILE.pine
//        G1 static: 0 validator errors; 0 APX1/APX3 errors; 0 APX6/APX7; 0 unsuppressed APX2 and APX3 warnings;
//        every "// apex-ignore: APXn" suppression in FILE carries a written reason (>= 10 characters), and no
//        bare "// apex-ignore" (which validate.cjs honours for every APX check) appears.
//   node gate_eval.mjs g4 RUN.json --core "Plot A,Plot B" --warmup last:5000|K [--min-cover 0.95]
//        G4 smoke (one run_pinets.mjs output): 0 runtime warnings; 0 unknown tickers / missing timeframes;
//        every core plot non-na on >= min-cover of the bars after warm-up; drawings alive at the end within the
//        ARCH §16.3 / §13.4 caps (lines, boxes, labels <= 400; polylines <= 8; tables <= 4); ms/bar reported.
//        --warmup K      the first K bars are warm-up;
//        --warmup last:K only the last K bars count (v2's calcBars window, S0-S2).
//   node gate_eval.mjs ms START.json --strict "A,B" [--tail-only "C,D"] [--reported "E"] --within 2H [--min-agree 0.98]
//        milestone T5 (BUILD_PLAN §1; ARCH §20.2 R-31; added at S9), on one repaint_test.mjs --mode start --tail W
//        report: every strict plot needs tail agreement >= min-agree and bars_to_converge <= 2H on every start point;
//        a tail-only plot (declared history-dependent, R-31) needs the tail agreement only, its bars_to_converge and
//        agreement over the whole run are reported; a reported plot is printed and never gates. Every named plot must
//        be in the report, and at least one strict plot is required.
// Prints one PASS/FAIL line per criterion and a final "G1: PASS|FAIL" / "G4 <name>: PASS|FAIL" / "MS <name>: …". Exit 0 = pass.
import fs from 'node:fs';

const [mode, file, ...rest] = process.argv.slice(2);
const opt = {}; for (let i = 0; i < rest.length; i++) if (rest[i].startsWith('--')) { opt[rest[i].slice(2)] = rest[i + 1]; i++; } else opt._ = rest[i];
let fail = 0;
const crit = (ok, text) => { if (!ok) fail++; console.log(`  ${ok ? 'pass' : 'FAIL'}  ${text}`); };

if (mode === 'g1') {
  const j = JSON.parse(fs.readFileSync(file, 'utf8'));
  const rep = j.reports[0];
  const f = rep.findings || [];
  const by = (id, sev) => f.filter(x => x.source === 'apex-lint' && x.checkId === id && (sev === undefined || x.severity === sev)).length;
  console.log(`  validator ${rep.validator.version}: ${rep.validator.errors} errors, ${rep.validator.warnings} warnings, ${rep.validator.info} info | APEX lints APX1-7: ${rep.lints.errors} errors, ${rep.lints.warnings} warnings, ${rep.lints.info} info | file sha256 ${rep.sha256}`);
  crit(rep.validator.errors === 0, `validator errors = ${rep.validator.errors} (need 0)`);
  crit(by('APX1', 0) + by('APX3', 0) === 0, `APX1/APX3 errors = ${by('APX1', 0) + by('APX3', 0)} (need 0)`);
  crit(by('APX6') + by('APX7') === 0, `APX6/APX7 findings = ${by('APX6') + by('APX7')} (need 0)`);
  crit(by('APX2') === 0, `unsuppressed APX2 warnings = ${by('APX2')} (need 0: fix, or suppress with a written reason)`);
  // BUILD_PLAN §1 G1, from S3 on: every APX3 warning (variable offsets included) fixed or suppressed with a written
  // reason (added at the S3 review; the S0-S2 gate logs are not reopened)
  crit(by('APX3', 1) === 0, `unsuppressed APX3 warnings = ${by('APX3', 1)} (need 0 from S3 on: fix, or suppress with a written reason)`);
  const src = fs.readFileSync(opt._ || rep.file, 'utf8').split('\n');
  const badSup = [];
  src.forEach((l, i) => {
    const m = l.match(/apex-ignore:\s*(APX\d)\b(.*)$/); if (m && m[2].replace(/^[\s:,\-]+/, '').trim().length < 10) badSup.push(i + 1);
    // a bare "// apex-ignore" (no ": ids") makes validate.cjs suppress every APX check on the line, with no reason
    else if (/\/\/\s*apex-ignore(?!:)/.test(l)) badSup.push(i + 1);
  });
  crit(badSup.length === 0, `APX suppressions without a written reason = ${badSup.length}${badSup.length ? ' (lines ' + badSup.join(', ') + ')' : ''}`);
  for (const x of f.filter(x => x.severity <= 1)) console.log(`        [${x.severity === 0 ? 'ERR' : 'WARN'}] ${x.source} ${x.checkId} L${x.line}: ${String(x.message).slice(0, 140)}`);
  console.log(`G1: ${fail ? 'FAIL' : 'PASS'}`);
} else if (mode === 'g4') {
  const j = JSON.parse(fs.readFileSync(file, 'utf8'));
  const N = j.times.length, m = j.meta;
  const minCover = opt['min-cover'] ? Number(opt['min-cover']) : 0.95;
  const w = String(opt.warmup || '0');
  const from = w.startsWith('last:') ? Math.max(0, N - Number(w.slice(5))) : Math.min(N, Number(w));
  const name = opt.name || m.data;
  console.log(`  ${m.script} on ${m.data} (tf ${m.chart_tf}, ${N} bars ${new Date(j.times[0]).toISOString().slice(0, 10)} → ${new Date(j.times[N - 1]).toISOString().slice(0, 10)}, agg ${m.aggregation}, inputs ${JSON.stringify(m.inputs)})`);
  console.log(`  script sha256 ${m.script_sha256} | data sha256 ${m.data_sha256} | PineTS ${m.pinets} | node ${m.node}`);
  console.log(`  PineTS time ${m.ms} ms = ${(m.ms / N).toFixed(2)} ms/bar (machine-dependent, not a TradingView figure) | ${Object.keys(j.plots).length} plots | ${j.alerts.length} alert events`);
  const nw = (j.warnings || []).reduce((s, x) => s + x.count, 0);
  crit(nw === 0, `runtime warnings = ${nw}${nw ? ' :: ' + j.warnings.slice(0, 3).map(x => x.message).join(' | ') : ''}`);
  crit(m.unknown_tickers.length === 0 && m.missing_timeframes.length === 0, `unknown tickers = ${JSON.stringify(m.unknown_tickers)}, missing timeframes = ${JSON.stringify(m.missing_timeframes)}`);
  const core = String(opt.core || '').split(',').map(s => s.trim()).filter(Boolean);
  crit(core.length > 0, `core plots declared: ${JSON.stringify(core)}`);
  for (const t of core) {
    const v = j.plots[t];
    if (!v) { crit(false, `core plot ${JSON.stringify(t)} missing from the output`); continue; }
    const seg = v.slice(from), nn = seg.filter(x => x !== null).length, cov = seg.length ? nn / seg.length : 0;
    crit(cov >= minCover, `core plot ${JSON.stringify(t)} non-na on ${nn}/${seg.length} bars after warm-up (${(100 * cov).toFixed(2)} pct; need >= ${(100 * minCover).toFixed(0)} pct; warm-up ${w} = first ${from} bars)`);
  }
  for (const [t, v] of Object.entries(j.plots)) if (!core.includes(t)) console.log(`  info  plot ${JSON.stringify(t)} (not core): non-na ${v.slice(from).filter(x => x !== null).length}/${N - from} after warm-up`);
  const d = j.drawings, caps = { lines: 400, boxes: 400, labels: 400, polylines: 8, tables: 4 };
  const over = Object.entries(caps).filter(([k, c]) => (d[k] || 0) > c);
  crit(over.length === 0, `drawings alive at end ${JSON.stringify(d)} within caps ${JSON.stringify(caps)}`);
  console.log(`G4 ${name}: ${fail ? 'FAIL' : 'PASS'}`);
} else if (mode === 'ms') {
  const j = JSON.parse(fs.readFileSync(file, 'utf8'));
  const st = (j.results || []).find(r => r.mode === 'start');
  const lst = (k) => String(opt[k] || '').split(',').map(s => s.trim()).filter(Boolean);
  const strict = lst('strict'), tailOnly = lst('tail-only'), reported = lst('reported');
  const within = Number(opt.within), minAgree = Number(opt['min-agree'] ?? 0.98), name = opt.name || file;
  crit(!!st, `start-mode report present in ${file}`);
  crit(strict.length > 0 && Number.isFinite(within), `strict plots declared ${JSON.stringify(strict)}, 2H = ${opt.within}`);
  if (st) {
    console.log(`  tail ${st.tail} bars, skips ${JSON.stringify(st.skips)}, N ${st.N}; harness rule as run: min-agree ${st.min_agree}, converge-within ${st.converge_within}`);
    for (const run of st.runs) {
      for (const [cls, names] of [['strict', strict], ['tail-only', tailOnly], ['reported', reported]]) {
        for (const t of names) {
          const v = (run.signals || {})[t];
          if (!v || v.error) { crit(cls === 'reported', `skip ${run.skip} ${cls} ${JSON.stringify(t)}: ${v ? v.error : 'missing from the report'}`); continue; }
          const tailOk = v.tail_agree_pct >= 100 * minAgree, convOk = v.bars_to_converge <= within;
          const txt = `skip ${run.skip} ${cls} ${JSON.stringify(t)}: tail agreement ${v.tail_agree_pct} pct over ${v.tail_compared} bars (need >= ${100 * minAgree}), bars_to_converge ${v.bars_to_converge} (2H = ${within}), agreement over the run ${v.agree_pct} pct, mismatches ${v.mismatches}/${v.compared}`;
          if (cls === 'strict') crit(tailOk && convOk, txt);
          else if (cls === 'tail-only') crit(tailOk, txt + ' [R-31: tail gated, convergence reported]');
          else console.log(`  info  ${txt} [reported, not gated]`);
        }
      }
    }
  }
  console.log(`MS ${name}: ${fail ? 'FAIL' : 'PASS'}`);
} else {
  console.error('usage: gate_eval.mjs g1 VALIDATE.json FILE.pine | g4 RUN.json --core "A,B" --warmup last:K|K [--min-cover 0.95] [--name X] | ms START.json --strict "A" [--tail-only "B"] [--reported "C"] --within 2H [--min-agree 0.98]');
  process.exit(2);
}
process.exit(fail ? 1 : 0);
