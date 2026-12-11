"""X1: how much does the same-bar "stop first" convention move a bracket ledger?

Question. The O7 ledger (ARCH 12.8, MATH F-63) resolves a bar on which both the stop and the
target trade as "stop first". Atlas 16 recommends the shortest-path rule (bull bar O-L-H-C,
bear bar O-H-L-C). Neither document measured how often the case arises at O7's geometry
or what each convention does to mean gross R. This check measures it against 1-minute truth.

Design (descriptive, not a pre-registered test):
- data: NQL (NQ continuous, back-adjusted) 2022-12 -> 2025-12; chart TFs 5m, 15m, 1h;
  the 1-minute file resolves ambiguous chart bars;
- decision bars every STEP chart bars from bar 100; direction from a fixed-seed RNG;
- levels frozen at the decision close C_t: T = C_t + s*a*A_t, I = C_t - s*b*A_t (tick-rounded),
  A_t = Wilder ATR14 of the chart TF; R unit S = abs(C_t - I);
- entry at O_{t+1}; an open at or beyond T or I is an invalid fill (skipped, counted);
- exits as O7: stop by touch (filled at I), target by one-tick trade-through (filled at T),
  gap through either at the open (bars after the entry bar only), time exit at the close of
  entry bar + H - 1;
- on a chart bar where both trade (and no gap), three resolutions:
  SF  stop first (O7);
  SP  shortest path (atlas 16; a doji counts as stop first);
  M1  1-minute truth: walk the 1m bars inside the chart bar with the same touch rules;
      if both trade inside one 1m bar, that 1m bar is resolved by shortest path and counted.
- gross R only: costs are identical across the three rules.

Run: python3 -I apex/APEX_KNOWLEDGE_BASE/22_EXECUTION/checks/x1_same_bar_rule.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "validation", "python"))
import apexdata as ad  # noqa: E402

TICK = 0.25
STEP = 10
SEED = 20261211
GEOMS = [("a2.0_b1.9_H60", 2.0, 1.9, 60), ("a1.0_b1.0_H20", 1.0, 1.0, 20)]
TF_MIN = {"5m": 5, "15m": 15, "1h": 60}


def wilder_atr(h, l, c, n=14):
    tr = np.empty_like(c)
    tr[0] = h[0] - l[0]
    tr[1:] = np.maximum(h[1:], c[:-1]) - np.minimum(l[1:], c[:-1])
    tr[1:] = np.maximum(tr[1:], h[1:] - l[1:])
    a = np.full_like(c, np.nan)
    a[n - 1] = tr[:n].mean()
    for i in range(n, len(c)):
        a[i] = (a[i - 1] * (n - 1) + tr[i]) / n
    return a


def rnd(x):
    return np.round(x / TICK) * TICK


def shortest_path_stop_first(o, c, s):
    """True if the shortest-path rule visits the stop side first.
    Bull bar O-L-H-C visits the low first; bear bar O-H-L-C the high first."""
    if c > o:
        low_first = True
    elif c < o:
        low_first = False
    else:
        return True  # doji: conservative
    # BUY (s=+1): stop is the low side. SELL: stop is the high side.
    return low_first if s > 0 else not low_first


def resolve_1m(m1, t0, t1, s, T, I):
    """Walk 1m bars with time in [t0, t1). Returns ('stop'|'target'|'none', tie_flag)."""
    tm, o, h, l, c = m1
    i0 = np.searchsorted(tm, t0, side="left")
    i1 = np.searchsorted(tm, t1, side="left")
    for k in range(i0, i1):
        if s > 0:
            hit_stop = l[k] <= I
            hit_tgt = h[k] >= T + TICK
        else:
            hit_stop = h[k] >= I
            hit_tgt = l[k] <= T - TICK
        if hit_stop and hit_tgt:
            return ("stop" if shortest_path_stop_first(o[k], c[k], s) else "target"), True
        if hit_stop:
            return "stop", False
        if hit_tgt:
            return "target", False
    return "none", False


def run(tf, m1, rng_seed):
    df = ad.load("NQL", tf)
    tm = df.time.to_numpy()
    o, h, l, c = (df[k].to_numpy(dtype=float) for k in ("open", "high", "low", "close"))
    A = wilder_atr(h, l, c)
    dt = TF_MIN[tf] * 60_000
    out = {}
    for name, a, b, H in GEOMS:
        rng = np.random.default_rng(rng_seed)
        rec = {"SF": [], "SP": [], "M1": []}
        n_amb = n_invalid = n_tie1m = n_none1m = 0
        n_trades = 0
        for t in range(100, len(c) - H - 2, STEP):
            if not np.isfinite(A[t]) or A[t] <= 0:
                continue
            s = 1 if rng.random() < 0.5 else -1
            T = rnd(c[t] + s * a * A[t])
            I = rnd(c[t] - s * b * A[t])
            S = abs(c[t] - I)
            if S <= 0:
                continue
            e = o[t + 1]
            if (s > 0 and (e >= T or e <= I)) or (s < 0 and (e <= T or e >= I)):
                n_invalid += 1
                continue
            n_trades += 1
            res = None  # (exit_SF, exit_SP, exit_M1)
            for j in range(t + 1, t + 1 + H):
                if j > t + 1:  # gap exits only after the entry bar
                    if (s > 0 and o[j] <= I) or (s < 0 and o[j] >= I):
                        res = (o[j],) * 3
                        break
                    if (s > 0 and o[j] >= T) or (s < 0 and o[j] <= T):
                        res = (o[j],) * 3
                        break
                if s > 0:
                    hit_stop = l[j] <= I
                    hit_tgt = h[j] >= T + TICK
                else:
                    hit_stop = h[j] >= I
                    hit_tgt = l[j] <= T - TICK
                if hit_stop and hit_tgt:
                    n_amb += 1
                    x_sf = I
                    x_sp = I if shortest_path_stop_first(o[j], c[j], s) else T
                    who, tie = resolve_1m(m1, tm[j], tm[j] + dt, s, T, I)
                    if tie:
                        n_tie1m += 1
                    if who == "none":  # 1m file does not cover the bar; fall back to SF
                        n_none1m += 1
                        x_m1 = I
                    else:
                        x_m1 = I if who == "stop" else T
                    res = (x_sf, x_sp, x_m1)
                    break
                if hit_stop:
                    res = (I,) * 3
                    break
                if hit_tgt:
                    res = (T,) * 3
                    break
            if res is None:
                res = (c[t + H],) * 3
            for key, x in zip(("SF", "SP", "M1"), res):
                rec[key].append(s * (x - e) / S)
        r = {k: np.asarray(v) for k, v in rec.items()}
        out[name] = dict(n=n_trades, invalid=n_invalid, amb=n_amb, tie1m=n_tie1m,
                         none1m=n_none1m,
                         mean={k: float(v.mean()) for k, v in r.items()},
                         win={k: float((v > 0).mean()) for k, v in r.items()},
                         d_sf=r["SF"] - r["M1"], d_sp=r["SP"] - r["M1"])
    return out


def main():
    df1 = ad.load("NQL", "1m")
    m1 = (df1.time.to_numpy(),) + tuple(df1[k].to_numpy(dtype=float)
                                         for k in ("open", "high", "low", "close"))
    print("X1 same-bar rule check, NQL 2022-12 -> 2025-12, STEP", STEP, "seed", SEED)
    print("tf | geometry | n trades | invalid fills | ambiguous bars (share) | 1m ties | "
          "mean R SF / SP / M1 | win SF / SP / M1 | mean(SF-M1) | mean(SP-M1) | "
          "outcome flips SF vs M1 / SP vs M1")
    for tf in ("5m", "15m", "1h"):
        res = run(tf, m1, SEED)
        for name, d in res.items():
            n = d["n"]
            flips_sf = int((np.abs(d["d_sf"]) > 1e-12).sum())
            flips_sp = int((np.abs(d["d_sp"]) > 1e-12).sum())
            print(f"{tf} | {name} | {n} | {d['invalid']} | {d['amb']} ({d['amb'] / n:.4f}) | "
                  f"{d['tie1m']} (uncovered {d['none1m']}) | "
                  f"{d['mean']['SF']:+.4f} / {d['mean']['SP']:+.4f} / {d['mean']['M1']:+.4f} | "
                  f"{d['win']['SF']:.4f} / {d['win']['SP']:.4f} / {d['win']['M1']:.4f} | "
                  f"{d['d_sf'].mean():+.4f} | {d['d_sp'].mean():+.4f} | "
                  f"{flips_sf} ({flips_sf / n:.4f}) / {flips_sp} ({flips_sp / n:.4f})")


if __name__ == "__main__":
    main()
