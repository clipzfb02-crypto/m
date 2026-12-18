#!/usr/bin/env python3
"""E1 · R10 third pass: rerun the unchanged E1 pipeline on the APEX data lab's cleaned CME 5m files.

NOT pre-registered; a red-team data sensitivity check. The data lab (apex/validation/data/, built
2026-11-29) applies its own pre-declared QC rules, independent of the R10 repair rules in e1_r10_clean.py:
off-contract 1-minute prints are dropped before the 5m bars are built, and GC's thin contract segment from
2026-03-26 22:00 UTC (CME day 2026-03-27) is an excluded window, so it is absent from GC_5m. Here bars that
still carry the off_contract, excluded or stale flag are dropped as well (apexdata.CLEAN_DROP).

Only the CME 5m pool is rerun: the data-lab error flags touch no holdout origin of NQ, ES or CL 1h
(e1_r10c_dataqc.py), the off-contract bars of the excluded YM and RTY vendor 1h files all fall in Jun-Sep 2025
(training), and BTC 1h comes from the same Bitstamp source with no excluded window in its holdout.
Every E1 definition is unchanged (features, walk-forward, T0/R, metrics); only the input bars differ.
Outputs: out/r10c/datalab/ (git-ignored).
Usage: python3 -I e1_r10c_datalab.py [run|eval|all]
"""
import os, sys, json
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e1_run as R   # noqa: E402
import e1_eval as E  # noqa: E402

DL = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'data'))
OUTD = os.path.join(HERE, 'out', 'r10c', 'datalab')
os.makedirs(OUTD, exist_ok=True)
CLEAN_DROP = 2 | 128 | 256
SERIES = ['NQ_5m', 'ES_5m', 'YM_5m', 'RTY_5m', 'CL_5m', 'GC_5m']
_orig_load = R.load


def load_dl(series):
    sym, tf = series.split('_')
    if series not in SERIES:
        return _orig_load(series)
    df = pd.read_csv(os.path.join(DL, f'{sym}_{tf}.csv.gz'), dtype={'time': 'int64'})
    fl = pd.read_csv(os.path.join(DL, 'qc', f'{sym}_{tf}.flags.csv.gz'), dtype={'time': 'int64', 'flags': 'int64'})
    df = df.merge(fl, on='time', how='left')
    df['flags'] = df['flags'].fillna(0).astype('int64')
    dropped = int(((df['flags'] & CLEAN_DROP) != 0).sum())
    df = df[(df['flags'] & CLEAN_DROP) == 0]
    d = pd.DataFrame({'datetime': pd.to_datetime(df['time'].values, unit='ms'),
                      'open': df['open'].values, 'high': df['high'].values, 'low': df['low'].values,
                      'close': df['close'].values, 'volume': df['volume'].values})
    d = d.sort_values('datetime').drop_duplicates('datetime').reset_index(drop=True)
    # identical calendar columns to e1_run.load (CME branch)
    utc = d['datetime'].dt.tz_localize('UTC')
    loc = utc.dt.tz_convert('America/New_York').dt.tz_localize(None)
    day = (loc + pd.Timedelta(hours=6)).dt.normalize()
    slot = (loc.dt.hour * 12 + loc.dt.minute // 5).values
    d['dayid'] = pd.factorize(day)[0]
    d['slot'] = slot.astype(int)
    d['bucket'] = (slot // 6).astype(int)
    print(series, 'data-lab bars', len(d), 'flag-dropped', dropped, flush=True)
    return d


def run():
    R.load = load_dl
    R.OUT = OUTD
    for s in SERIES:
        R.run(s)


def evaluate():
    E.OUT = OUTD
    E.POOLS = {'CME_5m': SERIES}
    S = E.load_all()
    pt = E.point_metrics(S)
    bd = E.bands(S, methods=('rw',))
    ec = E.economics(S)
    orig = json.load(open(os.path.join(HERE, 'out', 'results.json')))
    po = {(r['period'], r['H'], r['m']): r for r in orig['point'] if r['pool'] == 'CME_5m'}
    bo = {(r['sch'], r['k']): r for r in orig['bands'] if r['pool'] == 'CME_5m' and r['m'] == 'rw'}
    out = dict(point=[], bands=[], econ=[])
    hold = [r for r in pt if r['period'] == 'HOLD']
    dev = {(r['H'], r['m']): r for r in pt if r['period'] == 'DEV'}
    npass = 0
    for r in hold:
        o = po[('HOLD', r['H'], r['m'])]
        ok = (r['mae_ratio'] < 1 and r['p_holm'] < 0.05 and r['n_sym_better'] >= 4 and dev[(r['H'], r['m'])]['mae_ratio'] < 1)
        npass += ok
        out['point'].append(dict(H=r['H'], m=r['m'], mae=r['mae_ratio'], ci=r['mae_ci'], p=r['p'], p_holm=r['p_holm'],
                                 p_sq=r['p_sq'], rmse=r['rmse_ratio'], sym_better=r['n_sym_better'],
                                 mae_orig=o['mae_ratio'], ci_orig=o['mae_ci'], p_orig=o['p'], passes=bool(ok)))
    for r in bd:
        o = bo[(r['sch'], r['k'])]
        out['bands'].append(dict(sch=r['sch'], k=r['k'], cov=r['cov'], cov_vt=r['cov_vt'], cov_orig=o['cov'], cov_vt_orig=o['cov_vt']))
    for r in ec:
        out['econ'].append(dict(H=r['H'], m=r['m'], mean=r['mean_trade_atr'], ci=r['ci'], dsr=r['dsr'], n=r['n_trades']))
    out['n_pass'] = int(npass)
    out['n_hold_origins'] = {s: int((~S[s]['dev']).sum()) for s in SERIES}
    out['holdout_span'] = {s: [S[s]['meta']['split_time'], S[s]['meta']['last']] for s in SERIES}
    with open(os.path.join(OUTD, 'compare.json'), 'w') as fh:
        json.dump(out, fh, indent=1, default=float)
    print('pre-registered passes (CME 5m, 33 tests):', npass)
    print('holdout origins:', out['n_hold_origins'])
    print('H  m      MAE (orig)        CI                p      Holm   p_sq   RMSE  sym<1')
    for x in out['point']:
        print(f"{x['H']:<3d}{x['m']:<6s} {x['mae']:.4f} ({x['mae_orig']:.4f}) [{x['ci'][0]:.3f},{x['ci'][1]:.3f}] "
              f"{x['p']:.3f} {x['p_holm']:.3f} {x['p_sq']:.3f} {x['rmse']:.4f} {x['sym_better']}/6")
    print('bands (rw centre): scheme k coverage (orig) | tercile low/mid/high (orig)')
    for x in out['bands']:
        cv = x['cov_vt']; co = x['cov_vt_orig']
        print(f"{x['sch']} {x['k']:3d} {x['cov']:.3f} ({x['cov_orig']:.3f}) | "
              + '/'.join(f"{cv.get(v, np.nan):.3f}" for v in (0, 1, 2)) + ' ('
              + '/'.join(f"{co.get(str(v), np.nan):.3f}" for v in (0, 1, 2)) + ')')
    pos = [x for x in out['econ'] if x['ci'][0] > 0]
    print('econ: CI>0 trials', [(x['H'], x['m'], round(x['mean'], 3)) for x in pos], 'max DSR',
          max(x['dsr'] for x in out['econ']))


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if what in ('run', 'all'):
        run()
    if what in ('eval', 'all'):
        evaluate()
