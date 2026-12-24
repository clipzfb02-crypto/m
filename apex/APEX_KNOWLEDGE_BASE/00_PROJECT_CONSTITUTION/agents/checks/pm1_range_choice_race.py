"""PM1 check for agent deliverable 04 (price-action methodologies): which dealing-range choice makes a
premium/discount reading an honest race probability?

Spec APEX_INFINITY Part III §6.3 asks to compare range choices (major swing, daily, session, confirmed structural,
rolling) and calls premium/discount "a reference to a selected range". E7 Q5 tested five ranges for DIRECTION
(0/5 OOS). KB08 §6 D (check I1) showed analytically that pos = (C - L)/(H - L) is the zero-drift probability that
the top is hit first only for an unbounded horizon; within H bars the race has three outcomes (MATH F-34).
This check measures, on real bars, for five range choices:
  * containment: share of bars whose close is strictly inside the range (where pos is defined);
  * width W in ATR14 and tau = (0.625^2 * H) / W^2 (the horizon in units of the range's diffusion time);
  * the three-outcome race from bar t with the range frozen at t: top first, bottom first, neither within H
    (a bar that touches both edges is a "tie" and is left out of the decided races);
  * calibration of two predictors of P(top first | decided): pos itself, and the F-34 decided value
    P_top/(P_top + P_bot) with sigma1 = 0.625 * ATR14_t per bar; and the F-34 P(neither) against the observed share.
Calibration is read as (i) calibration-in-the-large (mean observed - mean predicted; a drift shifts this) and
(ii) the linear calibration slope of the 0/1 outcome on the prediction (1 = calibrated geometry; > 1 means the
outcomes are more extreme than predicted, which is what a horizon-blind pos produces). Intervals: trading-day
cluster bootstrap, 300 replicates. No direction claim is tested; this is geometry only.
A closing diagnostic (in-sample, fitted on the outcomes, so not a test) rescales sigma1 per cell until the mean F-34
P(neither) equals the observed share, and reports the F-34 calibration slope at that scale; it asks whether the
F-34 slope's departure from 1 is a volatility-scale effect. It uses its own random stream (seed + 1).

Ranges (all knowable at the close of bar t):
  PIV5   last confirmed fractal swing high and swing low, p = 5, leftmost-wins (H_i > max of the p bars before,
         >= max of the p bars after), usable from bar i + p  ("confirmed structural range"; the v2 / E7 PD_F5 range)
  PIV10  the same with p = 10 ("major swing range")
  PD     prior complete trading day high and low ("daily range")
  SESS   current trading day's running high and low through bar t ("session range", developing)
  ROLL20 highest high and lowest low of bars t-19..t ("rolling range", Donchian 20)
Trading day: CME Globex day (ET date of ts + 6 h) for NQ; UTC date for BTC.

Data: apex/validation/data via apexdata.py (git-ignored; see apex/research/DATA_CATALOG.md). NQL = NQ 1-minute
2022-12-26..2025-12-11, back-adjusted (resampled by the loader); BTC = Bitstamp BTC/USD, restricted to
2016-01-01..2025-01-07 as in E2/E7.

Run:  cd apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks && python3 pm1_range_choice_race.py \
          > pm1_range_choice_race.out.txt
"""
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "../../../../validation/python")))
import apexdata as ad  # noqa: E402

S1 = 0.625
NMAX = 200
BOOT = 300
SEED = 20261211


# ---------------------------------------------------------------- F-34 two-barrier race (vectorised)
def p_top(x, L, T, s=S1):
    """P(top barrier L hit before 0 and by time T), start x in (0, L), per-step sd s (all in ATR)."""
    x = np.asarray(x, float)
    L = np.asarray(L, float)
    out = x / L
    n = np.arange(1, NMAX + 1, dtype=float)[:, None]
    term = 2.0 * (-1.0) ** (n + 1) / (n * math.pi) * np.sin(n * math.pi * x / L) * \
        np.exp(-(n * math.pi * s) ** 2 * T / (2.0 * L * L))
    out = out - term.sum(axis=0)
    return np.clip(out, 0.0, 1.0)


_erfc = np.vectorize(math.erfc)


def log_two_sided_tail(z):
    """log(2 * Phi(-z)) = log(erfc(z / sqrt 2)) for z > 0, with the Mills-ratio asymptote where erfc underflows."""
    z = np.asarray(z, float)
    v = _erfc(z / math.sqrt(2.0))
    with np.errstate(divide="ignore"):
        exact = np.log(v)
    asym = math.log(2.0) - 0.5 * z * z - np.log(z) - 0.5 * math.log(2.0 * math.pi)
    return np.where(v > 1e-300, exact, asym)


