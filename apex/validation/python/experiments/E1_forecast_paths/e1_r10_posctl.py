"""E1 · R10 (red-team verifier). Usage: python3 -I e1_r10_posctl.py
R10 positive control: can the unchanged E1 harness detect a real drift edge?
Synthetic prices on the real NQ 1h calendar (so clock/day/slot code paths are exercised):
  r_t = mu_t + sigma*eps_t,  mu_t = rho*mu_{t-1} + eta_t (persistent drift), Student-t(4) shocks.
Signal shares s = sd(60*mu)/(sigma*sqrt(60)) of 0 (null), 0.3 and 0.6.
Runs e1_run.run and e1_eval.point_metrics on 3 synthetic 'symbols' per strength (pool of 3) and reports
holdout MAE ratio / Holm p for method c (momentum persistence) and the pre-registered PASS rule."""
import sys, os, tempfile, math
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e1_run as R
import e1_eval as E

base = R.load('NQ_1h')
n = len(base)
orig_load = R.load


def synth(seed, s):
    rng = np.random.default_rng(seed)
    rho = 0.995
    sigma = 0.0025
    sd_mu = s * sigma * math.sqrt(60) / 60.0            # sd of mu_t
    eta = rng.normal(0, sd_mu * math.sqrt(1 - rho ** 2), n)
    mu = np.zeros(n)
    for i in range(1, n):
        mu[i] = rho * mu[i - 1] + eta[i]
    eps = rng.standard_t(4, n) / math.sqrt(2.0)
    r = mu + sigma * eps
    c = 20000 * np.exp(np.cumsum(r))
    o = np.r_[20000, c[:-1]]
    rng2 = np.abs(rng.normal(0, 0.6 * sigma, n))
    d = base.copy()
    d['open'] = o; d['close'] = c
    d['high'] = np.maximum(o, c) * np.exp(rng2); d['low'] = np.minimum(o, c) * np.exp(-np.abs(rng.normal(0, 0.6 * sigma, n)))
    d['volume'] = 1000
    return d


R.OUT = E.OUT = tempfile.mkdtemp(prefix='e1posctl_')
for s in (0.0, 0.3, 0.6):
    names = []
    for j in range(3):
        nm = f'S{int(s * 10)}x{j}_1h'
        R.SPECS[nm] = (0.25, 2.0, 1500, 250, 120)
        d = synth(100 + j + int(s * 1000), s)
        R.load = lambda series, d=d: d
        R.run(nm)
        names.append(nm)
    E.POOLS = {f'SYN{s}': names}
    S = {}
    for nm in names:
        z = dict(np.load(os.path.join(R.OUT, f'{nm}.npz')))
        S[nm] = z
    rows = E.point_metrics(S)
    for H in (20, 60, 120):
        for m in ('c', 'a2', 'g', 'b200'):
            h = next(r for r in rows if r['period'] == 'HOLD' and r['H'] == H and r['m'] == m)
            dv = next(r for r in rows if r['period'] == 'DEV' and r['H'] == H and r['m'] == m)
            ok = h['mae_ratio'] < 1 and h['p_holm'] < 0.05 and h['n_sym_better'] >= 2 and dv['mae_ratio'] < 1
            print(f'signal share {s}: H={H} {m}: hold MAE ratio {h["mae_ratio"]:.3f} [{h["mae_ci"][0]:.3f},{h["mae_ci"][1]:.3f}] '
                  f'p {h["p"]:.3g} Holm {h["p_holm"]:.3g} sym<1 {h["n_sym_better"]}/3 dev {dv["mae_ratio"]:.3f} -> {"PASS" if ok else "fail"}', flush=True)
