"""Test 15, IBS-NQ-1800: buy the 18:00 reopen after a close near the day's low, sell at 15:55 (PLAN.md section 4). Coder a."""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import edgelib as el

META = el.meta("t15")
BASE = {"key": "NAS100", "thr": 0.20, "entry": "18:00"}
NEIGHBOURS = {"ibs0.10": {"thr": 0.10}, "ibs0.15": {"thr": 0.15}, "ibs0.25": {"thr": 0.25}, "entry0930": {"entry": "09:30"}}
SECONDARY = {}
_COLS = ["time_local", "open", "high", "low", "close", "suspect"]


def _ibs(S):
    """IBS of each session in S from the bars that ended by 15:55; NaN on invalid days and when high = low."""
    j = el._t("15:55") - S.open_min
    out = np.full(len(S.dates), np.nan)
    v = np.flatnonzero(S.valid)
    hi, lo, c = np.nanmax(S.H[v, :j], axis=1), np.nanmin(S.L[v, :j], axis=1), el.price_at(S, "15:55")[v]
    ok = hi > lo
    out[v[ok]] = (c[ok] - lo[ok]) / (hi[ok] - lo[ok])
    return out


def _first_evening_bar(minute, after, before):
    """Position of the first bar with a clock time of 18:00 or later that starts at or after `after` and before
    `before` (absolute minutes); -1 = none. Between a Friday and a Monday this is the Sunday reopen."""
    evening = np.flatnonzero(minute % 1440 >= 1080)
    i = np.searchsorted(minute[evening], after)
    pos = np.where(i < len(evening), evening[np.minimum(i, len(evening) - 1)], -1)
    return np.where((pos >= 0) & (minute[pos] < before), pos, -1)


