"""T5b (POST-HOC, NOT pre-registered): does the sample-entropy increment for forward realised volatility come
from temporal regularity, or only from the SHAPE of the window's return distribution?

  ment    = -ln C1, C1 = share of pairs (i<j) in the 120-bar window with |r_i - r_j| <= 0.2 SD(window).
            For iid data SampEn = -ln C1 exactly in expectation (A/B estimates P(|X-Y|<=r)); ment ignores time order.
  kurt120 = sample excess kurtosis of r over 120 bars;  zshare = share of zero returns over 120 bars.
Comparisons (OLS on M2, same split/bootstrap as T2): B1+X vs B1 and B1+X+sampen vs B1+X.
Writes out/t5b_posthoc.csv / .txt."""
import json
import math
import warnings
import zlib

import numpy as np
import pandas as pd
from numba import njit, prange
from scipy.stats import spearmanr
from sklearn.linear_model import LinearRegression

import itlib as L

warnings.filterwarnings("ignore")
QC = json.load(open(f"{L.OUT}/data_qc.json"))
B1 = ["lrv5", "lrv20", "lrv120", "er20", "er120"]


@njit(parallel=True, cache=True)
def rolling_ment(r, W, rfrac):
    n = len(r); out = np.full(n, np.nan)
    for t in prange(W, n):
        x = r[t - W + 1: t + 1]
        sd = np.std(x) * math.sqrt(W / (W - 1.0)); tol = rfrac * sd; c = 0
        for i in range(W):
            for j in range(i + 1, W):
                if abs(x[i] - x[j]) <= tol:
                    c += 1
        if c > 0:
            out[t] = -math.log(c / (W * (W - 1) / 2.0))
    return out


rows, txt = [], []
for name in L.DATASETS:
    f = pd.read_pickle(f"{L.OUT}/feat_{name}.pkl")
    r = f.r.values
    f["ment"] = rolling_ment(r, 120, 0.2)
    f["kurt120"] = pd.Series(r).rolling(120).kurt().values
    f["zshare"] = pd.Series((r == 0).astype(float)).rolling(120).mean().values
    n = len(f); cut = int(0.6 * n); bps = QC[name]["bars_per_session"]
    for H in (5, 20):
        cols = B1 + ["sampen", "ment", "kurt120", "zshare", f"frv{H}"]
        ok = np.all(np.isfinite(f[cols].values), axis=1)
        tr = ok.copy(); tr[cut - H:] = False; te = ok.copy(); te[:cut] = False; te[n - H:] = False
        if H == 5:
            s = f"{name}: IS Spearman(sampen, ment)={spearmanr(f.sampen[tr], f.ment[tr])[0]:+.3f}" \
                f" (sampen, kurt120)={spearmanr(f.sampen[tr], f.kurt120[tr])[0]:+.3f}" \
                f" (sampen, zshare)={spearmanr(f.sampen[tr], f.zshare[tr])[0]:+.3f}" \
                f" | mean sampen {f.sampen[tr].mean():.3f} vs mean ment {f.ment[tr].mean():.3f}"
            print(s, flush=True); txt.append(s)
        y = f[f"frv{H}"].values
        for X in ("ment", "kurt120", "zshare"):
            for lab, base, add in ((f"B1+{X} vs B1", B1, [X]), (f"B1+{X}+sampen vs B1+{X}", B1 + [X], ["sampen"])):
                preds = []
                for cs in (base, base + add):
                    M = f[cs].values; mu = M[tr].mean(0); sd = M[tr].std(0); sd[sd == 0] = 1; M = (M - mu) / sd
                    preds.append(LinearRegression().fit(M[tr], y[tr]).predict(M[te]))
                lb, la = (y[te] - preds[0]) ** 2, (y[te] - preds[1]) ** 2; dd = la - lb
                bm = L.block_boot_mean(dd, max(2 * H, bps), 2000, seed=zlib.crc32(f"{name}|{H}|{lab}".encode()))
                lo, hi = np.percentile(bm, [2.5, 97.5])
                rows.append(dict(dataset=name, family=L.FAMILY[name], H=H, comparison=lab,
                                 rel_pct=100 * dd.mean() / lb.mean(), ci_lo=lo, ci_hi=hi))
df = pd.DataFrame(rows); df.to_csv(f"{L.OUT}/t5b_posthoc.csv", index=False)
txt.append("")
for (H, lab), g in df.groupby(["H", "comparison"], sort=False):
    s = (f"M2 H={H:<2} {lab:<30} median rel {g.rel_pct.median():+.3f}%  sig better {(g.ci_hi < 0).sum():>2}/11"
         f" (families {g[g.ci_hi < 0].family.nunique()})  sig worse {(g.ci_lo > 0).sum()}")
    print(s); txt.append(s)
open(f"{L.OUT}/t5b_posthoc.txt", "w").write("\n".join(txt) + "\n")
