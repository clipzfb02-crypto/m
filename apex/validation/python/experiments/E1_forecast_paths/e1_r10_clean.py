#!/usr/bin/env python3
"""E1 · R10 red-team data-integrity sensitivity (NOT pre-registered; added by the R10 verifier).

The R10 audit found contract-month problems in the CME inputs that e1_verify.py's 1.5% jump-and-back
rule does not see (index calendar spreads are 0.4-1.3%):
  * interleaved / off-contract prints: YM and RTY 1h (Jun and Sep 2025 rolls), NQ 1h (thin deferred
    contract 2025-06-08 .. 06-12), ES 1h (Jun 2025), CL 1h (2025-06-19/20), YM and RTY 1-min
    (2026-03-16 .. 03-18), GC 1-min (2026-01-20 .. 01-23 and later);
  * GC 1-min follows the expiring April contract from CME day 2026-03-27: daily volume falls from
    ~170k to < 4k and bars become sparse (GC 5m holdout tail);
  * unadjusted roll jumps at the Sunday open after the index roll Thursday (2025-12-14 23:00 UTC and
    2026-03-15 22:00 UTC, +0.4% .. +1.0%), inside the CME 1h and 5m holdouts.

This script repairs what can be repaired mechanically, reruns the unchanged E1 pipeline on the repaired
data, and re-evaluates the holdout with and without the roll-switch windows:
  R1 (1h files): drop bars with volume < 5% of that NY hour's median volume whose close is > 0.3% away
     from the mean log close of the nearest normal-volume bars (volume >= 20% of the slot median) and
     > 4x the move between those two reference bars.
  R2 (1-min files): drop transient prints: runs of 1-5 bars that sit on the same side of both the close
     before and the close after the run by > max(0.25%, 10 x local median |1-min return|), where those
     two closes agree within 0.3 x the threshold and the run trades lighter than the median of the 20
     surrounding bars (two passes). Level shifts, trends and heavy-volume news spikes are kept.
  R3 (1-min files): drop runs of >= 3 consecutive CME days whose volume is < 5% of the file's median
     daily volume (only GC triggers: every day from 2026-03-30, when the file follows the expiring
     April contract).
  X  (evaluation only): exclude holdout origins t whose window (t-50, t+120] contains an index
     roll-switch bar (NQ, ES, YM, RTY; first bar of the Sunday session after the roll Thursday).
Thresholds were set from the data-integrity evidence only, before any forecast metric was computed on
the repaired data. Outputs: out/r10_clean/ (git-ignored).

Usage: python3 -I e1_r10_clean.py [detect|run|eval|all] [variant ...]   (default all; variants repaired, repaired_rollx)
"""
import os, sys, json, math, glob
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e1_run as R  # noqa: E402

OUTC = os.path.join(HERE, 'out', 'r10_clean')
os.makedirs(OUTC, exist_ok=True)
INDEX = ('NQ', 'ES', 'YM', 'RTY')
ROLL_SWITCH_UTC = [pd.Timestamp('2025-06-08 22:00'), pd.Timestamp('2025-09-01 00:00'),
                   pd.Timestamp('2025-12-14 23:00'), pd.Timestamp('2026-03-15 22:00')]
EXCL_BEFORE, EXCL_AFTER = 50, 120


def _ny(dt):
    return dt.dt.tz_localize('UTC').dt.tz_convert('America/New_York').dt.tz_localize(None)


def flag_1h(d, lowfrac=0.05, normfrac=0.2, off=0.003):
    slot = _ny(d['datetime']).dt.hour
    v = d['volume'].values.astype(float)
    c = np.log(d['close'].values.astype(float))
    med = d.groupby(slot)['volume'].transform('median').values.astype(float)
    vr = v / np.maximum(med, 1.0)
    norm = vr >= normfrac
    n = len(d)
    idx = np.arange(n)
    prev = np.maximum.accumulate(np.where(norm, idx, -1))
    nxt = np.minimum.accumulate(np.where(norm, idx, n)[::-1])[::-1]
    pb = np.r_[-1, prev[:-1]]
    nb = np.r_[nxt[1:], n]
    lp = np.where(pb >= 0, c[np.clip(pb, 0, n - 1)], np.nan)
    ln = np.where(nb < n, c[np.clip(nb, 0, n - 1)], np.nan)
    with np.errstate(all='ignore'):
        ref = np.nanmean(np.vstack([lp, ln]), axis=0)
    o = np.abs(c - ref)
    refmove = np.nan_to_num(np.abs(lp - ln), nan=0.0)
    return (vr < lowfrac) & (o > off) & (o > 4 * refmove)


