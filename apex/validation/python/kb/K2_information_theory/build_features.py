"""Build and cache causal features + outcomes for all K2 datasets (out/feat_<ds>.pkl), plus a data/QC table."""
import json
import sys
import time

import numpy as np
import pandas as pd

import itlib as L

WARM = 600
qc = {}
names = sys.argv[1:] or L.DATASETS
for name in names:
    t0 = time.time()
    d, info = L.load(name)
    f = L.features(d)
    for H in (5, 20):
        R, frv = L.outcomes(d, H)
        f[f"R{H}"] = R; f[f"absR{H}"] = np.abs(R); f[f"frv{H}"] = frv
    f["ts"] = d.ts.values
    f = f.iloc[WARM:].reset_index(drop=True)
    f.to_pickle(f"{L.OUT}/feat_{name}.pkl")
    r = f.r.values
    qc[name] = dict(info, n_after_warm=len(f), zero_return_share=float(np.mean(r == 0)),
                    tie_share_mean=float(np.nanmean(f.ties)), pe3_mean=float(np.nanmean(f.pe3)),
                    pe3_sd=float(np.nanstd(f.pe3)), sampen_nan=float(np.mean(np.isnan(f.sampen))),
                    secs=round(time.time() - t0, 1))
    print(name, qc[name], flush=True)
old = {}
try:
    old = json.load(open(f"{L.OUT}/data_qc.json"))
except Exception:
    pass
old.update(qc)
json.dump(old, open(f"{L.OUT}/data_qc.json", "w"), indent=1, default=str)
