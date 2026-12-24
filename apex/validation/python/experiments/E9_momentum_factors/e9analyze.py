"""E9 stage A: every pre-registered analysis (A6-A9) from out/feat_*.npz.

usage: python -I e9analyze.py            -> writes out/res_*.csv and out/res_summary.json
Stages: Q1 redundancy (IS) -> factor definitions (IS) -> T1/T2 IC (IS + OOS, H = 20, 60) -> P-IC / useful / weights
        -> T3 regimes -> T4 incremental value -> T5 vote inflation -> robustness (open entry, as-registered data)
        -> Q4 RSI divergence.
Conventions fixed before any outcome was computed are listed in the report section C.
"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import squareform
from scipy.stats import norm as N
from scipy.stats import rankdata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e9lib as L  # noqa: E402

HS = (20, 60)
REPS = 2000
OUT = L.OUT
V10 = ["stack", "slope20", "slope50", "sep20_50", "sep50_200", "dist20", "rsi", "macdh", "roc10", "didiff"]
TREND_IN = ["stack", "sep50_200", "slope50", "tstat50", "roc40"]
MOMCHG_IN = ["acc20", "accroc", "dmacdh"]
STRETCH_IN = ["dist20", "rsi", "vwapdev"]
T0 = time.time()


def log(*a):
    print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)


# ------------------------------------------------------------------ helpers
class BB(L.BlockBoot):
    """block bootstrap whose blocks follow bar time: block = (bar index - first index) // B"""

    def __init__(self, idx, B, reps=REPS, seed=0):
        idx = np.asarray(idx)
        self.n = len(idx)
        self.B = max(1, int(B))
        raw = (idx - idx[0]) // self.B
        _, self.blk = np.unique(raw, return_inverse=True)
        self.nb = int(self.blk.max()) + 1
        rng = np.random.default_rng(seed)
        pick = rng.integers(0, self.nb, size=(reps, self.nb))
        cnt = np.zeros((reps, self.nb))
        np.add.at(cnt, (np.repeat(np.arange(reps), self.nb), pick.ravel()), 1.0)
        self.cnt = cnt

    def mean(self, v, mask=None):
        v = np.asarray(v, float)
        b = self.blk if mask is None else self.blk[mask]
        vv = v if mask is None else v[mask]
        s = np.bincount(b, weights=vv, minlength=self.nb)
        c = np.bincount(b, minlength=self.nb).astype(float)
        est = s.sum() / max(c.sum(), 1)
        den = self.cnt @ c
        dist = np.where(den > 0, (self.cnt @ s) / np.where(den > 0, den, 1), np.nan)
        return float(est), dist


def stat(est, dist):
    s = L.summarize(est, dist)
    s["pz"] = L.zp(est, dist)
    return s


def block_len(info_bps, H):
    return int(max(2 * H, info_bps))


def load_all(names):
    F = {}
    for nm in names:
        z = np.load(os.path.join(OUT, f"feat_{nm}.npz"))
        F[nm] = {k: z[k] for k in z.files}
        with open(os.path.join(OUT, f"data_log_{nm}.json")) as fh:
            F[nm]["_info"] = json.load(fh)
    return F


REQ = L.DIR_FEATS + L.UNS_FEATS + ["dol", "b1", "A"] + ["n_" + k for k in L.DIR_FEATS + ["dol"]]


def rows(F, H, seg):
    n = len(F["y20"])
    is_idx, oos_idx, cut = L.split(n, H)
    idx = is_idx if seg == "IS" else oos_idx
    m = np.isfinite(F[f"y{H}"][idx]) & F[f"ok{H}"][idx] & (F["A"][idx] > 0)
    for k in REQ:
        m &= np.isfinite(F[k][idx])
    return idx[m]


def nmean(F, keys, signs=None):
    signs = signs or [1.0] * len(keys)
    return np.mean([s * F["n_" + k] for k, s in zip(keys, signs)], axis=0)


