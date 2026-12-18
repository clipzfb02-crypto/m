"""E1 · R10 second pass (red-team verifier). Usage: python3 -I e1_r10b_exclusion.py
Data-error sensitivity by EXCLUSION, on the original forecasts in out/*.npz (no repair, no rerun), with
its own statistics code (it does not import e1_eval):
  base  : all holdout origins (must reproduce the report: MAE ratio and one-sided HAC/HLN DM p, Holm over 33);
  X     : drop holdout origins whose window [t-50, t+120] touches a known data error:
            - index futures (NQ, ES, YM, RTY): the unadjusted roll-switch bar, 2025-12-14 23:00 and
              2026-03-15 22:00 UTC (first bar of the Sunday session after the roll Thursday);
            - YM / RTY 5m: the off-contract 1-minute prints of 2026-03-15 .. 03-18 (inside the March window);
            - GC 5m: every origin from 120 bars before the first bar of CME day 2026-03-27, when the 1-minute
              file starts to follow the thin expiring contract (daily volume 21k, then < 4k, against ~170k).
Reports, per pool and H, the pooled MAE ratio, DM p, Holm p and the pre-registered PASS rule for all 11
variants, plus the count of 'significantly worse' cells (moving-block bootstrap CI of the ratio > 1).
Writes nothing.
"""
import os, json, math
import numpy as np
import pandas as pd
from scipy import stats

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
POOLS = {'CME_5m': ['NQ_5m', 'ES_5m', 'YM_5m', 'RTY_5m', 'CL_5m', 'GC_5m'],
         'CME_1h': ['NQ_1h', 'ES_1h', 'YM_1h', 'RTY_1h', 'CL_1h'], 'BTC_1h': ['BTC_1h']}
V = ['a2', 'b50', 'b100', 'b200', 'bL100', 'c0', 'c', 'd', 'e', 'f', 'g']
HS = (20, 60, 120)
ROLLS = [pd.Timestamp('2025-12-14 23:00'), pd.Timestamp('2026-03-15 22:00')]
GC_THIN = pd.Timestamp('2026-03-26 22:00')     # first bar of CME day 2026-03-27 (18:00 NY, EDT)
rng = np.random.default_rng(29)


def dm_p(d, h):
    d = d[~np.isnan(d)]
    n = len(d)
    u = d - d.mean()
    g0 = u @ u / n
    s = g0 + 2 * sum((1 - j / (h + 1)) * (u[j:] @ u[:-j]) / n for j in range(1, h + 1))
    stat = d.mean() / math.sqrt(s / n) * math.sqrt((n + 1 - 2 * h + h * (h - 1) / n) / n)
    return float(stats.t.cdf(stat, n - 1))


def holm(p):
    p = np.asarray(p)
    o = np.argsort(p)
    adj = np.empty(len(p))
    run = 0
    for r, i in enumerate(o):
        run = max(run, min(1, (len(p) - r) * p[i]))
        adj[i] = run
    return adj


def mbb_ci(a, b, L, reps=500):
    n = len(a)
    starts = np.arange(n - L + 1)
    ca, cb = np.r_[0, np.cumsum(a)], np.r_[0, np.cumsum(b)]
    nb = int(np.ceil(n / L))
    st = rng.choice(starts, size=(reps, nb))
    r = (ca[st + L] - ca[st]).sum(1) / (cb[st + L] - cb[st]).sum(1)
    return np.percentile(r, [2.5, 97.5])


def exclusion_mask(name, z):
    """True = keep. Window [t-50, t+120] of origin t must not touch an error bar."""
    sym, tf = name.split('_')
    t = pd.to_datetime(z['time'])
    org = z['org']
    keep = np.ones(len(org), bool)
    bad_bars = []
    if sym in ('NQ', 'ES', 'YM', 'RTY'):
        for sw in ROLLS:
            j = np.searchsorted(t.values, np.datetime64(sw))
            if 0 < j < len(t) and abs((t[j] - sw).total_seconds()) <= 7200:
                bad_bars.append(org[j])
    for b in bad_bars:
        keep &= ~((org >= b - 120) & (org <= b + 50))
    if sym == 'GC':
        j = np.searchsorted(t.values, np.datetime64(GC_THIN))
        if j < len(org):
            keep &= org < org[j] - 120
    return keep


