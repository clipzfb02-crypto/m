"""E16_setups causal features (pre-registration A.2). Every value at index t uses bars <= t of the same segment only."""
import numpy as np
import pandas as pd
from numba import njit

NAN = np.nan


@njit(cache=True)
def seg_basic(o, h, l, c, v, seg):
    n = len(c)
    atr = np.full(n, NAN); tr = np.full(n, NAN)
    e20 = np.full(n, NAN); e50 = np.full(n, NAN); e80 = np.full(n, NAN)
    rsi = np.full(n, NAN); segpos = np.zeros(n, np.int64)
    a20, a50, a80 = 2.0 / 21.0, 2.0 / 51.0, 2.0 / 81.0
    s0 = 0
    trsum = 0.0; up = 0.0; dn = 0.0
    for t in range(n):
        if t == 0 or seg[t] != seg[t - 1]:
            s0 = t; trsum = 0.0; up = 0.0; dn = 0.0
        p = t - s0
        segpos[t] = p
        if p == 0:
            tr[t] = h[t] - l[t]
            e20[t] = c[t]; e50[t] = c[t]; e80[t] = c[t]
            continue
        pc = c[t - 1]
        tr[t] = max(h[t] - l[t], max(abs(h[t] - pc), abs(l[t] - pc)))
        e20[t] = e20[t - 1] + a20 * (c[t] - e20[t - 1])
        e50[t] = e50[t - 1] + a50 * (c[t] - e50[t - 1])
        e80[t] = e80[t - 1] + a80 * (c[t] - e80[t - 1])
        # ATR (Wilder, seeded with SMA of first 14 TR)
        if p < 14:
            trsum += tr[t]
            if p == 13:
                atr[t] = (trsum + (h[s0] - l[s0])) / 14.0
        else:
            atr[t] = atr[t - 1] + (tr[t] - atr[t - 1]) / 14.0
        # RSI14 (Wilder)
        ch = c[t] - pc
        g = ch if ch > 0 else 0.0
        ls = -ch if ch < 0 else 0.0
        if p <= 14:
            up += g; dn += ls
            if p == 14:
                up /= 14.0; dn /= 14.0
                rsi[t] = 100.0 if dn == 0 else 100.0 - 100.0 / (1.0 + up / dn)
        else:
            up = up + (g - up) / 14.0
            dn = dn + (ls - dn) / 14.0
            rsi[t] = 100.0 if dn == 0 else 100.0 - 100.0 / (1.0 + up / dn)
    return atr, tr, e20, e50, e80, rsi, segpos


@njit(cache=True)
def seg_roll_max_prev(x, segpos, w):
    """max(x[t-w..t-1]) within the segment (bar t excluded); NaN until w previous bars exist."""
    n = len(x); out = np.full(n, NAN)
    for t in range(n):
        if segpos[t] >= w:
            m = x[t - w]
            for j in range(t - w + 1, t):
                if x[j] > m:
                    m = x[j]
            out[t] = m
    return out


@njit(cache=True)
def seg_roll_min_prev(x, segpos, w):
    n = len(x); out = np.full(n, NAN)
    for t in range(n):
        if segpos[t] >= w:
            m = x[t - w]
            for j in range(t - w + 1, t):
                if x[j] < m:
                    m = x[j]
            out[t] = m
    return out


@njit(cache=True)
def seg_roll_mean(x, segpos, w):
    """mean(x[t-w+1..t]) within the segment."""
    n = len(x); out = np.full(n, NAN)
    for t in range(n):
        if segpos[t] >= w - 1:
            s = 0.0; ok = True
            for j in range(t - w + 1, t + 1):
                if np.isnan(x[j]):
                    ok = False; break
                s += x[j]
            if ok:
                out[t] = s / w
    return out


@njit(cache=True)
def seg_roll_std(x, segpos, w):
    n = len(x); out = np.full(n, NAN)
    for t in range(n):
        if segpos[t] >= w - 1:
            s = 0.0; s2 = 0.0
            for j in range(t - w + 1, t + 1):
                s += x[j]; s2 += x[j] * x[j]
            m = s / w
            out[t] = np.sqrt(max(s2 / w - m * m, 0.0))
    return out


