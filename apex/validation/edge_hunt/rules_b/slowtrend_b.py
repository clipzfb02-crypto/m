"""Coder b: the shared part of tests 18 and 19 (PLAN.md, family S). Only the loader, the cost functions,
the bill return and the Result type come from the library.

Time line of one market, in its OWN trading days s: weight decided at the close of s, filled at the close
of s+1, so the return that ends on day s was earned by the weight decided on day s-2.
"""
import os
import sys

import numpy as np
import pandas as pd
from scipy.signal import lfilter

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import edgelib as el  # noqa: E402

FUT = {"ES": "eq", "ZN": "bond", "ZB": "bond", "CL": "energy", "NG": "energy", "GC": "metal", "SI": "metal",
       "HG": "metal", "6E": "fx", "6J": "fx", "6B": "fx", "ZC": "grain", "ZS": "grain", "ZW": "grain"}
ETF = {"SPY": "eq", "IEF": "bond", "TLT": "bond", "USO": "energy", "GLD": "metal", "SLV": "metal",
       "FXE": "fx", "FXY": "fx", "UUP": "fx", "DBC": "broad"}
FUT_END = pd.Timestamp("2020-06-30")          # all futures close at this close, the ETF book is entered there
SWITCH = pd.Timestamp("2020-06-29")           # the decision that is filled at the close of FUT_END
RISK, MULT, YEAR, MAX_GAP = 0.12, 2.0, 252, 5


def ew_mean(x, lam):
    """Weighted mean of all values so far, weights lam**age, divided by the sum of the weights."""
    one = np.ones(len(x))
    return lfilter([1.0], [1.0, -lam], x) / lfilter([1.0], [1.0, -lam], one)


def ew_sd(x, lam):
    """EW standard deviation around the EW mean, with the usual correction for a finite sample.
    NaN values (dropped price changes) are left out; such a day carries the last value."""
    ok = ~np.isnan(x)
    v, one = x[ok], np.ones(ok.sum())
    w = lfilter([1.0], [1.0, -lam], one)
    w2 = lfilter([1.0], [1.0, -lam * lam], one)
    m = lfilter([1.0], [1.0, -lam], v) / w
    m2 = lfilter([1.0], [1.0, -lam], v * v) / w
    with np.errstate(divide="ignore", invalid="ignore"):
        sd = np.sqrt(np.maximum(m2 - m * m, 0) * w * w / (w * w - w2))
    out = np.full(len(x), np.nan)
    out[ok] = sd
    return pd.Series(out).ffill().to_numpy()


def read_market(name, end):
    """dates, px (price of the file), ret (futures-like return ending on each day, NaN = first day or dropped),
    level (chained index of the kept returns), roll (bool)."""
    if name in FUT:
        d = el.load("fut_" + name, ["date", "close_ratio_adj", "roll_day", "flags"], end=end)
        px, roll = d["close_ratio_adj"].to_numpy(float), d["roll_day"].to_numpy() == 1
        bad = d["flags"].astype("string").fillna("").str.contains("roll_without_overlap").to_numpy(bool)
        minus = 0.0
    else:
        d = el.load("etf_" + name, ["date", "adj_close"], end=end)
        px, roll = d["adj_close"].to_numpy(float), np.zeros(len(d), bool)
        bad = roll.copy()
        minus = el.bill_return(d["date"], end)            # data rule 4
    if len(d) == 0:
        return None
    dates = pd.DatetimeIndex(d["date"])
    ret = np.r_[np.nan, px[1:] / px[:-1] - 1] - minus
    total = ret + minus                               # ETF: change of adj_close (data rule 4: signals use adj_*)
    drop = bad | (el.calendar_days(dates) > MAX_GAP)
    ret[drop], total[drop] = np.nan, np.nan
    return dict(name=name, dates=dates, px=px, ret=ret, roll=roll, level=np.cumprod(1 + np.nan_to_num(ret)),
                level_total=np.cumprod(1 + np.nan_to_num(total)))


def sector_share(markets, sectors, first):
    """1/6 for each sector, split equally over its markets that have at least `first` closes. One array for
    each market on its own days. A sector without such a market stays in cash."""
    start = {m["name"]: m["dates"][first - 1] for m in markets if len(m["dates"]) >= first}
    out = {}
    for m in markets:
        live = np.zeros(len(m["dates"]))
        for k, s in start.items():
            if sectors[k] == sectors[m["name"]]:
                live += m["dates"] >= s
        mine = m["name"] in start
        out[m["name"]] = np.where(m["dates"] >= start[m["name"]], 1 / 6 / np.maximum(live, 1), 0.0) if mine else live * 0
    return out


def in_place(decided):
    """Weight that earned the return ending on each own day."""
    return np.r_[0.0, 0.0, decided][:len(decided)]


