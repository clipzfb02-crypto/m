#!/usr/bin/env python3
"""R10 independent re-implementation (no import of e1_run / e1_eval) of key E1 quantities.

From the raw CSV, with separately written code (loops, np.polyfit), for one 1h series:
  ATR(14) Wilder, Y_60 = C[t+60]-C[t], b100 terminal forecast (polyfit slope x 60),
  c0 terminal forecast (EMA-20 of dC/ATR_{t-1}, fixed 12-bar half-life decay),
  a2 drift for the first and last walk-forward block, the e state means for one block,
  and the f target level (nearest untaken PDH or unbroken confirmed swing on the bias side)
  at sampled holdout origins.
Compare with the arrays e1_run stored in E1_forecast_paths/out/<series>.npz, then recompute
the per-symbol holdout MAE ratios of b100, c0 and the stored f forecast against the RW, and
compare with results.json.

Usage: python3 -I r10_independent.py [SERIES]   (default NQ_1h; CME 1h or BTC_1h)
"""
import os, sys, glob, json, math
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
E1OUT = os.path.join(HERE, '..', 'E1_forecast_paths', 'out')
SP = '/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad'


def load_raw(series):
    sym, tf = series.split('_')
    if sym == 'BTC':
        d = pd.read_csv(SP + '/brief/study/classic_tools/btc_1h.csv')
    else:
        d = pd.read_csv(glob.glob(SP + f'/brief/study/amt_data/cme/{sym}/{sym}_1h_*.csv')[0])
    d['datetime'] = pd.to_datetime(d['datetime'])
    d = d.sort_values('datetime').drop_duplicates('datetime').reset_index(drop=True)
    return d


def wilder_atr(h, l, c, n=14):
    out = np.empty(len(c))
    for i in range(len(c)):
        tr = h[i] - l[i] if i == 0 else max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1]))
        out[i] = tr if i == 0 else out[i - 1] + (tr - out[i - 1]) / n
    return out


def ema(x, span):
    a = 2.0 / (span + 1)
    out = np.empty(len(x)); out[0] = x[0]
    for i in range(1, len(x)):
        out[i] = out[i - 1] + a * (x[i] - out[i - 1])
    return out


def bias_and_levels(h, l, c, p=5, cap=50):
    """Slow, separately written structure: confirmed pivots usable from i+p; BOS bias;
    nearest unbroken confirmed swing above/below the current bar's range."""
    n = len(c)
    bias = np.zeros(n, int); near_hi = np.full(n, np.nan); near_lo = np.full(n, np.nan)
    sh, sl = [], []
    last_sh = last_sl = None
    sh_live = sl_live = False
    b = 0
    for t in range(n):
        i = t - p
        if i >= p:
            if h[i] > h[i - p:i].max() and h[i] >= h[i + 1:i + p + 1].max():
                last_sh, sh_live = h[i], True
                sh = (sh + [h[i]])[-cap:]
            if l[i] < l[i - p:i].min() and l[i] <= l[i + 1:i + p + 1].min():
                last_sl, sl_live = l[i], True
                sl = (sl + [l[i]])[-cap:]
        if sh_live and c[t] > last_sh:
            b, sh_live = 1, False
        if sl_live and c[t] < last_sl:
            b, sl_live = -1, False
        bias[t] = b
        sh = [x for x in sh if x > h[t]]
        sl = [x for x in sl if x < l[t]]
        if sh: near_hi[t] = min(sh)
        if sl: near_lo[t] = max(sl)
    return bias, near_hi, near_lo


