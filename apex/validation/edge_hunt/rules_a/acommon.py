"""Shared parts of coder a's rules t07 to t14 and t17. PLAN.md rules; lib/CONTRACT.md interface.

Path convention: P has n + 1 values for n dates. P[t] = position held during the return that ends at the
close of day t, so it was decided (and filled, F1) at the close of day t - 1. P[n] is the decision of the
last close in the data: no return yet, but it tells whether the last position is kept or closed.
"""
import os
import sys

import numpy as np
import pandas as pd
from numba import njit

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import edgelib as el  # noqa: E402

CLOSE = pd.Timedelta(hours=16)
OPEN = pd.Timedelta(hours=9, minutes=30)
WARM = 250                       # "first trade after 250 days"


def params(defaults, P):
    p = dict(defaults)
    for k, v in (P or {}).items():
        if k not in p:
            raise KeyError(f"unknown parameter {k}")
        p[k] = v
    return p


# ---------------------------------------------------------------- results of close-to-close rules
def close_costs(P, dates, market, stress, carry=True):
    """Costs per day of a path P (n + 1 values) filled at the close."""
    c = el.trade_cost(P, market, stress)[:-1]
    return c + el.index_carry(P[:-1], el.calendar_days(dates), market, stress) if carry else c


def trades_from_path(P, dates, px, net):
    """One trade per run of an unchanged position. P[n] decides whether the last one is closed."""
    n = len(dates)
    chg = np.flatnonzero(np.diff(np.r_[0.0, P]) != 0)
    lim = np.r_[chg, n + 1]
    a, b = lim[:-1], lim[1:]
    keep = P[a] != 0
    a, b = a[keep], b[keep]
    t = pd.DatetimeIndex(dates) + CLOSE
    closed, last = b <= n, np.minimum(b, n) - 1
    cs = np.r_[0.0, np.cumsum(net)]
    return pd.DataFrame({"signal_time": t[a - 1], "entry_time": t[a - 1],
                         "exit_time": pd.Series(t[last]).where(closed),
                         "direction": np.sign(P[a]).astype(int), "entry_px": px[a - 1], "exit_px": px[last],
                         "size": np.abs(P[a]), "net": cs[last + 1] - cs[a]})


def close_result(dates, px, x, P, market, start, carry=True, extras=None):
    """Result of a one-market rule filled at the signal close. x: return ending on each day (row 0 unused)."""
    x = np.nan_to_num(np.asarray(x, float), nan=0.0) if np.isnan(x[0]) else np.asarray(x, float)
    e = P[:-1]
    cb, cs = close_costs(P, dates, market, False, carry), close_costs(P, dates, market, True, carry)
    d = el.make_daily(dates, e * x, {"mkt": x}, {"mkt": e}, cb, cs).iloc[start:]
    return el.Result(d, trades_from_path(P, dates, px, e * x - cb), extras=extras or {})


def open_fill(P, R, market, stress=False, carry=True):
    """The same decisions filled at the NEXT day's open. R: table of el.etf_returns.
    Row t: the old position P[t-1] is held over the night, the new one P[t] from the open to the close.
    The part that is kept earns the plain close-to-close return. Returns gross, cost."""
    new, old = P[:-1], np.r_[0.0, P[:-2]]
    kept = np.where(new * old > 0, np.sign(new) * np.minimum(np.abs(new), np.abs(old)), 0.0)
    cc, co, oc = (np.nan_to_num(R[c].to_numpy(float), nan=0.0) for c in ("cc_x", "co_x", "oc"))
    gross = kept * cc + (old - kept) * co + (new - kept) * oc
    fills = np.abs(new - old)
    cost = el.rt_cost(market, stress) / 2 * fills + el.thin_fill_cost(fills)
    if carry:
        cost = cost + el.index_carry(old, el.calendar_days(R.index), market, stress)
    return gross, cost


def open_exposure(P):
    """Position during the return that ends today: the old one over the night, the new one over the day."""
    new, old = P[:-1], np.r_[0.0, P[:-2]]
    return (old + new) / 2, (old != 0) | (new != 0)


def open_variant(P, R, market, start):
    g, cb = open_fill(P, R, market)
    _, cs = open_fill(P, R, market, True)
    x = np.nan_to_num(R["cc_x"].to_numpy(float), nan=0.0)
    e, held = open_exposure(P)
    return el.make_daily(R.index, g, {"mkt": x}, {"mkt": e}, cb, cs, held=held).iloc[start:]


