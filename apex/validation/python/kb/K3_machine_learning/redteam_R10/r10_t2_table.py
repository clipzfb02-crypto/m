"""R10: recompute the document's T2 summary (section 4 F, 8.3) directly from out/t2_*.json, independently of
t_summary.py. Usage: python -I r10_t2_table.py"""
import glob
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "out")
J = {os.path.basename(p)[3:-5]: json.load(open(p)) for p in sorted(glob.glob(os.path.join(OUT, "t2_*.json")))}
res = {"datasets": list(J)}
mods = ["HEUR0", "LR15F", "SGD-W", "SGD-0", "SGD-0H", "KNN-250", "KNN-1000", "KNN-4000", "KNN-16000"]
tab = {}
for m in mods:
    d = np.array([J[k]["a20"]["models"][m]["dll"] for k in J])
    lo = np.array([J[k]["a20"]["models"][m]["lo"] for k in J])
    hi = np.array([J[k]["a20"]["models"][m]["hi"] for k in J])
    tab[m] = dict(median_dll=float(np.median(d)), pos=int((d > 0).sum()), ci_pos=int((lo > 0).sum()),
                  ci_neg=int((hi < 0).sum()),
                  median_auc=float(np.median([J[k]["a20"]["models"][m]["auc"] for k in J])),
                  median_slope=float(np.median([J[k]["a20"]["models"][m]["slope"] for k in J])))
res["a20"] = tab
g = lambda m: np.array([J[k]["a20"]["models"][m]["dll"] for k in J])  # noqa: E731
res["P2.2_SGDW_vs_LR15F_within_0.5pp"] = int((np.abs(g("SGD-W") - g("LR15F")) <= 0.5).sum())
res["P2.2_SGDW_worse"] = int((g("SGD-W") < g("LR15F")).sum())
res["P2.3_SGD0_below_LR15F"] = int((g("SGD-0") < g("LR15F")).sum())
res["P2.4_SGD0H_ge_SGD0"] = int((g("SGD-0H") >= g("SGD-0")).sum())
res["P2.5"] = [int((g("KNN-16000") > g("KNN-250")).sum()),
               int(np.all([g(f"KNN-{B}") < g("LR15F") for B in (250, 1000, 4000, 16000)], axis=0).sum()),
               int((g("KNN-250") < 0).sum())]
mono = np.all([g("KNN-250") <= g("KNN-1000"), g("KNN-1000") <= g("KNN-4000"), g("KNN-4000") <= g("KNN-16000")], axis=0)
res["knn_monotone_datasets"] = int(mono.sum())
b = {}
for m in ("LR15F", "SGD-0", "KNN-1000"):
    d = {k: (round(J[k]["b20"]["models"][m]["dll"], 2), round(J[k]["b20"]["models"][m]["p"], 3)) for k in J}
    b[m] = dict(per_dataset=d, beat_clim_p05=sum(1 for v in d.values() if v[0] > 0 and v[1] < 0.05),
                worse_p05=sum(1 for v in d.values() if v[0] < 0 and v[1] < 0.05))
res["b20"] = b
json.dump(res, open(os.path.join(HERE, "out", "r10_t2_table.json"), "w"), indent=1)
print(json.dumps(res, indent=1))
