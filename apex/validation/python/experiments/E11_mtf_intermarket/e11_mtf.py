"""E11 family A (MTF alignment) and family L (HTF leakage). See prereg.md sections 1-4.

usage: python e11_mtf.py [L]        (L = pivot length, default 3; 2 and 5 are the pre-registered sensitivities)
"""
import json
import sys
import time

import numpy as np
import pandas as pd
import statsmodels.api as sm

import e11lib as E

LP = int(sys.argv[1]) if len(sys.argv) > 1 else 3
NBOOT = 2000
SEED = 11

HIER = {
    "DAY": dict(tf="1h", rows=[("HI", "1D"), ("LO", "4h")], block="week",
                ds=[("NQL", None, None), ("ES", None, None), ("SI", None, None), ("CL", None, None),
                    ("BTC", "2019-01-01", None)]),
    "SCALP": dict(tf="5m", rows=[("HI", "1h"), ("LO", "15m")], block="day",
                  ds=[("NQL", None, None), ("ES", None, None), ("NQ", None, None), ("YM", None, None),
                      ("RTY", None, None), ("CL", None, None), ("GC", None, None), ("BTC", "2023-01-01", None)]),
}


# ------------------------------------------------------------------------------------------------ bootstrap
def _weights(nb, rng):
    draws = rng.integers(0, nb, size=(NBOOT, nb))
    W = np.zeros((NBOOT, nb), dtype=np.int32)
    for i in range(NBOOT):
        W[i] = np.bincount(draws[i], minlength=nb)
    return W


def boot_diff(blk, x, g1, g2=None, seed=SEED):
    """mean(x|g1) - mean(x|g2) (or mean(x|g1) if g2 is None); blocks resampled with replacement."""
    ub, inv = np.unique(blk, return_inverse=True)
    nb = len(ub)
    S1 = np.bincount(inv[g1], weights=x[g1], minlength=nb)
    N1 = np.bincount(inv[g1], minlength=nb).astype(float)
    est = S1.sum() / max(N1.sum(), 1)
    if g2 is not None:
        S2 = np.bincount(inv[g2], weights=x[g2], minlength=nb)
        N2 = np.bincount(inv[g2], minlength=nb).astype(float)
        est -= S2.sum() / max(N2.sum(), 1)
    W = _weights(nb, np.random.default_rng(seed))
    with np.errstate(invalid="ignore", divide="ignore"):
        bs = (W @ S1) / (W @ N1)
        if g2 is not None:
            bs = bs - (W @ S2) / (W @ N2)
    bs = bs[np.isfinite(bs)]
    lo, hi = np.percentile(bs, [2.5, 97.5])
    p = 2 * min((bs <= 0).mean(), (bs >= 0).mean())
    p = max(p, 1.0 / len(bs))
    return dict(est=float(est), lo=float(lo), hi=float(hi), p=float(min(p, 1.0)), n1=int(N1.sum()),
                n2=int(N2.sum()) if g2 is not None else None, blocks=int(nb))


def wilson(k, n):
    if n == 0:
        return (np.nan, np.nan)
    lo, hi = E.AS.wilson_ci(k, n)
    return (float(lo), float(hi))


# ------------------------------------------------------------------------------------------------ scoring
def level(c, r1, r2):
    a = (r1 == c) & (r2 == c)
    o = (r1 == -c) & (r2 == -c)
    return np.where(a, "ALIGNED", np.where(o, "OPPOSED", "MIXED"))


def dir_rows(F, H=12, hi="HI_conf", lo="LO_conf"):
    m = (F["c"] != 0) & F[f"v{H}"] & (F[f"y{H}"] != 0) & F["seg"].isin(["IS", "OOS"]) & F["atr"].notna()
    D = F.loc[m, ["rid", "seg", "blk", "time", "c", hi, lo, f"y{H}"]].copy()
    D.columns = ["rid", "seg", "blk", "time", "c", "r1", "r2", "y"]
    D["hit"] = (D["y"] == D["c"]).astype(float)
    pu = D.groupby(["rid", "seg"])["y"].transform(lambda s: (s > 0).mean())
    D["base"] = np.where(D["c"] > 0, pu, 1 - pu)
    D["ex"] = D["hit"] - D["base"]
    D["lvl"] = level(D["c"].to_numpy(), D["r1"].to_numpy(), D["r2"].to_numpy())
    return D


