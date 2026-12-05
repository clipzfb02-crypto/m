# R10: sensitivity of the significant H6 results to the bootstrap block length, and of the BH list (B.8) to
# coarser dependence corrections. E3 used 4-day (1h) and 2-day (5m) calendar blocks and date-clustered SEs.
import sys, json
import numpy as np
sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E3_dol_hypotheses")
import e3lib as L, models as M
import r10lib as R

out = []
newp = {}
KEYS = ["kind", "logage", "fresh", "touch", "prior_sweeps", "n_opp", "stack", "lvr2", "session", "mom", "htf"]
for tf in ("1h", "5m"):
    Rr, T, Lb = M.load_tf(tf)
    D = Rr.reset_index(drop=True)
    ism, oom = D.is_.values, D.oos.values
    y = D.hit60.values.astype(float); dk = D.dk.values
    des = M.Design(D, ism); X0, n0 = des.base()
    p0 = M.predict(M.fit(X0[ism], y[ism]), X0[oom])
    boots = {Lb_: M.Boot(dk[oom], Lb_, nrep=2000, nrep_auc=1, seed=41) for Lb_ in (Lb, 10, 20)}
    for fk in KEYS:
        e, en = M.factor(D, fk)
        X1, _ = des.add(X0, n0, [(e, en)])
        p1 = M.predict(M.fit(X1[ism], y[ism]), X1[oom])
        diff = M.brier(p0, y[oom]) - M.brier(p1, y[oom])
        cells = []
        for Lb_, B in boots.items():
            m, lo, hi, se = B.mean(diff)
            pv = L.p_from_ci(m, se)
            cells.append(f"block {Lb_:2d}d: {1e4*m:+.2f} [{1e4*lo:+.2f},{1e4*hi:+.2f}] p={pv:.4f}")
            if Lb_ == 10:
                newp[f"{tf} +{fk}"] = pv
        s = f"{tf} +{fk:13s} " + " | ".join(cells)
        print(s, flush=True); out.append(s)

# BH over the 44 primary tests: E3 version vs R10 robustness version
prim = json.load(open(L.OUT + "primary_tests.json"))
p_e3 = np.array([r["p"] for r in prim])
p_r10 = p_e3.copy()
for i, r in enumerate(prim):
    if r["family"] == "H6":
        p_r10[i] = newp[r["test"]]
    if r["test"] == "1h IS opposing-FVG coef":
        p_r10[i] = 0.01037          # week-clustered SE (r10_models.txt)
q_e3, q_r10 = L.bh(p_e3), L.bh(p_r10)
out.append("\nBH q < 0.05 over the 44 primary tests:")
for lab, q, p in (("E3 (date clusters, 2/4-day blocks)", q_e3, p_e3), ("R10 (week clusters for H4b, 10-day blocks for H6)", q_r10, p_r10)):
    sel = [f"{prim[i]['family']} {prim[i]['test']} (p={p[i]:.4f}, q={q[i]:.4f})" for i in np.argsort(q) if q[i] < 0.05]
    out.append(f"  {lab}: " + "; ".join(sel))
print("\n".join(out[-3:]))
open(R.OUT + "r10_blocks.txt", "w").write("\n".join(out))
