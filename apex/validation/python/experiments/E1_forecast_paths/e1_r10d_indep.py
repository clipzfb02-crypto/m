"""E1 · R10 fourth pass (red-team verifier). Usage: python3 -I e1_r10d_indep.py
Independent re-computation, from the raw CSV files, of a representative headline subset. It imports no E1
module and reads no E1 output: its own loader, Wilder ATR, OLS slope, EMA momentum, origin and holdout
split, pooling, DM test, moving-block bootstrap (not E1's circular one), rolling quantiles and tercile rank,
all written from section 1 of the report.
Cells: CME 1h and BTC 1h pools, H = 20 / 60 / 120:
  - random-walk MAE (ATR units), holdout;
  - pooled holdout MAE ratios of b100 (OLS drift) and c0 (engine-style momentum) vs the RW, with a
    moving-block bootstrap CI (block 2H) and the one-sided HAC/HLN DM p;
  - U0 band coverage (RW centre, W = 2000, k = H) overall and per volatility tercile.
Writes out/r10d/indep.json.
"""
import os, glob, json, math
import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as swv
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
OUTD = os.path.join(HERE, 'out', 'r10d')
os.makedirs(OUTD, exist_ok=True)
SP = '/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad'
CME = SP + '/brief/study/amt_data/cme/'
BTC = SP + '/brief/study/classic_tools/btc_1h.csv'
rng = np.random.default_rng(424242)
POOLS = {'CME_1h': (['NQ', 'ES', 'YM', 'RTY', 'CL'], 1500), 'BTC_1h': (['BTC'], 3000)}
KMAX = 120


def load(sym):
    f = BTC if sym == 'BTC' else glob.glob(CME + f'{sym}/{sym}_1h_*.csv')[0]
    d = pd.read_csv(f)
    d['ts'] = pd.to_datetime(d['datetime'])
    d = d.sort_values('ts').drop_duplicates('ts', keep='first').reset_index(drop=True)
    return d


def wilder_atr(h, l, c, n=14):
    tr = np.empty(len(c))
    tr[0] = h[0] - l[0]
    tr[1:] = np.maximum(h[1:] - l[1:], np.maximum(np.abs(h[1:] - c[:-1]), np.abs(l[1:] - c[:-1])))
    out = np.empty(len(c))
    out[0] = tr[0]
    a = 1.0 / n
    for i in range(1, len(c)):
        out[i] = out[i - 1] + a * (tr[i] - out[i - 1])
    return out


def ema(x, span):
    a = 2.0 / (span + 1)
    out = np.empty(len(x))
    out[0] = x[0]
    for i in range(1, len(x)):
        out[i] = out[i - 1] + a * (x[i] - out[i - 1])
    return out


def ols_slope(c, L, t):
    """slope of c[t-L+1..t] on 0..L-1, by centred regression."""
    w = swv(c, L)[t - L + 1]
    x = np.arange(L) - (L - 1) / 2.0
    return (w - w.mean(1, keepdims=True)) @ x / (x @ x)


def pct_rank(x, W, t):
    """(#{window < x_t} + 1) / W over the window x[t-W+1..t] (pandas rolling rank, pct, no ties)."""
    out = np.full(len(t), np.nan)
    ok = t >= W - 1
    tt = t[ok]
    res = np.empty(len(tt))
    for a in range(0, len(tt), 4000):
        b = tt[a:a + 4000]
        win = swv(x, W)[b - W + 1]
        res[a:a + 4000] = ((win < x[b][:, None]).sum(1) + 1) / W
    out[ok] = res
    return out


def series(sym, T0):
    d = load(sym)
    O, Hh, Ll, C = (d[k].to_numpy(float) for k in ('open', 'high', 'low', 'close'))
    n = len(C)
    A = wilder_atr(Hh, Ll, C)
    x = np.zeros(n)
    x[1:] = (C[1:] - C[:-1]) / A[:-1]
    m = ema(x, 20)
    t = np.arange(T0, n - KMAX)
    split = T0 + len(t) // 2
    rec = dict(t=t, ts=d['ts'].to_numpy()[t], hold=t >= split, A=A[t], C=C, Afull=A)
    r = pct_rank(A / C, 500, t)
    rec['vt'] = np.where(np.isnan(r), -1, np.where(r < 1 / 3, 0, np.where(r < 2 / 3, 1, 2)))
    for H in (20, 60, 120):
        Y = C[t + H] - C[t]
        b100 = ols_slope(C, 100, t) * H
        g = np.sum(0.5 ** (np.arange(H) / 12.0))
        c0 = A[t] * m[t] * g
        rec[H] = dict(Y=Y, rw=np.abs(Y) / A[t], b100=np.abs(b100 - Y) / A[t], c0=np.abs(c0 - Y) / A[t])
    return rec


