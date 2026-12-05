"""R10 (2026-12-03): LR15-UNI (a20) refitted exactly as e15analyze.uni_fit (pooled Dev rows, Prep, L2 C = 1), checked
against the stored per-dataset Test log loss, then tested vs HEUR1 with the size-calibrated test of r10b_stats.py §4
(block sign-flip null, 500 replicates, calibration on the bootstrap z, Holm across the 12 datasets)."""
import math, pickle, sys
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E15_ml_models")
import e15feat as F, e15models as M
OUT = "/home/user/m/apex/validation/python/experiments/E15_ml_models/out"
DSS = ["NQL_1h", "ES_1h", "YM_1h", "RTY_1h", "CL_1h", "BTC_1h", "NQL_15m", "NQL_5m", "NQ_5m", "ES_5m", "YM_5m", "RTY_5m"]
INS = {d: d.split("_")[0].replace("NQL", "NQ") for d in DSS}
BPD = {"1h": 23, "15m": 92, "5m": 276}
rng = np.random.default_rng(31415)
def llv(y, p):
    p = np.clip(p, .005, .995); return -(y*np.log(p)+(1-y)*np.log(1-p))
def mbb(nd, blk, B):
    st = rng.integers(0, nd-blk+1, size=(B, math.ceil(nd/blk)))
    return (st[:, :, None]+np.arange(blk)).reshape(B, -1)[:, :nd]
def holm(p):
    p = np.asarray(p); o = np.argsort(p); a = np.empty(len(p)); r_ = 0
    for r, i in enumerate(o):
        r_ = max(r_, (len(p)-r)*p[i]); a[i] = min(1, r_)
    return a
A = pickle.load(open(f"{OUT}/analysis.pkl", "rb"))
r15 = {d: pickle.load(open(f"{OUT}/rows15_{d}.pkl", "rb"))["a20"] for d in DSS}
cols = F.LR15["a"]
dev = pd.concat([r15[d][r15[d].dev] for d in DSS], ignore_index=True)
pr = M.Prep().fit(dev[cols].values.astype(float))
mdl = LogisticRegression(C=1.0, max_iter=3000).fit(pr.transform(dev[cols].values.astype(float)), dev.y.values.astype(int))
pc, est, mism = [], [], 0.0
for d in DSS:
    e = pickle.load(open(f"{OUT}/run_{d}.pkl", "rb"))["runs"]["a20"]["folds"]["test"]
    te = r15[d][r15[d].test]
    p = np.clip(mdl.predict_proba(pr.transform(te[cols].values.astype(float)))[:, 1], .005, .995)
    y = e["y"].astype(float)
    mism = max(mism, abs(llv(y, p).mean() - A["uni"]["a20"]["per_ds"][d]["metrics"]["ll"]))
    dv = llv(y, e["P"]["HEUR1"]) - llv(y, p)
    u, inv = np.unique(e["sess"], return_inverse=True)
    s = np.bincount(inv, weights=dv); c = np.bincount(inv).astype(float); nd = len(s)
    blk = math.ceil(20/(24 if d.startswith("BTC") else BPD[d.split("_")[1]]))+1
    i0 = mbb(nd, blk, 5000); z = (s.sum()/c.sum())/(s[i0].sum(1)/c[i0].sum(1)).std()
    bid = np.arange(nd)//blk; zn = []
    for _ in range(500):
        sn = s*rng.choice([-1., 1.], size=bid.max()+1)[bid]; i1 = mbb(nd, blk, 1000)
        zn.append(abs((sn.sum()/c.sum())/(sn[i1].sum(1)/c[i1].sum(1)).std()))
    pc.append((1+np.sum(np.array(zn) >= abs(z)))/501); est.append(s.sum()/c.sum())
adj = holm(pc); ps = [DSS[i] for i in range(12) if est[i] > 0 and adj[i] < 0.05]
print(f"LR15-UNI refit: max |Test LL - stored| = {mism:.1e}")
print(f"LR15-UNI vs HEUR1 (a20), size-calibrated: pass {len(ps)}/12 ({len({INS[x] for x in ps})} instr) {ps}")
print("   calibrated raw p:", {DSS[i]: round(float(pc[i]), 4) for i in range(12)})
