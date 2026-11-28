"""E15 causal feature, liquidity-map and label engine (pre-registration A3-A5).

Every feature at index t uses bars <= t only. Pivots are used from their confirmation bar (i + 5). HTF values come
from the last completed HTF bar before the current one. Labels look forward and are built separately (build_rows).
"""
import numpy as np
import pandas as pd
from numba import njit
from scipy.stats import norm

PIV = 5          # swing pivot L = R (engine pivLen)
LIFE = 500       # level / FVG life in bars
FVG_MIN = 0.15   # engine fvgMin (ATR)
WARM = 600


# ----------------------------------------------------------------------------------------------- basic series
def rma(x, n):
    out = np.full(len(x), np.nan)
    a = 1.0 / n
    s = np.nan
    cnt = 0
    acc = 0.0
    for i in range(len(x)):
        xi = x[i]
        if np.isnan(xi):
            out[i] = s
            continue
        if np.isnan(s):
            acc += xi
            cnt += 1
            if cnt == n:
                s = acc / n
        else:
            s = a * xi + (1 - a) * s
        out[i] = s
    return out


_rma = njit(cache=True)(rma)


def rma(x, n):  # noqa: F811
    return _rma(np.asarray(x, dtype=np.float64), n)


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().values


def nrm(x, w=500):
    """E9 n(x): clip(x / sqrt(SMA(x^2, w)), -3, 3); causal."""
    s = pd.Series(x)
    den = np.sqrt((s ** 2).rolling(w, min_periods=100).mean()).values
    with np.errstate(invalid="ignore", divide="ignore"):
        r = np.asarray(x, float) / den
    return np.clip(r, -3, 3)


def rolling_tstat(c, w):
    s = pd.Series(c)
    idx = pd.Series(np.arange(len(c), dtype=float))
    mx = idx.rolling(w).mean()
    my = s.rolling(w).mean()
    sxy = (idx * s).rolling(w).mean() - mx * my
    sxx = (idx ** 2).rolling(w).mean() - mx ** 2
    syy = (s ** 2).rolling(w).mean() - my ** 2
    b = sxy / sxx
    resid = (syy - b * sxy).clip(lower=1e-18) * w / (w - 2)
    se = np.sqrt(resid / (w * sxx))
    return (b / se).values


@njit(cache=True)
def pivots(h, l, p):
    """Confirmed pivot flags at the PIVOT bar i (usable from i + p). High: H_i > max(H_{i-p..i-1}) and
    H_i >= max(H_{i+1..i+p})."""
    n = len(h)
    ph = np.zeros(n, np.bool_)
    pl = np.zeros(n, np.bool_)
    for i in range(p, n - p):
        ok = True
        for j in range(i - p, i):
            if h[j] >= h[i]:
                ok = False
                break
        if ok:
            for j in range(i + 1, i + p + 1):
                if h[j] > h[i]:
                    ok = False
                    break
        ph[i] = ok
        ok = True
        for j in range(i - p, i):
            if l[j] <= l[i]:
                ok = False
                break
        if ok:
            for j in range(i + 1, i + p + 1):
                if l[j] < l[i]:
                    ok = False
                    break
        pl[i] = ok
    return ph, pl


@njit(cache=True)
def structure(c, h, l, ph, pl, p):
    """E2 A2 structure state with pivots usable from i + p. Returns state, bars since last break, choch flag,
    last confirmed swing high / low prices."""
    n = len(c)
    st = np.zeros(n)
    age = np.full(n, np.nan)
    choch = np.zeros(n)
    lsh = np.full(n, np.nan)
    lsl = np.full(n, np.nan)
    sh = np.nan
    sl = np.nan
    shb = True
    slb = True
    state = 0
    last_brk = -1
    lastch = 0.0
    for t in range(n):
        i = t - p
        if i >= 0:
            if ph[i]:
                sh = h[i]
                shb = False
            if pl[i]:
                sl = l[i]
                slb = False
        if (not shb) and c[t] > sh:
            lastch = 1.0 if state == -1 else 0.0
            state = 1
            shb = True
            last_brk = t
        elif (not slb) and c[t] < sl:
            lastch = 1.0 if state == 1 else 0.0
            state = -1
            slb = True
            last_brk = t
        st[t] = state
        choch[t] = lastch
        if last_brk >= 0:
            age[t] = t - last_brk
        lsh[t] = sh
        lsl[t] = sl
    return st, age, choch, lsh, lsl