# ---------------------------------------------------------------- the 15:55 check (section 3)
def session_prices(key, end):
    """Valid sessions of a 1-minute index file: 15:59 close, price at 15:55, and highs and lows up to both."""
    S = el.session_matrix(key, end)
    v = S.valid
    j = 15 * 60 + 55 - S.open_min
    H, L = S.H[v], S.L[v]
    return pd.DataFrame({"c59": el.price_at(S, "16:00")[v], "c55": el.price_at(S, "15:55")[v],
                         "h59": np.nanmax(H, axis=1), "l59": np.nanmin(L, axis=1),
                         "h55": np.nanmax(H[:, :j], axis=1), "l55": np.nanmin(L[:, :j], axis=1)}, index=S.dates[v])


def check_1555(key, market, end, decide):
    """decide(frame, 'c55' or 'c59') -> P (n + 1 values). Fill always at the 15:59 close.
    Returns the two variant frames, both from the first day after 250 days of the file."""
    f = session_prices(key, end)
    x = np.r_[0.0, f.c59.to_numpy()[1:] / f.c59.to_numpy()[:-1] - 1]
    out = {}
    for name, col in (("c1555", "c55"), ("c1559", "c59")):
        if len(f) <= WARM:
            continue
        P = decide(f, col)
        cb, cs = (close_costs(P, f.index, market, s) for s in (False, True))
        out[name] = el.make_daily(f.index, P[:-1] * x, {"mkt": x}, {"mkt": P[:-1]}, cb, cs).iloc[WARM:]
    return out


# ---------------------------------------------------------------- tests 11 and 12
@njit(cache=True)
def rsi_with_last(close, last, n):
    """Wilder RSI of the closes up to yesterday plus today's price last[t]. With last = close it is the plain RSI."""
    m = len(close)
    out = np.full(m, np.nan)
    up = dn = 0.0                                  # state after yesterday
    for i in range(1, m):
        ch = last[i] - close[i - 1]
        u, d = max(ch, 0.0), max(-ch, 0.0)
        ch = close[i] - close[i - 1]
        uc, dc = max(ch, 0.0), max(-ch, 0.0)
        if i <= n:
            a, b = up + u / n, dn + d / n
            up, dn = up + uc / n, dn + dc / n
        else:
            a, b = (up * (n - 1) + u) / n, (dn * (n - 1) + d) / n
            up, dn = (up * (n - 1) + uc) / n, (dn * (n - 1) + dc) / n
        if i >= n:
            out[i] = 50.0 if a + b == 0 else 100.0 * a / (a + b)
    return out


def sma_with_last(close, last, n):
    """Average of the last n - 1 closes before today and today's price."""
    prev = pd.Series(close).rolling(n - 1).sum().shift().to_numpy() if n > 1 else 0.0
    return (prev + last) / n


@njit(cache=True)
def _dip_path(px, rsi, slow, fast, thr, first):
    n = len(px)
    P = np.zeros(n + 1)
    held = False
    for t in range(first, n):
        if held:
            if px[t] > fast[t]:                    # first later close above the short average; no re-entry today
                held = False
        elif px[t] > slow[t] and rsi[t] < thr:
            held = True
        P[t + 1] = 1.0 if held else 0.0
    return P


RSI_DEFAULTS = dict(key=None, n=2, thr=10.0, slow=200, fast=5)
RSI_NEIGHBOURS = {"rsi5": {"thr": 5.0}, "rsi15": {"thr": 15.0}, "len3": {"n": 3},
                  "sma100": {"slow": 100}, "sma150": {"slow": 150}, "sma250": {"slow": 250},
                  "exit3": {"fast": 3}, "exit10": {"fast": 10}}


