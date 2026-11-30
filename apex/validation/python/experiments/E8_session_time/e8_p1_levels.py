"""E8 Part 1: level reach and the level-type hierarchy, plus the "nearest pair reached first" race.
Pre-registered in E8_session_time.md A.2 (frozen; SHA-256 in out/prereg.sha256). Implementation notes that the
pre-registration left open are listed in IMPL_NOTES and reported in Part C of the report.

Level types (each side): PD, PW, PM, ASIA [20,24), LON [02,05), NYAM [09:30,12), NYPM [13:30,16), OR15, OR30 (first
15/30 min after the RTH open: 09:30 indices, 09:00 CL), ON [18:00, RTH open), SW (strict 5/5 pivot on the decision
TF). ET clock. Membership: 1-minute bar open in the window (exact) for 1m-derived decision TFs; bar-open membership
on native 1h bars (what a 1H chart computes). avail = max(nominal window end, close of the last member bar).

Decision TFs: 5m / 15m / 1h from 1m (aligned to 18:00 ET), native 1h (CME, BTC). 5m samples every 3rd bar.
Event: live level with d = |level - close_t| / ATR14_t in [0.25, 6]. Live = avail <= close_t, inside its life and
not traded through (strict) on any BASE bar (1m, or 1h for native data) from avail to the close of t.
Outcome: strict trade-through on decision bars t+1..t+H (H = 60 primary, 12 secondary).
Baseline p0: P(same-side forward excursion over H > d) among IS bars in the same stratum
(8 three-hour ET blocks x terciles of ln(ATR14/ATR100), IS cut points). Edge = y - p0.
Race: nearest live level above and below (both in the d band); which is traded first within H, at decision-bar
resolution; baseline = IS race surface P(up first | resolved; d_up, d_dn) on an 11 x 11 log-distance grid per ET
block, bilinear in log distance.
Split: first 60% of trading days IS, rest OOS; IS events whose window reaches the OOS start are purged; the first
ceil(H in days) + 1 OOS days are embargoed. Moving-block bootstrap over trading days (2,000 reps, seed 0, block =
ceil(H in days) + 1), per-day sums, ratio estimator; p from the bootstrap SE (normal approximation).
"""
import math
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e8data as D  # noqa: E402
from apexstats import atr as wilder_atr, holm, benjamini_hochberg, moving_block_bootstrap_indices  # noqa: E402

OUT = D.OUT
TYPES = ["PD", "PW", "PM", "ASIA", "LON", "NYAM", "NYPM", "OR15", "OR30", "ON", "SW"]
SES = ["ASIA", "LON", "NYAM", "NYPM"]
SESSIONS = {"ASIA": (1200, 1440), "LON": (120, 300), "NYAM": (570, 720), "NYPM": (810, 960)}
DMIN, DMAX = 0.25, 6.0
HS = (60, 12)
N_BOOT = 2000
GRID = np.exp(np.linspace(np.log(DMIN), np.log(DMAX), 11))
IMPL_NOTES = [
    "Baseline and race surface use ALL valid IS decision bars (not only the sampled ones).",
    "Coverage for PD/PW/PM = base bars present / (bars per day x weekdays in the period; BTC: x calendar days); "
    "bars per day 1380 (CME 1m), 23 (CME 1h), 24 (BTC 1h).",
    "'Next period' = the next trading day / week / month present in the data.",
    "Pivots whose 11-bar window contains a bad bar or a segment change are not used.",
    "Race: types at the nearest price are all credited (coincident levels share one race).",
    "Decision bar validity: t >= 150, t+H inside the data, same segment, no bad bar in t..t+H, ATR14 and ATR100 "
    "finite.",
    "P1a pass rule as read: >= 1 TF with Holm-adjusted OOS p < 0.05, the same sign with the raw OOS CI excluding 0 "
    "on >= 2 of 3 TFs, the IS edge of the same sign on those TFs, and the pooled CME 1m 5m OOS edge of the same sign.",
]


# ------------------------------------------------------------------------------------------------ utilities
def tmin(ts):
    return pd.to_datetime(ts).values.astype("datetime64[m]").astype(np.int64)