def dol_rows(F, hi="HI_conf", lo="LO_conf", coefs=None):
    m = (F["c"] != 0) & F["race"].isin([0, 1]) & F["seg"].isin(["IS", "OOS"])
    D = F.loc[m, ["rid", "seg", "blk", "time", "c", hi, lo, "race", "d_up", "d_dn"]].copy()
    D.columns = ["rid", "seg", "blk", "time", "c", "r1", "r2", "race", "d_up", "d_dn"]
    D["x"] = np.log(D["d_dn"] / D["d_up"])
    D["u"] = (D["race"] == 1).astype(float)
    if coefs is None:
        coefs = {}
        for rid, g in D[D.seg == "IS"].groupby("rid"):
            X = sm.add_constant(g["x"].to_numpy())
            coefs[rid] = sm.Logit(g["u"].to_numpy(), X).fit(disp=0).params
    a = D["rid"].map(lambda r: coefs[r][0]).to_numpy()
    b = D["rid"].map(lambda r: coefs[r][1]).to_numpy()
    pu = 1 / (1 + np.exp(-(a + b * D["x"].to_numpy())))
    D["base"] = np.where(D["c"] > 0, pu, 1 - pu)
    D["hit"] = np.where(D["c"] > 0, D["u"], 1 - D["u"])
    D["ex"] = D["hit"] - D["base"]
    D["lvl"] = level(D["c"].to_numpy(), D["r1"].to_numpy(), D["r2"].to_numpy())
    return D, coefs


def level_table(D):
    # R10 note: the 'wilson' interval below is the pre-registered iid interval. Chart bars carry overlapping 12/24-bar
    # outcomes and persistent states, so it is 2.6-3.6x too narrow (r10/r10_ci.py); the report shows block-bootstrap CIs.
    rows = []
    for (rid, seg), g in list(D.groupby(["rid", "seg"])) + [(("ALL", s), D[D.seg == s]) for s in ("IS", "OOS")]:
        r = dict(rid=rid, seg=seg, n=len(g), hit=g.hit.mean(), base=g.base.mean(), ex=g.ex.mean())
        for lv in ("ALIGNED", "MIXED", "OPPOSED"):
            q = g[g.lvl == lv]
            k = int(q.hit.sum())
            r[lv] = dict(n=len(q), share=len(q) / max(len(g), 1), hit=q.hit.mean() if len(q) else np.nan,
                         wilson=wilson(k, len(q)), base=q.base.mean() if len(q) else np.nan,
                         ex=q.ex.mean() if len(q) else np.nan)
        rows.append(r)
    return rows


def delta(D, seg, ref="rest"):
    q = D[D.seg == seg]
    g1 = (q.lvl == "ALIGNED").to_numpy()
    g2 = (q.lvl != "ALIGNED").to_numpy() if ref == "rest" else (q.lvl == "OPPOSED").to_numpy()
    return boot_diff(q.blk.to_numpy(), q.ex.to_numpy(), g1, g2)


def mean_ci(D, seg, mask=None):
    q = D[D.seg == seg]
    g = np.ones(len(q), bool) if mask is None else mask(q)
    return boot_diff(q.blk.to_numpy(), q.ex.to_numpy(), g)


def row_alone(F, col, H=12):
    m = (F[col] != 0) & F[f"v{H}"] & (F[f"y{H}"] != 0) & F["seg"].isin(["IS", "OOS"])
    D = F.loc[m, ["rid", "seg", "blk", col, f"y{H}"]].copy()
    D.columns = ["rid", "seg", "blk", "call", "y"]
    pu = D.groupby(["rid", "seg"])["y"].transform(lambda s: (s > 0).mean())
    D["ex"] = (D.y == D.call).astype(float) - np.where(D.call > 0, pu, 1 - pu)
    return {s: mean_ci(D.rename(columns={}), s) for s in ("IS", "OOS")}


