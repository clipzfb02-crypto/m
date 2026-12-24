#!/usr/bin/env node
// reality_apex.mjs: the Pine-reality checks of BUILD_PLAN §1 ("added to G1/G3 at every step"; ARCH §5 scoping
// rules, §6.4, §16.2, §16.3). The validator, pynescript and PineTS do not catch these, and each one is a
// TradingView compile or runtime failure.
//
//   node apex/APEX_TESTS/phase5/reality_apex.mjs [--step K] [--base BASE.pine] [--max-show N] FILE.pine
//
// Checks:
//   RC-PLOT  plot-count budget <= 64 (docs writing_scripts/limitations.md "Plot limits"): plot 1, plotshape and
//            plotchar 1, plotarrow 1, plotbar and plotcandle 4, bgcolor and barcolor 1, alertcondition 1, plus 1
//            per non-constant colour argument (color / textcolor / colorup / colordown / wickcolor / bordercolor);
//            fill() counts 1 only when a colour argument is non-constant. A colour is constant when it is na, a
//            literal, color.<name>, color.new/color.rgb of constants, an input, or a global declared once from
//            such an expression and never reassigned; anything else counts as series (over-counting is the safe
//            side). Transient parity plots (title starting "PARITY") are listed by name and capped at 31 for
//            --step <= 11 or no --step, 42 for --step 12-19 and 0 for --step >= 20 (ARCH §16.2, §20.2 R-106;
//            BUILD_PLAN S12). Always blocking.
//   RC-GLOB  no reassignment (:=, +=, -=, *=, /=, %=) inside a function or method body of a variable that is not
//            declared in that function, nor of the function's own parameters (language/user_defined_functions.md
//            "Cannot modify global variables or parameters": the body "cannot use these operators to reassign
//            function parameters"; debugging.md; module scalars live as fields of a var state object, ARCH §5).
//            Field reassignment (obj.f := v) is allowed. Always blocking.
//   RC-HIST  history-dependent calls (ta.*, [] on a function's own locals or parameters, [] on a call result, or
//            a call to a function that contains one) appear only at global scope or inside function bodies,
//            never inside an if/for/while/switch block of the global scope (CW10003) and never inside §13 (the
//            engine) once "// §NN" section markers exist; literal history offsets on series other than `time`
//            stay <= 500 (max_bars_back = 500). A history-dependent call in a ternary branch or after and/or at
//            global scope is listed for review (lazy evaluation), not as a finding.
//   RC-COLL  every array.new* / matrix.new* / map.new* allocation states its maximum with a "cap N" comment on
//            the statement (N an integer, thousands separators allowed), N <= 100,000 elements (arrays,
//            matrices) or <= 50,000 pairs (maps) (limitations.md "Collections"; ARCH §6.4).
//   RC-DRAW  drawing x-coordinates (line.new, box.new, label.new, chart.point.from_index, the set_x/left/right
//            setters): a past x goes through f_x(...); a future x is bar_index + N with N <= 500. An x that cannot
//            be resolved to bar_index, bar_index + N, f_x(...), a getter of an existing drawing, or a variable
//            assigned only such values is listed for review. xloc.bar_time calls are skipped.
//
// Blocking: RC-PLOT and RC-GLOB always block. RC-HIST, RC-COLL and RC-DRAW block on lines the step adds or
// changes (new-file lines that `diff` reports against --base, the previous step's snapshot) and are reported on
// unchanged inherited lines; without --base, or with --step 20 or later (the S20 hardening step), they block
// everywhere.
// Exit: 0 = no blocking finding, 1 = a blocking finding, 2 = usage error.
// Limits: regex heuristics on lexed source (comments removed, string contents masked), joined continuation lines,
// indentation-based scopes; no type or qualifier resolution beyond the rules above. Review evidence, not proof.
import fs from 'node:fs';
import { execFileSync } from 'node:child_process';

const av = process.argv.slice(2); const opt = { maxShow: 25 }; let file = null;
for (let i = 0; i < av.length; i++) {
  const a = av[i];
  if (a === '--step') opt.step = Number(String(av[++i]).replace(/^S/, ''));
  else if (a === '--base') opt.base = av[++i];
  else if (a === '--max-show') opt.maxShow = Number(av[++i]);
  else if (a === '-h' || a === '--help') { usage(); }
  else if (a.startsWith('--')) { console.error(`unknown option ${a}`); usage(); }
  else file = a;
}
function usage() { console.error('usage: reality_apex.mjs [--step K] [--base BASE.pine] [--max-show N] FILE.pine'); process.exit(2); }
if (!file || !fs.existsSync(file)) usage();
if (opt.step !== undefined && !Number.isInteger(opt.step)) usage();
if (opt.base && !fs.existsSync(opt.base)) { console.error(`missing --base ${opt.base}`); process.exit(2); }

