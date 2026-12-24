"""K3 T0c (added during the report, descriptive maths check; no market data): exact expected excess log loss of the
Laplace-smoothed kNN vote p_hat = (S + 1)/(k + 2), S ~ Binomial(k, p), versus the true p, and the second-order
approximation k / (2 (k + 2)^2) (variance term only; neighbours assumed to share the query's true p). This is the
irreducible variance penalty of a k-vote estimator even when the neighbours are perfect."""
import json
import os

import numpy as np
from scipy.stats import binom

out = {}
for k in (16, 32, 63, 126, 200):
    row = {}
    for p in (0.3, 0.5, 0.7):
        s = np.arange(k + 1)
        w = binom.pmf(s, k, p)
        ph = np.clip((s + 1) / (k + 2), 0.005, 0.995)
        ell = -(p * np.log(ph) + (1 - p) * np.log(1 - ph))
        h = -(p * np.log(p) + (1 - p) * np.log(1 - p))
        exc = float(np.sum(w * ell) - h)
        row[str(p)] = dict(excess_nats=exc, excess_pct_of_entropy=100 * exc / h, approx=k / (2 * (k + 2) ** 2))
    out[str(k)] = row
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "t0c_knn_variance.json"), "w"),
          indent=1)
for k, r in out.items():
    print(k, {p: (round(v["excess_nats"], 4), round(v["excess_pct_of_entropy"], 2), round(v["approx"], 4)) for p, v in r.items()})
