"""R10 red-team check 5: smaller claims and leakage probes.
 (a) data-integrity guards: how many traded events are flattened at a bar whose flatten flag exists only because the
     NEXT bar is a guard bar (a one-bar look-ahead in the data-cleaning layer; affects setups and random entries alike);
 (b) matched-random coverage at k = 0 and k = 1;
 (c) TC_RETEST 1h with E16's own 2R-target variant and the k = 1 variant (target / confirmation sensitivity);
 (d) B.11 X1 (stop width of AB_POOR_RR kept vs skipped) and X2 (AB_TRACK on BTC_1h);
 (e) buy-and-hold figures and median stop widths quoted in the report.
Writes out/misc.json."""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
OUT16 = os.path.join(HERE, "..", "E16_setups", "out")
sys.path.insert(0, os.path.join(HERE, "..", "E16_setups"))
import e16data  # noqa: E402
import e16setups  # noqa: E402
from r10_lib import boot  # noqa: E402

V = "k0_S_24"
SET = e16setups.SETUPS
res = {}


def ev(ds, mode):
    return pd.read_pickle(os.path.join(OUT16, f"events_{ds}{'_TEST' if mode == 'test' else ''}.pkl"))


# (a) guard flattens
ga = {}
for fam, dss in e16data.FAMILIES.items():
    for ds in dss:
        if ds.startswith(("NQL", "BTC")):
            continue
        df, meta = e16data.load(ds)
        nxt_guard = np.r_[df.guard.values[1:], False]
        nxt_gap = np.r_[df.gap_h.values[1:], np.inf]
        guard_only = nxt_guard & (nxt_gap <= 4.0)        # flatten flag caused only by the next bar being a guard bar
        tot = hit = 0
        for mode in ("dev", "test"):
            e = ev(ds, mode)
            e = e[e.setup_name.isin(SET) & (e[f"st_{V}"] == 0)]
            x = e[f"x_{V}"].values.astype(int)
            m = guard_only[x] & (e[f"oc_{V}"].values == 0)
            tot += len(e); hit += int(m.sum())
        ga[ds] = dict(guard_bars=int(df.guard.sum()), trades=tot, flattened_at_guard=hit)
res["guard_flatten"] = ga
res["guard_flatten_total"] = [sum(v["flattened_at_guard"] for v in ga.values()), sum(v["trades"] for v in ga.values())]

# (b) random coverage
cov = {}
for fam, dss in e16data.FAMILIES.items():
    for ds in dss:
        for mode in ("dev", "test"):
            e = ev(ds, mode)
            e = e[e.setup_name.isin(SET + e16setups.BASELINES)]
            for v in ("k0_S_24", "k1_S_24"):
                t = e[e[f"st_{v}"] == 0]
                cov[f"{ds}|{mode}|{v}"] = [int((t[f"rcnt_{v}"] < 10).sum()), int((t[f"rcnt_{v}"] == 0).sum()), len(t)]
res["random_coverage"] = cov
k0 = [v for k, v in cov.items() if k.endswith("k0_S_24")]
k1 = [v for k, v in cov.items() if k.endswith("k1_S_24")]
res["random_coverage_summary"] = dict(k0_lt10=sum(a[0] for a in k0), k1_lt10_share_range=[
    round(min(a[0] / a[2] for a in k1 if a[2]), 3), round(max(a[0] / a[2] for a in k1 if a[2]), 3)],
    k1_zero=sum(a[1] for a in k1))

