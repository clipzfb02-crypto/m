"""Shared library of the pre-registered edge test (PLAN.md). Interface: CONTRACT.md.

Section numbers in comments refer to PLAN.md. Nothing here holds a rule of a test.
"""
import os
from dataclasses import dataclass, field
from types import SimpleNamespace

import numpy as np
import pandas as pd
from numba import njit
from scipy import stats

E = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OPEN_DIR = os.path.join(E, "split", "open")
LOCK = pd.Timestamp("2023-01-01")          # first locked day
OPEN_END = pd.Timestamp("2022-12-31")      # last open day
SEED = 20261231
P_OPEN, P_RAW, P_LOCK = 0.00135, 0.05, 0.05
N_BOOT, N_PLACEBO, MIN_SHIFT = 20000, 1000, 60
CEILING_RANK = {"FAIL": 0, "CANDIDATE": 1, "REPLICATED": 2, "PROVEN": 3}

# =====================================================================================
# 1. Loader
# =====================================================================================
PRICE_COLS = ["open", "high", "low", "close", "adj_open", "adj_high", "adj_low", "adj_close",
              "next_close", "close_ratio_adj", "close_diff_adj", "dtb3_bond_equiv_pct", "interest_1h"]
_CACHE = {}
_SCRAMBLE = None                            # set only by lookahead_check()


def data_dir():
    return os.environ.get("EDGE_DATA") or OPEN_DIR


def is_open_dir(d=None):
    return os.path.realpath(d or data_dir()) == os.path.realpath(OPEN_DIR)


def _time_col(df):
    return "time_local" if "time_local" in df else "time_utc" if "time_utc" in df else "date"


def _read(directory, key, columns):
    path = os.path.join(directory, key + ".parquet")
    if not os.path.exists(path):
        raise FileNotFoundError(f"edgelib: no data file {path}")
    return pd.read_parquet(path, columns=columns)


def _load_all(key, columns):
    d = data_dir()
    ck = (d, key, tuple(columns) if columns else None)
    if ck in _CACHE:
        return _CACHE[ck]
    df = _read(d, key, columns)
    t = _time_col(df)
    if is_open_dir(d):
        if len(df) and df[t].max() >= LOCK:
            raise RuntimeError(f"edgelib: {key} in the open folder holds rows after {OPEN_END.date()}")
    else:
        # The locked files may hold the full history or only the locked rows. Rows before the
        # first row of the locked file come from the open folder (warm-up, same position path).
        p = os.path.join(OPEN_DIR, key + ".parquet")
        if os.path.exists(p) and (len(df) == 0 or df[t].min() >= LOCK):
            old = _read(OPEN_DIR, key, columns)
            df = pd.concat([old, df], ignore_index=True)
        if key == "NAS100" and os.path.exists(os.path.join(d, "NQFUT.parquet")):
            df = fill_nq_holes(df, _read(d, "NQFUT", [c for c in df.columns if c not in ("suspect", "src")]))
    if not df[t].is_monotonic_increasing or df[t].duplicated().any():
        raise RuntimeError(f"edgelib: {key} is not strictly increasing in {t}")
    if t == "time_local":                       # 1-minute files are large: keep one at a time
        for k in [k for k, v in _CACHE.items() if isinstance(v, pd.DataFrame) and "time_local" in v]:
            del _CACHE[k]
    _CACHE[ck] = df
    return df


def fill_nq_holes(new, fut, first="2023-02-20", last="2023-07-28", min_shared=30):
    """Data rule 1. Minutes missing in `new` are taken from the back-adjusted future, shifted per
    New York day by the median (new - future) close of the minutes both have that day."""
    a, b = pd.Timestamp(first), pd.Timestamp(last) + pd.Timedelta(days=1)
    f = fut[(fut.time_local >= a) & (fut.time_local < b)]
    n = new[(new.time_local >= a) & (new.time_local < b)]
    if len(f) == 0:
        return new
    if "close" not in new.columns:
        raise ValueError("edgelib: load NAS100 with the close column, the hole filling needs it")
    m = n[["time_local", "close"]].merge(f[["time_local", "close"]], on="time_local", suffixes=("", "_f"))
    g = (m["close"] - m["close_f"]).groupby(m.time_local.dt.normalize())
    shift = g.median()[g.size() >= min_shared]
    add = f[~f.time_local.isin(n.time_local)].copy()
    s = add.time_local.dt.normalize().map(shift)
    add = add[s.notna()]
    s = s.dropna()
    for c in ("open", "high", "low", "close"):
        if c in add:
            add[c] = add[c] + s
    if "src" in new:
        add["src"] = "fut"
    if "suspect" in new:
        add["suspect"] = 0
    return pd.concat([new, add[[c for c in new.columns if c in add]]]).sort_values("time_local", ignore_index=True)


def load(key, columns=None, end=None):
    """One data file as a DataFrame. columns: the time column is always added.
    end: cut date; only rows on or before that date (in the file's own clock) are returned."""
    if columns is not None:
        columns = list(columns)
        names = _schema(key)
        t = "time_local" if "time_local" in names else "time_utc" if "time_utc" in names else "date"
        if t not in columns:
            columns = [t] + columns
    df = _load_all(key, columns)
    t = _time_col(df)
    if end is not None:
        df = df[df[t] < pd.Timestamp(end).normalize() + pd.Timedelta(days=1)]
    if _SCRAMBLE is not None:
        df = _scrambled(df, t, _SCRAMBLE, 24 if key.endswith("_1d") else 16)
    return df.reset_index(drop=True)


def _schema(key):
    import pyarrow.parquet as pq
    p = os.path.join(data_dir(), key + ".parquet")
    if not os.path.exists(p):
        raise FileNotFoundError(f"edgelib: no data file {p}")
    return pq.ParquetFile(p).schema_arrow.names


def _scrambled(df, t, moment, day_hours):
    """Look-ahead check: every price not yet known at `moment` is multiplied by 0.6 or 1.6 at random.
    A minute bar is known at its end; a daily row from 16:00 of its date (crypto: next midnight), its
    opening price already from 09:30 (exchange-traded days only)."""
    if t == "date":
        known = df[t] + pd.Timedelta(hours=day_hours)
    elif "interest_1h" in df:
        known = df[t] + pd.Timedelta(hours=1)
    else:
        known = df[t] + pd.Timedelta(minutes=1)
    bad = (known > moment).to_numpy()
    if not bad.any():
        return df
    # a daily opening price is known once the session has opened (test 9 buys there)
    opened = (df[t] + pd.Timedelta(hours=9.5) <= moment).to_numpy() if t == "date" and day_hours == 16 else ~bad
    df = df.copy()
    f = np.where(np.random.default_rng(7).random(bad.sum()) < 0.5, 0.6, 1.6)
    for c in PRICE_COLS:
        if c in df:
            v = df[c].to_numpy(float).copy()
            b = bad & ~opened if c in ("open", "adj_open") else bad
            v[b] *= f[b[bad]]
            df[c] = v
    return df


# =====================================================================================
# 2. Calendar
# =====================================================================================
def _easter(y):
    from dateutil.easter import easter
    return pd.Timestamp(easter(y))


def _nth(y, m, wd, n):
    d = pd.Timestamp(y, m, 1)
    return d + pd.Timedelta(days=(wd - d.dayofweek) % 7 + 7 * (n - 1))


def _nyse_holidays(y):
    """NYSE full-day holidays by rule, used for 1981 to 1999 only (CAL starts in 2000)."""
    h = [_nth(y, 2, 0, 3), _easter(y) - pd.Timedelta(days=2),
         pd.Timestamp(y, 5, 31) - pd.Timedelta(days=pd.Timestamp(y, 5, 31).dayofweek),
         _nth(y, 9, 0, 1), _nth(y, 11, 3, 4)]
    if y >= 1998:
        h.append(_nth(y, 1, 0, 3))
    for m, d in ((7, 4), (12, 25)):
        x = pd.Timestamp(y, m, d)
        h.append(x + pd.Timedelta(days={5: -1, 6: 1}.get(x.dayofweek, 0)))
    x = pd.Timestamp(y, 1, 1)
    h.append(x + pd.Timedelta(days=1) if x.dayofweek == 6 else x)
    return h


