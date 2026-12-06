#!/usr/bin/env python3
"""Tests for ref_s10_prior.py (stdlib unittest; the Phase 5 venv has no pytest).

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase5/ref/tests/test_ref_s10_prior.py [-v]

1. Prior and display formulas against the documents: the four S10 unit asserts; MATH EX-02 (p0 table), EX-03
   (RESEARCH table, band edges), EX-04 (crossings, d_app), EX-06 (race), EX-12 (ETA50), EX-25 (the f_pot cap point);
   the clamp in both cells; the prior cell; Auto H and the derived constants; leadSide / Approaching with Pine's
   nine-digit operators; agreement with apex_math_reference.py (exact Phi) and the NR-vs-exact Phi gap (ARCH
   difference 3); the E3 full-coefficient curve (ARCH difference 2); the two logit forms (difference 4).
2. Draw Score: the documented array.binary_search_* semantics, the rightmost count with the equality fix, ties up
   rounding, EX-17, a brute force worked by hand, brute force == sorted-mirror emulation on tie-heavy random streams,
   the leftmost defect (DOL AI-6), ring window / ds_min / warm-up, the current bar in the ring, slot staleness.
3. Data lab (NQ_1h, ES_5m): compute() statistics, causality (prefix run), the start-point prediction for milestone
   T5, the cell switch at lvr, the CLI outputs.
4. check() on synthetic exports built from compute() (no node needed): perfect JSON and CSV exports pass (exit 0);
   a missing plot cannot be checked (exit 2); every fault the S10 card warns about fails (exit 1): leftmost count,
   f_pot cap, sigma scaled by sqrt(H) twice, banker's rounding, the ring without the current bar, a rank violation,
   DS out of range, a failed unit assert, a logit outside the propagated tolerance.
5. PineTS (needs node + the harness): tests/fixtures/s10_probe.pine, an ARCH-written Pine twin, passes `check` and
   equals compute() on NQ 1h and ES 5m; two negative controls (the 0.95 cap; leftmost counting) fail as predicted.
Groups 3-5 are skipped, with a reason, when a data file, node or the harness is missing.
"""
from __future__ import annotations

import contextlib
import io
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

import compare_pinets as cp  # noqa: E402
import ref_s10_prior as r10  # noqa: E402
import refcommon as rc  # noqa: E402

try:
    import apex_math_reference as M  # noqa: E402
except ImportError:  # pragma: no cover
    M = None

NAN = float("nan")
NODE = shutil.which("node")
PROBE = os.path.join(HERE, "fixtures", "s10_probe.pine")
HARNESS_OK = NODE is not None and os.path.isfile(rc.RUN_PINETS) and os.path.isdir(
    os.path.join(os.path.dirname(rc.RUN_PINETS), "node_modules", "pinets"))
E3_JSON = os.path.join(rc.REPO, "apex", "validation", "python", "experiments", "E3_dol_hypotheses", "out",
                       "transfer_results.json")


def has_data(*ids: str) -> bool:
    return all(os.path.isfile(os.path.join(rc.DATA_DIR, f"{i}.csv.gz")) for i in ids)


def same(a, b) -> bool:
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    return a.shape == b.shape and bool(np.all((a == b) | (np.isnan(a) & np.isnan(b))))


def ndiff(a, b) -> int:
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    return int(np.count_nonzero(~((a == b) | (np.isnan(a) & np.isnan(b)))))


def p1(f, *a, **k) -> float:
    return float(np.asarray(f(*a, **k)).reshape(-1)[0])