def main(series):
    z = np.load(os.path.join(E1OUT, f'{series}.npz'))
    meta = json.load(open(os.path.join(E1OUT, f'{series}_meta.json')))
    d = load_raw(series)
    h, l, c, o = (d[k].values.astype(float) for k in ('high', 'low', 'close', 'open'))
    n = len(c)
    assert n == meta['n'], (n, meta['n'])
    org = z['org']
    atr = wilder_atr(h, l, c)
    rep = {}
    rep['atr_maxreldiff'] = float(np.max(np.abs(atr[org] - z['atr']) / atr[org]))
    Y60 = c[org + 60] - c[org]
    rep['Y60_maxabs'] = float(np.max(np.abs(Y60 - z['Y_60'])))
    # c0
    x = np.r_[0.0, np.diff(c) / atr[:-1]]
    m = ema(x, 20)
    g60 = sum(0.5 ** ((j - 1) / 12.0) for j in range(1, 61))
    c0 = atr[org] * m[org] * g60
    rep['c0_maxreldiff'] = float(np.max(np.abs(c0 - z['WF_dT_c0_60']) / (np.abs(c0) + 1e-9 * atr[org])))
    # b100 via polyfit on a sample of origins
    samp = org[::37]
    b100 = np.array([np.polyfit(np.arange(100), c[t - 99:t + 1], 1)[0] * 60 for t in samp])
    zi = np.searchsorted(org, samp)
    rep['b100_maxabs_over_atr'] = float(np.max(np.abs(b100 - z['WF_dT_b100_60'][zi]) / atr[samp]))
    # a2 for first and last block
    T0, R = meta['T0'], meta['R']
    for T in (meta['blocks'][0]['T'], meta['blocks'][-1]['T']):
        tr = np.arange(600, T - 120)
        mu = float(np.mean((c[tr + 1] - c[tr]) / atr[tr]))
        stored = [b for b in meta['blocks'] if b['T'] == T][0]['mu']
        rep[f'a2_mu_T{T}'] = (mu, stored)
    # structure, vol tercile and e state means for the last block (independent)
    bias, nh, nl = bias_and_levels(h, l, c)
    rep['bias_mismatch_share'] = float(np.mean(bias[org] != z['bias']))
    ratio = atr / c
    vt = np.full(n, -1)
    for t in range(499, n):
        w = ratio[t - 499:t + 1]
        r = (np.sum(w < w[-1]) + (np.sum(w == w[-1]) + 1) / 2) / 500.0   # average-rank percentile
        vt[t] = 0 if r < 1 / 3 else (1 if r < 2 / 3 else 2)
    rep['vt_mismatch_share'] = float(np.mean(vt[org] != z['vt']))
    T = meta['blocks'][-1]['T']
    tr = np.arange(600, T - 120)
    tr = tr[vt[tr] >= 0]
    st = 3 * (bias[tr] + 1) + vt[tr]
    df = pd.DataFrame({'st': st, 'y': (c[tr + 60] - c[tr]) / atr[tr]})
    gm = df.groupby('st').y.agg(['mean', 'size'])
    stored_cnt = meta['blocks'][-1]['e_cnt']
    rep['e_counts_equal'] = bool(all(int(gm['size'].get(s, 0)) == stored_cnt[s] for s in range(9)))
    # f target level at sampled holdout origins (independent PDH logic, CME day from 18:00 NY)
    if series.startswith('BTC'):
        day = d['datetime'].dt.normalize()
    else:
        ny = d['datetime'].dt.tz_localize('UTC').dt.tz_convert('America/New_York').dt.tz_localize(None)
        day = (ny + pd.Timedelta(hours=6)).dt.normalize()
    dayv = day.values
    hold = org[~z['dev']]
    fs = hold[::53]
    tg = []
    for t in fs:
        cur = dayv[t]
        prev_days = np.unique(dayv[:t][dayv[:t] < cur])
        tgt = np.nan
        if len(prev_days):
            pdm = dayv == prev_days[-1]
            pdh, pdl = h[pdm].max(), l[pdm].min()
            today = (dayv == cur) & (np.arange(n) <= t)
            up_pd = pdh if h[today].max() < pdh else np.nan
            dn_pd = pdl if l[today].min() > pdl else np.nan
            if bias[t] == 1:
                tgt = np.fmin(nh[t], up_pd)
            elif bias[t] == -1:
                tgt = np.fmax(nl[t], dn_pd)
        tg.append(tgt)
    tg = np.array(tg)
    # stored f forecast is p*(L-C)*min(1,k/k*); recover L only where the stored f at H=120 != 0 is not needed:
    # compare our L against the target implied by the stored distance-bucket logic is not stored, so
    # compare the bias-side direction and the existence of a target with the stored f sign/zero pattern.
    fz = z['WF_dT_f_60'][np.searchsorted(org, fs)]
    have = ~np.isnan(tg)
    sign_ok = np.mean(np.sign(fz[have & (fz != 0)]) == np.sign(tg[have & (fz != 0)] - c[fs][have & (fz != 0)]))
    rep['f_target_found_share'] = float(have.mean())
    rep['f_sign_agrees_with_independent_target'] = float(sign_ok)
    rep['f_nonzero_where_no_target'] = int(np.sum((~have) & (fz != 0)))
    # holdout MAE ratios (independent arithmetic)
    hm = ~z['dev']
    Ah = atr[org][hm]
    for H in (20, 60, 120):
        Yh = (c[org + H] - c[org])[hm]
        rw = np.mean(np.abs(Yh) / Ah)
        out = {}
        for mth in ('b100', 'c0', 'f', 'e', 'c'):
            f = z[f'WF_dT_{mth}_{H}'][hm].astype(float)
            out[mth] = round(float(np.mean(np.abs(f - Yh) / Ah) / rw), 4)
        rep[f'mae_ratio_H{H}'] = out
    Rj = json.load(open(os.path.join(E1OUT, 'results.json')))
    pool = 'BTC_1h' if series.startswith('BTC') else 'CME_1h'
    rep['results_json_per_symbol'] = {H: {r['m']: round(r['per'][series]['mae'], 4) for r in Rj['point']
                                          if r['pool'] == pool and r['period'] == 'HOLD' and r['H'] == H and r['m'] in ('b100', 'c0', 'f', 'e', 'c')}
                                      for H in (20, 60, 120)}
    for k, v in rep.items():
        print(f'{series} {k}: {v}')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'NQ_1h')
