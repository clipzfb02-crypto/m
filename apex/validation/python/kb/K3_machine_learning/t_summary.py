"""K3: build the markdown result tables for the report from out/t1_*.json and out/t2_*.json (descriptive only)."""
import glob
import json
import os

import numpy as np

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
lines = []
P = lines.append
# ---------------- T1 ----------------
t1 = {os.path.basename(f)[3:-5]: json.load(open(f)) for f in sorted(glob.glob(os.path.join(OUT, "t1_*.json")))}
order = [k for k in ("NQL_1h", "ES_1h", "CL_1h", "BTC_1h", "NQL_5m") if k in t1]
P("### T1 clean reference (Test, base features only)\n")
P("| Dataset | bars | n_test (D) | GBM AUC D | LR AUC D | GBM ΔLL% D | LR ΔLL% D | GBM AUC V | LR AUC V | GBM ΔLL% V | LR ΔLL% V |")
P("|---|---|---|---|---|---|---|---|---|---|---|")
for k in order:
    r = t1[k]
    cD, cV = r["clean_D"], r["clean_V"]
    P(f"| {k} | {r['n_bars']} | {cD['GBM']['n_test']} | {cD['GBM']['auc']:.3f} | {cD['LR']['auc']:.3f} | {cD['GBM']['dll']:+.2f} | "
      f"{cD['LR']['dll']:+.2f} | {cV['GBM']['auc']:.3f} | {cV['LR']['auc']:.3f} | {cV['GBM']['dll']:+.2f} | {cV['LR']['dll']:+.2f} |")
P("")
traps = ["L2_pivot", "L3_htf", "L4_hmm_smooth_D", "L4_hmm_fullfit_D", "L4_hmm_smooth_V", "L4_hmm_fullfit_V", "L5_prank",
         "L8_nopurge", "L9_timing"]
P("### T1 trap inflation: AUC(leaky) − AUC(clean) on the same Test rows [95% day-block bootstrap CI]\n")
P("| Trap | model | " + " | ".join(order) + " |")
P("|---|---|" + "---|" * len(order))
for tr in traps:
    for m in ("GBM", "LR"):
        cells = []
        for k in order:
            v = t1[k]["traps"].get(tr, {}).get(m)
            cells.append("n/a" if v is None else f"{v['infl']:+.3f} [{v['lo']:+.3f}, {v['hi']:+.3f}] ({v['auc_clean']:.3f}→{v['auc_leak']:.3f})")
        P(f"| {tr} | {m} | " + " | ".join(cells) + " |")
cells = []
for k in order:
    v = t1[k]["traps"].get("L5b_scaler", {}).get("LR")
    cells.append("n/a" if v is None else f"{v['infl']:+.4f}")
P("| L5b scaler on train+test | LR | " + " | ".join(cells) + " |")
P("")
P("### T1 L1 CV protocol (mean fold AUC), L6 selection, L7 test reuse\n")
P("| Dataset | GBM SHUF | GBM BLK | GBM PBLK | LR SHUF | LR BLK | LR PBLK | L6 GBM leak/clean | L6 LR leak/clean | L7 best test1 → test2 (infl) | L7 median test2 |")
P("|---|---|---|---|---|---|---|---|---|---|---|")
for k in order:
    a = t1[k]["traps"]
    l1 = a.get("L1_cv", {})
    g = lambda s: f"{l1[s]['mean']:.3f}" if s in l1 else "n/a"  # noqa: E731
    l6 = a.get("L6_selection", {})
    l7 = a.get("L7_reuse")
    s7 = "n/a" if l7 is None else f"{l7['best_auc1']:.3f} → {l7['best_auc2']:.3f} ({l7['infl']:+.3f})"
    m7 = "n/a" if l7 is None else f"{l7['median_auc2']:.3f}"
    P(f"| {k} | {g('GBM_SHUF')} | {g('GBM_BLK')} | {g('GBM_PBLK')} | {g('LR_SHUF')} | {g('LR_BLK')} | {g('LR_PBLK')} | "
      f"{l6.get('GBM_leak', np.nan):.3f}/{l6.get('GBM_clean', np.nan):.3f} | {l6.get('LR_leak', np.nan):.3f}/{l6.get('LR_clean', np.nan):.3f} | {s7} | {m7} |")
P("")
# ---------------- T2 ----------------
t2 = {os.path.basename(f)[3:-5]: json.load(open(f)) for f in sorted(glob.glob(os.path.join(OUT, "t2_*.json")))}
o2 = [k for k in ("NQL_1h", "ES_1h", "YM_1h", "RTY_1h", "CL_1h", "BTC_1h", "NQL_15m", "NQL_5m", "NQ_5m", "ES_5m", "YM_5m",
                  "RTY_5m") if k in t2]
