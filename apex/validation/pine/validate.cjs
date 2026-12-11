#!/usr/bin/env node
'use strict';
// validate.cjs: static checks for Pine Script v6 files, run offline.
//
//   node validate.cjs [--json OUT.json] [--strict] [--no-lints] [--quiet] FILE.pine [FILE.pine ...]
//
// Layer 1: pinescript-v6-validator (independent line-based checker; NOT TradingView's compiler).
//          Severity 0 = error (will not compile, per the validator), 1 = warning, 2+ = info.
// Layer 2: APEX lints (regex heuristics written for this project, see ../../research/OFFLINE_TOOLCHAIN.md):
//   APX1 error   a global variable or a parameter reassigned (:=, +=, ...) inside a user function: a TradingView
//                compile error that both the validator 0.4.3 and PineTS miss (legacy XAUUSD f_killLines, lines
//                731-746). Parameters since the R10 second pass; single-line bodies (`f(x) => x := 1`) since the third.
//   APX2 warning a ta.* / request.* call, or (R10 third pass) a call to a user function or method whose body uses
//                ta.* / request.* or the [] history operator (directly or through another such function), in the right
//                operand of `and` / `or`: v6 evaluates and/or lazily, so the call is skipped on some bars and its
//                history gets gaps (TradingView warns with CW10003).
//   APX3 error   request.security(..., lookahead_on) whose expression, or any element of a tuple expression, has no
//                [n>=1] history offset: future leak on historical bars. An offset held in a variable (`high[n]`) is a
//                warning, not an error (R10 third pass). When an element is a user-function call, the
//                function's return line (its last top-level line) is checked: warning if a returned element has no
//                visible [n>=1] offset, info (review needed) if every one has. If the return line cannot be located,
//                the body rule applies (warning if no offset in the body, info otherwise). Not seen: a mixed
//                expression with one offset term (close[1] + high), or `f() + close` (judged by f alone).
//   APX4 info    constructs whose behaviour cannot be reproduced offline (varip, barstate.isrealtime, timenow,
//                alert(), calc_on_every_tick, ...): Phase 6 must mark their realtime tests NOT RUN or approximate.
//   APX5 info    constructs on the PineTS 0.13.1 runtime-parity register (probed divergences from documented
//                TradingView semantics): PineTS results that depend on them must be triaged, not trusted. Includes
//                R-13 (time_close(tf), negative bars_back, intraday time()/timeframe.change() grids) since R10.
//   APX6 warning a plot/plotshape/bgcolor/... displayed with a negative offset: the value is shown before the bar
//                that computed it (back-dating a pivot or signal).
//   APX7 warning request.security(...) with lookahead_off (explicit, default, or a non-literal lookahead argument) on
//                another timeframe: realtime values come from the forming HTF bar and repaint after a reload, even with
//                expr[1] (concepts docs: the only recommended non-repainting form is expr[1] + lookahead_on). The
//                reference manual's barstate.isrealtime index switch is flagged too (not testable offline, R-4). The
//                prefix test cannot always see this (OFFLINE_TOOLCHAIN.md §4.3), so this is the mode-independent guard.
// Lints are heuristics: they can miss cases and can raise false positives. Suppress one on a line with
// `// apex-ignore: APX2` (or `// apex-ignore` for all). Validator findings use the validator's `// pine-ignore`.
//
// Exit code: 1 if any error (validator severity 0 or an APX error), else 0. --strict also fails on warnings.
// R10 red-team review (2026-12-03, second and third passes 2026-12-04): fixes are marked "R10" in the code; see
// OFFLINE_TOOLCHAIN.md, "Red-team review (R10)".

const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

let validatePineScript, validatorVersion = 'unavailable';
try {
  ({ validatePineScript } = require('pinescript-v6-validator'));
  validatorVersion = require('pinescript-v6-validator/package.json').version;
} catch (e) {
  console.error('pinescript-v6-validator is not installed. Run: npm install --no-save pinescript-v6-validator@0.4.3 pinets@0.13.1');
  process.exit(2);
}

const SEV = ['ERR', 'WARN', 'INFO', 'HINT'];

