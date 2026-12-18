"""R10 red-team verification of E11 C2 (persistent sister-swept state, smt_inter section 2.3, chronological split).

1. Reproduce the L3H12 IS and OOS sP coefficients and the OOS log-loss gain of the IS-fitted model with E11's own prep
   (e11_smt.prep) but an independent fit + sandwich implementation (statsmodels point estimate, hand-written
   cluster-robust covariance, checked against E11's ac x UTC-day CI).
2. Dependence check (NEW). Panel rows are every 2nd bar of every intact pool for up to 300 bars, so one pool's rows
   (and its sP stretch of 2-31 bars) cross UTC-day boundaries, most of all on 1h (300 bars ~ 12 trading days).
   ac x day clusters cannot absorb that. Re-estimate the CI with ac x ISO-week clusters and with week-only clusters
   (all asset classes share a cluster; t(G-1) critical value because G is small), and bootstrap the log-loss gain with
   ac x week clusters.
3. Decomposition (NEW, descriptive): OOS refit within each timeframe and without FX (FX = 6E/6B starts 2026-03-08,
   so on 5m/15m it is almost entirely OOS and enters only through the OOS refit).
Outputs r10/out/r10_c2.json.
"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats as st

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, EXP)
import e11_smt as S  # noqa: E402

OUT = os.path.join(HERE, "out")
T0 = time.time()
FORM = S.BASE + " + sF + sP + sO"


def log(*a):
    print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)


def sandwich(m, groups, small_g_t=False):
    """Cluster-robust covariance for a statsmodels Logit result (same small-sample factor as statsmodels:
    G/(G-1) * (N-1)/(N-K)). Returns (se vector, G, critical value)."""
    X = m.model.exog
    y = m.model.endog
    p = m.predict(which="mean") if hasattr(m, "predict") else None
    p = 1 / (1 + np.exp(-(X @ m.params.to_numpy())))
    sc = X * (y - p)[:, None]
    Hinv = np.linalg.inv((X * (p * (1 - p))[:, None]).T @ X)
    g = pd.factorize(groups)[0]
    G = g.max() + 1
    Sg = np.zeros((G, X.shape[1]))
    np.add.at(Sg, g, sc)
    N, K = X.shape
    V = Hinv @ (Sg.T @ Sg) @ Hinv * (G / (G - 1)) * ((N - 1) / (N - K))
    crit = st.t.ppf(0.975, G - 1) if small_g_t else 1.959963984540054
    return np.sqrt(np.diag(V)), G, crit


def coef_ci(m, groups, name="sP", small_g_t=False):
    se, G, crit = sandwich(m, groups, small_g_t)
    k = list(m.params.index).index(name)
    b = float(m.params.iloc[k])
    z = b / se[k]
    p = float(2 * st.t.sf(abs(z), G - 1)) if small_g_t else float(2 * st.norm.sf(abs(z)))
    return dict(b=b, lo=b - crit * se[k], hi=b + crit * se[k], se=float(se[k]), G=int(G), p=p)


def clusters(D):
    wk = ((D.day.to_numpy() + 3) // 7).astype(str)            # Monday-start ISO-like week of the UTC day
    return {"ac_day": D.clu.to_numpy(),
            "ac_week": (D.ac.astype(str) + "_" + wk).to_numpy(),
            "week": wk}


def main():
    res = {}
    stored = {r["name"]: r for r in json.load(open(os.path.join(EXP, "out", "smt.json")))}
    for name in ("L3H12", "L3H12_placebo", "L5H30"):
        P = S.prep(S.PANELS[name])
        r = {"n_by_seg": P.seg.value_counts().to_dict()}
        fits = {}
        for seg in ("IS", "OOS"):
            D = P[P.seg == seg].reset_index(drop=True)
            m = smf.logit(FORM, D).fit(disp=0, maxiter=200)
            fits[seg] = (m, D)
            cl = clusters(D)
            r[seg] = {"n": len(D), "n_sP": int(D.sP.sum()),
                      "ac_day": coef_ci(m, cl["ac_day"]),
                      "ac_week": coef_ci(m, cl["ac_week"]),
                      "week_tG": coef_ci(m, cl["week"], small_g_t=True)}
            so = stored[name][seg]["sP"]
            r[seg]["match_stored_ac_day"] = bool(abs(r[seg]["ac_day"]["b"] - so["b"]) < 1e-6
                                                 and abs(r[seg]["ac_day"]["lo"] - so["lo"]) < 1e-4)
            log(name, seg, {k: {kk: round(vv, 4) for kk, vv in v.items()} for k, v in r[seg].items()
                            if isinstance(v, dict)}, "match", r[seg]["match_stored_ac_day"])
        # OOS log-loss of the IS-fitted model with vs without sP; cluster bootstrap under three cluster units
        mI, DI = fits["IS"]
        m0 = smf.logit(S.BASE + " + sF + sO", DI).fit(disp=0, maxiter=200)
        DO = fits["OOS"][1]
        p1 = np.clip(mI.predict(DO), 1e-9, 1 - 1e-9); p0 = np.clip(m0.predict(DO), 1e-9, 1 - 1e-9)
        y = DO.hit.to_numpy()
        d = -(y * np.log(p1) + (1 - y) * np.log(1 - p1)) + (y * np.log(p0) + (1 - y) * np.log(1 - p0))
        r["oos_ll"] = {"dLL": float(d.mean()), "stored": stored[name]["oos_ll"]["dLL"]}
        for cname, cv in clusters(DO).items():
            cl_, inv = np.unique(cv, return_inverse=True)
            Ssum = np.bincount(inv, weights=d); N = np.bincount(inv).astype(float)
            rng = np.random.default_rng(11)
            bs = np.array([(w @ Ssum) / (w @ N) for w in
                           (np.bincount(rng.integers(0, len(cl_), len(cl_)), minlength=len(cl_)) for _ in range(2000))])
            r["oos_ll"][cname] = dict(lo=float(np.percentile(bs, 2.5)), hi=float(np.percentile(bs, 97.5)),
                                      p_less=float((bs >= 0).mean()), G=int(len(cl_)))
        log(name, "oos_ll", r["oos_ll"])
        if name == "L3H12":
            # decomposition of the OOS refit (descriptive)
            DO = fits["OOS"][1]
            dec = {}
            for tf, g in DO.groupby("tf"):
                f = S.BASE.replace("C(dbin) * C(tf)", "C(dbin)") + " + sF + sP + sO"
                m = smf.logit(f, g.reset_index(drop=True)).fit(disp=0, maxiter=200)
                gg = g.reset_index(drop=True)
                dec[f"tf_{tf}"] = dict(n=len(g), n_sP=int(g.sP.sum()), days=int(g.day.nunique()),
                                       ac_day=coef_ci(m, clusters(gg)["ac_day"]),
                                       ac_week=coef_ci(m, clusters(gg)["ac_week"]))
            g = DO[DO.ac != "fx"].reset_index(drop=True)
            m = smf.logit(FORM, g).fit(disp=0, maxiter=200)
            dec["no_fx"] = dict(n=len(g), n_sP=int(g.sP.sum()), ac_day=coef_ci(m, clusters(g)["ac_day"]),
                                ac_week=coef_ci(m, clusters(g)["ac_week"]))
            gi = fits["IS"][1]
            dec["IS_rows_by_ac"] = gi.ac.value_counts().to_dict()
            dec["OOS_rows_by_ac"] = DO.ac.value_counts().to_dict()
            dec["IS_sP_by_ac"] = gi[gi.sP == 1].ac.value_counts().to_dict()
            dec["OOS_sP_by_ac"] = DO[DO.sP == 1].ac.value_counts().to_dict()
            res["decomposition_L3H12_OOS"] = dec
            log("decomp", json.dumps(dec, default=str)[:1500])
        res[name] = r
        json.dump(res, open(os.path.join(OUT, "r10_c2.json"), "w"), indent=1, default=str)
    log("done")


if __name__ == "__main__":
    main()
