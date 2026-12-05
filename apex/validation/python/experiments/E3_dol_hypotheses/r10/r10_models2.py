# R10: does the volatility-regime (lvr) gain hold inside globally-chronological subsets? E3's pooled split is
# chronological per dataset only (e.g. pooled 5m IS contains CME rows from 2026 while NQL OOS is 2024-25; pooled
# 1h IS contains CME 2025 while BTC OOS is 2021-25). Fitting within one asset group removes that.
import sys
import numpy as np
sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E3_dol_hypotheses")
import e3lib as L, models as M
import r10lib as R

out = []
for tf, groups in (("1h", (("BTC only", ["BTC"]), ("CME only", ["NQ", "ES", "YM", "RTY", "CL"]))),
                   ("5m", (("NQL only", ["NQL"]), ("CME 5m only", ["NQ", "ES", "YM", "RTY", "CL"])))):
    Rr, T, Lb = M.load_tf(tf)
    for lab, dss in groups:
        D = Rr[Rr.ds.isin(dss)].reset_index(drop=True)
        si, so = D.is_.values, D.oos.values
        y = D.hit60.values.astype(float)
        des = M.Design(D, si)
        Xb, nb = des.base()
        j = nb.index("lvr")
        Xn = np.delete(Xb, j, axis=1)
        r1 = M.fit(Xb[si], y[si], groups=D.dk.values[si]); r0 = M.fit(Xn[si], y[si])
        B = M.Boot(D.dk.values[so], Lb, seed=45)
        p0, p1 = M.predict(r0, Xn[so]), M.predict(r1, Xb[so])
        m, lo, hi, se = B.mean(M.brier(p0, y[so]) - M.brier(p1, y[so]))
        s = (f"{tf} {lab:12s} IS n={si.sum():6d} OOS n={so.sum():6d}: lvr coef {r1.params[j]:+.3f} (se {r1.bse[j]:.3f}); "
             f"OOS dBrier BASE vs BASE-without-lvr {1e4*m:+.2f}e-4 [{1e4*lo:+.2f},{1e4*hi:+.2f}] p={L.p_from_ci(m, se):.4f}; "
             f"dAUC {M.auc(p1, y[so]) - M.auc(p0, y[so]):+.4f}")
        print(s, flush=True); out.append(s)
open(R.OUT + "r10_models2.txt", "w").write("\n".join(out))
