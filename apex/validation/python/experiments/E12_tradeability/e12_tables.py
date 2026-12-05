"""Builds the markdown tables of the E12 report from the result files (no hand transcription)."""
import numpy as np
import pandas as pd
import e12lib as L

ORD = {k: i for i, k in enumerate(["NQ", "MNQ", "ES", "MES", "YM", "RTY", "GC", "CL", "BTC"])}
TFO = {"1m": 0, "5m": 1, "15m": 2, "1h": 3}
SRC = {"NQL": "NQL 2022-12..2025-12", "C1M": "CME 1m 2026-01..04", "C1H": "CME 1h 2025-03..2026-04",
       "MBT1M": "MBT 1m 2026-02..03", "BTC1H": "BTC 1h 2016..2025"}
out = []


def f(x, d=3):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "–"
    return f"{x:.{d}f}"


def md(df):
    cols = list(df.columns)
    s = "| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n"
    for _, r in df.iterrows():
        s += "| " + " | ".join(str(r[c]) for c in cols) + " |\n"
    return s


def srt(df):
    df = df.copy()
    df["_o"] = df.instr.map(ORD) * 10 + df.tf.map(TFO)
    return df.sort_values("_o").drop(columns="_o")


# T1: CMR main table
P = pd.read_csv(L.RES + "/p1_cmr.csv")
m = srt(P[(P.role == "primary") & (P.H == 12) & (P.scen == "BASE")])
t = pd.DataFrame({
    "Instr": m.instr, "TF": m.tf, "Data": m.src.map(SRC), "n windows": m.n.map(lambda x: f"{int(x):,}"),
    "unit": m.unit, "ATR14 med": m.atr_med.map(lambda x: f(x, 1)), "MFE_dir med": m.mfe_med.map(lambda x: f(x, 1)),
    "cost RT": m.cost.map(lambda x: f(x, 2)), "cost/ATR med": m.cost_atr_med.map(f),
    "**CMR_MFE** [95% CI]": [f"**{f(a)}** [{f(b)}, {f(c)}]" for a, b, c in zip(m.cmr_mfe, m.cmr_mfe_lo, m.cmr_mfe_hi)],
    "CMR_AM [95% CI]": [f"{f(a)} [{f(b)}, {f(c)}]" for a, b, c in zip(m.cmr_am, m.cmr_am_lo, m.cmr_am_hi)],
    "P(MFE_dir < c)": m.p_mfe_lt_c.map(f), "P(ATR < c)": m.p_atr_lt_c.map(f)})
out.append(("T1", md(t)))

# T1b: horizons and scenarios
a = P[(P.role == "primary") & (P.scen == "BASE")].pivot_table(index=["instr", "tf"], columns="H", values="cmr_mfe").reset_index()
b = P[(P.role == "primary") & (P.H == 12)].pivot_table(index=["instr", "tf"], columns="scen", values="cmr_mfe").reset_index()
c = srt(a.merge(b, on=["instr", "tf"]))
t = pd.DataFrame({"Instr": c.instr, "TF": c.tf, "H=3": c[3].map(f), "H=12": c[12].map(f), "H=60": c[60].map(f),
                  "LOW (H=12)": c.LOW.map(f), "BASE": c.BASE.map(f), "STRESS": c.STRESS.map(f)})
out.append(("T1b", md(t)))

# T1c: sessions
S = pd.read_csv(L.RES + "/p1_cmr_session.csv")
S = S[(S.role == "primary") & (S.H == 12)]
pv = srt(S.pivot_table(index=["instr", "tf"], columns="session", values="cmr_mfe").reset_index())
nv = S.pivot_table(index=["instr", "tf"], columns="session", values="n").reset_index()
t = pd.DataFrame({"Instr": pv.instr, "TF": pv.tf})
for s in ["ASIA", "LONDON", "NY_AM", "NY_PM", "THIN"]:
    t[s] = pv[s].map(f)
t["ASIA / NY_AM"] = (pv.ASIA / pv.NY_AM).map(lambda x: f(x, 2))
out.append(("T1c", md(t)))

# T1d: cross-check sources
x = P[(P.role == "cross") & (P.H == 12) & (P.scen == "BASE")]
t = pd.DataFrame({"Instr": x.instr, "TF": x.tf, "Data": x.src.map(SRC), "n": x.n.map(lambda v: f"{int(v):,}"),
                  "ATR14 med (ticks)": x.atr_med.map(lambda v: f(v, 1)), "CMR_MFE": x.cmr_mfe.map(f)})
out.append(("T1d", md(t)))

