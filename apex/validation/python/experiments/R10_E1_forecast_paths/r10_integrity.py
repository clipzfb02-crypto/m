#!/usr/bin/env python3
"""R10 red-team data-integrity scan for E1, on the series exactly as e1_run.load builds them.

1. Liquidity: weekly median of bars/day and volume/day per series. A single contract that is
   never rolled shows as a collapse in volume and bar count near its expiry.
2. Spike-and-back bars in ATR units (the GC test in e1_verify used a 1.5% threshold, which is
   larger than an index calendar spread of ~0.6%): close moves > K ATR, then reverses by > K ATR
   on the next bar, with the round trip < 25% of the first leg.
3. Which E1 holdout origins are touched: origin t is "touched" at horizon H if any spike bar or
   any thin bar lies in [t-14, t+H] (14 = ATR length).

Usage: python3 -I r10_integrity.py   -> prints, writes out/integrity.json
"""
import os, sys, json
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
E1 = os.path.join(HERE, '..', 'E1_forecast_paths')
sys.path.insert(0, E1)
import e1_run as R  # noqa: E402  (only its loader, to see exactly the bars E1 used)

K = 4.0


def main():
    out = {}
    for s in R.SPECS:
        d = R.load(s)
        o, h, l, c, v = (d[k].values.astype(float) for k in ('open', 'high', 'low', 'close', 'volume'))
        a = R.atr_wilder(h, l, c)
        r = np.r_[np.nan, np.diff(c)] / np.r_[np.nan, a[:-1]]
        spike = np.zeros(len(c), bool)
        with np.errstate(invalid='ignore'):
            s1 = (np.abs(r[1:-1]) > K) & (np.abs(r[2:]) > K) & (np.sign(r[1:-1]) != np.sign(r[2:])) \
                 & (np.abs(r[1:-1] + r[2:]) < 0.25 * np.abs(r[1:-1]))
        spike[1:-1] = s1
        day = d['dayid'].values
        bpd = pd.Series(1, index=day).groupby(level=0).size()
        vpd = pd.Series(v, index=day).groupby(level=0).sum()
        med_bpd = float(bpd.median())
        thin_day = (bpd < 0.25 * med_bpd)
        thin_bar = thin_day.reindex(day).values
        # E1 holdout origins
        tick, cost, T0, Rr, hl = R.SPECS[s]
        n = len(c)
        org = np.arange(T0, n - R.KMAX)
        split = int(org[0] + len(org) // 2)
        hold = org[org >= split]
        info = dict(bars=n, spikes=int(spike.sum()),
                    spike_times=[str(d['datetime'].iloc[i]) for i in np.where(spike)[0]][:12],
                    spike_vol_median=float(np.median(v[spike])) if spike.any() else None,
                    vol_median=float(np.median(v)), bars_per_day_median=med_bpd,
                    thin_days=[str(d['datetime'][day == k].iloc[0].date()) for k in thin_day[thin_day].index][:40],
                    n_thin_days=int(thin_day.sum()))
        bad = spike | thin_bar
        cb = np.r_[0, np.cumsum(bad)]
        for H in R.HS:
            lo = np.maximum(hold - 14, 0)
            hi = np.minimum(hold + H, n - 1)
            touched = (cb[hi + 1] - cb[lo]) > 0
            info[f'hold_touched_H{H}'] = float(touched.mean())
        info['hold_thin_origin_share'] = float(thin_bar[hold].mean())
        out[s] = info
        print(f"{s}: bars {n}, spike-and-back(>{K} ATR) {info['spikes']} (median vol {info['spike_vol_median']} vs {info['vol_median']}), "
              f"thin days {info['n_thin_days']} (median bars/day {med_bpd:.0f}), holdout origins on thin days {info['hold_thin_origin_share']:.3f}, "
              f"touched H60 {info['hold_touched_H60']:.3f}")
        if info['spikes']:
            print('   spikes:', ', '.join(info['spike_times']))
        # weekly liquidity profile for the last 6 weeks
        wk = pd.to_datetime(d['datetime']).dt.to_period('W')
        prof = pd.DataFrame({'wk': wk, 'v': v, 'day': day}).groupby('wk').agg(vol=('v', 'sum'), days=('day', 'nunique'), bars=('v', 'size'))
        prof['bars_per_day'] = prof.bars / prof.days
        prof['vol_per_day'] = prof.vol / prof.days
        print('   last weeks bars/day:', ' '.join(f"{p.start_time:%m-%d}:{b:.0f}" for p, b in prof['bars_per_day'].tail(7).items()))
        print('   last weeks vol/day :', ' '.join(f"{p.start_time:%m-%d}:{b:.0f}" for p, b in prof['vol_per_day'].tail(7).items()))
    json.dump(out, open(os.path.join(HERE, 'out', 'integrity.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
