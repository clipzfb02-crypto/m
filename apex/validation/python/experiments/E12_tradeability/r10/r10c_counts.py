"""R10 (2026-12-04): recount of the report's verdicts and prose ranges from E12's result files (R10's own code).
usage: r10c_counts.py [RESULTS_DIR]"""
import os
import sys
import numpy as np
import pandas as pd

RES = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results")
P = pd.read_csv(os.path.join(RES, "p3_cells.csv"))
ev = P.evaluable.astype(str) == "True"


def cnt(cfg, proxy="P0"):
    m = (P.cfg == cfg) & ev & (P.proxy == proxy)
    x = P[m]
    hold = (x.d_net < 0) & (x.d_net_hi < 0)
    rev = (x.d_net > 0) & (x.d_net_lo > 0)
    return len(x), int(hold.sum()), int(rev.sum()), x


print("H3a (P0): evaluable, holds, reversed with CI excluding 0")
for cfg in ("BASE|sp|all|g1", "LOW|sp|all|g1", "STRESS|sp|all|g1", "BASE|sf|all|g1", "BASE|sp|complete|g1", "BASE|sp|all|g2"):
    n, k, r, _ = cnt(cfg)
    print(f"  {cfg}: {n}, {k}, {r}")
for pn in ("P1", "P2"):
    n, k, r, x = cnt("BASE|sp|all|g1", pn)
    print(f"  {pn}: evaluable {n}, holds {k} {list(x.loc[(x.d_net < 0) & (x.d_net_hi < 0), 'dataset'])}, reversed {r}")
pr = P[(P.cfg == "BASE|sp|all|g1") & ev]
print(f"  BH: cells {len(pr)}, rejections {int((pr.bh_rej.astype(str) == 'True').sum())}, min adjusted p {pr.p_net_bh.min():.3f}")
_, _, _, x = cnt("BASE|sp|all|g1")
print(f"H3b: d_gross CI includes 0 in {int(((x.d_gross_lo <= 0) & (x.d_gross_hi >= 0)).sum())}; positive excl. "
      f"{int((x.d_gross_lo > 0).sum())} (n_oos {sorted(x.loc[x.d_gross_lo > 0, 'n_oos'].astype(int))}); negative excl. {int((x.d_gross_hi < 0).sum())}")
h3c = (x.n_poor >= 30) & (x.Rn_poor_hi < 0)
print(f"H3c: holds in {int(h3c.sum())} {list(x.loc[h3c, 'dataset'])}; OK band worse in {int((x.Rn_ok[h3c] < x.Rn_poor[h3c]).sum())}")
print(f"H3d: rho(TQ)<0 excl {int((x.rho_TQ_hi < 0).sum())}; rho(-CRR)>0 excl {int((x.rho_negCRR_lo > 0).sum())}; "
      f"rho(-CMR)>0 excl {int((x.rho_negCMR_lo > 0).sum())}; rho(-CMR) CI incl 0 {int(((x.rho_negCMR_lo <= 0) & (x.rho_negCMR_hi >= 0)).sum())}")
# dependence: NQ/MNQ and ES/MES share trades
x = x.assign(key=x.series + "_" + x.tf + "_" + x.src)
u = x.groupby("key").agg(rev=("d_net_lo", lambda s: bool((s > 0).any())), hold=("d_net_hi", lambda s: bool((s < 0).any())))
print(f"  by price series x TF: {len(u)} cells, reversed in {int(u.rev.sum())} (any instrument), holds in {int(u.hold.sum())}")
# A10
A = pd.read_csv(os.path.join(RES, "h3e_confirmation.csv"))
e = A[A.evaluable.astype(str) == "True"]
print(f"A10: evaluable rows {len(e)}; POOR worse than OK {int((e.d_poor_ok < 0).sum())}; CI excludes 0 {int((e.d_hi < 0).sum())}; "
      f"NQ primary holds {int(((A.instr == 'NQ') & (A.role == 'primary') & (A.h3e_holds.astype(str) == 'True')).sum())} of 3; "
      f"TQ bottom > top in {int((A.Rn_TQbot > A.Rn_TQtop).sum())} of {len(A)}")