def race(pos, W, H, s=S1):
    """F-34 three-outcome race. When tau is so small that both hit probabilities fall below 1e-9 (the sine series
    then only carries rounding noise), the decided value uses the single-barrier (reflection) tails instead:
    P_top ~ 2 Phi(-(W - x) / (s sqrt H)), P_bot ~ 2 Phi(-x / (s sqrt H)), compared on the log scale."""
    x = pos * W
    up = p_top(x, W, H, s)
    dn = p_top(W - x, W, H, s)
    nei = np.clip(1.0 - up - dn, 0.0, 1.0)
    sd = s * math.sqrt(H)
    lt = log_two_sided_tail((W - x) / sd)
    lb = log_two_sided_tail(x / sd)
    small = (up + dn) < 1e-9
    with np.errstate(invalid="ignore", divide="ignore", over="ignore"):
        cond = np.where(small, 1.0 / (1.0 + np.exp(np.clip(lb - lt, -700, 700))), up / (up + dn))
    return up, dn, nei, cond, small


def unit_test():
    # KB08 I1 table: W = 8 ATR, pos = 0.25, H = 20 -> P(top) 0.031, P(bot) 0.474, P(neither) 0.494
    up, dn, nei, _, _ = race(np.array([0.25]), np.array([8.0]), 20)
    assert abs(up[0] - 0.031) < 0.001 and abs(dn[0] - 0.474) < 0.001 and abs(nei[0] - 0.494) < 0.001, (up, dn, nei)
    # unbounded limit: wide horizon -> pos
    up, dn, nei, c, _ = race(np.array([0.3]), np.array([2.0]), 400)
    assert abs(c[0] - 0.3) < 1e-6 and nei[0] < 1e-9
    # small-tau fallback agrees with the series where the series is still well resolved (W = 14 ATR, H = 20)
    pos = np.array([0.30, 0.45, 0.55, 0.70])
    up, dn, nei, c, _ = race(pos, np.full(4, 14.0), 20)
    x = pos * 14.0
    sd = S1 * math.sqrt(20)
    alt = 1.0 / (1.0 + np.exp(log_two_sided_tail(x / sd) - log_two_sided_tail((14.0 - x) / sd)))
    assert np.all(up + dn > 1e-6) and np.max(np.abs(alt - c)) < 0.01, (c, alt)


# ---------------------------------------------------------------- data and features
def atr14(h, l, c):
    pc = np.r_[np.nan, c[:-1]]
    tr = np.nanmax(np.vstack([h - l, np.abs(h - pc), np.abs(l - pc)]), axis=0)
    tr[0] = h[0] - l[0]
    a = np.full_like(tr, np.nan)
    a[13] = tr[:14].mean()
    for i in range(14, len(tr)):
        a[i] = (a[i - 1] * 13 + tr[i]) / 14
    return a


def last_confirmed_pivots(h, l, p):
    """Most recent confirmed swing high / low prices known at each bar close (fractal p, leftmost-wins)."""
    n = len(h)
    sh = np.full(n, np.nan)
    sl = np.full(n, np.nan)
    cur_h = np.nan
    cur_l = np.nan
    for t in range(n):
        i = t - p
        if i >= p:
            win_l = h[i - p:i]
            win_r = h[i + 1:i + p + 1]
            if h[i] > win_l.max() and h[i] >= win_r.max():
                cur_h = h[i]
            win_l = l[i - p:i]
            win_r = l[i + 1:i + p + 1]
            if l[i] < win_l.min() and l[i] <= win_r.min():
                cur_l = l[i]
        sh[t] = cur_h
        sl[t] = cur_l
    return sh, sl


def day_ranges(day, h, l):
    """Prior complete trading day H/L and current trading day running H/L through t."""
    n = len(h)
    pdh = np.full(n, np.nan)
    pdl = np.full(n, np.nan)
    sh = np.full(n, np.nan)
    sl = np.full(n, np.nan)
    prev_h = prev_l = np.nan
    run_h = run_l = np.nan
    for t in range(n):
        if t == 0 or day[t] != day[t - 1]:
            if t > 0:
                prev_h, prev_l = run_h, run_l
            run_h, run_l = h[t], l[t]
        else:
            run_h = max(run_h, h[t])
            run_l = min(run_l, l[t])
        pdh[t], pdl[t] = prev_h, prev_l
        sh[t], sl[t] = run_h, run_l
    return (pdh, pdl), (sh, sl)


def rolling(h, l, w=20):
    n = len(h)
    top = np.full(n, np.nan)
    bot = np.full(n, np.nan)
    for t in range(w - 1, n):
        top[t] = h[t - w + 1:t + 1].max()
        bot[t] = l[t - w + 1:t + 1].min()
    return top, bot


