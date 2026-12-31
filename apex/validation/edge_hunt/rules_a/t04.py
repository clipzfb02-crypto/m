"""Test 4, LETF-NQ: follow a 2% day from 14:45 to the close, Nasdaq 100 (PLAN.md section 4). Coder a."""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import edgelib as el

META = el.meta("t04")
BASE = {"key": "NAS100", "thr": 0.02, "entry": "14:45"}
NEIGHBOURS = {"thr1.5": {"thr": 0.015}, "thr2.5": {"thr": 0.025}, "thr3.0": {"thr": 0.03},
              "entry1430": {"entry": "14:30"}, "entry1500": {"entry": "15:00"}, "entry1530": {"entry": "15:30"}}
SECONDARY = {"SPX500": {"key": "SPX500"}}


def _tables(dates, d, ret, c0, c1):
    """events: days with a trade. controls: all other valid days, long over the same clock window. That includes the
    first valid day of the file, which has no previous close and so can never hold a trade."""
    h = d != 0
    ev = pd.DataFrame({"date": dates[h], "direction": d[h], "gross": d[h] * ret[h], "cost_base": c0, "cost_stress": c1})
    return ev, pd.DataFrame({"date": dates[~h], "ret": ret[~h]})


def run(P=None, end=None):
    p = {**BASE, **(P or {})}
    S = el.session_matrix(p["key"], end=end)
    T = el._t(p["entry"])
    r = np.flatnonzero(S.valid)
    dates = S.dates[r]
    close = el.price_at(S, "16:00")[r]
    price = el.price_at(S, T)[r]
    fill, fmin = (v[r] for v in el.next_open(S, T))
    R = price[1:] / close[:-1] - 1.0                       # previous valid session's 15:59 close
    d = np.where(R >= p["thr"], 1, np.where(R <= -p["thr"], -1, 0))
    ret = close / fill - 1.0
    c0, c1 = el.rt_cost(p["key"]), el.rt_cost(p["key"], True)
    h = d != 0
    ev, co = _tables(dates, np.r_[0, d], ret, c0, c1)
    x = {"dates": dates, "ret": ret, "c": (c0, c1)}        # all valid days; d and daily start one day later
    dates, close, fill, fmin, ret, sus = dates[1:], close[1:], fill[1:], fmin[1:], ret[1:], S.suspect[r][1:]
    mi = lambda v: pd.to_timedelta(v, unit="m").as_unit("us")
    tr = pd.DataFrame({"signal_time": dates[h] + mi(T), "entry_time": dates[h] + mi(fmin[h]), "exit_time": dates[h] + mi(960),
                       "direction": d[h], "entry_px": fill[h], "exit_px": close[h], "size": 1.0,
                       "net": d[h] * ret[h] - c0})
    daily = el.make_daily(dates, d * ret, {}, {}, h * c0, h * c1, held=h, suspect=sus)
    return el.Result(daily=daily, trades=tr, events=ev, controls=co,
                     extras={**x, "d": d, "R": R, "price": price[1:]})


def placebo(rng, base):
    """Gate 4 for day rules: each day gets the direction (or no trade) of a random other day; same window, same cost."""
    x = base.extras
    d = x["d"][el.other_day(len(x["d"]), rng)]
    ev, co = _tables(x["dates"], np.r_[0, d], x["ret"], *x["c"])
    daily = pd.DataFrame({"gross": d * x["ret"][1:], "cost_base": (d != 0) * x["c"][0], "cost_stress": (d != 0) * x["c"][1]}, index=base.daily.index)
    return el.Result(daily=daily, events=ev, controls=co)
