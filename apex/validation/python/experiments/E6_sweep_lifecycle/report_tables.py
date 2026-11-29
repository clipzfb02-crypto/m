# Print the markdown tables used in the E6 report from out/*.json (no new computation).
import json, pickle
import numpy as np
import e6lib as L

R = {tf: json.load(open(L.OUT + f"res_{tf}.json")) for tf in L.TFS}
U = {tf: json.load(open(L.OUT + f"unc_{tf}.json")) for tf in L.TFS}
T = json.load(open(L.OUT + "expiry_tod_1h_15m_5m.json"))
pc = lambda v: "nan" if v is None or v != v else f"{100 * v:.1f}"
pp = lambda v: "nan" if v is None or v != v else f"{100 * v:+.1f}"
f3 = lambda v: f"{v:.3f}"
ci = lambda c, f=pp: f"[{f(c[0])}, {f(c[1])}]"


def h(title):
    print(f"\n#### {title}\n")


h("T1 coverage")
print("| TF | Dataset | Bars | Live levels | Merged candidates | First trade-throughs | Gap-through | Placebo-eligible | Matched (>=1) | Placebos |")
print("|---|---|---|---|---|---|---|---|---|---|")
for tf in L.TFS:
    for nm in L.DATASETS[tf]:
        o = pickle.load(open(L.OUT + f"obj_{nm}_{tf}.pkl", "rb"))
        lv, ev, pl = o["lv"], o["ev"], o["pl"]
        live = int((~lv.reason.isin([5, 7])).sum())
        print(f"| {tf} | {nm} | {o['n']} | {live} | {int((lv.reason == 5).sum())} | {len(ev)} | {pc(ev.gap.mean())}% | "
              f"{int(ev.placebo_elig.sum())} | {int(pl.real.nunique())} | {len(pl)} |")

h("T2 frequencies (% of first trade-throughs)")
for tf in L.TFS:
    r = R[tf]
    subs = ["GAP"] + r["subtypes"]
    print(f"\n{tf}\n")
    print("| Dataset | n | " + " | ".join(subs) + " |")
    print("|---|---|" + "---|" * len(subs))
    for nm, row in r["freq"].items():
        print(f"| {nm} | {row['n']} | " + " | ".join(pc(row[s][1]) for s in subs) + " |")

h("T3 calibrated thresholds")
print("| TF | Estimand | IS estimate [95% CI] | OOS estimate [95% CI] | Stable (OOS in IS CI) |")
print("|---|---|---|---|---|")
for tf in L.TFS:
    c = R[tf]["cal"]
    rows = [("N (reclaim window, bars incl. sweep bar)", c["IS"]["N"]["N"], c["IS"]["N"]["N_ci"], c["OOS"]["N"]["N"], c["OOS"]["N"]["N_ci"], lambda v: f"{v:g}"),
            ("p (WP/SR depth, ATR)", c["IS"]["p"]["p"], c["IS"]["p"]["p_ci"], c["OOS"]["p"]["p"], c["OOS"]["p"]["p_ci"], f3),
            ("p50x (P(same-bar close inside) = 0.5, ATR)", c["IS"]["p50x"]["p50x"], c["IS"]["p50x"]["ci"], c["OOS"]["p50x"]["p50x"], c["OOS"]["p50x"]["ci"], f3),
            ("K (pre-registered, Youden on close[ts+20])", c["IS"]["K"]["K"], c["IS"]["K"]["K_ci"], c["OOS"]["K"]["K"], c["OOS"]["K"]["K_ci"], lambda v: f"{v:g}"),
            ("M (failure window after acceptance, = q80+1)", c["IS"]["M"]["M"], c["IS"]["M"]["M_ci"], c["OOS"]["M"]["M"], c["OOS"]["M"]["M_ci"], lambda v: f"{v:g}")]
    for nmz, a, aci, b, bci, f in rows:
        st = "yes" if aci[0] - 1e-9 <= b <= aci[1] + 1e-9 else "no"
        print(f"| {tf} | {nmz} | {f(a)} [{f(aci[0])}, {f(aci[1])}] | {f(b)} [{f(bci[0])}, {f(bci[1])}] | {st} |")

