"""Agent-05 check QM2: the zero-drift race (MATH F-34) and the zero-drift break-even identity (MATH §A3) on real data.

The engine's race readout (Detailed/Debug only, K3) is the zero-drift two-barrier series
    Pi(a, b; H) = P(+a ATR reached before -b ATR and within H bars),  sigma1 = 0.625 ATR per sqrt(bar),
shown as the joint triple (Pi_up, Pi_dn, N = neither within H) (MATH F-34; ARCH §8.5). MATH §A3 also states the
identity that makes direction different from profitability: under zero drift a bracket with target a and stop b,
exited at the close of bar H if neither barrier is hit, has expected gross R = 0 for every (a, b, H) (optional
stopping), and the O7 same-bar rule (stop first) adds only a small negative bias.

E17 T3 measured a related formula (F2) but with sigma-hat = the SD of one-bar close changes in ATR units, a non-strict
touch, and the selected-pool / invalidation pairs. This check measures the formula AS SHIPPED (sigma1 = 0.625, the
function race_H of apex/APEX_TESTS/math/apex_math_reference.py imported unchanged), on fixed brackets from every bar:

  Q1  observed (Pi_up, Pi_dn, N) against F-34, for (a, b) in {(1,1), (2,2), (1,2), (2,1)} ATR and H in {5, 20, 60, 120};
      long brackets (target above, stop below) and short brackets (mirrored) are pooled, so a sample drift cancels to
      first order. Strict trade-through (MATH F-46): target hit when high > C + a*A (long); stop when low < C - b*A.
      A bar that hits both is a tie and counts as stop first (the O7 rule, MATH F-63); the tie share is printed.
  Q2  the conditional P_up = Pi_up / (Pi_up + Pi_dn) (races decided within H) against b / (a + b), the H -> infinity
      limit and the zero-drift break-even hit rate;
  Q3  the mean gross R of the bracket (target +a/b, stop -1, time exit s*(C[t+H] - C[t])/(b*A[t])), pooled long and
      short, with a batch-means standard error over non-overlapping blocks of 4H origins (descriptive), and the long
      and short means separately (their difference is the sample drift).
Control (validates the code, not the market): a Gaussian random walk with OHLC from M = 400 sub-steps; there the model
is also evaluated at the control's own per-bar sd in ATR units (sigma / mean ATR14), where it should be exact up to
discrete monitoring.

Nothing is fitted. Data: apex/validation/data (git-ignored) via apexdata, the same seven sets and loader options as
QM1 (qm1_fallback_prior.py). Run from the repository root (any Python 3 with numpy and pandas; the recorded run
used the same interpreter as QM1):
  python3 -I \
      apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/qm2_race_breakeven.py \
      > apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/qm2_race_breakeven.out.txt
"""
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "apex", "validation", "python"))
sys.path.insert(0, os.path.join(ROOT, "apex", "APEX_TESTS", "math"))
import apexdata  # noqa: E402
from apex_math_reference import race_H, SIGMA1  # noqa: E402  (the engine's Python twin, read-only)

SEED = 20261212
PAIRS = ((1.0, 1.0), (2.0, 2.0), (1.0, 2.0), (2.0, 1.0))
HS = (5, 20, 60, 120)
HMAX = max(HS)
START = 100
LAST = 60000
NOHIT = 10 ** 6


def rma(x, n):
    out = np.full(len(x), np.nan)
    out[n - 1] = np.mean(x[:n])
    a = 1.0 / n
    for i in range(n, len(x)):
        out[i] = out[i - 1] + a * (x[i] - out[i - 1])
    return out


def true_range(h, l, c):
    pc = np.r_[np.nan, c[:-1]]
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    tr[0] = h[0] - l[0]
    return tr


def first_hits(h, l, c, A, t, dists):
    """For each origin t and distance d: first k in 1..HMAX with high[t+k] > c[t] + d*A[t] (up) and with
    low[t+k] < c[t] - d*A[t] (down); NOHIT if none. Bar t itself is excluded."""
    up = {}
    dn = {}
    for d in dists:
        lu = c[t] + d * A[t]
        ld = c[t] - d * A[t]
        fu = np.full(len(t), NOHIT)
        fd = np.full(len(t), NOHIT)
        for k in range(1, HMAX + 1):
            m = (fu == NOHIT) & (h[t + k] > lu)
            fu[m] = k
            m = (fd == NOHIT) & (l[t + k] < ld)
            fd[m] = k
        up[d] = fu
        dn[d] = fd
    return up, dn


