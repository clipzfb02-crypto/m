"""t18 TREND-EWMA. Four-speed moving-average trend on 14 futures, then 10 ETFs (PLAN.md section 4, family S)."""
import os
import sys

import numpy as np
import pandas as pd
from numba import njit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trend_common as tc  # noqa: E402
from trend_common import el, placebo  # noqa: E402,F401

META = el.meta("t18")
SPEEDS = ((8, 32, 5.30), (16, 64, 3.75), (32, 128, 2.65), (64, 256, 1.87))
BASE = dict(speeds=SPEEDS, buffer=0.10, combine=1.10, cap=20.0, sd_span=32, start=500)
NEIGHBOURS = {**{f"speed_{s[0]}_{s[1]}": {"speeds": (s,)} for s in SPEEDS}, "buffer_0": {"buffer": 0.0}, "buffer_20": {"buffer": 0.20}}
SECONDARY = {}


@njit(cache=True)
def _buffered(target, band, first):
    """Hold until the target is more than `band` away, then trade to the edge of the band."""
    h = np.zeros(len(target))
    for i in range(first, len(target)):
        prev = h[i - 1] if i else 0.0
        h[i] = min(max(prev, target[i] - band[i]), target[i] + band[i])
    return h


def forecast(m, p):
    """Combined forecast and annual volatility on the market's own rows. Works on the price series rebuilt from the
    kept price changes; a dropped change moves neither the averages nor the standard deviation."""
    q = pd.Series(np.cumprod(1.0 + m["ret_total"]))
    change = q.diff().where(m["ok"])
    sd = change.ewm(span=p["sd_span"], ignore_na=True).std().to_numpy()     # a dropped change leaves the list
    f = np.zeros(len(q))
    for fast, slow, scalar in p["speeds"]:
        spread = (q.ewm(span=fast).mean() - q.ewm(span=slow).mean()).to_numpy()
        x = np.divide(scalar * spread, sd, out=np.zeros(len(q)), where=sd > 0)
        f += np.clip(x, -p["cap"], p["cap"]) / len(p["speeds"])
    return np.clip(p["combine"] * f, -p["cap"], p["cap"]), sd / q.to_numpy() * np.sqrt(tc.YEAR)


def run(P=None, end=None):
    p = {**BASE, **(P or {})}

    def signal(m, sector_weight, start):
        f, vol = forecast(m, p)
        size = sector_weight * np.divide(tc.MULT * tc.RISK, vol, out=np.zeros(len(vol)), where=vol > 0)
        band = p["buffer"] * size
        # the same book always long: forecast fixed at +10, same band
        return _buffered(f / 10.0 * size, band, start - 1), _buffered(size, band, start - 1)

    return tc.build(signal, p["start"], end)
