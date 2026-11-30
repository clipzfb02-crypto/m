"""K3 T1: leakage-trap magnitudes (PREREG.md T1). Usage: python -I t1_leakage.py NAME [NAME ...]"""
import json
import os
import sys
import time
import warnings

import numpy as np
import pandas as pd
from hmmlearn.hmm import GaussianHMM
from scipy.special import logsumexp
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import KFold
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import k3lib as K  # noqa: E402

warnings.filterwarnings("ignore")
H = K.H


def gbm(**kw):
    p = dict(max_iter=200, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=200, l2_regularization=1.0,
             early_stopping=False, random_state=0)
    p.update(kw)
    return HistGradientBoostingClassifier(**p)


def fit_pred(kind, Xtr, ytr, Xte, scaler_X=None):
    if kind == "GBM":
        m = gbm().fit(Xtr, ytr)
        return m.predict_proba(Xte)[:, 1]
    sc = StandardScaler().fit(Xtr if scaler_X is None else scaler_X)
    m = LogisticRegression(C=1.0, max_iter=3000).fit(sc.transform(Xtr), ytr)
    return m.predict_proba(sc.transform(Xte))[:, 1]


def hmm_forward(model, X):
    """Forward-filtered state probabilities P(s_t | x_1..t) in log space (no smoothing)."""
    K_ = model.n_components
    cv = np.asarray(model.covars_)
    var = np.array([np.diag(m) for m in cv]) if cv.ndim == 3 else cv
    mu = model.means_
    ll = -0.5 * (np.sum(np.log(2 * np.pi * var), axis=1)[None, :] +
                 np.sum((X[:, None, :] - mu[None, :, :]) ** 2 / var[None, :, :], axis=2))
    logA = np.log(model.transmat_)
    la = np.log(model.startprob_) + ll[0]
    out = np.empty((len(X), K_))
    out[0] = np.exp(la - logsumexp(la))
    for t in range(1, len(X)):
        la = logsumexp(la[:, None] + logA, axis=0) + ll[t]
        la = la - logsumexp(la)
        out[t] = np.exp(la)
    return out


