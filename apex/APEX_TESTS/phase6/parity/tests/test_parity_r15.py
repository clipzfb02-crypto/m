#!/usr/bin/env python3
"""DEV-88: the mechanical R-15 test on eta* (parity.r15_setup). Synthetic numbers only."""
import math
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import parity as M  # noqa: E402

N = 3000


def world(research, h=60, **edit):
    rng, c, bars = random.Random(3), 20000.0, []
    for _ in range(N):
        o, c = c, c + rng.choice((-1, 1)) * 0.25 * rng.randint(1, 60)
        bars.append({"high": max(o, c) + 1.0, "low": min(o, c) - 1.25, "close": c, "open": o})
    M.r15_setup(M.Side("P", 1, plots={}), M.Side("R", 1, plots={}), None)            # puts the reference modules on the path
    import numpy as np
    import pinets_store as ps
    import ref_s10_prior as s10
    col = [[b[k] for b in bars] for k in ("high", "low", "close")]
    lv = ps.lvr_series(*col)
    d = [0.02 + 7.0 * rng.random() for _ in range(N)]
    res = [research and not math.isnan(x) for x in lv]
    rv = [float(s10.f_eta(np.array([a]), x if r else 0.0, r, h)[0]) for a, x, r in zip(d, lv, res)]
    pv = [ps.eta_star(a, x if r else 0.0, r, h, s10) for a, x, r in zip(d, lv, res)]
    dp = list(d)
    if edit:
        i = edit["bar"]
        pv[i] *= 1 + edit.get("eta", 0.0)
        dp[i] *= 1 + edit.get("d", 0.0)
        rv[i] *= 1 + edit.get("r", 0.0)
    P = M.Side("P", N, plots={"t5 etaStarUp": pv, "t5 dUp": dp}, kind="pinets", meta={"pinets": edit.get("version", "0.13.1")})
    R = M.Side("R", N, records={"etaStarUp": rv, "dUp": d, "lvr": lv}, kind="sutr-engine", meta={"H": h})
    e = {"id": "etaStarUp", "module": "M17", "kind": "float", "r": "etaStarUp", "p": "t5 etaStarUp"}
    row = M._series_row(P, R, e, None, [(i, i, i) for i in range(N)], None, M.Residuals(), {}, M.r15_setup(P, R, bars))
    return row["verdict"], row["classes"]


class TestR15(unittest.TestCase):
    def test_storage_residuals_are_named_and_nothing_else(self):
        for research in (False, True):
            v, c = world(research)
            self.assertEqual((v, set(c)), (M.PASS, {"c:R-15"}), (research, c))        # the walk does hold such residuals
            for edit in ({"eta": 3e-9}, {"eta": -1e-6}, {"d": 1e-7, "eta": 3e-9}, {"r": 1e-7}):
                v, c = world(research, bar=120, **edit)
                self.assertEqual((v, c.get("unclassified")), (M.FAIL, 1), (research, edit, c))

    def test_another_version_has_no_rule(self):
        v, c = world(False, bar=120, version="0.13.2", eta=1e-6)
        self.assertEqual((v, set(c)), (M.FAIL, {"unclassified"}))
        self.assertGreater(c["unclassified"], 1)


if __name__ == "__main__":
    unittest.main()