@njit(cache=True)
def seg_er(c, segpos, w):
    n = len(c); out = np.full(n, NAN)
    for t in range(n):
        if segpos[t] >= w:
            den = 0.0
            for j in range(t - w + 1, t + 1):
                den += abs(c[j] - c[j - 1])
            out[t] = abs(c[t] - c[t - w]) / den if den > 0 else 0.0
    return out


@njit(cache=True)
def seg_percentrank(x, W):
    """Pine ta.percentrank: 100 * #(previous W values <= current) / W, within the run of non-NaN values of the segment
    (x is already NaN at segment starts; a NaN resets the window)."""
    n = len(x); out = np.full(n, NAN)
    run = 0
    for t in range(n):
        if np.isnan(x[t]):
            run = 0
            continue
        if run >= W:
            cnt = 0
            for j in range(t - W, t):
                if x[j] <= x[t]:
                    cnt += 1
            out[t] = 100.0 * cnt / W
        run += 1
    return out


@njit(cache=True)
def hysteresis(p, lo_in, lo_out, hi_in, hi_out, dwell, segpos):
    """States: 0 = low (C / RANGE), 1 = mid (N / TRANSITION), 2 = high (E / TREND), -1 unknown (NaN)."""
    n = len(p); st = np.full(n, -1, np.int64)
    cur = -1; age = 0
    for t in range(n):
        if segpos[t] == 0:
            cur = -1; age = 0
        if np.isnan(p[t]):
            st[t] = -1; cur = -1; age = 0
            continue
        if cur == -1:
            cur = 0 if p[t] <= lo_in else (2 if p[t] >= hi_in else 1)
            age = 0
        else:
            age += 1
            if age >= dwell:
                new = cur
                if cur == 0:
                    if p[t] > lo_out:
                        new = 2 if p[t] >= hi_in else 1
                elif cur == 2:
                    if p[t] < hi_out:
                        new = 0 if p[t] <= lo_in else 1
                else:
                    if p[t] <= lo_in:
                        new = 0
                    elif p[t] >= hi_in:
                        new = 2
                if new != cur:
                    cur = new; age = 0
        st[t] = cur
    return st


@njit(cache=True)
def pivots_confirmed(h, l, segpos, p):
    """Returns arrays ph_conf[t] = pivot-high level confirmed at t (pivot bar t-p) else NaN; ph_bar[t] = pivot bar;
    same for lows. Pivot rule: H_i > max(H_{i-p..i-1}) and H_i >= max(H_{i+1..i+p})."""
    n = len(h)
    phv = np.full(n, NAN); phb = np.full(n, -1, np.int64)
    plv = np.full(n, NAN); plb = np.full(n, -1, np.int64)
    for t in range(n):
        i = t - p
        if i < 0 or segpos[i] < p or segpos[t] < 2 * p:
            continue
        okh = True; okl = True
        for j in range(i - p, i):
            if h[j] >= h[i]:
                okh = False
            if l[j] <= l[i]:
                okl = False
        for j in range(i + 1, i + p + 1):
            if h[j] > h[i]:
                okh = False
            if l[j] < l[i]:
                okl = False
        if okh:
            phv[t] = h[i]; phb[t] = i
        if okl:
            plv[t] = l[i]; plb[t] = i
    return phv, phb, plv, plb


