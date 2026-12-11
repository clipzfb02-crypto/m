"""R10 (1): re-run the unchanged E16 pipeline (e16run.run) for the given datasets into out/r10/rerun/ and compare every
column of the dev and TEST event tables with the stored out/events_<ds>[_TEST].pkl (bit-for-bit, NaN = NaN).
Usage: python r10_rerun.py ES_1h CL_15m RTY_5m NQL_1h CL_1h BTC_1h NQL_15m"""
import os
import sys

import numpy as np
import pandas as pd

from r10_common import OUT, R10OUT
import e16data  # noqa: E402
import e16run  # noqa: E402

NEW = os.path.join(R10OUT, "rerun")
os.makedirs(NEW, exist_ok=True)
e16data.OUT = NEW
e16run.OUT = NEW

for nm in sys.argv[1:]:
    e16run.run(nm)
    for suf in ("", "_TEST"):
        a = pd.read_pickle(f"{OUT}/events_{nm}{suf}.pkl")
        b = pd.read_pickle(f"{NEW}/events_{nm}{suf}.pkl")
        bad = []
        for col in a.columns:
            x, y = a[col].values, b[col].values
            same = np.array_equal(x, y, equal_nan=True) if x.dtype.kind in "fc" else pd.Series(x).equals(pd.Series(y))
            if not same:
                bad.append(col)
        print(f"{nm}{suf}: rows {len(a)} vs {len(b)}, columns identical {list(a.columns) == list(b.columns)}, "
              f"mismatching columns {bad}", flush=True)