# ------------------------------------------------------------------ Q1 redundancy
def q1(F, names):
    log("Q1 redundancy")
    mats, rec, unsm = {}, [], {}
    for nm in names:
        r = rows(F[nm], 20, "IS")
        X = np.column_stack([F[nm][k][r] for k in L.DIR_FEATS])
        R = L.spearman_matrix(X)
        mats[nm] = R
        ev = np.sort(np.linalg.eigvalsh(R))[::-1]
        cr = np.cumsum(ev) / ev.sum()
        U = np.column_stack([F[nm][k][r] for k in L.UNS_FEATS])
        Z = np.column_stack([U, np.abs(X), X])
        RZ = L.spearman_matrix(Z)
        unsm[nm] = RZ[:3]
        rec.append(dict(ds=nm, group=L.GROUP[nm], n_is=len(r), ev1=ev[0] / 22, ev2=ev[1] / 22, ev3=ev[2] / 22,
                        ev4=ev[3] / 22, ev5=ev[4] / 22, k80=int(np.searchsorted(cr, 0.8) + 1),
                        k90=int(np.searchsorted(cr, 0.9) + 1), pr=ev.sum() ** 2 / (ev ** 2).sum()))
    st = np.stack([mats[nm] for nm in names])
    med, mn, mx = np.median(st, 0), st.min(0), st.max(0)
    absmin = np.abs(st).min(0)
    pairs = []
    for i in range(22):
        for j in range(i + 1, 22):
            pairs.append(dict(a=L.DIR_FEATS[i], b=L.DIR_FEATS[j], med=med[i, j], min=mn[i, j], max=mx[i, j],
                              absmin=absmin[i, j],
                              redundant=bool(abs(med[i, j]) >= 0.7 and absmin[i, j] >= 0.5)))
    pd.DataFrame(pairs).to_csv(os.path.join(OUT, "res_q1_pairs.csv"), index=False)
    pd.DataFrame(med, index=L.DIR_FEATS, columns=L.DIR_FEATS).to_csv(os.path.join(OUT, "res_q1_median_rho.csv"))
    pd.DataFrame(rec).to_csv(os.path.join(OUT, "res_q1_pca.csv"), index=False)
    us = np.stack([unsm[nm] for nm in names])
    cols = L.UNS_FEATS + ["abs_" + k for k in L.DIR_FEATS] + L.DIR_FEATS
    pd.DataFrame(np.median(us, 0), index=L.UNS_FEATS, columns=cols).to_csv(
        os.path.join(OUT, "res_q1_unsigned_median.csv"))
    D = 1 - np.abs(med)
    np.fill_diagonal(D, 0.0)
    Z = linkage(squareform(D, checks=False), method="average")
    cl3 = fcluster(Z, t=0.3, criterion="distance")
    cl5 = fcluster(Z, t=0.5, criterion="distance")
    clus = pd.DataFrame(dict(feature=L.DIR_FEATS, c03=cl3, c05=cl5))
    clus.to_csv(os.path.join(OUT, "res_q1_clusters.csv"), index=False)
    np.save(os.path.join(OUT, "res_q1_linkage.npy"), Z)
    # per-dataset PCA of the median matrix too
    evm = np.sort(np.linalg.eigvalsh(med))[::-1]
    return dict(median=med, clusters=clus, linkage=Z, ev_median=(evm / evm.sum()).tolist(),
                pr_median_matrix=float(evm.sum() ** 2 / (evm ** 2).sum()))


# ------------------------------------------------------------------ factors
def define_factors(F, names, q):
    log("factor definitions (IS only)")
    # beta_S: pooled IS (H = 20) WLS of the STRETCH bracket on TREND, equal weight per dataset
    xs, ys, ws = [], [], []
    for nm in names:
        f = F[nm]
        r = rows(f, 20, "IS")
        tr = nmean(f, TREND_IN)[r]
        sb = nmean(f, STRETCH_IN)[r]
        xs.append(tr); ys.append(sb); ws.append(np.full(len(r), 1.0 / len(r)))
    x, y, w = np.concatenate(xs), np.concatenate(ys), np.concatenate(ws)
    Xm = np.c_[np.ones(len(x)), x]
    WX = Xm * w[:, None]
    beta = np.linalg.solve(Xm.T @ WX, WX.T @ y)
    beta_s = float(beta[1])
    # B-set (i): clusters at cut 0.3 with >= 2 members
    med = q["median"]
    bdefs = {}
    for c, g in q["clusters"].groupby("c03"):
        mem = list(g.feature)
        if len(mem) < 2:
            continue
        i0 = L.DIR_FEATS.index(mem[0])
        sg = [1.0 if med[i0, L.DIR_FEATS.index(m)] >= 0 else -1.0 for m in mem]
        bdefs[f"CL{c}"] = (mem, sg)
    # B-set (ii): PCA of the pooled (equal-weight average) IS Pearson correlation of n(x)
    Cs = []
    for nm in names:
        f = F[nm]
        r = rows(f, 20, "IS")
        Xn = np.column_stack([f["n_" + k][r] for k in L.DIR_FEATS])
        Cs.append(np.corrcoef(Xn, rowvar=False))
    Cp = np.mean(Cs, 0)
    ev, V = np.linalg.eigh(Cp)
    o = np.argsort(ev)[::-1]
    ev, V = ev[o], V[:, o]
    load = {}
    for k in range(3):
        v = V[:, k].copy()
        if k == 0:
            v *= np.sign(v[L.DIR_FEATS.index("stack")])
        else:
            v *= np.sign(v[np.argmax(np.abs(v))])
        load[f"PC{k + 1}"] = v
    pd.DataFrame(load, index=L.DIR_FEATS).to_csv(os.path.join(OUT, "res_factor_pc_loadings.csv"))
    fd = dict(beta_s=beta_s, beta_s_intercept=float(beta[0]), bset_clusters={k: v for k, v in bdefs.items()},
              pc_explained=(ev[:5] / ev.sum()).tolist(), pc_loadings={k: v.tolist() for k, v in load.items()})
    with open(os.path.join(OUT, "res_factor_defs.json"), "w") as fh:
        json.dump(fd, fh, indent=1)
    return fd


