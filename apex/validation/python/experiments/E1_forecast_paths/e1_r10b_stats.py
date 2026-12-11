"""E1 · R10 second pass (red-team verifier). Usage: python3 -I e1_r10b_stats.py
Statistics robustness on the original forecasts (out/*.npz). Writes nothing.
  1. 'Significantly worse' claims: holdout MAE-ratio CI with moving blocks of 2H (as reported), 4H and 8H,
     for every cell whose reported CI excludes 1 on the worse side, for f, e and the near-RW methods
     (a2, c, d, g).
  2. Power of the pre-registered test to detect a 2% MAE reduction at H = 60: one-sided HAC/HLN DM as in
     section 1.4, using the observed loss-differential variance of each method, at alpha = 0.05 unadjusted
     and at the first Holm step (0.05/33).
  3. Monte-Carlo stability of the economic count 'CI lower bound > 0': e1_eval.economics rerun with five
     bootstrap seeds (the report used one).
  4. Coverage sampling uncertainty of the band calibration verdicts: the reported weekly-block CIs.
"""
import os, sys, json, math
import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e1_eval as E  # noqa: E402

rng = np.random.default_rng(31)


def mbb(a, b, L, reps=1000):
    n = len(a)
    ca, cb = np.r_[0, np.cumsum(a)], np.r_[0, np.cumsum(b)]
    nb = int(np.ceil(n / L))
    st = rng.integers(0, n - L + 1, size=(reps, nb))
    r = (ca[st + L] - ca[st]).sum(1) / (cb[st + L] - cb[st]).sum(1)
    return np.percentile(r, [2.5, 97.5])


def hac_se(d, h):
    u = d - d.mean()
    n = len(u)
    s = u @ u / n + 2 * sum((1 - j / (h + 1)) * (u[j:] @ u[:-j]) / n for j in range(1, h + 1))
    corr = math.sqrt((n + 1 - 2 * h + h * (h - 1) / n) / n)
    return math.sqrt(s / n) / corr          # se such that stat = mean / se


if __name__ == '__main__':
    S = E.load_all()
    R = json.load(open(os.path.join(E.OUT, 'results.json')))
    P = {(r['pool'], r['H'], r['m']): r for r in R['point'] if r['period'] == 'HOLD'}
    print('1. cells with reported CI > 1 (f, e, a2, c, d, g): lower CI bound at blocks 2H / 4H / 8H')
    for (pool, H, m), r in sorted(P.items()):
        if m in ('f', 'e', 'a2', 'c', 'd', 'g') and r['mae_ci'][0] > 1:
            am, ar = E.pooled_series(S, E.POOLS[pool], m, H, 'HOLD', 'abs')
            los = [mbb(am, ar, L)[0] for L in (2 * H, 4 * H, 8 * H)]
            print(f'   {pool} H={H} {m}: ratio {r["mae_ratio"]:.4f}, reported CI [{r["mae_ci"][0]:.4f}, {r["mae_ci"][1]:.4f}] '
                  f'| lower bound 2H {los[0]:.4f} 4H {los[1]:.4f} 8H {los[2]:.4f}', flush=True)
    print('2. power to detect a 2% MAE reduction (one-sided DM), unadjusted alpha 0.05 / first Holm step 0.05/33')
    za, zh = stats.norm.ppf(0.95), stats.norm.ppf(1 - 0.05 / 33)
    for pool in E.POOLS:
        for H in (20, 60, 120):
            line = []
            for m in ('a2', 'c', 'd', 'e', 'g'):
                am, ar = E.pooled_series(S, E.POOLS[pool], m, H, 'HOLD', 'abs')
                se = hac_se(am - ar, H)
                shift = 0.02 * ar.mean() / se
                line.append(f'{m} {stats.norm.cdf(shift - za):.2f}/{stats.norm.cdf(shift - zh):.2f}')
            print(f'   {pool} H={H}: ' + ', '.join(line), flush=True)
    print('3. economic trials with CI lower bound > 0, by bootstrap seed')
    for seed in (20261127, 1, 2, 3, 4):
        E.RNG = np.random.default_rng(seed)
        ec = E.economics(S)
        pos = [(r['pool'], r['H'], r['m']) for r in ec if r['ci'][0] > 0]
        print(f'   seed {seed}: {len(pos)} -> {pos}; max DSR {max(r["dsr"] for r in ec):.3f}', flush=True)
    print('4. band coverage, RW centre, W = 2000: point [weekly-block 95% CI] at k = 20 / 60 / 120')
    for r in R['bands']:
        if r['m'] == 'rw' and r['sch'] in ('U2', 'U3', 'U4') and r['k'] in (20, 60, 120):
            print(f"   {r['pool']} {r['sch']} k={r['k']}: {r['cov']:.3f} [{r['cov_ci'][0]:.3f}, {r['cov_ci'][1]:.3f}]")