def flag_1min(d, floor=0.0025, mult=10.0, maxrun=5):
    """Transient off-contract prints: a run of 1..maxrun bars whose closes all sit on the same side of BOTH
    the close before the run and the close after it, by more than max(floor, mult x local median |1-min
    log return|), while the closes before and after the run agree within 0.3 x that threshold, and whose
    largest volume is below the median volume of the 20 bars around the run (genuine news spikes trade
    heavier than their neighbours; interleaved deferred/expiring-contract prints trade lighter)."""
    c = np.log(d['close'].values.astype(float))
    v = d['volume'].values.astype(float)
    n = len(c)
    s = pd.Series(np.r_[np.nan, np.abs(np.diff(c))]).rolling(501, center=True, min_periods=50).median().values
    thr = np.maximum(floor, mult * np.nan_to_num(s, nan=floor))
    f = np.zeros(n, bool)
    for L in range(1, maxrun + 1):
        for t in range(1, n - L):
            pre, post = c[t - 1], c[t + L]
            th = thr[t]
            if abs(post - pre) >= 0.3 * th:
                continue
            run = c[t:t + L]
            a, b = run - pre, run - post
            if (np.all(a > th) and np.all(b > th)) or (np.all(a < -th) and np.all(b < -th)):
                nb = np.r_[v[max(0, t - 10):t], v[t + L:t + L + 10]]
                if len(nb) and v[t:t + L].max() < np.median(nb):
                    f[t:t + L] = True
    return f


def thin_days(d, frac=0.05, minrun=3):
    """Runs of >= minrun consecutive CME days whose volume is < frac x the file's median daily volume
    (a thin, sparse contract; single holiday or partial edge days are kept)."""
    day = (_ny(d['datetime']) + pd.Timedelta(hours=6)).dt.normalize()
    dv = d.groupby(day)['volume'].sum()
    low = (dv < frac * dv.median()).values
    keep_bad = np.zeros(len(dv), bool)
    i = 0
    while i < len(low):
        if low[i]:
            j = i
            while j < len(low) and low[j]:
                j += 1
            if j - i >= minrun:
                keep_bad[i:j] = True
            i = j
        else:
            i += 1
    bad = dv.index[keep_bad]
    return day.isin(bad).values, [str(x.date()) for x in bad]


def clean_raw(sym, tf, log=None):
    """Return the repaired raw frame (1h file, or 1-min file for 5m) and a log of what was removed."""
    if tf == '1h':
        d = pd.read_csv(glob.glob(R.CME + f'{sym}/{sym}_1h_*.csv')[0], parse_dates=['datetime'])
        f = flag_1h(d)
        info = dict(rule='R1', dropped=int(f.sum()),
                    days=sorted(set(d.loc[f, 'datetime'].dt.strftime('%Y-%m-%d'))))
        d = d.loc[~f].reset_index(drop=True)
    else:
        d = pd.read_csv(glob.glob(R.CME + f'{sym}/{sym}_1min_*.csv')[0], parse_dates=['datetime'])
        info = dict(rule='R2+R3', dropped=0, days=set())
        for _ in range(2):
            f = flag_1min(d)
            info['dropped'] += int(f.sum())
            info['days'] |= set(d.loc[f, 'datetime'].dt.strftime('%Y-%m-%d'))
            d = d.loc[~f].reset_index(drop=True)
        info['days'] = sorted(info['days'])
        thin, tdays = thin_days(d)
        info['thin_days'] = tdays
        info['thin_bars'] = int(thin.sum())
        d = d.loc[~thin].reset_index(drop=True)
    if log is not None:
        log[f'{sym}_{tf}'] = info
    return d


_orig_load = R.load


def clean_load(series):
    sym, tf = series.split('_')
    if sym == 'BTC':
        return _orig_load(series)
    raw = clean_raw(sym, tf)
    # reuse e1_run.load's resampling / calendar code on the repaired raw frame
    tmp = os.path.join(OUTC, f'_raw_{series}.csv')
    raw.to_csv(tmp, index=False)
    cme_saved = R.CME
    try:
        R.CME = OUTC + '/_cme/'
        sub = os.path.join(R.CME, sym)
        os.makedirs(sub, exist_ok=True)
        name = f'{sym}_1h_clean.csv' if tf == '1h' else f'{sym}_1min_clean.csv'
        for old in glob.glob(os.path.join(sub, f'{sym}_{"1h" if tf == "1h" else "1min"}_*.csv')):
            os.remove(old)
        os.replace(tmp, os.path.join(sub, name))
        return _orig_load(series)
    finally:
        R.CME = cme_saved


