"""T5: pre-FOMC drift (Lucca & Moench 2015) and post-release direction (Ederington & Lee 1993). See PREREG.md T5.
Run: python -I t5_drift.py > out/t5_drift.txt

Implementation notes (fixed before the first outcome run of this script):
- "C at 13:59 NY" = close of the 1m bar that opens at 13:59 NY (last trade before the 14:00 statement).
- Previous weekday: the latest earlier weekday that has a 13:59 bar in the data (holidays skipped); a pair is dropped if
  the gap exceeds 4 calendar days.
- Control pairs: every weekday d that is not an FOMC decision day, with its previous weekday as above.
- S4 ES 1h: price = OPEN of the 14:00 NY 1h bar on both days (the prereg's 1h proxy for "just before 14:00").
- H5a: one-sided bootstrap (event and control resampled independently, B = 5000) of mean(FOMC) - mean(control).
- H5b: Spearman rho with a bootstrap CI over events (B = 5000); two-sided bootstrap p from the CI inversion
  p = 2 min(P(rho* <= 0), P(rho* >= 0)).
"""
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats

from k5lib import OUT, S1, fmt, load_1h, load_1m, mod_of
from k5_events import load_events

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
import apexstats as st  # noqa: E402

EV = load_events()
B = 5000


def pairs_from(price_by_date, dates_sel):
    """price_by_date: Series indexed by date; returns array of (d, prev, logret)."""
    idx = list(price_by_date.index)
    pos = {d: i for i, d in enumerate(idx)}
    out = []
    for d in dates_sel:
        if d not in pos or pos[d] == 0:
            continue
        p = idx[pos[d] - 1]
        if (d - p).days > 4:
            continue
        out.append((d, p, np.log(price_by_date[d] / price_by_date[p])))
    return out


def diff_boot(xe, xc, seed=1):
    rng = np.random.default_rng(seed)
    bs = np.array([xe[rng.integers(0, len(xe), len(xe))].mean() - xc[rng.integers(0, len(xc), len(xc))].mean() for _ in range(B)])
    return xe.mean() - xc.mean(), np.percentile(bs, 2.5), np.percentile(bs, 97.5), (np.sum(bs <= 0) + 1) / (B + 1)