const ARR_LIMIT = 100000, MAP_LIMIT = 50000, PLOT_LIMIT = 64, FUTURE_LIMIT = 500, HIST_LIMIT = 500;
// The transient parity cap is step-dependent (BUILD_PLAN S12 L432; ARCH §16.2, §20.2 R-106): 31 through S11 and when
// no --step is given, 42 for S12-S19 (R-106 freed the budget of the removed signal plots), 0 from S20 (hardening
// removes every transient plot).
const PARITY_LIMIT = opt.step === undefined || opt.step <= 11 ? 31 : opt.step <= 19 ? 42 : 0;
const PARITY_WHY = opt.step === undefined ? 'no --step' : `step S${opt.step}`;

// ---- changed lines (diff-aware blocking) ----
let changed = null; // null = every line counts as changed (block everywhere)
if (opt.base && !(opt.step >= 20)) {
  let out = '';
  try { out = execFileSync('diff', ['--old-line-format=', '--unchanged-line-format=', '--new-line-format=%dn\n', opt.base, file], { encoding: 'utf8' }); }
  catch (e) { if (e.status === 1) out = e.stdout; else { console.error(`diff failed: ${e.message}`); process.exit(2); } }
  changed = new Set(out.split('\n').filter(Boolean).map(Number));
}

// ---- lexing: per physical line, code with string contents masked, the strings, and the comment ----
const raw = fs.readFileSync(file, 'utf8').split('\n');
const P = raw.map((s) => {
  let code = '', cmt = '', q = '', buf = ''; const strs = [];
  for (let i = 0; i < s.length; i++) {
    const c = s[i];
    if (q) {
      if (c === '\\') { buf += c + (s[i + 1] ?? ''); code += 'xx'; i++; continue; }
      if (c === q) { strs.push(buf); buf = ''; code += q; q = ''; continue; }
      buf += c; code += 'x'; continue;
    }
    if (c === '/' && s[i + 1] === '/') { cmt = s.slice(i + 2); break; }
    if (c === '"' || c === "'") { q = c; code += c; continue; }
    code += c;
  }
  if (q) strs.push(buf);
  return { code, cmt, strs };
});

// section markers ("// ... §NN Title" with only non-alphanumerics between // and §)
let curSec = -1, hasMarkers = false; const sec = [];
raw.forEach((s, i) => { const m = s.match(/^\/\/[^A-Za-z0-9]*§(\d\d)/); if (m) { curSec = Number(m[1]); hasMarkers = true; } sec[i] = curSec; });

// ---- logical lines (continuations: open brackets, or indentation not a multiple of 4) ----
const lead = (s) => s.match(/^[ \t]*/)[0].length;
const depthDelta = (s) => (s.match(/[([]/g) || []).length - (s.match(/[)\]]/g) || []).length;
const L = []; let depth = 0;
P.forEach((p, i) => {
  const isCode = p.code.trim() !== '';
  const cont = depth > 0 || (isCode && L.length > 0 && lead(p.code) % 4 !== 0);
  if (!isCode && depth === 0) return;
  if (!cont) L.push({ start: i, end: i, indent: lead(p.code), code: p.code.trim(), cmts: [p.cmt], strs: [...p.strs] });
  else { const l = L[L.length - 1]; l.end = i; l.code += ' ' + p.code.trim(); l.cmts.push(p.cmt); l.strs.push(...p.strs); }
  depth = Math.max(0, depth + depthDelta(p.code));
});

// ---- helpers ----
const IDENT = /[A-Za-z_][A-Za-z0-9_]*/;
function assignPos(s) { // first depth-0 assignment operator: { pos, op } or null
  let d = 0;
  for (let i = 0; i < s.length; i++) {
    const c = s[i];
    if (c === '(' || c === '[') d++; else if (c === ')' || c === ']') d--;
    else if (c === '=' && d === 0) {
      const nx = s[i + 1], pv = s[i - 1];
      if (nx === '=' || nx === '>') { i++; continue; }
      if (pv === '=' || pv === '<' || pv === '>' || pv === '!') continue;
      if (':+-*/%'.includes(pv)) return { pos: i - 1, op: pv + '=' };
      return { pos: i, op: '=' };
    }
  }
  return null;
}
function splitTop(s, sep = ',') { const out = []; let d = 0, cur = '';
  for (const c of s) { if (c === '(' || c === '[') d++; else if (c === ')' || c === ']') d--; if (c === sep && d === 0) { out.push(cur); cur = ''; continue; } cur += c; }
  out.push(cur); return out.map((x) => x.trim()); }
