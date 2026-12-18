"""K3 T0b (post-hoc, declared in the report): the T0 Hessian finite-difference check at several step sizes.
The pre-registered tolerance 1e-6 failed at h = 1e-5 (5.1e-6). Second differences carry roundoff ~ eps_mach*L/h^2,
so the error should fall as h grows until truncation O(h^2) dominates."""
import json, os
import numpy as np
from scipy.special import expit
rng = np.random.default_rng(42)
n, p = 5000, 6
X = rng.standard_normal((n, p)); wt = np.array([0.8, -0.5, 0.3, 0.0, 0.2, -0.1])
y = (rng.random(n) < expit(0.2 + X @ wt)).astype(float); Xb = np.column_stack([np.ones(n), X])
L = lambda w: np.mean(np.logaddexp(0, Xb @ w) - y * (Xb @ w))
w0 = rng.standard_normal(p + 1) * 0.3; pz = expit(Xb @ w0)
Hs = (Xb * (pz * (1 - pz))[:, None]).T @ Xb / n
out = {}
for h in (1e-5, 1e-4, 1e-3, 1e-2):
    E = np.eye(p + 1)
    Hfd = np.array([[(L(w0 + h*(a+b)) - L(w0 + h*(a-b)) - L(w0 - h*(a-b)) + L(w0 - h*(a+b))) / (4*h*h) for b in E] for a in E])
    out[str(h)] = float(np.max(np.abs(Hs - Hfd)) / np.max(np.abs(Hs)))
print(out); json.dump(out, open("out/t0b_hessian_step.json", "w"))
