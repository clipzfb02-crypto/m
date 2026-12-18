"""T24 descriptive (NO prediction, n = 3 events; defined 2026-12-03 after T19-T23): grain futures around the monthly
USDA WASDE release (12:00 ET; 2026 dates Feb 10, Mar 10, Apr 9 inside the 1m window; dates from the USDA WASDE page,
search excerpt opened 2026-12-03).

Statistic: |log(close/prev close)| of the 5m bar opening at 12:00 New York on each WASDE day, divided by the median of
the same 12:00 bar on all other weekdays of the window; also |r| / ATR14(5m, prev). Anecdotal: n = 3 per root.
"""
import numpy as np
import pandas as pd
from k4lib import ad, atr, write

DATES = [pd.Timestamp("2026-02-10").date(), pd.Timestamp("2026-03-10").date(), pd.Timestamp("2026-04-09").date()]
L = ["T24 descriptive: 12:00 NY 5m bar on WASDE days vs other weekdays (n = 3 events; anecdotal)", ""]
for r in ["ZC", "ZS", "ZW", "ZL", "ZM", "HE", "LE", "CL", "GC"]:
    d = ad.load(r, "5m", clean=True).reset_index(drop=True)
    t = pd.to_datetime(d.time, unit="ms", utc=True).dt.tz_convert("America/New_York")
    d["ar"] = np.abs(np.log(d.close / d.close.shift(1)))
    d["atr_prev"] = atr(d).shift(1) / d.close.shift(1)
    m = (t.dt.hour == 12) & (t.dt.minute == 0) & (t.dt.dayofweek < 5)
    s = d[m].assign(date=t[m].dt.date)
    ev = s[s.date.isin(DATES)]
    oth = s[~s.date.isin(DATES)]
    if not len(ev):
        L.append(f"{r}: no 12:00 bar on the WASDE dates")
        continue
    ratios = ev.ar.to_numpy() / oth.ar.median()
    in_atr = (ev.ar / ev.atr_prev).to_numpy()
    L.append(f"{r:3s} WASDE-day 12:00 |r| / median other-day 12:00 |r|: "
             + ", ".join(f"{dt}: {x:.1f}x" for dt, x in zip(ev.date, ratios))
             + f" | in ATR14(5m): " + ", ".join(f"{x:.1f}" for x in in_atr)
             + f" | other days n {len(oth)}, p90 ratio {oth.ar.quantile(0.9) / oth.ar.median():.1f}x")
write("t24_wasde_descriptive.txt", "\n".join(L))