@njit(cache=True)
def liq_engine(o, h, l, c, atr, ph, pl, p, tick, pdh, pdl, pwh, pwl, dayid, wkid, life, fvg_min):
    """Untaken liquidity map and FVG tracker. At each bar t (after removing what bar t traded through):
    candidates for target (a): 0 PDH, 1 PDL, 2 nearest swing high above, 3 nearest swing low below;
    per candidate: price, usable-since bar, path_stack, path_fvg, distance to nearest opposite untaken level.
    Generic: d_up/d_dn (PDH, PWH, swings), nlev within 3 ATR, nearest untouched FVG distances, FVG counts, sweep."""
    n = len(c)
    MAXS = 4096
    sw_px = np.zeros(MAXS)
    sw_av = np.zeros(MAXS, np.int64)
    sw_hi = np.zeros(MAXS, np.bool_)
    sw_on = np.zeros(MAXS, np.bool_)
    ns = 0
    fv_near = np.zeros(MAXS)
    fv_born = np.zeros(MAXS, np.int64)
    fv_bull = np.zeros(MAXS, np.bool_)
    fv_on = np.zeros(MAXS, np.bool_)
    fv_size = np.zeros(MAXS)
    nf = 0
    cand_px = np.full((n, 4), np.nan)
    cand_av = np.full((n, 4), -1, np.int64)
    cand_stack = np.zeros((n, 4))
    cand_pfvg = np.zeros((n, 4))
    cand_dopp = np.full((n, 4), np.nan)
    up_px = np.full(n, np.nan)
    dn_px = np.full(n, np.nan)
    nlev_up3 = np.zeros(n)
    nlev_dn3 = np.zeros(n)
    fvg_up = np.full(n, np.nan)
    fvg_dn = np.full(n, np.nan)
    fvg_net20 = np.zeros(n)
    fvg_last = np.zeros(n)
    sweep = np.zeros(n)
    # sweep event memory: (bar, level, side) of levels taken in the last 3 bars
    ev_bar = np.full(64, -100, np.int64)
    ev_lvl = np.zeros(64)
    ev_hi = np.zeros(64, np.bool_)
    ne = 0
    # PD/PW taken flags reset when the level value changes
    pdh_taken = True
    pdl_taken = True
    pwh_taken = True
    pwl_taken = True
    pdh_av = -1
    pdl_av = -1
    pwh_av = -1
    pwl_av = -1
    last_fvg_bar = -1000
    last_fvg_val = 0.0
    born_bull = np.zeros(n)
    born_bear = np.zeros(n)
    eps = tick * 1e-6
    for t in range(n):
        # --- new key levels (become usable at the first bar of the new day / week)
        if t == 0 or dayid[t] != dayid[t - 1]:
            pdh_taken = np.isnan(pdh[t])
            pdl_taken = np.isnan(pdl[t])
            pdh_av = t
            pdl_av = t
        if t == 0 or wkid[t] != wkid[t - 1]:
            pwh_taken = np.isnan(pwh[t])
            pwl_taken = np.isnan(pwl[t])
            pwh_av = t
            pwl_av = t
        # --- new swings usable at t (pivot bar t - p)
        i = t - p
        if i >= 0:
            if ph[i] and ns < MAXS:
                sw_px[ns] = h[i]; sw_av[ns] = t; sw_hi[ns] = True; sw_on[ns] = True; ns += 1
            if pl[i] and ns < MAXS:
                sw_px[ns] = l[i]; sw_av[ns] = t; sw_hi[ns] = False; sw_on[ns] = True; ns += 1
        # --- removals by bar t (levels usable before t can be taken by bar t; a level usable at t is checked from t+1)
        if not pdh_taken and pdh_av <= t and h[t] >= pdh[t] + tick - eps:
            pdh_taken = True
            if ne < 64:
                ev_bar[ne] = t; ev_lvl[ne] = pdh[t]; ev_hi[ne] = True; ne += 1
        if not pdl_taken and pdl_av <= t and l[t] <= pdl[t] - tick + eps:
            pdl_taken = True
            if ne < 64:
                ev_bar[ne] = t; ev_lvl[ne] = pdl[t]; ev_hi[ne] = False; ne += 1
        if not pwh_taken and pwh_av <= t and h[t] >= pwh[t] + tick - eps:
            pwh_taken = True
            if ne < 64:
                ev_bar[ne] = t; ev_lvl[ne] = pwh[t]; ev_hi[ne] = True; ne += 1
        if not pwl_taken and pwl_av <= t and l[t] <= pwl[t] - tick + eps:
            pwl_taken = True
            if ne < 64:
                ev_bar[ne] = t; ev_lvl[ne] = pwl[t]; ev_hi[ne] = False; ne += 1
        k = 0
        for j in range(ns):
            if not sw_on[j]:
                continue
            if t - sw_av[j] > life:
                continue
            if sw_av[j] < t:
                if sw_hi[j] and h[t] >= sw_px[j] + tick - eps:
                    sw_on[j] = False
                    if ne < 64:
                        ev_bar[ne] = t; ev_lvl[ne] = sw_px[j]; ev_hi[ne] = True; ne += 1
                    continue
                if (not sw_hi[j]) and l[t] <= sw_px[j] - tick + eps:
                    sw_on[j] = False
                    if ne < 64:
                        ev_bar[ne] = t; ev_lvl[ne] = sw_px[j]; ev_hi[ne] = False; ne += 1
                    continue
            # compact
            sw_px[k] = sw_px[j]; sw_av[k] = sw_av[j]; sw_hi[k] = sw_hi[j]; sw_on[k] = True; k += 1
        ns = k
        # --- FVGs: touch removal, then new FVG at t
        k = 0
        for j in range(nf):
            if not fv_on[j] or t - fv_born[j] > life:
                continue
            if fv_born[j] < t:
                if fv_bull[j] and l[t] <= fv_near[j]:
                    continue
                if (not fv_bull[j]) and h[t] >= fv_near[j]:
                    continue
            fv_near[k] = fv_near[j]; fv_born[k] = fv_born[j]; fv_bull[k] = fv_bull[j]; fv_size[k] = fv_size[j]
            fv_on[k] = True; k += 1
        nf = k
        a = atr[t]
        if t >= 2 and not np.isnan(a) and a > 0:
            if l[t] > h[t - 2] and l[t] - h[t - 2] >= fvg_min * a and nf < MAXS:
                fv_near[nf] = l[t]; fv_born[nf] = t; fv_bull[nf] = True; fv_size[nf] = (l[t] - h[t - 2]) / a
                fv_on[nf] = True; nf += 1
                born_bull[t] = 1.0
                last_fvg_bar = t; last_fvg_val = (l[t] - h[t - 2]) / a
            if h[t] < l[t - 2] and l[t - 2] - h[t] >= fvg_min * a and nf < MAXS:
                fv_near[nf] = h[t]; fv_born[nf] = t; fv_bull[nf] = False; fv_size[nf] = (l[t - 2] - h[t]) / a
                fv_on[nf] = True; nf += 1
                born_bear[t] = 1.0
                last_fvg_bar = t; last_fvg_val = -(l[t - 2] - h[t]) / a
        if np.isnan(a) or a <= 0:
            continue
        ct = c[t]
        # --- gather untaken levels (price, kind: 0 PD, 1 PW, 2 swing)
        # above
        best_up = np.inf
        best_dn = -np.inf
        nu3 = 0
        nd3 = 0
        sw_up = np.inf
        sw_up_av = -1
        sw_dn = -np.inf
        sw_dn_av = -1
        for j in range(ns):
            if t - sw_av[j] > life:
                continue
            px = sw_px[j]
            if sw_hi[j] and px > ct:
                if px < sw_up:
                    sw_up = px; sw_up_av = sw_av[j]
                if px - ct <= 3 * a:
                    nu3 += 1
            elif (not sw_hi[j]) and px < ct:
                if px > sw_dn:
                    sw_dn = px; sw_dn_av = sw_av[j]
                if ct - px <= 3 * a:
                    nd3 += 1
        best_up = sw_up
        best_dn = sw_dn
        if not pdh_taken and pdh[t] > ct:
            if pdh[t] < best_up:
                best_up = pdh[t]
            if pdh[t] - ct <= 3 * a:
                nu3 += 1
        if not pwh_taken and pwh[t] > ct:
            if pwh[t] < best_up:
                best_up = pwh[t]
            if pwh[t] - ct <= 3 * a:
                nu3 += 1
        if not pdl_taken and pdl[t] < ct:
            if pdl[t] > best_dn:
                best_dn = pdl[t]
            if ct - pdl[t] <= 3 * a:
                nd3 += 1
        if not pwl_taken and pwl[t] < ct:
            if pwl[t] > best_dn:
                best_dn = pwl[t]
            if ct - pwl[t] <= 3 * a:
                nd3 += 1
        if best_up < np.inf:
            up_px[t] = best_up
        if best_dn > -np.inf:
            dn_px[t] = best_dn
        nlev_up3[t] = nu3
        nlev_dn3[t] = nd3
        # FVG nearest
        bu = np.inf
        bd = -np.inf
        for j in range(nf):
            if fv_bull[j]:
                if fv_near[j] > bd:
                    bd = fv_near[j]
            else:
                if fv_near[j] < bu:
                    bu = fv_near[j]
        if bu < np.inf:
            fvg_up[t] = (bu - ct) / a
        if bd > -np.inf:
            fvg_dn[t] = (ct - bd) / a
        if t - last_fvg_bar < 20:
            fvg_last[t] = last_fvg_val
        # sweep: levels taken in bars t-2..t with the close back inside
        sp = 0.0
        sn = 0.0
        k = 0
        for j in range(ne):
            if ev_bar[j] < t - 2:
                continue
            ev_bar[k] = ev_bar[j]; ev_lvl[k] = ev_lvl[j]; ev_hi[k] = ev_hi[j]; k += 1
        ne = k
        for j in range(ne):
            b0 = ev_bar[j]
            if ev_hi[j]:
                if ct < ev_lvl[j]:
                    mx = h[b0]
                    for q in range(b0, t + 1):
                        if h[q] > mx:
                            mx = h[q]
                    m = (mx - ev_lvl[j]) / a
                    if m > sn:
                        sn = m
            else:
                if ct > ev_lvl[j]:
                    mn = l[b0]
                    for q in range(b0, t + 1):
                        if l[q] < mn:
                            mn = l[q]
                    m = (ev_lvl[j] - mn) / a
                    if m > sp:
                        sp = m
        sweep[t] = sp - sn
        # --- candidates for target (a)
        cps = np.array([pdh[t] if (not pdh_taken and pdh[t] > ct) else np.nan,
                        pdl[t] if (not pdl_taken and pdl[t] < ct) else np.nan,
                        sw_up if sw_up < np.inf else np.nan,
                        sw_dn if sw_dn > -np.inf else np.nan])
        cav = np.array([pdh_av, pdl_av, sw_up_av, sw_dn_av])
        for q in range(4):
            lv = cps[q]
            if np.isnan(lv):
                continue
            cand_px[t, q] = lv
            cand_av[t, q] = cav[q]
            above = lv > ct
            # path stack: other untaken levels strictly between close and lv
            st = 0
            for j in range(ns):
                if t - sw_av[j] > life:
                    continue
                px = sw_px[j]
                if above and sw_hi[j] and ct < px < lv:
                    st += 1
                elif (not above) and (not sw_hi[j]) and lv < px < ct:
                    st += 1
            if above:
                if not pdh_taken and ct < pdh[t] < lv:
                    st += 1
                if not pwh_taken and ct < pwh[t] < lv:
                    st += 1
            else:
                if not pdl_taken and lv < pdl[t] < ct:
                    st += 1
                if not pwl_taken and lv < pwl[t] < ct:
                    st += 1
            cand_stack[t, q] = st
            pf = 0
            for j in range(nf):
                if above and (not fv_bull[j]) and fv_near[j] < lv:
                    pf += 1
                elif (not above) and fv_bull[j] and fv_near[j] > lv:
                    pf += 1
            cand_pfvg[t, q] = pf
            if above:
                if best_dn > -np.inf:
                    cand_dopp[t, q] = (ct - best_dn) / a
            else:
                if best_up < np.inf:
                    cand_dopp[t, q] = (best_up - ct) / a
    # FVG net count over last 20 bars
    cb = np.cumsum(born_bull)
    cr = np.cumsum(born_bear)
    for t in range(n):
        j = t - 20
        fvg_net20[t] = (cb[t] - (cb[j] if j >= 0 else 0.0)) - (cr[t] - (cr[j] if j >= 0 else 0.0))
    return (cand_px, cand_av, cand_stack, cand_pfvg, cand_dopp, up_px, dn_px, nlev_up3, nlev_dn3,
            fvg_up, fvg_dn, fvg_net20, fvg_last, sweep)


