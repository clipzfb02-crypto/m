"""E15 verdicts and tables (pre-registration A9). Reads out/analysis.pkl, writes out/tables.md and out/verdicts.json.
Usage: python -I e15report.py
"""
import json
import os
import pickle
import sys

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e15data  # noqa: E402
from e15analyze import holm_adj, ML, GROUPS, PRIMARY  # noqa: E402

OUT = os.path.join(HERE, "out")
INSTR = e15data.INSTRUMENT
A = pickle.load(open(os.path.join(OUT, "analysis.pkl"), "rb"))
DSS = A["datasets"]
SK = pd.DataFrame(A["skill"])
WF = pd.DataFrame(A["wf_skill"])
MET = pd.DataFrame(A["metrics"])
TR = pd.DataFrame(A["trade"])
AB = pd.DataFrame(A["ablation"])
L = []
V = {}


def w(s=""):
    L.append(s)


def f(x, d=3):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "n/a"
    return f"{x:.{d}f}"


def count_pass(passes):
    """passes: dict ds -> bool. Returns (k, n, instruments covered, verdict)."""
    ks = [d for d, v in passes.items() if v]
    ins = sorted({INSTR[d] for d in ks})
    return len(ks), len(passes), ins, (len(ks) >= 7 and len(ins) >= 4)


def skill_rule(run, model, bench):
    s = SK[(SK.run == run) & (SK.model == model) & (SK.bench == bench)].set_index("ds").reindex(DSS)
    s = s.dropna(subset=["dll"])
    adj = holm_adj(s.p.values) if len(s) else np.array([])
    s = s.assign(p_holm=adj)
    s["pass"] = (s.dll > 0) & (s.p_holm < 0.05)
    return s


# =============================================================================================== n table
w("### B.1 Rows per dataset (decision rows; Test = untouched final 25 %)")
w()
w("| Dataset | (a) H20 rows | (a) Test rows / days | (b) H20 rows | (b) Test rows / days | (c) onsets | (c) Test trades / days |")
w("|---|---|---|---|---|---|---|")
for ds in DSS:
    nr = A["nrows"][ds]
    def tt(rk):
        e = nr.get(rk, {}).get("test")
        return f"{e['eval']} / {e['days']}" if e else "n/a"
    w(f"| {ds} | {nr['a20']['rows']} | {tt('a20')} | {nr['b20']['rows']} | {tt('b20')} | {nr['c12']['rows']} | {tt('c12')} |")
w()

# =============================================================================================== (a)
for run in ("a20", "a60"):
    w(f"### B.2{'a' if run == 'a20' else 'b'} Target (a) liquidity touch, H = {run[1:]}{' (primary)' if run == 'a20' else ' (secondary)'}: Test ΔLL vs HEUR1 in % (positive = model better), Holm-adjusted p across datasets")
    w()
    hdr = ["HEUR0", "HEUR2"] + ML
    w("| Dataset | HEUR1 LL | HEUR1 AUC | " + " | ".join(hdr) + " |")
    w("|---|---|---|" + "---|" * len(hdr))
    rules = {m: skill_rule(run, m, "HEUR1") for m in hdr}
    for ds in DSS:
        mm = MET[(MET.ds == ds) & (MET.run == run) & (MET.fold == "test") & (MET.model == "HEUR1")]
        if mm.empty:
            continue
        cells = []
        for m in hdr:
            r = rules[m]
            if ds in r.index:
                x = r.loc[ds]
                star = "**" if x["pass"] else ""
                cells.append(f"{star}{x.pct:+.2f}{star} (p {x.p_holm:.3f})")
            else:
                cells.append("n/a")
        w(f"| {ds} | {mm.ll.iloc[0]:.4f} | {mm.auc.iloc[0]:.3f} | " + " | ".join(cells) + " |")
    w()
    V[f"{run}_vs_HEUR1"] = {}
    for m in hdr:
        k, n, ins, ok = count_pass(rules[m]["pass"].to_dict())
        V[f"{run}_vs_HEUR1"][m] = dict(k=k, n=n, instruments=ins, beats=ok,
                                       median_pct=float(rules[m].pct.median()))
    w("Pass counts vs HEUR1 (ΔLL > 0 and Holm p < 0.05; needs ≥ 7 of 12 datasets and ≥ 4 instruments): " +
      "; ".join(f"{m} {V[f'{run}_vs_HEUR1'][m]['k']}/{V[f'{run}_vs_HEUR1'][m]['n']} "
                f"(median {V[f'{run}_vs_HEUR1'][m]['median_pct']:+.2f} %)" for m in hdr))
    w()
    rules2 = {m: skill_rule(run, m, "HEUR2") for m in ML + ["HEUR1"]}
    V[f"{run}_vs_HEUR2"] = {}
    for m in rules2:
        k, n, ins, ok = count_pass(rules2[m]["pass"].to_dict())
        V[f"{run}_vs_HEUR2"][m] = dict(k=k, n=n, instruments=ins, beats=ok, median_pct=float(rules2[m].pct.median()))
    w("Pass counts vs HEUR2 (distance spline + vol + side): " +
      "; ".join(f"{m} {v['k']}/{v['n']} (median {v['median_pct']:+.2f} %)" for m, v in V[f"{run}_vs_HEUR2"].items()))
    w()