ma = ["HEUR0", "LR15F", "SGD-W", "SGD-0", "SGD-0H", "KNN-250", "KNN-1000", "KNN-4000", "KNN-16000"]
P("### T2 target a20: Test ΔLL % vs HEUR1 (positive = better) [95% CI]; calibration slope in brackets for the online learners\n")
P("| Dataset | n_test / days | HEUR1 LL | " + " | ".join(ma) + " |")
P("|---|---|---|" + "---|" * len(ma))
for k in o2:
    r = t2[k]["a20"]
    cells = []
    for m in ma:
        v = r["models"][m]
        sig = "**" if v["lo"] > 0 else ""
        cells.append(f"{sig}{v['dll']:+.2f}{sig} [{v['lo']:+.2f}, {v['hi']:+.2f}]")
    P(f"| {k} | {r['n_test']} / {r['test_days']} | {r['bench_ll']:.4f} | " + " | ".join(cells) + " |")
P("")
P("| Model | median ΔLL % | datasets ΔLL > 0 | datasets CI > 0 | datasets CI < 0 | median AUC | median calib. slope |")
P("|---|---|---|---|---|---|---|")
for m in ["HEUR1"] + ma:
    d = [t2[k]["a20"]["models"][m].get("dll", 0.0) for k in o2]
    lo = [t2[k]["a20"]["models"][m].get("lo", 0.0) for k in o2]
    hi = [t2[k]["a20"]["models"][m].get("hi", 0.0) for k in o2]
    au = [t2[k]["a20"]["models"][m]["auc"] for k in o2]
    sl = [t2[k]["a20"]["models"][m]["slope"] for k in o2]
    P(f"| {m} | {np.median(d):+.2f} | {sum(x > 0 for x in d)}/{len(o2)} | {sum(x > 0 for x in lo)}/{len(o2)} | "
      f"{sum(x < 0 for x in hi)}/{len(o2)} | {np.median(au):.3f} | {np.median(sl):.2f} |")
P("")
mb = ["LR15F", "SGD-0", "KNN-1000"]
P("### T2 target b20 (direction): Test ΔLL % vs CLIM [95% CI], p\n")
P("| Dataset | n_test | " + " | ".join(mb) + " |")
P("|---|---|" + "---|" * len(mb))
for k in o2:
    r = t2[k]["b20"]
    P(f"| {k} | {r['n_test']} | " + " | ".join(f"{r['models'][m]['dll']:+.2f} [{r['models'][m]['lo']:+.2f}, {r['models'][m]['hi']:+.2f}] p {r['models'][m]['p']:.3f}" for m in mb) + " |")
P("")
# P2 checks
e15 = {"NQL_1h": 4.77, "ES_1h": 4.12, "YM_1h": 6.37, "RTY_1h": 3.58, "CL_1h": -2.19, "BTC_1h": 3.87, "NQL_15m": 10.99,
       "NQL_5m": 5.65, "NQ_5m": 4.59, "ES_5m": 4.97, "YM_5m": 4.94, "RTY_5m": 5.00}
e15ll = {"NQL_1h": 0.6034, "ES_1h": 0.6325, "YM_1h": 0.6064, "RTY_1h": 0.6100, "CL_1h": 0.6151, "BTC_1h": 0.5895,
         "NQL_15m": 0.6174, "NQL_5m": 0.5851, "NQ_5m": 0.5887, "ES_5m": 0.5940, "YM_5m": 0.6094, "RTY_5m": 0.5907}
chk = {}
chk["P2.1"] = [(k, round(t2[k]["a20"]["bench_ll"] - e15ll[k], 4), round(t2[k]["a20"]["models"]["LR15F"]["dll"] - e15[k], 2)) for k in o2]
n = len(o2)
mdl = lambda k, m: t2[k]["a20"]["models"][m]["dll"]  # noqa: E731
llb = lambda k: t2[k]["a20"]["bench_ll"]  # noqa: E731
chk["P2.2 |SGD-W − LR15F| <= 0.5% of LL"] = sum(abs(mdl(k, "SGD-W") - mdl(k, "LR15F")) <= 0.5 for k in o2)
chk["P2.3 SGD-0 < LR15F"] = sum(mdl(k, "SGD-0") < mdl(k, "LR15F") for k in o2)
chk["P2.4 SGD-0H >= SGD-0"] = sum(mdl(k, "SGD-0H") >= mdl(k, "SGD-0") for k in o2)
chk["P2.5a KNN-16000 > KNN-250"] = sum(mdl(k, "KNN-16000") > mdl(k, "KNN-250") for k in o2)
chk["P2.5b every KNN-B < LR15F"] = sum(all(mdl(k, f"KNN-{B}") < mdl(k, "LR15F") for B in (250, 1000, 4000, 16000)) for k in o2)
chk["P2.5c KNN-250 < 0"] = sum(mdl(k, "KNN-250") < 0 for k in o2)
chk["P2.6 online b20 beats CLIM p<0.05 (count datasets)"] = sum(any(t2[k]["b20"]["models"][m]["dll"] > 0 and t2[k]["b20"]["models"][m]["p"] < 0.05 for m in ("SGD-0", "KNN-1000")) for k in o2)
chk["n_datasets"] = n
P("### T2 prediction checks\n")
P("```")
P(json.dumps(chk, indent=1))
P("```")
open(os.path.join(OUT, "tables.md"), "w").write("\n".join(lines))
print("\n".join(lines))