def outcomes(h, l, top, bot, idx, H):
    """For bars idx with a frozen [bot, top]: +1 top first, -1 bottom first, 0 neither, 2 tie, -9 not enough bars."""
    n = len(h)
    res = np.full(len(idx), -9, dtype=np.int8)
    alive = np.ones(len(idx), bool)
    ok = idx + H < n
    res[ok] = 0
    alive &= ok
    T = top[idx]
    B = bot[idx]
    for k in range(1, H + 1):
        j = np.minimum(idx + k, n - 1)
        ht = alive & (h[j] >= T)
        hb = alive & (l[j] <= B)
        both = ht & hb
        res[both] = 2
        res[ht & ~hb] = 1
        res[hb & ~ht] = -1
        alive &= ~(ht | hb)
    return res


# ---------------------------------------------------------------- statistics
def cluster_boot(cl, y, xpos, xf, rng):
    """Bootstrap over clusters: CITL (mean y - mean x) and linear slope of y on x, for x = pos and x = F-34."""
    u, inv = np.unique(cl, return_inverse=True)
    k = len(u)

    def sums(x):
        return (np.bincount(inv, minlength=k).astype(float),
                np.bincount(inv, x, minlength=k), np.bincount(inv, y, minlength=k),
                np.bincount(inv, x * x, minlength=k), np.bincount(inv, x * y, minlength=k))

    S = {"pos": sums(xpos), "f34": sums(xf)}

    def stat(w, s):
        n, sx, sy, sxx, sxy = (w @ a for a in s)
        citl = (sy - sx) / n
        slope = (sxy - sx * sy / n) / (sxx - sx * sx / n)
        return citl, slope

    point = {key: stat(np.ones(k), s) for key, s in S.items()}
    reps = {key: [] for key in S}
    for _ in range(BOOT):
        w = rng.multinomial(k, np.full(k, 1.0 / k)).astype(float)
        for key, s in S.items():
            reps[key].append(stat(w, s))
    out = {}
    for key in S:
        r = np.array(reps[key])
        lo = np.percentile(r, 2.5, axis=0)
        hi = np.percentile(r, 97.5, axis=0)
        out[key] = (point[key], lo, hi)
    return out


def fit_scale(pos, W, H, target_neither):
    """Diagnostic only (fitted on the outcomes): the factor c on sigma1 at which the mean F-34 P(neither) equals the
    observed share of undecided races. Bisection on log c in [0.25, 4]."""
    lo, hi = math.log(0.25), math.log(4.0)
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        nei = race(pos, W, H, S1 * math.exp(mid))[2].mean()
        if nei > target_neither:   # too many undecided -> sigma too small
            lo = mid
        else:
            hi = mid
    return math.exp(0.5 * (lo + hi))


