"""T1: numeric verification of the information-theory maths and estimators used by K2 (no market data
except the tie-rate table in part 9). Writes out/t1_estimator_checks.txt.

Every check states the analytic target and the simulated value. Seeds fixed.
"""
import math
import sys
import time

import numpy as np
from scipy.integrate import quad
from scipy.stats import norm

import itlib as L

rng = np.random.default_rng(20261128)
lines = []


def P(*a):
    s = " ".join(str(x) for x in a)
    print(s); lines.append(s)


t0 = time.time()
# ---------------------------------------------------------------------------------------------- 1
P("== 1. Discrete entropy estimators: bias (nats) vs truth, multinomial iid sampling, 4000 reps ==")
P("K  n   true    plugin_bias  MM_bias  Grass_bias  shrink_bias  theory_plugin=-(K-1)/(2n)  SD_plugin")
for K in (6, 24):
    p = np.ones(K) / K; Ht = math.log(K)
    for n in (30, 118, 500, 5000):
        est = np.array([[f(rng.multinomial(n, p)) for f in (L.h_plugin, L.h_mm, L.h_grassberger, L.h_shrink)]
                        for _ in range(4000)])
        b = est.mean(0) - Ht
        P(f"{K:<3}{n:<5}{Ht:.4f}  {b[0]:+.5f}     {b[1]:+.5f}  {b[2]:+.5f}    {b[3]:+.5f}      {-(K-1)/(2*n):+.5f}"
          f"                  {est[:,0].std():.4f}")
P("non-uniform K=6, p=(.4,.2,.15,.1,.1,.05):")
p = np.array([.4, .2, .15, .1, .1, .05]); Ht = -(p * np.log(p)).sum()
for n in (30, 118, 500):
    est = np.array([[f(rng.multinomial(n, p)) for f in (L.h_plugin, L.h_mm, L.h_grassberger, L.h_shrink)]
                    for _ in range(4000)])
    b = est.mean(0) - Ht; s = est.std(0)
    P(f"  n={n:<4} true={Ht:.4f} bias plugin {b[0]:+.4f} MM {b[1]:+.4f} Grass {b[2]:+.4f} shrink {b[3]:+.4f}"
      f" | RMSE plugin {np.sqrt(b[0]**2+s[0]**2):.4f} MM {np.sqrt(b[1]**2+s[1]**2):.4f} shrink {np.sqrt(b[3]**2+s[3]**2):.4f}")

# ---------------------------------------------------------------------------------------------- 2
P("\n== 2. Permutation entropy of iid noise in rolling windows (overlapping patterns are NOT independent) ==")
for m, W in ((3, 120), (4, 240)):
    K = math.factorial(m); npat = W - m + 1
    x = rng.standard_normal(400_000)
    r = np.r_[np.nan, x]
    pe, mono, ties = L.rolling_pe(r, m, W)
    v = pe[~np.isnan(pe)][:: W]  # non-overlapping windows
    mm_pred = 1 - (K - 1) / (2 * npat * math.log(K))
    P(f"m={m} W={W}: mean PE {v.mean():.5f}  SD {v.std():.5f}  multinomial-MM prediction of mean {mm_pred:.5f}"
      f"  | mean monotone share {np.nanmean(mono[~np.isnan(mono)][::W]):.4f} (iid theory 2/{K}={2/K:.4f})")
    # multinomial (independent patterns) SD for comparison
    sims = np.array([L.h_plugin(rng.multinomial(npat, np.ones(K) / K)) / math.log(K) for _ in range(4000)])
    P(f"        same n of INDEPENDENT patterns: mean {sims.mean():.5f} SD {sims.std():.5f}"
      f"  -> overlap changes SD by factor {v.std()/sims.std():.2f}")
# invariance + volatility clustering
P("PE invariance: scaling returns by any positive constant leaves PE unchanged:",
  np.allclose(L.rolling_pe(r * 37.0, 3, 120)[0][200:300], L.rolling_pe(r, 3, 120)[0][200:300]))
