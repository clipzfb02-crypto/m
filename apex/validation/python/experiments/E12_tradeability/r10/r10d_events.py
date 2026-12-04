"""R10 third pass: independent check of the A8 event TR ratios on NQL 1m (FOMC 14:00 and first-Friday 08:30), own loader
(no e12lib). TR over [release, release + 5 min) per day (first value of each minute, ticks), ratio of means event vs other
weekdays, day bootstrap CI (own seed). Also the weekend gap-through per weekend for ES/NQ C1H 1h, using r10d_indep features.
usage: r10d_events.py"""
import os
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r10d_indep as I  # noqa: E402  (R10's own independent features, not e12lib)

NQL = I.SP + "/i2/dl/data_src/data/Dataset_NQ_1min_2022_2025.csv"
FOMC = pd.to_datetime(["2023-02-01", "2023-03-22", "2023-05-03", "2023-06-14", "2023-07-26", "2023-09-20", "2023-11-01",
                       "2023-12-13", "2024-01-31", "2024-03-20", "2024-05-01", "2024-06-12", "2024-07-31", "2024-09-18",
                       "2024-11-07", "2024-12-18", "2025-01-29", "2025-03-19", "2025-05-07", "2025-06-18", "2025-07-30",
                       "2025-09-17", "2025-10-29", "2025-12-10"])  # Federal Reserve statement days (R10 recollection agrees)
d = pd.read_csv(NQL, usecols=[0, 1, 2, 3, 4])
d.columns = ["ts", "open", "high", "low", "close"]
d["ts"] = pd.to_datetime(d.ts, format="%m/%d/%Y %H:%M") - pd.Timedelta(minutes=1)  # close-labelled -> open time
d = d.drop_duplicates("ts").sort_values("ts").reset_index(drop=True)
pc = d.close.shift(1)
d["tr"] = (np.maximum(d.high, pc) - np.minimum(d.low, pc)) / 0.25
d["date"] = d.ts.dt.normalize()
d["mod"] = d.ts.dt.hour * 60 + d.ts.dt.minute
wk = d[d.ts.dt.dayofweek <= 4]
rng = np.random.default_rng(4242)


def ratio(mod, ev_fn):
    w = wk[(wk["mod"] >= mod) & (wk["mod"] < mod + 5)].groupby("date").tr.mean()
    pre = wk[(wk["mod"] >= mod - 30) & (wk["mod"] < mod)].groupby("date").tr.mean()
    w = w[w.index.isin(pre.index)]
    ev = ev_fn(w.index)
    x, y = w[ev].values, w[~ev].values
    b = [x[rng.integers(0, len(x), len(x))].mean() / y[rng.integers(0, len(y), len(y))].mean() for _ in range(2000)]
    return len(x), len(y), x.mean() / y.mean(), np.percentile(b, [2.5, 97.5])


n_e, n_c, r, ci = ratio(840, lambda idx: idx.isin(FOMC))
print(f"FOMC 14:00 NQL 1m: event days {n_e}, other weekdays {n_c}, TR ratio {r:.3f} [{ci[0]:.2f}, {ci[1]:.2f}]  (E12 3.66 [3.16, 4.27])")
n_e, n_c, r, ci = ratio(510, lambda idx: (idx.dayofweek == 4) & (idx.day <= 7))
print(f"08:30 first Friday NQL 1m: event days {n_e}, other weekdays {n_c}, TR ratio {r:.3f} [{ci[0]:.2f}, {ci[1]:.2f}]  (E12 2.69 [2.12, 3.26])")

# weekend gap-through per weekend: long or short primary 1h stop at the last pre-weekend bar, reopen open beyond it
print("\nWeekend gap-through of the primary 1h swing stop (C1H), counted per position and per weekend:")
for sym in ("NQ", "ES", "YM", "RTY"):
    y = I.load((sym, "1h", "C1H"))
    F = I.features(y, {"NQ": 0.25, "ES": 0.25, "YM": 1.0, "RTY": 0.10}[sym])
    ts = y.ts
    gap_h = ts.diff().dt.total_seconds() / 3600
    k_pos = n_pos = k_wk = n_wk = 0
    for i in np.flatnonzero((gap_h.values >= 40) & (gap_h.values <= 60)):
        if i <= 100 or y.guard.iloc[i] or ts.iloc[i - 1].dayofweek != 4 or ts.iloc[i].dayofweek != 6:
            continue
        sl, ss, o = F["stop_l"][i - 1], F["stop_s"][i - 1], F["o"][i]
        th = []
        if np.isfinite(sl):
            n_pos += 1; th.append(o <= sl)
        if np.isfinite(ss):
            n_pos += 1; th.append(o >= ss)
        if th:
            n_wk += 1; k_wk += any(th); k_pos += sum(th)
    print(f"  {sym}: per position {k_pos}/{n_pos} = {k_pos / n_pos:.3f}; per weekend (either side) {k_wk}/{n_wk} = {k_wk / n_wk:.3f}")