// ------------------------------------------------------------------------------------------------
// Source preprocessing: blank comments and string contents (keep line/column positions).
// ------------------------------------------------------------------------------------------------
// keepStrings = true blanks comments only (used by checks that must read string literals, e.g. a "W" timeframe).
function blank(src, { keepStrings = false } = {}) {
  const out = [];
  for (const line of src.split('\n')) {
    let s = '', inStr = null;
    for (let i = 0; i < line.length; i++) {
      const ch = line[i];
      if (inStr) {
        if (ch === '\\') { s += keepStrings ? line.slice(i, i + 2) : '  '; i++; continue; }
        if (ch === inStr) { inStr = null; s += ch; } else s += keepStrings ? ch : ' ';
        continue;
      }
      if (ch === '"' || ch === "'") { inStr = ch; s += ch; continue; }
      if (ch === '/' && line[i + 1] === '/') { s += ' '.repeat(line.length - i); break; }
      s += ch;
    }
    out.push(s);
  }
  return out;
}
const indentOf = (l) => l.length - l.trimStart().length;
const IDENT = '[A-Za-z_][A-Za-z0-9_]*';
const TYPE_PREFIX = `(?:(?:var|varip|const|simple|series)\\s+)*(?:(?:int|float|bool|string|color|line|label|box|table|linefill|polyline|chart\\.point|${IDENT}(?:\\.${IDENT})?)(?:<[^>]*>)?(?:\\[\\])?\\s+)?`;
const DECL_RE = new RegExp(`^\\s*${TYPE_PREFIX}(${IDENT})\\s*=(?!=)`);
const TUPLE_DECL_RE = /^\s*\[([^\]]+)\]\s*=(?!=)/;
const REASSIGN_RE = new RegExp(`(?:^|[^.\\w])(${IDENT})\\s*(:=|\\+=|-=|\\*=|/=|%=)`, 'g');
const FUNC_START_RE = new RegExp(`^(?:export\\s+)?(?:method\\s+)?(${IDENT})\\s*\\(`);
// Function header `name(params) => body` at column 0. The parameter list is matched with balanced parentheses, so
// default values that contain calls (`f(len = math.max(1, 2)) =>`) are recognised (R10: a [^)]* regex missed them).
// Returns [line, name, params, bodyOnSameLine] or null.
function funcHeader(l) {
  const m = FUNC_START_RE.exec(l);
  if (!m) return null;
  let depth = 1, k = m[0].length;
  while (k < l.length && depth > 0) { if (l[k] === '(') depth++; else if (l[k] === ')') depth--; k++; }
  if (depth !== 0) return null;
  const rest = /^\s*=>\s*(.*)$/.exec(l.slice(k));
  return rest ? [l, m[1], l.slice(m[0].length, k - 1), rest[1]] : null;
}

function suppressed(rawLine, id) {
  const m = /\/\/\s*apex-ignore(?::\s*([A-Z0-9, ]+))?/.exec(rawLine || '');
  if (!m) return false;
  if (!m[1]) return true;
  return m[1].split(',').map(s => s.trim()).includes(id);
}