def batch_se(x, W):
    G = len(x) // W
    if G < 5:
        return float("nan")
    bm = x[: G * W].reshape(G, W).mean(axis=1)
    return float(np.std(bm, ddof=1) / math.sqrt(G))


def analyse(name, df, model_sig=None):
    h = df["high"].to_numpy(float)
    l = df["low"].to_numpy(float)
    c = df["close"].to_numpy(float)
    n = len(c)
    A = rma(true_range(h, l, c), 14)
    t = np.arange(START, n - HMAX)
    t = t[np.isfinite(A[t]) & (A[t] > 0)]
    m = len(t)
    dists = sorted({d for p in PAIRS for d in p})
    up, dn = first_hits(h, l, c, A, t, dists)
    print(f"\n=== {name}: {n} bars, {m} origins (index {t[0]}..{t[-1]}); model sigma1 = {SIGMA1}"
          + (f" and the control's own {model_sig:.4f}" if model_sig else ""))
    print("  a   b    H |  obs up  mod up |  obs dn  mod dn |  obs N   mod N | ties  | P_up obs  b/(a+b) |"
          "  gross R pooled (SE)   long    short")
    out = []
    for a, b in PAIRS:
        for H in HS:
            obs = []
            rr = []
            for side in (+1, -1):
                kt = up[a] if side > 0 else dn[a]
                ks = dn[b] if side > 0 else up[b]
                tgt = (kt <= H) & (kt < ks)
                stp = (ks <= H) & (ks <= kt)
                tie = (ks <= H) & (ks == kt)
                nei = ~(tgt | stp)
                R = np.where(tgt, a / b, np.where(stp, -1.0, side * (c[t + H] - c[t]) / (b * A[t])))
                obs.append((tgt.mean(), stp.mean(), nei.mean(), tie.mean()))
                rr.append(R)
            pu = (obs[0][0] + obs[1][0]) / 2
            pdn = (obs[0][1] + obs[1][1]) / 2
            pn = (obs[0][2] + obs[1][2]) / 2
            ptie = (obs[0][3] + obs[1][3]) / 2
            mu, md = race_H(a, b, H), race_H(b, a, H)
            mn = 1.0 - mu - md
            pooled = (rr[0] + rr[1]) / 2.0
            se = batch_se(pooled, 4 * H)
            cond = pu / (pu + pdn) if pu + pdn > 0 else float("nan")
            line = (f"{a:4.1f}{b:4.1f}{H:5d} | {pu:7.3f} {mu:7.3f} | {pdn:7.3f} {md:7.3f} | {pn:6.3f} {mn:7.3f} |"
                    f" {ptie:5.3f} | {cond:8.3f} {b / (a + b):8.3f} | {pooled.mean():+8.4f} ({se:.4f})"
                    f" {rr[0].mean():+8.4f} {rr[1].mean():+8.4f}")
            print(line)
            if model_sig:
                cu, cd = race_H(a, b, H, model_sig), race_H(b, a, H, model_sig)
                print(f"{'':13s} |         {cu:7.3f} |         {cd:7.3f} |        {1 - cu - cd:7.3f} |"
                      f"   (model at the control's own sigma1)")
            out.append((a, b, H, pu - mu, pdn - md, pn - mn, ptie, pooled.mean(), se))
    return out


def load(sym, tf, **kw):
    df = apexdata.load(sym, tf, **kw)
    if len(df) > LAST:
        df = df.iloc[-LAST:].reset_index(drop=True)
    return df