def run(name, df, tz_day, step, Hs, rng, diag, diag_rng):
    h = df["high"].to_numpy(float)
    l = df["low"].to_numpy(float)
    c = df["close"].to_numpy(float)
    a = atr14(h, l, c)
    ts = df["ts"]
    if tz_day == "CME":
        day = (ts.dt.tz_convert("America/New_York") + np.timedelta64(6, "h")).dt.date.to_numpy()
    else:
        day = ts.dt.date.to_numpy()
    ranges = {}
    ranges["PIV5"] = last_confirmed_pivots(h, l, 5)  # (swing high, swing low) = (top, bottom)
    ranges["PIV10"] = last_confirmed_pivots(h, l, 10)
    (pdh, pdl), (sh, sl) = day_ranges(day, h, l)
    ranges["PD"] = (pdh, pdl)
    ranges["SESS"] = (sh, sl)
    ranges["ROLL20"] = rolling(h, l, 20)
    base = np.arange(30, len(c), step)
    base = base[np.isfinite(a[base]) & (a[base] > 0)]
    print(f"\n=== {name}: {len(c):,} bars, {str(ts.iloc[0])[:10]} .. {str(ts.iloc[-1])[:10]}, sampled every {step} bar(s)")
    print("range  H    n_def    inside  medW/A  med_tau  tau<0.4  neither obs/F34   tie   n_dec    "
          "CITL pos [95%]           slope pos [95%]          CITL F34 [95%]           slope F34 [95%]          Brier pos/F34")
    for rname, (top, bot) in ranges.items():
        top_b, bot_b = top[base], bot[base]
        dfd = np.isfinite(top_b) & np.isfinite(bot_b) & (top_b > bot_b)
        inside = dfd & (c[base] > bot_b) & (c[base] < top_b)
        idx = base[inside]
        W = (top[idx] - bot[idx]) / a[idx]
        pos = (c[idx] - bot[idx]) / (top[idx] - bot[idx])
        for H in Hs:
            res = outcomes(h, l, top, bot, idx, H)
            good = res != -9
            up, dn, nei, cond, small = race(pos[good], W[good], H)
            r = res[good]
            tau = S1 * S1 * H / (W[good] ** 2)
            dec = (r == 1) | (r == -1)
            y = (r[dec] == 1).astype(float)
            bt = cluster_boot(day[idx][good][dec], y, pos[good][dec], cond[dec], rng)
            bpos = np.mean((pos[good][dec] - y) ** 2)
            bf = np.mean((cond[dec] - y) ** 2)
            (cp, sp), lop, hip = bt["pos"]
            (cf, sf), lof, hif = bt["f34"]
            print(f"{rname:<6} {H:<4} {dfd.sum():>7,} {inside.sum() / max(dfd.sum(), 1):>7.3f} {np.median(W):>7.2f} "
                  f"{np.median(tau):>8.3f} {np.mean(tau < 0.4):>7.3f}  {np.mean(r == 0):.3f}/{np.mean(nei):.3f}    "
                  f"{np.mean(r == 2):.3f} {dec.sum():>7,}  "
                  f"{cp:+.3f} [{lop[0]:+.3f},{hip[0]:+.3f}]   {sp:.3f} [{lop[1]:.3f},{hip[1]:.3f}]   "
                  f"{cf:+.3f} [{lof[0]:+.3f},{hif[0]:+.3f}]   {sf:.3f} [{lof[1]:.3f},{hif[1]:.3f}]   "
                  f"{bpos:.4f}/{bf:.4f}  small-tau fallback {np.mean(small[dec]):.3f}")
            cs = fit_scale(pos[good], W[good], H, np.mean(r == 0))
            cond_c = race(pos[good], W[good], H, S1 * cs)[3]
            bc = cluster_boot(day[idx][good][dec], y, pos[good][dec], cond_c[dec], diag_rng)
            (_, sc), loc, hic = bc["f34"]
            diag.append((name, rname, H, np.mean(r == 0) - np.mean(nei), sf, cs, sc, loc[1], hic[1]))


def main():
    unit_test()
    rng = np.random.default_rng(SEED)
    diag = []
    diag_rng = np.random.default_rng(SEED + 1)  # separate stream: the main table does not depend on the diagnostic
    print("PM1 range-choice race check. sigma1 = 0.625 ATR14 per bar (MATH F-28/F-34); CITL = mean(obs) - mean(pred)"
          " over decided races; slope = OLS slope of the 0/1 outcome on the prediction; Brier on decided races.")
    nq1h = ad.load("NQL", "1h")
    run("NQL 1h", nq1h, "CME", 1, (20, 60), rng, diag, diag_rng)
    nq5 = ad.load("NQL", "5m")
    run("NQL 5m", nq5, "CME", 3, (20, 60), rng, diag, diag_rng)
    btc = ad.load("BTC", "1h")
    lo, hi = pd.Timestamp("2016-01-01", tz="UTC"), pd.Timestamp("2025-01-08", tz="UTC")
    btc = btc[(btc["ts"] >= lo) & (btc["ts"] < hi)].reset_index(drop=True)
    run("BTC 1h", btc, "UTC", 1, (20, 60), rng, diag, diag_rng)
    print("\n=== Diagnostic (in-sample, fitted on outcomes): is the F-34 slope's departure from 1 a sigma1 scale effect?")
    print("c = factor on sigma1 that matches the observed P(neither); slope F34(c) = calibration slope with that sigma.")
    print("dataset  range  H    neither obs-F34   slope F34(0.625)   c       slope F34(c) [95%]")
    for (nm, rn, H, gap, sf, c, sc, lo, hi) in diag:
        print(f"{nm:<7} {rn:<6} {H:<4} {gap:+.3f}            {sf:.3f}              {c:.3f}   {sc:.3f} [{lo:.3f},{hi:.3f}]")
    g = np.array([d[3] for d in diag])
    dv = np.array([d[4] - 1.0 for d in diag])
    dc = np.array([d[6] - 1.0 for d in diag])
    print(f"corr(neither obs-F34, slope F34(0.625) - 1) over {len(diag)} cells: {np.corrcoef(g, dv)[0, 1]:+.2f}")
    print(f"median |slope - 1|: F34(0.625) {np.median(np.abs(dv)):.3f}; F34(c) {np.median(np.abs(dc)):.3f}; "
          f"cells with the F34(c) slope CI excluding 1: {sum(1 for d in diag if d[7] > 1 or d[8] < 1)} of {len(diag)}")


if __name__ == "__main__":
    main()