# calibration table for (a) primary
w("### B.2c Target (a) H = 20, Test calibration (slope / calibration-in-the-large / ECE, 10 equal-frequency bins)")
w()
mods = ["HEUR0", "HEUR1", "HEUR2"] + ML
w("| Dataset | " + " | ".join(mods) + " |")
w("|---|" + "---|" * len(mods))
for ds in DSS:
    cells = []
    for m in mods:
        mm = MET[(MET.ds == ds) & (MET.run == "a20") & (MET.fold == "test") & (MET.model == m)]
        cells.append("n/a" if mm.empty else f"{mm.cal_slope.iloc[0]:.2f} / {mm.citl.iloc[0]:+.2f} / {mm.ece.iloc[0]:.3f}")
    w(f"| {ds} | " + " | ".join(cells) + " |")
w()

# =============================================================================================== (b)
for run in ("b20", "b60"):
    w(f"### B.3{'a' if run == 'b20' else 'b'} Target (b) direction at H = {run[1:]}: Test ΔLL in % vs ZERO / vs TREND (Holm p)")
    w()
    hdr = ["CLIM", "TREND", "MOM"] + ML
    w("| Dataset | up share | " + " | ".join(hdr) + " |")
    w("|---|---|" + "---|" * len(hdr))
    rz = {m: skill_rule(run, m, "ZERO") for m in hdr}
    rt = {m: skill_rule(run, m, "TREND") for m in ML + ["MOM", "CLIM"]}
    for ds in DSS:
        mm = MET[(MET.ds == ds) & (MET.run == run) & (MET.fold == "test") & (MET.model == "ZERO")]
        if mm.empty:
            continue
        cells = []
        for m in hdr:
            a = rz[m].loc[ds] if ds in rz[m].index else None
            b = rt[m].loc[ds] if (m in rt and ds in rt[m].index) else None
            s = f"{a.pct:+.2f} (p {a.p_holm:.2f})" if a is not None else "n/a"
            if b is not None:
                s += f" / {b.pct:+.2f} (p {b.p_holm:.2f})"
            cells.append(s)
        w(f"| {ds} | {mm.base.iloc[0]:.3f} | " + " | ".join(cells) + " |")
    w()
    V[f"{run}"] = {}
    for m in ML + ["MOM", "CLIM", "TREND"]:
        pz = rz[m]["pass"].to_dict() if m in rz else {}
        pt = rt[m]["pass"].to_dict() if m in rt else {d: True for d in pz}
        both = {d: bool(pz.get(d, False) and pt.get(d, False)) for d in pz}
        k, n, ins, ok = count_pass(both)
        kz = count_pass(pz)[0]
        kt = count_pass(pt)[0] if m in rt else None
        V[f"{run}"][m] = dict(k_both=k, k_zero=kz, k_trend=kt, n=n, instruments=ins, beats=ok,
                              median_pct_vs_zero=float(rz[m].pct.median()) if m in rz else None,
                              median_pct_vs_trend=float(rt[m].pct.median()) if m in rt else None)
    w("Pass counts (vs ZERO, vs TREND, both): " + "; ".join(
        f"{m} {v['k_zero']}/{v['k_trend']}/{v['k_both']} of {v['n']}" for m, v in V[run].items()))
    w()
    mc = {ds: A["mom_coef"].get(ds, {}).get(run, {}).get("test") for ds in DSS}
    w("MOM baseline: fitted logistic coefficient on sign(C_t − C_{t−20}) in the final Dev fit (positive = momentum, "
      "negative = mean reversion): " + ", ".join(f"{d} {f(c, 3)}" for d, c in mc.items()))
    w()

