"""E1 · R10 fourth pass (red-team verifier). Usage: python3 -I e1_r10d_dependence.py
Reads the original forecasts (out/*.npz); writes out/r10d/dependence.json. No E1 file is changed.

What the earlier R10 passes did not test:
  A. Effective sample size. Section 3 counts "independent 60-bar windows" as origins/H summed over symbols
     (~700 CME 5m, ~180 CME 1h). The symbols trade at the same timestamps and co-move. Here:
       - distinct holdout timestamps per pool and distinct-time H-windows (n_ts / H);
       - average pairwise cross-symbol correlation of the realized H-move (Y_H / ATR);
       - effective number of symbols for the pooled loss differential:
         N_eff = mean_s(LRV_s / n_s) / (LRV_pool / n_pool), LRV = Bartlett HAC long-run variance at lag H
         (the estimator of section 1.4). N_eff = N means independent symbols, 1 means one series.
  B. HAC bandwidth sensitivity of the pre-registered one-sided DM test (section 1.4 uses Bartlett lag H):
     every holdout cell (99) x {MAE, RMSE, path-MAE} at lags H, 2H, 4H; smallest p and cells below 0.05.
  C. POST-HOC diagnostic, not pre-registered: Mincer-Zarnowitz slope through the origin of the realized
     H-move on the forecast (both / ATR_t), pooled over symbols, holdout. beta ~ 0: no signal; 0 < beta < 1
     with CI > 0: some signal, over-scaled; beta < 0: contrarian. CI: circular block bootstrap over the
     pooled timestamp index (blocks 2H; symbols resampled jointly). Same for the structure bias alone
     (x = bias in {-1, 0, +1}): beta = mean signed H-move in the bias direction, plus the bias hit rate.
  D. Adversarial Monte-Carlo tests of the E1 statistics helpers (e1_eval.dm_test, e1_eval.cbb_ratio) under
     a known null: a fat-tailed random walk with volatility clustering; two persistent forecasts +delta and
     -delta of equal expected loss (by symmetry). Rejection rate of the one-sided 5% DM test (nominal 0.05)
     at Bartlett lags H (pre-registered), 2H and 4H, and coverage of ratio = 1 by the 95% block-bootstrap CI
     (nominal 0.95), at series lengths and horizons like the CME 1h and CME 5m holdouts.
  E. The section 4.3 power table (e1_r10b_stats.py) uses the same Bartlett-lag-H variance. Recomputed with
     lags H, 2H and 4H: power to detect a 2% MAE reduction, alpha 0.05 and first Holm step 0.05/33.
"""
import os, sys, json, math
import numpy as np
import pandas as pd
from scipy import stats
from scipy.signal import lfilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e1_eval as E  # noqa: E402

OUTD = os.path.join(HERE, 'out', 'r10d')
os.makedirs(OUTD, exist_ok=True)
rng = np.random.default_rng(20261130)
HS = E.HS
VAR = E.VARIANTS


def nw(d, L):
    return E.nw_var(np.asarray(d, float), L)


def dm_p(d, H, L):
    """One-sided DM p (H1: mean(d) < 0) with Bartlett lag L and the HLN correction for horizon H."""
    d = np.asarray(d, float)
    d = d[~np.isnan(d)]
    n = len(d)
    v = nw(d, L)
    if v <= 0 or n < 3 * H:
        return np.nan
    dm = d.mean() / math.sqrt(v / n)
    dm *= math.sqrt(max((n + 1 - 2 * H + H * (H - 1) / n) / n, 1e-12))
    return float(stats.t.cdf(dm, n - 1))


def frame(S, names, m, H, fn):
    cols = []
    for s in names:
        a = E.errs(S[s], m, H, 'HOLD')
        cols.append(pd.Series(fn(S[s], a, s), index=a['t'], name=s))
    return pd.concat(cols, axis=1).sort_index()