@njit(cache=True)
def structure(c, segpos, phv, phb, plv, plb):
    """Close-break structure on p=3 pivots. Returns struct state, break event (+1/-1), event type (1 BOS, 2 CHoCH),
    broken level, last confirmed swing-low / swing-high pivot bar and level (for stops)."""
    n = len(c)
    st = np.zeros(n, np.int64); ev = np.zeros(n, np.int64); evt = np.zeros(n, np.int64)
    lvl = np.full(n, NAN)
    lastSLbar = np.full(n, -1, np.int64); lastSHbar = np.full(n, -1, np.int64)
    lastSLv = np.full(n, NAN); lastSHv = np.full(n, NAN)
    SH = NAN; SL = NAN; cur = 0; slb = -1; shb = -1; slv = NAN; shv = NAN
    for t in range(n):
        if segpos[t] == 0:
            SH = NAN; SL = NAN; cur = 0; slb = -1; shb = -1; slv = NAN; shv = NAN
        if not np.isnan(phv[t]):
            SH = phv[t]; shb = phb[t]; shv = phv[t]
        if not np.isnan(plv[t]):
            SL = plv[t]; slb = plb[t]; slv = plv[t]
        if not np.isnan(SH) and c[t] > SH:
            ev[t] = 1; evt[t] = 1 if cur == 1 else 2; lvl[t] = SH; cur = 1; SH = NAN
        elif not np.isnan(SL) and c[t] < SL:
            ev[t] = -1; evt[t] = 1 if cur == -1 else 2; lvl[t] = SL; cur = -1; SL = NAN
        st[t] = cur
        lastSLbar[t] = slb; lastSHbar[t] = shb; lastSLv[t] = slv; lastSHv[t] = shv
    return st, ev, evt, lvl, lastSLbar, lastSHbar, lastSLv, lastSHv


@njit(cache=True)
def pools(o, h, l, c, atr, segpos, dayid, weekid, phv5, plv5, tick):
    """Liquidity pools (A.2). Kinds: 0 swing, 1 PD, 2 PW. Returns at the close of t:
    Tup/Tdn: nearest live pool >= 0.25*A beyond close; dup_near/ddn_near: distance (ATR) to the nearest live pool beyond close;
    swSSL: max SSL level traded through at t (live before t) ; swBSL: min BSL level traded through at t;
    hitBSL_hi: highest BSL level traded through at t with age>=10 and open<=level ; hitSSL_lo: mirror."""
    n = len(c)
    MAXP = 64
    pp = np.zeros(MAXP); ps = np.zeros(MAXP, np.int64); pk = np.zeros(MAXP, np.int64)
    pa = np.zeros(MAXP, np.int64); live = np.zeros(MAXP, np.bool_)
    Tup = np.full(n, NAN); Tdn = np.full(n, NAN)
    dupn = np.full(n, NAN); ddnn = np.full(n, NAN)
    swSSL = np.full(n, NAN); swBSL = np.full(n, NAN)
    hitB = np.full(n, NAN); hitS = np.full(n, NAN)
    dH = NAN; dL = NAN
    wH = NAN; wL = NAN
    dfull = False; wfull = False   # the segment's first day / week is partial: no PD / PW pool from it
    for t in range(n):
        if segpos[t] == 0:
            for k in range(MAXP):
                live[k] = False
            dH = h[t]; dL = l[t]; wH = h[t]; wL = l[t]
            dfull = False; wfull = False
            continue
        newday = dayid[t] != dayid[t - 1]
        newweek = weekid[t] != weekid[t - 1]
        if newday and not dfull:
            dfull = True
            dH = h[t]; dL = l[t]
        elif newday:
            # retire old PD pools, add the completed day's high/low (known at this bar's open)
            for k in range(MAXP):
                if live[k] and pk[k] == 1:
                    live[k] = False
            for side in (1, -1):
                for k in range(MAXP):
                    if not live[k]:
                        pp[k] = dH if side == 1 else dL
                        ps[k] = side; pk[k] = 1; pa[k] = t; live[k] = True
                        break
            dH = h[t]; dL = l[t]
        else:
            dH = max(dH, h[t]); dL = min(dL, l[t])
        if newweek and not wfull:
            wfull = True
            wH = h[t]; wL = l[t]
        elif newweek:
            for k in range(MAXP):
                if live[k] and pk[k] == 2:
                    live[k] = False
            for side in (1, -1):
                for k in range(MAXP):
                    if not live[k]:
                        pp[k] = wH if side == 1 else wL
                        ps[k] = side; pk[k] = 2; pa[k] = t; live[k] = True
                        break
            wH = h[t]; wL = l[t]
        else:
            wH = max(wH, h[t]); wL = min(wL, l[t])
        # trade-throughs at bar t
        mS = NAN; mB = NAN; hb = NAN; hs = NAN
        for k in range(MAXP):
            if not live[k]:
                continue
            if ps[k] == 1 and h[t] >= pp[k] + tick:
                if np.isnan(mB) or pp[k] < mB:
                    mB = pp[k]
                if t - pa[k] >= 10 and o[t] <= pp[k]:
                    if np.isnan(hb) or pp[k] > hb:
                        hb = pp[k]
                live[k] = False
            elif ps[k] == -1 and l[t] <= pp[k] - tick:
                if np.isnan(mS) or pp[k] > mS:
                    mS = pp[k]
                if t - pa[k] >= 10 and o[t] >= pp[k]:
                    if np.isnan(hs) or pp[k] < hs:
                        hs = pp[k]
                live[k] = False
        swSSL[t] = mS; swBSL[t] = mB; hitB[t] = hb; hitS[t] = hs
        # nearest targets at the close
        A = atr[t]
        if not np.isnan(A):
            bu = NAN; bd = NAN; nu = NAN; nd = NAN
            for k in range(MAXP):
                if not live[k]:
                    continue
                if ps[k] == 1 and pp[k] > c[t]:
                    if np.isnan(nu) or pp[k] < nu:
                        nu = pp[k]
                    if pp[k] >= c[t] + 0.25 * A and (np.isnan(bu) or pp[k] < bu):
                        bu = pp[k]
                elif ps[k] == -1 and pp[k] < c[t]:
                    if np.isnan(nd) or pp[k] > nd:
                        nd = pp[k]
                    if pp[k] <= c[t] - 0.25 * A and (np.isnan(bd) or pp[k] > bd):
                        bd = pp[k]
            Tup[t] = bu; Tdn[t] = bd
            dupn[t] = (nu - c[t]) / A if not np.isnan(nu) else NAN
            ddnn[t] = (c[t] - nd) / A if not np.isnan(nd) else NAN
        # add swing pools confirmed at t (live from t+1); keep at most 10 live swing pools per side
        for side in (1, -1):
            v = phv5[t] if side == 1 else plv5[t]
            if np.isnan(v):
                continue
            cnt = 0; oldest = -1; oa = 1 << 60
            for k in range(MAXP):
                if live[k] and pk[k] == 0 and ps[k] == side:
                    cnt += 1
                    if pa[k] < oa:
                        oa = pa[k]; oldest = k
            if cnt >= 10 and oldest >= 0:
                live[oldest] = False
            for k in range(MAXP):
                if not live[k]:
                    pp[k] = v; ps[k] = side; pk[k] = 0; pa[k] = t + 1; live[k] = True
                    break
    return Tup, Tdn, dupn, ddnn, swSSL, swBSL, hitB, hitS