# =============================================================================================== (c)
w("### B.4 Target (c) setup proxy (DOL onset, 12-bar hold), Test, net R per trade in ATR")
w()
w("| Dataset | TAKE-ALL n / gross / net [95 % CI] | HEUR-F n / net | MOM-F n / net | MR-F n / net | best ML filter (by Test net) n / net [CI] / DSR | PBO (WF) |")
w("|---|---|---|---|---|---|---|")
crule = {}
for ds in DSS:
    t = TR[(TR.ds == ds) & (TR.fold == "test")].set_index("variant")
    if t.empty:
        continue
    dsr = A["dsr"].get(ds, {}).get("per_variant", {})
    ta = t.loc["TAKE-ALL"]
    mlv = [v for v in t.index if v.split(">")[0] in ML]
    best = t.loc[mlv].net.idxmax()
    b = t.loc[best]
    pbo = A["pbo"].get(ds, {})
    w(f"| {ds} | {int(ta.n)} / {ta.gross:+.3f} / {ta.net:+.3f} [{f(ta.get('net_lo'))}, {f(ta.get('net_hi'))}] | "
      f"{int(t.loc['HEUR-F'].n)} / {t.loc['HEUR-F'].net:+.3f} | {int(t.loc['MOM-F'].n)} / {t.loc['MOM-F'].net:+.3f} | "
      f"{int(t.loc['MR-F'].n)} / {t.loc['MR-F'].net:+.3f} | {best}: {int(b.n)} / {b.net:+.3f} "
      f"[{f(b.get('net_lo'))}, {f(b.get('net_hi'))}] / {f(dsr.get(best, {}).get('dsr'), 2)} | "
      f"{f(pbo.get('pbo'), 2)} ({pbo.get('days', 'n/a')} days) |")
    for v in mlv:
        x = t.loc[v]
        ok = (x.n >= 30 and x.net > 0 and np.nan_to_num(x.get("net_lo"), nan=-1) > 0 and x.net > ta.net
              and x.net > t.loc["HEUR-F"].net and np.nan_to_num(x.get("d_all_lo"), nan=-1) > 0
              and dsr.get(v, {}).get("dsr", 0) >= 0.95)
        crule.setdefault(v, {})[ds] = bool(ok)
w()
V["c"] = {}
for m in ML:
    either = {ds: crule.get(f"{m}>0.5", {}).get(ds, False) or crule.get(f"{m}>=q", {}).get(ds, False) for ds in DSS
              if ds in crule.get(f"{m}>0.5", {})}
    k, n, ins, ok = count_pass(either)
    V["c"][m] = dict(k_either=k, n=n, instruments=ins, adds_value=ok,
                     k_gt05=count_pass(crule.get(f"{m}>0.5", {}))[0], k_q=count_pass(crule.get(f"{m}>=q", {}))[0])
w("Pass counts for the (c) rule (n ≥ 30, net > 0 with CI lo > 0, above TAKE-ALL and HEUR-F, CI of the difference "
  "vs TAKE-ALL > 0, DSR ≥ 0.95): " + "; ".join(
      f"{m} p̂>0.5 {v['k_gt05']}, p̂≥q {v['k_q']}, either {v['k_either']} of {v['n']}" for m, v in V["c"].items()))
w()
# net vs gross summary of TAKE-ALL across datasets + non-overlapping
w("TAKE-ALL non-overlapping version (skip onsets while a trade is open), Test: " + "; ".join(
    f"{ds} n {int(r.n_nov)} net {r.net_nov:+.3f}" for ds, r in
    TR[(TR.fold == "test") & (TR.variant == "TAKE-ALL")].set_index("ds").iterrows()))