def run(name):
    t0 = time.time()
    d = K.load(name)
    f, aux = K.features(d)
    tg = K.targets(aux)
    n = len(d)
    T0 = int(np.floor(0.7 * n))
    bpd = n / (d["day"].max() + 1)
    h, l, c, o, A = aux["h"], aux["l"], aux["c"], aux["o"], aux["A"]
    # ---- extra features -------------------------------------------------------------------------------------
    hs, ls_ = pd.Series(h), pd.Series(l)
    cmax = hs.rolling(11, center=True).max().to_numpy()
    cmin = ls_.rolling(11, center=True).min().to_numpy()
    isH = (h == cmax).astype(float)
    isL = (l == cmin).astype(float)
    piv_leak = np.where(isL > isH, 1.0, np.where(isH > isL, -1.0, 0.0))
    piv_leak[np.isnan(cmax) | np.isnan(cmin)] = np.nan
    f["piv_leak"] = piv_leak
    f["piv_clean"] = pd.Series(piv_leak).shift(5).to_numpy()
    day = d["day"].to_numpy()
    g = pd.DataFrame({"day": day, "o": o, "h": h, "l": l, "c": c}).groupby("day")
    dO, dH, dL, dC = (g["o"].transform("first").to_numpy(), g["h"].transform("max").to_numpy(),
                      g["l"].transform("min").to_numpy(), g["c"].transform("last").to_numpy())
    f["dpos_leak"] = np.clip((c - dL) / np.where(dH > dL, dH - dL, np.nan), -1, 2)
    f["dret_leak"] = (dC - dO) / A
    daily = g.agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"))
    prev = daily.shift(1).reindex(day)
    f["dpos_clean"] = np.clip((c - prev["l"].to_numpy()) / np.where(prev["h"].to_numpy() > prev["l"].to_numpy(),
                                                                     prev["h"].to_numpy() - prev["l"].to_numpy(),
                                                                     np.nan), -1, 2)
    f["dret_clean"] = (prev["c"].to_numpy() - prev["o"].to_numpy()) / A
    f["prank_full"] = pd.Series(c).rank(pct=True).to_numpy()
    f["prank_clean"] = pd.Series(c).rolling(500).rank(pct=True).to_numpy()
    # HMM
    r = np.nan_to_num(tg["r"])
    lr = np.log(np.maximum(h - l, 1e-12) / c)
    obs = np.column_stack([r, lr])
    trn = slice(K.WARM, T0)
    mu, sd = obs[trn].mean(0), obs[trn].std(0)
    Z = (obs - mu) / sd
    hm = GaussianHMM(n_components=2, covariance_type="diag", n_iter=100, random_state=0).fit(Z[trn])
    hi = int(np.argmax(np.asarray(hm.covars_)[:, 0, 0]))
    f["hmm_filt"] = hmm_forward(hm, Z)[:, hi]
    f["hmm_smooth"] = hm.predict_proba(Z)[:, hi]
    hmA = GaussianHMM(n_components=2, covariance_type="diag", n_iter=100, random_state=0).fit(Z[K.WARM:])
    hiA = int(np.argmax(np.asarray(hmA.covars_)[:, 0, 0]))
    f["hmm_fullfit"] = hmm_forward(hmA, Z)[:, hiA]
    rng = np.random.default_rng(0)
    noise = rng.standard_normal((n, 200))
    # ---- rows ---------------------------------------------------------------------------------------------------
    t = np.arange(n)
    need = K.BASE + ["piv_leak", "piv_clean", "dpos_leak", "dret_leak", "dpos_clean", "dret_clean", "prank_full",
                     "prank_clean", "hmm_filt", "hmm_smooth", "hmm_fullfit"]
    ok = (t >= K.WARM) & np.isfinite(f[need].to_numpy()).all(1)
    blocks_all = K.block_ids(day, bpd)
    res = dict(name=name, n_bars=n, T0=T0, bpd=round(bpd, 2), hmm_var=hm.covars_.tolist(), traps={})

    def rows_for(y):
        m = ok & np.isfinite(y)
        tr = m & (t + H < T0)
        te = m & (t >= T0 + H)
        return tr, te

    def compare(tag, cols_clean, cols_leak, yname="D", models=("GBM", "LR"), ycl=None, yle=None, tr_leak=None):
        y = tg[yname]
        tr, te = rows_for(y)
        out = {}
        for mk in models:
            yc = y if ycl is None else tg[ycl]
            yl = y if yle is None else tg[yle]
            trc, tec = rows_for(yc)
            trl, tel = rows_for(yl)
            if tr_leak is not None:
                trl = tr_leak(yl)
            te_c = tec & tel
            pc = fit_pred(mk, f.loc[trc, cols_clean].to_numpy(), yc[trc], f.loc[te_c, cols_clean].to_numpy())
            pl = fit_pred(mk, f.loc[trl, cols_leak].to_numpy(), yl[trl], f.loc[te_c, cols_leak].to_numpy())
            ya, yb = yc[te_c], yl[te_c]
            bl = blocks_all[te_c]
            # paired bootstrap with possibly different labels
            rng_ = np.random.default_rng(1)
            ub, inv = np.unique(bl, return_inverse=True)
            idx = [np.flatnonzero(inv == k) for k in range(len(ub))]
            d0 = K.auc(yb, pl) - K.auc(ya, pc)
            ds = []
            for _ in range(1000):
                ii = np.concatenate([idx[k] for k in rng_.integers(0, len(ub), len(ub))])
                ds.append(K.auc(yb[ii], pl[ii]) - K.auc(ya[ii], pc[ii]))
            ds = np.array(ds)
            base_c = yc[trc].mean()
            base_l = yl[trl].mean()
            out[mk] = dict(n_test=int(te_c.sum()), auc_clean=K.auc(ya, pc), auc_leak=K.auc(yb, pl), infl=d0,
                           lo=float(np.nanquantile(ds, 0.025)), hi=float(np.nanquantile(ds, 0.975)),
                           dll_clean=100 * (K.logloss(ya, np.full(len(ya), base_c)) - K.logloss(ya, pc)) /
                           K.logloss(ya, np.full(len(ya), base_c)),
                           dll_leak=100 * (K.logloss(yb, np.full(len(yb), base_l)) - K.logloss(yb, pl)) /
                           K.logloss(yb, np.full(len(yb), base_l)))
        res["traps"][tag] = out
        print(name, tag, {k: (round(v["auc_clean"], 4), round(v["auc_leak"], 4), round(v["infl"], 4))
                          for k, v in out.items()}, f"{time.time() - t0:.0f}s", flush=True)

    B = K.BASE
    # CLEAN baseline (+ the comparison structure reused) ------------------------------------------------------------
    compare("L2_pivot", B + ["piv_clean"], B + ["piv_leak"])
    compare("L3_htf", B + ["dpos_clean", "dret_clean"], B + ["dpos_leak", "dret_leak"])
    compare("L4_hmm_smooth_D", B + ["hmm_filt"], B + ["hmm_smooth"])
    compare("L4_hmm_fullfit_D", B + ["hmm_filt"], B + ["hmm_fullfit"])
    compare("L4_hmm_smooth_V", B + ["hmm_filt"], B + ["hmm_smooth"], yname="V")
    compare("L4_hmm_fullfit_V", B + ["hmm_filt"], B + ["hmm_fullfit"], yname="V")
    compare("L5_prank", B + ["prank_clean"], B + ["prank_full"])
    compare("L8_nopurge", B, B, tr_leak=lambda y: ok & np.isfinite(y) & (t < T0))
    compare("L9_timing", B, B, ycl="N", yle="O")
    # clean base-only reference (D and V)
    for yname in ("D", "V"):
        y = tg[yname]
        tr, te = rows_for(y)
        ref = {}
        for mk in ("GBM", "LR"):
            p = fit_pred(mk, f.loc[tr, B].to_numpy(), y[tr], f.loc[te, B].to_numpy())
            base = y[tr].mean()
            llb = K.logloss(y[te], np.full(te.sum(), base))
            ref[mk] = dict(auc=K.auc(y[te], p), dll=100 * (llb - K.logloss(y[te], p)) / llb, n_test=int(te.sum()),
                           n_train=int(tr.sum()), base_rate_train=float(base), base_rate_test=float(y[te].mean()))
        res[f"clean_{yname}"] = ref
        print(name, "clean", yname, {k: (round(v["auc"], 4), round(v["dll"], 3)) for k, v in ref.items()}, flush=True)
    # L5b: scaler fitted on train+test (LR only)
    y = tg["D"]
    tr, te = rows_for(y)
    Xall = f.loc[tr | te, B + ["prank_clean"]].to_numpy()
    pl = fit_pred("LR", f.loc[tr, B + ["prank_clean"]].to_numpy(), y[tr], f.loc[te, B + ["prank_clean"]].to_numpy(),
                  scaler_X=Xall)
    pc = fit_pred("LR", f.loc[tr, B + ["prank_clean"]].to_numpy(), y[tr], f.loc[te, B + ["prank_clean"]].to_numpy())
    res["traps"]["L5b_scaler"] = {"LR": dict(auc_clean=K.auc(y[te], pc), auc_leak=K.auc(y[te], pl),
                                             infl=K.auc(y[te], pl) - K.auc(y[te], pc))}
    # L6: selection leak on pure noise -------------------------------------------------------------------------------
    yy = y.copy()
    m_all = (tr | te)
    def topk(mask):
        Y = yy[mask] - yy[mask].mean()
        X = noise[mask] - noise[mask].mean(0)
        cor = (X * Y[:, None]).sum(0) / np.sqrt((X ** 2).sum(0) * (Y ** 2).sum())
        return np.argsort(-np.abs(cor))[:10]
    out6 = {}
    for tag6, sel in (("leak", topk(m_all)), ("clean", topk(tr))):
        for mk in ("GBM", "LR"):
            p = fit_pred(mk, noise[tr][:, sel], y[tr], noise[te][:, sel])
            out6[f"{mk}_{tag6}"] = K.auc(y[te], p)
    res["traps"]["L6_selection"] = out6
    print(name, "L6", out6, flush=True)
    # L1: CV protocols -----------------------------------------------------------------------------------------------
    rowsD = np.flatnonzero(ok & np.isfinite(y))
    XD, yD, tD = f.loc[rowsD, B].to_numpy(), y[rowsD], t[rowsD]
    out1 = {}
    folds_blk = np.array_split(np.arange(len(rowsD)), 5)
    for mk in ("GBM", "LR"):
        for proto in ("SHUF", "BLK", "PBLK"):
            aucs = []
            if proto == "SHUF":
                it = KFold(5, shuffle=True, random_state=0).split(XD)
            else:
                it = []
                for fi in folds_blk:
                    te_i = fi
                    lo_t, hi_t = tD[fi[0]], tD[fi[-1]]
                    tr_m = np.ones(len(rowsD), bool)
                    tr_m[fi] = False
                    if proto == "PBLK":
                        tr_m &= ~((tD >= lo_t - H) & (tD <= hi_t + H))
                    it.append((np.flatnonzero(tr_m), te_i))
            for tr_i, te_i in it:
                p = fit_pred(mk, XD[tr_i], yD[tr_i], XD[te_i])
                aucs.append(K.auc(yD[te_i], p))
            out1[f"{mk}_{proto}"] = dict(mean=float(np.mean(aucs)), folds=[float(a) for a in aucs])
    res["traps"]["L1_cv"] = out1
    print(name, "L1", {k: round(v["mean"], 4) for k, v in out1.items()}, flush=True)
    # L7: test-set reuse ---------------------------------------------------------------------------------------------
    c1, c2 = int(0.6 * n), int(0.8 * n)
    m = ok & np.isfinite(y)
    trm = m & (t + H < c1)
    t1m = m & (t >= c1 + H) & (t + H < c2)
    t2m = m & (t >= c2 + H)
    r7 = np.random.default_rng(0)
    var = []
    for j in range(50):
        k = int(r7.integers(3, 9))
        cols = list(r7.choice(B, k, replace=False))
        hp = dict(max_leaf_nodes=int(r7.choice([7, 15, 31])), learning_rate=float(r7.choice([0.03, 0.05, 0.1])),
                  min_samples_leaf=int(r7.choice([50, 200, 500])))
        mdl = gbm(**hp).fit(f.loc[trm, cols].to_numpy(), y[trm])
        a1 = K.auc(y[t1m], mdl.predict_proba(f.loc[t1m, cols].to_numpy())[:, 1])
        a2 = K.auc(y[t2m], mdl.predict_proba(f.loc[t2m, cols].to_numpy())[:, 1])
        var.append(dict(cols=cols, hp=hp, auc1=a1, auc2=a2))
    best = max(var, key=lambda v: v["auc1"])
    res["traps"]["L7_reuse"] = dict(best_auc1=best["auc1"], best_auc2=best["auc2"], infl=best["auc1"] - best["auc2"],
                                    median_auc2=float(np.median([v["auc2"] for v in var])),
                                    median_auc1=float(np.median([v["auc1"] for v in var])),
                                    n1=int(t1m.sum()), n2=int(t2m.sum()), best=best)
    print(name, "L7", {k: v for k, v in res["traps"]["L7_reuse"].items() if k != "best"}, flush=True)
    res["secs"] = time.time() - t0
    json.dump(res, open(os.path.join(K.OUT, f"t1_{name}.json"), "w"), indent=1, default=float)
    print(name, "done", f"{res['secs']:.0f}s", flush=True)


if __name__ == "__main__":
    for nm in sys.argv[1:]:
        run(nm)
