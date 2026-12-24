"""MS1b (agent 02): the MS1 matched burst ratio split by how the sweep bar closed. Descriptive only.

Question. The engine's lifecycle (M06) separates a trade-through that closes beyond the level (state 7b "swept":
high > P and close > P) from one that closes back inside (state 8 "rejected": high > P and close <= P). MS1 pooled
both. Does either kind keep a burst after matching on the bar's own range?

Definitions (written before the run; no decision rule, nothing tuned after it)
- Sweep bars, outcome E_t(K), controls rr and x, cells and the week-block bootstrap: exactly as MS1
  (ms1_burst_specificity.py, imported).
- A sweep bar is "closed-through" if, for at least one pool it trades through, the close is beyond that pool's level
  (C > P for a high pool, C < P for a low pool); otherwise it is "closed-back" (every swept pool closed back inside).
  This is a bar-level approximation of M06 7b vs 8: MS1's pools are pivot-5 highs and lows only, not the engine's
  40-candidate pool, and a bar that trades through pools on both sides is classed by the rule above.
- R2 for each group against the same reference (non-sweep bars, rr decile x x decile), K in {3, 10, 30}.

Run (from the repository root): python3 -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/ms1b_burst_by_close.py
Output: ms1b_burst_by_close.out.txt next to this file.
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ms1_burst_specificity as ms1  # noqa: E402  (its main() is guarded)

ad = ms1.ad


def sweep_bars_by_close(H, L, C, pl=5, cap=200):
    n = len(H)
    live = []
    sw = np.zeros(n, bool)
    through = np.zeros(n, bool)
    for t in range(n):
        h, l, c = H[t], L[t], C[t]
        keep = []
        hit = False
        thr = False
        for (hi, px) in live:
            if hi and h > px:
                hit = True
                thr = thr or (c > px)
            elif (not hi) and l < px:
                hit = True
                thr = thr or (c < px)
            else:
                keep.append((hi, px))
        sw[t] = hit
        through[t] = hit and thr
        live = keep[-cap:]
        q = t - pl
        if q - pl >= 0:
            if H[q] == H[q - pl:t + 1].max() and H[q] > H[q - pl:q].max():
                live.append((True, H[q]))
            if L[q] == L[q - pl:t + 1].min() and L[q] < L[q - pl:q].min():
                live.append((False, L[q]))
    return sw, through


def main():
    lines = ["MS1b burst by close (agent 02). Descriptive; definitions in the file header.", ""]
    for sym, tf, start, end in ms1.SETS:
        df = ad.load(sym, tf)
        if start:
            t0 = pd.Timestamp(start, tz="UTC").value // 10**6
            t1 = pd.Timestamp(end, tz="UTC").value // 10**6
            df = df[(df.time >= t0) & (df.time < t1)].reset_index(drop=True)
        H = df.high.to_numpy(float)
        L = df.low.to_numpy(float)
        C = df.close.to_numpy(float)
        tr = ms1.true_range(H, L, C)
        A = ms1.wilder(tr, 14)
        rr = ms1.wilder(tr, 5) / ms1.wilder(tr, 50)
        x = tr / np.r_[np.nan, A[:-1]]
        sw, thr = sweep_bars_by_close(H, L, C)
        back = sw & ~thr
        week = (df.time.to_numpy() // (7 * 86400 * 1000)).astype(np.int64)
        base_ok = np.isfinite(rr) & np.isfinite(x) & np.isfinite(A) & (A > 0)
        cell2 = ms1.deciles(rr, base_ok) * 10 + ms1.deciles(x, base_ok)
        n_sw = int((sw & base_ok).sum())
        n_thr = int((thr & base_ok).sum())
        lines.append(f"== {sym} {tf}: sweep bars {n_sw}; closed-through {n_thr} ({n_thr / max(1, n_sw):.1%}), "
                     f"closed-back {n_sw - n_thr}; median x closed-through {np.median(x[thr & base_ok]):.2f}, "
                     f"closed-back {np.median(x[back & base_ok]):.2f}")
        for K in ms1.KS:
            E = ms1.fwd_range(H, L, A, K)
            ok = base_ok & np.isfinite(E)
            ref = ok & ~sw
            parts = []
            for name, grp in (("closed-through", thr), ("closed-back", back)):
                r, ci, n = ms1.matched_ratio(E, grp, cell2, ok, week, ref_mask=ref)
                parts.append(f"{name} R2 {r:.3f} [{ci[0]:.3f}, {ci[1]:.3f}] n {n}")
            lines.append(f"  K={K:2d}: " + " | ".join(parts))
        lines.append("")
    out = "\n".join(lines)
    print(out)
    with open(os.path.join(HERE, "ms1b_burst_by_close.out.txt"), "w") as f:
        f.write(out + "\n")


if __name__ == "__main__":
    main()