_ADHOC_CLOSED = ["1985-09-27", "1994-04-27"]
# not a full 09:30-16:00 day, 1993 to 1999 (general knowledge, no source file; see AMBIGUITIES.md)
_NOT_FULL_90S = ["1993-11-26", "1994-02-11", "1994-11-25", "1995-07-03", "1995-11-24", "1996-01-08",
                 "1996-07-05", "1996-11-29", "1996-12-24", "1997-07-03", "1997-10-27", "1997-11-28",
                 "1997-12-24", "1997-12-26", "1998-11-27", "1998-12-24", "1999-11-26"]


def calendar():
    """NYSE trading days 1981 to the end of CAL. Index date; columns full (regular 09:30-16:00 day),
    early (scheduled 13:00 close). CAL knows holidays in advance, so no cut date is needed."""
    if "cal" not in _CACHE:
        p = os.path.join(data_dir(), "us_market_calendar.csv")
        if not os.path.exists(p):
            p = os.path.join(OPEN_DIR, "us_market_calendar.csv")     # dates only, not locked
        c = pd.read_csv(p, parse_dates=["date"])
        c = c[c.nyse_status != "closed"].set_index("date")
        new = pd.DataFrame({"full": (c.nyse_status == "open") & (c.nyse_open_et == "09:30") & (c.nyse_close_et == "16:00"),
                            "early": c.nyse_status == "early_close"})
        d = pd.bdate_range("1981-01-01", "1999-12-31", unit="us")
        off = [h for y in range(1981, 2000) for h in _nyse_holidays(y)] + [pd.Timestamp(x) for x in _ADHOC_CLOSED]
        d = d[~d.isin(off)]
        nf = d.isin(pd.to_datetime(_NOT_FULL_90S))
        odd = d.isin(pd.to_datetime(["1994-02-11", "1996-01-08", "1997-10-27"]))
        old = pd.DataFrame({"full": ~nf, "early": nf & ~odd}, index=d)
        _CACHE["cal"] = pd.concat([old, new])
        _CACHE["cal"].index.name = "date"
    return _CACHE["cal"]


def month_position(dates, trading_days=None):
    """For each date: from_end (1 = last trading day of its month, 4 = 4th-last ...) and from_start
    (1 = first). trading_days: default NYSE days, which are known in advance."""
    td = calendar().index if trading_days is None else pd.DatetimeIndex(trading_days)
    s = pd.Series(1, index=td)
    g = s.groupby(td.to_period("M"))
    out = pd.DataFrame({"from_start": g.cumsum(), "from_end": g.transform("sum") - g.cumsum() + 1})
    return out.reindex(pd.DatetimeIndex(dates))


def is_trading_day(date):
    return pd.Timestamp(date).normalize() in calendar().index


def next_trading_day(date, n=1):
    td = calendar().index
    return td[td.searchsorted(pd.Timestamp(date).normalize(), side="right") + n - 1]


def calendar_days(dates):
    """Calendar days from the previous row to this row (first row 0): nights held for a return ending today."""
    d = pd.DatetimeIndex(dates)
    return np.r_[0.0, np.diff(d.values).astype("timedelta64[D]").astype(float)]


def shift_month(index):
    """Integer id of the calendar month of each date (used for month blocks)."""
    d = pd.DatetimeIndex(index)
    return (d.year * 12 + d.month - 1).to_numpy().astype(np.int64)


# =====================================================================================
# 3. Bill rate (data rules 4 and 5)
# =====================================================================================
def bill_rate(dates, end=None):
    """Annual bill rate as a decimal that was already published on each date: the value dated d is
    published on the next business day. Blank values carry the last one, at most 5 business days."""
    b = load("BILL", end=end).dropna()
    obs = b["date"].to_numpy().astype("datetime64[D]")
    pub = np.busday_offset(obs, 1, roll="forward")
    q = pd.DatetimeIndex(dates).normalize().to_numpy().astype("datetime64[D]")
    i = np.searchsorted(pub, q, side="right") - 1
    if (i < 0).any():
        raise ValueError("edgelib: bill rate asked before the first published value")
    age = np.busday_count(pub[i], np.maximum(q, pub[i]))
    if (age > 5).any():
        raise ValueError(f"edgelib: bill rate older than 5 business days at {q[age > 5][0]}")
    return b["dtb3_bond_equiv_pct"].to_numpy()[i] / 100.0


def bill_return(dates, end=None):
    """Bill return earned from the previous row to this row: rate known at the previous row times
    calendar days / 365. First row 0."""
    d = pd.DatetimeIndex(dates)
    r = bill_rate(d, end)
    return np.r_[0.0, r[:-1]] * calendar_days(d) / 365.0


def etf_returns(key, end=None):
    """Daily returns of an ETF from adj_* columns (data rules 4 and 6), index date:
    cc close to close, co close to next open, oc open to close, oo open to open (ending at today's
    open), bill, cc_x = cc - bill (futures-like return), co_x = co - bill. First row NaN for all
    returns that cross a night."""
    df = load(key, ["date", "adj_open", "adj_close"], end=end).set_index("date")
    o, c = df.adj_open, df.adj_close
    out = pd.DataFrame({"cc": c / c.shift() - 1, "co": o / c.shift() - 1, "oc": c / o - 1,
                        "oo": o / o.shift() - 1, "bill": bill_return(df.index, end)})
    out["cc_x"], out["co_x"] = out.cc - out.bill, out.co - out.bill
    return out


# =====================================================================================
# 4. Sessions of the 1-minute index files (data rule 2)
# =====================================================================================
_US = ("America", 570, 960, None)
SESSIONS = {"NAS100": _US, "SPX500": _US, "DAX": ("INTL", 540, 1050, None), "CAC40": ("INTL", 540, 1050, None),
            "FTSE100": ("INTL", 480, 990, None), "NIKKEI225": ("INTL", 540, 900, (690, 750)),
            "HSI": ("INTL", 570, 960, (720, 780)), "ASX200": ("INTL", 600, 960, None)}
NIKKEI_LONG_FROM = pd.Timestamp("2024-11-05")      # close 15:30 from this day


@njit(cache=True)
def _fill_matrix(day, minute, vals, nd, nm):
    out = np.full((nd, nm, vals.shape[1]), np.nan)
    for i in range(len(day)):
        if day[i] >= 0 and 0 <= minute[i] < nm:
            for k in range(vals.shape[1]):
                out[day[i], minute[i], k] = vals[i, k]
    return out


@njit(cache=True)
def _session_ok(have, close_min, lunch_a, lunch_b, first_max, last_min, gap_max):
    """have[day, minute] bool. Gap = minutes without a bar. The lunch break is not counted."""
    nd = have.shape[0]
    ok = np.zeros(nd, np.bool_)
    for d in range(nd):
        first, last, run, worst = -1, -1, 0, 0
        for m in range(close_min[d]):
            if lunch_a <= m < lunch_b:
                run = 0
                continue
            if have[d, m]:
                if first < 0:
                    first = m
                else:
                    worst = max(worst, run)
                last, run = m, 0
            elif first >= 0:
                run += 1
                if m + 1 == lunch_a:            # a gap that touches lunch still counts
                    worst = max(worst, run)
        ok[d] = first >= 0 and first <= first_max and last >= close_min[d] + last_min and worst <= gap_max
    return ok