# =====================================================================================================
# 1. Prior and display formulas
# =====================================================================================================
class TestPriorFormulas(unittest.TestCase):
    def test_unit_asserts(self):
        for phi in ("nr", "exact"):
            u = {x["id"]: x for x in r10.unit_asserts(phi)}
            self.assertTrue(all(x["pass"] for x in u.values()), u)
            self.assertAlmostEqual(u["U1"]["value"], 3.397, places=3)          # EX-04 lvr 0
            self.assertEqual(round(u["U1"]["value"], 2), 3.40)
            for H, v in u["U2"]["value"].items():
                self.assertAlmostEqual(v, 0.421556, places=6, msg=H)        # Phi^-1(0.75) * 0.625
            self.assertEqual(round(u["U3"]["value"], 3), 0.959)
            self.assertGreater(u["U3"]["value"], 0.95)
            self.assertAlmostEqual(u["U4"]["value"], 0.6591, places=4)       # EX-06

    def test_ex02_p0_table(self):
        tab = {20: (0.858, 0.721, 0.474, 0.152, 1.885), 60: (0.918, 0.836, 0.680, 0.409, 3.265),
               120: (0.942, 0.884, 0.770, 0.559, 4.618)}
        for H, row in tab.items():
            for d, want in zip((0.5, 1, 2, 4), row[:4]):
                self.assertEqual(round(p1(r10.f_p0, [d], H), 3), want, (H, d))
            self.assertAlmostEqual(r10.d_half(False, 0.0, H), row[4], places=3)
        self.assertEqual(p1(r10.f_p0, [0.0], 60), 1.0)                         # d <= 0 -> 1
        self.assertTrue(np.isnan(p1(r10.f_p0, [NAN], 60)))

    def test_ex03_research_table_and_band_edges(self):
        tab = {-0.3: (0.914, 0.848, 0.712, 0.481), 0.0: (0.900, 0.825, 0.676, 0.439),
               0.3: (0.883, 0.798, 0.637, 0.397)}
        for lv, row in tab.items():
            for d, want in zip((0.5, 1, 2, 4), row):
                self.assertEqual(round(p1(r10.f_pPrior, [d], [lv], True, 60), 3), want, (lv, d))
        self.assertEqual(round(p1(r10.f_pPrior, [0.25], [0.0], True, 60), 3), 0.935)
        self.assertEqual(round(p1(r10.f_pPrior, [6.0], [0.0], True, 60), 3), 0.290)
        a, b1, b2, _ = r10.RESEARCH
        self.assertAlmostEqual(math.exp(-b1 / (2 * b2)), 0.0485, places=4)   # turning point < 0.25 (EX-03)

    def test_ex04_crossings_and_d_app(self):
        for lv, want in ((-0.3, 3.810), (0.0, 3.397), (0.3, 3.019)):
            x = r10.d_half(True, lv, 60)
            self.assertAlmostEqual(x, want, places=3)
            self.assertAlmostEqual(p1(r10.f_pPrior, [x], [lv], True, 60), 0.5, places=12)
        want = (1.820, 2.702, 3.405, 4.011, 4.555, 5.054)
        for H, w in zip(r10.H_GRID, want):
            self.assertEqual(round(r10.derived_constants(H)["d_app"], 3), w)

    def test_ex25_uncapped_where_f_pot_caps(self):
        # p0 = 0.95 at d = 0.0627 * 0.625 * sqrt(60) = 0.3036 (AI-4 / EX-25: the cap binds for d <= 0.304)
        z = -_phi_inv(0.475)
        d95 = z * r10.SIGMA1 * math.sqrt(60)
        self.assertAlmostEqual(d95, 0.3036, places=4)
        self.assertGreater(p1(r10.f_p0, [0.25], 60), 0.95)
        self.assertGreater(p1(r10.f_p0, [0.30], 60), 0.95)
        self.assertLess(p1(r10.f_p0, [0.31], 60), 0.95)
        self.assertEqual(round(p1(r10.f_p0, [0.25], 120), 3), 0.971)          # max of p0 on the band (F-33)

    def test_clamp_in_both_cells(self):
        for res in (True, False):
            for lo, hi in ((0.0, 0.25), (0.1, 0.25), (6.0, 6.0), (9.0, 6.0)):
                self.assertEqual(p1(r10.f_pPrior, [lo], [0.1], res, 60), p1(r10.f_pPrior, [hi], [0.1], res, 60))
                self.assertEqual(p1(r10.f_eta, [lo], [0.1], res, 60), p1(r10.f_eta, [hi], [0.1], res, 60))
        self.assertTrue(np.isnan(p1(r10.f_pPrior, [NAN], [0.0], True, 60)))
        self.assertTrue(np.isnan(p1(r10.f_eta, [NAN], [0.0], False, 60)))

    def test_rank_is_distance_order_on_the_band(self):
        d = np.linspace(0.25, 6.0, 2001)
        for res in (True, False):
            for lv in (-0.6, -0.3, 0.0, 0.3, 0.6):
                for H in (20, 60, 120):
                    p = r10.f_pPrior(d, np.full_like(d, lv), res, H)
                    self.assertTrue(np.all(np.diff(p) < 0), (res, lv, H))

    def test_eta_forms(self):
        d = np.linspace(0.1, 7.0, 500)
        lv = np.linspace(-0.5, 0.5, 500)
        for res in (True, False):
            a = r10.f_eta(d, lv, res, 60, form="arch")
            b = r10.f_eta(d, lv, res, 60, form="dol")
            self.assertLess(np.max(np.abs(a - b)), 1e-12)
            if not res:
                self.assertTrue(same(a, b))
            self.assertTrue(np.allclose(r10.sigmoid(a), r10.f_pPrior(d, lv, res, 60), rtol=0, atol=1e-15))

    def test_prior_cell(self):
        self.assertTrue(r10.prior_cell_static("EQIDX", 300, 60))
        self.assertTrue(r10.prior_cell_static("ENERGY", 900, 60))
        self.assertFalse(r10.prior_cell_static("EQIDX", 1800, 60))
        self.assertFalse(r10.prior_cell_static("EQIDX", 300, 20))
        self.assertFalse(r10.prior_cell_static("CRYPTO", 300, 60))
        self.assertFalse(r10.prior_cell_static("EQIDX", 3600, 60))
        self.assertTrue(same(r10.prior_cell(True, [NAN, 0.1, -0.2]), [0, 1, 1]))
        self.assertTrue(same(r10.prior_cell(False, [NAN, 0.1]), [0, 0]))
        cls = {s: r10.s3.symbol_constants(s, 300_000).get("assetClass") for s in ("ES", "NQ", "BTC")}
        self.assertEqual(cls, {"ES": "EQIDX", "NQ": "EQIDX", "BTC": "CRYPTO"})

    def test_auto_horizon_and_constants(self):
        self.assertEqual(r10.auto_horizon(300), 60)
        self.assertEqual(r10.auto_horizon(900), 20)
        self.assertEqual(r10.auto_horizon(1800), 20)
        self.assertEqual(r10.auto_horizon(3600), 60)
        self.assertEqual(r10.auto_horizon(900, "Swing"), 60)
        # ARCH §17.3 / RT_pine P-19: 5 and 10 take effect only in the Custom style, otherwise the chart uses 20
        self.assertEqual(r10.resolve_horizon(None, 300), 60)
        self.assertEqual(r10.resolve_horizon(None, 900), 20)
        self.assertEqual(r10.resolve_horizon(5, 300), 20)
        self.assertEqual(r10.resolve_horizon(10, 300, "Swing"), 20)
        self.assertEqual(r10.resolve_horizon(5, 300, "Custom"), 5)
        self.assertEqual(r10.resolve_horizon(10, 3600, "Custom"), 10)
        self.assertEqual(r10.resolve_horizon(120, 300), 120)
        c60 = r10.derived_constants(60)
        self.assertEqual((c60["S_p"], c60["W_g"], c60["W_cal"]), (5, 1980, 10_000))
        self.assertEqual(r10.derived_constants(120)["W_cal"], 13_000)
        self.assertEqual(r10.derived_constants(20)["S_p"], 2)                 # round(1.667)
        self.assertEqual(r10.derived_constants(6)["S_p"], 1)                  # round(0.5) ties up
        if M is not None:
            for H in r10.H_CUSTOM + r10.H_GRID:
                c = r10.derived_constants(H)
                self.assertEqual((c["S_p"], c["W_cal"]), (M.S_p(H), M.W_cal(H)))
                self.assertAlmostEqual(c["d_app"], M.d_app(H), places=15)

    def test_ex12_eta50(self):
        d = [0.4, 1.0, 1.8, 3.0, 4.6, 4.7, NAN, 0.1, 9.0]
        want = [5, 10, 20, 60, 120, -1, NAN, 5, -1]
        for phi in ("nr", "exact"):
            for cmpm in ("tv9", "raw"):
                self.assertTrue(same(r10.eta50(d, phi, cmpm), want), (phi, cmpm))
        self.assertTrue(same(r10.eta50_code([5, -1, NAN, 120]), [5, 999, 0, 120]))
        self.assertTrue(same(r10.pack_eta50([20, NAN, -1], [-1, 60, NAN]), [20999, 60, 999000]))
        # the "> 120" boundary: d > 0.42156 * sqrt(120) = 4.618
        self.assertEqual(p1(r10.eta50, [4.617]), 120)
        self.assertEqual(p1(r10.eta50, [4.619]), -1)

    def test_ex06_race(self):
        t = r10.race_triple(1.0, 2.0, 20)
        self.assertAlmostEqual(t["up"], 0.6591, places=4)
        self.assertAlmostEqual(t["dn"], 0.3257, places=4)
        self.assertAlmostEqual(t["neither"], 0.0152, places=4)
        self.assertAlmostEqual(t["up"] + t["dn"] + t["neither"], 1.0, places=15)
        t2 = r10.race_triple(1.8, 2.1, 60)
        self.assertEqual(round(t2["p_up_decided"], 3), 0.538)
        self.assertEqual(round(t2["neither"], 3), 0.001)
        self.assertEqual(r10.race_pi(0.0, 2.0, 20), 1.0)
        self.assertEqual(r10.race_pi(1.0, 0.0, 20), 0.0)
        self.assertAlmostEqual(r10.race_pi(1.0, 3.0, 1e6), 0.75, places=12)  # H -> inf: b/(a+b)
        self.assertTrue(math.isnan(r10.race_pi(NAN, 1.0, 20)))
        self.assertAlmostEqual(r10.survival(1.0, 2.0, 20), t["neither"], places=15)
        self.assertEqual(r10.survival(1.0, 2.0, 0), 1.0)

    def test_lead_and_approaching(self):
        lead = r10.lead_side([0.7, 0.5, NAN, 0.6, NAN, 0.5000011], [0.6, 0.5, 0.4, NAN, NAN, 0.5])
        self.assertTrue(same(lead, [1, 0, -1, 1, 0, 1]))
        self.assertTrue(same(r10.lead_side([0.5 + 1e-6], [0.5]), [0]))        # > pDn + 1e-6 strictly
        # nine-digit operators: 0.5000010000004 > 0.500001 on raw doubles, equal after rounding to 9 digits
        self.assertTrue(same(r10.lead_side([0.5000010000004], [0.5], "raw"), [1]))
        self.assertTrue(same(r10.lead_side([0.5000010000004], [0.5], "tv9"), [0]))
        self.assertTrue(same(r10.approaching([0.5, 0.4999999999, 0.49, NAN], "tv9"), [1, 1, 0, 0]))
        self.assertTrue(same(r10.approaching([0.5, 0.4999999999], "raw"), [1, 0]))

    def test_flags_roundtrip(self):
        rng = np.random.default_rng(1)
        lead = rng.integers(-1, 2, 200)
        bits = rng.integers(0, 2, (4, 200))
        f = r10.pack_flags(lead, *bits)
        self.assertTrue(f.min() >= 0 and f.max() <= 47)
        u = r10.unpack_flags(f)
        self.assertTrue(same(u["lead"], lead))
        for k, b in zip(("apprUp", "apprDn", "cell", "warm"), bits):
            self.assertTrue(same(u[k], b))
        self.assertEqual(int(r10.unpack_flags([NAN])["warm"][0]), -9)

    @unittest.skipIf(M is None, "apex_math_reference.py not importable")
    def test_math_reference_agreement(self):
        d = np.linspace(0.001, 8.0, 800)
        for H in (5, 10, 20, 60, 120):
            mine = r10.f_p0(d, H, "exact")
            self.assertTrue(all(mine[i] == M.p0(float(x), H) for i, x in enumerate(d)), H)
            nr = r10.f_p0(d, H, "nr")
            # same operation order; numpy's exp vs math.exp may differ by one ulp
            self.assertTrue(all(abs(nr[i] - 2.0 * M.Phi_nr(-float(x) / (0.625 * math.sqrt(H)))) <= 4.5e-16
                                for i, x in enumerate(d)), H)
        for lv in (-0.4, 0.0, 0.3):
            self.assertLess(max(abs(p1(r10.f_pPrior, [x], [lv], True, 60) - M.p_curve(float(x), lv)) for x in d),
                            1e-15)
            self.assertLess(max(abs(p1(r10.eta_research, [x], [lv]) - M.eta_curve(float(x), lv)) for x in d),
                            1e-14)
        for a in (0.3, 1.0, 2.5, 5.0):
            for b in (0.3, 1.0, 2.5, 5.0):
                for H in (5, 20, 60, 120, 5000):
                    self.assertEqual(r10.race_pi(a, b, H), M.race_H(a, b, H))
                    self.assertEqual(r10.survival(a, b, H), M.survival(a, b, H))
        for x in (0.2, 0.4, 0.43, 1.0, 1.8, 2.5, 3.0, 4.0, 4.6, 4.7, 6.0):
            e = p1(r10.eta50, [x], "exact", "raw")
            self.assertEqual(None if e == -1 else int(e), M.eta50(x))

    def test_nr_vs_exact_phi_gap(self):
        """ARCH difference 3: NR Phi (what Pine computes) vs the exact Phi in MREF.p0: up to 8.3e-8 in p0."""
        d = np.linspace(0.0, 6.0, 6001)
        gap = max(float(np.max(np.abs(r10.f_p0(d, H, "nr") - r10.f_p0(d, H, "exact")))) for H in (5, 60, 120))
        self.assertGreater(gap, 1e-9)
        self.assertLess(gap, 8.5e-8)

    def test_e3_full_coefficients(self):
        """ARCH difference 2: the rounded ARCH coefficients vs E3's full-precision fit (triage curve)."""
        if os.path.isfile(E3_JSON):
            with open(E3_JSON) as f:
                self.assertEqual(json.load(f)["5m|compact_pooled_IS_coefs"], r10.RESEARCH_E3_FULL)
        for full, arch in zip((r10.RESEARCH_E3_FULL[k] for k in ("a", "b_logd", "b_logd2", "c_lvr")), r10.RESEARCH):
            self.assertEqual(round(full, 3), arch)
        d = np.linspace(0.25, 6.0, 2001)
        mx0 = mx1 = 0.0
        for lv in np.linspace(-0.5, 0.5, 21):
            a = r10.f_pPrior(d, np.full_like(d, lv), True, 60)
            mx0 = max(mx0, float(np.max(np.abs(a - r10.research_full_curve(d, np.full_like(d, lv))))))
            for s in (-1.0, 1.0):
                mx1 = max(mx1, float(np.max(np.abs(a - r10.research_full_curve(d, np.full_like(d, lv), s)))))
        self.assertTrue(0.9e-4 < mx0 < 1.1e-4, mx0)
        self.assertTrue(1.8e-3 < mx1 < 2.0e-3, mx1)


