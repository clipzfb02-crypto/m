"""E12_tradeability shared library: data loaders, cost model, structural levels, trade engine.

Pre-registration: apex/research/experiments/E12_tradeability.md section A (hash in results/prereg.sha256).
Every feature at index t uses bars <= t only. Pivots are usable at their confirmation bar (i + p).
Times are naive America/New_York (ET) bar-open times.
"""
import glob
import os
import sys

import numpy as np
import pandas as pd
from numba import njit

SP = "/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad"
ST = SP + "/brief/study"
NQL_PATH = SP + "/i2/dl/data_src/data/Dataset_NQ_1min_2022_2025.csv"
HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
OUT = os.path.join(HERE, "out")
os.makedirs(RES, exist_ok=True)
os.makedirs(OUT, exist_ok=True)
E2DIR = os.path.join(os.path.dirname(HERE), "E2_signals")

# ---------------------------------------------------------------------------------------------- A3 cost model
# RT ticks = spread_RT + 2*slip_side + 2*comm_side/tick_value   (BTC: bp of price)
INSTR = {
    "ES":  dict(series="ES", tick=0.25, tv=12.50, comm=2.88, spread=1.0, slip=0.5),
    "MES": dict(series="ES", tick=0.25, tv=1.25, comm=0.91, spread=1.0, slip=0.5),
    "NQ":  dict(series="NQ", tick=0.25, tv=5.00, comm=2.88, spread=1.5, slip=0.5),
    "MNQ": dict(series="NQ", tick=0.25, tv=0.50, comm=0.91, spread=1.5, slip=0.5),
    "YM":  dict(series="YM", tick=1.00, tv=5.00, comm=2.88, spread=1.0, slip=0.5),
    "RTY": dict(series="RTY", tick=0.10, tv=5.00, comm=2.88, spread=1.25, slip=0.5),
    "GC":  dict(series="GC", tick=0.10, tv=10.00, comm=3.15, spread=1.5, slip=0.5),
    "CL":  dict(series="CL", tick=0.01, tv=10.00, comm=3.00, spread=1.0, slip=0.5),
    "BTC": dict(series="BTC", pct=True, fee_bp=5.0, spread_bp=0.5, slip_bp=1.0),
}


def cost_units(instr, scen="BASE"):
    """Round-trip cost in ticks (futures) or bp (BTC)."""
    m = INSTR[instr]
    if m.get("pct"):
        fee = 2 * m["fee_bp"]
        if scen == "LOW":
            return fee
        if scen == "STRESS":
            return fee + 2 * m["spread_bp"] + 2 * 3.0
        return fee + m["spread_bp"] + 2 * m["slip_bp"]
    com = 2 * m["comm"] / m["tv"]
    if scen == "LOW":
        return com
    if scen == "STRESS":
        return 2 * m["spread"] + 2 * 1.5 + com
    return m["spread"] + 2 * m["slip"] + com


def cost_price(instr, px, scen="BASE"):
    """Round-trip cost in price units at price px (array ok)."""
    m = INSTR[instr]
    cu = cost_units(instr, scen)
    if m.get("pct"):
        return cu * 1e-4 * np.asarray(px, float)
    return cu * m["tick"] + 0.0 * np.asarray(px, float)


# ---------------------------------------------------------------------------------------------- loaders
ROLL_UTC = ["2025-06-08 22:00", "2025-09-01 00:00", "2025-12-14 23:00", "2026-03-15 22:00"]
_CACHE = {}


def _utc_to_et(s):
    return pd.to_datetime(s).dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None)


def load_nql_1m():
    if "nql" not in _CACHE:
        d = pd.read_csv(NQL_PATH, usecols=[0, 1, 2, 3, 4])
        d.columns = ["ts", "open", "high", "low", "close"]
        d["ts"] = pd.to_datetime(d.ts, format="%m/%d/%Y %H:%M") - pd.Timedelta(minutes=1)  # close-label -> open
        d = d.drop_duplicates("ts").sort_values("ts").reset_index(drop=True)
        d["guard"] = False
        _CACHE["nql"] = d
    return _CACHE["nql"].copy()


