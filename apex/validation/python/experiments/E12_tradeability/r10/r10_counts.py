"""R10: recount every H3a-H3d verdict from results/p3_cells.csv (also by unique price series x TF, since NQ/MNQ and ES/MES
share trades and differ only in cost), and check the B2 prose ranges against results/p2_all.csv."""
import os
RES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results")
import pandas as pd, numpy as np
R = pd.read_csv(os.path.join(RES, "p3_cells.csv"))
def cnt(cfg, proxy="P0"):
    m = (R.cfg == cfg) & (R.proxy == proxy) & (R.evaluable == True)
    P = R[m]
    rev = P[P.d_net_lo > 0]
    ser = P.assign(st=P.series + "_" + P.tf + "_" + P.src)
    revs = ser[ser.d_net_lo > 0].st.nunique()
    return len(P), int(P.holds.sum()), len(rev), ser.st.nunique(), revs
for cfg in ["BASE|sp|all|g1", "LOW|sp|all|g1", "STRESS|sp|all|g1", "BASE|sf|all|g1", "BASE|sp|complete|g1", "BASE|sp|all|g2"]:
    print(cfg, "P0: evaluable, holds, reversed(CI>0), unique series-TF, reversed unique =", cnt(cfg))
for pn in ("P1", "P2"):
    print("primary", pn, cnt("BASE|sp|all|g1", pn)[:3])
P = R[(R.cfg == "BASE|sp|all|g1") & (R.evaluable == True)]
print("BH rejections:", int(P.bh_rej.fillna(False).astype(bool).sum()), "of", len(P), "; YM 1h P1 p_bh", P[(P.dataset=="YM_1h_C1H")&(P.proxy=="P1")].p_net_bh.values)
P0 = P[P.proxy == "P0"]
print("H3b: gross CI includes 0:", int(((P0.d_gross_lo <= 0) & (P0.d_gross_hi >= 0)).sum()), "positive excl:", int((P0.d_gross_lo > 0).sum()), "negative excl:", int((P0.d_gross_hi < 0).sum()))
print("  n_oos of gross-positive cells:", sorted(P0[P0.d_gross_lo > 0].n_oos.tolist()))
h3c = P0[P0.h3c == True]
print("H3c holds:", len(h3c), list(h3c.dataset), "; of those OK band worse:", int((h3c.Rn_ok < h3c.Rn_poor).sum()))
print("H3d rho(TQ)<0 CI excl:", int((P0.rho_TQ_hi < 0).sum()), " rho(-CRR)>0 CI excl:", int((P0.rho_negCRR_lo > 0).sum()), " rho(-CMR)>0 CI excl:", int((P0.rho_negCMR_lo > 0).sum()), " rho(-CMR)<0 CI excl:", int((P0.rho_negCMR_hi < 0).sum()))
print("  rho(-CMR) CI includes 0:", int(((P0.rho_negCMR_lo <= 0) & (P0.rho_negCMR_hi >= 0)).sum()))
print("mean R_net range:", P0.Rn_all.min().round(3), P0.Rn_all.max().round(3))

print("\n--- B2 prose ranges (results/p2_all.csv) ---")
Q = pd.read_csv(os.path.join(RES, "p2_all.csv"))
fut = ~Q.instr.isin(["BTC"])
def rng(df, col): return f"{df[col].min():.3f}-{df[col].max():.3f}"
a = Q[Q.label == "all_bars|swing_p3_buf0.10"]
print("all bars: no stop", rng(a, "inc_no_stop"), "| no target", rng(a, "inc_no_target"), "| RRg p50", rng(a, "RRg_p50"), "| RRn>=2 futures", rng(a[~a.instr.eq("BTC")], "share_RRn_ge2"))
p1 = Q[Q.label == "P1_onsets|swing_p3_buf0.10"]
print("P1 onsets (all cells): S ATR p50", rng(p1, "S_atr_p50"), "| D ATR p50", rng(p1, "D_atr_p50"), "| RRn p50 futures", rng(p1[p1.instr != "BTC"], "RRn_p50"), "| BTC", p1[p1.instr=="BTC"][["tf","RRn_p50"]].values.tolist())
m = a.set_index(["instr", "tf", "src"])
pp = p1.set_index(["instr", "tf", "src"])
print("P1 CRR p50 lower than all-bars in", int((pp.CRR_p50 < m.CRR_p50.reindex(pp.index)).sum()), "of", len(pp))
for lab in ("sweep_events|swing_p3_buf0.10", "sweep_events|swept_level_stop"):
    s = Q[Q.label == lab]
    for tfs in (["15m", "1h"], ["1m", "5m"]):
        x = s[s.tf.isin(tfs)]
        print(lab, tfs, "S ATR p50", rng(x, "S_atr_p50"), "RRn p50", rng(x, "RRn_p50"), "no stop", rng(x, "inc_no_stop"), "CRR p50", rng(x, "CRR_p50"))
sw = Q[Q.label == "sweep_events|swing_p3_buf0.10"].set_index(["instr","tf","src"]); sl = Q[Q.label == "sweep_events|swept_level_stop"].set_index(["instr","tf","src"])
r = (sw.CRR_p50 / sl.CRR_p50); print("CRR ratio swing/swept 15m+1h:", r[r.index.get_level_values(1).isin(["15m","1h"])].describe()[["min","50%","max"]].round(2).to_dict())
w = Q[Q.label == "all_bars|swing_p3_buf0.30"].set_index(["instr","tf","src"]); p5 = Q[Q.label == "all_bars|swing_p5_buf0.10"].set_index(["instr","tf","src"])
print("wide buf adds S ATR:", (w.S_atr_p50 - m.S_atr_p50).describe()[["min","50%","max"]].round(2).to_dict(), " CRR drop %:", (1 - w.CRR_p50 / m.CRR_p50).describe()[["min","50%","max"]].round(3).to_dict())
print("p5 adds S ATR:", (p5.S_atr_p50 - m.S_atr_p50).describe()[["min","50%","max"]].round(2).to_dict(), " CRR drop %:", (1 - p5.CRR_p50 / m.CRR_p50).describe()[["min","50%","max"]].round(3).to_dict())
