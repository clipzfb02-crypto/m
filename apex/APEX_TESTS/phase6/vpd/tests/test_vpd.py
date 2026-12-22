"""Known-answer unit tests for vpd.py / vpdstats.py (synthetic data only; DATA_TOUCH: no file under
apex/validation/data is read). Run: <venv python> -I apex/APEX_TESTS/phase6/vpd/tests/test_vpd.py -v"""
from __future__ import annotations

import gzip
import json
import math
import os
import subprocess
import sys
import tempfile
import time
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
VPD = os.path.normpath(os.path.join(HERE, ".."))
ROOT = os.path.normpath(os.path.join(VPD, "..", "..", "..", ".."))
REF6 = os.path.join(ROOT, "apex", "APEX_TESTS", "phase6", "ref")
REF5 = os.path.join(ROOT, "apex", "APEX_TESTS", "phase5", "ref")
sys.path.insert(0, VPD)

import vpd as V            # noqa: E402
import vpdstats as VS      # noqa: E402

B = 60          # bootstrap replicates in tests (the CLI default is 2000)


def jload(path):
    with open(path) as fh:
        return json.load(fh)


def run(d, name=None):
    r = V.run_from_dict(d)
    if name:
        r.name = name
    return r


def analyse(dumps, **kw):
    return V.analyse([run(d) for d in dumps], B=kw.get("B", B), seed=7, n_sim=kw.get("n_sim", 30),
                     slope_boot=kw.get("slope_boot", 0))


# =====================================================================================================================
# vpdstats
# =====================================================================================================================