w()
# full (c) variant table, pooled summary of how many ML variants have net > 0
tt = TR[(TR.fold == "test")]
mlrows = tt[tt.variant.str.split(">").str[0].isin(ML)]
w(f"Across all {len(mlrows)} (dataset × ML-filter) Test variants: net > 0 in {int((mlrows.net > 0).sum())}, "
  f"CI lower bound > 0 in {int((mlrows.net_lo > 0).sum())}, RANDOM-F p < 0.05 in {int((mlrows.rand_p < 0.05).sum())}, "
  f"DSR ≥ 0.95 in {sum(1 for ds in DSS for v, x in A['dsr'].get(ds, {}).get('per_variant', {}).items() if v.split('>')[0] in ML and x['dsr'] >= 0.95)}.")
w()

# =============================================================================================== ablation
w("### B.5 Feature-group ablation (spec 27.3), Test, primary horizons")
w()
w("Contribution of group X = LL(drop-X) − LL(combined) in nats (positive = the group adds value beyond the others). "
  "only-X = ΔLL vs the target's reference (a: HEUR1 with hz kept in every only-X set; b: ZERO; c: CLIM).")
w()
V["ablation"] = {}
for tgt in ("a", "b", "c"):
    run = PRIMARY[tgt]
    w(f"**Target ({tgt}), {run}**")
    w()
    w("| Group | LR: datasets contributing (CI > 0) | LR median contrib | LR median only-X ΔLL | GBM: datasets contributing | GBM median contrib | GBM median only-X ΔLL |")
    w("|---|---|---|---|---|---|---|")
    for g in GROUPS:
        cells = []
        for m in ("LR", "GBM"):
            a = AB[(AB.run == run) & (AB.fold == "test") & (AB.model == m) & (AB.group == g)]
            k = int(((a.contrib > 0) & (a.lo > 0)).sum())
            V["ablation"].setdefault(tgt, {}).setdefault(m, {})[g] = dict(k=k, n=len(a), contributes=k >= 7,
                                                                          median_contrib=float(a.contrib.median()),
                                                                          median_only=float(a.only_dll.median()))
            cells += [f"{k}/{len(a)}", f"{a.contrib.median():+.4f}", f"{a.only_dll.median():+.4f}"]
        w(f"| {g} | " + " | ".join(cells) + " |")
    # WF fold mean contributions
    a = AB[(AB.run == run) & (AB.fold != "test")]
    wfm = a.groupby(["model", "group"]).contrib.median().unstack(0)
    w()
    w("WF-fold median contributions (all datasets × 4 folds): " + "; ".join(
        f"{g} LR {wfm.loc[g, 'LR']:+.4f} GBM {wfm.loc[g, 'GBM']:+.4f}" for g in GROUPS if g in wfm.index))
    w()

# =============================================================================================== permutation importance
w("### B.6 Permutation importance (Δ log loss when the feature / group is permuted) and its stability")
w()
V["perm"] = {}
for tgt in ("a", "b", "c"):
    run = PRIMARY[tgt]
    for m in ("LR", "GBM"):
        gimp = {}
        fimp_test = {}
        wf_rho = []
        for ds in DSS:
            pr = A["perm"].get(ds, {}).get(run, {}).get(m)
            if not pr:
                continue
            if "test" in pr:
                fimp_test[ds] = pd.Series(pr["test"][0])
                gimp[ds] = pd.Series(pr["test"][1])
            folds = [k for k in pr if k.startswith("wf")]
            vecs = [pd.Series(pr[k][0]) for k in folds]
            rh = []
            for i in range(len(vecs)):
                for j in range(i + 1, len(vecs)):
                    rh.append(spearmanr(vecs[i], vecs[j].reindex(vecs[i].index)).statistic)
            if rh:
                wf_rho.append(float(np.nanmean(rh)))
        if not gimp:
            continue
        G = pd.DataFrame(gimp)
        Fm = pd.DataFrame(fimp_test)
        rr = []
        cols = list(Fm.columns)
        for i in range(len(cols)):
            for j in range(i + 1, len(cols)):
                rr.append(spearmanr(Fm[cols[i]], Fm[cols[j]]).statistic)
        top = Fm.median(axis=1).sort_values(ascending=False).head(6)
        V["perm"][f"{tgt}_{m}"] = dict(group_median=G.median(axis=1).to_dict(), wf_rho_mean=float(np.nanmean(wf_rho)),
                                       cross_ds_rho=float(np.nanmean(rr)) if rr else None, top=top.to_dict(),
                                       share_pos_group={g: float((G.loc[g] > 0).mean()) for g in G.index})
        w(f"- ({tgt}) {m}: group importance, median over datasets (nats × 1000): " +
          ", ".join(f"{g} {1000 * v:.2f}" for g, v in G.median(axis=1).sort_values(ascending=False).items()) +
          f". Top single features (median): " + ", ".join(f"{k} {1000 * v:.2f}" for k, v in top.items()) +
          f". Stability: mean pairwise Spearman of feature importances across the 4 WF folds = "
          f"{np.nanmean(wf_rho):.2f} (median over datasets {np.nanmedian(wf_rho):.2f}); across datasets (Test) = "
          f"{(np.nanmean(rr) if rr else float('nan')):.2f}.")
