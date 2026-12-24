"""R10 red-team: independent spot check of the two BTC near-signals (R3c and R5 ER).
Re-written from the pre-registration text; reuses only the raw loader (E.datasets) and the independently written
helpers in r10_independent.py (Wilder ATR, percentile rank, Hys-A classifier), which reproduce R1/R2 exactly.
  R3c  OOS fail5 - ext5 per Hys-A ATR-pct state at t-1, first close beyond the 20-bar Donchian channel.
  R5   OOS TREND - RANGE of y = sign(C_t - C_{t-20}) (C_{t+h} - C_t)/ATR14_t, ER20 percentile classifier with the
       pre-registered STRICT entries (TREND enter > 70, exit < 60; RANGE enter < 30, exit > 40; dwell 5); the
       registered code uses >= 70 / <= 30.
CIs: calendar-day cluster bootstrap (block = ceil(h / 24) days), 2,000 replicates."""
import json, math
import numpy as np, pandas as pd
import e4lib as E
from r10_independent import wilder, tr_, prank


def hys_strict(p, lo_in, lo_out, hi_in, hi_out, dwell, strict):
    s = np.full(len(p), -1); cur = -1; since = 0
    up = (lambda v: v > hi_in) if strict else (lambda v: v >= hi_in)
    dn = (lambda v: v < lo_in) if strict else (lambda v: v <= lo_in)
    for t, v in enumerate(p):
        if np.isnan(v):
            s[t] = cur; continue
        if cur < 0:
            cur = 0 if dn(v) else 2 if up(v) else 1; since = 0
        else:
            since += 1
            if since > dwell:
                nxt = cur
                if cur == 0:
                    nxt = 2 if up(v) else (1 if v > lo_out else 0)
                elif cur == 2:
                    nxt = 0 if dn(v) else (1 if v < hi_out else 2)
                else:
                    nxt = 0 if dn(v) else (2 if up(v) else 1)
                if nxt != cur:
                    cur = nxt; since = 0
        s[t] = cur
    return s


def boot_diff(v, g, cl, g1, g0, reps=2000, seed=11):
    u, inv = np.unique(cl, return_inverse=True); k = len(u)
    s1 = np.bincount(inv, weights=v * (g == g1), minlength=k); c1 = np.bincount(inv, weights=1.0 * (g == g1), minlength=k)
    s0 = np.bincount(inv, weights=v * (g == g0), minlength=k); c0 = np.bincount(inv, weights=1.0 * (g == g0), minlength=k)
    rng = np.random.default_rng(seed); idx = rng.integers(0, k, size=(reps, k))
    bs = s1[idx].sum(1) / c1[idx].sum(1) - s0[idx].sum(1) / c0[idx].sum(1)
    return float(s1.sum() / c1.sum() - s0.sum() / c0.sum()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def boot_mean(v, cl, reps=2000, seed=13):
    u, inv = np.unique(cl, return_inverse=True); k = len(u)
    s = np.bincount(inv, weights=v); c = np.bincount(inv)
    rng = np.random.default_rng(seed); idx = rng.integers(0, k, size=(reps, k))
    bs = s[idx].sum(1) / c[idx].sum(1)
    return float(v.mean()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


name, a, mins = E.datasets("btc")[0]
h_, l_, c_ = a["H"], a["L"], a["C"]; n = len(c_)
A14 = wilder(tr_(h_, l_, c_), 14)
day = np.array([d.toordinal() for d in a["date"]])
out = {}

# ---- R3c
st = E.classify(prank(A14), **E.HYS["hysA"])  # same rule as R3; prank is the independent percentile rank
H, N, K = 20, 20, 5
hi = pd.Series(h_).shift(1).rolling(N).max().values; lo = pd.Series(l_).shift(1).rolling(N).min().values
up = np.r_[False, (c_[1:] > hi[1:]) & (c_[:-1] <= hi[:-1])]; dn = np.r_[False, (c_[1:] < lo[1:]) & (c_[:-1] >= lo[:-1])]
cut = 600 + int((n - 600) * 0.6)
ev = np.where((up | dn) & (np.arange(n) >= cut) & (np.arange(n) < n - H))[0]
ev = ev[st[ev - 1] >= 0]
r3 = {}
for k, kn in ((0, "C"), (1, "N"), (2, "E")):
    e = ev[st[ev - 1] == k]; f5 = []; x5 = []
    for t in e:
        d = 1.0 if up[t] else -1.0; lev = hi[t] if up[t] else lo[t]; dist = d * (c_[t] - lev)
        rel = d * (c_[t + 1:t + 1 + K] - c_[t])
        f5.append(float((rel < -dist).any())); x5.append(float((rel >= dist).any()))
    v = np.array(f5) - np.array(x5)
    r3[kn] = dict(n=int(len(e)), fail5=float(np.mean(f5)), ext5=float(np.mean(x5)), fail_minus_ext=boot_mean(v, day[e]))
    print(f"R3c BTC OOS state {kn}: n={len(e)} fail5 {np.mean(f5):.3f} ext5 {np.mean(x5):.3f} fail-ext {r3[kn]['fail_minus_ext'][0]:+.3f} "
          f"[{r3[kn]['fail_minus_ext'][1]:+.3f},{r3[kn]['fail_minus_ext'][2]:+.3f}]", flush=True)
out["R3c"] = r3

# ---- R5 ER
er = np.full(n, np.nan); ad = np.abs(np.diff(c_)); cs = np.r_[0, np.cumsum(ad)]
t = np.arange(20, n); den = cs[t] - cs[t - 20]; er[t] = np.where(den > 0, np.abs(c_[t] - c_[t - 20]) / den, 0.0)
per = prank(er)
r5 = {}
for strict in (True, False):
    s = hys_strict(per, 30, 40, 70, 60, 5, strict)
    for h in (20, 60):
        y = np.full(n, np.nan); y[20:n - h] = np.sign(c_[20:n - h] - c_[:n - h - 20]) * (c_[20 + h:] - c_[20:n - h]) / A14[20:n - h]
        cut_h = 600 + int((n - 600) * 0.6)
        for seg, idx in (("IS", np.arange(600, cut_h - h)), ("OOS", np.arange(cut_h, n - h))):
            ok = idx[np.isfinite(y[idx]) & (s[idx] >= 0)]
            cl = day[ok] // max(1, math.ceil(h / 24))
            r = boot_diff(y[ok], s[ok], cl, 2, 0)
            r5[f"{'strict' if strict else 'registered'}_h{h}_{seg}"] = r
            print(f"R5 BTC ER {'strict (>70/<30)' if strict else 'registered (>=70/<=30)'} h={h} {seg}: TREND-RANGE {r[0]:+.3f} [{r[1]:+.3f},{r[2]:+.3f}]", flush=True)
out["R5_er"] = r5
json.dump(out, open(E.OUT + "/r10_spot_btc.json", "w"), indent=1)
