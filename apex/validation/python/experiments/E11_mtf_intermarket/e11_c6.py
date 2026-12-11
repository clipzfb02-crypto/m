"""E11 C6 (addendum, prereg_addendum_c6.md): SMT divergence at a liquidity sweep under a chronological split.

Extends study smt_inter Q1 (section 2.2; researcher B's re-analysis in smt_b_tools/out_B_extra.txt), which was a pooled,
unsplit null. Reuses researcher A's event files (study/smt_tools/E_*.pkl, built by smt_study.py). New here: the
per-timeframe 60/40 time split with a 1-day embargo, the SMT coefficient fitted on IS and OOS rows separately, the OOS
log-loss gain of the IS-fitted model, Holm over the two outcomes, the placebo under the same split, and data-quality
sensitivities.
"""
import json

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

import e11lib as E

ST = "/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/brief/study/smt_tools"
# R10 note (2026-12-04): in smt_study.build the 'd1' (dly) argument only affects the Q2 'blead' events. The Q1 smt/joint
# label of these files is `u <= s`, i.e. the sister is read THROUGH the decision bar s = sweep + g (same-bar read), not
# with Pine's one-bar delay. r10/r10_c6.py relabels with a true [1] read (sister through s - 1); the primary stays null.
FILES = {"L3H12_g1": f"{ST}/E_L3_H12_g1_d1_s0.pkl", "L5H30_g1": f"{ST}/E_L5_H30_g1_d1_s0.pkl",
         "L3H12_g0": f"{ST}/E_L3_H12_g0_d0_s0.pkl", "L3H12_g0_placebo": f"{ST}/E_L3_H12_g0_d0_s500.pkl"}
ADJ = " + exA + C(cls) + C(tf) + C(ac)"
RAW = " + C(tf) + C(ac)"
OUTC = {"C6a_race1": "r1", "C6b_nextLiq": "nl"}
GC_WIN_DAY = int(np.datetime64("2026-03-26", "D").astype(np.int64))


def prep(path, filt=None):
    P = pd.read_pickle(path)
    P = P[P.typ.isin(["smt", "joint"])].copy()
    P["smt"] = (P.typ == "smt").astype(int)
    P = P[np.isfinite(P.exA)]
    seg = np.full(len(P), "IS", dtype=object)
    for tf, g in P.groupby("tf"):
        d0, d1 = g.day.min(), g.day.max()
        cut = np.floor(d0 + 0.6 * (d1 - d0))
        seg[P.index.get_indexer(g.index)] = np.where(g.day < cut, "IS", np.where(g.day > cut + 1, "OOS", "EMB"))
    P["seg"] = seg
    if filt == "noYMRTY1h":
        P = P[~((P.tf == "1h") & P.pair.str.contains("YM|RTY"))]
    elif filt == "GCwin":
        P = P[~(P.pair.str.contains("GC") & (P.day >= GC_WIN_DAY))]
    elif filt == "noGC1h":
        # R10 fix: researcher A's smt_study (unlike B's b_sync) did NOT skip metals at 1h, so GC/SI 1h events are
        # built from the corrupt GC 1h vendor file (12.9% off-contract bars, 347 level shifts; excluded by the data lab
        # and everywhere else in E11). 1,126 of the 33,270 L3H12_g1 events.
        P = P[~((P.tf == "1h") & (P.ac == "metals"))]
    elif filt == "allDQ":
        # R10: every data-quality filter at once (no GC 1h, no YM/RTY 1h, no GC excluded window)
        P = P[~((P.tf == "1h") & (P.ac == "metals"))]
        P = P[~((P.tf == "1h") & P.pair.str.contains("YM|RTY"))]
        P = P[~(P.pair.str.contains("GC") & (P.day >= GC_WIN_DAY))]
    return P


def fit(form, D):
    g = pd.factorize(D.clu)[0]
    return smf.logit(form, D).fit(disp=0, cov_type="cluster", cov_kwds={"groups": g}, maxiter=200)


def coef(m, k="smt"):
    ci = m.conf_int()
    return dict(b=float(m.params[k]), lo=float(ci.loc[k, 0]), hi=float(ci.loc[k, 1]), p=float(m.pvalues[k]))


def wilson(k, n, z=1.96):
    if n == 0:
        return [np.nan, np.nan]
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    r = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [(c - r) / d, (c + r) / d]