def _phi_inv(p: float) -> float:
    lo, hi = -12.0, 12.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if 0.5 * math.erfc(-mid / math.sqrt(2.0)) < p:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


# =====================================================================================================
# 2. Draw Score
# =====================================================================================================
class TestDrawScore(unittest.TestCase):
    def test_binary_search_semantics(self):
        a = [1.0, 2.0, 2.0, 3.0]
        # ARR line 84: leftmost = first equal, else last element < v, or 0 below the first element
        self.assertEqual([r10.bs_leftmost(a, v) for v in (2.0, 2.5, 0.5, 4.0, 1.0, 3.0)], [1, 2, 0, 3, 0, 3])
        # ARR line 141: rightmost = last equal, else first element > v, or size above the last element
        self.assertEqual([r10.bs_rightmost(a, v) for v in (2.0, 2.5, 0.5, 4.0, 1.0, 3.0)], [2, 3, 0, 4, 0, 3])

    def test_count_le(self):
        a = [1.0, 2.0, 2.0, 3.0]
        for v, c in ((2.0, 3), (2.5, 3), (0.5, 0), (4.0, 4), (1.0, 1), (3.0, 4)):
            self.assertEqual(r10.count_le(a, v, "raw"), c, v)
            self.assertEqual(r10.count_le(a, v, "tv9_fix"), c, v)
        # leftmost + 1 is the AI-6 defect: wrong on ties (2.0 -> 2 instead of 3)
        self.assertEqual(r10.bs_leftmost(a, 2.0) + 1, 2)
        # nine-digit equality fix: v a hair below 2.0 counts one 2.0 (rightmost finds index 1, 2.0 <= v after rounding)
        v = 2.0 - 1e-12
        self.assertEqual(r10.count_le(a, v, "raw"), 1)
        self.assertEqual(r10.count_le(a, v, "tv9_fix"), 2)

    def test_ds_round_ties_up(self):
        self.assertEqual(r10.ds_round(1, 8), 13)                  # 12.5 -> 13 (math.round ties up, MATHD 312)
        self.assertEqual(r10.ds_round(1, 8, "half_even"), 12)
        self.assertEqual(r10.ds_round(3, 8), 38)
        self.assertEqual(r10.ds_round(1, 200), 1)                 # 0.5 -> 1
        self.assertEqual(r10.ds_round(1, 201), 0)                 # DS can be 0 (F-33)
        self.assertEqual(r10.ds_round(150, 150), 100)
        self.assertEqual(r10.ds_round(299, 1000), 30)             # 29.9

    def test_ex17(self):
        for phi in ("nr", "exact"):
            ring = []
            for u in range(1, 401):
                d = 0.25 + 5.75 * ((u * 0.6180339887) % 1.0)
                ring.append(p1(r10.f_eta, [d], [NAN], False, 60, phi))
            srt = sorted(ring)
            got = [r10.ds_round(r10.count_le(srt, p1(r10.f_eta, [d], [NAN], False, 60, phi)), 400)
                   for d in (1.0, 1.8, 3.0, 5.0)]
            self.assertEqual(got, [87, 73, 52, 18], phi)

    def test_bruteforce_by_hand(self):
        eu = [1.0, 2.0, NAN, 3.0, 1.0, 0.5, 2.0]
        ed = [0.0, NAN, 1.5, 1.0, NAN, 2.5, 2.0]
        warm = [False, True, True, True, True, True, True]
        eng = [True] * 7
        bf = r10.draw_score_bruteforce(eu, ed, warm, eng, ring_bars=3, ds_min=3)
        # pushed (warm, engine, value present): b1 {2}, b2 {1.5}, b3 {3, 1}, b4 {1}, b5 {0.5, 2.5}, b6 {2, 2}
        # ring at t = bars t-2..t:  b3 {2, 1.5, 3, 1}  b4 {1.5, 3, 1, 1}  b5 {3, 1, 1, 0.5, 2.5}  b6 {1, 0.5, 2.5, 2, 2}
        self.assertTrue(same(bf["ring_n"], [0, 1, 2, 4, 4, 5, 5]))
        self.assertTrue(same(bf["ds_up"], [NAN, NAN, NAN, 100, 50, 20, 80]))   # 4/4, 2/4, 1/5, 4/5
        self.assertTrue(same(bf["ds_dn"], [NAN, NAN, NAN, 25, NAN, 80, 80]))   # 1/4, -, 4/5, 4/5
        self.assertEqual(bf["diag"]["exact_tie_bars"], 3)                       # b4 up, b6 up, b6 dn
        self.assertEqual(bf["diag"]["half_tie_bars"], 0)
        self.assertEqual(bf["diag"]["first_ds_bar"], 3)
        # the ring as of the end of bar t-1 (triage reading; ARCH/MATH include bar t)
        ex = r10.draw_score_bruteforce(eu, ed, warm, eng, ring_bars=3, ds_min=3, include_current=False)
        self.assertTrue(same(ex["ring_n"], [0, 0, 1, 2, 4, 4, 5]))
        self.assertTrue(same(ex["ds_up"], [NAN, NAN, NAN, NAN, 25, 0, 60]))     # 1/4, 0/4, 3/5
        self.assertTrue(same(ex["ds_dn"], [NAN, NAN, NAN, NAN, NAN, 75, 60]))   # -, 3/4, 3/5
        # ds_min: with 6 the ring never reaches it
        self.assertTrue(np.all(np.isnan(r10.draw_score_bruteforce(eu, ed, warm, eng, ring_bars=3, ds_min=6)["ds_up"])))

    def test_bruteforce_equals_mirror_on_ties(self):
        vals = np.array([-1.0, 0.0, 0.25, 0.5, 1.0, 2.0])
        for seed in range(6):
            rng = np.random.default_rng(seed)
            n = 600
            eu = rng.choice(vals, n) + (rng.random(n) < 0.2) * rng.normal(0, 1, n)
            ed = rng.choice(vals, n)
            eu[rng.random(n) < 0.15] = NAN
            ed[rng.random(n) < 0.15] = NAN
            warm = np.arange(n) >= 40
            eng = np.ones(n, dtype=bool)
            kw = dict(ring_bars=50, ds_min=10)
            bf = r10.draw_score_bruteforce(eu, ed, warm, eng, **kw)
            mr = r10.draw_score_mirror(eu, ed, warm, eng, search="rightmost", **kw)
            self.assertTrue(same(bf["ds_up"], mr["ds_up"]) and same(bf["ds_dn"], mr["ds_dn"]), seed)
            self.assertTrue(same(bf["ring_n"], mr["ring_n"]), seed)
            ml = r10.draw_score_mirror(eu, ed, warm, eng, search="leftmost", **kw)
            self.assertGreater(ndiff(bf["ds_up"], ml["ds_up"]) + ndiff(bf["ds_dn"], ml["ds_dn"]), 50, seed)
            # without ties leftmost + 1 is right: perturb every value to make them distinct
            j = np.arange(n) * 1e-7
            bf2 = r10.draw_score_bruteforce(eu + j, ed - j, warm, eng, **kw)
            ml2 = r10.draw_score_mirror(eu + j, ed - j, warm, eng, search="leftmost", **kw)
            self.assertTrue(same(bf2["ds_up"], ml2["ds_up"]) and same(bf2["ds_dn"], ml2["ds_dn"]), seed)

    def test_ring_window_ds_min_and_warm(self):
        n = 1400
        rng = np.random.default_rng(3)
        eu, ed = rng.normal(0, 1, n), rng.normal(0, 1, n)
        warm = np.arange(n) >= 513
        eng = np.arange(n) >= 13
        bf = r10.draw_score_bruteforce(eu, ed, warm, eng)
        rn = bf["ring_n"]
        self.assertTrue(np.all(rn[:513] == 0))
        self.assertEqual(int(rn[513]), 2)
        self.assertEqual(int(np.argmax(rn >= 100)), 513 + 49)               # 50 bars x 2 sides
        self.assertTrue(np.all(np.isnan(bf["ds_up"][:562])) and not np.isnan(bf["ds_up"][562]))
        self.assertEqual(int(rn.max()), 1000)
        self.assertEqual(int(np.argmax(rn == 1000)), 513 + 499)
        ds = np.concatenate([bf["ds_up"], bf["ds_dn"]])
        ds = ds[~np.isnan(ds)]
        self.assertTrue(ds.min() >= 0 and ds.max() <= 100)
        # 'engine' window = 'bars' window while the engine runs on every bar of the ring
        be = r10.draw_score_bruteforce(eu, ed, warm, eng, window="engine")
        self.assertTrue(same(be["ds_up"], bf["ds_up"]) and same(be["ring_n"], bf["ring_n"]))

    def test_slot_staleness_after_an_engine_gap(self):
        """A bar on which the engine does not run leaves its slot holding the value of 500 bars before (the Pine
        slot ring), while 'the last 500 confirmed bars' drops it: the card names this; dataOK fails only on bars
        < 13 on the data lab, before warm-up."""
        n = 1300
        rng = np.random.default_rng(5)
        eu, ed = rng.normal(0, 1, n), rng.normal(0, 1, n)
        warm = np.arange(n) >= 513
        eng = np.ones(n, dtype=bool)
        eng[1100] = False
        bf = r10.draw_score_bruteforce(eu, ed, warm, eng)
        mr = r10.draw_score_mirror(eu, ed, warm, eng)
        self.assertEqual(int(bf["ring_n"][1100]), 998)
        self.assertEqual(int(mr["ring_n"][1100]), 1000)
        self.assertTrue(same(bf["ds_up"][:1100], mr["ds_up"][:1100]))
        self.assertTrue(same(bf["ds_up"][1600:], mr["ds_up"][1600:]))


