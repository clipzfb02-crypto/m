"""t19 TSMOM-12. Twelve-month time-series momentum on 14 futures, then 10 ETFs (PLAN.md section 4, family S)."""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trend_common as tc  # noqa: E402
from trend_common import el, placebo  # noqa: E402,F401

META = el.meta("t19")
BASE = dict(lookback=252, com=60, slices=21, monthly=False)
NEIGHBOURS = {"lookback_126": {"lookback": 126}, "lookback_189": {"lookback": 189}, "lookback_378": {"lookback": 378},
              "monthly": {"monthly": True}}
SECONDARY = {}


def start_after(p):
    """313 = 252 + 60 + 1 closes. A longer lookback needs more; a shorter one keeps 313."""
    return max(313, p["lookback"] + p["com"] + 1)


def raw_signal(m, p):
    """Sign of the excess return over the lookback, and annual volatility, on the market's own rows."""
    q = np.cumprod(1.0 + m["ret"])
    n, h = len(q), p["lookback"]
    sign = np.zeros(n)
    if n > h:
        sign[h:] = np.sign(q[h:] / q[:-h] - 1.0)
    vol = pd.Series(np.where(m["ok"], m["ret"], np.nan)).ewm(com=p["com"], ignore_na=True).std().to_numpy() * np.sqrt(tc.YEAR)
    return sign, vol


def _sliced(x, k):
    """k equal slices, slice j takes the value of every k-th row: the sum is the mean of the last k values.
    Rows before the start hold 0, so the slices fill one after the other."""
    z = np.r_[np.zeros(k - 1), x]
    return np.lib.stride_tricks.sliding_window_view(z, k).mean(axis=1) if len(x) else x


def _monthly(x, date, first):
    """All of the position is set once a month, at the first close of the month (and at the start)."""
    new = np.r_[True, np.diff(date.year * 12 + date.month) != 0] if len(x) else np.zeros(0, bool)
    if first < len(x):
        new[first] = True
    return x[np.maximum.accumulate(np.where(new, np.arange(len(x)), 0))] if len(x) else x


def run(P=None, end=None):
    p = {**BASE, **(P or {})}

    def signal(m, sector_weight, start):
        sign, vol = raw_signal(m, p)
        size = sector_weight * np.divide(tc.MULT * tc.RISK, vol, out=np.zeros(len(vol)), where=vol > 0)
        size[:start - 1] = 0.0
        if p["monthly"]:
            return tuple(_monthly(x, m["date"], start - 1) for x in (sign * size, size))
        return _sliced(sign * size, p["slices"]), _sliced(size, p["slices"])

    return tc.build(signal, start_after(p), end)
