#!/usr/bin/env python3
"""R10: robustness of E1's "significantly worse than the RW" claims to the bootstrap block length.

r10_adversarial.py T4 shows the circular block bootstrap with block 2H (E1's choice) covers only
~0.90 instead of 0.95 at a CME-1h-sized sample when forecasts use a persistent signal. Recompute the
holdout pooled MAE-ratio CI for every method x pool x H with blocks 2H, 5H and 10H (2000 reps), and
list which "CI excludes 1" statements survive the widest block.

Usage: python3 -I r10_ci_robust.py   -> out/ci_robust.json
"""
import os, sys, json
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'E1_forecast_paths'))
import e1_eval as E  # noqa: E402

E.RNG = np.random.default_rng(424242)


def main():
    S = E.load_all()
    rows = []
    for pool, names in E.POOLS.items():
        for H in E.HS:
            for m in E.VARIANTS:
                am, ar = E.pooled_series(S, names, m, H, 'HOLD', 'abs')
                r = dict(pool=pool, H=H, m=m, ratio=float(am.sum() / ar.sum()), n=len(am))
                for mult in (2, 5, 10):
                    r[f'ci_{mult}H'] = E.cbb_ratio(am, ar, mult * H, reps=2000)
                rows.append(r)
    json.dump(rows, open(os.path.join(HERE, 'out', 'ci_robust.json'), 'w'), indent=1)
    for fam in (['f'], ['c0'], ['b50', 'b100', 'b200', 'bL100'], ['e'], ['a2', 'c', 'd', 'g']):
        sel = [r for r in rows if r['m'] in fam]
        for mult in (2, 5, 10):
            above = [r for r in sel if r[f'ci_{mult}H'][0] > 1]
            below = [r for r in sel if r[f'ci_{mult}H'][1] < 1]
            print(f"{'/'.join(fam)} block {mult}H: CI entirely above 1 in {len(above)}/{len(sel)}; entirely below 1 in {len(below)}/{len(sel)}")
        if fam == ['f'] or fam == ['e']:
            for r in sel:
                print('   ', r['pool'], r['H'], r['m'], f"{r['ratio']:.3f}", ' '.join(f"{mult}H [{r[f'ci_{mult}H'][0]:.3f}, {r[f'ci_{mult}H'][1]:.3f}]" for mult in (2, 5, 10)))


if __name__ == '__main__':
    main()
