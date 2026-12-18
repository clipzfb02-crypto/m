# R10: finer roll / contract-interleaving scan of the CME clone. E3's qc_data.py only flagged open gaps > 4 ATR,
# which misses interleaved contract months whose spread is 1.5-3 ATR (YM/RTY around the Jun/Sep 2025 rolls).
# Rule: |open - prev close| > thr x median TR(14, lagged) followed within 3 bars by an opposite jump > thr.
# Also confirms the clone's timestamps are UTC bar-open labels (the missing CME halt hour is 21:00 UTC in EDT
# months and 22:00 UTC in EST months).
import glob
import numpy as np, pandas as pd
import r10lib as R

lines = []
for sym in ["NQ", "ES", "YM", "RTY", "CL"]:
    for tf, thr in (("1h", 1.5), ("1min", 3.0)):
        f = glob.glob(R.CME + f"{sym}/{sym}_{tf}_*.csv")[0]
        d = pd.read_csv(f); t = pd.to_datetime(d.datetime)
        o, h, l, c = (d[k].values for k in ("open", "high", "low", "close"))
        pc = np.r_[np.nan, c[:-1]]
        tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
        med = pd.Series(tr).rolling(14, min_periods=5).median().shift(1).values
        with np.errstate(divide="ignore", invalid="ignore"):
            j = (o - pc) / med
        big = np.flatnonzero(abs(j) > thr)
        jb = [i for i in big if any(i + k < len(j) and abs(j[i + k]) > thr and np.sign(j[i + k]) != np.sign(j[i]) for k in (1, 2, 3))]
        days = sorted(set(str(t[i].date()) for i in jb))
        lines.append(f"{sym} {tf}: jump-and-back events {len(jb)} on {len(days)} days: {days}")
        if tf == "1h":
            wk = t[t.dt.day_of_week < 4]
            edt = wk.dt.month.isin([5, 6, 7, 8, 9]); est = wk.dt.month.isin([12, 1, 2])
            lines.append(f"   halt-hour check (Mon-Thu bar counts): EDT months h21={int((wk[edt].dt.hour == 21).sum())} "
                         f"h22={int((wk[edt].dt.hour == 22).sum())}; EST months h21={int((wk[est].dt.hour == 21).sum())} "
                         f"h22={int((wk[est].dt.hour == 22).sum())}")
txt = "\n".join(lines); print(txt)
open(R.OUT + "r10_rollscan.txt", "w").write(txt)