def leak_cells(F, rowname, feat, H=12):
    v = {"struct": ("conf", "leak", "dev"), "candle": ("dconf", "dleak", "ddev")}[feat]
    cols = [f"{rowname}_{x}" for x in v]
    m = F["seg"].isin(["IS", "OOS"]) & F[f"v{H}"] & (F[f"y{H}"] != 0)
    for c_ in cols:
        m &= F[c_] != 0
    D = F.loc[m, ["rid", "seg", "blk", f"y{H}"] + cols].copy()
    y = D[f"y{H}"].to_numpy()
    pu = D.groupby(["rid", "seg"])[f"y{H}"].transform(lambda s: (s > 0).mean()).to_numpy()
    ex = {}
    for name, c_ in zip(("CONF", "LEAK", "DEV"), cols):
        call = D[c_].to_numpy()
        ex[name] = (y == call).astype(float) - np.where(call > 0, pu, 1 - pu)
    res = {}
    for seg in ("IS", "OOS"):
        s = (D.seg == seg).to_numpy()
        blk = D.blk.to_numpy()[s]
        allm = np.ones(s.sum(), bool)
        res[seg] = dict(n=int(s.sum()),
                        CONF=boot_diff(blk, ex["CONF"][s], allm), LEAK=boot_diff(blk, ex["LEAK"][s], allm),
                        DEV=boot_diff(blk, ex["DEV"][s], allm),
                        LEAK_minus_CONF=boot_diff(blk, ex["LEAK"][s] - ex["CONF"][s], allm),
                        DEV_minus_CONF=boot_diff(blk, ex["DEV"][s] - ex["CONF"][s], allm))
    return res


def logloss_test(D):
    """OOS log-loss of y_up ~ c + r1 + r2 vs y_up ~ c (dataset intercepts), IS fit."""
    y = (D.y > 0).astype(float).to_numpy()
    dums = pd.get_dummies(D.rid, drop_first=False).astype(float)
    X0 = np.column_stack([dums.to_numpy(), D.c.to_numpy()])
    X1 = np.column_stack([X0, D.r1.to_numpy(), D.r2.to_numpy()])
    isr = (D.seg == "IS").to_numpy()
    m0 = sm.Logit(y[isr], X0[isr]).fit(disp=0)
    m1 = sm.Logit(y[isr], X1[isr]).fit(disp=0)
    oos = ~isr
    p0 = np.clip(m0.predict(X0[oos]), 1e-9, 1 - 1e-9)
    p1 = np.clip(m1.predict(X1[oos]), 1e-9, 1 - 1e-9)
    l0 = -(y[oos] * np.log(p0) + (1 - y[oos]) * np.log(1 - p0))
    l1 = -(y[oos] * np.log(p1) + (1 - y[oos]) * np.log(1 - p1))
    d = l1 - l0
    r = boot_diff(D.blk.to_numpy()[oos], d, np.ones(oos.sum(), bool))
    r["coef_r1"] = float(m1.params[-2]); r["coef_r2"] = float(m1.params[-1]); r["coef_c_m1"] = float(m1.params[-3])
    r["coef_c_m0"] = float(m0.params[-1])
    return r


def corr_states(F):
    m = F["seg"].isin(["IS", "OOS"]) & (F.c != 0) & (F.HI_conf != 0) & (F.LO_conf != 0)
    X = F.loc[m, ["HI_conf", "LO_conf", "c"]].to_numpy().astype(float)
    C = np.corrcoef(X.T)
    w = np.ones(3) / 3
    neff = (w.sum()) ** 2 / (w @ C @ w)
    pall = float(((X[:, 0] == X[:, 1]) & (X[:, 1] == X[:, 2])).mean())
    pp = (X > 0).mean(axis=0)
    pind = float(np.prod(pp) + np.prod(1 - pp))
    return dict(rho_HI_LO=float(C[0, 1]), rho_LO_C=float(C[1, 2]), rho_HI_C=float(C[0, 2]), neff_equal=float(neff),
                p_all_agree=pall, p_all_agree_indep=pind, n=int(m.sum()))


