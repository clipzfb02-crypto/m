#!/usr/bin/env python3
"""R10 end-to-end lookahead test for E1 (stronger than e1_verify's truncation tests).

Replace every bar after bar X with an unrelated synthetic price path (new random-walk
multiplier on O/H/L/C, shuffled volume), keep the timestamps, run the complete
e1_run.run() pipeline (features, all walk-forward refits, g weights, IS fit), and compare
with the run on the real data.

Must hold if there is no lookahead:
  - WF_dT_*, WF_dJ_* and sig_* identical at every origin t <= X (forecasts use bars <= t and
    parameters from bars < T <= t);
  - WF_pm_* identical where t + H <= X (path MAE uses realized bars up to t + H);
  - IS_* identical on all dev origins when X >= split (IS fit uses bars < split);
  - Y_j identical where t + j <= X (sanity: the perturbation really starts after X).
And, as a positive control, forecasts at origins > X must differ.

Usage: python3 -I r10_lookahead.py SERIES [SERIES ...]
"""
import os, sys, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'E1_forecast_paths'))
import e1_run as R  # noqa: E402

_real_load = R.load


def perturbed(series, X, seed=7):
    d = _real_load(series).copy()
    rng = np.random.default_rng(seed)
    n = len(d)
    m = np.ones(n)
    steps = rng.normal(0, 0.004, n - X - 1)
    m[X + 1:] = np.exp(np.cumsum(steps)) * rng.uniform(0.9, 1.1)
    for k in ('open', 'high', 'low', 'close'):
        d[k] = d[k].values * m
    wig = 1 + np.abs(rng.normal(0, 0.002, n))
    wig[:X + 1] = 1.0
    d['high'] = d['high'].values * wig
    d['low'] = d['low'].values / wig
    v = d['volume'].values.copy()
    v[X + 1:] = rng.permutation(v[X + 1:])
    d['volume'] = v
    return d


def run_with(series, loader, outdir):
    R.load = loader
    R.OUT = outdir
    try:
        R.run(series)
    finally:
        R.load = _real_load
    return dict(np.load(os.path.join(outdir, f'{series}.npz')))


def check(series, frac=0.6):
    tick, cost, T0, Rr, hl = R.SPECS[series]
    n = len(_real_load(series))
    org = np.arange(T0, n - R.KMAX)
    split = int(org[0] + len(org) // 2)
    X = int(org[0] + frac * len(org))          # inside the holdout, after the split
    with tempfile.TemporaryDirectory() as ta, tempfile.TemporaryDirectory() as tb:
        A = run_with(series, _real_load, ta)
        B = run_with(series, lambda s: perturbed(s, X), tb)
    t = A['org']
    assert np.array_equal(t, B['org'])
    bad, n_checked, n_changed_after = [], 0, 0
    for k in A:
        a, b = A[k], B[k]
        if k.startswith(('WF_dT_', 'WF_dJ_', 'sig_')):
            sel = t <= X
            same = np.array_equal(a[sel], b[sel], equal_nan=True)
            n_checked += 1
            if not same:
                bad.append((k, int(np.sum(a[sel] != b[sel]))))
            if k.startswith('WF_dT_') and not k.startswith('WF_dT_rw_'):
                n_changed_after += int(not np.allclose(a[t > X], b[t > X]))
        elif k.startswith('WF_pm_'):
            H = int(k.split('_')[-1])
            sel = t + H <= X
            n_checked += 1
            if not np.array_equal(a[sel], b[sel], equal_nan=True):
                bad.append((k, int(np.sum(a[sel] != b[sel]))))
        elif k.startswith('IS_'):
            n_checked += 1
            if not np.array_equal(a, b, equal_nan=True):
                bad.append((k, int(np.sum(a != b))))
        elif k.startswith('Y_'):
            j = int(k.split('_')[1])
            sel = t + j <= X
            n_checked += 1
            if not np.array_equal(a[sel], b[sel]):
                bad.append((k, 'Y changed before X: perturbation leaked'))
    print(f'{series}: X = bar {X} (split {split}, n {n}); arrays checked {n_checked}; '
          f'mismatches at origins <= X: {bad if bad else "none"}; '
          f'positive control: {n_changed_after} non-rw WF_dT arrays changed after X')
    return not bad


if __name__ == '__main__':
    ok = all(check(s) for s in (sys.argv[1:] or ['NQ_1h']))
    print('LOOKAHEAD TEST', 'PASS' if ok else 'FAIL')
