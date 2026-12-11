"""R10 R10: size (false-positive rate) of the pre-registered inference on short Test windows.

A8 tests dLL with a moving (non-circular) day-block bootstrap, B = 1,000, p = 2 min(P(d* <= 0), P(d* >= 0)). With 16
Test days and 2-day blocks (CME 5m) the bootstrap has 8 effective blocks; percentile intervals from so few blocks are
known to be too narrow. Here the real per-day loss-difference sums of LR15 vs HEUR1 (a20 Test) of each dataset are
CENTRED (the null is true by construction: per-day sums s_i - c_i * mean), then each null replicate flips the sign of
every non-overlapping block of the centred sums at random (keeps the day-to-day heteroskedasticity and the block
dependence) and computes the A8 bootstrap p (same block length, same estimator, B = 1,000). The rejection rate at a
nominal 5 % (raw, before Holm) is reported per dataset, with a Wilson CI. Descriptive; no decision reads it.
"""
import math
import pickle
import sys

import numpy as np

sys.path.insert(0, "/home/user/m/apex/validation/python")
import apexstats as S  # noqa: E402

OUT = "/home/user/m/apex/validation/python/experiments/E15_ml_models/out"
DSS = ["NQL_1h", "ES_1h", "CL_1h", "NQL_15m", "NQ_5m", "ES_5m", "YM_5m", "RTY_5m"]
BPD = {"5m": 276, "15m": 92, "1h": 23}
NSIM = int(sys.argv[1]) if len(sys.argv) > 1 else 2000


def ll(y, p):
    p = np.clip(p, .005, .995)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


rng = np.random.default_rng(31)
for d in DSS:
    e = pickle.load(open(f"{OUT}/run_{d}.pkl", "rb"))["runs"]["a20"]["folds"]["test"]
    y = e["y"].astype(float)
    dv = ll(y, e["P"]["HEUR1"]) - ll(y, e["P"]["LR15"])
    u, inv = np.unique(e["sess"], return_inverse=True)
    nd = len(u)
    s = np.bincount(inv, weights=dv, minlength=nd)
    c = np.bincount(inv, minlength=nd).astype(float)
    s0 = s - c * s.sum() / c.sum()  # centred: the null holds exactly
    tf = d.split("_")[1]
    blk = math.ceil(20 / BPD[tf]) + 1
    bid = np.arange(nd) // blk
    nblk = bid.max() + 1
    rej = 0
    for k in range(NSIM):
        sg = rng.choice([-1.0, 1.0], size=nblk)[bid]
        sn = s0 * sg
        idx = S.moving_block_bootstrap_indices(nd, blk, 1000, rng)
        bs = sn[idx].sum(1) / c[idx].sum(1)
        p = min(1.0, 2 * min((bs <= 0).mean(), (bs >= 0).mean()))
        rej += p < 0.05
    lo, hi = S.wilson_ci(rej, NSIM)
    print(f"{d:8s} days {nd:4d} block {blk} blocks {nblk:3d}: rejection rate at nominal 5 % = {rej / NSIM:.3f} "
          f"[{lo:.3f}, {hi:.3f}] ({NSIM} null replicates)", flush=True)
