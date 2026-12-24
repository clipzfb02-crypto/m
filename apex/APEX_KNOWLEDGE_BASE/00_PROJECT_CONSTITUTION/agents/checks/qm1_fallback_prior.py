"""Agent-05 check QM1: the shipped fallback prior p0 (MATH F-28) against every-bar touch rates on real data.

The engine's NONE prior cell (every chart except EQIDX/ENERGY <= 15m at H = 60; ARCH 8.2) uses
    p0(d, H) = 2 * Phi(-d / (sigma1 * sqrt(H))),  sigma1 = 0.625,  d = |P - C_t| / ATR14_t,
the driftless Brownian reflection formula with the Brownian range constant sigma1 = 1/sqrt(8/pi) (MATH A3, E4 R4).
The sources disagree on the sign of its error: E4 R4 reports only its size (calibration error 4.2-5.9 pp on 1h,
1.2-2.4 pp on 5m), E17 T2 says the sqrt(H) Brownian formula over-predicts by 4-6 pp at H <= 20 (but with a fitted
sigma1-hat = sd of close changes in ATR, not 0.625), and E5 S3's NQ/ES 1h base rates sit above p0.
This check measures, for the exact F-28 constant, on the same origins for every H:

  Q1  the observed touch rate y-bar (strict trade-through, MATH F-46: high > C + dA up, low < C - dA down, both
      sides pooled so a sample drift cancels to first order) against p0, for d in {0.5, 1, 1.5, 2, 3, 4, 5} and
      H in {5, 20, 60, 120}; the difference p0 - y-bar in pp (positive = p0 over-predicts);
  Q2  the implied per-bar scale sigma1* = d / (sqrt(H) * Phi^-1(1 - y-bar/2)) that would make F-28 exact, and the
      close-change scale sd((C_{t+1} - C_t)/A_t) that E17's L1 uses (plus 1.4826*MAD of the same);
  Q3  the calibration slope b of logit P(y) = a + b * logit p0 on the 14 (d, side) groups per H (grouped IRLS, the
      MATH F-52 form; descriptive: the 7 levels share each bar, so no standard error is claimed);
  Q4  the reflection ratio y-bar / (2 * P(C_{t+H} beyond the level)) (study quant_pot 0 item 4 found 1.99-2.02 at
      H = 30 / 12): if it is ~1, p0's error is entirely an error in the scale/shape of the H-bar terminal move;
  Q5  the block design effect of the every-bar outcome (blocks of 4H origins, V/sum p(1-p), the F-49 form with
      p-hat = y-bar), against the "n_eff = n/H" rule of VALIDATION_PLAN 5 item 4;
  Q6  on EQIDX/ENERGY charts <= 15m at H = 60 only: the RESEARCH prior F-29 (eta = 1.548 - 1.053 ln d~ -
      0.174 (ln d~)^2 - 0.573 lvr) beside p0. Descriptive and NOT out of sample: E3 fitted F-29 on CME 5m data that
      overlap these files.
  Q7  the forward scale ratio mean(TR[t+1..t+H]) / A[t] (does the ATR at the origin under-state the range the next H
      bars actually print?), for every dataset and H;
  Q8  on the 1h sets only, at H = 20: Q1/Q2/Q7 split by the UTC hour of the origin bar (four 6-hour blocks), to see
      whether the 1h error sits in particular clock phases (a predictable intraday volatility cycle that a 14-bar ATR
      lags; KB17 item 10). Descriptive: blocks share forward windows.
Control (validates the code, not the market): a Gaussian random walk, OHLC from M sub-steps per bar, open = the
previous close. Its expectation is printed from the discrete-monitoring formula 2 Phi(-(d r + beta/sqrt(M))/sqrt(H)),
r = mean(ATR14)/sigma measured on the control, beta = 0.5826 (Broadie-Glasserman-Kou shift; study quant_pot 1.4).

Nothing is fitted to outcomes except the descriptive slope. Data: apex/validation/data (git-ignored) via apexdata.
CME vendor files are loaded with clean=True and, for ES (complete roll table), adjust='panama'; CL 5m with clean=True
only (CL monthly rolls are mostly below the detector, apexdata PANAMA_CAVEATS). NQL is the back-adjusted NQ series.

Run from the repository root (any Python 3 with numpy, pandas and scipy; the recorded run used numpy 2.5.5,
pandas 3.1.1 and scipy 1.18.1 in a scratch virtual environment):
  python3 -I \
      apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/qm1_fallback_prior.py \
      > apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/qm1_fallback_prior.out.txt
"""
import math
import os
import sys

import numpy as np
import pandas as pd
from scipy.special import ndtr, ndtri

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "apex", "validation", "python"))
import apexdata  # noqa: E402

