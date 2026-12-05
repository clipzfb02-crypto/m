#!/usr/bin/env python3
"""R10: full rerun of E1 (e1_run + e1_eval, unchanged code) into out/rerun/, so the original
outputs in E1_forecast_paths/out/ are not overwritten. Then compare every array in every npz
and the headline numbers in results.json against the originals.

Usage: python3 -I r10_rerun.py [run|eval|compare|all]
"""
import os, sys, json
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
E1 = os.path.abspath(os.path.join(HERE, '..', 'E1_forecast_paths'))
sys.path.insert(0, E1)
import e1_run as R  # noqa: E402
import e1_eval as E  # noqa: E402

ORIG = os.path.join(E1, 'out')
NEW = os.path.join(HERE, 'out', 'rerun')
os.makedirs(NEW, exist_ok=True)


def do_run():
    R.OUT = NEW
    for s in R.SPECS:
        R.run(s)


def do_eval():
    E.OUT = NEW
    S = E.load_all()
    Rr = {}
    Rr['point'] = E.point_metrics(S); print('point done', flush=True)
    Rr['dir'] = E.direction(S); print('dir done', flush=True)
    Rr['econ'] = E.economics(S); print('econ done', flush=True)
    Rr['bands'] = E.bands(S); print('bands done', flush=True)

    def conv(o):
        if isinstance(o, (np.floating,)): return float(o)
        if isinstance(o, (np.integer,)): return int(o)
        if isinstance(o, tuple): return list(o)
        return str(o)
    json.dump(Rr, open(os.path.join(NEW, 'results.json'), 'w'), default=conv)


def do_compare():
    worst = 0.0
    nbad = 0
    for s in R.SPECS:
        a = np.load(os.path.join(ORIG, f'{s}.npz'))
        b = np.load(os.path.join(NEW, f'{s}.npz'))
        assert set(a.files) == set(b.files), s
        for k in a.files:
            x, y = a[k], b[k]
            if x.dtype.kind in 'fc':
                ok = np.allclose(x, y, rtol=1e-6, atol=1e-6, equal_nan=True)
                if x.size:
                    with np.errstate(invalid='ignore'):
                        worst = max(worst, float(np.nanmax(np.abs(x.astype(float) - y.astype(float)))))
            else:
                ok = np.array_equal(x, y)
            if not ok:
                nbad += 1
                print('MISMATCH', s, k)
    print(f'npz compare: {nbad} mismatching arrays; max abs diff {worst:.3g}')
    Ro = json.load(open(os.path.join(ORIG, 'results.json')))
    Rn = json.load(open(os.path.join(NEW, 'results.json')))
    keyf = {'point': ('pool', 'period', 'H', 'm'), 'dir': ('pool', 'period', 'H', 'm'),
            'econ': ('pool', 'H', 'm'), 'bands': ('pool', 'm', 'sch', 'k')}
    fields = {'point': ('mae_ratio', 'rmse_ratio', 'pmae_ratio', 'p', 'p_holm', 'p_sq', 'p_pm', 'n_sym_better'),
              'dir': ('acc', 'acc_up', 'n', 'n_sym_wilson_gt50'),
              'econ': ('mean_trade_atr', 'n_trades', 'sr_week', 'dsr'),
              'bands': ('cov', 'below', 'above', 'med', 'width', 'isc')}
    for sec, kf in keyf.items():
        do = {tuple(r[k] for k in kf): r for r in Ro[sec]}
        dn = {tuple(r[k] for k in kf): r for r in Rn[sec]}
        mx = 0.0
        for key, r in do.items():
            q = dn[key]
            for f in fields[sec]:
                x, y = r.get(f), q.get(f)
                if x is None or y is None:
                    continue
                if isinstance(x, float) and np.isnan(x) and np.isnan(y):
                    continue
                mx = max(mx, abs(float(x) - float(y)))
        print(f'results.json {sec}: {len(do)} rows, max abs diff over deterministic fields {mx:.3g}')
    # bootstrap CIs are RNG-order dependent; report the max difference separately
    do = {(r['pool'], r['period'], r['H'], r['m']): r for r in Ro['point'] if r['period'] == 'HOLD'}
    dn = {(r['pool'], r['period'], r['H'], r['m']): r for r in Rn['point'] if r['period'] == 'HOLD'}
    print('MAE CI max abs diff:', max(abs(do[k]['mae_ci'][i] - dn[k]['mae_ci'][i]) for k in do for i in (0, 1)))


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if what in ('run', 'all'):
        do_run()
    if what in ('eval', 'all'):
        do_eval()
    if what in ('compare', 'all'):
        do_compare()
