"""T4d (post-hoc, written 2026-11-30 after T3 had been seen): rank-correlation test on EXACTLY the T3 rows, with a
circular-shift null, to compare detection rates of the KSG-MI test and a Spearman test on the same data.

Rows: as t3_mi.py (OOS segment, thinned every H, rows with all features finite; D1 drops R_H = 0).
Statistic: |Spearman(x, y)|. Null: ALL admissible circular shifts s in [0.1 n, 0.9 n) of the outcome's ranks
(computed at once with an FFT circular cross-correlation), so p = (1 + #{s: |c_s| >= |c_0|}) / (1 + #shifts).
Row identity check: Spearman recomputed here must equal T3's stored value (|diff| reported).
Usage: python t4d_rank_shiftnull.py  -> out/t4d_rank_shiftnull.csv and .txt"""
import time

import numpy as np
import pandas as pd
from scipy.stats import rankdata

import itlib as L
import t3_mi as T


def circ_corr_all(a, b):
    a = (a - a.mean()) / a.std(); b = (b - b.mean()) / b.std()
    # c[s] = mean_i a_i * b_{i-s}  == corr(a, roll(b, s))
    return np.real(np.fft.ifft(np.fft.fft(a) * np.conj(np.fft.fft(b)))) / len(a)


def test(x, y):
    rx, ry = rankdata(x), rankdata(y)
    c = circ_corr_all(rx, ry)
    n = len(x); lo = max(1, int(0.1 * n)); hi = n - lo
    obs = c[0]; nl = np.abs(c[lo:hi])
    return obs, (1 + (nl >= abs(obs) - 1e-12).sum()) / (1 + len(nl))


rows = []
t0 = time.time()
t3 = pd.concat([pd.read_csv(f"{L.OUT}/t3_{d}.csv") for d in L.DATASETS])
for name in L.DATASETS:
    f = pd.read_pickle(f"{L.OUT}/feat_{name}.pkl")
    d, _ = L.load(name); d = d.iloc[600:].reset_index(drop=True)
    n = len(f); cut = int(0.6 * n)
    for H in (20, 5):
        trm = np.zeros(n, bool); trm[: cut - H] = True
        f["tod"] = L.tod_feature(d, f, trm, T.TODMIN[T.tf_of(name)])
        g = f.iloc[np.arange(cut, n - H, H)]
        g = g[np.all(np.isfinite(g[T.FEATS + [f"R{H}"]].values), axis=1)]
        R = g[f"R{H}"].values; nz = R != 0
        for feat in T.FEATS:
            x = g[feat].values
            for oc, xx, yy in (("absR", x, np.abs(R)), ("R", x, R), ("D1", x[nz], (R[nz] > 0).astype(float))):
                rho, p = test(xx, yy)
                rows.append(dict(dataset=name, family=L.FAMILY[name], H=H, feature=feat, outcome=oc, n=len(yy),
                                 spearman=rho, p_rank_shift=p))
    print(name, "done", round(time.time() - t0), "s", flush=True)

r = pd.DataFrame(rows)
m = r.merge(t3[t3.segment == "OOS"][["dataset", "H", "feature", "outcome", "spearman", "p", "excess"]],
            on=["dataset", "H", "feature", "outcome"], suffixes=("", "_t3"))
r.to_csv(f"{L.OUT}/t4d_rank_shiftnull.csv", index=False)
out = [f"rows {len(m)}; datasets {m.dataset.nunique()}",
       f"row identity: max |Spearman here - T3| absR/R {np.abs(m[m.outcome != 'D1'].spearman - m[m.outcome != 'D1'].spearman_t3).max():.2e};"
       f" D1 {np.abs(m[m.outcome == 'D1'].spearman - m[m.outcome == 'D1'].spearman_t3).max():.2e} (T3 used copula-jittered x for D1)"]
for (oc, H), g in m.groupby(["outcome", "H"]):
    out.append(f"\n== {oc} H={H} ({g.dataset.nunique()} datasets): datasets with p<.01 -- rank-shift test vs KSG-MI shift test")
    a = g.groupby("feature").agg(rank01=("p_rank_shift", lambda s: int((s < .01).sum())),
                                 mi01=("p", lambda s: int((s < .01).sum())),
                                 rank05=("p_rank_shift", lambda s: int((s < .05).sum())),
                                 mi05=("p", lambda s: int((s < .05).sum())),
                                 medrho=("spearman", "median"), nd=("dataset", "nunique"))
    a = a.sort_values(["rank01", "mi01"], ascending=False)
    out.append("feature      rank p<.01  MI p<.01   rank p<.05  MI p<.05   median rho_S")
    for f_, q in a.iterrows():
        out.append(f"{f_:<12} {q.rank01:>2}/{q.nd:<2}       {q.mi01:>2}/{q.nd:<2}     {q.rank05:>2}/{q.nd:<2}       {q.mi05:>2}/{q.nd:<2}     {q.medrho:+.3f}")
    out.append(f"totals over features x datasets: rank p<.01 {int((g.p_rank_shift < .01).sum())}, MI p<.01 {int((g.p < .01).sum())},"
               f" both {int(((g.p_rank_shift < .01) & (g.p < .01)).sum())}, MI only {int(((g.p_rank_shift >= .01) & (g.p < .01)).sum())},"
               f" rank only {int(((g.p_rank_shift < .01) & (g.p >= .01)).sum())}; expected false positives per test 0.01 x {len(g)} = {0.01 * len(g):.1f}")
open(f"{L.OUT}/t4d_rank_shiftnull.txt", "w").write("\n".join(out) + "\n")
print("\n".join(out))
