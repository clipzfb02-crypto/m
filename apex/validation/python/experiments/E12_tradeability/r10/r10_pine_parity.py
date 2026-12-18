"""R10: compare the revised M22 sketch (run in PineTS on the data lab's NQ_5m) with E12's Python definitions.
usage: r10_pine_parity.py PINETS_OUT.json  (made with --append dbg.pine; see r10/README.md)"""
import sys, os, json
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import e12lib as L

j = json.load(open(sys.argv[1]))
t = pd.to_datetime(np.array(j["times"], dtype="int64"), unit="ms", utc=True).tz_convert("America/New_York").tz_localize(None)
P = pd.DataFrame({k: np.array([np.nan if v is None else v for v in j["plots"][k]], float) for k in j["plots"]}, index=t)
# 1) event windows
for lab in ("dbg_evApoor", "dbg_evAmarg", "dbg_evB", "dbg_evInH"):
    on = P.index[P[lab] == 1]
    print(lab, "bars:", len(on), [str(x)[5:16] for x in on])
# 2) scheduled-break flag: expected = 5m bars that open 16:00-16:55 ET on weekdays (time_close + 60 min > 17:00)
br = P.dbg_break == 1
exp = (P.index.hour == 16)
print("break flag: bars", int(br.sum()), "| expected (16:00-16:55 ET bars)", int(exp.sum()), "| mismatches", int((br != exp).sum()),
      "| weekend-flag bars on Fridays only:", bool((P.index[P.dbg_weekend == 1].dayofweek == 4).all()), int((P.dbg_weekend == 1).sum()))
# 3) stop parity with E12 (C1M NQ 5m, same CME source; data lab rebuilt independently)
d = L.load_series("C1M", "NQ", "5m")
F = L.base_features(d, 0.25)
E = pd.DataFrame({"sl": F["sl_p3"], "c": F["c"], "atr": F["atr"]}, index=d.ts)
m = P.join(E, how="inner")
m = m.iloc[300:]  # after warm-up of the ATR and of the 10-swing buffers
both = np.isfinite(m.dbg_stop) & np.isfinite(m.sl)
print("stop parity on", len(m), "common bars: both defined", int(both.sum()), "| only Pine", int((np.isfinite(m.dbg_stop) & ~np.isfinite(m.sl)).sum()),
      "| only E12", int((~np.isfinite(m.dbg_stop) & np.isfinite(m.sl)).sum()),
      "| |diff| <= 1e-6 share", float(np.mean(np.abs(m.dbg_stop[both] - m.sl[both]) <= 1e-6)))
bad = m[both & (np.abs(m.dbg_stop - m.sl) > 1e-6)]
if len(bad):
    print(bad[["dbg_stop", "sl", "c", "atr"]].head(8).to_string())
# 4) cost: NQ BASE = 3.652 ticks = 0.913 points outside the thin window
print("cost (points) outside 16:00-18:00 ET:", np.unique(np.round(P.dbg_cost[(P.index.hour < 16) | (P.index.hour >= 18)], 4)),
      "| inside:", np.unique(np.round(P.dbg_cost[(P.index.hour >= 16) & (P.index.hour < 18)], 4)))