// ------------------------------------------------------------------------------------------------
// APX1: global reassignment inside a function body
// ------------------------------------------------------------------------------------------------
function lintGlobalReassign(lines, raw) {
  const findings = [];
  const globals = new Set();
  // pass 1: top-level declarations (column 0, outside function bodies)
  let inFunc = false;
  for (let i = 0; i < lines.length; i++) {
    const l = lines[i];
    if (!l.trim()) continue;
    if (indentOf(l) === 0) {
      const fh = funcHeader(l);
      inFunc = !!fh && fh[3].trim() === '';
      if (fh) continue;
      if (/^(type|enum|import|indicator|strategy|library)\b/.test(l)) continue;
      const d = DECL_RE.exec(l); if (d) globals.add(d[1]);
      const t = TUPLE_DECL_RE.exec(l); if (t) t[1].split(',').map(s => s.trim()).filter(Boolean).forEach(n => globals.add(n));
    }
  }
  // pass 2: function bodies
  for (let i = 0; i < lines.length; i++) {
    const fh = indentOf(lines[i]) === 0 ? funcHeader(lines[i]) : null;
    if (!fh) continue;
    // Parameters may not be reassigned either [doc: jabez language/user_defined_functions.md:1042-1044, "Cannot modify
    // global variables or parameters"; mmmy language/user-defined-functions.md:32]. R10: before, parameters were treated
    // as ordinary locals, so `f(int n) =>⏎    n := n + 1` passed both this lint and the validator 0.4.3.
    const params = new Set(splitArgs(fh[2]).map(p => p.split('=')[0].trim().split(/\s+/).pop()).filter(Boolean));
    const locals = new Set();
    const check = (l, lineNo, colBase, rawLine) => {
      REASSIGN_RE.lastIndex = 0; let m;
      while ((m = REASSIGN_RE.exec(l))) {
        const name = m[1];
        if (locals.has(name) || suppressed(rawLine, 'APX1')) continue;
        if (params.has(name)) {
          findings.push({ id: 'APX1', severity: 0, line: lineNo + 1, column: colBase + m.index + 1, message: `parameter '${name}' is reassigned with '${m[2]}' inside function '${fh[1]}'. TradingView rejects this (a function cannot modify its parameters); copy it into a local variable first.` });
        } else if (globals.has(name)) {
          findings.push({ id: 'APX1', severity: 0, line: lineNo + 1, column: colBase + m.index + 1, message: `global '${name}' is reassigned with '${m[2]}' inside function '${fh[1]}' (declared at global scope). TradingView rejects this ("cannot modify global variable in function"); pass it as a parameter, use a UDT field, or return the value.` });
        }
      }
    };
    // R10 third pass: a single-line body (`f() => counter := 0`, `f(x) => x := x + 1`) was skipped entirely, although
    // the second form was documented as caught. The text after `=>` is now checked the same way.
    if (fh[3].trim() !== '') { check(fh[3], i, lines[i].length - fh[3].length, raw[i]); continue; }
    for (let j = i + 1; j < lines.length; j++) {
      const l = lines[j];
      if (!l.trim()) continue;
      if (indentOf(l) === 0) break;
      const d = DECL_RE.exec(l); if (d) locals.add(d[1]);
      const t = TUPLE_DECL_RE.exec(l); if (t) t[1].split(',').map(s => s.trim()).forEach(n => locals.add(n));
      const fo = new RegExp(`^\\s*for\\s+(?:\\[\\s*(${IDENT})\\s*,\\s*(${IDENT})\\s*\\]|(${IDENT}))`).exec(l);
      if (fo) [fo[1], fo[2], fo[3]].filter(Boolean).forEach(n => locals.add(n));
      check(l, j, 0, raw[j]);
    }
  }
  return findings;
}

// ------------------------------------------------------------------------------------------------
// Logical lines (join continuation lines: a line is continued while parentheses/brackets are open, or when the next
// line is wrapped Pine-style, i.e. indented by a width that is not a multiple of four [doc: writing_scripts/
// style_guide.md:206-214]. R10 added the second rule: `c = a and⏎     ta.crossover(x, y)` was missed by APX2.)
// ------------------------------------------------------------------------------------------------
const indentWidth = (l) => { const m = /^[ \t]*/.exec(l)[0]; return m.replace(/\t/g, '    ').length; };
const isWrapped = (l) => l !== undefined && l.trim() !== '' && indentWidth(l) % 4 !== 0;
function logicalLines(lines) {
  const out = [];
  let buf = null, start = 0, depth = 0;
  for (let i = 0; i < lines.length; i++) {
    const l = lines[i];
    if (buf === null) { buf = l; start = i; } else buf += ' ' + l.trim();
    for (const ch of l) { if (ch === '(' || ch === '[') depth++; else if (ch === ')' || ch === ']') depth = Math.max(0, depth - 1); }
    if (depth === 0 && !isWrapped(lines[i + 1])) { out.push({ text: buf, line: start }); buf = null; }
  }
  if (buf !== null) out.push({ text: buf, line: start });
  return out;
}