# T2: structural stops
Q = pd.read_csv(L.RES + "/p2_all.csv")
q = srt(Q[Q.label == "all_bars|swing_p3_buf0.10"])
t = pd.DataFrame({
    "Instr": q.instr, "TF": q.tf, "Data": q.src, "n (bar×dir)": q.n_dir.map(lambda v: f"{int(v):,}"),
    "no stop": q.inc_no_stop.map(f), "no target": q.inc_no_target.map(f),
    "S ticks p50": q.S_tk_p50.map(lambda v: f(v, 1)),
    "S ATR p25/p50/p75": [f"{f(a, 2)}/{f(b, 2)}/{f(c, 2)}" for a, b, c in zip(q.S_atr_p25, q.S_atr_p50, q.S_atr_p75)],
    "D ATR p50": q.D_atr_p50.map(lambda v: f(v, 2)), "RR_gross p50": q.RRg_p50.map(lambda v: f(v, 2)),
    "RR_net p50": q.RRn_p50.map(lambda v: f(v, 2)), "P(RR_net≥1)": q.share_RRn_ge1.map(f), "P(RR_net≥2)": q.share_RRn_ge2.map(f),
    "CRR p50": q.CRR_p50.map(f), "CRR p90": q.CRR_p90.map(f), "P(CRR≥0.10)": q.share_CRR_ge010.map(f),
    "P(CRR≥0.25)": q.share_CRR_ge025.map(f)})
out.append(("T2", md(t)))

# T2b: variants and event bars, NQ/ES/CL/BTC subset
rows = []
for lab in ["all_bars|swing_p3_buf0.10", "all_bars|swing_p3_buf0.30", "all_bars|swing_p5_buf0.10", "P1_onsets|swing_p3_buf0.10",
            "P2_onsets|swing_p3_buf0.10", "sweep_events|swing_p3_buf0.10", "sweep_events|swept_level_stop"]:
    for ins, tf in (("NQ", "5m"), ("NQ", "1h"), ("ES", "5m"), ("ES", "1h"), ("CL", "5m"), ("BTC", "1h")):
        r = Q[(Q.label == lab) & (Q.instr == ins) & (Q.tf == tf)]
        if len(r):
            r = r.iloc[0]
            rows.append({"Stop / bars": lab.replace("|", " · "), "Instr": ins, "TF": tf, "n": int(r.n_dir),
                         "no stop": f(r.inc_no_stop), "S ATR p50": f(r.S_atr_p50, 2), "D ATR p50": f(r.D_atr_p50, 2),
                         "RR_net p50": f(r.RRn_p50, 2), "P(RR_net≥1)": f(r.share_RRn_ge1), "CRR p50": f(r.CRR_p50),
                         "P(CRR≥0.10)": f(r.share_CRR_ge010)})
out.append(("T2b", md(pd.DataFrame(rows))))

# T3: Part 3 P0 cells
R = pd.read_csv(L.RES + "/p3_cells.csv")
p = R[(R.cfg == "BASE|sp|all|g1") & (R.proxy == "P0")]
t = pd.DataFrame({
    "Dataset": p.dataset, "n OOS": p.n_oos, "n bot/top": [f"{int(a)}/{int(b)}" for a, b in zip(p.n_bot, p.n_top)],
    "R_net bottom TQ": p.Rn_bot.map(f), "R_net top TQ": p.Rn_top.map(f),
    "**d_net** [95% CI]": [f"**{f(a)}** [{f(b)}, {f(c)}]" for a, b, c in zip(p.d_net, p.d_net_lo, p.d_net_hi)],
    "d_gross [95% CI]": [f"{f(a)} [{f(b)}, {f(c)}]" for a, b, c in zip(p.d_gross, p.d_gross_lo, p.d_gross_hi)],
    "R_net POOR (TQ<0.5) [CI]": [f"{f(a)} [{f(b)}, {f(c)}]" for a, b, c in zip(p.Rn_poor, p.Rn_poor_lo, p.Rn_poor_hi)],
    "ρ(TQ,R_net)": p.rho_TQ.map(f), "ρ(−CRR,R_net)": p.rho_negCRR.map(f), "ρ(−CMR,R_net)": p.rho_negCMR.map(f),
    "mean R_net": p.Rn_all.map(f), "mean R_gross": p.Rg_all.map(f)})
out.append(("T3", md(t)))