def add_factors(f, fd):
    f["TREND"] = nmean(f, TREND_IN)
    f["MOMCHG"] = nmean(f, MOMCHG_IN)
    f["STRETCH_RAW"] = nmean(f, STRETCH_IN)
    f["STRETCH"] = f["STRETCH_RAW"] - fd["beta_s"] * f["TREND"]
    for k, (mem, sg) in fd["bset_clusters"].items():
        f[k] = nmean(f, mem, sg)
    Xn = np.column_stack([f["n_" + k] for k in L.DIR_FEATS])
    for k, v in fd["pc_loadings"].items():
        f[k] = Xn @ np.asarray(v)


def ortho(F, names):
    rec = []
    for nm in names:
        f = F[nm]
        r = rows(f, 20, "IS")
        M = L.spearman_matrix(np.column_stack([f[k][r] for k in ("TREND", "MOMCHG", "STRETCH", "STRETCH_RAW")]))
        rec.append(dict(ds=nm, tr_mc=M[0, 1], tr_st=M[0, 2], mc_st=M[1, 2], tr_straw=M[0, 3]))
    df = pd.DataFrame(rec)
    df.to_csv(os.path.join(OUT, "res_factor_ortho.csv"), index=False)
    return df


# ------------------------------------------------------------------ T1 / T2
def signals(f, H):
    s = {k: ("T1", f[k], f[f"y{H}"]) for k in L.DIR_FEATS + ["b1", "dol"]}
    for k in L.UNS_FEATS:
        s[k] = ("T1u", f[k], f[f"ycont{H}"])
    for k in ["TREND", "MOMCHG", "STRETCH"]:
        s[k] = ("T2A", f[k], f[f"y{H}"])
    for k in [x for x in f if x.startswith("CL") or x.startswith("PC")]:
        s[k] = ("T2B", f[k], f[f"y{H}"])
    return s


def t12(F, names, yname=None, segs=("IS", "OOS"), tag="primary"):
    log("T1/T2", tag)
    rec = []
    for nm in names:
        f = F[nm]
        bps = f["_info"]["bars_per_session"]
        for H in HS:
            if yname is not None and H != 20:
                continue
            for seg in segs:
                r = rows(f, H, seg)
                bb = BB(r, block_len(bps, H), seed=H)
                for sname, (kind, x, y) in signals(f, H).items():
                    yy = (f[yname] if yname else y)
                    if kind == "T1u" and yname:
                        yy = f["sgn20"] * f[yname]
                    xr, yr = x[r], yy[r]
                    ok = np.isfinite(xr) & np.isfinite(yr)
                    if ok.sum() < 30:
                        continue
                    est, dist = bb.ic(xr, yr, None if ok.all() else ok)
                    s = stat(est, dist)
                    rec.append(dict(ds=nm, group=L.GROUP[nm.split("@")[0]], H=H, seg=seg, signal=sname, kind=kind, n=int(ok.sum()),
                                    nblocks=bb.nb, **s))
    df = pd.DataFrame(rec)
    df.to_csv(os.path.join(OUT, f"res_t12_{tag}.csv"), index=False)
    return df


