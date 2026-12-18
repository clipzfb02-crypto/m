#!/usr/bin/env python3
"""E1 · R10 third pass: independent checks of g's purged weights, the economic check, the DSR and the
directional Wilson cells. No E1 module is imported.

  g     Rebuild every walk-forward g weight from the stored component forecasts (b100, c, d, e, f): for block T,
        beta_c = clip(sum f*y / sum f^2, 0, 1) over WF origins s <= T-121 (needs >= 1000), f and y in ATR units;
        g = (1/5) sum_c beta_c * component. Compare with the stored g forecasts and the weights in *_meta.json.
  econ  Raw opens from my own loader; non-overlapping holdout origins (every H-th origin, same phase as E1);
        enter O[t+1], exit O[t+H+1] in the forecast's direction; costs per side NQ 2, ES 1.25, YM 2, RTY 2,
        CL 1.25, GC 1.25 ticks (ticks NQ/ES 0.25, YM 1, RTY 0.1, CL 0.01, GC 0.1), BTC 5 bp. Equal-weight mean
        per trade (ATR units), weekly block bootstrap CI (own RNG, 2000 reps), weekly Sharpe and the
        Bailey-Lopez de Prado DSR with N = 33 trials per pool.
  dir   Wilson intervals of the non-overlapping per-symbol directional accuracy.
Output: printed and out/r10c/econ_g.json (git-ignored).
Usage: python3 -I e1_r10c_econ_g.py
"""
import os, sys, json, math
import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from e1_r10c_indep_d import load, POOLS  # own loader (third pass), not E1's  # noqa: E402

OUT = os.path.join(HERE, 'out', 'r10c')
os.makedirs(OUT, exist_ok=True)
HS = (20, 60, 120)
VAR = ['a2', 'b50', 'b100', 'b200', 'bL100', 'c0', 'c', 'd', 'e', 'f', 'g']
GC5 = ['b100', 'c', 'd', 'e', 'f']
TICK = {'NQ': 0.25, 'ES': 0.25, 'YM': 1.0, 'RTY': 0.1, 'CL': 0.01, 'GC': 0.1}
COST_TICKS = {'NQ': 2.0, 'ES': 1.25, 'YM': 2.0, 'RTY': 2.0, 'CL': 1.25, 'GC': 1.25}
RNG = np.random.default_rng(7)


def wilson(k, n, z=1.959963985):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, c - h, c + h


def dsr(sr, T, skew, kurt, trials):
    N = len(trials)
    g = 0.5772156649015329
    sr0 = np.std(trials, ddof=1) * ((1 - g) * stats.norm.ppf(1 - 1 / N) + g * stats.norm.ppf(1 - 1 / (N * math.e)))
    return float(stats.norm.cdf((sr - sr0) * math.sqrt(T - 1) / math.sqrt(1 - skew * sr + (kurt - 1) / 4 * sr ** 2)))


def g_check(z, meta):
    org = z['org']
    A = z['atr'].astype(float)
    T0 = meta['T0']
    out = dict(max_abs_w_diff=0.0, max_rel_fc_diff=0.0, zero_weight_blocks=0, nblocks=len(meta['blocks']))
    for H in HS:
        y = z[f'Y_{H}'].astype(float) / A
        comp = {c: z[f'WF_dT_{c}_{H}'].astype(float) for c in GC5}
        g_new = np.zeros(len(org))
        for bi, blk in enumerate(meta['blocks']):
            T = blk['T']
            E = meta['blocks'][bi + 1]['T'] if bi + 1 < len(meta['blocks']) else org[-1] + 1
            tr = (org >= T0) & (org <= T - 121)
            w = {}
            for c in GC5:
                f = comp[c][tr] / A[tr]
                den = np.sum(f * f)
                w[c] = float(np.clip(np.sum(f * y[tr]) / den, 0, 1)) if (tr.sum() >= 1000 and den > 0) else 0.0
            wo = blk['g'][str(H)]
            out['max_abs_w_diff'] = max(out['max_abs_w_diff'], max(abs(w[c] - wo[c]) for c in GC5))
            out['zero_weight_blocks'] += int(all(v == 0 for v in w.values()))
            sl = (org >= T) & (org < E)
            g_new[sl] = sum(w[c] * comp[c][sl] for c in GC5) / len(GC5)
        g_old = z[f'WF_dT_g_{H}'].astype(float)
        scale = np.maximum(np.abs(g_old), 1e-6 * A)
        out['max_rel_fc_diff'] = max(out['max_rel_fc_diff'], float(np.max(np.abs(g_new - g_old) / scale)))
    return out


