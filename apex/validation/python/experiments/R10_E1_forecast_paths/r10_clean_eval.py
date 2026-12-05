#!/usr/bin/env python3
"""R10 data-contamination sensitivity for E1 (exploratory; E1's pre-registered data are unchanged).

Findings this script responds to (see r10_integrity.py, r10_rollcheck.py):
  - GC 1-minute is a single contract that goes illiquid from 2026-03-30 (daily volume ~100-900
    vs ~140k; 15-83 bars/day vs ~230), i.e. the last 2.5 weeks of the GC 5m holdout;
  - the continuous index futures are unadjusted: contract switches leave open gaps of
    ~0.4-1% (2026-03-15: NQ 5m +7.9 ATR, ES 5m +6.5 ATR, inside the 5m holdout);
  - the index 1h files carry thin back-month data on 2025-06-09..13 and 2025-09-01..12;
  - isolated off-market prints (prior-contract trades ~0.63% away) give spike-and-back bars.

Event bars per series:
  (1) spike-and-back: |dC_t| > 4 ATR_{t-1}, dC_{t+1} of opposite sign, |dC_t + dC_{t+1}| < 0.25 |dC_t|;
  (2) thin days: daily volume < 15% of the series' median daily volume;
  (3) contract-switch bars: first bar after the weekend of each quarterly index roll
      (2025-06-15, 2025-09-14, 2025-12-14, 2026-03-15) and first bar of each thin-run edge.
  CL monthly rolls cannot be located from these files and are NOT flagged.
An origin is "clean" if no event bar lies in [t - 14, t + 120] (common origin set for all H).

Variants: CLEAN (clean holdout origins, all series) and NOGC (pre-registered data, GC 5m dropped).
Outputs: HOLD point metrics (as e1_eval, Holm over 33 per pool) and RW band coverage (W = 2000).

Usage: python3 -I r10_clean_eval.py   -> out/clean_eval.json
"""
import os, sys, json, math
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'E1_forecast_paths'))
import e1_run as R  # noqa: E402
import e1_eval as E  # noqa: E402

ROLL_SUNDAYS = ('2025-06-15', '2025-09-14', '2025-12-14', '2026-03-15')
IDX = ('NQ', 'ES', 'YM', 'RTY')


def event_bars(series):
    d = R.load(series)
    h, l, c, v = (d[k].values.astype(float) for k in ('high', 'low', 'close', 'volume'))
    a = R.atr_wilder(h, l, c)
    dc = np.r_[np.nan, np.diff(c)]
    ev = np.zeros(len(c), bool)
    with np.errstate(invalid='ignore'):
        sp = (np.abs(dc[1:-1]) > 4 * a[:-2]) & (np.sign(dc[1:-1]) != np.sign(dc[2:])) & \
             (np.abs(dc[1:-1] + dc[2:]) < 0.25 * np.abs(dc[1:-1]))
    ev[1:-1] |= sp
    n_spike = int(sp.sum())
    day = d['dayid'].values
    dv = pd.Series(v).groupby(day).sum()
    thin_day = dv < 0.15 * dv.median()
    thin = thin_day.reindex(day).values.astype(bool)
    ev |= thin
    n_switch = 0
    if series.split('_')[0] in IDX:
        dt = d['datetime']
        for s in ROLL_SUNDAYS:
            i = np.searchsorted(dt.values, np.datetime64(s + 'T21:00'))
            if 0 < i < len(c) and (dt.iloc[i] - dt.iloc[i - 1]) > pd.Timedelta(hours=20):
                ev[i] = True; n_switch += 1
        edges = np.where(np.diff(thin.astype(int)) != 0)[0] + 1
        ev[edges] = True
        n_switch += len(edges)
    return ev, dict(spikes=n_spike, thin_bars=int(thin.sum()), thin_days=int(thin_day.sum()), switch_bars=n_switch)