// APX2: stateful call in the right operand of and/or
// R10 third pass: user functions and methods count too when their body calls ta.* / request.* or uses the [] history
// operator, directly or through another such user function. TradingView's CW10003 covers them ("A similar warning also
// occurs if a ternary or and/or operation executes a history-dependent function call conditionally" [doc: errors/
// CW10003.md]); before, `c = a and f_cross()` with `f_cross() => ta.crossover(...)` passed.
// history reference = `x[k]` on one line ([ \t], not \s: a tuple `[a, b]` that starts a body line is not one)
const HIST_IN_BODY = /\b(?:ta|request)\.[a-z_]+\s*\(|[\w)\]][ \t]*\[[ \t]*[^\]\s]/;
function historyDependentFuncs(userFuncs) {
  const hist = new Set([...userFuncs].filter(([, f]) => HIST_IN_BODY.test(f.body)).map(([n]) => n));
  for (let changed = true; changed;) {
    changed = false;
    for (const [n, f] of userFuncs) {
      if (hist.has(n)) continue;
      const re = /\b([A-Za-z_]\w*)\s*\(/g; let c;
      while ((c = re.exec(f.body))) if (c[1] !== n && hist.has(c[1])) { hist.add(n); changed = true; break; }
    }
  }
  return hist;
}
function lintLazy(lines, raw, userFuncs = new Map()) {
  const findings = [];
  const hist = historyDependentFuncs(userFuncs);
  for (const { text, line } of logicalLines(lines)) {
    const re = /\b(and|or)\b/g; let m;
    while ((m = re.exec(text))) {
      const rhs = text.slice(m.index + m[0].length);
      let call = /\b(ta\.[a-z_]+|request\.[a-z_]+)\s*\(/.exec(rhs), what = null;
      if (call) what = `'${call[1]}()'`;
      else {
        const ure = /(\.?)\b([A-Za-z_]\w*)\s*\(/g; let u;
        while ((u = ure.exec(rhs))) {
          const f = userFuncs.get(u[2]);
          // a plain call, or a dot call to a function declared as a method (not ta.x / math.x namesakes)
          if (f && hist.has(u[2]) && (u[1] === '' || f.isMethod)) { call = u; what = `user function '${u[2]}()' (its body uses ta.*/request.* calls or the [] history operator)`; break; }
        }
      }
      if (call && !suppressed(raw[line], 'APX2')) {
        findings.push({ id: 'APX2', severity: 1, line: line + 1, column: m.index + 1, message: `${what} appears to the right of '${m[1]}'. Pine v6 evaluates and/or lazily, so this call is skipped on bars where the left side decides; its internal history then has gaps (TradingView compile warning CW10003). Compute it unconditionally on its own line first.` });
        break;
      }
    }
  }
  return findings;
}

// APX3: request.security with lookahead_on and no historical offset
function splitArgs(s) { // s = text inside the call's parentheses
  const args = []; let depth = 0, cur = '';
  for (const ch of s) {
    if ('([{'.includes(ch)) depth++;
    if (')]}'.includes(ch)) depth--;
    if (ch === ',' && depth === 0) { args.push(cur.trim()); cur = ''; } else cur += ch;
  }
  if (cur.trim()) args.push(cur.trim());
  return args;
}
// APX3 on a user function: R10 checks the RETURNED expression (the body's last top-level logical line) when it can be
// located. Before, any [n] anywhere in the body gave info, so a function that offsets a local but returns `high` passed.
function userFuncFinding(name, { body, ret }, line, col) {
  const at = { id: 'APX3', line: line + 1, column: col + 1 };
  if (ret !== null) {
    const rUnoff = tupleElems(ret).filter(e => !HAS_OFFSET.test(e));
    return rUnoff.length
      ? { ...at, severity: 1, message: `request.security(..., lookahead_on) evaluates user function '${name}()', whose returned value(s) ${rUnoff.map(e => `'${e.slice(0, 40)}'`).join(', ')} carry no visible [n>=1] offset: possible future leak on historical bars. Offset them, or confirm by review that they hold only offset values and suppress with a reason.` }
      : { ...at, severity: 2, message: `request.security(..., lookahead_on) evaluates user function '${name}()'; every returned value carries a visible [n>=1] offset (checked). Confirm by review that each offset applies to the whole returned value.` };
  }
  const ok = HAS_OFFSET.test(body);
  return ok
    ? { ...at, severity: 2, message: `request.security(..., lookahead_on) evaluates user function '${name}()', whose returned value could not be located (the body ends in a nested block) and whose body contains [n] offsets; confirm by review that every returned value is offset.` }
    : { ...at, severity: 1, message: `request.security(..., lookahead_on) evaluates user function '${name}()' and no [n>=1] offset is visible in its body: possible future leak on historical bars.` };
}
function lintLookahead(lines, raw, userFuncs) {
  const findings = [];
  for (const { text, line } of logicalLines(lines)) {
    const re = /request\.security\s*\(/g; let m;
    while ((m = re.exec(text))) {
      let depth = 1, k = m.index + m[0].length; const b = k;
      while (k < text.length && depth > 0) { if (text[k] === '(') depth++; else if (text[k] === ')') depth--; k++; }
      const args = splitArgs(text.slice(b, k - 1));
      const named = Object.fromEntries(args.filter(a => /^[a-z_]+\s*=(?!=)/.test(a)).map(a => [a.split('=')[0].trim(), a.slice(a.indexOf('=') + 1).trim()]));
      const pos = args.filter(a => !/^[a-z_]+\s*=(?!=)/.test(a));
      const look = named.lookahead ?? pos[4];
      const expr = named.expression ?? pos[2] ?? '';
      if (!look || !/lookahead_on/.test(look)) {
        // APX7: lookahead_off (explicit or default). On realtime bars the call returns values from the forming HTF bar,
        // so plotted values change after a reload; with expr[1] it is one HTF bar fresher in realtime than on history.
        const tf = (named.timeframe ?? pos[1] ?? '').trim();
        const sameTf = /^(timeframe\.period|""|'')$/.test(tf);
        if (!sameTf && !suppressed(raw[line], 'APX7')) {
          // R10 third pass: a lookahead argument that is neither literal (`lookahead = la`) was reported as "lookahead_off";
          // it is now named as unresolved. The reference manual's index switch (expr[barstate.isrealtime ? 1 : 0] with
          // lookahead_off, then [barstate.isrealtime ? 0 : 1] outside the call) is also flagged here: it depends on
          // barstate.isrealtime, which PineTS 0.13.1 gets wrong on the last bar (R-4), so it is not testable offline.
          const lk = !look ? 'default lookahead (lookahead_off)' : /lookahead_off/.test(look) ? 'lookahead_off' : `a lookahead argument that is not a literal ('${look.slice(0, 40)}'; treated as lookahead_off, so the APX3 offset check did not run)`;
          findings.push({ id: 'APX7', severity: 1, line: line + 1, column: m.index + 1, message: `request.security() with ${lk}: on realtime bars it returns the forming higher-timeframe bar's values${/\[\s*[1-9]\d*\s*\]/.test(expr) ? ' (with the [n] offset, one HTF bar fresher than on historical bars)' : ''}, so values repaint after a reload. The concepts docs call expr[1] with lookahead = barmerge.lookahead_on the only recommended non-repainting method; the reference manual's barstate.isrealtime index switch is also flagged and is not testable offline (R-4). A lower-timeframe request has other semantics; suppress after review.` });
        }
        continue;
      }
      if (suppressed(raw[line], 'APX3')) continue;
      // A tuple expression is checked element by element (R10: before, one offset anywhere passed the whole tuple, so
      // `[high[1], low]` leaked `low` silently). A non-tuple expression passes if an offset appears anywhere in it, so a
      // mixed expression such as `close + high[1]` is still NOT detected (heuristic limit, OFFLINE_TOOLCHAIN.md §2.2).
      const elems = tupleElems(expr);
      const unoff = elems.filter(e => !HAS_OFFSET.test(e));
      if (!unoff.length) continue;
      const plain = [];                // un-offset elements that are not user-function calls: definite leaks
      for (const e of unoff) {
        const fn = /^(\w+)\s*\(/.exec(e);
        if (fn && !/^(ta|math|request|array|str|nz)$/.test(fn[1]) && userFuncs.has(fn[1])) findings.push(userFuncFinding(fn[1], userFuncs.get(fn[1]), line, m.index));
        // R10 third pass: an offset held in a variable or expression (`high[n]`, `close[off + 1]`) is not provably >= 1,
        // but it is not a definite leak either; before, it was reported as an error like a plain `high`.
        else if (VAR_OFFSET.test(e)) findings.push({ id: 'APX3', severity: 1, line: line + 1, column: m.index + 1, message: `request.security(..., lookahead_on) with expression '${e.slice(0, 60)}' uses a history offset held in a variable or expression; it is safe only if that offset is >= 1 on every bar. Use a literal [1] or confirm by review and suppress with a reason.` });
        else plain.push(e);
      }
      if (plain.length) findings.push({ id: 'APX3', severity: 0, line: line + 1, column: m.index + 1, message: `request.security(..., lookahead_on) with expression '${(elems.length > 1 ? plain.join(', ') : expr).slice(0, 60)}' has no [n>=1] history offset${elems.length > 1 ? ' (tuple element)' : ''}: it reads the still-forming higher-timeframe bar (future leak on history, repaint in realtime). Use expr[1] with lookahead_on.` });
    }
  }
  return findings;
}
const HAS_OFFSET = /\[\s*[1-9]\d*\s*\]/;
// a history index that is not an integer literal (a variable or an expression), e.g. high[n]; [0] is a literal
const VAR_OFFSET = /[\w)\]]\s*\[\s*(?!\d+\s*\])[^\]\s][^\]]*\]/;
// `[a, b[1]]` -> ['a', 'b[1]']; any other expression -> [expression]
function tupleElems(expr) {
  const e = (expr || '').trim();
  if (e.startsWith('[') && e.endsWith(']')) {
    let depth = 0, closesAtEnd = true;
    for (let k = 0; k < e.length; k++) { if (e[k] === '[') depth++; else if (e[k] === ']') { depth--; if (depth === 0 && k < e.length - 1) { closesAtEnd = false; break; } } }
    if (closesAtEnd) return splitArgs(e.slice(1, -1));
  }
  return [e];
}
// name -> { body, ret }: ret is the function's returned expression (its last top-level logical line), or null when the
// body ends inside a nested block (if/switch/for), where the returned value cannot be located by a regex.
function collectUserFuncs(lines) {
  const fns = new Map();
  for (let i = 0; i < lines.length; i++) {
    const fh = indentOf(lines[i]) === 0 ? funcHeader(lines[i]) : null;
    if (!fh) continue;
    let body = fh[3], j = i + 1;
    for (; j < lines.length && (lines[j].trim() === '' || indentOf(lines[j]) > 0); j++) body += '\n' + lines[j];
    let ret = null;
    if (fh[3].trim() !== '') ret = fh[3].trim();
    else {
      const bl = lines.slice(i + 1, j);
      const base = bl.find(l => l.trim() !== '');
      const ll = logicalLines(bl).filter(x => x.text.trim() !== '');
      const last = ll[ll.length - 1];
      if (base !== undefined && last && indentOf(bl[last.line]) === indentOf(base)) {
        const t = last.text.trim();
        // a bare `expr` line is the return value; `x = expr` or `x := expr` returns x (unknown here)
        if (!/^(if|else|for|while|switch)\b/.test(t) && !DECL_RE.test(t) && !TUPLE_DECL_RE.test(t) && !/^[\w.]+\s*(:=|\+=|-=|\*=|\/=|%=)/.test(t)) ret = t;
      }
    }
    fns.set(fh[1], { body, ret, isMethod: /^(?:export\s+)?method\s/.test(lines[i]) });
  }
  return fns;
}

