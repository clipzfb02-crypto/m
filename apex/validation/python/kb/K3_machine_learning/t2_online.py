"""K3 T2: Pine-deployable online learners on E15's rows (PREREG.md T2). Usage: python -I t2_online.py DS [DS ...]
Reads apex/validation/python/experiments/E15_ml_models/out/rows15_<ds>.pkl (read only)."""
import json
import os
import pickle
import sys
import time
import warnings

import numpy as np
from scipy.special import expit
from sklearn.linear_model import LogisticRegression

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import k3lib as K  # noqa: E402

warnings.filterwarnings("ignore")
E15OUT = os.path.abspath(os.path.join(K.HERE, "..", "..", "experiments", "E15_ml_models", "out"))
H = 20
FA = ["hz", "log_d", "is_pd", "side", "ld_opp", "path_stack", "path_fvg", "lvr", "rvr", "trend", "stretch", "struct",
      "rvol_tod", "sess_asia", "sess_lon"]
FB = ["trend", "ser20", "momchg", "stretch", "roc10", "lvr", "dol", "ld_up", "ld_dn", "struct", "swing_pos",
      "vwap_dist", "htf_ema", "rvol_tod", "day_pos"]
BS = [250, 1000, 4000, 16000]


class Welford:
    def __init__(self, f):
        self.n, self.mu, self.m2 = 0, np.zeros(f), np.zeros(f)

    def add(self, x):
        x = np.where(np.isfinite(x), x, self.mu)
        self.n += 1
        d = x - self.mu
        self.mu += d / self.n
        self.m2 += d * (x - self.mu)

    def sd(self):
        s = np.sqrt(self.m2 / max(self.n - 1, 1))
        return np.where(s > 1e-12, s, 1.0)


class AdaGradLogit:
    def __init__(self, w0, eta0, lam, wref=None):
        self.w = np.array(w0, float)
        self.G = np.ones_like(self.w)
        self.eta0, self.lam = eta0, lam
        self.wref = np.zeros_like(self.w) if wref is None else np.array(wref, float)

    def p(self, xb, off=0.0):
        return expit(off + xb @ self.w)

    def update(self, xb, y, off=0.0):
        g = (expit(off + xb @ self.w) - y) * xb + self.lam * (self.w - self.wref)
        self.G += g * g
        self.w -= self.eta0 / np.sqrt(self.G) * g


def calib_slope(y, p):
    z = np.log(K.clipp(p) / (1 - K.clipp(p)))
    try:
        m = LogisticRegression(C=1e6, max_iter=2000).fit(z[:, None], y)
        return float(m.coef_[0, 0])
    except Exception:
        return float("nan")


def boot_dll(y, pb, pm, blocks, reps=1000, seed=0):
    """ΔLL% of model vs benchmark (positive = model better) with a day-block bootstrap CI and two-sided p."""
    pb, pm = K.clipp(pb), K.clipp(pm)
    lb = -(y * np.log(pb) + (1 - y) * np.log(1 - pb))
    lm = -(y * np.log(pm) + (1 - y) * np.log(1 - pm))
    ub, inv = np.unique(blocks, return_inverse=True)
    sd = np.bincount(inv, lb - lm)
    sb = np.bincount(inv, lb)
    rng = np.random.default_rng(seed)
    ds = []
    for _ in range(reps):
        k = rng.integers(0, len(ub), len(ub))
        ds.append(100 * sd[k].sum() / sb[k].sum())
    ds = np.array(ds)
    d0 = 100 * (lb.mean() - lm.mean()) / lb.mean()
    return dict(dll=float(d0), lo=float(np.quantile(ds, 0.025)), hi=float(np.quantile(ds, 0.975)),
                p=float(min(1.0, 2 * min(np.mean(ds <= 0), np.mean(ds >= 0)))))


