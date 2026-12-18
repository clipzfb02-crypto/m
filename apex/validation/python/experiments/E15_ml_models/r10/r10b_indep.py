"""R10 (2026-12-03) independent re-derivation of the E15 labels and events, written from the pre-registration text
(A1-A4) only. It does not import e15feat, e15models or e15run; it uses e15data.load for the bars (the loader was
reviewed separately) and recomputes ATR, sigma50, levels, labels, onsets and costs itself, by brute force.

1. COMPLETENESS on contiguous stretches of decision bars (not a sample of existing rows): for every bar t in the
   stretch, enumerate the (a) candidates (PDH/PDL untaken, nearest untaken confirmed swing high/low, band 0.25-6 ATR),
   their labels at H = 20 and HEUR0, and compare the SET of (t, kind) with the stored rows -> finds dropped or extra
   rows, not only wrong ones. Same for the (c) DOL onsets (d_up/d_dn over PDH, PWH, swings; r_t; onset; side).
2. COSTS: recompute gross / cost / net of EVERY stored (c) row of all 12 datasets from raw opens with the A4 cost table
   typed in here by hand (not read from e2data).
Usage: python -I r10b_indep.py   (writes nothing; prints)
"""
import math
import pickle
import sys

import numpy as np
import pandas as pd
from scipy.stats import norm

E15 = "/home/user/m/apex/validation/python/experiments/E15_ml_models"
sys.path.insert(0, E15)
import e15data  # noqa: E402

OUT = E15 + "/out"
# A4 costs per side, typed from the pre-registration text (price points; BTC: fraction of price)
COST_A4 = {"NQ": 0.375, "ES": 0.30, "YM": 1.5, "RTY": 0.15, "CL": 0.0125, "BTC": 0.0005}
TICK = {"NQ": 0.25, "ES": 0.25, "YM": 1.0, "RTY": 0.1, "CL": 0.01, "BTC": 0.01}
STRIDE = {"NQL_5m": 6, "NQL_15m": 2, "BTC_1h": 2}


def wilder(x, n):
    out = np.full(len(x), np.nan)
    s = np.mean(x[:n])
    out[n - 1] = s
    for i in range(n, len(x)):
        s += (x[i] - s) / n
        out[i] = s
    return out


def bars(ds):
    d, meta = e15data.load(ds)
    o, h, l, c = (d[k].values.astype(float) for k in ("open", "high", "low", "close"))
    pc = np.r_[np.nan, c[:-1]]
    tr = np.nanmax(np.vstack([h - l, np.abs(h - pc), np.abs(l - pc)]), 0)
    tr[0] = h[0] - l[0]
    return d, meta, o, h, l, c, wilder(tr, 14)


def win_ok(d, t, H):
    if t + H >= len(d):
        return False
    seg = d.seg.values
    bad = d.bad.values
    return bool(seg[t + H] == seg[t] and not bad[t:t + H + 1].any())


