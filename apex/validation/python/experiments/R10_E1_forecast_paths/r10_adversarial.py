#!/usr/bin/env python3
"""R10 adversarial tests of the E1 evaluation code (e1_eval.py).

T1  Band causality: rolling_q / rolling_q_group at origin index i may only use residuals of
    origins <= i - k (realized by t). Perturb every residual from position q0 on; quantiles at
    positions < q0 + k must not move; positions >= q0 + k must (positive control).
T2  Reference values: wilson (hand-computed), holm / bh (hand-computed), dm_test with H = 1
    equals a one-sided t-test up to the HLN factor, dsr(sr = sr0) = 0.5.
T3  DM size under the null with OVERLAPPING H-step outcomes and a PERSISTENT signal
    (the E1 situation): two forecasts +/-delta*s_t with s_t AR(1); E[loss diff] = 0 by symmetry.
    Report the one-sided rejection rate at 5% (nominal 0.05).
T4  Coverage of the circular block bootstrap CI of the MAE ratio (block 2H, as in E1) under
    the same DGP (true ratio = 1): nominal 0.95.

Usage: python3 -I r10_adversarial.py [nsim]
"""
import os, sys, math
import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'E1_forecast_paths'))
import e1_eval as E  # noqa: E402

rng = np.random.default_rng(12345)
RESULTS = []


def rec(name, ok, detail=''):
    RESULTS.append((name, ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")


def t1_band_causality():
    n, k, W = 3000, 60, 400
    z = rng.standard_t(4, n)
    g = rng.integers(0, 3, n)
    q0 = 1700
    z2 = z.copy()
    z2[q0:] = rng.standard_t(4, n - q0) * 5 + 3
    Q1, Q2 = E.rolling_q(z, k, W, E.QS), E.rolling_q(z2, k, W, E.QS)
    pre = slice(0, q0 + k)
    same = np.array_equal(Q1[pre], Q2[pre], equal_nan=True)
    moved = not np.allclose(Q1[q0 + k + W // 2:], Q2[q0 + k + W // 2:])
    rec('T1a rolling_q causal', same and moved, f'(unchanged before q0+k: {same}; changes after: {moved})')
    G1, G2 = E.rolling_q_group(z, g, k, W // 3, E.QS), E.rolling_q_group(z2, g, k, W // 3, E.QS)
    same = np.array_equal(G1[pre], G2[pre], equal_nan=True)
    moved = not np.allclose(G1[q0 + k + W:], G2[q0 + k + W:])
    rec('T1b rolling_q_group causal', same and moved, f'(unchanged before q0+k: {same}; changes after: {moved})')
    # boundary: the residual at position i-k must be usable at i, the one at i-k+1 must not
    z3 = z.copy(); i = 2500
    z3[i - k + 1] = 1e6
    rec('T1c rolling_q excludes origin i-k+1', np.array_equal(E.rolling_q(z3, k, W, E.QS)[i], Q1[i]))
    z4 = z.copy(); z4[i - k] = 1e6
    rec('T1d rolling_q includes origin i-k', E.rolling_q(z4, k, W, (1.0,))[i, 0] == 1e6)
    z5 = z.copy(); z5[i - k - W] = 1e6
    rec('T1e rolling_q window is exactly W', E.rolling_q(z5, k, W, (1.0,))[i, 0] < 1e6)


def t2_reference():
    p, lo, hi = E.wilson(8, 10)
    rec('T2a wilson(8,10)', abs(lo - 0.4902) < 1e-3 and abs(hi - 0.9433) < 1e-3, f'({lo:.4f}, {hi:.4f}); ref (0.4902, 0.9433)')
    ps = np.array([0.01, 0.04, 0.03, 0.005])
    # Holm: sorted .005,.01,.03,.04 -> .02,.03,.06,.06 ; BH: .02,.02,.04,.04
    rec('T2b holm', np.allclose(E.holm(ps), [0.03, 0.06, 0.06, 0.02]), str(E.holm(ps)))
    rec('T2c bh', np.allclose(E.bh(ps), [0.02, 0.04, 0.04, 0.02]), str(E.bh(ps)))
    # independent DM: Bartlett LRV with L = H lags (E1 uses lag H, not H-1), HLN factor, t(n-1)
    for H in (1, 20, 60):
        d = rng.normal(-0.05, 1, 3000)
        d = np.convolve(d, np.ones(H) / H, mode='same') if H > 1 else d
        n = len(d); dc = d - d.mean()
        g = [np.dot(dc[l:], dc[:n - l]) / n for l in range(H + 1)]
        lrv = g[0] + 2 * sum((1 - l / (H + 1)) * g[l] for l in range(1, H + 1))
        ref = d.mean() / math.sqrt(lrv / n) * math.sqrt((n + 1 - 2 * H + H * (H - 1) / n) / n)
        dm, p = E.dm_test(d, H)
        rec(f'T2d dm_test(H={H}) = independent HAC-DM', abs(dm - ref) < 1e-9 and abs(p - stats.t.cdf(ref, n - 1)) < 1e-12,
            f'(dm {dm:.5f} vs {ref:.5f})')
    srs = rng.normal(0, 0.1, 33)
    _, sr0 = E.dsr(0.0, 100, 0, 3, srs)
    val, _ = E.dsr(sr0, 100, 0, 3, srs)
    rec('T2e dsr(sr = sr0) = 0.5', abs(val - 0.5) < 1e-9, f'({val:.6f})')


def sim_dgp(n, H, delta, phi):
    e = rng.standard_t(5, n + H) / math.sqrt(5 / 3)
    cs = np.r_[0, np.cumsum(e)]
    Y = cs[np.arange(n) + H + 1] - cs[np.arange(n) + 1]
    s = np.empty(n); s[0] = rng.normal()
    u = rng.normal(0, math.sqrt(1 - phi * phi), n)
    for i in range(1, n):
        s[i] = phi * s[i - 1] + u[i]
    f = delta * math.sqrt(H) * s
    return Y, f


def t3_t4(nsim):
    for n, H, phi, label in ((2325, 60, 0.95, 'CME-1h-like n=2325 H=60 AR(0.95)'),
                             (2325, 60, 0.995, 'CME-1h-like n=2325 H=60 AR(0.995)'),
                             (7330, 60, 0.95, 'CME-5m-like n=7330 H=60 AR(0.95)')):
        rej, cover = 0, 0
        for _ in range(nsim):
            Y, f = sim_dgp(n, H, 0.15, phi)
            l1, l2 = np.abs(Y - f), np.abs(Y + f)
            _, p = E.dm_test(l1 - l2, H)
            rej += p < 0.05
            lo, hi = E.cbb_ratio(l1, l2, 2 * H, reps=300)
            cover += lo <= 1.0 <= hi
        r, c = rej / nsim, cover / nsim
        se_r, se_c = math.sqrt(0.05 * 0.95 / nsim), math.sqrt(0.95 * 0.05 / nsim)
        print(f'  {label}: DM one-sided size {r:.3f} (nominal 0.05, MC s.e. {se_r:.3f}); '
              f'CBB(2H) ratio-CI coverage {c:.3f} (nominal 0.95, s.e. {se_c:.3f})')
        RESULTS.append((f'T3/T4 {label}', (r, c)))


if __name__ == '__main__':
    nsim = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    t1_band_causality()
    t2_reference()
    t3_t4(nsim)
