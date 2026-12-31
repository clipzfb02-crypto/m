#!/usr/bin/env python3
"""rc_report.py: reads the S20b release-candidate runs of rc_tests.sh and prints their results as Markdown rows for
RC_RESULTS.md (OFFLINE_TOOLCHAIN §7.1 pass criteria). Counts only; no rate or statistic is computed.

  python -I rc_report.py --rc <scratch>/rc --pine apex/APEX_ULTIMATE.pine [--b9 <scratch>/s20b] > rc_rows.md

Every stage names its expected runs (EXPECT): a run that is missing, failed, or was made on another file than --pine
(SHA-256 in the run's meta) FAILS its stage, never drops out of the table. Exit 0 = every stage passed, else 1.

Per plain run (T2, T9): exit, bars, runtime warnings, unknown tickers / missing timeframes, the 15 data-window titles
present, the core plot "DOL side −1/0/+1 [K2·L4]" non-na after the warm-up (≥ 95%; warm-up 513 bars, the gate's), the
drawings alive at the end against the declared budget (ARCH §16.3 / §13.4: lines / boxes / labels 400, polylines 8, tables 4; gate_eval.mjs), and PineTS ms/bar.
T9 volume → NaN also needs the label line "◐ volume unavailable [L1]" (the declared confidence reduction).
A run shorter than the warm-up reads "PASS · core coverage NOT RUN". Per repaint_test run (T3, T4 / T6, T7): its exit
code and verdict lines; the stage passes when every exit is 0 (T3: with 12 / 12 controls). T10 reads the T10_* runs (the
objects alive after every bar, rc/t10_pools.pine) and behavioural/S20.sh B9's back-to-back runs of the S20a file and
the release candidate on the whole NQ 1h and ES 5m files.
"""
import argparse
import hashlib
import json
import math
import os
import re
import sys

SHIP = ['DOL side −1/0/+1 [K2·L4]', 'DOL price [L1]', 'Target ▲ price [L1]', 'Target ▼ price [L1]', 'Dist ▲ ATR [L2]', 'Dist ▼ ATR [L2]',
        'Draw Score ▲ [K2·L4]', 'Draw Score ▼ [K2·L4]', 'Reach ▲ H [K4·L4, na until calibrated]',
        'Reach ▼ H [K4·L4, na until calibrated]', 'Range q10 at H [L2]', 'Range q90 at H [L2]', 'Range coverage [R]',
        'Vol percentile [L2]', 'K4 gate on [—]']
CORE, WARM = 'DOL side −1/0/+1 [K2·L4]', 513
CAPS = {'labels': 400, 'lines': 400, 'boxes': 400, 'polylines': 8, 'tables': 4}   # ARCH §16.3 / §13.4 budget (gate_eval.mjs)


EXPECT = {
    'T2': [f'T2_{d}_{m}_{v}' for d in ('NQ60', 'ES5', 'BTC60', 'GC60') for m in ('BALANCED', 'FAST') for v in ('Clean', 'Detailed', 'Debug')]
          + [f'T2_NQ60_style_{s}' for s in ('Scalping', 'Swing', 'Custom')] + ['T2_NQ60_classic'],
    'T9': [f'T9_{x}' for x in ('volnan', 'del', 'roll', 'dst_spring_ES5', 'dst_autumn_ES60', 'ES1m', 'ES1D', 'bars300')],
    'T3': ['T3_ES5', 'T3_BTC60'], 'T46': ['T46_ES5', 'T46_BTC60'], 'T7': ['T7_NQ60', 'T7_ES60_ticks5'],
    'T10': [f'T10_{d}_{v}' for d in ('NQ60', 'ES5') for v in ('default', 'allon')],
}


def na(v):
    return v is None or (isinstance(v, float) and math.isnan(v))


def fresh(rc, name, sha):
    """'' when the run exists, finished and is a run of the file with SHA-256 sha; else the reason."""
    p = os.path.join(rc, 'runs', name + '.json')
    if not (os.path.exists(p) and os.path.exists(p[:-5] + '.key')):
        return 'missing or failed'
    with open(p, encoding='utf-8') as f:
        d = json.load(f)
    got = (d.get('meta') or {}).get('script_sha256')
    return '' if got == sha else f'made on another file ({str(got)[:12]})'