def prior_period_hl(d, key):
    """High/low of the previous complete period (key = period label per bar); NaN in the first period."""
    g = d.groupby(key, sort=False)
    hh = g.high.max()
    ll = g.low.min()
    keys = hh.index.values
    prev_h = pd.Series(np.r_[np.nan, hh.values[:-1]], index=keys)
    prev_l = pd.Series(np.r_[np.nan, ll.values[:-1]], index=keys)
    return prev_h.reindex(d[key].values).values, prev_l.reindex(d[key].values).values


def htf_features(d, tf):
    """HTF EMA side and HTF structure bias of the last completed HTF bar."""
    if tf == "1h":
        key = d.sess.values
    else:
        key = d.ts.dt.floor("1h").values
    hk = pd.Series(key)
    gid = (hk != hk.shift()).cumsum().values - 1  # consecutive HTF bar id
    g = pd.DataFrame(dict(gid=gid, o=d.open.values, h=d.high.values, l=d.low.values, c=d.close.values)).groupby("gid")
    H = g.agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"))
    e20 = ema(H.c.values, 20)
    side = np.sign(H.c.values - e20)
    php, plp = pivots(H.h.values, H.l.values, 2)
    bias = np.zeros(len(H))
    sh = np.nan
    sl = np.nan
    b = 0.0
    hc = H.c.values
    for j in range(len(H)):
        i = j - 2
        if i >= 0:
            if php[i]:
                sh = H.h.values[i]
            if plp[i]:
                sl = H.l.values[i]
        if not np.isnan(sh) and hc[j] > sh:
            b = 1.0
        elif not np.isnan(sl) and hc[j] < sl:
            b = -1.0
        bias[j] = b
    prev = gid - 1
    ok = prev >= 0
    htf_ema = np.where(ok, side[np.clip(prev, 0, None)], np.nan)
    htf_struct = np.where(ok, bias[np.clip(prev, 0, None)], np.nan)
    return htf_ema, htf_struct


