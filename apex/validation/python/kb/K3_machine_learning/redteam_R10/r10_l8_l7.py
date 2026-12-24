"""R10 red team of K3 T1.
(1) L8 "no purge": the implemented test set starts at T0 + H (rows_for), so the H extra training rows of the leaky
    fit (t in [T0 - H, T0)) have labels that end at bar T0 + H - 1, before the first test bar. The leak channel is
    absent by construction. This script (a) reproduces the author's L8 numbers exactly (mask check) and (b) runs L8
    as PREREG.md registered it: test = every row with t >= T0, so the first H test rows overlap the leaky labels.
(2) L7 "test-set reuse": the registered statistic best_auc1 - best_auc2 mixes the selection effect with the change in
    difficulty between test1 and test2. Reported alongside: (best1 - median1) - (best2 - median2), from the JSONs.
No new tuning; models and features are the author's (t1_leakage.fit_pred, k3lib). Usage:
python -I r10_l8_l7.py NQL_1h ES_1h CL_1h  -> out/r10_l8_l7.json"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
K3 = os.path.dirname(HERE)
sys.path.insert(0, K3)
import k3lib as K  # noqa: E402
import t1_leakage as T1  # noqa: E402

H = K.H


def masks(name):
    d = K.load(name)
    f, aux = K.features(d)
    tg = K.targets(aux)
    n = len(d)
    T0 = int(np.floor(0.7 * n))
    h, l, c, o, A = aux["h"], aux["l"], aux["c"], aux["o"], aux["A"]
    # the same extra columns as t1_leakage.run(), so that `ok` is identical (HMM columns are finite everywhere)
    cmax = pd.Series(h).rolling(11, center=True).max().to_numpy()
    cmin = pd.Series(l).rolling(11, center=True).min().to_numpy()
    isH, isL = (h == cmax).astype(float), (l == cmin).astype(float)
    piv = np.where(isL > isH, 1.0, np.where(isH > isL, -1.0, 0.0))
    piv[np.isnan(cmax) | np.isnan(cmin)] = np.nan
    day = d["day"].to_numpy()
    g = pd.DataFrame({"day": day, "o": o, "h": h, "l": l, "c": c}).groupby("day")
    dO, dH, dL, dC = (g["o"].transform("first").to_numpy(), g["h"].transform("max").to_numpy(),
                      g["l"].transform("min").to_numpy(), g["c"].transform("last").to_numpy())
    daily = g.agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"))
    prev = daily.shift(1).reindex(day)
    ph, pl = prev["h"].to_numpy(), prev["l"].to_numpy()
    extra = np.column_stack([
        piv, pd.Series(piv).shift(5).to_numpy(),
        np.clip((c - dL) / np.where(dH > dL, dH - dL, np.nan), -1, 2), (dC - dO) / A,
        np.clip((c - pl) / np.where(ph > pl, ph - pl, np.nan), -1, 2), (prev["c"].to_numpy() - prev["o"].to_numpy()) / A,
        pd.Series(c).rank(pct=True).to_numpy(), pd.Series(c).rolling(500).rank(pct=True).to_numpy()])
    t = np.arange(n)
    ok = (t >= K.WARM) & np.isfinite(f[K.BASE].to_numpy()).all(1) & np.isfinite(extra).all(1)
    return d, f, tg, n, T0, t, ok, day


def run(name):
    d, f, tg, n, T0, t, ok, day = masks(name)
    y = tg["D"]
    m = ok & np.isfinite(y)
    tr_clean = m & (t + H < T0)
    tr_leak = m & (t < T0)
    te_impl = m & (t >= T0 + H)        # what t1_leakage.compare() used for L8
    te_reg = m & (t >= T0)             # what PREREG.md registered ("test = t >= T0")
    te_edge = m & (t >= T0) & (t < T0 + H)
    X = f[K.BASE].to_numpy()
    out = dict(T0=T0, n_extra_train_rows=int((tr_leak & ~tr_clean).sum()),
               last_leaky_label_bar=int(t[tr_leak].max() + H), first_impl_test_bar=int(t[te_impl].min()),
               n_test_impl=int(te_impl.sum()), n_test_reg=int(te_reg.sum()), n_edge=int(te_edge.sum()))
    bpd = n / (day.max() + 1)
    blocks = K.block_ids(day, bpd)
    for mk in ("GBM", "LR"):
        pc = np.full(n, np.nan)
        pl = np.full(n, np.nan)
        pc[te_reg] = T1.fit_pred(mk, X[tr_clean], y[tr_clean], X[te_reg])
        pl[te_reg] = T1.fit_pred(mk, X[tr_leak], y[tr_leak], X[te_reg])
        r = {}
        for tag, te in (("impl_t>=T0+H", te_impl), ("registered_t>=T0", te_reg), ("edge_only_T0..T0+H-1", te_edge)):
            r[tag] = dict(auc_clean=K.auc(y[te], pc[te]), auc_leak=K.auc(y[te], pl[te]),
                          infl=K.auc(y[te], pl[te]) - K.auc(y[te], pc[te]))
        dd, lo, hi, p = K.paired_boot(y[te_reg], pc[te_reg], pl[te_reg], blocks[te_reg])
        r["registered_t>=T0"].update(lo=lo, hi=hi, p=p)
        out[mk] = r
        print(name, mk, {k: round(v["infl"], 4) for k, v in r.items()}, flush=True)
    return out


def l7_adjusted(path):
    j = json.load(open(path))["traps"]["L7_reuse"]
    return dict(registered=j["infl"], best1=j["best_auc1"], best2=j["best_auc2"], med1=j["median_auc1"],
                med2=j["median_auc2"], drift_med2_minus_med1=j["median_auc2"] - j["median_auc1"],
                adjusted=(j["best_auc1"] - j["median_auc1"]) - (j["best_auc2"] - j["median_auc2"]))


if __name__ == "__main__":
    res = {"L8": {}, "L7": {}}
    for nm in sys.argv[1:]:
        res["L8"][nm] = run(nm)
    for nm in ("NQL_1h", "ES_1h", "CL_1h", "BTC_1h", "NQL_5m"):
        p = os.path.join(K3, "out", f"t1_{nm}.json")
        if os.path.exists(p):
            res["L7"][nm] = l7_adjusted(p)
    json.dump(res, open(os.path.join(HERE, "out", "r10_l8_l7.json"), "w"), indent=1, default=float)
    print(json.dumps(res["L7"], indent=1))
