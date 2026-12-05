"""E17 compact report tables (horizon curves, transfer rows, invalidation, style defaults) generated from
out/results_test.json, out/results_dev.json, out/decisions_test.json and out/dev_choices.json, so that every number
in the report is copied from code output. Writes out/tables.md."""
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
HS = [5, 10, 20, 40, 60, 80, 100, 120]
FAMS = ["1m", "5m", "15m", "1h"]


def f(x, d=3):
    return "n/a" if x is None or (isinstance(x, float) and not np.isfinite(x)) else f"{x:.{d}f}"


def main():
    R = json.load(open(os.path.join(OUT, "results_test.json")))
    DV = json.load(open(os.path.join(OUT, "results_dev.json")))
    DEC = json.load(open(os.path.join(OUT, "decisions_test.json")))
    CH = json.load(open(os.path.join(OUT, "dev_choices.json")))
    md = []

    def curve(title, key, model, field_fn):
        md.append(f"\n#### {title}\n")
        md.append("| family | " + " | ".join(f"H={H}" for H in HS) + " |")
        md.append("|---|" + "---|" * len(HS))
        for fam in FAMS:
            cells = []
            for H in HS:
                c = R[fam]["eval"][key].get(str(H), {}).get(model)
                cells.append(field_fn(c, fam, H) if c else "n/a")
            md.append(f"| {fam} | " + " | ".join(cells) + " |")

    pb = lambda c, fam, H: f"{f(c['bss'])} / {f(c['ece'])}"  # noqa: E731
    md.append("### Horizon curves (TEST; cell = BSS vs climatology / ECE)\n")
    md.append("Base rates (TEST) of the liquidity and first-passage labels:\n")
    md.append("| family | label | " + " | ".join(f"H={H}" for H in HS) + " |")
    md.append("|---|---|" + "---|" * len(HS))
    for fam in FAMS:
        for key, m in (("liq", "L2_surface"), ("fp", "F3_logit"), ("dir", "D6_logit")):
            md.append(f"| {fam} | {key} | " + " | ".join(f(R[fam]["eval"][key][str(H)][m]["base"]) for H in HS) + " |")
    for key, m in (("dir", "D6_logit"), ("dir", "D3_mom"), ("dir", "D2_trend"), ("dir", "D4_meanrev"), ("dir", "D5_bias"),
                   ("liq", "L1_brownian"), ("liq", "L2_surface"), ("liq", "L3_logit"),
                   ("fp", "F1_martingale"), ("fp", "F2_brownian_race"), ("fp", "F3_logit")):
        curve(f"{key} · {m}", key, m, pb)
    md.append("\nAUC by H (TEST):\n")
    md.append("| family | model | " + " | ".join(f"H={H}" for H in HS) + " |")
    md.append("|---|---|" + "---|" * len(HS))
    for fam in FAMS:
        for key, m in (("dir", "D6_logit"), ("liq", "L2_surface"), ("fp", "F3_logit")):
            md.append(f"| {fam} | {m} | " + " | ".join(f(R[fam]["eval"][key][str(H)][m]["auc"]) for H in HS) + " |")
    md.append("\nCITL by H (TEST) for the horizon-scaled / horizon-blind analytic models and the fitted ones:\n")
    md.append("| family | model | " + " | ".join(f"H={H}" for H in HS) + " |")
    md.append("|---|---|" + "---|" * len(HS))
    for fam in FAMS:
        for key, m in (("liq", "L1_brownian"), ("liq", "L2_surface"), ("fp", "F1_martingale"), ("fp", "F2_brownian_race"),
                       ("fp", "F3_logit")):
            md.append(f"| {fam} | {m} | " + " | ".join(f(R[fam]["eval"][key][str(H)][m]["citl"]) for H in HS) + " |")

    md.append("\n#### magnitude · pinball skill vs G0 / [q10,q90] coverage (TEST)\n")
    md.append("| family | model | " + " | ".join(f"H={H}" for H in HS) + " |")
    md.append("|---|---|" + "---|" * len(HS))
    for fam in FAMS:
        for m in ("G0_clim", "G1_brownian", "G2_terc", "G3_blended"):
            md.append(f"| {fam} | {m} | " + " | ".join(
                f"{f(R[fam]['eval']['mag'][str(H)][m]['skill'])} / {f(R[fam]['eval']['mag'][str(H)][m]['cov80'])}"
                for H in HS) + " |")
    md.append("\nMedian |C_{t+H} - C_t| / ATR14_t (TEST):\n")
    md.append("| family | " + " | ".join(f"H={H}" for H in HS) + " |")
    md.append("|---|" + "---|" * len(HS))
    for fam in FAMS:
        md.append(f"| {fam} | " + " | ".join(f(R[fam]["eval"]["mag"][str(H)]["median_abs_move_atr"], 2) for H in HS) + " |")

    md.append("\n#### path · PMAE ratio vs zero-drift RW (TEST; < 1 = better) and RW PMAE in ATR\n")
    md.append("| family | method | " + " | ".join(f"H={H}" for H in HS) + " |")
    md.append("|---|---|" + "---|" * len(HS))
    for fam in FAMS:
        md.append(f"| {fam} | RW PMAE (ATR) | " + " | ".join(f(R[fam]["eval"]["path"][str(H)]["pmae_rw_atr"], 2) for H in HS) + " |")
        for m in ("P1_OLS_raw", "P2_OLS_shrunk", "P3_Kalman_raw", "P4_Kalman_shrunk", "P5_regime_raw", "P6_regime_shrunk"):
            md.append(f"| {fam} | {m} | " + " | ".join(f(R[fam]["eval"]["path"][str(H)][m]["pmae_ratio"], 4) for H in HS) + " |")
    md.append("\nBest path method per (family, H) with its 95% CI:\n")
    md.append("| family | " + " | ".join(f"H={H}" for H in HS) + " |")
    md.append("|---|" + "---|" * len(HS))
    for fam in FAMS:
        cells = []
        for H in HS:
            d = R[fam]["eval"]["path"][str(H)]
            ms = [k for k in d if k.startswith("P")]
            b = min(ms, key=lambda k: d[k]["pmae_ratio"])
            cells.append(f"{b.split('_')[0]} {f(d[b]['pmae_ratio'], 4)} [{f(d[b]['pmae_ci'][0], 4)}, {f(d[b]['pmae_ci'][1], 4)}]")
        md.append(f"| {fam} | " + " | ".join(cells) + " |")

    md.append("\n#### bands · terminal coverage of [q10, q90] (TEST, nominal 0.80) · min/max tercile · share of paths "
              "entirely inside\n")
    md.append("| family | band | " + " | ".join(f"H={H}" for H in HS) + " |")
    md.append("|---|---|" + "---|" * len(HS))
    for fam in FAMS:
        for b in ("U0", "U3", "U4"):
            cells = []
            for H in HS:
                c = R[fam]["eval"]["bands"][str(H)][b]
                t = list(c["cov_terminal_terc"].values())
                cells.append(f"{f(c['cov_terminal'])} ({f(min(t), 2)}-{f(max(t), 2)}) {f(c['whole_path_inside'], 2)}")
            md.append(f"| {fam} | {b} | " + " | ".join(cells) + " |")

    md.append("\n#### trade outcome (TEST): gross R / net R [95% CI] / edge vs matched random [95% CI]\n")
    md.append("| family | " + " | ".join(f"H={H}" for H in HS) + " |")
    md.append("|---|" + "---|" * len(HS))
    for fam in FAMS:
        cells = []
        for H in HS:
            c = R[fam]["eval"]["trade"].get(str(H))
            cells.append("n/a" if not c else f"{f(c['gross_R'][0])} / {f(c['net_R'])} [{f(c['net_R_ci'][0])}, "
                         f"{f(c['net_R_ci'][1])}] / {f(c['edge_vs_random'])} [{f(c['edge_ci'][0])}, {f(c['edge_ci'][1])}]")
        md.append(f"| {fam} | " + " | ".join(cells) + " |")
    md.append("\nF3 first-passage probability used as P(net > 0): BSS vs climatology of net > 0 / ECE; share of trades "
              "ending at the time exit:\n")
    md.append("| family | " + " | ".join(f"H={H}" for H in HS) + " |")
    md.append("|---|" + "---|" * len(HS))
    for fam in FAMS:
        cells = []
        for H in HS:
            c = R[fam]["eval"]["trade"].get(str(H))
            cells.append("n/a" if not c else f"{f(c['F3_as_win_prob']['bss'])} / {f(c['F3_as_win_prob']['ece'])} / "
                         f"{f(c['share_time'], 2)}")
        md.append(f"| {fam} | " + " | ".join(cells) + " |")
    md.append("\nDSR (32 trials) per (family, H):\n")
    md.append("| family | " + " | ".join(f"H={H}" for H in HS) + " |")
    md.append("|---|" + "---|" * len(HS))
    for fam in FAMS:
        md.append(f"| {fam} | " + " | ".join(f(R.get("dsr_trade", {}).get(f"{fam}_H{H}", {}).get("dsr")) for H in HS) + " |")

    md.append("\n#### transfer (TEST): model fitted at H_fit = 5 applied at H_eval; native = fitted at H_eval\n")
    for fam in FAMS:
        T = R[fam]["transfer"]
        md.append(f"\n{fam}:\n")
        md.append("| quantity | " + " | ".join(f"He={H}" for H in HS) + " |")
        md.append("|---|" + "---|" * len(HS))
        for key in ("L2", "F3", "D6"):
            md.append(f"| {key} 5->He ECE | " + " | ".join(f(T[key].get(f"5->{H}", {}).get("ece")) for H in HS) + " |")
            md.append(f"| {key} 5->He CITL | " + " | ".join(f(T[key].get(f"5->{H}", {}).get("citl")) for H in HS) + " |")
            md.append(f"| {key} 5->He BSS | " + " | ".join(f(T[key].get(f"5->{H}", {}).get("bss")) for H in HS) + " |")
            md.append(f"| {key} native ECE | " + " | ".join(f(T[key].get(f"{H}->{H}", {}).get("ece")) for H in HS) + " |")
        md.append("| U3 5->He coverage, raw | " + " | ".join(f(T["U3band"].get(f"5->{H}", {}).get("cov_raw")) for H in HS) + " |")
        md.append("| U3 5->He coverage, x sqrt(He/5) | " + " | ".join(
            f(T["U3band"].get(f"5->{H}", {}).get("cov_sqrt_rescaled")) for H in HS) + " |")
        md.append("| U3 native coverage | " + " | ".join(f(T["U3band"].get(f"{H}->{H}", {}).get("cov_raw")) for H in HS) + " |")
        r = T["U3band"].get("5->60", {}).get("cov_rescaled_terc", {})
        md.append(f"\nU3 5->60 sqrt-rescaled coverage by tercile L/M/H: {f(r.get('0'))}/{f(r.get('1'))}/{f(r.get('2'))}")
    md.append("\nDanger decisions (A5):\n")
    for k, v in DEC["transfer"].items():
        md.append(f"- {k}: {json.dumps({a: (round(b, 4) if isinstance(b, float) else b) for a, b in v.items()})}")

    md.append("\n#### style defaults (frozen on WF-dev) and TEST checks\n")
    md.append("| family | style | usable H (WF-dev) | default H | failing H and reason (WF-dev) |")
    md.append("|---|---|---|---|---|")
    for fam in FAMS:
        c = CH[fam]
        fails = []
        for H in HS:
            d = c["detail"][str(H)]
            why = [k for k in ("band_ok", "liq_cal_ok", "cost_ok", "neff_ok") if not d[k]]
            if why:
                fails.append(f"H{H}: {','.join(why)}")
        md.append(f"| {fam} | {c['style']} | {c['usable']} | {c['default']} | {'; '.join(fails) or 'none'} |")
    md.append("\nTEST check of the A7.1 criteria at each H (U3 band / L2 calibration / cost burden):\n")
    md.append("| family | " + " | ".join(f"H={H}" for H in HS) + " |")
    md.append("|---|" + "---|" * len(HS))
    for fam in FAMS:
        cells = []
        for H in HS:
            b = DEC["bands"][f"{fam}|{H}|U3"]["cal"]
            l2 = R[fam]["eval"]["liq"][str(H)]["L2_surface"]
            lc = l2["ece"] <= 0.05 and abs(l2["citl"]) <= 0.03
            cb = R[fam]["eval"]["trade"].get(str(H), {}).get("cost_burden", {})
            cc = bool(cb) and all(v <= 0.10 for v in cb.values())
            cells.append("/".join("Y" if x else "N" for x in (b, lc, cc)))
        md.append(f"| {fam} | " + " | ".join(cells) + " |")
    md.append("\nDEV-fitted U3 bands of z_H = (C_{t+H} - C_t)/ATR14_t for the primary dataset: [q10, q90] by vol tercile "
              "(L / M / H), and the power law q90 - q10 = a * H^alpha:\n")
    prim = {"1m": "NQL_1m", "5m": "NQL_5m", "15m": "NQL_15m", "1h": "NQL_1h"}
    for fam in FAMS:
        b = CH[fam]["bands_dev"][prim[fam]]
        md.append(f"\n{fam} ({prim[fam]}, {CH[fam]['style']}):\n")
        md.append("| H | low-vol tercile | mid | high-vol tercile |")
        md.append("|---|---|---|---|")
        for H in HS:
            md.append(f"| {H} | " + " | ".join(f"[{f(b[g]['q10'][str(H)], 2)}, {f(b[g]['q90'][str(H)], 2)}]"
                                                for g in ("0", "1", "2")) + " |")
        md.append("| a, alpha | " + " | ".join(f"{f(b[g]['width_a'], 2)}, {f(b[g]['width_alpha'], 3)}" for g in ("0", "1", "2"))
                  + " |")
    md.append("\nPower-law exponent alpha of the U3 band width by dataset (DEV), terciles L/M/H:\n")
    md.append("| family | dataset | alpha L / M / H |")
    md.append("|---|---|---|")
    for fam in FAMS:
        for nm, b in CH[fam]["bands_dev"].items():
            md.append(f"| {fam} | {nm} | " + " / ".join(f(b[g]["width_alpha"], 3) for g in ("0", "1", "2")) + " |")

    md.append("\n#### invalidation at H = 60 (TEST): fire rate; raw reach fired/not; O1 excess diff [CI] p_Holm(SE); "
              "O2 diff [CI]; original-band coverage fired/not; re-anchored coverage fired/not\n")
    md.append("| family | rule | fire | raw reach f/nf | O1 diff [CI] p | O2 diff ATR [CI] p | orig cov f/nf | re-anch cov f/nf |")
    md.append("|---|---|---|---|---|---|---|---|")
    for fam in FAMS:
        dH = R[fam]["eval"]["inval"]["60"]
        for r in ("I1_struct_break", "I2_opp_sweep_disp", "I3_vol_shock", "I4_regime_change", "I5_persistence_expl"):
            c = dH.get(r, {})
            if "O1_excess" not in c:
                md.append(f"| {fam} | {r} | {f(c.get('fire_rate'))} | skipped | | | | |")
                continue
            dd = DEC["inval"].get(f"{fam}|60|{r}", {})
            o1, o2, o3, rr, ra = c["O1_excess"], c["O2_signed_ret"], c["O3_orig_cov"], c["O1_raw_reach"], c["O3_reanchored_cov"]
            md.append(f"| {fam} | {r} | {f(c['fire_rate'])} | {f(rr['mean_f'])}/{f(rr['mean_nf'])} | {f(o1['diff'], 4)} "
                      f"[{f(o1['ci'][0], 3)}, {f(o1['ci'][1], 3)}] {f(dd.get('o1_p'))} | {f(o2['diff'], 3)} "
                      f"[{f(o2['ci'][0], 2)}, {f(o2['ci'][1], 2)}] {f(dd.get('o2_p'))} | {f(o3['mean_f'])}/{f(o3['mean_nf'])} | "
                      f"{f(ra['mean_f'])}/{f(ra['mean_nf'])} |")
    md.append("\nInvalidation tests with p_Holm(SE) < 0.05 for O1 or O2 at any H (48 primary tests per outcome):\n")
    for k, v in DEC["inval"].items():
        hits = [o for o in ("o1", "o2") if v.get(f"{o}_p") is not None and v[f"{o}_p"] < 0.05]
        if hits:
            md.append(f"- {k}: " + ", ".join(f"{o} diff {v[o]:.4f} p_Holm {v[o + '_p']:.4f}" for o in hits))
    md.append("\nDecisions (A6): " + json.dumps(DEC["inval_decision"]))
    md.append("\n#### PBO (CSCV, 16 blocks)\n")
    for fam in FAMS:
        md.append(f"- {fam}: path H60 PBO {f(R[fam]['pbo']['path_H60'].get('pbo'))}; directional H60 PBO "
                  f"{f(R[fam]['pbo']['dir_H60'].get('pbo'))}")
    md.append("\n#### WF-dev vs TEST for the headline models at H = 60\n")
    md.append("| family | L2 BSS dev/test | F3 BSS dev/test | D6 BSS dev/test | U3 cov dev/test |")
    md.append("|---|---|---|---|---|")
    for fam in FAMS:
        g = lambda S, k, m: S[fam]["eval"][k]["60"][m]["bss"]  # noqa: E731
        md.append(f"| {fam} | {f(g(DV, 'liq', 'L2_surface'))}/{f(g(R, 'liq', 'L2_surface'))} | "
                  f"{f(g(DV, 'fp', 'F3_logit'))}/{f(g(R, 'fp', 'F3_logit'))} | {f(g(DV, 'dir', 'D6_logit'), 4)}/"
                  f"{f(g(R, 'dir', 'D6_logit'), 4)} | {f(DV[fam]['eval']['bands']['60']['U3']['cov_terminal'])}/"
                  f"{f(R[fam]['eval']['bands']['60']['U3']['cov_terminal'])} |")
    with open(os.path.join(OUT, "tables.md"), "w") as fh:
        fh.write("\n".join(md) + "\n")
    print("tables written", len(md))


if __name__ == "__main__":
    main()
