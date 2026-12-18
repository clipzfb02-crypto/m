"""E8 Part 3, EXPLORATORY (added after H3c failed; not pre-registered, reported as such in Part C).

Why the cash-open windows break the prior range more than the variance clock predicts, when the 20-min endpoint
variance ratio (H3c) is ~1:
  RR = E[ln(H20/L20)^2] / E[sum of the 20 one-minute ln(H1/L1)^2]   (path range vs minute-level variance)
Under Brownian motion both numerator and denominator estimate 4 ln2 sigma^2 T, so RR = 1. RR > 1 means paths that
travel further within the window than their minute-level variance implies (a burst, then partial give-back), which
the breach outcome (a range event) sees but the endpoint VR does not.
Also: the share of windows whose 20-min range exceeds 2x the clock-implied sd, and the timing of the window extreme.
And the GC-repaired vs MGC cross-check on returns (the two files hold different contract months: a level offset).
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e8data as D  # noqa: E402
import e8_p3_drive as P3  # noqa: E402
from apexstats import moving_block_bootstrap_indices  # noqa: E402


def rr_rows(g, sym):
    h, l = g["high"], g["low"]
    lr2 = np.log(h / l) ** 2
    mod = g["mod"]
    n = len(h)
    pres = g["present"]
    pc = np.r_[0, np.cumsum(pres.astype(int))]
    cs = np.r_[0.0, np.cumsum(np.nan_to_num(lr2))]
    cand = np.flatnonzero((mod >= 480) & (mod <= 950) & (mod % 10 == 0))
    cand = cand[cand + 20 < n]
    cand = cand[(pc[cand + 20] - pc[cand]) == 20]
    H20 = np.array([np.max(h[s:s + 20]) for s in cand])
    L20 = np.array([np.min(l[s:s + 20]) for s in cand])
    num = np.log(H20 / L20) ** 2
    den = cs[cand + 20] - cs[cand]
    # where in the window is the extreme reached (minute of the later of argmax/argmin)
    first_ext = np.array([min(np.argmax(h[s:s + 20]), np.argmin(l[s:s + 20])) for s in cand])
    return pd.DataFrame({"sym": sym, "date": g["date"][cand], "s": mod[cand], "num": num, "den": den,
                         "first_ext": first_ext})


def rr_diff(V, cand_s, rest_fn, n_boot=2000, block=5):
    V = V.copy()
    V["c"] = V.s.isin(cand_s)
    V["r"] = rest_fn(V.s)
    days = np.array(sorted(V.date.unique()))
    di = {d: k for k, d in enumerate(days)}
    A = np.zeros((len(days), 4))
    for (d, c, r), sub in V.groupby(["date", "c", "r"]):
        if c:
            A[di[d], 0] += sub.num.sum()
            A[di[d], 1] += sub.den.sum()
        elif r:
            A[di[d], 2] += sub.num.sum()
            A[di[d], 3] += sub.den.sum()
    idx = moving_block_bootstrap_indices(len(days), block, n_boot, rng=0)
    B = A[idx].sum(1)
    diff = B[:, 0] / B[:, 1] - B[:, 2] / B[:, 3]
    return A[:, 0].sum() / A[:, 1].sum(), A[:, 2].sum() / A[:, 3].sum(), np.percentile(diff, [2.5, 97.5])


def bm_exit_prob(a, b, V, nterms=400):
    """P(zero-drift BM with variance V over the window exits the band (o - b, o + a)) - two-barrier series.
    a, b > 0 distances to the two edges, w = a + b; P(stay) = sum_{n odd} 4/(n pi) sin(n pi b / w) exp(-n^2 pi^2 V/(2 w^2))."""
    w = a + b
    x = b / w
    tau = V / (w ** 2)
    stay = np.zeros(len(a))
    for n in range(1, 2 * nterms, 2):
        term = 4.0 / (n * np.pi) * np.sin(n * np.pi * x) * np.exp(-(n * np.pi) ** 2 * tau / 2.0)
        stay += term
        if np.nanmax(np.abs(term)) < 1e-10:
            break
    # small tau: the series converges slowly; use the single-barrier image bound there (two one-sided terms)
    from scipy.stats import norm
    sb = np.minimum(1.0, 2 * norm.cdf(-a / np.sqrt(V)) + 2 * norm.cdf(-b / np.sqrt(V)))
    pe = np.clip(1.0 - stay, 0.0, 1.0)
    return np.where(tau < 0.02, sb, pe)


def two_sided(R, z_near, V, lab, P, subsets):
    """Refit the null with (i) the study's nearer-side z only, (ii) nearer + farther z, (iii) the exact BM exit prob."""
    z_far = R.far.values / np.sqrt(V)
    out = {}
    X1 = P3.design(R, z_near)
    X2 = np.c_[X1, P3.feats(z_far)[:, 1:]]
    a_up = R.far.values  # distances: we only know near/far, which side is which does not matter for BM
    pbm = bm_exit_prob(R.dist.values, R.far.values, V)
    lg = np.log(np.clip(pbm, 1e-6, 1 - 1e-6) / (1 - np.clip(pbm, 1e-6, 1 - 1e-6)))
    X3 = np.c_[np.ones(len(R)), lg, lg ** 2]
    if R.sym.nunique() > 1:
        X3 = np.c_[X3, pd.get_dummies(R.sym, drop_first=True).values.astype(float)]
    y = R.y.values.astype(float)
    for nm, X in (("near-only (study)", X1), ("near+far", X2), ("exact BM exit", X3)):
        w = P3.logit_fit(X, y)
        p = 1 / (1 + np.exp(-(X @ w)))
        RR = R.assign(p=p, res=y - p)
        cells = []
        for sl, msk in subsets:
            st = P3.cl_stat(RR, msk)
            cells.append(f"{sl} {st['resid']:+.2f} [{st['lo']:+.2f}, {st['hi']:+.2f}]")
        P(f"  {lab} | {nm:18s} | " + " | ".join(cells))
    P(f"  {lab} | raw BM exit prob (uncalibrated) at 09:20-09:40: mean p_BM {pbm[subsets[0][1].values].mean():.3f} "
      f"vs observed {y[subsets[0][1].values].mean():.3f}; rest-of-RTH p_BM {pbm[subsets[1][1].values].mean():.3f} "
      f"vs observed {y[subsets[1][1].values].mean():.3f}")
    zf = z_far[subsets[0][1].values]
    zr = z_far[subsets[1][1].values]
    P(f"  {lab} | median z_far at 09:20-09:40 {np.median(zf):.2f} vs rest {np.median(zr):.2f}; median z_near "
      f"{np.median(z_near[subsets[0][1].values]):.2f} vs {np.median(z_near[subsets[1][1].values]):.2f}")


