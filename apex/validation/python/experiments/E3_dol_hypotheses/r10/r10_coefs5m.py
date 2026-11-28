# R10: is the 5m level-type (kind) coefficient pattern (SES +, PD -, PW -) present in BOTH NQL and the CME 5m sets?
# Week-clustered SEs (sandwich from r10_coefs). Also the OOS observed-vs-BASE gap by kind within each group.
import sys
import numpy as np, pandas as pd
from scipy.stats import norm
sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E3_dol_hypotheses")
import e3lib as L, models as M
import r10lib as R
from r10_coefs import sandwich
out = []
Rr, T, Lb = M.load_tf("5m")
for lab, keep in (("NQL only", Rr.ds == "NQL"), ("CME 5m only", Rr.ds != "NQL")):
    D = Rr[keep].reset_index(drop=True)
    ism, oom = D.is_.values, D.oos.values
    des = M.Design(D, ism); X0, n0 = des.base()
    e, en = M.factor(D, "kind"); X1, n1 = des.add(X0, n0, [(e, en)])
    y = D.hit60.values.astype(float)
    r = M.fit(X1[ism], y[ism]); b = r.params
    se, nc = sandwich(X1[ism], y[ism], b, (D.dk.values[ism] + 3) // 7)
    cells = [f"{k}: b={b[n1.index(k)]:+.3f} se={se[n1.index(k)]:.3f} p={2*(1-norm.cdf(abs(b[n1.index(k)]/se[n1.index(k)]))):.3g}" for k in en]
    p0 = M.predict(M.fit(X0[ism], y[ism]), X0[oom])
    gaps = []
    for kd in (L.SW, L.SES, L.PD, L.PW, L.FVG):
        mk = D.kind.values[oom] == kd
        if mk.sum():
            gaps.append(f"{L.KNAME[kd]} obs {y[oom][mk].mean():.3f} vs BASE {p0[mk].mean():.3f} (n={mk.sum()})")
    s = f"5m {lab:11s} IS n={ism.sum()} week clusters {nc}: " + "; ".join(cells) + "\n      OOS by kind: " + "; ".join(gaps)
    print(s, flush=True); out.append(s)
open(R.OUT + "r10_coefs5m.txt", "w").write("\n".join(out))
