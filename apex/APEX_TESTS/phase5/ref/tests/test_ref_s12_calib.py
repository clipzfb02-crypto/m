#!/usr/bin/env python3
"""Tests of ref_s12_calib (BUILD_PLAN S12, M21 Calibration).

Groups:
  1 constants and closed-form statistics against apex_math_reference.py and the worked examples EX-18..EX-21;
  2 the IRLS slope, the K4 interval, the ECE readout, buckets, sessions, HOLE flags;
  3 resolution: brute force, the shifted O(1) read after skipped bars, late (> 400) and HOLE discards, strict hits,
    and a cross-check of y / V / deff / clause (c) against the formulas of rt_math_gate_sim.py;
  4 the window: path A (ring with running sums) == path B (direct recompute) on real data, with window eviction
    and with forced full-ring eviction; the stress constants (B_max <= 253 over the whole input range);
  5 the export: alert stream round trip, check() on a synthetic harness JSON (match and three planted faults),
    the "%" scan, the skip-data writer;
  6 the PineTS twin (tests/fixtures/s12_probe.pine) end to end on NQ 1h and on a skip-data copy.
Groups 4-6 are skipped, with a reason, when a data file, node or the harness is missing.
Run: $SP/apexvenv/bin/python -I -m unittest discover -s apex/APEX_TESTS/phase5/ref/tests -p 'test_ref_s12*'
"""
from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.dirname(HERE)
sys.path.insert(0, REF)
MATH_DIR = os.path.abspath(os.path.join(REF, "..", "..", "math"))
sys.path.insert(0, MATH_DIR)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import ref_s12_calib as R  # noqa: E402
import refcommon as rc  # noqa: E402

try:
    import apex_math_reference as M  # noqa: E402
except Exception:  # pragma: no cover
    M = None

NODE = shutil.which("node")
PROBE = os.path.join(HERE, "fixtures", "s12_probe.pine")
HARNESS_OK = NODE is not None and os.path.isfile(rc.RUN_PINETS) and os.path.isdir(
    os.path.join(os.path.dirname(rc.RUN_PINETS), "node_modules", "pinets"))


def has_data(*ids):
    try:
        return all(os.path.isfile(rc.data_path(i)) for i in ids)
    except Exception:
        return False


# =====================================================================================================
# 1. Constants and closed forms
# =====================================================================================================
class TestConstants(unittest.TestCase):
    def test_ex19_u(self):
        for v, want in ((10, 11.56), (100, 30.38), (1000, 103.50), (10000, 359.35)):
            self.assertAlmostEqual(R.u_cs(v), want, places=2)
            if M:
                self.assertEqual(R.u_cs(v), M.u_cs(v))
        self.assertEqual(R.u_cs(-5.0), R.u_cs(0.0))
        self.assertTrue(math.isnan(R.u_cs(float("nan"))))

    def test_ex18_oe50_and_pav(self):
        raw, proj = R.oe50_shifts([200] * 7, [130] * 7, [120] * 7)
        self.assertAlmostEqual(raw[0], 0.04, places=12)
        n = np.full(7, 300.0)
        E = np.zeros(7)
        K = np.array([0, 0, 0, 0.07 * 350, 0, 0, 0])
        raw, proj = R.oe50_shifts(n, K, E)
        np.testing.assert_allclose(raw, [0, 0, 0, 0.07, 0, 0, 0], atol=1e-15)
        np.testing.assert_allclose(proj, [0.0175] * 4 + [0, 0, 0], atol=1e-15)
        self.assertTrue(np.all(np.diff(proj) <= 0))
        _, same = R.oe50_shifts(n, K, E, pav=False)
        np.testing.assert_array_equal(same, raw)

    @unittest.skipUnless(M, "apex_math_reference not importable")
    def test_pav_equals_math_reference(self):
        rng = np.random.default_rng(12)
        for _ in range(300):
            v = rng.normal(0, 0.05, 7)
            w = rng.integers(50, 3000, 7).astype(float)
            out = R.pav_nonincreasing(v.tolist(), w.tolist())
            self.assertEqual(out, M.pav_nonincreasing(v.tolist(), w.tolist()))
            self.assertTrue(all(out[i] >= out[i + 1] for i in range(6)))
            self.assertAlmostEqual(float(np.dot(out, w)), float(np.dot(v, w)), places=9)

    def test_p_disp_clamp(self):
        np.testing.assert_allclose(R.p_disp([0.995, 0.005, 0.5], [0.01, -0.01, 0.02]), [0.99, 0.01, 0.52])

    @unittest.skipUnless(M, "apex_math_reference not importable")
    def test_horizon_constants_vs_math(self):
        for H in M.H_GRID + M.H_CUSTOM:
            for tfs in (60, 300, 900, 3600, 14400, 86400):
                bd = M.rnd(86400 / tfs)
                for wc in (None, 5_000, 20_000):
                    c = R.horizon_constants(H, tfs, "CRYPTO", W_cal=wc)
                    self.assertEqual(c["S_p"], M.S_p(H))
                    self.assertEqual(c["W_cal"], M.W_cal(H) if wc is None else wc)
                    self.assertEqual(c["pending_bound"], M.pending_bound(H))
                    self.assertEqual(c["W_blk_formula"], float(M.W_blk(H, bd, wc, floor=False)))
                    self.assertEqual(c["W_blk"], float(M.W_blk(H, bd, wc)))
                    # ARCH §20.2 R-40: MATH F-48 and apex_math_reference carry + 3 and the ceil(W_cal / 250) floor
                    # (until 2026-12-06 deviation X8, tested as M.B_max + 1 where the floor did not bind)
                    self.assertEqual(c["B_max"], M.B_max(H, bd, wc))
                    self.assertLessEqual(c["B_max"], R.B_MAX_LIMIT)

    def test_ex21_style_values_and_stress(self):
        c = R.horizon_constants(60, 3600, "CME")
        self.assertEqual((c["S_p"], c["W_cal"], c["W_blk"], c["W_blk_tau"], c["B_max"], c["pending_bound"]),
                         (5, 10000, 240.0, 353, 45, 182))
        self.assertEqual(R.horizon_constants(40, 3600, "CME")["pending_bound"], 210)
        for tfs in (14400, 86400):
            c = R.horizon_constants(5, tfs, "CRYPTO", W_cal=20000)
            self.assertEqual((c["W_blk"], c["W_blk_floor"], c["B_max"], c["ring_floats"]), (80.0, 80, 253, 36432))
            self.assertTrue(c["floor_binds"])

    def test_b_max_bound_over_input_range(self):
        worst = 0
        for H in list(range(5, 121)):
            for W in range(5000, 20001, 500):
                for tfs in (60, 300, 900, 3600, 14400, 86400, 604800):
                    worst = max(worst, R.horizon_constants(H, tfs, "CME", W_cal=W)["B_max"])
        self.assertEqual(worst, R.B_MAX_LIMIT)

    def test_rho_tpl(self):
        self.assertEqual(R.rho_tpl("CME", 3600), 0.68)
        self.assertEqual(R.rho_tpl("FX", 300), 0.71)
        self.assertEqual(R.rho_tpl("EQUITY", 300), 0.19)
        self.assertEqual(R.rho_tpl("CME", 86400), 0.71)
        self.assertEqual(R.rho_tpl("CME", 604800), 1.0)
        self.assertEqual(R.rho_tpl("CRYPTO", 3600), 1.0)
        self.assertEqual(R.rho_tpl(None, 3600), 1.0)

    def test_variance_running_form_equals_direct(self):
        rng = np.random.default_rng(3)
        Ng = rng.integers(20, 200, 40).astype(float)
        Sg = rng.normal(0, 5, 40)
        G = len(Ng)
        e = Sg.sum() / Ng.sum()
        direct = G / (G - 1) * np.sum((Sg - Ng * e) ** 2)
        run = R.group_variance(G, float(np.sum(Sg * Sg)), float(np.sum(Sg * Ng)), float(np.sum(Ng * Ng)),
                               float(Sg.sum()), float(Ng.sum()))
        self.assertAlmostEqual(run, direct, delta=1e-9 * direct)
        self.assertTrue(math.isnan(R.group_variance(1, 1, 1, 1, 1, 1)))
        self.assertEqual(R.deff_of(10.0, 20.0), 1.0)
        self.assertEqual(R.deff_of(60.0, 20.0), 3.0)
        self.assertTrue(math.isnan(R.deff_of(float("nan"), 2.0)))