def sparse(a, fn, pad):
    n = len(a)
    K = max(1, int(math.floor(math.log2(max(n, 1)))) + 1)
    st = [a.copy()]
    for k in range(1, K):
        w = 1 << (k - 1)
        prev = st[-1]
        cur = np.full(n, pad)
        cur[:n - w] = fn(prev[:n - w], prev[w:])
        cur[n - (1 << k) + 1:] = pad  # blocks running past the end are invalid
        st.append(cur)
    return st


def first_cross(st, j0, L, above):
    """First index j >= j0 with x[j] > L (above) or x[j] < L (below); len(x) if none. Binary lifting on a sparse
    table of block maxima (above) / minima (below)."""
    n = len(st[0])
    pos = j0.astype(np.int64).copy()
    for k in range(len(st) - 1, -1, -1):
        ok = pos < n
        v = np.where(ok, st[k][np.minimum(pos, n - 1)], np.nan)
        jump = ok & ((v <= L) if above else (v >= L))
        pos = np.where(jump, pos + (1 << k), pos)
    return np.minimum(pos, n)


def range_extreme(st, fn, lo, hi):
    """fn over [lo, hi) (hi > lo)."""
    ln = hi - lo
    k = np.floor(np.log2(np.maximum(ln, 1))).astype(int)
    out = np.full(len(lo), np.nan)
    for kk in np.unique(k):
        m = k == kk
        out[m] = fn(st[kk][lo[m]], st[kk][hi[m] - (1 << kk)])
    return out


# ------------------------------------------------------------------------------------------------ data
def load(ds, tf):
    """Returns base (dict of arrays) and dec (DataFrame of decision bars) and info."""
    native = ds.endswith("_1h")
    sym = ds.replace("_1h", "")
    if native:
        b = D.load_1h_native(sym)
        btf = 60
        dec = b.copy()
    else:
        b = D.load_1m(sym)
        btf = 1
        dec = D.resample(b, tf, anchor="et18")
    is_btc = sym == "BTC"
    base = dict(t=tmin(b.ts_utc), high=b.high.values.astype(float), low=b.low.values.astype(float),
                et=pd.to_datetime(b.ts_et), tday=pd.to_datetime(b.tday).values.astype("datetime64[D]"),
                tf=btf)
    base["etm"] = (base["et"].dt.hour * 60 + base["et"].dt.minute).values
    dec = dec.reset_index(drop=True)
    dec["t"] = tmin(dec.ts_utc)
    dec["tc"] = dec.t + tf
    dec["tday"] = pd.to_datetime(dec.tday).values.astype("datetime64[D]")
    info = dict(ds=ds, sym=sym, tf=tf, native=native, btc=is_btc,
                per_day=(24 if is_btc else 23) if native else 1380, rth=D.RTH_OPEN.get(sym, None))
    return base, dec, info


def period_keys(tday, btc):
    td = pd.DatetimeIndex(tday)
    wk = (td - pd.to_timedelta(td.weekday, unit="D")).values.astype("datetime64[D]")
    mo = td.values.astype("datetime64[M]")
    return wk, mo


def _next_map(keys_sorted_unique):
    return {k: (keys_sorted_unique[i + 1] if i + 1 < len(keys_sorted_unique) else None)
            for i, k in enumerate(keys_sorted_unique)}


def _idx_range(dec_keys, key):
    """first and last decision index with dec_keys == key (dec_keys non-decreasing)."""
    lo = np.searchsorted(dec_keys, key, "left")
    hi = np.searchsorted(dec_keys, key, "right") - 1
    return lo, hi


