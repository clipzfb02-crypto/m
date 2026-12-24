"""R10 third pass: recount every Part 3 / A10 verdict quoted in sections B0 and the summary from the result files
(results/p3_cells.csv, results/h3e_confirmation.csv, results/p3_diag.csv). Own code; no E12 import.
usage: r10d_counts.py"""
import os
import numpy as np
import pandas as pd

R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results")
P = pd.read_csv(f"{R}/p3_cells.csv")
P["evaluable"] = P.evaluable.astype(str) == "True"


def cells(cfg, proxy):
    return P[(P.cfg == cfg) & (P.proxy == proxy) & P.evaluable]


p0 = cells("BASE|sp|all|g1", "P0")
print(f"P0 evaluable cells (primary): {len(p0)}")
hold = (p0.d_net < 0) & (p0.d_net_hi < 0)
rev = (p0.d_net > 0) & (p0.d_net_lo > 0)
print(f"H3a holds {int(hold.sum())}/{len(p0)}; reversed with CI excluding 0: {int(rev.sum())}/{len(p0)}")
for px in ("P1", "P2"):
    c = cells("BASE|sp|all|g1", px)
    h = c[(c.d_net < 0) & (c.d_net_hi < 0)]
    print(f"  {px}: evaluable {len(c)}, holds {len(h)} {list(zip(h.dataset, h.p_net_bh.round(3)))}")
prim = P[(P.cfg == "BASE|sp|all|g1") & P.evaluable]
print(f"BH: evaluable primary cells (all proxies) {len(prim)}, rejections {int((prim.bh_rej.astype(str) == 'True').sum())}")
for cfg in ("LOW|sp|all|g1", "STRESS|sp|all|g1", "BASE|sf|all|g1", "BASE|sp|complete|g1", "BASE|sp|all|g2"):
    c = cells(cfg, "P0")
    print(f"  sensitivity {cfg}: evaluable {len(c)}, holds {int(((c.d_net < 0) & (c.d_net_hi < 0)).sum())}, "
          f"reversed {int(((c.d_net > 0) & (c.d_net_lo > 0)).sum())}")
# H3b
inc = (p0.d_gross_lo <= 0) & (p0.d_gross_hi >= 0)
exc = p0[~inc]
print(f"H3b: CI includes 0 in {int(inc.sum())}/{len(p0)}; exclusions {len(exc)}, all positive: {bool((exc.d_gross > 0).all())}, "
      f"max n_oos among exclusions {int(exc.n_oos.max())}; cells {list(exc.dataset)}")
# H3c
h3c = p0[(p0.n_poor >= 30) & (p0.Rn_poor_hi < 0)]
worse_ok = h3c[h3c.Rn_ok < h3c.Rn_poor]
print(f"H3c: POOR band CI < 0 in {len(h3c)}/{len(p0)}; OK band worse in {len(worse_ok)} of those")
# H3d
print(f"H3d: rho(TQ,Rn) < 0 CI excl 0: {int((p0.rho_TQ_hi < 0).sum())}/{len(p0)}; rho(-CRR,Rn) > 0: {int((p0.rho_negCRR_lo > 0).sum())}; "
      f"rho(-CMR,Rn) > 0: {int((p0.rho_negCMR_lo > 0).sum())}")
# unique price series x TF (NQ/MNQ and ES/MES share trades)
u = p0.assign(key=p0.series + "_" + p0.tf + "_" + p0.src).drop_duplicates("key")
print(f"unique price-series x TF cells {len(u)}: holds {int(((u.d_net < 0) & (u.d_net_hi < 0)).sum())}, "
      f"reversed {int(((u.d_net > 0) & (u.d_net_lo > 0)).sum())}")
n1 = p0[p0.dataset == "NQ_1m_NQL"].iloc[0]
print(f"NQ 1m: d_net {n1.d_net:+.3f} [{n1.d_net_lo:+.3f}, {n1.d_net_hi:+.3f}], n_oos {int(n1.n_oos)}, bot {int(n1.n_bot)}, top {int(n1.n_top)}; "
      f"POOR {n1.Rn_poor:+.3f} vs OK {n1.Rn_ok:+.3f}; rho TQ {n1.rho_TQ:+.3f}, -CRR {n1.rho_negCRR:+.3f}, -CMR {n1.rho_negCMR:+.3f}")
D = pd.read_csv(f"{R}/p3_diag.csv")
print(f"rho(TQ, CRR) over the 18 diag cells: {D.rho_TQ_CRR.min():.3f} .. {D.rho_TQ_CRR.max():.3f}")
E = pd.read_csv(f"{R}/h3e_confirmation.csv")
E["evaluable"] = E.evaluable.astype(str) == "True"
ev = E[E.evaluable]
print(f"A10: evaluable cells {len(ev)}; POOR < OK in {int((ev.d_poor_ok < 0).sum())}; CI < 0 in {int((ev.d_hi < 0).sum())}; "
      f"NQ primary holds {int(((E.instr == 'NQ') & (E.role == 'primary') & (E.h3e_holds.astype(str) == 'True')).sum())} of 3")
tq = E.dropna(subset=["Rn_TQbot", "Rn_TQtop"])
print(f"A10 TQ for the record: bottom tercile higher than top in {int((tq.Rn_TQbot > tq.Rn_TQtop).sum())} of {len(tq)} rows")
