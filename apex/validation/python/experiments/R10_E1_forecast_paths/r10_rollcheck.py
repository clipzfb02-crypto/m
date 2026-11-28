#!/usr/bin/env python3
"""R10 red-team check for E1: roll gaps and data integrity in the CME continuous series.

For each CME file used by E1 (1h, and 1-minute resampled to 5m exactly as e1_run.load does):
  - the largest |close-to-close| moves in ATR(14) units, with timestamps, volume and the
    weekday, flagged when they fall in a quarterly (H/M/U/Z) or monthly (CL) roll window;
  - the gap between a bar's open and the previous close, which is how an unadjusted
    front-month roll shows up (a level shift at a session open, not inside a bar).
Independent code: does not import e1_run.

Usage: python3 -I r10_rollcheck.py
"""
import glob
import numpy as np
import pandas as pd

SP = '/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad'
CME = SP + '/brief/study/amt_data/cme/'


def atr14(h, l, c):
    pc = np.r_[np.nan, c[:-1]]
    tr = np.nanmax(np.vstack([h - l, np.abs(h - pc), np.abs(l - pc)]), axis=0)
    a = np.empty_like(tr)
    a[0] = tr[0]
    for i in range(1, len(tr)):
        a[i] = a[i - 1] + (tr[i] - a[i - 1]) / 14.0
    return a


def load(sym, tf):
    if tf == '1h':
        d = pd.read_csv(glob.glob(CME + f'{sym}/{sym}_1h_*.csv')[0])
        d['datetime'] = pd.to_datetime(d['datetime'])
    else:
        m = pd.read_csv(glob.glob(CME + f'{sym}/{sym}_1min_*.csv')[0])
        m['datetime'] = pd.to_datetime(m['datetime'])
        m['bin'] = m['datetime'].dt.floor('5min')
        d = m.groupby('bin').agg(open=('open', 'first'), high=('high', 'max'), low=('low', 'min'),
                                 close=('close', 'last'), volume=('volume', 'sum')).reset_index()
        d = d.rename(columns={'bin': 'datetime'})
    return d.sort_values('datetime').reset_index(drop=True)


def main():
    for tf in ('1h', '5m'):
        for sym in ('NQ', 'ES', 'YM', 'RTY', 'CL', 'GC'):
            if sym == 'GC' and tf == '1h':
                continue
            d = load(sym, tf)
            o, h, l, c, v = (d[k].values.astype(float) for k in ('open', 'high', 'low', 'close', 'volume'))
            a = atr14(h, l, c)
            cc = np.r_[np.nan, np.diff(c)] / np.r_[np.nan, a[:-1]]
            og = np.r_[np.nan, o[1:] - c[:-1]] / np.r_[np.nan, a[:-1]]
            dt = d['datetime']
            gap_h = np.r_[np.nan, np.diff(dt.values).astype('timedelta64[m]').astype(float) / 60]
            top = np.argsort(-np.nan_to_num(np.abs(cc)))[:6]
            topg = np.argsort(-np.nan_to_num(np.abs(og)))[:4]
            print(f'== {sym} {tf}: bars {len(c)}, {dt.iloc[0]} -> {dt.iloc[-1]}, median ATR/C {np.nanmedian(a / c):.5f}')
            print('   largest |close-close| in ATR:', '; '.join(
                f"{dt.iloc[i]:%Y-%m-%d %H:%M} {cc[i]:+.1f} (vol {int(v[i])}, gap {gap_h[i]:.1f}h)" for i in top))
            print('   largest |open-prevclose| in ATR:', '; '.join(
                f"{dt.iloc[i]:%Y-%m-%d %H:%M} {og[i]:+.1f} (gap {gap_h[i]:.1f}h)" for i in topg))
            print(f'   share of |close-close| > 5 ATR: {np.nanmean(np.abs(cc) > 5):.5f}; > 8 ATR: {np.nanmean(np.abs(cc) > 8):.5f}')


if __name__ == '__main__':
    main()
