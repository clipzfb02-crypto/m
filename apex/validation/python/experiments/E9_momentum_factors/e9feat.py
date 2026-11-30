"""E9 stage F: load each dataset, compute the A2 features, factors' inputs, regimes and outcomes, save to out/.

usage: python -I e9feat.py [names...]     (default: all 15 datasets, plus the as-registered variants '<name>@reg'
                                           of the repaired datasets)
Writes out/feat_<name>.npz and out/data_log_<name>.json. No outcome statistic is computed here.
"""
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e9lib as L  # noqa: E402


def build(name):
    t0 = time.time()
    base, _, tag = name.partition("@")
    d, info = L.load(base, repair=(tag != "reg"))
    f = L.features(d)
    n = len(d)
    out = {k: np.asarray(v) for k, v in f.items() if isinstance(v, np.ndarray) and len(v) == n}
    for k in L.DIR_FEATS + ["dol"]:
        out["n_" + k] = L.norm(f[k])
    for H in (20, 60):
        out[f"y{H}"] = L.outcome(f, H)
        out[f"ycont{H}"] = f["sgn20"] * out[f"y{H}"]
        out[f"ok{H}"] = L.fwd_ok(d.splice.values, H)
    out["y20o"] = L.outcome(f, 20, entry="open")
    out["splice"] = d.splice.values.astype(bool)
    out["t_ns"] = d.ts_et.values.astype("datetime64[ns]").astype(np.int64)
    np.savez_compressed(os.path.join(L.OUT, f"feat_{name}.npz"), **out)
    info["vwap_eqw_frac"] = f["vwap_eqw_frac"]
    info["seconds"] = round(time.time() - t0, 1)
    info["log"] = [[str(x) for x in r] for r in info["log"]]
    with open(os.path.join(L.OUT, f"data_log_{name}.json"), "w") as fh:
        json.dump(info, fh, indent=1, default=str)
    print(name, n, info["start"], info["end"], info["seconds"], "s", flush=True)
    for r in info["log"]:
        print("   ", r, flush=True)


if __name__ == "__main__":
    names = sys.argv[1:] or (L.DATASETS + [x + "@reg" for x in L.REPAIRED])
    for nm in names:
        build(nm)