SEED = 20261211
SIG1 = 0.625
DS = (0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0)
HS = (5, 20, 60, 120)
HMAX = max(HS)
START = 100          # ATR100 (Wilder RMA, SMA seed) is first valid at index 99
LAST = 60000         # use at most the last LAST bars of a long file
BGK = 0.5826         # -zeta(1/2)/sqrt(2 pi)


def rma(x, n):
    """Pine ta.rma: SMA seed of the first n values, then x_t' = x_{t-1}' + (x_t - x_{t-1}')/n."""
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


def p0(d, H):
    return 2.0 * ndtr(-d / (SIG1 * math.sqrt(H)))


def p_research(d, lvr):
    dt = np.clip(d, 0.25, 6.0)
    ld = np.log(dt)
    eta = 1.548 - 1.053 * ld - 0.174 * ld * ld - 0.573 * lvr
    return 1.0 / (1.0 + np.exp(-eta))


def logit(p):
    return math.log(p / (1.0 - p))


def irls_slope(groups):
    """Grouped logistic regression of y on x (MATH F-52): groups = list of (n, k, x). Returns (a, b)."""
    a, b = 0.0, 1.0
    for _ in range(50):
        sw = swx = swxx = swz = swxz = 0.0
        for n, k, x in groups:
            eta = a + b * x
            mu = 1.0 / (1.0 + math.exp(-eta))
            w = n * mu * (1.0 - mu)
            if w <= 0:
                continue
            z = eta + (k - n * mu) / w
            sw += w; swx += w * x; swxx += w * x * x; swz += w * z; swxz += w * x * z
        det = sw * swxx - swx * swx
        nb = (sw * swxz - swx * swz) / det
        na = (swz - nb * swx) / sw
        if abs(nb - b) < 1e-10:
            return na, nb
        a, b = na, nb
    return a, b


def fwd_max(x, H):
    return pd.Series(x).rolling(H).max().shift(-H).to_numpy()


def fwd_min(x, H):
    return pd.Series(x).rolling(H).min().shift(-H).to_numpy()


def fwd_mean(x, H):
    """mean of x[t+1..t+H] (NaN where the window runs past the end)."""
    return pd.Series(x).rolling(H).mean().shift(-H).to_numpy()


def block_deff(e, W, pq_sum):
    """F-49 form with p-hat = y-bar: V = G/(G-1) * sum_g E_g^2 over consecutive blocks of W origins."""
    G = len(e) // W
    if G < 2:
        return float("nan")
    E = e[: G * W].reshape(G, W).sum(axis=1)
    V = G / (G - 1) * float(np.sum(E * E)) * (len(e) / (G * W))
    return V / pq_sum


