"""E12 A10 confirmation (pre-registered in results/prereg_addendum_A10.md, hash in results/prereg.sha256):
H3e: mean R_net(CRR POOR >= 0.10) - mean R_net(CRR OK < 0.05) < 0 on data not used in Part 3 (NQ C1M 2026 1m/5m/15m).
H3f: residual u = R_net + c/(S_e + c) has mean ~ 0 in each band (zero-edge cost drag calibrated)."""
import numpy as np
import pandas as pd
import e12lib as L

H = 12
CELLS = [("NQ", "1m", "primary"), ("NQ", "5m", "primary"), ("NQ", "15m", "primary"),
         ("ES", "1m", "secondary"), ("YM", "1m", "secondary"), ("RTY", "1m", "secondary"), ("CL", "1m", "secondary"),
         ("GC", "1m", "secondary")]
INSTRS = {"NQ": ["NQ", "MNQ"], "ES": ["ES", "MES"], "YM": ["YM"], "RTY": ["RTY"], "CL": ["CL"], "GC": ["GC"]}
TICK = {"NQ": 0.25, "ES": 0.25, "YM": 1.0, "RTY": 0.10, "GC": 0.10, "CL": 0.01}
rows = []
seed = 7000
for ser, tf, role in CELLS:
    d = L.load_series("C1M", ser, tf, guard_version=2)
    F = L.base_features(d, TICK[ser])
    o, h, l, c, atr = F["o"], F["h"], F["l"], F["c"], F["atr"]
    n = len(c)
    elig = (np.arange(n) >= 100) & np.isfinite(atr) & (atr > 0)
    dirs = np.random.default_rng(12).choice(np.array([-1, 1]), size=n)
    cand = np.zeros(n, np.int64)
    t0 = np.flatnonzero(elig)[0]
    g = np.arange(t0, n, H)
    cand[g] = dirs[g]
    tr, sk = L.run_trades(o, h, l, c, cand, F["sl_p3"], F["ss_p3"], F["tgt_up"], F["tgt_dn"], L.guard_cum(d), H, 100, n, False)
    t = tr[:, 0].astype(int)
    dd, ent, ex, stp = tr[:, 1], tr[:, 2], tr[:, 3], tr[:, 6]
    S = np.abs(c[t] - stp)
    D = np.abs(np.where(dd > 0, F["tgt_up"][t], F["tgt_dn"][t]) - c[t])
    Se = np.abs(ent - stp)
    mx, mn = L.fwd_extremes(h, l, H)
    for instr in INSTRS[ser]:
        cst = L.cost_price(instr, c[t])
        ce = L.cost_price(instr, ent)
        crr = cst / S
        mv = dd * (ex - ent)
        Rn = (mv - ce) / (Se + ce)
        drag = -ce / (Se + ce)
        u = Rn - drag
        ok, mg, poor = crr < 0.05, (crr >= 0.05) & (crr < 0.10), crr >= 0.10
        r = dict(series=ser, tf=tf, instr=instr, role=role, period=f"{d.ts.iloc[0].date()}..{d.ts.iloc[-1].date()}",
                 n_trades=len(tr), skips_no_stop=int(sk[0]), skips_open_beyond=int(sk[1]), skips_guard=int(sk[2]),
                 n_ok=int(ok.sum()), n_marg=int(mg.sum()), n_poor=int(poor.sum()), crr_med=np.median(crr))
        for nm, m in (("ok", ok), ("marg", mg), ("poor", poor)):
            if m.sum() >= 2:
                reps = L.mbb_mean_reps(u[m], 10, 5000, seed)
                seed += 3
                r.update({f"Rn_{nm}": Rn[m].mean(), f"drag_{nm}": drag[m].mean(), f"u_{nm}": u[m].mean(),
                          f"u_{nm}_lo": np.percentile(reps, 2.5), f"u_{nm}_hi": np.percentile(reps, 97.5)})
        r["evaluable"] = bool(ok.sum() >= 30 and poor.sum() >= 30)
        if r["evaluable"]:
            rp = L.mbb_mean_reps(Rn[poor], 10, 5000, seed)
            ro = L.mbb_mean_reps(Rn[ok], 10, 5000, seed + 1)
            seed += 5
            dif = rp - ro
            r.update(d_poor_ok=Rn[poor].mean() - Rn[ok].mean(), d_lo=np.percentile(dif, 2.5), d_hi=np.percentile(dif, 97.5),
                     p_one=(1 + np.sum(dif >= 0)) / 5001)
            r["h3e_holds"] = bool(r["d_poor_ok"] < 0 and r["d_hi"] < 0)
            r["h3f_calibrated"] = all((r.get(f"u_{b}_lo", -1) <= 0 <= r.get(f"u_{b}_hi", 1)) for b in ("ok", "marg", "poor")
                                      if f"u_{b}_lo" in r)
        # TQ terciles for the record (cut points from the first 60% of trades)
        cut = int(0.6 * len(tr))
        Em = atr[t] * np.median(np.r_[(mx - c)[elig & np.isfinite(mx)] / atr[elig & np.isfinite(mx)],
                                      (c - mn)[elig & np.isfinite(mn)] / atr[elig & np.isfinite(mn)]])
        Rw = np.where(np.isfinite(D), np.minimum(D, Em), Em)
        TQ = (Rw - cst) / (S + cst)
        q1, q2 = np.quantile(TQ[:cut], [1 / 3, 2 / 3])
        b, tp = TQ[cut:] < q1, TQ[cut:] >= q2
        r.update(tq_note="EM uses the full-sample median MFE/ATR (descriptive only)",
                 Rn_TQbot=Rn[cut:][b].mean(), Rn_TQtop=Rn[cut:][tp].mean(), n_TQbot=int(b.sum()), n_TQtop=int(tp.sum()))
        rows.append(r)
    print(ser, tf, "done", flush=True)
R = pd.DataFrame(rows)
R.to_csv(L.RES + "/h3e_confirmation.csv", index=False, float_format="%.5g")
prim = R[(R.role == "primary") & (R.instr == "NQ")]
k = int(prim.h3e_holds.fillna(False).sum())
lines = [f"H3e primary (NQ C1M 2026, P0): holds in {k} of {len(prim)} NQ cells -> {'SUPPORTED' if k >= 2 else 'NOT SUPPORTED'}",
         f"H3f calibrated in all bands of all evaluable NQ cells: {bool(prim.h3f_calibrated.fillna(False).all())}"]
cols = ["series", "tf", "instr", "role", "n_trades", "n_ok", "n_marg", "n_poor", "crr_med", "Rn_ok", "Rn_marg", "Rn_poor",
        "d_poor_ok", "d_lo", "d_hi", "p_one", "h3e_holds", "drag_ok", "drag_poor", "u_ok", "u_ok_lo", "u_ok_hi", "u_poor",
        "u_poor_lo", "u_poor_hi", "h3f_calibrated", "Rn_TQbot", "Rn_TQtop", "n_TQbot", "n_TQtop"]
lines.append(R[[x for x in cols if x in R.columns]].to_string(index=False, float_format=lambda x: f"{x:.3f}"))
open(L.RES + "/h3e_summary.txt", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
