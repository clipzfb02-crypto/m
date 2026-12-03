"""T1: unconditional time-of-day volatility signature at 08:30 / 10:00 / 14:00 NY (no calendar). See PREREG.md T1.
Run: python -I t1_tod.py > out/t1_tod.txt
"""
import numpy as np
import pandas as pd

from k5lib import (S1, S2_RANGE, S2_SYMS, S3, OUT, boot_ci, fmt, hhmm, load_1m, mod_of)

TARGETS = ["08:30", "10:00", "14:00", "09:30"]
MODS = np.arange(0, 17 * 60)  # 00:00 .. 16:59 NY


def signature(G):
    """G: days x 1020 matrix of ranges. Returns A, A_med, J, J_med arrays over MODS."""
    A = np.nanmean(G, axis=0)
    Am = np.nanmedian(G, axis=0)
    J = np.full(len(MODS), np.nan)
    Jm = np.full(len(MODS), np.nan)
    for i in range(10, len(MODS)):
        b = np.nanmean(A[i - 10:i])
        bm = np.nanmean(Am[i - 10:i])
        J[i] = A[i] / b if b > 0 else np.nan
        Jm[i] = Am[i] / bm if bm > 0 else np.nan
    return A, Am, J, Jm


def run(name, d, B=1000, extra_note=""):
    G = d.pivot_table(index="date", columns="mod", values="g", aggfunc="first").reindex(columns=MODS)
    G = G.to_numpy(float)
    nd = G.shape[0]
    A, Am, J, Jm = signature(G)
    order = np.argsort(-np.nan_to_num(J, nan=-1))
    rank = np.empty(len(MODS), int)
    rank[order] = np.arange(1, len(MODS) + 1)
    rows = []
    for hm in TARGETS:
        i = mod_of(hm)
        cov = np.mean(np.isfinite(G[:, i]))

        def st(idx, i=i):
            Gb = G[idx]
            a = np.nanmean(Gb[:, i])
            b = np.nanmean(np.nanmean(Gb[:, i - 10:i], axis=0))
            return a / b

        lo, hi = boot_ci(st, nd, B=B, seed=11)
        cls = "everyday" if Jm[i] >= 1.5 else ("event-driven" if (J[i] >= 1.5 and Jm[i] < 1.25) else "mixed")
        rows.append((hm, J[i], lo, hi, Jm[i], rank[i], cov, cls))
    print(f"\n=== {name}  days={nd} {extra_note}")
    print("  minute   J(mean)  [95% CI]        J(median)  rank/1020  coverage  class")
    for hm, j, lo, hi, jm, rk, cov, cls in rows:
        print(f"  {hm}   {fmt(j)}   [{fmt(lo)}, {fmt(hi)}]   {fmt(jm)}      {rk:4d}      {cov:.2f}    {cls}")
    top = [(hhmm(MODS[k]), J[k], Jm[k]) for k in order[:15]]
    print("  top-15 minutes by J: " + ", ".join(f"{h} {fmt(j, 1)}/{fmt(jm, 1)}" for h, j, jm in top))
    return {hm: dict(J=j, lo=lo, hi=hi, Jmed=jm, rank=rk, cov=cov, cls=cls) for hm, j, lo, hi, jm, rk, cov, cls in rows}


def main():
    res = {}
    print("T1 unconditional minute-of-day signature. g = ln(H/L) of 1m bars; J(m) = A(m)/mean(A(m-10..m-1)); "
          "weekdays only unless stated; day-bootstrap B=1000")
    d = load_1m(S1[0], S1[1], S1[2])
    d = d[d.wd < 5]
    res["NQL"] = run("S1 NQL 1m 2022-12-27..2025-12-11", d)
    # S1 by year (stability)
    for y in [2023, 2024, 2025]:
        run(f"S1 NQL year {y}", d[d.date.dt.year == y], B=300)
    for s in S2_SYMS:
        try:
            x = load_1m(s, S2_RANGE[0], S2_RANGE[1])
        except Exception as e:  # noqa
            print("skip", s, e)
            continue
        x = x[x.wd < 5]
        res[s] = run(f"S2 {s} 1m {x.date.min().date()}..{x.date.max().date()}", x)
    b = load_1m(S3[0], S3[1], S3[2])
    res["BTC_wd"] = run("S3 BTC 1m weekdays 2023-2025", b[b.wd < 5])
    res["BTC_we"] = run("S3 BTC 1m WEEKENDS 2023-2025 (placebo: no US releases)", b[b.wd >= 5])
    rows = []
    for k, v in res.items():
        for hm, s in v.items():
            rows.append(dict(series=k, minute=hm, **s))
    pd.DataFrame(rows).to_csv(f"{OUT}/t1_tod.csv", index=False)

    # pre-registered verdicts
    print("\n=== H1 verdicts (S1: CI lower > 1.5 and rank <= 10; replication S2 ES and NQ: CI lower > 1.5)")
    for hm in ["08:30", "10:00", "14:00"]:
        s1 = res["NQL"][hm]
        p1 = s1["lo"] > 1.5 and s1["rank"] <= 10
        rep = all(res[k][hm]["lo"] > 1.5 for k in ["ES", "NQ"] if k in res)
        print(f"  H1-{hm}: S1 J={fmt(s1['J'])} lo={fmt(s1['lo'])} rank={s1['rank']} -> {'PASS' if p1 else 'FAIL'};"
              f" S2 replication -> {'PASS' if rep else 'FAIL'}; class {s1['cls']}")


if __name__ == "__main__":
    main()
