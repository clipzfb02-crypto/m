"""Test 7, REB-FULL (coder b)."""
import numpy as np
import pandas as pd
from common_b import Etf, el, fill_cost, held, month_rank, next_open_leg, no_params

META = el.meta("t07")
W0, SKIP = 0.60, 60
BANDS = np.arange(26) / 1000.0


def drift(w, rs, rb):
    a, b = w * (1 + rs), (1 - w) * (1 + rb)
    return a / (a + b)


def signals(rs, rb, from_end, from_start):
    n = len(rs)
    A, B, cal = np.zeros(n), np.zeros(n), np.zeros(n)
    w, k, last5 = np.full(26, W0), W0, 0.0
    for t in range(n):
        if t > 0:
            dr = drift(w, rs[t], rb[t])
            A[t] = -np.mean(dr - W0) / 0.015
            w = np.where(np.abs(w - W0) >= BANDS, W0, dr)
            k = drift(k, rs[t], rb[t])
        cal[t] = k - W0
        if from_end[t] == 5:
            last5 = np.sign(cal[t])                       # sign on the first of the last five days
        if from_end[t] <= 5:
            B[t] = -np.sign(cal[t])
        elif from_start[t] == 1:
            B[t] = last5
        if from_end[t] == 1:
            k = W0
    return A, B, cal


def run(P=None, end=None):
    no_params(P)
    b = Etf("etf_IEF", end)
    s = Etf("etf_SPY", end, dates=b.dates)
    rs, rb = s.cc.copy(), b.cc.copy()
    rs[:1] = rb[:1] = 0.0                                   # both portfolios start at 60% at the first IEF close
    s.cc[:1] = 0.0
    fe, fs = month_rank(b.dates)
    A, B, cal = signals(rs, rb, fe, fs)
    W = (A + B) / 2
    W[:SKIP] = 0.0
    p = held(W)
    cost = [fill_cost(W, "ES", q) + fill_cost(W, "ZN", q) + el.index_carry(p, s.days, "ES", q) for q in (False, True)]
    d = el.make_daily(b.dates, p * rs - p * rb, {"stock": rs, "note": rb}, {"stock": p, "note": -p}, cost[0], cost[1]).iloc[SKIP:]
    g1, c1, e1, h1 = next_open_leg(W, s, "ES")
    g2, c2, e2, h2 = next_open_leg(-W, b, "ZN", carry=False)
    v = el.make_daily(b.dates, g1 + g2, {"stock": rs, "note": rb}, {"stock": e1, "note": e2}, c1[0] + c2[0], c1[1] + c2[1],
                      held=h1 | h2).iloc[SKIP:]
    w = pd.DataFrame({"stock": W, "note": -W}, index=pd.DatetimeIndex(b.dates, name="date")).iloc[SKIP:]
    return el.Result(d, weights=w, variants={"next_open": v}, extras={"A": A, "B": B, "cal": cal, "rs": rs, "rb": rb})