def judge(df):
    """P-IC, useful, weights (A8 pass criteria)"""
    o = df[df.seg == "OOS"].copy()
    i = df[df.seg == "IS"][["ds", "H", "signal", "ic"]].rename(columns={"ic": "ic_is"})
    o = o.merge(i, on=["ds", "H", "signal"], how="left")
    o["bh"] = False
    for H in HS:
        m = o.H == H
        o.loc[m, "bh"] = L.bh(o.loc[m, "pz"].values, q=0.10)
    o["ci_ex0"] = (o.lo > 0) | (o.hi < 0)
    o["same_sign"] = np.sign(o.ic) == np.sign(o.ic_is)
    o["pic"] = o.ci_ex0 & o.same_sign & o.bh
    o["pic_sign"] = np.where(o.pic, np.sign(o.ic), 0)
    rec = []
    for (H, sname), g in o.groupby(["H", "signal"]):
        pos = g[g.pic_sign > 0]
        neg = g[g.pic_sign < 0]
        best = pos if len(pos) >= len(neg) else neg
        sgn = 1 if len(pos) >= len(neg) else -1
        opp = neg if sgn > 0 else pos
        medabs = float(np.median(np.abs(g.ic)))
        useful = (len(best) >= 3 and best.group.nunique() >= 2 and len(opp) == 0 and medabs >= 0.02)
        rec.append(dict(H=H, signal=sname, kind=g.kind.iloc[0], n_ds=len(g), median_ic=float(np.median(g.ic)),
                        median_abs_ic=medabs, n_pic_pos=len(pos), n_pic_neg=len(neg),
                        groups_pic=",".join(sorted(best.group.unique())), useful=bool(useful),
                        useful_sign=sgn if useful else 0,
                        n_ci_pos=int(((g.lo > 0)).sum()), n_ci_neg=int((g.hi < 0).sum()),
                        n_same_sign_is=int(g.same_sign.sum())))
    u = pd.DataFrame(rec)
    o.to_csv(os.path.join(OUT, "res_t12_oos_judged.csv"), index=False)
    u.to_csv(os.path.join(OUT, "res_useful.csv"), index=False)
    return o, u


# ------------------------------------------------------------------ T3 regimes
def t3(F, names):
    log("T3 regimes")
    rec, diff = [], []
    for nm in names:
        f = F[nm]
        bps = f["_info"]["bars_per_session"]
        for H in HS:
            for seg in ("IS", "OOS"):
                r = rows(f, H, seg)
                bb = BB(r, block_len(bps, H), seed=100 + H)
                cells = {"vol_C": f["vol_reg"][r] == 0, "vol_N": f["vol_reg"][r] == 1, "vol_E": f["vol_reg"][r] == 2,
                         "tr_RANGE": f["tr_reg"][r] == 0, "tr_TRANS": f["tr_reg"][r] == 1,
                         "tr_TREND": f["tr_reg"][r] == 2}
                if L.GROUP[nm] == "cme":
                    cells["ses_RTH"] = f["rth"][r].astype(bool)
                    cells["ses_ETH"] = ~f["rth"][r].astype(bool)
                for fac in ("TREND", "MOMCHG", "STRETCH"):
                    x, y = f[fac][r], f[f"y{H}"][r]
                    dists = {}
                    for c, m in cells.items():
                        if m.sum() < 30:
                            continue
                        est, dist = bb.ic(x, y, m)
                        dists[c] = (est, dist)
                        rec.append(dict(ds=nm, group=L.GROUP[nm], H=H, seg=seg, factor=fac, cell=c, n=int(m.sum()),
                                        share=float(m.mean()), **stat(est, dist)))
                    for fam, (a, b) in {"vol_E-C": ("vol_E", "vol_C"), "tr_TREND-RANGE": ("tr_TREND", "tr_RANGE"),
                                        "ses_RTH-ETH": ("ses_RTH", "ses_ETH")}.items():
                        if a in dists and b in dists:
                            est = dists[a][0] - dists[b][0]
                            dist = dists[a][1] - dists[b][1]
                            diff.append(dict(ds=nm, group=L.GROUP[nm], H=H, seg=seg, factor=fac, family=fam,
                                             **stat(est, dist)))
    c = pd.DataFrame(rec)
    d = pd.DataFrame(diff)
    c["holm"] = False
    for _, g in c.groupby(["ds", "H", "seg", "factor"]):
        c.loc[g.index, "holm"] = L.holm(g.pz.values, 0.05)
    d["holm"] = False
    for _, g in d.groupby(["ds", "H", "seg", "factor"]):
        d.loc[g.index, "holm"] = L.holm(g.pz.values, 0.05)
    c.to_csv(os.path.join(OUT, "res_t3_cells.csv"), index=False)
    d.to_csv(os.path.join(OUT, "res_t3_diffs.csv"), index=False)
    return c, d