def main():
    print("T5 pre-FOMC drift and post-release direction")
    fomc = set(EV[EV.kind == "FOMC"].date)
    # ---------------- T5a S1
    d = load_1m(S1[0], S1[1], S1[2])
    d = d[d.wd < 5]
    p1359 = d[d["mod"] == mod_of("13:59")].set_index("date").close.astype(float)
    p1359 = p1359[~p1359.index.duplicated()]
    alld = list(p1359.index)
    ev_pairs = pairs_from(p1359, [x for x in alld if x in fomc])
    ct_pairs = pairs_from(p1359, [x for x in alld if x not in fomc])
    xe = np.array([r for _, _, r in ev_pairs])
    xc = np.array([r for _, _, r in ct_pairs])
    m, lo, hi, p = diff_boot(xe, xc, seed=11)
    print(f"\n=== T5a S1 NQL: r_pre = ln(C13:59 decision day / C13:59 previous weekday)")
    print(f"  FOMC n={len(xe)} mean {xe.mean()*1e4:+.1f} bp (median {np.median(xe)*1e4:+.1f}, share>0 {np.mean(xe > 0):.2f});"
          f" control n={len(xc)} mean {xc.mean()*1e4:+.1f} bp (share>0 {np.mean(xc > 0):.2f})")
    print(f"  excess FOMC - control {m*1e4:+.1f} bp [{lo*1e4:+.1f}, {hi*1e4:+.1f}], one-sided p={p:.4f}"
          f" -> H5a {'SUPPORTED' if lo > 0 else 'NOT SUPPORTED'}")
    # Welch t as a cross-check
    t = stats.ttest_ind(xe, xc, equal_var=False)
    print(f"  Welch t={t.statistic:.2f} two-sided p={t.pvalue:.3f}; per-year FOMC means: " + ", ".join(
        f"{y}: {np.mean([r for dd, _, r in ev_pairs if dd.year == y])*1e4:+.1f} bp (n={sum(1 for dd, _, _ in ev_pairs if dd.year == y)})" for y in [2023, 2024, 2025]))
    # sigma-normalised (control sd) for effect size
    print(f"  effect size: excess / control sd = {m / xc.std(ddof=1):+.2f}")
    s1_ok = lo > 0
    # ---------------- T5a S4 ES 1h
    h = load_1h("ES", "2025-03-21", "2026-04-15")
    h = h[(h.ny.dt.hour == 14) & (h.ny.dt.dayofweek < 5)]
    h["date"] = pd.to_datetime(h.ny.dt.date)
    po = h.set_index("date").open.astype(float)
    po = po[~po.index.duplicated()]
    e4 = np.array([r for _, _, r in pairs_from(po, [x for x in po.index if x in fomc])])
    c4 = np.array([r for _, _, r in pairs_from(po, [x for x in po.index if x not in fomc])])
    m4, lo4, hi4, p4 = diff_boot(e4, c4, seed=12)
    print(f"\n=== T5a S4 ES 1h (14:00 bar open on both days), 2025-03-21..2026-04-15")
    print(f"  FOMC n={len(e4)} mean {e4.mean()*1e4:+.1f} bp; control n={len(c4)} mean {c4.mean()*1e4:+.1f} bp;"
          f" excess {m4*1e4:+.1f} bp [{lo4*1e4:+.1f}, {hi4*1e4:+.1f}] one-sided p={p4:.3f}")
    print(f"  Directional prior admissible only if supported on S1 AND S4 -> {'ADMISSIBLE' if (s1_ok and lo4 > 0) else 'NOT ADMISSIBLE'}")

    # ---------------- T5b first move vs later move
    print("\n=== T5b S1: a = ln(C[t0+4]/C[t0-1]), b = ln(C[t0+64]/C[t0+4]); Spearman rho(a, b), bootstrap CI")
    full = load_1m(S1[0], S1[1], S1[2])
    full = full[full.wd < 5]
    Cm = full.pivot_table(index="date", columns="mod", values="close", aggfunc="first")
    rows, pv, labs = [], [], []
    pooled_a, pooled_b = [], []
    for kind, hm in [("CPI", "08:30"), ("NFP", "08:30"), ("FOMC", "14:00")]:
        t0 = mod_of(hm)
        ds = [x for x in set(EV[EV.kind == kind].date) if x in Cm.index]
        a, b_ = [], []
        for dd in sorted(ds):
            try:
                c_m1, c_4, c_64 = Cm.loc[dd, t0 - 1], Cm.loc[dd, t0 + 4], Cm.loc[dd, t0 + 64]
            except KeyError:
                continue
            if not (np.isfinite(c_m1) and np.isfinite(c_4) and np.isfinite(c_64)):
                continue
            a.append(np.log(c_4 / c_m1))
            b_.append(np.log(c_64 / c_4))
        a, b_ = np.array(a), np.array(b_)
        pooled_a += list(a)
        pooled_b += list(b_)
        rho = stats.spearmanr(a, b_).statistic
        rng = np.random.default_rng(21)
        bs = []
        for _ in range(B):
            i = rng.integers(0, len(a), len(a))
            bs.append(stats.spearmanr(a[i], b_[i]).statistic)
        bs = np.array(bs)
        lo, hi = np.nanpercentile(bs, [2.5, 97.5])
        p = min(1.0, 2 * min(np.mean(bs <= 0), np.mean(bs >= 0)))
        cont = np.mean(np.sign(a) == np.sign(b_))
        print(f"  {kind}: n={len(a)} Spearman {fmt(rho)} [{fmt(lo)}, {fmt(hi)}] p~{p:.3f}; sign continuation share {fmt(cont)};"
              f" |a| median {np.median(np.abs(a))*1e4:.1f} bp, |b| median {np.median(np.abs(b_))*1e4:.1f} bp")
        rows.append(dict(kind=kind, n=len(a), rho=rho, lo=lo, hi=hi, p=p, cont=cont))
        pv.append(p)
        labs.append(kind)
    a, b_ = np.array(pooled_a), np.array(pooled_b)
    rho = stats.spearmanr(a, b_).statistic
    rng = np.random.default_rng(22)
    bs = np.array([stats.spearmanr(a[i], b_[i]).statistic for i in (rng.integers(0, len(a), len(a)) for _ in range(B))])
    lo, hi = np.nanpercentile(bs, [2.5, 97.5])
    p = min(1.0, 2 * min(np.mean(bs <= 0), np.mean(bs >= 0)))
    print(f"  pooled: n={len(a)} Spearman {fmt(rho)} [{fmt(lo)}, {fmt(hi)}] p~{p:.3f}; sign continuation share {fmt(np.mean(np.sign(a) == np.sign(b_)))}")
    pv.append(p)
    labs.append("pooled")
    rej, padj = st.holm(pv)
    for lab, p_, pa, rj in zip(labs, pv, padj, rej):
        print(f"  H5b-{lab}: p={p_:.3f} Holm {pa:.3f} -> {'SUPPORTED (rho != 0)' if rj else 'NOT SUPPORTED'}")
    pd.DataFrame(rows).to_csv(f"{OUT}/t5_drift.csv", index=False)


if __name__ == "__main__":
    main()