def deinterleave_mask(o, c, thr=0.004, accept_after=30):
    """E12 A1 GC rule. Returns keep mask and guard mask (bar where a new level was accepted)."""
    n = len(o)
    keep = np.zeros(n, bool)
    guard = np.zeros(n, bool)
    keep[0] = True
    last = c[0]
    rej = 0
    for i in range(1, n):
        if abs(o[i] / last - 1.0) < thr:
            keep[i] = True
            last = c[i]
            rej = 0
        else:
            rej += 1
            if rej >= accept_after:
                keep[i] = True
                guard[i] = True
                last = c[i]
                rej = 0
    return keep, guard


def robust_sigma(x):
    x = x[np.isfinite(x)]
    return 1.4826 * np.median(np.abs(x - np.median(x)))


def cl_guard(ts, o, c, k_sigma=10.0, hole_h=50.0):
    """E12 A6 CL rule: open gap > k robust sigma of the series' open-close log returns, or after a hole > 50 h."""
    g = np.log(o / np.r_[np.nan, c[:-1]])
    sig = robust_sigma(np.log(c / o))
    dt = np.r_[np.nan, np.diff(ts.values).astype("timedelta64[s]").astype(float) / 3600.0]
    return (np.abs(np.nan_to_num(g)) > k_sigma * sig) | (np.nan_to_num(dt) > hole_h)


def inout_mask(o, h, l, c, k=8.0):
    """DEVIATION D1 (data repair, outcome-blind): a bar from the other contract month interleaved into the series.
    |O_t - C_{t-1}| and |O_{t+1} - C_t| both > k median bar ranges with opposite signs. Marks the bar and the next."""
    med = np.median(h - l)
    if med <= 0:
        med = np.mean(h - l)
    g1 = np.r_[np.nan, o[1:] - c[:-1]] / med
    g2 = np.r_[o[1:] - c[:-1], np.nan] / med
    m = (np.abs(g1) > k) & (np.abs(g2) > k) & (np.sign(g1) != np.sign(g2))
    return m | np.r_[False, m[:-1]]


def load_c1m_1m(sym, guard_version=1):
    key = f"c1m_{sym}_{guard_version}"
    if key not in _CACHE:
        f = glob.glob(ST + f"/amt_data/cme/{sym}/{sym}_1min_*.csv")
        if not f:
            f = glob.glob(ST + f"/smt_data/cme/{sym}/{sym}_1min_*.csv")
        d = pd.read_csv(f[0])
        t_utc = pd.to_datetime(d.datetime)
        d["ts"] = _utc_to_et(d.datetime)
        d = d[["ts", "open", "high", "low", "close"]].copy()
        d["t_utc"] = t_utc.values
        d = d.drop_duplicates("ts").sort_values("ts").reset_index(drop=True)
        guard = np.zeros(len(d), bool)
        if sym in ("ES", "NQ", "YM", "RTY"):
            for r in pd.to_datetime(ROLL_UTC).values:
                j = np.searchsorted(d.t_utc.values, r)
                if 0 < j < len(d) and d.t_utc.values[0] < r:
                    guard[j] = True
        elif sym == "GC":
            keep, g = deinterleave_mask(d.open.values, d.close.values)
            d = d[keep].reset_index(drop=True)
            guard = g[keep]
        elif sym == "CL":
            guard = cl_guard(d.ts, d.open.values, d.close.values)
        if guard_version == 2 and sym != "MBT":
            guard = guard | inout_mask(d.open.values, d.high.values, d.low.values, d.close.values)
        d["guard"] = guard
        _CACHE[key] = d.drop(columns=["t_utc"])
    return _CACHE[key].copy()


