"""R10 (3): independent recomputation of the E16 headline numbers from the event pickles, with R10's own code and a
different resampler (day-level stationary bootstrap, B = 2,000, seed 1) plus a parametric day-clustered z-test.
Point estimates must match out/<split>_setups.csv exactly; CI classifications are compared and differences listed."""
import json

import numpy as np
import pandas as pd
from scipy import stats

from r10_common import BAS, FAMS, OUT, R10OUT, SET, V0 as V, sboot

COLS = ["setup_name", "ds", "dir", "t", "sday", "split", "S", "A", "D", "cost_px"] + \
       [f"{p}_{V}" for p in ("st", "gR", "nR", "sR", "rnR", "rgR", "rhit", "oc", "bars", "mfef", "maef")]


def load(mode):
    P = []
    for fam, dss in FAMS.items():
        for ds in dss:
            e = pd.read_pickle(f"{OUT}/events_{ds}{'_TEST' if mode == 'test' else ''}.pkl")[COLS].copy()
            e["fam"] = fam
            P.append(e)
    E = pd.concat(P, ignore_index=True)
    E["date"] = pd.to_datetime(E.sday).values.astype("datetime64[D]")
    return E


def cluster_p(x, dates):
    """One-sided p of mean <= 0 with a day-clustered (sandwich) standard error."""
    x = np.asarray(x, float)
    ok = np.isfinite(x)
    x, d = x[ok], np.asarray(dates)[ok]
    _, inv = np.unique(d, return_inverse=True)
    g = np.bincount(inv, x - x.mean())
    se = np.sqrt((g ** 2).sum()) / len(x)
    return float(1 - stats.norm.cdf(x.mean() / se)) if se > 0 else np.nan


def bh_count(p, q=0.10):
    p = np.sort(np.asarray(p)[np.isfinite(p)])
    ok = p <= q * np.arange(1, len(p) + 1) / len(p)
    return int(np.max(np.where(ok)[0]) + 1) if ok.any() else 0


res = {}
for mode in ("dev", "test"):
    E = load(mode)
    tr = E[E[f"st_{V}"] == 0]
    rows = []
    for fam in FAMS:
        for s in SET + BAS:
            g = tr[(tr.fam == fam) & (tr.setup_name == s)]
            if len(g) == 0:
                continue
            ok = np.isfinite(g[f"rnR_{V}"].values)
            r = dict(fam=fam, setup=s, n=len(g), gR=g[f"gR_{V}"].mean(), sR=g[f"sR_{V}"].mean(),
                     mfe=np.median(g[f"mfef_{V}"]), mae=np.median(g[f"maef_{V}"]),
                     costR=float(np.mean(g.cost_px.values / g.S.values)))
            for k, x in (("nR", g[f"nR_{V}"].values), ("edge", (g[f"nR_{V}"] - g[f"rnR_{V}"]).values),
                         ("gedge", (g[f"gR_{V}"] - g[f"rgR_{V}"]).values),
                         ("hitdiff", (g[f"oc_{V}"].values == 1).astype(float) - g[f"rhit_{V}"].values)):
                xx, dd = (x, g.date.values) if k == "nR" else (x[ok], g.date.values[ok])
                _, r[k], r[f"{k}_lo"], r[f"{k}_hi"], r[f"{k}_p"] = sboot(xx, dd)
            r["edge_pc"] = cluster_p((g[f"nR_{V}"] - g[f"rnR_{V}"]).values[ok], g.date.values[ok])
            rows.append(r)
    R = pd.DataFrame(rows)
    R.to_csv(f"{R10OUT}/r10_{mode}_cells.csv", index=False)
    P = R[R.setup.isin(SET)]
    T = pd.read_csv(f"{OUT}/{mode}_setups.csv")
    M = R.merge(T, on=["fam", "setup"], suffixes=("_r10", "_e16"))
    maxdiff = {k: float(np.nanmax(np.abs(M[f"{k}_r10"] - M[f"{k}_e16"]))) for k in ("n", "gR", "nR", "sR", "edge", "gedge",
                                                                                     "hitdiff", "mfe", "mae")}
    flips = {}
    for k in ("nR", "edge", "gedge", "hitdiff"):
        a = (M[f"{k}_lo_r10"] > 0).astype(int) - (M[f"{k}_hi_r10"] < 0).astype(int)
        b = (M[f"{k}_lo_e16"] > 0).astype(int) - (M[f"{k}_hi_e16"] < 0).astype(int)
        flips[k] = M[a != b][["fam", "setup", f"{k}_r10", f"{k}_lo_r10", f"{k}_hi_r10", f"{k}_lo_e16",
                              f"{k}_hi_e16"]].round(3).values.tolist()
    o = dict(setup_trades=int(tr.setup_name.isin(SET).sum()), base_trades=int(tr.setup_name.isin(BAS).sum()),
             cells=len(P), mean_gR=P.gR.mean(), mean_nR=P.nR.mean(), mean_edge=P.edge.mean(),
             nR_ci_below0=int((P.nR_hi < 0).sum()), nR_ci_above0=int((P.nR_lo > 0).sum()),
             nR_pos=int((P.nR > 0).sum()), gR_pos=int((P.gR > 0).sum()),
             edge_p_lt_005=int((P.edge_p < 0.05).sum()), edge_ci_below0=int((P.edge_hi < 0).sum()),
             gedge_ci_above0=int((P.gedge_lo > 0).sum()), gedge_ci_below0=int((P.gedge_hi < 0).sum()),
             BH_pass_bootstrap_p=bh_count(P.edge_p.values), BH_pass_cluster_p=bh_count(P.edge_pc.values),
             min_edge_p_bootstrap=P.edge_p.min(), min_edge_p_cluster=P.edge_pc.min(),
             stress_pos=int((P.sR > 0).sum()), hitdiff_within_003=int((P.hitdiff.abs() <= 0.03).sum()),
             costR_min=P.costR.min(), costR_max=P.costR.max(),
             mfe_mae_both_in_1p5_2p5=int((P.mfe.between(1.5, 2.5) & P.mae.between(1.5, 2.5)).sum()),
             mfe_minus_mae_min=float((P.mfe - P.mae).min()), mfe_minus_mae_max=float((P.mfe - P.mae).max()),
             share_exit_le6=float((tr[tr.setup_name.isin(SET)][f"bars_{V}"] <= 6).mean()),
             baseline_edge_ci_excl0=R[R.setup.isin(BAS) & ((R.edge_lo > 0) | (R.edge_hi < 0))][["fam", "setup"]].values.tolist(),
             point_estimate_max_abs_diff_vs_e16=maxdiff, ci_class_differences_vs_e16=flips)
    r = P[(P.fam == "1h") & (P.setup == "TC_RETEST")].iloc[0]
    o["TC_RETEST_1h"] = {k: round(float(r[k]), 4) for k in ("n", "nR", "gedge", "gedge_lo", "gedge_hi", "edge", "edge_lo", "edge_hi")}
    for fam in FAMS:
        tf = tr[(tr.fam == fam) & tr.setup_name.isin(SET)]
        o[f"top_share_{fam}"] = tf.ds.value_counts(normalize=True).round(3).head(2).to_dict()
    res[mode] = o
    print(mode, json.dumps(o, default=float), flush=True)
json.dump(res, open(f"{R10OUT}/r10_headline.json", "w"), indent=1, default=float)