# ------------------------------------------------------------------------------------------------ levels
def build_instances(base, dec, info):
    """Every level instance: type, side (+1 high / -1 low), price, avail (UTC minute), eligible decision-index range
    [e_lo, e_hi]. Trade-through and live range are added later."""
    rows = []
    bt, bh, bl = base["t"], base["high"], base["low"]
    btf = base["tf"]
    tday = base["tday"]
    btc = info["btc"]
    wk, mo = period_keys(tday, btc)
    dtd = dec.tday.values
    dwk, dmo = period_keys(dtd, btc)

    def add_group(typ, key, mask, expected, elig_fn, nominal_end=None):
        if mask is not None:
            idx = np.flatnonzero(mask)
        else:
            idx = np.arange(len(bt))
        if len(idx) == 0:
            return
        k = key[idx]
        g = pd.DataFrame({"k": k, "h": bh[idx], "l": bl[idx], "tc": bt[idx] + btf, "et": base["et"].values[idx]})
        agg = g.groupby("k").agg(h=("h", "max"), l=("l", "min"), n=("h", "size"), last=("tc", "max"),
                                 et_last=("et", "max"))
        exp = expected(agg.index.values) if callable(expected) else expected
        agg = agg[agg.n >= 0.6 * exp]
        for kk, r in agg.iterrows():
            el = elig_fn(kk)
            if el is None:
                continue
            avail = r["last"]
            if nominal_end is not None:
                ne = nominal_end(r["et_last"])
                if ne is not None:
                    avail = max(avail, ne)
            rows.append((typ, 1, r.h, avail, el[0], el[1]))
            rows.append((typ, -1, r.l, avail, el[0], el[1]))

    udays = np.unique(dtd)
    nxt_day = _next_map(list(udays))
    uwk = np.unique(dwk)
    nxt_wk = _next_map(list(uwk))
    umo = np.unique(dmo)
    nxt_mo = _next_map(list(umo))
    # decision keys must be non-decreasing for _idx_range
    assert (np.diff(dtd.astype(np.int64)) >= 0).all()

    def elig_next(nm, dkeys):
        def f(k):
            n = nm.get(k)
            if n is None:
                return None
            lo, hi = _idx_range(dkeys, n)
            return (lo, hi) if hi >= lo else None
        return f

    per_day = info["per_day"]

    def n_weekdays(keys, kind):
        out = []
        for k in keys:
            if kind == "W":
                days = 7 if btc else 5
            else:
                k = np.datetime64(k, "M")
                d0 = k.astype("datetime64[D]")
                d1 = (k + 1).astype("datetime64[D]")
                days = int((d1 - d0).astype(int)) if btc else int(np.busday_count(d0, d1))
            out.append(days * per_day)
        return np.array(out, float)

    add_group("PD", tday, None, per_day, elig_next(nxt_day, dtd))
    add_group("PW", wk, None, lambda ks: n_weekdays(ks, "W"), elig_next(nxt_wk, dwk))
    add_group("PM", mo, None, lambda ks: n_weekdays(ks, "M"), elig_next(nxt_mo, dmo))

    def elig_sess(k):
        n = nxt_day.get(k)
        lo, _ = _idx_range(dtd, k)
        last = n if n is not None else k
        _, hi = _idx_range(dtd, last)
        return (lo, hi) if hi >= lo else None

    etm = base["etm"]

    def nominal(e_min):
        def f(et_last):
            d = pd.Timestamp(et_last).normalize() + pd.Timedelta(minutes=int(e_min))
            try:
                u = pd.DatetimeIndex([d]).tz_localize("America/New_York", ambiguous="NaT",
                                                      nonexistent="shift_forward").tz_convert("UTC").tz_localize(None)
            except Exception:
                return None
            if pd.isna(u[0]):
                return None
            return int(u.values.astype("datetime64[m]").astype(np.int64)[0])
        return f

    def expected_bars(s, e):
        if btf == 1:
            return e - s
        return len([m for m in range(0, 1440, 60) if s <= m < e])  # hour starts inside the window

    for nm, (s, e) in SESSIONS.items():
        add_group(nm, tday, (etm >= s) & (etm < e), expected_bars(s, e), elig_sess, nominal(e))
    if not btc:
        rth = info["rth"]
        # ON: [18:00 of the previous calendar day, RTH open) inside the trading day
        on_mask = (etm >= 1080) | (etm < rth)
        exp_on = (rth + 360) if btf == 1 else (len([m for m in range(1080, 1440, 60)]) +
                                               len([m for m in range(0, rth, 60)]))
        add_group("ON", tday, on_mask, exp_on, elig_sess, nominal(rth))
        if btf == 1:
            add_group("OR15", tday, (etm >= rth) & (etm < rth + 15), 15, elig_sess, nominal(rth + 15))
            add_group("OR30", tday, (etm >= rth) & (etm < rth + 30), 30, elig_sess, nominal(rth + 30))
    L = pd.DataFrame(rows, columns=["type", "side", "price", "avail", "e_lo", "e_hi"])
    # swings on the decision TF: strict 5/5
    h, l = dec.high.values.astype(float), dec.low.values.astype(float)
    n = len(dec)
    K = 5
    isph = np.zeros(n, bool)
    ispl = np.zeros(n, bool)
    ph = np.ones(n - 2 * K, bool)
    pl = np.ones(n - 2 * K, bool)
    c = h[K:n - K]
    cl = l[K:n - K]
    for k in range(1, K + 1):
        ph &= (c > h[K - k:n - K - k]) & (c > h[K + k:n - K + k])
        pl &= (cl < l[K - k:n - K - k]) & (cl < l[K + k:n - K + k])
    isph[K:n - K] = ph
    ispl[K:n - K] = pl
    bad = dec.bad.values.astype(int)
    seg = dec.seg.values
    cb = np.r_[0, np.cumsum(bad)]
    sw = []
    for arr, side, px in ((isph, 1, h), (ispl, -1, l)):
        p = np.flatnonzero(arr)
        okp = (cb[np.minimum(p + K + 1, n)] - cb[p - K] == 0) & (seg[p - K] == seg[np.minimum(p + K, n - 1)])
        p = p[okp]
        sw.append(pd.DataFrame({"type": "SW", "side": side, "price": px[p], "avail": dec.tc.values[p + K],
                                "e_lo": p + K, "e_hi": np.minimum(p + 500, n - 1)}))
    L = pd.concat([L] + sw, ignore_index=True)
    return L


