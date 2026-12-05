"""E1 · R10 fourth pass. Usage: OPENBLAS_NUM_THREADS=1 python3 -I e1_r10d_mc.py
Writes out/r10d/mc.json. Reads no E1 output; imports the E1 statistics helpers (e1_eval) unchanged.

Supplement to part D of e1_r10d_dependence.py (300/200 replications, wide Monte-Carlo CIs). Same null
data-generating process: a fat-tailed (t4) random walk with AR(1) log-volatility (phi 0.98), ATR-normalized
H-bar moves Y_t on overlapping origins, and two persistent forecasts +delta_t / -delta_t built from past
momentum. Because future moves are conditionally symmetric given the past, E[d_t | F_t] = 0 exactly for
d_t = |Y_t - delta_t| - |Y_t + delta_t|, and d has no autocovariance beyond lag H-1: the setting the
pre-registered test (section 1.4) is meant for.

Measured, with 1000 replications per setting:
  - size of the one-sided 5% DM test exactly as pre-registered (e1_eval.dm_test: Bartlett lag H + HLN);
  - size with the rectangular (truncated, uniform-weight) long-run variance to lag H-1, which is the
    estimator the HLN correction was derived for (negative estimates fall back to Bartlett lag H);
  - coverage of ratio 1 by the 95% circular block-bootstrap CI (e1_eval.cbb_ratio) with blocks 2H
    (pre-registered), 4H and 8H.
Settings mimic the holdouts: n = 2325, H = 20/60/120 (CME 1h, distinct timestamps); n = 7330, H = 60 (CME 5m).
"""
import os, sys, json, math
import numpy as np
import pandas as pd
from scipy import stats
from scipy.signal import lfilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e1_eval as E  # noqa: E402

OUTD = os.path.join(HERE, 'out', 'r10d')
os.makedirs(OUTD, exist_ok=True)
rng = np.random.default_rng(20261203)
E.RNG = np.random.default_rng(20261204)   # the bootstrap stream used by E.cbb_ratio


def rect_p(d, H):
    d = d - d.mean()
    n = len(d)
    v = np.dot(d, d) / n + 2 * sum(np.dot(d[l:], d[:-l]) / n for l in range(1, H))
    if v <= 0:
        return None
    return v


def dm_rect(d, H):
    d = np.asarray(d, float)
    n = len(d)
    v = rect_p(d, H)
    if v is None:
        v = E.nw_var(d, H)
    dm = d.mean() / math.sqrt(v / n) * math.sqrt((n + 1 - 2 * H + H * (H - 1) / n) / n)
    return float(stats.t.cdf(dm, n - 1)), v is None


def one(n, H):
    m = n + H + 300
    eps = rng.normal(0, 0.1, m)
    eps[0] = 0.0
    ls = lfilter([1.0], [1.0, -0.98], eps)
    x = np.exp(ls) * rng.standard_t(4, m) / math.sqrt(2.0)
    C = np.cumsum(x)
    atr = pd.Series(np.abs(x)).ewm(alpha=1 / 14, adjust=False).mean().values
    mom = pd.Series(np.r_[0.0, x[1:] / atr[:-1]]).ewm(span=20, adjust=False).mean().values
    t = np.arange(300, 300 + n)
    Y = (C[t + H] - C[t]) / atr[t]
    delta = 0.8 * math.sqrt(H) * mom[t]
    return np.abs(Y - delta), np.abs(Y + delta)


def run(n, H, reps):
    r_bart = r_rect = n_fallback = 0
    cov = {2: 0, 4: 0, 8: 0}
    for _ in range(reps):
        la, lb = one(n, H)
        d = la - lb
        r_bart += E.dm_test(d, H)[1] < 0.05
        p, fb = dm_rect(d, H)
        r_rect += p < 0.05
        n_fallback += fb
        for k in cov:
            lo, hi = E.cbb_ratio(la, lb, k * H, reps=1000)
            cov[k] += lo <= 1.0 <= hi
    w = lambda c: [round(v, 4) for v in E.wilson(int(c), reps)[1:]]
    rec = dict(n=n, H=H, reps=reps,
               size_bartlett_H=r_bart / reps, size_bartlett_H_ci=w(r_bart),
               size_rect_Hm1=r_rect / reps, size_rect_Hm1_ci=w(r_rect), rect_fallbacks=int(n_fallback))
    for k, c in cov.items():
        rec[f'cbb_cover_{k}H'] = c / reps
        rec[f'cbb_cover_{k}H_ci'] = w(c)
        rec[f'cbb_blocks_{k}H'] = int(math.ceil(n / min(k * H, n // 4)))
    print(rec, flush=True)
    return rec


if __name__ == '__main__':
    out = [run(n, H, 1000) for n, H in ((2325, 20), (2325, 60), (2325, 120), (7330, 60))]
    json.dump(out, open(os.path.join(OUTD, 'mc.json'), 'w'), indent=1)
    print('wrote', os.path.join(OUTD, 'mc.json'))
