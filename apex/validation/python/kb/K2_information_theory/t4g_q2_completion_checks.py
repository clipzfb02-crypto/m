"""T4g (descriptive, written 2026-11-30 after T3 was completed for all 11 datasets x 2 horizons).
Aggregation only; no new estimates beyond those stored in out/t3_*.csv and out/t4d_rank_shiftnull.csv.
1. Pre-registered Q2 'informative' rule: excess-MI p < 0.01 in >= 6 of 11 datasets, plus the per-feature IS/OOS
   stability that PREREG asks to be reported: the feature's MI rank among the 28 features, IS vs OOS, per dataset.
2. Sign pattern of Spearman(ser120, |R_H|) per dataset and horizon, and its MI / rank-test detections.
3. Where the rank-test detections for D1 and signed R_H at H = 5 sit (dataset x feature).
4. Plug-in binned MI bias on the real rows vs the first-order theory (K-1)^2 / (2n), per dataset x H.
Writes out/t4g_q2_completion.txt."""
import glob

import numpy as np
import pandas as pd

import itlib as L

t3 = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f"{L.OUT}/t3_*.csv")) if "all" not in f and "cmi" not in f])
rk = pd.read_csv(f"{L.OUT}/t4d_rank_shiftnull.csv")
oos = t3[t3.segment == "OOS"].merge(rk[["dataset", "H", "feature", "outcome", "p_rank_shift"]],
                                    on=["dataset", "H", "feature", "outcome"], how="left")
out = []
P = out.append
P(f"OOS rows {len(oos)}; datasets {oos.dataset.nunique()}; per (outcome,H): "
  + ", ".join(f"{k}:{v}" for k, v in oos.groupby(['outcome', 'H']).dataset.nunique().items()))

# 1 ------------------------------------------------------------------------------------------------
P("\n== 1. Pre-registered 'informative' rule (MI p<.01 in >= 6 of 11) and per-feature IS/OOS rank stability ==")
for oc in ("absR", "R", "D1"):
    for H in (20, 5):
        g = oos[(oos.outcome == oc) & (oos.H == H)]
        cnt = g.groupby("feature").p.apply(lambda s: int((s < .01).sum()))
        q = cnt[cnt >= 6].index.tolist()
        P(f"-- {oc} H={H}: qualifying features: {q or 'none'}")
        for feat in q:
            ri, ro = [], []
            for ds in sorted(g.dataset.unique()):
                gi = t3[(t3.segment == "IS") & (t3.H == H) & (t3.outcome == oc) & (t3.dataset == ds)].set_index("feature").mi
                go = g[g.dataset == ds].set_index("feature").mi
                ri.append(int(gi.rank(ascending=False)[feat])); ro.append(int(go.rank(ascending=False)[feat]))
            ri, ro = np.array(ri), np.array(ro)
            P(f"   {feat:<11} p<.01 in {cnt[feat]}/11; MI rank of 28, IS median {np.median(ri):.0f} [{ri.min()}, {ri.max()}],"
              f" OOS median {np.median(ro):.0f} [{ro.min()}, {ro.max()}]; datasets top-8 in both IS and OOS: {int(((ri <= 8) & (ro <= 8)).sum())}/11")
        # datasets driving the qualifying detections
        if q:
            P("   p<.01 datasets: " + "; ".join(f"{f_}: " + ",".join(g[(g.feature == f_) & (g.p < .01)].dataset) for f_ in q))

# 2 ------------------------------------------------------------------------------------------------
P("\n== 2. ser120 / ser20 / mom20 vs |R_H|: Spearman sign per dataset ==")
for feat in ("ser120", "ser20", "mom20"):
    for H in (20, 5):
        g = oos[(oos.feature == feat) & (oos.outcome == "absR") & (oos.H == H)].sort_values("dataset")
        P(f"-- {feat} H={H}: negative in {(g.spearman < 0).sum()}/{len(g)}; "
          + " ".join(f"{r.dataset}:{r.spearman:+.3f}{'*' if r.p_rank_shift < .01 else ''}{'m' if r.p < .01 else ''}" for _, r in g.iterrows()))
P("   (* = rank-test p<.01, m = MI p<.01)")
g = oos[(oos.feature == "ser120") & (oos.outcome == "absR")]
eq = ~g.dataset.str.startswith("BTC")
P(f"   ser120 range: equity-index futures [{g[eq].spearman.min():+.3f}, {g[eq].spearman.max():+.3f}], BTC [{g[~eq].spearman.min():+.3f}, {g[~eq].spearman.max():+.3f}]")

# 3 ------------------------------------------------------------------------------------------------
P("\n== 3. Rank-test detections (p<.01) at H=5 for D1 and signed R ==")
for oc in ("D1", "R"):
    g = oos[(oos.outcome == oc) & (oos.H == 5) & (oos.p_rank_shift < .01)].sort_values(["dataset", "feature"])
    P(f"-- {oc} H=5: {len(g)} detections; by dataset {g.dataset.value_counts().to_dict()}")
    P("   " + "; ".join(f"{r.dataset}/{r.feature} rho {r.spearman:+.3f}" for _, r in g.iterrows()))

# 4 ------------------------------------------------------------------------------------------------
P("\n== 4. Binned plug-in MI bias on the real rows (|R_H|), median over 28 features vs first-order theory ==")
P("dataset   H   n      bin10-KSG  theory81/2n   bin10MM-KSG   bin30-KSG  theory841/2n")
for (ds, H), g in oos[oos.outcome == "absR"].groupby(["dataset", "H"]):
    n = int(g.n.iloc[0])
    P(f"{ds:<8} {H:>2} {n:>6}   {np.median(g.mi_bin10 - g.mi):+.4f}    {81 / (2 * n):.4f}       {np.median(g.mi_bin10_mm - g.mi):+.4f}"
      f"      {np.median(g.mi_bin30 - g.mi):+.4f}    {841 / (2 * n):.4f}")
open(f"{L.OUT}/t4g_q2_completion.txt", "w").write("\n".join(out) + "\n")
print("\n".join(out))