def session_matrix(key, end=None):
    """Cash session of a 1-minute file as arrays [day, minute]; minute 0 = first minute of the session.
    Returns a namespace: dates, valid, O, H, L, C (NaN = no bar or lunch), open_min, close_min (minute of
    the day, per day), lunch (minutes of the day or None), suspect (session holds a suspect bar).
    US days: only days open in CAL. INTL days: every date with a bar in the session."""
    ck = ("sm", data_dir(), key, None if end is None else pd.Timestamp(end).normalize(), _SCRAMBLE)
    if ck in _CACHE:
        return _CACHE[ck]
    kind, op, cl, lunch = SESSIONS[key]
    df = load(key, ["time_local", "open", "high", "low", "close", "suspect"], end=end)
    mins = (df.time_local.values.astype("datetime64[m]").astype(np.int64))
    dnum, mod = mins // 1440, (mins % 1440).astype(np.int64)
    top = 930 if key == "NIKKEI225" else cl
    keep = (mod >= op) & (mod < top)
    if lunch:
        keep &= ~((mod >= lunch[0]) & (mod < lunch[1]))
    dnum, mod = dnum[keep], mod[keep]
    vals = df.loc[keep, ["open", "high", "low", "close"]].to_numpy(float)
    sus = df["suspect"].to_numpy()[keep]
    days, idx = np.unique(dnum, return_inverse=True)
    dates = pd.DatetimeIndex(days.astype("datetime64[D]")).as_unit("us")
    M = _fill_matrix(idx.astype(np.int64), mod - op, vals, len(days), top - op)
    close_min = np.full(len(days), cl - op, np.int64)
    if key == "NIKKEI225":
        close_min[dates >= NIKKEI_LONG_FROM] = 930 - op
        M[(np.arange(top - op)[None, :] >= close_min[:, None])] = np.nan
    have = ~np.isnan(M[:, :, 3])
    if kind == "INTL":
        la, lb = (lunch[0] - op, lunch[1] - op) if lunch else (-1, -1)
        valid = _session_ok(have, close_min, la, lb, 5, -6, 10)
    else:
        valid = _session_ok(have, close_min, -1, -1, 1, -2, 5)
    suspect = np.bincount(idx, weights=sus, minlength=len(days)) > 0
    if kind != "INTL":
        cal = calendar()
        is_open = dates.isin(cal.index)
        full = dates.isin(cal.index[cal.full])
        valid = valid & full
        M, dates, valid, close_min, suspect = M[is_open], dates[is_open], valid[is_open], close_min[is_open], suspect[is_open]
    out = SimpleNamespace(key=key, dates=dates, valid=valid, O=M[:, :, 0], H=M[:, :, 1], L=M[:, :, 2], C=M[:, :, 3],
                          open_min=op, close_min=close_min + op, lunch=lunch, suspect=suspect)
    for k in [k for k in _CACHE if k[0] == "sm" and k[2] == key]:
        del _CACHE[k]                          # keep one matrix per market
    _CACHE[ck] = out
    return out


def _t(t):
    return t if isinstance(t, (int, np.integer)) else int(t[:2]) * 60 + int(t[3:])


def price_at(S, T, max_age=5):
    """Price at T ('HH:MM' or minute of the day) for each day: close of the last bar that ended at or
    before T, at most max_age minutes old, else NaN. price_at(S, '16:00') is the 15:59 close."""
    j = _t(T) - S.open_min                      # the bar with index j - 1 ends at T
    out = np.full(len(S.dates), np.nan)
    for k in range(j - 1, max(j - 2 - max_age, -1), -1):
        if k < S.C.shape[1]:
            out = np.where(np.isnan(out), S.C[:, k], out)
    return out


def next_open(S, T, max_wait=10):
    """Fill rule F2: (open price, minute of the day) of the first bar that starts at or after T."""
    j = _t(T) - S.open_min
    px, mm = np.full(len(S.dates), np.nan), np.full(len(S.dates), -1)
    for k in range(j, min(j + max_wait + 1, S.O.shape[1])):
        hit = np.isnan(px) & ~np.isnan(S.O[:, k])
        px[hit], mm[hit] = S.O[hit, k], k + S.open_min
    return px, mm


def mean_price_at(S, T):
    """Plain average of (H+L+C)/3 of the session's 1-minute bars that ended at or before T (test 1 'VWAP').
    Rounded to 1e-7 of a point: prices have 3 decimals or fewer, so a price that equals the average exactly must
    compare as equal ("P < VWAP" is strict), not as above or below by the last bit of the sum."""
    j = _t(T) - S.open_min
    return np.round(np.nanmean(((S.H + S.L + S.C) / 3.0)[:, :j], axis=1), 7)


# =====================================================================================
# 5. Costs (section 3). All in fractions of the position unless the name ends in _bp.
# =====================================================================================
COST_BP = {  # market: (commission and fees, spread and slippage), basis points per ROUND TRIP
    "NQ": (0.3, 0.7), "ES": (0.4, 0.8), "DAX": (0.5, 1.5), "CAC40": (0.5, 1.5), "FTSE100": (0.5, 1.5),
    "NIKKEI225": (0.5, 2.0), "HSI": (0.5, 2.0), "ASX200": (0.5, 2.5), "ZN": (0.4, 1.6),
    "ZB": (0, 3.0), "GC": (0, 2.0), "6E": (0, 2.0), "6J": (0, 2.0), "6B": (0, 2.0),
    "CL": (0, 4.0), "SI": (0, 4.0), "HG": (0, 4.0), "NG": (0, 8.0), "ZC": (0, 8.0), "ZS": (0, 8.0), "ZW": (0, 8.0),
    "ETF_TREND": (0, 3.0)}
SIDE_BP = {"PERP": (7.0, 12.0), "SPOT": (11.0, 15.0), "DONCH": (10.0, 20.0)}  # per side: (base, stress)
THIN_BP, FIN_LONG, ROLLS, CFD_YIELD, ETF_BORROW = 0.5, 0.0030, 4, 0.008, 0.0030
MARKET_COST = {"NAS100": "NQ", "SPX500": "ES", "SPY": "ES", "QQQ": "NQ", "IEF": "ZN", "TLT": "ZN"}


def rt_cost(market, stress=False):
    """Cost of one round trip as a fraction of the position. market: a key of COST_BP, SIDE_BP or MARKET_COST."""
    market = MARKET_COST.get(market, market)
    if market in SIDE_BP:
        return 2 * SIDE_BP[market][int(stress)] / 1e4
    return sum(COST_BP[market]) / 1e4 * (2 if stress else 1)


def trade_cost(position, market, stress=False):
    """Cost per day of a daily position path. position[t] is held during the return that ENDS on day t.
    Half a round trip per unit traded. The opening part of a change is charged to the first day held, the
    closing part to the last day held, so a day without a position costs nothing. A position still open
    on the last row is not closed."""
    p = np.asarray(position, float)
    prev = np.r_[0.0, p[:-1]]
    flip = prev * p < 0
    opened = np.where(flip, np.abs(p), np.maximum(np.abs(p) - np.abs(prev), 0))
    closed = np.where(flip, np.abs(prev), np.maximum(np.abs(prev) - np.abs(p), 0))
    return rt_cost(market, stress) / 2 * (opened + np.r_[closed[1:], 0.0])


def thin_fill_cost(n_fills=1):
    """Each fill at the 09:30 open or the 18:00 reopen: +0.5 bp (the same in the stress run)."""
    return THIN_BP / 1e4 * np.asarray(n_fills, float)


def index_carry(position, cal_days, market, stress=False):
    """Equity index position held overnight: longs 0.30% a year financing, both sides 4 round trips a
    year for rolls, spread over the calendar days held."""
    p, d = np.asarray(position, float), np.asarray(cal_days, float) / 365.0
    return (FIN_LONG * np.maximum(p, 0) + ROLLS * rt_cost(market, stress) * np.abs(p)) * d


def cfd_long_charge(position, cal_days, bill):
    """Test 15: index CFD longs held overnight pay the bill rate minus a 0.8% dividend yield, never below 0."""
    return np.maximum(position, 0) * np.maximum(np.asarray(bill) - CFD_YIELD, 0) * np.asarray(cal_days, float) / 365.0


def etf_short_borrow(position, cal_days):
    return ETF_BORROW * np.maximum(-np.asarray(position, float), 0) * np.asarray(cal_days, float) / 365.0


TICK = {"NQ": 0.25, "ES": 0.25, "ZN": 1 / 64}
PX_TODAY = {"NQ": 28000.0, "ES": 7000.0, "ZN": 112.0}


def old_tick_rt_bp(market, price):
    """Report only, never for the verdict: round trip in bp with one tick of spread and slippage per side
    and today's commission in points, at the futures price level of that time (SPY x 10 for ES)."""
    com = COST_BP[market][0] / 1e4 * PX_TODAY[market]
    return (com + 2 * TICK[market]) / np.asarray(price, float) * 1e4


