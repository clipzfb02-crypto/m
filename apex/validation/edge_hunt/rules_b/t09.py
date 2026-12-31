"""Test 9, REB-DAY (coder b)."""
import numpy as np
from common_b import CLOSE_T, OPEN_T, el, month_rank, no_params, trade_frame
from t08 import month_sign

META = el.meta("t09")


def run(P=None, end=None):
    no_params(P)
    s, sig, first = month_sign(end)
    from_end, _ = month_rank(s.dates)
    early = el.calendar().early.reindex(s.dates).to_numpy(bool)
    pos = np.zeros(len(sig))
    pos[1:] = np.where((from_end[1:] <= 4) & ~early[1:], sig[:-1], 0.0)
    gross = pos * s.day
    cost = [abs(pos) * (el.rt_cost("ES", q) + el.thin_fill_cost(1)) for q in (False, True)]     # new trade each day
    d = el.make_daily(s.dates, gross, {"mkt": s.day}, {"mkt": pos}, cost[0], cost[1]).iloc[first:]
    rows = [(s.dates[i - 1] + CLOSE_T, s.dates[i] + OPEN_T, s.dates[i] + CLOSE_T, int(pos[i]), s.o[i], s.c[i], 1.0,
             gross[i] - cost[0][i]) for i in np.flatnonzero(pos)]
    return el.Result(d, trades=trade_frame(rows))
