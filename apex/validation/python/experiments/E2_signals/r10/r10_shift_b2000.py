"""R10: circular-shift p with B = 2000 and two seeds for the three borderline primary tests (Monte-Carlo SE of p
~0.005). Writes out/r10/shift_b2000.txt."""
import json
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
E2 = os.path.dirname(HERE)
sys.path.insert(0, E2)
import e2data as D  # noqa: E402
import e2features as FE  # noqa: E402
import e2engine as E  # noqa: E402

H0 = 12


def onset_fast(state, F, meta, cb, lo, hi, H, start):
    o = F["o"]; atr = F["atr"]; d = np.sign(state)
    cand = np.flatnonzero((d[1:] != 0) & (d[1:] != d[:-1])) + 1
    cand = cand[(cand >= max(start, 1)) & (cand < hi)]
    out = []; free = start
    for t in cand:
        if t < free:
            continue
        e, x = t + 1, t + 1 + H
        if x >= hi:
            break
        if E.spans_bad(cb, e, x) or not (atr[t] > 0):
            continue
        ep, xp = o[e], o[x]
        out.append((d[t] * (xp - ep) - E.cost_rt(meta, ep, xp)) / ep)
        free = x
    return np.array(out)


rows = []
for d, v in [("NQ_1h", "C2_SWEEP_RECLAIM|BALANCED"), ("NQ_1h", "C2_SWEEP_RECLAIM|FAST"), ("YM_1h", "C1_STRUCT_MOM|FAST")]:
    df, meta = D.load(d); F = FE.compute_features(df); S = FE.all_states(F)[v]; cb = E.bad_prefix(df)
    n = len(df); i60 = int(0.6 * n)
    obs = onset_fast(S, F, meta, cb, i60, n, H0, i60 + H0).mean()
    ps = []
    for seed in (1, 2):
        rng = np.random.default_rng(seed)
        B = 2000; cnt = 0
        for lag in rng.integers(500, n - 500, B):
            r = onset_fast(np.roll(S, lag), F, meta, cb, i60, n, H0, i60 + H0)
            cnt += (len(r) > 0 and r.mean() >= obs)
        ps.append((cnt + 1) / (B + 1))
    rows.append(f"{d} {v}: circular-shift p (B=2000, seeds 1/2) = {ps[0]:.3f} / {ps[1]:.3f}")
    print(rows[-1], flush=True)
open(os.path.join(E2, "out", "r10", "shift_b2000.txt"), "w").write("\n".join(rows) + "\n")
