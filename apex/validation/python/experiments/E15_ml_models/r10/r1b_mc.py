"""R10 R1b: Monte Carlo sensitivity of the (a) pass counts. Same moving-block day bootstrap as e15analyze (apexstats),
same block length, but B = 20,000 and 3 different seeds; raw p and Holm-adjusted p per dataset."""
import pickle, math, sys
import numpy as np
sys.path.insert(0, "/home/user/m/apex/validation/python")
import apexstats as S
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
E = {}
for ds in DSS:
    E[ds] = pickle.load(open(f"{OUT}/run_{ds}.pkl", "rb"))["runs"]
NB = 20000
for rk, H in (("a20", 20), ("a60", 60)):
    for m, bk in (("LR15", "HEUR1"), ("HEUR2", "HEUR1"), ("LR15", "HEUR2"), ("TREE", "HEUR1"), ("LR", "HEUR1")):
        for seed in (11, 22, 33):
            raw, pct = [], []
            for ds in DSS:
                e = E[ds][rk]["folds"]["test"]; y = e["y"].astype(float)
                d = ll(y, e["P"][bk]) - ll(y, e["P"][m])
                u, inv = np.unique(e["sess"], return_inverse=True); nd = len(u)
                s = np.bincount(inv, weights=d, minlength=nd); c = np.bincount(inv, minlength=nd).astype(float)
                tf = ds.split("_")[1]; bpd = 24 if ds.startswith("BTC") else BPD[tf]
                idx = S.moving_block_bootstrap_indices(nd, math.ceil(H/bpd)+1, NB, np.random.default_rng(seed*100+len(raw)))
                bs = s[idx].sum(1)/c[idx].sum(1)
                raw.append(min(1, 2*min((bs <= 0).mean(), (bs >= 0).mean()))); pct.append(s.sum()/c.sum())
            adj = holm(raw)
            ps = [DSS[i] for i in range(12) if pct[i] > 0 and adj[i] < 0.05]
            print(f"{rk} {m} vs {bk} seed {seed}: pass {len(ps)}/12 ins {len(set(INS[d] for d in ps))} | "
                  + " ".join(f"{DSS[i]}:{raw[i]:.4f}/{adj[i]:.3f}" for i in range(12) if 0.0005 < adj[i] < 0.3 or (pct[i] > 0 and adj[i] >= 0.03 and adj[i] < 0.2)), flush=True)