def load_c1h(sym, guard_version=1):
    f = glob.glob(ST + f"/amt_data/cme/{sym}/{sym}_1h_*.csv")[0]
    d = pd.read_csv(f)
    t_utc = pd.to_datetime(d.datetime)
    d["ts"] = _utc_to_et(d.datetime)
    d = d[["ts", "open", "high", "low", "close"]].copy().reset_index(drop=True)
    guard = np.zeros(len(d), bool)
    if sym in ("ES", "YM", "RTY", "NQ"):
        guard = t_utc.isin(set(pd.to_datetime(ROLL_UTC))).values
        if guard_version == 2:
            sys.path.insert(0, E2DIR)
            import e2data  # E2's repaired guard (E2 deviation D2): in-out bars, stale bars, NQ-residual jumps
            guard = guard | e2data.guard_v2_extra(d, t_utc)
    elif sym == "CL":
        guard = cl_guard(d.ts, d.open.values, d.close.values)
    d["guard"] = guard
    return d


def load_btc1h():
    d = pd.read_csv(ST + "/classic_tools/btc_1h.csv")
    d["ts"] = _utc_to_et(d.datetime)
    d = d[["ts", "open", "high", "low", "close"]].copy().sort_values("ts").reset_index(drop=True)
    d["guard"] = False
    return d


def resample(d1, rule):
    if rule in ("1m", "1min"):
        return d1.copy()
    r = {"5m": "5min", "15m": "15min", "1h": "1h"}[rule]
    x = d1.set_index("ts").resample(r, label="left", closed="left").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "guard": "max"}).dropna(subset=["open"])
    x["guard"] = x["guard"].astype(bool)
    return x.reset_index()


def finish(d, futures=True):
    d = d.reset_index(drop=True)
    if futures:
        d["sess"] = (d.ts + pd.Timedelta(hours=6)).dt.normalize()
    else:
        d["sess"] = d.ts.dt.normalize()
    dt_h = d.ts.diff().dt.total_seconds().values / 3600.0
    d["gap_h"] = np.nan_to_num(dt_h, nan=0.0)
    d["gap4"] = d["gap_h"] > 4.0
    d["hour"] = d.ts.dt.hour
    return d


def load_series(src, series, tf, guard_version=1):
    """src in {NQL, C1M, C1H, BTC1H, MBT1M}. series = price series symbol (NQ, ES, ...)."""
    if src == "NQL":
        return finish(resample(load_nql_1m(), tf))
    if src == "C1M":
        return finish(resample(load_c1m_1m(series, guard_version), tf))
    if src == "MBT1M":
        return finish(resample(load_c1m_1m("MBT"), tf), futures=False)
    if src == "C1H":
        assert tf == "1h"
        return finish(load_c1h(series, guard_version))
    if src == "BTC1H":
        assert tf == "1h"
        return finish(load_btc1h(), futures=False)
    raise ValueError(src)


def primary_source(instr, tf):
    s = INSTR[instr]["series"]
    if s == "NQ":
        return "NQL"
    if s in ("ES", "YM", "RTY"):
        return "C1H" if tf == "1h" else "C1M"
    if s in ("GC", "CL"):
        return "C1M"
    if s == "BTC":
        return "BTC1H" if tf == "1h" else "MBT1M"


# ---------------------------------------------------------------------------------------------- features
@njit(cache=True)
def wilder_atr(h, l, c, n=14):
    m = len(c)
    a = np.full(m, np.nan)
    tr = np.empty(m)
    tr[0] = h[0] - l[0]
    for i in range(1, m):
        tr[i] = max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1]))
    if m < n:
        return a, tr
    s = 0.0
    for i in range(n):
        s += tr[i]
    a[n - 1] = s / n
    for i in range(n, m):
        a[i] = (a[i - 1] * (n - 1) + tr[i]) / n
    return a, tr


