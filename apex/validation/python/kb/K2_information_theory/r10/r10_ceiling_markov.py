"""R10 red-team: is the T4e 'information ceiling' really a ceiling?

MI(feature; |R_H|) <= MI(RV_H; |R_H|) follows from the data-processing inequality only if feature -> RV_H -> |R_H| is a
Markov chain, i.e. the feature carries no information about the self-normalised factor z = ln(|R_H| / RV_H) given RV_H.
A trend or mean-reversion feature could predict z (persistent signs make |sum r| large relative to RV). This script
tests, on exactly the T3/T4d rows (OOS, thinned every H, rows with all 28 features finite), the Spearman correlation of
every feature with z, with the same exact circular-shift null as T4d (all shifts in [0.1 n, 0.9 n)).
Pre-stated reading (written before the run): if detections at p < .01 are near the null rate (0.01 x 308 = 3.1 per H),
the Markov approximation behind T4e is adequate for these features; if trend features detect, the ceiling is only
approximate for them. Writes ../out/r10_ceiling_markov.txt."""
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import rankdata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import itlib as L  # noqa: E402
import t3_mi as T  # noqa: E402


def shift_rank_test(x, y):
    rx, ry = rankdata(x), rankdata(y)
    a = (rx - rx.mean()) / rx.std(); b = (ry - ry.mean()) / ry.std()
    c = np.real(np.fft.ifft(np.fft.fft(a) * np.conj(np.fft.fft(b)))) / len(a)
    n = len(x); lo = max(1, int(0.1 * n)); hi = n - lo
    nl = np.abs(c[lo:hi])
    return c[0], (1 + (nl >= abs(c[0]) - 1e-12).sum()) / (1 + len(nl))


rows = []
for name in L.DATASETS:
    f = pd.read_pickle(f"{L.OUT}/feat_{name}.pkl")
    d, _ = L.load(name); d = d.iloc[600:].reset_index(drop=True)
    n = len(f); cut = int(0.6 * n)
    for H in (20, 5):
        trm = np.zeros(n, bool); trm[: cut - H] = True
        f["tod"] = L.tod_feature(d, f, trm, T.TODMIN[T.tf_of(name)])
        g = f.iloc[np.arange(cut, n - H, H)]
        g = g[np.all(np.isfinite(g[T.FEATS + [f"R{H}"]].values), axis=1)]
        a = np.abs(g[f"R{H}"].values); frv = g[f"frv{H}"].values
        ok = (a > 0) & np.isfinite(frv)
        z = np.log(a[ok]) - frv[ok]
        for feat in T.FEATS:
            rho, p = shift_rank_test(g[feat].values[ok], z)
            rows.append(dict(dataset=name, H=H, feature=feat, n=int(ok.sum()), rho=rho, p=p))
    print(name, "done", flush=True)
r = pd.DataFrame(rows)
r.to_csv(f"{L.OUT}/r10_ceiling_markov.csv", index=False)
out = []
for H, g in r.groupby("H"):
    out.append(f"H={H}: rank-test detections p<.01 for Spearman(feature, ln(|R_H|/RV_H)): {int((g.p < .01).sum())} of {len(g)}"
               f" (null expectation {0.01 * len(g):.1f}); median |rho| {g.rho.abs().median():.3f}; max |rho| {g.rho.abs().max():.3f}")
    det = g[g.p < .01].sort_values("rho")
    out.append("   detections: " + ("; ".join(f"{q.dataset}/{q.feature} {q.rho:+.3f}" for _, q in det.iterrows()) or "none"))
    agg = g.groupby("feature").agg(det=("p", lambda s: int((s < .01).sum())), med=("rho", "median")).sort_values("det", ascending=False)
    out.append("   features with >= 2 detections: " + (", ".join(f"{k} ({v.det}, median rho {v.med:+.3f})" for k, v in agg[agg.det >= 2].iterrows()) or "none"))
txt = "\n".join(out)
print(txt)
open(f"{L.OUT}/r10_ceiling_markov.txt", "w").write(txt + "\n")
