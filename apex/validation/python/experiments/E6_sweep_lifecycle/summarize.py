# Print the E6 results (out/res_<tf>.json) in report-ready form, plus the multiple-testing table across TFs.
import json, sys
import numpy as np
import e6lib as L
sys.path.insert(0, "/home/user/m/apex/validation/python")
import apexstats as AS  # noqa: E402

tfs = sys.argv[1:] or L.TFS
lines = []
P = lambda *a: lines.append(" ".join(str(x) for x in a))
pc = lambda v: f"{100 * v:.1f}" if v == v else "nan"
ppc = lambda v: f"{100 * v:+.1f}" if v == v else "nan"
ci = lambda c, f=pc: f"[{f(c[0])}, {f(c[1])}]"
R = {}
for tf in tfs:
    try:
        R[tf] = json.load(open(L.OUT + f"res_{tf}.json"))
    except FileNotFoundError:
        continue
allp = []
for tf, r in R.items():
    P(f"\n================= {tf}  datasets {r['datasets']}  events {r['n_events']}  placebo {r['n_placebo']}")
    P("params (IS-calibrated):", r["params"])
    for spl in ("IS", "OOS"):
        c = r["cal"][spl]
        P(f"-- {spl}: N={c['N']['N']} CI {c['N']['N_ci']} (n {c['N']['n']}, reclaimed<=20 share {c['N']['share_reclaimed_within20']:.3f}) "
          f"cdf k=0..5 {c['N']['cdf'][:6]}")
        P(f"   p (median maxpen, reclaimed within N) = {c['p']['p']:.3f} CI [{c['p']['p_ci'][0]:.3f}, {c['p']['p_ci'][1]:.3f}] n {c['p']['n']}; "
          f"p50x = {c['p50x']['p50x']:.3f} CI [{c['p50x']['ci'][0]:.3f}, {c['p50x']['ci'][1]:.3f}]")
        P("   pen0 quantiles:", {k: {kk: round(vv, 3) for kk, vv in v.items()} for k, v in c["pen_q"].items()})
        k = c["K"]
        P(f"   K={k['K']} CI {k['K_ci']} boot shares {k['K_boot_share']} n {k['n']} base P(Z) {k['base_rate_Z']:.3f}")
        for rn, v in k["rules"].items():
            P(f"     {rn:9s} J {v['J']:.3f} [{v['J_ci'][0]:.3f},{v['J_ci'][1]:.3f}] TPR {v['TPR']:.3f} FPR {v['FPR']:.3f} | "
              f"J matched {v['J_matched']:.3f} placebo {v['J_placebo']:.3f} diff {v['J_diff']:+.3f} [{v['J_diff_ci'][0]:+.3f},{v['J_diff_ci'][1]:+.3f}] p {v['p']:.3f}")
        m = c["M"]
        P(f"   M={m['M']} CI {m['M_ci']} (q80 ttf {m['q80_ttf']} CI {m['q80_ci']}); accepted n {m['n_acc']}, fail<=20 {m['n_fail20']} "
          f"share {m['share_fail20']:.3f} vs placebo {m['share_fail20_placebo']:.3f}")
        P("   failure hazard j=1..6 real/plac/excess:", [(h["j"], round(h["h_real"], 3), round(h["h_plac"], 3), ppc(h["excess"]), ci(h["ci"], ppc)) for h in m["hazard"][:6]])
        P("   reclaim hazard k=0..5 real/plac/excess:", [(h["k"], round(h["h_real"], 3), round(h["h_plac"], 3), ppc(h["excess"]), ci(h["ci"], ppc)) for h in c["haz_reclaim"][:6]])
    for spl in ("IS", "OOS"):
        ka = r["K_aligned"][spl]
        P(f"-- EXPLORATORY aligned-target K ({spl}): argmax {ka['K_aligned']} boot {ka['K_boot_share']}")
        for rn, v in ka["rules"].items():
            P(f"     {rn:9s} J {v['J']:.3f} [{v['J_ci'][0]:.3f},{v['J_ci'][1]:.3f}] TPR {v['TPR']:.3f} FPR {v['FPR']:.3f} decided at +{v['decision_bar']} | matched {v['J_matched']:.3f} placebo {v['J_placebo']:.3f} diff {v['J_diff']:+.3f} [{v['J_diff_ci'][0]:+.3f},{v['J_diff_ci'][1]:+.3f}]")
    P("-- per-dataset IS calibration:", {k: (v["N"], round(v["p"], 3), v["K"], v["M"]) for k, v in r["cal_ds"].items()})
    P("-- frequencies (share of all first trade-throughs):")
    for nm, row in r["freq"].items():
        P(f"   {nm:8s} n {row['n']:6d} " + " ".join(f"{s}:{pc(row[s][1])}" for s in row if s != "n"))
    P("-- time to resolution (bars): class q50/q80/q90 | race q50/q80/q90 (X=1, decided)")
    for s, v in r["ttr"].items():
        P(f"   {s}: n {v['n']} class {v['class_bars_q50_q80_q90']} race {v['race_bars_q50_q80_q90']} decided {v['race_decided_share']}")
    P("-- outcomes (pooled): P(CONT) among decided, geometry g, excess = P - g, real(matched) - placebo")
    for X in ("0.5", "1.0", "2.0"):
        for spl in ("IS", "OOS"):
            for s in r["subtypes"] + ["ALL"]:
                o = r["outcomes"].get(f"{s}|{spl}|X{X}")
                if not o:
                    continue
                re, pl = o["real"], o["placebo"]
                P(f"   X{X} {spl} {s:3s} n {re['n']:6d} dec {re['n_dec']:6d} tie {pc(re['tie'])} und {pc(re['undecided'])} | P {pc(re['P_cont'])} "
                  f"{ci(o['real_ci_P'])} g {pc(re['g'])} exc {ppc(re['excess'])} {ci(o['real_ci_excess'], ppc)} | plac n {pl['n']} P {pc(pl['P_cont'])} "
                  f"exc {ppc(pl['excess'])} | diff exc {ppc(o['diff_excess'])} {ci(o['diff_excess_ci'], ppc)} p {o['diff_excess_p']:.3f}")
    P("-- WP vs SR excess:", {k: (ppc(v["WP_excess"]), ppc(v["SR_excess"]), ppc(v["diff"]), ci(v["ci"], ppc), round(v["p"], 3)) for k, v in r["wp_vs_sr"].items()})
    P("-- per-dataset P(CONT) X=1 (OOS): n_dec, P, excess")
    for s in r["subtypes"] + ["ALL"]:
        row = []
        for nm in r["datasets"]:
            v = r["per_ds"].get(f"{nm}|{s}|OOS")
            if v and v["n_dec"]:
                row.append(f"{nm}:{v['n_dec']}/{pc(v['P'])}/{ppc(v['excess'])}")
        P(f"   {s}: " + " ".join(row))
    P("-- approach band")
    for spl in ("IS", "OOS"):
        a = r["approach"][spl]
        for H in ("3", "5", "10", "20"):
            v = a[H]
            P(f"   {spl} H{H}: n {v['n']} d50 level {v['d50_level']:.3f} {ci(v['d50_level_ci'], lambda x: f'{x:.3f}')} S {v['d50_S']:.3f} {ci(v['d50_S_ci'], lambda x: f'{x:.3f}')}"
              f" | d80 level {v['d80_level']:.3f} {ci(v['d80_level_ci'], lambda x: f'{x:.3f}')} S {v['d80_S']:.3f} {ci(v['d80_S_ci'], lambda x: f'{x:.3f}')}")
            P("      edges:", {k[5:]: (ppc(vv["edge"]), ci(vv["ci"], ppc), vv["n"]) for k, vv in v.items() if k.startswith("edge_")})
        P(f"   {spl} beta level {a['beta_level']} S {a['beta_S']}")
    P("   curve IS H10 (d: level, S, n):", r["approach"]["IS"]["10"]["curve"])
    P("-- expiry (reach edge, H=20, 0.25-4 ATR)")
    for spl in ("IS", "OOS"):
        for axis in ("days", "bars"):
            P(f"   {spl} {axis}: " + " | ".join(f"{b['bucket']} n{b['n']} " + (f"{ppc(b['edge'])} {ci(b['ci'], ppc)} d{b['mean_d']:.2f}" if 'edge' in b else "")
                                                for b in r["expiry_reach"][spl][axis]))
    P("-- expiry (reaction): real - placebo same-bar reclaim / reclaim within N by age (days)")
    for spl in ("IS", "OOS"):
        for row in r["expiry_reaction"][spl]:
            s = f"   {spl} {row['bucket']}: n {row['n_real']}/{row['n_plac']}"
            for k in ("same_bar", "within_N"):
                if k in row:
                    v = row[k]
                    s += f" | {k} {pc(v['real'])} vs {pc(v['plac'])} diff {ppc(v['diff'])} {ci(v['ci'], ppc)} p {v['p']:.3f}"
            P(s)
    P("-- double counting")
    for nm, v in r["double"].items():
        P(f"   {nm}: " + ", ".join(f"{k}={(round(x, 3) if isinstance(x, float) else x)}" for k, x in v.items()))
    allp += [tuple(x) for x in r["pvals"]]

if allp:
    names = [a for a, _ in allp]; ps = np.array([b for _, b in allp], float)
    _, bh = AS.benjamini_hochberg(ps)
    P("\n================= multiple testing")
    fams = {}
    for i, nm in enumerate(names):
        parts = nm.split("|")
        fam = "|".join(parts[:2]) + ("|" + parts[3] if parts[1] in ("placebo", "geometry") else "")
        if parts[1] == "WPvsSR":
            fam = "WPvsSR|" + parts[2]
        if parts[1].startswith("expiry"):
            fam = "|".join(parts[:3])
        fams.setdefault(fam, []).append(i)
    holm = np.full(len(ps), np.nan)
    for fam, idx in fams.items():
        _, h = AS.holm(ps[idx]); holm[idx] = h
    for i in np.argsort(ps):
        P(f"   {names[i]:45s} p {ps[i]:.4f} Holm(family) {holm[i]:.4f} BH(all) {bh[i]:.4f}")
    P(f"   total p-values: {len(ps)}; families: {len(fams)}")
txt = "\n".join(lines)
open(L.OUT + f"summary_{'_'.join(tfs)}.txt", "w").write(txt + "\n")
print(txt)