# =====================================================================================================
# 2. Slope, interval, ECE, buckets, sessions, HOLE
# =====================================================================================================
class TestReadouts(unittest.TestCase):
    def test_irls_recovers_slope_and_solves_score_equations(self):
        rng = np.random.default_rng(5)
        p = rng.uniform(0.02, 0.98, 200000)
        x = np.log(p / (1 - p))
        y = (rng.random(len(p)) < 1 / (1 + np.exp(-(0.1 + 1.1 * x)))).astype(float)
        j, xx = R.logit_bin(p)
        n = np.bincount(j, minlength=20).astype(float)
        k = np.bincount(j, weights=y, minlength=20)
        sx = np.bincount(j, weights=xx, minlength=20)
        r = R.irls_slope(n, k, sx)
        self.assertTrue(r["ok"])
        self.assertAlmostEqual(r["b"], 1.1, delta=0.03)
        m = n > 0
        xb = sx[m] / n[m]
        mu = 1 / (1 + np.exp(-(r["a"] + r["b"] * xb)))
        self.assertLess(abs(np.sum(k[m] - n[m] * mu)), 1e-3)
        self.assertLess(abs(np.sum(xb * (k[m] - n[m] * mu))), 1e-3)

    def test_irls_fail_cases(self):
        self.assertFalse(R.irls_slope([10] + [0] * 19, [5] + [0] * 19, [0.1] + [0] * 19)["ok"])
        # perfect separation: the slope diverges, no convergence in 25 iterations (or a degenerate weight)
        n = np.zeros(20)
        k = np.zeros(20)
        sx = np.zeros(20)
        n[[2, 17]] = 100
        k[17] = 100
        sx[2], sx[17] = -300.0, 300.0
        self.assertFalse(R.irls_slope(n, k, sx)["ok"])

    def test_k4_interval_ex20(self):
        self.assertAlmostEqual(R.k4_interval(0.64, 900, 5), 0.0701, places=4)
        self.assertEqual(R.k4_interval(0.5, 1e6, 1), 0.05)
        self.assertTrue(math.isnan(R.k4_interval(0.5, 0, 1)))

    def test_ece(self):
        n = np.array([0, 100, 0, 0, 0, 100, 0, 0, 0, 0], float)
        sy = np.array([0, 20, 0, 0, 0, 50, 0, 0, 0, 0], float)
        sp = np.array([0, 15, 0, 0, 0, 55, 0, 0, 0, 0], float)
        ece, fl = R.ece_readout(n, sy, sp, 1.0)
        self.assertAlmostEqual(ece, 0.5 * 0.05 + 0.5 * 0.05)
        want = 0.5 * math.sqrt(2 / math.pi) * (math.sqrt(0.15 * 0.85 / 100) + math.sqrt(0.55 * 0.45 / 100))
        self.assertAlmostEqual(fl, want)

    def test_buckets(self):
        d = [0.2499, 0.25, 0.7499, 0.75, 1.75, 2.4999, 5.0, 5.9999, 6.0, 6.0001, float("nan")]
        np.testing.assert_array_equal(R.bucket_of(d, "raw"), [0, 1, 1, 2, 4, 4, 7, 7, 7, 0, 0])
        if M:
            for x in np.linspace(0.25, 6.0, 2301):
                mb = M.bucket(float(x))
                self.assertEqual(int(R.bucket_of([x], "raw")[0]), (mb + 1) if mb is not None else 0)
        # the 9-decimal operator rounding moves a value 1e-12 below an edge onto the edge
        self.assertEqual(int(R.bucket_of([0.75 - 1e-12], "tv9")[0]), 2)
        self.assertEqual(int(R.bucket_of([0.75 - 1e-12], "raw")[0]), 1)

    def test_logit_and_prob_bins(self):
        j, x = R.logit_bin([0.001, 0.01, 0.5, 0.99, 0.999])
        self.assertEqual(j.tolist(), [0, 0, 10, 19, 19])
        self.assertEqual(R.prob_bin([0.0, 0.0999, 0.1, 0.95, 1.0]).tolist(), [0, 0, 1, 9, 9])

    def test_session_bucket_dst(self):
        def ms(s):
            return int(pd.Timestamp(s, tz="UTC").value // 1_000_000)
        cases = [("2025-01-15 00:00", 0),   # 09:00 Tokyo
                 ("2025-01-15 04:00", 3),   # 13:00 Tokyo, before London
                 ("2025-01-15 07:00", 1),   # 07:00 London (GMT)
                 ("2025-07-15 06:00", 1),   # 07:00 London (BST)
                 ("2025-07-15 13:30", 2),   # 09:30 New York (EDT)
                 ("2025-01-15 14:30", 2),   # 09:30 New York (EST)
                 ("2025-01-15 17:00", 3),   # 12:00 New York: lunch gap
                 ("2025-01-15 18:30", 2),   # 13:30 New York
                 ("2025-01-15 21:00", 3)]   # 16:00 New York
        got = R.session_bucket([ms(s) for s, _ in cases]).tolist()
        self.assertEqual(got, [w for _, w in cases])

    def test_hole_flags(self):
        H1 = 3_600_000
        t = np.array([0, 1, 2, 3, 8, 9], dtype=np.int64) * H1     # a 4 h gap (bar 3 close -> bar 4 open)
        self.assertEqual(R.hole_flags(t, H1, None, "dt").tolist(), [False] * 6)
        t2 = np.array([0, 1, 2, 3, 9, 10], dtype=np.int64) * H1    # 5 h gap
        self.assertEqual(R.hole_flags(t2, H1, None, "dt").tolist(), [False] * 4 + [True, False])
        self.assertEqual(R.hole_flags(t2, H1, None, "none").tolist(), [False] * 6)
        # a CME weekend (Fri 17:00 -> Sun 18:00 New York) is a scheduled break, not a HOLE
        fri = int(pd.Timestamp("2025-01-17 21:00", tz="UTC").value // 1_000_000)   # 16:00 New York
        sun = int(pd.Timestamp("2025-01-19 23:00", tz="UTC").value // 1_000_000)   # 18:00 New York
        tw = np.array([fri - H1, fri, sun, sun + H1], dtype=np.int64)
        self.assertEqual(R.hole_flags(tw, H1, "CME", "template").tolist(), [False] * 4)
        self.assertTrue(R.hole_flags(tw, H1, "CME", "dt")[2])

    def test_gate_clauses_and_hysteresis(self):
        acc = np.zeros(R.N_STATS)
        Q = np.zeros((len(R.GROUPS), 3))
        n, k = 20000.0, 10000.0
        acc[R.I_N], acc[R.I_K], acc[R.I_S], acc[R.I_SV] = n, k, 0.0, 5000.0
        acc[R.I_DISTINCT] = 3000
        acc[R.I_TERC + 3], acc[R.I_TERC + 4], acc[R.I_TERC + 5] = 8000, 0.0, 2000
        acc[R.I_SESS + 9], acc[R.I_SESS + 10], acc[R.I_SESS + 11] = 5000, 0.0, 1250
        G = 40
        # per group V = G/(G-1) * sum (S_g - N_g e)^2 with e = 0: set sum S_g^2 to give V = 2 * SV
        for gi, (_, i_n, _) in enumerate(R.GROUPS):
            Q[gi] = (2.0 * max(acc[i_n], 1) * 0.25 * (G - 1) / G, 0.0, (acc[i_n] / G) ** 2 * G)
        slope = {"b": 1.0, "ok": True}
        kw = dict(span=5000, g_t=1, s_t=3, sess_applies=True, slope=slope)
        g = R.evaluate_gate(acc, Q, G, prev_on=False, **kw)
        self.assertAlmostEqual(g["deff"], 2.0)
        self.assertTrue(g["a"] and g["c"] and g["d"] and g["e"] and g["e2"] and g["f"] and g["k4On"])
        # b = 0.78: fails the ON band, holds the OFF band
        kw["slope"] = {"b": 0.78, "ok": True}
        self.assertFalse(R.evaluate_gate(acc, Q, G, prev_on=False, **kw)["k4On"])
        self.assertTrue(R.evaluate_gate(acc, Q, G, prev_on=True, **kw)["k4On"])
        kw["slope"] = {"b": 0.74, "ok": True}
        self.assertFalse(R.evaluate_gate(acc, Q, G, prev_on=True, **kw)["k4On"])
        kw["slope"] = slope
        # (e) fails while the tercile is na
        self.assertFalse(R.evaluate_gate(acc, Q, G, prev_on=False, **{**kw, "g_t": float("nan")})["e"])
        # (a): G < 20
        self.assertFalse(R.evaluate_gate(acc, Q, 19, prev_on=True, **kw)["a"])
        # (c) between 0.05 and 0.06: ON fails, hold keeps it on (sum N_g^2 = 0 keeps V independent of S here)
        acc2 = acc.copy()
        Q2 = Q.copy()
        Q2[:, 2] = 0.0
        u = R.u_cs(g["V"]) / n
        acc2[R.I_S] = (0.055 - u) * n
        g2 = R.evaluate_gate(acc2, Q2, G, prev_on=False, **kw)
        self.assertFalse(g2["c"])
        self.assertTrue(g2["c_hold"])
        self.assertTrue(R.clause_g(300, 2.0))
        self.assertFalse(R.clause_g(299, 2.0))

    def test_drift_latch(self):
        f = R.drift_step(False, 1000, 300.0, 100.0)
        self.assertTrue(f)
        self.assertTrue(R.drift_step(True, 1000, 20.0, 100.0))
        self.assertFalse(R.drift_step(True, 1000, 5.0, 100.0))


# =====================================================================================================
# 3. Resolution
# =====================================================================================================
def _probes(rows):
    return pd.DataFrame(rows, columns=["bar0", "side", "b", "P"])


class TestResolution(unittest.TestCase):
    def setUp(self):
        n = 1200
        self.high = np.full(n, 100.0)
        self.low = np.full(n, 90.0)
        self.eng = np.ones(n, bool)
        self.hole = np.zeros(n, bool)

    def test_window_excludes_issue_bar_and_strict_hit(self):
        H = 5
        self.high[10] = 120.0          # the issue bar itself: not in (t0, t0 + H]
        self.high[13] = 110.0          # inside
        self.high[16] = 130.0          # bar t0 + H + 1: outside
        pr = _probes([(10, 1, 3, 110.0), (10, 1, 4, 109.99), (10, 1, 5, 115.0), (10, -1, 2, 90.0)])
        r = R.resolve_probes(pr, self.high, self.low, self.eng, self.hole, H, compare="raw")
        self.assertEqual(r["resBar"].tolist(), [15] * 4)
        self.assertEqual(r["y"].tolist(), [0, 1, 0, 0])     # an exact touch (110 = P, 90 = P) is not a hit
        self.assertEqual(r["yO1"].tolist(), r["y"].tolist())

    def test_late_resolution_and_discards(self):
        H = 5
        self.eng[15:18] = False        # resolution bar 15 skipped -> resolves at 18 with lag 3
        self.high[14] = 111.0
        self.high[18] = 140.0          # after t0 + H: must not count (the shifted read)
        self.eng[100:520] = False      # a run longer than 400 bars
        self.hole[700] = True
        pr = _probes([(10, 1, 3, 110.0), (12, 1, 3, 139.0), (96, 1, 3, 101.0), (697, 1, 3, 101.0),
                      (700, 1, 3, 101.0), (1197, 1, 3, 101.0)])
        r = R.resolve_probes(pr, self.high, self.low, self.eng, self.hole, H, compare="raw")
        self.assertEqual(r["resBar"].tolist()[:2], [18, 18])
        self.assertEqual(r["lag"].tolist()[:2], [3, 1])
        self.assertEqual(r["y"].tolist()[:2], [1, 0])
        self.assertEqual(int(r["status"][2]), R.LATE)       # due 101, next engine bar 520: lag 419 > 400
        self.assertEqual(int(r["status"][3]), R.HOLE)       # HOLE at 700 in (697, 702]
        self.assertEqual(int(r["status"][4]), R.KEPT)       # HOLE on the issue bar itself is outside (t0, t0 + H]
        self.assertEqual(int(r["status"][5]), R.PENDING)
        r2 = R.resolve_probes(pr, self.high, self.low, self.eng, self.hole, H, late_max=500, compare="raw")
        self.assertEqual(int(r2["status"][2]), R.KEPT)

    def test_against_gate_sim_formulas(self):
        """y, V, deff and clause (c) written as in rt_math_gate_sim.py (a zero-drift Gaussian walk, probes at the
        bucket midpoints, blocks of Wb bars keyed on the issue bar) against resolve_probes / window_bruteforce."""
        from numpy.lib.stride_tricks import sliding_window_view as swv
        rng = np.random.default_rng(20261203)
        H, Sp, N, nsub, sig, Wb = 60, 5, 6000, 4, 0.625, 240
        mids = np.array([0.5, 1.0, 1.5, 2.125, 3.0, 4.25, 5.5])
        inc = rng.normal(0, sig / np.sqrt(nsub), size=(N, nsub))
        path = np.cumsum(inc.ravel()).reshape(N, nsub)
        close, hi, lo = path[:, -1], path.max(1), path.min(1)
        issue = np.arange(0, N - H, Sp)
        up = swv(hi[1:], H)[issue].max(1) - close[issue]
        dn = close[issue] - swv(lo[1:], H)[issue].min(1)
        y = np.stack([(up[:, None] > mids), (dn[:, None] > mids)], 1).astype(float)   # issue, side, bucket
        # the sim's statistics, verbatim in form
        pp = np.clip(np.broadcast_to(y.mean((0, 1)), y.shape) + 0.03, 0.01, 0.99)
        r = y - pp
        per_issue = r.sum((1, 2))
        g = issue // Wb
        G = g.max() + 1
        S = per_issue.sum()
        nn = r.size
        Eg = np.bincount(g, per_issue, G)
        Ng = np.bincount(g, np.full(len(issue), 14.0), G)
        V_sim = G / (G - 1) * ((Eg - Ng * S / nn) ** 2).sum()
        deff_sim = V_sim / (pp * (1 - pp)).sum()
        c_sim = abs(S / nn) + R.u_cs(V_sim) / nn <= 0.05
        # the same probes through the reference
        rows = []
        for ii, t0 in enumerate(issue):
            for si, sd in enumerate((1, -1)):
                for b in range(7):
                    P = close[t0] + sd * mids[b]
                    rows.append({"bar0": t0, "time0": t0, "tau0": t0, "side": sd, "b": b + 1, "key": "", "P": P,
                                 "d": mids[b], "pDisp": pp[ii, si, b], "pPrior": pp[ii, si, b], "g": -1, "s": 3,
                                 "role": 0})
        pr = pd.DataFrame(rows)
        res = R.resolve_probes(pr, hi, lo, np.ones(N, bool), np.zeros(N, bool), H, compare="raw")
        np.testing.assert_array_equal(res["y"].to_numpy()[res["status"].to_numpy() == R.KEPT],
                                      y.reshape(-1)[res["status"].to_numpy() == R.KEPT])
        pr["resBar"], pr["status"], pr["y"] = res["resBar"], res["status"], res["y"]
        consts = {"H": H, "W_cal": 20000, "W_blk_tau": Wb, "B_max": 253}
        # extend the bars so that every block closes: a tail of engine bars after the last issue
        N2 = N + 2 * Wb
        B = R.window_bruteforce(pr, np.arange(N2), np.ones(N2, bool), consts)
        last = N2 - 1
        self.assertEqual(int(B["G"][last]), G)
        self.assertAlmostEqual(B["S"][last], S, delta=1e-9 * max(1, abs(S)))
        self.assertAlmostEqual(B["V"][last], V_sim, delta=1e-9 * V_sim)
        deff = R.deff_of(B["V"][last], B["SV"][last])
        self.assertAlmostEqual(deff, max(1.0, deff_sim), delta=1e-9)
        self.assertEqual(abs(B["S"][last] / B["n"][last]) + R.u_cs(B["V"][last]) / B["n"][last] <= 0.05, c_sim)


# =====================================================================================================
# 4. The window: path A == path B, evictions, stress
# =====================================================================================================
@unittest.skipUnless(has_data("NQ_1h"), "NQ_1h not available")
class TestWindow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df = rc.load("NQ_1h")

    def run_ok(self, params):
        run = R.compute(self.df, 3_600_000, "NQ", params)
        ag = run["agreement"]
        self.assertTrue(ag["ok"], json.dumps(rc._jsonable(ag)))
        return run

    def test_default_and_no_contribution_before_t0_plus_h(self):
        run = self.run_ok({"H": 60})
        pr = run["probes"]
        kept = pr["status"] == R.KEPT
        self.assertTrue((pr.loc[kept, "resBar"] >= pr.loc[kept, "bar0"] + 60).all())
        self.assertGreater(int(kept.sum()), 3000)
        # the frozen pDisp is clamp(pPrior + shift_b) of the issue bar
        np.testing.assert_allclose(pr["pDisp"], pr["pDispCheck"], atol=1e-15)
        # issue schedule: engine bars >= 513 with tau mod S_p = 0, <= 1 per side and bucket
        b0 = pr["bar0"].to_numpy()
        self.assertTrue(np.all(run["bars"]["engine"][b0] & (b0 >= 513) & (run["bars"]["tau"][b0] % 5 == 0)))
        self.assertFalse(pr.duplicated(["bar0", "side", "b"]).any())
        self.assertLessEqual(run["diag"]["counters"]["queueMax"], run["consts"]["pending_bound"])
        # path A's own resolution equals the brute force
        self.assertEqual(run["agreement"]["y_mismatch"], 0)

    def test_window_eviction(self):
        run = self.run_ok({"H": 20, "W_cal": 5000})
        self.assertGreater(int(run["perbar"]["evictWin"].iloc[-1]), 0)
        self.assertEqual(int(run["perbar"]["evictFull"].iloc[-1]), 0)

    def test_full_ring_eviction(self):
        # rho_tpl 4 makes blocks four times shorter in tau than B_max assumes: the hard guard must evict
        run = self.run_ok({"H": 20, "W_cal": 5000, "rho_tpl": 4.0})
        self.assertGreater(int(run["perbar"]["evictFull"].iloc[-1]), 0)
        self.assertLessEqual(int(run["perbar"]["nBlk"].max()), run["consts"]["B_max"])

    def test_param_variants_keep_paths_equal(self):
        for p in ({"H": 60, "update_on": "every", "slope_refresh": "every"}, {"H": 60, "late_first": False},
                  {"H": 60, "hole_rule": "dt"}, {"H": 60, "compare": "raw", "pav": False}):
            self.run_ok(p)

    def test_recompute_at_close_same_stats(self):
        dfx = self.df.iloc[:3000].copy()
        a = R.compute(dfx, 3_600_000, "NQ", {"H": 60})["perbar"]
        b = R.compute(dfx, 3_600_000, "NQ", {"H": 60, "recompute_at_close": True})["perbar"]
        for c in ("n", "k", "S", "V"):
            x, y = a[c].to_numpy(float), b[c].to_numpy(float)
            ok = (np.abs(x - y) <= 1e-9 * np.maximum(1, np.abs(y))) | (np.isnan(x) & np.isnan(y))
            self.assertTrue(ok.all(), c)


@unittest.skipUnless(has_data("BTC_1D"), "BTC_1D not available")
class TestStress(unittest.TestCase):
    def test_h5_wcal20000_daily(self):
        df = rc.load("BTC_1D")
        run = R.compute(df, 86_400_000, "BTC", {"H": 5, "W_cal": 20000})
        self.assertTrue(run["agreement"]["ok"])
        self.assertEqual(run["consts"]["B_max"], 253)
        self.assertLessEqual(int(run["perbar"]["nBlk"].max()), 253)
        self.assertLess(int(run["perbar"]["nBlk"].max()) * R.STRIDE, 100_000)


# =====================================================================================================
# 5. Export, check, scan, skip data
# =====================================================================================================
def _synthetic_json(path, df, run, tf="60", symbol="NQ", mutate=None):
    pr = run["probes"].copy()
    if mutate:
        mutate(pr, run)
    shifts = run["perbar"].loc[run["perbar"]["upd"] == 1, ["shift%d" % b for b in range(1, 8)]].copy()
    shifts.insert(0, "bar", shifts.index.to_numpy())
    alerts = R.format_alert_stream(pr, shifts)
    plots = {}
    for name, titles, _, _ in R.PLOT_SPEC:
        if name in run["perbar"].columns:
            v = run["perbar"][name].to_numpy(dtype=float)
            plots[titles[0]] = [None if x != x else float(x) for x in v]
    inp = df.attrs["input"]
    js = {"meta": {"data": inp["path"], "data_sha256": inp["sha256"], "skip": inp.get("skip") or 0,
                   "bars": len(df), "chart_tf": tf, "symbol": "CME_MINI:NQ1!"},
          "times": df["time"].astype("int64").tolist(), "plots": plots, "alerts": alerts}
    with open(path, "w") as f:
        json.dump(js, f)
    return js


@unittest.skipUnless(has_data("NQ_1h"), "NQ_1h not available")
class TestExportAndCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="ref_s12_")
        cls.df = rc.load("NQ_1h", bars=3500)
        cls.res = R.compute(cls.df, 3_600_000, "NQ", {"H": 60})

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_round_trip(self):
        alerts = R.format_alert_stream(self.res["probes"])
        pr, info = R.parse_alert_stream(alerts, self.df["time"].tolist(), 3_600_000)
        self.assertEqual(info["errors"], [])
        a = self.res["probes"]
        self.assertEqual(len(pr), len(a))
        for c in ("bar0", "side", "b", "role", "s", "resBar", "status", "y"):
            np.testing.assert_array_equal(pr[c].to_numpy(), a[c].to_numpy(), c)
        for c in ("P", "d", "pDisp", "pPrior"):
            np.testing.assert_allclose(pr[c].to_numpy(), a[c].to_numpy(), rtol=1e-15, atol=1e-16)
        # CSV round trip
        path = os.path.join(self.tmp, "p.csv.gz")
        R.write_probe_csv(pr, path, {"inputs": [self.df.attrs["input"]]})
        back = R.read_probe_csv(path)
        np.testing.assert_array_equal(back["P"].to_numpy(), pr["P"].to_numpy())
        self.assertTrue(os.path.isfile(rc.sidecar_path(path)))

    def test_parse_errors(self):
        alerts = [{"message": "S12P|v1|600|I,1,2,1.5,0.8,0.7,0.7,-1,3,1;I,1,2,1.5,0.8,0.7,0.7,-1,3,1;", "bar_index": 600},
                  {"message": "S12P|v1|700|R,5,1,1,1;Z,1;", "bar_index": 700},
                  {"message": "S12P|v2|701|", "bar_index": 701},
                  {"message": "other alert 55%", "bar_index": 702}]
        pr, info = R.parse_alert_stream(alerts, list(range(0, 800 * 3_600_000, 3_600_000)), 3_600_000)
        e = " | ".join(info["errors"])
        self.assertIn("duplicate issue", e)
        self.assertIn("unknown record", e)
        self.assertIn("bad header", e)
        self.assertIn("without an issue", e)
        self.assertEqual(info["messages"], 3)

    def test_check_synthetic_match(self):
        path = os.path.join(self.tmp, "ok.json")
        _synthetic_json(path, self.df, self.res)
        rep = R.check(path, params={"H": 60})
        self.assertTrue(rep["ok"], R.check_text(rep))
        self.assertEqual(rep["plots"]["n"]["pathB"]["value_mismatch"], 0)
        self.assertEqual(rep["shifts"]["mismatch"], 0)

    def test_check_reads_tagged_titles(self):
        """S12-1 (BUILD_PLAN S12 L435): the S12 script tags its debug plots (ARCH §7.2 L-TAG), e.g. "PARITY S12 n [L1]"
        and "PARITY S12 k4On [L4]"; check and scan_percent match a title by its text before " [", --hole-from keeps
        the full title, and two tagged titles with the same text are an error."""
        tags = {"n": "L1", "k": "L1", "S": "L2", "V": "L2", "G": "L1", "nBlk": "L1", "pend": "L1", "disc": "L1",
                "deff": "L2", "gateBits": "L4", "k4On": "L4"}
        path = os.path.join(self.tmp, "tagged.json")
        js = _synthetic_json(path, self.df, self.res)
        spec = {name: titles for name, titles, _, _ in R.PLOT_SPEC}
        plots = {}
        for t, v in js["plots"].items():
            name = next(n for n, ts in spec.items() if ts[0] == t)
            base = "PARITY S12 k4On" if name == "k4On" else t
            plots[f"{base} [{tags[name]}]"] = v
        js["plots"] = plots
        with open(path, "w") as f:
            json.dump(js, f)
        self.assertIn("PARITY S12 n [L1]", plots)
        rep = R.check(path, params={"H": 60})
        self.assertTrue(rep["ok"], R.check_text(rep))
        self.assertEqual(rep["plots"]["n"]["pathB"]["value_mismatch"], 0)
        for name in ("n", "k", "S", "V"):
            self.assertIn(name, rep["plots"])
        # the k4 title of scan_percent is matched the same way
        pj = {"times": [0, 1], "plots": {"PARITY S12 k4On [L4]": [0, 1]},
              "drawings": {"labels": [{"x": 1, "text": "PoT 60b 64% ±6"}, {"x": 0, "text": "PoT 60b 64% ±6"}]},
              "alerts": []}
        pp = os.path.join(self.tmp, "pct_tagged.json")
        with open(pp, "w") as f:
            json.dump(pj, f)
        r = R.scan_percent(pp)
        self.assertEqual((r["k4"], r["k4_without_k4On"]), (2, 1))
        # _plot: exact first, tag match second, exact-only for --hole-from, ambiguity raises
        run = {"plots": {"PARITY S12 n [L1]": [1, 2], "PARITY S12 nBlk [L1]": [3, 4], "PARITY S12 hole [L1]": [0, 1]}}
        t, v = R._plot(run, ["PARITY S12 n"])
        self.assertEqual(t, "PARITY S12 n [L1]")
        np.testing.assert_array_equal(v, [1.0, 2.0])
        self.assertEqual(R._plot(run, ["PARITY S12 hole"], exact=True), (None, None))
        self.assertEqual(R._plot(run, ["PARITY S12 hole [L1]"], exact=True)[0], "PARITY S12 hole [L1]")
        with self.assertRaises(ValueError):
            R._plot({"plots": {"PARITY S12 n [L1]": [1], "PARITY S12 n [L2]": [2]}}, ["PARITY S12 n"])

    def test_check_detects_planted_faults(self):
        def flip_y(pr, run):
            i = int(np.flatnonzero(pr["status"].to_numpy() == R.KEPT)[50])
            pr.at[i, "y"] = 1 - int(pr.at[i, "y"])

        def bad_pdisp(pr, run):
            pr.at[200, "pDisp"] = float(pr.at[200, "pDisp"]) + 1e-6

        def early(pr, run):
            i = int(np.flatnonzero(pr["status"].to_numpy() == R.KEPT)[10])
            pr.at[i, "resBar"] = int(pr.at[i, "bar0"]) + 59

        for name, fn, field in (("y", flip_y, ("outcomes", "y_mismatch")),
                                ("pd", bad_pdisp, ("issue", "pDisp_mismatch")),
                                ("early", early, ("outcomes", "contributes_before_t0_plus_H"))):
            path = os.path.join(self.tmp, f"bad_{name}.json")
            _synthetic_json(path, self.df, self.res, mutate=fn)
            rep = R.check(path, params={"H": 60})
            self.assertFalse(rep["ok"], name)
            self.assertGreater(rep[field[0]][field[1]], 0, name)

    def test_check_detects_plot_drift(self):
        path = os.path.join(self.tmp, "drift.json")
        js = _synthetic_json(path, self.df, self.res)
        s = js["plots"]["PARITY S12 S"]
        s[3000] = s[3000] + 1e-6
        with open(path, "w") as f:
            json.dump(js, f)
        rep = R.check(path, params={"H": 60})
        self.assertFalse(rep["ok"])
        self.assertEqual(rep["plots"]["S"]["pathA"]["value_mismatch"], 1)

    def test_scan_percent(self):
        js = {"times": [0, 1, 2, 3], "plots": {"K4 gate on [—]": [0, 0, 1, 1]},
              "drawings": {"labels": [{"x": 2, "text": "PoT 60b 64% ±6"}, {"x": 1, "text": "PoT 60b 64% ±6"},
                                      {"x": 1, "text": "R 51% [40-62] · n 80"}, {"x": 0, "text": "80% range"},
                                      {"x": 3, "text": "reach 55%"}]},
              "alerts": [{"message": "S12P|v1|1|I,1,2,3,0.5,0.5,0.5,-1,3,1;", "bar_index": 1}]}
        path = os.path.join(self.tmp, "pct.json")
        with open(path, "w") as f:
            json.dump(js, f)
        r = R.scan_percent(path)
        self.assertEqual((r["k4"], r["k4_without_k4On"], r["r"], r["band"]), (2, 1, 1, 1))
        self.assertEqual(len(r["violations"]), 2)
        self.assertFalse(r["ok"])

    def test_scan_percent_spec_texts(self):
        """Verifier: every "%" text the specs mandate outside K4 passes the scan (ARCH §7.1 R, §9.3 / §13.1 range
        check with the "%" inside its Wilson bracket and "80% band", FORECAST §441-§450 band phrases)."""
        texts = ["range check: 77% [58-89%] inside the 80% band (last 25 horizons) [R]",
                 "range check: 77% [58–89%] inside the 80% band", "51% [40-62] · n 80 [R]",
                 "Range 80% of closes in 60 bars: 21,180 – 21,620 (provisional, n_eff 14) [L2]",
                 "stop 21,346 · CRR′ 0.03 · 80% range 21,180-21,620"]
        js = {"times": [0], "plots": {"K4 gate on [—]": [0]},
              "drawings": {"labels": [{"x": 0, "text": t} for t in texts]}, "alerts": []}
        path = os.path.join(self.tmp, "pct_spec.json")
        with open(path, "w") as f:
            json.dump(js, f)
        r = R.scan_percent(path)
        self.assertTrue(r["ok"], r["violations"])
        self.assertEqual((r["k4"], r["r"], r["band"]), (0, 3, 4))

    def test_skip_data(self):
        out = os.path.join(self.tmp, "NQ_1h_skips.csv.gz")
        info = R.make_skip_data("NQ_1h", out, H=60, tf_ms=3_600_000, n_skips=6, run_len=(1, 3), long_run=420,
                                first=1200, every=300)
        self.assertGreater(info["blanked"], 420)
        df = rc.load(out)
        self.assertEqual(len(df), len(rc.load("NQ_1h")))
        run = R.compute(df, 3_600_000, "NQ", {"H": 60})
        self.assertTrue(run["agreement"]["ok"])
        pr = run["probes"]
        kept = pr["status"] == R.KEPT
        late_res = kept & (pr["resBar"] > pr["bar0"] + 60)
        self.assertGreater(int(late_res.sum()), 0)
        self.assertGreater(int((pr["status"] == R.LATE).sum()), 0)


# =====================================================================================================
# 6. PineTS twin
# =====================================================================================================
def run_twin(tmp, data, tf, symbol, inputs, tag):
    js = os.path.join(tmp, f"twin_{tag}.json")
    cmd = [NODE, rc.RUN_PINETS, "--script", PROBE, "--data", data, "--tf", tf, "--symbol", symbol,
           "--inputs", json.dumps(inputs), "--out", js, "--quiet"]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    if r.returncode != 0:
        raise RuntimeError(f"run_pinets.mjs failed: {r.stderr}")
    return js


@unittest.skipUnless(HARNESS_OK and has_data("NQ_1h"), "node, the harness or data not available")
class TestPineTSTwin(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="ref_s12_twin_")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_nq_1h(self):
        js = run_twin(self.tmp, rc.data_path("NQ_1h"), "60", "NQ", {"exportS12": True, "rhoIn": 0.68}, "nq")
        rep = R.check(js, params={"H": 60, "hole_rule": "dt"}, hole_from="PARITY S12 hole")
        self.assertTrue(rep["ok"], R.check_text(rep))
        self.assertEqual(rep["hole_vs_own"]["differs"], 0)
        self.assertGreater(rep["outcomes"]["kept"], 1000)
        self.assertGreater(rep["shifts"]["records"], 100)
        # extract -> canonical CSV -> check from the CSV gives the same verdict
        csv = os.path.join(self.tmp, "nq.probes.csv.gz")
        with open(js) as f:
            run = json.load(f)
        pr, info = R.parse_alert_stream(run["alerts"], run["times"], 3_600_000)
        R.write_probe_csv(pr, csv, {"inputs": []})
        rep2 = R.check(js, probes_csv=csv, params={"H": 60, "hole_rule": "dt"}, hole_from="PARITY S12 hole")
        self.assertTrue(rep2["ok"], R.check_text(rep2))

    def test_skip_data_late_resolution(self):
        data = os.path.join(self.tmp, "NQ_1h_skips.csv.gz")
        R.make_skip_data("NQ_1h", data, H=60, tf_ms=3_600_000, n_skips=10, run_len=(1, 3, 7), long_run=420,
                         first=1500, every=300)
        js = run_twin(self.tmp, data, "60", "NQ", {"exportS12": True, "rhoIn": 0.68}, "skips")
        rep = R.check(js, data=data, params={"H": 60, "hole_rule": "dt"}, hole_from="PARITY S12 hole")
        self.assertTrue(rep["ok"], R.check_text(rep))
        self.assertGreater(rep["outcomes"]["late_resolutions"], 0)
        self.assertGreater(rep["outcomes"]["late"], 0)


if __name__ == "__main__":
    unittest.main()
