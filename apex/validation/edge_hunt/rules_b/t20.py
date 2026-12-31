"""Test 20, CRY-DONCH (coder b). Decision at the close of a UTC day, fill at the open of the next day."""
import os
import sys

import numpy as np
import pandas as pd
from numba import njit

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import edgelib as el  # noqa: E402

META = el.meta("t20")
RULE = dict(ns=(5, 10, 20, 30, 60, 90, 150, 250, 360), target=0.25, vol_days=90, cap=2.0, threshold=0.20, first=360)
COINS = {"BTC": ("BTC_bitstamp_1d", "BTC_funding_1h"), "ETH": ("ETH_coinbase_1d", "ETH_funding_1h")}
ACTUAL_FROM, FLAT_RATE = pd.Timestamp("2019-04-30"), 0.0003


@njit
def breakout(c, n, begin):
    """1 = long after the close of the day. Channel of the last n closes, today included. The stop used today
    was set yesterday; it is the highest mid-point since entry (entry day included)."""
    state, stop_used, on, stop = np.zeros(len(c)), np.full(len(c), np.nan), False, 0.0
    for t in range(begin, len(c)):        # flat before the first allowed close
        w = c[t - n + 1:t + 1]
        top, mid = w.max(), (w.max() + w.min()) / 2
        if on:
            stop_used[t] = stop
            if c[t] <= stop:
                on = False
            else:
                stop = max(stop, mid)
        elif c[t] >= top:
            on, stop = True, mid
        state[t] = on
    return state, stop_used


def hold_with_threshold(share, size, first, threshold):
    """share = part of the nine models that is long, size = weight of a full position. A change of share trades
    to the target; a change of size alone only if the target is more than 20% away from the holding."""
    out, w, last = np.zeros(len(share)), 0.0, 0.0
    for t in range(first - 1, len(share)):
        goal = share[t] * size[t]
        if share[t] != last or (w > 0 and abs(goal / w - 1) > threshold):
            w = goal
        last, out[t] = share[t], w
    return out


def coin(name, p, end):
    d = el.load(COINS[name][0], ["date", "open", "close"], end=end)
    if len(d) == 0:
        return None
    days, o, c = pd.DatetimeIndex(d["date"]), d["open"].to_numpy(float), d["close"].to_numpy(float)
    r = np.r_[np.nan, c[1:] / c[:-1] - 1]
    vol = pd.Series(r).rolling(p["vol_days"]).std(ddof=1).to_numpy() * np.sqrt(365)
    size = 0.5 * np.minimum(p["target"] / vol, p["cap"])
    runs = [breakout(c, n, p["first"] - 1) for n in p["ns"]]
    share = np.sum([s for s, _ in runs], axis=0) / len(p["ns"])
    dec = hold_with_threshold(share, size, p["first"], p["threshold"])
    dec_long = hold_with_threshold(np.ones(len(c)), size, p["first"], p["threshold"])
    dec_hold = np.where(np.arange(len(c)) >= p["first"] - 1, 0.5, 0.0)

    gap, day = np.r_[0.0, o[1:] / c[:-1] - 1], c / o - 1

    def earn(w):                                   # w[t] is held from the open of t; until then the weight before
        now = np.r_[0.0, w[:-1]]
        return now, np.r_[0.0, now[:-1]] * (gap + gap * day) + now * day      # the part kept earns close to close

    f = el.load(COINS[name][1], end=end)
    f = f.groupby(f["time_utc"].dt.normalize())["interest_1h"].sum().reindex(days)
    fund = np.where(days < ACTUAL_FROM, FLAT_RATE, f.to_numpy(float))
    if np.isnan(fund).any():
        raise ValueError(f"t20: a day without any funding row for {name}: {days[np.isnan(fund)][0]}")
    w, g = earn(dec)
    wl, gl = earn(dec_long)
    wh, gh = earn(dec_hold)
    return pd.DataFrame({"open": o, "close": c, "vol": vol, "size": size, "share": share, "decided": dec, "w": w, "on_day": ((w > 0) | (np.r_[0.0, w[:-1]] > 0)).astype(float), "gross": g,
                         "w_long": wl, "g_long": gl, "w_hold": wh, "g_hold": gh, "funding": w * fund,
                         "cost_base": el.trade_cost(w, "DONCH"), "cost_stress": el.trade_cost(w, "DONCH", True),
                         **{f"on_{n}": s for n, (s, _) in zip(p["ns"], runs)},
                         **{f"stop_{n}": q for n, (_, q) in zip(p["ns"], runs)}}, index=days)


def run(P=None, end=None):
    p = {**RULE, **(P or {})}
    C = {k: v for k, v in ((k, coin(k, p, end)) for k in COINS) if v is not None}
    days = C["BTC"].index
    for v in C.values():
        days = days.union(v.index)
    cols = ["gross", "g_long", "g_hold", "funding", "cost_base", "cost_stress", "w", "w_long", "on_day"]
    s = sum(v[cols].reindex(days).fillna(0.0) for v in C.values())
    # the loader's cost check wants costs >= 0: funding paid is a cost, funding received is part of the gross return
    paid, got = s["funding"].clip(lower=0), (-s["funding"]).clip(lower=0)
    e = np.divide(s["w"], s["w_long"], out=np.zeros(len(s)), where=s["w_long"].to_numpy() > 0)
    daily = el.make_daily(days, s["gross"] + got, {"hold": s["g_hold"], "sized": s["g_long"]}, {"hold": np.zeros(len(s)), "sized": e},
                          s["cost_base"] + paid, s["cost_stress"] + paid, held=s["on_day"].to_numpy() > 0)
    weights = pd.DataFrame({k: (C[k]["decided"].reindex(days).ffill().fillna(0.0) if k in C else 0.0) for k in COINS}, index=days)
    weights.index.name = "date"
    first = p["first"]
    orders = []
    for k, v in C.items():
        w = v["w"].to_numpy()
        i = np.flatnonzero(np.abs(np.diff(w, prepend=0.0)) > 1e-15)
        dw = np.diff(w, prepend=0.0)[i]
        orders.append(pd.DataFrame({"market": k, "signal_time": v.index[i], "entry_time": v.index[i], "exit_time": pd.NaT,
                                    "direction": np.sign(dw).astype(int), "entry_px": v["open"].to_numpy()[i],
                                    "exit_px": v["open"].to_numpy()[i], "size": np.abs(dw), "weight_after": w[i]}))
    o = pd.concat(orders).sort_values(["entry_time", "market"], kind="stable", ignore_index=True)
    return el.Result(daily=daily.iloc[first:], weights=weights.iloc[first - 1:], extras={"coins": C, "orders": o})