def live_ranges(L, base, dec):
    """Adds a_idx (first decision bar whose close >= avail), dt_idx (decision bar of the first base-bar
    trade-through after avail; len(dec) if never) and the live range [lo, hi]."""
    bt = base["t"]
    j0 = np.searchsorted(bt, L.avail.values, "left")
    stH = sparse(base["high"], np.fmax, np.inf)
    stL = sparse(base["low"], np.fmin, -np.inf)
    jh = np.full(len(L), len(bt))
    up = L.side.values == 1
    pr = L.price.values
    jh[up] = first_cross(stH, j0[up], pr[up], True)
    jh[~up] = first_cross(stL, j0[~up], pr[~up], False)
    dt = dec.t.values
    tc = dec.tc.values
    a_idx = np.searchsorted(tc, L.avail.values, "left")
    tt = np.where(jh < len(bt), bt[np.minimum(jh, len(bt) - 1)], np.iinfo(np.int64).max)
    dt_idx = np.where(jh < len(bt), np.searchsorted(dt, tt, "right") - 1, len(dec))
    L = L.copy()
    L["a_idx"] = a_idx
    L["dt_idx"] = dt_idx
    L["lo"] = np.maximum(L.e_lo.values, a_idx)
    L["hi"] = np.minimum(L.e_hi.values, dt_idx - 1)
    return L[L.hi >= L.lo].reset_index(drop=True)