# =====================================================================================
# 6. Indicators
# =====================================================================================
@njit(cache=True)
def wilder_rsi(close, n=2):
    """Wilder RSI. First value at index n (plain mean of the first n changes), then Wilder smoothing.
    No losses: 100. No change at all: 50."""
    out = np.full(len(close), np.nan)
    if len(close) <= n:
        return out
    up = dn = 0.0
    for i in range(1, len(close)):
        ch = close[i] - close[i - 1]
        u, d = max(ch, 0.0), max(-ch, 0.0)
        if i <= n:
            up += u / n
            dn += d / n
        else:
            up = (up * (n - 1) + u) / n
            dn = (dn * (n - 1) + d) / n
        if i >= n:
            out[i] = 50.0 if up + dn == 0 else 100.0 * up / (up + dn)
    return out


def sma(x, n):
    """Simple average of the last n values, today included; NaN before n values."""
    return pd.Series(np.asarray(x, float)).rolling(n).mean().to_numpy()


# =====================================================================================
# 7. Result
# =====================================================================================
@dataclass
class Result:
    daily: pd.DataFrame
    trades: pd.DataFrame = None
    weights: pd.DataFrame = None
    events: pd.DataFrame = None              # type E: date, direction, gross, cost_base, cost_stress
    controls: pd.DataFrame = None            # type E: date, ret
    variants: dict = field(default_factory=dict)   # 'next_open', 'c1555', 'c1559': daily frames
    extras: dict = field(default_factory=dict)


def make_daily(index, gross, x, e, cost_base, cost_stress, **more):
    """x and e: dicts name -> array. Column order: gross, x_*, e_*, cost_base, cost_stress, extra columns."""
    d = {"gross": gross}
    d.update({f"x_{k}": v for k, v in x.items()})
    d.update({f"e_{k}": v for k, v in e.items()})
    d.update(cost_base=cost_base, cost_stress=cost_stress, **more)
    return pd.DataFrame(d, index=pd.DatetimeIndex(index, name="date"))


def net(daily, stress=False):
    return (daily["gross"] - daily["cost_stress" if stress else "cost_base"]).to_numpy(float)


def check_result(res, meta):
    d = res.daily
    if not isinstance(d.index, pd.DatetimeIndex) or not d.index.is_monotonic_increasing or d.index.has_duplicates:
        raise ValueError("daily: the index must be increasing, unique dates")
    if (d.index != d.index.normalize()).any():
        raise ValueError("daily: the index must hold dates without a time")
    need = ["gross", "cost_base", "cost_stress"]
    if meta["type"] == "A":
        need += [f"{p}_{r}" for r in meta["regressors"] for p in ("x", "e")]
    for name, f in {"daily": d, **res.variants}.items():
        miss = [c for c in need if c not in f]
        if miss:
            raise ValueError(f"{name}: columns missing {miss}")
        if not np.isfinite(f[need].to_numpy(float)).all():
            raise ValueError(f"{name}: NaN or infinite values")
    if (d.cost_base < -1e-12).any() or (d.cost_stress < d.cost_base - 1e-12).any():
        raise ValueError("daily: costs must be >= 0 and stress >= base")
    if meta["type"] == "E" and (res.events is None or res.controls is None):
        raise ValueError("type E needs events and controls")
    if res.trades is None and res.weights is None:
        raise ValueError("trades or weights missing")


# =====================================================================================
# 8. Alpha and p values
# =====================================================================================
@njit(cache=True, fastmath=True)
def _fit(y, x1, x2, two, u):
    """OLS y = a + b1 x1 (+ b2 x2). Fills u with the influence of each day on alpha. Returns a, b1, b2."""
    n = len(y)
    my = m1 = m2 = 0.0
    for i in range(n):
        my += y[i]
        m1 += x1[i]
    my /= n
    m1 /= n
    s11 = s1y = 0.0
    if not two:
        for i in range(n):
            d1 = x1[i] - m1
            s11 += d1 * d1
            s1y += d1 * (y[i] - my)
        b1 = s1y / s11 if s11 > 0 else 0.0
        a = my - b1 * m1
        g1 = m1 / s11 if s11 > 0 else 0.0
        for i in range(n):
            u[i] = (y[i] - a - b1 * x1[i]) * (1.0 / n - (x1[i] - m1) * g1)
        return a, b1, 0.0
    for i in range(n):
        m2 += x2[i]
    m2 /= n
    s22 = s12 = s2y = 0.0
    for i in range(n):
        d1, d2, dy = x1[i] - m1, x2[i] - m2, y[i] - my
        s11 += d1 * d1
        s22 += d2 * d2
        s12 += d1 * d2
        s1y += d1 * dy
        s2y += d2 * dy
    det = s11 * s22 - s12 * s12
    b1 = b2 = g1 = g2 = 0.0
    if det > 1e-12 * s11 * s22:
        b1 = (s22 * s1y - s12 * s2y) / det
        b2 = (s11 * s2y - s12 * s1y) / det
        g1 = (s22 * m1 - s12 * m2) / det
        g2 = (s11 * m2 - s12 * m1) / det
    elif s11 > 0:                               # x2 constant or collinear with x1: x1 alone
        b1, g1 = s1y / s11, m1 / s11
    elif s22 > 0:                               # x1 constant: x2 alone
        b2, g2 = s2y / s22, m2 / s22
    a = my - b1 * m1 - b2 * m2
    for i in range(n):
        u[i] = (y[i] - a - b1 * x1[i] - b2 * x2[i]) * (1.0 / n - (x1[i] - m1) * g1 - (x2[i] - m2) * g2)
    return a, b1, b2


@njit(cache=True, fastmath=True)
def _hac_var(u, lag):
    n = len(u)
    s = 0.0
    for i in range(n):
        s += u[i] * u[i]
    for l in range(1, min(lag, n - 1) + 1):
        c = 0.0
        for i in range(n - l):
            c += u[i + l] * u[i]
        s += 2.0 * (1.0 - l / (lag + 1.0)) * c
    return s


@njit(cache=True)
def _cluster_var(u, starts):
    """Variance of sum(u) with one cluster per block; starts holds the block limits (last = len(u))."""
    s = 0.0
    for b in range(len(starts) - 1):
        c = 0.0
        for i in range(starts[b], starts[b + 1]):
            c += u[i]
        s += c * c
    return s


@njit(cache=True)
def _boot_stationary(y, x1, x2, two, a0, lag, mean_block, n_boot, seed):
    np.random.seed(seed)
    n = len(y)
    yb, z1, z2, u = np.empty(n), np.empty(n), np.zeros(n), np.empty(n)
    t = np.empty(n_boot)
    lq = np.log(1.0 - 1.0 / mean_block)
    for k in range(n_boot):
        i = 0
        while i < n:
            s = int(np.random.random() * n)
            ln = min(1 + int(np.log(1.0 - np.random.random()) / lq), n - i)
            for j in range(ln):
                q = s + j
                while q >= n:
                    q -= n
                yb[i + j] = y[q]
                z1[i + j] = x1[q]
                if two:
                    z2[i + j] = x2[q]
            i += ln
        a, _, _ = _fit(yb, z1, z2, two, u)
        v = _hac_var(u, lag)
        t[k] = (a - a0) / np.sqrt(v) if v > 0 else np.nan      # a draw without any position has no t value
    return t


@njit(cache=True)
def _boot_months(y, x1, x2, two, a0, starts, n_boot, seed):
    """Whole calendar months drawn with replacement; the standard error uses the same months."""
    np.random.seed(seed)
    M = len(starts) - 1
    longest = 0
    for m in range(M):
        longest = max(longest, starts[m + 1] - starts[m])
    cap = longest * M
    yb, z1, z2, u = np.empty(cap), np.empty(cap), np.zeros(cap), np.empty(cap)
    lim = np.zeros(M + 1, np.int64)
    t = np.empty(n_boot)
    for k in range(n_boot):
        i = 0
        for b in range(M):
            m = int(np.random.random() * M)
            for q in range(starts[m], starts[m + 1]):
                yb[i], z1[i] = y[q], x1[q]
                if two:
                    z2[i] = x2[q]
                i += 1
            lim[b + 1] = i
        a, _, _ = _fit(yb[:i], z1[:i], z2[:i], two, u[:i])
        v = _cluster_var(u[:i], lim)
        t[k] = (a - a0) / np.sqrt(v) if v > 0 else np.nan
    return t


def _p_from_t(tb, t0):
    tb = tb[np.isfinite(tb)]
    return (1 + int((tb >= t0).sum())) / (1 + len(tb))


