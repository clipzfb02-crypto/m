# Part C, C11 (correction check): the A.4-4 failure-hazard contrast in analyze.est_M compares ALL real accepted events
# with the placebos, while placebos exist only for matched real events (origin >= 10 bars before ts, a match found).
# This recomputes the same estimand (K = IS-calibrated 6) on matched real events only. Output: out/explore_Mmatched.txt
import json, pickle, sys
import numpy as np, pandas as pd
import e6lib as L
from analyze import Boot, est_M
lines = []
for tf in L.TFS:
    objs_dates = np.unique(np.concatenate([pickle.load(open(L.OUT + f"obj_{nm}_{tf}.pkl", "rb"))["bars"]["dates"] for nm in L.DATASETS[tf]]))
    B = Boot(objs_dates, 1 if tf == "5m" else 2)
    E = pd.read_pickle(L.OUT + f"E_{tf}.pkl"); PL = pd.read_pickle(L.OUT + f"P_{tf}.pkl")
    K = json.load(open(L.OUT + f"res_{tf}.json"))["params"]["K"]
    for spl, sp in (("IS", 0), ("OOS", 1)):
        for lab, e in (("all", E[E.split == sp]), ("matched", E[(E.split == sp) & (E.nmatch > 0)])):
            m = est_M(B, e, PL[PL.split_real == sp], K)
            h = m["hazard"][0]
            lines.append(f"{tf} {spl} K={K} real={lab}: accepted {m['n_acc']} fail<=20 {100 * m['share_fail20']:.1f} vs placebo "
                         f"{100 * m['share_fail20_placebo']:.1f}; hazard j=1 real {100 * h['h_real']:.1f} placebo {100 * h['h_plac']:.1f} "
                         f"excess {100 * h['excess']:+.1f} [{100 * h['ci'][0]:+.1f},{100 * h['ci'][1]:+.1f}]; M {m['M']} {m['M_ci']}")
open(L.OUT + "explore_Mmatched.txt", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