# GARCH(1,1) returns: does volatility clustering alone move PE of returns?
n = 400_000; om, a, b = 0.05, 0.10, 0.88; h = np.empty(n); e = rng.standard_normal(n); g = np.empty(n)
h[0] = om / (1 - a - b); g[0] = math.sqrt(h[0]) * e[0]
for i in range(1, n):
    h[i] = om + a * g[i - 1] ** 2 + b * h[i - 1]; g[i] = math.sqrt(h[i]) * e[i]
peg = L.rolling_pe(np.r_[np.nan, g], 3, 120)[0]; peg = peg[~np.isnan(peg)][::120]
P(f"GARCH(1,1) a=.10 b=.88 returns: mean PE3 {peg.mean():.5f} SD {peg.std():.5f} (iid above) -> volatility"
  " clustering barely moves ordinal PE")
# AR(1) returns: PE detects linear autocorrelation (momentum or bounce)
for phi in (-0.3, -0.1, 0.1, 0.3):
    y = np.empty(200_000); y[0] = 0; ee = rng.standard_normal(200_000)
    for i in range(1, len(y)):
        y[i] = phi * y[i - 1] + ee[i]
    pe_, mono_, _ = L.rolling_pe(np.r_[np.nan, y], 3, 120)
    P(f"AR(1) phi={phi:+.1f}: mean PE3 {np.nanmean(pe_[::120]):.4f}, monotone share {np.nanmean(mono_[::120]):.4f}"
      " -> PE falls for BOTH signs of phi (direction-blind); the monotone share separates them")

# ---------------------------------------------------------------------------------------------- 3
P("\n== 3. Ties: price discreteness inflates the monotone pattern and biases PE (stable-order convention) ==")
x = rng.standard_normal(240_000)
for tick in (0.0, 0.25, 0.5, 1.0, 2.0):
    q = x if tick == 0 else np.round(x / tick) * tick
    pe_, mono_, ties_ = L.rolling_pe(np.r_[np.nan, q], 3, 120)
    P(f"tick/sigma={tick:<4}: share of zero-step ties {np.nanmean(ties_):.3f}  mean PE3 {np.nanmean(pe_):.4f}"
      f"  monotone share {np.nanmean(mono_):.4f}")

# ---------------------------------------------------------------------------------------------- 4
P("\n== 4. Sample entropy of Gaussian white noise, m=2, r=0.2 SD ==")
p_match = 2 * norm.cdf(0.2 / math.sqrt(2)) - 1
P(f"analytic: SampEn = -ln P(|X-Y|<=0.2) with X-Y~N(0,2): {-math.log(p_match):.4f}")
x = rng.standard_normal(200_000)
se = L.rolling_sampen(np.r_[np.nan, x], 2, 120, 0.2)
v = se[~np.isnan(se)][::120]
P(f"W=120 windows: mean {v.mean():.4f}  SD {v.std():.4f}  undefined share {np.isnan(se[120::120]).mean():.4f}")
se1k = L.rolling_sampen(np.r_[np.nan, x[:60000]], 2, 1000, 0.2); v1 = se1k[~np.isnan(se1k)][::1000]
P(f"W=1000 windows: mean {v1.mean():.4f}  SD {v1.std():.4f}  (bias shrinks with W)")
peg_se = L.rolling_sampen(np.r_[np.nan, g[:200_000]], 2, 120, 0.2); pv = peg_se[~np.isnan(peg_se)][::120]
P(f"GARCH returns W=120: mean {pv.mean():.4f} SD {pv.std():.4f} -> heteroskedasticity inside a window LOWERS"
  " SampEn (r is set by the window SD; calm sub-periods match more)")

# ---------------------------------------------------------------------------------------------- 5
P("\n== 5. Lempel-Ziv 1976 complexity ==")
s = np.array([int(c) for c in "0001101001000101"])
P("textbook string 0001101001000101 -> c =", L.lz76(s), "(expected 6: 0.001.10.100.1000.101)")
P("periodic 0101... n=120 normalised:", L.lz76(np.tile([0, 1], 60)) * math.log2(120) / 120)
x = rng.standard_normal(240_000)
lz = L.rolling_lz(np.r_[np.nan, x], 120); v = lz[~np.isnan(lz)][::120]
P(f"iid noise, median-binarised, W=120: mean normalised LZ {v.mean():.4f}  SD {v.std():.4f}"
  "  (finite-size value; asymptote 1 is approached slowly)")

