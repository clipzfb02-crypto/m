"""E16_setups trade engine (pre-registration A.4) and matched random-entry baseline (A.5)."""
import numpy as np
from numba import njit

# status codes
OK, UNCONF, INVALID_FILL, FLAT_BEFORE_ENTRY, NO_DATA = 0, 1, 2, 3, 4


@njit(cache=True)
def sim_one(o, h, l, c, flat, orbf, use_orbf, t, d, I, T, k, H, tick):
    """Returns status, e, x, entry, exitpx, outcome(+1 target, -1 stop, 0 time), tie, mfe_h, mae_h, mfe_f, mae_f
    (excursions in price units, from the entry)."""
    n = len(c)
    for j in range(1, k + 1):
        b = t + j
        if b >= n:
            return NO_DATA, -1, -1, 0.0, 0.0, 0, 0, 0.0, 0.0, 0.0, 0.0
        if flat[b - 1] or (use_orbf and orbf[b - 1]):
            return FLAT_BEFORE_ENTRY, -1, -1, 0.0, 0.0, 0, 0, 0.0, 0.0, 0.0, 0.0
        if d == 1:
            if l[b] <= I or h[b] >= T + tick or not (c[b] > c[t]):
                return UNCONF, -1, -1, 0.0, 0.0, 0, 0, 0.0, 0.0, 0.0, 0.0
        else:
            if h[b] >= I or l[b] <= T - tick or not (c[b] < c[t]):
                return UNCONF, -1, -1, 0.0, 0.0, 0, 0, 0.0, 0.0, 0.0, 0.0
    e = t + k + 1
    if e >= n:
        return NO_DATA, -1, -1, 0.0, 0.0, 0, 0, 0.0, 0.0, 0.0, 0.0
    if flat[e - 1] or (use_orbf and orbf[e - 1]):
        return FLAT_BEFORE_ENTRY, -1, -1, 0.0, 0.0, 0, 0, 0.0, 0.0, 0.0, 0.0
    ent = o[e]
    if d * (ent - I) <= 0 or d * (T - ent) <= 0:
        return INVALID_FILL, e, -1, ent, 0.0, 0, 0, 0.0, 0.0, 0.0, 0.0
    mfe = 0.0; mae = 0.0
    x = -1; px = 0.0; out = 0; tie = 0
    b = e
    while True:
        if b >= n:
            # end of data: exit at the last close
            x = n - 1; px = c[n - 1]; out = 0
            break
        if b > e:
            if d * (o[b] - I) <= 0:
                x = b; px = o[b]; out = -1
                fav = (h[b] - ent) if d == 1 else (ent - l[b])
                adv = (ent - l[b]) if d == 1 else (h[b] - ent)
                mfe = max(mfe, fav); mae = max(mae, adv)
                break
            if d * (o[b] - T) >= 0:
                x = b; px = o[b]; out = 1
                fav = (h[b] - ent) if d == 1 else (ent - l[b])
                adv = (ent - l[b]) if d == 1 else (h[b] - ent)
                mfe = max(mfe, fav); mae = max(mae, adv)
                break
        fav = (h[b] - ent) if d == 1 else (ent - l[b])
        adv = (ent - l[b]) if d == 1 else (h[b] - ent)
        mfe = max(mfe, fav); mae = max(mae, adv)
        if d == 1:
            sh_ = l[b] <= I
            th_ = h[b] >= T + tick
        else:
            sh_ = h[b] >= I
            th_ = l[b] <= T - tick
        if sh_ and th_:
            x = b; px = I; out = -1; tie = 1
            break
        if sh_:
            x = b; px = I; out = -1
            break
        if th_:
            x = b; px = T; out = 1
            break
        if b == e + H - 1 or flat[b] or (use_orbf and orbf[b]):
            x = b; px = c[b]; out = 0
            break
        b += 1
    # fixed-window excursions over e..e+H-1 (truncated at a flatten point)
    mfef = 0.0; maef = 0.0
    for bb in range(e, min(e + H, n)):
        fav = (h[bb] - ent) if d == 1 else (ent - l[bb])
        adv = (ent - l[bb]) if d == 1 else (h[bb] - ent)
        mfef = max(mfef, fav); maef = max(maef, adv)
        if flat[bb] or (use_orbf and orbf[bb]):
            break
    return OK, e, x, ent, px, out, tie, mfe, mae, mfef, maef


@njit(cache=True)
def sim_batch(o, h, l, c, flat, orbf, useorb, ts, ds, Is, Ts, k, H, tick):
    m = len(ts)
    st = np.zeros(m, np.int64); ee = np.zeros(m, np.int64); xx = np.zeros(m, np.int64)
    ent = np.zeros(m); px = np.zeros(m); oc = np.zeros(m, np.int64); ti = np.zeros(m, np.int64)
    mfe = np.zeros(m); mae = np.zeros(m); mfef = np.zeros(m); maef = np.zeros(m)
    for i in range(m):
        r = sim_one(o, h, l, c, flat, orbf, useorb[i], ts[i], ds[i], Is[i], Ts[i], k, H, tick)
        st[i], ee[i], xx[i], ent[i], px[i], oc[i], ti[i], mfe[i], mae[i], mfef[i], maef[i] = r
    return st, ee, xx, ent, px, oc, ti, mfe, mae, mfef, maef


@njit(cache=True)
def rand_batch(o, h, l, c, atr, flat, orbf, useorb, cand, ds, s_atr, d_atr, k, H, tick, cost, pct, M):
    """cand: (m, R) pre-drawn random bars per event (-1 = none). For each event, the first M draws that give a valid,
    confirmed trade with the event's geometry (stop s_atr*A', target d_atr*A' from C') are kept.
    Returns mean net R, mean gross R, hit share (target), count. R unit = the random bar's planned risk s_atr*A'."""
    m, R = cand.shape
    mn = np.full(m, np.nan); mg = np.full(m, np.nan); hit = np.full(m, np.nan); cnt = np.zeros(m, np.int64)
    for i in range(m):
        sn = 0.0; sg = 0.0; sh = 0.0; kk = 0
        for r in range(R):
            tp = cand[i, r]
            if tp < 0:
                break
            A = atr[tp]
            Cp = c[tp]
            d = ds[i]
            I = Cp - d * s_atr[i] * A
            T = Cp + d * d_atr[i] * A
            res = sim_one(o, h, l, c, flat, orbf, useorb[i], tp, d, I, T, k, H, tick)
            if res[0] != 0:
                continue
            ent = res[3]; ex = res[4]
            g = d * (ex - ent)
            cst = cost * ent if pct else cost
            S = s_atr[i] * A
            sg += g / S; sn += (g - cst) / S; sh += 1.0 if res[5] == 1 else 0.0
            kk += 1
            if kk >= M:
                break
        if kk > 0:
            mn[i] = sn / kk; mg[i] = sg / kk; hit[i] = sh / kk
        cnt[i] = kk
    return mn, mg, hit, cnt