# T3b: P1 and P2 summary
rows = []
for pn in ("P1", "P2"):
    pp = R[(R.cfg == "BASE|sp|all|g1") & (R.proxy == pn)]
    for _, r in pp.iterrows():
        rows.append({"Proxy": pn, "Dataset": r.dataset, "n OOS": int(r.n_oos),
                     "d_net [95% CI]": f"{f(r.d_net)} [{f(r.d_net_lo)}, {f(r.d_net_hi)}]" if r.evaluable else "not evaluable",
                     "ρ(TQ,R_net)": f(r.rho_TQ), "ρ(−CRR,R_net)": f(r.rho_negCRR), "mean R_net": f(r.Rn_all), "mean R_gross": f(r.Rg_all)})
out.append(("T3b", md(pd.DataFrame(rows))))

# T3c: diagnosis
D = pd.read_csv(L.RES + "/p3_diag.csv")
t = pd.DataFrame({"Dataset": D.dataset, "ρ(TQ,CRR)": D.rho_TQ_CRR.map(f), "share spanning a break": D.share_span_break.map(f),
                  "d_gross V0 primary": [f"{f(a)} [{f(b)}, {f(c)}]" for a, b, c in zip(D.dg_V0, D.dg_V0_lo, D.dg_V0_hi)],
                  "V1 target gap fill at open": [f"{f(a)} [{f(b)}, {f(c)}]" for a, b, c in zip(D.dg_V1, D.dg_V1_lo, D.dg_V1_hi)],
                  "V2 + no gap-through excess": [f"{f(a)} [{f(b)}, {f(c)}]" for a, b, c in zip(D.dg_V2, D.dg_V2_lo, D.dg_V2_hi)],
                  "V3 + no break-spanning trades": [f"{f(a)} [{f(b)}, {f(c)}]" for a, b, c in zip(D.dg_V3, D.dg_V3_lo, D.dg_V3_hi)]})
out.append(("T3c", md(t)))

Qn = pd.read_csv(L.RES + "/p3_diag_crr_quintiles.csv")
rows = []
for ds, g in Qn.groupby("dataset", sort=False):
    rows.append({"Dataset": ds, **{f"Q{int(r.quintile)}": f"{f(r.crr_med)}: {f(r.Rn_mean)} / {f(r.drag_mean)}" for r in g.itertuples()}})
qq = pd.DataFrame(rows)
out.append(("T3d", md(qq.fillna("–"))))

# T3e: A10 confirmation
E = pd.read_csv(L.RES + "/h3e_confirmation.csv")
t = pd.DataFrame({"Cell": E.instr + " " + E.tf + " (" + E.role + ")", "n trades": E.n_trades,
                  "n OK/MARG/POOR": [f"{a}/{b}/{c}" for a, b, c in zip(E.n_ok, E.n_marg, E.n_poor)],
                  "R_net OK": E.Rn_ok.map(f), "R_net POOR": E.Rn_poor.map(f),
                  "**d POOR−OK** [95% CI]": [f"**{f(a)}** [{f(b)}, {f(c)}]" if np.isfinite(a) else "not evaluable (<30 POOR)"
                                             for a, b, c in zip(E.d_poor_ok, E.d_lo, E.d_hi)],
                  "drag OK / POOR": [f"{f(a)} / {f(b)}" for a, b in zip(E.drag_ok, E.drag_poor)],
                  "residual u OK [CI]": [f"{f(a)} [{f(b)}, {f(c)}]" for a, b, c in zip(E.u_ok, E.u_ok_lo, E.u_ok_hi)],
                  "residual u POOR [CI]": [f"{f(a)} [{f(b)}, {f(c)}]" for a, b, c in zip(E.u_poor, E.u_poor_lo, E.u_poor_hi)],
                  "R_net TQ bottom / top": [f"{f(a)} / {f(b)}" for a, b in zip(E.Rn_TQbot, E.Rn_TQtop)]})
out.append(("T3e", md(t)))

# T4: gaps
G = pd.read_csv(L.RES + "/p4_gap_summary.csv")
G = G[G.cat != "holiday/other"].copy()
t = pd.DataFrame({"Data": G.src + " " + G.series + " " + G.tf, "Break": G.cat, "n": G.n, "period": G.period,
                  "|gap| ticks p50/p90": [f"{f(a, 0)}/{f(b, 0)}" for a, b in zip(G.abs_tk_med, G.abs_tk_p90)],
                  "|gap| ATR1h p50/p90": [f"{f(a, 2)}/{f(b, 2)}" for a, b in zip(G.abs_atr1h_med, G.abs_atr1h_p90)],
                  "|gap| / daily ATR p50": G.abs_datr_med.map(f), "≥1 tick": G.f_ge1tick.map(lambda v: f(v, 2)),
                  "≥0.25 ATR1h": G.f_ge025.map(lambda v: f(v, 2)), "≥0.5": G.f_ge05.map(lambda v: f(v, 2)), "≥1": G.f_ge1.map(lambda v: f(v, 2))})
