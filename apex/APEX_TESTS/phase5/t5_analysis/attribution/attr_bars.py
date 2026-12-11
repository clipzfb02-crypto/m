#!/usr/bin/env python3
"""Print every disagreeing bar of a target plot with both runs' target provenance (diagnostic).
usage: attr_bars.py FULL.json LATER.json SKIP [SIGNAL] [--from J] [--to J]"""
import sys, json
from datetime import datetime, timezone
a = sys.argv[1:]
F = json.load(open(a[0])); L = json.load(open(a[1])); s = int(a[2])
sig = a[3] if len(a) > 3 and not a[3].startswith('--') else 'DOL Price'
j0 = int(a[a.index('--from') + 1]) if '--from' in a else 0
j1 = int(a[a.index('--to') + 1]) if '--to' in a else 10**9
iso = lambda ms: 'na' if ms is None else datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime('%m-%dT%H:%M')
def same(x, y):
    if x is None: return y is None
    if y is None: return False
    return abs(x - y) <= 1e-9 * max(1, abs(x), abs(y))
FP, LP = F['plots'], L['plots']; T0 = L['times'][0]
def t(P, i):
    if P['probe tgtKind'][i] is None: return 'none'
    pre = '*' if P['probe tgtFormT'][i] < T0 else ' '
    return '%sk%d s%-2d %-9s f%s c%s sel%s' % (pre, P['probe tgtKind'][i], P['probe tgtSrc'][i], P['DOL Price'][i], iso(P['probe tgtFormT'][i]), iso(P['probe tgtConfT'][i]), iso(P['probe tgtSelT'][i]))
n = len(L['times'])
for j in range(max(0, j0), min(n, j1)):
    i = s + j
    if same(FP[sig][i], LP[sig][j]): continue
    nf = FP['probe nearF'][i]; bf = FP['probe bandF'][i]
    print('%5d %s | F %s | L %s | nearF%s %s bandF%s | hashEq %s' % (j, iso(F['times'][i]), t(FP, i), t(LP, j),
          '*' if nf is not None and nf < T0 else ' ', iso(nf), '*' if bf is not None and bf < T0 else ' ',
          (FP['probe nA' if s == 250 else 'probe nB'][i] == LP['probe nA' if s == 250 else 'probe nB'][j]) and same(FP['probe hA' if s == 250 else 'probe hB'][i], LP['probe hA' if s == 250 else 'probe hB'][j])))