# =====================================================================================================
# 3. Data lab
# =====================================================================================================
@unittest.skipUnless(has_data("NQ_1h", "ES_5m"), "data lab files not available")
class TestDataLab(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nq = rc.load("NQ_1h")
        cls.nq_out, cls.nq_diag = r10.compute(cls.nq, 3_600_000, "NQ")

    def test_nq_1h_statistics(self):
        out, d = self.nq_out, self.nq_diag
        self.assertEqual(len(out), 6271)
        self.assertEqual(self.nq.attrs["input"]["sha256"],
                         "d32fe8a350e78e9739cc0dbdf61187bfddc4c16aa9bc20a3cd35314678b53c74")
        self.assertEqual((d["H"], d["assetClass"], d["cell_static_research"]), (60, "EQIDX", False))
        self.assertEqual(d["engine_first_bar"], 13)
        self.assertEqual(int((out["warm"] & out["engine"]).sum()), 5758)
        self.assertEqual(int(out["dsUp"].notna().sum()), 5327)
        self.assertEqual(int(out["dsDn"].notna().sum()), 5463)
        self.assertEqual(int(out["ringN"].max()), 980)
        self.assertEqual(d["rank_violation_bars"], 0)
        self.assertEqual(d["unit_fails"], 0)
        self.assertEqual(d["ds"]["exact_tie_bars"], 8)
        self.assertEqual(len(d["ds"]["near_tie_bars"]), 0)
        self.assertEqual(int(out["rankViol"].iloc[-1]), 0)
        ds = np.concatenate([out["dsUp"].to_numpy(), out["dsDn"].to_numpy()])
        ds = ds[~np.isnan(ds)]
        self.assertTrue(ds.min() >= 0 and ds.max() <= 100 and np.all(ds == np.floor(ds)))
        # every d of a best target lies in the band; p = f_pPrior(d) (NONE cell); logits finite
        dd = np.concatenate([out["dUp"].to_numpy(), out["dDn"].to_numpy()])
        dd = dd[~np.isnan(dd)]
        self.assertTrue(dd.min() >= 0.25 and dd.max() <= 6.0)
        self.assertTrue(np.all(np.isfinite(out["logitUp"].dropna())))

    def test_causal_prefix(self):
        part, _ = r10.compute(rc.load("NQ_1h", bars=3000), 3_600_000, "NQ")
        for col in part.columns:
            if col in ("ftUp", "ftDn", "ftNeither"):
                continue
            self.assertTrue(same(part[col].to_numpy(dtype=float), self.nq_out[col].to_numpy(dtype=float)[:3000]),
                            col)

    def test_start_point_prediction(self):
        """Milestone T5 ("DS identical after 513 + 500 bars"): exact on a NONE chart (the logits depend on ATR14,
        whose RMA seed is gone by then); on a RESEARCH chart lvr's ATR100 seed decays as 0.99^n, the logit still
        differs by ~1e-5 at bar 1013, and DS differs on a few tie-sensitive bars for early start points."""
        def ds_diff(full, part, skip):
            a = full.iloc[skip:].reset_index(drop=True)
            m = np.zeros(len(part), dtype=bool)
            for c in ("dsUp", "dsDn"):
                m |= ~((a[c].to_numpy(float) == part[c].to_numpy(float))
                       | (np.isnan(a[c].to_numpy(float)) & np.isnan(part[c].to_numpy(float))))
            return np.flatnonzero(m[1013:]) + 1013
        part, _ = r10.compute(rc.load("NQ_1h", skip=250), 3_600_000, "NQ")
        self.assertEqual(len(ds_diff(self.nq_out, part, 250)), 0)
        a = self.nq_out.iloc[250:].reset_index(drop=True)
        self.assertTrue(same(a["logitUp"].to_numpy()[1013:], part["logitUp"].to_numpy()[1013:]))
        es, _ = r10.compute(rc.load("ES_5m"), 300_000, "ES")
        p500, _ = r10.compute(rc.load("ES_5m", skip=500), 300_000, "ES")
        self.assertEqual(ds_diff(es, p500, 500).tolist(), [1098])
        p1000, _ = r10.compute(rc.load("ES_5m", skip=1000), 300_000, "ES")
        self.assertEqual(len(ds_diff(es, p1000, 1000)), 0)

    def test_es_research_cell_follows_lvr(self):
        out, d = r10.compute(rc.load("ES_5m", bars=2000), 300_000, "ES")
        self.assertTrue(d["cell_static_research"])
        lvr = out["lvr"].to_numpy()
        self.assertTrue(same(out["cell"].to_numpy(), (~np.isnan(lvr)).astype(int)))
        self.assertEqual(int(np.argmax(~np.isnan(lvr))), 99)
        res = out["cell"].to_numpy().astype(bool)
        dU = out["dUp"].to_numpy()
        ok = res & ~np.isnan(dU)
        self.assertTrue(np.allclose(out["pUp"].to_numpy()[ok], r10.sigmoid(r10.eta_research(dU[ok], lvr[ok])),
                                    rtol=0, atol=0))

    def test_select_best_ties(self):
        d = np.array([[1.0, 0.8, 0.8, 2.0]])
        p = np.array([[0.7, 0.9, 0.9, 0.6]])
        el = np.array([[True, True, True, True]])
        b = r10.select_best(d, el, p)
        self.assertEqual((int(b["k"][0]), float(b["d"][0]), bool(b["viol"][0])), (1, 0.8, False))
        b = r10.select_best(np.array([[1.0, 2.0]]), np.array([[True, True]]), np.array([[0.5, 0.6]]))
        self.assertTrue(bool(b["viol"][0]))                                 # p order != distance order
        b = r10.select_best(np.array([[1.0, 2.0]]), np.array([[False, False]]), np.array([[0.5, 0.6]]))
        self.assertEqual(int(b["k"][0]), -1)
        self.assertTrue(np.isnan(b["d"][0]))

    def test_cli_outputs(self):
        tmp = tempfile.mkdtemp(prefix="ref_s10_cli_")
        try:
            outp = os.path.join(tmp, "nq.csv.gz")
            self.assertEqual(r10.main(["--data", "NQ_1h", "--bars", "1200", "--out", outp, "--quiet"]), 0)
            df, meta = rc.read_outputs(outp)
            self.assertEqual(len(df), 1200)
            self.assertEqual(meta["inputs"][0]["sha256"], self.nq.attrs["input"]["sha256"])
            self.assertEqual([tuple(x) for x in meta["plot_map"]], r10.PLOT_MAP)
            with open(os.path.join(tmp, "nq.summary.json")) as f:
                s = json.load(f)
            self.assertEqual(s["H"], 60)
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertEqual(r10.main(["unit"]), 0)
            self.assertIn("U4", buf.getvalue())
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


# =====================================================================================================
# 4. check() on synthetic exports
# =====================================================================================================
def write_export(path, df, out, tf, tickerid, overrides=None, drop=()):
    """A run_pinets.mjs-like JSON from compute() output (titles = the first accepted title of each spec)."""
    plots = {}
    for e in r10.EXPORT_SPEC:
        if e["name"] in drop:
            continue
        col = (overrides or {}).get(e["name"], out[e["name"]].to_numpy(dtype=float))
        plots[e["titles"][0]] = [None if (v != v) else float(v) for v in np.asarray(col, dtype=float)]
    inp = df.attrs["input"]
    meta = {"data": inp["path"], "data_sha256": inp["sha256"], "skip": inp.get("skip") or 0, "bars": len(df),
            "chart_tf": tf, "symbol": tickerid}
    with open(path, "w") as f:
        json.dump({"meta": meta, "times": [int(x) for x in out["time"]], "plots": plots}, f)
    return path


@unittest.skipUnless(has_data("NQ_1h", "ES_5m"), "data lab files not available")
class TestCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="ref_s10_check_")
        cls.nq = rc.load("NQ_1h")
        cls.out, cls.diag = r10.compute(cls.nq, 3_600_000, "NQ")
        cls.n = len(cls.out)
        cls.warm = cls.out["warm"].to_numpy().astype(bool)
        cls.eng = cls.out["engine"].to_numpy().astype(bool)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def run_check(self, name, overrides=None, drop=(), df=None, out=None, tf="60", tickerid="CME_MINI:NQ1!"):
        path = write_export(os.path.join(self.tmp, name + ".json"), self.nq if df is None else df,
                            self.out if out is None else out, tf, tickerid, overrides, drop)
        return r10.check(path, ref_out=os.path.join(self.tmp, "ref_" + name + ".csv.gz"))

    def assertFails(self, res, gate):
        self.assertEqual(res.exit_code, 1, res.text())
        self.assertFalse(res.summary["gates"][gate], res.text())

    def ds_with(self, **kw):
        bf = r10.draw_score_bruteforce(self.out["logitUp"].to_numpy(), self.out["logitDn"].to_numpy(), self.warm,
                                       self.eng, **kw)
        return bf

    def test_perfect_json_passes(self):
        res = self.run_check("perfect")
        self.assertEqual(res.exit_code, 0, res.text())
        self.assertTrue(all(res.summary["gates"].values()))
        self.assertEqual(res.summary["optional"]["chain_dsUp"], 0)

    def test_csv_roundtrip_passes(self):
        js = write_export(os.path.join(self.tmp, "csvsrc.json"), self.nq, self.out, "60", "CME_MINI:NQ1!")
        csv = r10.export_csv(js, os.path.join(self.tmp, "export.csv"))
        run, found = r10.load_export(csv)
        self.assertEqual(set(found), {e["name"] for e in r10.EXPORT_SPEC})
        self.assertTrue(same(r10._col(run, found["dsUp"]), self.out["dsUp"]))
        res = r10.check(csv, data=self.nq.attrs["input"]["path"], symbol="NQ", tf="60",
                        ref_out=os.path.join(self.tmp, "ref_csv.csv.gz"))
        self.assertEqual(res.exit_code, 0, res.text())
        self.assertIn("warm from csv column 'bar'", res.text())       # export-csv's bar column gates 513
        # a Pine whose warm-up starts one bar early (flags bit and ring push at bar 512) is caught through the bar
        # column (a flags-only CSV would adopt the exported warm bit): shift the flags and ringN columns accordingly
        import pandas as pd
        fr = pd.read_csv(os.path.join(self.tmp, "export.csv"))
        early = dict(self.out.iloc[512])
        early_flags = int(fr.loc[512, "flags"]) + 24
        fr.loc[512, "flags"] = early_flags
        fr.loc[512:1011, "ringN"] = fr.loc[512:1011, "ringN"] + (int(not np.isnan(early["logitUp"]))
                                                                  + int(not np.isnan(early["logitDn"])))
        bad = os.path.join(self.tmp, "export_warm512.csv")
        fr.to_csv(bad, index=False, na_rep="")
        res = r10.check(bad, data=self.nq.attrs["input"]["path"], symbol="NQ", tf="60",
                        ref_out=os.path.join(self.tmp, "ref_csv512.csv.gz"))
        self.assertFails(res, "parity")

    def test_missing_plot_cannot_check(self):
        res = self.run_check("missing", drop=("dsDn",))
        self.assertEqual(res.exit_code, 2)
        self.assertIn("dsDn", res.summary["missing"])

    def test_fault_f_pot_cap(self):
        """v2 f_pot (MATH AI-4) caps p at 0.95: p, the logits and the ring all move on NQ (123 bars p > 0.95)."""
        pU = self.out["pUp"].to_numpy()
        self.assertGreater(int(np.nansum(pU > 0.95)), 50)
        cap = {s: np.minimum(self.out[s].to_numpy(), 0.95) for s in ("pUp", "pDn")}
        cap["logitUp"], cap["logitDn"] = r10.logit_clamped(cap["pUp"]), r10.logit_clamped(cap["pDn"])
        res = self.run_check("fpot", overrides=cap)
        self.assertFails(res, "parity")
        self.assertFails(res, "logitUp")

    def test_fault_sigma_scaled_twice(self):
        """f_pot's sig is per bar: passing 0.625*sqrt(H) scales by sqrt(H) twice -> p0(d, H*H)."""
        ov = {}
        for s in ("Up", "Dn"):
            d = r10.clamp_d(self.out["d" + s].to_numpy())
            ov["p" + s] = np.where(np.isnan(self.out["d" + s].to_numpy()), np.nan, r10.f_p0(d, 3600))
            ov["logit" + s] = r10.logit_clamped(ov["p" + s])
        self.assertFails(self.run_check("sqrt2", overrides=ov), "parity")

    def test_fault_bankers_rounding(self):
        he = self.ds_with(rounding="half_even")
        k = ndiff(he["ds_up"], self.out["dsUp"]) + ndiff(he["ds_dn"], self.out["dsDn"])
        self.assertEqual(k, 7)
        res = self.run_check("banker", overrides={"dsUp": he["ds_up"], "dsDn": he["ds_dn"]})
        self.assertFails(res, "parity")
        cols = {c["column"]: c for c in res.summary["columns"]}
        self.assertEqual(cols["dsUp"]["value_mismatch"] + cols["dsDn"]["value_mismatch"], 7)

    def test_fault_ring_without_current_bar(self):
        ex = self.ds_with(include_current=False)
        res = self.run_check("nocur", overrides={"dsUp": ex["ds_up"], "dsDn": ex["ds_dn"], "ringN": ex["ring_n"]})
        self.assertFails(res, "parity")

    def test_fault_rank_violation_ds_range_unit(self):
        rv = self.out["rankViol"].to_numpy(dtype=float).copy()
        rv[3000:] = 1
        self.assertFails(self.run_check("rv", overrides={"rankViol": rv}), "parity")
        ds = self.out["dsUp"].to_numpy().copy()
        i = int(np.flatnonzero(ds == 100)[0]) if np.any(ds == 100) else int(np.flatnonzero(~np.isnan(ds))[0])
        ds[i] = 101
        res = self.run_check("range", overrides={"dsUp": ds})
        self.assertFails(res, "ds_range")
        self.assertFails(res, "parity")
        un = self.out["unit"].to_numpy(dtype=float) + 1
        self.assertFails(self.run_check("unit", overrides={"unit": un}), "parity")

    def test_logit_tolerance_is_the_propagated_p_tolerance(self):
        e = self.out["logitUp"].to_numpy()
        p = self.out["pUp"].to_numpy()
        tol = r10.TOL_REL * np.maximum(np.maximum(1.0, np.abs(e)), 1.0 / (p * (1.0 - p)))
        i = int(np.nanargmax(np.where(self.eng, tol, np.nan)))
        self.assertGreater(tol[i], 1e-8)                                     # ~24x amplification near p = 0.96
        ok = e.copy()
        ok[i] += 0.9 * tol[i]
        self.assertEqual(self.run_check("lg_ok", overrides={"logitUp": ok}).exit_code, 0)
        bad = e.copy()
        bad[i] += 1.5 * tol[i]
        self.assertFails(self.run_check("lg_bad", overrides={"logitUp": bad}), "logitUp")

    @unittest.skipUnless(has_data("ES_5m"), "ES_5m not available")
    def test_es_research_and_fault_leftmost(self):
        df = rc.load("ES_5m", bars=8000)
        out, _ = r10.compute(df, 300_000, "ES")
        res = self.run_check("es", df=df, out=out, tf="5", tickerid="CME_MINI:ES1!")
        self.assertEqual(res.exit_code, 0, res.text())
        w, e = out["warm"].to_numpy().astype(bool), out["engine"].to_numpy().astype(bool)
        ml = r10.draw_score_mirror(out["logitUp"].to_numpy(), out["logitDn"].to_numpy(), w, e, search="leftmost")
        k = ndiff(ml["ds_up"], out["dsUp"]) + ndiff(ml["ds_dn"], out["dsDn"])
        self.assertGreater(k, 10)                                            # ES 5m: tick-grid ties
        res = self.run_check("es_left", df=df, out=out, tf="5", tickerid="CME_MINI:ES1!",
                             overrides={"dsUp": ml["ds_up"], "dsDn": ml["ds_dn"]})
        self.assertFails(res, "parity")
        cols = {c["column"]: c for c in res.summary["columns"]}
        self.assertEqual(cols["dsUp"]["value_mismatch"] + cols["dsDn"]["value_mismatch"], k)