@njit(cache=True)
def confirmed_pivots(h, l, p):
    """ph[t] = level of swing high with pivot bar t-p (usable at close of t); E2 A2 / E12 A5 definition."""
    n = len(h)
    ph = np.full(n, np.nan)
    pl = np.full(n, np.nan)
    for i in range(p, n - p):
        hi = h[i]
        ok = True
        for k in range(i - p, i):
            if h[k] >= hi:
                ok = False
                break
        if ok:
            for k in range(i + 1, i + p + 1):
                if h[k] > hi:
                    ok = False
                    break
        if ok:
            ph[i + p] = hi
        lo = l[i]
        ok = True
        for k in range(i - p, i):
            if l[k] <= lo:
                ok = False
                break
        if ok:
            for k in range(i + 1, i + p + 1):
                if l[k] < lo:
                    ok = False
                    break
        if ok:
            pl[i + p] = lo
    return ph, pl


@njit(cache=True)
def swing_stops(c, atr, ph, pl, tick, buf_atr, buf_min_ticks, keep=10):
    """Long stop = most recent of the last `keep` confirmed swing lows with price < C_t, minus buf.
    Short mirrors. buf = max(buf_min_ticks*tick, buf_atr*ATR_t). nan = none (INCOMPLETE)."""
    n = len(c)
    sl = np.full(n, np.nan)
    ss = np.full(n, np.nan)
    lows = np.full(keep, np.nan)
    highs = np.full(keep, np.nan)
    nl = 0
    nh = 0
    for t in range(n):
        if not np.isnan(pl[t]):
            lows[nl % keep] = pl[t]
            nl += 1
        if not np.isnan(ph[t]):
            highs[nh % keep] = ph[t]
            nh += 1
        if np.isnan(atr[t]):
            continue
        buf = max(buf_min_ticks * tick, buf_atr * atr[t])
        m = min(nl, keep)
        for k in range(m):  # most recent first
            v = lows[(nl - 1 - k) % keep]
            if v < c[t]:
                sl[t] = v - buf
                break
        m = min(nh, keep)
        for k in range(m):
            v = highs[(nh - 1 - k) % keep]
            if v > c[t]:
                ss[t] = v + buf
                break
    return sl, ss


@njit(cache=True)
def dol_targets(h, l, c, ph, pl, pdh, pdl, pwh, pwl, nswing=5):
    """E2 A2 DOL candidates: PDH, PWH and, of the 5 most recent confirmed swing highs, those not yet traded through.
    Returns nearest level above C_t (tgt_up) and below (tgt_dn); nan = none."""
    n = len(c)
    up = np.full(n, np.nan)
    dn = np.full(n, np.nan)
    hs = np.full(nswing, np.nan)  # slot order irrelevant; nan = removed
    ls = np.full(nswing, np.nan)
    hq = np.zeros(nswing, np.int64)  # insertion order stamps
    lq = np.zeros(nswing, np.int64)
    stamp = 0
    for t in range(n):
        stamp += 1
        if not np.isnan(ph[t]):
            # E2: append, then pop the oldest if more than 5 untraded levels (free slots have stamp 0)
            j = np.argmin(hq)
            hs[j] = ph[t]
            hq[j] = stamp
        if not np.isnan(pl[t]):
            j = np.argmin(lq)
            ls[j] = pl[t]
            lq[j] = stamp
        for k in range(nswing):  # E2 rebinds the list without traded-through levels: their slots become free
            if not np.isnan(hs[k]) and h[t] > hs[k]:
                hs[k] = np.nan
                hq[k] = 0
            if not np.isnan(ls[k]) and l[t] < ls[k]:
                ls[k] = np.nan
                lq[k] = 0
        best = np.inf
        for k in range(nswing):
            v = hs[k]
            if not np.isnan(v) and v > c[t] and v < best:
                best = v
        for v in (pdh[t], pwh[t]):
            if not np.isnan(v) and v > c[t] and v < best:
                best = v
        if best < np.inf:
            up[t] = best
        best = -np.inf
        for k in range(nswing):
            v = ls[k]
            if not np.isnan(v) and v < c[t] and v > best:
                best = v
        for v in (pdl[t], pwl[t]):
            if not np.isnan(v) and v < c[t] and v > best:
                best = v
        if best > -np.inf:
            dn[t] = best
    return up, dn


