"""Derivation checks for MARKET_PARTICIPANTS_AND_INSTRUMENTS.md (written on the resumed attempt; verification only, no
hypothesis tests, no market data). Each block states an identity and checks it numerically.
 (i)   leveraged ETF with daily reset: ln(LETF_T/LETF_0) ~= L*ln(I_T/I_0) - L(L-1)/2 * sum(r_t^2)   (second order)
 (ii)  futures vs spot under cost of carry: dlnF = dlnS - (r-q)dt  (the 'roll yield' of a held future in contango is negative)
 (iii) perpetual funding at the default 0.01% per 8h: simple and compounded annual carry
 (iv)  margin arithmetic: adverse move that consumes the initial margin = 1/L; ESMA-style 50% close-out at 0.5/L
 (v)   par swap rate on a flat curve: s = (1 - DF_n) / sum(tau_i * DF_i) equals the curve's periodic rate
 (vi)  Treasury-futures conversion factor as 'price per 1 of par at a 6% yield' (approximation: CME's maturity rounding
       rules are not implemented); CF > 1 iff coupon > 6%
 (vii) micro vs E-mini: same price grid, notional ratio 1/10 (ES/MES 50/5, NQ/MNQ 20/2) -> tick value ratio 1/10"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from k6common import dump

out = {}
rng = np.random.default_rng(20261204)
# (i)
r = rng.normal(0.0003, 0.012, 252 * 3)          # three years of daily index returns, ~19% annual vol
I = np.cumprod(1 + r)
res = {}
for L in (2.0, 3.0, -1.0, -2.0):
    letf = np.cumprod(1 + L * r)
    exact = float(np.log(letf[-1]))
    approx = float(L * np.log(I[-1]) - L * (L - 1) / 2 * np.sum(r ** 2))
    naive = float(L * np.log(I[-1]))
    res[str(L)] = {"exact_log_return": exact, "second_order": approx, "naive_L_times_index": naive,
                   "decay_term": float(-L * (L - 1) / 2 * np.sum(r ** 2))}
out["i_letf"] = {"index_log_return": float(np.log(I[-1])), "sum_r2": float(np.sum(r ** 2)), "by_L": res}
# (ii)
S0, rr, q, T = 5000.0, 0.043, 0.013, 0.25
t = np.linspace(0, T, 64)
S = S0 * np.exp(np.cumsum(np.r_[0, rng.normal(0, 0.01, len(t) - 1)]))
F = S * np.exp((rr - q) * (T - t))
dlnF, dlnS = np.diff(np.log(F)), np.diff(np.log(S))
out["ii_carry"] = {"max_abs_dev_dlnF_minus_(dlnS-(r-q)dt)": float(np.max(np.abs(dlnF - (dlnS - (rr - q) * np.diff(t))))),
                   "basis_at_expiry": float(F[-1] - S[-1]), "carry_over_life_bp": float(1e4 * (rr - q) * T)}
# (iii)
f = 0.0001
out["iii_funding"] = {"simple_annual": f * 3 * 365, "compounded_annual": (1 + f) ** (3 * 365) - 1}
# (iv)
out["iv_margin"] = {str(L): {"move_to_lose_initial_margin_pct": 100 / L, "move_to_50pct_closeout_pct": 50 / L}
                    for L in (2, 5, 10, 20, 30)}
# (v)
y = 0.04; tau = 0.5; n = 20
DF = (1 + y * tau) ** -np.arange(1, n + 1)
out["v_par_swap"] = {"par_rate": float((1 - DF[-1]) / (tau * DF.sum())), "curve_rate": y}
# (vi)
def cf(coupon, years):
    k = int(round(years * 2)); c = coupon / 2 * 100
    cfl = np.r_[np.full(k - 1, c), 100 + c]
    return float((cfl / 1.03 ** np.arange(1, k + 1)).sum() / 100)
out["vi_conversion_factor"] = {f"coupon {c:.3f}, {yrs}y": cf(c, yrs) for c, yrs in
                               ((0.06, 10), (0.04, 10), (0.04, 20), (0.08, 10), (0.04375, 9.5))}
# (vii)
out["vii_micro"] = {"ES_tick_value": 0.25 * 50, "MES_tick_value": 0.25 * 5, "NQ_tick_value": 0.25 * 20,
                    "MNQ_tick_value": 0.25 * 2, "ratio": (0.25 * 5) / (0.25 * 50)}
dump("math_checks_instruments.json", out)
print(json.dumps(out, indent=1, default=float))
