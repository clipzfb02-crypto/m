"""E17 summary: applies the pre-registered decision rules (A5-A7: Holm families, skill / calibration / transfer /
invalidation criteria) to out/results_<stage>.json and writes out/summary_<stage>.md and out/decisions_<stage>.json.
Usage: e17summ.py dev | test"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import apexstats as S  # noqa: E402

OUT = os.path.join(HERE, "out")
HS = [5, 10, 20, 40, 60, 80, 100, 120]
FAMS = ["1m", "5m", "15m", "1h"]
TGT = {"dir": (["D2_trend", "D3_mom", "D4_meanrev", "D5_bias", "D6_logit"], "D1_clim"),
       "liq": (["L1_brownian", "L2_surface", "L3_logit"], "L0_clim"),
       "fp": (["F1_martingale", "F2_brownian_race", "F3_logit"], "F0_clim")}
MAG = ["G1_brownian", "G2_terc", "G3_blended"]
PATH = ["P1_OLS_raw", "P2_OLS_shrunk", "P3_Kalman_raw", "P4_Kalman_shrunk", "P5_regime_raw", "P6_regime_shrunk"]
RULES = ["I1_struct_break", "I2_opp_sweep_disp", "I3_vol_shock", "I4_regime_change"]
EXPL = "I5_persistence_expl"


def f3(x, d=3):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "n/a"
    return f"{x:.{d}f}"


def fci(c, d=3):
    if c is None or c[0] is None:
        return "[n/a]"
    return f"[{c[0]:.{d}f}, {c[1]:.{d}f}]"


Z975 = 1.959963984540054


def p_se(stat, ci, two=False):
    """Part C deviation C1: p-value from the bootstrap SE (normal approximation), se = CI width / (2 * 1.96).
    The frozen percentile p has a floor of 1/(B+1) = 0.000999, which times any Holm multiplier >= 51 exceeds 0.05."""
    from scipy.stats import norm
    if ci is None or ci[0] is None or stat is None:
        return float("nan")
    se = (ci[1] - ci[0]) / (2 * Z975)
    if not se > 0:
        return float("nan")
    z = stat / se
    return float(2 * norm.sf(abs(z))) if two else float(norm.sf(z))


def ds_ok(per_bss, per_neff, thr=0.0):
    """> thr in >= 2/3 of the family's datasets with >= 30 independent windows."""
    el = [k for k, v in per_neff.items() if v is not None and v >= 30]
    if not el:
        return False, 0, 0
    pos = sum(1 for k in el if per_bss.get(k) is not None and per_bss[k] > thr)
    return pos >= np.ceil(2 * len(el) / 3), pos, len(el)


