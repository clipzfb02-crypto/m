"""Print the E11 result tables (markdown) from out/*.json."""
import json
import os
import sys

O = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")


def pp(x, k=1):
    return "n/a" if x is None or x != x else f"{100 * x:+.{k}f}"


def ci(r, k=1):
    return f"{pp(r['est'], k)} [{pp(r['lo'], k)}, {pp(r['hi'], k)}]"


def mtf(L=3):
    R = json.load(open(f"{O}/mtf_L{L}.json"))
    print(f"\n## MTF results, pivots L = R = {L}")
    for h in ("DAY", "SCALP"):
        H = R[h]
        print(f"\n### {h}")
        for o in ("DIR", "DOL"):
            X = H[o]
            print(f"\n{o}: chart call alone excess IS {ci(X['chart_alone']['IS'])} (n {X['chart_alone']['IS']['n1']}) | "
                  f"OOS {ci(X['chart_alone']['OOS'])} (n {X['chart_alone']['OOS']['n1']})")
            for s in ("IS", "OOS"):
                d = X["delta_rest"][s]; e = X["delta_opp"][s]
                print(f"  {s}: ALIGNED - rest {ci(d)} p {d['p']:.3f} (n {d['n1']}/{d['n2']}, blocks {d['blocks']}); "
                      f"ALIGNED - OPPOSED {ci(e)} p {e['p']:.3f} (n {e['n1']}/{e['n2']})")
            print("  | dataset | seg | n | chart excess | ALIGNED share / hit [Wilson] / excess | MIXED share / excess | OPPOSED share / hit / excess |")
            print("  |---|---|---|---|---|---|---|")
            for r in X["levels"]:
                a, m, op = r["ALIGNED"], r["MIXED"], r["OPPOSED"]
                print(f"  | {r['rid']} | {r['seg']} | {r['n']} | {pp(r['ex'])} | {100 * a['share']:.0f}% / {100 * a['hit']:.1f} "
                      f"[{100 * a['wilson'][0]:.1f}, {100 * a['wilson'][1]:.1f}] / {pp(a['ex'])} | {100 * m['share']:.0f}% / {pp(m['ex'])} | "
                      f"{100 * op['share']:.0f}% / {100 * op['hit']:.1f} / {pp(op['ex'])} |")
            print("  per-dataset ALIGNED - rest:", "; ".join(
                f"{k} IS {ci(v['IS'])} OOS {ci(v['OOS'])}" for k, v in X["per_ds_delta"].items()))
        if "logloss" in H["DIR"]:
            ll = H["DIR"]["logloss"]
            print(f"\nlog-loss OOS (M1 - M0, nats x1000): {1000 * ll['est']:+.3f} [{1000 * ll['lo']:+.3f}, {1000 * ll['hi']:+.3f}] p {ll['p']:.3f}; "
                  f"coef r_hi {ll['coef_r1']:+.3f} r_lo {ll['coef_r2']:+.3f} c(M1) {ll['coef_c_m1']:+.3f} c(M0) {ll['coef_c_m0']:+.3f}")
        print("row alone:", "; ".join(f"{k} IS {ci(v['IS'])} OOS {ci(v['OOS'])}" for k, v in H["row_alone"].items()))
        for HH in ("DIR_H6", "DIR_H24"):
            if HH in H:
                print(f"{HH} ALIGNED - rest: IS {ci(H[HH]['IS'])} OOS {ci(H[HH]['OOS'])} p {H[HH]['OOS']['p']:.3f}")
        print("state corr:", "; ".join(f"{k}: rho(HI,LO) {v['rho_HI_LO']:.3f} rho(LO,C) {v['rho_LO_C']:.3f} rho(HI,C) {v['rho_HI_C']:.3f} "
                                       f"neff {v['neff_equal']:.2f} P(all agree) {v['p_all_agree']:.3f} (indep {v['p_all_agree_indep']:.3f})"
                                       for k, v in H["state_corr"].items()))
        print("race shares:", H["race_shares"])
        print("meta:", [{k: m[k] for k in m if "changes" in k or k in ("rid", "n")} for m in H["meta"]])
        if "leak" in H:
            print("\nLEAK cells (excess of the row's own call, DIR H=12)")
            print("| cell | seg | n | CONF | DEV | LEAK | LEAK - CONF | DEV - CONF |")
            print("|---|---|---|---|---|---|---|---|")
            for k, v in H["leak"].items():
                for s in ("IS", "OOS"):
                    x = v[s]
                    print(f"| {k} | {s} | {x['n']} | {ci(x['CONF'])} | {ci(x['DEV'])} | {ci(x['LEAK'])} | "
                          f"{ci(x['LEAK_minus_CONF'])} | {ci(x['DEV_minus_CONF'])} |")
            for var in ("leak", "dev"):
                A = H[f"A_with_{var}"]
                print(f"A statistic with {var.upper()} rows: " + "; ".join(
                    f"{o} IS {ci(A[o]['IS'])} OOS {ci(A[o]['OOS'])} p {A[o]['OOS']['p']:.3f}" for o in ("DIR", "DOL")))
    if "holm" in R:
        print("\nHolm:", R["holm"])


