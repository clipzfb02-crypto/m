"""LD1 (agent 03): where does a live liquidity pool have even odds of being traded through within H bars,
for H beyond E6's range (H <= 20)? Does the 50% reach distance follow sqrt(H) (the NONE prior p0) or
E6's H^0.57 law?

Context. The engine's Approaching state is pPrior(T, H) >= 0.5 (ARCH §8.3, R-17). In the NONE cell
pPrior = p0 = 2*Phi(-d/(0.625*sqrt(H))), so its even-odds distance is d_half = 0.42156*sqrt(H). E6 T7 fitted the
empirical 50% reach distance d50(H) = c*H^beta on H in {3, 5, 10, 20} only (c 0.31-0.36, beta 0.55-0.59; sqrt(H)
rejected). ARCH §8.3 notes that E6's d50 at the default H = 60 is an extrapolation, and DOL spec AI-11 flags the
tension between the two forms. Part A recomputes the closed-form constants. Part B measures d50(H) on data for
H in {5, 10, 20, 60, 120}.

FROZEN BEFORE ANY OUTCOME WAS COMPUTED (2026-12-11, written with this file; nothing below was tuned after a run)
- Data: NQL 5m, NQL 1h, ES 5m, GC 5m (raw, the loader's defaults), BTC 1h and BTC 15m (Bitstamp, 2020-01-01 to
  2025-12-31). The same six series as agent 02's MS1 check. No cleaning; contract rolls are left in (rare at
  these horizons; noted as a caveat).
- Pool: a chart swing, pivot length 5, leftmost wins (DOL §3.1 T1): high pivot at q if H[q] > max H[q-5..q-1] and
  H[q] >= max H[q+1..q+5]; confirmed (inserted) at t = q + 5; mirror for lows. A pool dies on the first bar with
  high > P (buy side) or low < P (sell side): strict trade-through (DOL §4.1). At most 200 live pools (oldest
  dropped). No merging, no other sources (this is NOT the engine's full candidate set).
- Sample: every 5th bar t >= 120, every live pool with 0 <= d <= 6, d = (P - C_t)/A_t (buy side) or
  (C_t - P)/A_t (sell side), A = Wilder ATR(14). Outcome for horizon H: traded through on some bar in t+1..t+H.
  Samples with t + H beyond the data are dropped for that H.
- d50(H): hit rates in 0.1-ATR bins on [0, 6], weighted isotonic (decreasing) fit, linear interpolation of the
  first crossing of 0.5 between bin centres. 95% CI: bootstrap over calendar weeks (200 resamples).
- beta: OLS slope of ln d50 on ln H, over all five H, and separately over H in {5, 10, 20} (E6's range) and over
  H in {20, 60, 120}; bootstrap CI from the same resamples.
- Decision rule (over the six series):
  * Q1 long-horizon form: "sqrt(H) adequate at long H" if the {20, 60, 120} beta CI contains 0.5 on >= 4 of 6;
    "E6's 0.57 extends" if that CI contains 0.57 and excludes 0.5 on >= 4 of 6; otherwise "mixed".
  * Q2 engine boundary: at H = 60 the realised reach (isotonic fit) at d = 0.42156*sqrt(60) = 3.27 ATR lies in
    [0.45, 0.55] on >= 4 of 6 series -> "the NONE Approaching boundary at H = 60 is about even odds".
- This is an exploratory knowledge-base check. It is not a pre-registered Phase 6 test (it is not DOL-P2) and
  changes no engine decision by itself.

Run (from the repository root): python3 -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/ld1_reach_boundary.py
Output: ld1_reach_boundary.out.txt next to this file.
"""
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "apex", "validation", "python"))
import apexdata as ad  # noqa: E402

SETS = [("NQL", "5m", None, None), ("NQL", "1h", None, None), ("ES", "5m", None, None), ("GC", "5m", None, None),
        ("BTC", "1h", "2020-01-01", "2025-12-31"), ("BTC", "15m", "2020-01-01", "2025-12-31")]
HS = (5, 10, 20, 60, 120)
PL = 5
CAP = 200
STEP = 5
NB = 60          # 0.1-ATR bins on [0, 6]
NBOOT = 200
RNG = np.random.default_rng(20261211)
SIG1 = 0.625     # per-bar sd in ATR of the NONE prior (E4 R4; ARCH §8.2)


