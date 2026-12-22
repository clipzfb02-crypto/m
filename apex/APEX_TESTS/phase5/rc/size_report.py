#!/usr/bin/env python3
"""size_report.py: the S20 size report (BUILD_PLAN S20 "Size report"; ARCH §16.5 R-116).

  python -I size_report.py FILE.pine [BASELINE.pine ...]

Per file: lines; code lines (non-blank and not comment-only, R-116's count: the S11 baseline has 6,184 lines, 4,440 of
them code); user functions and methods (`name(args) =>` and `method name(` at column 0); `var` / `varip`
declarations; `request.*` calls; `plot(` and `alertcondition(` calls. Per scope, the variable declarations (an
estimate against Pine's 1,000 variables per scope): the global scope (declarations at column 0) and the largest local
scope (declarations at one indentation level inside one block, counted until the block ends). A declaration is a line
`[var|varip] [type] name = …` or `[a, b] = …` (each tuple name counts) at that block's own indentation. This is a
static estimate (type fields are not variables and are not counted; the `const` share is printed, because whether the
compiler counts constants is not documented): the compiler's own count (and the IL-token count) is read only at user compile checkpoint 3.
"""
import re
import sys

DECL = re.compile(r'^(?:(?:var|varip)\s+)?(?:(?:const\s+)?(?:simple\s+|series\s+)?(?:int|float|bool|string|color|label|line|box|table|'
                  r'linefill|polyline|chart\.point|array<[^>]+>|matrix<[^>]+>|map<[^>]+>|[A-Z]\w*(?:\[\])?)\s+)?'
                  r'([A-Za-z_]\w*)\s*=(?!=)')
TUPLE = re.compile(r'^\[([^\]]+)\]\s*=(?!=)')


def code_lines(lines):
    return [x for x in lines if x.strip() and not x.strip().startswith('//')]


def indent(x):
    return len(x) - len(x.lstrip(' '))


def opener(s):
    """A line that opens a local block (its body is the next, deeper-indented code line)."""
    return bool(re.match(r'^(if|else|for|while|switch|method)\b', s) or s.endswith('=>')
                or re.search(r'=\s*(if|switch|for|while)\b', s))


def scopes(lines):
    """Variable declarations per scope: returns (global count, [(count, header line no, header text)])."""
    L = [(i + 1, x.rstrip()) for i, x in enumerate(lines) if x.strip() and not x.strip().startswith('//')]
    glob, blocks, stack = 0, [], []  # stack entries: [body indent, header line no, header text, count]
    for k, (no, x) in enumerate(L):
        ind, s = indent(x), x.strip()
        while stack and ind < stack[-1][0]:
            b = stack.pop()
            blocks.append((b[3], b[1], b[2]))
        t, m = TUPLE.match(s), DECL.match(s)
        n = len([v for v in t.group(1).split(',') if v.strip() and v.strip() != '_']) if t else (1 if m else 0)
        if n and ind == 0:
            glob += n
        elif n and stack and ind == stack[-1][0]:
            stack[-1][3] += n
        if opener(s) and k + 1 < len(L) and indent(L[k + 1][1]) > ind:
            stack.append([indent(L[k + 1][1]), no, s[:70], 0])
    while stack:
        b = stack.pop()
        blocks.append((b[3], b[1], b[2]))
    return glob, sorted(blocks, reverse=True)


def report(path):
    src = open(path, encoding='utf-8').read()
    lines = src.split('\n')
    if lines and lines[-1] == '':
        lines = lines[:-1]
    code = code_lines(lines)
    C = '\n'.join(code)
    fns = re.findall(r'^([A-Za-z_]\w*)\s*\([^\n]*\)\s*=>', C, re.M)
    meths = re.findall(r'^method\s+(\w+)\s*\(', C, re.M)
    types = re.findall(r'^type\s+(\w+)', C, re.M)
    var = len(re.findall(r'^\s*(?:var|varip)\s', C, re.M))
    gvar = len(re.findall(r'^(?:var|varip)\s', C, re.M))
    req = len(re.findall(r'\brequest\.\w+\(', C))
    plots = len(re.findall(r'^plot\(', C, re.M))
    alc = len(re.findall(r'^alertcondition\(', C, re.M))
    glob, blocks = scopes(lines)
    con = len(re.findall(r'^const\s', C, re.M))
    print(f'{path}: {len(lines)} lines, {len(code)} code lines (non-blank, non-comment); {len(fns)} functions, {len(meths)} methods, '
          f'{len(types)} types; {var} var/varip declarations ({gvar} global); {req} request.* calls; {plots} plot() + {alc} alertcondition()')
    print(f'  variables per scope (static estimate, limit 1,000): global {glob} ({con} of them const); largest local scopes: ' +
          '; '.join(f'{c} in "{h}" (L{n})' for c, n, h in blocks[:3]))
    return len(lines), len(code)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    for p in sys.argv[1:]:
        report(p)
