"""Shared code of the noise-area tests t01, t02, t03 (PLAN.md section 4, family N). Coder a.

One market is turned into a set of arrays [valid session, check]; a small state machine gives the trades; the
trades of all markets are averaged into one daily series. The same arrays feed the placebo of gate 4.
"""
import os
import sys
import warnings

import numpy as np
import pandas as pd
from numba import njit

_HERE = os.path.dirname(os.path.abspath(__file__))
_LIB = os.path.join(os.path.dirname(_HERE), "lib")
if _LIB not in sys.path:
    sys.path.insert(0, _LIB)
import edgelib as el

COST_KEY = {"NAS100": "NQ", "SPX500": "ES", "NQFUT": "NQ"}      # INTL files carry the name of their cost row
SKIP_CHECKS = {"NIKKEI225": (690, 750), "HSI": (720, 780)}      # no check from lunch start to lunch end, both included
FIRST_DAY = {"NIKKEI225": "2011-11-21", "HSI": "2012-03-05"}    # session hours were different before
INTL_HOLE = ("2023-02-20", "2023-07-28")                        # left out for all six
INTL = ["DAX", "CAC40", "FTSE100", "NIKKEI225", "HSI", "ASX200"]


@njit(cache=True)
def _day_trades(P, U, L, V, ok, use_vwap):
    """State machine. P, U, L, V, ok: [day, check]. Exit index K = the session close.
    use_vwap: test 1 (a long closes when P < max(U, V), a short when P > min(L, V), then entry if flat).
    else:     test 2 (a long closes and turns short when P < L, a short closes and turns long when P > U)."""
    n, K = P.shape
    out, c = np.empty((n * K, 4), np.int64), 0                               # day, entry check, exit check, side
    for i in range(n):
        pos, k0 = 0, -1
        for k in range(K):
            if not ok[i, k]:
                continue
            p = P[i, k]
            if pos == 1 and p < (max(U[i, k], V[i, k]) if use_vwap else L[i, k]):
                out[c, 0], out[c, 1], out[c, 2], out[c, 3] = i, k0, k, 1
                c += 1
                pos = 0
            elif pos == -1 and p > (min(L[i, k], V[i, k]) if use_vwap else U[i, k]):
                out[c, 0], out[c, 1], out[c, 2], out[c, 3] = i, k0, k, -1
                c += 1
                pos = 0
            if pos == 0:
                if p > U[i, k]:
                    pos, k0 = 1, k
                elif p < L[i, k]:
                    pos, k0 = -1, k
        if pos != 0:
            out[c, 0], out[c, 1], out[c, 2], out[c, 3] = i, k0, K, pos
            c += 1
    return out[:c, 0].copy(), out[:c, 1].copy(), out[:c, 2].copy(), out[:c, 3].copy()


def _futures_matrix(end):
    """NQ futures with volume (only in the locked folder): the same shape as el.session_matrix, plus Vol."""
    df = el.load("NQFUT", ["time_local", "open", "high", "low", "close", "volume"], end=end)
    mins = df.time_local.values.astype("datetime64[m]").astype(np.int64)
    dnum, mod = mins // 1440, mins % 1440
    keep = (mod >= 570) & (mod < 960)
    days, idx = np.unique(dnum[keep], return_inverse=True)
    M = el._fill_matrix(idx.astype(np.int64), mod[keep] - 570,
                        df.loc[keep, ["open", "high", "low", "close", "volume"]].to_numpy(float), len(days), 390)
    dates = pd.DatetimeIndex(days.astype("datetime64[D]")).as_unit("us")
    cal = el.calendar()
    valid = el._session_ok(~np.isnan(M[:, :, 3]), np.full(len(days), 390, np.int64), -1, -1, 1, -2, 5)
    valid &= dates.isin(cal.index[cal.full])
    return el.SimpleNamespace(key="NQFUT", dates=dates, valid=valid, O=M[:, :, 0], H=M[:, :, 1], L=M[:, :, 2],
                              C=M[:, :, 3], Vol=M[:, :, 4], open_min=570, close_min=np.full(len(days), 960),
                              lunch=None, suspect=np.zeros(len(days), bool))


def _volume_vwap(S, T):
    j = T - S.open_min
    v = np.nan_to_num(S.Vol[:, :j])
    tp = np.nan_to_num(((S.H + S.L + S.C) / 3.0)[:, :j])
    s = v.sum(1)
    with np.errstate(all="ignore"):
        return np.where(s > 0, (tp * v).sum(1) / s, np.nan)


def _checks(key, S, step):
    """Minutes of the day: every `step` minutes from 30 minutes after the open to 30 minutes before the close."""
    T = np.arange(S.open_min + 30, int(S.close_min.max()) - 30 + 1, step)
    if key in SKIP_CHECKS:
        a, b = SKIP_CHECKS[key]
        T = T[(T < a) | (T > b)]
    return T