w()

# =============================================================================================== LR15 stability + UNI
w("### B.7 Deployment candidate LR15: coefficient sign stability, calibration and the pooled LR15-UNI fit")
w()
V["lr15"] = {}
V["hmm_stab"] = {}
_HMMC = {}
for _ds in DSS:
    _r = pickle.load(open(os.path.join(OUT, f"run_{_ds}.pkl"), "rb"))["runs"]
    _HMMC[_ds] = {rk: _r[rk]["coefs"].get("HMM") for rk in _r}
    del _r


def coef_stability(model, run):
    """A9 stability + calibration check for a per-dataset logistic (LR15 or the HMM per-regime logistic)."""
    stab, slope_ok = {}, {}
    for ds in DSS:
        cf = _HMMC[ds].get(run) if model == "HMM" else A["lr15"].get(ds, {}).get(run)
        if not cf or "test" not in cf:
            continue
        folds = [k for k in ("wf2", "wf3", "wf4", "wf5", "test") if k in cf]
        Cm = np.array([cf[k]["coef"] for k in folds])
        fin = np.array(cf["test"]["coef"])
        big = np.abs(fin) >= 0.05
        agree = (np.sign(Cm) == np.sign(fin)[None, :]).sum(0)
        stab[ds] = bool(np.all(agree[big] >= int(np.ceil(0.8 * len(folds)))))
        mm = MET[(MET.ds == ds) & (MET.run == run) & (MET.fold == "test") & (MET.model == model)]
        sl = float(mm.cal_slope.iloc[0]) if not mm.empty else float("nan")
        slope_ok[ds] = bool(0.8 <= sl <= 1.25)
    n = len(stab)
    return dict(stable_k=sum(stab.values()), slope_k=sum(slope_ok.values()), n=n,
                stable=sum(stab.values()) >= np.ceil(2 / 3 * n), slope=sum(slope_ok.values()) >= np.ceil(2 / 3 * n))


for tgt in ("a", "b", "c"):
    V["hmm_stab"][tgt] = coef_stability("HMM", PRIMARY[tgt])