def build_features(d, meta):
    o, h, l, c, v = (d[k].values.astype(float) for k in ("open", "high", "low", "close", "volume"))
    n = len(d)
    tick = meta["tick"]
    pc = np.r_[np.nan, c[:-1]]
    tr = np.nanmax(np.vstack([h - l, np.abs(h - pc), np.abs(l - pc)]), axis=0)
    tr[0] = h[0] - l[0]
    atr = rma(tr, 14)
    atr100 = rma(tr, 100)
    chg = np.r_[np.nan, np.diff(c)]
    sig50 = pd.Series(chg).rolling(50).std(ddof=0).values
    F = {}
    e = {k: ema(c, k) for k in (12, 20, 26, 50, 100, 200)}
    macd = e[12] - e[26]
    macdh = macd - ema(macd, 9)
    up = pd.Series(np.maximum(chg, 0)).fillna(0).values
    dn = pd.Series(np.maximum(-chg, 0)).fillna(0).values
    ru = rma(up, 14)
    rd = rma(dn, 14)
    with np.errstate(invalid="ignore", divide="ignore"):
        rsi = np.where(rd == 0, 100.0, 100 - 100 / (1 + ru / rd))
    A = atr
    stack = (np.sign(c - e[20]) + np.sign(e[20] - e[50]) + np.sign(e[50] - e[100]) + np.sign(e[100] - e[200]))
    sl50 = (e[50] - np.r_[np.full(5, np.nan), e[50][:-5]]) / (5 * A)
    sl20 = (e[20] - np.r_[np.full(5, np.nan), e[20][:-5]]) / (5 * A)
    sep = (e[50] - e[200]) / A

    def lag(x, k):
        return np.r_[np.full(k, np.nan), x[:-k]]

    roc40 = (c - lag(c, 40)) / A
    roc10 = (c - lag(c, 10)) / A
    tst50 = rolling_tstat(c, 50)
    F["trend"] = np.nanmean(np.vstack([nrm(stack), nrm(sep), nrm(sl50), nrm(tst50), nrm(roc40)]), axis=0)
    absd = pd.Series(np.abs(chg)).rolling(20).sum().values
    with np.errstate(invalid="ignore", divide="ignore"):
        F["ser20"] = (c - lag(c, 20)) / absd
    F["dist200"] = nrm((c - e[200]) / A)
    acc20 = sl20 - lag(sl20, 5)
    accroc = roc10 - lag(roc10, 10)
    dmacdh = (macdh - lag(macdh, 5)) / A
    F["momchg"] = np.nanmean(np.vstack([nrm(acc20), nrm(accroc), nrm(dmacdh)]), axis=0)
    F["stretch"] = np.nanmean(np.vstack([nrm((c - e[20]) / A), nrm(rsi - 50)]), axis=0)
    F["roc10"] = nrm(roc10)
    # volatility
    with np.errstate(invalid="ignore", divide="ignore"):
        F["lvr"] = np.log(atr / atr100)
        lr = np.r_[np.nan, np.diff(np.log(c))]
        rv20 = np.sqrt(pd.Series(lr ** 2).rolling(20).mean().values)
        rv100 = np.sqrt(pd.Series(lr ** 2).rolling(100).mean().values)
        F["rvr"] = np.log(rv20 / rv100)
        F["rng"] = (h - l) / A
        la = pd.Series(np.log(atr / c))
        mu = la.shift(1).rolling(500, min_periods=200).mean()
        sd = la.shift(1).rolling(500, min_periods=200).std()
        F["atrz"] = ((la - mu) / sd).values
    # volume
    tod = d.ts.dt.strftime("%H:%M").values
    vs = pd.Series(v)
    mtod = vs.groupby(tod).transform(lambda s: s.shift(1).rolling(20, min_periods=5).mean()).values
    F["rvol_tod"] = np.log((v + 1) / (mtod + 1))
    F["rvol5"] = np.log((vs.rolling(5).sum().values + 1) / (5 * vs.rolling(100).mean().values + 1))
    hlc3 = (h + l + c) / 3
    sess = d.sess.values
    pv = pd.Series(hlc3 * v).groupby(sess).cumsum().values
    cv = pd.Series(v).groupby(sess).cumsum().values
    cnt = pd.Series(np.ones(n)).groupby(sess).cumsum().values
    ch = pd.Series(hlc3).groupby(sess).cumsum().values
    vwap = np.where(cv > 0, pv / np.where(cv > 0, cv, 1), ch / cnt)
    F["vwap_dist"] = (c - vwap) / A
    # key levels
    pdh, pdl = prior_period_hl(d, "sess")
    if meta["sym"] == "BTC":
        wk = (d.sess - pd.to_timedelta(d.sess.dt.dayofweek, unit="D")).values  # Monday 00:00 UTC
    else:
        # CME week starts Sunday 18:00 ET: session day (ts + 6 h) Monday..; week of the session day (Mon-based)
        sd_ = d.sess
        wk = (sd_ - pd.to_timedelta(sd_.dt.dayofweek, unit="D")).values
    d2 = d.assign(_wk=wk)
    pwh, pwl = prior_period_hl(d2, "_wk")
    dayid = (pd.Series(d.sess.values) != pd.Series(d.sess.values).shift()).cumsum().values.astype(np.int64)
    wkid = (pd.Series(wk) != pd.Series(wk).shift()).cumsum().values.astype(np.int64)
    F["pd_pos"] = np.clip((c - pdl) / (pdh - pdl), -1, 2)
    ph, pl = pivots(h, l, PIV)
    st, age, choch, lsh, lsl = structure(c, h, l, ph, pl, PIV)
    F["struct"] = st
    F["struct_age"] = np.log1p(age)
    F["choch"] = choch
    with np.errstate(invalid="ignore", divide="ignore"):
        F["swing_pos"] = np.clip((c - lsl) / (lsh - lsl), -0.5, 1.5)
    shi = pd.Series(h).groupby(sess).cummax().values
    slo = pd.Series(l).groupby(sess).cummin().values
    with np.errstate(invalid="ignore", divide="ignore"):
        F["day_pos"] = np.where(shi > slo, (c - slo) / (shi - slo), 0.5)
    F["htf_ema"], F["htf_struct"] = htf_features(d, meta["tf"])
    (cand_px, cand_av, cand_stack, cand_pfvg, cand_dopp, up_px, dn_px, nlev_up3, nlev_dn3,
     fvg_up, fvg_dn, fvg_net20, fvg_last, sweep) = liq_engine(o, h, l, c, atr, ph, pl, PIV, tick, pdh, pdl, pwh, pwl,
                                                             dayid, wkid, LIFE, FVG_MIN)
    with np.errstate(invalid="ignore", divide="ignore"):
        d_up = np.minimum(10.0, np.where(np.isnan(up_px), 10.0, (up_px - c) / A))
        d_dn = np.minimum(10.0, np.where(np.isnan(dn_px), 10.0, (c - dn_px) / A))
        d_up = np.maximum(d_up, 1e-3)
        d_dn = np.maximum(d_dn, 1e-3)
        F["ld_up"] = np.log(d_up)
        F["ld_dn"] = np.log(d_dn)
        F["dol"] = (d_dn - d_up) / (d_dn + d_up)
        F["fvg_up_d"] = np.log(np.minimum(10.0, np.where(np.isnan(fvg_up), 10.0, np.maximum(fvg_up, 1e-3))))
        F["fvg_dn_d"] = np.log(np.minimum(10.0, np.where(np.isnan(fvg_dn), 10.0, np.maximum(fvg_dn, 1e-3))))
    F["fvg_net20"] = fvg_net20
    F["fvg_last"] = fvg_last
    F["sweep"] = sweep
    F["nlev_up3"] = nlev_up3
    F["nlev_dn3"] = nlev_dn3
    hr = d.ts.dt.hour.values + d.ts.dt.minute.values / 60.0
    F["sess_asia"] = ((hr >= 18) | (hr < 2)).astype(float)
    F["sess_lon"] = ((hr >= 2) & (hr < 8)).astype(float)
    F["sess_ny"] = ((hr >= 8) & (hr < 18)).astype(float)
    F["hr_sin"] = np.sin(2 * np.pi * hr / 24)
    F["hr_cos"] = np.cos(2 * np.pi * hr / 24)
    feat = pd.DataFrame(F)
    aux = dict(atr=atr, sig50=sig50, ema20=e[20], ema50=e[50], c=c, o=o, h=h, l=l, d_up=d_up, d_dn=d_dn,
               cand_px=cand_px, cand_av=cand_av, cand_stack=cand_stack, cand_pfvg=cand_pfvg, cand_dopp=cand_dopp,
               fvg_up=fvg_up, fvg_dn=fvg_dn, nlev_up3=nlev_up3, nlev_dn3=nlev_dn3, mom12=(c - lag(c, 12)) / A)
    return feat, aux


