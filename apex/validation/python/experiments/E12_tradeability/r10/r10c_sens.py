"""R10 (2026-12-04): does each E12 sensitivity perturb what it claims? (P0, OOS, from out/p3/*.npz and results/p3_cells.csv)
 - stop-first vs shortest-path intrabar rule: how many exits change (only bars that touch stop and target can change);
 - complete-only: share of trades dropped (no DOL target);
 - repaired guard g2 vs registered g1: trades added/removed/changed;
 - LOW / STRESS cost: shift of mean R_net and of the TQ tercile cut points vs BASE.
usage: r10c_sens.py"""
import glob
import os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = pd.read_csv(os.path.join(HERE, "results", "p3_cells.csv"))
rows = []
for f in sorted(glob.glob(os.path.join(HERE, "out", "p3", "*.npz"))):
    tag = os.path.basename(f)[:-4]
    if tag.endswith("_g2"):
        continue
    Z = np.load(f)
    a, b = Z["sp|P0|OOS|tr"], Z["sf|P0|OOS|tr"]
    same_t = np.array_equal(a[:, 0], b[:, 0]) if len(a) == len(b) else False
    n_diff_exit = int(np.sum(~np.isclose(a[:, 3], b[:, 3]))) if same_t else -1
    no_tgt = float(np.mean(~np.isfinite(Z["sp|P0|OOS|D"])))
    r = dict(tag=tag, n_oos=len(a), sf_same_bars=same_t, sf_exits_changed=n_diff_exit, share_no_target=round(no_tgt, 4))
    g2 = f[:-4] + "_g2.npz"
    if os.path.exists(g2):
        Y = np.load(g2)["sp|P0|OOS|tr"]
        ta, ty = set(a[:, 0].astype(int)), set(Y[:, 0].astype(int))
        common = sorted(ta & ty)
        ia = {t: i for i, t in enumerate(a[:, 0].astype(int))}
        iy = {t: i for i, t in enumerate(Y[:, 0].astype(int))}
        ch = sum(1 for t in common if not np.isclose(a[ia[t], 3], Y[iy[t], 3]))
        r.update(g2_removed=len(ta - ty), g2_added=len(ty - ta), g2_exit_changed=ch)
    rows.append(r)
R = pd.DataFrame(rows)
pd.set_option("display.width", 220)
print(R.to_string(index=False))
c = P[(P.proxy == "P0")].pivot_table(index="dataset", columns="cfg", values="Rn_all")
q = P[(P.proxy == "P0")].pivot_table(index="dataset", columns="cfg", values="q1")
print("\nmean OOS R_net by cost scenario (P0) and the lower TQ cut point q1:")
print(pd.DataFrame({"Rn_LOW": c["LOW|sp|all|g1"], "Rn_BASE": c["BASE|sp|all|g1"], "Rn_STRESS": c["STRESS|sp|all|g1"],
                    "q1_LOW": q["LOW|sp|all|g1"], "q1_BASE": q["BASE|sp|all|g1"], "q1_STRESS": q["STRESS|sp|all|g1"]}).round(3).to_string())