def control(nbars, M, seed):
    rng = np.random.default_rng(seed)
    o = np.empty(nbars); hi = np.empty(nbars); lo = np.empty(nbars); cl = np.empty(nbars)
    price = 0.0
    for s in range(0, nbars, 2000):
        k = min(2000, nbars - s)
        steps = rng.standard_normal((k, M)) / math.sqrt(M)
        paths = np.concatenate([np.zeros((k, 1)), np.cumsum(steps, axis=1)], axis=1)
        offs = price + np.r_[0.0, np.cumsum(paths[:-1, -1])]
        paths = paths + offs[:, None]
        o[s:s + k] = paths[:, 0]
        hi[s:s + k] = paths.max(axis=1)
        lo[s:s + k] = paths.min(axis=1)
        cl[s:s + k] = paths[:, -1]
        price = cl[s + k - 1]
    return pd.DataFrame({"open": o, "high": hi, "low": lo, "close": cl})


def main():
    print(f"Agent-05 check QM2 - zero-drift race F-34 (sigma1 = {SIGMA1}) and the break-even identity on fixed "
          f"brackets from every bar; seed {SEED}")
    assert abs(race_H(1, 2, 20) - 0.6591) < 5e-4 and abs(race_H(2, 1, 20) - 0.3257) < 5e-4   # MATH EX-06
    assert abs(race_H(1.8, 2.1, 1e6) - 2.1 / 3.9) < 1e-6                                     # H -> inf: b/(a+b)
    x_h = np.zeros(HMAX + 1)
    x_l = np.zeros(HMAX + 1)
    x_h[:7] = [0.0, 0.5, 1.2, 0.3, 2.5, 0.0, 0.0]
    x_l[:7] = [0.0, -0.5, -0.2, -1.1, 0.0, -3.0, 0.0]
    fu, fd = first_hits(x_h, x_l, np.zeros(HMAX + 1), np.ones(HMAX + 1), np.array([0]), [1.0, 2.0])
    assert fu[1.0][0] == 2 and fu[2.0][0] == 4 and fd[1.0][0] == 3 and fd[2.0][0] == 5, (fu, fd)
    print("Self-test: PASS (EX-06 race values 0.6591 / 0.3257 via the imported race_H, H->inf limit b/(a+b), "
          "first-hit indices exclude bar t and use strict inequalities)")

    sets = [
        ("NQL 1m (last 60,000 bars)", lambda: load("NQL", "1m")),
        ("NQL 5m (last 60,000 bars)", lambda: load("NQL", "5m")),
        ("ES 5m panama (2026-01-20..2026-04-15)", lambda: load("ES", "5m", clean=True, adjust="panama")),
        ("CL 5m clean (2026-01-20..2026-04-15)", lambda: load("CL", "5m", clean=True)),
        ("NQL 1h (2022-12-26..2025-12-12)", lambda: load("NQL", "1h")),
        ("ES 1h panama (2025-03-21..2026-04-15)", lambda: load("ES", "1h", clean=True, adjust="panama")),
        ("BTC 1h clean (last 60,000 bars)", lambda: load("BTC", "1h", clean=True)),
    ]
    summary = []
    for name, fn in sets:
        summary.append((name, analyse(name, fn())))
    M = 400
    cdf = control(20000, M, SEED)
    A = rma(true_range(cdf["high"].to_numpy(), cdf["low"].to_numpy(), cdf["close"].to_numpy()), 14)
    own = 1.0 / float(np.nanmean(A[START:]))
    summary.append(("control (Gaussian walk)", analyse(f"control: Gaussian walk, 20,000 bars, M = {M} sub-steps",
                                                       cdf, model_sig=own)))

    print("\nSummary per dataset and H: mean over the 4 brackets of (obs - model) for up / dn / neither (pp), tie share,"
          " and the pooled gross R averaged over the 4 brackets")
    print(f"{'dataset':40s}" + "".join(f" | H={H:<3d} up    dn    N    tie   R    " for H in HS))
    for name, rows in summary:
        line = f"{name[:40]:40s}"
        for H in HS:
            sel = [r for r in rows if r[2] == H]
            du = 100 * np.mean([r[3] for r in sel])
            dd = 100 * np.mean([r[4] for r in sel])
            dnn = 100 * np.mean([r[5] for r in sel])
            ti = 100 * np.mean([r[6] for r in sel])
            rm = np.mean([r[7] for r in sel])
            line += f" | {du:+5.1f} {dd:+5.1f} {dnn:+5.1f} {ti:4.1f} {rm:+.3f}"
        print(line)


if __name__ == "__main__":
    main()