def _prior_mean(x, n):
    """Mean of the previous n rows (today excluded); a missing value inside the window is left out."""
    out = np.full(x.shape, np.nan)
    if len(x) > n:
        w = np.lib.stride_tricks.sliding_window_view(x, n, axis=0)[:-1]      # window ending on the row before
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)                  # a check that never existed: NaN
            out[n:] = np.nanmean(w, axis=-1)
    return out


def market(key, p, end, use_vwap):
    """All arrays of one market on its valid sessions, from the first session after the warm-up."""
    S = _futures_matrix(end) if key == "NQFUT" else el.session_matrix(key, end=end)
    use = S.valid.copy()
    if key in FIRST_DAY:
        use &= S.dates >= pd.Timestamp(FIRST_DAY[key])
    if key in INTL:
        use &= ~((S.dates >= pd.Timestamp(INTL_HOLE[0])) & (S.dates <= pd.Timestamp(INTL_HOLE[1])))
    r = np.flatnonzero(use)                                                  # invalid days are in no lookback
    lb, T = p["lookback"], _checks(key, S, p["step"])
    if len(r) <= lb:
        return None
    K = len(T)
    dates, cmin = S.dates[r], S.close_min[r]
    Open, omin = el.next_open(S, S.open_min)
    Open = Open[r]
    Close = np.full(len(r), np.nan)
    for c in np.unique(cmin):
        Close[cmin == c] = el.price_at(S, int(c))[r][cmin == c]
    P, V, F = (np.full((len(r), K), np.nan) for _ in range(3))
    FM = np.full((len(r), K + 1), -1, np.int64)
    for k, t in enumerate(T):
        P[:, k] = el.price_at(S, int(t))[r]
        f, m = el.next_open(S, int(t))
        F[:, k], FM[:, k] = f[r], m[r]
        if use_vwap:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)              # invalid days without any bar
                V[:, k] = (_volume_vwap(S, int(t)) if p["vwap"] == "volume" else el.mean_price_at(S, int(t)))[r]
    FM[:, K] = cmin
    PC = np.r_[np.nan, Close[:-1]]
    sigma = _prior_mean(np.abs(P / Open[:, None] - 1.0), lb)
    U = np.maximum(Open, PC)[:, None] * (1.0 + p["band"] * sigma)
    L = np.minimum(Open, PC)[:, None] * (1.0 - p["band"] * sigma)
    ok = np.isfinite(P) & np.isfinite(U) & np.isfinite(L) & np.isfinite(F) & (T[None, :] <= cmin[:, None] - 30)
    if use_vwap:
        ok &= np.isfinite(V)
    s = slice(lb, None)                                                      # first tradable session
    out = dict(key=key, cost=COST_KEY.get(key, key), dates=dates[s], T=T, P=P[s], U=U[s], L=L[s], V=V[s], ok=ok[s],
               sigma=sigma[s], G=np.column_stack([F, Close])[s], FM=FM[s], Open=Open[s], PC=PC[s], Close=Close[s],
               open_min=S.open_min, close_min=cmin[s], lunch=S.lunch, suspect=S.suspect[r][s])
    out["x"] = out["Close"] / out["Open"] - 1.0
    return out


def _held_share(a, b, open_min, close_min, lunch):
    """Share of the session's trading minutes between a and b (minutes of the day); lunch does not count."""
    la, lb = lunch if lunch else (0, 0)
    cut = lambda u, v: np.maximum(np.minimum(v, lb) - np.maximum(u, la), 0)
    return (b - a - cut(a, b)) / (close_min - open_min - cut(open_min, close_min))


def _slots(n, day, kin, kout, side):
    """Trades as fixed slots [day, slot] for the placebo; side 0 = empty."""
    w = int(np.bincount(day, minlength=n).max()) if len(day) else 1
    A = np.zeros((3, n, max(w, 1)), np.int64)
    first = np.searchsorted(day, day, side="left")
    j = np.arange(len(day)) - first
    A[0, day, j], A[1, day, j], A[2, day, j] = kin, kout, side
    return A