def vwap_bands(df, seg):
    tp = (df.high.values + df.low.values + df.close.values) / 3.0
    v = df.volume.values.astype(float)
    v = np.where(v > 0, v, 1e-9)
    key = pd.Series(seg.astype(np.int64) * 100000 + pd.factorize(df.sday)[0])
    g = key.values
    cv = pd.Series(v).groupby(g).cumsum().values
    cpv = pd.Series(v * tp).groupby(g).cumsum().values
    cpv2 = pd.Series(v * tp * tp).groupby(g).cumsum().values
    nb = pd.Series(np.ones(len(v))).groupby(g).cumsum().values
    vw = cpv / cv
    sd = np.sqrt(np.maximum(cpv2 / cv - vw * vw, 0.0))
    ok = nb >= 6
    return np.where(ok, vw, np.nan), np.where(ok, sd, np.nan)


def prior_value_area(df, seg, nbins=50, frac=0.70):
    """VAH/VAL of the previous trading day of the same segment, broadcast to every bar of the current day."""
    n = len(df)
    vah = np.full(n, np.nan); val = np.full(n, np.nan)
    day = pd.factorize(df.sday)[0]
    h = df.high.values; l = df.low.values; vol = df.volume.values.astype(float)
    starts = np.flatnonzero(np.r_[True, (day[1:] != day[:-1]) | (seg[1:] != seg[:-1])])
    ends = np.r_[starts[1:], n]
    prev = None
    for s, e in zip(starts, ends):
        if prev is not None and seg[prev[0]] == seg[s]:
            ps, pe = prev
            lo = l[ps:pe].min(); hi = h[ps:pe].max()
            if hi > lo and vol[ps:pe].sum() > 0:
                edges = np.linspace(lo, hi, nbins + 1)
                prof = np.zeros(nbins)
                for j in range(ps, pe):
                    a, b, vv = l[j], h[j], vol[j]
                    if vv <= 0:
                        continue
                    if b <= a:
                        k = min(int((a - lo) / (hi - lo) * nbins), nbins - 1)
                        prof[k] += vv
                        continue
                    ov = np.clip(np.minimum(edges[1:], b) - np.maximum(edges[:-1], a), 0, None)
                    prof += vv * ov / (b - a)
                poc = int(np.argmax(prof))
                lo_i = hi_i = poc
                tot = prof.sum(); acc = prof[poc]
                while acc < frac * tot and (lo_i > 0 or hi_i < nbins - 1):
                    up = prof[hi_i + 1] if hi_i < nbins - 1 else -1.0
                    dn = prof[lo_i - 1] if lo_i > 0 else -1.0
                    if up >= dn:
                        hi_i += 1; acc += up
                    else:
                        lo_i -= 1; acc += dn
                val[s:e] = edges[lo_i]; vah[s:e] = edges[hi_i + 1]
        prev = (s, e)
    return vah, val