for tgt in ("a", "b", "c"):
    run = PRIMARY[tgt]
    stab = {}
    slope_ok = {}
    detail = []
    for ds in DSS:
        cf = A["lr15"].get(ds, {}).get(run)
        if not cf or "test" not in cf:
            continue
        folds = [k for k in ("wf2", "wf3", "wf4", "wf5", "test") if k in cf]
        Cm = np.array([cf[k]["coef"] for k in folds])
        fin = np.array(cf["test"]["coef"])
        big = np.abs(fin) >= 0.05
        agree = (np.sign(Cm) == np.sign(fin)[None, :]).sum(0)
        need = int(np.ceil(0.8 * len(folds)))
        ok = bool(np.all(agree[big] >= need))
        stab[ds] = ok
        mm = MET[(MET.ds == ds) & (MET.run == run) & (MET.fold == "test") & (MET.model == "LR15")]
        sl = float(mm.cal_slope.iloc[0]) if not mm.empty else float("nan")
        slope_ok[ds] = bool(0.8 <= sl <= 1.25)
        unstable = [cf["test"]["cols"][j] for j in np.flatnonzero(big & (agree < need))]
        detail.append(f"{ds}: {len(folds)} fits, {int(big.sum())} coefs ≥ 0.05, unstable {unstable if unstable else 'none'}, slope {sl:.2f}")
    ks = sum(stab.values())
    kc = sum(slope_ok.values())
    V["lr15"][tgt] = dict(stable_k=ks, slope_k=kc, n=len(stab), stable=ks >= np.ceil(2 / 3 * len(stab)),
                          slope=kc >= np.ceil(2 / 3 * len(stab)))
    w(f"- ({tgt}) sign-stable on {ks}/{len(stab)} datasets; Test calibration slope in [0.8, 1.25] on {kc}/{len(stab)}. " +
      " | ".join(detail))
w()
V["uni"] = {}
for rk, U in A["uni"].items():
    tgt = rk[0]
    bench = {"a": ["HEUR1", "HEUR2"], "b": ["ZERO", "TREND"], "c": ["CLIM"]}[tgt]
    rows = []
    for bk in bench:
        dd = {ds: v[f"vs_{bk}"] for ds, v in U["per_ds"].items() if f"vs_{bk}" in v}
        if not dd:
            continue
        dsl = list(dd)
        adj = holm_adj([dd[d]["p"] for d in dsl])
        passes = {d: bool(dd[d]["dll"] > 0 and adj[i] < 0.05) for i, d in enumerate(dsl)}
        k, n, ins, ok = count_pass(passes)
        V["uni"].setdefault(rk, {})[bk] = dict(k=k, n=n, instruments=ins, beats=ok,
                                              median_pct=float(np.median([dd[d]["pct"] for d in dsl])),
                                              per_ds={d: dict(pct=dd[d]["pct"], p_holm=float(adj[i]),
                                                              slope=U["per_ds"][d]["metrics"]["cal_slope"])
                                                      for i, d in enumerate(dsl)})
        rows.append(f"vs {bk}: {k}/{n} datasets (median {np.median([dd[d]['pct'] for d in dsl]):+.2f} %; " +
                    ", ".join(f"{d} {dd[d]['pct']:+.2f}" for d in dsl) + ")")
    if tgt == "c":
        for fk in ("UNI>0.5", "UNI>=q"):
            rows.append(f"{fk} Test net R: " + ", ".join(
                f"{d} n {v[fk]['n']} {f(v[fk].get('net'))} [{f(v[fk].get('net_lo'))}, {f(v[fk].get('net_hi'))}]"
                for d, v in U["per_ds"].items() if fk in v))
        # A9 "LR15-UNI also beats the benchmark" for (c): the (c) value rule without the DSR term (no DSR is
        # computed for the pooled fit; lenient, see section C10), either filter, >= 7 datasets and >= 4 instruments.
        upass = {}
        for d, v in U["per_ds"].items():
            t_ = TR[(TR.ds == d) & (TR.fold == "test")].set_index("variant")
            ta_net, hf_net = t_.loc["TAKE-ALL"].net, t_.loc["HEUR-F"].net
            ok_any = False
            for fk in ("UNI>0.5", "UNI>=q"):
                x = v.get(fk, {})
                if (x.get("n", 0) >= 30 and x.get("net", -1) > 0 and np.nan_to_num(x.get("net_lo", -1), nan=-1) > 0
                        and x["net"] > ta_net and x["net"] > hf_net
                        and np.nan_to_num(x.get("d_all_lo", -1), nan=-1) > 0):
                    ok_any = True
            upass[d] = ok_any
        k, n, ins, ok = count_pass(upass)
        V["uni"].setdefault(rk, {})["c_rule"] = dict(k=k, n=n, instruments=ins, beats=ok)
        rows.append(f"(c) rule without DSR passed on {k}/{n} datasets")
    w(f"- LR15-UNI {rk} (n_dev {U['n_dev']}): " + "; ".join(rows))
w()

