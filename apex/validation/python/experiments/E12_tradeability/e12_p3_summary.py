"""E12 Part 3 summary (pre-registration A7): TQ terciles, H3a-H3d, decision rule, sensitivities.
Reads out/p3/<tag>.npz written by e12_part23.py. Writes results/p3_cells.csv, results/p3_summary.txt."""
import glob
import os
import sys
import numpy as np
import pandas as pd
from scipy.stats import rankdata
import e12lib as L

sys.path.insert(0, os.path.dirname(L.HERE))
sys.path.insert(0, os.path.join(os.path.dirname(L.HERE), ".."))
from apexstats import benjamini_hochberg  # noqa: E402

DATASETS = [("NQ", "1m", "NQL"), ("NQ", "5m", "NQL"), ("NQ", "15m", "NQL"), ("NQ", "1h", "NQL"),
            ("ES", "1h", "C1H"), ("YM", "1h", "C1H"), ("RTY", "1h", "C1H"),
            ("ES", "5m", "C1M"), ("ES", "15m", "C1M"), ("YM", "5m", "C1M"), ("YM", "15m", "C1M"),
            ("RTY", "5m", "C1M"), ("RTY", "15m", "C1M"), ("CL", "5m", "C1M"), ("CL", "15m", "C1M"),
            ("GC", "5m", "C1M"), ("GC", "15m", "C1M"), ("BTC", "1h", "BTC1H")]
INSTRS = {"NQ": ["NQ", "MNQ"], "ES": ["ES", "MES"], "YM": ["YM"], "RTY": ["RTY"], "GC": ["GC"], "CL": ["CL"], "BTC": ["BTC"]}
B = 5000
B_RHO = 2000


def cell_arrays(Z, instr, rule, pn, seg, scen):
    k = f"{rule}|{pn}|{seg}"
    tr = Z[k + "|tr"]
    if tr.size == 0:
        return None
    S, D, EM, C = Z[k + "|S"], Z[k + "|D"], Z[k + "|EM"], Z[k + "|C"]
    c_t = L.cost_price(instr, C, scen)
    Rw = np.where(np.isfinite(D), np.minimum(D, EM), EM)
    TQ = (Rw - c_t) / (S + c_t)
    CMR = c_t / EM
    CRR = c_t / S
    d, ent, ex, stp = tr[:, 1], tr[:, 2], tr[:, 3], tr[:, 6]
    Se = np.abs(ent - stp)
    c_e = L.cost_price(instr, ent, scen)
    mv = d * (ex - ent)
    Rn = (mv - c_e) / (Se + c_e)
    Rg = mv / Se
    return dict(TQ=TQ, CMR=CMR, CRR=CRR, Rn=Rn, Rg=Rg, complete=np.isfinite(D), reason=tr[:, 5], t=tr[:, 0])


def diff_test(xb, xt, seed):
    rb = L.mbb_mean_reps(xb, 10, B, seed)
    rt = L.mbb_mean_reps(xt, 10, B, seed + 1)
    dd = rb - rt
    diff = xb.mean() - xt.mean()
    p = (1 + np.sum(dd >= 0)) / (B + 1)
    return diff, np.percentile(dd, 2.5), np.percentile(dd, 97.5), p


def mean_ci(x, seed):
    if len(x) < 2:
        return np.nan, np.nan, np.nan
    r = L.mbb_mean_reps(x, 10, B, seed)
    return x.mean(), np.percentile(r, 2.5), np.percentile(r, 97.5)


def rho_ci(a, b, seed):
    n = len(a)
    if n < 30:
        return np.nan, np.nan, np.nan
    ra, rb = rankdata(a), rankdata(b)
    rho = np.corrcoef(ra, rb)[0, 1]
    idx = L.mbb_indices(n, 10, B_RHO, seed)
    vals = np.empty(B_RHO)
    for i in range(0, B_RHO, 200):
        A = ra[idx[i:i + 200]]
        Bb = rb[idx[i:i + 200]]
        A = A - A.mean(1, keepdims=True)
        Bb = Bb - Bb.mean(1, keepdims=True)
        vals[i:i + 200] = (A * Bb).sum(1) / np.sqrt((A * A).sum(1) * (Bb * Bb).sum(1))
    return rho, np.percentile(vals, 2.5), np.percentile(vals, 97.5)


