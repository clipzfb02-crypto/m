"""A1 check for KB 05 (auction theory): are Dalton day types and initial-balance (IB) statistics more than the
geometry of the day's volatility path?

Atlas 07 (R3b-T2) reports day types at the close on NQ RTH 2022-25 (n 719): normal variation 54.5%, neutral 22.3%,
trend 13.1%, large extension without an extreme close 7.8%, non-trend 2.4%; and IB breaks on 96-98% of days
(tradingstats via the study). It argues from Brownian range logic that a one-hour sample is almost always exceeded.
No baseline for the day-type frequencies exists in the project. This check builds one.

Null (sign flip, the E7 convention): every RTH minute bar, together with the gap from the previous close, is mirrored
about its open with probability 1/2, independently. This keeps each minute's absolute moves, so the intraday
volatility clock (the U shape, news minutes, the day's volatility level) is kept exactly, and removes direction and
any serial dependence of signs. 200 replications.

Data: NQ 1-minute, 2022-12-26 .. 2025-12-11, ET wall clock, close-labelled (shifted -1 min to bar-open time, as
E9 / E12 / R3b do). Repository copy: apex/validation/data/raw/nq-es-trader-5k-payout/data/Dataset_NQ_1min_2022_2025.csv
(the file R3b-T2 read from the scratchpad; same name and row count). RTH = bars opening 09:30-15:59; a session needs
>= 380 bars and a bar at 09:30 (R3b's rule). IB = bars opening 09:30-10:29.

Day types at the close (atlas 07, "Trend-day behaviour and day types"): e+ = max(0, H - IBH), e- = max(0, IBL - L);
non-trend if both 0; neutral if both > 0; else one-sided with extension x = max(e+, e-): normal variation if
x <= IBR; trend if x > IBR and the close lies within 20% of the day's range of the extended extreme; otherwise
"large extension, no extreme close".

Run:  python3 -I a1_daytype_signflip_null.py [path/to/Dataset_NQ_1min_2022_2025.csv]
"""
import os
import sys
import numpy as np
import pandas as pd

SEED = 20261211
REPS = 200
HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT = os.path.normpath(os.path.join(HERE, "..", "..", "..", "validation", "data", "raw",
                                        "nq-es-trader-5k-payout", "data", "Dataset_NQ_1min_2022_2025.csv"))
TYPES = ["normal variation", "neutral", "trend", "large ext, no extreme close", "non-trend"]


def load(path):
    d = pd.read_csv(path)
    ts = pd.to_datetime(d["timestamp ET"], format="%m/%d/%Y %H:%M") - pd.Timedelta(minutes=1)
    m = ts.dt.hour * 60 + ts.dt.minute
    d = d.assign(ts=ts, m=m - 570, day=ts.dt.date)
    r = d[(d["m"] >= 0) & (d["m"] < 390)]
    sess = []
    for _, g in r.groupby("day", sort=True):
        if len(g) >= 380 and g["m"].iloc[0] == 0:
            sess.append(g.sort_values("m"))
    n = len(sess)
    O = np.full((n, 390), np.nan)
    H, L, C = O.copy(), O.copy(), O.copy()
    for i, g in enumerate(sess):
        k = len(g)
        O[i, :k] = g["open"].values
        H[i, :k] = g["high"].values
        L[i, :k] = g["low"].values
        C[i, :k] = g["close"].values
    return O, H, L, C