class Levels:
    """Brute-force level state at bar t, straight from A3."""

    def __init__(self, d, h, l, tick, sym):
        self.h, self.l, self.tick = h, l, tick
        sess = pd.Series(d.sess.values)
        self.dayid = (sess != sess.shift()).cumsum().values - 1
        self.day0 = np.r_[0, np.flatnonzero(np.diff(self.dayid)) + 1]
        g = pd.Series(h).groupby(self.dayid)
        self.dh, self.dl = g.max().values, pd.Series(l).groupby(self.dayid).min().values
        sd = pd.to_datetime(d.sess)
        wk = (sd - pd.to_timedelta(sd.dt.dayofweek, unit="D")).values  # Monday-based week of the session day
        wks = pd.Series(wk)
        self.wkid = (wks != wks.shift()).cumsum().values - 1
        self.wk0 = np.r_[0, np.flatnonzero(np.diff(self.wkid)) + 1]
        self.wh, self.wl = pd.Series(h).groupby(self.wkid).max().values, pd.Series(l).groupby(self.wkid).min().values

    def _untaken_hi(self, lv, start, t):
        return not (self.h[start:t + 1] >= lv + self.tick - 1e-9).any()

    def _untaken_lo(self, lv, start, t):
        return not (self.l[start:t + 1] <= lv - self.tick + 1e-9).any()

    def pd_levels(self, t):
        k = self.dayid[t]
        if k == 0:
            return None, None
        s = self.day0[k]
        hi, lo = self.dh[k - 1], self.dl[k - 1]
        return (hi if self._untaken_hi(hi, s, t) else None), (lo if self._untaken_lo(lo, s, t) else None)

    def pw_levels(self, t):
        k = self.wkid[t]
        if k == 0:
            return None, None
        s = self.wk0[k]
        hi, lo = self.wh[k - 1], self.wl[k - 1]
        return (hi if self._untaken_hi(hi, s, t) else None), (lo if self._untaken_lo(lo, s, t) else None)

    def swings(self, t):
        h, l = self.h, self.l
        his, los = [], []
        for i0 in range(max(5, t - 5 - 500), t - 4):  # usable bar av = i0 + 5 <= t, t - av <= 500
            av = i0 + 5
            if h[i0] > h[i0 - 5:i0].max() and h[i0] >= h[i0 + 1:i0 + 6].max():
                if av >= t or self._untaken_hi(h[i0], av + 1, t):
                    his.append(h[i0])
            if l[i0] < l[i0 - 5:i0].min() and l[i0] <= l[i0 + 1:i0 + 6].min():
                if av >= t or self._untaken_lo(l[i0], av + 1, t):
                    los.append(l[i0])
        return his, los


def check_stretch(ds, nbars=300, H=20):
    d, meta, o, h, l, c, A = bars(ds)
    sym = meta["sym"]
    tick = TICK[sym]
    n = len(d)
    L = Levels(d, h, l, tick, sym)
    chg = np.r_[np.nan, np.diff(c)]
    stride = STRIDE.get(ds, 1)
    T0 = int(np.floor(0.75 * n))
    r15 = pickle.load(open(f"{OUT}/rows15_{ds}.pkl", "rb"))
    ra, rc = r15[f"a{H}"], r15["c12"]
    t_start = T0 + 400  # inside Test
    ts = np.arange(t_start, min(n - 80, t_start + nbars))
    # ---------------- (a)
    mine = {}
    for t in ts:
        if t % stride or not win_ok(d, t, H) or not np.isfinite(A[t]) or A[t] <= 0:
            continue
        s50 = np.std(chg[t - 49:t + 1])
        pdh, pdl = L.pd_levels(t)
        his, los = L.swings(t)
        cand = {0: pdh if (pdh is not None and pdh > c[t]) else None,
                1: pdl if (pdl is not None and pdl < c[t]) else None,
                2: min([x for x in his if x > c[t]], default=None),
                3: max([x for x in los if x < c[t]], default=None)}
        for q, lv in cand.items():
            if lv is None:
                continue
            above = q in (0, 2)
            dist = (lv - c[t]) if above else (c[t] - lv)
            if not (0.25 <= dist / A[t] <= 6.0):
                continue
            y = int(h[t + 1:t + H + 1].max() >= lv + tick - 1e-9) if above else \
                int(l[t + 1:t + H + 1].min() <= lv - tick + 1e-9)
            p0 = float(np.clip(2 * norm.sf(dist / (s50 * math.sqrt(H))), .005, .995))
            mine[(int(t), q)] = (y, p0, math.log(dist / A[t]))
    sub = ra[(ra.t >= ts[0]) & (ra.t <= ts[-1])]
    # kind is not stored in rows15; rebuild it from side and is_pd
    kinds = np.where(sub.is_pd.values == 1, np.where(sub.side.values > 0, 0, 1), np.where(sub.side.values > 0, 2, 3))
    stored = {(int(t), int(k)): (int(y), float(p), float(ld)) for t, k, y, p, ld in
              zip(sub.t.values, kinds, sub.y.values, sub.p_heur0.values, sub.log_d.values)}
    miss = sorted(set(mine) - set(stored))
    extra = sorted(set(stored) - set(mine))
    lab = sum(mine[k][0] != stored[k][0] for k in set(mine) & set(stored))
    p0d = max([abs(mine[k][1] - stored[k][1]) for k in set(mine) & set(stored)] or [0])
    ldd = max([abs(mine[k][2] - stored[k][2]) for k in set(mine) & set(stored)] or [0])
    print(f"{ds} (a) H{H} bars {ts[0]}..{ts[-1]}: brute-force rows {len(mine)}, stored {len(stored)}, missing "
          f"{len(miss)} {miss[:5]}, extra {len(extra)} {extra[:5]}, label mismatches {lab}, max|dHEUR0| {p0d:.2e}, "
          f"max|dlog_d| {ldd:.2e}", flush=True)
    # ---------------- (c)
    def dol_at(t):
        pdh, pdl = L.pd_levels(t)
        pwh, pwl = L.pw_levels(t)
        his, los = L.swings(t)
        ups = [x for x in his + [pdh, pwh] if x is not None and x > c[t]]
        dns = [x for x in los + [pdl, pwl] if x is not None and x < c[t]]
        du = min(10.0, (min(ups) - c[t]) / A[t]) if ups else 10.0
        dd = min(10.0, (c[t] - max(dns)) / A[t]) if dns else 10.0
        du, dd = max(du, 1e-3), max(dd, 1e-3)
        dol = (dd - du) / (dd + du)
        return 1 if dol >= 0.33 else (-1 if dol <= -0.33 else 0)
    r = {t: dol_at(t) for t in range(ts[0] - 1, ts[-1] + 1)}
    on = {}
    for t in ts:
        if r[t] != 0 and r[t] != r[t - 1] and win_ok(d, t, 13):
            on[int(t)] = r[t]
    subc = rc[(rc.t >= ts[0]) & (rc.t <= ts[-1])]
    # side of the stored trade: gross = side * (O[t+13]-O[t+1])/A  ->  side = sign(gross * move)
    mv = o[subc.t.values + 13] - o[subc.t.values + 1]
    side_st = np.sign(subc.gross.values * mv)
    st = {int(t): int(s) for t, s in zip(subc.t.values, side_st)}
    miss = sorted(set(on) - set(st))
    extra = sorted(set(st) - set(on))
    sdiff = sum(on[k] != st[k] for k in set(on) & set(st) if st[k] != 0)
    print(f"{ds} (c) onsets bars {ts[0]}..{ts[-1]}: brute-force {len(on)}, stored {len(st)}, missing {len(miss)} "
          f"{miss[:5]}, extra {len(extra)} {extra[:5]}, side mismatches {sdiff}", flush=True)


