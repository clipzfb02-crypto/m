"""Test 19, TSMOM-12 (coder b)."""
import numpy as np

from slowtrend_b import MULT, RISK, YEAR, build, el, ew_sd

META = el.meta("t19")
RULE = dict(lookback=252, com=60, slices=21, first=313)


def run(P=None, end=None):
    p = {**RULE, **(P or {})}
    first = max(p["first"], p["lookback"] + p["com"] + 1)

    def decide(m, share):
        L, n = m["level"], len(m["level"])
        if n < first:
            return np.zeros(n), np.zeros(n), {}
        k = p["slices"]
        vol = ew_sd(m["ret"], p["com"] / (1.0 + p["com"])) * np.sqrt(YEAR)
        ret = np.r_[np.full(p["lookback"], np.nan), L[p["lookback"]:] / L[:-p["lookback"]] - 1]
        # slice j is reset on own days with number % 21 == j and keeps that weight until its next turn
        sizes, signs = np.zeros(k), np.zeros(k)
        dec, dec_long = np.zeros(n), np.zeros(n)
        for t in range(first - 1, n):
            j = t % k
            sizes[j] = share[t] * MULT * RISK / vol[t] / k
            signs[j] = np.sign(ret[t])
            dec[t], dec_long[t] = (sizes * signs).sum(), sizes.sum()
        return dec, dec_long, {"vol": vol, "ret_lookback": ret}

    return build(decide, first, META, end)
