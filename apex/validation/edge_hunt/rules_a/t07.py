"""Test 7, REB-FULL: stock against bond, threshold and calendar rebalancing signals, SPY and IEF."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd
from numba import njit

import acommon as ac
from acommon import el

META = el.meta("t07")
DEFAULTS = dict(w0=0.60, last=5, div=0.015, rev_day=1, legs="AB", source="etf")
NEIGHBOURS = {"w50": {"w0": 0.50}, "w70": {"w0": 0.70}, "last3": {"last": 3}, "last4": {"last": 4}, "last7": {"last": 7},
              "div1.0": {"div": 0.010}, "div2.0": {"div": 0.020}, "reversal_day2": {"rev_day": 2}}
# fut_1997_2002 lies outside D and C: report its own numbers only, not the periods of META
SECONDARY = {"A_alone": {"legs": "A"}, "B_alone": {"legs": "B"}, "fut_1997_2002": {"source": "fut"}}
SKIP = 60


@njit(cache=True)
def _signals(rs, rb, w0, month_last):
    """S[t]: mean over d of S_d(t). Cal[t]: weight of the calendar portfolio before the reset, minus w0.
    All portfolios start at w0 at the close of row 0."""
    n, nd = len(rs), 26
    S, cal = np.zeros(n), np.zeros(n)
    w = np.full(nd, w0)
    wc = w0
    for t in range(1, n):
        g, h = 1 + rs[t], 1 + rb[t]
        for k in range(nd):
            dr = w[k] * g / (w[k] * g + (1 - w[k]) * h)
            S[t] += (dr - w0) / nd
            w[k] = w0 if abs(w[k] - w0) >= k / 1000.0 else dr
        wc = wc * g / (wc * g + (1 - wc) * h)
        cal[t] = wc - w0
        if month_last[t]:
            wc = w0
    return S, cal


def _calendar_signal(cal, from_end, from_start, last, rev_day):
    """B: -sign(Cal) on the last `last` trading days, +sign(Cal of the first of them) on day rev_day of the next month."""
    B, keep = np.zeros(len(cal)), 0.0
    for t in range(len(cal)):
        if from_end[t] == last:
            keep = np.sign(cal[t])
        if from_end[t] <= last:
            B[t] = -np.sign(cal[t])
        elif from_start[t] == rev_day:
            B[t], keep = keep, 0.0
    return B


def _daily(W, a, start):
    """W[t]: decision at the close of row t, long W stocks and short W notes until the next close."""
    P = np.r_[0.0, W]
    c = {}
    for s in (False, True):
        c[s] = (el.trade_cost(P, "ES", s) + el.trade_cost(-P, "ZN", s))[:-1] + el.index_carry(P[:-1], a["cd"], "ES", s)
    e = P[:-1]
    return el.make_daily(a["dates"], e * (a["rs"] - a["rb"]), {"stock": a["rs"], "note": a["rb"]},
                         {"stock": e, "note": -e}, c[False], c[True]).iloc[start:]


def _next_open(W, s, b, start):
    P = np.r_[0.0, W]
    out = {}
    for stress in (False, True):
        g1, c1 = ac.open_fill(P, s, "ES", stress)
        g2, c2 = ac.open_fill(-P, b, "ZN", stress, carry=False)
        out[stress] = c1 + c2
    x = {"stock": s.cc_x.fillna(0.0).to_numpy(float), "note": b.cc_x.fillna(0.0).to_numpy(float)}
    e, held = ac.open_exposure(P)
    return el.make_daily(s.index, g1 + g2, x, {"stock": e, "note": -e}, out[False], out[True], held=held).iloc[start:]


def run(P=None, end=None):
    p = ac.params(DEFAULTS, P)
    if p["source"] == "etf":
        s, b = ac.spy_ief(end)
        rs, rb, dates = s.cc_x.fillna(0.0).to_numpy(float), b.cc_x.fillna(0.0).to_numpy(float), s.index
    else:                                          # reported only: futures, settlement times differ
        f = [el.load("fut_" + k, ["date", "close_ratio_adj"], end=end).set_index("date").close_ratio_adj for k in ("ES", "ZN")]
        f = pd.concat(f, axis=1, join="inner", keys=["s", "b"]).loc["1997-09-10":"2002-07-29"]
        dates, r = f.index, (f / f.shift() - 1).fillna(0.0)
        rs, rb = r["s"].to_numpy(float), r["b"].to_numpy(float)
    mp = el.month_position(dates)
    fe, fs = mp.from_end.fillna(99).to_numpy(), mp.from_start.fillna(99).to_numpy()
    S, cal = _signals(rs, rb, p["w0"], fe == 1)
    A = -S / p["div"]
    B = _calendar_signal(cal, fe, fs, p["last"], p["rev_day"])
    A, B = A * ("A" in p["legs"]), B * ("B" in p["legs"])
    W = (A + B) / 2
    W[:SKIP] = 0.0                                 # the first position is decided at the close of day 61
    arr = dict(dates=dates, rs=rs, rb=rb, cd=el.calendar_days(dates))
    daily = _daily(W, arr, SKIP)
    weights = pd.DataFrame({"SPY": W, "IEF": -W}, index=pd.DatetimeIndex(dates, name="date")).iloc[SKIP:]
    # placebo material: A is a timed path, B sits on fixed dates (last days plus the reversal day)
    first = np.flatnonzero((fe == p["last"]) & (np.arange(len(fe)) >= SKIP))
    length = p["last"] + p["rev_day"]
    real = np.zeros(len(fe), bool)
    for q in range(length):
        real[np.minimum(first + q, len(fe) - 1)] = True
    ex = dict(arr=arr, A=A, S=S, cal=cal, B=B, blocks=ac.cut_blocks(B, first, length), real=real, fe=fe)
    res = el.Result(daily, weights=weights, extras=ex)
    if p["source"] == "etf":
        res.variants["next_open"] = _next_open(W, s, b, SKIP)
    return res


def placebo(rng, base):
    """The threshold path A is shifted round the circle by at least 60 days; the calendar path B goes in whole
    blocks (last five days plus reversal day) to random other dates. Costs are computed anew."""
    x = base.extras
    n = len(x["A"])
    k = el.random_shift(n - SKIP, rng)
    forbidden = x["real"].copy()
    forbidden[:SKIP] = True
    W = np.zeros(n)
    W[SKIP:] = np.roll(x["A"][SKIP:], k)
    W = (W + ac.place_blocks(n, x["blocks"], rng, forbidden)) / 2
    return el.Result(_daily(W, x["arr"], SKIP))
