"""R10 R4 (descriptive, not pre-registered): does the D3 recommendation survive freezing? D3 recommends a frozen
HEUR2-type surface (spline in ln(d/ATR) + ln(ATR14/ATR100) + side) and at least a frozen Platt map. E15 only tested
HEUR1/HEUR2 re-fitted on each dataset's own Dev. Here: HEUR2-UNI and HEUR1-UNI are fitted once on the pooled Dev rows
of all 12 datasets (as LR15-UNI was) and scored on each dataset's untouched Test against the per-dataset HEUR1.
Same day-block moving bootstrap as e15analyze (B = 5,000), Holm across the 12 datasets."""
import pickle, math, sys
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
sys.path.insert(0, "/home/user/m/apex/validation/python"); sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E15_ml_models")
import apexstats as S
import e15models as M
OUT = "/home/user/m/apex/validation/python/experiments/E15_ml_models/out"
DSS = ["NQL_1h", "ES_1h", "YM_1h", "RTY_1h", "CL_1h", "BTC_1h", "NQL_15m", "NQL_5m", "NQ_5m", "ES_5m", "YM_5m", "RTY_5m"]
INS = {d: d.split("_")[0].replace("NQL", "NQ") for d in DSS}
BPD = {"5m": 276, "15m": 92, "1h": 23}
def ll(y, p):
    p = np.clip(p, .005, .995); return -(y*np.log(p)+(1-y)*np.log(1-p))
def holm(p):
    p = np.asarray(p); o = np.argsort(p); m = len(p); adj = np.empty(m); run = 0
    for r, i in enumerate(o):
        run = max(run, (m-r)*p[i]); adj[i] = min(1, run)
    return adj
for rk, H in (("a20", 20), ("a60", 60)):
    R15 = {d: pickle.load(open(f"{OUT}/rows15_{d}.pkl", "rb"))[rk] for d in DSS}
    RUN = {d: pickle.load(open(f"{OUT}/run_{d}.pkl", "rb"))["runs"][rk]["folds"]["test"] for d in DSS}
    dev = pd.concat([R15[d][R15[d].dev] for d in DSS], ignore_index=True)
    kn = np.quantile(dev.log_d.values, [0.05, 0.275, 0.5, 0.725, 0.95])
    Xd = M.heur2_design(dev.log_d.values, dev.lvr.values, dev.side.values, kn)
    pr = M.Prep().fit(Xd)
    h2 = LogisticRegression(C=1e4, max_iter=5000).fit(pr.transform(Xd), dev.y.values)
    h1 = LogisticRegression(C=1.0, max_iter=2000).fit(dev[["hz"]].values, dev.y.values)
    # per asset class (equity index futures / CL / BTC) frozen HEUR2
    cls = {d: ("EQ" if INS[d] in ("NQ", "ES", "YM", "RTY") else INS[d]) for d in DSS}
    h2c = {}
    for c in set(cls.values()):
        dv = pd.concat([R15[d][R15[d].dev] for d in DSS if cls[d] == c], ignore_index=True)
        knc = np.quantile(dv.log_d.values, [0.05, 0.275, 0.5, 0.725, 0.95])
        Xc = M.heur2_design(dv.log_d.values, dv.lvr.values, dv.side.values, knc); prc = M.Prep().fit(Xc)
        h2c[c] = (knc, prc, LogisticRegression(C=1e4, max_iter=5000).fit(prc.transform(Xc), dv.y.values))
    rows = {}
    for d in DSS:
        te = R15[d][R15[d].test].reset_index(drop=True); e = RUN[d]
        assert np.array_equal(te.t.values, e["t"]) and np.array_equal(te.y.values, e["y"])
        y = te.y.values.astype(float)
        P = {"HEUR2-UNI": h2.predict_proba(pr.transform(M.heur2_design(te.log_d.values, te.lvr.values, te.side.values, kn)))[:, 1],
             "HEUR1-UNI": h1.predict_proba(te[["hz"]].values)[:, 1]}
        knc, prc, mc = h2c[cls[d]]
        P["HEUR2-CLASS"] = mc.predict_proba(prc.transform(M.heur2_design(te.log_d.values, te.lvr.values, te.side.values, knc)))[:, 1]
        u, inv = np.unique(e["sess"], return_inverse=True); nd = len(u)
        tf = d.split("_")[1]; bpd = 24 if d.startswith("BTC") else BPD[tf]
        idx = S.moving_block_bootstrap_indices(nd, math.ceil(H/bpd)+1, 5000, np.random.default_rng(len(rows)+H))
        for m, p in P.items():
            for bk in ("HEUR1", "HEUR2"):
                dv_ = ll(y, e["P"][bk]) - ll(y, p)
                s = np.bincount(inv, weights=dv_, minlength=nd); c = np.bincount(inv, minlength=nd).astype(float)
                bs = s[idx].sum(1)/c[idx].sum(1)
                rows.setdefault((m, bk), {})[d] = (100*s.sum()/c.sum()/ll(y, e["P"][bk]).mean(), min(1, 2*min((bs <= 0).mean(), (bs >= 0).mean())))
            sl = S.calibration_slope(np.clip(p, .005, .995), y)["slope"]
            rows.setdefault((m, "slope"), {})[d] = (sl, 0)
    print(f"== {rk}: pooled Dev n = {len(dev)}")
    for (m, bk), dd in rows.items():
        if bk == "slope":
            v = [dd[d][0] for d in DSS]
            print(f"{m:12s} Test cal slope: median {np.median(v):.2f}, in [0.8,1.25] on {sum(0.8 <= x <= 1.25 for x in v)}/12")
            continue
        adj = holm([dd[d][1] for d in DSS]); ps = [DSS[i] for i in range(12) if dd[DSS[i]][0] > 0 and adj[i] < 0.05]
        print(f"{m:12s} vs per-dataset {bk}: pass {len(ps)}/12 ({len(set(INS[x] for x in ps))} instr), median {np.median([dd[d][0] for d in DSS]):+.2f} % | "
              + " ".join(f"{d} {dd[d][0]:+.2f}" for d in DSS))
