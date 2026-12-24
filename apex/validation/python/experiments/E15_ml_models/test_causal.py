"""Prefix (no-lookahead) test: features computed on bars [0, m) must equal the full-sample features at every t < m.
Also checks the candidate-level arrays. Run: python -I test_causal.py ES_1h 3000"""
import sys
import time

import numpy as np

sys.path.insert(0, __file__.rsplit("/", 1)[0])
import e15data  # noqa: E402
import e15feat as F  # noqa: E402

name = sys.argv[1] if len(sys.argv) > 1 else "ES_1h"
m = int(sys.argv[2]) if len(sys.argv) > 2 else 3000
d, meta = e15data.load(name)
t0 = time.time()
feat, aux = F.build_features(d, meta)
print(name, "features", feat.shape, f"{time.time() - t0:.1f}s")
dp = d.iloc[:m].reset_index(drop=True)
featp, auxp = F.build_features(dp, meta)
bad = []
for k in feat.columns:
    a = feat[k].values[:m]
    b = featp[k].values
    same = (np.isclose(a, b, rtol=1e-9, atol=1e-9) | (np.isnan(a) & np.isnan(b)))
    if not same[F.WARM:].all():
        bad.append((k, int((~same[F.WARM:]).sum())))
for k in ("cand_px", "cand_stack", "cand_pfvg", "cand_dopp"):
    a = aux[k][:m]
    b = auxp[k]
    same = (np.isclose(a, b) | (np.isnan(a) & np.isnan(b)))
    if not same[F.WARM:].all():
        bad.append((k, int((~same[F.WARM:]).sum())))
print("prefix mismatches (feature, count):", bad if bad else "NONE")
print(feat.iloc[F.WARM:].describe().T[["count", "mean", "std", "min", "max"]].to_string())
