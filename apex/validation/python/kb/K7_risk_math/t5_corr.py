"""K7 T5: correlated risk on real data (PREREG T5: 5a correlation and n_eff, 5b exceedance correlation,
5c joint stop-outs of same-direction NQ/ES brackets).

Run: nice -n 10 $SP/apexvenv/bin/python t5_corr.py -> out/t5_corr.txt
"""
import math
import os
import sys
import time

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import k7lib as K  # noqa: E402
ax = K.ax

out = []
def P(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    out.append(s)

t0 = time.time()


def closes(syms, tf, start=None, end=None):
    """Close prices on the timestamps common to every symbol (inner join)."""
    frames = []
    for s in syms:
        d = K.load(s, tf, start=start, end=end)
        frames.append(pd.Series(d.close.to_numpy(float), index=d.time.to_numpy(np.int64), name=s))
    return pd.concat(frames, axis=1, join="inner").sort_index()


def n_eff(C):
    n = C.shape[0]
    tot = C.values.sum()
    rbar = (tot - n) / (n * (n - 1))
    return n * n / tot, n / (1 + (n - 1) * rbar), rbar


# ------------------------------------------------------------------------------------------ 5a
P("== 5a correlation of 1h log returns and n_eff of equal-risk same-direction positions ==")
for syms, start in ((["NQ", "ES", "YM", "RTY", "CL", "GC"], None), (["NQ", "ES", "CL"], "2025-06-01")):
    px = closes(syms, "1h", start=start)
    r = np.log(px).diff().dropna()
    C = r.corr()
    t_ = pd.to_datetime(r.index.to_numpy(), unit="ms")
    P(f"\n{', '.join(syms)}: {len(r)} common hourly returns {t_[0]} .. {t_[-1]}")
    P(C.round(3).to_string())
    ne, ne2, rbar = n_eff(C)
    P(f"n = {len(syms)}: n_eff = n^2 / sum(rho_ij) = {ne:.2f}; n/(1+(n-1) rho_bar) = {ne2:.2f} (rho_bar {rbar:.3f})")
    eq = [s for s in syms if s in ("NQ", "ES", "YM", "RTY")]
    if len(eq) > 1:
        ne_e, _, rb_e = n_eff(C.loc[eq, eq])
        P(f"equity-index subset {eq}: n_eff {ne_e:.2f} (rho_bar {rb_e:.3f}); risking 1% on each of the {len(eq)} "
          f"same-direction positions has the 1-sd risk of {math.sqrt(C.loc[eq, eq].values.sum()):.2f}% on one position "
          f"(vs {math.sqrt(len(eq)):.2f}% if independent, {len(eq):.2f}% if perfectly correlated)")

# ------------------------------------------------------------------------------------------ 5b
P("\n== 5b exceedance correlation (both below -q sd / both above +q sd) vs bivariate normal with the same rho ==")
rng = np.random.default_rng(5)


def exc_corr(z1, z2, q, side):
    m = (z1 < -q) & (z2 < -q) if side == "down" else (z1 > q) & (z2 > q)
    if m.sum() < 10:
        return float("nan"), int(m.sum())
    return float(np.corrcoef(z1[m], z2[m])[0, 1]), int(m.sum())


pairs = []
px = closes(["NQ", "ES"], "1h")
r = np.log(px).diff().dropna()
pairs.append(("NQ/ES 1h", r.NQ.to_numpy(), r.ES.to_numpy()))
spx = K.load("SPX", "1D", start="2015-01-01")
btc = K.load("BTC", "1D", start="2015-01-01")
s1 = pd.Series(spx.close.to_numpy(float), index=pd.to_datetime(spx.time.to_numpy(), unit="ms").normalize())
s2 = pd.Series(btc.close.to_numpy(float), index=pd.to_datetime(btc.time.to_numpy(), unit="ms").normalize())
j = pd.concat([s1.rename("SPX"), s2.rename("BTC")], axis=1, join="inner").dropna()
rj = np.log(j).diff().dropna()
pairs.append(("SPX/BTC daily (BTC sampled on SPX dates)", rj.SPX.to_numpy(), rj.BTC.to_numpy()))
for lab, a, b in pairs:
    z1 = (a - a.mean()) / a.std(); z2 = (b - b.mean()) / b.std()
    rho = float(np.corrcoef(z1, z2)[0, 1])
    g = rng.multivariate_normal([0, 0], [[1, rho], [rho, 1]], size=200_000)
    P(f"\n{lab}: n {a.size}, rho {rho:+.3f}")
    for q in (0.5, 1.0):
        for side in ("down", "up"):
            ce, ne = exc_corr(z1, z2, q, side)
            cn, nn = exc_corr(g[:, 0], g[:, 1], q, side)
            bs = []
            m = (z1 < -q) & (z2 < -q) if side == "down" else (z1 > q) & (z2 > q)
            idx = np.flatnonzero(m)
            for _ in range(2000):
                ii = rng.choice(idx, idx.size)
                bs.append(np.corrcoef(z1[ii], z2[ii])[0, 1])
            lo, hi = np.nanquantile(bs, [0.025, 0.975])
            P(f"  q={q} {side:4s}: empirical {ce:+.3f} [{lo:+.3f},{hi:+.3f}] (n {ne}) vs normal {cn:+.3f}; "
              f"joint-exceedance frequency {ne/a.size:.4f} vs normal {nn/2e5:.4f}")

# ------------------------------------------------------------------------------------------ 5c
P("\n== 5c joint stop-outs: same-direction NQ and ES brackets (1 ATR stop, 1 ATR target, H 24, 1h, every 24 bars) ==")
frames = {}
for s in ("NQ", "ES"):
    d = K.load(s, "1h")
    frames[s] = d.set_index("time")
common = frames["NQ"].index.intersection(frames["ES"].index)
SIDES = np.random.default_rng(11).choice([-1, 1], size=100_000)
trades = {}
for s in ("NQ", "ES"):
    d = frames[s].loc[common]
    o, h, l, c = (d[x].to_numpy(float) for x in ("open", "high", "low", "close"))
    atr = K.wilder_atr(h, l, c, 14)
    tr = K.bracket_trades(o, h, l, c, atr, 1.0, 1.0, 24, lambda i: int(SIDES[i]), rule="stop_first", t_start=20,
                          step=24)
    trades[s] = K.add_costs(tr, ax.cost_scenario(ax.SPECS[s], "base")).set_index("t_dec")
m = trades["NQ"].join(trades["ES"], lsuffix="_nq", rsuffix="_es", how="inner")
assert (m.side_nq == m.side_es).all()
n = len(m)
sN = (m.reason_nq == "S").to_numpy(); sE = (m.reason_es == "S").to_numpy()
both = int((sN & sE).sum())
pE_N = both / sN.sum()
lo, hi = K.wilson(both, int(sN.sum()))
P(f"paired trades {n} ({pd.to_datetime(common[0], unit='ms').date()} .. {pd.to_datetime(common[-1], unit='ms').date()}); "
  f"P(NQ stopped) {sN.mean():.3f}, P(ES stopped) {sE.mean():.3f}, P(both stopped) {both/n:.3f} "
  f"(independence {sN.mean()*sE.mean():.3f}); P(ES stopped | NQ stopped) {pE_N:.3f} [{lo:.3f},{hi:.3f}] "
  f"-> expectation >= 0.80 {'MET' if pE_N >= 0.80 else 'NOT MET'}")
phi = np.corrcoef(sN.astype(float), sE.astype(float))[0, 1]
rc = np.corrcoef(m.net_R_nq, m.net_R_es)[0, 1]
P(f"phi(stop indicators) {phi:+.3f}; corr(net R NQ, net R ES) {rc:+.3f}")
tot = (m.net_R_nq + m.net_R_es).to_numpy()


def var_es(x, a=0.01):
    q = np.quantile(x, a)
    return -q, -x[x <= q].mean()


v, e = var_es(tot)
rngp = np.random.default_rng(12)
ind = np.concatenate([m.net_R_nq.to_numpy() + rngp.permutation(m.net_R_es.to_numpy()) for _ in range(1000)])
vi, ei = var_es(ind)
P(f"two-position net R sum: mean {tot.mean():+.3f}, sd {tot.std():.3f} (independent sd {ind.std():.3f}); "
  f"99% VaR {v:.2f}R ES {e:.2f}R vs independence (1000 permutations) VaR {vi:.2f}R ES {ei:.2f}R; "
  f"share of paired trades losing >= 2R {np.mean(tot <= -2):.3f} vs {np.mean(ind <= -2):.3f}")
P(f"\nrun time {time.time()-t0:.0f}s")
open(os.path.join(K.OUT, "t5_corr.txt"), "w").write("\n".join(out) + "\n")
