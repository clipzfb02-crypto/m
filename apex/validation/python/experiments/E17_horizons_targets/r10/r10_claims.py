"""R10 check: recompute every headline range / count quoted in the E17 report (Parts B-D, summary) from
out/results_{dev,test}.json and out/decisions_{dev,test}.json. Prints a flat list; out/r10/claims.txt."""
import json
import os

import numpy as np

EXP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
O = os.path.join(EXP, "out")
R = json.load(open(os.path.join(O, "results_test.json")))
RD = json.load(open(os.path.join(O, "results_dev.json")))
D = json.load(open(os.path.join(O, "decisions_test.json")))
DD = json.load(open(os.path.join(O, "decisions_dev.json")))
CH = json.load(open(os.path.join(O, "dev_choices.json")))
F = ["1m", "5m", "15m", "1h"]
HS = [5, 10, 20, 40, 60, 80, 100, 120]
out = []


def p(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    out.append(s)


def rng(v):
    v = [x for x in v if x is not None and np.isfinite(x)]
    return f"[{min(v):.4f}, {max(v):.4f}] n={len(v)}"


# ---- T1 direction
for k in ("present", "present_literal"):
    p("dir", k, sum(bool(v[k]) for v in D["dir"].values()), "/", len(D["dir"]))
p("dir BSS all D2-D6", rng([v["bss"] for v in D["dir"].values()]))
p("dir BSS rule baselines D2-D5", rng([v["bss"] for kk, v in D["dir"].items() if "D6" not in kk]))
p("dir AUC all", rng([v["auc"] for v in D["dir"].values()]))
p("dir base rate H5", rng([R[f]["eval"]["dir"]["5"]["D1_clim"]["base"] for f in F]),
  "H120", rng([R[f]["eval"]["dir"]["120"]["D1_clim"]["base"] for f in F]))
p("dir PBO H60", [round(R[f]["pbo"]["dir_H60"]["pbo"], 3) for f in F])
p("D6 ECE 1h by H", [round(R["1h"]["eval"]["dir"][str(H)]["D6_logit"]["ece"], 3) for H in HS])
for f in F:
    c = R[f]["eval"]["dir"]["60"]["D6_logit"]
    p("D6 H60", f, round(c["bss"], 4), [round(x, 4) for x in c["bss_ci"]], "n", c["n"])
# ---- T2 liquidity
for k in ("present", "meaningful", "present_literal", "calibrated"):
    p("liq", k, sum(bool(v[k]) for v in D["liq"].values()), "/", len(D["liq"]))
for m in ("L1_brownian", "L2_surface", "L3_logit"):
    p("liq calibrated", m, sum(bool(v["calibrated"]) for kk, v in D["liq"].items() if m in kk), "/ 32")
p("L2 BSS H5", rng([R[f]["eval"]["liq"]["5"]["L2_surface"]["bss"] for f in F]),
  "H120", rng([R[f]["eval"]["liq"]["120"]["L2_surface"]["bss"] for f in F]))
p("L2 ECE all", rng([R[f]["eval"]["liq"][str(H)]["L2_surface"]["ece"] for f in F for H in HS]))
p("L2 AUC H5", rng([R[f]["eval"]["liq"]["5"]["L2_surface"]["auc"] for f in F]),
  "H120", rng([R[f]["eval"]["liq"]["120"]["L2_surface"]["auc"] for f in F]))
p("liq base H5", rng([R[f]["eval"]["liq"]["5"]["L2_surface"]["base"] for f in F]),
  "H60", rng([R[f]["eval"]["liq"]["60"]["L2_surface"]["base"] for f in F]),
  "H120", rng([R[f]["eval"]["liq"]["120"]["L2_surface"]["base"] for f in F]))
for f in F:
    c = R[f]["eval"]["liq"]["60"]["L2_surface"]
    p("L2 H60", f, round(c["bss"], 4), [round(x, 3) for x in c["bss_ci"]], "n", c["n"],
      "WF-dev", round(RD[f]["eval"]["liq"]["60"]["L2_surface"]["bss"], 3))
diffs = {f: [R[f]["eval"]["liq"][str(H)]["L3_logit"]["bss"] - R[f]["eval"]["liq"][str(H)]["L2_surface"]["bss"]
             for H in HS] for f in F}
p("L3-L2 BSS by fam (min,max)", {f: (round(min(v), 4), round(max(v), 4)) for f, v in diffs.items()})
p("L1 CITL H<=20", {f: [round(R[f]["eval"]["liq"][str(H)]["L1_brownian"]["citl"], 3) for H in (5, 10, 20)] for f in F})
p("L1 calibrated cells", sorted(kk for kk, v in D["liq"].items() if "L1" in kk and v["calibrated"]))
p("L1-L2 BSS H<=20", {f: [round(R[f]["eval"]["liq"][str(H)]["L1_brownian"]["bss"] -
                             R[f]["eval"]["liq"][str(H)]["L2_surface"]["bss"], 3) for H in (5, 10, 20)] for f in F})
# ---- T3 first passage
for k in ("present", "meaningful", "calibrated"):
    p("fp", k, sum(bool(v[k]) for v in D["fp"].values()), "/", len(D["fp"]))
p("fp not present/meaningful", sorted(kk for kk, v in D["fp"].items() if not v["meaningful"]))
p("F3 calibrated", sum(bool(v["calibrated"]) for kk, v in D["fp"].items() if "F3" in kk), "/32; not:",
  [(kk, round(v["citl"], 4), round(v["ece"], 4), v["slope"]) for kk, v in D["fp"].items() if "F3" in kk and not v["calibrated"]])
p("F3 BSS H5", rng([R[f]["eval"]["fp"]["5"]["F3_logit"]["bss"] for f in F]),
  "H120", rng([R[f]["eval"]["fp"]["120"]["F3_logit"]["bss"] for f in F]),
  "all", rng([R[f]["eval"]["fp"][str(H)]["F3_logit"]["bss"] for f in F for H in HS]))
p("F3 AUC H5", rng([R[f]["eval"]["fp"]["5"]["F3_logit"]["auc"] for f in F]),
  "H120", rng([R[f]["eval"]["fp"]["120"]["F3_logit"]["auc"] for f in F]))
p("F1 BSS H5", rng([R[f]["eval"]["fp"]["5"]["F1_martingale"]["bss"] for f in F]),
  "ECE H5", rng([R[f]["eval"]["fp"]["5"]["F1_martingale"]["ece"] for f in F]),
  "CITL H5", rng([R[f]["eval"]["fp"]["5"]["F1_martingale"]["citl"] for f in F]))
p("F1 calibrated cells", sorted(kk for kk, v in D["fp"].items() if "F1" in kk and v["calibrated"]))
p("F2 CITL H<=20", {f: [round(R[f]["eval"]["fp"][str(H)]["F2_brownian_race"]["citl"], 3) for H in (5, 10, 20)] for f in F})
p("F2-F3 BSS all", rng([R[f]["eval"]["fp"][str(H)]["F2_brownian_race"]["bss"] - R[f]["eval"]["fp"][str(H)]["F3_logit"]["bss"]
                        for f in F for H in HS]))
for f in F:
    c = R[f]["eval"]["fp"]["60"]["F3_logit"]
    p("F3 H60", f, round(c["bss"], 4), [round(x, 3) for x in c["bss_ci"]])
# ---- T4 magnitude
for k in ("present", "meaningful", "present_literal"):
    p("mag", k, sum(bool(v[k]) for v in D["mag"].values()), "/", len(D["mag"]))
p("mag meaningful cells", sorted(kk for kk, v in D["mag"].items() if v["meaningful"]))
p("mag present-not-meaningful", sorted(kk for kk, v in D["mag"].items() if v["present"] and not v["meaningful"]))
p("mag meaningful skill range", rng([v["skill"] for v in D["mag"].values() if v["meaningful"]]))
p("mag 1m G2/G3 skill", rng([v["skill"] for kk, v in D["mag"].items() if kk.startswith("1m|") and "G1" not in kk]))
p("G1 skill all", rng([v["skill"] for kk, v in D["mag"].items() if "G1" in kk]))
p("median |move| H5", rng([R[f]["eval"]["mag"]["5"]["median_abs_move_atr"] for f in F]),
  "H60", rng([R[f]["eval"]["mag"]["60"]["median_abs_move_atr"] for f in F]),
  "H120", rng([R[f]["eval"]["mag"]["120"]["median_abs_move_atr"] for f in F]))
for f, m in (("1h", "G2_terc"), ("15m", "G3_blended"), ("1m", "G2_terc"), ("5m", "G2_terc"), ("5m", "G3_blended")):
    for H in (60, 120):
        c = R[f]["eval"]["mag"][str(H)][m]
        p("mag", f, m, H, round(c["skill"], 4), [round(x, 4) for x in c["skill_ci"]], "n", R[f]["eval"]["mag"][str(H)]["n"])
# ---- T5 path
for k in ("present", "meaningful", "present_literal"):
    p("path", k, sum(bool(v[k]) for v in D["path"].values()), "/", len(D["path"]))
p("path min ratio", min((v["ratio"], kk) for kk, v in D["path"].items()))
for m in ("P1_OLS_raw", "P2_OLS_shrunk", "P3_Kalman_raw", "P4_Kalman_shrunk", "P5_regime_raw", "P6_regime_shrunk"):
    p("path ratio", m, rng([v["ratio"] for kk, v in D["path"].items() if m in kk]))
p("path PBO H60", [round(R[f]["pbo"]["path_H60"]["pbo"], 3) for f in F])
c = R["15m"]["eval"]["path"]["120"]["P3_Kalman_raw"]
p("15m P3 H120", c["pmae_ratio"], c["pmae_ci"])
for b in ("U0", "U3", "U4"):
    p("bands cal", b, {f: [H for H in HS if D["bands"][f"{f}|{H}|{b}"]["cal"]] for f in F})
    p("bands cal_path", b, {f: [H for H in HS if D["bands"][f"{f}|{H}|{b}"]["cal_path"]] for f in F})
p("whole path inside U3 H5", rng([D["bands"][f"{f}|5|U3"]["inside"] for f in F]),
  "H120", rng([D["bands"][f"{f}|120|U3"]["inside"] for f in F]))
# ---- T6 trade
p("trade net<0", sum(v["net"] < 0 for v in D["trade"].values()), "/", len(D["trade"]))
p("trade positive", sum(bool(v["positive"]) for v in D["trade"].values()))
p("trade gross CI lower > 0:", [kk for f in F for H in HS for kk in [f"{f}|{H}"]
                                if R[f]["eval"]["trade"][str(H)]["gross_R"][1][0] > 0])
p("trade gross CI upper < 0 count", sum(R[f]["eval"]["trade"][str(H)]["gross_R"][1][1] < 0 for f in F for H in HS))
p("DSR max", max((v["dsr"], k) for k, v in R["dsr_trade"].items()))
p("F3-as-win BSS H5", rng([R[f]["eval"]["trade"]["5"]["F3_as_win_prob"]["bss"] for f in F]),
  "ECE H5", rng([R[f]["eval"]["trade"]["5"]["F3_as_win_prob"]["ece"] for f in F]))
p("F3-as-win BSS H>=60", {H: rng([R[f]["eval"]["trade"][str(H)]["F3_as_win_prob"]["bss"] for f in F]) for H in (60, 80, 100, 120)})
p("F3-as-win BSS all", {f: [round(R[f]["eval"]["trade"][str(H)]["F3_as_win_prob"]["bss"], 3) for H in HS] for f in F})
p("share time-exit H5", [round(R[f]["eval"]["trade"]["5"]["share_time"], 3) for f in F])
p("fp success H60", rng([R[f]["eval"]["trade"]["60"]["fp_success_rate"] for f in F]),
  "P(net>0) H60", rng([R[f]["eval"]["trade"]["60"]["p_net_pos"] for f in F]))
for f in F:
    t = R[f]["eval"]["trade"]
    p("trade", f, "gross-net R gap by H", [round(t[str(H)]["gross_R"][0] - t[str(H)]["net_R"], 4) for H in HS])
    p("trade", f, "edge CI by H", [(H, round(t[str(H)]["edge_vs_random"], 3), [round(x, 3) for x in t[str(H)]["edge_ci"]])
                                   for H in HS])
    p("trade", f, "gross CI H60", [round(x, 3) for x in t["60"]["gross_R"][1]], "mirror H60", round(t["60"]["mirror_net_R"], 3),
      "random H60", round(t["60"]["random_net_R"], 3), "nonoverlap n H60", t["60"]["nonoverlap_n"])
# ---- transfer
for f in F:
    T = R[f]["transfer"]
    p("transfer", f, "L2 5->60 ece", round(T["L2"]["5->60"]["ece"], 3), "native", round(T["L2"]["60->60"]["ece"], 3),
      "F3", round(T["F3"]["5->60"]["ece"], 3), "D6", round(T["D6"]["5->60"]["ece"], 3), round(T["D6"]["60->60"]["ece"], 3),
      "U3 raw", round(T["U3band"]["5->60"]["cov_raw"], 3), "sqrt", round(T["U3band"]["5->60"]["cov_sqrt_rescaled"], 3),
      "terc", {k: round(v, 3) for k, v in T["U3band"]["5->60"]["cov_rescaled_terc"].items()})
    p("transfer", f, "L2 5->He ECE", [round(T["L2"][f"5->{H}"]["ece"], 3) for H in HS])
    p("transfer", f, "L2 5->10 BSS/ECE", round(T["L2"]["5->10"]["bss"], 3), round(T["L2"]["5->10"]["ece"], 3),
      "F3 5->10", round(T["F3"]["5->10"]["bss"], 3), round(T["F3"]["5->10"]["ece"], 3))
p("D6 ECE change 5->60 minus native", [round(R[f]["transfer"]["D6"]["5->60"]["ece"] - R[f]["transfer"]["D6"]["60->60"]["ece"], 3) for f in F])
# ---- invalidation
p("inval decision", {r: (v["withdraw"], v["withdraw_literal"], v["reanchor"], v["reanchor_families"]) for r, v in D["inval_decision"].items()})
p("inval dev decision", {r: (v["withdraw"], v["withdraw_families"], v["withdraw_literal"]) for r, v in DD["inval_decision"].items()})
sig = [(k, round(v["o1"], 3), round(v["o1_p"], 4)) for k, v in D["inval"].items() if v["o1_p"] is not None and v["o1_p"] < 0.05]
p("O1 sig (SE Holm)", sig)
p("O2 sig (SE Holm)", [(k, round(v["o2"], 3)) for k, v in D["inval"].items() if v["o2_p"] is not None and v["o2_p"] < 0.05])
p("O1 n tests", sum(1 for k in D["inval"] if "I5" not in k))
for H in (20, 60):
    rows = []
    for f in F:
        for r in ("I1_struct_break", "I2_opp_sweep_disp", "I3_vol_shock"):
            c = R[f]["eval"]["inval"][str(H)][r]
            rows.append((f, r[:2], round(c["O3_orig_cov"]["mean_f"], 3), round(c["O3_orig_cov"]["mean_nf"], 3),
                         round(c["O3_orig_cov"]["diff"], 3), round(c["O3_reanchored_cov"]["mean_f"], 3),
                         round(c["O3_reanchored_cov"]["mean_nf"], 3)))
    p("O3 H", H, rows)
    p("O3 diff range H", H, rng([x[4] for x in rows]), "orig fired cov range", rng([x[2] for x in rows]),
      "reanch fired range", rng([x[5] for x in rows]))
# ---- style choices
for f in F:
    p("style", f, "usable", CH[f]["usable"], "default", CH[f]["default"])
    p("style", f, "cost burden DEV by H", {H: {k: round(v, 4) for k, v in CH[f]["detail"][str(H)]["cost_burden"].items()} for H in (5, 10, 40, 60)})
    p("style", f, "fails", {H: [k for k in ("band_ok", "liq_cal_ok", "cost_ok", "neff_ok") if not CH[f]["detail"][str(H)][k]] for H in HS})
open(os.path.join(O, "r10", "claims.txt"), "w").write("\n".join(out) + "\n")