h("T3b Youden J by rule (IS, pooled; pre-registered target close[ts+20] / exploratory aligned target)")
print("| TF | Rule | J (pre-reg) [CI] | J matched − placebo [CI] | J aligned [CI] | aligned matched − placebo [CI] |")
print("|---|---|---|---|---|---|")
for tf in L.TFS:
    k = R[tf]["cal"]["IS"]["K"]["rules"]; ka = R[tf]["K_aligned"]["IS"]["rules"]
    for rn in k:
        print(f"| {tf} | {rn} | {f3(k[rn]['J'])} [{f3(k[rn]['J_ci'][0])}, {f3(k[rn]['J_ci'][1])}] | {k[rn]['J_diff']:+.3f} [{k[rn]['J_diff_ci'][0]:+.3f}, {k[rn]['J_diff_ci'][1]:+.3f}] | "
              f"{f3(ka[rn]['J'])} [{f3(ka[rn]['J_ci'][0])}, {f3(ka[rn]['J_ci'][1])}] | {ka[rn]['J_diff']:+.3f} [{ka[rn]['J_diff_ci'][0]:+.3f}, {ka[rn]['J_diff_ci'][1]:+.3f}] |")

h("T4 outcomes X = 1 (pooled; P(CONT) among decided; excess = P − g; Δ = real(matched) − placebo excess)")
print("| TF | Subtype | split | n | decided | P(CONT) [CI] | g | excess vs geometry [CI] | placebo excess | Δ vs placebo [CI] | p(Δ) |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for tf in L.TFS:
    r = R[tf]
    for s in r["subtypes"] + ["ALL"]:
        for spl in ("IS", "OOS"):
            o = r["outcomes"][f"{s}|{spl}|X1.0"]; re = o["real"]
            print(f"| {tf} | {s} | {spl} | {re['n']} | {re['n_dec']} | {pc(re['P_cont'])} {ci(o['real_ci_P'], pc)} | {pc(re['g'])} | "
                  f"{pp(re['excess'])} {ci(o['real_ci_excess'])} | {pp(o['placebo']['excess'])} | {pp(o['diff_excess'])} {ci(o['diff_excess_ci'])} | {o['diff_excess_p']:.3f} |")

h("T4b X sensitivity: Δ vs placebo (OOS) for X = 0.5 / 1 / 2")
print("| TF | Subtype | X=0.5 | X=1 | X=2 |")
print("|---|---|---|---|---|")
for tf in L.TFS:
    r = R[tf]
    for s in r["subtypes"] + ["ALL"]:
        cells = []
        for X in ("0.5", "1.0", "2.0"):
            o = r["outcomes"][f"{s}|OOS|X{X}"]
            cells.append(f"{pp(o['diff_excess'])} {ci(o['diff_excess_ci'])}")
        print(f"| {tf} | {s} | " + " | ".join(cells) + " |")

h("T4c per-dataset sign counts of the OOS excess vs geometry (X = 1)")
print("| TF | Subtype | positive / datasets | range |")
print("|---|---|---|---|")
for tf in L.TFS:
    r = R[tf]
    for s in r["subtypes"] + ["ALL"]:
        ex = [r["per_ds"][f"{nm}|{s}|OOS"]["excess"] for nm in r["datasets"] if r["per_ds"][f"{nm}|{s}|OOS"]["n_dec"] >= 20]
        ex = [e for e in ex if e == e]
        if ex:
            print(f"| {tf} | {s} | {sum(e > 0 for e in ex)} / {len(ex)} | {pp(min(ex))} … {pp(max(ex))} |")

h("T5 time to resolution (bars)")
print("| TF | Subtype | n | ts → classification q50/q80/q90 | classification → race resolution q50/q80/q90 (X=1, decided) | decided share |")
print("|---|---|---|---|---|---|")
for tf in L.TFS:
    for s, v in R[tf]["ttr"].items():
        print(f"| {tf} | {s} | {v['n']} | {'/'.join(f'{x:g}' for x in v['class_bars_q50_q80_q90'])} | "
              f"{'/'.join(f'{x:g}' for x in v['race_bars_q50_q80_q90'])} | {pc(v['race_decided_share'])} |")

h("T5b hazards (IS / OOS): reclaim hazard at k = 0 (same-bar close inside) and failure hazard at j = 1, real − placebo")
print("| TF | split | h0 real | h0 placebo | excess [CI] | fail j=1 real | placebo | excess [CI] | P(fail ≤ 20 | accepted) real / placebo |")
print("|---|---|---|---|---|---|---|---|---|")
for tf in L.TFS:
    for spl in ("IS", "OOS"):
        c = R[tf]["cal"][spl]; h0 = c["haz_reclaim"][0]; f1 = c["M"]["hazard"][0]
        print(f"| {tf} | {spl} | {pc(h0['h_real'])} | {pc(h0['h_plac'])} | {pp(h0['excess'])} {ci(h0['ci'])} | {pc(f1['h_real'])} | {pc(f1['h_plac'])} | "
              f"{pp(f1['excess'])} {ci(f1['ci'])} | {pc(c['M']['share_fail20'])} / {pc(c['M']['share_fail20_placebo'])} |")

h("T6 UNC")
print("| TF | population | n | P(same-bar close inside) | breach in 1st / 2nd / 3rd third of bar | first-minute pen <0.1 / 0.1-0.25 / 0.25-0.5 / 0.5-1 / ≥1 ATR |")
print("|---|---|---|---|---|---|")
for tf in L.TFS:
    for lab in ("real_all", "real_matched", "placebo"):
        r = U[tf][lab]
        ter = [r[k] for k in r if k.startswith("frac_") and "q25" not in k]
        pen = [r[k] for k in r if k.startswith("penb_")]
        print(f"| {tf} | {lab} | {r['n']} | {pc(r['P_reject'])} | " + " / ".join(f"{pc(x['P_reject'])} (n {x['n']})" for x in ter) +
              " | " + " / ".join(f"{pc(x['P_reject'])}" for x in pen) + " |")

h("T7 approach band")
print("| TF | H | split | d50 level [CI] | d50 S | d80 level [CI] | d80 S | edge 0-0.5 ATR [CI] | edge 0.5-1 [CI] |")
print("|---|---|---|---|---|---|---|---|---|")
for tf in L.TFS:
    for H in ("3", "5", "10", "20"):
        for spl in ("IS", "OOS"):
            v = R[tf]["approach"][spl][H]
            print(f"| {tf} | {H} | {spl} | {f3(v['d50_level'])} {ci(v['d50_level_ci'], f3)} | {f3(v['d50_S'])} | {f3(v['d80_level'])} {ci(v['d80_level_ci'], f3)} | {f3(v['d80_S'])} | "
                  f"{pp(v['edge_0-0.5']['edge'])} {ci(v['edge_0-0.5']['ci'])} | {pp(v['edge_0.5-1']['edge'])} {ci(v['edge_0.5-1']['ci'])} |")
print()
print("| TF | split | β level [CI] | c level | β S [CI] | c S |")
print("|---|---|---|---|---|---|")
for tf in L.TFS:
    for spl in ("IS", "OOS"):
        a = R[tf]["approach"][spl]
        print(f"| {tf} | {spl} | {a['beta_level']['beta']:.3f} [{a['beta_level']['ci'][0]:.3f}, {a['beta_level']['ci'][1]:.3f}] | {a['beta_level']['c']:.3f} | "
              f"{a['beta_S']['beta']:.3f} [{a['beta_S']['ci'][0]:.3f}, {a['beta_S']['ci'][1]:.3f}] | {a['beta_S']['c']:.3f} |")

h("T8 expiry (reach edge, H = 20, 0.25-4 ATR): pre-registered S(d) and exploratory hour-matched")
print("| TF | age (trading days) | n IS | IS edge S [CI] | IS edge hour-matched [CI] | n OOS | OOS edge S [CI] | OOS edge hour-matched [CI] |")
print("|---|---|---|---|---|---|---|---|")
for tf in L.TFS:
    for bi in range(6):
        a = T[tf]["IS"]["days"][bi]; b = T[tf]["OOS"]["days"][bi]
        if "edge_S" not in a and "edge_S" not in b:
            continue
        fa = lambda x, k: f"{pp(x[k])} {ci(x['ci_S' if k == 'edge_S' else 'ci_hod'])}" if k in x else "n/a"
        print(f"| {tf} | {a['bucket']} | {a['n']} | {fa(a, 'edge_S')} | {fa(a, 'edge_hod')} | {b['n']} | {fa(b, 'edge_S')} | {fa(b, 'edge_hod')} |")
print()
print("| TF | age (bars) | IS edge S | IS hour-matched [CI] | OOS edge S | OOS hour-matched [CI] |")
print("|---|---|---|---|---|---|")
for tf in L.TFS:
    for bi in range(8):
        a = T[tf]["IS"]["bars"][bi]; b = T[tf]["OOS"]["bars"][bi]
        if "edge_S" not in a or "edge_S" not in b:
            continue
        print(f"| {tf} | {a['bucket']} | {pp(a['edge_S'])} | {pp(a['edge_hod'])} {ci(a['ci_hod'])} | {pp(b['edge_S'])} | {pp(b['edge_hod'])} {ci(b['ci_hod'])} |")

h("T8b expiry (reaction): real − placebo same-bar close inside, by age (trading days)")
print("| TF | age | IS n real | IS diff [CI] (p) | OOS n real | OOS diff [CI] (p) |")
print("|---|---|---|---|---|---|")
for tf in L.TFS:
    for a, b in zip(R[tf]["expiry_reaction"]["IS"], R[tf]["expiry_reaction"]["OOS"]):
        fa = lambda x: f"{pp(x['same_bar']['diff'])} {ci(x['same_bar']['ci'])} ({x['same_bar']['p']:.3f})" if "same_bar" in x else "n<30"
        print(f"| {tf} | {a['bucket']} | {a['n_real']} | {fa(a)} | {b['n_real']} | {fa(b)} |")

h("T9 double counting")
print("| TF | raid bars | ≥2 pools | ≥3 pools | same side ≥2 | multi-hits within 0.25 ATR | liqEvt over-count raw | realised | bars where sum ≠ dedup | |ΔD| q99 sum / dedup | single-bar sign flips sum / dedup |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for tf in L.TFS:
    d = R[tf]["double"]; p_ = d["_pooled"]
    sh = np.mean([v["share_bars_differ"] for k, v in d.items() if k != "_pooled"])
    q99s = np.mean([v["dD_sum_q50_q90_q99"][2] for k, v in d.items() if k != "_pooled"])
    q99d = np.mean([v["dD_dd_q50_q90_q99"][2] for k, v in d.items() if k != "_pooled"])
    fs = np.mean([v["flip_sum"] for k, v in d.items() if k != "_pooled"]); fd = np.mean([v["flip_dd"] for k, v in d.items() if k != "_pooled"])
    mx = max(v["max_abs_raw_sum"] for k, v in d.items() if k != "_pooled")
    print(f"| {tf} | {p_['raid_bars']} | {pc(p_['share_ge2'])}% | {pc(p_['share_ge3'])}% | {pc(p_['share_side_ge2'])}% | {pc(p_['share_multi_side_within_0.25ATR'])}% | "
          f"{p_['overcount_raw']:.3f} | {p_['overcount_realised']:.3f} | {pc(sh)}% (dataset mean) | {q99s:.3f} / {q99d:.3f} | {pc(fs)}% / {pc(fd)}% (max raw Σ {mx:.2f}) |")

h("per-dataset IS calibration")
for tf in L.TFS:
    print(tf, {k: (v["N"], round(v["p"], 3), v["K"], v["M"]) for k, v in R[tf]["cal_ds"].items()})
h("WP vs SR")
for tf in L.TFS:
    print(tf, {k: (pp(v["WP_excess"]), pp(v["SR_excess"]), pp(v["diff"]), ci(v["ci"]), round(v["p"], 3)) for k, v in R[tf]["wp_vs_sr"].items()})
h("pen quantiles IS")
for tf in L.TFS:
    print(tf, {k: {kk: round(vv, 3) for kk, vv in v.items()} for k, v in R[tf]["cal"]["IS"]["pen_q"].items()})
h("N cdf IS")
for tf in L.TFS:
    print(tf, R[tf]["cal"]["IS"]["N"]["cdf"][:8], R[tf]["cal"]["IS"]["N"]["share_reclaimed_within20"])
h("p-value count")
print(sum(len(R[tf]["pvals"]) for tf in L.TFS))
