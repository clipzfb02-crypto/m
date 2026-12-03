"""Numeric checks of the formulas stated in MACROECONOMICS.md (no market data). Run: python -I t8_math_checks.py > out/t8_math_checks.txt"""
import numpy as np
from scipy import stats

rng = np.random.default_rng(42)
# 1. Parkinson: E[ln(H/L)^2] = 4 ln2 sigma^2 for driftless Brownian motion (continuous monitoring); discretisation bias with m steps
sig = 0.001
for m in [60, 600, 6000]:
    inc = rng.normal(0, sig / np.sqrt(m), size=(20000, m))
    path = np.cumsum(inc, axis=1)
    path = np.concatenate([np.zeros((20000, 1)), path], axis=1)
    g = path.max(1) - path.min(1)
    print(f"Parkinson m={m:5d} steps: E[g^2]/(4 ln2) / sigma^2 = {np.mean(g**2) / (4*np.log(2)) / sig**2:.3f}  (-> 1 as m grows; discrete sampling biases it low)")
# 2. Forbes-Rigobon: conditional rho_h = rho*sqrt((1+d)/(1+d rho^2)); inversion rho = rho_h/sqrt(1+d(1-rho_h^2))
err = 0
for _ in range(10000):
    r, d = rng.uniform(-0.99, 0.99), rng.uniform(0, 20)
    rh = r * np.sqrt((1 + d) / (1 + d * r * r))
    err = max(err, abs(rh / np.sqrt(1 + d * (1 - rh * rh)) - r))
print(f"Forbes-Rigobon inversion max abs error over 10k draws: {err:.2e}")
# simulate: y = b x + e, var(x) scaled by (1+d) in the high regime, constant beta -> rho rises, FR-adjusted rho does not
b, se = 0.9, 0.5
for d in [0.0, 3.0, 13.7]:
    x = rng.normal(0, np.sqrt(1 + d), 200000); y = b * x + rng.normal(0, se, 200000)
    rh = np.corrcoef(x, y)[0, 1]
    print(f"  delta={d:5.1f}: raw rho {rh:.3f}, FR-adjusted {rh / np.sqrt(1 + d * (1 - rh * rh)):.3f} (true low-regime rho {b / np.sqrt(b*b + se*se):.3f})")
# 3. Reflection principle: P(touch within H) = 2 Phi(-d/sigma_H) for driftless BM; event variance multiplier effect
for z in [1.0, 1.5, 2.0]:
    for mvar in [1.0, 3.6, 7.3]:
        print(f"  d = {z} sigma_H(no event), variance x{mvar}: P(touch) = {2*stats.norm.sf(z/np.sqrt(mvar)):.3f}")
# Monte Carlo check of the reflection formula with fine steps
n, m = 20000, 2000
inc = rng.normal(0, 1/np.sqrt(m), size=(n, m)); mx = np.cumsum(inc, 1).max(1)
print(f"MC P(max >= 1.5) = {np.mean(mx >= 1.5):.3f} vs 2*Phi(-1.5) = {2*stats.norm.sf(1.5):.3f} (MC slightly low: discrete monitoring)")
# 4. Cost of carry basis example
S, r, q, T = 6000.0, 0.043, 0.013, 0.25
F = S * np.exp((r - q) * T)
print(f"Cost of carry: S={S}, r={r}, q={q}, T={T}: F={F:.2f}, basis F-S={F-S:.2f} index points; linear approx S(r-q)T={S*(r-q)*T:.2f}")
# 5. Fisher z noise share: var(atanh(rho_hat)) ~ 1/(n-3) under iid normal
for rho in [0.2, 0.9]:
    zs = []
    for _ in range(4000):
        x = rng.normal(size=120); y = rho * x + np.sqrt(1 - rho**2) * rng.normal(size=120)
        zs.append(np.arctanh(np.corrcoef(x, y)[0, 1]))
    print(f"Fisher z, n=120, rho={rho}: var(z) {np.var(zs):.5f} vs 1/(n-3) {1/117:.5f}")
# 6. Bernanke-Kuttner slope implied: ~ +1% per -25 bp surprise -> beta = -4 (% per percentage point)
print("B-K implied slope: 1% / -0.25 pp = -4 % per pp of surprise")
# 7. Pre-registered VR sensitivity: a day-level volatility difference D multiplies every VR(k); VR(k)/dayVR isolates the bump
for vr, dv in [(34.97, 1.77), (18.47, 1.89), (39.75, 1.34)]:
    print(f"  VR(1)={vr} / dayVR={dv} -> bump net of day level ~ x{vr/dv:.1f}")
