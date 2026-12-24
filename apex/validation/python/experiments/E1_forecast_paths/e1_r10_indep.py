"""E1 · R10 (red-team verifier). Usage: python3 -I e1_r10_indep.py [out.json]
R10 independent re-implementation of the E1 headline point-forecast numbers.
Written from the report's section 1 definitions, without importing e1_run / e1_eval.
Methods: rw, a2, b100, b50, c0, c (fitted decay). Holdout MAE ratio, per symbol and pooled.
"""
import glob, json, sys, math
import numpy as np, pandas as pd

SP = '/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad'
CME = SP + '/brief/study/amt_data/cme/'
BTC = SP + '/brief/study/classic_tools/btc_1h.csv'
K = 120
HL = [1, 2, 3, 5, 8, 12, 20, 30, 50, 80, 120, 200, 500, np.inf]
T0R = {'5m': (2000, 500), '1h': (1500, 250), 'BTC': (3000, 2000)}


def load(sym, tf):
    if sym == 'BTC':
        d = pd.read_csv(BTC)
    elif tf == '1h':
        d = pd.read_csv(glob.glob(CME + f'{sym}/{sym}_1h_*.csv')[0])
    else:
        m = pd.read_csv(glob.glob(CME + f'{sym}/{sym}_1min_*.csv')[0])
        m['datetime'] = pd.to_datetime(m['datetime'])
        m['b'] = m['datetime'].dt.floor('5min')
        d = m.groupby('b').agg(open=('open', 'first'), high=('high', 'max'), low=('low', 'min'),
                               close=('close', 'last'), volume=('volume', 'sum')).reset_index().rename(columns={'b': 'datetime'})
    d['datetime'] = pd.to_datetime(d['datetime'])
    return d.sort_values('datetime').reset_index(drop=True)


def rma_atr(h, l, c, n=14):
    tr = np.empty(len(c))
    tr[0] = h[0] - l[0]
    tr[1:] = np.maximum.reduce([h[1:] - l[1:], np.abs(h[1:] - c[:-1]), np.abs(l[1:] - c[:-1])])
    a = np.empty(len(c))
    a[0] = tr[0]
    al = 1.0 / n
    for i in range(1, len(c)):
        a[i] = a[i - 1] + al * (tr[i] - a[i - 1])
    return a


def ols_slope(c, L):
    s = pd.Series(c)
    idx = pd.Series(np.arange(len(c), dtype=float))
    cov = s.rolling(L).cov(idx)
    var = (L * L - 1) / 12.0 * L / (L - 1)   # sample variance of 0..L-1 (ddof=1), matches rolling cov ddof=1
    return (cov / var).values


def ema(x, span):
    a = 2.0 / (span + 1)
    out = np.empty(len(x))
    out[0] = x[0]
    for i in range(1, len(x)):
        out[i] = out[i - 1] + a * (x[i] - out[i - 1])
    return out


def series(sym, tf, HS=(20, 60, 120)):
    key = 'BTC' if sym == 'BTC' else tf
    T0, R = T0R[key]
    d = load(sym, tf)
    h, l, c = (d[k].values.astype(float) for k in ('high', 'low', 'close'))
    n = len(c)
    A = rma_atr(h, l, c)
    D = np.r_[0.0, np.diff(c)]
    x = np.r_[0.0, D[1:] / A[:-1]]
    m = ema(x, 20)
    b100, b50 = ols_slope(c, 100), ols_slope(c, 50)
    org = np.arange(T0, n - K)
    split = org[0] + len(org) // 2
    hold = org >= split
    out = {'time': d['datetime'].values[org][hold], 'n_hold': int(hold.sum())}
    r12 = 0.5 ** (1 / 12)
    # walk-forward params per block
    mu = np.full(len(org), np.nan); cb = np.full(len(org), np.nan); cphi = np.full(len(org), np.nan)
    for T in range(T0, org[-1] + 1, R):
        tr = np.arange(600, T - K)          # s + 120 <= T - 1
        mu_T = np.mean(D[tr + 1] / A[tr])
        # c: c_k = sum m_s * y_{s,k} / sum m_s^2,  y_{s,k} = D[s+k]/A[s]
        Y = np.stack([D[tr + k] / A[tr] for k in range(1, K + 1)], axis=1)
        ck = (m[tr] @ Y) / np.sum(m[tr] ** 2)
        best = None
        for hl in HL:
            phi = 1.0 if np.isinf(hl) else 0.5 ** (1 / hl)
            g = phi ** np.arange(K)
            bb = (ck @ g) / (g @ g)
            sse = np.sum((ck - bb * g) ** 2)
            if best is None or sse < best[0]:
                best = (sse, bb, phi)
        sl = (org >= T) & (org < T + R)
        mu[sl] = mu_T; cb[sl] = best[1]; cphi[sl] = best[2]
    for H in HS:
        t = org[hold]
        Yh = c[t + H] - c[t]
        At = A[t]
        fc = {
            'rw': np.zeros(len(t)),
            'a2': mu[hold] * At * H,
            'b100': b100[t] * H,
            'b50': b50[t] * H,
            'c0': At * m[t] * (1 - r12 ** H) / (1 - r12),
            'c': At * cb[hold] * m[t] * np.where(cphi[hold] == 1.0, H, (1 - cphi[hold] ** H) / (1 - np.where(cphi[hold] == 1.0, 0.5, cphi[hold]))),
        }
        for k_, f in fc.items():
            out[(k_, H)] = np.abs(f - Yh) / At
    return out


def pooled_ratio(S, names, m, H):
    cols_m = [pd.Series(S[s][(m, H)], index=S[s]['time']) for s in names]
    cols_r = [pd.Series(S[s][('rw', H)], index=S[s]['time']) for s in names]
    M = pd.concat(cols_m, axis=1); Rr = pd.concat(cols_r, axis=1)
    ok = M.notna().sum(axis=1) >= math.ceil(len(names) / 2)
    return float(M.mean(axis=1)[ok].sum() / Rr.mean(axis=1)[ok].sum()), float(Rr.mean(axis=1)[ok].mean())


if __name__ == '__main__':
    pools = {'CME_5m': [(s, '5m') for s in ['NQ', 'ES', 'YM', 'RTY', 'CL', 'GC']],
             'CME_1h': [(s, '1h') for s in ['NQ', 'ES', 'YM', 'RTY', 'CL']],
             'BTC_1h': [('BTC', '1h')]}
    res = {}
    for pool, lst in pools.items():
        S = {f'{s}_{tf}': series(s, tf) for s, tf in lst}
        names = list(S)
        for H in (20, 60, 120):
            for m in ('a2', 'b50', 'b100', 'c0', 'c'):
                r, rwm = pooled_ratio(S, names, m, H)
                per = {s: float(np.mean(S[s][(m, H)]) / np.mean(S[s][('rw', H)])) for s in names}
                res[f'{pool}|{H}|{m}'] = dict(ratio=r, rw_mae=rwm, per=per)
                print(pool, H, m, f'{r:.4f}', 'rwMAE', f'{rwm:.3f}', {k: round(v, 3) for k, v in per.items()}, flush=True)
        print(pool, 'n_hold', {s: S[s]['n_hold'] for s in names}, flush=True)
    import os
    od = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'r10_clean')
    os.makedirs(od, exist_ok=True)
    json.dump(res, open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(od, 'indep.json'), 'w'), indent=1)
