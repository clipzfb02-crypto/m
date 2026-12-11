#!/usr/bin/env python3
"""E1 · R10 third pass: check report statements that the first two passes did not list against out/results.json.
Read-only; prints one line per claim. Usage: python3 -I e1_r10c_claims.py
"""
import os, json
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, 'out', 'results.json')))
P = [r for r in R['point'] if r['period'] == 'HOLD']
HS = (20, 60, 120)


def rng(xs):
    return f'{min(xs):.4f}-{max(xs):.4f}'


# 1. every nominal p < 0.05 on any loss (MAE, RMSE, path-MAE), holdout
for key in ('p', 'p_sq', 'p_pm'):
    hits = [(r['pool'], r['H'], r['m'], round(r[key], 4), round(r[key + '_holm'], 3)) for r in P if r[key] < 0.05]
    print(f'1. holdout {key} < 0.05:', hits or 'none')
# 2. family ranges, CI bounds
for fam, ms in (('b', ['b50', 'b100', 'b200', 'bL100']), ('c0', ['c0']), ('f', ['f']), ('e', ['e'])):
    rows = [r for r in P if r['m'] in ms]
    print(f'2. {fam}: MAE {rng([r["mae_ratio"] for r in rows])}; CI lower bound > 1 in '
          f'{sum(r["mae_ci"][0] > 1 for r in rows)}/{len(rows)}; path-MAE {rng([r["pmae_ratio"] for r in rows])}; '
          f'symbols < 1: {sum(r["n_sym_better"] for r in rows)}')
# 3. costs in ATR (round trip) per series
costs = {}
for r in R['econ']:
    for s, v in r['per'].items():
        costs.setdefault(s, []).append(v['cost_atr'])
print('3. round-trip cost (ATR):', {s: f'{min(v):.3f}-{max(v):.3f}' for s, v in costs.items()})
# 4. band terciles at every k (rw centre), worst deviation and where
for r in R['bands']:
    if r['m'] != 'rw' or r['k'] != 20 or r['sch'] not in ('U2', 'U0', 'U3'):
        continue
rows = {}
for r in R['bands']:
    if r['m'] == 'rw':
        rows.setdefault((r['pool'], r['sch']), {})[r['k']] = r
for (pool, sch), d in sorted(rows.items()):
    terc = [(abs(v - 0.8), k, t, v) for k in HS for t, v in d[k]['cov_vt'].items()]
    w = max(terc)
    covs = [d[k]['cov'] for k in HS]
    spread60 = max(d[60]['cov_vt'].values()) - min(d[60]['cov_vt'].values())
    ok = all(abs(c - 0.8) <= 0.05 for c in covs) and w[0] <= 0.08
    print(f'4. {pool} {sch}: cov {"/".join(f"{c:.3f}" for c in covs)} worst tercile dev {100 * w[0]:.1f} pp '
          f'(k={w[1]}, tercile {w[2]}, cov {w[3]:.3f}); k=60 spread {100 * spread60:.1f} pp; pass {ok}')
# 5. U0 low / high tercile deviation across k and pools (report 11.4: 2-18 pp low, 4-9 pp high)
lo = [0.8 - d[k]['cov_vt']['0'] for (pool, sch), d in rows.items() if sch == 'U0' for k in HS]
hi = [d[k]['cov_vt']['2'] - 0.8 for (pool, sch), d in rows.items() if sch == 'U0' for k in HS]
print(f'5. U0 W=2000: low tercile under-coverage {100 * min(lo):.1f}-{100 * max(lo):.1f} pp; '
      f'high tercile over-coverage {100 * min(hi):.1f}-{100 * max(hi):.1f} pp')
# 6. directional accuracy ranges at H=60 and always-up
for pool in ('CME_5m', 'CME_1h', 'BTC_1h'):
    rs = [r for r in R['dir'] if r['period'] == 'HOLD' and r['pool'] == pool and r['H'] == 60]
    print(f'6. {pool} H=60 acc {rng([r["acc"] for r in rs])}, always-up {rs[0]["acc_up"]:.3f}, '
          f'beats up (CI>0): {[r["m"] for r in rs if r["diff_ci"][0] > 0] or "none"}; '
          f'worse (CI<0): {[(r["m"], round(r["diff_up"], 3)) for r in rs if r["diff_ci"][1] < 0]}')
# 7. economics weeks per pool
for pool in ('CME_5m', 'CME_1h', 'BTC_1h'):
    rs = [r for r in R['econ'] if r['pool'] == pool]
    print(f'7. {pool}: weeks per trial {sorted(set(r["n_weeks"] for r in rs))}, max DSR {max(r["dsr"] for r in rs):.3f}')
# 8. band width at k=60 (rw, U3) and q50 exceedance
for r in R['bands']:
    if r['m'] == 'rw' and r['sch'] in ('U0', 'U3') and r['k'] in (60, 120):
        print(f'8. {r["pool"]} {r["sch"]} k={r["k"]}: width {r["width"]:.2f} ATR, q50 exceed {r["med"]:.3f}')
