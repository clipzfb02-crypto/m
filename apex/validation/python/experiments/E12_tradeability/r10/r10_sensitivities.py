"""R10: does each Part 3 sensitivity change what it claims? (stop-first vs shortest-path; complete-only share; LOW/STRESS cost;
V1-V3 engine variants in p3_diag.csv)."""
import os, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import sys; sys.path.insert(0, HERE); import e12lib as L
for tag in ("NQ_1m_NQL", "NQ_5m_NQL", "ES_15m_C1M", "BTC_1h_BTC1H"):
    Z = np.load(os.path.join(HERE, "out", "p3", tag + ".npz"))
    a, b = Z["sp|P0|OOS|tr"], Z["sf|P0|OOS|tr"]
    same_t = np.array_equal(a[:, 0], b[:, 0])
    n_amb = int(np.sum(a[:, 3] != b[:, 3])) if same_t else -1
    tg_sp = np.mean(a[:, 5] == 2); tg_sf = np.mean(b[:, 5] == 2)
    D = Z["sp|P0|OOS|D"]
    print(f"{tag}: sp vs sf same decision bars {same_t}; exits that differ (ambiguous bars) {n_amb} of {len(a)}; "
          f"target exits sp {tg_sp:.3f} vs sf {tg_sf:.3f}; trades without target {np.mean(~np.isfinite(D)):.3f}")
for ins in ("NQ", "MNQ", "ES", "BTC"):
    print(ins, "RT cost LOW/BASE/STRESS:", [round(L.cost_units(ins, s), 3) for s in ("LOW", "BASE", "STRESS")])
D = pd.read_csv(os.path.join(HERE, "results", "p3_diag.csv"))
print("V1-V3 change the gross gap (|dg_V - dg_V0|) median/max:",
      {v: (round(float((D[f"dg_{v}"] - D.dg_V0).abs().median()), 4), round(float((D[f"dg_{v}"] - D.dg_V0).abs().max()), 3)) for v in ("V1", "V2", "V3")},
      "| share of gap-stop exits median", round(float(D.share_gapstop.median()), 4), "| share spanning a break range",
      round(float(D.share_span_break.min()), 3), round(float(D.share_span_break.max()), 3))