def phi(x):
    return 0.5 * math.erfc(-x / math.sqrt(2.0))


def p0(d, H):
    return 2.0 * phi(-d / (SIG1 * math.sqrt(H)))


def part_a():
    out = ["== Part A: closed-form constants (no data)"]
    z75 = 0.6744897501960817          # Phi^-1(0.75)
    k = z75 * SIG1
    out.append(f"  d_half coefficient (p0 = 0.5 <=> d = k*sqrt(H)): k = {k:.5f}")
    out.append(f"  ETA50 boundary H' >= d^2 / k^2 = {1 / k ** 2:.3f} * d^2")
    for H in HS:
        e6 = 0.33 * H ** 0.57
        out.append(f"  H={H:4d}: p0 d_half {k * math.sqrt(H):.3f} | E6 law 0.33*H^0.57 {e6:.3f} | ratio p0/E6 "
                   f"{k * math.sqrt(H) / e6:.3f} | p0 at the E6 d50 {p0(e6, H):.3f}")
    hx = math.exp(math.log(k / 0.33) / 0.07)
    out.append(f"  the two forms are equal at H = {hx:.1f}; below it p0 calls levels Approaching farther out, above it "
               f"nearer in")
    # RESEARCH curve (5m-like, side 0), ARCH §8.2
    for lvr in (-0.3, 0.0, 0.3):
        a, b1, b2, c = 1.548, -1.053, -0.174, -0.573
        # solve b2 x^2 + b1 x + (a + c*lvr) = 0 for x = ln d, decreasing branch
        A2, B, C0 = b2, b1, a + c * lvr
        disc = B * B - 4 * A2 * C0
        x = (-B - math.sqrt(disc)) / (2 * A2)
        out.append(f"  RESEARCH curve eta = 0 at lvr {lvr:+.1f}: d = {math.exp(x):.3f} ATR")
    dstar = math.exp(-(-1.053) / (2 * -0.174))
    out.append(f"  RESEARCH turning point d* = exp(-b1/(2 b2)) = {dstar:.3f} ATR")
    return out


def wilder(x, n):
    out = np.full(len(x), np.nan)
    if len(x) < n:
        return out
    out[n - 1] = np.nanmean(x[:n])
    a = 1.0 / n
    for i in range(n, len(x)):
        out[i] = out[i - 1] + a * (x[i] - out[i - 1])
    return out


def true_range(H, L, C):
    pc = np.r_[np.nan, C[:-1]]
    tr = np.maximum(H - L, np.maximum(np.abs(H - pc), np.abs(L - pc)))
    tr[0] = H[0] - L[0]
    return tr


def fwd_ext(x, K, fn):
    """y[t] = fn(x[t+1..t+K]); nan where the window runs past the end."""
    s = pd.Series(x[::-1]).rolling(K, min_periods=K)
    r = (s.max() if fn == "max" else s.min()).to_numpy()[::-1]
    y = np.full(len(x), np.nan)
    y[:-1] = r[1:]
    return y


def pivots(H, L):
    n = len(H)
    ph = np.zeros(n, bool)
    pl = np.zeros(n, bool)
    lmaxH = pd.Series(H).shift(1).rolling(PL, min_periods=PL).max().to_numpy()
    lminL = pd.Series(L).shift(1).rolling(PL, min_periods=PL).min().to_numpy()
    rmaxH = fwd_ext(H, PL, "max")
    rminL = fwd_ext(L, PL, "min")
    ok = np.isfinite(lmaxH) & np.isfinite(rmaxH)
    ph[ok] = (H[ok] > lmaxH[ok]) & (H[ok] >= rmaxH[ok])
    ok = np.isfinite(lminL) & np.isfinite(rminL)
    pl[ok] = (L[ok] < lminL[ok]) & (L[ok] <= rminL[ok])
    return ph, pl


