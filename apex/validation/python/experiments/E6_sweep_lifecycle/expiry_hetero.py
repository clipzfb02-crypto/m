# Heterogeneity check for A.4-6(a): reach edge (H = 20, 0.25-4 ATR) by level age in trading days, per dataset,
# IS and OOS, with a per-dataset day-block bootstrap. Also splits the age-0 bucket by source (session/PD vs swing).
import json, pickle, sys
import numpy as np, pandas as pd
import e6lib as L
from analyze import Boot, ratio, S_lookup, AGE_DAYS

res = {}
for tf in (sys.argv[1:] or L.TFS):
    res[tf] = {}
    for nm in L.DATASETS[tf]:
        o = pickle.load(open(L.OUT + f"obj_{nm}_{tf}.pkl", "rb"))
        B = Boot(np.unique(o["bars"]["dates"]), 1 if tf == "5m" else 2, nrep=500, seed=1)
        sm = o["sm"]
        r = {}
        for spl, sp in (("IS", 0), ("OOS", 1)):
            m = (sm.split.values == sp) & (sm.d.values >= 0.25) & (sm.d.values <= 4.0) & (sm.r20.values >= 0)
            s = sm[m]
            edge = s.r20.values - S_lookup(o, sp, 20, s.d.values.astype(float))
            row = []
            for lo, hi, lab in AGE_DAYS:
                mm = (s.age_days.values >= lo) & (s.age_days.values <= hi)
                if mm.sum() < 50:
                    row.append((lab, int(mm.sum()), None, None)); continue
                e, eb = ratio(B, s.date.values[mm], edge[mm], np.ones(mm.sum()))
                row.append((lab, int(mm.sum()), round(100 * e, 1), [round(100 * x, 1) for x in L.pci(eb)]))
            # age-0 by source group: sessions (3-5), prior day/week (6-7), swings (0-2)
            src = {}
            for gname, codes in (("session", (3, 4, 5)), ("PD_PW", (6, 7)), ("swing", (0, 1, 2))):
                mm = (s.age_days.values == 0) & np.isin(s.src.values, codes)
                if mm.sum() >= 50:
                    e, eb = ratio(B, s.date.values[mm], edge[mm], np.ones(mm.sum()))
                    src[gname] = (int(mm.sum()), round(100 * e, 1), [round(100 * x, 1) for x in L.pci(eb)])
            r[spl] = {"by_age": row, "age0_by_src": src}
        res[tf][nm] = r
        print(tf, nm, json.dumps(r), flush=True)
json.dump(res, open(L.OUT + f"expiry_hetero_{'_'.join(res)}.json", "w"), indent=1)
