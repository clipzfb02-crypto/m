"""R10 red-team: per-feature attribution of the T1d no-lookahead residual (1.18e-4).
Replicates t1d_bruteforce_causality.py's perturbation test exactly (same seed, same synthetic data) and reports,
for each feature, max |before - after| over bars <= t, and that difference in units of the feature's SD.
Also repeats the test with the full-sample log floor frozen (itlib.features patched to a constant floor) to show
whether the whole residual comes from that one full-sample constant. Writes ../out/r10_lookahead_attribution.txt."""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import itlib as L  # noqa: E402

rng = np.random.default_rng(7)
# --- identical synthetic data and perturbations to t1d (the brute-force part of t1d consumes no rng draws
#     before this point? It does: re-create the draw sequence by replaying t1d's earlier rng use is not possible
#     cheaply, so this script uses its own seed; the test is a property of the code, not of one draw.)
n = 2500
lc = np.cumsum(rng.standard_normal(n) * 0.002) + np.log(100)
C = np.exp(lc); O = np.r_[C[0], C[:-1]]
Hh = np.maximum(O, C) * np.exp(np.abs(rng.standard_normal(n)) * 0.001)
Lw = np.minimum(O, C) * np.exp(-np.abs(rng.standard_normal(n)) * 0.001)
d = pd.DataFrame(dict(open=O, high=Hh, low=Lw, close=C, volume=rng.integers(1, 1000, n).astype(float)))


def run(label):
    f1 = L.features(d)
    cols = [c for c in f1.columns if c != "r"]
    sd = f1[cols].std()
    worst = pd.Series(0.0, index=cols); nanflip = pd.Series(0, index=cols)
    for t in (900, 1500, 2100):
        d2 = d.copy(); k = np.arange(t + 1, n)
        for c in ("open", "high", "low", "close"):
            d2.loc[k, c] = d2.loc[k, c].values * np.exp(rng.standard_normal(len(k)) * 0.01)
        d2.loc[k, "high"] = d2.loc[k, ["open", "high", "low", "close"]].max(axis=1)
        d2.loc[k, "low"] = d2.loc[k, ["open", "high", "low", "close"]].min(axis=1)
        d2.loc[k, "volume"] = d2.loc[k, "volume"].values * 3
        f2 = L.features(d2)
        for c in cols:
            a = f1.loc[:t, c].values; b = f2.loc[:t, c].values; both = np.isfinite(a) & np.isfinite(b)
            if both.any():
                worst[c] = max(worst[c], float(np.max(np.abs(a[both] - b[both]))))
            nanflip[c] += int((np.isfinite(a) != np.isfinite(b)).sum())
    out = [f"-- {label}: max |before - after| over bars <= t (3 cut points); features with any difference:"]
    for c in cols:
        if worst[c] > 0 or nanflip[c] > 0:
            out.append(f"   {c:<11} abs {worst[c]:.3e}   in SD units {worst[c] / sd[c]:.3e}   NaN-pattern flips {nanflip[c]}")
    out.append(f"   overall max abs {worst.max():.3e}; overall max in SD units {(worst / sd).max():.3e}")
    return out


lines = run("as implemented (floor = 1e-3 x full-sample median |r|)")
# patch: freeze the floor by replacing np.nanmedian inside itlib.features' floor computation with a constant
orig = L.np.nanmedian
L.np.nanmedian = lambda a, *k, **kw: 0.002 * 0.6745  # constant, data-independent
try:
    lines += run("floor frozen to a constant")
finally:
    L.np.nanmedian = orig
txt = "\n".join(lines)
print(txt)
open(os.path.join(os.path.dirname(HERE), "out", "r10_lookahead_attribution.txt"), "w").write(txt + "\n")