def pooled(R, names, H, key):
    cm = [pd.Series(R[s][H][key][R[s]['hold']], index=R[s]['ts'][R[s]['hold']]) for s in names]
    cr = [pd.Series(R[s][H]['rw'][R[s]['hold']], index=R[s]['ts'][R[s]['hold']]) for s in names]
    M, Q = pd.concat(cm, axis=1).sort_index(), pd.concat(cr, axis=1).sort_index()
    ok = (M.notna().sum(1) >= math.ceil(len(names) / 2)).to_numpy()
    return M.mean(1).to_numpy()[ok], Q.mean(1).to_numpy()[ok]


def dm_hln(d, h):
    n = len(d)
    u = d - d.mean()
    g0 = u @ u / n
    lrv = g0 + 2 * sum((1 - j / (h + 1)) * (u[j:] @ u[:-j]) / n for j in range(1, h + 1))
    stat = d.mean() / math.sqrt(lrv / n) * math.sqrt((n + 1 - 2 * h + h * (h - 1) / n) / n)
    return float(stats.t.cdf(stat, n - 1))


def mbb(a, b, L, reps=2000):
    n = len(a)
    ca, cb = np.r_[0, np.cumsum(a)], np.r_[0, np.cumsum(b)]
    st = rng.integers(0, n - L + 1, size=(reps, int(np.ceil(n / L))))
    r = (ca[st + L] - ca[st]).sum(1) / (cb[st + L] - cb[st]).sum(1)
    return [float(np.percentile(r, 2.5)), float(np.percentile(r, 97.5))]


def u0_cov(rec, k, W=2000):
    """RW-centred U0: quantiles 10/50/90 of z_s = Y_s/ATR_s over the last W WF origins realized at t (s <= t-k)."""
    z = rec[k]['Y'] / rec['A']
    n = len(z)
    i = np.arange(n)
    ok = (i - k - W + 1 >= 0) & rec['hold']
    idx = i[ok]
    lo = np.empty(len(idx)); hi = np.empty(len(idx))
    for a in range(0, len(idx), 3000):
        b = idx[a:a + 3000]
        win = swv(z, W)[b - k - W + 1]          # z[s] for s in [t-k-W+1, t-k]
        q = np.quantile(win, [0.1, 0.9], axis=1)  # linear interpolation, as pandas
        lo[a:a + 3000], hi[a:a + 3000] = q[0], q[1]
    cov = (z[idx] >= lo) & (z[idx] <= hi)
    return cov, rec['vt'][idx]


if __name__ == '__main__':
    out = {}
    for pool, (names, T0) in POOLS.items():
        R = {s: series(s, T0) for s in names}
        for s in names:
            print(pool, s, 'origins', len(R[s]['t']), 'holdout', int(R[s]['hold'].sum()),
                  'holdout start', str(R[s]['ts'][R[s]['hold']][0])[:16], flush=True)
        for H in (20, 60, 120):
            rec = {}
            for key in ('b100', 'c0'):
                am, ar = pooled(R, names, H, key)
                rec[key] = dict(ratio=float(am.sum() / ar.sum()), ci=mbb(am, ar, 2 * H), p=dm_hln(am - ar, H))
            rec['rw_mae'] = float(ar.mean())
            covs, vts = zip(*(u0_cov(R[s], H) for s in names))
            cv, vt = np.concatenate(covs), np.concatenate(vts)
            rec['U0_cov'] = float(cv.mean())
            rec['U0_cov_vt'] = [float(cv[vt == v].mean()) for v in (0, 1, 2)]
            out[f'{pool}_H{H}'] = rec
            print(f"{pool} H={H}: RW MAE {rec['rw_mae']:.3f} | b100 {rec['b100']['ratio']:.4f} "
                  f"[{rec['b100']['ci'][0]:.3f}, {rec['b100']['ci'][1]:.3f}] p={rec['b100']['p']:.3g} | c0 {rec['c0']['ratio']:.4f} "
                  f"[{rec['c0']['ci'][0]:.3f}, {rec['c0']['ci'][1]:.3f}] p={rec['c0']['p']:.3g} | U0 cov {rec['U0_cov']:.3f} "
                  f"terciles {'/'.join(f'{x:.3f}' for x in rec['U0_cov_vt'])}", flush=True)
    json.dump(out, open(os.path.join(OUTD, 'indep.json'), 'w'), indent=1)
    print('wrote', os.path.join(OUTD, 'indep.json'))