# =====================================================================================================
# 5. PineTS twin
# =====================================================================================================
TWIN_MAP = [(t, c) for t, c in r10.PLOT_MAP if c not in ("logitUp", "logitDn")] + r10.OPTIONAL_PLOT_MAP + [
    ("PROBE S10 kUp", "kUp"), ("PROBE S10 kDn", "kDn")]
TWIN_EXACT = ["dsUp", "dsDn", "ringN", "flags", "eta50", "rankViol", "unit", "kUp", "kDn"]


def run_twin(tmp, data_id, tf, symbol, bars=None, skip=None, script=PROBE, tag=""):
    js = os.path.join(tmp, f"{data_id}_{bars}_{skip}{tag}.json")
    cmd = [NODE, rc.RUN_PINETS, "--script", script, "--data", rc.data_path(data_id), "--tf", tf, "--symbol", symbol,
           "--out", js, "--quiet"]
    if bars:
        cmd += ["--bars", str(bars)]
    if skip:
        cmd += ["--skip", str(skip)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    if r.returncode != 0:
        raise RuntimeError(f"run_pinets.mjs failed: {r.stderr}")
    return js


def variant(tmp, name, edits):
    with open(PROBE) as f:
        src = f.read()
    for a, b in edits:
        assert src.count(a) == 1, a
        src = src.replace(a, b)
    path = os.path.join(tmp, name + ".pine")
    with open(path, "w") as f:
        f.write(src)
    return path


@unittest.skipUnless(HARNESS_OK and has_data("NQ_1h", "ES_5m"), "node, the harness or data not available")
class TestPineTSTwin(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="ref_s10_twin_")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def both(self, data_id, tf, symbol, tf_ms, bars):
        js = run_twin(self.tmp, data_id, tf, symbol, bars=bars)
        res = r10.check(js, ref_out=os.path.join(self.tmp, f"chk_{data_id}.csv.gz"))
        self.assertEqual(res.exit_code, 0, res.text())
        df = rc.load(data_id, bars=bars)
        out, _ = r10.compute(df, tf_ms, symbol)
        ref = os.path.join(self.tmp, f"cmp_{data_id}.csv.gz")
        rc.write_outputs(out, ref, {"input": df.attrs["input"], "warmup": {}})
        cmpres = cp.compare(js, ref, TWIN_MAP, exact=TWIN_EXACT, warmup=0)
        self.assertTrue(cmpres.ok, cmpres.text())
        return js, res

    def test_nq_1h_and_f_pot_cap_control(self):
        self.both("NQ_1h", "60", "NQ", 3_600_000, 1500)
        pine = variant(self.tmp, "fpot", [(
            "f_p0(float d, int h) => d <= 0 ? 1.0 : 2.0 * f_phi(-d / (0.625 * math.sqrt(h)))",
            "f_p0(float d, int h) => d <= 0 ? 1.0 : math.min(0.95, 2.0 * f_phi(-d / (0.625 * math.sqrt(h))))")])
        js = run_twin(self.tmp, "NQ_1h", "60", "NQ", bars=1500, script=pine, tag="_fpot")
        res = r10.check(js, ref_out=os.path.join(self.tmp, "chk_fpot.csv.gz"))
        self.assertEqual(res.exit_code, 1, res.text())
        self.assertFalse(res.summary["gates"]["parity"])
        self.assertTrue(res.summary["gates"]["unit_python"])                # the Python asserts still hold
        cols = {c["column"]: c for c in res.summary["columns"]}
        self.assertGreater(cols["pUp"]["value_mismatch"], 0)
        self.assertGreater(cols["unit"]["value_mismatch"], 0)               # U3 fails inside the Pine

    def test_es_5m_and_leftmost_control(self):
        js, _ = self.both("ES_5m", "5", "ES", 300_000, 8000)
        run, found = r10.load_export(js)
        eu, ed = r10._col(run, found["logitUp"]), r10._col(run, found["logitDn"])
        n = len(eu)
        w, e = np.arange(n) >= 513, np.arange(n) >= 13
        bf = r10.draw_score_bruteforce(eu, ed, w, e)
        ml = r10.draw_score_mirror(eu, ed, w, e, search="leftmost")
        k = ndiff(ml["ds_up"], bf["ds_up"]) + ndiff(ml["ds_dn"], bf["ds_dn"])
        self.assertGreater(k, 10)
        pine = variant(self.tmp, "left", [(
            "    int r = n == 0 ? 0 : array.binary_search_rightmost(m, v)\n    int c = r\n    if r < n\n"
            "        if array.get(m, r) <= v\n            c := r + 1\n    c",
            "    int c = n == 0 ? 0 : array.binary_search_leftmost(m, v) + 1\n    c")])
        js2 = run_twin(self.tmp, "ES_5m", "5", "ES", bars=8000, script=pine, tag="_left")
        res = r10.check(js2, ref_out=os.path.join(self.tmp, "chk_left.csv.gz"))
        self.assertEqual(res.exit_code, 1, res.text())
        cols = {c["column"]: c for c in res.summary["columns"]}
        self.assertEqual(cols["dsUp"]["value_mismatch"] + cols["dsDn"]["value_mismatch"], k)


if __name__ == "__main__":
    unittest.main()
