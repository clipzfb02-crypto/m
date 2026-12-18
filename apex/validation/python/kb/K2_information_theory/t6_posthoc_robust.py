"""T6 (POST-HOC, NOT in the original pre-registration; written after T2/T5/T5b and before running this file;
this docstring is hashed into out/t6_prereg.sha256 before the first run).

Hypothesis (from T5b: the SampEn gain for forward realised volatility at H=20 disappears once a time-order-free
shape statistic is added): SampEn helps because, at a fixed RMS volatility, it measures how much of that RMS
comes from a few large returns. A jump-robust scale estimator should then carry the same information, and it
is O(1)/O(W log W) in Pine instead of O(W^2).

Causal features (bars <= t only; r = log return):
  lmad20, lmad120   = ln(median |r| over the last 20 / 120 bars + f),  f = 1e-3 x median non-zero |r|
                      (Pine: ta.median(math.abs(r), w))
  lbpv20, lbpv120   = 0.5 ln((pi/2) mean(|r_t||r_{t-1}|) over w + f^2)   (bipower variation; Barndorff-Nielsen &
                      Shephard 2004 [not opened here; standard definition]; Pine: math.sum)
  shape120          = lmad120 - lrv120 (reported as a correlate only; Gaussian value ln 0.6745 = -0.394)
Same data, split, OLS (M2) / logistic (M1), block bootstrap and seeds-by-label as T2/T5.

Comparisons, targets M2 and M1, H in {5, 20}:
  A  B1+sampen vs B1                         (replicates T2 single_sampen)
  B  B1+mad vs B1                            (mad = lmad20, lmad120)
  C  B1+mad+sampen vs B1+mad
  D  B1+bpv vs B1                            (bpv = lbpv20, lbpv120)
  E  B1+bpv+sampen vs B1+bpv
  F  B1+mad vs B1+sampen                     (non-nested; negative = robust scale beats SampEn)

Decision rule fixed before running (M2, each H separately):
  "robust scale subsumes SampEn" if C has median rel > -0.25% OR fewer than 3 families with CI upper < 0,
  AND B has median rel <= A's median rel + 0.25 percentage points.
  "SampEn carries something beyond robust scale" if C meets T2 criteria (a)-(c): >=3 families significantly
  better, <=1 significantly worse, median rel <= -0.25%.
Writes out/t6_posthoc.csv and out/t6_posthoc.txt.
"""
import json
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
MAD = ["lmad20", "lmad120"]
BPV = ["lbpv20", "lbpv120"]
rows, txt = [], []


def P(s):
    print(s, flush=True); txt.append(s)


def loss(target, y, p):
    if target == "M2":
        return (y - p) ** 2
    p = np.clip(p, 1e-12, 1 - 1e-12)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def fitpred(target, cols, f, tr, te, y):
    X = f[cols].values; mu = X[tr].mean(0); sd = X[tr].std(0); sd[sd == 0] = 1; X = (X - mu) / sd
    if target == "M2":
        return LinearRegression().fit(X[tr], y[tr]).predict(X[te])
    return LogisticRegression(C=1e4, max_iter=3000).fit(X[tr], y[tr]).predict_proba(X[te])[:, 1]


