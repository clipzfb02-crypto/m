"""Test 10, BOND-EOM (coder b). ZN future to 2012, IEF from 2013."""
import numpy as np
import pandas as pd
from common_b import Etf, close_daily, el, gaps, no_params, position_trades

META = el.meta("t10")
SWITCH = pd.Timestamp("2013-01-01")


def run(P=None, end=None):
    no_params(P)
    z = el.load("fut_ZN", ["date", "close_ratio_adj"], end=end)
    z = z[z.date < SWITCH]
    zc = z.close_ratio_adj.to_numpy(float)
    dates, px, ret = pd.DatetimeIndex(z.date), zc, np.concatenate([[0.0], zc[1:] / zc[:-1] - 1])
    if end is None or pd.Timestamp(end) >= SWITCH:
        f = Etf("etf_IEF", end)
        k = f.dates >= SWITCH                   # the first return runs from the IEF close of 2012-12-31
        dates, px, ret = dates.append(f.dates[k]), np.concatenate([px, f.c[k]]), np.concatenate([ret, f.cc[k]])
    # held from the close of the 4th-last trading day of the month to the close of the last one. Trading days are
    # those of the traded market: the dates of the ZN file to 2012, NYSE days from 2013 (RULINGS_daily.md, ruling 2).
    td = pd.DatetimeIndex(el.load("fut_ZN", ["date"]).date)
    cal = el.calendar().index
    cal = td[td < SWITCH].append(cal[cal >= SWITCH])
    m = np.asarray(cal.year * 12 + cal.month)
    groups = [np.flatnonzero(m == k) for k in np.unique(m)]
    buys = {cal[v[-4]]: cal[v[-1]] for v in groups if len(v) >= 4}
    dec, sell = np.zeros(len(dates)), None
    for i, t in enumerate(dates):
        sell = buys.get(t, sell)
        dec[i] = sell is not None and t < sell
    d = close_daily(dates, dec, ret, gaps(dates), "ZN", 1, carry=False)
    return el.Result(d, trades=position_trades(dates, dec, px, np.concatenate([[0.0], el.net(d)])))
