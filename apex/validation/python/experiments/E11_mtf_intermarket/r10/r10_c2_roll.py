"""R10 sensitivity for E11 C2 (NOT pre-registered): roll gaps.

B's panels come from raw, unadjusted vendor files. The four index contracts switch on the same bar (data-lab roll
table: 2025-06/09/12 and 2026-03-15 22:00Z), so a roll jump takes chart pool and sister twin together ('joint', not
the persistent sister-swept state). Pools formed before a switch are however mis-levelled for the rest of their life.
Drop index-pair rows from each confirmed switch day through roughly the longest pool life after it (300 bars:
5m 2 days, 15m 4 days, 1h 14 days) and refit IS and OOS L3H12 (ac x day clusters as in E11).
Outputs r10/out/r10_c2_roll.json.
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
import e11lib as E  # noqa: E402
import e11_smt as S  # noqa: E402
from r10_c2 import coef_ci  # noqa: E402

OUT = os.path.join(HERE, "out")
KEEP_DAYS = {"5min": 2, "15min": 4, "1h": 14}


def main():
    days = set()
    for s in ("ES", "NQ", "YM", "RTY"):
        for r in E.AD.meta(s).get("rolls", []):
            if r.get("status") in ("confirmed", "confirmed_in_excluded_file") and r.get("time"):
                days.add(int(pd.Timestamp(r["time"]).value // 10**9 // 86400))
    days = sorted(days)
    P = S.prep(S.PANELS["L3H12"])
    dd = P.day.to_numpy(); tf = P.tf.to_numpy()
    k = np.array([KEEP_DAYS[x] for x in tf])
    near = np.zeros(len(P), bool)
    for r in days:
        near |= (dd >= r) & (dd <= r + k)
    drop = near & (P.ac == "index").to_numpy()
    res = {"roll_days": [str(np.datetime64(int(d), "D")) for d in days], "dropped_by_seg":
           P[drop].seg.value_counts().to_dict(), "dropped_sP_by_seg": P[drop & (P.sP == 1).to_numpy()].seg.value_counts().to_dict()}
    Q = P[~drop]
    for seg in ("IS", "OOS"):
        D = Q[Q.seg == seg].reset_index(drop=True)
        m = smf.logit(S.BASE + " + sF + sP + sO", D).fit(disp=0, maxiter=200)
        res[seg] = coef_ci(m, D.clu.to_numpy())
        res[seg]["n"] = len(D)
        print(seg, {kk: round(float(v), 4) for kk, v in res[seg].items()}, flush=True)
    json.dump(res, open(os.path.join(OUT, "r10_c2_roll.json"), "w"), indent=1, default=str)
    print(json.dumps(res, default=str))


if __name__ == "__main__":
    main()
