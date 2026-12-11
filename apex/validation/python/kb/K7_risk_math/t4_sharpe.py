"""K7 T4: Sharpe / Sortino / Calmar pitfalls on real data (PREREG T4, descriptive).

Run: nice -n 10 $SP/apexvenv/bin/python t4_sharpe.py -> out/t4_sharpe.txt
"""
import math
import os
import sys
import time

import numpy as np
import pandas as pd
from scipy import stats as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import k7lib as K  # noqa: E402
ax = K.ax

out = []
def P(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    out.append(s)

t0 = time.time()
MS_MIN = 60_000
YEAR_D = 365.25


def years_of(tms):
    return (tms[-1] - tms[0]) / (MS_MIN * 60 * 24 * YEAR_D)


def session_day(tms):
    """CME session date: the UTC date of (time + 2 h), so a 22:00/23:00 UTC open belongs to the next date."""
    return pd.to_datetime(tms + 2 * 3600 * 1000, unit="ms").normalize()


# --------------------------------------------------------------------------------------- 4a overlapping trades
P("== 4a overlapping trades: NQL 1m, long entries every 5th bar, 60-bar hold ==")
d1 = K.load("NQL", "1m")
tm = d1.time.to_numpy(np.int64)
c = d1.close.to_numpy(float)
lc = np.log(c)
n = c.size
HOLD, EVERY = 60, 5
gap = np.diff(tm) > 5 * MS_MIN                      # gap between bar j and j+1
cg = np.concatenate([[0], np.cumsum(gap)])          # cg[j] = number of gaps before bar j
starts = np.arange(0, n - HOLD, EVERY)
ok = (cg[starts + HOLD] - cg[starts]) == 0          # no gap > 5 min inside [start, start+HOLD]
starts = starts[ok]
R = lc[starts + HOLD] - lc[starts]                  # per-trade log return (entry close t, exit close t+60)
yrs = years_of(tm)
tpy = starts.size / yrs
sr_naive = R.mean() / R.std(ddof=1) * math.sqrt(tpy)
t_naive = R.mean() / (R.std(ddof=1) / math.sqrt(R.size))
h = ax.hac_mean_test(R)
# book: every open trade with equal notional -> minute P&L = r_j * (open trades covering minute j)
r1 = np.diff(lc)                                    # r1[j-1] = lc[j] - lc[j-1], minute j
cover = np.zeros(n + 1)
np.add.at(cover, starts + 1, 1.0)
np.add.at(cover, starts + HOLD + 1, -1.0)
cover = np.cumsum(cover)[:n]                        # cover[j] = trades holding through minute j (j = 1..n-1)
book_min = r1 * cover[1:]
days = session_day(tm[1:])
daily = pd.Series(book_min).groupby(days.values).sum()
daily = daily[daily.index.dayofweek < 5]
daily = daily[np.abs(daily.values) > 0]
dpy = daily.size / yrs
sr_book = daily.mean() / daily.std(ddof=1) * math.sqrt(252)
sr_book_obs = daily.mean() / daily.std(ddof=1) * math.sqrt(dpy)
t_book = daily.mean() / (daily.std(ddof=1) / math.sqrt(daily.size))
P(f"bars {n}, span {yrs:.2f} y; valid trades {starts.size} ({tpy:,.0f}/y); mean R {R.mean()*1e4:+.3f} bp sd {R.std()*1e4:.2f} bp")
P(f"naive per-trade SR x sqrt(trades/y) = {sr_naive:+.3f}; naive t = {t_naive:+.2f}; HAC t = {h['t']:+.2f}")
P(f"book daily P&L: {daily.size} days ({dpy:.0f}/y); SR x sqrt(252) = {sr_book:+.3f} (x sqrt(obs days/y) {sr_book_obs:+.3f}); "
  f"t = {t_book:+.2f}")
P(f"ratio naive / book SR = {sr_naive/sr_book:.3f} (expectation sqrt(12) = {math.sqrt(12):.3f}); "
  f"naive t / HAC t = {t_naive/h['t']:.3f}")
# same book, non-overlapping (one trade per 60 bars)
sel = starts[starts % HOLD == 0]
Rn = lc[sel + HOLD] - lc[sel]
P(f"non-overlapping subset (one per {HOLD} bars): n {sel.size}, SR x sqrt(trades/y) {Rn.mean()/Rn.std(ddof=1)*math.sqrt(sel.size/yrs):+.3f}")

# --------------------------------------------------------------------------------------- 4b bar frequency
P("\n== 4b bar-frequency annualisation: NQL buy-and-hold ==")
res = {}
for tf in ("1m", "1h", "1D"):
    d = K.load("NQL", tf)
    tt = d.time.to_numpy(np.int64)
    r = np.diff(np.log(d.close.to_numpy(float)))
    y = years_of(tt)
    bpy = r.size / y
    sr_bar = r.mean() / r.std(ddof=1)
    res[tf] = (r, bpy, sr_bar)
    P(f"{tf}: n {r.size} over {y:.2f} y -> {bpy:,.0f} bars/y; per-bar SR {sr_bar:+.5f}; x sqrt(bars/y) = "
      f"{sr_bar*math.sqrt(bpy):+.3f}; lag-1 autocorr {np.corrcoef(r[:-1], r[1:])[0,1]:+.4f}")


def lo_factor(r, q):
    """Lo (2002): eta(q) = q / sqrt(q + 2 sum_{k=1}^{q-1} (q-k) rho_k), from the sample autocorrelations."""
    x = r - r.mean()
    nfft = 1 << int(math.ceil(math.log2(2 * x.size)))
    f = np.fft.rfft(x, nfft)
    ac = np.fft.irfft(f * np.conj(f), nfft)[:q] / (x @ x)
    k = np.arange(1, q)
    s = np.sum((q - k) * ac[1:q])
    return q / math.sqrt(q + 2 * s), ac


for tf, q in (("1m", None), ("1h", None)):
    r, bpy, srb = res[tf]
    q = int(round(bpy / (res["1D"][1])))
    eta, ac = lo_factor(r, q)
    sr_day_lo = srb * eta
    sr_day_iid = srb * math.sqrt(q)
    P(f"{tf}: q = bars per day = {q}; Lo eta(q) = {eta:.3f} vs iid sqrt(q) = {math.sqrt(q):.3f} "
      f"(ratio {eta/math.sqrt(q):.3f}); implied daily SR Lo {sr_day_lo:+.4f} iid {sr_day_iid:+.4f}; "
      f"annualised x sqrt(days/y) Lo {sr_day_lo*math.sqrt(res['1D'][1]):+.3f} iid {sr_day_iid*math.sqrt(res['1D'][1]):+.3f}")
rD, dpyD, srD = res["1D"]
P(f"1D direct: per-day SR {srD:+.4f}; x sqrt(obs days/y {dpyD:.0f}) = {srD*math.sqrt(dpyD):+.3f}; x sqrt(252) = {srD*math.sqrt(252):+.3f}")
se = ax.sharpe_se(srD, rD.size, float(st.skew(rD)), float(st.kurtosis(rD, fisher=False)))
P(f"  SE of the per-day SR (apexstats.sharpe_se, Mertens non-normal iid): {se:.4f} -> annualised 95% CI "
  f"[{(srD-1.96*se)*math.sqrt(252):+.2f}, {(srD+1.96*se)*math.sqrt(252):+.2f}] over {rD.size} days")
r1m, bpy1m, sr1m = res["1m"]
P(f"factor error, 1m bars counted as RTH (390 x 252 = {390*252}) on a ~23 h series ({bpy1m:,.0f}/y): "
  f"sqrt ratio {math.sqrt(390*252/bpy1m):.3f}; SR shown {sr1m*math.sqrt(390*252):+.3f} vs {sr1m*math.sqrt(bpy1m):+.3f}")
db = K.load("BTC", "1D", start="2015-01-01")
rb = np.diff(np.log(db.close.to_numpy(float)))
srb = rb.mean() / rb.std(ddof=1)
P(f"BTC daily 2015+: per-day SR {srb:+.4f}; x sqrt(365) {srb*math.sqrt(365):+.3f} vs x sqrt(252) {srb*math.sqrt(252):+.3f} "
  f"(factor {math.sqrt(365/252):.4f})")

# --------------------------------------------------------------------------------------- 4c Sortino
P("\n== 4c Sortino variants (target 0, daily, annualised with sqrt(A)) ==")
for lab, sid, start, A in (("SPX", "SPX", None, 252), ("BTC", "BTC", "2015-01-01", 365)):
    d = K.load(sid, "1D", start=start)
    r = np.diff(np.log(d.close.to_numpy(float)))
    mu = r.mean()
    dd_all = K.downside_dev(r, 0.0)
    sd_neg = r[r < 0].std(ddof=1)
    semi = math.sqrt(np.mean(np.minimum(r - mu, 0.0) ** 2))
    sr = mu / r.std(ddof=1) * math.sqrt(A)
    so = lambda den: mu / den * math.sqrt(A)
    P(f"{lab}: n {r.size} mean {mu*1e4:+.2f} bp sd {r.std()*1e4:.1f} bp; Sharpe {sr:+.3f}; Sortino proper "
      f"(all-N downside dev {dd_all*1e4:.1f} bp) {so(dd_all):+.3f}; sd-of-negatives ({sd_neg*1e4:.1f} bp) {so(sd_neg):+.3f}; "
      f"semidev-below-mean ({semi*1e4:.1f} bp) {so(semi):+.3f}; share of negative days {np.mean(r<0):.3f}")

# --------------------------------------------------------------------------------------- 4d Calmar
P("\n== 4d Calmar: SPX buy-and-hold, rolling 36-month windows vs full sample ==")
d = K.load("SPX", "1D")
px = pd.Series(d.close.to_numpy(float), index=pd.to_datetime(d.time.to_numpy(), unit="ms").normalize())


def calmar(s):
    yrs_ = (s.index[-1] - s.index[0]).days / YEAR_D
    cagr = (s.iloc[-1] / s.iloc[0]) ** (1 / yrs_) - 1
    mdd = float(np.max(1 - s.values / np.maximum.accumulate(s.values)))
    return cagr, mdd, (cagr / mdd if mdd > 0 else float("nan"))


cg_, md_, ca_ = calmar(px)
P(f"full sample {px.index[0].date()} .. {px.index[-1].date()}: CAGR {cg_:.2%} MDD {md_:.1%} Calmar {ca_:.3f}")
ends = pd.date_range(px.index[0] + pd.DateOffset(months=36), px.index[-1], freq="MS")
vals = []
for e in ends:
    s = px[(px.index >= e - pd.DateOffset(months=36)) & (px.index < e)]
    if len(s) > 500:
        vals.append((e,) + calmar(s))
cv = pd.DataFrame(vals, columns=["end", "cagr", "mdd", "calmar"])
q = cv.calmar.quantile([0.1, 0.5, 0.9])
P(f"rolling 36-month windows (monthly step, overlapping, {len(cv)} windows): Calmar p10 {q[0.1]:+.2f} p50 {q[0.5]:+.2f} "
  f"p90 {q[0.9]:+.2f} min {cv.calmar.min():+.2f} max {cv.calmar.max():+.2f}; MDD p10/p50/p90 "
  f"{cv.mdd.quantile(.1):.1%}/{cv.mdd.quantile(.5):.1%}/{cv.mdd.quantile(.9):.1%}; share of windows with Calmar > full-sample "
  f"{np.mean(cv.calmar > ca_):.2f}")
for yrs_w in (1, 3, 5, 10):
    m = []
    for e in pd.date_range(px.index[0] + pd.DateOffset(years=yrs_w), px.index[-1], freq="QS"):
        s = px[(px.index >= e - pd.DateOffset(years=yrs_w)) & (px.index < e)]
        if len(s) > 150 * yrs_w:
            m.append(calmar(s)[1])
    P(f"  window {yrs_w:2d} y: median MDD {np.median(m):.1%} (p90 {np.quantile(m,.9):.1%}, {len(m)} quarterly windows)")
P(f"\nrun time {time.time()-t0:.0f}s")
open(os.path.join(K.OUT, "t4_sharpe.txt"), "w").write("\n".join(out) + "\n")