def collect(H, L, C, A):
    n = len(H)
    ph, pl = pivots(H, L)
    fmax = {k: fwd_ext(H, k, "max") for k in HS}
    fmin = {k: fwd_ext(L, k, "min") for k in HS}
    P = np.empty(0)
    S = np.empty(0, np.int8)
    rows_t, rows_d, rows_hit = [], [], {k: [] for k in HS}
    for t in range(n):
        if P.size:
            hit = ((S == 1) & (H[t] > P)) | ((S == -1) & (L[t] < P))
            if hit.any():
                P, S = P[~hit], S[~hit]
        q = t - PL
        if q >= 0:
            if ph[q]:
                P = np.r_[P, H[q]]
                S = np.r_[S, np.int8(1)]
            if pl[q]:
                P = np.r_[P, L[q]]
                S = np.r_[S, np.int8(-1)]
            if P.size > CAP:
                P, S = P[-CAP:], S[-CAP:]
        if t < 120 or t % STEP or not P.size or not (np.isfinite(A[t]) and A[t] > 0):
            continue
        d = np.where(S == 1, P - C[t], C[t] - P) / A[t]
        m = (d >= 0) & (d <= 6)
        if not m.any():
            continue
        dd, ss, pp = d[m], S[m], P[m]
        rows_t.append(np.full(dd.size, t))
        rows_d.append(dd)
        for k in HS:
            hi, lo = fmax[k][t], fmin[k][t]
            if not np.isfinite(hi):
                rows_hit[k].append(np.full(dd.size, -1, np.int8))
            else:
                rows_hit[k].append(np.where(ss == 1, hi > pp, lo < pp).astype(np.int8))
    return (np.concatenate(rows_t), np.concatenate(rows_d), {k: np.concatenate(v) for k, v in rows_hit.items()})


def pav_dec(y, w):
    """Weighted isotonic regression, non-increasing."""
    yy = list(-np.asarray(y, float))
    ww = list(np.asarray(w, float))
    blocks = []  # [value, weight, length]
    for v, wt in zip(yy, ww):
        blocks.append([v, wt, 1])
        while len(blocks) > 1 and blocks[-2][0] > blocks[-1][0]:
            v2, w2, l2 = blocks.pop()
            v1, w1, l1 = blocks.pop()
            tw = w1 + w2
            blocks.append([(v1 * w1 + v2 * w2) / tw if tw > 0 else v1, tw, l1 + l2])
    out = []
    for v, wt, ln in blocks:
        out += [-v] * ln
    return np.array(out)


def curve(cnt, hits):
    ok = cnt > 0
    centres = (np.arange(NB) + 0.5) / 10.0
    rate = np.zeros(NB)
    rate[ok] = hits[ok] / cnt[ok]
    fit = pav_dec(rate[ok], cnt[ok])
    return centres[ok], fit


def d50_of(cnt, hits):
    x, f = curve(cnt, hits)
    if f.size == 0 or f[0] < 0.5:
        return np.nan
    for i in range(1, f.size):
        if f[i] < 0.5 <= f[i - 1]:
            return x[i - 1] + (f[i - 1] - 0.5) / (f[i - 1] - f[i]) * (x[i] - x[i - 1])
    return np.nan


def value_at(cnt, hits, d):
    x, f = curve(cnt, hits)
    return float(np.interp(d, x, f)) if f.size else np.nan


def slope(hs, ds):
    hs, ds = np.asarray(hs, float), np.asarray(ds, float)
    ok = np.isfinite(ds) & (ds > 0)
    if ok.sum() < 2:
        return np.nan
    return float(np.polyfit(np.log(hs[ok]), np.log(ds[ok]), 1)[0])


