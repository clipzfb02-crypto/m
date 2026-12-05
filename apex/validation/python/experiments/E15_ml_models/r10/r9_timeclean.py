"""R10 R9: time-clean pooled fits (leakage check on LR15-UNI and on R10's HEUR2-UNI).

The pooled LR15-UNI fit of A6 (and R4's HEUR2-UNI) uses the Dev rows of all 12 datasets. Dataset periods overlap:
NQL Dev (2022-12 .. 2025) overlaps the BTC Test; CME 1h Dev (2025-03 .. 2026-01) overlaps the NQL 15m/5m Test; CME 5m
Dev (2026-01 .. 2026-03) overlaps the CME 1h Test. So the pooled fit can contain rows whose label windows lie inside
(or after) the evaluated dataset's Test window. A6 states this caveat; here it is quantified.

For each evaluated dataset D the pooled training set is restricted to Dev rows (of every dataset) whose label window
ends strictly before the first Test decision bar of D (ts[t + H] < ts[first Test t of D]). The fit is then scored on
D's untouched Test exactly as in e15analyze (same model classes and settings), against the per-dataset HEUR1 and
HEUR2, with a day-block moving bootstrap (apexstats, block = ceil(H / bars_per_day) + 1 days, B = 5,000) and Holm
across the 12 datasets. Also prints each dataset's Dev / Test calendar windows. Descriptive; no decision reads it.
"""
import math
import pickle
import sys

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

E15 = "/home/user/m/apex/validation/python/experiments/E15_ml_models"
sys.path.insert(0, "/home/user/m/apex/validation/python")
sys.path.insert(0, E15)
import apexstats as S  # noqa: E402
import e15data  # noqa: E402
import e15feat as F  # noqa: E402
import e15models as M  # noqa: E402

OUT = E15 + "/out"
DSS = ["NQL_1h", "ES_1h", "YM_1h", "RTY_1h", "CL_1h", "BTC_1h", "NQL_15m", "NQL_5m", "NQ_5m", "ES_5m", "YM_5m", "RTY_5m"]
INS = {d: d.split("_")[0].replace("NQL", "NQ") for d in DSS}
BPD = {"5m": 276, "15m": 92, "1h": 23}
NB = 5000


def ll(y, p):
    p = np.clip(p, .005, .995)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def holm(p):
    p = np.asarray(p)
    o = np.argsort(p)
    m = len(p)
    adj = np.empty(m)
    run = 0
    for r, i in enumerate(o):
        run = max(run, (m - r) * p[i])
        adj[i] = min(1, run)
    return adj


rk, H = (sys.argv[1], int(sys.argv[1][1:])) if len(sys.argv) > 1 else ("a20", 20)
TS = {}
for d in DSS:
    dd, _ = e15data.load(d)
    TS[d] = dd.ts.values
R15 = {d: pickle.load(open(f"{OUT}/rows15_{d}.pkl", "rb"))[rk] for d in DSS}
RUN = {d: pickle.load(open(f"{OUT}/run_{d}.pkl", "rb"))["runs"][rk]["folds"]["test"] for d in DSS}
for d in DSS:
    r = R15[d]
    r["lab_end"] = TS[d][np.minimum(r.t.values + H, len(TS[d]) - 1)]
    r["ts"] = TS[d][r.t.values]
    dv, te = r[r.dev], r[r.test]
    print(f"{d:8s} Dev {str(dv.ts.min())[:10]} .. {str(dv.ts.max())[:10]}  Test {str(te.ts.min())[:10]} .. "
          f"{str(te.ts.max())[:10]}  Test days {len(np.unique(RUN[d]['sess']))}", flush=True)
ALLDEV = pd.concat([R15[d][R15[d].dev].assign(_ds=d) for d in DSS], ignore_index=True)
cols = F.LR15["a"]
res = {}
for d in DSS:
    te = R15[d][R15[d].test].reset_index(drop=True)
    e = RUN[d]
    assert np.array_equal(te.t.values, e["t"]) and np.array_equal(te.y.values, e["y"])
    t_start = te.ts.min()
    pool = ALLDEV[ALLDEV.lab_end < t_start]
    full = ALLDEV
    y = te.y.values.astype(float)
    P = {}
    for tag, dev in (("clean", pool), ("full", full)):
        # LR15-UNI exactly as e15analyze.uni_fit
        pr = M.Prep().fit(dev[cols].values.astype(float))
        mdl = LogisticRegression(C=1.0, max_iter=3000).fit(pr.transform(dev[cols].values.astype(float)),
                                                           dev.y.values.astype(int))
        P[f"LR15-UNI-{tag}"] = np.clip(mdl.predict_proba(pr.transform(te[cols].values.astype(float)))[:, 1], .005, .995)
        # HEUR2-UNI as in R10 R4
        kn = np.quantile(dev.log_d.values, [0.05, 0.275, 0.5, 0.725, 0.95])
        Xd = M.heur2_design(dev.log_d.values, dev.lvr.values, dev.side.values, kn)
        p2 = M.Prep().fit(Xd)
        h2 = LogisticRegression(C=1e4, max_iter=5000).fit(p2.transform(Xd), dev.y.values)
        P[f"HEUR2-UNI-{tag}"] = h2.predict_proba(p2.transform(M.heur2_design(te.log_d.values, te.lvr.values,
                                                                            te.side.values, kn)))[:, 1]
        if tag == "clean":
            other = dev[dev._ds != d]
            print(f"{d:8s} clean pool rows {len(dev)} (own {int((dev._ds == d).sum())}, other datasets "
                  f"{len(other)}: {sorted(other._ds.unique())}) | dropped {len(full) - len(dev)}", flush=True)
    u, inv = np.unique(e["sess"], return_inverse=True)
    nd = len(u)
    tf = d.split("_")[1]
    bpd = 24 if d.startswith("BTC") else BPD[tf]
    idx = S.moving_block_bootstrap_indices(nd, math.ceil(H / bpd) + 1, NB, np.random.default_rng(900 + DSS.index(d)))
    for m, p in P.items():
        for bk in ("HEUR1", "HEUR2"):
            dv_ = ll(y, e["P"][bk]) - ll(y, p)
            s = np.bincount(inv, weights=dv_, minlength=nd)
            c = np.bincount(inv, minlength=nd).astype(float)
            bs = s[idx].sum(1) / c[idx].sum(1)
            res.setdefault((m, bk), {})[d] = (100 * s.sum() / c.sum() / ll(y, e["P"][bk]).mean(),
                                              min(1, 2 * min((bs <= 0).mean(), (bs >= 0).mean())))
        res.setdefault((m, "slope"), {})[d] = S.calibration_slope(np.clip(p, .005, .995), y)["slope"]
print(f"== {rk}: pooled fits scored on each dataset's Test (pass = dLL > 0 and Holm p < 0.05)")
for (m, bk), dd in res.items():
    if bk == "slope":
        v = [dd[x] for x in DSS]
        print(f"{m:16s} Test cal slope median {np.median(v):.2f}, in [0.8, 1.25] on {sum(0.8 <= x <= 1.25 for x in v)}/12")
        continue
    adj = holm([dd[x][1] for x in DSS])
    ps = [DSS[i] for i in range(12) if dd[DSS[i]][0] > 0 and adj[i] < 0.05]
    print(f"{m:16s} vs per-dataset {bk}: pass {len(ps)}/12 ({len(set(INS[x] for x in ps))} instr), median "
          f"{np.median([dd[x][0] for x in DSS]):+.2f} % | " + " ".join(f"{x} {dd[x][0]:+.2f}" for x in DSS), flush=True)
