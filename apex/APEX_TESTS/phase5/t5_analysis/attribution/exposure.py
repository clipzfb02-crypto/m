#!/usr/bin/env python3
"""Exposure of the T-ATTR predicate: the share of later bars j >= W on which a "DOL Price" disagreement WOULD be
attributed (whatever the plots do), i.e. how much the rule could excuse.

usage: exposure.py FULL.json LATER.json SKIP [W]
"""
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from attr_rule import keymin, tenure_starts  # noqa: E402

F, L, s = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])), int(sys.argv[3])
W = int(sys.argv[4]) if len(sys.argv) > 4 else 199
n = len(L["times"])
TW, T0 = L["times"][W], L["times"][0]
PF, PL = F["plots"]["DOL Price"], L["plots"]["DOL Price"]
stF, stL = tenure_starts(PF), tenure_starts(PL)
for key in ("probe tgtFormT", "probe tgtFormT,probe nearF"):
    KF, KL = keymin(F["plots"], key), keymin(L["plots"], key)

    def direct(j):
        return (KF[s + j] is not None and KF[s + j] < TW) or (KL[j] is not None and KL[j] < TW)

    def ten(j):
        xs = []
        if PF[s + j] is not None:
            sf = stF[s + j] - s
            if sf < 0:
                return True
            xs += [sf - 1, sf]
        if PL[j] is not None:
            xs += [stL[j] - 1, stL[j]]
        return any(direct(x) for x in xs if x >= 0)

    d = [j for j in range(W, n) if direct(j)]
    d1 = [j for j in range(W, n) if direct(j) or direct(j - 1)]
    dt = [j for j in range(W, n) if direct(j) or direct(j - 1) or ten(j)]
    print(f"  key {key!r}: direct {len(d)} ({100 * len(d) / (n - W):.2f} %), +lag 1 {len(d1)} "
          f"({100 * len(d1) / (n - W):.2f} %), +tenure {len(dt)} ({100 * len(dt) / (n - W):.2f} %) of {n - W} bars "
          f"j >= W; last attributable bar {dt[-1] if dt else None}")
