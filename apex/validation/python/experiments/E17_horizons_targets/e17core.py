"""E17 numba kernels: forward labels, trade simulation, Kalman local linear trend, rolling OLS slope."""
import numpy as np
from numba import njit

KMAX = 120
RS = (15, 45, 90)  # remaining horizons for the landmark surfaces (H - H/4 for H = 20, 60, 120)


@njit(cache=True)
def next_break(bad, seg):
    """nb[t] = smallest u > t with bad[u] or seg[u] != seg[t]; n if none."""
    n = len(bad)
    nb = np.full(n, n, np.int64)
    nxt_bad = n
    for t in range(n - 1, -1, -1):
        # nb[t] considers u > t
        cand = nxt_bad
        # segment change: first u > t with seg[u] != seg[t]
        nb[t] = cand
        if bad[t]:
            nxt_bad = t
    # segment boundaries
    nxt_seg = n
    for t in range(n - 1, -1, -1):
        if t + 1 < n and seg[t + 1] != seg[t]:
            nxt_seg = t + 1
        if nxt_seg < nb[t]:
            nb[t] = nxt_seg
    return nb


@njit(cache=True)
def forward(h, l, c, atr, orig, s, T, I, validk):
    N = len(orig)
    Z = np.full((N, KMAX + 1), np.nan, np.float32)
    tT = np.full(N, 999, np.int64)
    tI = np.full(N, 999, np.int64)
    XU = np.full((N, 3), np.nan)
    XD = np.full((N, 3), np.nan)
    for i in range(N):
        t = orig[i]
        a = atr[t]
        Z[i, 0] = 0.0
        mx = -1e300
        mn = 1e300
        d = s[i]
        hasS = (d != 0) and (not np.isnan(T[i])) and (not np.isnan(I[i]))
        for k in range(1, validk[i] + 1):
            b = t + k
            Z[i, k] = (c[b] - c[t]) / a
            if h[b] > mx:
                mx = h[b]
            if l[b] < mn:
                mn = l[b]
            for r in range(3):
                if k == RS[r]:
                    XU[i, r] = (mx - c[t]) / a
                    XD[i, r] = (c[t] - mn) / a
            if hasS:
                if tT[i] == 999:
                    if (d == 1 and h[b] >= T[i]) or (d == -1 and l[b] <= T[i]):
                        tT[i] = k
                if tI[i] == 999:
                    if (d == 1 and l[b] <= I[i]) or (d == -1 and h[b] >= I[i]):
                        tI[i] = k
    return Z, tT, tI, XU, XD


@njit(cache=True)
def trade(o, h, l, c, orig, s, T, I, tick, validk):
    """Scenario trade (A4 T6). Returns status (0 ok, 2 invalid fill, 4 no data), entry, k_ev (999 none), px_ev, tie."""
    N = len(orig)
    st = np.zeros(N, np.int64)
    ent = np.full(N, np.nan)
    kev = np.full(N, 999, np.int64)
    pev = np.full(N, np.nan)
    tie = np.zeros(N, np.bool_)
    for i in range(N):
        t = orig[i]
        d = s[i]
        if validk[i] < 1 or d == 0 or np.isnan(T[i]) or np.isnan(I[i]):
            st[i] = 4
            continue
        e = t + 1
        en = o[e]
        ent[i] = en
        if d * (en - I[i]) <= 0 or d * (T[i] - en) <= 0:
            st[i] = 2
            continue
        for k in range(1, validk[i] + 1):
            b = t + k
            if k > 1:
                if d * (o[b] - I[i]) <= 0:
                    kev[i] = k
                    pev[i] = o[b]
                    break
                if d * (o[b] - T[i]) >= 0:
                    kev[i] = k
                    pev[i] = o[b]
                    break
            if d == 1:
                sh = l[b] <= I[i]
                th = h[b] >= T[i] + tick
            else:
                sh = h[b] >= I[i]
                th = l[b] <= T[i] - tick
            if sh:
                kev[i] = k
                pev[i] = I[i]
                tie[i] = th
                break
            if th:
                kev[i] = k
                pev[i] = T[i]
                break
    return st, ent, kev, pev, tie


@njit(cache=True)
def kalman_llt(y, A, bad, r, qm, qb, t_end, burn):
    """Local linear trend with ATR-scaled variances. Returns loglik over [burn, t_end] and filtered mu, beta (all t)."""
    n = len(y)
    mu = np.full(n, np.nan)
    be = np.full(n, np.nan)
    m0 = y[0]
    m1 = 0.0
    p00 = 1e2 * (A[0] if A[0] > 0 else 1.0) ** 2
    p01 = 0.0
    p11 = 1e-2 * p00
    ll = 0.0
    a_prev = A[0]
    for t in range(n):
        at = A[t]
        if np.isnan(at) or at <= 0:
            at = a_prev
        if t > 0:
            # predict
            m0 = m0 + m1
            q0 = (qm * a_prev) ** 2
            q1 = (qb * a_prev) ** 2
            n00 = p00 + 2 * p01 + p11 + q0
            n01 = p01 + p11
            n11 = p11 + q1
            p00 = n00
            p01 = n01
            p11 = n11
        if not bad[t]:
            R = (r * at) ** 2
            v = y[t] - m0
            S = p00 + R
            k0 = p00 / S
            k1 = p01 / S
            m0 = m0 + k0 * v
            m1 = m1 + k1 * v
            n00 = p00 - k0 * p00
            n01 = p01 - k0 * p01
            n11 = p11 - k1 * p01
            p00 = n00
            p01 = n01
            p11 = n11
            if t >= burn and t <= t_end:
                ll += -0.5 * (np.log(2 * np.pi * S) + v * v / S)
        mu[t] = m0
        be[t] = m1
        a_prev = at
    return ll, mu, be


@njit(cache=True)
def rolling_slope(y, w):
    n = len(y)
    out = np.full(n, np.nan)
    sx = w * (w - 1) / 2.0
    sxx = (w - 1) * w * (2 * w - 1) / 6.0
    den = w * sxx - sx * sx
    for t in range(w - 1, n):
        sy = 0.0
        sxy = 0.0
        for j in range(w):
            v = y[t - w + 1 + j]
            sy += v
            sxy += j * v
        out[t] = (w * sxy - sx * sy) / den
    return out


@njit(cache=True)
def fire_count(ev, orig, j):
    """Number of event bars in (t, t+j] for each origin."""
    N = len(orig)
    out = np.zeros(N, np.int64)
    n = len(ev)
    for i in range(N):
        t = orig[i]
        cnt = 0
        for u in range(t + 1, min(t + j, n - 1) + 1):
            if ev[u]:
                cnt += 1
        out[i] = cnt
    return out
