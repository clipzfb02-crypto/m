"""K7 T0: closed forms of risk mathematics vs exact numerics / Monte Carlo (PREREG T0, 0a-0m).

Run: nice -n 10 $SP/apexvenv/bin/python -I t0_math.py  -> out/t0_math.txt
"""
import math
import os
import sys

import numpy as np
from scipy import optimize, stats as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import k7lib as K  # noqa: E402

out = []
def P(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    out.append(s)

rng = np.random.default_rng(20261204)

# ---------------------------------------------------------------------------------------------- 0a, 0b
P("== 0a binary Kelly f* = p - q/b vs numeric argmax of g(f) ==")
def g(f, p, b):
    return p * np.log1p(f * b) + (1 - p) * np.log1p(-f)
for p, b in [(0.55, 1), (0.6, 1), (0.4, 2), (0.45, 1.5), (2 / 3, 0.5), (0.7, 0.5), (1 / 3, 2)]:
    fs = p - (1 - p) / b
    res = optimize.minimize_scalar(lambda f: -g(f, p, b), bounds=(0, 0.999), method="bounded",
                                   options={"xatol": 1e-10})
    P(f"p={p:.4f} b={b}: f*={fs:+.6f} numeric={res.x:.6f} g*={g(max(fs,0),p,b):.6f} "
      f"diff={abs(max(fs,0)-res.x):.1e}")

P("\n== 0b fractional Kelly: exact g(c f*)/g* vs (2c - c^2) ==")
for p, b in [(0.55, 1), (0.6, 1), (0.45, 1.5), (0.7, 0.5)]:
    fs = p - (1 - p) / b
    gs = g(fs, p, b)
    row = []
    for c in [0.25, 0.5, 0.75, 1.5, 2.0, 2.5]:
        ex = g(c * fs, p, b) / gs
        row.append(f"c={c}: {ex:+.3f} (approx {2*c-c*c:+.3f})")
    P(f"p={p} b={b} f*={fs:.4f}:", "; ".join(row))

# ---------------------------------------------------------------------------------------------- 0c
P("\n== 0c P(wealth ever <= x W0) = x^(2/c-1), continuous GBM, fraction c of Kelly ==")
# unit Sharpe^2 per time: mu^2/sigma^2 = 1. log-wealth drift m = c - c^2/2, vol s = c.
def ever_below(c, x, T=60.0, dt=0.02, n_paths=20000, seed=1):
    r = np.random.default_rng(seed)
    m, s = c - c * c / 2, c
    a = math.log(x)
    nst = int(T / dt)
    hit = np.zeros(n_paths, bool)
    y = np.zeros(n_paths)
    for _ in range(nst):
        y1 = y + m * dt + s * math.sqrt(dt) * r.standard_normal(n_paths)
        # Brownian-bridge crossing probability between grid points (both above the barrier)
        both = (y > a) & (y1 > a)
        pc = np.exp(-2 * (y - a) * (y1 - a) / (s * s * dt))
        hit |= (y1 <= a) | (both & (r.random(n_paths) < pc))
        y = y1
    return hit.mean()
for c in [1.0, 0.5, 2.0 / 3.0]:
    for x in [0.5, 0.7, 0.9]:
        th = x ** (2 / c - 1)
        mc = ever_below(c, x)
        se = math.sqrt(mc * (1 - mc) / 20000)
        P(f"c={c:.3f} x={x}: theory {th:.4f} MC {mc:.4f} (se {se:.4f}) diff {mc-th:+.4f}")
P("discrete binary bets p=0.55 b=1 (f*=0.10), 3000 bets, 20000 paths:")
for c in [1.0, 0.5]:
    f = 0.10 * c
    r = np.random.default_rng(3)
    lw = np.zeros(20000); mn = np.zeros(20000)
    for _ in range(3000):
        w = r.random(20000) < 0.55
        lw += np.where(w, math.log1p(f), math.log1p(-f))
        mn = np.minimum(mn, lw)
    for x in [0.5, 0.7]:
        P(f"  c={c} x={x}: theory {x**(2/c-1):.4f} MC {np.mean(mn <= math.log(x)):.4f}")

# ---------------------------------------------------------------------------------------------- 0d
P("\n== 0d E[MDD] of BM: zero drift sqrt(pi/2) sigma sqrt(T); drifts via Magdon-Ismail et al. asymptotics ==")
def mdd_rw(mu, n, n_paths=20000, chunk=1000, seed=5):
    r = np.random.default_rng(seed)
    res = []
    for _ in range(n_paths // chunk):
        x = np.cumsum(mu + r.standard_normal((chunk, n)), axis=1)
        res.append(K.max_dd_abs(x))
    return np.concatenate(res)
n = 10000
d = mdd_rw(0.0, n)
P(f"mu=0 n={n}: MC E[MDD]/sqrt(n) = {d.mean()/math.sqrt(n):.4f} (se {d.std()/math.sqrt(len(d))/math.sqrt(n):.4f}); "
  f"theory sqrt(pi/2) = {math.sqrt(math.pi/2):.4f}; rel err {(d.mean()/math.sqrt(n))/math.sqrt(math.pi/2)-1:+.3%}")
P(f"   MDD/sqrt(n) quantiles p50 {np.median(d)/100:.3f} p90 {np.quantile(d,.9)/100:.3f} p99 {np.quantile(d,.99)/100:.3f}")
for mu in [0.05, 0.1, -0.05, -0.1]:
    n2 = 4000
    dd = mdd_rw(mu, n2, n_paths=10000)
    x = mu * mu * n2 / 2.0
    if mu > 0:
        th = 2.0 / mu * (0.25 * math.log(x) + 0.49088)
    else:
        th = 2.0 / abs(mu) * (x + 0.5)
    P(f"mu={mu:+.2f} n={n2}: MC E[MDD] {dd.mean():.2f} (se {dd.std()/math.sqrt(len(dd)):.2f}) asymptotic {th:.2f} "
      f"rel {dd.mean()/th-1:+.2%}")

# ---------------------------------------------------------------------------------------------- 0e, 0f
P("\n== 0e infinite-horizon ruin: BM exp(-2 mu x/sigma^2); discrete laws: Lundberg root theta, E[exp(-theta X)] = 1 ==")
laws = {
    "S3 (p .44, +1.45/-1.05)": (np.array([1.45, -1.05]), np.array([0.44, 0.56])),
    "S4 (p .575, +0.95/-1.05)": (np.array([0.95, -1.05]), np.array([0.575, 0.425])),
    "coin p .55 +1/-1": (np.array([1.0, -1.0]), np.array([0.55, 0.45])),
}
def lundberg(xv, pv):
    f = lambda th: np.sum(pv * np.exp(-th * xv)) - 1.0
    return optimize.brentq(f, 1e-9, 50.0)
def mc_ruin(xv, pv, x0, n_paths=20000, max_n=40000, seed=7):
    r = np.random.default_rng(seed)
    w = np.full(n_paths, float(x0)); alive = np.ones(n_paths, bool); ruined = np.zeros(n_paths, bool)
    mu = float(np.sum(xv * pv))
    for _ in range(max_n):
        idx = r.choice(len(xv), size=n_paths, p=pv)
        w = np.where(alive, w + xv[idx], w)
        newr = alive & (w <= 0)
        ruined |= newr
        alive &= ~newr
        alive &= w < x0 + 150.0  # 150R above the start: residual ruin < exp(-theta*150), negligible here
        if not alive.any():
            break
    return ruined.mean()
for name, (xv, pv) in laws.items():
    mu = float(np.sum(xv * pv)); var = float(np.sum(pv * xv * xv) - mu * mu)
    th = lundberg(xv, pv)
    for x0 in [5, 10, 20]:
        mc = mc_ruin(xv, pv, x0)
        P(f"{name}: mu={mu:+.3f} sd={math.sqrt(var):.3f} x={x0}R: diffusion {math.exp(-2*mu*x0/var):.4f} "
          f"Lundberg exp(-theta x) {math.exp(-th*x0):.4f} (theta {th:.4f} vs 2mu/s2 {2*mu/var:.4f}) MC {mc:.4f}")
P("gambler's ruin exact (unit bets): (q/p)^x for p=.55: x=5 %.4f x=10 %.4f x=20 %.4f" %
  tuple((0.45 / 0.55) ** x for x in (5, 10, 20)))

P("\n== 0f finite-horizon ruin: P(min_{t<=T} (mu t + sigma B) <= -x) ==")
def fh(mu, s, x, T):
    a = (-x - mu * T) / (s * math.sqrt(T)); b = (-x + mu * T) / (s * math.sqrt(T))
    return st.norm.cdf(a) + math.exp(-2 * mu * x / (s * s)) * st.norm.cdf(b)
laws2 = {
    "S1 (p 1/3, +1.95/-1.05)": (np.array([1.95, -1.05]), np.array([1 / 3, 2 / 3])),
    "S2 (p 2/3, +0.45/-1.05)": (np.array([0.45, -1.05]), np.array([2 / 3, 1 / 3])),
    "S3": laws["S3 (p .44, +1.45/-1.05)"],
    "S4": laws["S4 (p .575, +0.95/-1.05)"],
}
for name, (xv, pv) in laws2.items():
    mu = float(np.sum(xv * pv)); s = math.sqrt(float(np.sum(pv * xv * xv) - mu * mu))
    r = np.random.default_rng(11)
    for T, x0 in [(250, 20), (1000, 20), (1000, 50)]:
        idx = r.choice(2, size=(20000, T), p=pv)
        cum = np.cumsum(xv[idx], axis=1)
        mc = np.mean(cum.min(axis=1) <= -x0)
        P(f"{name}: T={T} x={x0}R: diffusion {fh(mu, s, x0, T):.4f} MC {mc:.4f}")

# ---------------------------------------------------------------------------------------------- 0g
P("\n== 0g P(running max gains y before a drawdown of a) = exp(-y/m(a)) ==")
def m_of(mu, s2, a):
    return a if abs(mu) < 1e-12 else s2 * (math.exp(2 * mu * a / s2) - 1) / (2 * mu)
def mc_dd_before(xv, pv, y, a, n_paths=20000, max_n=200000, seed=13, cont=None):
    r = np.random.default_rng(seed)
    w = np.zeros(n_paths); M = np.zeros(n_paths); res = np.full(n_paths, -1)
    alive = np.ones(n_paths, bool)
    for _ in range(max_n):
        if cont is None:
            step = xv[r.choice(len(xv), size=n_paths, p=pv)]
        else:
            mu, s, dt = cont
            step = mu * dt + s * math.sqrt(dt) * r.standard_normal(n_paths)
        w = np.where(alive, w + step, w)
        M = np.maximum(M, w)
        win = alive & (M >= y)
        lose = alive & (M - w >= a) & ~win
        res[win] = 1; res[lose] = 0
        alive &= ~(win | lose)
        if not alive.any():
            break
    return np.mean(res == 1), np.mean(res == -1)
for (mu, y, a) in [(0.0, 1.0, 1.0), (0.0, 1.5, 1.0), (-0.05, 1.0, 1.0), (0.05, 1.0, 1.0)]:
    pw, unres = mc_dd_before(None, None, y, a, n_paths=10000, cont=(mu, 1.0, 0.0005), max_n=400000)
    P(f"BM mu={mu} s=1 y={y} a={a}: theory {math.exp(-y/m_of(mu,1.0,a)):.4f} MC(dt=5e-4) {pw:.4f} unresolved {unres:.4f}")
for name, (xv, pv) in laws2.items():
    mu = float(np.sum(xv * pv)); s2 = float(np.sum(pv * xv * xv) - mu * mu)
    for y, a in [(10, 10), (30, 20)]:
        pw, unres = mc_dd_before(xv, pv, y, a)
        P(f"{name}: y={y}R a={a}R: diffusion {math.exp(-y/m_of(mu,s2,a)):.4f} MC {pw:.4f} unresolved {unres:.4f}")

# ---------------------------------------------------------------------------------------------- 0h
P("\n== 0h Cornish-Fisher vs exact quantiles (lower tail, standardised) ==")
for nu in [5, 6, 10, 30]:
    K_ = 6.0 / (nu - 4)
    sc = math.sqrt(nu / (nu - 2))
    row = []
    for a in [0.05, 0.025, 0.01, 0.001]:
        ex = st.t.ppf(a, nu) / sc
        z = st.norm.ppf(a)
        row.append(f"a={a}: exact {ex:.3f} CF {K.cf_z(z, 0, K_):.3f} N {z:.3f}")
    P(f"t({nu}) excess kurt {K_:.2f} in-domain {K.cf_in_domain(0, K_)}: " + "; ".join(row))
for kk in [16, 4, 2, 1]:
    S_ = 2 / math.sqrt(kk); K_ = 6.0 / kk
    row = []
    for a in [0.05, 0.01, 0.001]:
        # loss in the LEFT tail of a NEGATED gamma (negative skew -S_): quantile of -G at a = -(G quantile at 1-a)
        ex = -(st.gamma.ppf(1 - a, kk) - kk) / math.sqrt(kk)
        z = st.norm.ppf(a)
        row.append(f"a={a}: exact {ex:.3f} CF {K.cf_z(z, -S_, K_):.3f} N {z:.3f}")
    P(f"-gamma(k={kk}) skew {-S_:.2f} exkurt {K_:.2f} in-domain {K.cf_in_domain(-S_, K_)}: " + "; ".join(row))
P("CF parameter vs actual moments (sample of 4e6 transformed normals):")
zz = rng.standard_normal(4_000_000)
for S_, K_ in [(0, 3), (0, 6), (0, 8), (-1, 4), (-1, 8)]:
    Z = K.cf_z(zz, S_, K_)
    P(f"  params S={S_} K={K_} (domain {K.cf_in_domain(S_, K_)}): actual skew {st.skew(Z):+.3f} "
      f"actual exkurt {st.kurtosis(Z):.3f}; monotone on grid {np.all(np.diff(K.cf_z(np.linspace(-6,6,20001),S_,K_))>0)}")

# ---------------------------------------------------------------------------------------------- 0i
P("\n== 0i Lo (2002) annualisation of Sharpe ratios with AR(1) returns ==")
for rho in [-0.2, 0.0, 0.2, 0.5]:
    q = 12
    T = 2_400_000
    e = rng.standard_normal(T)
    from scipy.signal import lfilter
    x = lfilter([1.0], [1.0, -rho], e)
    x = 0.05 * np.std(x) + x           # per-period SR ~ 0.05 (unconditional)
    sr1 = x.mean() / x.std()
    agg = x[: (T // q) * q].reshape(-1, q).sum(1)
    srq = agg.mean() / agg.std()
    eta = q / math.sqrt(q + 2 * sum((q - k) * rho ** k for k in range(1, q)))
    P(f"rho={rho:+.1f}: SR1={sr1:.4f}; SR(q=12) MC {srq:.4f}; sqrt(q)*SR1 {math.sqrt(q)*sr1:.4f}; "
      f"Lo eta*SR1 {eta*sr1:.4f} (eta {eta:.3f} vs sqrt12 {math.sqrt(12):.3f}); rel err Lo {srq/(eta*sr1)-1:+.2%}")

# ---------------------------------------------------------------------------------------------- 0j
P("\n== 0j downside deviation (target 0): all-N definition vs sd of negatives vs below-mean semidev ==")
for name, xr in [("normal mu=.05 sd=1", 0.05 + rng.standard_normal(200000)),
                 ("t3 mu=.05", 0.05 + rng.standard_t(3, 200000) / math.sqrt(3)),
                 ("R-law S2 (+0.45 p2/3, -1.05)", np.where(rng.random(200000) < 2 / 3, 0.45, -1.05)),
                 ("R-law S1 (+1.95 p1/3, -1.05)", np.where(rng.random(200000) < 1 / 3, 1.95, -1.05))]:
    dd = K.downside_dev(xr, 0.0)
    neg = xr[xr < 0]
    sdneg = neg.std(ddof=1)
    semi = math.sqrt(np.mean(np.minimum(xr - xr.mean(), 0) ** 2))
    mu = xr.mean()
    P(f"{name}: mean {mu:+.4f}; DD_all {dd:.4f}; sd(neg) {sdneg:.4f}; semidev(mean) {semi:.4f}; "
      f"Sortino proper {mu/dd:+.4f} vs with sd(neg) {mu/sdneg if sdneg>0 else float('nan'):+.4f}; Sharpe {mu/xr.std():+.4f}")

# ---------------------------------------------------------------------------------------------- 0k
P("\n== 0k n equal-risk bets with pairwise correlation rho ==")
for nb, rho in [(4, 0.9), (4, 0.5), (10, 0.3), (6, 0.0)]:
    C = np.full((nb, nb), rho); np.fill_diagonal(C, 1.0)
    L = np.linalg.cholesky(C)
    Z = rng.standard_normal((400000, nb)) @ L.T
    sd = Z.sum(1).std()
    th = math.sqrt(nb * (1 + (nb - 1) * rho))
    P(f"n={nb} rho={rho}: MC sd {sd:.4f} theory {th:.4f} rel {sd/th-1:+.3%}; n_eff {nb/(1+(nb-1)*rho):.2f}")

# ---------------------------------------------------------------------------------------------- 0l
P("\n== 0l PF and expectancy; sampling distribution of PF and win rate at E = -0.05 R ==")
for name, (xv, pv) in [("S1", laws2["S1 (p 1/3, +1.95/-1.05)"]), ("S2", laws2["S2 (p 2/3, +0.45/-1.05)"])]:
    mu = float(np.sum(xv * pv))
    pf_true = pv[0] * xv[0] / (pv[1] * abs(xv[1]))
    for nn in [30, 50, 100, 250, 1000]:
        idx = rng.choice(2, size=(50000, nn), p=pv)
        x = xv[idx]
        gw = np.where(x > 0, x, 0).sum(1); gl = -np.where(x < 0, x, 0).sum(1)
        with np.errstate(divide="ignore", invalid="ignore"):
            pf = np.where(gl > 0, gw / gl, np.inf)
        wr = (x > 0).mean(1)
        P(f"{name} E={mu:+.3f} PF_true {pf_true:.3f} n={nn}: P(PF>=1) {np.mean(pf>=1):.3f} P(PF>=1.2) {np.mean(pf>=1.2):.3f} "
          f"P(PF>=1.5) {np.mean(pf>=1.5):.3f}; PF p10/p50/p90 {np.quantile(pf,.1):.2f}/{np.quantile(pf,.5):.2f}/{np.quantile(pf,.9):.2f}; "
          f"win rate p10/p90 {np.quantile(wr,.1):.3f}/{np.quantile(wr,.9):.3f}; P(mean>0) {np.mean(x.mean(1)>0):.3f}")

# ---------------------------------------------------------------------------------------------- 0m
P("\n== 0m integer contracts: realised risk fraction vs target (equity $25,000, target 1% = $250) ==")
for sym, pv, stops in [("MNQ", 2.0, [10, 25, 40, 80, 150]), ("NQ", 20.0, [10, 25, 40, 80]),
                       ("MES", 5.0, [4, 8, 15, 30]), ("ES", 50.0, [4, 8, 15]), ("MGC", 10.0, [3, 8, 20]),
                       ("GC", 100.0, [3, 8, 20])]:
    cells = []
    for s in stops:
        per = s * pv
        q = math.floor(250.0 / per + 1e-9)
        real = q * per / 25000.0
        cells.append(f"stop {s} pts: ${per:.0f}/ct -> {q} ct = {real:.2%}" + ("" if q else " (min 1 ct = %.2f%%)" % (100 * per / 25000)))
    P(f"{sym} (pv {pv}): " + "; ".join(cells))

open(os.path.join(K.OUT, "t0_math.txt"), "w").write("\n".join(out) + "\n")
