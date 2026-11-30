#!/usr/bin/env python3
"""E1 · R10 third pass: cross-check E1's inputs against the APEX data lab's independent QC flags.

NOT pre-registered; a red-team data check. It reads (never writes) the data lab's standardised files and
flag sidecars in apex/validation/data/ (built 2026-11-29, after E1 and after the first two R10 passes) and
asks, for every E1 series:
  1. Do E1's bars (e1_run.load) and the data-lab bars agree (timestamps and OHLC)?
  2. Which data-lab quality flags fall inside the E1 holdout, and how many holdout origins have a flagged bar
     in their window [t-50, t+120]?
  3. BTC 1h (resampled from the Bitstamp 1-minute file, the same source as the data lab's BTC): how many
     zero-volume / flat hours and data-lab excluded windows fall in the E1 BTC holdout?
Output: printed, and out/r10c/dataqc.json (git-ignored).
Usage: python3 -I e1_r10c_dataqc.py
"""
import os, sys, json
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e1_run as R  # noqa: E402

DL = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'data'))
OUT = os.path.join(HERE, 'out', 'r10c')
os.makedirs(OUT, exist_ok=True)
BITS = {1: 'ohlc_bad', 2: 'off_contract', 4: 'level_shift', 8: 'gap_before', 16: 'thin_day', 32: 'zero_vol',
        64: 'out_of_template', 128: 'excluded', 256: 'stale', 512: 'partial'}
ERR = 2 | 16 | 128 | 256          # off_contract | thin_day | excluded | stale
BEFORE, AFTER = 50, 120


def dl_frame(sym, tf):
    df = pd.read_csv(os.path.join(DL, f'{sym}_{tf}.csv.gz'), dtype={'time': 'int64'})
    fp = os.path.join(DL, 'qc', f'{sym}_{tf}.flags.csv.gz')
    fl = pd.read_csv(fp, dtype={'time': 'int64', 'flags': 'int64'}) if os.path.exists(fp) else \
        pd.DataFrame({'time': pd.Series([], dtype='int64'), 'flags': pd.Series([], dtype='int64')})
    df = df.merge(fl, on='time', how='left')
    df['flags'] = df['flags'].fillna(0).astype('int64')
    return df


def window_hits(flagbar, org, n):
    """For each origin t: does any bar in [t-BEFORE, t+AFTER] carry the flag?"""
    c = np.r_[0, np.cumsum(flagbar.astype(int))]
    lo = np.clip(org - BEFORE, 0, n)
    hi = np.clip(org + AFTER + 1, 0, n)
    return (c[hi] - c[lo]) > 0


