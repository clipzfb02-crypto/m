"""R10 INDEPENDENT RED-TEAM CHECKS for K5 (written 2026-12-10 by R10; POST HOC, descriptive, NOT pre-registered).

The author's scripts are unchanged; this file only adds checks. Run from this folder:
    python r10_checks.py > out/r10_checks.txt      (not with -I: -I drops this folder from sys.path)
Sections:
  1. Absolute minute volatility (mean and median 1m range) on S1 NQ. T1's J is a ratio to the previous 10 minutes,
     not an absolute ranking.
  2. Independent parse of the verbatim Fed calendar (events/raw_fed_fomc_calendar_2026-12-03.md) vs k5_events.py.
  3. A: out-of-sample look at the S1 window multipliers (P4) on S2 2026 ES and NQ (CPI+NFP n = 6; FOMC n = 2).
     B: leave-one-out and bootstrap stability of the pre-registered post-window design rule on S1.
     C: touch probability when the release-minute variance arrives as one jump (the reflection formula assumes a
        continuous path).
     D: H4c for the oil pairs with a moving-block bootstrap (blocks of 3 and 5 forecast errors) instead of iid.
  4. Forbes-Rigobon: exact recomputation from out/t4_corr.csv and the over-correction mechanism.
"""
import collections
import datetime as dt
import os
import re
import sys

import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import k5_events as k  # noqa: E402
from k5lib import S1, S2_RANGE, load_1m, mod_of  # noqa: E402
from t2_events import day_sets, mats, ratio_boot, win_sum  # noqa: E402

t830, t1400 = mod_of("08:30"), mod_of("14:00")

# ---------------------------------------------------------------- 1
print("=== 1. Absolute minute volatility, S1 NQ weekdays (mean and median of g = ln(H/L))")
d = load_1m(S1[0], S1[1], S1[2])
dw = d[d.wd < 5]
Gabs = dw.pivot_table(index="date", columns="mod", values="g", aggfunc="first").reindex(columns=np.arange(1440)).to_numpy(float)
A = np.nanmean(Gabs, axis=0)
Am = np.nanmedian(Gabs, axis=0)
order = np.argsort(-np.nan_to_num(A[:1020], nan=-1))
order_m = np.argsort(-np.nan_to_num(Am[:1020], nan=-1))
for hm in ["08:30", "09:30", "09:31", "10:00", "14:00", "15:50"]:
    i = mod_of(hm)
    print(f"  {hm}: mean {A[i]*1e4:.2f} bp (rank {int(np.where(order == i)[0][0]) + 1}/1020), "
          f"median {Am[i]*1e4:.2f} bp (rank {int(np.where(order_m == i)[0][0]) + 1}/1020)")
print("  top-10 by mean range: " + ", ".join(f"{m//60:02d}:{m%60:02d} {A[m]*1e4:.1f}" for m in order[:10]))

# ---------------------------------------------------------------- 2
print("\n=== 2. Independent parse of the verbatim Fed calendar")
txt = open(os.path.join(HERE, "events", "raw_fed_fomc_calendar_2026-12-03.md"), encoding="utf-8").read()
f8 = lambda s: f"{s[:4]}-{s[4:6]}-{s[6:]}"  # noqa: E731
dec = sorted({f8(x) for x in re.findall(r"pressreleases/monetary(20\d{6})a\.htm", txt) if "2021" <= x[:4] <= "2026"})
sep = sorted({f8(x) for x in re.findall(r"fomcprojtable?(20\d{6})\.(?:htm|pdf)", txt) if "2021" <= x[:4] <= "2026"})
rel = sorted({dt.datetime.strptime(m, "%B %d, %Y").strftime("%Y-%m-%d")
              for m in re.findall(r"\(Released ([A-Z][a-z]+ \d{1,2}, \d{4})\)", txt)})
rel = [x for x in rel if "2022" <= x[:4] <= "2026"]
print(f"  statement-link dates 2021-2026: {len(dec)}; page-only {sorted(set(dec) - set(k.FOMC_DECISION))};"
      f" code-only {sorted(set(k.FOMC_DECISION) - set(dec))}")