# ------------------------------------------------------------------------------------------------ main
def main():
    t0 = time.time()
    res = {"L": LP}
    for hn, spec in HIER.items():
        frames, metas = [], []
        for rid, st, en in spec["ds"]:
            F, meta = E.build_frame(rid, spec["tf"], spec["rows"], st, en, L=LP, R=LP, block=spec["block"])
            frames.append(F); metas.append(meta)
            print(hn, rid, len(F), f"{time.time() - t0:.0f}s", flush=True)
        F = pd.concat(frames, ignore_index=True)
        F.to_pickle(f"{E.OUT}/frames_{hn}_L{LP}.pkl")
        R = {"meta": metas}
        # agreement-state correlation / n_eff (extends R7-T3)
        R["state_corr"] = {rid: corr_states(F[F.rid == rid]) for rid in F.rid.unique()}
        # primary: DIR H=12 and DOL
        Dd = dir_rows(F, 12)
        Dl, coefs = dol_rows(F)
        R["dol_baseline_coefs"] = {k: [float(v[0]), float(v[1])] for k, v in coefs.items()}
        race_ok = F[(F.c != 0) & F.seg.isin(["IS", "OOS"]) & (F.race > -2)]
        R["race_shares"] = {rid: dict(decided=float(g.race.isin([0, 1]).mean()), undecided=float((g.race == -1).mean()),
                                      ambiguous=float((g.race == 2).mean()), n=len(g))
                            for rid, g in race_ok.groupby("rid")}
        for on, D in (("DIR", Dd), ("DOL", Dl)):
            R[on] = dict(levels=level_table(D),
                         delta_rest={s: delta(D, s, "rest") for s in ("IS", "OOS")},
                         delta_opp={s: delta(D, s, "opp") for s in ("IS", "OOS")},
                         chart_alone={s: mean_ci(D, s) for s in ("IS", "OOS")},
                         per_ds_delta={rid: {s: delta(D[D.rid == rid], s, "rest") for s in ("IS", "OOS")}
                                       for rid in D.rid.unique()})
        R["DIR"]["logloss"] = logloss_test(Dd)
        R["row_alone"] = {r: row_alone(F, f"{r}_conf") for r in ("HI", "LO")}
        if LP == 3:
            for H in (6, 24):
                DH = dir_rows(F, H)
                R[f"DIR_H{H}"] = {s: delta(DH, s, "rest") for s in ("IS", "OOS")}
            # leakage family L
            R["leak"] = {f"{r}_{f}": leak_cells(F, r, f) for r in ("HI", "LO") for f in ("struct", "candle")}
            # A statistic recomputed with leaked / developing rows
            for var in ("leak", "dev"):
                DdL = dir_rows(F, 12, f"HI_{var}", f"LO_{var}")
                DlL, _ = dol_rows(F, f"HI_{var}", f"LO_{var}", coefs)
                R[f"A_with_{var}"] = {"DIR": {s: delta(DdL, s, "rest") for s in ("IS", "OOS")},
                                      "DOL": {s: delta(DlL, s, "rest") for s in ("IS", "OOS")}}
        res[hn] = R
        print(hn, "done", f"{time.time() - t0:.0f}s", flush=True)
    # Holm over the 4 primary tests
    if LP == 3:
        keys = [("DAY", "DIR"), ("DAY", "DOL"), ("SCALP", "DIR"), ("SCALP", "DOL")]
        ps = [res[h][o]["delta_rest"]["OOS"]["p"] for h, o in keys]
        rej, padj = E.AS.holm(ps)
        res["holm"] = {"keys": [f"{h}-{o}" for h, o in keys], "p": ps, "p_holm": padj.tolist(),
                       "reject": rej.tolist()}
    json.dump(res, open(f"{E.OUT}/mtf_L{LP}.json", "w"), default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o),
              indent=1)
    print("total", f"{time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