def run_rsi(P, end, key, market, minute_key):
    p = params({**RSI_DEFAULTS, "key": key}, P)

    def path(close, last):
        return _dip_path(last, rsi_with_last(close, last, p["n"]), sma_with_last(close, last, p["slow"]),
                         sma_with_last(close, last, p["fast"]), float(p["thr"]), WARM)

    R = el.etf_returns(p["key"], end)
    c = el.load(p["key"], ["date", "adj_open", "adj_close"], end=end).adj_close.to_numpy(float)
    pos = path(c, c)
    res = close_result(R.index, c, R.cc_x.to_numpy(float), pos, market, WARM)
    res.variants["next_open"] = open_variant(pos, R, market, WARM)
    if p["key"] == key and not P:                  # the 1-minute check belongs to the base rule only
        res.variants.update(check_1555(minute_key, market, end,
                                       lambda f, col: path(f.c59.to_numpy(float), f[col].to_numpy(float))))
    return res


# ---------------------------------------------------------------- tests 13 and 14
def ibs(high, low, close):
    """(close - low) / (high - low); NaN (no signal) if high = low. Rounded to 5 decimals: the price files carry
    noise of about 3e-7 in this ratio, and an exact 0.20 (say 0.28 / 1.40) must count as 0.20. Real prices in
    ticks are either exactly on the limit or more than 1e-5 away from it."""
    h, l, c = (np.asarray(v, float) for v in (high, low, close))
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(h > l, np.round((c - l) / (h - l), 5), np.nan)


def ibs_path(v, thr, first=0):
    s = np.nan_to_num(v, nan=9.0) <= thr
    s[:first] = False
    return np.r_[0.0, s.astype(float)]


def run_ibs(P, end, key, market, minute_key):
    p = params(dict(key=key, thr=0.20), P)
    R = el.etf_returns(p["key"], end)
    f = el.load(p["key"], ["date", "adj_high", "adj_low", "adj_close"], end=end)
    pos = ibs_path(ibs(f.adj_high, f.adj_low, f.adj_close), p["thr"])
    res = close_result(R.index, f.adj_close.to_numpy(float), R.cc_x.to_numpy(float), pos, market, 1)
    res.variants["next_open"] = open_variant(pos, R, market, 1)
    if p["key"] == key and not P:
        res.variants.update(check_1555(minute_key, market, end, lambda g, col: ibs_path(
            ibs(g["h" + col[1:]], g["l" + col[1:]], g[col]), p["thr"], WARM)))
    return res


# ---------------------------------------------------------------- month-end helpers (tests 7 to 10)
def spy_ief(end, stock="SPY"):
    """Returns of the traded stock ETF and of IEF on their common dates (IEF starts 2002-07-30)."""
    b = el.etf_returns("etf_IEF", end)
    s = el.etf_returns("etf_" + stock, end)
    s = s[s.index >= b.index[0]]
    if not s.index.equals(b.index):
        raise RuntimeError("SPY and IEF dates differ")
    # the row before the first common date is not used: no return into day 0
    s.iloc[0] = np.nan
    return s, b


def month_leader(end):
    """Test 8: +1 if SPY rose more than IEF since the last close of the previous month, -1 if less, 0 if equal
    or if that close does not exist. One value per close, on the common dates."""
    b = el.load("etf_IEF", ["date", "adj_close"], end=end).set_index("date").adj_close
    s = el.load("etf_SPY", ["date", "adj_close"], end=end).set_index("date").adj_close.reindex(b.index)
    m = el.shift_month(b.index)
    first = np.r_[True, m[1:] != m[:-1]]
    base = np.maximum.accumulate(np.where(first, np.arange(len(m)), 0)) - 1     # row of the last close of last month
    ok = base >= 0
    rs, rb = (v.to_numpy(float) / v.to_numpy(float)[base] - 1 for v in (s, b))
    return b.index, np.where(ok, np.sign(rs - rb), 0.0)


def place_blocks(n, blocks, rng, forbidden):
    """Rows of a new path of n rows: each given block of values goes to a random place that touches no
    forbidden row and no other block. blocks: array [block, row]. One free row follows each block, so that two
    blocks never join into one longer, cheaper trade (gate 4: same holding time, same cost)."""
    st = el.random_blocks(n, len(blocks), blocks.shape[1] + 1, rng, forbidden)
    st = st[rng.permutation(len(st))]
    out = np.zeros(n)
    out[st[:, None] + np.arange(blocks.shape[1])] = blocks
    return out


def cut_blocks(values, first_rows, length):
    """Blocks [block, row] of `length` rows of `values` starting at first_rows; rows past the end are 0."""
    v = np.r_[values, np.zeros(length)]
    return v[np.asarray(first_rows)[:, None] + np.arange(length)]
