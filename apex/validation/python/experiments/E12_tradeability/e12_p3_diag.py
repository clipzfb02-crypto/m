"""E12 Part 3 diagnosis (EXPLORATORY, post hoc, not pre-registered): why does TQ rank OOS outcomes the wrong way?
For each P0 dataset: (1) structure: Spearman(TQ, CRR); (2) gross-R tercile gap under engine variants
  V0 primary; V1 target gap-fill at the open; V2 = V1 with gap-through stop exits filled at the stop; V3 = V2 without
  trades whose window spans a > 4 h break; (3) OOS mean R_net by CRR quintile vs the zero-edge drag -c/(S_e+c)."""
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
import e12lib as L

H = 12
DS = [("NQ", "1m", "NQL"), ("NQ", "5m", "NQL"), ("NQ", "15m", "NQL"), ("NQ", "1h", "NQL"), ("ES", "1h", "C1H"),
      ("YM", "1h", "C1H"), ("RTY", "1h", "C1H"), ("ES", "5m", "C1M"), ("ES", "15m", "C1M"), ("YM", "5m", "C1M"),
      ("YM", "15m", "C1M"), ("RTY", "5m", "C1M"), ("RTY", "15m", "C1M"), ("CL", "5m", "C1M"), ("CL", "15m", "C1M"),
      ("GC", "5m", "C1M"), ("GC", "15m", "C1M"), ("BTC", "1h", "BTC1H")]
INSTR1 = {"NQ": "NQ", "ES": "ES", "YM": "YM", "RTY": "RTY", "CL": "CL", "GC": "GC", "BTC": "BTC"}
TICK = {"NQ": 0.25, "ES": 0.25, "YM": 1.0, "RTY": 0.10, "GC": 0.10, "CL": 0.01, "BTC": 0.01}
rows, qrows = [], []
seed = 9000
for ser, tf, src in DS:
    instr = INSTR1[ser]
    Z = dict(np.load(L.OUT + f"/p3/{ser}_{tf}_{src}.npz"))
    d = L.load_series(src, ser, tf)
    F = L.base_features(d, TICK[ser])
    o, h, l, c, atr = F["o"], F["h"], F["l"], F["c"], F["atr"]
    n = len(c)
    split = int(Z["split"])
    gap_cum = np.r_[0, np.cumsum(d.gap4.values.astype(np.int64))]
    gcum = L.guard_cum(d)
    elig = (np.arange(n) >= 100) & np.isfinite(atr) & (atr > 0)
    dirs = np.random.default_rng(12).choice(np.array([-1, 1]), size=n)
    res = {}
    for seg, (lo, hi) in {"IS": (100, split), "OOS": (split + H, n)}.items():
        cand = np.zeros(n, np.int64)
        e = np.flatnonzero(elig[lo:hi])
        g = np.arange(lo + e[0], hi, H)
        cand[g] = dirs[g]
        for vn, to in (("V0", False), ("V1", True)):
            tr, _ = L.run_trades(o, h, l, c, cand, F["sl_p3"], F["ss_p3"], F["tgt_up"], F["tgt_dn"], gcum, H, lo, hi, False, to)
            res[(seg, vn)] = tr
    # TQ from the stored arrays (identical decision bars for V0 and V1)
    def tq_of(seg):
        k = f"sp|P0|{seg}"
        S, D, EM, C = Z[k + "|S"], Z[k + "|D"], Z[k + "|EM"], Z[k + "|C"]
        ct = L.cost_price(instr, C)
        Rw = np.where(np.isfinite(D), np.minimum(D, EM), EM)
        return (Rw - ct) / (S + ct), ct / S, Z[k + "|tr"]
    TQi, CRRi, tri = tq_of("IS")
    TQo, CRRo, tro = tq_of("OOS")
    assert np.array_equal(tro[:, 0], res[("OOS", "V0")][:, 0]), "replay mismatch"
    q1, q2 = np.quantile(TQi, [1 / 3, 2 / 3])
    r = dict(dataset=f"{instr}_{tf}_{src}", n_oos=len(TQo), rho_TQ_CRR=spearmanr(TQo, CRRo)[0])
    t = tro[:, 0].astype(int)
    span_break = (gap_cum[np.minimum(t + H + 1, n)] - gap_cum[t + 1]) > 0
    r["share_span_break"] = span_break.mean()
    r["share_gapstop"] = np.mean(tro[:, 5] == 3)
    for vn in ("V0", "V1", "V2", "V3"):
        tr = res[("OOS", "V1" if vn in ("V2", "V3") else vn)].copy()
        if vn in ("V2", "V3"):
            gs = tr[:, 5] == 3
            tr[gs, 3] = tr[gs, 6]
        dd, ent, ex, stp = tr[:, 1], tr[:, 2], tr[:, 3], tr[:, 6]
        Se = np.abs(ent - stp)
        Rg = dd * (ex - ent) / Se
        m = ~span_break if vn == "V3" else np.ones(len(tr), bool)
        b = (TQo < q1) & m
        tp = (TQo >= q2) & m
        rb = L.mbb_mean_reps(Rg[b], 10, 3000, seed)
        rt = L.mbb_mean_reps(Rg[tp], 10, 3000, seed + 1)
        seed += 7
        r[f"dg_{vn}"] = Rg[b].mean() - Rg[tp].mean()
        r[f"dg_{vn}_lo"], r[f"dg_{vn}_hi"] = np.percentile(rb - rt, [2.5, 97.5])
        r[f"Rg_all_{vn}"] = Rg[m].mean()
    rows.append(r)
    # CRR quintiles, V0, OOS, net
    dd, ent, ex, stp = tro[:, 1], tro[:, 2], tro[:, 3], tro[:, 6]
    Se = np.abs(ent - stp)
    ce = L.cost_price(instr, ent)
    Rn = (dd * (ex - ent) - ce) / (Se + ce)
    drag = -ce / (Se + ce)
    qs = np.quantile(CRRo, [0.2, 0.4, 0.6, 0.8])
    bins = np.digitize(CRRo, qs)
    for k in range(5):
        m = bins == k
        qrows.append(dict(dataset=r["dataset"], quintile=k + 1, n=int(m.sum()), crr_med=np.median(CRRo[m]),
                          Rn_mean=Rn[m].mean(), drag_mean=drag[m].mean(), resid=Rn[m].mean() - drag[m].mean()))
    print(r["dataset"], "done", flush=True)
D = pd.DataFrame(rows)
Q = pd.DataFrame(qrows)
D.to_csv(L.RES + "/p3_diag.csv", index=False, float_format="%.4g")
Q.to_csv(L.RES + "/p3_diag_crr_quintiles.csv", index=False, float_format="%.4g")
with open(L.RES + "/p3_diag.txt", "w") as f:
    f.write(D.to_string(index=False, float_format=lambda x: f"{x:.3f}") + "\n\n")
    f.write(Q.to_string(index=False, float_format=lambda x: f"{x:.3f}") + "\n")
print(D.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