# ----------------------------------------------------------------------------- A. effective sample size
def part_a(S):
    out = {}
    for pool, names in E.POOLS.items():
        for H in HS:
            Y = frame(S, names, 'rw', H, lambda z, a, s: a['Y'] / a['A'])
            need = int(np.ceil(len(names) / 2))
            ok = (Y.notna().sum(axis=1) >= need).values
            n_ts = int(ok.sum())
            rec = dict(n_timestamps=n_ts, n_origins=int(Y.notna().values.sum()),
                       windows_distinct_time=round(n_ts / H, 1),
                       windows_report_rule=round(int(Y.notna().values.sum()) / H, 1))
            if len(names) > 1:
                cm = Y.corr().values
                off = cm[~np.eye(len(names), dtype=bool)]
                rec['corr_Y_mean'] = float(np.mean(off))
                rec['corr_Y_min'] = float(np.min(off))
                rec['corr_Y_max'] = float(np.max(off))
                eq = [s for s in names if s.split('_')[0] in ('NQ', 'ES', 'YM', 'RTY')]
                ce = Y[eq].corr().values
                rec['corr_Y_equity_mean'] = float(np.mean(ce[~np.eye(len(eq), dtype=bool)]))
                neff = {}
                for m in ('a2', 'c', 'd', 'e', 'f', 'g', 'c0', 'b100'):
                    D = frame(S, names, m, H, lambda z, a, s, m=m: np.abs(a['e']) -
                              np.abs(E.errs(z, 'rw', H, 'HOLD')['e']))
                    per = [nw(D[s].dropna().values, H) / D[s].notna().sum() for s in names]
                    pooled = D.mean(axis=1).values[ok]
                    vp = nw(pooled, H) / len(pooled)
                    neff[m] = float(np.mean(per) / vp) if vp > 0 else np.nan
                rec['N_eff_lossdiff'] = neff
                rec['N'] = len(names)
            out[f'{pool}_H{H}'] = rec
    return out


# ----------------------------------------------------------------------------- B. HAC bandwidth sensitivity
def part_b(S):
    rows = []
    for pool, names in E.POOLS.items():
        for H in HS:
            for m in VAR:
                rec = dict(pool=pool, H=H, m=m)
                for key, field in (('mae', 'abs'), ('rmse', 'sq'), ('pmae', 'pm')):
                    a, r = E.pooled_series(S, names, m, H, 'HOLD', field)
                    d = a - r
                    for mult in (1, 2, 4):
                        rec[f'p_{key}_L{mult}H'] = dm_p(d, H, mult * H)
                rows.append(rec)
    summ = {}
    for key in ('mae', 'rmse', 'pmae'):
        for mult in (1, 2, 4):
            col = f'p_{key}_L{mult}H'
            ps = np.array([r[col] for r in rows], float)
            j = int(np.nanargmin(ps))
            hol = {}
            for pool in E.POOLS:
                idx = [i for i, r in enumerate(rows) if r['pool'] == pool]
                hol[pool] = float(np.nanmin(E.holm(ps[idx])))
            summ[col] = dict(min_p=float(ps[j]), at=f"{rows[j]['pool']} H={rows[j]['H']} {rows[j]['m']}",
                             n_below_005=int(np.sum(ps < 0.05)),
                             below_005=[f"{r['pool']} H={r['H']} {r['m']} p={r[col]:.3f}" for r in rows if r[col] < 0.05],
                             min_holm_per_pool=hol)
    return rows, summ


# ----------------------------------------------------------------------------- C. Mincer-Zarnowitz (post-hoc)
def ts_sums(S, names, H, xfn):
    """Per pooled timestamp: sum_s x*y, sum_s x*x, hits, valid (sign(x) vs sign(y), both non-zero)."""
    xs, ys = [], []
    for s in names:
        a = E.errs(S[s], 'rw', H, 'HOLD')
        x = xfn(S[s], s, H)
        y = a['Y'] / a['A']
        xs.append(pd.Series(x, index=a['t'], name=s))
        ys.append(pd.Series(y, index=a['t'], name=s))
    X = pd.concat(xs, axis=1).sort_index()
    Yv = pd.concat(ys, axis=1).sort_index()
    need = int(np.ceil(len(names) / 2))
    ok = (Yv.notna().sum(axis=1) >= need).values
    X, Yv = X.values[ok], Yv.values[ok]
    sxy = np.nansum(X * Yv, axis=1)
    sxx = np.nansum(X * X, axis=1)
    sx, sy = np.sign(X), np.sign(Yv)
    val = (sx != 0) & (sy != 0) & ~np.isnan(X) & ~np.isnan(Yv)
    hit = ((sx == sy) & val).sum(1).astype(float)
    up = ((sy > 0) & val).sum(1).astype(float)
    return sxy, sxx, hit, up, val.sum(1).astype(float)


