"""R10: confirm the few C3 state mismatches between the independent re-implementation and e2features are
floating-point ties at the 0.33 / 0.6 thresholds (the ATR cancels in dol only mathematically)."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e2data as D, e2features as FE  # noqa
from r10_indep import features, states  # noqa
for name in ["NQ_5m", "NQ_1h", "BTC_1h"]:
    df, _ = D.load(name)
    F0 = FE.compute_features(df); S0 = FE.all_states(F0)
    F1 = features(df); S1 = states(F1)
    for v in ["C3_DOL_DIR|FAST", "C3_DOL_DIR|BALANCED"]:
        idx = np.flatnonzero(S0[v] != S1[v])
        dist = np.min(np.abs(np.abs(F0["dol"][idx])[:, None] - np.array([0.33, 0.6])[None, :]), axis=1) if len(idx) else np.array([0.0])
        print(name, v, "mismatches", len(idx), "max |dol - nearest threshold|", float(dist.max()),
              "max |dol_ref - dol_indep| on all bars", float(np.nanmax(np.abs(F0["dol"] - F1["dol"]))))