def prior_period_levels(key, h, l):
    df = pd.DataFrame({"k": key, "h": h, "l": l})
    g = df.groupby("k", sort=False).agg(h=("h", "max"), l=("l", "min"))
    ph = df.k.map(g.h.shift(1)).values.astype(float)
    pl = df.k.map(g.l.shift(1)).values.astype(float)
    return ph, pl


def base_features(d, tick):
    o, h, l, c = (d[k].values.astype(float) for k in ("open", "high", "low", "close"))
    atr, tr = wilder_atr(h, l, c, 14)
    pdh, pdl = prior_period_levels(d.sess.values, h, l)
    wk = pd.to_datetime(d.sess).dt.isocalendar()
    wkey = (wk.year.astype(int) * 100 + wk.week.astype(int)).values
    pwh, pwl = prior_period_levels(wkey, h, l)
    ph3, pl3 = confirmed_pivots(h, l, 3)
    ph5, pl5 = confirmed_pivots(h, l, 5)
    up, dn = dol_targets(h, l, c, ph3, pl3, pdh, pdl, pwh, pwl)
    F = dict(o=o, h=h, l=l, c=c, atr=atr, tr=tr, pdh=pdh, pdl=pdl, pwh=pwh, pwl=pwl,
             ph3=ph3, pl3=pl3, ph5=ph5, pl5=pl5, tgt_up=up, tgt_dn=dn)
    # A5 stops: primary p=3, buf=max(2 ticks, 0.10 ATR); secondary buf 0.30 ATR; secondary p=5
    F["sl_p3"], F["ss_p3"] = swing_stops(c, atr, ph3, pl3, tick, 0.10, 2.0)
    F["sl_p3w"], F["ss_p3w"] = swing_stops(c, atr, ph3, pl3, tick, 0.30, 0.0)
    F["sl_p5"], F["ss_p5"] = swing_stops(c, atr, ph5, pl5, tick, 0.10, 2.0)
    return F


@njit(cache=True)
def fwd_extremes(h, l, H):
    """max H[t+1..t+H], min L[t+1..t+H] (nan where t+H >= n)."""
    n = len(h)
    mx = np.full(n, np.nan)
    mn = np.full(n, np.nan)
    for t in range(n - H):
        a = -np.inf
        b = np.inf
        for j in range(t + 1, t + H + 1):
            if h[j] > a:
                a = h[j]
            if l[j] < b:
                b = l[j]
        mx[t] = a
        mn[t] = b
    return mx, mn


def window_valid(d, H, t_min=100):
    """A4: window t+1..t+H has no bar after a >4 h gap and no guard bar; t >= 100; t+H < n."""
    n = len(d)
    bad = (d.gap4.values | d.guard.values).astype(np.int64)
    cb = np.r_[0, np.cumsum(bad)]
    t = np.arange(n)
    ok = (t >= t_min) & (t + H < n)
    hi = np.minimum(t + H + 1, n)
    nb = cb[hi] - cb[np.minimum(t + 1, n)]
    return ok & (nb == 0)


