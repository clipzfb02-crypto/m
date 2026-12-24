"""E1 · R10 second pass (red-team verifier). Usage: python3 -I e1_r10b_indep_ef.py [POOL ...]
Independent re-implementation, from the report's section 1 text only (it does not import e1_run or
e1_eval), of the DOL-relevant methods e (state drift) and f (target bridge), the random-walk MAE, and
the U3 band (random-walk centre, W = 2000 -> 667 per tercile) holdout coverage at k = 20/60/120.
Plain per-bar loops are used on purpose, so the vectorised code in e1_run is checked by different code.
Prints holdout MAE ratios (pooled over the cross-sectional mean per timestamp, >= half of the symbols)
and per-symbol ratios, to compare with out/results.json. Writes nothing.
Pools: CME_1h (default), BTC_1h, CME_5m.
"""
import sys, glob, math
import numpy as np
import pandas as pd

SP = '/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad'
CME = SP + '/brief/study/amt_data/cme/'
BTCF = SP + '/brief/study/classic_tools/btc_1h.csv'
K = 120
P = 5
HS = (20, 60, 120)
EDGES = [0, 0.5, 1, 1.5, 2, 3, 4, 6, 10, math.inf]
CFG = {'5m': (2000, 500), '1h': (1500, 250), 'BTC': (3000, 2000)}
WARM = 600


def load(sym, tf):
    if sym == 'BTC':
        d = pd.read_csv(BTCF)
    elif tf == '1h':
        d = pd.read_csv(glob.glob(CME + f'{sym}/{sym}_1h_*.csv')[0])
    else:
        m = pd.read_csv(glob.glob(CME + f'{sym}/{sym}_1min_*.csv')[0])
        m['datetime'] = pd.to_datetime(m['datetime'])
        m['b'] = m['datetime'].dt.floor('5min')
        d = m.groupby('b', sort=True).agg(open=('open', 'first'), high=('high', 'max'), low=('low', 'min'),
                                          close=('close', 'last')).reset_index().rename(columns={'b': 'datetime'})
    d['datetime'] = pd.to_datetime(d['datetime'])
    d = d.sort_values('datetime').reset_index(drop=True)
    if sym == 'BTC':
        day = d['datetime'].dt.normalize()
    else:   # CME trading day starts 18:00 New York
        ny = d['datetime'].dt.tz_localize('UTC').dt.tz_convert('America/New_York').dt.tz_localize(None)
        day = (ny + pd.Timedelta(hours=6)).dt.normalize()
    d['day'] = day
    return d