def clean_mask(z, ev):
    org = z['org']
    cb = np.r_[0, np.cumsum(ev)]
    lo = np.maximum(org - 14, 0)
    hi = np.minimum(org + R.KMAX, len(ev) - 1)
    return (cb[hi + 1] - cb[lo]) == 0


def subset(z, keep):
    no = len(z['org'])
    out = {}
    for k, v in z.items():
        if k == 'meta' or not hasattr(v, 'shape') or v.ndim == 0 or len(v) != no or k.startswith('IS_'):
            out[k] = v
        else:
            out[k] = v[keep]
    return out


def hold_point(S, pools):
    rows = []
    for pool, names in pools.items():
        fam = []
        for H in E.HS:
            for m in E.VARIANTS:
                per = {}
                for s in names:
                    a, r = E.errs(S[s], m, H, 'HOLD'), E.errs(S[s], 'rw', H, 'HOLD')
                    per[s] = float(np.mean(np.abs(a['e'])) / np.mean(np.abs(r['e'])))
                am, ar = E.pooled_series(S, names, m, H, 'HOLD', 'abs')
                dm, p = E.dm_test(am - ar, H)
                ci = E.cbb_ratio(am, ar, 2 * H)
                devm, devr = E.pooled_series(S, names, m, H, 'DEV', 'abs')
                fam.append(dict(pool=pool, H=H, m=m, mae_ratio=float(am.sum() / ar.sum()), p=p, ci=ci,
                                n_sym_better=int(sum(x < 1 for x in per.values())), per=per,
                                dev_ratio=float(devm.sum() / devr.sum()), n=int(len(am))))
        for r, ph in zip(fam, E.holm([r['p'] for r in fam])):
            r['p_holm'] = float(ph)
            need = math.ceil(2 * len(names) / 3)
            r['PASS'] = bool(r['mae_ratio'] < 1 and r['p_holm'] < 0.05 and r['n_sym_better'] >= need and r['dev_ratio'] < 1)
        rows += fam
    return rows


def rw_bands(S, pools, keepmasks=None):
    out = []
    for pool, names in pools.items():
        for sch in ('U0', 'U2', 'U3', 'U4'):
            acc = {k: ([], []) for k in E.HS}
            for s in names:
                z = S[s]
                res = E.bands_series(z, 'rw', 2000, schemes=(sch,))
                hold = ~z['dev']
                if keepmasks is not None:
                    hold = hold & keepmasks[s]
                for k in E.HS:
                    ok, sc = res[(sch, k)]
                    sel = (hold & ok)[ok]
                    acc[k][0].append(sc['cov'][sel]); acc[k][1].append(z['vt'][ok][sel])
            row = dict(pool=pool, sch=sch)
            worst = 0.0
            for k in E.HS:
                cv, vt = np.concatenate(acc[k][0]), np.concatenate(acc[k][1])
                row[f'cov{k}'] = float(cv.mean())
                for g in (0, 1, 2):
                    if (vt == g).any():
                        worst = max(worst, abs(cv[vt == g].mean() - 0.8))
                        row[f'cov{k}_vt{g}'] = float(cv[vt == g].mean())
            row['worst_tercile_dev'] = worst
            row['calibrated'] = bool(all(abs(row[f'cov{k}'] - 0.8) <= 0.05 for k in E.HS) and worst <= 0.08)
            out.append(row)
    return out


