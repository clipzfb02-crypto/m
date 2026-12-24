"""R10: circular-shift permutation p (B = 500) for every one of the 64 primary tests with a positive observed
OOS mean (a negative mean cannot reach p < 0.05). Sensitivity check of P4's i.i.d. random-entry null.
Writes out/r10/shift_all.txt."""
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
from run_e2 import CANDS, H0  # noqa: E402

OUT = os.path.join(E2, "out")
rng = np.random.default_rng(777)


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


rows = []; allp = {}
for d in D.DATASETS:
    R = json.load(open(os.path.join(OUT, f"res_{d}.json")))["variants"]
    todo = [v for v in CANDS if R[f"{v}|H{H0}|onset"]["OOS"]["avg_bp"] > 0]
    if not todo:
        continue
    df, meta = D.load(d); F = FE.compute_features(df); S = FE.all_states(F); cb = E.bad_prefix(df)
    n = len(df); i60 = int(0.6 * n)
    for v in todo:
        m = R[f"{v}|H{H0}|onset"]["OOS"]
        obs = onset_fast(S[v], F, meta, cb, i60, n, H0, i60 + H0)
        assert len(obs) == m["n"]
        B = 500; cnt = 0
        for lag in rng.integers(500, n - 500, B):
            r = onset_fast(np.roll(S[v], lag), F, meta, cb, i60, n, H0, i60 + H0)
            cnt += (len(r) > 0 and r.mean() >= obs.mean())
        p = (cnt + 1) / (B + 1); allp[(d, v)] = p
        rows.append(f"{d:7s} {v:28s} n {m['n']:5d} mean {m['avg_bp']:7.2f} bp  iid p {m['rand_p']:.3f}  shift p {p:.3f}")
        print(rows[-1], flush=True)
pv = np.ones(64); keys = [(d, v) for d in D.DATASETS for v in CANDS]
for i, k in enumerate(keys):
    pv[i] = allp.get(k, 1.0)
bh = E.bh(pv, 0.10); ho = E.holm(pv, 0.05)
rows.append(f"tests with positive mean: {len(allp)}; shift p < 0.05: {int((pv < 0.05).sum())} of 64 (negative-mean tests counted as p = 1); "
            f"BH q=0.10 survivors: {int(bh.sum())}; Holm 0.05 survivors: {int(ho.sum())}")
print(rows[-1])
open(os.path.join(OUT, "r10", "shift_all.txt"), "w").write("\n".join(rows) + "\n")