out.append(("T4", md(t)))
SR = pd.read_csv(L.RES + "/p4_gap_stops.csv")
SR = SR[SR.cat.isin(["ordinary bar", "daily", "weekend", "roll(guard)"])]
t = pd.DataFrame({"Data": SR.src + " " + SR.series + " " + SR.tf, "Bar type": SR.cat, "positions": SR.n_pos,
                  "gap-throughs": SR.k_through,
                  "P(open beyond stop) [Wilson 95%]": [f"{f(a, 4)} [{f(b, 4)}, {f(c, 4)}]" for a, b, c in zip(SR.p_through, SR.p_lo, SR.p_hi)],
                  "excess beyond stop (R) median / mean": [f"{f(a, 2)} / {f(b, 2)}" for a, b in zip(SR.exc_R_med, SR.exc_R_mean)]})
out.append(("T4b", md(t)))
RS = pd.read_csv(L.RES + "/p4_rth_summary.csv")
t = pd.DataFrame({"Data": RS.src + " " + RS.series, "n": RS.n, "period": RS.period,
                  "|gap| ATR1h p50/p90": [f"{f(a, 2)}/{f(b, 2)}" for a, b in zip(RS.abs_atr1h_med, RS.abs_atr1h_p90)],
                  "≥0.5 ATR1h": RS.f_ge05.map(lambda v: f(v, 2)), "≥1": RS.f_ge1.map(lambda v: f(v, 2)), "≥2": RS.f_ge2.map(lambda v: f(v, 2)),
                  "P(through) 1-ATR1h stop, random dir": RS["p_thr_1.0ATR_randomdir"].map(f),
                  "excess R median (1 ATR1h stop)": RS["exc_R_1.0ATR_med"].map(lambda v: f(v, 2))})
out.append(("T4c", md(t)))
EV = pd.read_csv(L.RES + "/p4_events.csv")
t = pd.DataFrame({"Data": EV.src + " " + EV.series, "Event": EV.event, "event days": EV.n_ev_days,
                  "TR [t,t+5) ticks": EV.tr5_ev_tk.map(lambda v: f(v, 1)),
                  "ratio vs other days [95% CI]": [f"{f(a, 2)} [{f(b, 2)}, {f(c, 2)}]" if np.isfinite(a) else "–"
                                                   for a, b, c in zip(EV.ratio_vs_otherdays, EV.r_lo, EV.r_hi)],
                  "ratio vs same-day 08:00-08:29 (or 13:00-13:29) median": EV.ratio_vs_sameday_pre_med.map(lambda v: f(v, 2)),
                  "P(5m stop hit ≤30 min) event [CI]": [f"{f(a, 2)} [{f(b, 2)}, {f(c, 2)}]" for a, b, c in zip(EV.stop_p_ev, EV.stop_p_ev_lo, EV.stop_p_ev_hi)],
                  "control": [f"{f(a, 2)} [{f(b, 2)}, {f(c, 2)}]" if np.isfinite(a) else "–" for a, b, c in zip(EV.stop_p_ct, EV.stop_p_ct_lo, EV.stop_p_ct_hi)],
                  "excess beyond stop, R median event / control": [f"{f(a, 2)} / {f(b, 2)}" for a, b in zip(EV.exc_R_med_ev, EV.exc_R_med_ct)],
                  "excess ticks median / p90 (event)": [f"{f(a, 0)} / {f(b, 0)}" for a, b in zip(EV.exc_tk_med_ev, EV.exc_tk_p90_ev)]})
out.append(("T4d", md(t)))
DEC = pd.read_csv(L.RES + "/p4_event_decay.csv")
rows = []
for (src, ser, ev), g in DEC.groupby(["src", "series", "event"], sort=False):
    if src != "NQL":
        continue
    g = g.set_index("offset_min")
    rows.append({"Event (NQ 2022-25)": ev, **{f"{k:+d} min": f(g.med_ratio.get(k, np.nan), 2) for k in (-1, 0, 1, 5, 10, 15, 30, 45, 60, 90, 120)}})
out.append(("T4e", md(pd.DataFrame(rows))))

with open(L.RES + "/report_tables.md", "w") as fh:
    for k, v in out:
        fh.write(f"<!-- {k} -->\n{v}\n")
print("tables written", [k for k, _ in out])