def pooled(S, names, m, H, use_x):
    cm, cr = [], []
    for s in names:
        z = S[s]
        sel = ~z['dev'] & (z['keep'] if use_x else True)
        A = z['atr'][sel].astype(float)
        Y = z[f'Y_{H}'][sel].astype(float)
        f = z[f'WF_dT_{m}_{H}'][sel].astype(float)
        idx = pd.to_datetime(z['time'][sel])
        cm.append(pd.Series(np.abs(f - Y) / A, index=idx))
        cr.append(pd.Series(np.abs(Y) / A, index=idx))
    M = pd.concat(cm, axis=1, sort=True)
    Rr = pd.concat(cr, axis=1, sort=True)
    ok = (M.notna().sum(axis=1) >= math.ceil(len(names) / 2)).values
    am, ar = M.mean(axis=1).values[ok], Rr.mean(axis=1).values[ok]
    per = [float(np.nanmean(M[c]) / np.nanmean(Rr[c])) for c in M.columns]
    return am, ar, per


if __name__ == '__main__':
    S = {}
    for names in POOLS.values():
        for s in names:
            z = dict(np.load(os.path.join(OUT, f'{s}.npz')))
            z['keep'] = exclusion_mask(s, z)
            S[s] = z
    print('excluded holdout origins:', {s: int((~S[s]['dev'] & ~S[s]['keep']).sum()) for s in S})
    ref = json.load(open(os.path.join(OUT, 'results.json')))
    REF = {(r['pool'], r['H'], r['m']): r for r in ref['point'] if r['period'] == 'HOLD'}
    for use_x in (False, True):
        tag = 'X (errors excluded)' if use_x else 'base'
        maxdiff_r = maxdiff_p = 0.0
        passes, worse, best = [], 0, None
        for pool, names in POOLS.items():
            rows = []
            for H in HS:
                for m in V:
                    am, ar, per = pooled(S, names, m, H, use_x)
                    ratio = am.sum() / ar.sum()
                    p = dm_p(am - ar, H)
                    lo, hi = mbb_ci(am, ar, 2 * H)
                    rows.append(dict(H=H, m=m, ratio=ratio, p=p, lo=lo, hi=hi, nb=sum(x < 1 for x in per)))
                    if not use_x:
                        maxdiff_r = max(maxdiff_r, abs(ratio - REF[(pool, H, m)]['mae_ratio']))
                        maxdiff_p = max(maxdiff_p, abs(p - REF[(pool, H, m)]['p']))
            ph = holm([r['p'] for r in rows])
            for r, a in zip(rows, ph):
                r['holm'] = a
                worse += r['lo'] > 1
                if best is None or r['ratio'] < best[0]:
                    best = (r['ratio'], pool, r['H'], r['m'], r['p'])
                if r['ratio'] < 1 and a < 0.05 and r['nb'] >= math.ceil(2 / 3 * len(names)):
                    passes.append((pool, r['H'], r['m']))
            h60 = {r['m']: r for r in rows if r['H'] == 60}
            print(f'[{tag}] {pool} H=60: ' + ', '.join(f"{m} {h60[m]['ratio']:.3f} (p {h60[m]['p']:.2f})" for m in V))
            print(f'[{tag}] {pool} smallest raw p: {min(r["p"] for r in rows):.3f}; cells with CI > 1: '
                  f'{sum(r["lo"] > 1 for r in rows)}/33 -> ' + ', '.join(sorted({r["m"] for r in rows if r["lo"] > 1})))
        print(f'[{tag}] holdout PASS (ratio<1, Holm<0.05, >=2/3 symbols; dev not needed to fail): {passes or "none"}; '
              f'best ratio {best[0]:.4f} {best[1:]}; cells significantly worse (CI>1): {worse}/99')
        if not use_x:
            print(f'[base] max |ratio - report| = {maxdiff_r:.2e}; max |DM p - report| = {maxdiff_p:.2e}')
