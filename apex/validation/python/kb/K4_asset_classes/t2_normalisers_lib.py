"""T2 frame/score functions, copied verbatim from t2_normalisers.py so T18 reuses the identical design
without re-running T2 on import."""
import numpy as np
import pandas as pd
from k4lib import atr

NORMS = ["FIXED", "PCT", "ATR14", "ATR100", "GM"]


def frame(d):
    c = d["close"].to_numpy()
    y = np.abs(np.diff(c))
    a14 = atr(d, 14).to_numpy()[:-1]
    a100 = atr(d, 100).to_numpy()[:-1]
    f = pd.DataFrame({"time": d["time"].to_numpy()[1:], "y": y, "FIXED": 1.0, "PCT": c[:-1],
                      "ATR14": a14, "ATR100": a100, "GM": np.sqrt(a14 * a100)})
    return f.dropna().reset_index(drop=True)


def score(f, quarterly):
    n = len(f)
    cal = f.iloc[: n // 4]
    oos = f.iloc[n // 4:].copy()
    if quarterly:
        q = pd.to_datetime(oos.time, unit="ms", utc=True).dt.tz_localize(None).dt.to_period("Q")
        oos["blk"] = q.astype(str).to_numpy()
        cnt = oos.groupby("blk").size()
        keep = cnt[cnt >= 0.5 * cnt.median()].index
        oos = oos[oos.blk.isin(keep)]
    else:
        oos["blk"] = np.repeat(np.arange(4), int(np.ceil(len(oos) / 4)))[: len(oos)]
    res = {}
    for nm in NORMS:
        k = np.quantile(cal.y / cal[nm], 0.90)
        e = oos.groupby("blk").apply(lambda g: float(np.mean(g.y > k * g[nm])), include_groups=False)
        res[nm] = (float(np.mean(np.abs(e - 0.10))), float(e.min()), float(e.max()), len(e))
    return res