def _month_starts(index):
    m = shift_month(index)
    return np.r_[0, np.flatnonzero(np.diff(m)) + 1, len(m)].astype(np.int64)


def alpha_A(y, X, index=None, nw_lag=10, block=10, n_boot=N_BOOT, seed=SEED):
    """Type A. y net daily return, X array [n, 1 or 2]. block: mean block length in days or 'month'.
    Returns a dict: alpha (per day), beta, se, t, p_nw, p_boot, p (the larger), ci95 of the daily alpha by
    both methods, sigma_resid (daily). n_boot = 0: no p values."""
    y = np.ascontiguousarray(y, dtype=float)
    X = np.asarray(X, float).reshape(len(y), -1)
    if X.shape[1] not in (1, 2):
        raise ValueError("one or two regressors")
    two = X.shape[1] == 2
    x1 = np.ascontiguousarray(X[:, 0])
    x2 = np.ascontiguousarray(X[:, 1]) if two else np.zeros(len(y))
    u = np.empty(len(y))
    a, b1, b2 = _fit(y, x1, x2, two, u)
    out = {"n": len(y), "alpha": a, "beta": [b1, b2][:X.shape[1]]}
    if n_boot == 0:
        return out
    res = y - a - b1 * x1 - b2 * x2
    se = np.sqrt(_hac_var(u, nw_lag))
    if not se > 0:                             # no position at all in this period
        return {**out, "se": np.nan, "t": np.nan, "p_nw": 1.0, "p_boot": 1.0, "p": 1.0,
                "ci95_nw": (np.nan,) * 2, "ci95_boot": (np.nan,) * 2, "sigma_resid": float(np.std(res))}
    p_nw = float(stats.norm.sf(a / se))
    if block == "month":
        st = _month_starts(index)
        seb = np.sqrt(_cluster_var(u, st))
        tb = _boot_months(y, x1, x2, two, a, st, n_boot, seed)
    else:
        seb = se
        tb = _boot_stationary(y, x1, x2, two, a, nw_lag, float(block), n_boot, seed)
    p_b = _p_from_t(tb, a / seb)
    lo, hi = np.nanquantile(tb, [0.025, 0.975])
    return {**out, "se": se, "t": a / se, "p_nw": p_nw, "p_boot": p_b, "p": max(p_nw, p_b),
            "ci95_nw": (a - 1.959964 * se, a + 1.959964 * se), "ci95_boot": (a - hi * seb, a - lo * seb),
            "sigma_resid": float(np.std(res, ddof=X.shape[1] + 1))}


@njit(cache=True)
def _welch(ne, sy, syy, sd, sdd, syd, nc, sc, scc):
    """alpha = mean(net) - mean(direction) * mean(control); variance by Welch (events net of the control)."""
    mc, my, md = sc / nc, sy / ne, sd / ne
    a = my - md * mc
    vz = (syy - ne * my * my) - 2 * mc * (syd - ne * my * md) + mc * mc * (sdd - ne * md * md)
    v1 = vz / (ne - 1) / ne
    v2 = md * md * (scc - nc * mc * mc) / (nc - 1) / nc
    v = v1 + v2
    df = v * v / (v1 * v1 / (ne - 1) + v2 * v2 / (nc - 1)) if v > 0 else 1.0
    return a, v, df


@njit(cache=True)
def _boot_events(S, a0, n_boot, seed):
    """S[month, 9] = sums per calendar month in the order of _welch. Months drawn with replacement."""
    np.random.seed(seed)
    M = S.shape[0]
    t = np.full(n_boot, np.nan)
    for k in range(n_boot):
        s = np.zeros(9)
        for b in range(M):
            s += S[int(np.random.random() * M)]
        if s[0] >= 2 and s[6] >= 2:
            a, v, _ = _welch(s[0], s[1], s[2], s[3], s[4], s[5], s[6], s[7], s[8])
            if v > 0:
                t[k] = (a - a0) / np.sqrt(v)
    return t


def alpha_E(events, controls, n_boot=N_BOOT, seed=SEED, stress=False):
    """Type E: mean net event return minus direction times the mean control return. Welch t test and the
    studentised bootstrap over calendar months (events and controls of a month stay together)."""
    y = (events["gross"] - events["cost_stress" if stress else "cost_base"]).to_numpy(float)
    d, c = events["direction"].to_numpy(float), controls["ret"].to_numpy(float)
    out = {"n": len(y), "n_controls": len(c), "alpha": np.nan, "beta": []}
    bad = {**out, "se": np.nan, "t": np.nan, "p_nw": 1.0, "p_boot": 1.0, "p": 1.0, "ci95_nw": (np.nan,) * 2,
           "ci95_boot": (np.nan,) * 2, "sigma_resid": np.nan}
    if len(y) == 0 or len(c) == 0:
        return bad
    out["alpha"] = bad["alpha"] = y.mean() - d.mean() * c.mean()
    if n_boot == 0:
        return out
    if len(y) < 2 or len(c) < 2:
        return bad
    a, v, df = _welch(len(y), y.sum(), (y * y).sum(), d.sum(), (d * d).sum(), (y * d).sum(), len(c), c.sum(), (c * c).sum())
    se = np.sqrt(v)
    me, mc = shift_month(events["date"]), shift_month(controls["date"])
    u = np.unique(np.r_[me, mc])
    ie, ic = np.searchsorted(u, me), np.searchsorted(u, mc)
    S = np.column_stack([np.bincount(ie, w, len(u)) for w in (np.ones(len(y)), y, y * y, d, d * d, y * d)]
                        + [np.bincount(ic, w, len(u)) for w in (np.ones(len(c)), c, c * c)]).astype(float)
    tb = _boot_events(S, a, n_boot, seed)
    p_w, p_b, q = float(stats.t.sf(a / se, df)), _p_from_t(tb, a / se), stats.t.ppf(0.975, df)
    lo, hi = np.nanquantile(tb, [0.025, 0.975])
    return {**out, "se": se, "t": a / se, "p_nw": p_w, "p_boot": p_b, "p": max(p_w, p_b),
            "ci95_nw": (a - q * se, a + q * se), "ci95_boot": (a - hi * se, a - lo * se),
            "sigma_resid": float(np.std(y - d * c.mean(), ddof=1))}


def exposure_matched(daily, regressors):
    """Mean net return minus the average exposure times the mean benchmark return (summed over benchmarks)."""
    return float(net(daily).mean() - sum(daily[f"e_{r}"].mean() * daily[f"x_{r}"].mean() for r in regressors))


def holm(p):
    """Holm-adjusted p values of a list or dict."""
    if isinstance(p, dict):
        return dict(zip(p, holm(list(p.values()))))
    p = np.asarray(p, float)
    order, m, out, run = np.argsort(p, kind="stable"), len(p), np.empty(len(p)), 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (m - r) * p[i]))
        out[i] = run
    return out.tolist()


# =====================================================================================
# 9. Placebo helpers (gate 4)
# =====================================================================================
def random_shift(n, rng, min_shift=MIN_SHIFT):
    """A shift of at least min_shift days in both directions round the circle."""
    if n < 2 * min_shift + 1:
        raise ValueError("path too short for the shift placebo")
    return int(rng.integers(min_shift, n - min_shift + 1))


def placebo_shift(base, rng, min_shift=MIN_SHIFT):
    """Timed rules whose gross return is exactly sum(e_j * x_j): positions and costs move together by a
    random number of rows, the market returns stay."""
    d = base.daily
    xs = [c for c in d.columns if c.startswith("x_")]
    X = d[xs].to_numpy(float)
    Z = d[["e" + c[1:] for c in xs]].to_numpy(float)
    if np.abs((X * Z).sum(1) - d["gross"].to_numpy(float)).max() > 1e-10:
        raise ValueError("placebo_shift needs gross = sum(e * x); write a placebo of its own")
    k = random_shift(len(d), rng, min_shift)
    Z = np.roll(Z, k, axis=0)
    out = {"gross": (X * Z).sum(1)}
    out.update({c: X[:, j] for j, c in enumerate(xs)})
    out.update({"e" + c[1:]: Z[:, j] for j, c in enumerate(xs)})
    for c in ("cost_base", "cost_stress"):
        out[c] = np.roll(d[c].to_numpy(float), k)
    return Result(daily=pd.DataFrame(out, index=d.index))