class TestStats(unittest.TestCase):

    def test_hazen_and_anchors_match_phase5_ref(self):
        sys.path.insert(0, REF5)
        try:
            import ref_s11_cone as R
        finally:
            sys.path.remove(REF5)
        rng = np.random.default_rng(3)
        for n in (1, 2, 5, 17, 300):
            x = sorted(rng.standard_normal(n).tolist())
            for p in (0, 10, 50, 90, 100):
                self.assertAlmostEqual(VS.hazen(x, p), R.hazen(x, p), places=12)
        for H in (1, 3, 5, 12, 20, 60, 120, 240):
            self.assertEqual(VS.anchors_for(H), R.anchors_for(H))
        self.assertEqual(VS.anchors_for(20), [1, 3, 7, 10, 13, 17, 20])
        # Hazen by hand: n = 4, p = 10 -> kappa = -0.1 -> x0; p = 50 -> kappa 1.5 -> mean of x1, x2
        self.assertEqual(VS.hazen([1, 2, 3, 4], 10), 1.0)
        self.assertEqual(VS.hazen([1, 2, 3, 4], 50), 2.5)

    def test_nw_fft_equals_apexstats(self):
        rng = np.random.default_rng(5)
        x = np.cumsum(rng.standard_normal(400)) * 0.1 + rng.standard_normal(400)
        for L in (0, 1, 7, 40):
            self.assertAlmostEqual(VS.nw_lrv_fft(x, L), VS.AS.newey_west_lrv(x, lags=L), places=9)

    def test_finite_sample_cover(self):
        self.assertAlmostEqual(float(VS.finite_sample_cover(25)), 0.8 * 25 / 26, places=12)
        self.assertAlmostEqual(float(VS.finite_sample_cover(33)), 0.776470588, places=8)

    def test_strict_reach(self):
        hi = np.array([10, 11, 12, 12, 13], float)
        lo = hi - 1
        # up level 12 from t = 0 with H = 2: highs 11, 12 -> equality is not a hit -> 0
        self.assertEqual(VS.strict_reach(hi, lo, [0], [12.0], 1, 2)[0], 0.0)
        # H = 4: high 13 at bar 4 -> hit
        self.assertEqual(VS.strict_reach(hi, lo, [0], [12.0], 1, 4)[0], 1.0)
        # window past the data end and no hit -> censored
        self.assertTrue(np.isnan(VS.strict_reach(hi, lo, [3], [20.0], 1, 3)[0]))
        # a cut window is censored even when it hits in its observed part (keeping only hits would bias rates up)
        self.assertTrue(np.isnan(VS.strict_reach(hi, lo, [3], [12.5], 1, 3)[0]))
        self.assertEqual(VS.strict_reach(hi, lo, [3], [12.5], 1, 1)[0], 1.0)
        # down level: low < level
        self.assertEqual(VS.strict_reach(hi, lo, [2], [10.5], -1, 1)[0], 0.0)     # low 11 at bar 3
        self.assertEqual(VS.strict_reach(hi, lo, [0], [9.5], -1, 1)[0], 0.0)      # low 10 at bar 1
        self.assertEqual(VS.strict_reach(hi - 1, lo - 1, [0], [9.5], -1, 1)[0], 1.0)     # low 9 < 9.5
        self.assertEqual(VS.strict_reach(np.array([5, 5.]), np.array([4, 2.]), [0], [3.0], -1, 1)[0], 1.0)

    def test_kupiec_and_christoffersen_by_hand(self):
        f = np.array([1] * 30 + [0] * 70, float)        # 30 % failures vs 20 %
        k = VS.kupiec_pof(f, 0.20)
        lr = -2 * (70 * math.log(0.8) + 30 * math.log(0.2) - 70 * math.log(0.7) - 30 * math.log(0.3))
        self.assertAlmostEqual(k["lr"], lr, places=10)
        self.assertEqual(VS.kupiec_pof(np.array([1, 0, 0, 0, 0] * 20, float), 0.2)["lr"], 0.0)
        # clustered failures 1 1 0 0 repeated: 99 transitions, n00 = n10 = n11 = 25, n01 = 24
        c = VS.christoffersen(np.array([1, 1, 0, 0] * 25, float), 0.5)
        self.assertEqual((c["n00"], c["n01"], c["n10"], c["n11"]), (25, 24, 25, 25))
        pi0, pi1, pi = 24 / 49, 25 / 50, 49 / 99
        lr_ind = -2 * ((50 * math.log(1 - pi) + 49 * math.log(pi)) - (25 * math.log(1 - pi0) + 24 * math.log(pi0)
                                                                      + 25 * math.log(1 - pi1) + 25 * math.log(pi1)))
        self.assertAlmostEqual(c["lr_ind"], lr_ind, places=10)
        alt = VS.christoffersen(np.array([1, 0] * 50, float), 0.5)
        self.assertGreater(alt["lr_ind"], 100)            # perfect alternation
        self.assertAlmostEqual(alt["lr_cc"], alt["lr_ind"] + VS.kupiec_pof(np.array([1, 0] * 50, float), 0.5)["lr"])

    def test_expected_changes_shuffled_exact(self):
        # brute force over all permutations of a small multiset
        import itertools
        s = [0, 0, 1, 2, 2]
        perms = set(itertools.permutations(s))
        exp = np.mean([sum(a != b for a, b in zip(p[:-1], p[1:])) for p in perms])
        self.assertAlmostEqual(VS.expected_changes_shuffled(s), exp, places=12)

    def test_band_flag_and_bh(self):
        self.assertEqual(VS.band_flag_p(0.77, 0.01, 0.74, 0.80), 1.0)
        self.assertAlmostEqual(VS.band_flag_p(0.70, 0.02, 0.74, 0.80), 2 * VS._st.norm.sf(2.0), places=12)
        rej, adj = VS.bh([0.001, 0.5, None, 0.02], 0.10)
        self.assertEqual(rej, [True, False, False, True])
        self.assertIsNone(adj[2])

    def test_week_id_monday(self):
        mon = 1767571200000          # 2026-01-05 00:00 UTC (Monday)
        self.assertEqual(VS.week_id([mon - 1])[0] + 1, VS.week_id([mon])[0])
        self.assertEqual(VS.week_id([mon])[0], VS.week_id([mon + 6 * 86400000 + 86399999])[0])

    def test_prob_metrics_calibrated_and_shifted(self):
        rng = np.random.default_rng(11)
        n = 6000
        p = rng.uniform(0.05, 0.95, n)
        y = (rng.uniform(size=n) < p).astype(float)
        w = np.arange(n) // 100
        m = VS.prob_metrics(p, y, w, 100, 1, n_sim=50, slope_boot=0)
        self.assertLess(abs(m["citl"]["est"]), 0.02)
        self.assertLessEqual(m["citl"]["ci"][0], 0.0)
        self.assertGreaterEqual(m["citl"]["ci"][1], 0.0)
        self.assertLess(abs(m["slope"]["est"] - 1.0), 0.1)
        self.assertLess(abs(m["ece_deb"]), 0.02)
        m2 = VS.prob_metrics(np.clip(p + 0.1, 0, 0.999), y, w, 100, 1, n_sim=50, slope_boot=0)
        self.assertAlmostEqual(m2["citl"]["est"], m["citl"]["est"] - 0.1, delta=0.01)
        self.assertLess(m2["citl"]["ci"][1], 0.0)
        self.assertGreater(m2["ece"], m["ece"])

    def test_slope_hac_se_iid_equals_inverse_hessian(self):
        # on iid data at lag 0 the influence-function SE equals the sandwich SE, which ~ the inverse-Hessian SE
        rng = np.random.default_rng(4)
        n = 20000
        p = rng.uniform(0.05, 0.95, n)
        y = (rng.uniform(size=n) < p).astype(float)
        fit = VS.AS.calibration_slope(p, y)
        se = VS.slope_hac_se(p, y, fit)
        self.assertAlmostEqual(se / fit["se_slope"], 1.0, delta=0.08)
        # duplicating every observation 10 times in a row (a deff-10 overlap) leaves the iid SE ~ sqrt(10) too
        # small; the HAC SE recovers the original SE
        p10, y10 = np.repeat(p[:4000], 10), np.repeat(y[:4000], 10)
        f10 = VS.AS.calibration_slope(p10, y10)
        f1 = VS.AS.calibration_slope(p[:4000], y[:4000])
        self.assertAlmostEqual(VS.slope_hac_se(p10, y10, f10) / f1["se_slope"], 1.0, delta=0.15)
        self.assertLess(f10["se_slope"] / f1["se_slope"], 0.4)

    def test_interval_dev22_label(self):
        self.assertIn("label", VS.interval(0.1, 0.01, 0.01, None, 29, 1000))
        self.assertNotIn("label", VS.interval(0.1, 0.01, 0.01, None, 30, 1000))
        r = VS.interval(0.1, 0.02, 0.03, None, 40, 1000)
        self.assertAlmostEqual(r["se"], 0.03)
        self.assertAlmostEqual(r["ci"][0], 0.1 - VS.Z95 * 0.03)
        self.assertAlmostEqual(r["mde"], (VS.Z95 + 0.8416212335729143) * 0.03)

    def test_rate_row_has_n_ci_and_mde(self):
        rng = np.random.default_rng(2)
        y = (rng.uniform(size=2000) < 0.3).astype(float)
        r = VS.rate_row(y, np.arange(2000) // 50, 100, 1)
        for k in ("n", "rate", "ci"):
            self.assertIn(k, r)
        self.assertLess(r["ci"][0], 0.3)
        self.assertGreater(r["ci"][1], 0.3)


# =====================================================================================================================
# families on synthetic dumps
# =====================================================================================================================

class TestCoinWalk(unittest.TestCase):
    """Coin walk: targets at C +- (m - 0.5); p = exact reach probability; DS monotone in distance."""

    @classmethod
    def setUpClass(cls):
        # 4h bars: 4,000 bars span 95 calendar weeks, so VP-D1's pooled CI rests on >= 30 blocks (DEV-22)
        cls.coin = V.synthetic_dump(4000, 20, 1, "coin", tf_min=240)
        cls.rep = analyse([cls.coin])

    def test_coin_reach_prob_matches_simulation(self):
        rng = np.random.default_rng(1)
        S = np.cumsum(rng.choice([-1, 1], size=(40000, 20)), axis=1).max(axis=1)
        for m in (1, 3, 6):
            self.assertAlmostEqual(float(V.coin_reach_prob(np.array([m]), 20)[0]), float(np.mean(S >= m)), delta=0.01)

    def test_vp_d1_pass_on_informative_ds(self):
        d1 = self.rep["VP-D1"]
        self.assertEqual(d1["status"], V.PASS)
        ds = d1["datasets"][0]
        self.assertGreater(ds["spearman_rho"], 0.9)
        self.assertGreater(d1["pooled"]["slope"]["ci"][0], 0)
        for row in ds["deciles"]:
            if row["n"]:
                self.assertIn("ci", row)

    def test_v1_arm_diff_near_zero_on_coin(self):
        # the placebo level C_t' + side d A_t' on the same walk has the same reach law: r_q - r_q^rand ~ 0
        arm = self.rep["VP-D1"]["datasets"][0]["v1_arm"]
        self.assertEqual(arm["status"], V.REPORTED)
        d = arm["diff_all_deciles"]
        self.assertLess(abs(d["est"]), 0.02)
        self.assertLessEqual(d["ci"][0], 0.0)
        self.assertGreaterEqual(d["ci"][1], 0.0)
        self.assertEqual(arm["draws"], 5)
        self.assertEqual(arm["seed"], 20261217)

    def test_vp_d1_dev22_fewer_than_30_blocks_no_pass(self):
        # 4,000 1h bars span 24 weeks: rho > 0 and the CI is above 0, but DEV-22 allows no PASS on < 30 blocks
        rep = analyse([V.synthetic_dump(4000, 20, 1, "coin", tf_min=60)])
        d1 = rep["VP-D1"]
        self.assertLess(d1["pooled"]["slope"]["blocks"], 30)
        self.assertGreater(d1["pooled"]["slope"]["ci"][0], 0)
        self.assertTrue(d1["status"].startswith(V.NOT_RUN), d1["status"])
        self.assertIn("DEV-22", d1["status"])
        self.assertIn("approximate", d1["pooled"]["slope"]["label"])

    def test_vp_d1_random_ds_not_pass(self):
        rep = analyse([V.synthetic_dump(4000, 20, 1, "coin", ds_informative=False)])
        self.assertNotEqual(rep["VP-D1"]["status"], V.PASS)

    def test_s37_o1_calibrated(self):
        row = self.rep["S3.7"]["o1"][0]
        m = row["K3 p_prior"]
        self.assertLess(abs(m["citl"]["est"]), 0.02)
        self.assertLessEqual(m["citl"]["ci"][0], 0.0)
        self.assertGreaterEqual(m["citl"]["ci"][1], 0.0)
        self.assertLess(abs(m["slope"]["est"] - 1), 0.15)
        # §5 item 4: the slope interval uses max(bootstrap SE, HAC SE); overlapping H-bar windows make the HAC SE
        # larger than the iid (inverse-Hessian) SE
        si = m["slope"]["interval"]
        self.assertGreater(si["se_hac"], m["slope"]["se_iid"])
        self.assertLessEqual(si["ci"][0], 1.0)
        self.assertGreaterEqual(si["ci"][1], 1.0)
        self.assertIn("ece_deb", m)
        k4 = row["K4 reach (k4On bars)"]
        self.assertIn("brier", k4)

    def test_s37_o1_shift(self):
        rep = analyse([V.synthetic_dump(4000, 20, 1, "coin", p_shift=0.08)])
        m = rep["S3.7"]["o1"][0]["K3 p_prior"]
        self.assertLess(m["citl"]["est"], -0.05)
        self.assertLess(m["citl"]["ci"][1], 0.0)

    def test_path_equals_random_walk(self):
        p = self.rep["S3.7"]["path"][0]
        self.assertEqual(p["path_mae"], p["rw_mae"])

    def test_o5_and_missing_families_not_computable(self):
        for k in ("VP-D2", "VP-D3", "VP-D6", "VP-D7", "VP-D12"):
            self.assertTrue(self.rep[k]["status"].startswith(V.NC), k)
            self.assertIn("field missing", self.rep[k]["status"])
        self.assertTrue(self.rep["S3.7"]["o5"]["status"].startswith(V.NC))
        # CRPS reads the M20 ring export (vpdx); a dump without it is NOT COMPUTABLE, not NOT RUN
        self.assertTrue(self.rep["S3.7"]["o6"]["crps"]["status"].startswith(V.NC))
        self.assertIn("vpd export", self.rep["S3.7"]["o6"]["crps"]["status"])

    def test_s5_audit_passes(self):
        self.assertEqual(self.rep["S5"]["status"], V.PASS, self.rep["S5"])

    def test_vp_d9_and_d10_known_indices(self):
        d9 = self.rep["VP-D9"]["datasets"][0]
        self.assertEqual(d9["first_k4_bar"], 1500)
        # k4On from bar 1500 of 4000; share over bars >= 513
        self.assertAlmostEqual(d9["share_on"]["rate"], (4000 - 1500) / (4000 - 513), places=9)
        ev = self.rep["VP-D10"]["datasets"][0]["events"]
        self.assertEqual(ev["bar 513"], 513)
        self.assertEqual(ev["Hys-B out of WARMUP"], 600)
        self.assertEqual(ev["first Draw Score rank"], 200)
        self.assertEqual(ev["first K4 ON"], 1500)
        # terciles cycle in 200-bar blocks from 513; the k = H ring of a tercile gains an entry H bars after each of
        # its bars, so tercile 0 holds 10 H = 200 entries first while its second block is current: bar 1113
        self.assertEqual(ev["cone PROVISIONAL"], 1113)
        self.assertFalse(self.rep["VP-D10"]["per_tf"][0]["flag_never_leaves_warmup"])


class TestVPD5(unittest.TestCase):

    def test_switch_rate_and_ratio(self):
        n = 3000
        vs = np.where(np.arange(n) < 600, -1, (np.arange(n) // 50) % 3)
        rep = analyse([V.synthetic_dump(n, 20, 1, "coin", vstate=vs)])
        row = rep["VP-D5"]["datasets"][0]
        N = n - 600
        self.assertEqual(row["bars_out_of_warmup"], N)
        self.assertEqual(row["switches"], N // 50 - 1)
        self.assertAlmostEqual(row["rate"], 1000.0 * (N // 50 - 1) / N, places=9)
        E = VS.expected_changes_shuffled(vs[600:])
        self.assertAlmostEqual(row["run_length_ratio"]["est"], (E + 1) / (row["switches"] + 1), places=9)
        self.assertEqual(row["vs_E4"]["switches_per_1000"], "inside")       # 19.6 per 1,000
        self.assertEqual(rep["VP-D5"]["status"], V.REPORTED)

    def test_never_leaves_warmup_flag(self):
        n = 2000
        rep = analyse([V.synthetic_dump(n, 20, 1, "coin", vstate=np.full(n, -1)),
                       V.synthetic_dump(n, 20, 2, "coin", vstate=np.full(n, -1), symbol="SYN2")])
        self.assertTrue(rep["VP-D10"]["per_tf"][0]["flag_never_leaves_warmup"])
        self.assertIsNone(rep["VP-D10"]["datasets"][0]["events"]["Hys-B out of WARMUP"])


class TestCone(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.g = V.synthetic_dump(9000, 20, 4, "gauss")
        cls.rep = analyse([cls.g])

    def test_vp_d4_exact_band_covers_080(self):
        cells = [c for c in self.rep["VP-D4"]["cells"] if c["group"] == "NORMAL" and c["tercile"] == "all"]
        self.assertEqual(len(cells), 1)
        c = cells[0]
        self.assertAlmostEqual(c["c_hat"], 0.80, delta=0.03)
        self.assertLessEqual(c["ci"][0], 0.80)
        self.assertGreaterEqual(c["ci"][1], 0.80)
        self.assertEqual(c["w5"], V.PASS)
        # n_eff = origins S / H
        self.assertAlmostEqual(c["n_eff"], c["origins"] * 2 / 20, places=9)
        # only H = 20 present -> NOT RUN (H 60, 120 missing), not FAIL
        self.assertTrue(self.rep["VP-D4"]["status"].startswith(V.NOT_RUN))
        self.assertEqual(self.rep["VP-D4"]["H_missing"], [60, 120])
        self.assertTrue(self.rep["VP-D4"]["d11_status"].startswith(V.NOT_RUN))

    def test_vp_d4_narrow_band_fails_w5(self):
        rep = analyse([V.synthetic_dump(9000, 20, 4, "gauss", cone_scale=0.6)])
        self.assertTrue(rep["VP-D4"]["status"].startswith(V.FAIL))
        self.assertIn("RELABEL", json.dumps([c.get("w5") for c in rep["VP-D4"]["cells"]]))

    def test_vp_d4_d11_rows_after_cut(self):
        start = V.D11_CUT_MS - 1000 * 3600000          # 1,000 hourly bars before the cut
        rep = analyse([V.synthetic_dump(9000, 20, 4, "gauss", start_ms=start)])
        self.assertTrue(rep["VP-D4"]["d11"])
        self.assertTrue(all(c["part"] == "D11" for c in rep["VP-D4"]["d11"]))
        self.assertNotIn("d11_status", rep["VP-D4"])
        self.assertGreater(rep["VP-D4"]["d11"][0]["origins"], 0)

    def test_hour_split_and_v12(self):
        hs = self.rep["VP-D4"]["hour_split"]
        # 1h bars, H = 20 -> S = round(20/12) = 2: origins on even UTC hours only
        self.assertEqual(sorted({h["utc_hour"] for h in hs}), list(range(0, 24, 2)))
        v12 = [x for x in self.rep["S3.7"]["o6"]["v12"] if x["tercile"] == "all"][0]
        self.assertGreater(v12["kupiec_vs_0.20"]["p"], 0.001)
        self.assertIn("p_ind", v12["christoffersen"])

    def test_s37_o6_coverage_rows(self):
        cov = [c for c in self.rep["S3.7"]["o6"]["coverage"] if c["tercile"] == "all"][0]
        self.assertAlmostEqual(cov["c_hat"], 0.80, delta=0.03)
        self.assertIn("n_eff", cov)


class TestP6F1(unittest.TestCase):

    def test_verdict_logic(self):
        v = V.f1_verdict(0.80, 0.805, 0.776)
        self.assertEqual(v["verdict"], V.PASS)
        v = V.f1_verdict(0.776, 0.774, 0.776)           # clause 1 fails, anchors miss as much -> window's failure
        self.assertEqual(v["verdict"], V.FAIL)
        self.assertTrue(v["route"].startswith("W5"))
        self.assertIn("V-10", v["v10_label"])
        v = V.f1_verdict(0.80, 0.78, 0.776)             # clause 2 fails only -> anchors only
        self.assertEqual(v["verdict"], V.FAIL)
        self.assertTrue(v["route"].startswith("anchors only"))
        v = V.f1_verdict(0.70, 0.80, 0.776)             # interpolation misses, anchors fine -> anchors only
        self.assertTrue(v["route"].startswith("anchors only"))
        self.assertNotIn("v10_label", v)

    def test_gauss_ring_cross_check_and_finite_sample(self):
        d = V.synthetic_dump(9000, 20, 4, "gauss", cone_from_ring=True)
        rep = analyse([d])
        f1 = rep["P6-F1"]
        ds = f1["datasets"][0]
        self.assertEqual(ds["ring_check"]["size_mismatch_bars"], 0)
        self.assertEqual(ds["ring_check"]["quantile_mismatch_bars"], 0)
        self.assertGreater(ds["ring_check"]["quantile_bars_checked"], 1000)
        h = f1["by_H"][0]
        # Gaussian walk: sqrt(k) interpolation is exact in expectation -> clause 2 holds
        self.assertTrue(h["clause2_abs_c_interp_minus_c_anchor_le_0.01"])
        self.assertAlmostEqual(h["c_interp"], h["finite_sample_ref"], delta=0.025)
        self.assertEqual(h["n_eff_rule"], "origins * S / H")

    def test_drift_breaks_sqrt_k(self):
        # deterministic drift + small noise: z_k ~ k, not sqrt(k) -> the interpolation misses, anchors do not
        rng = np.random.default_rng(9)
        inc = 1.0 + 0.05 * rng.standard_normal(6000)
        d = V.synthetic_dump(6000, 60, 4, "gauss", cone_from_ring=True, increments=inc)
        f1 = V.family_p6_f1([run(d)])
        h = f1["by_H"][0]
        self.assertFalse(h["clause2_abs_c_interp_minus_c_anchor_le_0.01"])
        self.assertEqual(h["verdict"], V.FAIL)
        self.assertTrue(h["route"].startswith("anchors only"), h["route"])
        self.assertTrue(f1["status"].startswith(V.FAIL))

    def test_cross_check_mismatch_not_computable(self):
        d = V.synthetic_dump(4000, 20, 4, "gauss")       # exact Gaussian band, not the ring quantiles
        f1 = V.family_p6_f1([run(d)])
        self.assertTrue(f1["status"].startswith(V.NC), f1["status"])


class TestShownTargetHold(unittest.TestCase):
    """ARCH R-142 / R-146: the hold decides the one shown target; T+ / T-, their Draw Scores, reaches and O1's
    population stay per side. So no vpd family may read the shown side or a hold field."""

    #: the shown target's record fields: SUT-R's names, and the shared titles of S20_t5_probe.pine (R-148)
    SHOWN = ("dolSide", "dolPx", "classicSide", "czCh", "class9", "dsShown", "czSide", "hCh", "dolWhy", "dolP1",
             "dolTPrice", "hStartB", "t5 czSide", "t5 hCh", "t5 dolWhy", "t5 dolP1", "t5 T price", "t5 T pPrior",
             "t5 T dAtr", "t5 cP pPrior", "t5 cM pPrior", "t5 hStartB")

    def test_results_do_not_depend_on_the_shown_target(self):
        def one(shown):
            d = V.synthetic_dump(1500, 20, 1, "coin", vpdx=True)
            n = len(d["records"]["engine"])
            d["records"].update({f: shown(i, n) for i, f in enumerate(self.SHOWN)})
            r = run(d)
            read = set()
            get = r.f
            r.f = lambda name: (read.add(name), get(name))[1]
            return V.analyse([r], B=20, seed=7, n_sim=5, slope_boot=0), read
        rng = np.random.default_rng(2)
        a, read = one(lambda i, n: [0] * n)
        b, _ = one(lambda i, n: rng.integers(-1, 6, n).tolist())
        self.assertIn("tgtUp", read)                                     # the read log works
        self.assertFalse(read & set(self.SHOWN), read & set(self.SHOWN))
        self.assertEqual(json.dumps(a, sort_keys=True, default=str), json.dumps(b, sort_keys=True, default=str))

    def test_target_obs_scores_both_sides(self):
        """A bar on which the shown target is neither T+ nor T- still gives the two per-side observations."""
        n, H = 40, 5
        rec = {"engine": [1] * n, "tgtUp": [103.0] * n, "tgtDn": [97.0] * n, "dUp": [3.0] * n, "dDn": [3.0] * n,
               "dsUp": [60.0] * n, "dsDn": [40.0] * n, "dolSide": [1] * n, "t5 T price": [105.0] * n}
        hi = [100.0] * n
        hi[20] = 104.0                                                    # through T+ (103), not through dolLv (105)
        o = {"time": [1767571200000 + i * 3600000 for i in range(n)], "open": [100.0] * n, "high": hi,
             "low": [100.0] * n, "close": [100.0] * n}
        t = V.target_obs(run({"records": rec, "meta": {"symbol": "X", "tf": "60", "H": H, "n": n}, "ohlc": o}))
        self.assertEqual((int((t["side"] == 1).sum()), int((t["side"] == -1).sum())), (n, n))
        up = t["y"][t["side"] == 1]
        self.assertEqual(np.flatnonzero(up == 1).tolist(), [15, 16, 17, 18, 19])


class TestMissingAndAblation(unittest.TestCase):

    def test_missing_fields_not_computable(self):
        d = V.synthetic_dump(2000, 20, 1, "coin")
        for k in ("dsUp", "q10H", "vState", "k4On"):
            del d["records"][k]
        rep = analyse([d])
        self.assertIn("field missing", rep["VP-D1"]["status"])
        self.assertIn("field missing", rep["P6-F1"]["status"])
        self.assertIn("field missing", rep["VP-D5"]["status"])
        self.assertIn("field missing", rep["VP-D9"]["status"])
        self.assertEqual(rep["families"]["VP-D1"]["status"], V.NOT_RUN)

    def test_stream_dir_has_no_ohlc(self):
        import pickle
        d = V.synthetic_dump(1500, 20, 1, "coin")
        with tempfile.TemporaryDirectory() as td:
            man = {"fields": [], "sutr_version": "synthetic"}
            for i, (k, v) in enumerate(d["records"].items()):
                fn = f"f{i}.pkl"
                with open(os.path.join(td, fn), "wb") as fh:
                    pickle.dump(v[:700], fh)
                    pickle.dump(v[700:], fh)
                man["fields"].append({"name": k, "file": fn, "n": len(v)})
            with open(os.path.join(td, "manifest.json"), "w") as fh:
                json.dump(man, fh)
            r = V.load_run(td)
            self.assertEqual(r.kind, "stream-dir")
            self.assertEqual(r.n, 1500)
            rep = V.analyse([r], B=B, seed=1, n_sim=10, slope_boot=0)
        self.assertIn("OHLC", rep["VP-D1"]["status"])
        self.assertIn("OHLC", rep["P6-F1"]["status"])
        self.assertEqual(rep["VP-D9"]["status"], V.REPORTED)      # needs no OHLC

    def test_ablation_level_learner_off(self):
        on = V.synthetic_dump(4000, 20, 1, "coin")
        off = V.synthetic_dump(4000, 20, 1, "coin", p_shift=0.1, level_learner="Off")
        rep = analyse([on, off])
        ab = [a for a in rep["S3.7"]["ablation"] if a.get("status") == V.REPORTED]
        self.assertEqual(len(ab), 1)
        a = ab[0]
        self.assertIn("levelLearner = Off", a["comparison"])
        self.assertLess(a["delta_a_minus_b"]["est"], 0)            # the calibrated arm (on) has lower log loss
        self.assertLess(a["delta_a_minus_b"]["ci"][1], 0)
        # the Off arm is an ablation arm only: VP-D1 counts one dataset
        self.assertEqual(len(rep["VP-D1"]["datasets"]), 1)
        self.assertEqual(len(rep["run_roles"]), 1)

    def test_ablation_prior_arm_unknown(self):
        a = V.synthetic_dump(2000, 20, 1, "coin")
        b = V.synthetic_dump(2000, 20, 1, "coin")
        b["records"]["priorCell"] = [V.PRIOR_RESEARCH] * 2000      # shows RESEARCH-cell bars -> 'arch'
        rep = analyse([a, b])
        st = [x["status"] for x in rep["S3.7"]["ablation"]]
        self.assertTrue(any(s.startswith(V.NC) for s in st), st)

    def test_bh_and_mde_on_flags(self):
        rep = analyse([V.synthetic_dump(3000, 20, 1, "coin")])
        for f in rep["bh_vpd"]["flags"]:
            self.assertIn("p_bh", f)
            if not f["flagged"]:
                self.assertIn("mde", f)
                if f.get("blocks") and f["blocks"] < 30:
                    self.assertIs(f["cleared"], False)
                    self.assertIn("DEV-22", f["null_note"])
        self.assertEqual(rep["bh_vpd"]["q"], 0.10)

    def test_bh_within_each_family(self):
        # VP §5 item 6: BH within each VP-D family. Family A: p 0.04 alone -> adjusted 0.04, flagged at q 0.10.
        # Pooled with family B's nine p = 0.9 it would be adjusted to 0.4 and not flagged.
        se = 1.0
        z = float(VS._st.norm.isf(0.02))           # two-sided p = 0.04 at distance z from a [0, 0] band
        flags = [{"family": "A", "dataset": "x", "what": "a", "est": z, "se": se, "band": [0.0, 0.0]}]
        zb = float(VS._st.norm.isf(0.45))
        flags += [{"family": "B", "dataset": f"y{i}", "what": "b", "est": zb, "se": se, "band": [0.0, 0.0]}
                  for i in range(9)]
        out = V.apply_bh(flags, 0.10)
        self.assertAlmostEqual(flags[0]["p"], 0.04, places=9)
        self.assertAlmostEqual(flags[0]["p_bh"], 0.04, places=9)
        self.assertTrue(flags[0]["flagged"])
        self.assertEqual(out["families"]["A"], {"m": 1, "flagged": 1})
        self.assertEqual(out["families"]["B"], {"m": 9, "flagged": 0})
        self.assertAlmostEqual(VS.bh([f["p"] for f in flags], 0.10)[1][0], 0.4, places=9)


# =====================================================================================================================
# CLI and runner contract
# =====================================================================================================================

PY = sys.executable


class TestCLI(unittest.TestCase):

    def _run(self, *args):
        return subprocess.run([PY, "-I", os.path.join(VPD, "vpd.py")] + list(args), capture_output=True, text=True,
                              cwd=ROOT, timeout=600)

    def test_no_dumps_not_run(self):
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "plugins", "vpd.json")
            p = self._run("--out", out)
            self.assertEqual(p.returncode, 3, p.stderr)
            fam = jload(out)["families"]
            self.assertEqual(set(fam), {"P6-F1", "VP-D1", "VP-D4", "VP-D-other", "S3.7-FORECAST", "S5-PROTECT"})
            self.assertTrue(all(v["status"] == "NOT RUN" for v in fam.values()))

    def test_dumps_from_environment(self):
        with tempfile.TemporaryDirectory() as td:
            fp = os.path.join(td, "syn.json.gz")
            with gzip.open(fp, "wt") as fh:
                json.dump(V.synthetic_dump(1500, 20, 1, "coin"), fh)
            out = os.path.join(td, "vpd.json")
            env = dict(os.environ, APEX_VPD_DUMPS=fp)
            p = subprocess.run([PY, "-I", os.path.join(VPD, "vpd.py"), "--out", out, "--boot", "20", "--ece-sims",
                                "5", "--slope-boot", "0"], capture_output=True, text=True, cwd=ROOT, env=env,
                               timeout=600)
            self.assertIn(p.returncode, (1, 3), p.stderr)
            d = jload(out)
            self.assertEqual(d["header"]["runs"][0]["bars"], 1500)
            self.assertIn("APEX_VPD_DUMPS", d["header"]["command"])

    def test_dry_run(self):
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "vpd.json")
            p = self._run("--out", out, "--dry-run")
            self.assertEqual(p.returncode, 3, p.stderr)
            fam = jload(out)["families"]
            self.assertTrue(all(v["status"] == "NOT RUN" and "dry run" in v["reason"] for v in fam.values()))
            self.assertTrue(os.path.exists(os.path.join(td, "vpd_report.md")))

    def test_refuses_data_lab(self):
        with tempfile.TemporaryDirectory() as td:
            p = self._run("--dumps", os.path.join(ROOT, "apex", "validation", "data", "x.json.gz"), "--out", td)
            self.assertEqual(p.returncode, 4)
            self.assertIn("data-touch", p.stderr)

    def test_dump_file_round_trip(self):
        with tempfile.TemporaryDirectory() as td:
            fp = os.path.join(td, "syn.json.gz")
            with gzip.open(fp, "wt") as fh:
                json.dump(V.synthetic_dump(2500, 20, 1, "coin", tf_min=240), fh)     # 60 weeks (DEV-22)
            p = self._run("--dumps", fp, "--out", os.path.join(td, "o"), "--boot", "40", "--ece-sims", "10",
                          "--slope-boot", "0")
            self.assertEqual(p.returncode, 3, p.stdout + p.stderr)      # H 60 / 120 missing -> NOT RUN, not FAIL
            rep = jload(os.path.join(td, "o", "vpd_report.json"))
            self.assertEqual(rep["families"]["VP-D1"]["status"], "PASS")
            self.assertEqual(rep["header"]["vp"]["vp_head482_sha256"],
                             "95f9b2dae7d58277199ae9505d7bfd342f89f5418bb3aeb363fe23cd2b3a47f3")
            with open(os.path.join(td, "o", "vpd_report.md")) as fh:
                md = fh.read()
            self.assertIn("## Family statuses (runner)", md)


@unittest.skipUnless(os.path.isfile(os.path.join(REF6, "sutr_engine.py")), "SUT-R not present")
class TestSUTRIntegration(unittest.TestCase):
    """SUT-R on the synthetic walk of ref/tests/test_r67_export (no data): the analyser's rebuilt M20 k = H rings
    must reproduce SUT-R's nH0..nH2 and q10H/q90H exactly (P6-F1 cross-check)."""

    def test_ring_cross_check_on_sutr_output(self):
        for p in (REF6, os.path.join(REF6, "tests"), REF5):
            sys.path.insert(0, p)
        try:
            import sutr_engine as E
            from test_r67_export import walk
            import run_plain as RP
        finally:
            for p in (REF6, os.path.join(REF6, "tests"), REF5):
                sys.path.remove(p)
        c = walk(1600, seed=3)
        o = E.run(c, {"symbol": "BTC", "tf": "60"}, True, inputs={"horizon": "20"})
        with tempfile.TemporaryDirectory() as td:
            fp = os.path.join(td, "r.json.gz")
            RP.write_dump(o, c, 0, fp)
            r = V.load_run(fp)
        self.assertEqual(r.H, 20)
        f1 = V.family_p6_f1([r])
        ck = f1["datasets"][0]["ring_check"]
        self.assertEqual(ck["size_mismatch_bars"], 0)
        self.assertEqual(ck["quantile_mismatch_bars"], 0)
        self.assertGreater(ck["quantile_bars_checked"], 0)
        rep = V.analyse([r], B=30, seed=1, n_sim=10, slope_boot=0)
        self.assertEqual(rep["S5"]["status"], V.PASS)
        self.assertNotIn("Traceback", json.dumps(rep["families"]))


if __name__ == "__main__":
    unittest.main()