# ------------------------------------------------------------------ T4 incremental value
def ols(X, y):
    X1 = np.c_[np.ones(len(X)), X]
    b, *_ = np.linalg.lstsq(X1, y, rcond=None)
    return b


def t4(F, names):
    log("T4 incremental value")
    rec = []
    for nm in names:
        f = F[nm]
        bps = f["_info"]["bars_per_session"]
        for H in HS:
            ri, ro = rows(f, H, "IS"), rows(f, H, "OOS")
            y = f[f"y{H}"]
            lo, hi = np.quantile(y[ri], [0.005, 0.995])
            yw = np.clip(y[ri], lo, hi)
            models = {"a_TREND": ["TREND"], "b_T+M+S": ["TREND", "MOMCHG", "STRETCH"]}
            for k in L.DIR_FEATS:
                models["c_TREND+" + k] = ["TREND", k]
            preds = {}
            for mname, cols in models.items():
                b = ols(np.column_stack([f[c][ri] for c in cols]), yw)
                preds[mname] = (np.c_[np.ones(len(ro)), np.column_stack([f[c][ro] for c in cols])] @ b, b)
            Xi = np.column_stack([f[k][ri] for k in L.DIR_FEATS])
            Xo = np.column_stack([f[k][ro] for k in L.DIR_FEATS])
            mu, sd = Xi.mean(0), Xi.std(0)
            sd[sd == 0] = 1.0
            Zi, Zo = (Xi - mu) / sd, (Xo - mu) / sd
            yc = yw - yw.mean()
            br = np.linalg.solve(Zi.T @ Zi + 1.0 * np.eye(22), Zi.T @ yc)
            preds["d_ridge22"] = (Zo @ br + yw.mean(), br)
            bb = BB(ro, block_len(bps, H), seed=200 + H)
            ea, da = bb.ic(preds["a_TREND"][0], y[ro])
            for mname, (p, b) in preds.items():
                e, dd = bb.ic(p, y[ro])
                s = stat(e - ea, dd - da)
                rec.append(dict(ds=nm, group=L.GROUP[nm], H=H, model=mname, ic=e, ic_base=ea, dic=e - ea,
                                dlo=s["lo"], dhi=s["hi"], pz=s["pz"], n_oos=len(ro),
                                coef=";".join(f"{v:.4g}" for v in np.ravel(b)[:4])))
    df = pd.DataFrame(rec)
    df.to_csv(os.path.join(OUT, "res_t4.csv"), index=False)
    s = []
    for (H, m), g in df.groupby(["H", "model"]):
        w = g[g.dlo > 0]
        s.append(dict(H=H, model=m, median_dic=float(np.median(g.dic)), n_pos_ci=len(w), groups=w.group.nunique(),
                      n_neg_ci=int((g.dhi < 0).sum()), passes=bool(len(w) >= 3 and w.group.nunique() >= 2)))
    sm = pd.DataFrame(s)
    sm.to_csv(os.path.join(OUT, "res_t4_summary.csv"), index=False)
    return df, sm


