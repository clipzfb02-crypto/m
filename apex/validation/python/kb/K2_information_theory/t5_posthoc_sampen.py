"""T5 (POST-HOC, NOT pre-registered; written after seeing T2): is the sample-entropy increment for forward
realised volatility new information, or a proxy for within-window heteroskedasticity / RV nonlinearity?

Same data, split, OLS/logistic and bootstrap as T2. Added causal features:
  volvol   = SD of ln(|r| + f) over the last 120 bars (f = 1% of the median non-zero |r|): dispersion of log-abs
             returns, a heteroskedasticity-within-window measure (constant pi/sqrt(8)=1.11 for iid Gaussian)
  quad     = lrv5^2, lrv20^2, lrv120^2, lrv5*lrv120, er20*lrv20 (nonlinear RV terms)
  sampen_z = sample entropy of returns standardised by RV20 of the previous bar (removes most of the
             heteroskedasticity inside the window)
Writes out/t5_posthoc.csv and out/t5_posthoc.txt.
"""
import json
import sys
import warnings
import zlib

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.linear_model import LinearRegression, LogisticRegression

import itlib as L

warnings.filterwarnings("ignore")
QC = json.load(open(f"{L.OUT}/data_qc.json"))
B1 = ["lrv5", "lrv20", "lrv120", "er20", "er120"]
QUAD = ["q_lrv5", "q_lrv20", "q_lrv120", "q_5x120", "q_erxlrv"]
B2X = ["tod", "lpark20", "lrvol"]
TODMIN = {"5m": 30, "15m": 30, "1h": 60, "4h": 240}
rows, txt = [], []


def P(s):
    print(s, flush=True); txt.append(s)


def tf_of(name):
    return name[4:] if name.startswith("NQ_L") else name.split("_")[1]


for name in L.DATASETS:
    f = pd.read_pickle(f"{L.OUT}/feat_{name}.pkl")
    d, _ = L.load(name); d = d.iloc[600:].reset_index(drop=True)
    r = f.r.values
    fl = np.nanmedian(np.abs(r[r != 0])) * 1e-2
    f["volvol"] = pd.Series(np.log(np.abs(r) + fl)).rolling(120, min_periods=120).std().values
    rv_prev = np.r_[np.nan, np.exp(f.lrv20.values[:-1])]
    f["sampen_z"] = L.rolling_sampen(r / rv_prev, 2, 120, 0.2)
    f["q_lrv5"], f["q_lrv20"], f["q_lrv120"] = f.lrv5 ** 2, f.lrv20 ** 2, f.lrv120 ** 2
    f["q_5x120"] = f.lrv5 * f.lrv120; f["q_erxlrv"] = f.er20 * f.lrv20
    n = len(f); cut = int(0.6 * n); bps = QC[name]["bars_per_session"]
    for H in (5, 20):
        tr0 = np.zeros(n, bool); tr0[: cut - H] = True; te0 = np.zeros(n, bool); te0[cut: n - H] = True
        f["tod"] = L.tod_feature(d, f, tr0, TODMIN[tf_of(name)])
        cols = B1 + QUAD + B2X + ["volvol", "sampen", "sampen_z", f"frv{H}", f"absR{H}"]
        ok = np.all(np.isfinite(f[cols].values), axis=1)
        tr, te = tr0 & ok, te0 & ok
        sp = {c: spearmanr(f.sampen.values[tr], f[c].values[tr])[0] for c in ("volvol", "lrv20", "lrv120", "er20")}
        if H == 5:
            P(f"{name}: IS Spearman(sampen, .) " + " ".join(f"{k}={v:+.3f}" for k, v in sp.items())
              + f" | Spearman(sampen, sampen_z)={spearmanr(f.sampen.values[tr], f.sampen_z.values[tr])[0]:+.3f}")
        for target in ("M2", "M1"):
            if target == "M2":
                y = f[f"frv{H}"].values
            else:
                y = (f[f"absR{H}"].values > np.median(f[f"absR{H}"].values[tr])).astype(float)
            pairs = [("B1+sampen vs B1", B1, ["sampen"]),
                     ("B1+volvol vs B1", B1, ["volvol"]),
                     ("B1+volvol+sampen vs B1+volvol", B1 + ["volvol"], ["sampen"]),
                     ("B1+quad+sampen vs B1+quad", B1 + QUAD, ["sampen"]),
                     ("B2+quad+volvol+sampen vs B2+quad+volvol", B1 + B2X + QUAD + ["volvol"], ["sampen"]),
                     ("B1+sampen_z vs B1", B1, ["sampen_z"])]
            for lab, base, add in pairs:
                preds = []
                for cs in (base, base + add):
                    X = f[cs].values; mu = X[tr].mean(0); sd = X[tr].std(0); sd[sd == 0] = 1; X = (X - mu) / sd
                    if target == "M2":
                        m = LinearRegression().fit(X[tr], y[tr]); preds.append(m.predict(X[te]))
                    else:
                        m = LogisticRegression(C=1e4, max_iter=3000).fit(X[tr], y[tr]); preds.append(m.predict_proba(X[te])[:, 1])
                yt = y[te]
                if target == "M2":
                    lb, la = (yt - preds[0]) ** 2, (yt - preds[1]) ** 2
                else:
                    pb, pa = np.clip(preds[0], 1e-12, 1 - 1e-12), np.clip(preds[1], 1e-12, 1 - 1e-12)
                    lb = -(yt * np.log(pb) + (1 - yt) * np.log(1 - pb)); la = -(yt * np.log(pa) + (1 - yt) * np.log(1 - pa))
                dd = la - lb
                bm = L.block_boot_mean(dd, max(2 * H, bps), 2000, seed=zlib.crc32(f"{name}|{H}|{target}|{lab}".encode()))
                lo, hi = np.percentile(bm, [2.5, 97.5])
                rows.append(dict(dataset=name, family=L.FAMILY[name], H=H, target=target, comparison=lab,
                                 rel_pct=100 * dd.mean() / lb.mean(), ci_lo=lo, ci_hi=hi, n_test=int(te.sum())))
df = pd.DataFrame(rows); df.to_csv(f"{L.OUT}/t5_posthoc.csv", index=False)
P("")
for (tg, H, lab), g in df.groupby(["target", "H", "comparison"], sort=False):
    P(f"{tg} H={H:<2} {lab:<42} median rel {g.rel_pct.median():+.3f}%  sig better {(g.ci_hi < 0).sum():>2}/11"
      f" (families {g[g.ci_hi < 0].family.nunique()})  sig worse {(g.ci_lo > 0).sum()}")
open(f"{L.OUT}/t5_posthoc.txt", "w").write("\n".join(txt) + "\n")
