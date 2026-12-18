"""E9 EXPLORATORY (post hoc, written after the pre-registered results were seen; not part of any pass rule).

X1. Orthogonalised factor set. The frozen A-set fails its own orthogonality rule (MOMCHG vs STRETCH median IS
    |rho| ~0.5). Gram-Schmidt on pooled IS rows (H = 20, equal weight per dataset), in the order
    TREND -> STRETCH (= A-set STRETCH, already residualised on TREND) -> MOMCHG:
        MOMCHG_perp = MOMCHG - g_T * TREND - g_S * STRETCH
    Reports the IS orthogonality per dataset and the OOS IC (descriptive only).
X2. Vote agreement vs independence: share of OOS bars with |S| = 10 and |S| >= 8 observed, versus the share expected
    if the 10 votes were independent with their observed P(vote = +1).
X3. Sign-agnostic naive-Bayes overconfidence: |p_naive - 0.5| versus the realised hit rate's Wilson interval
    (plain and design-effect adjusted), |S| >= 8 bucket.
X4. Distribution of all T1+T2 OOS z-scores (IC / bootstrap SE) versus the 5% two-sided null rate.
Writes out/x_*.csv.
"""
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import binom

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e9lib as L  # noqa: E402
import e9analyze as A  # noqa: E402

OUT = L.OUT


def main():
    import json
    names = L.DATASETS
    F = A.load_all(names)
    with open(os.path.join(OUT, "res_factor_defs.json")) as fh:
        fd = json.load(fh)
    for nm in names:
        A.add_factors(F[nm], fd)
    # X1
    X, y, w = [], [], []
    for nm in names:
        f = F[nm]
        r = A.rows(f, 20, "IS")
        X.append(np.c_[np.ones(len(r)), f["TREND"][r], f["STRETCH"][r]])
        y.append(f["MOMCHG"][r])
        w.append(np.full(len(r), 1.0 / len(r)))
    X, y, w = np.vstack(X), np.concatenate(y), np.concatenate(w)
    g = np.linalg.solve(X.T @ (X * w[:, None]), (X * w[:, None]).T @ y)
    rec, ic = [], []
    for nm in names:
        f = F[nm]
        f["MOMCHG_PERP"] = f["MOMCHG"] - g[1] * f["TREND"] - g[2] * f["STRETCH"]
        r = A.rows(f, 20, "IS")
        M = L.spearman_matrix(np.column_stack([f[k][r] for k in ("TREND", "STRETCH", "MOMCHG_PERP", "MOMCHG")]))
        rec.append(dict(ds=nm, tr_st=M[0, 1], tr_mcp=M[0, 2], st_mcp=M[1, 2], mc_mcp=M[2, 3]))
        bps = f["_info"]["bars_per_session"]
        for H in A.HS:
            ro = A.rows(f, H, "OOS")
            bb = A.BB(ro, A.block_len(bps, H), seed=H)
            e, d = bb.ic(f["MOMCHG_PERP"][ro], f[f"y{H}"][ro])
            s = A.stat(e, d)
            ri = A.rows(f, H, "IS")
            bi = A.BB(ri, A.block_len(bps, H), seed=H)
            ei, _ = bi.ic(f["MOMCHG_PERP"][ri], f[f"y{H}"][ri])
            ic.append(dict(ds=nm, H=H, ic_is=ei, **s))
    pd.DataFrame(rec).to_csv(os.path.join(OUT, "x1_ortho.csv"), index=False)
    pd.DataFrame(ic).to_csv(os.path.join(OUT, "x1_momchg_perp_ic.csv"), index=False)
    with open(os.path.join(OUT, "x1_gamma.json"), "w") as fh:
        json.dump(dict(intercept=g[0], g_trend=g[1], g_stretch=g[2]), fh, indent=1)
    # X2
    rec = []
    for nm in names:
        f = F[nm]
        r = A.rows(f, 20, "OOS")
        V = np.column_stack([np.sign(f[k][r]) for k in A.V10])
        S = V.sum(1)
        pp = (V > 0).mean(0)
        # exact distribution of S under independence (Poisson-binomial on +1/-1, zeros ignored ~ rare)
        dist = np.array([1.0])
        for p in pp:
            dist = np.convolve(dist, [1 - p, p])
        k = np.arange(11)              # number of +1 votes
        s_of_k = 2 * k - 10
        e10 = dist[(np.abs(s_of_k) == 10)].sum()
        e8 = dist[(np.abs(s_of_k) >= 8)].sum()
        rec.append(dict(ds=nm, obs_abs10=float(np.mean(np.abs(S) == 10)), ind_abs10=float(e10),
                        obs_ge8=float(np.mean(np.abs(S) >= 8)), ind_ge8=float(e8),
                        ratio10=float(np.mean(np.abs(S) == 10) / e10)))
    pd.DataFrame(rec).to_csv(os.path.join(OUT, "x2_agreement.csv"), index=False)
    # X3
    b = pd.read_csv(os.path.join(OUT, "res_t5_buckets.csv"))
    b = b[b.absS == "ge8"].copy()
    b["naive_dev"] = (b.p_naive - 0.5).abs()
    b["far_plain"] = np.maximum((b.wil_lo - 0.5).abs(), (b.wil_hi - 0.5).abs())
    b["far_deff"] = np.maximum((b.wil_lo_deff - 0.5).abs(), (b.wil_hi_deff - 0.5).abs())
    b["over_plain"] = b.naive_dev > b.far_plain
    b["over_deff"] = b.naive_dev > b.far_deff
    b["reg_rule_plain"] = b.p_naive > b.wil_hi
    b["reg_rule_deff"] = b.p_naive > b.wil_hi_deff
    b.to_csv(os.path.join(OUT, "x3_overconfidence.csv"), index=False)
    # X4
    t = pd.read_csv(os.path.join(OUT, "res_t12_primary.csv"))
    rec = []
    for (H, seg), gg in t.groupby(["H", "seg"]):
        se = (gg.hi - gg.lo) / (2 * 1.96)
        z = gg.ic / se
        rec.append(dict(H=H, seg=seg, n_tests=len(gg), share_absz_gt_196=float(np.mean(np.abs(z) > 1.96)),
                        share_pos=float(np.mean(gg.ic > 0)), median_abs_ic=float(np.median(np.abs(gg.ic)))))
    pd.DataFrame(rec).to_csv(os.path.join(OUT, "x4_zdist.csv"), index=False)
    print("written x1..x4")


if __name__ == "__main__":
    main()
