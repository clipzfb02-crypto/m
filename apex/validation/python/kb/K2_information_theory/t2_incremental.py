"""T2 (PREREG Q1): out-of-sample incremental log-loss / squared error of entropy features over B1 (RV + ER)
and B2 (B1 + seasonality + Parkinson + relative volume). Writes out/t2_tests.csv and out/t2_summary.txt."""
import json
import sys
import warnings
import zlib

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.linear_model import LinearRegression, LogisticRegression

import itlib as L

warnings.filterwarnings("ignore")
QC = json.load(open(f"{L.OUT}/data_qc.json"))
B1MAG = ["lrv5", "lrv20", "lrv120", "er20", "er120"]
B1DIR = ["ser20", "ser120", "mom20", "lrv20"]
BLOCK = ["pe3", "sampen", "lz"]
SINGLES = ["pe3", "pe4", "sampen", "lz", "ordpers"]
EXTRA_B2 = ["tod", "lpark20", "lrvol"]
TODMIN = {"5m": 30, "15m": 30, "1h": 60, "4h": 240}
NBOOT = 2000


def tf_of(name):
    return name.split("_")[1].replace("L", "") if not name.startswith("NQ_L") else name[4:]


def logloss(y, p):
    p = np.clip(p, 1e-12, 1 - 1e-12)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def design(f, cols, tr, inter=None):
    X = f[cols].values.astype(float).copy()
    if inter:
        extra = []
        for c in inter:  # centred entropy x ser20 (same span as the raw product because ser20 is in the model)
            v = f[c].values - np.nanmean(f[c].values[tr]); extra.append(v * f["ser20"].values)
        X = np.c_[X, np.array(extra).T]
    mu = X[tr].mean(0); sd = X[tr].std(0); sd[sd == 0] = 1
    return (X - mu) / sd


def fit_pred(kind, Xtr, ytr, Xte, gbm=False):
    if kind == "reg":
        m = (HistGradientBoostingRegressor(max_iter=200, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=200,
                                           l2_regularization=1.0, early_stopping=False, random_state=0)
             if gbm else LinearRegression())
        m.fit(Xtr, ytr); return m.predict(Xte), m
    m = (HistGradientBoostingClassifier(max_iter=200, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=200,
                                        l2_regularization=1.0, early_stopping=False, random_state=0)
         if gbm else LogisticRegression(C=1e4, max_iter=3000))
    m.fit(Xtr, ytr); return m.predict_proba(Xte)[:, 1], m


def run(name):
    f = pd.read_pickle(f"{L.OUT}/feat_{name}.pkl")
    d, _ = L.load(name)
    d = d.iloc[600:].reset_index(drop=True)
    n = len(f); cut = int(0.6 * n)
    bps = QC[name]["bars_per_session"]
    rows = []
    for H in (20, 5):
        trmask_full = np.zeros(n, bool); trmask_full[: cut - H] = True
        temask_full = np.zeros(n, bool); temask_full[cut: n - H] = True
        f["tod"] = L.tod_feature(d, f, trmask_full, TODMIN[tf_of(name)])
        allc = sorted(set(B1MAG + B1DIR + SINGLES + EXTRA_B2 + [f"absR{H}", f"R{H}", f"frv{H}"]))
        ok = np.all(np.isfinite(f[allc].values), axis=1)
        B = max(2 * H, bps)
        for target in ("M1", "M2", "D1"):
            sel = ok.copy()
            if target == "D1":
                sel &= f[f"R{H}"].values != 0
            tr = trmask_full & sel; te = temask_full & sel
            if target == "M1":
                y = (f[f"absR{H}"].values > np.median(f[f"absR{H}"].values[tr])).astype(float); kind = "clf"
            elif target == "M2":
                y = f[f"frv{H}"].values; kind = "reg"
            else:
                y = (f[f"R{H}"].values > 0).astype(float); kind = "clf"
            base_cols = B1DIR if target == "D1" else B1MAG
            comps = [("primary_block", base_cols, BLOCK, False)]
            comps += [(f"single_{s}", base_cols, [s], False) for s in SINGLES]
            comps += [("B2_block", base_cols + EXTRA_B2, BLOCK, False), ("GBM_block", base_cols, BLOCK, True)]
            # constant (train base rate / mean) reference for the baseline's own skill
            yte = y[te]
            if kind == "clf":
                lc = logloss(yte, np.full(te.sum(), y[tr].mean()))
            else:
                lc = (yte - y[tr].mean()) ** 2
            cache = {}
            for cname, bcols, add, gbm in comps:
                inter = add if target == "D1" else None
                keyb = (tuple(bcols), gbm)
                if keyb not in cache:
                    Xb = design(f, bcols, tr)
                    pb, _ = fit_pred(kind, Xb[tr], y[tr], Xb[te], gbm)
                    cache[keyb] = pb
                pb = cache[keyb]
                Xa = design(f, bcols + add, tr, inter)
                pa, ma = fit_pred(kind, Xa[tr], y[tr], Xa[te], gbm)
                if kind == "clf":
                    lb, la = logloss(yte, pb), logloss(yte, pa)
                else:
                    lb, la = (yte - pb) ** 2, (yte - pa) ** 2
                dd = la - lb
                bm = L.block_boot_mean(dd, B, NBOOT, seed=zlib.crc32(f'{name}|{H}|{target}|{cname}'.encode()))
                lo, hi = np.percentile(bm, [2.5, 97.5])
                p = max(2 * min((bm >= 0).mean(), (bm <= 0).mean()), 1 / NBOOT)
                coefs = ""
                if not gbm:
                    cf = (ma.coef_.ravel() if kind == "clf" else ma.coef_.ravel())
                    names_ = bcols + add + ([f"{a}*ser20" for a in add] if inter else [])
                    coefs = ";".join(f"{nm}={c:+.4f}" for nm, c in zip(names_, cf) if nm not in bcols)
                rows.append(dict(dataset=name, family=L.FAMILY[name], H=H, target=target, comparison=cname,
                                 n_train=int(tr.sum()), n_test=int(te.sum()), block=B,
                                 loss_const=float(lc.mean()), loss_base=float(lb.mean()), loss_aug=float(la.mean()),
                                 base_gain_vs_const_pct=float(100 * (lc.mean() - lb.mean()) / lc.mean()),
                                 mean_d=float(dd.mean()), rel_pct=float(100 * dd.mean() / lb.mean()),
                                 ci_lo=float(lo), ci_hi=float(hi), p=float(p), coefs=coefs))
                print(name, H, target, cname, f"rel {rows[-1]['rel_pct']:+.3f}%  CI [{lo:+.2e},{hi:+.2e}] p {p:.3f}",
                      flush=True)
    return rows


if __name__ == "__main__":
    for nm in sys.argv[1:]:
        pd.DataFrame(run(nm)).to_csv(f"{L.OUT}/t2_{nm}.csv", index=False)