def check_costs():
    tot = 0
    worst = 0.0
    for ds in e15data.DATASETS:
        d, meta, o, h, l, c, A = bars(ds)
        sym = meta["sym"]
        rc = pickle.load(open(f"{OUT}/rows15_{ds}.pkl", "rb"))["c12"]
        t = rc.t.values
        assert (t + 13 < len(d)).all()
        entry, ex = o[t + 1], o[t + 13]
        move = (ex - entry) / A[t]
        cost = (2 * COST_A4[sym] * entry / A[t]) if sym == "BTC" else (2 * COST_A4[sym] / A[t])
        g_ok = np.isclose(np.abs(rc.gross.values), np.abs(move), atol=1e-9)
        c_ok = np.isclose(rc.gross.values - rc.net.values, cost, atol=1e-9)
        y_ok = rc.y.values == (rc.net.values > 0)
        tot += len(t)
        worst = max(worst, float(np.max(np.abs((rc.gross.values - rc.net.values) - cost))))
        print(f"{ds:8s} (c) rows {len(t):6d}: |gross| mismatches {int((~g_ok).sum())}, cost mismatches "
              f"{int((~c_ok).sum())}, y mismatches {int((~y_ok).sum())}, mean cost/trade {cost.mean():.4f} ATR", flush=True)
    print(f"all (c) rows {tot}: max |cost_stored - cost_A4| = {worst:.2e}")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("costs", "all"):
        check_costs()
    if what in ("stretch", "all"):
        for ds in (sys.argv[2:] or ["ES_1h", "RTY_5m", "NQL_1h", "BTC_1h"]):
            check_stretch(ds)
