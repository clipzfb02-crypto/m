"""Test 8, REB-ES: month-end fade with the S&P 500 alone (signal SPY against IEF)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np

import acommon as ac
from acommon import el

META = el.meta("t08")
DEFAULTS = dict(last=5, traded="SPY", long_only=False)
NEIGHBOURS = {"last3": {"last": 3}, "last4": {"last": 4}, "last7": {"last": 7}, "QQQ": {"traded": "QQQ"},
              "bonds_led_long_only": {"long_only": True}}
SECONDARY = {}


def run(P=None, end=None):
    p = ac.params(DEFAULTS, P)
    dates, lead = ac.month_leader(end)
    fe = el.month_position(dates).from_end.to_numpy()
    S = np.where(fe <= p["last"], -lead, 0.0) + 0.0       # decision at the close, held to the next close
    if p["long_only"]:
        S = np.maximum(S, 0.0)
    R, _ = ac.spy_ief(end, p["traded"])
    px = el.load("etf_" + p["traded"], ["date", "adj_close"], end=end).set_index("date").adj_close.reindex(dates).to_numpy(float)
    ready = el.shift_month(dates) > el.shift_month(dates)[0]       # month 1 has no base close
    first = np.flatnonzero((fe == p["last"]) & ready)
    start = int(ready.argmax())                           # flat days before the first month end count (all trading days)
    x, pos = R.cc_x.to_numpy(float), np.r_[0.0, S]
    blocks = ac.cut_blocks(S, first, p["last"])
    ex = dict(S=S, lead=lead, fe=fe, blocks=blocks, x=np.nan_to_num(x), dates=dates, start=start, market=p["traded"],
              cd=el.calendar_days(dates))
    res = ac.close_result(dates, px, x, pos, p["traded"], start, extras=ex)
    res.variants["next_open"] = ac.open_variant(pos, R, p["traded"], start)
    return res


def placebo(rng, base):
    """Each month's block of five decisions goes to random other dates outside the real month ends."""
    e = base.extras
    n = len(e["S"])
    forbidden = e["fe"] <= e["blocks"].shape[1]
    forbidden[:e["start"]] = True
    pos = np.r_[0.0, ac.place_blocks(n, e["blocks"], rng, forbidden)]
    q = pos[:-1]
    c = [el.trade_cost(pos, e["market"], s)[:-1] + el.index_carry(q, e["cd"], e["market"], s) for s in (False, True)]
    return el.Result(el.make_daily(e["dates"], q * e["x"], {"mkt": e["x"]}, {"mkt": q}, *c).iloc[e["start"]:])
