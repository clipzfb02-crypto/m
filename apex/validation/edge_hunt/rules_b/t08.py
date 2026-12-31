"""Test 8, REB-ES (coder b)."""
import numpy as np
from common_b import Etf, close_daily, el, month_rank, next_open_daily, no_params, position_trades

META = el.meta("t08")


def month_sign(end):
    """SPY and IEF from the first IEF day; sig = -1 where stocks lead since the last close of the previous
    month, +1 where bonds lead, 0 on a tie or without a previous month. first = first row with a value."""
    b = Etf("etf_IEF", end)
    s = Etf("etf_SPY", end)
    keep = np.flatnonzero(s.dates >= b.dates[0]) if len(b.dates) else np.zeros(0, int)
    if not (len(keep) == len(b.dates) and (s.dates[keep] == b.dates).all()):
        raise ValueError("SPY and IEF days differ")
    sc = s.c[keep]
    m = np.asarray(b.dates.year * 12 + b.dates.month)
    base = np.searchsorted(m, m, side="left") - 1           # last row of the previous month, -1 = none
    ok = base >= 0
    sig = np.zeros(len(m))
    rs, rb = sc[ok] / sc[base[ok]], b.c[ok] / b.c[base[ok]]
    sig[ok] = np.where(rs > rb, -1.0, np.where(rs < rb, 1.0, 0.0))
    first = int(np.argmax(ok)) if ok.any() else len(m)
    return Etf("etf_SPY", end, dates=b.dates), sig, first


def run(P=None, end=None):
    no_params(P)
    s, sig, first = month_sign(end)
    from_end, _ = month_rank(s.dates)
    dec = np.where(from_end <= 5, sig, 0.0)
    d = close_daily(s.dates, dec, s.cc, s.days, "ES", first)
    n = np.concatenate([np.zeros(len(s.dates) - len(d)), el.net(d)])
    return el.Result(d, trades=position_trades(s.dates, dec, s.c, n),
                     variants={"next_open": next_open_daily(s, dec, "ES", first)})
