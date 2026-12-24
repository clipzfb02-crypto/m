"""E17 causal features (pre-registration A3). Every value at index t uses bars <= t only."""
import numpy as np
from numba import njit


@njit(cache=True)
def rma(x, n):
    out = np.empty(len(x))
    out[:] = np.nan
    acc = 0.0
    cnt = 0
    for i in range(len(x)):
        if cnt < n:
            if not np.isnan(x[i]):
                acc += x[i]
                cnt += 1
                if cnt == n:
                    out[i] = acc / n
        else:
            out[i] = out[i - 1] + (x[i] - out[i - 1]) / n
    return out


@njit(cache=True)
def ema(x, n):
    a = 2.0 / (n + 1.0)
    out = np.empty(len(x))
    out[0] = x[0]
    for i in range(1, len(x)):
        out[i] = out[i - 1] + a * (x[i] - out[i - 1])
    return out


@njit(cache=True)
def percentrank(x, w):
    """Pine ta.percentrank: 100 * #(previous w values <= x[t]) / w."""
    n = len(x)
    out = np.empty(n)
    out[:] = np.nan
    for t in range(w, n):
        if np.isnan(x[t]):
            continue
        c = 0
        ok = True
        for j in range(t - w, t):
            if np.isnan(x[j]):
                ok = False
                break
            if x[j] <= x[t]:
                c += 1
        if ok:
            out[t] = 100.0 * c / w
    return out


@njit(cache=True)
def hys_state(p, lo_in, lo_out, hi_in, hi_out, dwell):
    """0 = compressed, 1 = normal, 2 = expanded; -1 = undefined."""
    n = len(p)
    out = np.full(n, -1, np.int64)
    st = -1
    since = 0
    for t in range(n):
        if np.isnan(p[t]):
            out[t] = st
            continue
        if st == -1:
            st = 0 if p[t] <= lo_in else (2 if p[t] >= hi_in else 1)
            since = 0
        else:
            since += 1
            new = st
            if since >= dwell:
                if st == 1:
                    if p[t] <= lo_in:
                        new = 0
                    elif p[t] >= hi_in:
                        new = 2
                elif st == 0:
                    if p[t] > lo_out:
                        new = 2 if p[t] >= hi_in else 1
                elif st == 2:
                    if p[t] < hi_out:
                        new = 0 if p[t] <= lo_in else 1
            if new != st:
                st = new
                since = 0
        out[t] = st
    return out


@njit(cache=True)
def pools_engine(o, h, l, c, atr, sess_id, L, dmin, dmax):
    """Pivot-length-L swing pools (confirmed at p+L), prior-session extremes, structure bias, sweeps.
    Returns arrays (all evaluated at the close of t):
      bias, tgt_up, tgt_dn (nearest untaken pool incl. prior-session extreme, distance in [dmin, dmax] ATR),
      sw_up, sw_dn (nearest untaken swing pool only, same distance window),
      swept_hi, swept_lo (a live swing pool was traded through at bar t)."""
    n = len(c)
    hs = np.empty(n)
    hn = 0
    ls = np.empty(n)
    ln = 0
    bias = np.zeros(n, np.int64)
    tgt_up = np.full(n, np.nan)
    tgt_dn = np.full(n, np.nan)
    sw_up = np.full(n, np.nan)
    sw_dn = np.full(n, np.nan)
    swept_hi = np.zeros(n, np.bool_)
    swept_lo = np.zeros(n, np.bool_)
    last_ph = np.nan
    last_pl = np.nan
    ph_broken = True
    pl_broken = True
    b = 0
    pdh = np.nan
    pdl = np.nan
    pdh_alive = False
    pdl_alive = False
    cur_hi = h[0]
    cur_lo = l[0]
    for t in range(n):
        if t > 0 and sess_id[t] != sess_id[t - 1]:
            pdh = cur_hi
            pdl = cur_lo
            pdh_alive = True
            pdl_alive = True
            cur_hi = h[t]
            cur_lo = l[t]
        else:
            if h[t] > cur_hi:
                cur_hi = h[t]
            if l[t] < cur_lo:
                cur_lo = l[t]
        # remove taken pools
        while hn > 0 and hs[hn - 1] < h[t]:
            hn -= 1
            swept_hi[t] = True
        while ln > 0 and ls[ln - 1] > l[t]:
            ln -= 1
            swept_lo[t] = True
        if pdh_alive and h[t] > pdh:
            pdh_alive = False
        if pdl_alive and l[t] < pdl:
            pdl_alive = False
        # confirm pivots at p = t - L
        p = t - L
        if p >= L:
            isph = True
            ispl = True
            for j in range(p - L, p):
                if h[j] >= h[p]:
                    isph = False
                if l[j] <= l[p]:
                    ispl = False
            for j in range(p + 1, t + 1):
                if h[j] > h[p]:
                    isph = False
                if l[j] < l[p]:
                    ispl = False
            if isph:
                hs[hn] = h[p]
                hn += 1
                last_ph = h[p]
                ph_broken = False
            if ispl:
                ls[ln] = l[p]
                ln += 1
                last_pl = l[p]
                pl_broken = False
        # structure bias at the close of t
        if (not ph_broken) and c[t] > last_ph:
            b = 1
            ph_broken = True
        if (not pl_broken) and c[t] < last_pl:
            b = -1
            pl_broken = True
        bias[t] = b
        a = atr[t]
        if np.isnan(a) or a <= 0:
            continue
        lo_up = c[t] + dmin * a
        hi_up = c[t] + dmax * a
        k = hn - 1
        best = np.nan
        while k >= 0:
            if hs[k] >= lo_up:
                if hs[k] <= hi_up:
                    best = hs[k]
                break
            k -= 1
        sw_up[t] = best
        bt = best
        if pdh_alive and pdh >= lo_up and pdh <= hi_up and (np.isnan(bt) or pdh < bt):
            bt = pdh
        tgt_up[t] = bt
        lo_dn = c[t] - dmin * a
        hi_dn = c[t] - dmax * a
        k = ln - 1
        best = np.nan
        while k >= 0:
            if ls[k] <= lo_dn:
                if ls[k] >= hi_dn:
                    best = ls[k]
                break
            k -= 1
        sw_dn[t] = best
        bt = best
        if pdl_alive and pdl <= lo_dn and pdl >= hi_dn and (np.isnan(bt) or pdl > bt):
            bt = pdl
        tgt_dn[t] = bt
    return bias, tgt_up, tgt_dn, sw_up, sw_dn, swept_hi, swept_lo