# ----------------------------------------------------------------------------------------------- labels / rows
GROUPS = {
    "TREND": ["trend", "ser20", "dist200", "htf_ema"],
    "MOMENTUM": ["momchg", "stretch", "roc10"],
    "VOLATILITY": ["lvr", "rvr", "rng", "atrz"],
    "VOLUME": ["rvol_tod", "rvol5", "vwap_dist"],
    "LIQUIDITY": ["ld_up", "ld_dn", "dol", "pd_pos", "fvg_up_d", "fvg_dn_d", "fvg_net20", "fvg_last", "sweep",
                  "nlev_up3", "nlev_dn3"],
    "STRUCTURE": ["struct", "struct_age", "choch", "swing_pos", "htf_struct", "day_pos"],
    "CONTEXT": ["sess_asia", "sess_lon", "sess_ny", "hr_sin", "hr_cos"],
}
DIRECTIONAL = ["trend", "ser20", "dist200", "htf_ema", "momchg", "stretch", "roc10", "vwap_dist", "fvg_net20",
               "fvg_last", "sweep", "struct", "htf_struct"]
POSITIONAL = ["pd_pos", "swing_pos", "day_pos"]

# oriented groups for (a) and (c)
GROUPS_A = {g: list(v) for g, v in GROUPS.items()}
GROUPS_A["LIQUIDITY"] = ["log_d", "is_pd", "side", "log_age", "ld_opp", "path_fvg", "path_stack", "mom_toward",
                         "dol", "pd_pos", "fvg_tow_d", "fvg_away_d", "fvg_net20", "fvg_last", "sweep",
                         "nlev_tow3", "nlev_away3"]
