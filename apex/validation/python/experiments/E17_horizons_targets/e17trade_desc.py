"""E17 descriptive spec-28.3 metrics for the scenario trade (T6) on TEST, non-overlapping greedy series per dataset
(next trade only after the previous exit horizon), gross and net in R. Descriptive only (not a decision input).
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
    out, last = [], -10 ** 12
    for r in q:
        if z["t"][r] >= last + H + 1:
            out.append(z[key][r, hi])
            last = z["t"][r]
    return np.array(out)


def stats(x):
    w, l_ = x[x > 0], x[x <= 0]
    eq = np.cumsum(x)
    dd = eq - np.maximum.accumulate(np.r_[0.0, eq][1:])
    run = mx = 0
    for v in x:
        run = run + 1 if v <= 0 else 0
        mx = max(mx, run)
    pf = w.sum() / -l_.sum() if l_.sum() < 0 else np.inf
    return dict(n=len(x), win=len(w) / len(x), avg_win=w.mean() if len(w) else 0, avg_loss=l_.mean() if len(l_) else 0,
                exp=x.mean(), pf=pf, maxdd=dd.min(), maxcl=mx, p05=np.percentile(x, 5))


def main():
    md = ["| family | H | gross/net | n | win rate | avg win R | avg loss R | expectancy R | profit factor | max DD (R) |"
          " max consecutive losses | 5th pct R |", "|" + "---|" * 12]
    for fam in ("1m", "5m", "15m", "1h"):
        for H in (5, 20, 60, 120):
            hi = HS.index(H)
            for key, lab in (("tr_grossR", "gross"), ("tr_netR", "net")):
                xs = [series(np.load(os.path.join(HERE, "out", f"{nm}.npz")), hi, H, key) for nm in e17data.FAMILIES[fam]]
                x = np.concatenate(xs)
                s = stats(x)
                md.append(f"| {fam} | {H} | {lab} | {s['n']} | {s['win']:.3f} | {s['avg_win']:.3f} | {s['avg_loss']:.3f} | "
                          f"{s['exp']:.3f} | {s['pf']:.3f} | {s['maxdd']:.1f} | {s['maxcl']} | {s['p05']:.3f} |")
    open(os.path.join(HERE, "out", "trade_desc.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
