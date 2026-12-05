"""E15 descriptive extra (no decision depends on it; report section C17): target (a), H = 20, Test, split by level
kind. PD rows = PDH/PDL (the spec 28.2 "previous-high/low target model" population), SW rows = the nearest untaken
confirmed swing high/low. Per dataset: rows, touch rate, log loss of HEUR0 / HEUR1 / HEUR2 / LR15, and ΔLL % of
HEUR2 vs HEUR1 and of LR15 vs HEUR2 (positive = the second-named model is worse). Point estimates only.
Reads out/run_<ds>.pkl. Writes out/kind_split.md. Usage: python -I e15kind.py
"""
import os
import pickle
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e15data  # noqa: E402
import e15models as M  # noqa: E402

OUT = os.path.join(HERE, "out")


def ll(y, p):
    p = M.clipp(p)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


L = ["| Dataset | rows | n | touch rate | LL HEUR0 | LL HEUR1 | LL HEUR2 | LL LR15 | HEUR2 vs HEUR1 % | LR15 vs HEUR2 % |",
     "|---|---|---|---|---|---|---|---|---|---|"]
agg = {"PD": [], "SW": []}
for ds in e15data.DATASETS:
    f = os.path.join(OUT, f"run_{ds}.pkl")
    if not os.path.exists(f):
        continue
    ent = pickle.load(open(f, "rb"))["runs"]["a20"]["folds"]["test"]
    y = ent["y"].astype(float)
    for lab, msk in (("PD", ent["kind"] < 2), ("SW", ent["kind"] >= 2)):
        if msk.sum() < 30:
            continue
        v = {m: ll(y[msk], ent["P"][m][msk]) for m in ("HEUR0", "HEUR1", "HEUR2", "LR15")}
        d21 = 100 * (v["HEUR1"] - v["HEUR2"]) / v["HEUR1"]
        d152 = 100 * (v["HEUR2"] - v["LR15"]) / v["HEUR2"]
        agg[lab].append((d21, d152))
        L.append(f"| {ds} | {lab} | {int(msk.sum())} | {y[msk].mean():.3f} | {v['HEUR0']:.4f} | {v['HEUR1']:.4f} | "
                 f"{v['HEUR2']:.4f} | {v['LR15']:.4f} | {d21:+.2f} | {d152:+.2f} |")
L.append("")
for lab, a in agg.items():
    a = np.array(a)
    L.append(f"- {lab} rows: HEUR2 better than HEUR1 on {int((a[:, 0] > 0).sum())}/{len(a)} datasets "
             f"(median {np.median(a[:, 0]):+.2f} %); LR15 better than HEUR2 on {int((a[:, 1] > 0).sum())}/{len(a)} "
             f"(median {np.median(a[:, 1]):+.2f} %).")
with open(os.path.join(OUT, "kind_split.md"), "w") as fh:
    fh.write("\n".join(L))
print("\n".join(L))