def analyse(name, df, research=False, control_M=None, control_sigma=None, clock=False):
    h = df["high"].to_numpy(float)
    l = df["low"].to_numpy(float)
    c = df["close"].to_numpy(float)
    n = len(c)
    tr = true_range(h, l, c)
    A = rma(tr, 14)
    Ab = rma(tr, 100)
    lvr = np.log(A / Ab)
    t = np.arange(START, n - HMAX)
    t = t[np.isfinite(A[t]) & (A[t] > 0) & np.isfinite(Ab[t])]
    m = len(t)
    dc = (c[t + 1] - c[t]) / A[t]
    sd_cc = float(np.std(dc))
    mad_cc = 1.4826 * float(np.median(np.abs(dc - np.median(dc))))
    tr_a = float(np.mean(tr[t + 1] / A[t]))
    print(f"\n=== {name}: {n} bars, {m} common origins (index {t[0]}..{t[-1]})")
    print(f"    close-change scale in ATR14 units: sd {sd_cc:.3f}, 1.4826*MAD {mad_cc:.3f}; "
          f"mean TR[t+1]/A[t] {tr_a:.3f}; F-28 uses sigma1 = {SIG1} (Brownian: 1/1.596 = 0.627)")
    if control_M is not None:
        r = float(np.mean(A[t])) / control_sigma
        print(f"    control: mean ATR14 / true sigma = {r:.4f} (continuous Brownian 1.5958); "
              f"sub-steps M = {control_M}")
    rows = {}
    for H in HS:
        fmx = fwd_max(h, H)[t]
        fmn = fwd_min(l, H)[t]
        cH = c[t + H]
        groups = []
        res = []
        for d in DS:
            up = c[t] + d * A[t]
            dn = c[t] - d * A[t]
            yu = fmx > up
            yd = fmn < dn
            ybar = (yu.sum() + yd.sum()) / (2.0 * m)
            beyond = ((cH > up).sum() + (cH < dn).sum()) / (2.0 * m)
            pp = p0(d, H)
            sig_star = d / (math.sqrt(H) * ndtri(1.0 - ybar / 2.0)) if 0 < ybar < 1 else float("nan")
            refl = ybar / (2.0 * beyond) if beyond > 0 else float("nan")
            e = (yu.astype(float) - ybar) + (yd.astype(float) - ybar)
            deff = block_deff(e, 4 * H, 2.0 * m * ybar * (1.0 - ybar))
            exp_ctrl = float("nan")
            if control_M is not None:
                exp_ctrl = 2.0 * ndtr(-(d * r + BGK / math.sqrt(control_M)) / math.sqrt(H))
            rpr = float("nan")
            if research and H == 60:
                rpr = float(np.mean(p_research(np.full(m, d), lvr[t])))
            res.append((d, ybar, pp, sig_star, refl, deff, exp_ctrl, rpr))
            x = logit(min(max(pp, 1e-6), 1 - 1e-6))
            groups.append((m, int(yu.sum()), x))
            groups.append((m, int(yd.sum()), x))
        a, b = irls_slope(groups)
        citl = np.mean([r_[2] - r_[1] for r_ in res])
        fsr = float(np.mean(fwd_mean(tr, H)[t] / A[t]))
        rows[H] = (res, a, b, citl, fsr)
    hdr = "        d: " + "".join(f"{d:>8.1f}" for d in DS)
    print(hdr)
    for H in HS:
        res, a, b, citl, fsr = rows[H]
        print(f"  H={H:<4d}obs   " + "".join(f"{r_[1]:8.3f}" for r_ in res)
              + f"   | slope b {b:5.2f}  a {a:+.2f}")
        print(f"         p0    " + "".join(f"{r_[2]:8.3f}" for r_ in res)
              + f"   | mean(p0 - obs) {100 * citl:+5.1f} pp")
        print(f"         p0-obs" + "".join(f"{100 * (r_[2] - r_[1]):+8.1f}" for r_ in res) + "   (pp)")
        print(f"         sig1* " + "".join(f"{r_[3]:8.3f}" for r_ in res))
        print(f"         refl  " + "".join(f"{r_[4]:8.3f}" for r_ in res))
        print(f"         deff  " + "".join(f"{r_[5]:8.1f}" for r_ in res) + f"   (n/H rule: {H})")
        if control_M is not None:
            print(f"         theory" + "".join(f"{r_[6]:8.3f}" for r_ in res) + "   (discrete-monitoring expectation)")
        if research and H == 60:
            print(f"         F-29  " + "".join(f"{r_[7]:8.3f}" for r_ in res) + "   (RESEARCH prior, mean over origins)")
            print(f"         F29-o " + "".join(f"{100 * (r_[7] - r_[1]):+8.1f}" for r_ in res) + "   (pp; in-sample overlap)")
    print("    Q7 forward scale ratio mean(TR[t+1..t+H])/A[t]: "
          + "  ".join(f"H={H}: {rows[H][4]:.3f}" for H in HS))
    if clock and "time" in df.columns:
        hr = ((df["time"].to_numpy(np.int64) // 3_600_000) % 24)[t]
        H = 20
        fmx = fwd_max(h, H)[t]
        fmn = fwd_min(l, H)[t]
        fm = fwd_mean(tr, H)[t] / A[t]
        print(f"    Q8 by UTC hour of the origin, H = {H} (p0: d=1 {p0(1.0, H):.3f}, d=2 {p0(2.0, H):.3f}, "
              f"d=3 {p0(3.0, H):.3f})")
        print("       block      n    obs d=1  obs d=2  obs d=3  p0-obs d=2  sig1* d=2  fwd ratio  A/Abar")
        for b0 in (0, 6, 12, 18):
            k = (hr >= b0) & (hr < b0 + 6)
            if k.sum() < 200:
                continue
            ys = []
            for d in (1.0, 2.0, 3.0):
                yu = fmx[k] > c[t][k] + d * A[t][k]
                yd = fmn[k] < c[t][k] - d * A[t][k]
                ys.append((yu.sum() + yd.sum()) / (2.0 * k.sum()))
            ss = 2.0 / (math.sqrt(H) * ndtri(1.0 - ys[1] / 2.0))
            print(f"       {b0:02d}-{b0 + 5:02d}  {int(k.sum()):6d}   {ys[0]:.3f}    {ys[1]:.3f}    {ys[2]:.3f}"
                  f"     {100 * (p0(2.0, H) - ys[1]):+5.1f}      {ss:.3f}      {float(np.mean(fm[k])):.3f}"
                  f"     {float(np.mean(A[t][k] / Ab[t][k])):.3f}")
    return rows


def load(sym, tf, **kw):
    df = apexdata.load(sym, tf, **kw)
    if len(df) > LAST:
        df = df.iloc[-LAST:].reset_index(drop=True)
    return df


def control(nbars, M, seed):
    rng = np.random.default_rng(seed)
    sig = 1.0
    o = np.empty(nbars); hi = np.empty(nbars); lo = np.empty(nbars); cl = np.empty(nbars)
    price = 0.0
    chunk = 2000
    for s in range(0, nbars, chunk):
        k = min(chunk, nbars - s)
        steps = rng.standard_normal((k, M)) * (sig / math.sqrt(M))
        paths = price + np.concatenate([np.zeros((k, 1)), np.cumsum(steps, axis=1)], axis=1)
        # each bar starts at the previous close: shift paths by the running close
        offs = np.r_[0.0, np.cumsum(paths[:-1, -1] - price)]
        paths = paths + offs[:, None]
        o[s:s + k] = paths[:, 0]
        hi[s:s + k] = paths.max(axis=1)
        lo[s:s + k] = paths.min(axis=1)
        cl[s:s + k] = paths[:, -1]
        price = cl[s + k - 1]
    return pd.DataFrame({"open": o, "high": hi, "low": lo, "close": cl}), sig


def main():
    print(f"Agent-05 check QM1 - the fallback prior p0 = 2 Phi(-d/(0.625 sqrt H)) (MATH F-28) on every-bar touches; "
          f"seed {SEED}")
    # self-tests
    assert abs(p0(1.0, 20) - 0.7208) < 5e-4, p0(1.0, 20)               # MATH EX-02: 0.721
    assert abs(p0(4.0, 120) - 0.559) < 5e-4, p0(4.0, 120)              # MATH EX-02: 0.559
    assert abs(SIG1 * ndtri(0.75) - 0.42156) < 1e-5                    # ARCH R-37
    pr = p_research(np.array([0.5, 1.0, 2.0, 4.0]), np.zeros(4))
    assert np.allclose(pr, [0.900, 0.825, 0.676, 0.439], atol=1e-3), pr  # MATH EX-03, lvr 0
    a_, b_ = irls_slope([(1000, int(round(1000 * q)), logit(q)) for q in (0.2, 0.4, 0.6, 0.8)])
    assert abs(b_ - 1.0) < 1e-3 and abs(a_) < 1e-3, (a_, b_)
    x = np.array([1.0, 3.0, 2.0, 5.0, 4.0, 0.0])
    assert np.array_equal(fwd_max(x, 2)[:4], [3.0, 5.0, 5.0, 4.0])     # max of x[t+1..t+2]
    assert np.array_equal(fwd_min(x, 2)[:4], [2.0, 2.0, 4.0, 0.0])
    assert np.allclose(fwd_mean(x, 2)[:4], [2.5, 3.5, 4.5, 2.0])
    print("Self-test: PASS (F-28 EX-02 values, R-37 constant, F-29 EX-03 row, grouped IRLS slope 1 on calibrated "
          "groups, forward max/min/mean exclude bar t)")

    sets = [
        ("NQL 1m (last 60,000 bars)", lambda: load("NQL", "1m"), True),
        ("NQL 5m (last 60,000 bars)", lambda: load("NQL", "5m"), True),
        ("ES 5m panama (2026-01-20..2026-04-15)", lambda: load("ES", "5m", clean=True, adjust="panama"), True),
        ("CL 5m clean (2026-01-20..2026-04-15)", lambda: load("CL", "5m", clean=True), True),
        ("NQL 1h (2022-12-26..2025-12-12)", lambda: load("NQL", "1h"), False),
        ("ES 1h panama (2025-03-21..2026-04-15)", lambda: load("ES", "1h", clean=True, adjust="panama"), False),
        ("BTC 1h clean (last 60,000 bars)", lambda: load("BTC", "1h", clean=True), False),
    ]
    summary = []
    for name, fn, research in sets:
        df = fn()
        rows = analyse(name, df, research=research, clock=" 1h " in f" {name} ")
        summary.append((name, rows))
    M = 400
    cdf, sig = control(20000, M, SEED)
    rows = analyse(f"control: Gaussian walk, 20,000 bars, OHLC from {M} sub-steps", cdf, control_M=M,
                   control_sigma=sig)
    summary.append(("control (Gaussian walk)", rows))

    print("\nSummary: mean over the 7 distances of p0 - obs (pp), and the grouped calibration slope b")
    print(f"{'dataset':44s}" + "".join(f"   H={H:<3d} CITL  b  " for H in HS))
    for name, rows in summary:
        line = f"{name[:44]:44s}"
        for H in HS:
            res, a, b, citl, fsr = rows[H]
            line += f"   {100 * citl:+6.1f} {b:5.2f}  "
        print(line)
    print("\nImplied sigma1* at d = 2 by H (F-28 assumes 0.625 at every H):")
    for name, rows in summary:
        print(f"  {name[:44]:44s}" + "".join(f"  H={H}: {rows[H][0][3][3]:.3f}" for H in HS))


if __name__ == "__main__":
    main()
