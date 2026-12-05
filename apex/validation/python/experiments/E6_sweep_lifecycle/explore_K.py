# EXPLORATORY (Part C, C9): the pre-registered acceptance estimand (A.4-3) put K on the grid edge (6) on every TF.
# This script (1) extends the count grid to k = 1..12 on the pre-registered target close[ts+20] to show whether J keeps
# rising (non-identification); (2) on the horizon-aligned target (20 bars after each rule's own decision bar) computes,
# for every count rule k = 1..6 and the BA2 / distance rules, the bootstrap CI of J_rule - J_best(count) where best is
# the IS argmax; K_plateau = the smallest k whose difference CI includes 0 (a one-sided "not worse than the best"
# rule, chosen because a state machine should accept as early as the data allow); (3) recomputes the failure window M
# for K = 3 and K_plateau with the A.4-4 estimand; (4) the taxonomy frequencies when K = N = 3 (no UR branch).
# Calibration on IS; OOS reports the same quantities. Outputs: out/explore_K.json and out/explore_K.txt.
import json, pickle, sys
import numpy as np, pandas as pd
import e6lib as L
from analyze import Boot, youden, rules, est_M

lines = []
P_ = lambda *a: lines.append(" ".join(str(x) for x in a))
res = {}
for tf in (sys.argv[1:] or L.TFS):
    E = pd.read_pickle(L.OUT + f"E_{tf}.pkl"); PL = pd.read_pickle(L.OUT + f"P_{tf}.pkl")
    alld = np.unique(np.concatenate([pickle.load(open(L.OUT + f"obj_{nm}_{tf}.pkl", "rb"))["bars"]["dates"]
                                     for nm in L.DATASETS[tf]]))
    B = Boot(alld, 1 if tf == "5m" else 2)
    out = {}
    for spl, sp in (("IS", 0), ("OOS", 1)):
        e = E[(E.split == sp) & (~E.gap)]
        r = {}
        # (1) pre-registered target, extended grid
        m = np.isfinite(e.z20.values)
        ee = e[m]
        R1 = {f"c0>={k}": ee.c0.values >= k for k in range(1, 13)}
        J1 = youden(B, ee.date.values, R1, ee.z20.values, np.ones(len(ee)))
        r["prereg_grid"] = {k: {"J": v[0], "ci": L.pci(v[1]), "TPR": v[2], "FPR": v[3]} for k, v in J1.items()}
        # (2) aligned target: each rule scored on 20 bars after its own decision bar; common sample = all zA finite
        zc = [f"zA{k}" for k in range(1, 7)]
        m2 = np.isfinite(e[zc].values).all(1)
        e2 = e[m2]
        Rr = rules(e2)
        Jb = {}
        for k, rv in Rr.items():
            kk = int(k[4:]) if k.startswith("c0>=") else (2 if k == "BA2" else 3)
            Jb[k] = youden(B, e2.date.values, {k: rv}, e2[f"zA{kk}"].values, np.ones(len(e2)))[k]
        cnt = [f"c0>={k}" for k in range(1, 7)]
        best = cnt[int(np.argmax([Jb[k][0] for k in cnt]))]
        r["aligned_n"] = int(len(e2)); r["aligned_best_count_rule"] = best
        r["aligned"] = {}
        for k in Rr:
            d = Jb[k][0] - Jb[best][0]; db = Jb[k][1] - Jb[best][1]
            r["aligned"][k] = {"J": Jb[k][0], "J_ci": L.pci(Jb[k][1]), "TPR": Jb[k][2], "FPR": Jb[k][3],
                               "diff_vs_best": d, "diff_ci": L.pci(db)}
        out[spl] = r
    # K_plateau from IS: smallest count k whose (J_k - J_best) CI includes 0
    kp = None
    for k in range(1, 7):
        if out["IS"]["aligned"][f"c0>={k}"]["diff_ci"][1] >= 0:
            kp = k; break
    out["K_plateau_IS"] = kp
    kpo = None
    for k in range(1, 7):
        if out["OOS"]["aligned"][f"c0>={k}"]["diff_ci"][1] >= 0:
            kpo = k; break
    out["K_plateau_OOS"] = kpo
    # (3) M for K = 3 and K_plateau
    out["M"] = {}
    for K in sorted({3, kp}):
        for spl, sp in (("IS", 0), ("OOS", 1)):
            mm = est_M(B, E[E.split == sp], PL[PL.split_real == sp], K)
            out["M"][f"K{K}|{spl}"] = {kk: mm[kk] for kk in ("n_acc", "n_fail20", "share_fail20", "share_fail20_placebo",
                                                              "q80_ttf", "M", "M_ci")}
            out["M"][f"K{K}|{spl}"]["haz_excess_j1"] = (mm["hazard"][0]["excess"], mm["hazard"][0]["ci"])
            # R10 fix (2026-12-03): the contrast above compares ALL real accepted events with placebos that exist only
            # for MATCHED real events (the C11 defect). The placebo contrast is now also reported on matched events.
            em = E[(E.split == sp) & (E.nmatch > 0)]
            mmm = est_M(B, em, PL[PL.split_real == sp], K)
            out["M"][f"K{K}|{spl}"]["matched"] = {"share_fail20": mmm["share_fail20"],
                                                  "share_fail20_placebo": mmm["share_fail20_placebo"],
                                                  "haz_excess_j1": (mmm["hazard"][0]["excess"], mmm["hazard"][0]["ci"])}
    # (4) frequencies when K = N = 3 (pooled, all splits): reclaim before 3 closes beyond = WP/SR; c0 >= 3 = BA
    e = E[~E.gap]
    n_all = len(E)
    acc = e.c0.values >= 3
    Mk = out["M"]["K3|IS"]["M"]
    ttf = e.c0.values - 3 + 1
    fb = acc & (~e.cens.values) & (ttf <= Mk)
    ah = acc & (ttf > Mk) & (e.navail.values >= 3 + Mk)
    out["freq_K3"] = {"n": n_all, "GAP": float(E.gap.mean()), "reclaim_k<3": float(((e.first_in.values >= 0) & (e.first_in.values < 3)).sum() / n_all),
                      "BA3": float(acc.sum() / n_all), "FB": float(fb.sum() / n_all), "AH": float(ah.sum() / n_all),
                      "M_used": Mk}
    res[tf] = out
    P_(f"== {tf}")
    for spl in ("IS", "OOS"):
        g = out[spl]["prereg_grid"]
        P_(f"  {spl} pre-registered target, J for c0>=k, k=1..12: " + " ".join(f"{v['J']:.3f}" for v in g.values()))
        P_(f"  {spl} aligned (n {out[spl]['aligned_n']}), best count rule {out[spl]['aligned_best_count_rule']}:")
        for k, v in out[spl]["aligned"].items():
            P_(f"     {k:9s} J {v['J']:.3f} [{v['J_ci'][0]:.3f},{v['J_ci'][1]:.3f}] TPR {v['TPR']:.3f} FPR {v['FPR']:.3f} "
               f"J - J_best {v['diff_vs_best']:+.3f} [{v['diff_ci'][0]:+.3f},{v['diff_ci'][1]:+.3f}]")
    P_(f"  K_plateau IS {kp} OOS {kpo}")
    for k, v in out["M"].items():
        P_(f"  M {k}: M {v['M']} CI {v['M_ci']} q80 {v['q80_ttf']} accepted {v['n_acc']} fail<=20 {v['n_fail20']} "
           f"share {v['share_fail20']:.3f} vs placebo {v['share_fail20_placebo']:.3f}; hazard excess j=1 {100 * v['haz_excess_j1'][0]:+.1f} "
           f"[{100 * v['haz_excess_j1'][1][0]:+.1f},{100 * v['haz_excess_j1'][1][1]:+.1f}] (ALL real vs placebo: unmatched populations, "
           f"see C11) | MATCHED real: share {v['matched']['share_fail20']:.3f} vs placebo {v['matched']['share_fail20_placebo']:.3f}; "
           f"hazard excess j=1 {100 * v['matched']['haz_excess_j1'][0]:+.1f} [{100 * v['matched']['haz_excess_j1'][1][0]:+.1f},"
           f"{100 * v['matched']['haz_excess_j1'][1][1]:+.1f}]")
    P_("  freq with K = N = 3 (share of all first trade-throughs):", {k: (round(100 * v, 1) if k not in ("n", "M_used") else v) for k, v in out["freq_K3"].items()})
json.dump(res, open(L.OUT + "explore_K.json", "w"), indent=1, default=lambda x: x.tolist() if hasattr(x, "tolist") else str(x))
open(L.OUT + "explore_K.txt", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