# ------------------------------------------------------------------------------------------------ per-H machinery
def decision_frame(dec, H, info):
    h, l, c = (dec[k].values.astype(float) for k in ("high", "low", "close"))
    a14 = wilder_atr(h, l, c, 14)
    a100 = wilder_atr(h, l, c, 100)
    n = len(dec)
    bad = dec.bad.values.astype(int)
    cb = np.r_[0, np.cumsum(bad)]
    seg = dec.seg.values
    i = np.arange(n)
    j = np.minimum(i + H, n - 1)
    valid = (i >= 150) & (i + H < n) & (seg[j] == seg) & (cb[j + 1] - cb[i] == 0) & np.isfinite(a14) & \
        np.isfinite(a100) & (a14 > 0)
    lvr = np.log(a14 / a100)
    blk = (pd.to_datetime(dec.ts_et).dt.hour.values // 3).astype(int)
    # split by trading day
    days = np.unique(dec.tday.values)
    n_is = int(round(0.6 * len(days)))
    oos_start_day = days[n_is]
    hdays = H * info["tf"] / 1440.0
    emb = int(math.ceil(hdays)) + 1
    emb_days = days[n_is:n_is + emb]
    oos_t0 = dec.t.values[np.searchsorted(dec.tday.values, oos_start_day, "left")]
    tc = dec.tc.values
    is_ = (dec.tday.values < oos_start_day) & (tc[j] <= oos_t0)
    oos = (dec.tday.values >= oos_start_day) & ~np.isin(dec.tday.values, emb_days)
    split = np.where(is_, "IS", np.where(oos, "OOS", ""))
    # forward excursions
    from numpy.lib.stride_tricks import sliding_window_view as swv
    hh = np.r_[h, np.full(H, np.nan)]
    ll = np.r_[l, np.full(H, np.nan)]
    fwdH = swv(hh[1:], H)[:n]
    fwdL = swv(ll[1:], H)[:n]
    u_up = (np.nanmax(np.where(np.isfinite(fwdH), fwdH, -np.inf), axis=1) - c) / a14
    u_dn = (c - np.nanmin(np.where(np.isfinite(fwdL), fwdL, np.inf), axis=1)) / a14
    return dict(a14=a14, lvr=lvr, blk=blk, valid=valid, split=split, u_up=u_up, u_dn=u_dn, block_days=emb,
                fwdH=fwdH, fwdL=fwdL, close=c, n_is_days=n_is, n_days=len(days), oos_start=oos_start_day)


def reach_baseline(F):
    m = F["valid"] & (F["split"] == "IS")
    cuts = np.nanpercentile(F["lvr"][m], [100 / 3, 200 / 3])
    terc = np.digitize(F["lvr"], cuts)
    strat = F["blk"] * 3 + terc
    tabs = {}
    for s in range(24):
        ms = m & (strat == s)
        tabs[s] = (np.sort(F["u_up"][ms]), np.sort(F["u_dn"][ms]))
    return strat, tabs, cuts


def p0_of(strat_t, side, d, tabs):
    out = np.full(len(d), np.nan)
    for s in np.unique(strat_t):
        m = strat_t == s
        up, dn = tabs[s]
        for sd, arr in ((1, up), (-1, dn)):
            mm = m & (side == sd)
            if mm.any() and len(arr):
                out[mm] = 1.0 - np.searchsorted(arr, d[mm], "right") / len(arr)
    return out


def race_surface(F, H):
    """P(up first | resolved; du_i, dd_j) per ET block from IS valid bars (decision-bar resolution)."""
    m = np.flatnonzero(F["valid"] & (F["split"] == "IS"))
    c = F["close"][m]
    a = F["a14"][m]
    cmH = np.maximum.accumulate(F["fwdH"][m], axis=1)
    cmL = np.minimum.accumulate(F["fwdL"][m], axis=1)
    G = len(GRID)
    Tu = np.full((len(m), G), H + 1)
    Td = np.full((len(m), G), H + 1)
    for gi, g in enumerate(GRID):
        hit = cmH > (c + g * a)[:, None]
        Tu[:, gi] = np.where(hit.any(1), hit.argmax(1) + 1, H + 1)
        hit = cmL < (c - g * a)[:, None]
        Td[:, gi] = np.where(hit.any(1), hit.argmax(1) + 1, H + 1)
    blk = F["blk"][m]
    S = np.full((8, G, G), np.nan)
    Sall = np.zeros((G, G))
    Rall = np.zeros((G, G))
    for b in range(8):
        mb = blk == b
        if mb.sum() < 50:
            continue
        tu = Tu[mb][:, :, None]
        td = Td[mb][:, None, :]
        upf = ((tu < td) & (tu <= H)).sum(0)
        res = (((tu < td) & (tu <= H)) | ((td < tu) & (td <= H))).sum(0)
        S[b] = np.where(res > 0, upf / np.maximum(res, 1), np.nan)
        Sall += upf
        Rall += res
    pooled = np.where(Rall > 0, Sall / np.maximum(Rall, 1), 0.5)
    for b in range(8):
        S[b] = np.where(np.isfinite(S[b]), S[b], pooled)
    return S


def interp_surface(S, blk, du, dd):
    lg = np.log(GRID)
    x = np.clip(np.log(du), lg[0], lg[-1])
    y = np.clip(np.log(dd), lg[0], lg[-1])
    i = np.clip(np.searchsorted(lg, x, "right") - 1, 0, len(lg) - 2)
    j = np.clip(np.searchsorted(lg, y, "right") - 1, 0, len(lg) - 2)
    fx = (x - lg[i]) / (lg[i + 1] - lg[i])
    fy = (y - lg[j]) / (lg[j + 1] - lg[j])
    s = S[blk]
    r = np.arange(len(blk))
    return ((1 - fx) * (1 - fy) * s[r, i, j] + fx * (1 - fy) * s[r, i + 1, j] + (1 - fx) * fy * s[r, i, j + 1] +
            fx * fy * s[r, i + 1, j + 1])


def expand(L, step):
    lens = (L.hi.values - L.lo.values + 1).astype(np.int64)
    rep = np.repeat(np.arange(len(L)), lens)
    off = np.arange(lens.sum()) - np.repeat(np.cumsum(lens) - lens, lens)
    t = L.lo.values[rep] + off
    keep = (t % step) == 0
    return rep[keep], t[keep]


def events_for(L, dec, F, H, step, strat, tabs, S):
    rep, t = expand(L, step)
    ok = F["valid"][t] & (F["split"][t] != "")
    rep, t = rep[ok], t[ok]
    side = L.side.values[rep]
    pr = L.price.values[rep]
    c = F["close"][t]
    d = side * (pr - c) / F["a14"][t]
    ok = (d >= DMIN) & (d <= DMAX)
    rep, t, side, d = rep[ok], t[ok], side[ok], d[ok]
    dti = L.dt_idx.values[rep]
    y = (dti <= t + H).astype(np.int8)
    p0 = p0_of(strat[t], side, d, tabs)
    E = pd.DataFrame({"type": L.type.values[rep], "side": side.astype(np.int8), "t": t, "d": d, "y": y, "p0": p0,
                      "price": L.price.values[rep], "dti": dti,
                      "day": dec.tday.values[t], "split": F["split"][t]})
    E["edge"] = E.y - E.p0
    # race: nearest above and below per decision bar
    R = None
    if len(E):
        E = E.sort_values(["t", "side", "d"]).reset_index(drop=True)
        first = E.groupby(["t", "side"]).d.transform("min")
        nn = E[np.isclose(E.d, first, rtol=0, atol=1e-12)]
        g = nn.groupby(["t", "side"]).agg(d=("d", "first"), dti=("dti", "first"),
                                          types=("type", lambda x: "|".join(sorted(set(x)))))
        g = g.reset_index()
        up = g[g.side == 1].set_index("t")
        dn = g[g.side == -1].set_index("t")
        j = up.join(dn, lsuffix="_u", rsuffix="_d", how="inner")
        if len(j):
            tt = j.index.values
            du, dd = j.d_u.values, j.d_d.values
            tu, td = j.dti_u.values, j.dti_d.values
            upf = (tu < td) & (tu <= tt + H)
            dnf = (td < tu) & (td <= tt + H)
            tie = (tu == td) & (tu <= tt + H)
            res = np.where(upf, "up", np.where(dnf, "dn", np.where(tie, "tie", "unres")))
            pu = interp_surface(S, F["blk"][tt], du, dd)
            R = pd.DataFrame({"t": tt, "day": dec.tday.values[tt], "split": F["split"][tt], "d_up": du, "d_dn": dd,
                              "types_up": j.types_u.values, "types_dn": j.types_d.values, "res": res, "p_up": pu})
    return E, R


# ------------------------------------------------------------------------------------------------ statistics
def boot_cells(frames, value, count_col=None, keys=("type",), block=2, seed=0):
    """frames: DataFrame with day, value and key columns (already filtered to one split and one dataset group).
    Ratio mean per key with a moving-block bootstrap over the sorted union of days. Returns (stats, boot matrix)."""
    days = np.array(sorted(frames.day.unique()))
    if len(days) < 5:
        return pd.DataFrame(), None, None
    di = np.searchsorted(days, frames.day.values)
    kv = frames[list(keys)].astype(str).agg("|".join, axis=1) if len(keys) > 1 else frames[keys[0]].astype(str)
    cats = sorted(kv.unique())
    ci = pd.Categorical(kv, categories=cats).codes
    nd, nk = len(days), len(cats)
    Sm = np.zeros((nd, nk))
    Cn = np.zeros((nd, nk))
    np.add.at(Sm, (di, ci), frames[value].values)
    np.add.at(Cn, (di, ci), 1.0)
    idx = moving_block_bootstrap_indices(nd, block, N_BOOT, rng=seed)
    Bs = Sm[idx].sum(1)
    Bc = Cn[idx].sum(1)
    est = Sm.sum(0) / np.maximum(Cn.sum(0), 1)
    bm = Bs / np.maximum(Bc, 1)
    se = bm.std(0, ddof=1)
    from scipy.stats import norm
    p = np.where(se > 0, 2 * (1 - norm.cdf(np.abs(est) / np.where(se > 0, se, 1))), np.nan)
    out = pd.DataFrame({"key": cats, "n": Cn.sum(0).astype(int), "est": est, "se": se,
                        "lo": np.percentile(bm, 2.5, axis=0), "hi": np.percentile(bm, 97.5, axis=0), "p": p,
                        "days": (Cn > 0).sum(0)})
    return out, bm, cats


# ------------------------------------------------------------------------------------------------ main
DATASETS_1M = ["NQL", "ES", "NQ", "YM", "RTY", "CL"]
DATASETS_1H = ["ES_1h", "NQ_1h", "YM_1h", "RTY_1h", "CL_1h", "BTC_1h"]


def run_one(ds, tf):
    t0 = time.time()
    base, dec, info = load(ds, tf)
    L = build_instances(base, dec, info)
    L = live_ranges(L, base, dec)
    step = 3 if tf == 5 else 1
    allE, allR, meta = [], [], []
    for H in HS:
        F = decision_frame(dec, H, info)
        strat, tabs, cuts = reach_baseline(F)
        S = race_surface(F, H)
        E, R = events_for(L, dec, F, H, step, strat, tabs, S)
        for X in (E, R):
            if X is not None:
                X["ds"] = ds
                X["tf"] = tf
                X["H"] = H
        allE.append(E)
        if R is not None:
            allR.append(R)
        meta.append(dict(ds=ds, tf=tf, H=H, n_dec=len(dec), n_valid=int(F["valid"].sum()),
                         n_is_days=F["n_is_days"], n_days=F["n_days"], oos_start=str(F["oos_start"])[:10],
                         block=F["block_days"], n_inst=len(L), lvr_cuts=cuts.round(4).tolist(),
                         events=len(E), races=0 if R is None else len(R)))
    print(f"{ds} tf={tf}: instances {len(L)}, events {[len(e) for e in allE]}, {time.time() - t0:.0f}s", flush=True)
    return pd.concat(allE, ignore_index=True), (pd.concat(allR, ignore_index=True) if allR else None), meta


def main():
    jobs = [(d, tf) for d in DATASETS_1M for tf in (5, 15, 60)] + [(d, 60) for d in DATASETS_1H]
    if len(sys.argv) > 1 and sys.argv[1] != "all":
        jobs = [j for j in jobs if j[0] in sys.argv[1].split(",")]
    EE, RR, MM = [], [], []
    for ds, tf in jobs:
        E, R, M = run_one(ds, tf)
        E.to_parquet(os.path.join(OUT, f"p1_events_{ds}_{tf}.parquet"))
        if R is not None:
            R.to_parquet(os.path.join(OUT, f"p1_races_{ds}_{tf}.parquet"))
        MM += M
    pd.DataFrame(MM).to_csv(os.path.join(OUT, "p1_meta.csv"), index=False)


if __name__ == "__main__":
    main()
