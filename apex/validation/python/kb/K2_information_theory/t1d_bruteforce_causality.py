"""T1d: (1) the fast rolling estimators in itlib against direct brute-force implementations written from the
definitions (itertools/sorting, no shared code); (2) a no-lookahead test: perturbing all bars after t must leave
every feature at bars <= t unchanged. Synthetic data with ties (rounded returns). Writes out/t1d_checks.txt."""
import itertools
import math

import numpy as np
import pandas as pd

import itlib as L

rng = np.random.default_rng(7)
lines = []


def P(s):
    print(s, flush=True); lines.append(s)


# ---------------------------------------------------------------- brute-force definitions
def pe_brute(x, m):
    """normalised PE of window x: ordinal pattern of each m-tuple by stable argsort (ties by occurrence)."""
    perms = {p: 0 for p in itertools.permutations(range(m))}
    for i in range(len(x) - m + 1):
        perms[tuple(np.argsort(x[i:i + m], kind="stable"))] += 1
    c = np.array([v for v in perms.values() if v > 0], float); p = c / c.sum()
    return float(-(p * np.log(p)).sum() / math.log(math.factorial(m)))


def sampen_brute(x, m, rfrac):
    N = len(x); tol = rfrac * np.std(x, ddof=1)
    tm = np.array([x[i:i + m] for i in range(N - m)]); tm1 = np.array([x[i:i + m + 1] for i in range(N - m)])
    B = A = 0
    for i in range(N - m):
        for j in range(i + 1, N - m):
            if np.max(np.abs(tm[i] - tm[j])) <= tol:
                B += 1
                if np.max(np.abs(tm1[i] - tm1[j])) <= tol:
                    A += 1
    return math.log(B / A) if A > 0 and B > 0 else np.nan


def lz_brute(s):
    """LZ76 by its exhaustive-history definition: a new phrase ends when the current phrase is not a substring
    of the sequence up to one symbol before its end."""
    s = "".join(map(str, s)); n = len(s); i = 0; c = 0
    while i < n:
        k = 1
        while i + k <= n and s[i:i + k] in s[: i + k - 1]:
            k += 1
        c += 1; i += k
    return c


r = np.round(rng.standard_normal(1500) * 2) / 2.0   # coarse rounding -> many ties
r[0] = np.nan
W = 120
pe3, _, _ = L.rolling_pe(r, 3, W)
pe4, _, _ = L.rolling_pe(r, 4, 2 * W)
se = L.rolling_sampen(r, 2, W, 0.2)
lz = L.rolling_lz(r, W)
idx = rng.choice(np.arange(2 * W + 1, len(r)), 40, replace=False)
d_pe3 = max(abs(pe3[t] - pe_brute(r[t - W + 1:t + 1], 3)) for t in idx)
d_pe4 = max(abs(pe4[t] - pe_brute(r[t - 2 * W + 1:t + 1], 4)) for t in idx)
d_se = max(abs(se[t] - sampen_brute(r[t - W + 1:t + 1], 2, 0.2)) for t in idx[:15])
d_lz = 0
for t in idx:
    x = r[t - W + 1:t + 1]; s = (x > np.median(x)).astype(int)
    d_lz = max(d_lz, abs(lz[t] - lz_brute(s) * math.log2(W) / W))
P(f"tie share in test data: {np.mean(r[2:] == r[1:-1]):.3f}")
P(f"max |fast - brute| over 40 random windows: PE3 {d_pe3:.2e}  PE4 {d_pe4:.2e}  SampEn(15 windows) {d_se:.2e}  LZ {d_lz:.2e}")
P(f"LZ textbook string 0001101001000101: brute {lz_brute([0,0,0,1,1,0,1,0,0,1,0,0,0,1,0,1])}, fast {L.lz76(np.array([0,0,0,1,1,0,1,0,0,1,0,0,0,1,0,1]))}")

# ---------------------------------------------------------------- no-lookahead test on the full feature builder
n = 2500
lc = np.cumsum(rng.standard_normal(n) * 0.002) + np.log(100)
C = np.exp(lc); O = np.r_[C[0], C[:-1]]
Hh = np.maximum(O, C) * np.exp(np.abs(rng.standard_normal(n)) * 0.001)
Lw = np.minimum(O, C) * np.exp(-np.abs(rng.standard_normal(n)) * 0.001)
d = pd.DataFrame(dict(open=O, high=Hh, low=Lw, close=C, volume=rng.integers(1, 1000, n).astype(float)))
f1 = L.features(d)
worst = 0.0; cols = [c for c in f1.columns if c != "r"]
for t in (900, 1500, 2100):
    d2 = d.copy()
    k = np.arange(t + 1, n)
    for c in ("open", "high", "low", "close"):
        d2.loc[k, c] = d2.loc[k, c].values * np.exp(rng.standard_normal(len(k)) * 0.01)
    d2.loc[k, "high"] = d2.loc[k, ["open", "high", "low", "close"]].max(axis=1)
    d2.loc[k, "low"] = d2.loc[k, ["open", "high", "low", "close"]].min(axis=1)
    d2.loc[k, "volume"] = d2.loc[k, "volume"].values * 3
    f2 = L.features(d2)
    a = f1.loc[:t, cols].values; b = f2.loc[:t, cols].values
    both = np.isfinite(a) & np.isfinite(b)
    worst = max(worst, float(np.nanmax(np.abs(a[both] - b[both]))), float((np.isfinite(a) != np.isfinite(b)).sum()))
P(f"no-lookahead: max |feature(bars<=t) before - after perturbing bars>t| over {len(cols)} features x 3 cut points = {worst:.2e}")
open(f"{L.OUT}/t1d_checks.txt", "w").write("\n".join(lines) + "\n")
