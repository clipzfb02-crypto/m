"""R10 sensitivity for E11 C2 (NOT pre-registered; reported as a red-team robustness check).

B's own-path specification controls distance bin x timeframe, asset class, ret3, ret12, vr and the near-miss nm, but
not the chart pool's own AGE (s - T; causal, chart-only). If sister sweeps land at particular pool ages and the hit rate
depends on age, sP could partly proxy the chart's own pool age. Refit IS and OOS L3H12 with age bins added
(and age bins x timeframe), ac x day clusters as in E11.
Outputs r10/out/r10_c2_age.json.
"""
import json
import os
import sys

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, EXP)
sys.path.insert(0, HERE)
import e11_smt as S  # noqa: E402
from r10_c2 import coef_ci  # noqa: E402

OUT = os.path.join(HERE, "out")


def main():
    P = S.prep(S.PANELS["L3H12"])
    P["abin"] = pd.cut(P.age, [0, 12, 24, 48, 96, 192, 300], labels=False, include_lowest=True)
    res = {"age_share_sP_vs_rest": {}}
    for seg in ("IS", "OOS"):
        D = P[P.seg == seg].reset_index(drop=True)
        res["age_share_sP_vs_rest"][seg] = {
            "sP": D[D.sP == 1].abin.value_counts(normalize=True).sort_index().round(3).to_dict(),
            "rest": D[D.sP == 0].abin.value_counts(normalize=True).sort_index().round(3).to_dict(),
            "hit_by_abin": D.groupby("abin").hit.mean().round(3).to_dict()}
        for name, extra in (("age", " + C(abin)"), ("age_x_tf", " + C(abin) * C(tf)")):
            m = smf.logit(S.BASE + extra + " + sF + sP + sO", D).fit(disp=0, maxiter=200)
            res[f"{seg}_{name}"] = coef_ci(m, D.clu.to_numpy())
            print(seg, name, {k: round(float(v), 4) for k, v in res[f"{seg}_{name}"].items()}, flush=True)
        json.dump(res, open(os.path.join(OUT, "r10_c2_age.json"), "w"), indent=1, default=str)
    print(json.dumps(res["age_share_sP_vs_rest"], indent=0, default=str))
    print("done")


if __name__ == "__main__":
    main()
