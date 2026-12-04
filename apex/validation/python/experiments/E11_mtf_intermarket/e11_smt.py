"""E11 C2: chronological out-of-sample test of the smt_inter 'persistent sister-swept state' (study section 2.3).

Reuses researcher B's panels (study/smt_b_tools/panel_*.pkl, built by b_sync.py with Pine's 1-bar delay) and B's
own-path specification (b_fit3.py). New here: a pre-registered time split (per timeframe at 60% of its date range,
1-day embargo), the coefficient estimated on OOS rows alone, the OOS log-loss gain of the IS-fitted model, the placebo
under the same split, and a sensitivity without the 1h YM/RTY pairs (their vendor 1h file is now excluded).

R10 note (2026-12-04): these panels ARE smt_inter's discovery sample. B chose the state and its 2-31 age bucket on all
dates, and fitting B's model on the union of this script's IS + EMB + OOS rows reproduces the study's +0.078 exactly
(r10/r10b_verify.py C2). The OOS segment is 40% of that sample, so this split is a within-discovery check, not a test on
unseen data. Re-run unchanged on bars after 2026-04-15 for a confirmation."""
import json
import sys

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

import e11lib as E

SB = "/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/brief/study/smt_b_tools"
PANELS = {"L3H12": f"{SB}/panel_d1_s0.pkl", "L5H30": f"{SB}/panel_d1_s0_L5_H30.pkl",
          "L3H12_placebo": f"{SB}/panel_d1_s500.pkl", "L5H30_placebo": f"{SB}/panel_d1_s500_L5_H30.pkl"}
BASE = "hit ~ C(dbin) * C(tf) + C(ac) + ret3 + ret12 + vr + nmc"


def prep(path, drop_ymrty_1h=False):
    P = pd.read_pickle(path)
    P = P[(P.age <= 300) & (P.tf != "D")].copy()
    if drop_ymrty_1h:
        P = P[~((P.tf == "1h") & P.pair.str.contains("YM|RTY"))]
    P["hit"] = P.hit.astype(int)
    P["dbin"] = pd.cut(P.d, [0, .25, .5, .75, 1, 1.5, 2, 3, 4], labels=False)
    for c in ("ret3", "ret12", "resid", "bpos"):
        P[c] = P[c].clip(-6, 6)
    P["vr"] = P.vr.clip(0, 5)
    P = P.dropna(subset=["ret3", "ret12", "vr", "nm", "dbin"])
    P["nmc"] = P.nm.clip(-4, 0)
    P["sF"] = (P.sis & (P.sage <= 1)).astype(int)
    P["sP"] = (P.sis & (P.sage >= 2) & (P.sage <= 31)).astype(int)
    P["sO"] = (P.sis & (P.sage >= 32)).astype(int)
    seg = np.full(len(P), "IS", dtype=object)
    for tf, g in P.groupby("tf"):
        d0, d1 = g.day.min(), g.day.max()
        cut = d0 + 0.6 * (d1 - d0)
        idx = g.index
        s = np.where(g.day < np.floor(cut), "IS", np.where(g.day > np.floor(cut) + 1, "OOS", "EMB"))
        seg[P.index.get_indexer(idx)] = s
    P["seg"] = seg
    return P


def fit(form, D):
    g = pd.factorize(D.clu)[0]
    return smf.logit(form, D).fit(disp=0, cov_type="cluster", cov_kwds={"groups": g}, maxiter=200)


def coef(m, k):
    ci = m.conf_int()
    return dict(b=float(m.params[k]), lo=float(ci.loc[k, 0]), hi=float(ci.loc[k, 1]), p=float(m.pvalues[k]))


def oos_ll(P):
    I = P[P.seg == "IS"]; O = P[P.seg == "OOS"]
    # An IS-fitted model can only score OOS rows whose asset class it has seen. This is a no-op for every panel and
    # filter except the 'strict' data-quality filter (e11_c2_dq.py), which leaves no IS crypto / FX rows.
    n_oos_all = len(O)
    O = O[O.ac.isin(set(I.ac.unique()))]
    m1 = fit(BASE + " + sF + sP + sO", I)
    m0 = fit(BASE + " + sF + sO", I)
    p1 = np.clip(m1.predict(O), 1e-9, 1 - 1e-9); p0 = np.clip(m0.predict(O), 1e-9, 1 - 1e-9)
    y = O.hit.to_numpy()
    d = -(y * np.log(p1) + (1 - y) * np.log(1 - p1)) + (y * np.log(p0) + (1 - y) * np.log(1 - p0))
    # cluster (symbol-day) bootstrap
    cl, inv = np.unique(O.clu.to_numpy(), return_inverse=True)
    S = np.bincount(inv, weights=d); N = np.bincount(inv).astype(float)
    rng = np.random.default_rng(11)
    bs = []
    for _ in range(2000):
        w = np.bincount(rng.integers(0, len(cl), len(cl)), minlength=len(cl))
        bs.append((w @ S) / (w @ N))
    bs = np.array(bs)
    # persistent-state lift on OOS rows with sP = 1 under the IS-fitted model without sP
    sub = O[O.sP == 1]
    lift = float(sub.hit.mean() / m0.predict(sub).mean()) if len(sub) else np.nan
    return dict(dLL=float(d.mean()), lo=float(np.percentile(bs, 2.5)), hi=float(np.percentile(bs, 97.5)),
                p_less=float((bs >= 0).mean()), n_oos=len(O), n_oos_unscorable=n_oos_all - len(O),
                n_sP_oos=len(sub), lift_sP_oos=lift,
                sP_is=coef(m1, "sP"))


def run(name, path, drop=False, filt=None):
    P = prep(path, drop)
    if filt is not None:          # data-quality sensitivity (e11_c2_dq.py); applied after the split is fixed
        P = P[filt(P)].copy()
    r = dict(name=name, drop_ymrty_1h=drop, n=len(P),
             n_by_seg=P.seg.value_counts().to_dict(),
             split_days={tf: [int(g.day.min()), int(g.day.max())] for tf, g in P.groupby("tf")})
    for seg in ("IS", "OOS"):
        D = P[P.seg == seg]
        m = fit(BASE + " + sF + sP + sO", D)
        r[seg] = {k: coef(m, k) for k in ("sF", "sP", "sO")}
        r[seg]["n"] = len(D)
        r[seg]["n_sP"] = int(D.sP.sum())
        # per asset class persistent lift (descriptive)
        m0 = fit(BASE, D[D.sis == 0])
        r[seg]["lift_by_ac"] = {}
        for ac, g in D[D.sP == 1].groupby("ac"):
            r[seg]["lift_by_ac"][ac] = dict(n=len(g), lift=float(g.hit.mean() / m0.predict(g).mean()))
        sub = D[D.sP == 1]
        r[seg]["lift_sP"] = float(sub.hit.mean() / m0.predict(sub).mean())
        print(name, seg, r[seg]["sP"], flush=True)
    r["oos_ll"] = oos_ll(P)
    return r


if __name__ == "__main__":
    out = []
    for name in ("L3H12", "L3H12_placebo", "L5H30", "L5H30_placebo"):
        out.append(run(name, PANELS[name]))
    out.append(run("L3H12_noYMRTY1h", PANELS["L3H12"], True))
    out.append(run("L5H30_noYMRTY1h", PANELS["L5H30"], True))
    json.dump(out, open(f"{E.OUT}/smt.json", "w"), indent=1, default=str)
    print("done")
