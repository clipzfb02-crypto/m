"""E10 Q1 descriptive add-on: group means of e for the high/low volume groups (N1 5m), to read the direction of H1.x."""
import sys
import numpy as np
sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E10_volume_vwap")
import e10lib as L, common as C, q1_volume_events as Q
name, d, fut = C.datasets("primary")[0]
d = Q.add_vol_feats(d, False); E = Q.events(d, 24); E = E[E.res.isin(["U", "D"])]
out = []
for sp in ["IS", "OOS"]:
    for cls in ["HOLD", "REJECT"]:
        X = E[(E.split == sp) & (E.cls == cls)]
        for feat, hi, lo in [("rvol", 1.5, 0.8), ("vpct", 0.8, 0.4)]:
            for lab, m in [("high", X[feat] >= hi), ("mid", (X[feat] < hi) & ((X[feat] >= lo) if feat == "rvol" else (X[feat] > lo))),
                           ("low", (X[feat] < lo) if feat == "rvol" else (X[feat] <= lo))]:
                Y = X[m]
                if len(Y) < 20: continue
                est, a, b, _, p = L.block_boot_mean(Y.e.values, Y.blk.values, 1000)
                s = f"{sp} {cls:6s} {feat} {lab:4s} n={len(Y):5d} e={est*100:+.1f} pp [{a*100:+.1f}, {b*100:+.1f}] P(cont)={(Y.res=='U').mean():.3f} g={Y.g.mean():.3f} mean range/ATR={Y.rng.mean():.2f}"
                print(s); out.append(s)
# correlation of volume features with bar range (why the stratification matters)
X = E
out.append(f"corr(rvol, range/ATR) = {np.corrcoef(np.log(X.rvol.dropna()), X.rng[X.rvol.notna()])[0,1]:.3f}; corr(vpct, range/ATR) = {np.corrcoef(X.vpct.dropna(), X.rng[X.vpct.notna()])[0,1]:.3f}")
print(out[-1])
open(L.OUT + "q1_groupmeans.txt", "w").write("\n".join(out) + "\n")
