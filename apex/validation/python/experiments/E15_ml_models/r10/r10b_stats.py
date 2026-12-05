"""R10 (2026-12-03) statistics re-check, own code (no apexstats, no e15analyze), from the stored per-row predictions.

1. LR15 sign stability (A9 + C5) recomputed from the stored coefficients of every fit.
2. DSR of every (c) Test trading variant recomputed from first principles (Bailey & Lopez de Prado 2014).
3. (a) pass counts with an own non-circular moving-block day bootstrap at B = 20,000 (Monte Carlo error of the
   frozen B = 1,000).
4. Size of the A8 test and a size-calibrated p: under the null "model and benchmark are exchangeable", each
   non-overlapping day block of the per-day loss-difference sums gets a random sign (500 null replicates); the A8
   bootstrap p is computed on each; size = share of null p < 0.05; calibrated p = (1 + #{p_null <= p_obs}) / 501.
   Holm across the 12 datasets as in A9.
Usage: python -I r10b_stats.py
"""
import math
import pickle

import numpy as np
from scipy.stats import norm

OUT = "/home/user/m/apex/validation/python/experiments/E15_ml_models/out"
DSS = ["NQL_1h", "ES_1h", "YM_1h", "RTY_1h", "CL_1h", "BTC_1h", "NQL_15m", "NQL_5m", "NQ_5m", "ES_5m", "YM_5m", "RTY_5m"]
INS = {d: d.split("_")[0].replace("NQL", "NQ") for d in DSS}
BPD = {"NQL_1h": 23, "ES_1h": 23, "YM_1h": 23, "RTY_1h": 23, "CL_1h": 23, "BTC_1h": 24, "NQL_15m": 92, "NQL_5m": 276,
       "NQ_5m": 276, "ES_5m": 276, "YM_5m": 276, "RTY_5m": 276}
ML = ["LR", "TREE", "GBM", "KNN", "HMM", "LR15"]
RUNS = {d: pickle.load(open(f"{OUT}/run_{d}.pkl", "rb"))["runs"] for d in DSS}
rng = np.random.default_rng(20261203)


def ll(y, p):
    p = np.clip(p, .005, .995)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def holm(p):
    p = np.asarray(p, float)
    o = np.argsort(p)
    adj = np.empty(len(p))
    run = 0.0
    for r, i in enumerate(o):
        run = max(run, (len(p) - r) * p[i])
        adj[i] = min(1.0, run)
    return adj


def mbb_idx(nd, blk, B):
    nb = math.ceil(nd / blk)
    st = rng.integers(0, nd - blk + 1, size=(B, nb))
    return (st[:, :, None] + np.arange(blk)[None, None, :]).reshape(B, -1)[:, :nd]


def boot_p(s, c, idx):
    bs = s[idx].sum(1) / c[idx].sum(1)
    return min(1.0, 2 * min((bs <= 0).mean(), (bs >= 0).mean()))


def daysums(e, m, bk):
    y = e["y"].astype(float)
    dv = ll(y, e["P"][bk]) - ll(y, e["P"][m])
    u, inv = np.unique(e["sess"], return_inverse=True)
    return np.bincount(inv, weights=dv, minlength=len(u)), np.bincount(inv, minlength=len(u)).astype(float)


# ------------------------------------------------------------------ 1. sign stability
print("== 1. LR15 (a20) coefficient sign stability (A9: |coef_final| >= 0.05 -> same sign in >= ceil(0.8*fits) fits)")
nst = 0
for d in DSS:
    cf = RUNS[d]["a20"]["coefs"]["LR15"]
    fits = list(cf)
    fin = np.array(cf["test"]["coef"])
    cols = cf["test"]["cols"]
    need = math.ceil(0.8 * len(fits))
    uns = []
    for j in np.flatnonzero(np.abs(fin) >= 0.05):
        agree = sum(np.sign(cf[f]["coef"][j]) == np.sign(fin[j]) for f in fits)
        if agree < need:
            uns.append(f"{cols[j]}({fin[j]:+.3f}, {agree}/{len(fits)})")
    nst += not uns
    print(f"   {d:8s} fits {len(fits)} need {need}: {'stable' if not uns else 'UNSTABLE ' + ', '.join(uns)}")
print(f"   stable on {nst}/12 datasets; A9 needs >= 2/3 = 8 -> {'PASS' if nst >= 8 else 'FAIL'}")

