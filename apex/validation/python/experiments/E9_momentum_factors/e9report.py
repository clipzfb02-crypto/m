"""E9: render the result CSVs in out/ as markdown tables (out/report_tables.md). No statistic is computed here
beyond medians/counts of the stored results."""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e9lib as L  # noqa: E402

O = L.OUT


def r(name):
    return pd.read_csv(os.path.join(O, name))


def f3(x):
    return "n/a" if x is None or (isinstance(x, float) and not np.isfinite(x)) else f"{x:+.3f}"


def ci(e, lo, hi):
    return f"{e:+.3f} [{lo:+.3f}, {hi:+.3f}]"


def md(df, floatfmt="{:.3f}"):
    cols = list(df.columns)
    out = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for _, row in df.iterrows():
        cells = []
        for c in cols:
            v = row[c]
            if isinstance(v, (float, np.floating)):
                cells.append("n/a" if not np.isfinite(v) else floatfmt.format(v))
            else:
                cells.append(str(v))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def main():
    S = []
    # data
    rows = []
    for nm in L.DATASETS:
        info = json.load(open(os.path.join(O, f"data_log_{nm}.json")))
        z = np.load(os.path.join(O, f"feat_{nm}.npz"))
        n = len(z["y20"])
        _, oos, cut = L.split(n, 20)
        rows.append(dict(dataset=nm, group=L.GROUP[nm], bars=n, start=info["start"][:10], end=info["end"][:10],
                         bars_per_session=info["bars_per_session"],
                         oos_from=str(pd.Timestamp(int(z["t_ns"][cut])))[:10]))
    S.append("### data\n" + md(pd.DataFrame(rows), "{:.0f}"))
    # Q1
    p = r("res_q1_pca.csv")
    S.append("### Q1 PCA per dataset (IS)\n" + md(p[["ds", "n_is", "ev1", "ev2", "ev3", "ev4", "ev5", "k80", "k90", "pr"]]))
    pr = r("res_q1_pairs.csv")
    red = pr[pr.redundant].sort_values("med", key=np.abs, ascending=False)
    S.append(f"### Q1 redundant pairs ({len(red)} of {len(pr)})\n" + md(red[["a", "b", "med", "min", "max"]], "{:+.2f}"))
    near = pr[(~pr.redundant) & (pr.med.abs() >= 0.5)].sort_values("med", key=np.abs, ascending=False)
    S.append(f"### Q1 pairs with 0.5 <= |median rho| but not redundant ({len(near)})\n" +
             md(near[["a", "b", "med", "min", "max"]], "{:+.2f}"))
    S.append("### Q1 clusters\n" + md(r("res_q1_clusters.csv"), "{:.0f}"))
    m = pd.read_csv(os.path.join(O, "res_q1_median_rho.csv"), index_col=0)
    S.append("### Q1 median Spearman matrix\n" + md(m.reset_index().rename(columns={"index": "f"}), "{:+.2f}"))
    u = pd.read_csv(os.path.join(O, "res_q1_unsigned_median.csv"), index_col=0)
    S.append("### Q1 unsigned vs |dir| (median)\n" + md(u.T.reset_index().rename(columns={"index": "vs"}), "{:+.2f}"))
    # factors
    fd = json.load(open(os.path.join(O, "res_factor_defs.json")))
    S.append("### factor defs\n```\n" + json.dumps(fd, indent=1)[:4000] + "\n```")
    S.append("### orthogonality (IS Spearman)\n" + md(r("res_factor_ortho.csv"), "{:+.3f}"))
    # T1/T2
    u = r("res_useful.csv")
    for H in (20, 60):
        S.append(f"### T1/T2 summary H={H}\n" + md(u[u.H == H].drop(columns=["H"]), "{:+.3f}"))
    j = r("res_t12_oos_judged.csv")
    for H in (20, 60):
        jj = j[(j.H == H) & j.signal.isin(["TREND", "MOMCHG", "STRETCH", "b1", "dol"])].copy()
        jj["oos"] = [ci(a, b, c) for a, b, c in zip(jj.ic, jj.lo, jj.hi)]
        S.append(f"### A-set per dataset H={H}\n" + md(jj[["ds", "signal", "n", "oos", "ic_is", "pz", "bh", "pic"]],
                                                        "{:+.4f}"))
    # pivot: OOS IC by signal x dataset
    for H in (20, 60):
        pv = j[j.H == H].pivot(index="signal", columns="ds", values="ic")[L.DATASETS]
        S.append(f"### OOS IC matrix H={H}\n" + md(pv.reset_index(), "{:+.3f}"))
    t = r("res_t12_primary.csv")
    for H in (20, 60):
        pv = t[(t.H == H) & (t.seg == "IS")].pivot(index="signal", columns="ds", values="ic")[L.DATASETS]
        S.append(f"### IS IC matrix H={H}\n" + md(pv.reset_index(), "{:+.3f}"))
    # robustness
    oe = r("res_t12_openentry.csv")
    mrg = oe.merge(j[j.H == 20][["ds", "signal", "ic"]], on=["ds", "signal"], suffixes=("_open", "_close"))
    mrg["d"] = mrg.ic_open - mrg.ic_close
    S.append("### open-entry robustness (H=20 OOS): |IC_open - IC_close| by signal (max over datasets)\n" +
             md(mrg.groupby("signal").d.apply(lambda x: x.abs().max()).reset_index(), "{:.4f}"))
    rg = r("res_t12_asregistered.csv")
    rg["ds0"] = rg.ds.str.replace("@reg", "", regex=False)
    mm = rg[rg.seg == "OOS"].merge(t[t.seg == "OOS"][["ds", "H", "signal", "ic", "lo", "hi"]],
                                    left_on=["ds0", "H", "signal"], right_on=["ds", "H", "signal"],
                                    suffixes=("_reg", "_rep"))
    mm["d"] = mm.ic_reg - mm.ic_rep
    mm["ex_reg"] = np.sign(mm.lo_reg) == np.sign(mm.hi_reg)
    mm["ex_rep"] = np.sign(mm.lo_rep) == np.sign(mm.hi_rep)
    g = mm.groupby("ds0").agg(max_abs_d=("d", lambda x: x.abs().max()), median_abs_d=("d", lambda x: x.abs().median()),
                              ci_status_changes=("ex_reg", lambda x: int((x != mm.loc[x.index, "ex_rep"]).sum())))
    S.append("### as-registered vs repaired (OOS IC, all signals, both H)\n" + md(g.reset_index(), "{:.4f}"))
    mi = rg[rg.seg == "IS"].merge(t[t.seg == "IS"][["ds", "H", "signal", "ic"]], left_on=["ds0", "H", "signal"],
                                  right_on=["ds", "H", "signal"], suffixes=("_reg", "_rep"))
    mi["d"] = mi.ic_reg - mi.ic_rep
    gi = mi.groupby("ds0").d.agg(lambda x: x.abs().max())
    S.append("### as-registered vs repaired (IS IC max |d|)\n" + md(gi.reset_index(), "{:.4f}"))
    # T3
    c = r("res_t3_cells.csv")
    for H in (20, 60):
        cc = c[(c.H == H) & (c.seg == "OOS")]
        pv = cc.pivot_table(index=["factor", "cell"], columns="group", values="ic", aggfunc="median")
        cnt = cc.groupby(["factor", "cell"]).apply(lambda g: f"{int(((g.lo > 0) & g.holm).sum())}+/"
                                                   f"{int(((g.hi < 0) & g.holm).sum())}-/{len(g)}")
        pv["holm_sig(+/-/n)"] = cnt
        S.append(f"### T3 OOS median IC by regime cell H={H}\n" + md(pv.reset_index(), "{:+.3f}"))
    d = r("res_t3_diffs.csv")
    for H in (20, 60):
        dd = d[(d.H == H) & (d.seg == "OOS")]
        g = dd.groupby(["factor", "family"]).apply(lambda g: pd.Series(dict(
            median_diff=g.ic.median(), holm_pos=int(((g.lo > 0) & g.holm).sum()),
            holm_neg=int(((g.hi < 0) & g.holm).sum()),
            groups_pos=",".join(sorted(g[(g.lo > 0) & g.holm].group.unique())),
            groups_neg=",".join(sorted(g[(g.hi < 0) & g.holm].group.unique())), n=len(g))))
        S.append(f"### T3 OOS regime differences H={H}\n" + md(g.reset_index(), "{:+.3f}"))
    # T4
    s4 = r("res_t4_summary.csv")
    for H in (20, 60):
        S.append(f"### T4 summary H={H}\n" + md(s4[s4.H == H].drop(columns=["H"]), "{:+.4f}"))
    t4 = r("res_t4.csv")
    for H in (20, 60):
        tt = t4[(t4.H == H) & t4.model.isin(["a_TREND", "b_T+M+S", "d_ridge22"])].copy()
        tt["dIC"] = [ci(a, b, c_) for a, b, c_ in zip(tt.dic, tt.dlo, tt.dhi)]
        S.append(f"### T4 per dataset H={H}\n" + md(tt[["ds", "model", "ic", "ic_base", "dIC", "coef"]], "{:+.4f}"))
    # T5
    a5 = r("res_t5.csv")
    cols = ["ds", "H", "rhobar_IS", "neff_IS", "pr_IS", "neff_OOS", "acc_min", "acc_mean", "acc_max", "ic_S", "ic_S_lo",
            "ic_S_hi", "ic_S_IS", "best_vote_is", "best_vote_oos_ic", "ic_TREND"]
    for H in (20, 60):
        S.append(f"### T5 H={H}\n" + md(a5[a5.H == H][cols], "{:+.3f}"))
    b5 = r("res_t5_buckets.csv")
    for H in (20, 60):
        bb = b5[(b5.H == H) & (b5.absS.isin(["ge8", "all"]))]
        S.append(f"### T5 buckets H={H}\n" + md(bb.drop(columns=["H", "group"]), "{:.3f}"))
        pv = b5[(b5.H == H) & ~b5.absS.isin(["ge8", "all"])].copy()
        pv["absS"] = pv.absS.astype(int)
        g = pv.groupby("absS").agg(n=("n", "sum"), hit_median=("hit", "median"), p_naive_median=("p_naive", "median"),
                                   n_ds=("ds", "count"))
        S.append(f"### T5 by |S| (medians over datasets) H={H}\n" + md(g.reset_index(), "{:.3f}"))
    c5 = r("res_t5_drowning.csv")
    for H in (20, 60):
        g = c5[c5.H == H].groupby("k").agg(rho_dol=("rho_dol", "median"), rho_trend=("rho_trend", "median"),
                                           ic=("ic", "median"))
        S.append(f"### T5 drowning (medians over datasets) H={H}\n" + md(g.reset_index(), "{:+.3f}"))
    # Q4
    q = r("res_q4.csv")
    cols = ["group", "p", "H", "n_div", "n_nodiv", "mean_div", "mean_nodiv", "dmean", "dmean_lo", "dmean_hi",
            "prev_div", "prev_nodiv", "dprev", "dprev_lo", "dprev_hi", "p_test", "holm", "dmean_H1", "dmean_H2",
            "dprev_H1", "dprev_H2", "pass", "nblocks"]
    S.append("### Q4\n" + md(q[cols], "{:+.3f}"))
    S.append("### Q4 sides and refs\n" + md(q[["group", "p", "H", "dmean_side-1", "n_div_side-1", "dmean_side1",
                                              "n_div_side1", "mean_allpiv", "prev_allpiv"]], "{:+.3f}"))
    ab = r("res_q4_allbars.csv")
    g = ab.groupby(["group", "H", "side"]).agg(mean_yrev=("mean_yrev", "median"), p_rev=("p_rev", "median")).reset_index()
    S.append("### Q4 all-bar base rates (median over datasets)\n" + md(g, "{:+.3f}"))
    S.append("### Q4 per dataset\n" + md(r("res_q4_per_ds.csv"), "{:+.3f}"))
    with open(os.path.join(O, "report_tables.md"), "w") as fh:
        fh.write("\n\n".join(S) + "\n")
    print("written", os.path.join(O, "report_tables.md"))


if __name__ == "__main__":
    main()