def main(stage):
    R = json.load(open(os.path.join(OUT, f"results_{stage}.json")))
    D = json.load(open(os.path.join(OUT, "results_dev.json"))) if stage == "test" else R
    fams = [f for f in FAMS if f in R]
    md = []
    dec = {}
    md.append(f"# E17 summary ({stage})\n")
    md.append("Datasets per family: " + "; ".join(f"{f}: {', '.join(R[f]['datasets'])}" for f in fams) + "\n")

    # ------------------------------------------------------------------ probability targets
    for key, (models, base) in TGT.items():
        rows = []
        for fam in fams:
            for H in HS:
                cell = R[fam]["eval"][key].get(str(H), {})
                for m in models:
                    if m in cell:
                        rows.append((fam, H, m, cell[m]))
        _, padj_lit = S.holm([r[3]["bss_p"] for r in rows])
        _, padj = S.holm([p_se(r[3]["bss"], r[3]["bss_ci"]) for r in rows])
        dec[key] = {}
        md.append(f"\n## {key}: skill vs {base} (Holm over {len(rows)} tests)\n")
        md.append("| fam | H | model | n | base rate | BSS | 95% CI | p_Holm(SE) | WF-dev BSS | ds>0 | LLS | AUC | ECE | CITL |"
                  " slope | present | meaningful | calibrated |")
        md.append("|" + "---|" * 18)
        for (fam, H, m, c), pa, pl in zip(rows, padj, padj_lit):
            dv = D[fam]["eval"][key].get(str(H), {}).get(m, {})
            dev_bss = dv.get("bss")
            okd, pos, nel = ds_ok(c.get("per_ds_bss", {}), c.get("per_ds_neff", {}))
            present = bool(pa < 0.05 and (dev_bss is not None and dev_bss > 0) and okd) if stage == "test" else None
            meaningful = bool(present and c["bss"] >= 0.01) if stage == "test" else None
            sl = c.get("slope")
            calib = bool(c["ece"] <= 0.05 and abs(c["citl"]) <= 0.03 and sl is not None and 0.8 <= sl <= 1.2)
            present_lit = bool(pl < 0.05 and (dev_bss is not None and dev_bss > 0) and okd) if stage == "test" else None
            dec[key][f"{fam}|{H}|{m}"] = dict(bss=c["bss"], p_holm=float(pa), p_holm_literal=float(pl),
                                             present_literal=present_lit, present=present, meaningful=meaningful,
                                             calibrated=calib, ece=c["ece"], citl=c["citl"], slope=sl, auc=c.get("auc"))
            md.append(f"| {fam} | {H} | {m} | {c['n']} | {f3(c['base'])} | {f3(c['bss'], 4)} | {fci(c['bss_ci'], 4)} | "
                      f"{f3(pa)} | {f3(dev_bss, 4)} | {pos}/{nel} | {f3(c['lls'], 4)} | {f3(c.get('auc'))} | "
                      f"{f3(c['ece'])} | {f3(c['citl'])} | {f3(sl, 2)} | {present} | {meaningful} | {calib} |")
        # calibration of the baseline itself
        md.append(f"\nBaseline {base} calibration (ECE = |mean p - mean y| for the constant; CITL):\n")
        md.append("| fam | " + " | ".join(f"H{H}" for H in HS) + " |")
        md.append("|---|" + "---|" * len(HS))
        for fam in fams:
            cells = []
            for H in HS:
                c = R[fam]["eval"][key].get(str(H), {}).get(base, {})
                if key == "dir":
                    cells.append(f"{f3(c.get('base'))}/{f3(c.get('ece'))}" if c else "n/a")
                else:
                    cells.append(f"{f3(c.get('base'))}/{f3(c.get('citl'))}" if c else "n/a")
            md.append(f"| {fam} | " + " | ".join(cells) + " |")

    # ------------------------------------------------------------------ magnitude
    rows = []
    for fam in fams:
        for H in HS:
            cell = R[fam]["eval"]["mag"][str(H)]
            for m in MAG:
                rows.append((fam, H, m, cell[m], cell))
    _, padj_lit = S.holm([r[3]["skill_p"] for r in rows])
    _, padj = S.holm([p_se(r[3]["skill"], r[3]["skill_ci"]) for r in rows])
    dec["mag"] = {}
    md.append(f"\n## mag: pinball skill vs G0 (Holm over {len(rows)})\n")
    md.append("| fam | H | model | n | med abs move (ATR) | skill | 95% CI | p_Holm | WF-dev skill | cov80 | cov80 terc L/M/H |"
              " q50 exceed | present | meaningful | band calibrated |")
    md.append("|" + "---|" * 15)
    for (fam, H, m, c, cell), pa, pl in zip(rows, padj, padj_lit):
        dv = D[fam]["eval"]["mag"][str(H)][m]["skill"]
        pdsk = c.get("per_ds_skill", {})
        neff = R[fam]["eval"]["dir"][str(H)]["D6_logit"]["per_ds_neff"]
        okd, pos, nel = ds_ok(pdsk, neff)
        present = bool(pa < 0.05 and dv > 0 and okd) if stage == "test" else None
        meaningful = bool(present and c["skill"] >= 0.02) if stage == "test" else None
        t = c["cov80_terc"]
        calib = bool(abs(c["cov80"] - 0.8) <= 0.05 and all(abs(v - 0.8) <= 0.08 for v in t.values()))
        dec["mag"][f"{fam}|{H}|{m}"] = dict(skill=c["skill"], p_holm=float(pa), p_holm_literal=float(pl),
                                           present_literal=bool(pl < 0.05 and dv > 0 and okd), present=present,
                                           meaningful=meaningful, calibrated=calib, cov80=c["cov80"])
        md.append(f"| {fam} | {H} | {m} | {cell['n']} | {f3(cell['median_abs_move_atr'], 2)} | {f3(c['skill'], 4)} | "
                  f"{fci(c['skill_ci'], 4)} | {f3(pa)} | {f3(dv, 4)} | {f3(c['cov80'])} | "
                  f"{f3(t['0'])}/{f3(t['1'])}/{f3(t['2'])} | {f3(c['exceed50'])} | {present} | {meaningful} | {calib} |")
    md.append("\nG0 (unconditional) coverage of [q10, q90] by tercile:\n")
    md.append("| fam | H | cov80 | terc L/M/H |")
    md.append("|---|---|---|---|")
    for fam in fams:
        for H in HS:
            c = R[fam]["eval"]["mag"][str(H)]["G0_clim"]
            t = c["cov80_terc"]
            md.append(f"| {fam} | {H} | {f3(c['cov80'])} | {f3(t['0'])}/{f3(t['1'])}/{f3(t['2'])} |")

    # ------------------------------------------------------------------ path
    rows = []
    for fam in fams:
        for H in HS:
            cell = R[fam]["eval"]["path"][str(H)]
            for m in PATH:
                rows.append((fam, H, m, cell[m], cell))
    _, padj_lit = S.holm([r[3]["p_better"] for r in rows])
    _, padj = S.holm([p_se(1 - r[3]["pmae_ratio"], r[3]["pmae_ci"]) for r in rows])
    dec["path"] = {}
    md.append(f"\n## path: PMAE ratio vs P0 zero-drift RW (Holm over {len(rows)}); < 1 = better than RW\n")
    md.append("| fam | H | model | RW PMAE (ATR) | PMAE ratio | 95% CI | p_Holm(better) | terminal MAE ratio | 95% CI | "
              "WF-dev ratio | per-ds ratio range | present | meaningful |")
    md.append("|" + "---|" * 13)
    for (fam, H, m, c, cell), pa, pl in zip(rows, padj, padj_lit):
        dv = D[fam]["eval"]["path"][str(H)][m]["pmae_ratio"]
        pd_ = c["per_ds_pmae_ratio"]
        neff = R[fam]["eval"]["dir"][str(H)]["D6_logit"]["per_ds_neff"]
        okd, pos, nel = ds_ok({k: 1 - v for k, v in pd_.items()}, neff)
        present = bool(pa < 0.05 and dv < 1 and okd) if stage == "test" else None
        meaningful = bool(present and c["pmae_ratio"] <= 0.98) if stage == "test" else None
        dec["path"][f"{fam}|{H}|{m}"] = dict(ratio=c["pmae_ratio"], ci=c["pmae_ci"], p_holm=float(pa),
                                            p_holm_literal=float(pl), present_literal=bool(pl < 0.05 and dv < 1 and okd),
                                            present=present, meaningful=meaningful, tmae_ratio=c["tmae_ratio"])
        rng = f"{min(pd_.values()):.3f}-{max(pd_.values()):.3f}" if pd_ else "n/a"
        md.append(f"| {fam} | {H} | {m} | {f3(cell['pmae_rw_atr'], 2)} | {f3(c['pmae_ratio'], 4)} | {fci(c['pmae_ci'], 4)} | "
                  f"{f3(pa)} | {f3(c['tmae_ratio'], 4)} | {fci(c['tmae_ci'], 4)} | {f3(dv, 4)} | {rng} | {present} | "
                  f"{meaningful} |")
    md.append("\n### bands (coverage of [q10, q90], nominal 0.80)\n")
    md.append("| fam | H | band | terminal cov | 95% CI | terminal terc L/M/H | path-mean cov | path-mean terc L/M/H | "
              "whole path inside | calibrated (terminal) |")
    md.append("|" + "---|" * 10)
    dec["bands"] = {}
    for fam in fams:
        for H in HS:
            for b in ("U0", "U3", "U4"):
                c = R[fam]["eval"]["bands"][str(H)][b]
                t = c["cov_terminal_terc"]
                tp = c["cov_path_mean_terc"]
                cal = bool(abs(c["cov_terminal"] - 0.8) <= 0.05 and all(abs(v - 0.8) <= 0.08 for v in t.values()))
                calp = bool(abs(c["cov_path_mean"] - 0.8) <= 0.05 and all(abs(v - 0.8) <= 0.08 for v in tp.values()))
                dec["bands"][f"{fam}|{H}|{b}"] = dict(cov=c["cov_terminal"], cal=cal, cov_path=c["cov_path_mean"],
                                                     cal_path=calp, inside=c["whole_path_inside"])
                md.append(f"| {fam} | {H} | {b} | {f3(c['cov_terminal'])} | {fci(c['cov_terminal_ci'])} | "
                          f"{f3(t['0'])}/{f3(t['1'])}/{f3(t['2'])} | {f3(c['cov_path_mean'])} | "
                          f"{f3(tp['0'])}/{f3(tp['1'])}/{f3(tp['2'])} | {f3(c['whole_path_inside'])} | {cal} |")

    # ------------------------------------------------------------------ trade
    md.append("\n## trade outcome (scenario as a trade)\n")
    md.append("| fam | H | n | invalid fill | gross R | net R | 95% CI | edge vs random | 95% CI | random net R | mirror net R | "
              "P(net>0) | target/stop/time | FP success | net ATR | cost burden (max ds) | non-overlap n | SR/trade | DSR |"
              " F3-as-win BSS | F3-as-win ECE | positive |")
    md.append("|" + "---|" * 22)
    dec["trade"] = {}
    for fam in fams:
        for H in HS:
            c = R[fam]["eval"]["trade"].get(str(H))
            if not c:
                continue
            dsr = R.get("dsr_trade", {}).get(f"{fam}_H{H}", {}).get("dsr") if stage == "test" else None
            pos_ = bool(c["net_R_ci"][0] > 0 and c["edge_ci"][0] > 0 and (dsr is not None and dsr > 0.95))
            dec["trade"][f"{fam}|{H}"] = dict(net=c["net_R"], ci=c["net_R_ci"], edge=c["edge_vs_random"],
                                             edge_ci=c["edge_ci"], dsr=dsr, positive=pos_, gross=c["gross_R"][0])
            cbm = max(c["cost_burden"].values()) if c["cost_burden"] else None
            w = c["F3_as_win_prob"]
            md.append(f"| {fam} | {H} | {c['n']} | {c['n_invalid_fill']} | {f3(c['gross_R'][0])} | {f3(c['net_R'])} | "
                      f"{fci(c['net_R_ci'])} | {f3(c['edge_vs_random'])} | {fci(c['edge_ci'])} | {f3(c['random_net_R'])} | "
                      f"{f3(c['mirror_net_R'])} | {f3(c['p_net_pos'])} | {f3(c['share_target'], 2)}/{f3(c['share_stop'], 2)}/"
                      f"{f3(c['share_time'], 2)} | {f3(c['fp_success_rate'])} | {f3(c['net_ATR'])} | {f3(cbm)} | "
                      f"{c['nonoverlap_n']} | {f3(c['nonoverlap_sr'], 4)} | {f3(dsr)} | {f3(w['bss'], 4)} | {f3(w['ece'])} | "
                      f"{pos_} |")
    md.append("\nCost burden per dataset (round-trip cost / median |C_{t+H} - C_t|):\n")
    md.append("| fam | dataset | " + " | ".join(f"H{H}" for H in HS) + " |")
    md.append("|---|---|" + "---|" * len(HS))
    for fam in fams:
        for nm in R[fam]["datasets"]:
            cells = [f3(R[fam]["eval"]["trade"].get(str(H), {}).get("cost_burden", {}).get(nm)) for H in HS]
            md.append(f"| {fam} | {nm} | " + " | ".join(cells) + " |")

    # ------------------------------------------------------------------ invalidation
    md.append("\n## invalidation (landmark j = H/4; fired - not fired)\n")
    for oc in ("O1_excess", "O2_signed_ret", "O3_orig_cov"):
        rows = []
        for fam in fams:
            for H in (20, 60, 120):
                for r in RULES:
                    c = R[fam]["eval"]["inval"][str(H)].get(r, {})
                    if c.get("skipped") or oc not in c:
                        continue
                    rows.append((fam, H, r, c))
        _, padj_lit = S.holm([r[3][oc]["p2"] for r in rows])
        _, padj = S.holm([p_se(r[3][oc]["diff"], r[3][oc]["ci"], two=True) for r in rows])
        for (fam, H, r, c), pa, pl in zip(rows, padj, padj_lit):
            c[oc]["p_holm"] = float(pa)
            c[oc]["p_holm_literal"] = float(pl)
    dec["inval"] = {}
    md.append("| fam | H | rule | n pend | fire rate | raw reach f/nf | O1 excess diff | 95% CI | p_Holm | O2 ret diff (ATR) | "
              "95% CI | p_Holm | O3 orig-band cov f/nf | diff CI | p_Holm | re-anchored cov f/nf |")
    md.append("|" + "---|" * 16)
    for fam in fams:
        for H in (20, 60, 120):
            dH = R[fam]["eval"]["inval"][str(H)]
            for r in RULES + [EXPL]:
                c = dH.get(r, {})
                if c.get("skipped") or "O1_excess" not in c:
                    md.append(f"| {fam} | {H} | {r} | {dH['n_pending']} | {f3(c.get('fire_rate'))} | skipped (<20 fired) |"
                              + " |" * 10)
                    continue
                o1, o2, o3, rr, ra = c["O1_excess"], c["O2_signed_ret"], c["O3_orig_cov"], c["O1_raw_reach"], \
                    c["O3_reanchored_cov"]
                md.append(f"| {fam} | {H} | {r} | {dH['n_pending']} | {f3(c['fire_rate'])} | {f3(rr['mean_f'])}/"
                          f"{f3(rr['mean_nf'])} | {f3(o1['diff'], 4)} | {fci(o1['ci'], 4)} | {f3(o1.get('p_holm'))} | "
                          f"{f3(o2['diff'], 4)} | {fci(o2['ci'], 4)} | {f3(o2.get('p_holm'))} | {f3(o3['mean_f'])}/"
                          f"{f3(o3['mean_nf'])} | {fci(o3['ci'])} | {f3(o3.get('p_holm'))} | {f3(ra['mean_f'])}/"
                          f"{f3(ra['mean_nf'])} |")
                dec["inval"][f"{fam}|{H}|{r}"] = dict(fire=c["fire_rate"], o1=o1["diff"], o1_ci=o1["ci"],
                                                     o1_p_lit=o1.get("p_holm_literal"), o2_p_lit=o2.get("p_holm_literal"),
                                                     o1_p=o1.get("p_holm"), o2=o2["diff"], o2_ci=o2["ci"],
                                                     o2_p=o2.get("p_holm"), o3=o3["diff"], o3_ci=o3["ci"],
                                                     o3_p=o3.get("p_holm"), reanch=ra["diff"])
    md.append("\nDecision at H = 60 (A6): withdraw if O1 or O2 diff < 0 with p_Holm < 0.05 in >= 2 families; "
              "re-anchor if O3 original-band coverage is >= 5 pp lower when fired with CI excluding 0 in >= 2 families.\n")
    dec["inval_decision"] = {}
    for r in RULES:
        w = []
        ra = []
        for fam in fams:
            c = dec["inval"].get(f"{fam}|60|{r}")
            if not c:
                continue
            if (c["o1"] < 0 and c["o1_p"] is not None and c["o1_p"] < 0.05) or \
                    (c["o2"] < 0 and c["o2_p"] is not None and c["o2_p"] < 0.05):
                w.append(fam)
            if c["o3"] <= -0.05 and c["o3_ci"][1] < 0:
                ra.append(fam)
        wl = [fam for fam in fams if (c := dec["inval"].get(f"{fam}|60|{r}")) and (
            (c["o1"] < 0 and c["o1_p_lit"] is not None and c["o1_p_lit"] < 0.05) or
            (c["o2"] < 0 and c["o2_p_lit"] is not None and c["o2_p_lit"] < 0.05))]
        dec["inval_decision"][r] = dict(withdraw_families=w, withdraw=len(w) >= 2, reanchor_families=ra,
                                        reanchor=len(ra) >= 2, withdraw_families_literal=wl,
                                        withdraw_literal=len(wl) >= 2)
        md.append(f"- {r}: withdraw families {w} -> {len(w) >= 2}; re-anchor families {ra} -> {len(ra) >= 2}")

    # ------------------------------------------------------------------ transfer, PBO, DSR (test only)
    if stage == "test":
        md.append("\n## transfer (fit at Hf, evaluate at He, TEST)\n")
        dec["transfer"] = {}
        for fam in fams:
            T = R[fam]["transfer"]
            md.append(f"\n### {fam}\n")
            md.append("| model | Hf->He | n | ECE | CITL | slope | BSS vs native clim | native ECE at He | native BSS |")
            md.append("|---|---|---|---|---|---|---|---|---|")
            for key in ("L2", "F3", "D6"):
                for Hf, He in ((5, 60), (5, 120), (5, 20), (60, 5), (20, 60), (60, 60), (5, 5)):
                    c = T[key].get(f"{Hf}->{He}")
                    nat = T[key].get(f"{He}->{He}")
                    if not c:
                        continue
                    md.append(f"| {key} | {Hf}->{He} | {c['n']} | {f3(c['ece'])} | {f3(c['citl'])} | {f3(c['slope'], 2)} | "
                              f"{f3(c['bss'], 4)} | {f3(nat['ece'] if nat else None)} | {f3(nat['bss'] if nat else None, 4)} |")
                c = T[key].get("5->60")
                nat = T[key].get("60->60")
                if c and nat:
                    dang = bool(c["ece"] >= 2 * nat["ece"] and c["ece"] >= nat["ece"] + 0.03)
                    dec["transfer"][f"{fam}|{key}"] = dict(ece_5to60=c["ece"], ece_native60=nat["ece"],
                                                          citl_5to60=c["citl"], bss_5to60=c["bss"],
                                                          bss_native60=nat["bss"], danger=dang)
            md.append("\n| band | Hf->He | n | cov raw | cov sqrt-rescaled | rescaled terc L/M/H |")
            md.append("|---|---|---|---|---|---|")
            for Hf, He in ((5, 60), (5, 120), (5, 20), (20, 60), (60, 5), (60, 60), (5, 5)):
                c = T["U3band"].get(f"{Hf}->{He}")
                if not c:
                    continue
                t = c["cov_rescaled_terc"]
                md.append(f"| U3 | {Hf}->{He} | {c['n']} | {f3(c['cov_raw'])} | {f3(c['cov_sqrt_rescaled'])} | "
                          f"{f3(t['0'])}/{f3(t['1'])}/{f3(t['2'])} |")
            c = T["U3band"].get("5->60")
            if c:
                dec["transfer"][f"{fam}|U3band"] = dict(cov_raw=c["cov_raw"], cov_resc=c["cov_sqrt_rescaled"],
                                                       danger_raw=bool(abs(c["cov_raw"] - 0.8) >= 0.10),
                                                       danger_resc=bool(abs(c["cov_sqrt_rescaled"] - 0.8) >= 0.10))
            # full Hf=5 row
            md.append("\nFull row Hf = 5 (ECE by He) and native diagonal:\n")
            md.append("| model | " + " | ".join(f"He{H}" for H in HS) + " |")
            md.append("|---|" + "---|" * len(HS))
            for key in ("L2", "F3", "D6"):
                md.append(f"| {key} 5->He ECE | " + " | ".join(f3(T[key].get(f"5->{H}", {}).get("ece")) for H in HS) + " |")
                md.append(f"| {key} 5->He CITL | " + " | ".join(f3(T[key].get(f"5->{H}", {}).get("citl")) for H in HS) + " |")
                md.append(f"| {key} native ECE | " + " | ".join(f3(T[key].get(f"{H}->{H}", {}).get("ece")) for H in HS) + " |")
            md.append("| U3 5->He cov raw | " + " | ".join(f3(T["U3band"].get(f"5->{H}", {}).get("cov_raw")) for H in HS) + " |")
            md.append("| U3 5->He cov sqrt | " + " | ".join(f3(T["U3band"].get(f"5->{H}", {}).get("cov_sqrt_rescaled"))
                                                        for H in HS) + " |")
        md.append("\n## PBO (CSCV, 16 blocks, days as rows, all OOS rows)\n")
        for fam in fams:
            md.append(f"- {fam}: path H60 {R[fam]['pbo'].get('path_H60')}; dir H60 {R[fam]['pbo'].get('dir_H60')}")
    with open(os.path.join(OUT, f"summary_{stage}.md"), "w") as fh:
        fh.write("\n".join(md) + "\n")
    with open(os.path.join(OUT, f"decisions_{stage}.json"), "w") as fh:
        json.dump(dec, fh, indent=1, default=lambda o: None)
    print("written", len(md), "lines")


if __name__ == "__main__":
    main(sys.argv[1])
