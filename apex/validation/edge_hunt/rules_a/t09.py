"""Test 9, REB-DAY: the signal of test 8, known at the previous close, traded from the open to the close."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import acommon as ac
from acommon import el

META = el.meta("t09")
DEFAULTS = dict(last=4, traded="SPY")
NEIGHBOURS = {"last2": {"last": 2}, "last3": {"last": 3}, "last5": {"last": 5}, "QQQ": {"traded": "QQQ"}}
SECONDARY = {}


def _daily(e, x, dates, market, start):
    c = [np.abs(e) * (el.rt_cost(market, s) + el.thin_fill_cost(1)) for s in (False, True)]
    return el.make_daily(dates, e * x, {"mkt": x}, {"mkt": e}, *c).iloc[start:]


def run(P=None, end=None):
    p = ac.params(DEFAULTS, P)
    dates, lead = ac.month_leader(end)
    nxt = el.next_trading_day(dates[-1])                  # the last close also decides about the next session
    days = dates.append(pd.DatetimeIndex([nxt]))
    fe = el.month_position(days).from_end.to_numpy()
    early = el.calendar().early.reindex(days).to_numpy(bool)
    known = np.r_[0.0, lead]                              # sign known at the previous close
    pos = np.where((fe <= p["last"]) & ~early, -known, 0.0) + 0.0
    f = el.load("etf_" + p["traded"], ["date", "adj_open", "adj_close"], end=end).set_index("date").reindex(dates)
    o, c = f.adj_open.to_numpy(float), f.adj_close.to_numpy(float)
    x, e = c / o - 1, pos[:-1]
    month = el.shift_month(dates)
    ready = month > month[0]
    first = np.flatnonzero((fe[:-1] == p["last"]) & ready)
    start = int(ready.argmax())                           # as test 8: flat days before the first month end count
    daily = _daily(e, x, dates, p["traded"], start)
    j = np.flatnonzero(pos)
    ox, cx = np.r_[o, np.nan], np.r_[c, np.nan]           # a trade of the next session is listed as pending
    net = np.r_[e * x - np.abs(e) * (el.rt_cost(p["traded"]) + el.thin_fill_cost(1)), 0.0]
    trades = pd.DataFrame({"signal_time": days[j - 1] + ac.CLOSE, "entry_time": days[j] + ac.OPEN,
                           "exit_time": pd.Series(days[j] + ac.CLOSE).where(j < len(dates)),
                           "direction": np.sign(pos[j]).astype(int), "entry_px": ox[j], "exit_px": cx[j], "size": 1.0, "net": net[j]})
    ex = dict(blocks=ac.cut_blocks(e, first, p["last"]), x=x, dates=dates, fe=fe[:-1], early=early[:-1], start=start,
              market=p["traded"], lead=lead)
    return el.Result(daily, trades, extras=ex)


def placebo(rng, base):
    """Each month's block of four sessions goes to random other sessions, never on a month end or an early close."""
    e = base.extras
    forbidden = (e["fe"] <= e["blocks"].shape[1]) | e["early"]
    forbidden[:e["start"]] = True
    pos = ac.place_blocks(len(e["x"]), e["blocks"], rng, forbidden)
    return el.Result(_daily(pos, e["x"], e["dates"], e["market"], e["start"]))