def main():
    lines = []
    P = lambda s="": (print(s, flush=True), lines.append(s))  # noqa: E731
    rest = lambda s: (s >= 630) & (s <= 930)  # noqa: E731
    m1 = D.load_1m("NQL")
    g = P3.grid(m1)
    V = rr_rows(g, "NQL")
    V["year"] = pd.DatetimeIndex(V.date).year
    prof = V.groupby("s").apply(lambda x: x.num.sum() / x.den.sum())
    P("RR profile NQL all years: " + " ".join(f"{s // 60:02d}:{s % 60:02d}={v:.2f}" for s, v in prof.items()
                                              if s % 30 == 0 or s in (570, 580)))
    for yr in (2023, 2024, 2025):
        Vy = V[V.year == yr]
        c, r, ci = rr_diff(Vy, [570, 580], rest)
        cp, rp, cip = rr_diff(Vy, [510, 520], rest)
        P(f"RR NQL {yr}: RR(09:30,09:40)={c:.3f} rest={r:.3f} diff {c - r:+.3f} [{ci[0]:+.3f}, {ci[1]:+.3f}];"
          f" placebo RR(08:30,08:40)={cp:.3f} diff {cp - rp:+.3f} [{cip[0]:+.3f}, {cip[1]:+.3f}]")
    for s_ in [570, 580, 700, 800]:
        fe = V[V.s == s_].first_ext
        P(f"  start {s_ // 60:02d}:{s_ % 60:02d}: first window extreme in minute 0-4: {(fe <= 4).mean():.3f} "
          f"(uniform-ish BM ~0.33 for the earlier of max/min within 5 of 20 min)")
    for sym in ["ES", "NQ", "YM", "RTY", "CL"]:
        gg = P3.grid(D.load_1m(sym))
        Vs = rr_rows(gg, sym)
        c, r, ci = rr_diff(Vs, [570, 580], rest)
        extra = ""
        if sym == "CL":
            c2, r2, ci2 = rr_diff(Vs, [540, 550], rest)
            extra = f"; CL key open RR(09:00,09:10)={c2:.3f} diff {c2 - r2:+.3f} [{ci2[0]:+.3f}, {ci2[1]:+.3f}]"
        P(f"RR 2026 {sym}: RR(09:30,09:40)={c:.3f} rest={r:.3f} diff {c - r:+.3f} [{ci[0]:+.3f}, {ci[1]:+.3f}]{extra}")
    # two-sided specification check
    P("\nTwo-sided specification check (exploratory): cash-open residual under three nulls")
    R, x, lr2, lvl, di = P3.windows(g, "NQL")
    yr_of_min = pd.DatetimeIndex(g["date"]).year.values
    for yr in (2023, 2024, 2025):
        Ry = R[R.year == yr].copy().reset_index(drop=True)
        clk = P3.clock_insample(x, g["mod"], yr_of_min == yr)
        csum = np.r_[0.0, np.cumsum(np.tile(clk, 2))]
        Vw = Ry.lvl.values * (csum[Ry.s.values + 20] - csum[Ry.s.values]) * Ry.o.values ** 2 / P3.LN2x4
        zn = Ry.dist.values / np.sqrt(Vw)
        subs = [("09:20-09:40", (Ry.s >= 560) & (Ry.s <= 580)), ("rest 10:40-15:40", (Ry.s >= 640) & (Ry.s <= 940)),
                ("08:20-08:40", (Ry.s >= 500) & (Ry.s <= 520))]
        two_sided(Ry, zn, Vw, f"NQL {yr}", P, subs)
    RR_ = []
    for sym in ["ES", "NQ", "YM", "RTY", "CL", "GC"]:
        gg = P3.grid(D.load_1m(sym))
        Rs, xs, lr2s, lvls, dis = P3.windows(gg, sym)
        clk = P3.clock_insample(xs, gg["mod"], np.ones(len(xs), bool))
        csum = np.r_[0.0, np.cumsum(np.tile(clk, 2))]
        Rs["V"] = Rs.lvl.values * (csum[Rs.s.values + 20] - csum[Rs.s.values]) * Rs.o.values ** 2 / P3.LN2x4
        RR_.append(Rs)
    R6 = pd.concat(RR_, ignore_index=True)
    zn = R6.dist.values / np.sqrt(R6.V.values)
    idx4 = R6.sym.isin(["ES", "NQ", "YM", "RTY"])
    subs = [("idx 09:20-09:40", idx4 & (R6.s >= 560) & (R6.s <= 580)), ("idx rest", idx4 & (R6.s >= 640) & (R6.s <= 940)),
            ("CL 08:50-09:10", (R6.sym == "CL") & (R6.s >= 530) & (R6.s <= 550)),
            ("GC 08:10-08:30", (R6.sym == "GC") & (R6.s >= 490) & (R6.s <= 510))]
    two_sided(R6, zn, R6.V.values, "CME 2026", P, subs)
    # GC repaired vs MGC on returns
    gcr = D.load_1m("GC").set_index("ts_utc").close
    mgc = P3.load_ext(P3.EXT + "MGC_1min.csv", "MGC").set_index("ts_utc").close
    a = gcr.resample("5min").last()
    b = mgc.resample("5min").last()
    j = pd.concat([a, b], axis=1, join="inner").dropna()
    r = j.diff().dropna()
    P(f"GC-repaired vs MGC (overlap, 5-min): level offset median {(j.iloc[:, 0] - j.iloc[:, 1]).median():+.1f} pts "
      f"(contract-month spread), return corr {r.corr().iloc[0, 1]:.3f}, n={len(r)}")
    with open(os.path.join(D.OUT, "p3_explore.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