# T3d: NQ 1m quintiles, realised vs drag
Q = pd.read_csv(os.path.join(RES, "p3_diag_crr_quintiles.csv"))
print("T3d columns:", list(Q.columns)[:12])
# B2 prose ranges
B = pd.read_csv(os.path.join(RES, "p2_all.csv"))
fut = B.instr != "BTC"
a = B[B.label == "all_bars|swing_p3_buf0.10"]
print(f"B2 all bars: S ATR p50 {a.S_atr_p50.min():.2f}-{a.S_atr_p50.max():.2f}; D ATR p50 {a.D_atr_p50.min():.2f}-{a.D_atr_p50.max():.2f}; "
      f"RRn p50 futures {a[a.instr != 'BTC'].RRn_p50.min():.2f}-{a[a.instr != 'BTC'].RRn_p50.max():.2f}; "
      f"P(RRn>=1) futures {a[a.instr != 'BTC'].share_RRn_ge1.min():.3f}-{a[a.instr != 'BTC'].share_RRn_ge1.max():.3f}; "
      f"P(RRn>=2) futures {a[a.instr != 'BTC'].share_RRn_ge2.min():.3f}-{a[a.instr != 'BTC'].share_RRn_ge2.max():.3f}; "
      f"RRg p50 {a.RRg_p50.min():.2f}-{a.RRg_p50.max():.2f}; no stop {a.inc_no_stop.min():.3f}-{a.inc_no_stop.max():.3f}; "
      f"no target {a.inc_no_target.min():.3f}-{a.inc_no_target.max():.3f}")
for tf in ("1m", "5m", "15m", "1h"):
    e6 = a[(a.tf == tf) & a.instr.isin(["NQ", "MNQ", "ES", "MES", "YM", "RTY"])]
    print(f"  E-mini {tf}: P(CRR>=0.10) {e6.share_CRR_ge010.min():.3f}-{e6.share_CRR_ge010.max():.3f}")
o = B[(B.label == "P1_onsets|swing_p3_buf0.10")]
print(f"P1 onsets: S ATR p50 {o.S_atr_p50.min():.2f}-{o.S_atr_p50.max():.2f}; D ATR p50 {o.D_atr_p50.min():.2f}-{o.D_atr_p50.max():.2f}; "
      f"RRn p50 futures {o[o.instr != 'BTC'].RRn_p50.min():.2f}-{o[o.instr != 'BTC'].RRn_p50.max():.2f}")
m = o.merge(a, on=["src", "tf", "series", "instr"], suffixes=("_on", "_all"))
print(f"  onset CRR p50 below all-bars CRR p50 in {int((m.CRR_p50_on < m.CRR_p50_all).sum())} of {len(m)}")
for lab in ("sweep_events|swing_p3_buf0.10", "sweep_events|swept_level_stop"):
    s = B[(B.label == lab) & B.tf.isin(["15m", "1h"])]
    print(f"  {lab} 15m/1h: S ATR p50 {s.S_atr_p50.min():.2f}-{s.S_atr_p50.max():.2f}; RRn p50 {s.RRn_p50.min():.2f}-{s.RRn_p50.max():.2f}")
w = B[B.label == "all_bars|swing_p3_buf0.30"].merge(a, on=["src", "tf", "series", "instr"], suffixes=("_w", ""))
p5 = B[B.label == "all_bars|swing_p5_buf0.10"].merge(a, on=["src", "tf", "series", "instr"], suffixes=("_p5", ""))
for nm, z, sfx in (("wide buffer", w, "_w"), ("p = 5", p5, "_p5")):
    dS = z["S_atr_p50" + sfx] - z.S_atr_p50
    dC = 1 - z["CRR_p50" + sfx] / z.CRR_p50
    dR = 1 - z["RRn_p50" + sfx] / z.RRn_p50
    print(f"  {nm}: adds S {dS.min():.2f}-{dS.max():.2f} ATR (median {dS.median():.2f}); CRR p50 falls {dC.min():.1%}-{dC.max():.1%} "
          f"(median {dC.median():.1%}); RRn p50 falls {dR.min():.1%}-{dR.max():.1%} (median {dR.median():.1%})")
