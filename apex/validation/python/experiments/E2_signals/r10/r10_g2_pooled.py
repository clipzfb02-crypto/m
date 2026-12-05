"""R10: does the pooled IS 'BALANCED gross edge' (explore.md (a)) survive the repaired guard g2 for ES/YM/RTY?
Pooled IS/OOS gross R with g1 trades vs g1 for NQ/CL/BTC + g2 trades for ES/YM/RTY. Writes out/r10/g2_pooled.txt."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); E2 = os.path.dirname(HERE)
sys.path.insert(0, E2)
import json
import e2data as D, e2features as FE  # noqa
from run_e2 import CANDS  # noqa
OUT = os.path.join(E2, "out")
ATR = {}
def gross(d, tr):
    if d not in ATR:
        df, _ = D.load(d); ATR[d] = FE.wilder_atr(df.high.values, df.low.values, df.close.values)
    meta = json.load(open(os.path.join(OUT, f"res_{d}.json")))["meta"]
    cpt = meta["cost_side"] * (tr[:, 3] + tr[:, 4]) if meta["pct"] else 2 * meta["cost_side"]
    return tr[:, 7] + cpt / ATR[d][tr[:, 0].astype(int)]
rows = []
for v in CANDS:
    k = v.replace("|", "__")
    for seg, kk in (("IS", k + "__IS"), ("OOS", k)):
        res = []
        for g in ("g1", "g2"):
            parts = []
            for d in D.DATASETS:
                f = f"trades_{d}_g2.npz" if (g == "g2" and d in ("ES_1h", "YM_1h", "RTY_1h")) else f"trades_{d}.npz"
                T = np.load(os.path.join(OUT, f))
                if kk in T and len(T[kk]):
                    parts.append(gross(d, T[kk]))
            x = np.concatenate(parts); res.append((len(x), x.mean()))
        rows.append(f"{v:28s} {seg:3s} gross R  g1: n {res[0][0]:5d} {res[0][1]:+.3f}   g2(ES/YM/RTY): n {res[1][0]:5d} {res[1][1]:+.3f}")
        print(rows[-1], flush=True)
open(os.path.join(OUT, "r10", "g2_pooled.txt"), "w").write("\n".join(rows) + "\n")
