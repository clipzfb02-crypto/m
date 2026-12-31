"""Test 18, TREND-EWMA (coder b)."""
import numpy as np
from numba import njit

from slowtrend_b import MULT, RISK, YEAR, build, el, ew_mean, ew_sd

META = el.meta("t18")
RULE = dict(speeds=((8, 32, 5.30), (16, 64, 3.75), (32, 128, 2.65), (64, 256, 1.87)), fdm=1.10, cap=20.0,
            sd_span=32, buffer=0.10, first=500)


def lam(span):
    return 1.0 - 2.0 / (span + 1.0)


@njit
def follow_band(target, width, start):
    """Trade only when the holding lies outside target +/- width, and then only to the nearer edge."""
    out, w = np.zeros(len(target)), 0.0
    for t in range(start, len(target)):
        lo, hi = target[t] - width[t], target[t] + width[t]
        if w < lo:
            w = lo
        elif w > hi:
            w = hi
        out[t] = w
    return out


def run(P=None, end=None):
    p = {**RULE, **(P or {})}

    def decide(m, share):
        L, n = m["level_total"], len(m["level_total"])
        change = np.where(np.isnan(m["ret"]), np.nan, np.r_[np.nan, np.diff(L)])
        if n < 3:
            return np.zeros(n), np.zeros(n), {}
        sd = ew_sd(change, lam(p["sd_span"]))
        with np.errstate(divide="ignore", invalid="ignore"):
            fc = [np.clip(k * (ew_mean(L, lam(a)) - ew_mean(L, lam(b))) / sd, -p["cap"], p["cap"]) for a, b, k in p["speeds"]]
            comb = np.clip(p["fdm"] * np.mean(fc, axis=0), -p["cap"], p["cap"])
            full = share * MULT * RISK / (sd / L * np.sqrt(YEAR))        # the position at a forecast of 10
        s = p["first"] - 1                                               # row of the 500th close
        band = p["buffer"] * full
        return (follow_band(comb / 10 * full, band, s), follow_band(full, band, s),
                {"sd": sd, "forecasts": np.array(fc), "combined": comb, "full": full})

    return build(decide, p["first"], META, end)