print("  (expected: 2025-08-22 is the notation vote; 2026-12-09 has no statement link yet on a page updated 2026-11-18)")
print("  December 2026 entry on the page: " + ("8-9* present" if re.search(r"\*\*December\*\*\s+8-9\\\*", txt) else "NOT FOUND"))
print(f"  SEP (projection-material links): {len(sep)}; symmetric difference vs code {sorted(set(sep) ^ k.FOMC_SEP)}")
print(f"  minutes release dates 2022-2026: {len(rel)}; equal to code: {rel == sorted(k.FOMC_MINUTES)}")
dd_ = sorted(dt.date.fromisoformat(x) for x in k.FOMC_DECISION)
gaps = collections.Counter((m - max(x for x in dd_ if x < m)).days for m in (dt.date.fromisoformat(y) for y in k.FOMC_MINUTES))
print(f"  minutes minus previous decision (days): {dict(gaps)}")

# ---------------------------------------------------------------- 3A
print("\n=== 3A. S2 2026 window multipliers (event/control mean ratio of summed r^2; B = 2000) vs S1 P4")
p4 = {(0, 1): 26.7, (0, 5): 19.2, (5, 10): 5.1, (15, 15): 4.1, (0, 30): 10.5, (30, 30): 2.2, (60, 60): 1.3}
p4f = {(0, 1): 39.8, (0, 5): 16.0, (0, 30): 6.1, (30, 30): 8.0, (60, 60): 4.1}
for s in ["ES", "NQ"]:
    x = load_1m(s, S2_RANGE[0], S2_RANGE[1])
    G, R = mats(x)
    R2 = R.to_numpy(float) ** 2
    ds = list(G.index)
    for kinds, t0, excl, ref in [(["CPI", "NFP"], t830, ["CPI", "NFP", "FOMC"], p4), (["FOMC"], t1400, ["FOMC", "FOMC_MINUTES"], p4f)]:
        evd, ctl = day_sets(ds, kinds, excl, *S2_RANGE)
        ie = [G.index.get_loc(v) for v in evd]
        ic = [G.index.get_loc(v) for v in ctl]
        out = []
        for (k0, kk), r1 in ref.items():
            o = ratio_boot(win_sum(R2[ie], t0 + k0, kk), win_sum(R2[ic], t0 + k0, kk), seed=k0 + kk)
            out.append(f"[t0+{k0}, t0+{k0+kk}) x{o[0]:.1f} [{o[1]:.1f}, {o[2]:.1f}] (S1 x{r1})")
        print(f"  {s} {'+'.join(kinds)} n={len(ie)} ctl={len(ic)}: " + "; ".join(out))

# ---------------------------------------------------------------- 3B
print("\n=== 3B. Post-window design rule on S1: full sample, leave-one-out, bootstrap (500 resamples)")
G, R = mats(d)
R2 = R.to_numpy(float) ** 2
ds = list(G.index)


def rule(ie, ic, t0):
    e = np.nanmean(R2[ie, t0:t0 + 180], axis=0) - np.nanmean(R2[ic, t0:t0 + 180], axis=0)
    C = np.nancumsum(e) / np.nansum(e)
    return next((kk for kk in [5, 15, 30, 60, 90, 120] if C[kk - 1] >= 0.8), ">120")


for kind, t0, excl in [("CPI", t830, ["CPI", "NFP", "FOMC"]), ("NFP", t830, ["CPI", "NFP", "FOMC"]),
                       ("FOMC", t1400, ["FOMC", "FOMC_MINUTES"])]:
    evd, ctl = day_sets(ds, [kind], excl, S1[1], S1[2])
    ie = [G.index.get_loc(v) for v in evd]
    ic = [G.index.get_loc(v) for v in ctl]
    full = rule(ie, ic, t0)
    loo = pd.Series([str(rule([j for j in ie if j != drop], ic, t0)) for drop in ie]).value_counts().to_dict()
    rng = np.random.default_rng(3)
    bt = pd.Series([str(rule(list(rng.choice(ie, len(ie))), list(rng.choice(ic, len(ic))), t0)) for _ in range(500)])
    print(f"  {kind}: full-sample post = {full}; leave-one-out answers {loo}; bootstrap answers {bt.value_counts().to_dict()}")

