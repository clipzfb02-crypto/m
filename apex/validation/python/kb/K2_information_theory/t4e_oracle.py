"""T4e (post-hoc, descriptive, written 2026-11-30 after T3): the information ceiling for |R_H|.

|R_H| = RV_H * |R_H|/RV_H, where RV_H = sqrt(sum of the next H squared returns) (frv = ln RV_H, the M2 target).
Even an oracle that knew RV_H in advance cannot predict the self-normalised factor |sum r| / sqrt(sum r^2), whose log has
variance pi^2/8 = 1.234 for iid Gaussian returns. So MI(any scale feature; |R_H|) <= roughly MI(frv; |R_H|).
On the exact T3 rows (OOS, thinned every H), this reports per dataset: Spearman and copula-KSG MI of the oracle frv with
|R_H|; the same for the best T3 volatility feature (lpark20) with |R_H| and with frv; and var(ln(|R_H|/RV_H)).
No nulls (descriptive). Writes out/t4e_oracle.txt."""
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

import itlib as L
import t3_mi as T

rng = np.random.default_rng(7)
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
        a = np.abs(g[f"R{H}"].values); frv = g[f"frv{H}"].values; x = g.lpark20.values
        ok = (a > 0) & np.isfinite(frv)
        mi = lambda u, v: L.mi_ksg(L.copula(u, rng), L.copula(v, rng), 5)
        rows.append(dict(dataset=name, H=H, n=len(a),
                         rho_oracle=spearmanr(frv, a)[0], mi_oracle=mi(frv, a),
                         rho_feat=spearmanr(x, a)[0], mi_feat=mi(x, a),
                         rho_feat_frv=spearmanr(x, frv)[0], mi_feat_frv=mi(x, frv),
                         var_lnz=np.var(np.log(a[ok]) - frv[ok])))
r = pd.DataFrame(rows)
out = [r.round(4).to_string(index=False), ""]
for H, g in r.groupby("H"):
    out.append(f"H={H} medians: Spearman(oracle frv, |R|) {g.rho_oracle.median():+.3f}; MI(oracle, |R|) {g.mi_oracle.median():.4f} nats;"
               f" Spearman(lpark20, |R|) {g.rho_feat.median():+.3f}; MI(lpark20, |R|) {g.mi_feat.median():.4f};"
               f" Spearman(lpark20, frv) {g.rho_feat_frv.median():+.3f}; MI(lpark20, frv) {g.mi_feat_frv.median():.4f};"
               f" var ln(|R|/RV) {g.var_lnz.median():.3f} (pi^2/8 = {np.pi ** 2 / 8:.3f})")
open(f"{L.OUT}/t4e_oracle.txt", "w").write("\n".join(out) + "\n")
print("\n".join(out))
