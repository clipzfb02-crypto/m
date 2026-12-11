"""POST-HOC diagnostics for PD-T1 (NOT pre-registered; written after seeing PD-T1 output):
(1) are the symmetric rho(+9) ~ rho(-9) peaks explained by each series' own autocorrelation at lag 9?
(2) is the negative tail rho(1) after large NQ moves an own-reversal effect (controlling for r_ES,t-1)?"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from k6common import ret_frame, grid_pair, lag_pairs, hac_slope_t, dump

out = {}
G = grid_pair(ret_frame("ES"), ret_frame("NQ"))
# (1) own ACF on the synchronous grid, lags 1..12
for tag, nm in (("a", "ES"), ("b", "NQ")):
    H = dict(G); H["r_b"] = G[f"r_{tag}"]; H["r_a"] = G[f"r_{tag}"]
    acf = {}
    for k in range(1, 13):
        t, s = lag_pairs(H, k)
        x, y = H["r_a"][t], H["r_b"][s]
        _, tt = hac_slope_t(y, x)
        acf[k] = [round(float(np.corrcoef(x, y)[0, 1]), 4), round(float(tt), 2)]
    out[f"own_acf_{nm}"] = acf
# implied cross-correlation at lag 9 if it came only through own ACF: rho0 * acf9 (first-order approximation)
t0, s0 = lag_pairs(G, 0)
rho0 = float(np.corrcoef(G["r_a"][t0], G["r_b"][s0])[0, 1])
out["rho0"] = rho0
out["implied_rho9_from_own_acf"] = {"via_ES": rho0 * out["own_acf_ES"][9][0], "via_NQ": rho0 * out["own_acf_NQ"][9][0]}
# (2) tail regression controlling own lag
n = len(G["time"]); t = np.arange(1, n)
ok = G["sync"][t] & G["sync"][t - 1] & (G["run"][t] == G["run"][t - 1])
t = t[ok]
y = G["r_a"][t]; xq = G["r_b"][t - 1]; xo = G["r_a"][t - 1]
thr = np.quantile(np.abs(xq), 0.99); m = np.abs(xq) >= thr
X = np.column_stack([np.ones(m.sum()), xq[m], xo[m]])
b = np.linalg.lstsq(X, y[m], rcond=None)[0]
u = y[m] - X @ b
Q = np.linalg.inv(X.T @ X); V = Q @ (X * u[:, None]).T @ (X * u[:, None]) @ Q
out["tail_regression_ES_on_NQlag1_ESlag1"] = {"n": int(m.sum()), "b_NQlag1": float(b[1]), "t_NQlag1": float(b[1] / np.sqrt(V[1, 1])),
                                               "b_ESlag1": float(b[2]), "t_ESlag1": float(b[2] / np.sqrt(V[2, 2])),
                                               "corr_NQlag1_ESlag1_in_tail": float(np.corrcoef(xq[m], xo[m])[0, 1])}
dump("pd_t1_posthoc.json", out)
import json; print(json.dumps(out, indent=1))