# ---------------------------------------------------------------------------------------------- 6
P("\n== 6. KSG I(1) vs analytic Gaussian MI = -0.5 ln(1-rho^2); k=5; 200 reps; binned estimators for contrast ==")
P("rho   n     true     KSG_mean  KSG_SD   bin10_plugin  bin10_MM  bin30_plugin")
for rho in (0.0, 0.05, 0.1, 0.3, 0.6, 0.9):
    tru = -0.5 * math.log(1 - rho ** 2)
    for n in (300, 1000, 5000):
        ks, b10, b10m, b30 = [], [], [], []
        for _ in range(200 if n < 5000 else 60):
            xx = rng.standard_normal(n); yy = rho * xx + math.sqrt(1 - rho ** 2) * rng.standard_normal(n)
            ks.append(L.mi_ksg(L.copula(xx), L.copula(yy), 5))
            b10.append(L.mi_binned(xx, yy, 10)); b10m.append(L.mi_binned(xx, yy, 10, mm=True))
            b30.append(L.mi_binned(xx, yy, 30))
        P(f"{rho:<5} {n:<5} {tru:.5f}  {np.mean(ks):+.5f}  {np.std(ks):.5f}  {np.mean(b10):+.5f}      "
          f"{np.mean(b10m):+.5f}  {np.mean(b30):+.5f}")
P("6b. KSG on the exact rank lattice (no jitter) vs jittered ranks vs raw, independence, 150/40 reps:")
for n in (300, 1000, 5000):
    a, b, c = [], [], []
    for _ in range(150 if n < 5000 else 40):
        xx = rng.standard_normal(n); yy = rng.standard_normal(n)
        a.append(L.mi_ksg(L.copula_lattice(xx), L.copula_lattice(yy))); b.append(L.mi_ksg(L.copula(xx), L.copula(yy)))
        c.append(L.mi_ksg(xx, yy))
    P(f"  n={n:<5} lattice {np.mean(a):+.5f} (SD {np.std(a):.5f})  jittered {np.mean(b):+.5f}  raw {np.mean(c):+.5f}")
P("theory: binned plug-in MI bias at independence ~ (Kx-1)(Ky-1)/(2n): bins10 n=1000 ->", 81 / 2000,
  "; bins30 n=1000 ->", 841 / 2000)

# ---------------------------------------------------------------------------------------------- 7
P("\n== 7. Monotone invariance: MI(x;y) = MI(f(x);y) for strictly monotone f (copula KSG) ==")
xx = rng.standard_normal(4000); yy = 0.4 * xx + rng.standard_normal(4000)
P("MI(x,y)", round(L.mi_ksg(L.copula(xx), L.copula(yy)), 5), " MI(exp(3x),y)",
  round(L.mi_ksg(L.copula(np.exp(3 * xx)), L.copula(yy)), 5), " MI(x^3,y)",
  round(L.mi_ksg(L.copula(xx ** 3), L.copula(yy)), 5))
P("Gaussian surprisal 0.5 z^2 + const is monotone in |z| -> identical MI to |z| (shown on market data in T3).")
P("Non-monotone dependence: y = x^2 + noise: Spearman", round(np.corrcoef(L.copula(xx), L.copula(xx**2 + 0.3*rng.standard_normal(4000)))[0, 1], 4),
  " vs KSG MI", round(L.mi_ksg(L.copula(xx), L.copula(xx ** 2 + 0.3 * rng.standard_normal(4000))), 4),
  "nats (correlation misses it; MI does not)")

# ---------------------------------------------------------------------------------------------- 8
P("\n== 8. Ross discrete-continuous MI; binary Y (p=.5), X|Y ~ N(+/-delta, 1) ==")
for delta in (0.0, 0.05, 0.2, 0.5):
    def f(x):
        p1 = norm.pdf(x, delta); p0 = norm.pdf(x, -delta); m = 0.5 * (p1 + p0)
        return 0.5 * (p1 * math.log(p1 / m) + p0 * math.log(p0 / m))
    tru = quad(f, -12, 12)[0]
    est = []
    for _ in range(100):
        yy = rng.integers(0, 2, 3000); xx = rng.standard_normal(3000) + np.where(yy == 1, delta, -delta)
        est.append(L.mi_ross(xx, yy, 5))
    P(f"delta={delta:<5} true {tru:.5f}  Ross mean {np.mean(est):+.5f}  SD {np.std(est):.5f}  (n=3000)")