def build(sym, tf):
    d = load(sym, tf)
    h, l, c = (d[k].to_numpy(float) for k in ('high', 'low', 'close'))
    n = len(c)
    # Wilder ATR(14)
    atr = np.empty(n)
    atr[0] = h[0] - l[0]
    for i in range(1, n):
        tr = max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1]))
        atr[i] = atr[i - 1] + (tr - atr[i - 1]) / 14.0
    # volatility tercile: percentile rank of atr/c among the trailing 500 values (incl. current)
    x = atr / c
    vt = np.full(n, -1)
    for i in range(499, n):
        w = x[i - 499:i + 1]
        r = (np.sum(w < x[i]) + 0.5 * (np.sum(w == x[i]) + 1)) / 500.0   # average rank / count
        vt[i] = 0 if r < 1 / 3 else (1 if r < 2 / 3 else 2)
    # structure: pivots (confirmed P bars later), BOS bias, nearest unbroken swing levels
    bias = np.zeros(n, int)
    nsh = np.full(n, np.nan)
    nsl = np.full(n, np.nan)
    b = 0
    last_sh = last_sl = None
    sh_broken = sl_broken = True
    open_sh, open_sl = [], []
    for t in range(n):
        i = t - P                                            # candidate pivot bar, confirmed now
        if i >= P:
            if h[i] > h[i - P:i].max() and h[i] >= h[i + 1:i + P + 1].max():
                last_sh, sh_broken = h[i], False
                open_sh = (open_sh + [h[i]])[-50:]
            if l[i] < l[i - P:i].min() and l[i] <= l[i + 1:i + P + 1].min():
                last_sl, sl_broken = l[i], False
                open_sl = (open_sl + [l[i]])[-50:]
        if not sh_broken and c[t] > last_sh:
            b, sh_broken = 1, True
        if not sl_broken and c[t] < last_sl:
            b, sl_broken = -1, True
        bias[t] = b
        open_sh = [v for v in open_sh if v > h[t]]
        open_sl = [v for v in open_sl if v < l[t]]
        if open_sh:
            nsh[t] = min(open_sh)
        if open_sl:
            nsl[t] = max(open_sl)
    # prior-day high/low not yet taken today
    day = d['day'].to_numpy()
    pdh = np.full(n, np.nan)
    pdl = np.full(n, np.nan)
    prev_hi = prev_lo = np.nan
    cur_hi = cur_lo = np.nan
    run_hi = run_lo = np.nan
    for t in range(n):
        if t == 0 or day[t] != day[t - 1]:
            prev_hi, prev_lo = cur_hi, cur_lo
            cur_hi, cur_lo = h[t], l[t]
            run_hi, run_lo = h[t], l[t]
        else:
            cur_hi, cur_lo = max(cur_hi, h[t]), min(cur_lo, l[t])
            run_hi, run_lo = cur_hi, cur_lo
        if not np.isnan(prev_hi) and run_hi < prev_hi:
            pdh[t] = prev_hi
        if not np.isnan(prev_lo) and run_lo > prev_lo:
            pdl[t] = prev_lo
    tgt = np.full(n, np.nan)
    for t in range(n):
        if bias[t] == 1:
            cands = [v for v in (nsh[t], pdh[t]) if not np.isnan(v)]
            if cands:
                tgt[t] = min(cands)
        elif bias[t] == -1:
            cands = [v for v in (nsl[t], pdl[t]) if not np.isnan(v)]
            if cands:
                tgt[t] = max(cands)
    bucket = np.full(n, -1)
    for t in range(n):
        if not np.isnan(tgt[t]):
            dist = abs(tgt[t] - c[t]) / atr[t]
            for j in range(len(EDGES) - 1):
                if EDGES[j] <= dist < EDGES[j + 1]:
                    bucket[t] = j
                    break
    hit = np.full(n, 10 ** 6)
    for t in range(n - K):
        if np.isnan(tgt[t]):
            continue
        seg = h[t + 1:t + K + 1] >= tgt[t] if bias[t] == 1 else l[t + 1:t + K + 1] <= tgt[t]
        w = np.flatnonzero(seg)
        if len(w):
            hit[t] = w[0] + 1
    key = 'BTC' if sym == 'BTC' else tf
    T0, R = CFG[key]
    org = np.arange(T0, n - K)
    split = org[0] + len(org) // 2
    hold = org[org >= split]
    fc = {(m, H): np.zeros(len(hold)) for m in ('e', 'f') for H in HS}
    state = np.where(vt >= 0, 3 * (bias + 1) + vt, -1)
    for T in range(T0, org[-1] + 1, R):
        blk = hold[(hold >= T) & (hold < T + R)]
        if len(blk) == 0:
            continue
        tr = np.arange(WARM, T - K)
        # e: state means of the k-bar move in ATR units, >= 300 training origins
        M = {}
        for H in HS:
            mv = (c[tr + H] - c[tr]) / atr[tr]
            for s_ in range(9):
                sel = state[tr] == s_
                M[(s_, H)] = mv[sel].mean() if sel.sum() >= 300 else 0.0
        # f: reach rate and median hit time per distance bucket, >= 50 training origins
        pr, ks = {}, {}
        for bk in range(len(EDGES) - 1):
            sel = bucket[tr] == bk
            if sel.sum() < 50:
                for H in HS:
                    pr[(bk, H)] = 0.0
                ks[bk] = float(K)
                continue
            hh = hit[tr][sel]
            for H in HS:
                pr[(bk, H)] = float(np.mean(hh <= H))
            hk = hh[hh <= K]
            ks[bk] = float(np.median(hk)) if len(hk) else float(K)
        pos = np.searchsorted(hold, blk)
        for H in HS:
            for jj, t in zip(pos, blk):
                if state[t] >= 0:
                    fc[('e', H)][jj] = atr[t] * M[(state[t], H)]
                if bucket[t] >= 0:
                    fc[('f', H)][jj] = pr[(bucket[t], H)] * (tgt[t] - c[t]) * min(1.0, H / ks[bucket[t]])
    out = {'time': d['datetime'].to_numpy()[hold], 'tgt_cov': float(np.mean(bucket[org] >= 0))}
    for H in HS:
        y = c[hold + H] - c[hold]
        a = atr[hold]
        out[('rw', H)] = np.abs(y) / a
        for m in ('e', 'f'):
            out[(m, H)] = np.abs(fc[(m, H)] - y) / a
    # U3 band, RW centre: z_s = (C_{s+k} - C_s)/ATR_s, realized at s + k <= t, same tercile as t, last 667
    allz = {k: (c[org + k] - c[org]) / atr[org] for k in HS}
    vto = vt[org]
    for k in HS:
        cov = np.full(len(hold), np.nan)
        zk = allz[k]
        idx_by_g = {g: np.flatnonzero(vto == g) for g in (0, 1, 2)}
        for jj, t in enumerate(hold):
            g = vt[t]
            if g < 0:
                continue
            i_t = t - org[0]
            pool = idx_by_g[g]
            pool = pool[pool <= i_t - k]                    # realized by bar t
            if len(pool) < 667:
                continue
            q10, q90 = np.quantile(zk[pool[-667:]], [0.1, 0.9])
            cov[jj] = float(q10 <= zk[i_t] <= q90)
        out[('u3', k)] = cov
    return out


