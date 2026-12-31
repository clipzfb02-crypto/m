"""Test 17, TT-ES: Turnaround Tuesday. A full Monday that closes lower is bought at the close, sold at Tuesday's close."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import acommon as ac
from acommon import el

META = el.meta("t17")
DEFAULTS = dict(weekday=0, fall=0.0)
NEIGHBOURS = {"tuesday": {"weekday": 1}, "wednesday": {"weekday": 2}, "thursday": {"weekday": 3}, "friday": {"weekday": 4},
              "fall0.5": {"fall": 0.005}, "fall1.0": {"fall": 0.010}}
SECONDARY = {}


def _eligible(dates, weekday, next_full=False):
    """Full session on this weekday with the next calendar day open (Friday: the next Monday open).
    next_full: that next day must be a full session (1-minute files, where short days cannot be traded)."""
    cal = el.calendar()
    d = pd.DatetimeIndex(dates)
    nxt = d + pd.Timedelta(days=3 if weekday == 4 else 1)
    days = cal.index[cal.full] if next_full else cal.index
    return (d.dayofweek == weekday) & d.isin(cal.index[cal.full]) & nxt.isin(days)


def _decide(price, prev_close, ok, fall):
    """Decision at each close. A fall of 0 means strictly below the previous close."""
    r = price / prev_close - 1
    with np.errstate(invalid="ignore"):
        hit = price < prev_close if fall == 0 else r <= -fall + 1e-12
    return np.r_[0.0, (ok & hit).astype(float)]


def run(P=None, end=None):
    p = ac.params(DEFAULTS, P)
    R = el.etf_returns("etf_SPY", end)
    c = el.load("etf_SPY", ["date", "adj_close"], end=end).adj_close.to_numpy(float)
    prev = np.r_[np.nan, c[:-1]]
    ok = _eligible(R.index, p["weekday"])
    pos = _decide(c, prev, ok, p["fall"])
    x = np.nan_to_num(R.cc_x.to_numpy(float))
    ex = dict(dates=R.index, x=x, S=pos[1:], ok=ok & ~np.isnan(prev), cd=el.calendar_days(R.index))
    res = ac.close_result(R.index, c, R.cc_x.to_numpy(float), pos, "ES", 1, extras=ex)
    res.variants["next_open"] = ac.open_variant(pos, R, "ES", 1)
    if not P:
        def decide(f, col):
            q = f.c59.to_numpy(float)
            s = _decide(f[col].to_numpy(float), np.r_[np.nan, q[:-1]], _eligible(f.index, 0, True), 0.0)
            s[1:ac.WARM + 1] = 0.0                        # first trade after 250 days
            return s
        res.variants.update(ac.check_1555("SPX500", "ES", end, decide))
    return res


def placebo(rng, base):
    """As many random other Mondays (same conditions, without the fall) inside D and C, held one day."""
    e = base.extras
    n = len(e["S"])
    inside = el.period_mask(e["dates"], [META["D"], META["C"]])
    s, rest = e["S"] > 0, np.zeros(n)
    k = int((s & inside)[:-1].sum())
    pool = np.flatnonzero(e["ok"] & ~s & inside)
    pool = pool[pool < n - 1]
    rest[rng.choice(pool, k, replace=False)] = 1.0
    pos = np.r_[0.0, rest]
    q = pos[:-1]
    c = [el.trade_cost(pos, "ES", z)[:-1] + el.index_carry(q, e["cd"], "ES", z) for z in (False, True)]
    return el.Result(el.make_daily(e["dates"], q * e["x"], {"mkt": e["x"]}, {"mkt": q}, *c).iloc[1:])