def main():
    lines = ["LD1 reach boundary (agent 03). Frozen rule in the file header.", ""]
    lines += part_a()
    lines.append("")
    lines.append("== Part B: empirical d50(H) of live chart-swing pools (ATR14), isotonic fit; [95% week-bootstrap CI]")
    q1, q2 = [], []
    k = 0.6744897501960817 * SIG1
    for sym, tf, start, end in SETS:
        df = ad.load(sym, tf)
        if start:
            t0 = pd.Timestamp(start, tz="UTC").value // 10**6
            t1 = pd.Timestamp(end, tz="UTC").value // 10**6
            df = df[(df.time >= t0) & (df.time < t1)].reset_index(drop=True)
        Hh = df.high.to_numpy(float)
        Ll = df.low.to_numpy(float)
        Cc = df.close.to_numpy(float)
        A = wilder(true_range(Hh, Ll, Cc), 14)
        ts, d, hit = collect(Hh, Ll, Cc, A)
        week = (df.time.to_numpy()[ts] // (7 * 86400 * 1000)).astype(np.int64)
        uw, winv = np.unique(week, return_inverse=True)
        b = np.minimum((d * 10).astype(int), NB - 1)
        # per-week bin tables for the bootstrap
        tabs = {}
        for h in HS:
            v = hit[h] >= 0
            cnt = np.zeros((uw.size, NB))
            hts = np.zeros((uw.size, NB))
            np.add.at(cnt, (winv[v], b[v]), 1)
            np.add.at(hts, (winv[v], b[v]), hit[h][v])
            tabs[h] = (cnt, hts)
        est = {h: d50_of(tabs[h][0].sum(0), tabs[h][1].sum(0)) for h in HS}
        boots = {h: np.empty(NBOOT) for h in HS}
        for r in range(NBOOT):
            pick = RNG.integers(0, uw.size, uw.size)
            for h in HS:
                boots[h][r] = d50_of(tabs[h][0][pick].sum(0), tabs[h][1][pick].sum(0))
        lines.append(f"-- {sym} {tf}: bars {len(df)}, sampled pool-bars {d.size}, weeks {uw.size}")
        for h in HS:
            lo, hi = np.nanpercentile(boots[h], [2.5, 97.5])
            at_k = value_at(tabs[h][0].sum(0), tabs[h][1].sum(0), k * math.sqrt(h))
            at_e6 = value_at(tabs[h][0].sum(0), tabs[h][1].sum(0), 0.33 * h ** 0.57)
            nv = int((hit[h] >= 0).sum())
            lines.append(f"   H={h:4d}: d50 {est[h]:.3f} [{lo:.3f}, {hi:.3f}] | p0 d_half {k * math.sqrt(h):.3f} | "
                         f"E6 law {0.33 * h ** 0.57:.3f} | realised reach at p0 d_half {at_k:.3f}, at E6 law "
                         f"{at_e6:.3f} | n {nv}")
        res = {}
        for name, hs in (("all", HS), ("5-20", (5, 10, 20)), ("20-120", (20, 60, 120))):
            e = slope(hs, [est[h] for h in hs])
            bs = np.array([slope(hs, [boots[h][r] for h in hs]) for r in range(NBOOT)])
            lo, hi = np.nanpercentile(bs, [2.5, 97.5])
            res[name] = (e, lo, hi)
            lines.append(f"   beta over H {name}: {e:.3f} [{lo:.3f}, {hi:.3f}]")
        e, lo, hi = res["20-120"]
        if lo <= 0.5 <= hi:
            q1.append("sqrt")
        elif lo <= 0.57 <= hi:
            q1.append("e6")
        else:
            q1.append("neither")
        r60 = value_at(tabs[60][0].sum(0), tabs[60][1].sum(0), k * math.sqrt(60))
        q2.append(0.45 <= r60 <= 0.55)
        lines.append(f"   Q1 class: {q1[-1]} | Q2 realised reach at 3.27 ATR, H = 60: {r60:.3f} -> "
                     f"{'in' if q2[-1] else 'outside'} [0.45, 0.55]")
        lines.append("")
    ns = q1.count("sqrt")
    ne = q1.count("e6")
    v1 = "sqrt(H) adequate at long H" if ns >= 4 else ("E6's 0.57 extends" if ne >= 4 else "mixed")
    v2 = "about even odds" if sum(q2) >= 4 else "not even odds on >= 4 of 6"
    lines.append(f"VERDICT Q1 (beta over 20-120): {v1} (sqrt {ns}, e6 {ne}, neither {q1.count('neither')} of 6)")
    lines.append(f"VERDICT Q2 (NONE boundary at H = 60): {v2} ({sum(q2)} of 6 in [0.45, 0.55])")
    txt = "\n".join(lines) + "\n"
    with open(os.path.join(HERE, "ld1_reach_boundary.out.txt"), "w") as fh:
        fh.write(txt)
    print(txt)


if __name__ == "__main__":
    main()
