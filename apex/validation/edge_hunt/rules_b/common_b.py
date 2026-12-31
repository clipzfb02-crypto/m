"""Helpers of coder b. From the library only: loader, calendar dates, cost functions, Result, META."""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import edgelib as el  # noqa: E402

CLOSE_T, OPEN_T = pd.Timedelta(hours=16), pd.Timedelta(hours=9, minutes=30)


def no_params(P):
    if P:
        raise NotImplementedError("coder b wrote the base rule only")


def gaps(dates):
    """Calendar days since the previous row."""
    d = pd.DatetimeIndex(dates).values.astype("datetime64[D]").astype(np.int64)
    return np.concatenate([[0], d[1:] - d[:-1]]).astype(float) if len(d) else np.zeros(0)


def bill_between(dates, end):
    """Interest from the previous row to this row. Rate: last value published at the previous row. A value
    dated d is published on the next weekday."""
    b = el.load("BILL", end=end)
    b = b[b.dtb3_bond_equiv_pct.notna()]
    wd = b.date.dt.dayofweek
    pub = b.date + pd.to_timedelta(np.where(wd == 4, 3, np.where(wd == 5, 2, 1)), unit="D")
    q = pd.DataFrame({"date": pd.DatetimeIndex(dates).as_unit("us")})
    r = pd.DataFrame({"date": pub.dt.as_unit("us"), "pub": pub, "r": b.dtb3_bond_equiv_pct})
    m = pd.merge_asof(q, r, on="date", direction="backward")
    if len(m):
        if m.r.isna().any():
            raise ValueError("no bill rate")
        age = np.busday_count(m["pub"].values.astype("datetime64[D]"), m["date"].values.astype("datetime64[D]"))
        if age.max() > 5:
            raise ValueError("bill rate older than 5 business days")
    rate = m.r.to_numpy(float) / 100
    out = np.zeros(len(m))
    out[1:] = rate[:-1] * gaps(dates)[1:] / 365.0
    return out


class Etf:
    """Adjusted prices of one ETF and its futures-like returns."""

    def __init__(self, key, end, dates=None):
        d = el.load(key, ["date", "adj_open", "adj_high", "adj_low", "adj_close"], end=end)
        if dates is not None:
            d = d.set_index("date").reindex(dates).reset_index(names="date")
            if d.adj_close.isna().any():
                raise ValueError(f"{key}: missing days")
        self.dates = pd.DatetimeIndex(d.date)
        self.o, self.h, self.l, self.c = (d[f"adj_{k}"].to_numpy(float) for k in ("open", "high", "low", "close"))
        self.days = gaps(self.dates)
        self.bill = bill_between(self.dates, end)
        prev = np.concatenate([[np.nan], self.c[:-1]])
        self.night = self.o / prev - 1 - self.bill          # close to open, above bills
        self.day = self.c / self.o - 1                      # open to close
        self.night_raw = self.o / prev - 1
        self.cc = self.c / prev - 1 - self.bill             # close to close, above bills


def month_rank(dates):
    """1 = last NYSE trading day of the month, 2 = the one before ... and the same from the start."""
    cal = el.calendar().index
    m = np.asarray(cal.year * 12 + cal.month)
    first = np.searchsorted(m, m, side="left")
    last = np.searchsorted(m, m, side="right") - 1
    pos = np.arange(len(m))
    k = cal.get_indexer(pd.DatetimeIndex(dates))
    if (k < 0).any():
        raise ValueError("date is not an NYSE day")
    return (last - pos + 1)[k], (pos - first + 1)[k]


def held(dec):
    """dec[i] = position decided and filled at close i. Position during the return ending at i."""
    return np.concatenate([[0.0], np.asarray(dec, float)[:-1]]) if len(dec) else np.zeros(0)


def fill_cost(dec, market, stress):
    """Cost per day. The decision of the last close is part of the path: if it closes or cuts the position, that
    day pays for it (RULINGS_daily.md, ruling 3)."""
    return el.trade_cost(np.concatenate([held(dec), np.asarray(dec, float)[-1:]]), market, stress)[:-1]


