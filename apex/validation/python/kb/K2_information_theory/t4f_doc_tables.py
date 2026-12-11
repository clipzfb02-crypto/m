"""T4f: markdown tables for INFORMATION_THEORY.md sections 7.2-7.3, built from out/t3_*.csv, out/t3cmi_*.csv and
out/t4d_rank_shiftnull.csv. Formatting and counting only. Writes out/t4f_doc_tables.md with blocks delimited by
'<!-- BLOCK:name -->' lines."""
import glob

import numpy as np
import pandas as pd
from scipy.stats import kendalltau

import itlib as L

t3 = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f"{L.OUT}/t3_*.csv")) if "all" not in f and "cmi" not in f])
cmi = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f"{L.OUT}/t3cmi_*.csv")) if "all" not in f])
rk = pd.read_csv(f"{L.OUT}/t4d_rank_shiftnull.csv")
oos = t3[t3.segment == "OOS"].merge(rk[["dataset", "H", "feature", "outcome", "p_rank_shift"]],
                                    on=["dataset", "H", "feature", "outcome"], how="left")
ENT = ["pe3", "pe4", "sampen", "lz", "ordpers"]
out = []
P = out.append


def nd(g):
    return g.dataset.nunique()


# ------------------------------------------------------------------ Q1-MI (entropy features)
P("<!-- BLOCK:Q1MI -->")
P("| Feature | Outcome | H | datasets | median excess MI, nats [min, max] | MI p<.01 | MI p<.05 | rank-test p<.01 | median Spearman |")
P("|---|---|---|---|---|---|---|---|---|")
for feat in ENT:
    for oc in ("absR", "D1"):
        for H in (20, 5):
            g = oos[(oos.feature == feat) & (oos.outcome == oc) & (oos.H == H)]
            P(f"| {feat} | {'\\|R_H\\|' if oc == 'absR' else 'D1'} | {H} | {nd(g)} | {g.excess.median():+.4f} [{g.excess.min():+.4f}, {g.excess.max():+.4f}]"
              f" | {(g.p < .01).sum()} | {(g.p < .05).sum()} | {(g.p_rank_shift < .01).sum()} | {g.spearman.median():+.3f} |")
e = oos[oos.feature.isin(ENT) & oos.outcome.isin(["absR", "D1"])]
P("")
P(f"Totals over the {len(e)} entropy tests: MI p<.05 in {(e.p < .05).sum()} (null expectation {0.05 * len(e):.1f}), "
  f"MI p<.01 in {(e.p < .01).sum()} ({0.01 * len(e):.1f}); rank-test p<.01 in {(e.p_rank_shift < .01).sum()} ({0.01 * len(e):.1f}).")
# ------------------------------------------------------------------ CMI
P("<!-- BLOCK:CMI -->")
P("| Feature | H | datasets | median excess CMI, nats [min, max] | p<.01 | p<.05 | datasets with excess > 0 |")
P("|---|---|---|---|---|---|---|")
for feat in ("pe3", "sampen", "lz"):
    for H in (20, 5):
        g = cmi[(cmi.feature == feat) & (cmi.H == H)]
        P(f"| {feat} | {H} | {nd(g)} | {g.excess.median():+.4f} [{g.excess.min():+.4f}, {g.excess.max():+.4f}] | {(g.p < .01).sum()}"
          f" | {(g.p < .05).sum()} | {(g.excess > 0).sum()} |")
P("")
P("Per-dataset values: `out/t3cmi_<dataset>.csv`.")
P(f"Totals: {(cmi.p < .01).sum()} of {len(cmi)} CMI tests at p<.01, {(cmi.p < .05).sum()} at p<.05 (null expectation {0.05 * len(cmi):.1f}).")
# ------------------------------------------------------------------ Q2 main table
P("<!-- BLOCK:Q2 -->")
cols = [("absR", 20), ("absR", 5), ("D1", 20), ("D1", 5), ("R", 20)]
agg = {}
for oc, H in cols:
    g = oos[(oos.outcome == oc) & (oos.H == H)]
    agg[(oc, H)] = g.groupby("feature").agg(ex=("excess", "median"), mi01=("p", lambda s: int((s < .01).sum())),
                                            rk01=("p_rank_shift", lambda s: int((s < .01).sum())),
                                            arho=("spearman", lambda s: float(np.median(np.abs(s)))),
                                            rho=("spearman", "median"), rhoI=("rho_I", "median"), nd=("dataset", "nunique"))