def other_day(n, rng):
    """Day rules: for each of n days the index of a random OTHER day (drawn independently)."""
    j = rng.integers(0, n - 1, n)
    return j + (j >= np.arange(n))


def random_other_dates(dates, n, rng, exclude=None, weekday=None):
    """n different random dates out of `dates` (sorted), without `exclude`; weekday 0 = Monday."""
    d = pd.DatetimeIndex(dates)
    ok = np.ones(len(d), bool)
    if exclude is not None:
        ok &= ~d.isin(pd.DatetimeIndex(exclude))
    if weekday is not None:
        ok &= d.dayofweek == weekday
    pool = np.flatnonzero(ok)
    if len(pool) < n:
        raise ValueError(f"only {len(pool)} other dates for {n} events")
    return d[np.sort(rng.choice(pool, n, replace=False))]


def random_blocks(n_days, n_blocks, length, rng, forbidden=None):
    """Start rows of n_blocks non-overlapping blocks of `length` rows out of n_days rows. forbidden: bool
    array of rows that no block may touch (the real dates). For month-end rules: same holding time."""
    free = np.ones(n_days, bool) if forbidden is None else ~np.asarray(forbidden, bool)
    cs = np.r_[0, np.cumsum(free)]
    starts = rng.permutation(np.flatnonzero(cs[length:] - cs[:-length] == length))
    used, out = np.zeros(n_days, bool), []
    for s in starts:
        if len(out) == n_blocks:
            break
        if not used[s:s + length].any():
            used[s:s + length] = True
            out.append(s)
    if len(out) < n_blocks:
        raise ValueError(f"only {len(out)} of {n_blocks} blocks fit")
    return np.sort(np.array(out))


# =====================================================================================
# 10. Test registry: the numbers of PLAN.md, so that every module uses the same
# =====================================================================================
def _m(tid, name, typ, fam, D, C, L, Ls, regressors, ceiling="REPLICATED", block=10, lag=10, needs=(), ppy=252, market=None):
    return dict(id=tid, name=name, type=typ, family=fam, D=D, C=C, L=L, Lstar_from=Ls, block=block, nw_lag=lag,
                regressors=list(regressors), ceiling=ceiling, needs=list(needs), ppy=ppy, market=market)


_i = (("2010-11-15", "2016-12-31"), ("2017-01-01", "2022-12-31"), ("2023-01-01", "2026-11-13"))
_r = (("2002-07-30", "2009-12-31"), ("2010-01-01", "2022-12-31"), ("2023-01-01", "2026-12-30"))
_f1, _f3 = ["next_open"], ["next_open", "c1555"]
_l = ("2023-01-01", "2026-12-30")
TESTS = {m["id"]: m for m in [
    _m("t01", "NA-NQ-VWAP", "A", "N", *_i, "2025-02-04", ["mkt"], "CANDIDATE", market="NQ"),
    _m("t02", "NA-NQ-BASE", "A", "N", *_i, "2025-02-04", ["mkt"], "CANDIDATE", market="NQ"),
    _m("t03", "NA-INTL", "A", "N", *_i, "2025-02-04", ["mkt"], market="INTL"),
    _m("t04", "LETF-NQ", "E", "F", *_i, "2023-01-01", [], market="NQ"),
    _m("t07", "REB-FULL", "A", "R", *_r, "2025-02-04", ["stock", "note"], needs=_f1, market="ES+ZN"),
    _m("t08", "REB-ES", "A", "R", *_r, "2025-02-04", ["mkt"], block="month", needs=_f1, market="ES"),
    _m("t09", "REB-DAY", "A", "R", *_r, "2025-02-04", ["mkt"], block="month", market="ES"),
    _m("t10", "BOND-EOM", "A", "R", ("1990-01-01", "2018-12-31"), [("1982-09-01", "1989-12-31"), ("2019-01-01", "2022-12-31")],
       _l, "2023-01-01", ["mkt"], block="month", market="ZN"),
    _m("t11", "RSI2-ES", "A", "W", ("1993-01-01", "2007-12-31"), ("2008-01-01", "2022-12-31"), _l, "2023-01-01", ["mkt"], needs=_f3, market="ES"),
    _m("t12", "RSI2-NQ", "A", "W", ("1993-01-01", "2007-12-31"), ("2008-01-01", "2022-12-31"), _l, "2023-01-01", ["mkt"], needs=_f3, market="NQ"),
    _m("t13", "IBS-NQ", "A", "W", ("1993-01-01", "2013-05-10"), ("2013-05-13", "2022-12-31"), _l, "2023-01-01", ["mkt"], needs=_f3, market="NQ"),
    _m("t14", "IBS-ES", "A", "W", ("1993-01-01", "2013-05-10"), ("2013-05-13", "2022-12-31"), _l, "2023-01-01", ["mkt"], needs=_f3, market="ES"),
    _m("t15", "IBS-NQ-1800", "A", "W", *_i, "2023-01-01", ["mkt"], market="NQ"),
    _m("t17", "TT-ES", "A", "W", ("1994-01-01", "2009-12-31"), ("2010-01-01", "2022-12-31"), _l, "2023-01-01", ["mkt"], needs=_f3, market="ES"),
    _m("t18", "TREND-EWMA", "A", "S", ("1990-01-01", "2009-12-31"), ("2010-01-01", "2022-12-31"), _l, "2023-01-01", ["spx", "book"], block=21, lag=21, market="TREND"),
    _m("t19", "TSMOM-12", "A", "S", ("1990-01-01", "2009-12-31"), ("2010-01-01", "2022-12-31"), _l, "2023-01-01", ["spx", "book"], block=21, lag=21, market="TREND"),
    _m("t20", "CRY-DONCH", "A", "K", ("2015-01-01", "2018-12-31"), ("2019-01-01", "2022-12-31"), _l, "2025-04-05", ["hold", "sized"], "PROVEN",
       block=21, lag=21, ppy=365, market="DONCH"),
]}
DROPPED = ["t05", "t06", "t16", "t21", "t22", "t23"]        # enter as p = 1
N_PRIMARY = 23


def meta(tid):
    """A fresh copy of the registry entry of a test; use it as META in the rule module."""
    m = TESTS[tid]
    return {k: (list(v) if isinstance(v, list) else v) for k, v in m.items()}


# =====================================================================================
# 11. Report numbers (section 5)
# =====================================================================================
def _segments(p):
    return list(p) if isinstance(p, list) else [p]


def period_mask(dates, period):
    d = pd.DatetimeIndex(dates).normalize()
    m = np.zeros(len(d), bool)
    for a, b in _segments(period):
        m |= (d >= pd.Timestamp(a)) & (d <= pd.Timestamp(b))
    return m


def _held(d):
    if "held" in d:
        return d["held"].to_numpy(bool)
    e = [c for c in d.columns if c.startswith("e_")]
    return (np.abs(d[e].to_numpy(float)) > 0).any(axis=1) if e else (d["gross"].to_numpy() != 0)