def run_target(rows, feats, target):
    rows = rows.sort_values("t", kind="mergesort").reset_index(drop=True)
    X = rows[feats].to_numpy(float)
    y = rows["y"].to_numpy(float)
    t = rows["t"].to_numpy(int)
    dev = rows["dev"].to_numpy(bool)
    test = rows["test"].to_numpy(bool)
    blocks = np.unique(rows["sess"].to_numpy(), return_inverse=True)[1] // 2  # 2-day blocks (bpd >= 20 everywhere)
    n, F = X.shape
    med = np.nanmedian(X[dev], 0)
    med = np.where(np.isfinite(med), med, 0.0)
    Xi = np.where(np.isfinite(X), X, med)
    mu, sd = Xi[dev].mean(0), Xi[dev].std(0)
    sd = np.where(sd > 1e-12, sd, 1.0)
    Zf = (Xi - mu) / sd
    P = {}
    if target == "a":
        hz = rows["hz"].to_numpy(float)
        h1 = LogisticRegression(C=1e6, max_iter=3000).fit(hz[dev, None], y[dev])
        P["HEUR1"] = h1.predict_proba(hz[:, None])[:, 1]
        P["HEUR0"] = rows["p_heur0"].to_numpy(float)
        bench = "HEUR1"
    else:
        P["CLIM"] = np.full(n, y[dev].mean())
        bench = "CLIM"
    lr = LogisticRegression(C=1.0, max_iter=3000).fit(Zf[dev], y[dev])
    P["LR15F"] = lr.predict_proba(Zf)[:, 1]
    w_lr = np.r_[lr.intercept_[0], lr.coef_[0]]
    # ---- online pass ------------------------------------------------------------------------------------------
    names_on = (["SGD-W", "SGD-0", "SGD-0H"] + [f"KNN-{B}" for B in BS]) if target == "a" else \
        ["SGD-0", "KNN-1000"]
    Bs = BS if target == "a" else [1000]
    for nm in names_on:
        P[nm] = np.full(n, np.nan)
    wel = Welford(F)
    sgdW = AdaGradLogit(w_lr, 0.02, 1e-4, wref=w_lr)
    sgd0 = AdaGradLogit(np.zeros(F + 1), 0.05, 1e-4)
    sgd0h = AdaGradLogit(np.zeros(F + 1), 0.05, 1e-4)
    Zrun = np.full((n, F), np.nan)  # running-standardised x stored at decision time (what Pine would queue)
    ptr = 0  # rows [0, ptr) have usable labels
    order_starts = np.r_[0, np.flatnonzero(np.diff(t)) + 1, n]
    for gi in range(len(order_starts) - 1):
        a_, b_ = order_starts[gi], order_starts[gi + 1]
        tc = t[a_]
        # 1) release labels of rows decided at least H bars ago, update learners
        newptr = np.searchsorted(t, tc - H, side="right")
        for j in range(ptr, newptr):
            xb = np.r_[1.0, Zrun[j]]
            sgd0.update(xb, y[j])
            if target == "a":
                sgd0h.update(xb, y[j], off=X[j, 0])
                if not dev[j]:
                    sgdW.update(np.r_[1.0, Zf[j]], y[j])
        ptr = newptr
        # 2) observe this bar's rows, predict
        for i in range(a_, b_):
            wel.add(Xi[i])
            s_ = wel.sd()
            Zrun[i] = (Xi[i] - wel.mu) / s_
            xb = np.r_[1.0, Zrun[i]]
            P["SGD-0"][i] = sgd0.p(xb)
            if target == "a":
                P["SGD-0H"][i] = sgd0h.p(xb, off=X[i, 0])
                P["SGD-W"][i] = sgdW.p(np.r_[1.0, Zf[i]])
            if test[i]:
                for B in Bs:
                    lo = max(0, ptr - B)
                    if ptr - lo < 10:
                        continue
                    k = int(round(np.sqrt(B)))
                    k = min(k, ptr - lo)
                    D = (((Xi[lo:ptr] - Xi[i]) / s_) ** 2).sum(1)
                    nn = np.argpartition(D, k - 1)[:k]
                    P[f"KNN-{B}"][i] = (y[lo:ptr][nn].sum() + 1) / (k + 2)
    # ---- score on Test ------------------------------------------------------------------------------------------
    te = test & np.all([np.isfinite(P[m]) for m in P], axis=0)
    res = dict(n_rows=int(n), n_test=int(te.sum()), n_dev=int(dev.sum()), test_days=int(len(np.unique(rows["sess"][te]))),
               bench=bench, models={}, lr15f_coef=w_lr.tolist(), feats=feats,
               sgd0_final_w=sgd0.w.tolist(), sgdW_final_w=sgdW.w.tolist())
    llb = K.logloss(y[te], P[bench][te])
    for m in P:
        r = dict(ll=K.logloss(y[te], P[m][te]), auc=K.auc(y[te], P[m][te]), slope=calib_slope(y[te], P[m][te]))
        if m != bench:
            r.update(boot_dll(y[te], P[bench][te], P[m][te], blocks[te]))
        res["models"][m] = r
    res["bench_ll"] = llb
    return res


def run(ds):
    t0 = time.time()
    r = pickle.load(open(os.path.join(E15OUT, f"rows15_{ds}.pkl"), "rb"))
    out = dict(ds=ds)
    out["a20"] = run_target(r["a20"], FA, "a")
    print(ds, "a20", {m: round(v.get("dll", 0), 2) for m, v in out["a20"]["models"].items()}, f"{time.time()-t0:.0f}s",
          flush=True)
    out["b20"] = run_target(r["b20"], FB, "b")
    print(ds, "b20", {m: round(v.get("dll", 0), 2) for m, v in out["b20"]["models"].items()}, f"{time.time()-t0:.0f}s",
          flush=True)
    json.dump(out, open(os.path.join(K.OUT, f"t2_{ds}.json"), "w"), indent=1, default=float)


if __name__ == "__main__":
    for d in sys.argv[1:]:
        run(d)
