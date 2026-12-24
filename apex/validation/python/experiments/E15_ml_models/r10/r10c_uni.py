"""R10 third pass (2026-12-04), part 5: the same robust tests as r10c_infer.py (HAC t with Newey-West lags; sign-flip
randomisation with 1-day units; 2-day units for reference) applied to
  (i)  the pooled LR15-UNI (a, H=20) vs HEUR1 (refitted exactly as e15analyze.uni_fit; checked against B.7), and
  (ii) LR15 vs HEUR1 and HEUR2 vs HEUR1 at the secondary H = 60.
Usage: python -I r10c_uni.py > out/r10/r10c/uni.txt
"""
import itertools
import math
import pickle
import sys

import numpy as np
import pandas as pd
from scipy.stats import t as tdist
from sklearn.linear_model import LogisticRegression

sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E15_ml_models")
import e15feat as F  # noqa: E402  (LR15 column list only)
import e15models as M  # noqa: E402  (Prep only)

OUT = "/home/user/m/apex/validation/python/experiments/E15_ml_models/out"
DSS = ["NQL_1h", "ES_1h", "YM_1h", "RTY_1h", "CL_1h", "BTC_1h", "NQL_15m", "NQL_5m", "NQ_5m", "ES_5m", "YM_5m", "RTY_5m"]
INS = {d: d.split("_")[0].replace("NQL", "NQ") for d in DSS}
rng = np.random.default_rng(2026120402)


def ll(y, p):
    p = np.clip(np.asarray(p, float), 0.005, 0.995)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def holm(p):
    p = np.asarray(p, float)
    m = len(p)
    adj = np.empty(m)
    run = 0.0
    for r, i in enumerate(np.argsort(p, kind="stable")):
        run = max(run, (m - r) * p[i])
        adj[i] = min(1.0, run)
    return adj


def tests(y, pm, pb, sess):
    dv = ll(y, pb) - ll(y, pm)
    u_, inv = np.unique(sess, return_inverse=True)
    nd = len(u_)
    s = np.bincount(inv, weights=dv, minlength=nd)
    c = np.bincount(inv, minlength=nd).astype(float)
    est = s.sum() / c.sum()
    u = s - est * c
    L = int(math.floor(4 * (nd / 100) ** (2 / 9)))
    lrv = np.dot(u, u) + 2 * sum((1 - l / (L + 1)) * np.dot(u[l:], u[:-l]) for l in range(1, L + 1))
    p_hac = float(2 * tdist.sf(abs(est / (math.sqrt(lrv) / c.sum())), nd - 1))
    out = [est, 100 * est / ll(y, pb).mean(), p_hac]
    for unit in (1, 2):
        S = np.bincount(np.arange(nd) // unit, weights=s)
        k = len(S)
        if k <= 16:
            st = np.abs(np.array(list(itertools.product((-1.0, 1.0), repeat=k))) @ S)
            out.append(float(np.mean(st >= abs(S.sum()) - 1e-12)))
        else:
            st = np.abs(rng.choice((-1.0, 1.0), size=(20000, k)) @ S)
            out.append(float((1 + np.sum(st >= abs(S.sum()) - 1e-12)) / 20001))
    return out


def report(label, res):
    print(f"== {label}")
    print("   " + ", ".join(f"{d} {r[1]:+.2f}% (HAC p {r[2]:.4f}, flip-day {r[3]:.4f}, flip-2day {r[4]:.4f})"
                          for d, r in zip(DSS, res)))
    for j, lab in ((2, "HAC t, NW lags"), (3, "sign flip, 1-day units"), (4, "sign flip, 2-day units")):
        adj = holm([r[j] for r in res])
        ps = [DSS[i] for i in range(12) if res[i][0] > 0 and adj[i] < 0.05]
        print(f"   {lab:24s}: {len(ps)}/12 ({len({INS[x] for x in ps})} instr) {ps}")


RUNS = {d: pickle.load(open(f"{OUT}/run_{d}.pkl", "rb"))["runs"] for d in DSS}
R15 = {d: pickle.load(open(f"{OUT}/rows15_{d}.pkl", "rb")) for d in DSS}
cols = F.LR15["a"]
dev = pd.concat([R15[d]["a20"][R15[d]["a20"].dev] for d in DSS], ignore_index=True)
pr = M.Prep().fit(dev[cols].values.astype(float))
mdl = LogisticRegression(C=1.0, max_iter=3000).fit(pr.transform(dev[cols].values.astype(float)), dev.y.values.astype(int))
res = []
for d in DSS:
    te = R15[d]["a20"][R15[d]["a20"].test]
    e = RUNS[d]["a20"]["folds"]["test"]
    assert np.array_equal(te.t.values, e["t"]) and np.array_equal(te.y.values, e["y"])
    p = M.clipp(mdl.predict_proba(pr.transform(te[cols].values.astype(float)))[:, 1])
    res.append(tests(e["y"].astype(float), p, e["P"]["HEUR1"], e["sess"]))
print(f"pooled LR15-UNI a20 refit: n_dev {len(dev)}")
report("LR15-UNI vs HEUR1, a20 (B.7 reports 7/12 with the A8 bootstrap)", res)
for m in ("LR15", "HEUR2"):
    res = []
    for d in DSS:
        e = RUNS[d]["a60"]["folds"]["test"]
        res.append(tests(e["y"].astype(float), e["P"][m], e["P"]["HEUR1"], e["sess"]))
    report(f"{m} vs HEUR1, a60 (secondary H)", res)