def summarize(tag, rows, bands):
    print(f'\n=== {tag}')
    print('passes:', [(r['pool'], r['H'], r['m']) for r in rows if r['PASS']] or 'none',
          '| min raw p', round(min(r['p'] for r in rows), 3), '| min Holm', round(min(r['p_holm'] for r in rows), 3))
    for pool in ('CME_5m', 'CME_1h', 'BTC_1h'):
        pr = [r for r in rows if r['pool'] == pool]
        if not pr:
            continue
        best = min(pr, key=lambda r: r['mae_ratio'])
        fam = lambda ms: [r['mae_ratio'] for r in pr if r['m'] in ms]
        f_ci_ex = all(r['ci'][0] > 1 for r in pr if r['m'] == 'f')
        print(f"{pool}: n(H60) {[r['n'] for r in pr if r['H'] == 60][0]}; best {best['m']} H{best['H']} {best['mae_ratio']:.4f} "
              f"(p {best['p']:.2f}); b {min(fam(['b50','b100','b200','bL100'])):.3f}-{max(fam(['b50','b100','b200','bL100'])):.3f}; "
              f"c0 {min(fam(['c0'])):.3f}-{max(fam(['c0'])):.3f}; f {min(fam(['f'])):.3f}-{max(fam(['f'])):.3f} (all f CIs > 1: {f_ci_ex}); "
              f"e {min(fam(['e'])):.3f}-{max(fam(['e'])):.3f}; c,d,a2,g {min(fam(['c','d','a2','g'])):.3f}-{max(fam(['c','d','a2','g'])):.3f}")
    for b in bands:
        print(f"  bands {b['pool']} {b['sch']}: cov k20/60/120 {b['cov20']:.3f}/{b['cov60']:.3f}/{b['cov120']:.3f}; "
              f"worst tercile dev {100 * b['worst_tercile_dev']:.1f} pp; calibrated {b['calibrated']}")


def main():
    S = E.load_all()
    info, keep = {}, {}
    for s in S:
        if s.startswith('BTC'):
            d = R.load(s)
            ev = np.zeros(len(d), bool)
            h, l, c = (d[k].values.astype(float) for k in ('high', 'low', 'close'))
            a = R.atr_wilder(h, l, c); dc = np.r_[np.nan, np.diff(c)]
            with np.errstate(invalid='ignore'):
                ev[1:-1] = (np.abs(dc[1:-1]) > 4 * a[:-2]) & (np.sign(dc[1:-1]) != np.sign(dc[2:])) & \
                           (np.abs(dc[1:-1] + dc[2:]) < 0.25 * np.abs(dc[1:-1]))
            inf = dict(spikes=int(ev.sum()), thin_bars=0, thin_days=0, switch_bars=0)
        else:
            ev, inf = event_bars(s)
        cm = clean_mask(S[s], ev)
        hold = ~S[s]['dev']
        inf['hold_excluded_share'] = float(1 - cm[hold].mean())
        inf['dev_excluded_share'] = float(1 - cm[~hold].mean())
        info[s] = inf
        keep[s] = cm
        print(s, inf)
    S_clean = {s: subset(S[s], S[s]['dev'] | keep[s]) for s in S}
    for s in S_clean:
        S_clean[s]['meta'] = S[s]['meta']
    out = {'events': info}
    out['orig'] = hold_point(S, E.POOLS)
    out['orig_bands'] = rw_bands(S, E.POOLS)
    summarize('PRE-REGISTERED DATA (recomputed)', out['orig'], out['orig_bands'])
    out['clean'] = hold_point(S_clean, E.POOLS)
    out['clean_bands'] = rw_bands(S, E.POOLS, keepmasks=keep)
    summarize('CLEAN holdout origins', out['clean'], out['clean_bands'])
    nogc = {k: [s for s in v if s != 'GC_5m'] for k, v in E.POOLS.items() if k == 'CME_5m'}
    out['nogc'] = hold_point(S, nogc)
    out['nogc_bands'] = rw_bands(S, nogc)
    summarize('CME 5m without GC (pre-registered data otherwise)', out['nogc'], out['nogc_bands'])

    def conv(o):
        if isinstance(o, (np.floating,)): return float(o)
        if isinstance(o, (np.integer, np.bool_)): return int(o)
        if isinstance(o, tuple): return list(o)
        return str(o)
    json.dump(out, open(os.path.join(HERE, 'out', 'clean_eval.json'), 'w'), default=conv, indent=1)


if __name__ == '__main__':
    main()