def analyse(Z, instr, rule, pn, scen, complete_only=False, seed=1, full=True):
    I = cell_arrays(Z, instr, rule, pn, "IS", scen)
    O = cell_arrays(Z, instr, rule, pn, "OOS", scen)
    r = dict(n_is=0 if I is None else len(I["TQ"]), n_oos=0 if O is None else len(O["TQ"]))
    if I is None or O is None or r["n_is"] < 3:
        r["evaluable"] = False
        return r
    if complete_only:
        I = {k: v[I["complete"]] for k, v in I.items()}
        O = {k: v[O["complete"]] for k, v in O.items()}
        r["n_is"], r["n_oos"] = len(I["TQ"]), len(O["TQ"])
        if r["n_is"] < 3:
            r["evaluable"] = False
            return r
    q1, q2 = np.quantile(I["TQ"], [1 / 3, 2 / 3])
    bot = O["TQ"] < q1
    top = O["TQ"] >= q2
    mid = ~bot & ~top
    r.update(q1=q1, q2=q2, n_bot=int(bot.sum()), n_mid=int(mid.sum()), n_top=int(top.sum()),
             inc_no_target_oos=float(1 - O["complete"].mean()),
             Rn_all=O["Rn"].mean(), Rg_all=O["Rg"].mean(),
             Rn_bot=O["Rn"][bot].mean() if bot.any() else np.nan, Rn_mid=O["Rn"][mid].mean() if mid.any() else np.nan,
             Rn_top=O["Rn"][top].mean() if top.any() else np.nan,
             Rg_bot=O["Rg"][bot].mean() if bot.any() else np.nan, Rg_top=O["Rg"][top].mean() if top.any() else np.nan,
             TQ_oos_med=np.median(O["TQ"]), CRR_oos_med=np.median(O["CRR"]), CMR_oos_med=np.median(O["CMR"]))
    r["evaluable"] = bool(bot.sum() >= 30 and top.sum() >= 30)
    if r["evaluable"]:
        r["d_net"], r["d_net_lo"], r["d_net_hi"], r["p_net"] = diff_test(O["Rn"][bot], O["Rn"][top], seed)
        r["holds"] = bool(r["d_net"] < 0 and r["d_net_hi"] < 0)
        if full:
            r["d_gross"], r["d_gross_lo"], r["d_gross_hi"], r["p_gross"] = diff_test(O["Rg"][bot], O["Rg"][top], seed + 7)
    if full:
        poor = O["TQ"] < 0.5
        mg = (O["TQ"] >= 0.5) & (O["TQ"] < 1.0)
        ok = O["TQ"] >= 1.0
        r["n_poor"], r["n_marg"], r["n_ok"] = int(poor.sum()), int(mg.sum()), int(ok.sum())
        r["Rn_poor"], r["Rn_poor_lo"], r["Rn_poor_hi"] = mean_ci(O["Rn"][poor], seed + 11)
        r["Rn_marg"] = O["Rn"][mg].mean() if mg.any() else np.nan
        r["Rn_ok"], r["Rn_ok_lo"], r["Rn_ok_hi"] = mean_ci(O["Rn"][ok], seed + 13)
        r["Rg_poor"] = O["Rg"][poor].mean() if poor.any() else np.nan
        r["Rg_ok"] = O["Rg"][ok].mean() if ok.any() else np.nan
        r["h3c"] = bool(poor.sum() >= 30 and r["Rn_poor_hi"] < 0)
        for nm, x in (("TQ", O["TQ"]), ("negCRR", -O["CRR"]), ("negCMR", -O["CMR"])):
            r[f"rho_{nm}"], r[f"rho_{nm}_lo"], r[f"rho_{nm}_hi"] = rho_ci(x, O["Rn"], seed + 17)
        r["rho_TQ_gross"], r["rho_TQ_gross_lo"], r["rho_TQ_gross_hi"] = rho_ci(O["TQ"], O["Rg"], seed + 19)
        rs = cell_arrays(Z, instr, rule, pn, "OOS", scen)["reason"]
        r["share_stop"] = float(np.mean((rs == 1) | (rs == 3)))
        r["share_target"] = float(np.mean(rs == 2))
        r["share_time"] = float(np.mean(rs == 0))
    return r


