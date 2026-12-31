"""t20 CRY-DONCH. Long or flat breakout ensemble on BTC and ETH (PLAN.md section 4, family K).

A weight decided at the close of day t is filled at the open of the next daily bar. Funding paid on a day (both
coins together) is a cost in `cost_base` and `cost_stress`; funding received (the real rate can be negative) is in
`gross`, because the contract wants costs >= 0. The signed figure is the column `funding`.
"""
import os
import sys

import numpy as np
import pandas as pd
from numba import njit

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import edgelib as el  # noqa: E402

META = el.meta("t20")
LOOKBACKS = (5, 10, 20, 30, 60, 90, 150, 250, 360)
BASE = dict(lookbacks=LOOKBACKS, target=0.25, cap=2.0, vol_days=90, threshold=0.20, history=360)
NEIGHBOURS = {**{f"n_{n}": {"lookbacks": (n,)} for n in LOOKBACKS}, "target_15": {"target": 0.15}, "target_40": {"target": 0.40},
              "no_threshold": {"threshold": 0.0}}
SECONDARY = {}
COINS = {"BTC": ("BTC_bitstamp_1d", "BTC_funding_1h"), "ETH": ("ETH_coinbase_1d", "ETH_funding_1h")}
FRAME_FROM = pd.Timestamp("2015-01-01")          # start of D; BTC positions carry in from 2012 on
FUNDING_REAL_FROM = pd.Timestamp("2019-04-30")
FUNDING_ASSUMED = 0.0003                         # a day, before that date
CAPITAL = 0.5                                    # half each


@njit(cache=True)
def breakout_state(close, n, first):
    """1 = the model wants to be long after this close. Channel = highest and lowest of the last n closes, today
    included. The stop used at close t is the highest mid-point from the entry signal to t-1."""
    state, stops = np.zeros(len(close)), np.full(len(close), np.nan)
    long, stop = False, 0.0
    for t in range(first, len(close)):
        hi, lo = close[t], close[t]
        for u in range(t - n + 1, t):
            hi, lo = max(hi, close[u]), min(lo, close[u])
        mid = 0.5 * (hi + lo)
        if long:
            if close[t] <= stop:
                long = False                     # no new entry at the same close
            else:
                stop = max(stop, mid)
        elif close[t] >= hi:
            long, stop = True, mid
        state[t] = 1.0 if long else 0.0
        stops[t] = stop if long else np.nan      # the stop for the next close
    return state, stops


@njit(cache=True)
def hold_path(count, size, first, threshold):
    """count = share of models that are long, size = full weight at today's volatility. A change of the count trades
    to the target. Otherwise only a target more than `threshold` of the holding away trades."""
    h = np.zeros(len(count))
    for t in range(first, len(count)):
        prev = h[t - 1] if t else 0.0
        was = count[t - 1] if t > first else 0.0
        target = count[t] * size[t]
        h[t] = target if count[t] != was or abs(target - prev) > threshold * prev else prev
    return h


def _funding(key, dates, end):
    f = el.load(key, ["time_utc", "interest_1h"], end=end)
    day = f["interest_1h"].groupby(f["time_utc"].dt.normalize()).sum()
    v = day.reindex(dates).ffill().to_numpy(float).copy()        # a day without any row: last known day
    v[np.asarray(dates < FUNDING_REAL_FROM)] = FUNDING_ASSUMED
    if np.isnan(v).any():
        raise ValueError(f"t20: no funding for {key} on {dates[np.isnan(v)][0].date()}")
    return v


def _coin(key, p, end):
    """Own rows of one coin: decided weights (rule and always long), close-to-close and open-to-close returns."""
    d = el.load(key, ["date", "open", "close"], end=end)
    c, o, first = d["close"].to_numpy(float), d["open"].to_numpy(float), p["history"] - 1
    n = len(c)
    ret = np.r_[np.nan, c[1:] / c[:-1] - 1] if n else np.empty(0)
    vol = pd.Series(ret).rolling(p["vol_days"]).std().to_numpy() * np.sqrt(365)
    size = np.minimum(np.divide(p["target"], vol, out=np.full(n, p["cap"]), where=vol > 0), p["cap"])
    count = np.zeros(n)
    for k in p["lookbacks"]:
        count += breakout_state(c, k, first)[0]
    count /= len(p["lookbacks"])
    on = (np.arange(n) >= first).astype(float)
    return dict(date=pd.DatetimeIndex(d["date"]), w=CAPITAL * hold_path(count, size, first, p["threshold"]),
                wl=CAPITAL * hold_path(on, size, first, p["threshold"]), cc=np.nan_to_num(ret), oc=c / o - 1, active=on)


