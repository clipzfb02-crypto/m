"""R10 check 7: every number in the Part B tables of the E17 report is re-derived from out/results_test.json
(and out/dev_choices.json for the B4 bands) and compared with the report text, cell by cell, at the printed precision.
Usage: r10_tablecheck.py -> out/r10/tablecheck.txt"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
REPORT = os.path.join(EXP, "..", "..", "..", "..", "research", "experiments", "E17_horizons_targets.md")
R = json.load(open(os.path.join(EXP, "out", "results_test.json")))
DC = json.load(open(os.path.join(EXP, "out", "dev_choices.json")))
FAMS = ["1m", "5m", "15m", "1h"]
NUM = re.compile(r"-?\d+(?:\.\d+)?(?:e-?\d+)?")


def nums(s):
    s = s.replace("−", "-").replace(",", "")
    s = re.sub(r"(?<=\d)-(?=\d)", " ", s)  # ranges such as 0.80-0.82
    return [float(x) for x in NUM.findall(s)]


def E(f):
    return R[f]["eval"]


def row_lines(text, start, end):
    i = text.index(start)
    j = text.index(end, i)
    lines = [ln.strip() for ln in text[i:j].splitlines()]
    return [ln for ln in lines if ln.startswith("|") and not ln.startswith("|---")]


def compare(label, rep_row, expected, decimals):
    got = nums(rep_row)
    exp = list(expected)
    # drop the leading numeric tokens that belong to the row label (e.g. '1m', '15m', 'H=5')
    lab = nums(rep_row.split("|")[1]) if rep_row.count("|") > 2 else []
    got = got[len(lab):]
    if len(got) != len(exp):
        return [f"{label}: token count {len(got)} vs expected {len(exp)} | report: {rep_row.strip()[:160]}"]
    bad = []
    for g, e, d in zip(got, exp, decimals):
        if abs(g - e) > 0.5 * 10 ** (-d) + 1e-9:
            bad.append(f"{label}: report {g} vs JSON {e:.{d + 2}f}")
    return bad


def main():
    text = open(REPORT).read()
    out = []
    nchk = 0
    # ---- B0 sample sizes
    rows = row_lines(text, "**TEST sample sizes**", "WF-dev blocks")
    for f, r in zip(FAMS, rows[1:]):
        exp = [E(f)["dir"]["60"]["D6_logit"]["n"], E(f)["liq"]["60"]["L2_surface"]["n"], E(f)["trade"]["60"]["nonoverlap_n"]]
        out += compare(f"B0 {f}", r, exp, [0, 0, 0])
        nchk += 3
    # ---- T1 D6 and T2 L2 tables
    for key, model, start, end in (("dir", "D6_logit", "D6 logistic BSS vs climatology / ECE", "**Spec 28.2"),
                                   ("liq", "L2_surface", "L2 per-H isotonic distance surface", "**Significance:** 96")):
        rows = row_lines(text, start, end)
        for f, r in zip(FAMS, rows[1:]):
            exp, dec = [], []
            for H in (5, 10, 20, 40, 60, 80, 100, 120):
                c = E(f)[key][str(H)][model]
                exp += [c["bss"], c["ece"]]
                dec += [3, 3]
            out += compare(f"{key} {model} {f}", r, exp, dec)
            nchk += len(exp)
    # ---- T3 first passage
    rows = row_lines(text, "BSS vs climatology / ECE:\n\n| family | model | H=5", "- **Significance:** 88")
    fm = {"F1": "F1_martingale", "F2": "F2_brownian_race", "F3": "F3_logit"}
    for r in rows[1:]:
        cells = [x.strip() for x in r.split("|")]
        f, mlab = cells[1], cells[2].split()[0]
        exp = []
        for H in (5, 20, 60, 120):
            c = E(f)["fp"][str(H)][fm[mlab]]
            exp += [c["bss"], c["ece"]]
        lab_n = nums(cells[2])
        got = nums("|".join(cells[3:]))
        nchk += len(exp)
        for g, e in zip(got, exp):
            if abs(g - e) > 0.0005 + 1e-9:
                out.append(f"fp {f} {mlab}: report {g} vs JSON {e:.5f}")
        if len(got) != len(exp):
            out.append(f"fp {f} {mlab}: token count {len(got)} vs {len(exp)} ({lab_n})")
    # ---- T4 magnitude
    rows = row_lines(text, "Pinball skill vs per-H unconditional quantiles G0", "- **Significance:** 21")
    gm = {"G2": "G2_terc", "G3": "G3_blended"}
    for r in rows[1:]:
        cells = [x.strip() for x in r.split("|")]
        f, mlab = cells[1], cells[2].split()[0]
        exp = []
        for H in (5, 20, 40, 60, 120):
            c = E(f)["mag"][str(H)][gm[mlab]]
            exp += [c["skill"], c["cov80"]]
        got = nums("|".join(cells[3:]))
        nchk += len(exp)
        for g, e in zip(got, exp):
            if abs(g - e) > 0.0005 + 1e-9:
                out.append(f"mag {f} {mlab}: report {g} vs JSON {e:.5f}")
    # ---- T5 path
    rows = row_lines(text, "PMAE ratio vs P0 (zero-drift RW", "- **Significance:** 0 of 192")
    pm = {"P1": ["P1_OLS_raw"], "P3": ["P3_Kalman_raw"], "P4": ["P4_Kalman_shrunk"],
          "P3 / P4": ["P3_Kalman_raw", "P4_Kalman_shrunk"],
          "P5 / P6": ["P5_regime_raw", "P6_regime_shrunk"]}
    for r in rows[1:]:
        cells = [x.strip() for x in r.split("|")]
        f, lab = cells[1], cells[2]
        got = nums("|".join(cells[3:]))
        exp, dec = [], []
        for H in (5, 20, 60, 120):
            P = E(f)["path"][str(H)]
            if lab.startswith("RW"):
                exp.append(P["pmae_rw_atr"])
                dec.append(2)
            else:
                key = ("P1" if lab.startswith("P1") else "P3 / P4" if lab.startswith("P3 / P4") else
                       "P5 / P6" if lab.startswith("P5") else "P4" if lab.startswith("P4") else "P3")
                for m in pm[key]:
                    exp.append(P[m]["pmae_ratio"])
                    dec.append(3 if key == "P1" else 4)
        nchk += len(exp)
        if len(got) != len(exp):
            out.append(f"path {f} {lab}: token count {len(got)} vs {len(exp)}")
        for g, e, d in zip(got, exp, dec):
            if abs(g - e) > 0.5 * 10 ** (-d) + 1e-9:
                out.append(f"path {f} {lab}: report {g} vs JSON {e:.6f}")
    # ---- bands
    rows = row_lines(text, "Terminal coverage of the [q10, q90] band at H", "- **U3** passes")
    bm = {"U0": "U0", "**U3": "U3", "U3": "U3", "U4": "U4"}
    for r in rows[1:]:
        cells = [x.strip() for x in r.split("|")]
        f, lab = cells[1], cells[2].split()[0].strip("*")
        b = bm[lab]
        got = nums("|".join(cells[3:]))
        exp, dec = [], []
        for H in (5, 20, 60, 120):
            c = E(f)["bands"][str(H)][b]
            exp.append(c["cov_terminal"])
            dec.append(3)
            if b != "U4":
                t = list(c["cov_terminal_terc"].values())
                exp += [min(t), max(t)]
                dec += [2, 2]
        nchk += len(exp)
        if len(got) != len(exp):
            out.append(f"bands {f} {lab}: token count {len(got)} vs {len(exp)}")
            continue
        for g, e, d in zip(got, exp, dec):
            if abs(g - e) > 0.5 * 10 ** (-d) + 1e-9:
                out.append(f"bands {f} {lab}: report {g} vs JSON {e:.5f}")
    # ---- trade
    rows = row_lines(text, "Mean R per trade (all valid TEST scenario origins", "- **Outcome:** net mean R")
    for f, r in zip(FAMS, rows[1:]):
        exp = []
        for H in (5, 20, 60, 120):
            c = E(f)["trade"][str(H)]
            exp += [c["gross_R"][0], c["net_R"], *c["net_R_ci"], c["edge_vs_random"], *c["edge_ci"]]
        got = nums("|".join(r.split("|")[2:]))
        nchk += len(exp)
        for g, e in zip(got, exp):
            if abs(g - e) > 0.0005 + 1e-9:
                out.append(f"trade {f}: report {g} vs JSON {e:.5f}")
        if len(got) != len(exp):
            out.append(f"trade {f}: token count {len(got)} vs {len(exp)}")
    # ---- B2 transfer
    rows = row_lines(text, "| family | target | ECE 5→60", "- **Touch target:**")
    tm = {"L2": "L2", "F3": "F3", "D6": "D6"}
    for r in rows[1:]:
        cells = [x.strip() for x in r.split("|")]
        f, key = cells[1], cells[2].split()[0]
        T = R[f]["transfer"][tm[key]]
        exp = [T["5->60"]["ece"], T["60->60"]["ece"], T["5->60"]["citl"], T["5->60"]["bss"], T["60->60"]["bss"]]
        got = nums("|".join(cells[3:8]))
        nchk += len(exp)
        for g, e in zip(got, exp):
            if abs(g - e) > 0.0005 + 1e-9:
                out.append(f"transfer {f} {key}: report {g} vs JSON {e:.5f}")
    rows = row_lines(text, "| family | √(60/5)-rescaled coverage", "The pre-registered ±10 pp danger rule")
    for f, r in zip(FAMS, rows[1:]):
        c = R[f]["transfer"]["U3band"]["5->60"]
        t = c["cov_rescaled_terc"]
        exp = [c["cov_sqrt_rescaled"], t["0"], t["1"], t["2"], E(f)["bands"]["60"]["U3"]["cov_terminal"]]
        got = nums("|".join(r.split("|")[2:]))
        nchk += len(exp)
        for g, e, d in zip(got, exp, [3, 2, 2, 2, 3]):
            if abs(g - e) > 0.5 * 10 ** (-d) + 1e-9:
                out.append(f"U3 rescaled {f}: report {g} vs JSON {e:.5f}")
    r = [ln for ln in text.splitlines() if ln.strip().startswith("| L2 ECE, 1m |")][0]
    exp = [R["1m"]["transfer"]["L2"][f"5->{H}"]["ece"] for H in (10, 20, 40, 60, 80, 100, 120)]
    got = nums(r.split("|", 2)[2])
    nchk += len(exp)
    for g, e in zip(got, exp):
        if abs(g - e) > 0.005 + 1e-9:
            out.append(f"L2 ECE 1m 5->He: report {g} vs JSON {e:.4f}")
    # ---- B3 invalidation H = 60
    rows = row_lines(text, "| family | rule | fire rate |", "**Raw outcomes.**")
    rm = {"I1": "I1_struct_break", "I2": "I2_opp_sweep_disp", "I3": "I3_vol_shock", "I4": "I4_regime_change"}
    for r in rows[1:]:
        cells = [x.strip() for x in r.split("|")]
        f, rl = cells[1], cells[2].split()[0]
        c = E(f)["inval"]["60"][rm[rl]]
        exp = [c["fire_rate"], c["O1_raw_reach"]["mean_f"], c["O1_raw_reach"]["mean_nf"], c["O1_excess"]["diff"],
               *c["O1_excess"]["ci"], c["O3_orig_cov"]["mean_f"], c["O3_orig_cov"]["mean_nf"],
               c["O3_reanchored_cov"]["mean_f"], c["O3_reanchored_cov"]["mean_nf"]]
        got = nums("|".join(cells[3:]))
        nchk += len(exp)
        if len(got) != len(exp):
            out.append(f"inval {f} {rl}: token count {len(got)} vs {len(exp)}")
            continue
        for g, e, d in zip(got, exp, [2] + [3] * 9):
            if abs(g - e) > 0.5 * 10 ** (-d) + 1e-9:
                out.append(f"inval {f} {rl}: report {g} vs JSON {e:.5f}")
    # ---- B4 DEV bands
    rows = row_lines(text, "| style | H | low-vol tercile |", "- **α varies widely:**")
    prim = {"Scalping (NQL_1m)": ("1m", "NQL_1m"), "Day (NQL_5m)": ("5m", "NQL_5m"), "Day (NQL_15m)": ("15m", "NQL_15m"),
            "Swing (NQL_1h)": ("1h", "NQL_1h")}
    for r in rows[1:]:
        cells = [x.strip() for x in r.split("|")]
        fam, nm = prim[cells[1]]
        bd = DC[fam]["bands_dev"][nm]
        got = nums("|".join(cells[3:]))
        if cells[2].startswith("α"):
            exp = [bd[g]["width_alpha"] for g in ("0", "1", "2")]
            dec = [3, 3, 3]
        else:
            Hs = [int(x) for x in nums(cells[2])]
            exp, dec = [], []
            for g in ("0", "1", "2"):
                for H in Hs:
                    exp += [bd[g]["q10"][str(H)], bd[g]["q90"][str(H)]]
                    dec += [2, 2]
        nchk += len(exp)
        if len(got) != len(exp):
            out.append(f"B4 bands {cells[1]} {cells[2]}: token count {len(got)} vs {len(exp)}")
            continue
        for g, e, d in zip(got, exp, dec):
            if abs(g - e) > 0.5 * 10 ** (-d) + 1e-9:
                out.append(f"B4 bands {cells[1]} {cells[2]}: report {g} vs JSON {e:.4f}")
    res = [f"table cells checked: {nchk}; mismatches: {len(out)}"] + out
    print("\n".join(res))
    with open(os.path.join(EXP, "out", "r10", "tablecheck.txt"), "w") as fh:
        fh.write("\n".join(res) + "\n")


if __name__ == "__main__":
    main()