def pools(path):
    """T10 per bar: the largest number of objects alive after any bar, per type, against the budget."""
    with open(path, encoding='utf-8') as f:
        d = json.load(f)
    mx = {k: int(max((v for v in d['plots'][f't10 {k}'] if not na(v)), default=0)) for k in CAPS}
    return mx, all(mx[k] <= c for k, c in CAPS.items()), len(d['times'])


def plain(path):
    name = os.path.basename(path)[:-5]
    with open(path, encoding='utf-8') as f:
        d = json.load(f)
    m, P = d['meta'], d['plots']
    inf = sum(1 for t in SHIP for v in P.get(t, []) if isinstance(v, (int, float)) and math.isinf(v))
    n = len(d['times'])
    core = P.get(CORE, [])
    after = core[WARM:]
    nn = sum(1 for v in after if not na(v))
    cov = f'{nn}/{len(after)}' if after else f'n/a ({n} bars ≤ warm-up {WARM})'
    ok_cov = (not after) or nn >= 0.95 * len(after)
    dr = {k: len(v) for k, v in (d.get('drawings') or {}).items()}
    ok_dr = all(dr.get(k, 0) <= c for k, c in CAPS.items())
    titles = list(P.keys()) == SHIP
    warn = len(d.get('warnings') or [])
    miss = (m.get('unknown_tickers') or []) + (m.get('missing_timeframes') or [])
    labels = [x.get('text', '') for x in (d.get('drawings') or {}).get('labels', [])]
    extra = ''
    ok_extra = True
    if 'volnan' in name:
        ok_extra = any('◐ volume unavailable [L1]' in t for t in labels)
        extra = ' · label "◐ volume unavailable [L1]": ' + ('yes' if ok_extra else 'NO')
    ok = warn == 0 and not miss and titles and ok_cov and ok_dr and ok_extra and inf == 0
    if inf:
        extra += f' · {inf} infinite value(s) in the 15 plots'
    msb = m['ms'] / max(1, n)
    dtxt = ', '.join(f'{k} {v}' for k, v in dr.items() if v)
    return (f'| {name} | {n} | {warn} | {",".join(map(str, miss)) or "none"} | {"15 ✓" if titles else "NO"} | {cov} | {dtxt or "none"} | '
            f'{msb:.1f} | {"PASS" if ok else "FAIL"}{"" if after else " · core coverage NOT RUN"}{extra} |'), ok


def rt_fresh(rc, name, sha):
    p = os.path.join(rc, 'runs', name)
    if not (os.path.exists(p + '.txt') and os.path.exists(p + '.json') and os.path.exists(p + '.key')):
        return 'missing or failed'
    with open(p + '.json', encoding='utf-8') as f:
        return '' if sha in f.read() else 'made on another file'


