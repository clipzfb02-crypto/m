"""K6 MATH checks (PREREG section MATH): sign convention, synthetic VECM information shares, WPC identity, Epps."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
from k6common import xcorr, vecm_shares, vecm_bic, dump, SEED

rng = np.random.default_rng(SEED)
out = {}

# 1. cross-correlation sign convention: y_t = x_{t-1} + e  -> corr(y_t, x_{t-k}) peaks at k = +1
n_days, per = 50, 1000
N = n_days * per
x = rng.standard_normal(N); e = rng.standard_normal(N)
y = np.r_[0.0, x[:-1]] + e
G = {"time": np.arange(N), "r_a": y, "r_b": x, "sync": np.ones(N, bool), "run": np.zeros(N, int),
     "gday_a": (np.datetime64("2026-01-01") + (np.arange(N) // per).astype("timedelta64[D]")).astype("datetime64[ns]")}
df, reps = xcorr(G, lags=range(-3, 4), B=200, hac=True)
out["sign_convention"] = {"rho_by_k": dict(zip(df.k.tolist(), df.rho.round(4).tolist())),
                          "expected_peak_k": 1, "peak_k": int(df.k[df.rho.idxmax()]),
                          "theory_rho_at_1": 1 / np.sqrt(2)}

# 2. synthetic VECMs
def sim(case, T=200_000):
    m = np.cumsum(rng.standard_normal(T))
    if case == "i_p1_leads":           # p1 = m_t, p2 = m_{t-1} + small noise
        p1 = m.copy(); p2 = np.r_[m[0], m[:-1]] + 0.3 * rng.standard_normal(T)
    elif case == "ii_equal_timing_noise_ratio4":   # both see m_t, var(e2) = 4 var(e1)
        p1 = m + 0.5 * rng.standard_normal(T); p2 = m + 1.0 * rng.standard_normal(T)
    elif case == "iii_noisy_leader":   # extra (not pre-registered): p1 leads but is noisy, p2 lags but is clean
        p1 = m + 1.0 * rng.standard_normal(T); p2 = np.r_[m[0], m[:-1]] + 0.25 * rng.standard_normal(T)
    return p1, p2

out["vecm_synthetic"] = {}
for case in ("i_p1_leads", "ii_equal_timing_noise_ratio4", "iii_noisy_leader"):
    p1, p2 = sim(case)
    valid = np.ones(len(p1), bool); valid[0] = False
    run = np.zeros(len(p1), int)
    p = vecm_bic(p1, p2, valid, run, pmax=10)
    r = vecm_shares(p1, p2, valid, run, p)
    out["vecm_synthetic"][case] = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}

# 3. WPC identity
D, S = 300, 46
r = rng.standard_normal((D, S)) * 0.001
R = r.sum(1)
wpc = (np.sign(R)[:, None] * r).sum(0) / np.abs(R).sum()
vs = (r ** 2).sum(0) / (r ** 2).sum()
out["wpc_identity"] = {"sum_wpc": float(wpc.sum()), "sum_vs": float(vs.sum())}

# 4. Epps effect: correlated BMs observed at Poisson trade times, last-trade sampling on a minute grid
days, secs = 40, 1380 * 60
T = days * secs
z1 = rng.standard_normal(T); z2 = 0.9 * z1 + np.sqrt(1 - 0.81) * rng.standard_normal(T)
m1 = np.cumsum(z1); m2 = np.cumsum(z2)

def last_trade(m, mean_gap):
    trade = rng.random(len(m)) < 1.0 / mean_gap
    trade[0] = True
    idx = np.where(trade, np.arange(len(m)), 0)
    idx = np.maximum.accumulate(idx)
    return m[idx]

o1 = last_trade(m1, 20); o2 = last_trade(m2, 60)
epps = {}
for dmin in (1, 2, 5, 15, 30, 60):
    step = 60 * dmin
    g = np.arange(step - 1, T, step)
    # drop returns spanning day boundaries
    a = np.diff(o1[g]); b = np.diff(o2[g])
    keep = (g[1:] // secs) == (g[:-1] // secs)
    epps[dmin] = round(float(np.corrcoef(a[keep], b[keep])[0, 1]), 4)
out["epps_sim"] = {"true_rho": 0.9, "mean_gap_s": [20, 60], "rho_hat_by_minutes": epps}

dump("math_checks.json", out)
import json; print(json.dumps(out, indent=1, default=str))