def day_types(O, H, L, C):
    ib = slice(0, 60)
    ibh = np.nanmax(H[:, ib], axis=1)
    ibl = np.nanmin(L[:, ib], axis=1)
    ibr = ibh - ibl
    hd = np.nanmax(H, axis=1)
    ld = np.nanmin(L, axis=1)
    last = np.array([row[~np.isnan(row)][-1] for row in C])
    ep = np.maximum(0.0, hd - ibh)
    em = np.maximum(0.0, ibl - ld)
    rng = hd - ld
    t = np.full(len(O), 4)                      # non-trend
    neutral = (ep > 0) & (em > 0)
    one = (ep > 0) ^ (em > 0)
    x = np.maximum(ep, em)
    up = ep > 0
    near = np.where(up, hd - last <= 0.2 * rng, last - ld <= 0.2 * rng)
    t[neutral] = 1
    t[one & (x <= ibr)] = 0
    t[one & (x > ibr) & near] = 2
    t[one & (x > ibr) & ~near] = 3
    stats = {
        "types": np.bincount(t, minlength=5) / len(t),
        "any IB break": np.mean((ep > 0) | (em > 0)),
        "both IB sides": np.mean(neutral),
        "median extension / IBR (broken days)": np.median((x / ibr)[(ep > 0) | (em > 0)]),
        "close in top/bottom 20% of range": np.mean((hd - last <= 0.2 * rng) | (last - ld <= 0.2 * rng)),
        "IB share of day range (median)": np.median(ibr / rng),
    }
    return stats


def mirror(O, H, L, C, s):
    prevc = np.concatenate([O[:, :1], C[:, :-1]], axis=1)
    g = O - prevc
    g[:, 0] = 0.0
    c, h, l_ = C - O, H - O, O - L
    gs = np.where(np.isnan(g), 0.0, s * g)
    cs = np.where(np.isnan(c), 0.0, s * c)
    O2 = O[:, :1] + np.cumsum(gs, axis=1) + np.concatenate([np.zeros((len(O), 1)), np.cumsum(cs, axis=1)[:, :-1]], axis=1)
    O2 = np.where(np.isnan(O), np.nan, O2)
    C2 = O2 + s * c
    H2 = O2 + np.where(s > 0, h, l_)
    L2 = O2 - np.where(s > 0, l_, h)
    return O2, H2, L2, C2


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT
    O, H, L, C = load(path)
    print("A1 check, KB 05. File:", os.path.basename(path), "| RTH sessions (>= 380 bars, 09:30 bar):", len(O))
    obs = day_types(O, H, L, C)
    rng = np.random.default_rng(SEED)
    null = []
    for _ in range(REPS):
        s = rng.choice([-1.0, 1.0], size=O.shape)
        null.append(day_types(*mirror(O, H, L, C, s)))
    print(f"Null: sign flip of each minute (with its gap), {REPS} replications, seed {SEED}.\n")
    print(f"{'day type at the close':>32} {'observed':>9} {'null mean':>10} {'null 95% band':>16} {'obs - null (pp)':>16} "
          f"{'p (2-sided)':>12}")
    T = np.array([n["types"] for n in null])
    for j, name in enumerate(TYPES):
        lo, hi = np.percentile(T[:, j], [2.5, 97.5])
        dev = abs(T[:, j] - T[:, j].mean())
        pv = (1 + np.sum(dev >= abs(obs['types'][j] - T[:, j].mean()))) / (REPS + 1)
        print(f"{name:>32} {obs['types'][j]:>9.3f} {T[:, j].mean():>10.3f} {f'[{lo:.3f}, {hi:.3f}]':>16} "
              f"{100 * (obs['types'][j] - T[:, j].mean()):>16.1f} {pv:>12.3f}")
    print()
    for key in ["any IB break", "both IB sides", "median extension / IBR (broken days)",
                "close in top/bottom 20% of range", "IB share of day range (median)"]:
        v = np.array([n[key] for n in null])
        lo, hi = np.percentile(v, [2.5, 97.5])
        print(f"{key:>40} observed {obs[key]:.3f} | null {v.mean():.3f} [{lo:.3f}, {hi:.3f}]")
    print("\nThe null band is the spread of the day-type frequency over sign-flipped copies of the same sessions, i.e.")
    print("its sampling distribution under 'no directional dependence'. p = share of replications at least as far")
    print("from the null mean as the observed value (+1 smoothing); 5 categories, no multiplicity correction.")


if __name__ == "__main__":
    main()