# ---------------------------------------------------------------------------------------------- 9
P("\n== 9. KSG conditional MI vs analytic -0.5 ln(1 - rho_xy.z^2), Gaussian, n=3000, k=5, 40 reps ==")
for a_, b_ in ((0.0, 0.0), (0.5, 0.0), (0.5, 0.2), (0.0, 0.3)):
    # z ~ N; x = a z + e1; y = a z + b x + e2   -> partial corr of x,y given z
    est = []
    for _ in range(40):
        z = rng.standard_normal(3000); x = a_ * z + rng.standard_normal(3000)
        y = a_ * z + b_ * x + rng.standard_normal(3000)
        est.append(L.cmi_ksg(L.copula(x), L.copula(y), L.copula(z), 5))
    # analytic: given z, x ~ N(az,1), y = az + b x + e -> corr(x,y|z) = b / sqrt(b^2+1)
    rp = b_ / math.sqrt(b_ ** 2 + 1); tru = -0.5 * math.log(1 - rp ** 2)
    P(f"a={a_} b={b_}: true CMI {tru:.5f}   KSG-CMI mean {np.mean(est):+.5f} SD {np.std(est):.5f}"
      f"   (note: copula of each margin is a monotone map, CMI unchanged only for margins; ok here)")

# ---------------------------------------------------------------------------------------------- 10
P("\n== 10. Information, log-loss and Kelly ==")
for p in (0.50, 0.51, 0.52, 0.55, 0.60):
    hb = -(p * math.log(p) + (1 - p) * math.log(1 - p)) if 0 < p < 1 else 0.0
    mi = math.log(2) - hb
    G = p * math.log(2 * p) + (1 - p) * math.log(2 * (1 - p))
    P(f"accuracy {p:.2f}: MI(signal;outcome) = ln2 - H_b(p) = {mi:.6f} nats; Kelly growth at even odds with"
      f" f*=2p-1: {G:.6f}  (equal); per 1000 bets: {1000*G:.3f} log-units")
# log loss decomposition: E[-ln q(y|x)] = H(Y|X) + E KL(p||q)
x = rng.standard_normal(400_000); pt = 1 / (1 + np.exp(-(0.3 * x)))
y = rng.random(len(x)) < pt
H_y_x = -np.mean(pt * np.log(pt) + (1 - pt) * np.log(1 - pt)); pbar = y.mean()
H_y = -(pbar * math.log(pbar) + (1 - pbar) * math.log(1 - pbar))
ll_true = -np.mean(np.where(y, np.log(pt), np.log(1 - pt)))
ll_base = -np.mean(np.where(y, math.log(pbar), math.log(1 - pbar)))
P(f"logistic beta=0.3: I(X;Y)=H(Y)-H(Y|X) = {H_y - H_y_x:.5f}; realised log-loss gain of the true model over"
  f" the base rate = {ll_base - ll_true:.5f} nats/obs (an OOS log-loss gain estimates the conditional MI the"
  " model captures, minus misspecification)")
# ER of a driftless random walk
for nwin in (20, 120):
    S = rng.standard_normal((20000, nwin))
    er = np.abs(S.sum(1)) / np.abs(S).sum(1)
    P(f"ER{nwin} of driftless Gaussian walk: mean {er.mean():.4f}; first-order approximation 1/sqrt(n) ="
      f" {1/math.sqrt(nwin):.4f}; P(ER>=0.4) {np.mean(er >= 0.4):.3f}")
# differential entropy of a Gaussian is log-volatility in disguise
P("Gaussian differential entropy h = 0.5 ln(2 pi e sigma^2): doubling sigma adds ln2 =", round(math.log(2), 5),
  "nats regardless of predictability -> 'entropy of the return distribution' measures scale, not randomness")
P(f"\nruntime {time.time()-t0:.0f}s")
open(L.OUT + "/t1_estimator_checks.txt", "w").write("\n".join(lines) + "\n")