function callEnd(s, open) { let d = 0; for (let i = open; i < s.length; i++) { const c = s[i]; if (c === '(' || c === '[') d++; else if (c === ')' || c === ']') { d--; if (d === 0) return i; } } return s.length - 1; }
function callsIn(s, re) { // [{ name, args[], text, at }] for every match of re (must end with "(")
  const out = []; let m; const g = new RegExp(re.source, 'g');
  while ((m = g.exec(s))) {
    const open = m.index + m[0].length - 1, end = callEnd(s, open);
    const name = m[0].replace(/^[^A-Za-z_]/, '').replace(/[ \t]*\($/, '');
    out.push({ name, args: splitTop(s.slice(open + 1, end)), text: s.slice(m.index, end + 1), at: m.index });
  }
  return out;
}
function argOf(args, idx, name) { // positional idx (0-based) or named argument
  for (const a of args) { const m = a.match(/^([A-Za-z_][A-Za-z0-9_]*)\s*=(?!=)\s*(.*)$/s); if (m && m[1] === name) return m[2]; }
  const pos = args.filter((a) => !/^[A-Za-z_][A-Za-z0-9_]*\s*=(?!=)/.test(a));
  return pos[idx];
}
const lhsName = (lhs) => { const m = lhs.trim().match(/([A-Za-z_][A-Za-z0-9_]*)$/); return m ? m[1] : null; };
const fileLine = (l) => l.start + 1;
const snip = (i) => { const s = raw[i].trim(); return s.length > 110 ? s.slice(0, 107) + '...' : s; };

// ---- scopes: top-level statement kinds, functions, globals ----
const FUNC_RE = /^(?:method\s+)?(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*\((.*)\)\s*=>\s*(.*)$/s;
const fns = []; // { name, params[], start, bodyLines[], locals:Set, hist }
const globals = new Map(); // name -> { decls: [{rhs, isVar, isConst}], reassigned: bool }
let top = null;
for (const l of L) {
  if (l.indent === 0) {
    const m = l.code.match(FUNC_RE);
    if (m && !/^(if|for|while|switch|var|varip|const|type|enum)\b/.test(l.code)) {
      const params = splitTop(m[2]).map((p) => lhsName(p.split(/=(?!=)/)[0])).filter(Boolean);
      top = { kind: 'func', fn: { name: m[1], params, start: l.start, body: m[3].trim() ? [{ ...l, code: m[3].trim(), single: true }] : [], locals: new Set(params), declared: new Set() } };
      fns.push(top.fn); l.ctx = { kind: 'funcdef', fn: top.fn }; continue;
    }
    if (/^(type|enum)\s/.test(l.code)) { top = { kind: 'type' }; l.ctx = { kind: 'type' }; continue; }
    top = { kind: /^(if|for|while|switch)\b/.test(l.code) ? 'block' : 'stmt' };
    l.ctx = { kind: 'global' };
    const tl = l.code; const ap = assignPos(tl);
    if (tl.startsWith('[') && ap && ap.op === '=') {
      for (const n of splitTop(tl.slice(1, tl.slice(0, ap.pos).lastIndexOf(']')))) { const nm = lhsName(n); if (nm) addGlobal(nm, null, false, false); }
    } else if (ap && ap.op === '=') {
      const lhs = tl.slice(0, ap.pos); const nm = lhsName(lhs);
      if (nm && !/^(if|for|while|switch)\b/.test(tl)) addGlobal(nm, tl.slice(ap.pos + 1).trim(), /^(var|varip)\b/.test(lhs.trim()), /^const\b/.test(lhs.trim()));
    } else if (ap) { const nm = lhsName(tl.slice(0, ap.pos)); if (nm && globals.has(nm)) globals.get(nm).reassigned = true; }
    // a block-valued declaration (x = if / switch) opens a local block too (addGlobal sets its owner)
    if (ap && top.kind !== 'block' && /^(if|switch)\b/.test(tl.slice(ap.pos + ap.op.length).trim())) top = { kind: 'block' };
    continue;
  }
  if (!top || top.kind === 'stmt') { l.ctx = { kind: 'global' }; continue; }
  if (top.kind === 'type') { l.ctx = { kind: 'type' }; continue; }
  if (top.kind === 'func') { top.fn.body.push(l); l.ctx = { kind: 'func', fn: top.fn }; continue; }
  l.ctx = { kind: 'gblock' };
  if (top.owner) top.owner.body.push(l); // body line of a block-valued global declaration (x = switch / if)
  const ap = assignPos(l.code); // reassignment of a global inside a global block marks it non-constant
  if (ap && ap.op !== '=') { const nm = lhsName(l.code.slice(0, ap.pos)); if (nm && globals.has(nm)) globals.get(nm).reassigned = true; }
}
function addGlobal(name, rhs, isVar, isConst) {
  if (!globals.has(name)) globals.set(name, { decls: [], reassigned: false });
  const d = { rhs, isVar, isConst, body: [] }; globals.get(name).decls.push(d);
  if (rhs && /^(if|switch)\b/.test(rhs)) top = { kind: 'block', owner: d };
}

// function locals: parameters, declarations, loop variables, tuple names
for (const f of fns) for (const l of f.body) {
  const c = l.code; let m;
  if ((m = c.match(/^for\s+\[\s*([A-Za-z_]\w*)\s*,\s*([A-Za-z_]\w*)\s*\]\s+in\b/))) { f.locals.add(m[1]); f.locals.add(m[2]); f.declared.add(m[1]); f.declared.add(m[2]); }
  else if ((m = c.match(/^for\s+([A-Za-z_]\w*)\s*(=|in\b)/))) { f.locals.add(m[1]); f.declared.add(m[1]); }
  const ap = assignPos(c);
  if (ap && ap.op === '=') {
    if (c.startsWith('[')) for (const n of splitTop(c.slice(1, c.slice(0, ap.pos).lastIndexOf(']')))) { const nm = lhsName(n); if (nm) { f.locals.add(nm); f.declared.add(nm); } }
    else { const nm = lhsName(c.slice(0, ap.pos)); if (nm && !/[.\]]\s*$/.test(c.slice(0, ap.pos).trim().slice(0, -nm.length))) { f.locals.add(nm); f.declared.add(nm); } }
  }
}

// ---- findings ----
const F = {}; const REV = {}; const MODEBLOCK = {};
const CHECKS = ['RC-PLOT', 'RC-GLOB', 'RC-HIST', 'RC-COLL', 'RC-DRAW'];
for (const c of CHECKS) { F[c] = []; REV[c] = []; }
const isBlocking = (check, line) => (check === 'RC-PLOT' || check === 'RC-GLOB') ? true : (changed === null || changed.has(line + 1));
function find(check, line, msg) { F[check].push({ line, msg, block: isBlocking(check, line) }); }
function review(check, line, msg) { REV[check].push({ line, msg }); }

// RC-GLOB
for (const f of fns) for (const l of f.body) {
  if (l.single) continue;
  const m = l.code.match(/^([A-Za-z_][A-Za-z0-9_]*)\s*(:=|\+=|-=|\*=|\/=|%=)/);
  if (m && f.params.includes(m[1]) && !f.declared.has(m[1])) {
    find('RC-GLOB', l.start, `${f.name}() reassigns its parameter "${m[1]}" with ${m[2]} (functions cannot reassign their parameters; copy it to a local first)`);
    continue;
  }
  if (!m || f.locals.has(m[1])) continue;
  find('RC-GLOB', l.start, globals.has(m[1]) ? `${f.name}() reassigns global "${m[1]}" with ${m[2]} (functions cannot reassign globals; use a field of a var state object)`
    : `${f.name}() reassigns "${m[1]}", which is declared neither in the function nor at global scope`);
}

// RC-PLOT
const BUILTIN_SERIES = /^(open|high|low|close|volume|time|time_close|time_tradingday|bar_index|hl2|hlc3|ohlc4|hlcc4|timenow|dayofweek|dayofmonth|hour|minute|second|month|year|weekofyear|barstate\.\w+|ta\.\w+|last_bar_index|last_bar_time)$/;
const CONST_NS = /^(color|display|location|shape|size|plot|line|label|xloc|yloc|extend|position|text|font|format|hline|order|alert|barmerge|currency|scale|dividends|earnings|splits|session|adjustment|backadjustment|settlement_as_close|math\.(pi|e|phi|rphi))\b/;
const SAFE_CALLS = /^(color\.new|color\.rgb|input|input\.(color|bool|int|float|string|source|timeframe|session|symbol|price|time|text_area|enum)|math\.(min|max|abs|round))$/;
function isSeries(expr, seen = new Set()) {
  if (expr === undefined || expr === null) return false;
  const e = expr.trim(); if (e === '' || e === 'na') return false;
  for (const c of callsIn(e, /(^|[^A-Za-z0-9_.])[A-Za-z_][A-Za-z0-9_.]*\s*\(/)) if (!SAFE_CALLS.test(c.name)) return true;
  const masked = e.replace(/#[0-9A-Fa-f]{6,8}\b/g, ' ').replace(/(["'])x*\1/g, ' ');
  const ids = [];
  for (const m of masked.matchAll(/[A-Za-z_][A-Za-z0-9_.]*/g)) { // whole tokens; skip call names and named-argument names
    if (m.index > 0 && /[A-Za-z0-9_.]/.test(masked[m.index - 1])) continue;
    const rest = masked.slice(m.index + m[0].length);
    if (/^\s*\(/.test(rest) || /^\s*=(?![=>])/.test(rest)) continue;
    ids.push(m[0]);
  }
  for (const id of ids) {
    if (/^(and|or|not|true|false|na|if|else)$/.test(id) || /^\d/.test(id)) continue;
    if (CONST_NS.test(id) || /^(syminfo|timeframe)\./.test(id) || SAFE_CALLS.test(id)) continue;
    if (BUILTIN_SERIES.test(id)) return true;
    const g = globals.get(id.split('.')[0]);
    if (!g) return true; // a local or unknown name: series (safe side)
    if (g.reassigned || g.decls.length !== 1 || g.decls[0].isVar || g.decls[0].rhs === null) return true;
    if (seen.has(id)) continue; seen.add(id);
    const d = g.decls[0];
    if (/^if\b/.test(d.rhs)) return true;
    if (/^switch\b/.test(d.rhs)) { if (switchSeries(d, seen)) return true; continue; }
    if (!d.isConst && isSeries(d.rhs, seen)) return true;
  }
  return false;
}
// x = switch subject / one "case => value" line per case: series if the subject, a case or a value is series,
// or a case body spans several lines (not evaluated: safe side)
function switchSeries(d, seen) {
  if (isSeries(d.rhs.replace(/^switch\b/, ''), seen)) return true;
  if (!d.body.length) return true;
  const ind = d.body[0].indent;
  for (const l of d.body) {
    if (l.indent !== ind) return true;
    let dd = 0, at = -1;
    for (let i = 0; i < l.code.length - 1; i++) { const c = l.code[i]; if (c === '(' || c === '[') dd++; else if (c === ')' || c === ']') dd--; else if (dd === 0 && c === '=' && l.code[i + 1] === '>') { at = i; break; } }
    if (at < 0) return true;
    if (isSeries(l.code.slice(0, at), seen) || isSeries(l.code.slice(at + 2), seen)) return true;
  }
  return false;
}
// upper bound of an integer global: a literal, a const literal, or an input.int with maxval (else null)
function boundOf(id) {
  const g = globals.get(id); if (!g || g.reassigned || g.decls.length !== 1 || g.decls[0].isVar || !g.decls[0].rhs) return null;
  const r = g.decls[0].rhs; let m;
  if ((m = r.match(/^(\d+)$/))) return Number(m[1]);
  if (/^input\.int\s*\(/.test(r)) { const c = callsIn(r, /^input\.int\s*\(/)[0]; const mv = c && argOf(c.args, -1, 'maxval'); return mv && /^\d+$/.test(mv.trim()) ? Number(mv) : null; }
  return null;
}
// true when a ?: branch or an and/or operand encloses position pos of statement s (lazy or conditional evaluation)
function condAt(s, pos) {
  let d = 0; const marks = [];
  for (let i = 0; i < pos; i++) {
    const c = s[i];
    if (c === '(' || c === '[') d++;
    else if (c === ')' || c === ']') { d--; while (marks.length && marks[marks.length - 1] > d) marks.pop(); }
    else if (c === '?' || (/[ (]/.test(s[i - 1] ?? ' ') && /^(and|or)\b/.test(s.slice(i)))) marks.push(d);
  }
  return marks.length > 0;
}
const PLOT_RULES = { // base count, colour arguments [positional index, name]
  plot: [1, [[2, 'color']]], plotshape: [1, [[4, 'color'], [7, 'textcolor']]], plotchar: [1, [[4, 'color'], [7, 'textcolor']]],
  plotarrow: [1, [[2, 'colorup'], [3, 'colordown']]], plotbar: [4, [[5, 'color']]],
  plotcandle: [4, [[5, 'color'], [6, 'wickcolor'], [9, 'bordercolor']]], bgcolor: [1, []], barcolor: [1, []], alertcondition: [1, []],
};
let plotTotal = 0; const plotRows = []; const parity = [];
for (const l of L) {
  for (const c of callsIn(l.code, /(^|[^A-Za-z0-9_.])(plot|plotshape|plotchar|plotarrow|plotbar|plotcandle|bgcolor|barcolor|fill|alertcondition)\s*\(/)) {
    let n;
    if (c.name === 'fill') {
      const cols = ['color', 'top_color', 'bottom_color'].map((k) => argOf(c.args, -1, k)).filter((x) => x !== undefined);
      if (cols.length === 0) { const third = c.args[2]; if (third !== undefined && !/^[A-Za-z_]\w*\s*=/.test(third)) cols.push(third); if (c.args.length >= 6) cols.push(c.args[4], c.args[5]); }
      n = cols.some((x) => isSeries(x)) ? 1 : 0;
    } else {
      const [base, cols] = PLOT_RULES[c.name]; n = base;
      for (const [idx, nm] of cols) if (isSeries(argOf(c.args, idx, nm))) n++;
    }
    const titleIdx = { plot: 1, plotshape: 1, plotchar: 1, plotarrow: 1, plotbar: 4, plotcandle: 4, alertcondition: 1 }[c.name];
    const tArg = titleIdx === undefined ? argOf(c.args, -1, 'title') : argOf(c.args, titleIdx, 'title');
    let title = '';
    if (tArg && /^(["'])x*\1$/.test(tArg.trim())) { // masked literal: recover its text from the statement's strings
      const before = l.code.slice(0, c.at + c.text.indexOf(tArg.trim())).match(/(["'])x*\1/g) || [];
      title = l.strs[before.length] ?? '';
    } else if (tArg) title = `<${tArg.trim().slice(0, 30)}>`;
    plotTotal += n; plotRows.push({ line: l.start, name: c.name, n, title });
    if (/^PARITY/.test(title)) parity.push({ line: l.start, title, n });
    if (l.ctx && l.ctx.kind !== 'global') find('RC-PLOT', l.start, `${c.name}() outside the global scope (plots must be global)`);
  }
}
if (plotTotal > PLOT_LIMIT) find('RC-PLOT', L.length ? L[0].start : 0, `plot counts ${plotTotal} > ${PLOT_LIMIT}`);
if (parity.length > PARITY_LIMIT) find('RC-PLOT', parity[0].line, `transient parity plots ${parity.length} > ${PARITY_LIMIT} (limit for ${PARITY_WHY}; ARCH §16.2, R-106)`);

// RC-HIST
const TA = /(^|[^A-Za-z0-9_.])ta\.[a-z_0-9]+\s*\(/;
for (const f of fns) f.hist = f.body.some((l) => TA.test(l.code) || /\)\s*\[/.test(l.code) ||
  [...l.code.matchAll(/([A-Za-z_][A-Za-z0-9_]*)\s*\[/g)].some((m) => f.locals.has(m[1]) && !/[.A-Za-z0-9_]$/.test(l.code.slice(0, m.index))));
for (let changedFn = true; changedFn;) { changedFn = false;
  for (const f of fns) if (!f.hist && f.body.some((l) => fns.some((g) => g.hist && g !== f && new RegExp(`(^|[^A-Za-z0-9_.])${g.name}\\s*\\(|\\.${g.name}\\s*\\(`).test(l.code)))) { f.hist = true; changedFn = true; } }
const histFns = fns.filter((f) => f.hist);
const histCallRe = histFns.length ? new RegExp(`(^|[^A-Za-z0-9_.])(${histFns.map((f) => f.name).join('|')})\\s*\\(`) : null;
for (const l of L) {
  if (!l.ctx || l.ctx.kind === 'type' || l.ctx.kind === 'funcdef' || l.ctx.kind === 'func') {
    if (l.ctx && (l.ctx.kind === 'func' || l.ctx.kind === 'funcdef') && hasMarkers && sec[l.start] === 13 && (TA.test(l.code))) find('RC-HIST', l.start, 'ta.* inside §13 (engine)');
  } else {
    const hits = [...l.code.matchAll(new RegExp(TA.source, 'g'))].map((m) => ({ at: m.index, what: 'ta.* call' }));
    if (histCallRe) for (const m of l.code.matchAll(new RegExp(histCallRe.source, 'g'))) hits.push({ at: m.index, what: `call to history-dependent ${m[2]}()` });
    if (hits.length) {
      const what = hits[0].what;
      if (l.ctx.kind === 'gblock') find('RC-HIST', l.start, `${what} inside a local block of the global scope (CW10003)`);
      else if (hasMarkers && sec[l.start] === 13) find('RC-HIST', l.start, `${what} inside §13 (engine)`);
      else { const h = hits.find((x) => condAt(l.code, x.at)); if (h) review('RC-HIST', l.start, `${h.what} inside a ?: branch or an and/or operand (lazy evaluation); confirm it is evaluated on every bar`); }
    }
  }
  for (const m of l.code.matchAll(/([A-Za-z_][A-Za-z0-9_.]*|\))\s*\[\s*(\d+)\s*\]/g)) {
    if (Number(m[2]) > HIST_LIMIT && m[1] !== 'time') find('RC-HIST', l.start, `history offset ${m[1]}[${m[2]}] > ${HIST_LIMIT} (max_bars_back = 500)`);
  }
}

// RC-COLL
for (const l of L) {
  const allocs = callsIn(l.code, /(^|[^A-Za-z0-9_.])(array\.new(<[^>]*>|_[a-z]+)?|matrix\.new(<[^>]*>|_[a-z]+)?|map\.new<[^>]*>)\s*\(/);
  if (!allocs.length) continue;
  const caps = l.cmts.map((c) => c.match(/\bcap\s+([0-9][0-9,]*)/)).filter(Boolean).map((m) => Number(m[1].replace(/,/g, '')));
  const isMap = allocs.some((a) => a.name.startsWith('map.')); const lim = isMap ? MAP_LIMIT : ARR_LIMIT;
  if (!caps.length) find('RC-COLL', l.start, `${allocs[0].name.replace(/<.*/, '')} without a stated maximum ("// cap N")`);
  else if (Math.max(...caps) > lim) find('RC-COLL', l.start, `stated cap ${Math.max(...caps)} > ${lim} (${isMap ? 'map pairs' : 'collection elements'})`);
}

// RC-DRAW
function xKind(expr, scopeFn, seen = new Set()) { // 'ok' | 'past' | 'far:<n>' | 'unknown'
  const e = (expr || '').trim();
  if (/^f_x\s*\(/.test(e) && callEnd(e, e.indexOf('(')) === e.length - 1) return 'ok';
  if (e === 'bar_index') return 'ok';
  let m;
  if ((m = e.match(/^bar_index\s*\+\s*(\d+)$/))) return Number(m[1]) <= FUTURE_LIMIT ? 'ok' : `far:${m[1]}`;
  if ((m = e.match(/^bar_index\s*\+\s*([A-Za-z_][A-Za-z0-9_]*)$/))) { const b = boundOf(m[1]); if (b !== null) return b <= FUTURE_LIMIT ? 'ok' : `far:${b}`; }
  if (/^bar_index\s*-/.test(e)) return 'past';
  if (/^(line|box|label)\.get_(x1|x2|left|right|x)\s*\(/.test(e) || /\.get_(x1|x2|left|right|x)\s*\(\s*\)$/.test(e)) return 'ok';
  if ((m = e.match(/^math\.(min|max)\s*\((.*)\)$/s)) && callEnd(e, e.indexOf('(')) === e.length - 1) return worst(splitTop(m[2]).map((a) => xKind(a, scopeFn, seen)));
  if (/^\(.*\)$/s.test(e) && callEnd(e, 0) === e.length - 1) return xKind(e.slice(1, -1), scopeFn, seen);
  if ((m = e.match(/^[^?]+\?(.*)$/s))) { const br = splitTop(m[1], ':'); if (br.length === 2) return worst(br.map((a) => xKind(a, scopeFn, seen))); }
  if (/^[A-Za-z_][A-Za-z0-9_]*$/.test(e) && !seen.has(e)) {
    seen.add(e); const rhs = [];
    const scan = (lines) => { for (const l of lines) { const ap = assignPos(l.code); if (ap && lhsName(l.code.slice(0, ap.pos)) === e && (ap.op === '=' || ap.op === ':=')) rhs.push(l.code.slice(ap.pos + ap.op.length).trim()); } };
    if (scopeFn && scopeFn.locals.has(e)) scan(scopeFn.body); else scan(L.filter((l) => l.ctx && (l.ctx.kind === 'global' || l.ctx.kind === 'gblock')));
    if (rhs.length) return worst(rhs.map((r) => /^(if|switch)\b/.test(r) ? 'unknown' : xKind(r, scopeFn, seen)));
  }
  return 'unknown';
}
function worst(ks) { return ks.find((k) => k === 'past') || ks.find((k) => k.startsWith('far')) || ks.find((k) => k === 'unknown') || 'ok'; }
const DRAW_RE = /(^|[^A-Za-z0-9_])(line\.new|box\.new|label\.new|chart\.point\.from_index|(?:line|box|label)?\.?set_(?:x1|x2|x|left|right|xy1|xy2|xy|lefttop|rightbottom))\s*\(/;
for (const l of L) {
  for (const c of callsIn(l.code, DRAW_RE)) {
    if (/xloc\.bar_time/.test(c.text)) continue;
    const nm = c.name.replace(/^\./, ''); const nsSetter = /^(line|box|label)\.set_/.test(nm); const mSetter = !nsSetter && /^set_|\.set_/.test(nm);
    const xs = [];
    if (nm === 'line.new') { if (c.args.length >= 4) xs.push(argOf(c.args, 0, 'x1'), argOf(c.args, 2, 'x2')); }
    else if (nm === 'box.new') { if (c.args.length >= 4) xs.push(argOf(c.args, 0, 'left'), argOf(c.args, 2, 'right')); }
    else if (nm === 'label.new') { if (c.args.length >= 3 || !/^[A-Za-z_][\w.]*$/.test(c.args[0] || '')) xs.push(argOf(c.args, 0, 'x')); }
    else if (nm === 'chart.point.from_index') xs.push(argOf(c.args, 0, 'index'));
    else xs.push(c.args[nsSetter ? 1 : 0]);
    for (const x of xs) {
      if (x === undefined) continue;
      const k = xKind(x, l.ctx && l.ctx.fn);
      if (k === 'past') find('RC-DRAW', l.start, `${nm}: past x "${x.slice(0, 40)}" not clamped by f_x()`);
      else if (k.startsWith('far')) find('RC-DRAW', l.start, `${nm}: future x "${x.slice(0, 40)}" beyond bar_index + ${FUTURE_LIMIT}`);
      else if (k === 'unknown') review('RC-DRAW', l.start, `${nm}: x "${x.slice(0, 50)}" not resolved to bar_index (+ N <= 500), f_x() or a getter; confirm by review`);
    }
  }
}

// ---- report ----
console.log(`Pine-reality checks (BUILD_PLAN §1) on ${file}${opt.step !== undefined ? ` (step S${opt.step})` : ''}`);
console.log(`  section markers: ${hasMarkers ? 'present' : 'none yet'} | logical lines: ${L.length} | functions/methods: ${fns.length} (${histFns.length} history-dependent${histFns.length ? ': ' + histFns.map((f) => f.name).join(', ') : ''}) | globals: ${globals.size}`);
console.log(`  diff-aware blocking: ${changed === null ? 'off (every line blocks)' : `on, ${changed.size} new/changed line(s) vs ${opt.base}`}`);
console.log(`  plot counts: ${plotTotal} of ${PLOT_LIMIT} (${plotRows.length} calls; ${plotRows.filter((r) => r.n > 1 && !['plotbar', 'plotcandle'].includes(r.name)).length} with a series colour) | transient parity plots: ${parity.length} of ${PARITY_LIMIT} (limit for ${PARITY_WHY})${parity.length ? ' :: ' + parity.map((p) => p.title).join(', ') : ''}`);
let fail = 0;
for (const c of CHECKS) {
  const nb = F[c].filter((x) => x.block).length, nr = F[c].length - nb;
  if (nb) fail = 1;
  console.log(`  ${c.padEnd(8)} ${String(F[c].length).padStart(4)} finding(s): ${nb} blocking, ${nr} reported (inherited lines) | ${REV[c].length} review item(s)  ${nb ? 'FAIL' : 'pass'}`);
}
for (const c of CHECKS) {
  if (!F[c].length) continue;
  const rows = [...F[c]].sort((a, b) => (b.block - a.block) || (a.line - b.line));
  console.log(`--- ${c}: ${F[c].length} finding(s)${rows.length > opt.maxShow ? `, first ${opt.maxShow} shown (blocking first)` : ''}`);
  for (const r of rows.slice(0, opt.maxShow)) console.log(`  L${r.line + 1} [${r.block ? 'BLOCK' : 'report'}]: ${r.msg}\n        > ${snip(r.line)}`);
}
const nrev = CHECKS.reduce((s, c) => s + REV[c].length, 0);
if (nrev) {
  console.log(`--- review items (not findings): ${nrev}${nrev > opt.maxShow ? `, first ${opt.maxShow} shown` : ''}`);
  CHECKS.flatMap((c) => REV[c].map((r) => ({ c, ...r }))).slice(0, opt.maxShow).forEach((r) => console.log(`  ${r.c} L${r.line + 1}: ${r.msg}`));
}
console.log(`plot rows: ${plotRows.map((r) => `L${r.line + 1} ${r.name}=${r.n}`).join(', ')}`);
console.log(`RESULT: ${fail ? 'FAIL (a blocking check has findings)' : 'PASS (no blocking finding)'}`);
process.exit(fail);
