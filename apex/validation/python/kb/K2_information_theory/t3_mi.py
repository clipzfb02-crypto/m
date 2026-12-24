"""T3 (PREREG Q1-MI and Q2): model-free MI of candidate features with forward outcomes, circular-shift nulls,
correlation comparison, IS/OOS stability, and KSG-CMI of entropy features given RV/ER with a local-permutation
null. Usage: python t3_mi.py <dataset>. Writes out/t3_<ds>.csv and out/t3cmi_<ds>.csv."""
import sys
import time
import zlib

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from scipy.stats import pearsonr, spearmanr

import itlib as L

FEATS = ["lrv5", "lrv20", "lrv120", "vratio", "latr_ratio", "lpark20", "er20", "er120", "ser20", "ser120", "mom20",
         "rsi14c", "dist20", "rangepos", "lrvol", "body", "disp", "zabs", "surprise", "dup", "ddn", "dol",
         "pe3", "pe4", "sampen", "lz", "ordpers", "tod"]
ENT = ["pe3", "pe4", "sampen", "lz", "ordpers"]
TODMIN = {"5m": 30, "15m": 30, "1h": 60, "4h": 240}


def tf_of(name):
    return name[4:] if name.startswith("NQ_L") else name.split("_")[1]


def local_perm_null_fast(x, y, z, k=5, kperm=5, nperm=200, seed=0):
    """Runge (2018) local permutation; x_i replaced by x of a random one of its kperm nearest Z-neighbours
    (drawn with replacement, as is common in practice; cf. Zan et al. 2022)."""
    rng = np.random.default_rng(seed)
    _, nb = cKDTree(z).query(z, k=kperm + 1, p=np.inf)
    nb = nb[:, 1:]
    out = np.empty(nperm); n = len(x)
    for b in range(nperm):
        perm = nb[np.arange(n), rng.integers(0, kperm, n)]
        out[b] = L.cmi_ksg(x[perm], y, z, k)
    return out


def main(name):
    t0 = time.time()
    f = pd.read_pickle(f"{L.OUT}/feat_{name}.pkl")
    d, _ = L.load(name); d = d.iloc[600:].reset_index(drop=True)
    n = len(f); cut = int(0.6 * n)
    rows, crow = [], []
    rng = np.random.default_rng(zlib.crc32(name.encode()))
    for H in (20, 5):
        trm = np.zeros(n, bool); trm[: cut - H] = True
        f["tod"] = L.tod_feature(d, f, trm, TODMIN[tf_of(name)])
        segs = {"IS": np.arange(0, cut - H, H), "OOS": np.arange(cut, n - H, H)}
        for seg, idx in segs.items():
            g = f.iloc[idx]
            good = np.all(np.isfinite(g[FEATS + [f"R{H}"]].values), axis=1)
            g = g[good]
            R = g[f"R{H}"].values
            outs = {"absR": np.abs(R), "R": R}
            nz = R != 0
            for feat in FEATS:
                x = g[feat].values
                cx = L.copula(x, rng)
                for oname in ("absR", "R", "D1"):
                    if oname == "D1":
                        xx, yy = cx[nz], (R[nz] > 0).astype(int)
                        est = lambda a, b: L.mi_ross(a, b, 5)
                        mi = est(xx, yy); sp = spearmanr(xx, yy)[0]; pr = pearsonr(xx, yy)[0]
                        xb, yb = xx, yy + rng.uniform(-0.25, 0.25, len(yy))
                    else:
                        yy = outs[oname]; cy = L.copula(yy, rng)
                        est = lambda a, b: L.mi_ksg(a, b, 5)
                        xx = cx; mi = est(cx, cy); sp = spearmanr(x, yy)[0]; pr = pearsonr(x, yy)[0]
                        yy = cy; xb, yb = x, outs[oname]
                    row = dict(dataset=name, family=L.FAMILY[name], H=H, segment=seg, feature=feat, outcome=oname,
                               n=len(yy), mi=mi, spearman=sp, pearson=pr)
                    if seg == "OOS":
                        nnull = 200 if feat in ENT else 100
                        nl = L.shift_null(xx, yy, est, nnull, seed=int(rng.integers(1 << 30)))
                        row.update(null_mean=nl.mean(), null_sd=nl.std(), null_q99=np.quantile(nl, 0.99),
                                   p=(1 + (nl >= mi).sum()) / (1 + nnull), excess=mi - nl.mean(),
                                   rho_I=float(np.sqrt(1 - np.exp(-2 * max(mi - nl.mean(), 0)))))
                        if oname != "D1":
                            row.update(mi_bin10=L.mi_binned(xb, yb, 10), mi_bin10_mm=L.mi_binned(xb, yb, 10, True),
                                       mi_bin30=L.mi_binned(xb, yb, 30))
                    rows.append(row)
            if seg == "OOS":  # conditional MI of entropy features given RV/ER
                z = np.c_[L.copula(g.lrv20.values, rng), L.copula(g.lrv120.values, rng), L.copula(g.er20.values, rng)]
                y = L.copula(np.abs(R), rng)
                for feat in ("pe3", "sampen", "lz"):
                    x = L.copula(g[feat].values, rng)
                    c = L.cmi_ksg(x, y, z, 5)
                    nl = local_perm_null_fast(x, y, z, 5, 5, 200, seed=int(rng.integers(1 << 30)))
                    crow.append(dict(dataset=name, family=L.FAMILY[name], H=H, feature=feat, n=len(y), cmi=c,
                                     null_mean=nl.mean(), null_sd=nl.std(), p=(1 + (nl >= c).sum()) / 201,
                                     excess=c - nl.mean()))
                    print(name, H, "CMI", feat, f"{c:+.5f} null {nl.mean():+.5f}±{nl.std():.5f}", flush=True)
        print(name, H, "done", round(time.time() - t0), "s", flush=True)
        # saved after each horizon (an interrupted run keeps the finished horizon); results are unchanged
        pd.DataFrame(rows).to_csv(f"{L.OUT}/t3_{name}.csv", index=False)
        pd.DataFrame(crow).to_csv(f"{L.OUT}/t3cmi_{name}.csv", index=False)


if __name__ == "__main__":
    main(sys.argv[1])