def main():
    res = {}
    for series in R.SPECS:
        sym, tf = series.split('_')
        z = np.load(os.path.join(HERE, 'out', f'{series}.npz'))
        org, dev = z['org'], z['dev']
        hold = org[~dev]
        d = R.load(series)
        n = len(d)
        tms = (d['datetime'].values.astype('datetime64[ms]').astype('int64'))
        row = dict(n_e1=int(n))
        if sym == 'BTC':
            v = d['volume'].values
            flat = (d['open'] == d['high']) & (d['high'] == d['low']) & (d['low'] == d['close'])
            zv = v <= 0
            t0, t1 = hold[0], hold[-1] + R.KMAX
            row.update(zero_vol_hours_holdout=int(zv[t0:t1 + 1].sum()), flat_hours_holdout=int(flat.values[t0:t1 + 1].sum()),
                       zero_vol_hours_all=int(zv.sum()), flat_hours_all=int(flat.values.sum()),
                       origins_with_zero_vol_in_window=int(window_hits(zv, hold, n).sum()),
                       origins_with_flat_in_window=int(window_hits(flat.values, hold, n).sum()),
                       n_hold=int(len(hold)))
            # longest zero-volume run inside the holdout window
            run, best = 0, 0
            for x in zv[t0:t1 + 1]:
                run = run + 1 if x else 0
                best = max(best, run)
            row['longest_zero_vol_run_hours_holdout'] = int(best)
            q = json.load(open(os.path.join(DL, 'qc', 'BTC.qc.json')))
            lo_t, hi_t = pd.Timestamp(d['datetime'].iloc[t0]), pd.Timestamp(d['datetime'].iloc[min(t1, n - 1)])
            row['dl_excluded_windows_in_holdout'] = [w for w in q.get('excluded_windows', [])
                                                     if pd.Timestamp(w['from']).tz_localize(None) <= hi_t
                                                     and (w['to'] is None or pd.Timestamp(w['to']).tz_localize(None) >= lo_t)]
            # OHLC agreement with the data-lab BTC 1h over the E1 range
            dl = dl_frame('BTC', '1h')
            m = pd.DataFrame({'time': tms, 'o': d['open'].values, 'c': d['close'].values}).merge(dl, on='time', how='left')
            row['dl_match_share'] = float(m['close'].notna().mean())
            ok = m['close'].notna()
            row['dl_close_equal_share'] = float(np.mean(np.isclose(m.loc[ok, 'c'], m.loc[ok, 'close'], rtol=0, atol=1e-6)))
            res[series] = row
            print(series, json.dumps(row))
            continue
        dl = dl_frame(sym, tf)
        m = pd.DataFrame({'time': tms, 'o': d['open'].values, 'h': d['high'].values, 'l': d['low'].values,
                          'c': d['close'].values}).merge(dl, on='time', how='left')
        matched = m['close'].notna().values
        row['n_dl'] = int(len(dl))
        row['e1_bars_missing_in_dl'] = int((~matched).sum())
        row['ohlc_equal_share'] = float(np.mean(
            np.isclose(m.loc[matched, 'o'], m.loc[matched, 'open']) & np.isclose(m.loc[matched, 'h'], m.loc[matched, 'high'])
            & np.isclose(m.loc[matched, 'l'], m.loc[matched, 'low']) & np.isclose(m.loc[matched, 'c'], m.loc[matched, 'close'])))
        fl = m['flags'].fillna(0).astype('int64').values
        h0, h1 = hold[0] - BEFORE, hold[-1] + AFTER
        row['n_hold'] = int(len(hold))
        row['flag_bars_in_holdout_span'] = {nm: int(((fl[max(h0, 0):h1 + 1] & b) > 0).sum()) for b, nm in BITS.items()
                                            if ((fl[max(h0, 0):h1 + 1] & b) > 0).any()}
        row['flag_bars_whole_series'] = {nm: int(((fl & b) > 0).sum()) for b, nm in BITS.items() if ((fl & b) > 0).any()}
        row['holdout_origins_touching'] = {nm: int(window_hits((fl & b) > 0, hold, n).sum()) for b, nm in BITS.items()
                                           if ((fl[max(h0, 0):h1 + 1] & b) > 0).any()}
        row['holdout_origins_touching_err'] = int(window_hits((fl & ERR) > 0, hold, n).sum())
        # dates of error-flagged bars in the holdout span
        errbars = np.where((fl & ERR) > 0)[0]
        errbars = errbars[(errbars >= max(h0, 0)) & (errbars <= h1)]
        dts = pd.to_datetime(tms[errbars], unit='ms').normalize()
        row['err_bar_dates_in_holdout_span'] = {str(k.date()): int(v) for k, v in pd.Series(dts).value_counts().sort_index().items()}
        res[series] = row
        print(series, json.dumps(row))
    # GC 1-minute off-contract prints by date (what feeds GC 5m)
    g1 = dl_frame('GC', '1m')
    oc = g1[(g1['flags'] & 2) > 0]
    res['GC_1m_off_contract_by_date'] = {str(k.date()): int(v) for k, v in
                                         pd.to_datetime(oc['time'], unit='ms').dt.normalize().value_counts().sort_index().items()}
    print('GC_1m_off_contract_by_date', res['GC_1m_off_contract_by_date'])
    with open(os.path.join(OUT, 'dataqc.json'), 'w') as fh:
        json.dump(res, fh, indent=1, default=str)


if __name__ == '__main__':
    main()