def opening_range(df, tf):
    """ORH/ORL of bars opening in [09:30, 10:00) ET, broadcast to bars of the same day opening at/after 10:00; also
    a flatten flag for the last bar before 16:00 ET."""
    n = len(df)
    orh = np.full(n, np.nan); orl = np.full(n, np.nan)
    mins = df.ts.dt.hour.values * 60 + df.ts.dt.minute.values
    cal = df.ts.dt.normalize().values
    in_or = (mins >= 570) & (mins < 600)
    step = {"5m": 5, "15m": 15}[tf]
    need = 30 // step
    d = pd.DataFrame({"cal": cal, "h": df.high.values, "l": df.low.values, "or": in_or})
    g = d[d["or"]].groupby("cal").agg(h=("h", "max"), l=("l", "min"), k=("h", "size"))
    g = g[g.k == need]
    m = pd.Series(cal).map(g.h).values
    ml = pd.Series(cal).map(g.l).values
    after = mins >= 600
    orh = np.where(after, m, np.nan); orl = np.where(after, ml, np.nan)
    rthflat = (mins + step >= 960) & (mins < 960)
    return orh.astype(float), orl.astype(float), rthflat, mins


def session_bucket(ts):
    hr = ts.dt.hour.values
    b = np.full(len(hr), 4, np.int64)  # THIN [16,18)
    b[(hr >= 18) | (hr < 2)] = 0       # ASIA
    b[(hr >= 2) & (hr < 8)] = 1        # LONDON
    b[(hr >= 8) & (hr < 12)] = 2       # NY_AM
    b[(hr >= 12) & (hr < 16)] = 3      # NY_PM
    return b


SESS_NAMES = ["ASIA", "LONDON", "NY_AM", "NY_PM", "THIN"]