for name in L.DATASETS:
    f = pd.read_pickle(f"{L.OUT}/feat_{name}.pkl")
    r = f.r.values; ar = np.abs(r)
    fl = np.nanmedian(ar[r != 0]) * 1e-3
    prod = ar * np.r_[np.nan, ar[:-1]]
    for w in (20, 120):
        f[f"lmad{w}"] = np.log(pd.Series(ar).rolling(w, min_periods=w).median().values + fl)
        f[f"lbpv{w}"] = 0.5 * np.log(np.pi / 2 * pd.Series(prod).rolling(w, min_periods=w).mean().values + fl ** 2)
    f["shape120"] = f.lmad120 - f.lrv120
    n = len(f); cut = int(0.6 * n); bps = QC[name]["bars_per_session"]
    for H in (5, 20):
        tr0 = np.zeros(n, bool); tr0[: cut - H] = True; te0 = np.zeros(n, bool); te0[cut: n - H] = True
        cols = B1 + MAD + BPV + ["shape120", "sampen", f"frv{H}", f"absR{H}"]
        ok = np.all(np.isfinite(f[cols].values), axis=1)
        tr, te = tr0 & ok, te0 & ok
        if H == 5:
            P(f"{name}: IS Spearman(sampen, shape120)={spearmanr(f.sampen[tr], f.shape120[tr])[0]:+.3f}"
              f"  (sampen, lmad120-lbpv120)={spearmanr(f.sampen[tr], (f.lmad120 - f.lbpv120)[tr])[0]:+.3f}"
              f"  mean shape120 {f.shape120[tr].mean():+.3f} (Gaussian -0.394)")
        for target in ("M2", "M1"):
            y = f[f"frv{H}"].values if target == "M2" else \
                (f[f"absR{H}"].values > np.median(f[f"absR{H}"].values[tr])).astype(float)
            pairs = [("A B1+sampen vs B1", B1, B1 + ["sampen"]),
                     ("B B1+mad vs B1", B1, B1 + MAD),
                     ("C B1+mad+sampen vs B1+mad", B1 + MAD, B1 + MAD + ["sampen"]),
                     ("D B1+bpv vs B1", B1, B1 + BPV),
                     ("E B1+bpv+sampen vs B1+bpv", B1 + BPV, B1 + BPV + ["sampen"]),
                     ("F B1+mad vs B1+sampen", B1 + ["sampen"], B1 + MAD)]
            cache = {}
            for lab, base, aug in pairs:
                for cs in (base, aug):
                    if tuple(cs) not in cache:
                        cache[tuple(cs)] = fitpred(target, cs, f, tr, te, y)
                yt = y[te]
                lb, la = loss(target, yt, cache[tuple(base)]), loss(target, yt, cache[tuple(aug)])
                dd = la - lb
                bm = L.block_boot_mean(dd, max(2 * H, bps), 2000, seed=zlib.crc32(f"{name}|{H}|{target}|{lab}".encode()))
                lo, hi = np.percentile(bm, [2.5, 97.5])
                rows.append(dict(dataset=name, family=L.FAMILY[name], H=H, target=target, comparison=lab,
                                 rel_pct=100 * dd.mean() / lb.mean(), mean_d=dd.mean(), ci_lo=lo, ci_hi=hi,
                                 n_test=int(te.sum())))
df = pd.DataFrame(rows); df.to_csv(f"{L.OUT}/t6_posthoc.csv", index=False)
P("")
for (tg, H, lab), g in df.groupby(["target", "H", "comparison"], sort=True):
    P(f"{tg} H={H:<2} {lab:<30} median rel {g.rel_pct.median():+.3f}%  sig better {(g.ci_hi < 0).sum():>2}/11"
      f" (families {g[g.ci_hi < 0].family.nunique()})  sig worse {(g.ci_lo > 0).sum()}  "
      + " ".join(f"{r.dataset}:{r.rel_pct:+.2f}" for _, r in g.iterrows()))
P("")
for H in (5, 20):
    g = df[(df.target == "M2") & (df.H == H)]
    A = g[g.comparison.str.startswith("A")]; B = g[g.comparison.str.startswith("B")]; C = g[g.comparison.str.startswith("C")]
    c_fam = C[C.ci_hi < 0].family.nunique(); c_worse = int((C.ci_lo > 0).sum()); c_med = C.rel_pct.median()
    subsumes = (c_med > -0.25 or c_fam < 3) and (B.rel_pct.median() <= A.rel_pct.median() + 0.25)
    beyond = c_fam >= 3 and c_worse <= 1 and c_med <= -0.25
    P(f"DECISION M2 H={H}: robust scale subsumes SampEn: {subsumes}; SampEn carries something beyond robust scale: {beyond}"
      f"  (C median {c_med:+.3f}%, families {c_fam}, worse {c_worse}; B median {B.rel_pct.median():+.3f}% vs A {A.rel_pct.median():+.3f}%)")
open(f"{L.OUT}/t6_posthoc.txt", "w").write("\n".join(txt) + "\n")
