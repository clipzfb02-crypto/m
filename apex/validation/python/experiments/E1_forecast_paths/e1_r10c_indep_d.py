#!/usr/bin/env python3
"""E1 · R10 third pass: independent re-implementation of method d and the clock bands U2 and U4.

Methods d (volatility-scaled drift with a time-of-day clock) and the bands that use the clock (U2, U4) were the
only pre-registered components that neither earlier R10 pass re-implemented. This script rebuilds them from the
section 1 text with its own loader, ATR, tercile, slot calendar, clock and rolling quantiles, without importing
any E1 module, and compares with out/results.json and the per-block parameters in out/<series>_meta.json.

  d:   Phat(t,k) - C_t = kappa * clip(z_t, +-3) * sigclk(t,k)
       sigclk(t,k) = C_t * sqrt(ell_t * sum_{j=1..k} v(slot_{t+j}))   (future slots: next active slots)
       z_t = (C_t - C_{t-100}) / (C_t * sqrt(ell_t) * sqrt(100))
       v: bucket mean of squared log returns over bars < T, divided by the overall mean (refit at each T)
       ell: EWMA (half-life 288 bars at 5m, 120 at 1h) of u_t / v(bucket_t)
       kappa: LS through the origin of (C_{s+60}-C_s)/sigclk(s,60) on clip(z_s), s in [600, T-121]
  U4:  RW centre +- 1.2815516 * sigclk(t,k)
  U2:  RW centre + sigclk(t,k) * mean_j q(z_j), z_j = (C_{s+j}-C_s)/sigclk(s,j), j in {10,20,40,60,90,120},
       quantiles of the last W = 2000 realized origins (s <= t-j)
Output: printed and out/r10c/indep_d.json (git-ignored).
Usage: python3 -I e1_r10c_indep_d.py [POOL ...]   (CME_5m CME_1h BTC_1h; default all)
"""
import os, sys, json, glob, math
import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as swv

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out', 'r10c')
os.makedirs(OUT, exist_ok=True)
SP = '/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad'
CME = SP + '/brief/study/amt_data/cme/'
BTCF = SP + '/brief/study/classic_tools/btc_1h.csv'
POOLS = {'CME_5m': ['NQ_5m', 'ES_5m', 'YM_5m', 'RTY_5m', 'CL_5m', 'GC_5m'],
         'CME_1h': ['NQ_1h', 'ES_1h', 'YM_1h', 'RTY_1h', 'CL_1h'], 'BTC_1h': ['BTC_1h']}
HS = (20, 60, 120)
J = (10, 20, 40, 60, 90, 120)
WARMUP = 600
Z128 = 1.2815516


def spec(series):
    if series.endswith('5m'):
        return 2000, 500, 288
    if series.startswith('BTC'):
        return 3000, 2000, 120
    return 1500, 250, 120


