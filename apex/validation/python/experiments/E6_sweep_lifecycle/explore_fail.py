# EXPLORATORY (Part C, C10): is "accepted, then back inside" (failed breakout) more frequent at real levels than at
# matched placebo prices once the geometry at the acceptance bar is equalised?
# Acceptance K = 3 consecutive closes beyond (the state-table rule). For each accepted event, x = distance of the
# acceptance close beyond the level in ATR (A = ATR[ts-1]); outcome F = a close back inside within 20 bars after the
# acceptance bar (censored events dropped). Placebo weights are re-weighted so that the placebo x-distribution (bins
# 0-0.25, 0.25-0.5, 0.5-1, 1-2, >= 2 ATR) equals the matched-real one within each dataset. Day-block bootstrap CIs.
# Outputs: out/explore_fail.json / .txt
import json, pickle, sys
import numpy as np, pandas as pd
import e6lib as L
from analyze import Boot

K = 3
EDGES = np.array([0.0, 0.25, 0.5, 1.0, 2.0, np.inf])
lines = []
P_ = lambda *a: lines.append(" ".join(str(x) for x in a))
res = {}


def prep(D, objs, is_pl):
    xs = np.full(len(D), np.nan); F = np.full(len(D), np.nan)
    for nm, o in objs.items():
        idx = np.flatnonzero(D.ds.values == nm)
        c, seg = o["bars"]["close"], o["bars"]["seg"]; n = len(c)
        ts = D.ts.values[idx]; Pp = D.price.values[idx]; s = D.side.values[idx]; A = D.A.values[idx]
        acc = (D.c0.values[idx] >= K) & (~D.gap.values[idx]) & (D.navail.values[idx] >= K + 20)
        ja = np.where(acc, ts + K - 1, 0)
        xs[idx] = np.where(acc, s * (c[ja] - Pp) / A, np.nan)
        ttf = D.c0.values[idx] - K + 1
        fail = (~D.cens.values[idx]) & (ttf <= 20)
        F[idx] = np.where(acc, fail.astype(float), np.nan)
    return xs, F


for tf in (sys.argv[1:] or L.TFS):
    objs = {nm: pickle.load(open(L.OUT + f"obj_{nm}_{tf}.pkl", "rb")) for nm in L.DATASETS[tf]}
    alld = np.unique(np.concatenate([o["bars"]["dates"] for o in objs.values()]))
    B = Boot(alld, 1 if tf == "5m" else 2)
    E = pd.read_pickle(L.OUT + f"E_{tf}.pkl"); PL = pd.read_pickle(L.OUT + f"P_{tf}.pkl")
    E["x"], E["F"] = prep(E, objs, False)
    PL["x"], PL["F"] = prep(PL, objs, True)
    out = {}
    for spl, sp in (("IS", 0), ("OOS", 1)):
        e = E[(E.split == sp) & (E.nmatch > 0) & np.isfinite(E.F)].copy()
        p = PL[(PL.split_real == sp) & np.isfinite(PL.F)].copy()
        e["b"] = np.digitize(e.x.values, EDGES) - 1; p["b"] = np.digitize(p.x.values, EDGES) - 1
        # re-weight placebo within dataset x bin to the matched-real bin shares
        p["w2"] = 0.0
        for nm in objs:
            er = e[e.ds == nm]; pr = p[p.ds == nm]
            if len(er) == 0 or len(pr) == 0:
                continue
            for bb in range(len(EDGES) - 1):
                ne = (er.b == bb).sum(); mw = pr.w[pr.b == bb].sum()
                if ne > 0 and mw > 0:
                    p.loc[(p.ds == nm) & (p.b == bb), "w2"] = p.w[(p.ds == nm) & (p.b == bb)] * ne / mw
        a, ab = B.sums(e.date.values, e.F.values); na_, nab = B.sums(e.date.values, np.ones(len(e)))
        q, qb = B.sums(p.date_pair.values, p.F.values * p.w.values); nq, nqb = B.sums(p.date_pair.values, p.w.values)
        q2, q2b = B.sums(p.date_pair.values, p.F.values * p.w2.values); nq2, nq2b = B.sums(p.date_pair.values, p.w2.values)
        fr, fp, fp2 = a / na_, q / nq, q2 / nq2
        d_raw = (ab / nab) - (qb / nqb); d_rw = (ab / nab) - (q2b / nq2b)
        perds = {}
        for nm in objs:
            er = e[e.ds == nm]; pr = p[(p.ds == nm) & (p.w2 > 0)]
            if len(er) >= 30 and pr.w2.sum() > 0:
                perds[nm] = round(100 * (er.F.mean() - np.average(pr.F, weights=pr.w2)), 1)
        out[spl] = {"n_real": int(len(e)), "n_plac": int(len(p)), "fail_real": fr, "fail_plac": fp, "fail_plac_rw": fp2,
                    "diff_raw": fr - fp, "diff_raw_ci": L.pci(d_raw), "diff_rw": fr - fp2, "diff_rw_ci": L.pci(d_rw),
                    "p_rw": L.p_from_boot(fr - fp2, d_rw), "x_median_real": float(np.median(e.x)),
                    "x_median_plac": float(np.median(p.x)), "per_ds_rw": perds}
        v = out[spl]
        P_(f"{tf} {spl}: accepted (K={K}) matched real n {v['n_real']} placebo n {v['n_plac']}; fail<=20 real {100 * fr:.1f} "
           f"placebo {100 * fp:.1f} (raw diff {100 * v['diff_raw']:+.1f} [{100 * v['diff_raw_ci'][0]:+.1f},{100 * v['diff_raw_ci'][1]:+.1f}]) "
           f"| x-reweighted placebo {100 * fp2:.1f} diff {100 * v['diff_rw']:+.1f} [{100 * v['diff_rw_ci'][0]:+.1f},{100 * v['diff_rw_ci'][1]:+.1f}] p {v['p_rw']:.4f} "
           f"| median x real {v['x_median_real']:.2f} placebo {v['x_median_plac']:.2f} | per dataset (rw) {perds}")
    res[tf] = out
json.dump(res, open(L.OUT + "explore_fail.json", "w"), indent=1, default=lambda x: x.tolist() if hasattr(x, "tolist") else str(x))
open(L.OUT + "explore_fail.txt", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