def run(P=None, end=None):
    p = {**BASE, **(P or {})}
    night = p["entry"] == "18:00"
    S = el.session_matrix(p["key"], end=end)
    cal = el.calendar()
    cal = cal[(cal.index >= S.dates[0]) & (cal.index <= S.dates[-1])]
    row = S.dates.get_indexer(cal.index)                                    # -1: no session bar on that trading day
    pick = lambda v, bad: np.where(row >= 0, v[row], bad)
    ibs = pick(_ibs(S), np.nan)
    valid, early = pick(S.valid, False).astype(bool), cal.early.to_numpy(bool)
    sus = pick(S.suspect, False).astype(bool)
    # F2: sold at the open of the 15:55 bar (12:55 on an early close). An early close needs whole bars from 09:30 to
    # 13:00 as data rule 2 asks of a full day.
    whole = el._session_ok(~np.isnan(S.C), np.full(len(S.dates), 780 - S.open_min, np.int64), -1, -1, 1, -2, 5)
    early = early & pick(whole, False).astype(bool)
    (p1, m1), (p2, m2) = el.next_open(S, "12:55"), el.next_open(S, "15:55")
    px_out, m_out = np.where(early, pick(p1, np.nan), pick(p2, np.nan)), np.where(early, pick(m1, -1), pick(m2, -1))
    day0 = cal.index.values.astype("datetime64[D]").astype(np.int64) * 1440
    signal = np.nan_to_num(ibs, nan=9.0) <= p["thr"]                         # known at 15:55 of the row's day

    # u = 1..n-1: the day on which the position ends; u - 1: the trading day before it
    n = len(cal)
    u = np.arange(1, n)
    df = el.load(p["key"], _COLS, end=end)
    minute = df.time_local.values.astype("datetime64[m]").astype(np.int64)
    o, bad = df["open"].to_numpy(), np.r_[0, np.cumsum(df["suspect"].to_numpy() > 0)]
    if night:
        pos = _first_evening_bar(minute, day0[:-1] + 1080, day0[1:])
        px_in, t_in = np.where(pos >= 0, o[pos], np.nan), np.where(pos >= 0, minute[pos], -1)
    else:
        f, fm = el.next_open(S, "09:30")
        px_in, fm = pick(f, np.nan)[1:], pick(fm, -1)[1:]
        t_in = day0[1:] + fm
    ok = (valid | early)[1:] & np.isfinite(px_in) & np.isfinite(px_out[1:])
    u, px_in, t_in = u[ok], px_in[ok], t_in[ok]
    px, t_out = px_out[u], day0[u] + m_out[u]
    raw = px / px_in - 1.0
    d_in = pd.DatetimeIndex((t_in // 1440).astype("datetime64[D]")).as_unit("us")
    dates = cal.index[u]
    e = signal[u - 1].astype(float)

    # cost of a day with a position: one round trip, one thin fill, and overnight financing, rolls and the bill charge
    one = np.ones(len(u))
    cost = [el.rt_cost(p["key"], s) + el.thin_fill_cost(1) + 0 * one for s in (False, True)]
    cfd = 0 * one
    if night:
        nights = (day0[u] - t_in // 1440 * 1440) / 1440.0                    # exit date minus entry date
        cfd = el.cfd_long_charge(one, nights, el.bill_rate(d_in, end))
        cost = [c + el.index_carry(one, nights, p["key"], s) + cfd for c, s in zip(cost, (False, True))]
    x = raw - cfd                                                            # the charge also hits the always-long benchmark
    suspect = sus[u] | sus[u - 1] | (bad[np.searchsorted(minute, t_out)] > bad[np.searchsorted(minute, t_in)])
    daily = el.make_daily(dates, e * raw, {"mkt": x}, {"mkt": e}, e * cost[0], e * cost[1], held=e > 0, suspect=suspect)

    h = np.flatnonzero(e > 0)
    ts = lambda v: pd.DatetimeIndex(np.asarray(v).astype("datetime64[m]")).as_unit("us")
    tr = pd.DataFrame({"signal_time": ts(day0[u[h] - 1] + 955), "entry_time": ts(t_in[h]), "exit_time": ts(t_out[h]),
                       "direction": 1, "entry_px": px_in[h], "exit_px": px[h], "size": 1.0, "net": raw[h] - cost[0][h]})
    if signal[-1]:
        tr = pd.concat([tr, _open_trade(p, df, minute, day0[-1], night, end)], ignore_index=True)
    return el.Result(daily=daily, trades=tr, extras={"e": e, "raw": raw, "x": x, "cost": cost, "ibs": pd.Series(ibs, cal.index)})


def _open_trade(p, df, minute, day0, night, end):
    """The signal of the last day in the data. Filled if the file already holds that evening, else still waiting."""
    pos = _first_evening_bar(minute, np.array([day0 + 1080]), np.array([1 << 60]))[0] if night else -1
    t_in, a, b, net = pd.NaT, np.nan, np.nan, 0.0
    if pos >= 0:
        t_in, a, b = df.time_local.iloc[pos], float(df["open"].iloc[pos]), float(df["close"].iloc[-1])
        net = b / a - 1.0 - el.rt_cost(p["key"]) / 2 - el.thin_fill_cost(1)
    t = pd.DataFrame({"signal_time": [pd.Timestamp(day0 + 955, unit="m")], "entry_time": [t_in], "exit_time": [pd.NaT], "direction": 1,
                      "entry_px": a, "exit_px": b, "size": 1.0, "net": float(net)})
    for c in ("signal_time", "entry_time", "exit_time"):
        t[c] = t[c].astype("datetime64[us]")
    return t


def placebo(rng, base):
    """Gate 4 for timed rules: the position path moves by a random number of rows (at least 60, wrapping round). Every
    held day is bought and sold once, so a day's cost depends only on that day and is charged where the position lands."""
    x = base.extras
    e = np.roll(x["e"], el.random_shift(len(x["e"]), rng))
    d = pd.DataFrame({"gross": e * x["raw"], "x_mkt": x["x"], "e_mkt": e, "cost_base": e * x["cost"][0],
                      "cost_stress": e * x["cost"][1]}, index=base.daily.index)
    return el.Result(daily=d)
