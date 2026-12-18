"""R10 check 7: H1.4 OOS bootstrap p at 20,000 resamples with three fresh seeds, using E10's own code (q1_volume_events, common.strat_boot).
Run: python3 -I r10_h14_seeds.py -> ../out/r10_h14_seeds.txt (stdout copied there)
"""
import sys
import numpy as np
sys.path.insert(0, "/home/user/m/apex/validation/python/experiments/E10_volume_vwap")
import common as C, q1_volume_events as Q1
name, d, _ = C.datasets("primary")[0]
d = Q1.add_vol_feats(d, False); E = Q1.events(d, 24); R = E[E.res.isin(["U", "D"])]
cut = tuple(np.nanpercentile(R[(R.split == "IS") & (R.cls == "REJECT")].rng.values, [100/3, 200/3]))
X = R[(R.cls == "REJECT") & (R.split == "OOS")]; x = X.vpct.values
g = np.where(x >= 0.8, 1, np.where(x <= 0.4, 0, -1)); m = (g >= 0) & ~np.isnan(x)
args = (X.e.values[m], g[m], np.digitize(X.rng.values[m], cut), X.blk.values[m])
for sd in (101, 202, 303):
    r = C.strat_boot(*args, n_boot=20000, seed=sd)
    print(f"seed {sd}: est {r[0]*100:+.2f} pp, p(20,000) {r[3]:.4f}, 9p {9*r[3]:.3f}, 4p-rank1 {4*r[3]:.3f}")
