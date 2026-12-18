"""POST-HOC (not pre-registered): EM-T3(b) missing-minute shares excluding the two exchange-holiday Globex days
(2026-02-16 Presidents Day, 2026-04-03 Good Friday) that dominate the RTH missing share."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
from k6common import A, dump, NY
HOL = {pd.Timestamp("2026-02-16"), pd.Timestamp("2026-04-03")}
out = {}
for sym in ("ES", "NQ", "YM", "RTY", "MES", "MNQ", "MBT", "CL", "GC"):
    f = A.load(sym, "1m", clean=False)
    T = np.arange(f.time.min(), f.time.max() + 60_000, 60_000)
    E = pd.to_datetime(T, unit="ms", utc=True).tz_convert(NY)
    m = (E.hour * 60 + E.minute).to_numpy(); d = E.day_of_week.to_numpy()
    open_ = ~((m >= 1020) & (m < 1080)) & ~(d == 5) & ~((d == 6) & (m < 1080)) & ~((d == 4) & (m >= 1020))
    gd = (E + pd.Timedelta(hours=6)).normalize().tz_localize(None)
    keep = ~np.isin(gd, list(HOL))
    present = np.isin(T, f.time.to_numpy())
    rth = (m >= 570) & (m < 960) & (d <= 4)
    miss = open_ & ~present & keep
    out[sym] = {"missing_RTH_ex_hol": float((miss & rth).sum() / (open_ & rth & keep).sum()),
                "missing_ETH_ex_hol": float((miss & ~rth).sum() / (open_ & ~rth & keep).sum())}
    print(sym, out[sym])
dump("em_posthoc_missing.json", out)