# =============================================================================================== shuffle null
w("### B.8 Shuffled-label null (labels circularly shifted within Dev, 5 offsets), Test ΔLL vs the benchmark (nats)")
w()
shf = pd.DataFrame(A["shuffle"])
for (run, m), g in shf.groupby(["run", "model"]):
    w(f"- {run} {m} vs {g.bench.iloc[0]}: " + "; ".join(
        f"{r.ds} real {r.real:+.4f} null [{min(r.null):+.4f}, {max(r.null):+.4f}]" for r in g.itertuples()))
w()

# =============================================================================================== WF stability summary
w("### B.9 Walk-forward folds (validation blocks inside Dev): median ΔLL % vs the primary benchmark across datasets × folds, and share of folds with ΔLL > 0")
w()
for run, bk in (("a20", "HEUR1"), ("a20", "HEUR2"), ("a60", "HEUR1"), ("b20", "ZERO"), ("b20", "TREND"), ("b60", "ZERO"), ("c12", "CLIM")):
    g = WF[(WF.run == run) & (WF.bench == bk)]
    if g.empty:
        continue
    s = g.groupby("model").agg(med=("pct", "median"), pos=("dll", lambda x: float((x > 0).mean())), n=("dll", "size"))
    s = s.loc[[m for m in s.index if m not in ("CLIM",) or run[0] != "c"]]
    w(f"- {run} vs {bk}: " + "; ".join(f"{m} {r.med:+.2f} % ({100 * r.pos:.0f} % of {int(r.n)})" for m, r in s.iterrows()))
w()

# =============================================================================================== deployment
dep = {}
for tgt, key in (("a", "a20_vs_HEUR1"), ("b", "b20"), ("c", "c")):
    passes_rule = V[key]["LR15"]["beats"] if tgt == "a" else (V[key]["LR15"]["beats"] if tgt == "b" else V[key]["LR15"]["adds_value"])
    hmm_rule = V[key]["HMM"]["beats"] if tgt != "c" else V[key]["HMM"]["adds_value"]
    uni_ok = False
    if tgt == "a":
        uni_ok = V["uni"].get("a20", {}).get("HEUR1", {}).get("beats", False)
    elif tgt == "b":
        uni_ok = V["uni"].get("b20", {}).get("ZERO", {}).get("beats", False) and V["uni"].get("b20", {}).get("TREND", {}).get("beats", False)
    else:
        uni_ok = V["uni"].get("c12", {}).get("c_rule", {}).get("beats", False)
    hs = V["hmm_stab"][tgt]
    dep[tgt] = dict(lr15_rule=bool(passes_rule), hmm_rule=bool(hmm_rule), stable=bool(V["lr15"][tgt]["stable"]),
                    slope=bool(V["lr15"][tgt]["slope"]), uni=bool(uni_ok),
                    hmm_stable=bool(hs["stable"]), hmm_slope=bool(hs["slope"]),
                    deploy=bool(passes_rule and V["lr15"][tgt]["stable"] and V["lr15"][tgt]["slope"] and uni_ok),
                    # the HMM route has no pooled (UNI) analogue: HMM states are fitted per dataset and are not
                    # comparable across datasets; it is reported, and flagged for review if it ever passes
                    hmm_route=bool(hmm_rule and hs["stable"] and hs["slope"]))
V["deployment"] = dep
w("### B.10 Deployment rule (A9)")
w()
for tgt, d in dep.items():
    w(f"- ({tgt}) LR15 passes target rule: {d['lr15_rule']}; coefficients stable: {d['stable']}; calibration slope "
      f"OK: {d['slope']}; LR15-UNI beats benchmark: {d['uni']} → **deploy: {d['deploy']}**. HMM per-regime logistic "
      f"passes target rule: {d['hmm_rule']} (stable {d['hmm_stable']}, slope OK {d['hmm_slope']}; HMM route "
      f"{d['hmm_route']})")
w()

with open(os.path.join(OUT, "tables.md"), "w") as fh:
    fh.write("\n".join(L))


def _js(o):
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    return str(o)


with open(os.path.join(OUT, "verdicts.json"), "w") as fh:
    json.dump(V, fh, indent=1, default=_js)
print("\n".join(L))
