"""K3 T1: point-estimate table over all five datasets (descriptive). Uses out/t1_<ds>.json when present; otherwise the
values printed by the deterministic run logs (out/log_t1_*.txt, including the interrupted first run). Marks the source."""
import ast
import glob
import json
import os
import re

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
DS = ["NQL_1h", "ES_1h", "CL_1h", "BTC_1h", "NQL_5m"]
TR = ["L2_pivot", "L3_htf", "L4_hmm_smooth_D", "L4_hmm_fullfit_D", "L4_hmm_smooth_V", "L4_hmm_fullfit_V", "L5_prank",
      "L8_nopurge", "L9_timing"]
val, src = {d: {} for d in DS}, {}
for d in DS:
    f = os.path.join(OUT, f"t1_{d}.json")
    if os.path.exists(f):
        r = json.load(open(f))
        for t in TR:
            val[d][t] = {m: (v["auc_clean"], v["auc_leak"], v["infl"]) for m, v in r["traps"][t].items()}
        l1 = r["traps"]["L1_cv"]
        val[d]["L1"] = {k: v["mean"] for k, v in l1.items()}
        val[d]["L6"] = r["traps"]["L6_selection"]
        val[d]["L7"] = r["traps"]["L7_reuse"]["infl"]
        val[d]["clean_D"] = {m: (v["auc"], v["dll"]) for m, v in r["clean_D"].items()}
        val[d]["clean_V"] = {m: (v["auc"], v["dll"]) for m, v in r["clean_V"].items()}
        src[d] = "json"
        continue
    src[d] = "log"
    for lf in sorted(glob.glob(os.path.join(OUT, "log_t1_*.txt"))):
        for line in open(lf):
            if not line.startswith(d + " "):
                continue
            m = re.match(rf"{d} (\S+) (\{{.*\}})", line)
            if m and m.group(1) in TR:
                val[d][m.group(1)] = ast.literal_eval(m.group(2))
            m = re.match(rf"{d} clean (D|V) (\{{.*\}})", line)
            if m:
                val[d]["clean_" + m.group(1)] = ast.literal_eval(m.group(2))
            m = re.match(rf"{d} (L1|L6|L7) (\{{.*\}})", line)
            if m:
                v = ast.literal_eval(m.group(2))
                val[d][m.group(1)] = v["infl"] if m.group(1) == "L7" else v
lines = ["| Trap (AUC leaky − clean) | model | " + " | ".join(f"{d} ({src[d]})" for d in DS) + " |",
         "|---|---|" + "---|" * len(DS)]
for t in TR:
    for mdl in ("GBM", "LR"):
        cells = [f"{val[d][t][mdl][2]:+.3f}" if t in val[d] else "n/a" for d in DS]
        lines.append(f"| {t} | {mdl} | " + " | ".join(cells) + " |")
for mdl in ("GBM", "LR"):
    cells = []
    for d in DS:
        l1 = val[d].get("L1")
        cells.append("n/a" if l1 is None else f"{l1[mdl + '_SHUF'] - l1[mdl + '_PBLK']:+.3f}")
    lines.append(f"| L1 SHUF − PBLK | {mdl} | " + " | ".join(cells) + " |")
for mdl in ("GBM", "LR"):
    cells = []
    for d in DS:
        l6 = val[d].get("L6")
        cells.append("n/a" if l6 is None else f"{l6[mdl + '_leak']:.3f} / {l6[mdl + '_clean']:.3f}")
    lines.append(f"| L6 AUC leak / clean | {mdl} | " + " | ".join(cells) + " |")
lines.append("| L7 best-of-50 test1 − test2 | GBM | " + " | ".join(
    f"{val[d]['L7']:+.3f}" if "L7" in val[d] else "n/a (not reached)" for d in DS) + " |")
for tg in ("D", "V"):
    for mdl in ("GBM", "LR"):
        cells = []
        for d in DS:
            c = val[d].get("clean_" + tg)
            cells.append("n/a" if c is None else f"{c[mdl][0]:.3f} / {c[mdl][1]:+.2f}")
        lines.append(f"| clean {tg}: AUC / ΔLL% vs CLIM | {mdl} | " + " | ".join(cells) + " |")
txt = "\n".join(lines)
open(os.path.join(OUT, "t1_points.md"), "w").write(txt + "\n")
json.dump({"sources": src}, open(os.path.join(OUT, "t1_points_sources.json"), "w"))
print(txt)
