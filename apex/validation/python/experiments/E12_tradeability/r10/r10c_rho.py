"""R10 (2026-12-04): Spearman rho(TQ, CRR) over the P0 OOS trades of all 25 cells (18 price series; NQ/MNQ and ES/MES
share trades and differ in cost), from out/p3/*.npz. T3c reports the 18 price series only.
usage: r10c_rho.py"""
import glob
import os
import sys
import numpy as np
from scipy.stats import spearmanr

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import e12lib as L  # noqa: E402

MICRO = {"NQ": ["NQ", "MNQ"], "ES": ["ES", "MES"]}
vals = []
for f in sorted(glob.glob(os.path.join(HERE, "out", "p3", "*.npz"))):
    tag = os.path.basename(f)[:-4]
    if tag.endswith("_g2"):
        continue
    ser = tag.split("_")[0]
    Z = np.load(f)
    k = "sp|P0|OOS"
    S, D, EM, C = Z[k + "|S"], Z[k + "|D"], Z[k + "|EM"], Z[k + "|C"]
    out = []
    for i in MICRO.get(ser, [ser]):
        c = L.cost_price(i, C)
        Rw = np.where(np.isfinite(D), np.minimum(D, EM), EM)
        r = spearmanr((Rw - c) / (S + c), c / S)[0]
        vals.append((f"{i} {tag}", r))
        out.append(f"{i} {r:+.3f}")
    print(tag, " | ".join(out))
v = np.array([x[1] for x in vals])
print(f"cells {len(v)}: rho(TQ, CRR) {v.min():+.3f} ({vals[int(v.argmin())][0]}) to {v.max():+.3f} ({vals[int(v.argmax())][0]})")