def build(decide, first, meta, end):
    """decide(market, share) -> (weights decided on own days, same for the always-long book, dict for checks)."""
    end = None if end is None else pd.Timestamp(end).normalize()
    fut_closed = end is None or end >= FUT_END
    books, info = [], {}
    for sectors in (FUT, ETF):
        ms = [m for m in (read_market(k, end) for k in sectors) if m is not None]
        share = sector_share(ms, sectors, first)
        for m in ms:
            m["dec"], m["dec_long"], m["check"] = decide(m, share[m["name"]])
            m["share"], m["is_fut"] = share[m["name"]], m["name"] in FUT
            books.append(m)
            info[m["name"]] = m

    days = pd.DatetimeIndex([])
    for m in books:
        d = m["dates"]
        days = days.union(d[d <= FUT_END] if m["is_fut"] else d[d > FUT_END])
    n = len(days)
    gross, long_, base, stress, net_w, net_l = (np.zeros(n) for _ in range(6))
    held, table, orders, start_dec, start_day = np.zeros(n, bool), {}, [], [], []
    for m in books:
        d, r = m["dates"], np.nan_to_num(m["ret"])
        w, wl = in_place(m["dec"]), in_place(m["dec_long"])
        use = np.asarray(d <= FUT_END) if m["is_fut"] else np.asarray(d > FUT_END)
        w, wl = np.where(use, w, 0.0), np.where(use, wl, 0.0)
        market = m["name"] if m["is_fut"] else "ETF_TREND"
        shut = m["is_fut"] and fut_closed                 # closed at the last futures price: one more row with 0
        cost = []
        for st in (False, True):
            c = el.trade_cost(np.r_[w, 0.0] if shut else w, market, st)[:len(w)]
            c = c + (el.rt_cost(market, st) * np.abs(w) * m["roll"] if m["is_fut"]
                     else el.etf_short_borrow(w, el.calendar_days(d)))
            cost.append(c)
        at = days.get_indexer(d[use])
        gross[at] += (w * r)[use]
        long_[at] += (wl * r)[use]
        base[at] += cost[0][use]
        stress[at] += cost[1][use]
        # a day without a bar of this market lies inside the holding time that ends at its next bar
        f = pd.DataFrame({"w": w[use], "l": wl[use]}, index=d[use]).reindex(days).bfill()
        if use.any():
            f.loc[days < d[use][0]] = 0.0                 # nothing is held before the first own day of the period
        f = f.fillna(0.0) if (shut or not m["is_fut"]) else f.ffill().fillna(0.0)
        net_w += f["w"].to_numpy()
        net_l += f["l"].to_numpy()
        held |= f["w"].to_numpy() != 0
        # weights by the day of decision
        t = pd.Series(m["dec"], index=d).reindex(days, method="ffill").fillna(0.0)
        table[m["name"]] = t.where((days < SWITCH) if m["is_fut"] else (days >= SWITCH), 0.0)
        if m["is_fut"] and len(d) >= first:
            start_dec.append(d[first - 1])
            if len(d) > first + 1:
                start_day.append(d[first + 1])
        # one row for each change of the weight that was filled
        nxt = np.r_[w[1:], 0.0 if shut else np.nan]       # weight after the close of this own day
        delta = np.where(np.isnan(nxt), 0.0, nxt - w)
        if not np.isnan(m["dec"][-1]) and not shut and len(d) > 1 and use[-1]:
            delta[-1] = m["dec"][-2] - w[-1]              # filled at the very last close
            nxt[-1] = m["dec"][-2]
        i = np.flatnonzero(np.abs(delta) > 1e-15)
        orders.append(pd.DataFrame({
            "market": m["name"], "signal_time": d[np.maximum(i - 1, 0)] + pd.Timedelta(hours=16),
            "entry_time": d[i] + pd.Timedelta(hours=16), "exit_time": pd.NaT, "direction": np.sign(delta[i]).astype(int),
            "entry_px": m["px"][i], "exit_px": m["px"][i], "size": np.abs(delta[i]), "weight_after": nxt[i]}))

    spx = np.zeros(n)
    for k in ("ES", "SPY"):
        if k in info:
            m = info[k]
            use = np.asarray(m["dates"] <= FUT_END) if m["is_fut"] else np.asarray(m["dates"] > FUT_END)
            spx[days.get_indexer(m["dates"][use])] = np.nan_to_num(m["ret"])[use]
    e_book = np.divide(net_w, net_l, out=np.zeros(n), where=np.abs(net_l) > 1e-15)
    daily = el.make_daily(days, gross, {"spx": spx, "book": long_}, {"spx": np.zeros(n), "book": e_book}, base, stress, held=held)
    weights = pd.DataFrame({k: table.get(k, 0.0) for k in (*FUT, *ETF)}, index=days)      # a cut run may lack late markets
    weights.index.name = "date"
    daily = daily[daily.index >= min(start_day)] if start_day else daily.iloc[0:0]
    weights = weights[weights.index >= min(start_dec)] if start_dec else weights.iloc[0:0]
    o = pd.concat(orders).sort_values(["entry_time", "market"], kind="stable", ignore_index=True)
    return el.Result(daily=daily, weights=weights, extras={"markets": info, "orders": o})
