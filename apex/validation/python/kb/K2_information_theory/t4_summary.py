"""T4: apply the pre-registered pass criteria (Q1), BH-FDR, and summarise the MI rankings (Q2).
Writes out/t2_tests.csv, out/t3_all.csv, out/t3cmi_all.csv and out/summary.txt."""
import glob

import numpy as np
import pandas as pd
from scipy.stats import kendalltau

import itlib as L

out = []


def P(s=""):
    print(s); out.append(str(s))


t2 = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f"{L.OUT}/t2_*.csv")) if "tests" not in f])
t2.to_csv(f"{L.OUT}/t2_tests.csv", index=False)
# BH over all Q1 tests
p = t2.p.values; m = len(p); order = np.argsort(p); thr = 0.10 * np.arange(1, m + 1) / m
passed = np.zeros(m, bool)
k = np.where(p[order] <= thr)[0]
if len(k):
    passed[order[: k.max() + 1]] = True
t2["bh_pass"] = passed
t2["sig_better"] = t2.ci_hi < 0
t2["sig_worse"] = t2.ci_lo > 0
P(f"Q1 tests: {m}; BH(q=0.10) passes: {passed.sum()} (of which improvements: {(passed & t2.sig_better).sum()},"
  f" deteriorations: {(passed & t2.sig_worse).sum()})")
P()
P("== Baseline skill (B1 vs constant, OOS, % loss reduction), median over datasets [min, max] ==")
for (tg, H), g in t2[t2.comparison == "primary_block"].groupby(["target", "H"]):
    v = g.base_gain_vs_const_pct
    P(f"  {tg} H={H}: {v.median():+.2f}% [{v.min():+.2f}, {v.max():+.2f}]")
P()
P("== Q1 verdicts per comparison / target / H ==")
P("criteria: (a) >=3 families with a sig. improvement; (b) <=1 sig. deterioration; (c) median rel <= -0.25%;"
  " (d) counted improvements pass BH")
verdict = {}
for (cmp_, tg, H), g in t2.groupby(["comparison", "target", "H"]):
    fam_better = g[g.sig_better & g.bh_pass].family.nunique()
    fam_better_raw = g[g.sig_better].family.nunique()
    nworse = int(g.sig_worse.sum()); med = g.rel_pct.median()
    ok = fam_better >= 3 and nworse <= 1 and med <= -0.25
    verdict[(cmp_, tg, H)] = ok
    P(f"  {cmp_:<16} {tg} H={H:<2}: families improved (BH) {fam_better} (raw {fam_better_raw}); sig. worse {nworse};"
      f" median rel {med:+.3f}% [min {g.rel_pct.min():+.3f}, max {g.rel_pct.max():+.3f}] -> {'PASS' if ok else 'fail'}")
P()
P("== Primary comparison detail (B1 + {pe3, sampen, lz}) ==")
for (tg, H), g in t2[t2.comparison == "primary_block"].groupby(["target", "H"]):
    P(f"-- {tg} H={H}")
    for _, r in g.iterrows():
        P(f"   {r.dataset:<8} n_test {r.n_test:>6}  rel {r.rel_pct:+.3f}%  mean d {r.mean_d:+.2e}  CI [{r.ci_lo:+.2e},"
          f" {r.ci_hi:+.2e}]  p {r.p:.3f} {'BH' if r.bh_pass else ''}  {r.coefs}")
P()

# ------------------------------------------------------------------ MI
t3 = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f"{L.OUT}/t3_*.csv")) if "all" not in f and "cmi" not in f])
t3.to_csv(f"{L.OUT}/t3_all.csv", index=False)
oos = t3[t3.segment == "OOS"].copy()
ndat = oos.dataset.nunique()
P(f"== Q1-MI: entropy features vs forward outcome (OOS, thinned every H), {ndat} datasets ==")
for H in (20, 5):
    for oc in ("absR", "D1"):
        P(f"-- H={H} outcome={oc}")
        for feat in ("pe3", "pe4", "sampen", "lz", "ordpers"):
            g = oos[(oos.H == H) & (oos.outcome == oc) & (oos.feature == feat)]
            P(f"   {feat:<8} median excess MI {g.excess.median():+.5f} nats [min {g.excess.min():+.5f}, max"
              f" {g.excess.max():+.5f}]; p<0.01 in {(g.p < 0.01).sum()}/{len(g)}; p<0.05 in {(g.p < 0.05).sum()};"
              f" median Spearman {g.spearman.median():+.4f}")