def cbb_ratio(a, b, L, reps=1000):
    n = len(a)
    L = max(1, min(L, n // 4))
    nb = int(np.ceil(n / L))
    ca = np.r_[0.0, np.cumsum(np.r_[a, a[:L]])]
    cb = np.r_[0.0, np.cumsum(np.r_[b, b[:L]])]
    st = rng.integers(0, n, size=(reps, nb))
    r = (ca[st + L] - ca[st]).sum(1) / (cb[st + L] - cb[st]).sum(1)
    return [float(np.percentile(r, 2.5)), float(np.percentile(r, 97.5))]


def part_c(S):
    out = []
    for pool, names in E.POOLS.items():
        for H in HS:
            specs = [(m, (lambda z, s, H, m=m: z[f'WF_dT_{m}_{H}'][~z['dev']].astype(float) /
                          z['atr'][~z['dev']].astype(float))) for m in VAR]
            specs.append(('bias', lambda z, s, H: z['bias'][~z['dev']].astype(float)))
            for m, fn in specs:
                sxy, sxx, hit, up, val = ts_sums(S, names, H, fn)
                if sxx.sum() == 0:
                    continue
                beta = float(sxy.sum() / sxx.sum())
                rec = dict(pool=pool, H=H, m=m, beta=beta, beta_ci=cbb_ratio(sxy, sxx, 2 * H),
                           hit=float(hit.sum() / val.sum()), hit_ci=cbb_ratio(hit, val, 2 * H),
                           up=float(up.sum() / val.sum()), n_valid=int(val.sum()))
                rec['hit_minus_up_ci'] = cbb_ratio(hit - up, val, 2 * H)
                # per-symbol slope signs
                sg = []
                for s in names:
                    z = S[s]
                    x = fn(z, s, H)
                    a = E.errs(z, 'rw', H, 'HOLD')
                    y = a['Y'] / a['A']
                    den = np.sum(x * x)
                    if den > 0:
                        sg.append(float(np.sum(x * y) / den))
                rec['beta_per_symbol'] = sg
                out.append(rec)
    return out


# ----------------------------------------------------------------------------- D. Monte-Carlo size tests
def sim_null(n, H, reps):
    """Rejection rate of one-sided 5% DM (Bartlett lag H and 2H) and 95% CBB coverage of ratio 1."""
    rej1 = rej2 = rej4 = cov = 0
    for _ in range(reps):
        m = n + H + 300
        eps = rng.normal(0, 0.1, m)
        eps[0] = 0.0
        ls = lfilter([1.0], [1.0, -0.98], eps)        # log-vol AR(1), phi = 0.98
        x = np.exp(ls) * rng.standard_t(4, m) / math.sqrt(2.0)
        C = np.cumsum(x)
        atr = pd.Series(np.abs(x)).ewm(alpha=1 / 14, adjust=False).mean().values
        mom = pd.Series(np.r_[0.0, x[1:] / atr[:-1]]).ewm(span=20, adjust=False).mean().values
        t = np.arange(300, 300 + n)
        Y = (C[t + H] - C[t]) / atr[t]
        delta = 0.8 * math.sqrt(H) * mom[t]          # persistent forecast, ATR units
        la, lb = np.abs(Y - delta), np.abs(Y + delta)  # equal expected loss by symmetry
        d = la - lb
        rej1 += dm_p(d, H, H) < 0.05
        rej2 += dm_p(d, H, 2 * H) < 0.05
        rej4 += dm_p(d, H, 4 * H) < 0.05
        lo, hi = E.cbb_ratio(la, lb, 2 * H, reps=1000)
        cov += (lo <= 1.0 <= hi)
    return dict(n=n, H=H, reps=reps, reject_L1H=rej1 / reps, reject_L2H=rej2 / reps, reject_L4H=rej4 / reps,
                ci_cover=cov / reps)


def part_d():
    res = []
    for n, H, reps in ((2325, 60, 300), (2325, 120, 300), (7330, 60, 200)):
        r = sim_null(n, H, reps)
        for key in ('reject_L1H', 'reject_L2H', 'reject_L4H'):
            r[key + '_wilson'] = list(E.wilson(int(round(r[key] * reps)), reps)[1:])
        r['ci_cover_wilson'] = list(E.wilson(int(round(r['ci_cover'] * reps)), reps)[1:])
        res.append(r)
        print('D', r, flush=True)
    return res


# ----------------------------------------------------------------------------- E. power by HAC bandwidth
def part_e(S):
    za, zh = stats.norm.ppf(0.95), stats.norm.ppf(1 - 0.05 / 33)
    out = []
    for pool, names in E.POOLS.items():
        for H in HS:
            for m in ('a2', 'c', 'd', 'e', 'g'):
                am, ar = E.pooled_series(S, names, m, H, 'HOLD', 'abs')
                d = am - ar
                n = len(d)
                corr = math.sqrt((n + 1 - 2 * H + H * (H - 1) / n) / n)
                rec = dict(pool=pool, H=H, m=m)
                for mult in (1, 2, 4):
                    se = math.sqrt(nw(d, mult * H) / n) / corr
                    shift = 0.02 * ar.mean() / se
                    rec[f'pow_L{mult}H'] = [float(stats.norm.cdf(shift - za)), float(stats.norm.cdf(shift - zh))]
                    rec[f'lrv_L{mult}H'] = float(nw(d, mult * H))
                out.append(rec)
    return out


if __name__ == '__main__':
    S = E.load_all()
    R = {}
    R['A'] = part_a(S); print('A done', flush=True)
    for k, v in R['A'].items():
        print(' ', k, {kk: vv for kk, vv in v.items() if kk != 'N_eff_lossdiff'}, v.get('N_eff_lossdiff'))
    R['B_rows'], R['B'] = part_b(S); print('B done', flush=True)
    for k, v in R['B'].items():
        print(' ', k, v['min_p'], v['at'], v['n_below_005'], v['below_005'][:6], v['min_holm_per_pool'])
    R['C'] = part_c(S); print('C done', flush=True)
    for r in R['C']:
        if r['H'] == 60 or r['m'] in ('f', 'bias'):
            print(f"  {r['pool']:7s} H={r['H']:3d} {r['m']:5s} beta={r['beta']:+.3f} [{r['beta_ci'][0]:+.3f},{r['beta_ci'][1]:+.3f}]"
                  f" hit={r['hit']:.3f} up={r['up']:.3f} hit-up CI [{r['hit_minus_up_ci'][0]:+.3f},{r['hit_minus_up_ci'][1]:+.3f}]"
                  f" sym>0 {sum(b > 0 for b in r['beta_per_symbol'])}/{len(r['beta_per_symbol'])}")
    R['E'] = part_e(S); print('E done', flush=True)
    for r in R['E']:
        print(f"  {r['pool']:7s} H={r['H']:3d} {r['m']:2s} power L=H {r['pow_L1H'][0]:.2f}/{r['pow_L1H'][1]:.2f}"
              f"  2H {r['pow_L2H'][0]:.2f}/{r['pow_L2H'][1]:.2f}  4H {r['pow_L4H'][0]:.2f}/{r['pow_L4H'][1]:.2f}"
              f"  LRV 4H/H {r['lrv_L4H'] / r['lrv_L1H']:.2f}")
    R['D'] = part_d(); print('D done', flush=True)

    def conv(o):
        if isinstance(o, (np.floating,)): return float(o)
        if isinstance(o, (np.integer,)): return int(o)
        if isinstance(o, (np.bool_,)): return bool(o)
        return str(o)
    json.dump(R, open(os.path.join(OUTD, 'dependence.json'), 'w'), default=conv, indent=1)
    print('wrote', os.path.join(OUTD, 'dependence.json'))