# ------------------------------------------------------------------ 2. DSR
print("== 2. (c) Test DSR recomputed (N = all 16 trading variants of the dataset; SR per trade)")
best = []
for d in DSS:
    r = RUNS[d]["c12"]
    e = r["folds"]["test"]
    q = r["train_q"]["test"]
    net = e["net"]
    V = {"TAKE-ALL": np.ones(len(net), bool), "HEUR-F": e["trend_agree"] == 1, "MOM-F": e["mom_agree"] == 1,
         "MR-F": e["mr_agree"] == 1}
    for m in ML:
        V[f"{m}>0.5"] = e["P"][m] > 0.5
        V[f"{m}>=q"] = e["P"][m] >= q.get(m, np.inf)
    st = {}
    for k, msk in V.items():
        x = net[msk]
        if len(x) >= 10 and x.std(ddof=1) > 0:
            sr = x.mean() / x.std(ddof=1)
            z = (x - x.mean()) / x.std(ddof=0)
            st[k] = (sr, len(x), float(np.mean(z ** 3)), float(np.mean(z ** 4)))
    srs = np.array([v[0] for v in st.values()])
    N = len(V)
    sd0 = math.sqrt(np.var(srs, ddof=1))
    g = 0.5772156649
    sr0 = sd0 * ((1 - g) * norm.ppf(1 - 1 / N) + g * norm.ppf(1 - 1 / (N * math.e)))
    dsr = {}
    for k, (sr, T, sk, ku) in st.items():
        den = math.sqrt(max(1e-12, 1 - sk * sr + (ku - 1) / 4 * sr ** 2))
        dsr[k] = norm.cdf((sr - sr0) * math.sqrt(T - 1) / den)
    mlk = [k for k in dsr if k.split(">")[0] in ML]
    kb = max(mlk, key=lambda k: dsr[k])
    best.append((dsr[kb], d, kb, st[kb][1]))
    print(f"   {d:8s} SR0 {sr0:.3f}; best ML-filter DSR {dsr[kb]:.3f} ({kb}, n {st[kb][1]}); "
          f"ML variants with DSR >= 0.95: {sum(dsr[k] >= 0.95 for k in mlk)}")
best.sort(reverse=True)
print("   top 3 over datasets:", [(round(a, 3), b, c, n) for a, b, c, n in best[:3]])

# ------------------------------------------------------------------ 3. B = 20,000 own bootstrap
print("== 3. (a) pass counts, own moving-block day bootstrap, B = 20,000 (pass = dLL > 0 and Holm p < 0.05)")
for rk, H in (("a20", 20), ("a60", 60)):
    for m, bk in (("LR15", "HEUR1"), ("HEUR2", "HEUR1"), ("LR15", "HEUR2")):
        raw, est = [], []
        for d in DSS:
            s, c = daysums(RUNS[d][rk]["folds"]["test"], m, bk)
            blk = math.ceil(H / BPD[d]) + 1
            raw.append(boot_p(s, c, mbb_idx(len(s), blk, 20000)))
            est.append(s.sum() / c.sum())
        adj = holm(raw)
        ps = [DSS[i] for i in range(12) if est[i] > 0 and adj[i] < 0.05]
        near = [f"{DSS[i]} {adj[i]:.3f}" for i in range(12) if est[i] > 0 and 0.02 <= adj[i] <= 0.12]
        print(f"   {rk} {m} vs {bk}: {len(ps)}/12 ({len({INS[x] for x in ps})} instr) {ps}; borderline Holm p: {near}")

# ------------------------------------------------------------------ 4. size and size-calibrated p
print("== 4. A8 test size under the exchangeable null (block sign flips of per-day sums, 500 replicates, B = 1,000)")
for m, bk in (("LR15", "HEUR1"), ("HEUR2", "HEUR1"), ("LR15", "HEUR2")):
    pc, est, sizes = [], [], {}
    for d in DSS:
        s, c = daysums(RUNS[d]["a20"]["folds"]["test"], m, bk)
        nd = len(s)
        blk = math.ceil(20 / BPD[d]) + 1
        # calibrate on the continuous bootstrap z = estimate / bootstrap SD (the bootstrap p itself ties at 0: on
        # BTC_1h 2 % of null replicates already give p = 0, so a p-based calibration is floored near 0.02)
        idx0 = mbb_idx(nd, blk, 5000)
        bs0 = s[idx0].sum(1) / c[idx0].sum(1)
        z_obs = (s.sum() / c.sum()) / bs0.std()
        bid = np.arange(nd) // blk
        nul, zn = [], []
        for _ in range(500):
            sg = rng.choice([-1.0, 1.0], size=bid.max() + 1)[bid]
            sn = s * sg
            idx = mbb_idx(nd, blk, 1000)
            bs = sn[idx].sum(1) / c[idx].sum(1)
            nul.append(min(1.0, 2 * min((bs <= 0).mean(), (bs >= 0).mean())))
            zn.append((sn.sum() / c.sum()) / bs.std())
        nul = np.array(nul)
        zn = np.abs(np.array(zn))
        sizes[d] = float(np.mean(nul < 0.05))
        pc.append((1 + np.sum(zn >= abs(z_obs))) / 501)
        est.append(s.sum() / c.sum())
    adj = holm(pc)
    ps = [DSS[i] for i in range(12) if est[i] > 0 and adj[i] < 0.05]
    print(f"   {m} vs {bk}: size at nominal 5 %: " + ", ".join(f"{k} {v:.3f}" for k, v in sizes.items()))
    print(f"   {m} vs {bk}: size-calibrated pass {len(ps)}/12 ({len({INS[x] for x in ps})} instr) {ps}")