rows = []
seed = 100
for ser, tf, src in DATASETS:
    for gv in (1, 2):
        tag = f"{ser}_{tf}_{src}" + ("" if gv == 1 else "_g2")
        f = L.OUT + f"/p3/{tag}.npz"
        if not os.path.exists(f):
            continue
        Z = dict(np.load(f))
        for instr in INSTRS[ser]:
            for pn in ("P0", "P1", "P2"):
                configs = [("BASE", "sp", False, True)] if gv == 2 else [
                    ("BASE", "sp", False, True), ("LOW", "sp", False, False), ("STRESS", "sp", False, False),
                    ("BASE", "sf", False, False), ("BASE", "sp", True, False)]
                for scen, rule, co, full in configs:
                    seed += 31
                    r = analyse(Z, instr, rule, pn, scen, co, seed, full)
                    cfg = f"{scen}|{rule}|{'complete' if co else 'all'}|g{gv}"
                    r.update(dataset=f"{instr}_{tf}_{src}", series=ser, instr=instr, tf=tf, src=src, proxy=pn, cfg=cfg,
                             is_end=str(Z["ts_split"]), period=f"{str(Z['ts0'])[:10]}..{str(Z['ts_end'])[:10]}")
                    rows.append(r)
        print(tag, "done", flush=True)

R = pd.DataFrame(rows)
# BH across all evaluable cells (all proxies), primary config
prim = (R.cfg == "BASE|sp|all|g1") & (R.evaluable == True)  # noqa: E712
rej, padj = benjamini_hochberg(R.loc[prim, "p_net"].values, q=0.10)
R.loc[prim, "p_net_bh"] = padj
R.loc[prim, "bh_rej"] = rej
R.to_csv(L.RES + "/p3_cells.csv", index=False, float_format="%.5g")

lines = []


def say(s=""):
    print(s)
    lines.append(s)


def verdict(cfg, label):
    m = (R.cfg == cfg) & (R.evaluable == True) & (R.proxy == "P0")  # noqa: E712
    P0 = R[m]
    k = int(P0.holds.sum())
    ne = len(P0)
    other = sorted(set(P0.loc[P0.holds == True, "series"]) - {"NQ"})  # noqa: E712
    other_i = sorted(set(P0.loc[P0.holds == True, "instr"]) - {"NQ", "MNQ"})  # noqa: E712
    share = k / ne if ne else np.nan
    sup = (ne > 0) and share >= 0.60 and len(other) >= 2
    say(f"[{label}] cfg={cfg}: P0 evaluable cells {ne}, H3a holds in {k} ({share:.0%}); non-NQ price series holding: "
        f"{other} (instruments: {other_i}) -> H3a {'SUPPORTED' if sup else 'NOT SUPPORTED'}")
    for pn in ("P1", "P2"):
        mm = (R.cfg == cfg) & (R.evaluable == True) & (R.proxy == pn)  # noqa: E712
        say(f"    {pn}: evaluable {int(mm.sum())}, holds {int(R.loc[mm, 'holds'].sum())}")
    return sup


say("E12 Part 3 summary. H3a: OOS mean R_net(bottom TQ tercile) - mean R_net(top) < 0, MBB 95% CI excludes 0.")
verdict("BASE|sp|all|g1", "PRIMARY")
verdict("LOW|sp|all|g1", "cost LOW")
verdict("STRESS|sp|all|g1", "cost STRESS")
verdict("BASE|sf|all|g1", "stop-first")
verdict("BASE|sp|complete|g1", "complete-only")
say(f"BH q=0.10 over {int(prim.sum())} evaluable primary cells (all proxies): {int(np.sum(rej))} rejections")
cols = ["dataset", "proxy", "n_is", "n_oos", "n_bot", "n_top", "Rn_bot", "Rn_top", "d_net", "d_net_lo", "d_net_hi",
        "p_net", "p_net_bh", "d_gross", "d_gross_lo", "d_gross_hi", "Rn_poor", "Rn_poor_lo", "Rn_poor_hi", "n_poor",
        "rho_TQ", "rho_negCRR", "rho_negCMR", "inc_no_target_oos"]
say(R.loc[R.cfg == "BASE|sp|all|g1", cols].to_string(index=False, float_format=lambda x: f"{x:.3f}"))
open(L.RES + "/p3_summary.txt", "w").write("\n".join(lines) + "\n")
