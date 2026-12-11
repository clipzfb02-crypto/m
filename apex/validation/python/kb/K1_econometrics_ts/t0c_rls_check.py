"""T0c: recursive least squares (RLS) equals batch OLS (lambda=1) and exponentially weighted LS (lambda<1).
Also shows the numerical failure of naive RLS with forgetting and a very diffuse start, and the fix (symmetrise P)."""
import numpy as np
import kbdata as K
rng = np.random.default_rng(7)
out = open(f"{K.OUT}/t0c_rls_check.txt", "w")
def P(s):
    print(s); out.write(s + "\n")
n, k = 3000, 4
X = np.c_[np.ones(n), rng.standard_normal((n, k - 1))]
y = X @ np.array([0.1, 0.5, -0.2, 0.0]) + rng.standard_normal(n)
for lam in (1.0, 0.995):
    w = lam ** (n - 1 - np.arange(n))
    bw = np.linalg.solve(X.T @ (w[:, None] * X), X.T @ (w * y))
    for p0 in (1e8, 1e4):
        for sym in (False, True):
            b = np.zeros(k)
            Pm = np.eye(k) * p0
            for t in range(n):
                x = X[t]
                Px = Pm @ x
                g = Px / (lam + x @ Px)
                b = b + g * (y[t] - x @ b)
                Pm = (Pm - np.outer(g, Px)) / lam
                if sym:
                    Pm = 0.5 * (Pm + Pm.T)
            mineig = np.linalg.eigvalsh(0.5 * (Pm + Pm.T)).min()
            P(f"RLS lambda={lam} P0={p0:.0e} symmetrise={sym}: max |b_RLS - b_weightedLS| = {np.max(np.abs(b - bw)):.2e}; "
              f"min eigenvalue of P = {mineig:.4f}")
out.close()
