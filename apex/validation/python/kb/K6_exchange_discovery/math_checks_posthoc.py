"""POST-HOC diagnostic (not pre-registered): does the case-ii ILS depend on the VECM lag order or on the noise ratio?"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from k6common import vecm_shares, dump
rng = np.random.default_rng(7)
T = 200_000
res = {}
for ratio in (1.0, 4.0):
    m = np.cumsum(rng.standard_normal(T))
    s1 = 0.5; s2 = 0.5 * np.sqrt(ratio)
    p1 = m + s1 * rng.standard_normal(T); p2 = m + s2 * rng.standard_normal(T)
    valid = np.ones(T, bool); valid[0] = False; run = np.zeros(T, int)
    for p in (1, 2, 10, 30):
        r = vecm_shares(p1, p2, valid, run, p)
        res[f"var_ratio{ratio:g}_p{p}"] = {k: round(r[k], 4) for k in ("CS1", "IS1_lo", "IS1_hi", "IS1_mid", "ILS1")}
dump("math_checks_posthoc.json", res)
for k, v in res.items(): print(k, v)
