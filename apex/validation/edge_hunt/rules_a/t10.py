"""Test 10, BOND-EOM: long 10-year notes for the last three trading days of the month (ZN to 2012, then IEF)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import acommon as ac
from acommon import el

META = el.meta("t10")
DEFAULTS = dict(last=3, etf="IEF", futures=True)
NEIGHBOURS = {"last1": {"last": 1}, "last2": {"last": 2}, "last5": {"last": 5}, "TLT": {"etf": "TLT", "futures": False}}
SECONDARY = {}
SWITCH = pd.Timestamp("2013-01-01")                       # futures to 2012, IEF from 2013


def _series(p, end):
    """Dates, price, return ending each day, days to the end of the month. The trading days of the note future
    are the dates of its own file (an exchange calendar, known in advance, so read without the cut)."""
    parts = []
    if p["futures"]:
        z = el.load("fut_ZN", ["date", "close_ratio_adj"], end=end).set_index("date").close_ratio_adj
        z = z[z.index < SWITCH]
        td = pd.DatetimeIndex(el.load("fut_ZN", ["date"]).date)
        fe = el.month_position(z.index, td[td < SWITCH]).from_end
        parts.append(pd.DataFrame({"px": z, "x": z / z.shift() - 1, "fe": fe, "seg": 0}))
    if end is None or pd.Timestamp(end) >= SWITCH or not p["futures"]:
        b = el.etf_returns("etf_" + p["etf"], end)
        c = el.load("etf_" + p["etf"], ["date", "adj_close"], end=end).set_index("date").adj_close
        f = pd.DataFrame({"px": c, "x": b.cc_x, "fe": el.month_position(c.index).from_end, "seg": 1})
        parts.append(f[f.index >= SWITCH] if p["futures"] else f)
    return pd.concat(parts)


def _daily(S, f, start):
    pos = np.r_[0.0, S]
    c = [el.trade_cost(pos, "ZN", s)[:-1] for s in (False, True)]
    x = f["x"]
    return el.make_daily(f["dates"], pos[:-1] * x, {"mkt": x}, {"mkt": pos[:-1]}, *c).iloc[start:]


def run(P=None, end=None):
    p = ac.params(DEFAULTS, P)
    n3 = p["last"]
    f = _series(p, end)
    fe = f.fe.to_numpy(int)
    entry = np.flatnonzero(fe == n3 + 1)                  # a month without this day in the data is not traded
    S = np.zeros(len(f))                                  # decision at the close of the day
    for a in entry:
        S[a:a + n3] = 1.0
    start = 1                                             # from the first return of the file, flat days included
    x = f.x.fillna(0.0).to_numpy(float)
    arr = dict(dates=f.index, x=x)
    pos = np.r_[0.0, S]
    cb = el.trade_cost(pos, "ZN")[:-1]
    trades = ac.trades_from_path(pos, f.index, f.px.to_numpy(float), pos[:-1] * x - cb)
    return el.Result(_daily(S, arr, start), trades,
                     extras=dict(arr=arr, blocks=ac.cut_blocks(S, entry, n3), S=S, start=start, fe=fe, last=n3))


def placebo(rng, base):
    """Three days in a row at random other dates, as many as there are months."""
    e = base.extras
    forbidden = (e["fe"] <= e["last"] + 1) & (e["fe"] >= 2)
    forbidden[:e["start"]] = True
    return el.Result(_daily(ac.place_blocks(len(e["S"]), e["blocks"], rng, forbidden), e["arr"], e["start"]))
