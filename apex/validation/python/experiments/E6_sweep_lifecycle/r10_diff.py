# R10 red-team (E6): compare the outputs before (out/<old>/) and after (out/) R10 code fixes.
# Usage: python r10_diff.py [old_dir = pre_r10] [out_name = diff.txt]
#   pre_r10  -> diff.txt     : before the 2026-11-30 fixes (as-of O, UNC CIs) vs now (cumulative, incl. later fixes)
#   pre_r10c -> diff_dst.txt : before the 2026-12-03 fix (BTC DST duplicate hour) vs now
# Walks every numeric leaf of res_<tf>.json / unc_<tf>.json / explore_*.json / expiry_*.json and reports the largest
# absolute differences, and counts events whose race code or geometry g changed (opposite level priced as of td).
# Output: out/r10/diff.txt
import json, os, sys
import numpy as np, pandas as pd

OUT = "/home/user/m/apex/validation/python/experiments/E6_sweep_lifecycle/out/"
OLD = OUT + (sys.argv[1] if len(sys.argv) > 1 else "pre_r10") + "/"
OUTNAME = sys.argv[2] if len(sys.argv) > 2 else "diff.txt"
lines = []
P_ = lambda *a: (lines.append(" ".join(str(x) for x in a)), print(" ".join(str(x) for x in a), flush=True))


def leaves(x, path=""):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from leaves(v, f"{path}/{k}")
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from leaves(v, f"{path}[{i}]")
    elif isinstance(x, (int, float)) and not isinstance(x, bool):
        yield path, float(x)
    elif isinstance(x, str):
        try:
            yield path, float(x)
        except ValueError:
            pass


for fn in sorted(f for f in os.listdir(OLD) if f.endswith(".json")):
    if not os.path.exists(OUT + fn):
        continue
    a = dict(leaves(json.load(open(OLD + fn)))); b = dict(leaves(json.load(open(OUT + fn))))
    common = [k for k in a if k in b and np.isfinite(a[k]) and np.isfinite(b[k])]
    d = {k: abs(a[k] - b[k]) for k in common}
    big = sorted(((v, k) for k, v in d.items() if v > 5e-4), reverse=True)
    P_(f"{fn}: {len(common)} numeric leaves; changed {sum(v > 1e-12 for v in d.values())}; > 0.0005: {len(big)}; "
       f"only old {len(set(a) - set(b))}; only new {len(set(b) - set(a))}")
    for v, k in big[:12]:
        P_(f"    {k}: {a[k]:.5f} -> {b[k]:.5f}")
for tf in ("1h", "15m", "5m"):
    for kind in ("E", "P"):
        o = pd.read_pickle(OLD + f"{kind}_{tf}.pkl"); n = pd.read_pickle(OUT + f"{kind}_{tf}.pkl")
        if len(o) != len(n):
            P_(f"{kind}_{tf}: rows {len(o)} -> {len(n)} (row-wise comparison skipped)")
            continue
        msg = []
        for col in ("ALL", "C1", "C2", "C3"):
            for X in (0.5, 1.0, 2.0):
                cc = f"code_{col}_{X}"; gg = f"g_{col}_{X}"
                dc = int((o[cc].values != n[cc].values).sum())
                dg = np.abs(o[gg].values - n[gg].values); dg = dg[np.isfinite(dg)]
                msg.append(f"{col}/X{X}: code {dc}, g {int((dg > 1e-12).sum())} (max {dg.max() if len(dg) else 0:.3f})")
        P_(f"{kind}_{tf} ({len(n)} rows): " + "; ".join(msg))
open(OUT + "r10/" + OUTNAME, "w").write("\n".join(lines) + "\n")
