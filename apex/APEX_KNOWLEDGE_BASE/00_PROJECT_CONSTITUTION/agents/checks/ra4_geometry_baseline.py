#!/usr/bin/env python3
"""RA4 (agent 10, independent audit): what a "reach" number looks like when there is no liquidity at all.

The engine's NONE-cell prior is p0(d, H) = 2*Phi(-d~ / (0.625*sqrt(H))), d~ = clamp(d, 0.25, 6) in ATR14 units
(APEX_ARCHITECTURE §8.2, E4 §6.3). This check asks four cheap questions, all on synthetic data, no market data:

  1. Where does 0.625 come from? The mean range of a Brownian path over one bar is sqrt(8/pi)*sigma = 1.596*sigma,
     so sigma_bar = ATR/1.596 = 0.627*ATR (a derived constant, not a fitted one) -- checked by simulation.
  2. On a driftless random walk with NO levels, NO liquidity and NO memory, how often is a price placed d ATR above
     the close reached within H bars, and does p0 match it? (The "geometry-only" hit rate a user would see.)
  3. Same with fat-tailed bars (bar scale |t(3)|, a scale mixture) and with switching volatility, to see how far p0 drifts when the
     Gaussian assumption fails but there is still no liquidity effect.
  4. The RESEARCH curve (E3 B.7) beside p0 at H = 60: how much of it is geometry?
  5. In the NONE cell, is logit p0 strictly monotone in d~ for fixed H, so that the Draw Score (a percentile of logit
     pPrior, §8.4) is a percentile of distance alone?

Run from the repository root (a few seconds, numpy only, fixed seeds):
  python3 -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/ra4_geometry_baseline.py
Committed output: ra4_geometry_baseline.out.txt next to this file.
"""
import math
import sys

import numpy as np

NBARS = 120_000   # bars per synthetic series