def oos_ll(D, y, ctrl):
    I = D[D.seg == "IS"]; O = D[D.seg == "OOS"]
    for col in ("cls", "tf", "ac"):
        O = O[O[col].isin(set(I[col].unique()))]
    m1 = fit(f"{y} ~ smt{ctrl}", I)
    m0 = fit(f"{y} ~ 1{ctrl}", I)
    p1 = np.clip(m1.predict(O), 1e-9, 1 - 1e-9); p0 = np.clip(m0.predict(O), 1e-9, 1 - 1e-9)
    yy = O[y].to_numpy()
    d = -(yy * np.log(p1) + (1 - yy) * np.log(1 - p1)) + (yy * np.log(p0) + (1 - yy) * np.log(1 - p0))
    cl, inv = np.unique(O.clu.to_numpy(), return_inverse=True)
    S = np.bincount(inv, weights=d); N = np.bincount(inv).astype(float)
    rng = np.random.default_rng(11)
    bs = np.array([(w @ S) / (w @ N) for w in
                   (np.bincount(rng.integers(0, len(cl), len(cl)), minlength=len(cl)) for _ in range(2000))])
    return dict(dLL=float(d.mean()), lo=float(np.percentile(bs, 2.5)), hi=float(np.percentile(bs, 97.5)),
                p_less=float((bs >= 0).mean()), n_oos=int(len(O)))


def run(name, path, filt=None, ctrl=ADJ, with_ll=True):
    P = prep(path, filt)
    r = dict(name=name, filt=filt, ctrl=ctrl.strip(), n_events=int(len(P)),
             split={tf: [int(g.day.min()), int(g.day.max()), int(g[g.seg == "IS"].day.max()),
                         int(g[g.seg == "OOS"].day.min()) if (g.seg == "OOS").any() else None]
                    for tf, g in P.groupby("tf")})
    for key, y in OUTC.items():
        D = P.dropna(subset=[y]).copy()
        D[y] = D[y].astype(int)
        rr = {}
        for seg in ("IS", "OOS"):
            S = D[D.seg == seg]
            m = fit(f"{y} ~ smt{ctrl}", S)
            rr[seg] = coef(m)
            rr[seg]["n"] = int(len(S)); rr[seg]["n_smt"] = int(S.smt.sum())
            for t in ("smt", "joint"):
                x = S[S.typ == t][y]
                rr[seg][f"rate_{t}"] = [float(x.mean()), *wilson(int(x.sum()), int(len(x)))] if len(x) else None
            rr[seg]["by_ac"] = {ac: dict(n=int(len(g)), smt=float(g[g.smt == 1][y].mean()),
                                         joint=float(g[g.smt == 0][y].mean()))
                                for ac, g in S.groupby("ac")}
            print(name, key, seg, rr[seg]["n"], {k: round(v, 4) for k, v in coef(m).items()}, flush=True)
        if with_ll:
            rr["oos_ll"] = oos_ll(D, y, ctrl)
        r[key] = rr
    return r


def holm(ps):
    o = np.argsort(ps); m = len(ps); adj = np.empty(m); run_max = 0.0
    for rank, i in enumerate(o):
        run_max = max(run_max, min(1.0, (m - rank) * ps[i]))
        adj[i] = run_max
    return adj.tolist()


if __name__ == "__main__":
    out = []
    out.append(run("L3H12_g1", FILES["L3H12_g1"]))                        # primary
    out.append(run("L5H30_g1", FILES["L5H30_g1"]))
    out.append(run("L3H12_g0", FILES["L3H12_g0"]))
    out.append(run("L3H12_g0_placebo", FILES["L3H12_g0_placebo"]))
    out.append(run("L3H12_g1_noYMRTY1h", FILES["L3H12_g1"], "noYMRTY1h", with_ll=False))
    out.append(run("L3H12_g1_GCwin", FILES["L3H12_g1"], "GCwin", with_ll=False))
    out.append(run("L3H12_g1_unadjusted", FILES["L3H12_g1"], None, RAW))
    out.append(run("L3H12_g1_noGC1h", FILES["L3H12_g1"], "noGC1h"))              # R10 fix (corrupt GC 1h vendor)
    out.append(run("L3H12_g1_allDQ", FILES["L3H12_g1"], "allDQ"))                # R10: all data-quality filters
    prim = out[0]
    ps = [prim[k]["OOS"]["p"] for k in OUTC]
    hp = holm(ps)
    verdict = {}
    for (k, _), h in zip(OUTC.items(), hp):
        o, i = prim[k]["OOS"], prim[k]["IS"]
        verdict[k] = dict(beta_OOS=o["b"], ci=[o["lo"], o["hi"]], p=o["p"], p_holm=h, beta_IS=i["b"],
                          PASS=bool(o["b"] > 0 and o["lo"] > 0 and h < 0.05 and i["b"] > 0))
    res = dict(runs=out, primary_verdict=verdict)
    json.dump(res, open(f"{E.OUT}/c6.json", "w"), indent=1, default=str)
    print(json.dumps(verdict, indent=1))
    print("done")