base = agg[("absR", 20)].sort_values("ex", ascending=False)
P("| # | Feature | \\|R\\| H=20: excess MI (MI / rank p<.01) | median ρ_S | ρ_I | \\|R\\| H=5: excess (MI / rank) | D1 H=20: excess (MI / rank) | D1 H=5: excess (MI / rank) | signed R H=20: excess (MI / rank) |")
P("|---|---|---|---|---|---|---|---|---|")
for i, f_ in enumerate(base.index, 1):
    a, b, c, d_, e_ = (agg[k].loc[f_] for k in cols)
    P(f"| {i} | {f_} | {a.ex:+.4f} ({int(a.mi01)} / {int(a.rk01)}) | {a.rho:+.3f} | {a.rhoI:.3f} | {b.ex:+.4f} ({int(b.mi01)} / {int(b.rk01)})"
      f" | {c.ex:+.4f} ({int(c.mi01)} / {int(c.rk01)}) | {d_.ex:+.4f} ({int(d_.mi01)} / {int(d_.rk01)}) | {e_.ex:+.4f} ({int(e_.mi01)} / {int(e_.rk01)}) |")
P("")
P("Datasets per column: " + ", ".join(f"{oc} H={H}: {int(agg[(oc, H)].nd.max())}" for oc, H in cols) + ".")
# ------------------------------------------------------------------ agreement / stability
P("<!-- BLOCK:AGREE -->")
P("| Outcome | H | τ(median MI, median \\|ρ_S\\|) over 28 features | per-dataset τ(MI, \\|ρ_S\\|): median [min, max] | IS-vs-OOS MI rank τ: median [min, max] | detections p<.01, MI / rank / both (null exp.) | 'informative' (MI p<.01 in ≥ 6 datasets) |")
P("|---|---|---|---|---|---|---|")
for oc in ("absR", "R", "D1"):
    for H in (20, 5):
        g = oos[(oos.outcome == oc) & (oos.H == H)]
        a = g.groupby("feature").agg(ex=("excess", "median"), arho=("spearman", lambda s: float(np.median(np.abs(s)))),
                                     n01=("p", lambda s: int((s < .01).sum())))
        taus, stab = [], []
        for ds, gd in g.groupby("dataset"):
            taus.append(kendalltau(gd.excess, gd.spearman.abs())[0])
            gi = t3[(t3.segment == "IS") & (t3.H == H) & (t3.outcome == oc) & (t3.dataset == ds)].set_index("feature").mi
            go = gd.set_index("feature").mi
            stab.append(kendalltau(gi.loc[go.index], go)[0])
        inf = ", ".join(a[a.n01 >= 6].index) or "none"
        P(f"| {'\\|R_H\\|' if oc == 'absR' else ('signed R_H' if oc == 'R' else 'D1')} | {H} | {kendalltau(a.ex, a.arho)[0]:+.2f}"
          f" | {np.median(taus):+.2f} [{np.min(taus):+.2f}, {np.max(taus):+.2f}] | {np.median(stab):+.2f} [{np.min(stab):+.2f}, {np.max(stab):+.2f}]"
          f" | {(g.p < .01).sum()} / {(g.p_rank_shift < .01).sum()} / {((g.p < .01) & (g.p_rank_shift < .01)).sum()} ({0.01 * len(g):.1f}) | {inf} |")
P("")
z = oos[oos.feature.isin(["zabs", "surprise"])].pivot_table(index=["dataset", "H", "outcome"], columns="feature", values="excess")
gg = oos[oos.outcome == "absR"]
P(f"- surprise − zabs excess MI: median {np.median(z.surprise - z.zabs):+.4f} nats, max |diff| {np.abs(z.surprise - z.zabs).max():.3f}.")
P(f"- Binned vs KSG on the same rows (|R_H|, all features): median MI_bin10 − MI_KSG {np.median(gg.mi_bin10 - gg.mi):+.4f};"
  f" MI_bin10,MM − MI_KSG {np.median(gg.mi_bin10_mm - gg.mi):+.4f}; MI_bin30 − MI_KSG {np.median(gg.mi_bin30 - gg.mi):+.4f} nats.")
P("- Median shift-null SD of KSG MI (|R_H|): " + ", ".join(
    f"H={H}: {oos[(oos.outcome == 'absR') & (oos.H == H)].null_sd.median():.4f}" for H in (20, 5)) + " nats.")
P("<!-- BLOCK:END -->")
open(f"{L.OUT}/t4f_doc_tables.md", "w").write("\n".join(out) + "\n")
print("\n".join(out))