def run(P=None, end=None):
    p = {**BASE, **(P or {})}
    coins = {k: _coin(v[0], p, end) for k, v in COINS.items()}
    idx = pd.DatetimeIndex(np.unique(np.concatenate([m["date"].to_numpy() for m in coins.values()])), name="date")
    idx = idx[idx >= FRAME_FROM]
    T, K = len(idx), len(coins)
    W, old, new, lold, lnew, cc, oc, act, fund = (np.zeros((T, K)) for _ in range(9))
    cost = {s: np.zeros((T, K)) for s in (False, True)}
    for j, (k, m) in enumerate(coins.items()):
        date = m["date"].to_numpy()
        fund[:, j] = _funding(COINS[k][1], idx, end)
        if not len(date):
            continue
        q = idx.get_indexer(m["date"])
        q, r = q[q >= 0], np.flatnonzero(q >= 0)
        cc[q, j], oc[q, j] = m["cc"][r], m["oc"][r]
        last = np.searchsorted(date, idx.to_numpy(), side="right") - 1      # own row of this day, or the last one before
        own = np.zeros(T, bool)
        own[q] = True
        pick = lambda v, i: np.where(i >= 0, v[np.maximum(i, 0)], 0.0)      # noqa: E731
        W[:, j] = pick(m["w"], last)
        for v, a, b in ((m["w"], old, new), (m["wl"], lold, lnew)):
            b[:, j] = pick(v, last - 1)                                     # decided one row ago, held from today's open
            a[:, j] = np.where(own, pick(v, last - 2), b[:, j])             # held from the last close to today's open
        act[:, j] = pick(m["active"], last - 1)                             # this coin's half is invested
        full = np.r_[0.0, m["w"][:-1]]                                      # weight held from the open of each own row
        for s in cost:
            cost[s][q, j] = el.trade_cost(full, "DONCH", s)[r]
    # the part kept earns close to close, the part traded at the open earns open to close
    pnl = lambda a, b: a * cc + (b - a) * oc                                # noqa: E731
    funding = new * fund
    fsum = funding.sum(1)
    paid = np.maximum(fsum, 0.0)
    gross = pnl(old, new).sum(1) + np.maximum(-fsum, 0.0)
    trade = {s: cost[s].sum(1) for s in cost}
    e = np.divide(new.sum(1), lnew.sum(1), out=np.zeros(T), where=lnew.sum(1) > 0)
    a_old = np.vstack([act[:1], act[:-1]]) if T else act
    hold = pnl(CAPITAL * a_old, CAPITAL * act).sum(1)
    daily = el.make_daily(idx, gross, {"hold": hold, "sized": pnl(lold, lnew).sum(1)}, {"hold": np.zeros(T), "sized": e},
                          trade[False] + paid, trade[True] + paid, held=((old > 0) | (new > 0)).any(1), funding=fsum)
    # what a position earns on each day: before the half of a coin is open its returns are 0, in the placebo too
    keep, moved, rate = act * (cc - oc), act * oc, act * fund
    return el.Result(daily=daily, weights=pd.DataFrame(W, index=idx, columns=list(coins)),
                     extras=dict(old=old, new=new, r_old=keep, r_new=moved, fund=rate, trade=trade))


def placebo(rng, base):
    """Gate 4: the position path of both coins, costs and exposure with it, moved by a random number of days (at
    least 60, wrapping round). Returns and funding stay on their dates."""
    x, d = base.extras, base.daily
    take = (np.arange(len(d)) - el.random_shift(len(d), rng)) % len(d)
    new = x["new"][take]
    funding = np.einsum("ij,ij->i", new, x["fund"])
    paid = np.maximum(funding, 0.0)
    out = {"gross": np.einsum("ij,ij->i", x["old"][take], x["r_old"]) + np.einsum("ij,ij->i", new, x["r_new"]) + np.maximum(-funding, 0.0)}
    for c in d.columns[1:]:
        v = d[c].to_numpy()
        out[c] = v if c.startswith("x_") else v[take]
    out.update(cost_base=x["trade"][False][take] + paid, cost_stress=x["trade"][True][take] + paid, funding=funding)
    return el.Result(daily=pd.DataFrame(out, index=d.index), weights=base.weights)
