"""C5 (post-hoc, descriptive): autocorrelation of 1-bar log returns and variance ratios, per dataset and split,
to check whether the 1h 'reversion' pattern across Q1/Q2/Q4/Q6 is plain short-lag return autocorrelation.
Guard bars (and the bar after) are excluded."""
import sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e7lib as L

print("| Dataset | split | n | ac1 | ac2 | ac3 | ac5 | VR(5) | VR(20) |")
print("|---|---|---|---|---|---|---|---|---|")
for n in L.FAM_1H + L.FAM_ID:
    ds = L.load_real(n)
    r = np.diff(np.log(ds.c))
    g = ds.guard[1:] | ds.guard[:-1]
    r = np.where(g, np.nan, r)
    for s, lab in ((0, "IS"), (1, "OOS")):
        lo = L.WARM if s == 0 else ds.split
        hi = ds.split if s == 0 else ds.n - 1
        x = r[lo:hi]
        x = x - np.nanmean(x)
        v = np.nanmean(x * x)
        ac = []
        for k in (1, 2, 3, 5):
            ac.append(np.nanmean(x[k:] * x[:-k]) / v)
        def vr(q):
            xx = np.nan_to_num(x)
            s_ = np.convolve(xx, np.ones(q), "valid")
            return np.mean(s_ * s_) / (q * np.mean(xx * xx))
        print(f"| {n} | {lab} | {np.isfinite(x).sum()} | " + " | ".join(f"{a:+.3f}" for a in ac) + f" | {vr(5):.3f} | {vr(20):.3f} |")