def phi(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def p0(d, H):
    dt = min(max(d, 0.25), 6.0)
    return 2.0 * phi(-dt / (0.625 * math.sqrt(H)))


def research(d, lvr):
    dt = min(max(d, 0.25), 6.0)
    l = math.log(dt)
    eta = 1.548 - 1.053 * l - 0.174 * l * l - 0.573 * lvr
    return 1.0 / (1.0 + math.exp(-eta))


def bars(rng, kind):
    """Driftless continuous-time path -> per-bar high, low, close, with EXACT continuous extrema.

    Each bar is a Brownian bridge from its open (the previous close) to its close; its maximum is drawn from the
    exact bridge law  m = (x + sqrt(x^2 - 2 s^2 ln U)) / 2  and its minimum likewise (x = close - open, s = the bar's
    sd). High and low are drawn independently given x, so their joint law is approximate; each marginal, the mean
    true range and the up-side hit test (which reads the high only) are exact. No sub-step discretisation."""
    if kind == "gauss":
        sig = np.ones(NBARS)
    elif kind == "t3":
        # bar-level fat tails: each bar's sd is |t(3)|, normalised to mean variance 1 (a scale mixture)
        sig = np.abs(rng.standard_t(3, NBARS))
        sig = sig / math.sqrt(np.mean(sig ** 2))
    elif kind == "vswitch":
        # volatility regimes: blocks of 300 bars alternate sd 0.5 and 1.5
        sig = np.where((np.arange(NBARS) // 300) % 2 == 0, 0.5, 1.5)
    else:
        raise ValueError(kind)
    x = sig * rng.standard_normal(NBARS)
    u = 1.0 - rng.random(NBARS)
    v = 1.0 - rng.random(NBARS)
    mx = 0.5 * (x + np.sqrt(x * x - 2.0 * sig * sig * np.log(u)))
    mn = 0.5 * (x - np.sqrt(x * x - 2.0 * sig * sig * np.log(v)))
    cl = np.cumsum(x)
    op = np.concatenate([[0.0], cl[:-1]])
    return op + mx, op + mn, cl


def atr14(hi, lo, cl):
    pc = np.concatenate([[cl[0]], cl[:-1]])
    tr = np.maximum(hi, pc) - np.minimum(lo, pc)
    a = np.empty_like(tr)
    a[:14] = np.nan
    a[13] = tr[:14].mean()
    for i in range(14, len(tr)):  # Wilder RMA, as ta.atr
        a[i] = (a[i - 1] * 13 + tr[i]) / 14
    return a, tr


def hit_rates(hi, cl, a, ds, H):
    from numpy.lib.stride_tricks import sliding_window_view
    fut = sliding_window_view(hi[1:], H).max(axis=1)  # max high over bars t+1..t+H
    m = len(fut)
    c, at = cl[:m], a[:m]
    ok = np.isfinite(at)
    out = {}
    for d in ds:
        lvl = c + d * at
        out[d] = float(np.mean(fut[ok] >= lvl[ok]))
    return out


def main():
    print("1. Brownian range constant")
    print(f"   theory: E[range] = sqrt(8/pi) = {math.sqrt(8 / math.pi):.4f} sigma -> sigma = ATR x {1 / math.sqrt(8 / math.pi):.4f}"
          " (the engine uses 0.625)")
    rng = np.random.default_rng(20261216)
    hi, lo, cl = bars(rng, "gauss")
    a, tr = atr14(hi, lo, cl)
    print(f"   simulation ({NBARS:,} bars, exact bridge extrema, bar sd 1): mean true range {tr[1:].mean():.4f} -> "
          f"sigma/ATR {1 / tr[1:].mean():.4f}")

    ds = [0.5, 1.0, 2.0, 3.0, 4.0]
    print("\n2-3. Hit rate of a price placed d ATR14 above the close, reached by a later high within H bars")
    print("     (no levels, no liquidity, no drift; up side only; every bar after ATR warm-up is a start)")
    for kind, seed in (("gauss", 20261216), ("t3", 7), ("vswitch", 11)):
        r = np.random.default_rng(seed)
        hi, lo, cl = bars(r, kind)
        a, _ = atr14(hi, lo, cl)
        for H in (20, 60):
            hr = hit_rates(hi, cl, a, ds, H)
            row = "  ".join(f"d={d:g}: {hr[d]:.3f} (p0 {p0(d, H):.3f}, {100 * (hr[d] - p0(d, H)):+.1f} pp)" for d in ds)
            print(f"   {kind:8s} H={H:3d}  {row}")

    print("\n4. RESEARCH curve (E3 B.7, 5m-like, H = 60) beside p0(d, 60)")
    print("   d      p0     RES lvr=-0.3  RES lvr=0  RES lvr=+0.3   RES(lvr=0) - p0")
    for d in (0.25, 0.5, 1, 1.5, 2, 3, 3.27, 3.4, 4, 5, 6):
        print(f"   {d:<5g} {p0(d, 60):.3f}  {research(d, -0.3):.3f}        {research(d, 0):.3f}      {research(d, 0.3):.3f}"
              f"        {100 * (research(d, 0) - p0(d, 60)):+.1f} pp")

    print("\n5. Monotonicity of logit p0 in d~ (NONE cell), H in {10, 20, 30, 60, 120}, d on a 0.001 grid over [0.25, 6]")
    for H in (10, 20, 30, 60, 120):
        grid = np.arange(0.25, 6.0 + 1e-9, 0.001)
        lg = [math.log(p0(x, H) / (1 - p0(x, H))) for x in grid]
        strict = all(lg[i + 1] < lg[i] for i in range(len(lg) - 1))
        print(f"   H={H:3d}: strictly decreasing = {strict}; p0 range {p0(6, H):.4f} .. {p0(0.25, H):.4f}")
    print("   => with H fixed, the NONE-cell Draw Score orders targets exactly as -d~ does; any monotone function of")
    print("      distance (including a random price at the same distance) gets the same Draw Score.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
