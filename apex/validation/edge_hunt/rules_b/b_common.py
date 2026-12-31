"""Shared pieces of coder b for the intraday tests (t01, t02, t03, t04, t15).

Written from PLAN.md. From the library only: load, calendar, cost functions, bill rate, Result, make_daily, meta.
Method: all session bars of a market in one long sorted array of minute numbers. Every price is found by
binary search for "day x 1440 + minute". No day x minute matrix is used.
A bar with time stamp m covers m to m+1 and is known at m+1.
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import edgelib as el  # noqa: E402

DAY = 1440
MAX_AGE = 5                                  # data rule 2: a price at T is at most 5 minutes old


def hm(text):
    h, m = text.split(":")
    return int(h) * 60 + int(m)


# market: open, close, lunch (or None), first usable date, US calendar?
SPEC = {
    "NAS100": (hm("09:30"), hm("16:00"), None, None, True),
    "SPX500": (hm("09:30"), hm("16:00"), None, None, True),
    "NQFUT": (hm("09:30"), hm("16:00"), None, None, True),
    "DAX": (hm("09:00"), hm("17:30"), None, None, False),
    "CAC40": (hm("09:00"), hm("17:30"), None, None, False),
    "FTSE100": (hm("08:00"), hm("16:30"), None, None, False),
    "NIKKEI225": (hm("09:00"), hm("15:00"), (hm("11:30"), hm("12:30")), "2011-11-21", False),
    "HSI": (hm("09:30"), hm("16:00"), (hm("12:00"), hm("13:00")), "2012-03-05", False),
    "ASX200": (hm("10:00"), hm("16:00"), None, None, False),
}
NIKKEI_NEW_CLOSE = (pd.Timestamp("2024-11-05"), hm("15:30"))
INTL_LEFT_OUT = (pd.Timestamp("2023-02-20"), pd.Timestamp("2023-07-28"))


def day_number(ts):
    return int((pd.Timestamp(ts).normalize() - pd.Timestamp("1970-01-01")).days)


def to_time(minute_number):
    """Minute number(s) since 1970 to Timestamps in the clock of the market."""
    return pd.to_datetime(np.asarray(minute_number, "int64") * 60_000_000, unit="us")


def raw_bars(key, end=None, volume=False):
    cols = ["open", "high", "low", "close"] + (["volume"] if volume else [])
    names = el._schema(key)
    if "suspect" in names:
        cols.append("suspect")
    df = el.load(key, cols, end=end)
    minute = df["time_local"].to_numpy().astype("datetime64[m]").astype("int64")
    out = {c: df[c].to_numpy(float) for c in cols if c != "suspect"}
    out["suspect"] = (df["suspect"].to_numpy() != 0) if "suspect" in df else np.zeros(len(df), bool)
    out["minute"] = minute
    return out


class Sessions:
    """Bars of the valid sessions of one market (data rule 2). One row per valid session, in date order."""

    def __init__(self, key, end=None, volume=False):
        self.key = key
        opn, cls, lunch, first, us = SPEC[key]
        raw = raw_bars(key, end, volume)
        m = raw["minute"]
        day, tod = m // DAY, m % DAY
        close_of = np.full(len(m), cls)
        if key == "NIKKEI225":
            close_of[day >= day_number(NIKKEI_NEW_CLOSE[0])] = NIKKEI_NEW_CLOSE[1]
        keep = (tod >= opn) & (tod < close_of)
        if lunch:
            keep &= ~((tod >= lunch[0]) & (tod < lunch[1]))
        if first:
            keep &= day >= day_number(first)
        if not us:
            keep &= ~((day >= day_number(INTL_LEFT_OUT[0])) & (day <= day_number(INTL_LEFT_OUT[1])))
        if us:
            cal = el.calendar()
            full = cal.index[cal["full"].to_numpy()].to_numpy().astype("datetime64[D]").astype("int64")
            keep &= np.isin(day, full)
        k = np.flatnonzero(keep)
        day, tod, close_of = day[k], tod[k], close_of[k]
        days, a = np.unique(day, return_index=True)
        b = np.r_[a[1:], len(day)]
        good = np.zeros(len(days), bool)
        for i, (p, q) in enumerate(zip(a, b)):
            good[i] = self._valid(tod[p:q], opn, close_of[p], lunch, us)
        self.start_px, self.stop_px = a[good], b[good]          # bar positions [start, stop) of each valid session
        self.day = days[good]
        self.open_min, self.close_min, self.lunch = opn, close_of[a[good]], lunch
        self.minute = m[k]
        for c in ("open", "high", "low", "close", "suspect"):
            setattr(self, c, raw[c][k])
        typical = (self.high + self.low + self.close).astype(np.longdouble) / 3
        w = raw["volume"][k].astype(np.longdouble) if volume else np.ones(len(k), np.longdouble)
        self._num = np.r_[np.longdouble(0), np.cumsum(typical * w)]
        self._den = np.r_[np.longdouble(0), np.cumsum(w)]
        self.dates = pd.DatetimeIndex(self.day.astype("datetime64[D]").astype("datetime64[us]"))
        self.n = len(self.day)
        self.first_open = self.open[self.start_px]              # open of the 09:30 bar (09:31 if 09:30 is missing)
        self.last_close = self.close[self.stop_px - 1]          # the "15:59 close"
        s = np.r_[0, np.cumsum(self.suspect)]
        self.has_suspect = s[self.stop_px] > s[self.start_px]

    @staticmethod
    def _valid(t, opn, cls, lunch, us):
        """t: sorted minutes of the day that have a bar (lunch removed)."""
        if us:                                                  # bar at 09:30 or 09:31, and at 15:58 or 15:59
            if t[0] > opn + 1 or t[-1] < cls - 2:
                return False
            limit = 5
        else:                                                   # starts <= 5 min after the open, ends >= 5 min before the close
            if t[0] > opn + 5 or t[-1] + 1 < cls - 5:
                return False
            limit = 10
        parts = [t] if not lunch else [np.r_[t[t < lunch[0]], lunch[0]], np.r_[lunch[1] - 1, t[t >= lunch[1]]]]
        return all(len(x) < 2 or np.diff(x).max() - 1 <= limit for x in parts)

    def _pos(self, T):
        """Position of the first bar that starts at or after minute T of each session."""
        return np.searchsorted(self.minute, self.day * DAY + T, side="left")

    def price(self, T):
        """Close of the last session bar that ended at or before T, NaN when it ended more than 5 minutes before T."""
        p = self._pos(T) - 1
        ok = p >= self.start_px
        q = np.where(ok, p, 0)
        ok &= self.day * DAY + T - (self.minute[q] + 1) <= MAX_AGE
        return np.where(ok, self.close[q], np.nan)

    def fill(self, T):
        """Open and minute number of the first session bar that starts at or after T."""
        p = self._pos(T)
        ok = p < self.stop_px
        q = np.where(ok, p, 0)
        return np.where(ok, self.open[q], np.nan), np.where(ok, self.minute[q], -1)

    def average_price(self, T):
        """Mean of (H+L+C)/3 of the session bars that ended at or before T (volume weighted if volume was loaded)."""
        p = self._pos(T)
        d = self._den[p] - self._den[self.start_px]
        with np.errstate(invalid="ignore", divide="ignore"):
            v = np.where(d > 0, (self._num[p] - self._num[self.start_px]) / d, np.nan).astype(float)
        return np.round(v, 7)                                   # a price equal to the average must compare as equal

    def open_minutes_between(self, i, m0, m1):
        """Minutes of trading time of session i between two minute numbers, without the lunch break."""
        a, b = m0 - self.day[i] * DAY, m1 - self.day[i] * DAY
        gone = max(0, min(b, self.lunch[1]) - max(a, self.lunch[0])) if self.lunch else 0
        return b - a - gone


def check_minutes(S, i, step):
    """Checks from 30 minutes after the open to 30 minutes before the close, none from the first to the last
    minute of the lunch break (both ends included)."""
    t = range(S.open_min + 30, int(S.close_min[i]) - 30 + 1, step)
    return [x for x in t if not (S.lunch and S.lunch[0] <= x <= S.lunch[1])]


def noise_area(S, lookback=14, band=1.0, step=30, use_vwap=True, cost_market=None):
    """Tests 1, 2 and 3 on one market. Returns (trades, table): the trades and one row for each valid session after
    the warm-up."""
    all_T = sorted({t for i in ({0, S.n - 1} if S.n else ()) for t in check_minutes(S, i, step)})
    P, sig, avg, fpx, fmin = {}, {}, {}, {}, {}
    for T in all_T:
        P[T] = S.price(T)
        move = np.abs(P[T] / S.first_open - 1)
        # mean over the previous `lookback` valid sessions; a session without a price at T (only outside the US, where
        # gaps of 6 to 10 minutes are allowed) keeps its place in the window but gives no value
        w = np.full(S.n, np.nan)
        if S.n > lookback:
            v = np.lib.stride_tricks.sliding_window_view(move, lookback)       # row j = sessions j .. j+lookback-1
            have = np.isfinite(v[:-1])
            cnt = have.sum(axis=1)
            total = np.where(have, v[:-1], 0.0).sum(axis=1)
            w[lookback:] = np.where(cnt > 0, total / np.maximum(cnt, 1), np.nan)
        sig[T], avg[T] = w, S.average_price(T)
        fpx[T], fmin[T] = S.fill(T)
    rows, table = [], []
    for i in range(lookback, S.n):
        o, pc = S.first_open[i], S.last_close[i - 1]
        midnight = S.day[i] * DAY
        side, ent, mine = 0, None, []

        def close_trade(px, minute):
            mine.append((ent[0], ent[1], minute, side, ent[2], px))

        for T in check_minutes(S, i, step):
            p, s, a = P[T][i], sig[T][i], avg[T][i]
            if not (np.isfinite(p) and np.isfinite(s)) or (use_vwap and not np.isfinite(a)):
                continue
            upper, lower = max(o, pc) * (1 + band * s), min(o, pc) * (1 - band * s)
            px, minute = fpx[T][i], fmin[T][i]
            if use_vwap:                                        # test 1: exits first, then entries when flat
                leave = (side == 1 and p < max(upper, a)) or (side == -1 and p > min(lower, a))
            else:                                               # test 2: only the opposite band ends a position
                leave = (side == 1 and p < lower) or (side == -1 and p > upper)
            if leave:
                close_trade(px, minute)
                side = 0
            if side == 0:
                side = 1 if p > upper else -1 if p < lower else 0
                if side:
                    ent = (midnight + T, minute, px)
        if side:
            close_trade(S.last_close[i], midnight + S.close_min[i])
        length = S.open_minutes_between(i, midnight + S.open_min, midnight + S.close_min[i])
        gross = sum(t[3] * (t[5] / t[4] - 1) for t in mine)
        expo = sum(t[3] * S.open_minutes_between(i, t[1], t[2]) for t in mine) / length
        table.append((S.dates[i], gross, S.last_close[i] / o - 1, expo, len(mine), S.has_suspect[i]))
        rows += mine
    table = pd.DataFrame(table, columns=["date", "gross", "x", "e", "n", "suspect"]).set_index("date")
    return trades_frame(rows, cost_market or S.key), table


def trades_frame(rows, cost_market):
    """rows: (signal minute, entry minute, exit minute, direction, entry price, exit price)."""
    t = pd.DataFrame(rows, columns=["signal_time", "entry_time", "exit_time", "direction", "entry_px", "exit_px"])
    for c in ("signal_time", "entry_time", "exit_time"):
        t[c] = to_time(t[c].to_numpy())
    t["direction"] = t["direction"].astype("int64")
    t["size"] = 1.0
    gross = t["direction"] * (t["exit_px"] / t["entry_px"] - 1)
    t["net"] = gross - el.rt_cost(cost_market)
    return t


def one_market_result(S, lookback, band, step, use_vwap, cost_market=None):
    k = cost_market or S.key
    trades, tab = noise_area(S, lookback, band, step, use_vwap, k)
    n = tab["n"].to_numpy(float)
    daily = el.make_daily(tab.index, tab["gross"].to_numpy(float), {"mkt": tab["x"].to_numpy(float)},
                          {"mkt": tab["e"].to_numpy(float)}, n * el.rt_cost(k), n * el.rt_cost(k, True),
                          held=n > 0, suspect=tab["suspect"].to_numpy(bool))
    return el.Result(daily=daily, trades=trades)


NOISE_NEIGHBOURS = {**{f"lb{n}": {"lookback": n} for n in (7, 10, 20, 30, 90)},
                    **{f"band{b}": {"band": b} for b in (0.75, 1.25, 1.5)},
                    **{f"step{m}": {"step": m} for m in (15, 60)}}