def run_na(p, end, use_vwap):
    """p: keys (list of markets), lookback, band, step, vwap ('mean' or 'volume')."""
    M = [m for m in (market(k, p, end, use_vwap) for k in p["keys"]) if m is not None]
    if not M:
        raise ValueError("noise area: fewer valid sessions than the lookback")
    index = M[0]["dates"]
    for m in M[1:]:
        index = index.union(m["dates"])
    n = len(index)
    count = np.zeros(n)
    for m in M:
        m["row"] = index.get_indexer(m["dates"])
        count[m["row"]] += 1
    w = 1.0 / count                                                          # equal weight over the markets of the day
    gross, x, e, cb, cs = (np.zeros(n) for _ in range(5))
    held, suspect, trades = np.zeros(n, bool), np.zeros(n, bool), []
    for m in M:
        day, kin, kout, side = _day_trades(m["P"], m["U"], m["L"], m["V"], m["ok"], use_vwap)
        g = m["row"][day]
        a, b = m["G"][day, kin], m["G"][day, kout]
        ta, tb = m["FM"][day, kin], m["FM"][day, kout]
        ret = side * (b / a - 1.0)
        m["rt"] = (el.rt_cost(m["cost"]), el.rt_cost(m["cost"], True))
        np.add.at(gross, g, w[g] * ret)
        np.add.at(cb, g, w[g] * m["rt"][0])
        np.add.at(cs, g, w[g] * m["rt"][1])
        np.add.at(e, g, w[g] * side * _held_share(ta, tb, m["open_min"], m["close_min"][day], m["lunch"]))
        x[m["row"]] += w[m["row"]] * m["x"]
        held[g] = True
        suspect[m["row"]] |= m["suspect"]
        m["slots"] = _slots(len(m["dates"]), day, kin, kout, side)
        own = np.full(n, -1, np.int64)
        own[m["row"]] = np.arange(len(m["row"]))
        m["own"] = own
        d = m["dates"][day]
        mi = lambda v: pd.to_timedelta(v, unit="m").as_unit("us")
        trades.append(pd.DataFrame({"signal_time": d + mi(m["T"][kin]), "entry_time": d + mi(ta), "exit_time": d + mi(tb),
                                    "direction": side, "entry_px": a, "exit_px": b, "size": w[g],
                                    "net": w[g] * (ret - m["rt"][0]), "market": m["key"]}))
    tr = pd.concat(trades, ignore_index=True)
    tr = tr.sort_values(["entry_time", "market", "signal_time"], kind="stable", ignore_index=True)
    daily = el.make_daily(index, gross, {"mkt": x}, {"mkt": e}, cb, cs, held=held, suspect=suspect)
    return el.Result(daily=daily, trades=tr, extras={"markets": M, "w": w, "x": x})


@njit(cache=True)
def _placebo_market(gross, expo, cb, cs, w, row, own, src_day, spare, A, G, FM, rt0, rt1, open_min, close_min, la, lb):
    K = G.shape[1] - 1
    for i in range(len(row)):
        g = row[i]
        j = own[src_day[g]]                  # the market's own row on the drawn date
        if j < 0:
            j = spare[i]                     # closed that date: another day of the same market
        for s in range(A.shape[2]):
            d = A[2, j, s]
            if d == 0:
                break
            ki, ko = A[0, j, s], A[1, j, s]
            if np.isnan(G[i, ki]):
                continue
            if np.isnan(G[i, ko]):
                ko = K
            gross[g] += w[g] * d * (G[i, ko] / G[i, ki] - 1.0)
            cb[g] += w[g] * rt0
            cs[g] += w[g] * rt1
            a, b = FM[i, ki], FM[i, ko]
            lunch = max(min(b, lb) - max(a, la), 0)
            full = close_min[i] - open_min - max(min(close_min[i], lb) - max(open_min, la), 0)
            expo[g] += w[g] * d * (b - a - lunch) / full


def placebo_na(rng, base):
    """Gate 4 for day rules: each date gets the entry times, exits and directions of a random other date, applied to
    its own prices. All markets of one date take the same other date, which keeps the common days of test 3 together."""
    n, w = len(base.daily), base.extras["w"]
    src = el.other_day(n, rng)
    gross, e, cb, cs = (np.zeros(n) for _ in range(4))
    for m in base.extras["markets"]:
        la, lb = m["lunch"] if m["lunch"] else (0, 0)
        spare = el.other_day(len(m["row"]), rng)
        _placebo_market(gross, e, cb, cs, w, m["row"], m["own"], src, spare, m["slots"], m["G"], m["FM"], *m["rt"],
                        m["open_min"], m["close_min"], la, lb)
    d = pd.DataFrame({"gross": gross, "x_mkt": base.extras["x"], "e_mkt": e, "cost_base": cb, "cost_stress": cs},
                     index=base.daily.index)
    return el.Result(daily=d)


def neighbours():
    """Shared by tests 1 to 3."""
    out = {f"lookback{n}": {"lookback": n} for n in (7, 10, 20, 30, 90)}
    out.update({f"band{b}": {"band": b} for b in (0.75, 1.25, 1.5)})
    out.update({f"check{s}min": {"step": s} for s in (15, 60)})
    return out