GROUPS_C = {g: list(v) for g, v in GROUPS.items()}
GROUPS_C["LIQUIDITY"] = ["ld_target", "ld_opp", "absdol", "pd_pos", "fvg_tow_d", "fvg_away_d", "fvg_net20",
                         "fvg_last", "sweep", "nlev_tow3", "nlev_away3"]

LR15 = {
    "a": ["hz", "log_d", "is_pd", "side", "ld_opp", "path_stack", "path_fvg", "lvr", "rvr", "trend", "stretch",
          "struct", "rvol_tod", "sess_asia", "sess_lon"],
    "b": ["trend", "ser20", "momchg", "stretch", "roc10", "lvr", "dol", "ld_up", "ld_dn", "struct", "swing_pos",
          "vwap_dist", "htf_ema", "rvol_tod", "day_pos"],
    "c": ["ld_target", "ld_opp", "absdol", "lvr", "rvr", "trend", "ser20", "momchg", "stretch", "struct",
          "vwap_dist", "htf_ema", "rvol_tod", "sess_asia", "sess_lon"],
}


def window_ok(d, H, start_off=1):
    """ok[t] = bars t+start_off .. t+H exist, are in the same segment as t, and none is bad."""
    n = len(d)
    seg = d.seg.values
    bad = d.bad.values.astype(int)
    cb = np.r_[0, np.cumsum(bad)]
    ok = np.zeros(n, bool)
    t = np.arange(n)
    e = t + H
    valid = e < n
    ok[valid] = (seg[e[valid]] == seg[t[valid]]) & ((cb[e[valid] + 1] - cb[t[valid] + start_off]) == 0) & (bad[t[valid]] == 0)
    return ok