def numbers(res, meta, period, al=None):
    """Every report number of section 5 for one period (a (from, to) pair, or a list of them)."""
    d = res.daily[period_mask(res.daily.index, period)]
    if len(d) == 0:
        return {"days": 0}
    y, ys, ppy = net(d), net(d, True), meta["ppy"]
    tr = res.trades
    out = {"days": len(d), "first": str(d.index[0].date()), "last": str(d.index[-1].date()), "days_held": int(_held(d).sum())}
    if tr is not None:
        tr = tr[period_mask(tr["entry_time"], period)]
        n = len(tr)
    else:
        w = res.weights[period_mask(res.weights.index, period)]
        n = int((w.diff().fillna(0).abs().to_numpy() > 1e-12).any(axis=1).sum())
    out["trades"] = n
    out["trades_kind"] = "trades" if tr is not None else "days with a weight change"
    tot, cost = y.sum(), d["cost_base"].sum()
    out["net_per_trade_bp"] = 1e4 * tot / n if n else np.nan
    out["gross_per_trade_bp"] = 1e4 * d["gross"].sum() / n if n else np.nan
    out["net_mean_day"], out["stress_mean_day"] = y.mean(), ys.mean()
    out["annual_return"], out["annual_vol"] = y.mean() * ppy, y.std(ddof=1) * np.sqrt(ppy) if len(y) > 1 else np.nan
    eq = np.r_[0.0, np.cumsum(y)]                       # no compounding (section 3, size)
    out["max_drawdown"] = float((eq - np.maximum.accumulate(eq)).min())
    out["worst_day"], out["worst_day_date"] = y.min(), str(d.index[int(np.argmin(y))].date())
    yr = pd.Series(y, d.index).groupby(d.index.year).sum()
    out["best_year"], out["share_best_year"] = int(yr.idxmax()), yr.max() / tot if tot > 0 else np.nan
    if tr is not None and n and "net" in tr:
        out["share_best5_trades"] = tr["net"].nlargest(5).sum() / tot if tot > 0 else np.nan
    else:                                                # weight rules, or trades without a net column
        out["share_best5_trades"] = np.nan
        out["share_best5_days"] = np.sort(y)[-5:].sum() / tot if tot > 0 else np.nan
    # break-even: how many times the base cost, and all-in bp per trade
    out["breakeven_x_base"] = d["gross"].sum() / cost if cost > 0 else np.nan
    out["breakeven_bp_per_trade"] = out["gross_per_trade_bp"]
    if meta["type"] == "A":
        out["emd_day"] = exposure_matched(d, meta["regressors"])
        out["avg_exposure"] = {r: float(d[f"e_{r}"].mean()) for r in meta["regressors"]}
    if al is not None:
        per_year = ppy if meta["type"] == "A" else n / (len(d) / ppy)      # type E: events a year
        out["alpha_annual"] = al["alpha"] * per_year
        out["ir_alpha"] = al["alpha"] * np.sqrt(per_year) / al["sigma_resid"] if al.get("sigma_resid", 0) > 0 else np.nan
        for m in ("nw", "boot"):
            out[f"ci95_alpha_annual_{m}"] = tuple(v * per_year for v in al[f"ci95_{m}"])
        out.update({k: al[k] for k in ("alpha", "beta", "se", "t", "p_nw", "p_boot", "p")})
        if "n_controls" in al:
            out["n_controls"] = al["n_controls"]
    if "suspect" in d and d["suspect"].any():            # data rule 3: reported once, never used
        q = d[~d["suspect"].astype(bool)]
        out["suspect_days"], out["net_mean_day_without_suspect"] = int(d["suspect"].sum()), net(q).mean()
        if meta["type"] == "A":
            out["alpha_without_suspect"] = alpha_A(net(q), q[[f"x_{r}" for r in meta["regressors"]]], n_boot=0)["alpha"]
    return out


# =====================================================================================
# 12. evaluate(): gates and labels
# =====================================================================================
def _alpha(res, meta, period, n_boot, daily=None):
    if meta["type"] == "E":
        return alpha_E(res.events[period_mask(res.events["date"], period)],
                       res.controls[period_mask(res.controls["date"], period)], n_boot)
    d = res.daily if daily is None else daily
    d = d[period_mask(d.index, period)]
    if len(d) < 10:
        return {"n": len(d), "alpha": np.nan, "beta": [], "p": 1.0, "p_nw": 1.0, "p_boot": 1.0, "se": np.nan, "t": np.nan,
                "ci95_nw": (np.nan,) * 2, "ci95_boot": (np.nan,) * 2, "sigma_resid": np.nan}
    return alpha_A(net(d), d[[f"x_{r}" for r in meta["regressors"]]].to_numpy(float), d.index,
                   meta["nw_lag"], meta["block"], n_boot)


def placebo_alphas(rule, base, meta, period, n=N_PLACEBO, seed=SEED):
    rng = np.random.default_rng(seed)
    out = np.empty(n)
    mask = None
    for i in range(n):
        r = rule.placebo(rng, base)
        if meta["type"] == "E":
            out[i] = _alpha(r, meta, period, 0)["alpha"]
            continue
        d = r.daily
        if mask is None or len(mask) != len(d) or not d.index.equals(idx):
            idx, mask = d.index, period_mask(d.index, period)
        X = d[[f"x_{q}" for q in meta["regressors"]]].to_numpy(float)[mask]
        out[i] = alpha_A(net(d)[mask], X, n_boot=0)["alpha"]
    return out


def evaluate(rule, n_boot=N_BOOT, n_placebo=N_PLACEBO, k=1, base=None, open_base=None, n_boot_info=None):
    """All gates, numbers and the label of one test. rule: module with run, placebo, META.
    Gates 1 to 6 use only data up to 2022-12-31. If the data go further, L and L* are evaluated too and the
    label uses the raw L* p value times k (Bonferroni bound); apply_lock() replaces it by Holm over the
    tests that were opened. n_boot_info: draws for the periods whose p value no gate uses (D, C, L)."""
    M = rule.META
    ni = n_boot if n_boot_info is None else n_boot_info
    base = rule.run() if base is None else base
    has_lock = base.daily.index.max() > OPEN_END
    if open_base is None:
        open_base = rule.run(end=OPEN_END) if has_lock else base
    check_result(open_base, M)
    if has_lock:
        check_result(base, M)
    op = _segments(M["D"]) + _segments(M["C"])
    A = {"open": _alpha(open_base, M, op, n_boot), "D": _alpha(open_base, M, M["D"], ni), "C": _alpha(open_base, M, M["C"], ni)}
    N = {k2: numbers(open_base, M, p, A[k2]) for k2, p in (("open", op), ("D", M["D"]), ("C", M["C"]))}
    pos = lambda v: bool(v is not None and np.isfinite(v) and v > 0)
    g = {}
    for q in "DC":
        g[f"1_net_mean_{q}"] = pos(N[q].get("net_mean_day"))
    for q in "DC":
        g[f"2_alpha_{q}"] = pos(A[q]["alpha"])
        g[f"2_exposure_matched_{q}"] = pos(N[q].get("emd_day")) if M["type"] == "A" else None
    g["3_p_open_below_0.00135"] = bool(A["open"]["p"] < P_OPEN)
    pl = placebo_alphas(rule, open_base, M, op, n_placebo)
    beat = float((pl < A["open"]["alpha"]).mean()) if n_placebo else np.nan
    g["4_placebo_above_95pct"] = bool(beat >= 0.95)
    g["5_stress_net_mean"] = pos(N["open"].get("stress_mean_day"))
    va = {}
    for v in ("next_open", "c1555", "c1559"):
        if v in open_base.variants:
            d = open_base.variants[v]
            # variants run over their own days inside D and C (the 1-minute files start in 2010)
            va[v] = _alpha(open_base, M, op, 0, daily=d)["alpha"]
    g["5_next_open_alpha"] = pos(va.get("next_open")) if "next_open" in M["needs"] else None
    if "c1555" in M["needs"]:
        ok = "c1555" in va and "c1559" in va
        g["5_1555_alpha"] = ok and pos(va["c1555"])
        g["5_1555_at_least_half_of_1559"] = bool(ok and va["c1555"] >= 0.5 * va["c1559"])
    else:
        g["5_1555_alpha"] = g["5_1555_at_least_half_of_1559"] = None
    td, tc, hd, hc = (N["D"].get("trades", 0), N["C"].get("trades", 0), N["D"].get("days_held", 0), N["C"].get("days_held", 0))
    by_trades = open_base.trades is not None and td >= 30 and tc >= 30
    g["6_enough_trades"] = bool(by_trades or (hd >= 250 and hc >= 250))
    ev = dict(id=M["id"], name=M["name"], ceiling=M["ceiling"], alpha=A, numbers=N, gates=g, placebo_share_below=beat,
              placebo_quantiles=np.quantile(pl, [0.05, 0.5, 0.95]).tolist() if n_placebo else None, variant_alpha=va,
              n_boot=n_boot, n_placebo=n_placebo, lock_opened=has_lock, lstar_empty=M["Lstar_from"] is None,
              not_testable=not g["6_enough_trades"])
    base_ok = all(v is not False for n2, v in g.items() if n2[0] in "12456")
    ev["raw_p"] = A["open"]["p"]
    ev["to_lock"] = bool(base_ok and ev["raw_p"] < P_RAW)
    if has_lock:
        per = {"L": M["L"]}
        if M["Lstar_from"]:
            per["Lstar"] = (M["Lstar_from"], M["L"][1])
        for q, p in per.items():
            A[q] = _alpha(base, M, p, n_boot if q == "Lstar" else ni)
            N[q] = numbers(base, M, p, A[q])
            g[f"7_net_mean_{q}"], g[f"7_alpha_{q}"] = pos(N[q].get("net_mean_day")), pos(A[q]["alpha"])
        ev["p_lstar_raw"] = A["Lstar"]["p"] if "Lstar" in A else 1.0
        ev["p_lstar_adj"], ev["k"] = min(1.0, k * ev["p_lstar_raw"]), k
        g["7_p_Lstar_holm"] = bool(ev["p_lstar_adj"] < P_LOCK)
    _label(ev)
    return ev