# (c) TC_RETEST 1h sensitivity to the target and to confirmation (E16's own columns)
for mode in ("dev", "test"):
    e = pd.concat([ev(ds, mode) for ds in e16data.FAMILIES["1h"]], ignore_index=True)
    e = e[e.setup_name == "TC_RETEST"]
    for v in ("k0_S_24", "k0_R2_24", "k0_S_12", "k1_S_24", "k0_R2_12"):
        t = e[(e[f"st_{v}"] == 0) & np.isfinite(e[f"rgR_{v}"])]
        day = pd.to_datetime(t.sday).values
        res[f"tc_retest_1h|{mode}|{v}"] = dict(all=boot((t[f"gR_{v}"] - t[f"rgR_{v}"]).values, day),
                                               btc=boot((t[f"gR_{v}"] - t[f"rgR_{v}"]).values[t.ds == "BTC_1h"],
                                                        day[t.ds == "BTC_1h"]),
                                               cme=boot((t[f"gR_{v}"] - t[f"rgR_{v}"]).values[t.ds != "BTC_1h"],
                                                        day[t.ds != "BTC_1h"]))
    t = e[e[f"st_{V}"] == 0]
    res[f"tc_retest_1h|{mode}|geometry"] = dict(S_atr=float(np.median(t.S / t.A)), D_atr=float(np.median(t.D / t.A)),
                                                fallback=float(t.fb.mean()),
                                                hit=float((t[f"oc_{V}"] == 1).mean()),
                                                rhit=float(np.nanmean(t[f"rhit_{V}"])))

# (d) X1 / X2
x1 = {}
for fam, dss in e16data.FAMILIES.items():
    for mode in ("dev", "test"):
        e = pd.concat([ev(ds, mode) for ds in dss], ignore_index=True)
        e = e[e.setup_name.isin(SET) & (e[f"st_{V}"] == 0)]
        k = ~e.ab_poor_rr.values.astype(bool)
        x1[f"{fam}|{mode}"] = dict(stop_kept=float(np.median((e.S / e.A)[k])), stop_skip=float(np.median((e.S / e.A)[~k])),
                                   costR_kept=float((e[f"gR_{V}"] - e[f"nR_{V}"])[k].mean()),
                                   costR_skip=float((e[f"gR_{V}"] - e[f"nR_{V}"])[~k].mean()))
res["X1"] = x1
for mode in ("dev", "test"):
    e = ev("BTC_1h", mode)
    e = e[e.setup_name.isin(SET) & (e[f"st_{V}"] == 0)]
    k = ~e.ab_track.values.astype(bool)
    x = e[f"nR_{V}"].values
    day = pd.to_datetime(e.sday).values
    # paired day-block bootstrap of mean(kept) - mean(all), written here independently
    u, inv = np.unique(day.astype("datetime64[D]"), return_inverse=True); nd = len(u)
    sa = np.bincount(inv, weights=x, minlength=nd); ca = np.bincount(inv, minlength=nd)
    sk = np.bincount(inv, weights=x * k, minlength=nd); ck = np.bincount(inv, weights=k.astype(float), minlength=nd)
    rng = np.random.default_rng(5)
    st = rng.integers(0, nd, size=(2000, -(-nd // 5)))
    idx = ((st[:, :, None] + np.arange(5)) % nd).reshape(2000, -1)[:, :nd]
    dd = sk[idx].sum(1) / ck[idx].sum(1) - sa[idx].sum(1) / ca[idx].sum(1)
    res[f"X2|BTC_1h|{mode}"] = dict(n=int(len(e)), delta=float(x[k].mean() - x.mean()),
                                    lo=float(np.percentile(dd, 2.5)), hi=float(np.percentile(dd, 97.5)))

# (e) buy-and-hold and stop widths
bh = {}
for ds in ("NQL_5m", "ES_5m", "CL_5m", "BTC_1h"):
    m = json.load(open(os.path.join(OUT16, f"meta_{ds}.json")))
    bh[ds] = m["buyhold_bp"]["2"]
res["buyhold_test_bp"] = bh
T = pd.read_csv(os.path.join(OUT16, "test_setups.csv"))
res["S_atr_test"] = T[T.setup.isin(["RV_SWEEP", "TC_RETEST", "LQ_POST_CONT", "LQ_POST_REV"])][["fam", "setup", "S_atr"]].round(2).to_dict("records")
json.dump(res, open(os.path.join(OUT, "misc.json"), "w"), indent=1, default=str)
for k, v in res.items():
    if k != "random_coverage":
        print(k, v)
