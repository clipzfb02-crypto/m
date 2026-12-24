"""LD2 (agent 03): how does the engine's pool definition record ICT "relative equal" highs/lows?

Context. DOL §2 makes the first strict trade-through (high > P) end a pool's life, and DOL §3.3 merges a new point
candidate into a live one within 0.10*A at its CONFIRMATION bar (eqCount += 1 for an equal print; an "outer" print
shifts the price outward). A chart pivot at bar q is confirmed at q + 5. So when the right-hand pivot of a near-equal
pair is HIGHER than the live left-hand pool, bar q itself trades through the left pool (a first trade-through, a
sweep event) five bars before the right pivot could merge. The study lens ict_liq (§0 item 8a) reported this for DOL
v2 ("EQ merges are one-sided"); atlas 03 §2 row 10 repeats it. This check measures how often it happens, because
the Phase 6 research test LIQ-E3 (VALIDATION_PLAN §3.6 RT-2, "pool reach by eqCount") can only test the pairs the
engine counts. It is descriptive: it reads no outcome after the pair's own bars.

FROZEN BEFORE ANY OUTPUT WAS COMPUTED (2026-12-11, written with this file; nothing below was tuned after a run)
- Data: the six series of LD1 (NQL 5m, NQL 1h, ES 5m, GC 5m raw; BTC 1h and 15m 2020-01-01 to 2025-12-31).
- Pivots: p = 5, leftmost wins (DOL §3.1 T1), as LD1. Pools: inserted at q + 5, removed on the first strict
  trade-through (high > P for highs, low < P for lows), at most 200 live per side, chart swings only.
- A = Wilder ATR14. Pair tolerance tol = 0.10 * A at the right pivot's confirmation bar q + 5 (DOL §3.3 uses A_t at
  insertion). Pivots whose q + 5 is past the data or whose A is not finite are skipped.
- Pair: for a new pivot high at q with price x, the live buy-side pool j (live at the start of bar q) with the
  smallest abs(x - P_j) <= tol; ties go to the older pool. Mirror for lows. Classes:
  * EXACT: x == P_j (relative difference <= 1e-9): the engine merges (equal print, eqCount + 1);
  * INSIDE: the right print is inside the left pool (x < P_j for highs, x > P_j for lows): the engine merges;
  * BEYOND: the right print is beyond the left pool by <= tol: bar q trades through P_j first, so the engine records
    a first trade-through (sweep event) of j and later inserts the right pivot as a fresh pool (eqCount 0 unless it
    meets another live pool).
- Second measure: over every first trade-through of a chart-swing pool (bar t, pen = beyond-distance / A_{t-1}),
  the share that are "relative-equal pokes": bar t is itself a same-side pivot and the beyond-distance <= 0.10 *
  A_{t+5}. Reported over all trade-throughs and over the wick-probe depth pen < 0.33 (DOL §6.1 WP/SR boundary).
- Statements (decided now):
  * S1 "a material share of ICT relative-equal pairs enter the engine as a sweep plus a fresh pool, not as EQ" if
    the BEYOND share of pairs is >= 0.25 on >= 4 of 6 series;
  * S2 "relative-equal pokes are a non-trivial part of the shallow (WP-depth) trade-throughs" if their share of
    trade-throughs with pen < 0.33 is >= 0.10 on >= 4 of 6 series.
- Not engine-faithful in full: no registry/session/HTF/FVG sources, no 40-candidate cap, no merge of non-pair
  prints. It changes no engine decision and is not a Phase 6 test.

Run (from the repository root): python3 -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/ld2_relative_equal.py
Output: ld2_relative_equal.out.txt next to this file.
"""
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
PL = 5
CAP = 200
TOL = 0.10
WP = 0.33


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