def compute(df):
    o = df.open.values
    h = df.high.values
    l = df.low.values
    c = df.close.values
    n = len(c)
    pc = np.r_[np.nan, c[:-1]]
    tr = np.where(np.isnan(pc), h - l, np.maximum(h, pc) - np.minimum(l, pc))
    atr14 = rma(tr, 14)
    atr100 = rma(tr, 100)
    pct = percentrank(atr14, 500)
    regime = hys_state(pct, 15.0, 35.0, 85.0, 65.0, 10)
    terc = np.where(np.isnan(pct), -1, np.where(pct < 100 / 3, 0, np.where(pct < 200 / 3, 1, 2)))
    e20 = ema(c, 20)
    e50 = ema(c, 50)
    # session id in days, independent of the datetime resolution (pandas 3 stores datetime64[us]; the first
    # run divided microseconds by ns-per-day, which collapsed every session into 1-5 ids: Part C, C2)
    sess_id = df.sess.values.astype("datetime64[D]").astype(np.int64)
    bias, tu, td, su, sd, sh, sl = pools_engine(o, h, l, c, atr14, sess_id, 5, 0.25, 8.0)
    prev_atr = np.r_[np.nan, atr14[:-1]]
    body = np.abs(c - o)
    rng = h - l
    disp = (body >= 1.2 * prev_atr) & (body >= 0.6 * np.where(rng > 0, rng, np.inf))
    bear_disp = disp & (c < o)
    bull_disp = disp & (c > o)

    def mom(L):
        x = np.full(n, np.nan)
        x[L:] = (c[L:] - c[:-L]) / (atr14[L:] * np.sqrt(L))
        return x

    f = dict(tr=tr, atr14=atr14, atr100=atr100, lvr=np.log(atr14 / atr100), pct=pct, regime=regime, terc=terc,
             e20=e20, e50=e50, bias=bias, tgt_up=tu, tgt_dn=td, sw_up=su, sw_dn=sd, swept_hi=sh, swept_lo=sl,
             bear_disp=bear_disp, bull_disp=bull_disp, m5=mom(5), m20=mom(20), m60=mom(60),
             zema=(c - e20) / atr14)
    # invalidation event series (A6); bull versions = events against a long scenario
    f["vshock"] = tr >= 3.0 * prev_atr
    f["I2_bull"] = sl & bear_disp     # sell-side pool taken by a bearish displacement bar
    f["I2_bear"] = sh & bull_disp
    de = np.r_[0.0, np.diff(e20)]
    dn3 = (de < 0) & (np.r_[0.0, de[:-1]] < 0) & (np.r_[0.0, 0.0, de[:-2]] < 0)
    up3 = (de > 0) & (np.r_[0.0, de[:-1]] > 0) & (np.r_[0.0, 0.0, de[:-2]] > 0)
    f["I5_bull"] = dn3
    f["I5_bear"] = up3
    f["reg_run"] = np.r_[0, np.cumsum(regime[1:] != regime[:-1])]
    return f