def position_trades(dates, dec, px, net):
    """Runs of the same position. net: daily net return, aligned with dates."""
    n, rows, i = len(dec), [], 0
    while i < n:
        if dec[i] == 0:
            i += 1
            continue
        j = i + 1
        while j < n and dec[j] == dec[i]:
            j += 1
        t = dates[i] + CLOSE_T
        rows.append((t, t, dates[j] + CLOSE_T if j < n else pd.NaT, int(np.sign(dec[i])), px[i],
                     px[min(j, n - 1)], abs(float(dec[i])), float(np.sum(net[i + 1:j + 1]))))
        i = j
    return trade_frame(rows)


def trade_frame(rows):
    t = pd.DataFrame(rows, columns=["signal_time", "entry_time", "exit_time", "direction", "entry_px", "exit_px", "size", "net"])
    for c in ("signal_time", "entry_time", "exit_time"):
        t[c] = pd.to_datetime(t[c]).astype("datetime64[us]")
    return t


def close_daily(dates, dec, ret, days, market, start, carry=True):
    """Fills at the signal close. Rows from `start` on; dec before `start` must be 0."""
    p, g = held(dec), np.nan_to_num(ret)
    c = [fill_cost(dec, market, s) + (el.index_carry(p, days, market, s) if carry else 0.0) for s in (False, True)]
    d = el.make_daily(dates, p * g, {"mkt": g}, {"mkt": p}, c[0], c[1])
    return d.iloc[start:]


def next_open_leg(dec, f, market, carry=True):
    """Same decisions, filled at the open of the next row. Each day is marked at its close: the old position
    earns the night, the new one the day; the part held through earns the full close-to-close return."""
    new = held(dec)
    old = held(new)
    both = np.where(new * old > 0, np.sign(new) * np.minimum(abs(new), abs(old)), 0.0)
    night, day, cc = np.nan_to_num(f.night), f.day, np.nan_to_num(f.cc)
    gross = both * cc + (old - both) * night + (new - both) * day
    traded = abs(new - old)
    cost = [traded * (el.rt_cost(market, s) / 2 + el.thin_fill_cost(1))
            + (el.index_carry(old, f.days, market, s) if carry else 0.0) for s in (False, True)]
    return gross, cost, (old + new) / 2, (old != 0) | (new != 0)


def next_open_daily(f, dec, market, start):
    g, c, e, h = next_open_leg(dec, f, market)
    return el.make_daily(f.dates, g, {"mkt": np.nan_to_num(f.cc)}, {"mkt": e}, c[0], c[1], held=h).iloc[start:]


# ---------------------------------------------------------------- 1-minute index files (15:55 check)
class Minute:
    """Valid 09:30-16:00 sessions (data rule 2) of a 1-minute US index file: per valid day
    p1555, hi1555, lo1555 (bars that ended by 15:55) and c, hi, lo of the full session (c = 15:59 close)."""

    def __init__(self, key, end):
        d = el.load(key, ["time_local", "high", "low", "close"], end=end)
        t = d.time_local.values.astype("datetime64[m]").astype(np.int64)
        m = t % 1440
        k = np.flatnonzero((m >= 570) & (m < 960))
        day, m = t[k] // 1440, m[k] - 570
        cal = el.calendar()
        full = cal.index[cal.full.to_numpy()].values.astype("datetime64[D]").astype(np.int64)
        ok = np.isin(day, full)
        k, day, m = k[ok], day[ok], m[ok]
        u, i = np.unique(day, return_inverse=True)
        A = np.full((3, len(u), 390), np.nan)
        for q, c in enumerate(("high", "low", "close")):
            A[q, i, m] = d[c].to_numpy(float)[k]
        H, L, C = A
        good = np.zeros(len(u), bool)
        last_bar, before = np.zeros(len(u), int), np.zeros(len(u), int)
        for r in range(len(u)):
            b = np.flatnonzero(~np.isnan(C[r]))
            good[r] = b[0] <= 1 and b[-1] >= 388 and (np.diff(b) - 1).max(initial=0) <= 5
            last_bar[r] = b[-1]
            e = b[b <= 384]                               # the bar that starts at 15:54 ends at 15:55
            before[r] = e[-1] if len(e) else -1
        g = np.flatnonzero(good)
        self.dates = pd.DatetimeIndex(u[g].astype("datetime64[D]")).as_unit("us")
        self.days = gaps(self.dates)
        self.c, self.p = C[g, last_bar[g]], C[g, before[g]]
        self.bars = (last_bar[g], before[g])
        nz = len(g) > 0
        self.hi, self.lo = (np.nanmax(H[g], 1), np.nanmin(L[g], 1)) if nz else (np.zeros(0),) * 2
        self.hi_p, self.lo_p = (np.nanmax(H[g][:, :385], 1), np.nanmin(L[g][:, :385], 1)) if nz else (np.zeros(0),) * 2
        self.ret = np.concatenate([[0.0], self.c[1:] / self.c[:-1] - 1]) if nz else np.zeros(0)


