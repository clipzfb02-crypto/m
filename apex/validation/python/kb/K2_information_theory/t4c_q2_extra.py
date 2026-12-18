"""T4c: descriptive aggregation of the T3 (Q1-MI / Q2) outputs for the knowledge-base reading.
No new estimates: only counts, medians, binomial tail probabilities and rank differences computed from
out/t3_<ds>.csv. Written 2026-11-30 after T3 finished; descriptive only (Q2 has no pass/fail in PREREG.md).
Writes out/t4c_q2_extra.txt."""
import glob

import numpy as np
import pandas as pd
from scipy.stats import binom, kendalltau, spearmanr

import itlib as L

t3 = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f"{L.OUT}/t3_*.csv"))
                if "all" not in f and "cmi" not in f])
oos = t3[t3.segment == "OOS"]
lines = []


def P(s=""):
    print(s); lines.append(str(s))


P(f"datasets: {sorted(oos.dataset.unique())}")
for (oc, H), g in oos.groupby(["outcome", "H"]):
    P(f"\n== outcome {oc} H={H}: {g.dataset.nunique()} datasets; thinned OOS n per dataset: "
      + ", ".join(f"{d}:{int(n)}" for d, n in g.groupby('dataset').n.first().items()))
    a = g.groupby("feature").agg(nd=("dataset", "nunique"), ex=("excess", "median"),
                                 n01=("p", lambda s: int((s < 0.01).sum())), n05=("p", lambda s: int((s < 0.05).sum())),
                                 arho=("spearman", lambda s: float(np.median(np.abs(s)))),
                                 rho=("spearman", "median"), rhoI=("rho_I", "median"),
                                 sgn=("spearman", lambda s: int((s > 0).sum())))
    # binomial tail: probability of >= n05 datasets at p<.05 if every dataset were null (independence assumed;
    # datasets overlap in time, so this is optimistic)
    a["binom05"] = [binom.sf(k - 1, nd, 0.05) for k, nd in zip(a.n05, a.nd)]
    a["rank_mi"] = a.ex.rank(ascending=False).astype(int)
    a["rank_rho"] = a.arho.rank(ascending=False).astype(int)
    a = a.sort_values("ex", ascending=False)
    P("feature      medExcess  #p<.01 #p<.05 P(>=k|null) med|rho| med rho  #rho>0  rho_I  rankMI rank|rho|")
    for f_, r in a.iterrows():
        P(f"{f_:<12} {r.ex:+.4f}    {int(r.n01):>2}/{int(r.nd):<2}  {int(r.n05):>2}/{int(r.nd):<2}  {r.binom05:.1e}    {r.arho:.3f}   {r.rho:+.3f}  "
          f"{int(r.sgn):>2}/{int(r.nd):<2} {r.rhoI:.3f}  {int(r.rank_mi):>3}    {int(r.rank_rho):>3}")
    big = a[(a.rank_mi - a.rank_rho).abs() >= 8]
    P("rank disagreements >= 8 places: " + (", ".join(f"{f_} (MI {int(r.rank_mi)}, |rho| {int(r.rank_rho)}, #p<.05 {int(r.n05)})"
                                                   for f_, r in big.iterrows()) or "none"))
    P(f"Spearman(median excess MI, median |rho|) over features: {spearmanr(a.ex, a.arho)[0]:+.3f};"
      f" Kendall {kendalltau(a.ex, a.arho)[0]:+.3f}")

# pooled view of the volatility block: is MI with the SIGNED return just scale?
P("\n== signed R vs |R| vs D1 for the volatility block (median excess MI) ==")
vol = ["lrv5", "lrv20", "lrv120", "lpark20", "vratio", "latr_ratio", "zabs", "surprise", "tod", "lrvol"]
for H in (20, 5):
    g = oos[(oos.H == H) & oos.feature.isin(vol)].groupby(["feature", "outcome"]).excess.median().unstack()
    P(f"-- H={H}")
    P(g.round(4).to_string())

# entropy features: total count of p<.05 across datasets x outcomes x H, vs expectation
ent = oos[oos.feature.isin(["pe3", "pe4", "sampen", "lz", "ordpers"]) & oos.outcome.isin(["absR", "D1"])]
k = int((ent.p < 0.05).sum()); m = len(ent)
P(f"\n== entropy features vs |R_H| and D1: {k}/{m} tests with p<.05 (expected under null {0.05 * m:.1f});"
  f" p<.01: {int((ent.p < 0.01).sum())} (expected {0.01 * m:.1f})")
for (feat, oc), g in ent.groupby(["feature", "outcome"]):
    P(f"   {feat:<8} {oc:<5} p<.05 in {int((g.p < .05).sum())}/{len(g)}; median excess {g.excess.median():+.4f}")
open(f"{L.OUT}/t4c_q2_extra.txt", "w").write("\n".join(lines) + "\n")
