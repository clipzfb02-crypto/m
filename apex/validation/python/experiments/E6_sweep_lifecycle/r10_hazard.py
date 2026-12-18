# R10 red-team check (2026-12-04): the failure hazard after acceptance, by bar j = 1..10, for K = 3 (adopted) and K = 6
# (pre-registered). explore_K.json / explore_Mmatched.txt store only the j = 1 excess, but Summary item 3, B.3 and
# D.2 row 10 describe the whole hazard curve. This prints it with the pipeline estimator (analyze.est_M, bootstrap
# seed 0), for all real accepted events, matched real events only (C11) and the weighted placebos.
# Usage: python r10_hazard.py [tf ...]   -> out/r10/hazard.txt
import pickle, sys
import numpy as np, pandas as pd
import e6lib as L
from analyze import Boot, est_M

lines = []


def P_(*a):
    s = " ".join(str(x) for x in a)
    lines.append(s); print(s, flush=True)


for tf in (sys.argv[1:] or L.TFS):
    E = pd.read_pickle(L.OUT + f"E_{tf}.pkl"); PL = pd.read_pickle(L.OUT + f"P_{tf}.pkl")
    alld = np.unique(np.concatenate([pickle.load(open(L.OUT + f"obj_{nm}_{tf}.pkl", "rb"))["bars"]["dates"]
                                     for nm in L.DATASETS[tf]]))
    B = Boot(alld, 1 if tf == "5m" else 2)
    for K in (3, 6):
        for spl, sp in (("IS", 0), ("OOS", 1)):
            pl = PL[PL.split_real == sp]
            a = est_M(B, E[E.split == sp], pl, K)
            m = est_M(B, E[(E.split == sp) & (E.nmatch > 0)], pl, K)
            f = lambda r, key: " ".join(f"{100 * h[key]:.1f}" for h in r["hazard"])
            P_(f"{tf} K={K} {spl}: hazard j=1..10 (%) all real   {f(a, 'h_real')}")
            P_(f"{tf} K={K} {spl}:                    matched    {f(m, 'h_real')}")
            P_(f"{tf} K={K} {spl}:                    placebo    {f(a, 'h_plac')}")
            P_(f"{tf} K={K} {spl}:   matched - placebo j=1 {100 * m['hazard'][0]['excess']:+.1f} "
               f"[{100 * m['hazard'][0]['ci'][0]:+.1f}, {100 * m['hazard'][0]['ci'][1]:+.1f}]; "
               f"q80 {a['q80_ttf']} M {a['M']} {tuple(a['M_ci'])}; fail<=20 all {100 * a['share_fail20']:.1f} "
               f"matched {100 * m['share_fail20']:.1f} placebo {100 * a['share_fail20_placebo']:.1f}")
open(L.OUT + "r10/hazard.txt", "w").write("\n".join(lines) + "\n")