def compute(df, meta):
    o, h, l, c = (df[k].values.astype(float) for k in ("open", "high", "low", "close"))
    v = df.volume.values.astype(float)
    seg = df.seg.values.astype(np.int64)
    atr, tr, e20, e50, e80, rsi, segpos = seg_basic(o, h, l, c, v, seg)
    F = dict(o=o, h=h, l=l, c=c, v=v, seg=seg, segpos=segpos, atr=atr, tr=tr, e20=e20, e50=e50, e80=e80, rsi=rsi)
    F["dh20"] = seg_roll_max_prev(h, segpos, 20); F["dl20"] = seg_roll_min_prev(l, segpos, 20)
    F["dh50"] = seg_roll_max_prev(h, segpos, 50); F["dl50"] = seg_roll_min_prev(l, segpos, 50)
    sma20 = seg_roll_mean(c, segpos, 20); sd20 = seg_roll_std(c, segpos, 20)
    F["sma20"] = sma20; F["bbu"] = sma20 + 2 * sd20; F["bbl"] = sma20 - 2 * sd20
    F["bbw"] = 4 * sd20 / sma20
    F["vsma20"] = seg_roll_mean(v, segpos, 20)
    F["er20"] = seg_er(c, segpos, 20)
    sqrt20 = np.sqrt(20.0)
    c20 = np.r_[np.full(20, np.nan), c[:-20]]
    F["z20"] = np.where(segpos >= 20, (c - c20) / (atr * sqrt20), np.nan)
    c48 = np.r_[np.full(48, np.nan), c[:-48]]
    F["mom48"] = np.where(segpos >= 48, np.sign(c - c48), np.nan)
    F["atr_pct"] = seg_percentrank(atr, 500)
    F["bbw_pct"] = seg_percentrank(np.where(segpos >= 19, F["bbw"], np.nan), 500)
    F["er_pct"] = seg_percentrank(F["er20"], 500)
    F["volreg"] = hysteresis(F["atr_pct"], 20.0, 30.0, 80.0, 70.0, 5, segpos)    # 0 C, 1 N, 2 E
    F["trreg"] = hysteresis(F["er_pct"], 30.0, 40.0, 70.0, 60.0, 5, segpos)     # 0 RANGE, 1 TRANS, 2 TREND
    phv3, phb3, plv3, plb3 = pivots_confirmed(h, l, segpos, 3)
    F.update(phv3=phv3, phb3=phb3, plv3=plv3, plb3=plb3)
    st, ev, evt, lvl, lslb, lshb, lslv, lshv = structure(c, segpos, phv3, phb3, plv3, plb3)
    F.update(struct=st, brk=ev, brktype=evt, brklvl=lvl, lastSLbar=lslb, lastSHbar=lshb)
    phv5, _, plv5, _ = pivots_confirmed(h, l, segpos, 5)
    dayid = pd.factorize(df.sday)[0].astype(np.int64)
    iso = pd.to_datetime(df.sday).dt.isocalendar()
    weekid = (iso.year.values.astype(np.int64) * 100 + iso.week.values.astype(np.int64))
    Tup, Tdn, dupn, ddnn, swS, swB, hitB, hitS = pools(o, h, l, c, atr, segpos, dayid, weekid, phv5, plv5,
                                                       float(meta["tick"]))
    F.update(Tup=Tup, Tdn=Tdn, dupn=dupn, ddnn=ddnn, swSSL=swS, swBSL=swB, hitB=hitB, hitS=hitS, dayid=dayid)
    e80_4 = np.r_[np.full(4, np.nan), e80[:-4]]
    F["htf"] = np.where(segpos >= 84, np.sign(e80 - e80_4), 0.0)
    e50_5 = np.r_[np.full(5, np.nan), e50[:-5]]
    F["tup"] = (e20 > e50) & (e50 > e50_5) & (segpos >= 55)
    F["tdn"] = (e20 < e50) & (e50 < e50_5) & (segpos >= 55)
    F["vwap"], F["vsd"] = vwap_bands(df, seg)
    F["vah"], F["val"] = prior_value_area(df, seg)
    F["sess"] = session_bucket(df.ts)
    F["flat"] = df.flat_before.values.astype(np.bool_)
    if meta["sym"] != "BTC" and meta["tf"] in ("5m", "15m"):
        F["orh"], F["orl"], F["rthflat"], F["mins"] = opening_range(df, meta["tf"])
    else:
        F["orh"] = np.full(len(c), np.nan); F["orl"] = np.full(len(c), np.nan)
        F["rthflat"] = np.zeros(len(c), np.bool_); F["mins"] = df.ts.dt.hour.values * 60 + df.ts.dt.minute.values
    return F