// APX6: plot-family call displayed with a negative offset (back-dating)
function lintNegOffset(lines, raw) {
  const findings = [];
  for (const { text, line } of logicalLines(lines)) {
    if (!/\b(plot|plotshape|plotchar|plotarrow|plotcandle|plotbar|bgcolor|barcolor|fill)\s*\(/.test(text)) continue;
    const m = /\boffset\s*=\s*-\s*([\w.]+)/.exec(text);
    if (m && !suppressed(raw[line], 'APX6')) {
      findings.push({ id: 'APX6', severity: 1, line: line + 1, column: m.index + 1, message: `plot displayed with offset = -${m[1]}: the value appears ${m[1]} bar(s) before the bar that computed it. Historically it looks early; live it appears late (back-dating, APEX-inf spec §26). PineTS stores the offset as a display option only, so run repaint_test.mjs with its default display-offset comparison.` });
    }
  }
  return findings;
}

// APX4 / APX5: informational inventories
const OFFLINE_UNTESTABLE = [
  [/\bvarip\b/, 'varip (intrabar persistence: only differs from var on realtime ticks)'],
  [/\bbarstate\.isrealtime\b/, 'barstate.isrealtime'],
  [/\bbarstate\.isnew\b/, 'barstate.isnew (false on realtime re-executions of the same bar)'],
  [/\btimenow\b/, 'timenow (wall clock)'],
  [/\balert\s*\(/, 'alert() (fires on realtime bars only; server-side alert history differs from the chart)'],
  [/\balertcondition\s*\(/, 'alertcondition() (the alert is created and evaluated on TradingView servers)'],
  [/calc_on_every_tick\s*=\s*true/, 'calc_on_every_tick = true'],
  [/\bchart\.(left|right)_visible_bar_time\b/, 'chart visible range (depends on the user viewport)'],
  [/\blast_bar_index\b|\blast_bar_time\b/, 'last_bar_index / last_bar_time (depend on the loaded history: start-point and reload parity)'],
];
const PINETS_PARITY = [
  [/\bsession\.(isfirstbar|islastbar)(_regular)?\b/, 'session.isfirstbar/islastbar: PineTS 0.13.1 splits sessions at exchange-timezone midnight, wrong for overnight sessions (probe P5)'],
  [/\bsession\.(ismarket|ispremarket|ispostmarket)\b/, 'session.ismarket/ispremarket/ispostmarket: PineTS 0.13.1 returns constants (true/false/false)'],
  [/\btime_tradingday\b/, 'time_tradingday: PineTS 0.13.1 returns the calendar date, not the date the session ends (probe P5)'],
  [/\bbarstate\.(isrealtime|ishistory)\b/, 'barstate.isrealtime/ishistory: PineTS 0.13.1 marks the last bar of a closed historical dataset realtime (probe P6)'],
  // matched against source with string literals kept (third element true): the timeframe is a string literal, which
  // the default blanking erases. Before R10 this entry ran on blanked text and could never fire. The argument list may
  // contain one level of nested calls before the literal (`ticker.new(...)`) or the literal may sit inside one
  // (`f_tfSafe("W")`, the optional `\([^()"']*` group); before the R10 follow-up a `[^)]*` regex stopped at the first
  // `)`, and an intermediate R10 version swallowed `("W")` whole and lost the live file's line-1020 hit (regression
  // caught by re-running the live file). Not detected: a timeframe passed through a variable or input
  // (input.timeframe("W")), a literal two calls deep (f(g("W"))), and a call wrapped over several lines with the
  // literal on a continuation line. A literal in the expression argument can raise a false positive (info only).
  [/\brequest\.security\s*\((?:[^()]|\([^()]*\))*?(?:\([^()"']*)?["'](\d*[WM]|\d+D)["']/, 'weekly/monthly/multi-day request.security: use run_pinets.mjs --agg session (PineTS aggregation misplaces the Sunday-evening futures session; probe P2)', true],
  [/\bstrategy\./, 'strategy.* fills: PineTS fill rules differ from TradingView (limit orders need a trade-through; legacy MNQ ORB harness)'],
  // R10 probes P12-P14 (OFFLINE_TOOLCHAIN.md R-13): time functions on another timeframe
  [/\b(time|time_close)\s*\([^)]*bars_back\s*=\s*-/, 'time()/time_close() with a negative bars_back: PineTS 0.13.1 returns na on every bar for both (TradingView returns the expected future timestamp); logic gated on it is not exercised offline (probes P12/P12b, R-13)'],
  [/\btime_close\s*\(\s*[^)\s]/, 'time_close(tf): PineTS 0.13.1 returns the session OPEN for "D" and a UTC-grid bucket time for intraday timeframes (probes P12/P13, R-13)'],
  [/\b(time|time_close|timeframe\.change)\s*\(\s*["']\d+["']/, 'time()/timeframe.change() on an intraday timeframe: PineTS 0.13.1 uses a UTC-epoch grid, unlike its session-anchored request.security() buckets (probes P13/P14, R-13)', true],
];
function inventory(lines, raw, table, id, linesWithStrings = lines) {
  const out = [];
  for (const [re, label, withStrings] of table) {
    const hits = [];
    (withStrings ? linesWithStrings : lines).forEach((l, i) => { if (re.test(l) && !suppressed(raw[i], id)) hits.push(i + 1); });
    if (hits.length) out.push({ id, severity: 2, line: hits[0], column: 1, message: `${label}; lines ${hits.slice(0, 12).join(', ')}${hits.length > 12 ? ` (+${hits.length - 12} more)` : ''}` });
  }
  return out;
}

function runLints(src) {
  const raw = src.split('\n');
  const lines = blank(src);
  const linesWithStrings = blank(src, { keepStrings: true });
  const fns = collectUserFuncs(lines);
  return [
    ...lintGlobalReassign(lines, raw),
    ...lintLazy(lines, raw, fns),
    ...lintLookahead(lines, raw, fns),
    ...lintNegOffset(lines, raw),
    ...inventory(lines, raw, OFFLINE_UNTESTABLE, 'APX4'),
    ...inventory(lines, raw, PINETS_PARITY, 'APX5', linesWithStrings),
  ].sort((a, b) => a.line - b.line);
}

function validateFile(file, { lints = true } = {}) {
  const src = fs.readFileSync(file, 'utf8');
  const lines = src.split('\n');
  const v = validatePineScript(src).map(e => ({ source: 'validator', checkId: e.checkId || null, severity: e.severity, line: e.line, column: e.column, message: e.message }));
  const l = lints ? runLints(src).map(e => ({ source: 'apex-lint', checkId: e.id, severity: e.severity, line: e.line, column: e.column, message: e.message })) : [];
  const all = [...v, ...l];
  const count = (sev, srcName) => all.filter(e => e.severity === sev && (!srcName || e.source === srcName)).length;
  return {
    file, sha256: crypto.createHash('sha256').update(src).digest('hex'), lines: lines.length,
    version_line: (lines.find(x => /^\/\/@version=/.test(x)) || '').trim(),
    validator: { name: 'pinescript-v6-validator', version: validatorVersion, errors: count(0, 'validator'), warnings: count(1, 'validator'), info: all.filter(e => e.source === 'validator' && e.severity > 1).length },
    lints: { errors: count(0, 'apex-lint'), warnings: count(1, 'apex-lint'), info: all.filter(e => e.source === 'apex-lint' && e.severity > 1).length },
    findings: all.map(e => ({ ...e, code: (lines[e.line - 1] || '').trim().slice(0, 160) })),
  };
}

function main() {
  const argv = process.argv.slice(2);
  const opt = { json: null, strict: false, lints: true, quiet: false };
  const files = [];
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--json') opt.json = argv[++i];
    else if (a === '--strict') opt.strict = true;
    else if (a === '--no-lints') opt.lints = false;
    else if (a === '--quiet') opt.quiet = true;
    else if (a === '--help' || a === '-h') { const L = fs.readFileSync(__filename, 'utf8').split('\n').slice(2); console.log(L.slice(0, L.findIndex(s => !s.startsWith('//'))).map(s => s.replace(/^\/\/ ?/, '')).join('\n')); process.exit(0); }
    else files.push(a);
  }
  if (!files.length) { console.error('usage: node validate.cjs [--json OUT] [--strict] [--no-lints] [--quiet] FILE.pine ...'); process.exit(2); }
  const reports = files.map(f => validateFile(f, opt));
  let fail = false;
  for (const r of reports) {
    const errs = r.validator.errors + r.lints.errors, warns = r.validator.warnings + r.lints.warnings;
    if (errs > 0 || (opt.strict && warns > 0)) fail = true;
    console.log(`== ${r.file} (${r.lines} lines, ${r.version_line || 'no //@version'})`);
    console.log(`   validator ${r.validator.version}: ${r.validator.errors} errors, ${r.validator.warnings} warnings, ${r.validator.info} info | apex lints: ${r.lints.errors} errors, ${r.lints.warnings} warnings, ${r.lints.info} info`);
    if (!opt.quiet) for (const e of r.findings) console.log(`   [${SEV[e.severity] || e.severity}] ${e.source === 'apex-lint' ? e.checkId : (e.checkId ? 'validator ' + e.checkId : 'validator')} L${e.line}:${e.column} ${e.message}\n        > ${e.code}`);
  }
  if (opt.json) {
    fs.mkdirSync(path.dirname(path.resolve(opt.json)), { recursive: true });
    fs.writeFileSync(opt.json, JSON.stringify({ generated: new Date().toISOString(), node: process.version, validator_version: validatorVersion, reports }, null, 1));
  }
  console.log(fail ? 'RESULT: FAIL (errors found' + (opt.strict ? ' or warnings with --strict' : '') + ')' : 'RESULT: PASS (no errors; this is not a TradingView compile)');
  process.exit(fail ? 1 : 0);
}

if (require.main === module) main();
module.exports = { validateFile, runLints };
