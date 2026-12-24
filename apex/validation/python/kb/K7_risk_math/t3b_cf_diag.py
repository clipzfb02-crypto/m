"""K7 T3b (POST-HOC diagnostic, decides nothing): why Cornish-Fisher 95% VaR failed on the BTC SHORT loss.

T3 found CF 95% exceedance 11.4% (W 250) / 11.9% (W 500) for a short BTC position, against 4.6-4.8% for the
Normal. Hypothesis checked here: one crash day inside the window makes the window skewness of the short-side
loss (= +r) strongly negative and its kurtosis large; at z = 1.645 both the skew term (z^2 - 1) S / 6 and the
kurtosis term (z^3 - 3z) K / 24 are then negative (z^3 - 3z < 0 for |z| < sqrt 3), so the CF quantile falls
BELOW the Normal quantile. Same causal window as t3_var.py.

Run: nice -n 10 $SP/apexvenv/bin/python -I t3b_cf_diag.py -> out/t3b_cf_diag.txt
"""
import math
import os
import sys

import numpy as np
from scipy import stats as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import k7lib as K  # noqa: E402

out = []
def P(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    out.append(s)

z = st.norm.ppf(0.95)
P(f"z95 = {z:.4f}; skew coefficient (z^2-1)/6 = {(z*z-1)/6:+.4f}; kurtosis coefficient (z^3-3z)/24 = {(z**3-3*z)/24:+.4f}; "
  f"skew^2 coefficient -(2z^3-5z)/36 = {-(2*z**3-5*z)/36:+.4f}")
z99 = st.norm.ppf(0.99)
P(f"z99 = {z99:.4f}; (z^2-1)/6 = {(z99*z99-1)/6:+.4f}; (z^3-3z)/24 = {(z99**3-3*z99)/24:+.4f}; "
  f"-(2z^3-5z)/36 = {-(2*z99**3-5*z99)/36:+.4f}")
df = K.load("BTC", "1D", start="2015-01-01")
c = df.close.to_numpy(float)
r = np.diff(np.log(c[c > 0]))
for side, L in (("short", r), ("long", -r)):
    for W in (250, 500):
        zc, zn, S_, K_, hitc, hitn, dom = [], [], [], [], [], [], []
        for t in range(W, r.size):
            w = L[t - W:t]
            mu, sd = w.mean(), w.std(ddof=1)
            s, k = st.skew(w), st.kurtosis(w)
            q_cf = K.cf_z(z, s, k)
            zc.append(q_cf); zn.append(z); S_.append(s); K_.append(k)
            hitc.append(L[t] > mu + sd * q_cf); hitn.append(L[t] > mu + sd * z)
            dom.append(K.cf_in_domain(s, k))
        zc, S_, K_, hitc, hitn, dom = map(np.array, (zc, S_, K_, hitc, hitn, dom))
        below = zc < z
        P(f"\nBTC {side} W={W}: days {zc.size}; CF z95 < Normal z95 on {below.mean():.1%} of days "
          f"(median CF z95 {np.median(zc):.3f}, p10 {np.quantile(zc,.1):.3f}); window skew median {np.median(S_):+.2f} "
          f"(p10 {np.quantile(S_,.1):+.2f}); excess kurt median {np.median(K_):.1f} (p90 {np.quantile(K_,.9):.1f})")
        P(f"  exceedance rate CF {hitc.mean():.4f} vs Normal {hitn.mean():.4f}; on days with CF z95 < 1.0: "
          f"share of days {np.mean(zc < 1.0):.1%}, CF exceedance there {hitc[zc < 1.0].mean() if (zc < 1.0).any() else float('nan'):.3f}")
        P(f"  in-domain days {dom.mean():.1%}: CF exceedance in-domain {hitc[dom].mean():.4f}, out-of-domain "
          f"{hitc[~dom].mean() if (~dom).any() else float('nan'):.4f}")
# the effect of a single outlier on sample skew/kurtosis: 249 normal days + one -25% day (BTC-like scale 3.5%)
rng = np.random.default_rng(3)
w = rng.standard_normal(249) * 0.035
for x in (0.0, -0.15, -0.25, -0.40):
    ww = np.append(w, x) if x != 0 else np.append(w, rng.standard_normal() * 0.035)
    s, k = st.skew(ww), st.kurtosis(ww)
    P(f"window of 249 N(0, 3.5%) days + one day at {x:+.0%}: skew {s:+.2f}, excess kurt {k:.1f}, CF z95 "
      f"{K.cf_z(z, s, k):.3f} (Normal 1.645), CF z99 {K.cf_z(z99, s, k):.3f} (Normal 2.326); in domain {K.cf_in_domain(s, k)}")
open(os.path.join(K.OUT, "t3b_cf_diag.txt"), "w").write("\n".join(out) + "\n")