cmi = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f"{L.OUT}/t3cmi_*.csv")) if "all" not in f])
cmi.to_csv(f"{L.OUT}/t3cmi_all.csv", index=False)
P("-- conditional MI I(feature; |R_H| | lrv20, lrv120, er20), local-permutation null")
for (H, feat), g in cmi.groupby(["H", "feature"]):
    P(f"   H={H} {feat:<7} median excess CMI {g.excess.median():+.5f} [min {g.excess.min():+.5f}, max {g.excess.max():+.5f}];"
      f" p<0.01 in {(g.p < 0.01).sum()}/{len(g)}; p<0.05 in {(g.p < 0.05).sum()}")
    P("      " + "  ".join(f"{r.dataset}:{r.excess:+.4f}(p{r.p:.3f})" for _, r in g.iterrows()))
P()
P("== Q2: model-free ranking (OOS excess MI, median across datasets) vs correlation ==")
for H in (20, 5):
    for oc in ("absR", "D1", "R"):
        g = oos[(oos.H == H) & (oos.outcome == oc)]
        agg = g.groupby("feature").agg(med_excess=("excess", "median"), n_p01=("p", lambda s: int((s < 0.01).sum())),
                                       med_abs_spear=("spearman", lambda s: float(np.median(np.abs(s)))),
                                       med_spear=("spearman", "median"), med_rhoI=("rho_I", "median"))
        agg = agg.sort_values("med_excess", ascending=False)
        agg["rank_mi"] = np.arange(1, len(agg) + 1)
        agg["rank_absrho"] = agg.med_abs_spear.rank(ascending=False).astype(int)
        tau = kendalltau(agg.med_excess, agg.med_abs_spear)[0]
        P(f"-- H={H} outcome={oc}: Kendall tau(median MI, median |Spearman|) over features = {tau:+.3f}")
        P("   feature      medExcessMI  #p<.01  med|rho|  med rho   rho_I   rank_MI rank_|rho|")
        for f_, r in agg.iterrows():
            P(f"   {f_:<12} {r.med_excess:+.5f}     {r.n_p01:>2}    {r.med_abs_spear:.4f}  {r.med_spear:+.4f}  {r.med_rhoI:.4f}"
              f"   {r.rank_mi:>3}     {r.rank_absrho:>3}")
        # per-dataset agreement and IS/OOS stability
        taus, stab = [], []
        for ds, gd in g.groupby("dataset"):
            taus.append(kendalltau(gd.excess, gd.spearman.abs())[0])
            gi = t3[(t3.segment == "IS") & (t3.H == H) & (t3.outcome == oc) & (t3.dataset == ds)].set_index("feature").mi
            go = gd.set_index("feature").mi
            stab.append(kendalltau(gi.loc[go.index], go)[0])
        P(f"   per-dataset tau(MI, |rho|): median {np.median(taus):+.3f} [{np.min(taus):+.3f}, {np.max(taus):+.3f}];"
          f" IS-vs-OOS MI rank stability tau: median {np.median(stab):+.3f} [{np.min(stab):+.3f}, {np.max(stab):+.3f}]")
P()
# surprise vs zabs invariance check on real data
g = oos[oos.feature.isin(["zabs", "surprise"])].pivot_table(index=["dataset", "H", "outcome"], columns="feature", values="mi")
P(f"== invariance check: MI(surprise) - MI(zabs) on real data: max |diff| = {np.abs(g.surprise - g.zabs).max():.2e} nats"
  " (surprise is not a pure monotone map of zabs because its scale term ln RV20 varies; see doc)")
# estimator comparison: binned vs KSG
gg = oos[oos.outcome == "absR"]
P("== estimator comparison on real data (absR outcome, all features): median of MI_bin10 - MI_KSG ="
  f" {np.median(gg.mi_bin10 - gg.mi):+.5f}; MI_bin10_MM - MI_KSG = {np.median(gg.mi_bin10_mm - gg.mi):+.5f};"
  f" MI_bin30 - MI_KSG = {np.median(gg.mi_bin30 - gg.mi):+.5f} nats")
open(f"{L.OUT}/summary.txt", "w").write("\n".join(out) + "\n")
