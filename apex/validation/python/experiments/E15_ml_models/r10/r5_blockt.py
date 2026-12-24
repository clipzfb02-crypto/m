"""R10 R5: alternative inference for the (a) H=20 pass counts: t-test (and sign-flip randomisation) on the means of
non-overlapping day blocks (block = ceil(H/bars_per_day)+1 days, as in A8), then Holm. Checks whether the
moving-block bootstrap is anti-conservative on the 16-day CME 5m Test windows."""
import pickle, math
import numpy as np
from scipy import stats
OUT = "/home/user/m/apex/validation/python/experiments/E15_ml_models/out"
DSS = ["NQL_1h", "ES_1h", "YM_1h", "RTY_1h", "CL_1h", "BTC_1h", "NQL_15m", "NQL_5m", "NQ_5m", "ES_5m", "YM_5m", "RTY_5m"]
INS = {d: d.split("_")[0].replace("NQL", "NQ") for d in DSS}
BPD = {"5m": 276, "15m": 92, "1h": 23}
rng = np.random.default_rng(5)
def ll(y, p):
    p = np.clip(p, .005, .995); return -(y*np.log(p)+(1-y)*np.log(1-p))
def holm(p):
    p = np.asarray(p); o = np.argsort(p); m = len(p); adj = np.empty(m); run = 0
    for r, i in enumerate(o):
        run = max(run, (m-r)*p[i]); adj[i] = min(1, run)
    return adj
E = {d: pickle.load(open(f"{OUT}/run_{d}.pkl", "rb"))["runs"]["a20"]["folds"]["test"] for d in DSS}
for m, bk in (("LR15", "HEUR1"), ("HEUR2", "HEUR1"), ("LR15", "HEUR2")):
    pt, pr_, est, nb = [], [], [], []
    for d in DSS:
        e = E[d]; y = e["y"].astype(float); dv = ll(y, e["P"][bk]) - ll(y, e["P"][m])
        u, inv = np.unique(e["sess"], return_inverse=True)
        tf = d.split("_")[1]; bpd = 24 if d.startswith("BTC") else BPD[tf]; blk = math.ceil(20/bpd)+1
        bid = inv // blk
        s = np.bincount(bid, weights=dv); c = np.bincount(bid).astype(float); x = s/c
        pt.append(stats.ttest_1samp(x, 0).pvalue)
        # sign-flip randomisation on block sums (weights by rows)
        obs = s.sum()/c.sum(); sg = rng.choice([-1, 1], size=(20000, len(s)))
        pr_.append(min(1, 2*min(((sg*s).sum(1)/c.sum() >= obs).mean(), ((sg*s).sum(1)/c.sum() <= obs).mean()) if obs != 0 else 1))
        est.append(obs); nb.append(len(s))
    for name, pv in (("block t-test", pt), ("sign-flip", pr_)):
        adj = holm(pv); ps = [DSS[i] for i in range(12) if est[i] > 0 and adj[i] < 0.05]
        print(f"{m} vs {bk} [{name}]: pass {len(ps)}/12 ({len(set(INS[x] for x in ps))} instr) {ps}")
    print("   blocks per dataset:", dict(zip(DSS, nb)))
