"""R10 (2026-12-04): leakage check of the A10 "TQ for the record" columns (Rn_TQbot / Rn_TQtop in h3e_confirmation.csv).
E12 computes EM with the median MFE/ATR of the FULL 2026 sample (labelled descriptive) and the tercile cut points from the
first 60% of trades. R10 recomputes the record with (a) E12's full-sample m (must reproduce the CSV), (b) m from bars before
the 60% cut only, (c) the 1.4 prior. H3e itself (CRR bands) uses no EM and is unaffected.
usage: r10c_a10tq.py"""
import os
import sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import e12lib as L  # noqa: E402

H = 12
CELLS = [("NQ", "1m"), ("NQ", "5m"), ("NQ", "15m"), ("ES", "1m"), ("YM", "1m"), ("RTY", "1m"), ("CL", "1m"), ("GC", "1m")]
INSTRS = {"NQ": ["NQ", "MNQ"], "ES": ["ES", "MES"], "YM": ["YM"], "RTY": ["RTY"], "CL": ["CL"], "GC": ["GC"]}
TICK = {"NQ": 0.25, "ES": 0.25, "YM": 1.0, "RTY": 0.10, "GC": 0.10, "CL": 0.01}
A = pd.read_csv(os.path.join(HERE, "results", "h3e_confirmation.csv"))
out = []
for ser, tf in CELLS:
    d = L.load_series("C1M", ser, tf, guard_version=2)
    F = L.base_features(d, TICK[ser])
    o, h, l, c, atr = F["o"], F["h"], F["l"], F["c"], F["atr"]
    n = len(c)
    elig = (np.arange(n) >= 100) & np.isfinite(atr) & (atr > 0)
    dirs = np.random.default_rng(12).choice(np.array([-1, 1]), size=n)
    cand = np.zeros(n, np.int64)
    g = np.arange(np.flatnonzero(elig)[0], n, H)
    cand[g] = dirs[g]
    tr, _ = L.run_trades(o, h, l, c, cand, F["sl_p3"], F["ss_p3"], F["tgt_up"], F["tgt_dn"], L.guard_cum(d), H, 100, n, False)
    t = tr[:, 0].astype(int)
    dd, ent, ex, stp = tr[:, 1], tr[:, 2], tr[:, 3], tr[:, 6]
    S = np.abs(c[t] - stp)
    D = np.abs(np.where(dd > 0, F["tgt_up"][t], F["tgt_dn"][t]) - c[t])
    Se = np.abs(ent - stp)
    mx, mn = L.fwd_extremes(h, l, H)
    cut = int(0.6 * len(tr))
    tcut = t[cut]
    idx = np.arange(n)

    def med_m(mask):
        a = (mx - c)[mask & np.isfinite(mx)] / atr[mask & np.isfinite(mx)]
        b = (c - mn)[mask & np.isfinite(mn)] / atr[mask & np.isfinite(mn)]
        return float(np.median(np.r_[a, b]))
    # (b) only windows that END before the decision bar of the first OOS-part trade: i + H < tcut
    ms = {"full": med_m(elig), "pre_cut": med_m(elig & (idx + H < tcut)), "prior": 1.4}
    for instr in INSTRS[ser]:
        cst = L.cost_price(instr, c[t])
        ce = L.cost_price(instr, ent)
        Rn = (dd * (ex - ent) - ce) / (Se + ce)
        r = dict(cell=f"{instr} {tf}")
        for k, m in ms.items():
            Em = atr[t] * m
            Rw = np.where(np.isfinite(D), np.minimum(D, Em), Em)
            TQ = (Rw - cst) / (S + cst)
            q1, q2 = np.quantile(TQ[:cut], [1 / 3, 2 / 3])
            b, tp = TQ[cut:] < q1, TQ[cut:] >= q2
            r[f"m_{k}"] = round(m, 3)
            r[f"bot_{k}"] = Rn[cut:][b].mean()
            r[f"top_{k}"] = Rn[cut:][tp].mean()
        e = A[(A.instr == instr) & (A.tf == tf)].iloc[0]
        r["E12_bot"], r["E12_top"] = e.Rn_TQbot, e.Rn_TQtop
        out.append(r)
    print(ser, tf, "done", flush=True)
R = pd.DataFrame(out)
pd.set_option("display.width", 250)
print(R.round(4).to_string(index=False))
print("reproduces E12 (full-sample m; the CSV stores 5 significant digits):",
      bool(np.allclose(R.bot_full, R.E12_bot, rtol=0, atol=5e-5) and np.allclose(R.top_full, R.E12_top, rtol=0, atol=5e-5)))
for k in ("full", "pre_cut", "prior"):
    print(f"bottom TQ tercile > top ({k} m): {int((R[f'bot_{k}'] > R[f'top_{k}']).sum())} of {len(R)}")