# ---------------------------------------------------------------------------------------------- trade engine (A7)
@njit(cache=True)
def run_trades(o, h, l, c, cand, stop_l, stop_s, tgt_u, tgt_d, guard_cum, H, lo, hi, stop_first, tgt_open=False):
    """cand[t] in {-1,0,1}: candidate entry direction decided at close of t (onset or P0 grid).
    Entry O[t+1]; stop/target fixed at t; bracket over t+1..t+H; time exit C[t+H].
    Returns rows: t, d, entry, exit, exit_bar, reason(0 time,1 stop,2 target,3 gapstop), stop, tgt(nan none)
    and a skip counter array: [no_stop, open_beyond, guard_span]."""
    n = len(c)
    out = np.full((hi - lo, 8), np.nan)
    k = 0
    skips = np.zeros(3, np.int64)
    free_at = lo
    for t in range(lo, hi):
        if t < free_at or cand[t] == 0:
            continue
        d = cand[t]
        x_end = t + H
        if x_end >= hi:
            break
        stp = stop_l[t] if d > 0 else stop_s[t]
        tg = tgt_u[t] if d > 0 else tgt_d[t]
        if np.isnan(stp):
            skips[0] += 1
            continue
        if guard_cum[x_end + 1] - guard_cum[t + 1] > 0:
            skips[2] += 1
            continue
        e = t + 1
        ent = o[e]
        has_t = not np.isnan(tg)
        if d > 0:
            if ent <= stp or (has_t and ent >= tg):
                skips[1] += 1
                continue
        else:
            if ent >= stp or (has_t and ent <= tg):
                skips[1] += 1
                continue
        ex = np.nan
        xb = x_end
        rs = 0
        for j in range(e, x_end + 1):
            if j > e:
                if (d > 0 and o[j] <= stp) or (d < 0 and o[j] >= stp):
                    ex = o[j]; xb = j; rs = 3
                    break
                if has_t and ((d > 0 and o[j] >= tg) or (d < 0 and o[j] <= tg)):
                    # primary: limit fill at the target price (no price improvement); tgt_open: fill at the open
                    ex = o[j] if tgt_open else tg
                    xb = j; rs = 2
                    break
            hs_ = (l[j] <= stp) if d > 0 else (h[j] >= stp)
            ht_ = False
            if has_t:
                ht_ = (h[j] >= tg) if d > 0 else (l[j] <= tg)
            if hs_ and ht_:
                if stop_first:
                    sf = True
                else:
                    bull = c[j] >= o[j]  # bullish bar path O-L-H-C, otherwise O-H-L-C
                    sf = bull if d > 0 else (not bull)
                if sf:
                    ex = stp; rs = 1
                else:
                    ex = tg; rs = 2
                xb = j
                break
            elif hs_:
                ex = stp; xb = j; rs = 1
                break
            elif ht_:
                ex = tg; xb = j; rs = 2
                break
        if np.isnan(ex):
            ex = c[x_end]; xb = x_end; rs = 0
        out[k, 0] = t; out[k, 1] = d; out[k, 2] = ent; out[k, 3] = ex
        out[k, 4] = xb; out[k, 5] = rs; out[k, 6] = stp; out[k, 7] = tg
        k += 1
        free_at = xb
    return out[:k], skips


def guard_cum(d):
    return np.r_[0, np.cumsum(d.guard.values.astype(np.int64))]


# ---------------------------------------------------------------------------------------------- stats helpers
def mbb_mean_reps(x, block=10, reps=5000, rng=None):
    """Moving-block bootstrap replicates of the mean (blocks of `block` consecutive values)."""
    x = np.asarray(x, float)
    n = len(x)
    rng = np.random.default_rng(rng)
    b = min(block, n)
    cs = np.r_[0.0, np.cumsum(x)]
    bs = cs[b:] - cs[:-b]  # n-b+1 block sums
    k = int(np.ceil(n / b))
    idx = rng.integers(0, len(bs), size=(reps, k))
    return bs[idx].sum(axis=1) / (k * b)


def mbb_indices(n, block=10, reps=2000, rng=None):
    rng = np.random.default_rng(rng)
    b = min(block, n)
    k = int(np.ceil(n / b))
    st = rng.integers(0, n - b + 1, size=(reps, k))
    return (st[:, :, None] + np.arange(b)[None, None, :]).reshape(reps, -1)[:, :n]


def q(x, ps=(10, 25, 50, 75, 90)):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if len(x) == 0:
        return [np.nan] * len(ps)
    return list(np.percentile(x, ps))


def session_of_hour(h):
    h = np.asarray(h)
    return np.where((h >= 18) | (h < 2), "ASIA", np.where(h < 8, "LONDON", np.where(h < 12, "NY_AM",
                    np.where(h < 16, "NY_PM", "THIN"))))
