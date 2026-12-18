"""E17 descriptive spec-28.3 metrics for the scenario trade (T6) on TEST. Non-overlapping greedy series per dataset
(next trade only after the previous exit horizon), gross and net in R. Descriptive only: NOT a decision input (the
pre-registered T6 decision is in e17summ.py). Written on resume (Part C, C5) after the TEST results were read.
Writes out/trade_desc.md."""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import e17data  # noqa: E402

HS = [5, 10, 20, 40, 60, 80, 100, 120]


def series(z, hi, H, key):
    m = (z["split"] == 4) & np.isfinite(z[key][:, hi])
    q = np.flatnonzero(m)
    out, terc, last = [], [], -10 ** 12
    for r in q:
        if z["t"][r] >= last + H + 1:
            out.append(z[key][r, hi])
            terc.append(z["terc"][r])
            last = z["t"][r]
    return np.array(out), np.array(terc, int)


def stats(x):
    w, l_ = x[x > 0], x[x <= 0]
    eq = np.cumsum(x)
    peak = np.maximum.accumulate(np.r_[0.0, eq])[1:]
    dd = eq - peak
    run = mx = 0
    for v in x:
        run = run + 1 if v <= 0 else 0
        mx = max(mx, run)
    pf = w.sum() / -l_.sum() if l_.sum() < 0 else np.inf
    down = np.sqrt(np.mean(np.minimum(x, 0.0) ** 2))
    return dict(n=len(x), win=len(w) / len(x), avg_win=w.mean() if len(w) else 0.0,
                avg_loss=l_.mean() if len(l_) else 0.0, exp=x.mean(), pf=pf, maxdd=dd.min(), avgdd=dd.mean(),
                maxcl=mx, p05=np.percentile(x, 5), sr=x.mean() / x.std(ddof=1), sortino=x.mean() / down,
                total=eq[-1], recov=(eq[-1] / -dd.min()) if dd.min() < 0 else np.inf)


def main():
    md = ["Pooled non-overlapping TEST trades per family (datasets concatenated in their listed order; drawdowns are of",
          "that concatenated sequence, so they are indicative only). R = PnL / |entry-reference - invalidation|.", "",
          "| family | H | gross/net | n | win rate | avg win R | avg loss R | expectancy R | profit factor | per-trade SR |"
          " Sortino | total R | max DD (R) | avg DD (R) | recovery | max consec. losses | 5th pct R |",
          "|" + "---|" * 17]
    inst = ["", "Net expectancy (R) per instrument, non-overlapping TEST trades:", "",
            "| family | H | " + " | ".join(["dataset (n, net R)"] * 1) + " |", "|---|---|---|"]
    terc_md = ["", "Net expectancy (R) by origin vol tercile (low / mid / high), non-overlapping TEST trades:", "",
               "| family | H | low | mid | high |", "|---|---|---|---|---|"]
    for fam in ("1m", "5m", "15m", "1h"):
        zs = []
        for nm in e17data.FAMILIES[fam]:
            with np.load(os.path.join(HERE, "out", f"{nm}.npz")) as zf:
                zs.append((nm, {k: zf[k] for k in ("split", "t", "terc", "tr_grossR", "tr_netR")}))
        for H in (5, 20, 60, 120):
            hi = HS.index(H)
            for key, lab in (("tr_grossR", "gross"), ("tr_netR", "net")):
                parts = [series(z, hi, H, key) for _, z in zs]
                x = np.concatenate([p[0] for p in parts])
                s = stats(x)
                md.append(f"| {fam} | {H} | {lab} | {s['n']} | {s['win']:.3f} | {s['avg_win']:.3f} | "
                          f"{s['avg_loss']:.3f} | {s['exp']:.4f} | {s['pf']:.3f} | {s['sr']:.3f} | {s['sortino']:.3f} | "
                          f"{s['total']:.1f} | {s['maxdd']:.1f} | {s['avgdd']:.1f} | {s['recov']:.2f} | {s['maxcl']} | "
                          f"{s['p05']:.3f} |")
                if lab == "net":
                    cells = "; ".join(f"{nm} ({len(p[0])}, {p[0].mean():+.3f})" for (nm, _), p in zip(zs, parts)
                                      if len(p[0]))
                    inst.append(f"| {fam} | {H} | {cells} |")
                    tt = np.concatenate([p[1] for p in parts])
                    tc = [f"{x[tt == g].mean():+.3f} (n={int((tt == g).sum())})" if (tt == g).sum() else "n/a"
                          for g in range(3)]
                    terc_md.append(f"| {fam} | {H} | " + " | ".join(tc) + " |")
    txt = "\n".join(md + inst + terc_md) + "\n"
    open(os.path.join(HERE, "out", "trade_desc.md"), "w").write(txt)
    print(txt)


if __name__ == "__main__":
    main()