def pooled(S, names, m, H):
    cm = pd.concat([pd.Series(S[s][(m, H)], index=S[s]['time']) for s in names], axis=1)
    cr = pd.concat([pd.Series(S[s][('rw', H)], index=S[s]['time']) for s in names], axis=1)
    ok = cm.notna().sum(axis=1) >= math.ceil(len(names) / 2)
    return float(cm.mean(axis=1)[ok].sum() / cr.mean(axis=1)[ok].sum()), float(cr.mean(axis=1)[ok].mean())


if __name__ == '__main__':
    pools = {'CME_1h': [(s, '1h') for s in ('NQ', 'ES', 'YM', 'RTY', 'CL')],
             'BTC_1h': [('BTC', '1h')],
             'CME_5m': [(s, '5m') for s in ('NQ', 'ES', 'YM', 'RTY', 'CL', 'GC')]}
    for pool in (sys.argv[1:] or ['CME_1h']):
        S = {f'{s}_{tf}': build(s, tf) for s, tf in pools[pool]}
        names = list(S)
        print(pool, 'target coverage', {s: round(S[s]['tgt_cov'], 3) for s in names})
        for H in HS:
            for m in ('e', 'f'):
                r, rw = pooled(S, names, m, H)
                per = {s: round(float(np.mean(S[s][(m, H)]) / np.mean(S[s][('rw', H)])), 4) for s in names}
                print(f'{pool} H={H} {m}: pooled MAE ratio {r:.4f} (RW MAE {rw:.3f}) per {per}', flush=True)
        for k in HS:
            cv = np.concatenate([S[s][('u3', k)] for s in names])
            print(f'{pool} U3 rw k={k}: coverage {np.nanmean(cv):.4f} n {int(np.sum(~np.isnan(cv)))}', flush=True)
