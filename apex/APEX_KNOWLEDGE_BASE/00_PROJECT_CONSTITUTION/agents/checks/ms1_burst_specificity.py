"""MS1 (agent 02): is the post-sweep volatility burst specific to sweeps, or a large-bar effect?

Context. Study orderflow_micro B10 (`burst_vs_vol.py`) found that after a pivot pool is traded through, the next
K bars range more than bars with the same ATR5/ATR50 decile: x1.15-1.23 at K = 3 on six intraday series. Atlas 02
§3.15 turned this into an INCLUDE-CORE volatility factor sigma_eff (M09 -> M17/M20/M21). The architecture did not
build it (EVIDENCE_LEDGER row 75: OPTIONAL-OFF pending LIQ-E11) and has a different object, the shock flag
TR_t >= 3*A_{t-1} (REG VOL-05, MATH F-20). KB03 §11 G and §15 item 2 leave open whether the burst is specific to
sweeps or is a property of any large-range bar, because B10 matched on ATR5/ATR50 but not on the sweep bar's own
range. A sweep bar must extend beyond a prior extreme, so it is on average a large bar, and large bars are followed by
large bars (volatility clustering).

FROZEN BEFORE ANY OUTCOME WAS COMPUTED (2026-12-11, written with this file; nothing below was tuned after a run)
- Data: NQL 5m (2022-12 -> 2025-12), NQL 1h, ES 5m and GC 5m (2026 quarter), BTC 1h and BTC 15m (Bitstamp,
  2020-01-01 -> 2025-12-31). Raw (unadjusted within the loader's defaults), no cleaning.
- Sweep bar (as B10): a live fractal pivot pool (pivot length 5, confirmed 5 bars after the pivot, at most 200 live
  pools) is traded through on bar t (high > level for a high pool, low < level for a low pool); the pool then dies.
- Outcome: E_t(K) = (max H[t+1..t+K] - min L[t+1..t+K]) / A14_t, K in {3, 10, 30}, A14 = Wilder ATR(14).
- Controls: rr_t = ATR5_t / ATR50_t (Wilder), deciles per dataset (B10); x_t = TR_t / A14_{t-1} (the bar's own
  range), deciles per dataset.
- R1 (B10 replication): mean over sweep bars of E_i / mean(E | all bars in the same rr decile), cells with > 5 sweeps.
- R2 (new, primary): mean over sweep bars of E_i / mean(E | NON-sweep bars in the same rr-decile x x-decile cell),
  cells with >= 5 sweep and >= 20 non-sweep bars. 95% CI: bootstrap over calendar weeks (1,000 resamples) of the
  sweep-bar terms with the cell means held fixed.
- Decision rule for K = 3 over the six series:
  * "sweep-specific" if R2 >= 1.05 and its CI excludes 1 on at least 4 of 6 series;
  * "large-bar effect" if R2 < 1.03 or its CI includes 1 on at least 4 of 6 series;
  * otherwise "mixed".
- Descriptive: share of sweep bars that are engine shock bars (x >= 3); R2 at K = 10 and 30; R3 = the same
  matched ratio for large NON-sweep bars (x in the top decile) against other non-sweep bars of the same rr decile,
  to show what range alone carries.
- This is an exploratory check for a knowledge-base document. It is not a pre-registered Phase 6 test and changes
  no engine decision by itself.

Run (from the repository root): python3 -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/ms1_burst_specificity.py
Output: ms1_burst_specificity.out.txt next to this file.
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
KS = (3, 10, 30)
RNG = np.random.default_rng(20261211)
NBOOT = 1000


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


def sweep_bars(H, L, pl=5, cap=200):
    n = len(H)
    live = []
    sw = np.zeros(n, bool)
    for t in range(n):
        h, l = H[t], L[t]
        keep = []
        hit = False
        for (hi, px) in live:
            if (hi and h > px) or ((not hi) and l < px):
                hit = True
            else:
                keep.append((hi, px))
        sw[t] = hit
        live = keep[-cap:]
        q = t - pl
        if q - pl >= 0:
            if H[q] == H[q - pl:t + 1].max() and H[q] > H[q - pl:q].max():
                live.append((True, H[q]))
            if L[q] == L[q - pl:t + 1].min() and L[q] < L[q - pl:q].min():
                live.append((False, L[q]))
    return sw


def fwd_range(H, L, A, K):
    n = len(H)
    E = np.full(n, np.nan)
    hs = pd.Series(H[::-1]).rolling(K, min_periods=K).max().to_numpy()[::-1]
    ls = pd.Series(L[::-1]).rolling(K, min_periods=K).min().to_numpy()[::-1]
    # hs[i] = max H[i..i+K-1]; we need max H[t+1..t+K] = hs[t+1]
    E[:-1] = (hs[1:] - ls[1:]) / A[:-1]
    E[~np.isfinite(A) | (A <= 0)] = np.nan
    return E


def deciles(v, ok):
    edges = np.nanpercentile(v[ok], np.arange(10, 100, 10))
    return np.digitize(v, edges)


def matched_ratio(E, grp, cells, ok, week, min_g=5, min_ref=20, ref_mask=None):
    """Mean over group bars of E_i / mean(E | reference bars in the same cell); week-block bootstrap CI."""
    ref = ok & (~grp if ref_mask is None else ref_mask)
    terms = []
    wks = []
    for c in np.unique(cells[ok & grp]):
        mg = ok & grp & (cells == c)
        mr = ref & (cells == c)
        if mg.sum() >= min_g and mr.sum() >= min_ref:
            mu = E[mr].mean()
            terms.append(E[mg] / mu)
            wks.append(week[mg])
    if not terms:
        return np.nan, (np.nan, np.nan), 0
    t = np.concatenate(terms)
    w = np.concatenate(wks)
    est = t.mean()
    uw, inv = np.unique(w, return_inverse=True)
    sums = np.bincount(inv, weights=t)
    cnts = np.bincount(inv)
    bs = np.empty(NBOOT)
    for b in range(NBOOT):
        pick = RNG.integers(0, len(uw), len(uw))
        bs[b] = sums[pick].sum() / cnts[pick].sum()
    return est, (np.percentile(bs, 2.5), np.percentile(bs, 97.5)), len(t)


def main():
    lines = ["MS1 burst specificity (agent 02). Frozen rule in the file header.", ""]
    verdict_k3 = []
    for sym, tf, start, end in SETS:
        df = ad.load(sym, tf)
        if start:
            t0 = pd.Timestamp(start, tz="UTC").value // 10**6
            t1 = pd.Timestamp(end, tz="UTC").value // 10**6
            df = df[(df.time >= t0) & (df.time < t1)].reset_index(drop=True)
        H = df.high.to_numpy(float)
        L = df.low.to_numpy(float)
        C = df.close.to_numpy(float)
        tr = true_range(H, L, C)
        A = wilder(tr, 14)
        a5 = wilder(tr, 5)
        a50 = wilder(tr, 50)
        rr = a5 / a50
        Aprev = np.r_[np.nan, A[:-1]]
        x = tr / Aprev
        sw = sweep_bars(H, L)
        week = (df.time.to_numpy() // (7 * 86400 * 1000)).astype(np.int64)
        base_ok = np.isfinite(rr) & np.isfinite(x) & np.isfinite(A) & (A > 0)
        drr = deciles(rr, base_ok)
        dx = deciles(x, base_ok)
        cell2 = drr * 10 + dx
        shock = base_ok & (x >= 3.0)
        n_sw = int((sw & base_ok).sum())
        lines.append(f"== {sym} {tf}: bars {len(df)}, sweep bars {n_sw} ({n_sw / base_ok.sum():.1%}), "
                     f"shock bars (TR >= 3*A[t-1]) {int(shock.sum())} ({shock.sum() / base_ok.sum():.2%}); "
                     f"share of sweep bars that are shock bars {(sw & shock).sum() / max(1, n_sw):.2%}; "
                     f"median x on sweep bars {np.median(x[sw & base_ok]):.2f} vs non-sweep "
                     f"{np.median(x[~sw & base_ok]):.2f}")
        for K in KS:
            E = fwd_range(H, L, A, K)
            ok = base_ok & np.isfinite(E)
            # R1: B10 replication (rr decile only, reference = all bars incl. sweeps)
            num = den = 0.0
            for d in range(10):
                m = ok & (drr == d)
                ms = m & sw
                if ms.sum() > 5:
                    num += ms.sum() * (E[ms].mean() / E[m].mean())
                    den += ms.sum()
            r1 = num / den if den else np.nan
            raw = E[ok & sw].mean() / E[ok].mean()
            # R2: rr decile x own-range decile, reference = non-sweep bars
            r2, ci2, n2 = matched_ratio(E, sw, cell2, ok, week)
            # R2b: rr decile only, reference = non-sweep bars (isolates the reference change from the x match)
            r2b, ci2b, _ = matched_ratio(E, sw, drr, ok, week)
            # R3: large non-sweep bars (x top decile) vs other non-sweep bars, rr decile match
            big = ok & ~sw & (dx == 9)
            r3, ci3, n3 = matched_ratio(E, big, drr, ok, week, ref_mask=ok & ~sw & (dx != 9))
            lines.append(f"  K={K:2d}: raw {raw:.3f} | R1 (B10 replication) {r1:.3f} | R2b rr-only vs non-sweep "
                         f"{r2b:.3f} [{ci2b[0]:.3f}, {ci2b[1]:.3f}] | R2 rr x own-range vs non-sweep {r2:.3f} "
                         f"[{ci2[0]:.3f}, {ci2[1]:.3f}] n {n2} | R3 large non-sweep bars {r3:.3f} "
                         f"[{ci3[0]:.3f}, {ci3[1]:.3f}] n {n3}")
            if K == 3:
                if r2 >= 1.05 and ci2[0] > 1.0:
                    verdict_k3.append("specific")
                elif r2 < 1.03 or ci2[0] <= 1.0:
                    verdict_k3.append("large-bar")
                else:
                    verdict_k3.append("neither")
        lines.append("")
    ns = verdict_k3.count("specific")
    nl = verdict_k3.count("large-bar")
    overall = "sweep-specific" if ns >= 4 else ("large-bar effect" if nl >= 4 else "mixed")
    lines.append(f"K=3 per-series classification: {verdict_k3}")
    lines.append(f"Decision (frozen rule): {overall} (specific {ns}, large-bar {nl}, of {len(verdict_k3)})")
    out = "\n".join(lines)
    print(out)
    with open(os.path.join(HERE, "ms1_burst_specificity.out.txt"), "w") as f:
        f.write(out + "\n")


if __name__ == "__main__":
    main()