def load(series):
    sym, tf = series.split('_')
    if sym == 'BTC':
        df = pd.read_csv(BTCF)
    elif tf == '1h':
        df = pd.read_csv(glob.glob(f'{CME}{sym}/{sym}_1h_*.csv')[0])
    else:
        m = pd.read_csv(glob.glob(f'{CME}{sym}/{sym}_1min_*.csv')[0])
        m['datetime'] = pd.to_datetime(m['datetime'])
        m = m.sort_values('datetime')
        m['b'] = m['datetime'].dt.floor('5min')
        df = m.groupby('b', sort=True).agg(open=('open', 'first'), high=('high', 'max'), low=('low', 'min'),
                                           close=('close', 'last'), volume=('volume', 'sum')).reset_index()
        df = df.rename(columns={'b': 'datetime'})
    df['datetime'] = pd.to_datetime(df['datetime'])
    df = df.sort_values('datetime').drop_duplicates('datetime').reset_index(drop=True)
    dt = df['datetime']
    if sym == 'BTC':
        day = dt.dt.normalize(); slot = dt.dt.hour.values; bucket = slot
    else:
        ny = dt.dt.tz_localize('UTC').dt.tz_convert('America/New_York').dt.tz_localize(None)
        day = (ny + pd.Timedelta(hours=6)).dt.normalize()
        if tf == '5m':
            slot = (ny.dt.hour * 12 + ny.dt.minute // 5).values
            bucket = (ny.dt.hour * 60 + ny.dt.minute).values // 30
        else:
            slot = ny.dt.hour.values; bucket = slot
    df['day'] = day.values
    df['slot'] = np.asarray(slot, int)
    df['bucket'] = np.asarray(bucket, int)
    return df


def wilder_atr(h, l, c, n=14):
    tr = np.empty(len(c))
    tr[0] = h[0] - l[0]
    tr[1:] = np.maximum(h[1:] - l[1:], np.maximum(np.abs(h[1:] - c[:-1]), np.abs(l[1:] - c[:-1])))
    a = np.empty(len(c))
    a[0] = tr[0]
    al = 1.0 / n
    for i in range(1, len(c)):
        a[i] = a[i - 1] + al * (tr[i] - a[i - 1])
    return a


def tercile(x, w=500):
    out = np.full(len(x), -1, np.int8)
    for s in range(w - 1, len(x), 20000):
        e = min(len(x), s + 20000)
        win = swv(x, w)[s - w + 1:e - w + 1]          # windows ending at s..e-1
        r = ((win < win[:, -1:]).sum(1) + 1) / w
        out[s:e] = np.where(r < 1 / 3, 0, np.where(r < 2 / 3, 1, 2))
    return out


def ewma(x, hl, x0):
    a = 1 - 0.5 ** (1.0 / hl)
    out = np.empty(len(x))
    prev = x0
    for i in range(len(x)):
        xi = x[i]
        if not np.isnan(xi):
            prev = prev + a * (xi - prev)
        out[i] = prev
    return out


def prepare(series):
    df = load(series)
    T0, R, hl = spec(series)
    C = df['close'].values.astype(float)
    n = len(C)
    atr = wilder_atr(df['high'].values.astype(float), df['low'].values.astype(float), C)
    vt = tercile(atr / C)
    u = np.r_[np.nan, np.diff(np.log(C)) ** 2]
    first = df.iloc[:2000]
    nd = first['day'].nunique()
    cnt = first.groupby('slot')['day'].nunique()
    active = np.sort(cnt[cnt >= 0.5 * nd].index.values)
    A = len(active)
    slot = df['slot'].values
    p = np.searchsorted(active, slot, side='right') - 1
    p[p < 0] = A - 1
    bucket_of = {s: b for s, b in zip(df['slot'].values, df['bucket'].values)}
    act_bucket = np.array([bucket_of[s] for s in active])
    org = np.arange(T0, n - 120)
    split = T0 + len(org) // 2
    blocks = list(range(T0, org[-1] + 1, R))
    nb = df['bucket'].max() + 1
    sig = {k: np.full(n, np.nan) for k in set(J) | set(HS)}
    zz = np.full(n, np.nan)
    dT = {H: np.full(n, np.nan) for H in HS}
    kap = []
    for bi, T in enumerate(blocks):
        E = blocks[bi + 1] if bi + 1 < len(blocks) else org[-1] + 1
        uu, bb = u[1:T], df['bucket'].values[1:T]
        mu = np.nanmean(uu)
        v = np.ones(nb)
        for b in range(nb):
            sel = bb == b
            if sel.sum() >= 5:
                v[b] = uu[sel].mean() / mu
        ell = ewma(u / v[df['bucket'].values], hl, mu)
        va = v[act_bucket]
        cum = np.r_[0.0, np.cumsum(np.tile(va, 1 + (125 + A) // A + 1))]

        def sclk(t, k):
            return C[t] * np.sqrt(ell[t] * (cum[p[t] + 1 + k] - cum[p[t] + 1]))

        def z(t):
            return np.clip((C[t] - C[t - 100]) / (C[t] * np.sqrt(ell[t]) * 10.0), -3, 3)

        tr = np.arange(WARMUP, T - 120)
        y = (C[tr + 60] - C[tr]) / sclk(tr, 60)
        ztr = z(tr)
        kappa = float(np.sum(y * ztr) / np.sum(ztr * ztr))
        kap.append(kappa)
        t = np.arange(T, E)
        zt = z(t)
        zz[t] = zt
        for k in sig:
            sig[k][t] = sclk(t, k)
        for H in HS:
            dT[H][t] = kappa * zt * sig[H][t]
    Y = {k: np.full(n, np.nan) for k in set(J) | set(HS)}
    for k in Y:
        Y[k][:n - k] = C[k:] - C[:n - k]
    return dict(df=df, C=C, atr=atr, vt=vt, org=org, split=split, sig=sig, dT=dT, Y=Y, kappa=kap, n=n)


def rolling_q_lag(x, lag, W, idx, qs=(0.1, 0.5, 0.9)):
    """Quantiles of x[i-lag-W+1 .. i-lag] for each i in idx (NaN if incomplete)."""
    out = np.full((len(idx), len(qs)), np.nan)
    ok = idx - lag - W + 1 >= 0
    ii = idx[ok]
    res = np.empty((len(ii), len(qs)))
    for s in range(0, len(ii), 4000):
        e = min(len(ii), s + 4000)
        starts = ii[s:e] - lag - W + 1
        win = x[starts[:, None] + np.arange(W)[None, :]]
        res[s:e] = np.quantile(win, qs, axis=1).T
    out[ok] = res
    return out


def evaluate(pool, P):
    orig = json.load(open(os.path.join(HERE, 'out', 'results.json')))
    rp = {(r['H']): r for r in orig['point'] if r['pool'] == pool and r['period'] == 'HOLD' and r['m'] == 'd'}
    rb = {(r['sch'], r['k']): r for r in orig['bands'] if r['pool'] == pool and r['m'] == 'rw'}
    res = dict(point={}, bands={}, kappa={})
    names = POOLS[pool]
    for H in HS:
        cm, cr, per = [], [], {}
        for s in names:
            q = P[s]
            t = q['org'][q['org'] >= q['split']]
            Y = q['Y'][H][t]
            em = np.abs(q['dT'][H][t] - Y) / q['atr'][t]
            er = np.abs(Y) / q['atr'][t]
            per[s] = float(em.mean() / er.mean())
            ts = q['df']['datetime'].values[t]
            cm.append(pd.Series(em, index=ts, name=s)); cr.append(pd.Series(er, index=ts, name=s))
        M = pd.concat(cm, axis=1); Rr = pd.concat(cr, axis=1)
        ok = (M.notna().sum(axis=1) >= math.ceil(len(names) / 2)).values
        ratio = float(M.mean(axis=1).values[ok].sum() / Rr.mean(axis=1).values[ok].sum())
        res['point'][H] = dict(mae_ratio=ratio, orig=rp[H]['mae_ratio'], per=per, per_orig={k: v['mae'] for k, v in rp[H]['per'].items()})
    for s in names:
        meta = json.load(open(os.path.join(HERE, 'out', f'{s}_meta.json')))
        ko = np.array([b['kappa'] for b in meta['blocks']])
        kn = np.array(P[s]['kappa'])
        res['kappa'][s] = dict(nblocks=len(kn), nblocks_orig=len(ko), max_abs_diff=float(np.max(np.abs(kn - ko))) if len(kn) == len(ko) else None,
                               median=float(np.median(kn)), min=float(kn.min()), max=float(kn.max()))
    for sch in ('U4', 'U2'):
        for k in HS:
            covs, vts = [], []
            for s in names:
                q = P[s]
                org = q['org']
                hold = org >= q['split']
                ii = np.where(hold)[0]
                to = org[ii]
                if sch == 'U4':
                    lo = -Z128 * q['sig'][k][to]; hi = -lo
                else:
                    key = ('U2q', s)
                    if key not in q:
                        qs = 0
                        for j in J:
                            zj = q['Y'][j][org] / q['sig'][j][org]
                            qs = qs + rolling_q_lag(zj, j, 2000, ii)
                        q[key] = qs / len(J)
                    qs = q[key]
                    lo = qs[:, 0] * q['sig'][k][to]; hi = qs[:, 2] * q['sig'][k][to]
                y = q['Y'][k][to]
                valid = ~np.isnan(lo)
                covs.append(((y >= lo) & (y <= hi))[valid]); vts.append(q['vt'][to][valid])
            cov = np.concatenate(covs); vt = np.concatenate(vts)
            o = rb[(sch, k)]
            res['bands'][f'{sch}_{k}'] = dict(cov=float(cov.mean()), n=int(len(cov)),
                                              cov_vt=[float(cov[vt == v].mean()) for v in (0, 1, 2)],
                                              orig=o['cov'], n_orig=o['n'], cov_vt_orig=[o['cov_vt'].get(str(v)) for v in (0, 1, 2)])
    return res


def main():
    pools = sys.argv[1:] or list(POOLS)
    allres = {}
    fp = os.path.join(OUT, 'indep_d.json')
    if os.path.exists(fp):
        allres = json.load(open(fp))
    for pool in pools:
        P = {s: prepare(s) for s in POOLS[pool]}
        r = evaluate(pool, P)
        allres[pool] = r
        print('==', pool)
        for H, x in r['point'].items():
            print(f"  d MAE ratio H={H}: indep {x['mae_ratio']:.5f}  orig {x['orig']:.5f}  per-symbol max |diff| "
                  f"{max(abs(x['per'][s] - x['per_orig'][s]) for s in x['per']):.2e}")
        for s, x in r['kappa'].items():
            print(f"  kappa {s}: blocks {x['nblocks']}/{x['nblocks_orig']} max|diff| {x['max_abs_diff']} median {x['median']:.3f} range [{x['min']:.3f}, {x['max']:.3f}]")
        for key, x in r['bands'].items():
            print(f"  {key}: cov {x['cov']:.4f} (orig {x['orig']:.4f}) n {x['n']}/{x['n_orig']} terciles "
                  + '/'.join(f'{c:.3f}' for c in x['cov_vt']) + ' (orig ' + '/'.join(f'{c:.3f}' for c in x['cov_vt_orig']) + ')')
        with open(fp, 'w') as fh:
            json.dump(allres, fh, indent=1, default=float)


if __name__ == '__main__':
    main()
