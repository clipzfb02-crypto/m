"""R10: share of non-finite feature cells in E15's rows that t2_online.py fills with Dev-period medians (an offline
statistic) before the 'pure on-chart' SGD-0 and the kNN learners see them. Usage: python -I r10_t2_nan.py"""
import json
import os
import pickle
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import t2_online as T2  # noqa: E402

out = {}
for ds in ["NQL_1h", "ES_1h", "YM_1h", "RTY_1h", "CL_1h", "BTC_1h", "NQL_15m", "NQL_5m", "NQ_5m", "ES_5m", "YM_5m",
           "RTY_5m"]:
    r = pickle.load(open(os.path.join(T2.E15OUT, f"rows15_{ds}.pkl"), "rb"))
    o = {}
    for tgt, feats in (("a20", T2.FA), ("b20", T2.FB)):
        X = r[tgt][feats].to_numpy(float)
        bad = ~np.isfinite(X)
        o[tgt] = dict(cell_share=float(bad.mean()), row_share=float(bad.any(1).mean()),
                      worst_feature=feats[int(bad.mean(0).argmax())], worst_share=float(bad.mean(0).max()))
    out[ds] = o
    print(ds, o, flush=True)
json.dump(out, open(os.path.join(HERE, "out", "r10_t2_nan.json"), "w"), indent=1)