def run(Hh, Ll, A):
    """Return pair classes and trade-through records for both sides (side +1 highs, -1 lows)."""
    n = len(Hh)
    ph, pl = pivots(Hh, Ll)
    pools = {1: [np.empty(0), np.empty(0, np.int64)], -1: [np.empty(0), np.empty(0, np.int64)]}  # price, insert bar
    pairs = {"EXACT": 0, "INSIDE": 0, "BEYOND": 0}
    beyond_gap = []
    n_piv = 0
    tt_pen, tt_poke = [], []
    for t in range(n):
        for side, isp, ext in ((1, ph, Hh), (-1, pl, Ll)):
            P, B = pools[side]
            # (a) pair classification for a pivot at q = t, against pools live at the start of bar t
            if isp[t] and t + PL < n and np.isfinite(A[t + PL]) and A[t + PL] > 0:
                n_piv += 1
                x = ext[t]
                if P.size:
                    gap = np.abs(x - P)
                    tol = TOL * A[t + PL]
                    m = gap <= tol
                    if m.any():
                        idx = np.flatnonzero(m)
                        best = idx[np.lexsort((B[idx], gap[idx]))[0]]
                        pj = P[best]
                        if abs(x - pj) <= 1e-9 * max(1.0, abs(pj)):
                            pairs["EXACT"] += 1
                        elif (x < pj) if side == 1 else (x > pj):
                            pairs["INSIDE"] += 1
                        else:
                            pairs["BEYOND"] += 1
                            beyond_gap.append(abs(x - pj) / A[t + PL])
            # (b) first trade-throughs on bar t
            if P.size:
                hit = (ext[t] > P) if side == 1 else (ext[t] < P)
                if hit.any():
                    a_prev = A[t - 1] if t >= 1 else np.nan
                    beyond = np.abs(ext[t] - P[hit])
                    if np.isfinite(a_prev) and a_prev > 0:
                        pen = beyond / a_prev
                        is_poke = np.zeros(beyond.size, bool)
                        if isp[t] and t + PL < n and np.isfinite(A[t + PL]) and A[t + PL] > 0:
                            is_poke = beyond <= TOL * A[t + PL]
                        tt_pen.append(pen)
                        tt_poke.append(is_poke)
                    P, B = P[~hit], B[~hit]
            # (c) insert the pivot confirmed on bar t
            q = t - PL
            if q >= 0 and isp[q]:
                P = np.r_[P, ext[q]]
                B = np.r_[B, q]
                if P.size > CAP:
                    P, B = P[-CAP:], B[-CAP:]
            pools[side] = [P, B]
    pen = np.concatenate(tt_pen) if tt_pen else np.empty(0)
    poke = np.concatenate(tt_poke) if tt_poke else np.empty(0, bool)
    return n_piv, pairs, np.array(beyond_gap), pen, poke


def main():
    lines = ["LD2 relative-equal pairs vs the engine's merge (agent 03). Frozen rule in the file header.", ""]
    s1, s2 = [], []
    tot = {"piv": 0, "EXACT": 0, "INSIDE": 0, "BEYOND": 0, "tt": 0, "poke": 0, "ttwp": 0, "pokewp": 0}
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
        n_piv, pairs, bg, pen, poke = run(Hh, Ll, A)
        npairs = sum(pairs.values())
        sh = {k: (v / npairs if npairs else np.nan) for k, v in pairs.items()}
        wp = pen < WP
        tt, nwp = pen.size, int(wp.sum())
        pk, pkwp = int(poke.sum()), int((poke & wp).sum())
        lines.append(f"-- {sym} {tf}: bars {len(df)}, pivots (both sides) {n_piv}, pairs within 0.10*A {npairs} "
                     f"({npairs / n_piv:.3f} of pivots)")
        lines.append(f"   EXACT {pairs['EXACT']} ({sh['EXACT']:.3f}) | INSIDE {pairs['INSIDE']} ({sh['INSIDE']:.3f}) | "
                     f"BEYOND {pairs['BEYOND']} ({sh['BEYOND']:.3f}) -> engine counts as EQ: "
                     f"{sh['EXACT'] + sh['INSIDE']:.3f}")
        if bg.size:
            lines.append(f"   BEYOND overshoot (ATR): median {np.median(bg):.3f}, q80 {np.quantile(bg, 0.8):.3f}")
        lines.append(f"   first trade-throughs {tt}; relative-equal pokes {pk} ({pk / tt:.3f}); with pen < 0.33: {nwp}, "
                     f"pokes {pkwp} ({pkwp / nwp:.3f})")
        s1.append(sh["BEYOND"] >= 0.25)
        s2.append(nwp > 0 and pkwp / nwp >= 0.10)
        lines.append(f"   S1 {'yes' if s1[-1] else 'no'} | S2 {'yes' if s2[-1] else 'no'}")
        lines.append("")
        tot["piv"] += n_piv
        for k in ("EXACT", "INSIDE", "BEYOND"):
            tot[k] += pairs[k]
        tot["tt"] += tt
        tot["poke"] += pk
        tot["ttwp"] += nwp
        tot["pokewp"] += pkwp
    npairs = tot["EXACT"] + tot["INSIDE"] + tot["BEYOND"]
    lines.append(f"POOLED (unweighted sum over the six series): pairs {npairs}; EXACT {tot['EXACT'] / npairs:.3f}, "
                 f"INSIDE {tot['INSIDE'] / npairs:.3f}, BEYOND {tot['BEYOND'] / npairs:.3f}; pokes {tot['poke'] / tot['tt']:.3f} "
                 f"of all first trade-throughs, {tot['pokewp'] / tot['ttwp']:.3f} of those with pen < 0.33")
    lines.append(f"VERDICT S1: {'material' if sum(s1) >= 4 else 'not material'} ({sum(s1)} of 6 series with BEYOND >= 0.25)")
    lines.append(f"VERDICT S2: {'non-trivial' if sum(s2) >= 4 else 'minor'} ({sum(s2)} of 6 series with poke share >= 0.10 "
                 f"at pen < 0.33)")
    txt = "\n".join(lines) + "\n"
    with open(os.path.join(HERE, "ld2_relative_equal.out.txt"), "w") as fh:
        fh.write(txt)
    print(txt)


if __name__ == "__main__":
    main()