# ------------------------------------------------------------------ T5 vote inflation
def t5(F, names):
    log("T5 vote inflation")
    rec, buck, drown = [], [], []
    for nm in names:
        f = F[nm]
        bps = f["_info"]["bars_per_session"]
        for H in HS:
            out = dict(ds=nm, group=L.GROUP[nm], H=H)
            for seg in ("IS", "OOS"):
                r = rows(f, H, seg)
                Vt = np.column_stack([np.sign(f[k][r]) for k in V10])
                C = np.corrcoef(Vt, rowvar=False)
                rb = (C.sum() - 10) / 90.0
                ev = np.linalg.eigvalsh(C)
                out[f"rhobar_{seg}"] = rb
                out[f"neff_{seg}"] = 10.0 / (1 + 9 * rb)
                out[f"pr_{seg}"] = ev.sum() ** 2 / (ev ** 2).sum()
            ri, r = rows(f, H, "IS"), rows(f, H, "OOS")
            bb = BB(r, block_len(bps, H), seed=300 + H)
            y = f[f"y{H}"][r]
            sy = np.sign(y)
            Vt = np.column_stack([np.sign(f[k][r]) for k in V10])
            S = Vt.sum(1)
            a = np.array([np.mean(Vt[(Vt[:, i] != 0) & (sy != 0), i] == sy[(Vt[:, i] != 0) & (sy != 0)])
                          for i in range(10)])
            lg = np.log(a / (1 - a))
            d = np.sign(S)
            pnaive = 1.0 / (1.0 + np.exp(-(d * (Vt @ lg))))
            hit = (sy == d).astype(float)
            valid = (S != 0) & (sy != 0)
            out["acc_min"], out["acc_max"], out["acc_mean"] = a.min(), a.max(), a.mean()
            for lab, m in [(str(k), (np.abs(S) == k) & valid) for k in range(1, 11)] + \
                          [("ge8", (np.abs(S) >= 8) & valid), ("all", valid)]:
                if m.sum() == 0:
                    continue
                k_, n_ = int(hit[m].sum()), int(m.sum())
                ph, wl, wh = L.wilson(k_, n_)
                est, dist = bb.mean(hit, m)
                se_b = np.nanstd(dist, ddof=1)
                se_bin = np.sqrt(max(ph * (1 - ph), 1e-12) / n_)
                deff = max(1.0, (se_b / se_bin) ** 2) if np.isfinite(se_b) else np.nan
                ph2, wl2, wh2 = L.wilson(k_ / deff * 1.0, n_ / deff) if np.isfinite(deff) else (np.nan,) * 3
                buck.append(dict(ds=nm, group=L.GROUP[nm], H=H, absS=lab, n=n_, share=float(m.sum() / valid.sum()),
                                 hit=ph, wil_lo=wl, wil_hi=wh, deff=deff, wil_lo_deff=wl2, wil_hi_deff=wh2,
                                 p_naive=float(pnaive[m].mean())))
            # (c) ICs
            for k, x in [("S", S.astype(float)), ("TREND", f["TREND"][r])] + [("v_" + v, Vt[:, i].astype(float))
                                                                             for i, v in enumerate(V10)]:
                e, dd = bb.ic(x, y)
                s = stat(e, dd)
                out[f"ic_{k}"], out[f"ic_{k}_lo"], out[f"ic_{k}_hi"] = s["ic"], s["lo"], s["hi"]
            isic = []
            bbi = BB(ri, block_len(bps, H), seed=400 + H)
            for i, v in enumerate(V10):
                e, _ = bbi.ic(np.sign(f[v][ri]).astype(float), f[f"y{H}"][ri])
                isic.append(e)
            j = int(np.nanargmax(np.abs(isic)))
            out["best_vote_is"] = V10[j]
            out["best_vote_is_ic"] = isic[j]
            out["best_vote_oos_ic"] = out[f"ic_v_{V10[j]}"]
            e, _ = bbi.ic(np.column_stack([np.sign(f[k][ri]) for k in V10]).sum(1).astype(float), f[f"y{H}"][ri])
            out["ic_S_IS"] = e
            rec.append(out)
            # (d) drowning
            nd = f["n_dol"][r]
            for k in range(11):
                Ck = (nd + Vt[:, :k].sum(1)) / (k + 1)
                e, dd = bb.ic(Ck, y)
                s = stat(e, dd)
                drown.append(dict(ds=nm, group=L.GROUP[nm], H=H, k=k,
                                  rho_dol=float(np.corrcoef(rankdata(Ck), rankdata(f["dol"][r]))[0, 1]),
                                  rho_trend=float(np.corrcoef(rankdata(Ck), rankdata(f["TREND"][r]))[0, 1]),
                                  ic=s["ic"], lo=s["lo"], hi=s["hi"]))
    a = pd.DataFrame(rec)
    b = pd.DataFrame(buck)
    c = pd.DataFrame(drown)
    a.to_csv(os.path.join(OUT, "res_t5.csv"), index=False)
    b.to_csv(os.path.join(OUT, "res_t5_buckets.csv"), index=False)
    c.to_csv(os.path.join(OUT, "res_t5_drowning.csv"), index=False)
    return a, b, c


# ------------------------------------------------------------------ robustness vs as-registered data
def robust_reg(F, Freg, fd):
    log("robustness: as-registered data")
    names = [k for k in Freg]
    for nm in names:
        add_factors(Freg[nm], fd)
    return t12(Freg, names, segs=("IS", "OOS"), tag="asregistered")


# ------------------------------------------------------------------ Q4 RSI divergence
BLOCK_DAYS = {("cme", 20): 7, ("cme", 60): 7, ("fx", 20): 7, ("fx", 60): 7, ("crypto", 20): 40, ("crypto", 60): 120}