def check_1555(key, end, market, decide):
    """decide(minute, final): decisions, first at row 250. Returns the two variants."""
    M = Minute(key, end)
    out = {}
    for name, final in (("c1555", False), ("c1559", True)):
        dec = decide(M, final) if len(M.dates) > 250 else np.zeros(len(M.dates))
        out[name] = close_daily(M.dates, dec, M.ret, M.days, market, 250)
    return out


# ---------------------------------------------------------------- family W decisions
def rsi_dip(closes, today, first):
    """Tests 11, 12. closes: final closes of all days. today: the price used as today's close in the signal
    (the final close itself, or the 15:55 price). First decision at row `first`."""
    n = len(closes)
    dec = np.zeros(n)
    if n <= first:
        return dec
    au = ad = 0.0            # Wilder averages, length 2, of the final closes up to yesterday
    cs = np.concatenate([[0.0], np.cumsum(closes)])
    pos = 0
    for i in range(1, n):
        ch = today[i] - closes[i - 1]
        u, d = (au + max(ch, 0.0)) / 2, (ad + max(-ch, 0.0)) / 2
        if i >= first:
            if pos:
                if today[i] > (closes[i - 4:i].sum() + today[i]) / 5:
                    pos = 0                               # sold at this close, no new entry today
            else:
                rsi = 100 * u / (u + d) if u + d > 0 else 50.0
                sma200 = (cs[i] - cs[i - 199] + today[i]) / 200
                if rsi < 10 and today[i] > sma200:
                    pos = 1
            dec[i] = pos
        ch = closes[i] - closes[i - 1]
        au, ad = (au + max(ch, 0.0)) / 2, (ad + max(-ch, 0.0)) / 2
    return dec


def low_close(hi, lo, px, first):
    """Tests 13, 14: IBS <= 0.20."""
    r = hi - lo
    ibs = np.divide(px - lo, r, out=np.full(len(px), np.nan), where=r > 0)
    ibs = np.round(ibs, 5)                                # RULINGS_daily.md, ruling 1: 0.28 / 1.40 is 0.20
    dec = (ibs <= 0.20).astype(float)
    dec[:first] = 0
    return dec


def turnaround(dates, closes, today, first):
    """Test 17: full-session Monday, Tuesday open, today's price below the previous close."""
    cal = el.calendar()
    full = pd.DatetimeIndex(dates).isin(cal.index[cal.full.to_numpy()])
    tue = (pd.DatetimeIndex(dates) + pd.Timedelta(days=1)).isin(cal.index)
    dec = np.zeros(len(closes))
    dec[1:] = today[1:] < closes[:-1]
    dec *= (pd.DatetimeIndex(dates).dayofweek == 0) & full & tue
    dec[:first] = 0
    return dec


def run_w(etf, minute_key, market, dec_daily, start, dec_minute, end):
    f = Etf(etf, end)
    dec = dec_daily(f)
    d = close_daily(f.dates, dec, f.cc, f.days, market, start)
    n = np.concatenate([np.zeros(len(f.dates) - len(d)), el.net(d)])
    var = {"next_open": next_open_daily(f, dec, market, start)}
    var.update(check_1555(minute_key, end, market, dec_minute))
    return el.Result(d, trades=position_trades(f.dates, dec, f.c, n), variants=var, extras={"dec": dec})