def fwd_max(x, H):
    """max(x[t+1..t+H])"""
    s = pd.Series(x[::-1]).rolling(H, min_periods=H).max().values[::-1]
    return np.r_[s[1:], np.nan]


def fwd_min(x, H):
    s = pd.Series(x[::-1]).rolling(H, min_periods=H).min().values[::-1]
    return np.r_[s[1:], np.nan]


def orient(feat_rows, side):
    out = {}
    for k in DIRECTIONAL:
        if k in feat_rows:
            out[k] = feat_rows[k].values * side
    for k in POSITIONAL:
        if k in feat_rows:
            out[k] = side * (feat_rows[k].values - 0.5)
    return out


def rows_a(d, meta, feat, aux, H, stride):
    n = len(d)
    tick = meta["tick"]
    ok = window_ok(d, H)
    fmx = fwd_max(aux["h"], H)
    fmn = fwd_min(aux["l"], H)
    A = aux["atr"]
    c = aux["c"]
    idx = np.arange(n)
    base_ok = ok & (idx >= WARM) & (idx % stride == 0) & np.isfinite(A) & (A > 0) & np.isfinite(aux["sig50"])
    parts = []
    eps = tick * 1e-6
    for q in range(4):
        lv = aux["cand_px"][:, q]
        above = q in (0, 2)
        dist = (lv - c) if above else (c - lv)
        dA = dist / A
        m = base_ok & np.isfinite(lv) & (dA >= 0.25) & (dA <= 6.0)
        t = idx[m]
        if above:
            y = (fmx[t] >= lv[t] + tick - eps).astype(int)
        else:
            y = (fmn[t] <= lv[t] - tick + eps).astype(int)
        side = 1.0 if above else -1.0
        z = dist[t] / (aux["sig50"][t] * np.sqrt(H))
        p0 = np.clip(2 * norm.sf(z), 0.005, 0.995)
        fr = feat.iloc[t].reset_index(drop=True)
        R = {k: fr[k].values for k in feat.columns if k not in ("ld_up", "ld_dn", "fvg_up_d", "fvg_dn_d",
                                                                    "nlev_up3", "nlev_dn3")}
        R.update(orient(fr, np.full(len(t), side)))
        R["dol"] = fr["dol"].values * side
        R["fvg_tow_d"] = (fr["fvg_up_d"] if above else fr["fvg_dn_d"]).values
        R["fvg_away_d"] = (fr["fvg_dn_d"] if above else fr["fvg_up_d"]).values
        R["nlev_tow3"] = aux["nlev_up3"][t] if above else aux["nlev_dn3"][t]
        R["nlev_away3"] = aux["nlev_dn3"][t] if above else aux["nlev_up3"][t]
        R["hz"] = np.log(p0 / (1 - p0))
        R["log_d"] = np.log(dA[t])
        R["is_pd"] = np.full(len(t), 1.0 if q < 2 else 0.0)
        R["side"] = np.full(len(t), side)
        R["log_age"] = np.log1p(t - aux["cand_av"][t, q])
        R["ld_opp"] = np.log(np.clip(np.nan_to_num(aux["cand_dopp"][t, q], nan=10.0), 1e-3, 10.0))
        R["path_fvg"] = aux["cand_pfvg"][t, q]
        R["path_stack"] = aux["cand_stack"][t, q]
        R["mom_toward"] = aux["mom12"][t] * side
        R["t"] = t
        R["y"] = y
        R["p_heur0"] = p0
        R["kind"] = np.full(len(t), q)
        parts.append(pd.DataFrame(R))
    df = pd.concat(parts, ignore_index=True).sort_values(["t", "kind"]).reset_index(drop=True)
    return df