def q4(F, names):
    log("Q4 divergence")
    evs = []
    base = []
    for nm in names:
        f = F[nm]
        Hh, Ll, C, A = f["px_H"], f["px_L"], f["px_C"], f["A"]
        n = len(C)
        half = L.WARM + (n - L.WARM) // 2
        for H in HS:
            okH = f[f"ok{H}"] & np.isfinite(f[f"y{H}"]) & (A > 0) & (np.arange(n) >= L.WARM) & \
                (np.arange(n) + H <= n - 1)
            allidx = np.flatnonzero(okH)
            fpa = L.first_passage(Hh, Ll, C, A, allidx, H)
            for side in (-1, 1):
                dec = (fpa == 1) | (fpa == -1)
                base.append(dict(ds=nm, group=L.GROUP[nm], H=H, side=side, n=len(allidx),
                                 mean_yrev=float(np.mean(side * f[f"y{H}"][allidx])),
                                 p_rev=float(np.mean(fpa[dec] == side)), n_dec=int(dec.sum())))
            for p in (3, 5):
                ev = L.div_events(Hh, Ll, f["rsi_raw"], p)
                ev = ev[(ev.t < n) & okH[np.minimum(ev.t.values, n - 1)]].copy()
                if len(ev) == 0:
                    continue
                t = ev.t.values
                ev["yrev"] = ev.side.values * f[f"y{H}"][t]
                fp = L.first_passage(Hh, Ll, C, A, t, H)
                ev["decided"] = (fp == 1) | (fp == -1)
                ev["r"] = (fp == ev.side.values).astype(float)
                ev["ds"], ev["group"], ev["H"], ev["p"] = nm, L.GROUP[nm], H, p
                ev["t_ns"] = f["t_ns"][t]
                ev["half"] = np.where(t < half, "H1", "H2")
                evs.append(ev)
    E = pd.concat(evs, ignore_index=True)
    E.to_csv(os.path.join(OUT, "res_q4_events.csv.gz"), index=False)
    pd.DataFrame(base).to_csv(os.path.join(OUT, "res_q4_allbars.csv"), index=False)
    rec = []
    for (g, p, H), G in E.groupby(["group", "p", "H"]):
        P = G[G.pattern]
        bdays = BLOCK_DAYS[(g, H)]
        blk_raw = (P.t_ns.values - E.t_ns.min()) // (bdays * 86400 * 10 ** 9)
        _, blk = np.unique(blk_raw, return_inverse=True)
        nb = blk.max() + 1
        rng = np.random.default_rng(500 + p + H)
        pick = rng.integers(0, nb, size=(REPS, nb))
        cnt = np.zeros((REPS, nb))
        np.add.at(cnt, (np.repeat(np.arange(REPS), nb), pick.ravel()), 1.0)

        def diff_stat(val, m1, m0):
            s1 = np.bincount(blk[m1], weights=val[m1], minlength=nb)
            c1 = np.bincount(blk[m1], minlength=nb).astype(float)
            s0 = np.bincount(blk[m0], weights=val[m0], minlength=nb)
            c0 = np.bincount(blk[m0], minlength=nb).astype(float)
            est = s1.sum() / max(c1.sum(), 1) - s0.sum() / max(c0.sum(), 1)
            with np.errstate(invalid="ignore", divide="ignore"):
                dist = (cnt @ s1) / (cnt @ c1) - (cnt @ s0) / (cnt @ c0)
            return est, dist, int(c1.sum()), int(c0.sum()), s1.sum() / max(c1.sum(), 1), s0.sum() / max(c0.sum(), 1)

        dv = P["div"].values
        yv = P.yrev.values
        rv = P.r.values
        dec = P.decided.values
        e1, d1, n1, n0, m1, m0 = diff_stat(yv, dv, ~dv)
        e2, d2, k1, k0, r1, r0 = diff_stat(rv, dv & dec, (~dv) & dec)
        out = dict(group=g, p=p, H=H, n_div=n1, n_nodiv=n0, mean_div=m1, mean_nodiv=m0, dmean=e1,
                   dmean_lo=np.nanpercentile(d1, 2.5), dmean_hi=np.nanpercentile(d1, 97.5),
                   p1_mean=float(N.sf(e1 / np.nanstd(d1, ddof=1))),
                   n_dec_div=k1, n_dec_nodiv=k0, prev_div=r1, prev_nodiv=r0, dprev=e2,
                   dprev_lo=np.nanpercentile(d2, 2.5), dprev_hi=np.nanpercentile(d2, 97.5),
                   p1_rev=float(N.sf(e2 / np.nanstd(d2, ddof=1))), nblocks=int(nb))
        out["p_test"] = max(out["p1_mean"], out["p1_rev"])
        for h in ("H1", "H2"):
            Q = P[P.half == h]
            qd = Q["div"].values
            out[f"dmean_{h}"] = Q.yrev.values[qd].mean() - Q.yrev.values[~qd].mean() if qd.any() and (~qd).any() \
                else np.nan
            qq = Q.decided.values
            out[f"dprev_{h}"] = Q.r.values[qd & qq].mean() - Q.r.values[(~qd) & qq].mean() \
                if (qd & qq).any() and ((~qd) & qq).any() else np.nan
        A_ = G
        out["mean_allpiv"] = float(A_.yrev.mean())
        out["prev_allpiv"] = float(A_.r.values[A_.decided.values].mean())
        for side in (-1, 1):
            S_ = P[P.side == side]
            sd = S_["div"].values
            out[f"dmean_side{side}"] = S_.yrev.values[sd].mean() - S_.yrev.values[~sd].mean() \
                if sd.any() and (~sd).any() else np.nan
            out[f"n_div_side{side}"] = int(sd.sum())
        rec.append(out)
    R = pd.DataFrame(rec)
    R["holm"] = L.holm(R.p_test.values, 0.05)
    R["pass"] = R.holm & (R.dmean_lo > 0) & (R.dprev_lo > 0) & (R.dmean_H1 > 0) & (R.dmean_H2 > 0) & \
        (R.dprev_H1 > 0) & (R.dprev_H2 > 0)
    R.to_csv(os.path.join(OUT, "res_q4.csv"), index=False)
    # per dataset descriptive
    per = []
    for (nm, p, H), G in E.groupby(["ds", "p", "H"]):
        P = G[G.pattern]
        dv = P["div"].values
        dec = P.decided.values
        per.append(dict(ds=nm, p=p, H=H, n_piv=len(G), n_pattern=len(P), n_div=int(dv.sum()),
                        mean_div=P.yrev.values[dv].mean() if dv.any() else np.nan,
                        mean_nodiv=P.yrev.values[~dv].mean() if (~dv).any() else np.nan,
                        prev_div=P.r.values[dv & dec].mean() if (dv & dec).any() else np.nan,
                        prev_nodiv=P.r.values[(~dv) & dec].mean() if ((~dv) & dec).any() else np.nan))
    pd.DataFrame(per).to_csv(os.path.join(OUT, "res_q4_per_ds.csv"), index=False)
    return R


