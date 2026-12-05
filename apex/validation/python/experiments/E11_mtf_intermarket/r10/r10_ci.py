"""R10: dependence-robust CIs for every raw hit rate the E11 report shows with an iid Wilson interval.

* Section 5.2 (pre-registered 'Wilson CIs on raw hit rates'): chart bars carry overlapping 12-/24-bar outcomes and
  persistent states, so the Wilson interval treats ~n dependent bars as independent. Recompute each OOS ALIGNED and
  OPPOSED hit rate with E11's own block bootstrap (calendar weeks DAY, days SCALP; one block for all datasets).
* Section 7.6 (C6 raw OOS rates, SMT vs joint): one chart sweep appears once per sister (ES/NQ, ES/YM, ES/RTY), and
  sweeps cluster by day. Recompute with an asset-class x UTC-day cluster bootstrap, plus the SMT - joint difference.
Outputs r10/out/r10_ci.json.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, EXP)
sys.argv = [sys.argv[0]]
import e11_mtf as M  # noqa: E402
import e11_c6 as C6  # noqa: E402

OUT = os.path.join(HERE, "out")


def main():
    res = {"5.2": {}, "7.6": {}}
    for hn in ("DAY", "SCALP"):
        F = pd.read_pickle(f"{EXP}/out/frames_{hn}_L3.pkl")
        for on, D in (("DIR", M.dir_rows(F, 12)), ("DOL", M.dol_rows(F)[0])):
            for lv in ("ALIGNED", "OPPOSED"):
                q = D[(D.seg == "OOS") & (D.lvl == lv)]
                k, n = int(q.hit.sum()), len(q)
                w = M.wilson(k, n)
                b = M.boot_diff(q.blk.to_numpy(), q.hit.to_numpy(), np.ones(n, bool))
                res["5.2"][f"{hn}-{on} {lv}"] = dict(n=n, hit=100 * k / n, wilson=[100 * w[0], 100 * w[1]],
                                                     block=[100 * b["lo"], 100 * b["hi"]], blocks=b["blocks"],
                                                     ratio=(b["hi"] - b["lo"]) / (w[1] - w[0]))
                print(hn, on, lv, {kk: (round(v, 2) if isinstance(v, float) else v) for kk, v in res["5.2"][f"{hn}-{on} {lv}"].items()},
                      flush=True)
    P = C6.prep(C6.FILES["L3H12_g1"])
    for key, y in C6.OUTC.items():
        D = P.dropna(subset=[y])
        O = D[D.seg == "OOS"]
        cl, inv = np.unique(O.clu.to_numpy(), return_inverse=True)
        yy = O[y].to_numpy(float); sm = (O.typ == "smt").to_numpy()
        S1 = np.bincount(inv, weights=yy * sm, minlength=len(cl)); N1 = np.bincount(inv, weights=sm, minlength=len(cl))
        S0 = np.bincount(inv, weights=yy * ~sm, minlength=len(cl)); N0 = np.bincount(inv, weights=~sm, minlength=len(cl))
        rng = np.random.default_rng(11)
        bs = []
        for _ in range(2000):
            w = np.bincount(rng.integers(0, len(cl), len(cl)), minlength=len(cl))
            bs.append(((w @ S1) / (w @ N1), (w @ S0) / (w @ N0)))
        bs = np.array(bs)
        r = dict(G=int(len(cl)), smt=100 * S1.sum() / N1.sum(), joint=100 * S0.sum() / N0.sum(),
                 smt_cluster=list(100 * np.percentile(bs[:, 0], [2.5, 97.5])),
                 joint_cluster=list(100 * np.percentile(bs[:, 1], [2.5, 97.5])),
                 diff=100 * (S1.sum() / N1.sum() - S0.sum() / N0.sum()),
                 diff_cluster=list(100 * np.percentile(bs[:, 0] - bs[:, 1], [2.5, 97.5])),
                 smt_wilson=list(100 * np.array(C6.wilson(int(S1.sum()), int(N1.sum())))),
                 joint_wilson=list(100 * np.array(C6.wilson(int(S0.sum()), int(N0.sum())))),
                 chart_sweeps_unique=int(O.drop_duplicates(["tf", "day", "side", "exA", "cls", y]).shape[0]),
                 n_events=int(len(O)))
        res["7.6"][key] = r
        print(key, {kk: (np.round(v, 2).tolist() if isinstance(v, (list, float)) else v) for kk, v in r.items()}, flush=True)
    json.dump(res, open(os.path.join(OUT, "r10_ci.json"), "w"), indent=1, default=float)
    print("done")


if __name__ == "__main__":
    main()
