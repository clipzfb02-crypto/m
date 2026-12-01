"""R10 R1: independent recomputation of the (a)/(b) headline numbers from the stored per-row Test predictions.
Own log loss, own day-block bootstrap (circular, different seed), own Holm. Also split/purge/embargo checks."""
import pickle, sys, math, json
import numpy as np
E15 = "/home/user/m/apex/validation/python/experiments/E15_ml_models"
OUT = E15 + "/out"
DSS = ["NQL_1h", "ES_1h", "YM_1h", "RTY_1h", "CL_1h", "BTC_1h", "NQL_15m", "NQL_5m", "NQ_5m", "ES_5m", "YM_5m", "RTY_5m"]
INS = {d: d.split("_")[0].replace("NQL", "NQ") for d in DSS}
BPD = {"5m": 276, "15m": 92, "1h": 23}
rng = np.random.default_rng(4242)

def ll(y, p):
    p = np.clip(p, .005, .995); return -(y*np.log(p)+(1-y)*np.log(1-p))

def boot_p(dvec, sess, block, nb=2000):
    u, inv = np.unique(sess, return_inverse=True)
    s = np.bincount(inv, weights=dvec, minlength=len(u)); c = np.bincount(inv, minlength=len(u)).astype(float)
    nd = len(u); nblk = math.ceil(nd/block)
    st = rng.integers(0, nd, size=(nb, nblk))
    idx = ((st[:, :, None] + np.arange(block)[None, None, :]) % nd).reshape(nb, -1)[:, :nd]
    bs = s[idx].sum(1)/c[idx].sum(1)
    est = s.sum()/c.sum()
    lo, hi = np.quantile(bs, [.025, .975])
    p = min(1.0, 2*min((bs <= 0).mean(), (bs >= 0).mean()))
    return est, lo, hi, p

def holm(p):
    p = np.asarray(p); o = np.argsort(p); m = len(p); adj = np.empty(m); run = 0
    for r, i in enumerate(o):
        run = max(run, (m-r)*p[i]); adj[i] = min(1, run)
    return adj

res = {}
for rk, H, bench, models in (("a20", 20, ["HEUR1", "HEUR2"], ["LR15", "LR", "TREE", "GBM", "KNN", "HMM", "HEUR2", "HEUR0"]),
                              ("b20", 20, ["ZERO", "TREND"], ["LR15", "LR", "GBM", "KNN", "TREE", "HMM"])):
    out = {}
    for ds in DSS:
        R = pickle.load(open(f"{OUT}/run_{ds}.pkl", "rb"))
        rr = R["runs"][rk]
        e = rr["folds"]["test"]
        n, T0, B = R["n"], rr["T0"], rr["B"]
        t = e["t"]; y = e["y"].astype(float)
        assert T0 == int(np.floor(0.75*n)) and t.min() >= T0 + H, ds
        # Dev rows from rows15 file
        r15 = pickle.load(open(f"{OUT}/rows15_{ds}.pkl", "rb"))[rk]
        dev_t = r15.t.values[r15.dev.values]
        assert dev_t.max() + H < T0 and not (r15.dev & r15.test).any()
        tf = ds.split("_")[1]; bpd = 24 if ds.startswith("BTC") else BPD[tf]
        block = math.ceil(H/bpd) + 1
        for bk in bench:
            pb = e["P"][bk]
            for m in models:
                if m == bk or m not in e["P"]:
                    continue
                d = ll(y, pb) - ll(y, e["P"][m])
                est, lo, hi, p = boot_p(d, e["sess"], block)
                out.setdefault((m, bk), {})[ds] = dict(pct=100*est/ll(y, pb).mean(), p=p, lo=lo, hi=hi, n=len(y))
        # WF purge check
        for fd in ("wf2", "wf3", "wf4", "wf5"):
            ef = rr["folds"].get(fd)
            if ef is None: continue
            k = int(fd[2]); bs, be = B[k-1], B[k]
            assert ef["t"].min() >= bs + H and ef["t"].max() + H < be, (ds, fd)
    summ = {}
    for (m, bk), dd in out.items():
        dl = list(dd); adj = holm([dd[d]["p"] for d in dl])
        ps = [d for i, d in enumerate(dl) if dd[d]["pct"] > 0 and adj[i] < 0.05]
        summ[f"{m} vs {bk}"] = dict(k=len(ps), ins=sorted({INS[d] for d in ps}), passing=ps,
                                    median_pct=round(float(np.median([dd[d]["pct"] for d in dl])), 2))
    res[rk] = summ
    for k, v in summ.items():
        print(rk, k, v)
json.dump(res, open(OUT + "/r10/r1_summary.json", "w"), indent=1, default=str)
print("split/purge/embargo assertions passed for a20 and b20, all 12 datasets")