def inter():
    R = json.load(open(f"{O}/inter.json"))
    print("\n## C1 lead-lag")
    print("| follower <- leader | tf | n IS / OOS | gamma IS | R2_rel OOS | DM p (one-sided) | Holm p | hit OOS model / own-lag | mean abs dpred (ticks) | corr lag1 OOS |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for r in R["C1"]:
        print(f"| {r['follower']} <- {r['leader']} | {r['tf']} | {r['n_is']} / {r['n_oos']} | {r['gamma_is']:+.4f} | {r['R2_rel_oos']:+.5f} | "
              f"{r['dm_p_less']:.3f} | {r['p_holm']:.3f} | {100 * r['hit_oos']:.1f} / {100 * r['hit_ownlag_oos']:.1f} | "
              f"{r['mean_abs_dpred_ticks']:.3f} | {r['corr_lag1_oos']:+.4f} |")
    print("\n## C3 reference-structure agreement")
    for k, v in R["C3"].items():
        if not isinstance(v, dict) or "IS" not in v:
            continue
        print(f"{k}: IS {ci(v['IS'])} OOS {ci(v['OOS'])} p {v['OOS']['p']:.3f} Holm {v.get('p_holm')} PASS {v.get('PASS')}; "
              f"share agree OOS {v['OOS']['share_agree']:.3f}; ex agree {pp(v['OOS']['ex_agree'])} / disagree {pp(v['OOS']['ex_disagree'])}")
        for s in ("IS", "OOS"):
            print("   ", s, {kk: {a: (round(b, 4) if isinstance(b, float) else b) for a, b in vv.items()} for kk, vv in v[s]["per_pair"].items()})
    print("\n## C4 correlation stability")
    print("| pair | n | Pearson | Spearman | iid CI | block CI | width ratio | W100 p10/p50/p90 | % opp sign | sd z (iid) | CUSUM (p, at) | Q (df, p) |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in R["C4"] + [x for s in R["C4_sens"] for x in s.values()]:
        print(f"| {r['label']} | {r['n']} | {r['pearson']:+.3f} | {r['spearman']:+.3f} | [{r['iid_ci'][0]:+.3f}, {r['iid_ci'][1]:+.3f}] | "
              f"[{r['block_ci'][0]:+.3f}, {r['block_ci'][1]:+.3f}] | {r['ci_width_ratio']:.1f} | "
              f"{r['w_p10']:+.2f}/{r['w_p50']:+.2f}/{r['w_p90']:+.2f} | {100 * r['w_share_opp']:.0f}% | {r['w_sd_z']:.3f} ({r['w_sd_z_iid']:.3f}) | "
              f"{r['cusum']:.2f} ({r['cusum_p']:.3g}, {r['cusum_at'][:10]}) | {r['Q']:.1f} ({r['Q_df']}, {r['Q_p']:.3g}) |")
    for r in R["C4"][:2]:
        print(r["label"], [(p["period"], p["n"], round(p["rho"], 3), [round(x, 3) for x in p["ci"]]) for p in r["periods"]])
    print("\n## C5 misalignment")
    print("| chart / ref | tf | n chart | missing | stale >= 1 | >= 5 | >= 60 | max age | weekend share / missing | weekday missing | holiday missing (n) | ref bars w/o chart | worst UTC hours |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in R["C5"]:
        wk = "n/a" if r["missing_weekend"] is None else f"{100 * r['missing_weekend']:.1f}%"
        hol = "n/a" if r["missing_holiday"] is None else f"{100 * r['missing_holiday']:.1f}% ({r['n_holiday_bars']})"
        print(f"| {r['chart']} / {r['ref']} | {r['tf']} | {r['n_chart']} | {100 * r['share_missing']:.2f}% | {100 * r['share_stale_ge1']:.2f}% | "
              f"{100 * r['share_stale_ge5']:.2f}% | {100 * r['share_stale_ge60']:.2f}% | {r['max_age']} | {100 * r['share_weekend_bars']:.1f}% / {wk} | "
              f"{100 * r['missing_weekday']:.2f}% | {hol} | {100 * r['ref_bars_without_chart']:.2f}% | {r['worst_hours_utc']} |")


def smt():
    R = json.load(open(f"{O}/smt.json"))
    print("\n## C2 sister-swept state, chronological split")
    for r in R:
        print(f"\n{r['name']} (drop YM/RTY 1h: {r['drop_ymrty_1h']}): n {r['n']} {r['n_by_seg']}")
        for s in ("IS", "OOS"):
            x = r[s]
            print(f"  {s}: n {x['n']} (sP rows {x['n_sP']}) " + " | ".join(
                f"{k} {x[k]['b']:+.3f} [{x[k]['lo']:+.3f}, {x[k]['hi']:+.3f}] p {x[k]['p']:.3f}" for k in ("sF", "sP", "sO"))
                  + f" | lift sP {x['lift_sP']:.3f} | by class " + ", ".join(f"{a} {b['lift']:.3f} (n {b['n']})" for a, b in x["lift_by_ac"].items()))
        o = r["oos_ll"]
        print(f"  OOS dLL (with sP - without, nats x1000) {1000 * o['dLL']:+.4f} [{1000 * o['lo']:+.4f}, {1000 * o['hi']:+.4f}] "
              f"p(less) {o['p_less']:.3f}; OOS lift of sP rows vs IS model without sP {o['lift_sP_oos']:.3f} (n {o['n_sP_oos']}); "
              f"IS sP {o['sP_is']['b']:+.3f} [{o['sP_is']['lo']:+.3f}, {o['sP_is']['hi']:+.3f}]")


def smt_dq():
    """C2 data-quality sensitivity (e11_c2_dq.py)."""
    R = json.load(open(f"{O}/smt_dq.json"))
    print("\n## C2 data-quality sensitivity (GCwin, strict)")
    for f, v in R["kept"].items():
        x = v["L3H12"]
        tot = {s: (sum(x[k]["n"] for k in x if k.startswith(s)), sum(x[k]["kept"] for k in x if k.startswith(s)),
                   sum(x[k]["n_sP"] for k in x if k.startswith(s)), sum(x[k]["kept_sP"] for k in x if k.startswith(s)))
               for s in ("IS", "OOS")}
        print(f"  {f} kept (L3H12): " + "; ".join(f"{s} {a[1]}/{a[0]} rows, sP {a[3]}/{a[2]}" for s, a in tot.items())
              + " | by seg x class " + ", ".join(f"{k} {x[k]['kept']}/{x[k]['n']}" for k in sorted(x)))
    for r in R["runs"]:
        o = r["oos_ll"]
        print(f"  {r['name']}: IS sP {ci1(r['IS']['sP'])} (n {r['IS']['n']}, sP {r['IS']['n_sP']}) | OOS sP {ci1(r['OOS']['sP'])} "
              f"p {r['OOS']['sP']['p']:.4f} (n {r['OOS']['n']}, sP {r['OOS']['n_sP']}) | OOS dLL x1000 {1000 * o['dLL']:+.3f} "
              f"[{1000 * o['lo']:+.3f}, {1000 * o['hi']:+.3f}] p(less) {o['p_less']:.3f}, unscorable {o.get('n_oos_unscorable', 'n/a (run predates the field; all classes in IS)')} "
              f"| lift sP OOS vs IS model {o['lift_sP_oos']:.3f} | OOS lift by class " +
              ", ".join(f"{a} {b['lift']:.3f} (n {b['n']})" for a, b in r["OOS"]["lift_by_ac"].items()))


def ci1(x):
    return f"{x['b']:+.3f} [{x['lo']:+.3f}, {x['hi']:+.3f}]"


def c6():
    """C6 addendum: SMT at a sweep, chronological split (e11_c6.py)."""
    R = json.load(open(f"{O}/c6.json"))
    print("\n## C6 SMT at a sweep (addendum)")
    for r in R["runs"]:
        print(f"  {r['name']} ({r['ctrl']}), events {r['n_events']}")
        for k in ("C6a_race1", "C6b_nextLiq"):
            rr = r[k]
            for s in ("IS", "OOS"):
                x = rr[s]
                f = lambda v: f"{100 * v[0]:.1f} [{100 * v[1]:.1f}, {100 * v[2]:.1f}]" if v else "-"
                print(f"    {k} {s}: n {x['n']} (smt {x['n_smt']}) beta {ci1(x)} p {x['p']:.3f} | smt {f(x['rate_smt'])} "
                      f"joint {f(x['rate_joint'])}")
            if "oos_ll" in rr:
                o = rr["oos_ll"]
                print(f"    {k} OOS dLL x1000 {1000 * o['dLL']:+.3f} [{1000 * o['lo']:+.3f}, {1000 * o['hi']:+.3f}] p(less) {o['p_less']:.3f}")
    print("  primary verdict:", json.dumps(R["primary_verdict"]))


def flag():
    """Completion-flag check (e11_flagcheck.py)."""
    R = json.load(open(f"{O}/flagcheck.json"))
    print("\n## Completion-flag check")
    for r in R:
        print(f"  {r['rid']} {r['chart_tf']} row {r['row']}: bins {r['n_bins']}, fired {100 * r['share_bins_fired']:.1f}%, "
              f"max per bin {r['max_fires_per_bin']}, off-final {r['fires_not_on_final_bar']}, "
              f"struct CONF=LEAK {100 * r['share_struct_conf_eq_leak']:.1f}%, candle CONF=LEAK {100 * r['share_candle_conf_eq_leak']:.1f}%")


if __name__ == "__main__":
    what = sys.argv[1:] or ["mtf", "inter", "smt", "smt_dq", "c6", "flag"]
    for w in what:
        try:
            if w == "mtf":
                mtf(3)
                for L in (2, 5):
                    if os.path.exists(f"{O}/mtf_L{L}.json"):
                        R = json.load(open(f"{O}/mtf_L{L}.json"))
                        print(f"\n## pivot sensitivity L = {L}: " + "; ".join(
                            f"{h}-{o} IS {ci(R[h][o]['delta_rest']['IS'])} OOS {ci(R[h][o]['delta_rest']['OOS'])} p {R[h][o]['delta_rest']['OOS']['p']:.3f}"
                            for h in ("DAY", "SCALP") for o in ("DIR", "DOL")))
            else:
                globals()[w]()
        except FileNotFoundError as e:
            print("missing", e)
