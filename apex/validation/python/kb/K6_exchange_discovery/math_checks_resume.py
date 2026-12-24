"""Derivation checks for the three K6 documents (written on the resumed attempt; descriptive / verification only, no
hypothesis tests). Each block states the identity and checks it numerically.
 (a) Epps effect from last-trade staleness: E[rho_hat(D)] ~= rho * (1 - s/D), s = 1/l1 + 1/l2 - 2/(l1+l2)  (Poisson trades)
 (b) Epps-implied effective staleness of the real pairs from the PD-T1 Epps curves (model-based, L4)
 (c) Component share under pure noise: CS1 -> s2^2/(s1^2+s2^2)  (vs the MATH-2ii VECM estimates)
 (d) WPC: Barclay-Hendershott form == the sign form used in PD-T3
 (e) ILS = 0.5 exactly when IS1/IS2 = CS1/CS2; ILS evaluated across the IS bounds
 (f) instrument identities: cost of carry, put-call parity, BS gamma by finite difference, bond duration/DV01
 (g) CME Allocation edge case: every pro-rata allocation rounds to zero iff Q*max(q) < 2*sum(q)
 (h) ES-MES 1m last-trade basis: persistence (AR(1)) and size in ticks (descriptive)"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy.stats import norm
from k6common import dump, ret_frame, grid_pair, OUT

out = {}
# (a)
mc = json.load(open(os.path.join(OUT, "math_checks.json")))["epps_sim"]
m1, m2 = mc["mean_gap_s"]
s = m1 + m2 - 2 / (1 / m1 + 1 / m2)
out["a_epps_formula"] = {"staleness_s": s, "rows": {D: {"sim": mc["rho_hat_by_minutes"][str(D)],
                                                        "formula": round(0.9 * max(0.0, 1 - s / (60 * D)), 4)}
                                                    for D in (1, 2, 5, 15, 30, 60)}}
# (b)
pd1 = json.load(open(os.path.join(OUT, "pd_t1_leadlag.json")))
imp = {}
for pair in ("ES<-NQ", "ES<-MES", "MBT<-BTC"):
    e = pd1[pair]["epps"]
    r1, r60 = e["1"]["rho0"], e["60"]["rho0"]
    imp[pair] = {"rho_1m": r1, "rho_60m": r60, "implied_staleness_s": round(60 * (1 - r1 / r60) / (1 - 1 / 60), 2)}
out["b_epps_implied_staleness"] = imp
# (c)
out["c_cs_noise"] = {"theory_CS1_var_ratio4": 4 / 5, "vecm_estimate_p2": 0.806, "posthoc_p1_p30": [0.7991, 0.7888]}
# (d)
rng = np.random.default_rng(1)
R = rng.standard_t(4, size=(500, 46)) * 1e-3
Rd = R.sum(1)
w_sign = (np.sign(Rd)[:, None] * R).sum(0) / np.abs(Rd).sum()
w_bh = ((np.abs(Rd) / np.abs(Rd).sum())[:, None] * (R / Rd[:, None])).sum(0)
out["d_wpc_equivalence_maxabsdiff"] = float(np.max(np.abs(w_sign - w_bh)))
# (e)
def ils(is1, cs1):
    a = abs(is1 / (1 - is1) * (1 - cs1) / cs1); b = abs((1 - is1) / is1 * cs1 / (1 - cs1)); return a / (a + b)
out["e_ils"] = {"ILS_at_IS_eq_CS(0.806)": ils(0.806, 0.806), "ILS_at_mid(0.6707)": ils(0.6707, 0.806),
                "ILS_over_IS_bounds": [ils(0.3744, 0.806), ils(0.967, 0.806)]}
# (f)
S, K, r, q, T, sig = 100.0, 95.0, 0.04, 0.013, 0.5, 0.2
F = S * np.exp((r - q) * T)
def bs(S_, call=True):
    d1 = (np.log(S_ / K) + (r - q + sig ** 2 / 2) * T) / (sig * np.sqrt(T)); d2 = d1 - sig * np.sqrt(T)
    c = S_ * np.exp(-q * T) * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)
    p = K * np.exp(-r * T) * norm.cdf(-d2) - S_ * np.exp(-q * T) * norm.cdf(-d1)
    return c if call else p
C, P = bs(S), bs(S, False)
h = 0.01
gamma_fd = (bs(S + h) - 2 * C + bs(S - h)) / h ** 2
d1 = (np.log(S / K) + (r - q + sig ** 2 / 2) * T) / (sig * np.sqrt(T))
gamma_cf = np.exp(-q * T) * norm.pdf(d1) / (S * sig * np.sqrt(T))
# 10y 4% semi-annual bond at 4.5% yield: price, modified duration, DV01 by bumping
cf = np.r_[np.full(19, 2.0), 102.0]; tt = np.arange(1, 21) / 2
def price(y): return float((cf / (1 + y / 2) ** (2 * tt)).sum())
p0 = price(0.045); dv01 = (price(0.0449) - price(0.0451)) / 2
macd = float((tt * cf / (1 + 0.045 / 2) ** (2 * tt)).sum() / p0); modd = macd / (1 + 0.045 / 2)
out["f_instruments"] = {"carry_F": F, "parity_lhs_C_minus_P": C - P, "parity_rhs": S * np.exp(-q * T) - K * np.exp(-r * T),
                        "gamma_closed_form": gamma_cf, "gamma_finite_diff": gamma_fd,
                        "bond_price": p0, "mod_duration": modd, "dv01_bump_per_100": dv01,
                        "dv01_from_duration": modd * p0 * 1e-4}
# (g)
def cme_alloc(Q, qs):
    a = np.floor(Q * np.array(qs) / sum(qs)); a[a < 2] = 0; return a, Q - a.sum()
ex = {}
for Q, qs in ((3, [5, 5, 5]), (10, [5, 5, 5]), (7, [20, 1, 1])):
    a, resid = cme_alloc(Q, qs)
    ex[f"Q={Q},q={qs}"] = {"prorata": a.tolist(), "fifo_residual": float(resid),
                           "all_zero_predicted": bool(Q * max(qs) < 2 * sum(qs))}
out["g_cme_allocation"] = ex
# (h)
G = grid_pair(ret_frame("ES"), ret_frame("MES"))
z = np.log(G["close_a"]) - np.log(G["close_b"])
ok = G["sync"][1:] & G["sync"][:-1] & (G["run"][1:] == G["run"][:-1])
z1, z0 = z[1:][ok], z[:-1][ok]
zc0, zc1 = z0 - np.nanmean(z0), z1 - np.nanmean(z1)
ticks = (np.exp(z) - 1) * G["close_b"] / 0.25
tk = ticks[G["sync"]]
out["h_es_mes_basis"] = {"ar1": float((zc0 @ zc1) / (zc0 @ zc0)), "sd_ticks": float(np.nanstd(tk)),
                         "share_zero_ticks": float(np.nanmean(np.abs(np.round(tk)) == 0)),
                         "share_abs_le_1tick": float(np.nanmean(np.abs(np.round(tk)) <= 1)), "n": int(len(z1)),
                         "vecm_implied_ar1": 1 + (-0.3058) - 0.6569}
dump("math_checks_resume.json", out)
print(json.dumps(out, indent=1, default=float))
