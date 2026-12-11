"""E15 descriptive extra (no decision depends on it; report section C12): what the 3-state Gaussian HMM learned.

For each dataset, the final (Dev-fitted) HMM: per state, the mean of the standardised log return and log range, the
self-transition probability (persistence) and the implied mean dwell 1/(1 - p_ii) in bars; plus the Test-period share
of bars whose filtered probability of that state is the largest. Reads out/analysis.pkl and out/run_<ds>.pkl.
Writes out/hmm_desc.md. Usage: python -I e15hmmdesc.py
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
A = pickle.load(open(os.path.join(OUT, "analysis.pkl"), "rb"))
L = ["| Dataset | state (low→high range) | mean z(log ret) | mean z(log range) | p_ii | mean dwell (bars) | Test share (argmax) |",
     "|---|---|---|---|---|---|---|"]
for ds in A["datasets"]:
    R = pickle.load(open(os.path.join(OUT, f"run_{ds}.pkl"), "rb"))
    hp = R["hmm"]["test"]
    d, meta = e15data.load(ds)
    o, h, l, c = (d[k].values.astype(float) for k in ("open", "high", "low", "close"))
    obs = M.hmm_obs(c, h, l, meta["tick"])
    T0 = int(np.floor(0.75 * len(d)))
    P, prm = M.hmm_filtered(obs, T0)  # deterministic (random_state 0): reproduces the runner's final-fit HMM
    same = np.allclose(np.array(prm["means"]), np.array(hp["means"]), atol=1e-6)
    print(ds, "refit reproduces the stored final-fit HMM:", same, flush=True)
    share = np.bincount(P[T0:].argmax(1), minlength=3) / max(1, len(P) - T0)
    A_ = np.array(hp["transmat"])
    for k in range(3):
        pii = A_[k, k]
        L.append(f"| {ds} | {k} | {hp['means'][k][0]:+.3f} | {hp['means'][k][1]:+.3f} | {pii:.3f} | "
                 f"{1 / max(1e-9, 1 - pii):.1f} | {share[k]:.2f} |")
    del R
with open(os.path.join(OUT, "hmm_desc.md"), "w") as fh:
    fh.write("\n".join(L))
print("\n".join(L))
