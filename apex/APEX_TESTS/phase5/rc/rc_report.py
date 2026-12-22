#!/usr/bin/env python3
"""rc_report.py: reads the S20b release-candidate runs of rc_tests.sh and prints their results as Markdown rows for
RC_RESULTS.md (OFFLINE_TOOLCHAIN §7.1 pass criteria). Counts only; no rate or statistic is computed.

  python -I rc_report.py --rc <scratch>/rc [--b9 <scratch>/s20b] > rc_rows.md

Per plain run (T2, T9): exit, bars, runtime warnings, unknown tickers / missing timeframes, the 14 data-window titles
present, the core plot "DOL side −1/0/+1 [K2·L4]" non-na after the warm-up (≥ 95%; warm-up 513 bars, the gate's), the
drawings alive at the end against the declared budget (ARCH §16.3 / §13.4: lines / boxes / labels 400, polylines 8, tables 4; gate_eval.mjs), and PineTS ms/bar.
T9 volume → NaN also needs the label line "◐ volume unavailable [L1]" (the declared confidence reduction).
Per repaint_test run (T3, T4 / T6, T7): its exit code and verdict lines. T10 reads behavioural/S20.sh B9's back-to-back
runs of the S20a file and the release candidate on the whole NQ 1h file.
"""
import argparse
import glob
import json
import math
import os
import re

SHIP = ['DOL side −1/0/+1 [K2·L4]', 'Target ▲ price [L1]', 'Target ▼ price [L1]', 'Dist ▲ ATR [L2]', 'Dist ▼ ATR [L2]',
        'Draw Score ▲ [K2·L4]', 'Draw Score ▼ [K2·L4]', 'Reach ▲ H [K4·L4, na until calibrated]',
        'Reach ▼ H [K4·L4, na until calibrated]', 'Range q10 at H [L2]', 'Range q90 at H [L2]', 'Range coverage [R]',
        'Vol percentile [L2]', 'K4 gate on [—]']
CORE, WARM = 'DOL side −1/0/+1 [K2·L4]', 513
CAPS = {'labels': 400, 'lines': 400, 'boxes': 400, 'polylines': 8, 'tables': 4}   # ARCH §16.3 / §13.4 budget (gate_eval.mjs)


def na(v):
    return v is None or (isinstance(v, float) and math.isnan(v))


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
        extra += f' · {inf} infinite value(s) in the 14 plots'
    msb = m['ms'] / max(1, n)
    dtxt = ', '.join(f'{k} {v}' for k, v in dr.items() if v)
    return (f'| {name} | {n} | {warn} | {",".join(map(str, miss)) or "none"} | {"14 ✓" if titles else "NO"} | {cov} | {dtxt or "none"} | '
            f'{msb:.1f} | {"PASS" if ok else "FAIL"}{extra} |'), ok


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
    ap.add_argument('--b9')
    a = ap.parse_args()
    runs = sorted(glob.glob(os.path.join(a.rc, 'runs', '*.json')))
    hdr = '| run | bars | warnings | unknown / missing | titles | core non-na after warm-up | drawings at end | ms/bar | result |\n|---|---|---|---|---|---|---|---|---|'
    for stage in ('T2', 'T9'):
        print(f'\n#### {stage}\n\n{hdr}')
        allok = True
        for p in runs:
            if os.path.basename(p).startswith(stage + '_') and os.path.exists(p[:-5] + '.key'):
                row, ok = plain(p)
                allok &= ok
                print(row)
        print(f'\n{stage}: {"PASS" if allok else "FAIL"}')
    for stage in ('T3', 'T46', 'T7'):
        print(f'\n#### {stage}\n')
        for p in sorted(glob.glob(os.path.join(a.rc, 'runs', stage + '_*.txt'))):
            name, e, okc, badc, verdict = rt(p)
            print(f'- {name}: exit {e}' + (f', controls OK {okc}, FAIL {badc}' if stage == 'T3' else ''))
            for v in verdict:
                print(f'  - `{v[:200]}`')
    if a.b9:
        print('\n#### T10 (behavioural/S20.sh B9 runs, back to back, whole NQ 1h and ES 5m)\n')
        t10 = True
        for ds in ('NQ60', 'ES5'):
            row, msb = [], {}
            for tag, lab in (('idA', 'S20a'), ('idB', 'RC')):
                p = os.path.join(a.b9, f'{tag}_{ds}.json')
                if not os.path.exists(p):
                    row.append(f'{lab}: no run')
                    continue
                with open(p, encoding='utf-8') as f:
                    d = json.load(f)
                n = len(d['times'])
                dr = {k: len(v) for k, v in (d.get('drawings') or {}).items() if v}
                msb[lab] = d["meta"]["ms"] / n
                ok_dr = all(dr.get(k, 0) <= c for k, c in CAPS.items())
                t10 &= ok_dr
                row.append(f'{lab} {n} bars, {msb[lab]:.2f} ms/bar, drawings at end {dr} ({"within" if ok_dr else "OVER"} budget)')
            if len(msb) == 2:
                ratio = msb['RC'] / msb['S20a']
                t10 &= ratio <= 2.0
                row.append(f'ratio RC / S20a {ratio:.2f} (need <= 2)')
            else:
                t10 = False
            print(f'- {ds}: ' + '; '.join(row))
        print(f'\nT10: {"PASS" if t10 else "FAIL"} (drawings at the end within the ARCH §16.3 budget; PineTS ms/bar within 2x of the '
              'previous commit, back to back; a regression proxy only, not a TradingView figure)')


if __name__ == '__main__':
    main()