def _label(ev):
    g = ev["gates"]
    ok = lambda ks: all(v is not False for n, v in g.items() if n[0] in ks)
    if not ev["to_lock"]:
        ev["label"] = "FAIL"
    elif not ev["lock_opened"]:
        ev["label"] = "TO LOCK"
    elif ok("1234567") and not ev["lstar_empty"]:
        ev["label"] = min("PROVEN", ev["ceiling"], key=CEILING_RANK.get)
    elif all(v for n, v in g.items() if n.startswith(("7_net", "7_alpha"))):
        ev["label"] = "CANDIDATE"
    else:
        ev["label"] = "FAIL"
    ev["failed_gates"] = [n for n, v in g.items() if v is False]
    return ev


def apply_lock(evs):
    """Final step: Holm over the k opened tests that can earn more than CANDIDATE, then the labels.
    evs: dict or list of evaluate() results on the locked data."""
    evs = list(evs.values()) if isinstance(evs, dict) else list(evs)
    adj = holm({e["id"]: e["p_lstar_raw"] for e in evs if e["to_lock"] and e["ceiling"] != "CANDIDATE"})
    for e in evs:
        e["k"] = len(adj)
        if e["id"] in adj:
            e["p_lstar_adj"] = adj[e["id"]]
            e["gates"]["7_p_Lstar_holm"] = bool(adj[e["id"]] < P_LOCK)
        _label(e)
    return evs


def neighbour_share(rule):
    """'x of y neighbours have positive alpha' on the open data. isolated: fewer than half are positive."""
    M = rule.META
    op = _segments(M["D"]) + _segments(M["C"])
    out = {n: float(_alpha(rule.run(P=P, end=OPEN_END), M, op, 0)["alpha"]) for n, P in rule.NEIGHBOURS.items()}
    x, y = sum(v > 0 for v in out.values()), len(out)
    return {"positive": x, "of": y, "isolated_peak": bool(y and x < y / 2), "alphas": out,
            "text": f"{x} of {y} neighbours have positive alpha" + (" (isolated peak)" if y and x < y / 2 else "")}


def to_row(ev):
    """One flat table row (results/open.csv, results/locked.csv)."""
    r = {k: ev.get(k) for k in ("id", "name", "label", "ceiling", "to_lock", "raw_p", "p_lstar_raw", "p_lstar_adj", "k",
                                "placebo_share_below", "not_testable", "n_boot", "n_placebo")}
    r["failed_gates"] = ";".join(ev["failed_gates"])
    r.update({f"gate_{n}": ("n/a" if v is None else v) for n, v in ev["gates"].items()})
    r.update({f"variant_alpha_{n}": v for n, v in ev["variant_alpha"].items()})
    for per, num in ev["numbers"].items():
        r.update({f"{per}_{n}": (str(v) if isinstance(v, (dict, tuple, list)) else v) for n, v in num.items()})
    return r


# =====================================================================================
# 13. Code checks (section 7)
# =====================================================================================
def _signals(res, upto, day_hours=16):
    """Everything decided or known up to a moment, as comparable frames."""
    out = {}
    if res.trades is not None:
        t = res.trades[res.trades["signal_time"] <= upto]
        out["trades"] = t[["signal_time", "entry_time", "direction", "size"]].reset_index(drop=True)
        f = res.trades[res.trades["entry_time"] <= upto]
        out["entries"] = f[["entry_time", "entry_px"]].reset_index(drop=True)
        x = res.trades[res.trades["exit_time"] <= upto]
        out["exits"] = x[["exit_time", "exit_px"]].reset_index(drop=True)
    if res.weights is not None:
        out["weights"] = res.weights[res.weights.index + pd.Timedelta(hours=day_hours) <= upto].reset_index(drop=True)
    return out


def _same(a, b):
    for k in a:
        if len(a[k]) != len(b[k]):
            return f"{k}: {len(a[k])} against {len(b[k])} rows"
        for c in a[k].columns:
            u, v = a[k][c], b[k][c]
            if pd.api.types.is_numeric_dtype(u):
                if not np.allclose(u.to_numpy(float), v.to_numpy(float), rtol=1e-9, atol=1e-12, equal_nan=True):
                    return f"{k}.{c} differs"
            elif not (u.to_numpy() == v.to_numpy()).all():
                return f"{k}.{c} differs"
    return None


def lookahead_check(rule, n=50, seed=SEED, modes=("cut", "scramble")):
    """Section 7. 'cut': run(end = random date) must give the same signals, fills and exits up to that date.
    'scramble': all prices after a random MOMENT (also inside a session) are garbled while the time stamps
    stay, so the session validity of data rule 2, which needs the whole day, cannot change; everything up
    to that moment must be the same. Returns a list of failures (empty = passed). Prints no returns."""
    global _SCRAMBLE
    full = rule.run()
    d = full.daily.index
    dh = 24 if rule.META.get("ppy") == 365 else 16
    rng, bad = np.random.default_rng(seed), []
    days = d[np.sort(rng.integers(len(d) // 20, len(d) - 1, n))]
    for day in days:
        if "cut" in modes:
            # a trade open at the cut has exit_time NaT and drops out; an exit on the cut day itself must be there
            eod = day + pd.Timedelta(hours=24 if dh == 24 else 23.99)
            a, b = _signals(full, eod, dh), _signals(rule.run(end=day), eod, dh)
            for f in (a, b):
                # a trade signalled on the cut day but filled later has no price in the cut run: it is left out here
                # and compared by the scramble mode, where the later bars exist but are garbled
                for q, c in (("exits", "exit_time"), ("entries", "entry_time"), ("trades", "entry_time")):
                    if q in f:                  # a fill at the next midnight (crypto) lies after the cut
                        f[q] = f[q][f[q][c] < day + pd.Timedelta(days=1)].reset_index(drop=True)
            m = _same(a, b)
            if m:
                bad.append(("cut", str(day.date()), m))
        if "scramble" in modes:
            mom = day + pd.Timedelta(minutes=int(rng.integers(0, 1440)))
            try:
                _SCRAMBLE = mom
                part = rule.run()
            finally:
                _SCRAMBLE = None
            m = _same(_signals(full, mom, dh), _signals(part, mom, dh))
            if m:
                bad.append(("scramble", str(mom), m))
    return bad


def compare_trades(a, b, px_tol=1e-6):
    """Second coder check: share of trades that match in entry time, exit time, direction and both prices,
    out of all trades that either side has. Needs >= 0.995. A rule on several markets (test 3) gives a column
    `market`; trades with the same key are paired in the order of their entry price."""
    key = ["entry_time", "direction"] + (["market"] if "market" in a and "market" in b else [])
    a, b = (t.sort_values(key + ["entry_px"], kind="stable").assign(_i=lambda t: t.groupby(key).cumcount()) for t in (a, b))
    m = a.merge(b, on=key + ["_i"], how="outer", suffixes=("_a", "_b"), indicator=True)
    ok = (m["_merge"] == "both") & ((m["exit_time_a"] == m["exit_time_b"]) | (m["exit_time_a"].isna() & m["exit_time_b"].isna()))
    for c in ("entry_px", "exit_px"):
        ok &= (m[f"{c}_a"] / m[f"{c}_b"] - 1).abs() < px_tol
    return {"share": float(ok.mean()) if len(m) else 1.0, "n": len(m), "pass": bool(len(m) == 0 or ok.mean() >= 0.995), "differences": m[~ok]}