def rows_b(d, meta, feat, aux, H, stride):
    n = len(d)
    ok = window_ok(d, H, start_off=1)
    c = aux["c"]
    idx = np.arange(n)
    fut = np.r_[c[H:], np.full(H, np.nan)]
    m = ok & (idx >= WARM) & (idx % stride == 0) & np.isfinite(fut) & (fut != c) & np.isfinite(aux["atr"])
    t = idx[m]
    df = feat.iloc[t].reset_index(drop=True).copy()
    df["t"] = t
    df["y"] = (fut[t] > c[t]).astype(int)
    df["trend_sig"] = np.sign(aux["ema20"][t] - aux["ema50"][t])
    df["mom_sig"] = np.sign(c[t] - c[t - 20])  # added 28.2 momentum baseline (section C, pre-outcome)
    return df


def rows_c(d, meta, feat, aux, hold=12):
    n = len(d)
    dol = feat["dol"].values
    r = np.where(dol >= 0.33, 1, np.where(dol <= -0.33, -1, 0))
    rprev = np.r_[0, r[:-1]]
    onset = (r != 0) & (r != rprev)
    ok = window_ok(d, hold + 1, start_off=1)
    idx = np.arange(n)
    m = onset & ok & (idx >= WARM) & np.isfinite(aux["atr"]) & (aux["atr"] > 0)
    t = idx[m]
    o = aux["o"]
    entry = o[t + 1]
    exitp = o[t + 1 + hold]
    side = r[t].astype(float)
    A = aux["atr"][t]
    gross = side * (exitp - entry) / A
    if meta["pct"]:
        cost = 2 * meta["cost_side"] * entry / A
    else:
        cost = 2 * meta["cost_side"] / A
    net = gross - cost
    fr = feat.iloc[t].reset_index(drop=True)
    R = {k: fr[k].values for k in feat.columns if k not in ("ld_up", "ld_dn", "fvg_up_d", "fvg_dn_d", "nlev_up3",
                                                                "nlev_dn3", "dol")}
    R.update(orient(fr, side))
    up = side > 0
    R["ld_target"] = np.where(up, fr["ld_up"].values, fr["ld_dn"].values)
    R["ld_opp"] = np.where(up, fr["ld_dn"].values, fr["ld_up"].values)
    R["absdol"] = np.abs(fr["dol"].values)
    R["fvg_tow_d"] = np.where(up, fr["fvg_up_d"].values, fr["fvg_dn_d"].values)
    R["fvg_away_d"] = np.where(up, fr["fvg_dn_d"].values, fr["fvg_up_d"].values)
    R["nlev_tow3"] = np.where(up, aux["nlev_up3"][t], aux["nlev_dn3"][t])
    R["nlev_away3"] = np.where(up, aux["nlev_dn3"][t], aux["nlev_up3"][t])
    df = pd.DataFrame(R)
    df["t"] = t
    df["side"] = side
    df["gross"] = gross
    df["net"] = net
    df["cost"] = cost
    df["y"] = (net > 0).astype(int)
    df["trend_agree"] = (np.sign(aux["ema20"][t] - aux["ema50"][t]) == side).astype(int)
    # added 28.2 baselines (section C, pre-outcome): momentum agreement and mean-reversion (pullback) agreement
    cc = aux["c"]
    df["mom_agree"] = (np.sign(cc[t] - cc[t - 20]) == side).astype(int)
    df["mr_agree"] = (np.sign(cc[t] - aux["ema20"][t]) == -side).astype(int)
    return df