# ---------------------------------------------------------------- 3C
print("\n=== 3C. Touch probability: target d = 1.5 sigma_H(no event), H = 60 one-minute steps, base variance 1/60 per step")
rng = np.random.default_rng(1)
n, m, sub = 40000, 60, 20
mult = np.ones(m)
mult[0], mult[1:5], mult[5:15], mult[15:30], mult[30:60] = 26.7, (19.2 * 5 - 26.7) / 4, 5.1, 4.1, 2.2
v = mult / 60.0
tot = v.sum()
inc = rng.normal(size=(n, m, sub)) * np.sqrt(v[None, :, None] / sub)
p_cont = np.mean(np.cumsum(inc.reshape(n, m * sub), axis=1).max(axis=1) >= 1.5)
inc[:, 0, :] = 0
inc[:, 0, 0] = rng.normal(size=n) * np.sqrt(v[0])
p_jump = np.mean(np.cumsum(inc.reshape(n, m * sub), axis=1).max(axis=1) >= 1.5)
print(f"  P4 CPI+NFP profile on a flat base clock: total variance multiplier {tot:.2f}; reflection 2*Phi(-1.5/sqrt) {2*stats.norm.sf(1.5/np.sqrt(tot)):.3f};"
      f" MC continuous {p_cont:.3f}; MC with the release minute as one jump {p_jump:.3f}; no event {2*stats.norm.sf(1.5):.3f}")

# ---------------------------------------------------------------- 3D
print("\n=== 3D. H4c oil pairs: moving-block bootstrap of (persistence - expanding-mean) squared-error differences")
import t4_corr as t4  # noqa: E402

Rr = {s: t4.returns(s) for s in ["ES", "SI", "CL", "BTC"]}
for a, b in [("ES", "CL"), ("SI", "CL"), ("CL", "BTC")]:
    j = pd.concat([Rr[a], Rr[b]], axis=1, join="inner").dropna()
    xa, xb = j[a].to_numpy(), j[b].to_numpy()
    W = 120
    nb = len(xa) // W
    z = np.array([np.arctanh(np.clip(np.corrcoef(xa[i*W:(i+1)*W], xb[i*W:(i+1)*W])[0, 1], -.9999, .9999)) for i in range(nb)])
    dl = np.array([(z[i] - z[i-1]) ** 2 - (z[i] - z[:i].mean()) ** 2 for i in range(10, nb)])
    res = [f"mean {dl.mean():+.4f} (n = {len(dl)})"]
    for L in (3, 5):
        rng = np.random.default_rng(7)
        bm = []
        for _ in range(4000):
            st_ = rng.integers(0, len(dl) - L + 1, int(np.ceil(len(dl) / L)))
            bm.append(np.concatenate([dl[s_:s_+L] for s_ in st_])[:len(dl)].mean())
        bm = np.array(bm)
        lo, hi = np.percentile(bm, [2.5, 97.5])
        res.append(f"block {L}: [{lo:+.4f}, {hi:+.4f}], one-sided p {(np.sum(bm >= 0) + 1) / 4001:.3f}")
    res.append(f"share of the summed loss gap in the last 8 blocks {dl[-8:].sum() / dl.sum():.2f}")
    print(f"  {a}-{b}: " + "; ".join(res))

# ---------------------------------------------------------------- 4
print("\n=== 4. Forbes-Rigobon recomputation (equity block, from out/t4_corr.csv)")
t = pd.read_csv(os.path.join(HERE, "out", "t4_corr.csv"))
for _, r in t[t.family == "EQ"].iterrows():
    rl, rh, dl_ = r.rho_LOW, r.rho_HIGH, r.delta
    pred = rl * np.sqrt((1 + dl_) / (1 + dl_ * rl * rl))
    adj = rh / np.sqrt(1 + dl_ * (1 - rh * rh))
    print(f"  {r.pair}: rho_LOW {rl:.4f}, rho_HIGH {rh:.4f}, delta {dl_:.2f}; FR-predicted rho_HIGH {pred:.4f};"
          f" FR-adjusted HIGH {adj:.4f}; adjusted minus LOW {adj - rl:+.4f} (t4 {r.d_fr:+.4f})")
bb, se = 0.9, 0.5
dd2 = 13.7
for c in [0, 0.5, 1.0]:
    vx, ve = 1 + dd2, se * se * (1 + c * dd2)
    rl = bb / np.sqrt(bb * bb + se * se)
    rh = bb * np.sqrt(vx) / np.sqrt(bb * bb * vx + ve)
    print(f"  model y = 0.9x + e, delta 13.7, idiosyncratic variance scaled by (1 + {c}*delta): rho_low {rl:.3f},"
          f" rho_high {rh:.3f}, FR-adjusted {rh / np.sqrt(1 + dd2 * (1 - rh * rh)):.3f}")
