"""E11 shared library: causal structure bias, HTF read variants (CONF / LEAK / DEV), DOL targets and races.

Conventions follow prereg.md. Everything is computed causally on the full series; the IS/OOS split only labels rows.
Data come from the APEX data lab (`apexdata.load(..., clean=True)`).
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd
from numba import njit

HERE = os.path.dirname(os.path.abspath(__file__))
PY = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, PY)
import apexdata as AD  # noqa: E402
import apexstats as AS  # noqa: E402

OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)
MS_H = 3_600_000
MS_D = 86_400_000


# ------------------------------------------------------------------------------------------------ loading
def load(rid: str, tf: str, start=None, end=None) -> pd.DataFrame:
    df = AD.load(rid, tf, clean=True, start=start, end=end)
    df = df[["time", "open", "high", "low", "close"]].dropna().reset_index(drop=True)
    return df


def session_of(rid: str) -> str:
    return AD.meta(rid)["session"]


# ------------------------------------------------------------------------------------------------ primitives
@njit(cache=True)
def wilder_atr(h, l, c, n=14):
    m = len(c)
    out = np.full(m, np.nan)
    tr = np.empty(m)
    tr[0] = h[0] - l[0]
    for i in range(1, m):
        tr[i] = max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1]))
    if m < n:
        return out
    s = 0.0
    for i in range(n):
        s += tr[i]
    out[n - 1] = s / n
    for i in range(n, m):
        out[i] = out[i - 1] + (tr[i] - out[i - 1]) / n
    return out


@njit(cache=True)
def pivot_flags(h, l, L, R):
    """ph[i] / pl[i] True if bar i is a pivot high / low (needs R bars to the right; usable from bar i+R)."""
    m = len(h)
    ph = np.zeros(m, np.bool_)
    pl = np.zeros(m, np.bool_)
    for i in range(L, m - R):
        okh = True
        okl = True
        for j in range(i - L, i):
            if h[j] >= h[i]:
                okh = False
            if l[j] <= l[i]:
                okl = False
        for j in range(i + 1, i + R + 1):
            if h[j] > h[i]:
                okh = False
            if l[j] < l[i]:
                okl = False
        ph[i] = okh
        pl[i] = okl
    return ph, pl


@njit(cache=True)
def last_confirmed_levels(h, l, ph, pl, R):
    """Level of the most recent pivot high / low CONFIRMED at or before each bar (confirmation bar = pivot + R)."""
    m = len(h)
    sh = np.full(m, np.nan)
    sl = np.full(m, np.nan)
    ch = np.nan
    cl = np.nan
    for t in range(m):
        i = t - R
        if i >= 0:
            if ph[i]:
                ch = h[i]
            if pl[i]:
                cl = l[i]
        sh[t] = ch
        sl[t] = cl
    return sh, sl


@njit(cache=True)
def structure_state(c, sh, sl):
    m = len(c)
    s = np.zeros(m, np.int8)
    cur = 0
    for t in range(m):
        up = (not np.isnan(sh[t])) and c[t] > sh[t]
        dn = (not np.isnan(sl[t])) and c[t] < sl[t]
        if up and not dn:
            cur = 1
        elif dn and not up:
            cur = -1
        s[t] = cur
    return s


def bias(h, l, c, L=3, R=3):
    ph, pl = pivot_flags(h, l, L, R)
    sh, sl = last_confirmed_levels(h, l, ph, pl, R)
    return structure_state(c, sh, sl), sh, sl, ph, pl


# ------------------------------------------------------------------------------------------------ HTF reads
def clock_last(t: np.ndarray, chart_tf: str, htf: str, session: str, b: np.ndarray) -> np.ndarray:
    """True if the chart bar's close time reaches the HTF bin's nominal end (bin start + HTF length, capped at the
    session segment end). Known by the clock at bar t, so causal (unlike 'the next bar starts a new bin')."""
    sp = AD.session_spec(session)
    f = AD.session_frame(t, session)
    seg = f["seg"].to_numpy()
    origin = (f["tday"].to_numpy().astype("datetime64[ms]").astype("int64") - sp["offset_min"] * AD.MS
              - f["utcoff"].to_numpy() * AD.MS)
    seg_end_rel = np.array([b_ for _, b_ in sp["rel_segments"]], dtype="int64")
    last_seg_end = origin + seg_end_rel[-1] * AD.MS
    send = np.where(seg >= 0, origin + seg_end_rel[np.maximum(seg, 0)] * AD.MS, np.iinfo(np.int64).max)
    if htf == "1D":
        bend = last_seg_end
    else:
        bend = np.minimum(b + AD.TF_MIN[htf] * AD.MS, send)
    close_t = t + AD.TF_MIN[chart_tf] * AD.MS
    return (close_t >= bend) & (seg >= 0)


def htf_reads(df: pd.DataFrame, htf: str, session: str, L=3, R=3, chart_tf: str = "1h") -> dict:
    """HTF structure bias and candle direction mapped to chart bars under CONF, LEAK and DEV."""
    t = df["time"].to_numpy()
    b = AD.bin_start(t, htf, session)
    # consecutive runs of equal bins (bins are monotone in time)
    newb = np.r_[True, b[1:] != b[:-1]]
    k = np.cumsum(newb) - 1                      # HTF index of each chart bar
    nk = k[-1] + 1
    o = df["open"].to_numpy(); h = df["high"].to_numpy(); l = df["low"].to_numpy(); c = df["close"].to_numpy()
    first = np.flatnonzero(newb)
    last = np.r_[first[1:] - 1, len(t) - 1]
    Ho = o[first]
    Hh = np.maximum.reduceat(h, first)
    Hl = np.minimum.reduceat(l, first)
    Hc = c[last]
    s, sh, sl, _, _ = bias(Hh, Hl, Hc, L, R)
    hdir = np.sign(Hc - Ho).astype(np.int8)
    is_last = clock_last(t, chart_tf, htf, session, b)
    km1 = k - 1
    prev_s = np.where(km1 >= 0, s[np.maximum(km1, 0)], 0).astype(np.int8)
    prev_dir = np.where(km1 >= 0, hdir[np.maximum(km1, 0)], 0).astype(np.int8)
    conf = np.where(is_last, s[k], prev_s).astype(np.int8)
    leak = s[k].astype(np.int8)
    psh = np.where(km1 >= 0, sh[np.maximum(km1, 0)], np.nan)
    psl = np.where(km1 >= 0, sl[np.maximum(km1, 0)], np.nan)
    up = (~np.isnan(psh)) & (c > psh)
    dn = (~np.isnan(psl)) & (c < psl)
    dev = prev_s.copy()
    dev[up & ~dn] = 1
    dev[dn & ~up] = -1
    dev = np.where(is_last, s[k], dev).astype(np.int8)
    dconf = np.where(is_last, hdir[k], prev_dir).astype(np.int8)
    dleak = hdir[k].astype(np.int8)
    ddev = np.where(is_last, hdir[k], np.sign(c - Ho[k])).astype(np.int8)
    return dict(conf=conf, leak=leak, dev=dev, dconf=dconf, dleak=dleak, ddev=ddev, k=k, is_last=is_last,
                n_htf=nk, state_changes=int(np.sum(s[1:] != s[:-1])))


# ------------------------------------------------------------------------------------------------ DOL targets + race
@njit(cache=True)
def targets_and_race(h, l, c, atr, ph, pl, R, max_age, dmax, H):
    """Nearest intact confirmed swing high above / low below close_t (0 < d <= dmax ATR, pivot age <= max_age) and
    the first-touch race over t+1..t+H. race: 1 = upper first, 0 = lower first, 2 = same bar, -1 = neither, -2 = no
    pair of targets."""
    m = len(c)
    up_lv = np.full(m, np.nan)
    dn_lv = np.full(m, np.nan)
    race = np.full(m, -2, np.int8)
    cap = 4096
    ah = np.empty(cap); ahi = np.empty(cap, np.int64); na = 0
    al = np.empty(cap); ali = np.empty(cap, np.int64); nb = 0
    for t in range(m):
        # add pivots confirmed at t
        i = t - R
        if i >= 0:
            if ph[i] and na < cap:
                ah[na] = h[i]; ahi[na] = i; na += 1
            if pl[i] and nb < cap:
                al[nb] = l[i]; ali[nb] = i; nb += 1
        # remove pools traded through by bar t (they are not intact for t's decision)
        j = 0
        for q in range(na):
            if h[t] > ah[q] and ahi[q] + R < t:
                continue
            if t - ahi[q] > max_age:
                continue
            ah[j] = ah[q]; ahi[j] = ahi[q]; j += 1
        na = j
        j = 0
        for q in range(nb):
            if l[t] < al[q] and ali[q] + R < t:
                continue
            if t - ali[q] > max_age:
                continue
            al[j] = al[q]; ali[j] = ali[q]; j += 1
        nb = j
        a = atr[t]
        if np.isnan(a) or a <= 0:
            continue
        bu = np.inf
        for q in range(na):
            d = ah[q] - c[t]
            if d > 0 and d <= dmax * a and ah[q] < bu:
                bu = ah[q]
        bd = -np.inf
        for q in range(nb):
            d = c[t] - al[q]
            if d > 0 and d <= dmax * a and al[q] > bd:
                bd = al[q]
        if bu == np.inf or bd == -np.inf:
            continue
        up_lv[t] = bu
        dn_lv[t] = bd
        if t + H >= m:
            continue
        r = -1
        for jj in range(t + 1, t + H + 1):
            hu = h[jj] >= bu
            hd = l[jj] <= bd
            if hu and hd:
                r = 2
                break
            if hu:
                r = 1
                break
            if hd:
                r = 0
                break
        race[t] = r
    return up_lv, dn_lv, race


def fwd_sign(c, H):
    y = np.full(len(c), 0, np.int8)
    y[:-H] = np.sign(c[H:] - c[:-H]).astype(np.int8)
    valid = np.zeros(len(c), bool)
    valid[:-H] = True
    return y, valid


def week_block(t_ms):
    return ((t_ms // MS_D) + 3) // 7


def day_block(t_ms):
    return (t_ms + 2 * MS_H) // MS_D


# ------------------------------------------------------------------------------------------------ sample frame
def build_frame(rid: str, chart_tf: str, rows: list, start=None, end=None, L=3, R=3, H_dir=(6, 12, 24),
                H_race=24, dmax=5.0, max_age=300, split=0.6, block="week") -> pd.DataFrame:
    """One row per chart bar with: chart bias, HTF rows (CONF/LEAK/DEV + candle dir), DIR outcomes, DOL race,
    segment label (IS / OOS / PURGE) and block id."""
    df = load(rid, chart_tf, start, end)
    sess = session_of(rid)
    h = df["high"].to_numpy(); l = df["low"].to_numpy(); c = df["close"].to_numpy(); t = df["time"].to_numpy()
    a = wilder_atr(h, l, c, 14)
    s, sh, sl, ph, pl = bias(h, l, c, L, R)
    out = pd.DataFrame({"time": t, "c": s, "atr": a, "close": c})
    meta = {"rid": rid, "tf": chart_tf, "n": len(df), "start": int(t[0]), "end": int(t[-1]),
            "chart_state_changes": int(np.sum(s[1:] != s[:-1]))}
    for name, htf in rows:
        r = htf_reads(df, htf, sess, L, R, chart_tf)
        for key in ("conf", "leak", "dev", "dconf", "dleak", "ddev"):
            out[f"{name}_{key}"] = r[key]
        meta[f"{name}_n"] = r["n_htf"]
        meta[f"{name}_state_changes"] = r["state_changes"]
    for H in H_dir:
        y, v = fwd_sign(c, H)
        out[f"y{H}"] = y
        out[f"v{H}"] = v
    up, dn, race = targets_and_race(h, l, c, a, ph, pl, R, max_age, dmax, H_race)
    out["d_up"] = (up - c) / a
    out["d_dn"] = (c - dn) / a
    out["race"] = race
    t_split = t[0] + split * (t[-1] - t[0])
    seg = np.where(t < t_split, "IS", "OOS").astype(object)
    # purge IS rows whose outcome window (max horizon) reaches the split
    hmax = max(max(H_dir), H_race)
    idx_first_oos = np.searchsorted(t, t_split)
    seg[max(0, idx_first_oos - hmax):idx_first_oos] = "PURGE"
    out["seg"] = seg
    out["blk"] = week_block(t) if block == "week" else day_block(t)
    out["rid"] = rid
    meta["t_split"] = int(t_split)
    return out, meta
