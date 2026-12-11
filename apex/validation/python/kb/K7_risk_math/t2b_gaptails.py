"""K7 T2b (POST-HOC, decides nothing): where the extreme net-R values of the NQL 1m S5 sequence come from, and
what they do to the risk-of-ruin Monte Carlo.

T2 found min -46.3R / max +56.1R in the NQL-1m C4 coin-flip BASE sequence (n = 332,104), against min -4.6R on
BTC 1h. NQL is documented as back-adjusted with no roll jumps (apexdata.meta('NQL')['adjustment']). Hypothesis:
the extremes are trades whose bar window [t_dec + 1, t_exit] spans a session break (daily halt or weekend), so a
stop sized to a 1-minute ATR is gapped through at the reopen. The bracket rules are exactly T1's (same seed);
equality with the saved sequence is asserted.

Run: nice -n 10 $SP/apexvenv/bin/python -I t2b_gaptails.py -> out/t2b_gaptails.txt
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import k7lib as K  # noqa: E402
ax = K.ax

out = []
def P(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    out.append(s)

SIDES = np.random.default_rng(7).choice([-1, 1], size=3_000_000)      # identical to t1_hwr.py
df = K.load("NQL", "1m")
tm = df.time.to_numpy(np.int64)
o, h, l, c = (df[x].to_numpy(float) for x in ("open", "high", "low", "close"))
atr = K.wilder_atr(h, l, c, 14)
tr = K.bracket_trades(o, h, l, c, atr, 1.0, 1.0, 60, lambda i: int(SIDES[i]), rule="stop_first")
tr = K.add_costs(tr, ax.cost_scenario(ax.SPECS["NQ"], "base"))
saved = np.load(os.path.join(K.OUT, "t1_s5_NQL-1m.npy"))
same = saved.size == len(tr) and np.allclose(saved, tr.net_R.to_numpy())
P(f"re-run matches the saved T1 sequence: {same} (n {len(tr)})")

gap = np.diff(tm) > 5 * 60_000                       # gap between bar j and j+1
cg = np.concatenate([[0], np.cumsum(gap)])
a = tr.t_dec.to_numpy() + 1; b = tr.t_exit.to_numpy()
spans = (cg[b] - cg[a]) > 0                          # a break between the entry bar and the exit bar
# the largest gap (minutes) inside each spanning window
gmin = np.zeros(len(tr))
gsz = np.diff(tm) / 60_000.0
for i in np.flatnonzero(spans):
    gmin[i] = gsz[a[i]:b[i]].max()
x = tr.net_R.to_numpy()
P(f"trades spanning a break: {spans.sum()} ({spans.mean():.2%}); mean net R spanning {x[spans].mean():+.4f} "
  f"(sd {x[spans].std():.3f}) vs not spanning {x[~spans].mean():+.4f} (sd {x[~spans].std():.3f})")
for th in (3, 5, 10, 20):
    big = np.abs(x) > th
    P(f"|net R| > {th}: {big.sum()} trades, of which spanning a break {int((big & spans).sum())}; "
      f"largest gap inside those windows (min): {np.unique(np.round(gmin[big & spans])).astype(int).tolist()[:12]}")
P(f"1st / 0.1th / 0.01th percentile of net R: all {np.quantile(x,.01):+.2f} / {np.quantile(x,.001):+.2f} / "
  f"{np.quantile(x,.0001):+.2f}; not spanning {np.quantile(x[~spans],.01):+.2f} / {np.quantile(x[~spans],.001):+.2f} / "
  f"{np.quantile(x[~spans],.0001):+.2f}; spanning {np.quantile(x[spans],.01):+.2f} / {np.quantile(x[spans],.001):+.2f}")
weekend = gmin > 24 * 60
P(f"spanning a gap > 24 h (weekend/holiday): {weekend.sum()} trades, mean {x[weekend].mean():+.3f}R, min {x[weekend].min():+.2f}R, "
  f"P(net R < -2) {np.mean(x[weekend] < -2):.3f}; daily-halt-type gaps (5 min-24 h): {(spans & ~weekend).sum()} trades, "
  f"min {x[spans & ~weekend].min():+.2f}R, P(net R < -2) {np.mean(x[spans & ~weekend] < -2):.3f}")

# risk of ruin: the same stationary bootstrap as T2, with and without break-spanning trades
NP, NMAX = 20000, 1000
def boot(xs, rng, block=10.0):
    n = xs.size; p = 1.0 / block
    R = np.empty((NP, NMAX))
    for i in range(NP):
        idx = np.empty(NMAX, dtype=np.int64); j = 0
        while j < NMAX:
            s0 = rng.integers(0, n); L = min(rng.geometric(p), NMAX - j)
            idx[j:j + L] = (s0 + np.arange(L)) % n; j += L
        R[i] = xs[idx]
    return R
for lab, xs in (("all trades", x), ("break-spanning trades removed (flat before the break)", x[~spans])):
    R = boot(xs, np.random.default_rng(20261205))
    P(f"\nS5 NQL-1m C4 [{lab}]: n {xs.size}, mean {xs.mean():+.4f}, min {xs.min():+.2f}")
    for f in (0.005, 0.01, 0.02, 0.05):
        E = np.ones(NP); M = np.ones(NP); mn = np.ones(NP); mdd = np.zeros(NP); one_trade_wipe = np.zeros(NP, bool)
        res = {}
        for t in range(NMAX):
            step = f * E * R[:, t]
            one_trade_wipe |= (E > 0) & (E + step <= 0)
            E = np.maximum(E + step, 0.0); M = np.maximum(M, E); mn = np.minimum(mn, E)
            mdd = np.maximum(mdd, 1 - E / M)
            if t + 1 in (100, 250, 1000):
                res[t + 1] = (np.mean(mn <= 0.5), np.median(mdd), np.mean(one_trade_wipe))
        P(f"  FF f={f:.3f}: " + " | ".join(f"N={k}: P(R1) {v[0]:.3f} MDD p50 {v[1]:.1%} P(one trade >= 100% of equity) {v[2]:.4f}"
                                          for k, v in res.items()))
open(os.path.join(K.OUT, "t2b_gaptails.txt"), "w").write("\n".join(out) + "\n")