def main():
    orig = json.load(open(os.path.join(HERE, 'out', 'results.json')))
    oe = {(r['pool'], r['H'], r['m']): r for r in orig['econ']}
    od = {(r['pool'], r['H'], r['m']): r for r in orig['dir'] if r['period'] == 'HOLD'}
    res = dict(g={}, econ={}, dir={})
    for pool, names in POOLS.items():
        Z = {s: np.load(os.path.join(HERE, 'out', f'{s}.npz')) for s in names}
        M = {s: json.load(open(os.path.join(HERE, 'out', f'{s}_meta.json'))) for s in names}
        D = {s: load(s) for s in names}
        for s in names:
            res['g'][s] = g_check(Z[s], M[s])
            print('g', s, res['g'][s], flush=True)
        rows = []
        for H in HS:
            for m in VAR:
                per_mean, frames = {}, []
                for s in names:
                    z, d = Z[s], D[s]
                    sym = s.split('_')[0]
                    O = d['open'].values.astype(float)
                    assert np.allclose(d['close'].values[z['org']], z['close']), s
                    hold = np.where(~z['dev'])[0]
                    ii = hold[hold % H == 0]
                    t = z['org'][ii]
                    ok = t + H + 1 <= len(O) - 1
                    ii, t = ii[ok], t[ok]
                    sgn = np.sign(z[f'WF_dT_{m}_{H}'][ii].astype(float))
                    keep = sgn != 0
                    ii, t, sgn = ii[keep], t[keep], sgn[keep]
                    ent, ex = O[t + 1], O[t + H + 1]
                    cps = 5e-4 * ent if sym == 'BTC' else COST_TICKS[sym] * TICK[sym]
                    pnl = (sgn * (ex - ent) - 2 * cps) / z['atr'][ii].astype(float)
                    per_mean[s] = float(pnl.mean()) if len(pnl) else np.nan
                    frames.append(pd.DataFrame({'wk': pd.to_datetime(z['time'][ii]).to_period('W').astype(str), 's': s, 'p': pnl}))
                Tr = pd.concat(frames)
                mean = float(np.nanmean(list(per_mean.values())))
                wsum = Tr.groupby(['wk', 's']).p.sum().unstack().fillna(0.0)
                wcnt = Tr.groupby(['wk', 's']).p.count().unstack().fillna(0.0)
                weekly = wsum.mean(axis=1).values
                S, Cn = wsum.values, wcnt.values
                bs = np.empty(2000)
                for b in range(2000):
                    k = RNG.integers(0, len(S), len(S))
                    ss, cc = S[k].sum(0), Cn[k].sum(0)
                    bs[b] = np.mean(ss[cc > 0] / cc[cc > 0])
                sr = weekly.mean() / weekly.std(ddof=1)
                rows.append(dict(H=H, m=m, mean=mean, ci=[float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
                                 n=int(len(Tr)), weeks=int(len(weekly)), sr=float(sr), skew=float(stats.skew(weekly)),
                                 kurt=float(stats.kurtosis(weekly, fisher=False))))
        srs = np.array([r['sr'] for r in rows])
        for r in rows:
            r['dsr'] = dsr(r['sr'], r['weeks'], r['skew'], r['kurt'], srs)
            o = oe[(pool, r['H'], r['m'])]
            r.update(mean_orig=o['mean_trade_atr'], ci_orig=o['ci'], dsr_orig=o['dsr'], n_orig=o['n_trades'])
        res['econ'][pool] = rows
        dm = max(abs(r['mean'] - r['mean_orig']) for r in rows)
        dd = max(abs(r['dsr'] - r['dsr_orig']) for r in rows)
        print(f'econ {pool}: max|mean diff| {dm:.2e}, max|DSR diff| {dd:.2e}, trades equal: {all(r["n"] == r["n_orig"] for r in rows)}, '
              f'weeks {rows[0]["weeks"]}', flush=True)
        print('   CI > 0 (own bootstrap):', [(r['H'], r['m'], round(r['mean'], 3), [round(x, 3) for x in r['ci']]) for r in rows if r['ci'][0] > 0])
        print('   CI > 0 (E1 bootstrap): ', [(r['H'], r['m']) for r in rows if r['ci_orig'][0] > 0])
        print('   max DSR', round(max(r['dsr'] for r in rows), 3), 'positive means', sum(r['mean'] > 0 for r in rows), '/', len(rows))
        # directional Wilson cells (non-overlapping), recomputed from forecasts and realized moves
        cells = []
        for H in HS:
            for m in VAR:
                for s in names:
                    z = Z[s]
                    hold = np.where(~z['dev'])[0]
                    ii = hold[hold % H == 0]
                    fd = np.sign(z[f'WF_dT_{m}_{H}'][ii]); yd = np.sign(z[f'Y_{H}'][ii])
                    val = (fd != 0) & (yd != 0)
                    k, n = int(((fd == yd) & val).sum()), int(val.sum())
                    if n == 0:
                        continue
                    p, lo, hi = wilson(k, n)
                    po = od[(pool, H, m)]['per'][s]
                    cells.append(dict(H=H, m=m, s=s, k=k, n=n, p=p, lo=lo, hi=hi, lo_orig=po['lo'], n_orig=po['n_no']))
        res['dir'][pool] = cells
        print(f'dir {pool}: cells {len(cells)}, max|lo diff| {max(abs(c["lo"] - c["lo_orig"]) for c in cells):.2e}, '
              f'n equal {all(c["n"] == c["n_orig"] for c in cells)}, lo>0.5: '
              + str([(c['H'], c['m'], c['s'], f"{c['k']}/{c['n']}", round(c['lo'], 3)) for c in cells if c['lo'] > 0.5]), flush=True)
    with open(os.path.join(OUT, 'econ_g.json'), 'w') as fh:
        json.dump(res, fh, indent=1, default=float)


if __name__ == '__main__':
    main()