# ------------------------------------------------------------------ main
def main():
    names = L.DATASETS
    F = load_all(names)
    log("loaded", len(F))
    q = q1(F, names)
    fd = define_factors(F, names, q)
    for nm in names:
        add_factors(F[nm], fd)
    ort = ortho(F, names)
    df = t12(F, names)
    o, u = judge(df)
    dfo = t12(F, names, yname="y20o", segs=("OOS",), tag="openentry")
    c3, d3 = t3(F, names)
    t4df, t4s = t4(F, names)
    a5, b5, c5 = t5(F, names)
    R = q4(F, names)
    Freg = load_all([x + "@reg" for x in L.REPAIRED])
    dreg = robust_reg(F, Freg, fd)
    summ = dict(beta_s=fd["beta_s"], ortho_median=ort[["tr_mc", "tr_st", "mc_st", "tr_straw"]].abs().median().to_dict(),
                pr_median_matrix=q["pr_median_matrix"], ev_median=q["ev_median"][:6])
    with open(os.path.join(OUT, "res_summary.json"), "w") as fh:
        json.dump(summ, fh, indent=1, default=float)
    log("done")


def main_robust():
    """rerun only the as-registered robustness stage and the summary (stages before it are unchanged)"""
    names = L.DATASETS
    with open(os.path.join(OUT, "res_factor_defs.json")) as fh:
        fd = json.load(fh)
    Freg = load_all([x + "@reg" for x in L.REPAIRED])
    robust_reg(None, Freg, fd)
    ort = pd.read_csv(os.path.join(OUT, "res_factor_ortho.csv"))
    med = pd.read_csv(os.path.join(OUT, "res_q1_median_rho.csv"), index_col=0).values
    ev = np.sort(np.linalg.eigvalsh(med))[::-1]
    summ = dict(beta_s=fd["beta_s"], ortho_median=ort[["tr_mc", "tr_st", "mc_st", "tr_straw"]].abs().median().to_dict(),
                pr_median_matrix=float(ev.sum() ** 2 / (ev ** 2).sum()), ev_median=(ev / ev.sum())[:6].tolist())
    with open(os.path.join(OUT, "res_summary.json"), "w") as fh:
        json.dump(summ, fh, indent=1, default=float)
    log("done (robust stage)")


if __name__ == "__main__":
    if sys.argv[1:] == ["robust"]:
        main_robust()
    else:
        main()