def detect():
    log = {}
    for sym in ('NQ', 'ES', 'YM', 'RTY', 'CL', 'GC'):
        for tf in ('1h', '5m'):
            if sym == 'GC' and tf == '1h':
                continue
            clean_raw(sym, tf, log)
    for k, v in log.items():
        print(k, v['rule'], 'dropped', v['dropped'], 'days', v['days'][:12], '...' if len(v['days']) > 12 else '',
              '| thin days', v.get('thin_days'), v.get('thin_bars', ''))
    json.dump(log, open(os.path.join(OUTC, 'repair_log.json'), 'w'), indent=1)
    return log


def run():
    R.load = clean_load
    R.OUT = OUTC
    for s in R.SPECS:
        R.run(s)


def roll_excl(z, series):
    """Holdout origins whose window (t-50, t+120] contains an index roll-switch bar."""
    sym = series.split('_')[0]
    ex = np.zeros(len(z['org']), bool)
    if sym not in INDEX:
        return ex
    tfull = pd.to_datetime(z['time'])           # origin times
    org = z['org']
    # bar index of each switch: the origin index whose time is the first >= switch (origins are consecutive bars)
    for sw in ROLL_SWITCH_UTC:
        j = np.searchsorted(tfull.values, np.datetime64(sw))
        if j >= len(org) or j == 0:
            continue
        if abs((tfull[j] - sw).total_seconds()) > 3600 * 2:
            continue                             # switch bar not present at this timeframe
        b = org[j]
        ex |= (org > b - EXCL_AFTER - 1) & (org < b + EXCL_BEFORE)   # b in (t-50, t+120]
    return ex


def evaluate():
    import e1_eval as E
    E.OUT = OUTC
    _errs = E.errs

    def errs_keep_is(z, m, H, period):          # the IS arrays are indexed by the original dev mask
        if period == 'IS' and 'dev0' in z:
            zz = dict(z)
            zz['dev'] = z['dev0']
            return _errs(zz, m, H, period)
        return _errs(z, m, H, period)
    E.errs = errs_keep_is

    def conv(o):
        if isinstance(o, (np.floating,)): return float(o)
        if isinstance(o, (np.integer,)): return int(o)
        if isinstance(o, tuple): return list(o)
        return str(o)
    out = {}
    variants = sys.argv[2:] or ['repaired', 'repaired_rollx']
    for variant in variants:
        S = E.load_all()
        nx = {}
        for s, z in S.items():
            if variant == 'repaired_rollx':
                ex = roll_excl(z, s) & ~z['dev']
                nx[s] = int(ex.sum())
                z['dev0'] = z['dev'].copy()
                z['dev'] = z['dev'] | ex           # excluded holdout origins leave the holdout (HOLD results only)
        res = {'excluded_holdout_origins': nx}
        res['point'] = [r for r in E.point_metrics(S) if r['period'] == 'HOLD']
        res['dir'] = [r for r in E.direction(S) if r['period'] == 'HOLD']
        res['econ'] = E.economics(S)
        res['bands'] = E.bands(S, methods=('rw', 'g', 'c', 'd'))
        # post-hoc c = W/k scan (RW, U0c / U3c) at c = 25 and 50, as in e1_bands_posthoc.py
        ph = []
        import e1_bands_posthoc as PH
        for pool, names in E.POOLS.items():
            for sch in ('U0c', 'U3c'):
                for k in (20, 60, 120):
                    for c in (25, 50):
                        cov, vt = [], []
                        okall = True
                        for s in names:
                            z = S[s]
                            ok, sc = PH.scheme(z, sch, k, c)
                            hold = (~z['dev'])[ok]
                            if hold.sum() < 0.5 * (~z['dev']).sum():
                                okall = False
                            cov.append(sc['cov'][hold]); vt.append(z['vt'][ok][hold])
                        cv, vv = np.concatenate(cov), np.concatenate(vt)
                        ph.append(dict(pool=pool, sch=sch, k=k, c=c, cov=float(cv.mean()), n=int(len(cv)),
                                       testable=okall,
                                       cov_vt={int(v): float(cv[vv == v].mean()) for v in (0, 1, 2) if (vv == v).any()}))
        res['posthoc'] = ph
        out[variant] = res
        print(variant, 'done', nx, flush=True)
        json.dump(res, open(os.path.join(OUTC, f'results_r10_{variant}.json'), 'w'), default=conv)
    allres = {}
    for variant in ('repaired', 'repaired_rollx'):
        fn = os.path.join(OUTC, f'results_r10_{variant}.json')
        if os.path.exists(fn):
            allres[variant] = json.load(open(fn))
    json.dump(allres, open(os.path.join(OUTC, 'results_r10.json'), 'w'), default=conv)
    print('wrote', os.path.join(OUTC, 'results_r10.json'))


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if what in ('detect', 'all'):
        detect()
    if what in ('run', 'all'):
        run()
    if what in ('eval', 'all'):
        evaluate()