def rt(path):
    name = os.path.basename(path)[:-4]
    with open(path, encoding='utf-8', errors='replace') as f:
        txt = f.read()
    e = '?'
    if os.path.exists(path[:-4] + '.exit'):
        with open(path[:-4] + '.exit') as f:
            e = f.read().strip()
    okc, badc = len(re.findall(r'^  control: OK', txt, re.M)), len(re.findall(r'^  control: FAIL', txt, re.M))
    verdict = [x.strip() for x in txt.split('\n') if re.search(r'IDENTICAL|DIFFER|PASS|FAIL|mismatch|confirmed', x)][-6:]
    return name, e, okc, badc, verdict


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rc', required=True)
    ap.add_argument('--pine', required=True)
    ap.add_argument('--b9')
    a = ap.parse_args()
    with open(a.pine, 'rb') as f:
        src = f.read()
    sha = hashlib.sha256(src).hexdigest()
    # run_pinets.mjs records the SHA-256 of the script it ran: for the T10 runs, the file + newline + t10_pools.pine
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 't10_pools.pine'), 'rb') as f:
        sha10 = hashlib.sha256(src + b'\n' + f.read()).hexdigest()
    bad = []
    hdr = '| run | bars | warnings | unknown / missing | titles | core non-na after warm-up | drawings at end | ms/bar | result |\n|---|---|---|---|---|---|---|---|---|'
    print(f'file {a.pine} sha256 {sha}')

    def close(stage, ok, note=''):
        print(f'\n{stage}: {"PASS" if ok else "FAIL"}{note}')
        if not ok:
            bad.append(stage)

    for stage in ('T2', 'T9'):
        print(f'\n#### {stage}\n\n{hdr}')
        allok = True
        for name in sorted(EXPECT[stage]):
            why = fresh(a.rc, name, sha)
            if why:
                print(f'| {name} | {why} | | | | | | | FAIL |')
                allok = False
                continue
            row, ok = plain(os.path.join(a.rc, 'runs', name + '.json'))
            allok &= ok
            print(row)
        close(stage, allok, f' ({len(EXPECT[stage])} runs expected)')
    for stage in ('T3', 'T46', 'T7'):
        print(f'\n#### {stage}\n')
        allok = True
        for n in EXPECT[stage]:
            p = os.path.join(a.rc, 'runs', n + '.txt')
            # the T3 self-test runs the harness's own fixtures, not the engine file, so it has no script sha
            why = ('' if os.path.exists(p) else 'missing') if stage == 'T3' else rt_fresh(a.rc, n, sha)
            if why:
                print(f'- {n}: {why} FAIL')
                allok = False
                continue
            name, e, okc, badc, verdict = rt(p)
            ok = e == '0' and (stage != 'T3' or (okc == 12 and badc == 0))
            allok &= ok
            print(f'- {name}: exit {e}' + (f', controls OK {okc}, FAIL {badc}' if stage == 'T3' else '') + f' {"PASS" if ok else "FAIL"}')
            for v in verdict:
                print(f'  - `{v[:200]}`')
        close(stage, allok)
    print('\n#### T10 (objects alive after every bar)\n\n| run | bars | largest number alive after any bar | budget | result |\n|---|---|---|---|---|')
    allok = True
    for n in EXPECT['T10']:
        why = fresh(a.rc, n, sha10)
        if why:
            print(f'| {n} | {why} | | | FAIL |')
            allok = False
            continue
        mx, ok, nb = pools(os.path.join(a.rc, 'runs', n + '.json'))
        allok &= ok
        print(f'| {n} | {nb} | ' + ', '.join(f'{k} {v}' for k, v in mx.items()) + ' | ' + ', '.join(f'{k} {v}' for k, v in CAPS.items()) + f' | {"PASS" if ok else "FAIL"} |')
    close('T10 objects per bar', allok)
    if a.b9:
        print('\n#### T10 (behavioural/S20.sh B9 runs, whole NQ 1h and ES 5m)\n')
        t10, b2b = True, True
        for ds in ('NQ60', 'ES5'):
            row, msb, end = [], {}, {}
            for tag, lab in (('idA', 'S20a'), ('idB', 'RC')):
                p = os.path.join(a.b9, f'{tag}_{ds}.json')
                if not os.path.exists(p):
                    row.append(f'{lab}: no run')
                    continue
                with open(p, encoding='utf-8') as f:
                    d = json.load(f)
                if lab == 'RC' and d['meta'].get('script_sha256') != sha:
                    row.append('RC: run of another file')
                    continue
                n = len(d['times'])
                dr = {k: len(v) for k, v in (d.get('drawings') or {}).items() if v}
                msb[lab] = d["meta"]["ms"] / n
                end[lab] = os.path.getmtime(p)
                ok_dr = all(dr.get(k, 0) <= c for k, c in CAPS.items())
                t10 &= ok_dr
                row.append(f'{lab} {n} bars, {msb[lab]:.2f} ms/bar, drawings at end {dr} ({"within" if ok_dr else "OVER"} budget)')
            if len(msb) == 2:
                ratio = msb['RC'] / msb['S20a']
                t10 &= ratio <= 2.0
                gap = abs(end['RC'] - end['S20a']) / 3600
                b2b &= gap <= 1.0   # S20a's runs are cached: their time may come from another day and another machine load
                row.append(f'ratio RC / S20a {ratio:.2f} (need <= 2)' + ('' if gap <= 1.0 else f'; the two runs ended {gap:.0f} h apart'))
            else:
                t10 = False
            print(f'- {ds}: ' + '; '.join(row))
        close('T10 cost proxy', t10, " (drawings at the end within the ARCH §16.3 budget; PineTS ms/bar within 2x of the "
              'previous commit' + (', back to back' if b2b else '; the back-to-back condition is NOT RUN for this pair') + '; a regression proxy only, not a TradingView figure)')
    print(f'\nRC REPORT: {"PASS" if not bad else "FAIL " + ", ".join(bad)}')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
