#!/usr/bin/env python3
"""Tests for ref_s11_cone.py (stdlib unittest; the Phase 5 venv has no pytest).

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase5/ref/tests/test_ref_s11_cone.py [-v]

1. Hand-computed fixtures: the F-37 anchor sets and the FORECAST §7.3 constants, Hazen (EX-13) and numpy's 'hazen',
   the two-sorted-run selection of abs values (F-41), the QBuf mirror under random operations (A-19 in miniature),
   sqrt(k) interpolation (exact on a sqrt(k) law; EX-14 +0.28 %), Wilson (EX-29), the status machine (thresholds,
   U0, the 15-30m cap, g na, styles), FQS (EX-22 = 50.0), the HOLE rules, the HOLE skip with GAP windows kept, the
   engine against an O(N W) brute force, the coverage ring (FI-13 gate, freeze, score at t + H, HOLE discard, ring
   cap ceil(25H/S)), the EM_H fallback, the last-bar polygon, the E1 port against e1_eval.rolling_q_group verbatim.
2. Data lab (needs NQ_1h / ES_5m): E1 parity on the same ring contents (<= 1e-9 ATR), A-19 over 3,000 bars, causality
   (a prefix run equals the full run's prefix), the recorded full-history coverage and status bars, the CLI outputs,
   poly-check / e1-check exit codes on synthetic PineTS JSON.
3. PineTS (needs node + the harness): tests/fixtures/s11_probe.pine, an ARCH-written Pine twin (HOLE "dt" rule), equals
   the reference on every plotted column on NQ 1h (full), ES 5m and BTC 1h (first 8,000 bars each); its end-of-run
   polygon passes poly-check and its own terc/HOLE/q plots pass e1-check.
Groups 2-3 are skipped, with a reason, when a data file, node, the harness or the E1 code is missing.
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

import numpy as np  # noqa: E402

import compare_pinets as cp  # noqa: E402
import ref_s11_cone as s11  # noqa: E402
import refcommon as rc  # noqa: E402

NAN = float("nan")
NODE = shutil.which("node") or ("/opt/node22/bin/node" if os.path.isfile("/opt/node22/bin/node") else None)
PROBE = os.path.join(HERE, "fixtures", "s11_probe.pine")
HARNESS_OK = NODE is not None and os.path.isfile(rc.RUN_PINETS) and os.path.isdir(
    os.path.join(os.path.dirname(rc.RUN_PINETS), "node_modules", "pinets"))
E1_OK = os.path.isfile(os.path.join(s11.E1_DIR, "e1_eval.py"))
try:
    import scipy  # noqa: F401  (e1_eval imports scipy.stats)
except ImportError:  # pragma: no cover
    E1_OK = False


def _load_json(path: str):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _dump_json(obj, path: str) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh)


def has_data(*ids: str) -> bool:
    return all(os.path.isfile(os.path.join(rc.DATA_DIR, f"{i}.csv.gz")) for i in ids)


def same(a, b) -> bool:
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    return a.shape == b.shape and bool(np.all((a == b) | (np.isnan(a) & np.isnan(b))))


def synth(n: int, seed: int = 7, hole_at=(), na_terc: int = 0, n_terc: int = 3):
    """A random walk with ATR-like scale, a random tercile (na on the first na_terc bars) and HOLE flags."""
    rng = np.random.default_rng(seed)
    close = 100.0 + np.cumsum(rng.normal(0, 1, n))
    atr = 1.0 + 0.2 * rng.random(n)
    terc = rng.integers(0, n_terc, n).astype(float)
    terc[:na_terc] = np.nan
    hole = np.zeros(n, dtype=bool)
    for h in hole_at:
        hole[h] = True
    return close, atr, terc, hole


# =====================================================================================================
# 1. Hand-computed fixtures
# =====================================================================================================
class TestConstants(unittest.TestCase):
    def test_pine_round_ties_up(self):
        self.assertEqual([s11.pine_round(x) for x in (0.5, 1.5, 2.5, -0.5, -1.5, 2.4999)], [1, 2, 3, 0, -1, 2])

    def test_anchor_sets_f37(self):
        want = {5: [1, 2, 3, 4, 5], 10: [1, 2, 3, 5, 7, 8, 10], 20: [1, 3, 7, 10, 13, 17, 20],
                40: [1, 3, 7, 13, 20, 27, 33, 40], 60: [1, 3, 10, 20, 30, 40, 50, 60],
                80: [1, 3, 13, 27, 40, 53, 67, 80], 100: [1, 3, 17, 33, 50, 67, 83, 100],
                120: [1, 3, 20, 40, 60, 80, 100, 120]}
        for H, ks in want.items():
            self.assertEqual(s11.anchors_for(H), ks, H)

    def test_forecast_7_3_table(self):
        # H: (S, W_g, NORMAL bars, PROVISIONAL bars, 0.42156 sqrt(H) to 2 dp, N_cov)
        tab = {5: (1, 165, 880, 655, 0.94, 125), 10: (1, 330, 1260, 810, 1.33, 250), 20: (2, 660, 2020, 1120, 1.89, 250),
               40: (3, 1320, 3540, 1740, 2.67, 334), 60: (5, 1980, 5060, 2360, 3.27, 300),
               80: (7, 2640, 6580, 2980, 3.77, 286), 100: (8, 3300, 8100, 3600, 4.22, 313),
               120: (10, 3960, 9620, 4220, 4.62, 300)}
        for H, (S, W, nb, pb, em, ncov) in tab.items():
            c = s11.horizon_constants(H)
            self.assertEqual((c["S"], c["W_g"], c["normal_bars"], c["provisional_bars"], c["N_cov"]),
                             (S, W, nb, pb, ncov), H)
            self.assertAlmostEqual(round(c["em_fallback_atr"], 2), em, places=9)
        self.assertTrue(s11.horizon_constants(40, 15)["cap_15_30"])
        self.assertFalse(s11.horizon_constants(20, 15)["cap_15_30"])
        self.assertFalse(s11.horizon_constants(60, 60)["cap_15_30"])
        self.assertTrue(s11.horizon_constants(60, 60, asset_class="EQIDX")["cap_cme"])
        self.assertEqual(s11.horizon_constants(60, 60, asset_class="EQIDX")["cap"], s11.CAP_CME)
        self.assertFalse(s11.horizon_constants(20, 5, asset_class="EQIDX")["cap_cme"])

    def test_asset_class_f05(self):
        self.assertEqual(s11.asset_class_of("NQ", "futures"), "EQIDX")
        self.assertEqual(s11.asset_class_of("M2K", "futures"), "EQIDX")
        self.assertEqual(s11.asset_class_of("MCL", "futures"), "ENERGY")
        self.assertEqual(s11.asset_class_of("SI", "futures"), "METALS")
        self.assertEqual(s11.asset_class_of("CL", "stock"), "OTHER")          # E12 R10 pass 2: NYSE:CL is OTHER
        self.assertEqual(s11.asset_class_of("ES", "index"), "OTHER")
        self.assertEqual(s11.asset_class_of("BTCUSDT", "crypto"), "CRYPTO")
        self.assertEqual(s11.asset_class_of("EURUSD", "forex"), "OTHER")
        self.assertEqual({k: s11._symbol_class(k) for k in ("NQ", "ES", "YM", "RTY", "CL", "GC", "BTC", "EURUSD")},
                         {"NQ": "EQIDX", "ES": "EQIDX", "YM": "EQIDX", "RTY": "EQIDX", "CL": "ENERGY", "GC": "METALS",
                          "BTC": "CRYPTO", "EURUSD": "OTHER"})
        self.assertIsNone(s11._symbol_class("XYZ"))

    def test_caps_arch_6_3(self):
        cap, C15, CME, NO = s11.cone_cap, s11.CAP_15_30, s11.CAP_CME, s11.CAP_NONE
        # CME cap: EQIDX/ENERGY, 5m..1h, H >= 40
        for tf in (5, 10, 60):
            for H in (40, 60, 120):
                self.assertEqual(cap(tf, H, "EQIDX"), CME, (tf, H))
                self.assertEqual(cap(tf, H, "ENERGY"), CME, (tf, H))
                self.assertEqual(cap(tf, H, "METALS"), NO, (tf, H))
                self.assertEqual(cap(tf, H, "CRYPTO"), NO, (tf, H))
            self.assertEqual(cap(tf, 20, "EQIDX"), NO)
            self.assertEqual(cap(tf, 39, "EQIDX"), NO)
        for tf in (1, 3, 120, 240, 1440):
            self.assertEqual(cap(tf, 60, "EQIDX"), NO, tf)
        # 15m-30m cap: any class, H > 20; it wins on a CME 15m chart at H >= 40 (the S11 card's "15m cap text")
        for cls in ("EQIDX", "CRYPTO", "OTHER", None):
            self.assertEqual(cap(15, 40, cls), C15)
            self.assertEqual(cap(30, 21, cls), C15)
            self.assertEqual(cap(15, 20, cls), NO)
        self.assertEqual(cap(15, 40, "EQIDX", cap_15_30=False), CME)
        self.assertEqual(cap(60, 60, "EQIDX", cap_cme=False), NO)
        self.assertEqual(cap(None, 60, "EQIDX"), NO)
        self.assertEqual(s11.CAP_RULES[CME], {"tf_min": (5, 60), "H_ge": 40, "classes": ("EQIDX", "ENERGY")})

    def test_status_text(self):
        T = s11.cone_text
        self.assertEqual(T(s11.NORMAL, 0), 0)
        self.assertEqual([T(s11.PROVISIONAL, c) for c in (0, 1, 2)], [1, 2, 3])
        self.assertEqual(T(s11.U0, 2), 4)
        self.assertEqual(T(s11.NONE, 1), 5)
        self.assertEqual(s11.TEXT_NAME[3], "range provisional beyond 40 bars on CME 5m-1h (E17)")
        self.assertEqual(s11.TEXT_NAME[2], "range provisional beyond 20 bars on 15m (E17)")
        self.assertEqual(s11.TEXT_NAME[5].format(N=100), "not enough history for a range (needs \u2248 100 more bars)")

    def test_params_validation(self):
        with self.assertRaises(KeyError):
            s11._params({"nope": 1})
        with self.assertRaises(ValueError):
            s11._params({"quantile": "type7"})


class TestQuantiles(unittest.TestCase):
    EX13 = [-3.1, -2.2, -1.4, -0.9, -0.3, 0.2, 0.6, 1.1, 1.9, 2.8, 4.0]

    def test_ex13(self):
        self.assertAlmostEqual(s11.hazen(self.EX13, 10), -2.56, places=12)
        self.assertAlmostEqual(s11.hazen(self.EX13, 50), 0.20, places=12)
        self.assertAlmostEqual(s11.hazen(self.EX13, 90), 3.28, places=12)
        self.assertAlmostEqual(s11.median_abs_hazen(self.EX13), 1.40, places=12)

    def test_edges(self):
        self.assertTrue(math.isnan(s11.hazen([], 50)))
        self.assertEqual(s11.hazen([2.0], 10), 2.0)
        self.assertEqual(s11.hazen([1.0, 3.0], 10), 1.0)        # kappa = -0.3 -> x(0)
        self.assertEqual(s11.hazen([1.0, 3.0], 90), 3.0)        # kappa = 1.3 -> x(n-1)
        self.assertEqual(s11.hazen([1.0, 3.0], 50), 2.0)
        self.assertTrue(math.isnan(s11.median_abs_hazen([])))

    def test_numpy_agreement(self):
        rng = np.random.default_rng(1)
        for n in (1, 2, 3, 7, 10, 11, 33, 100, 1980):
            x = np.sort(rng.normal(0, 3, n))
            for p in (0, 1, 10, 25, 50, 75, 90, 99, 100):
                self.assertAlmostEqual(s11.hazen(x, p), float(np.quantile(x, p / 100, method="hazen")), delta=1e-12)
                self.assertAlmostEqual(s11.quantile_sorted(x, p, "linear"),
                                       float(np.quantile(x, p / 100, method="linear")), delta=1e-12)
            self.assertAlmostEqual(s11.median_abs_hazen(x),
                                   float(np.quantile(np.abs(x), 0.5, method="hazen")), delta=1e-12)

    def test_kth_smallest_abs_brute(self):
        rng = np.random.default_rng(2)
        for trial in range(300):
            n = int(rng.integers(1, 40))
            kind = trial % 4
            x = rng.normal(0, 1, n) if kind == 0 else -np.abs(rng.normal(0, 1, n)) if kind == 1 else \
                np.abs(rng.normal(0, 1, n)) if kind == 2 else rng.integers(-3, 4, n).astype(float)
            s = sorted(x.tolist())
            want = sorted(abs(v) for v in s)
            for i in range(n):
                self.assertEqual(s11.kth_smallest_abs(s, i), want[i], (s, i))

    def test_wilson_ex29(self):
        lo, hi = s11.wilson(0.77, 25)
        self.assertEqual((round(lo, 3), round(hi, 3)), (0.576, 0.892))
        self.assertTrue(all(math.isnan(v) for v in s11.wilson(0.5, 0)))


class TestQBuf(unittest.TestCase):
    def test_mirror_equals_sorted_ring_random(self):
        rng = np.random.default_rng(3)
        for cap in (1, 2, 5, 17, 200):
            q = s11.QBuf(cap, mirror_on=True)
            hist = []
            for _ in range(800):
                z = float(rng.integers(-5, 6)) if rng.random() < 0.3 else float(rng.normal())
                old = q.push(z)
                hist.append(z)
                self.assertEqual(old, hist[-cap - 1] if len(hist) > cap else None)
                self.assertEqual(q.mirror, sorted(q.ring))
                self.assertEqual(q.chrono(), hist[-cap:])
                for p in (10, 50, 90):
                    self.assertEqual(q.quantile(p), s11.hazen(sorted(hist[-cap:]), p))

    def test_cap_validation(self):
        with self.assertRaises(ValueError):
            s11.QBuf(0)


class TestSqrtK(unittest.TestCase):
    def test_exact_on_sqrt_law(self):
        H = 60
        anc = {k: 1.7 * math.sqrt(k) for k in s11.anchors_for(H)}
        out = s11.sqrtk_interp(anc, H)
        self.assertEqual(out[0], 0.0)
        for k in range(H + 1):
            self.assertAlmostEqual(out[k], 1.7 * math.sqrt(k), places=12)

    def test_ex14(self):
        out = s11.sqrtk_interp({20: 20 ** 0.7, 30: 30 ** 0.7}, 30)
        err = 100 * (out[25] / 25 ** 0.7 - 1)
        self.assertAlmostEqual(err, 0.28, delta=0.005)
        self.assertEqual(out[20], 20 ** 0.7)
        self.assertEqual(out[30], 30 ** 0.7)

    def test_empty_anchor_skipped(self):
        out = s11.sqrtk_interp({1: 1.0, 3: NAN, 5: 3.0}, 5)
        self.assertAlmostEqual(out[3], 1.0 + 2.0 * (math.sqrt(3) - 1) / (math.sqrt(5) - 1), places=12)
        self.assertTrue(math.isnan(s11.sqrtk_interp({1: 1.0}, 3)[2]))


class TestStatusAndFQS(unittest.TestCase):
    def test_thresholds(self):
        H = 60
        N, P, U, Z = s11.NORMAL, s11.PROVISIONAL, s11.U0, s11.NONE
        self.assertEqual(s11.cone_status(25 * H, 25 * H, H), (N, 1, False))
        self.assertEqual(s11.cone_status(25 * H - 1, 25 * H, H), (P, 2, False))
        self.assertEqual(s11.cone_status(10 * H, 10 * H, H), (P, 2, False))
        self.assertEqual(s11.cone_status(10 * H - 1, 10 * H, H), (U, 2, True))
        self.assertEqual(s11.cone_status(0, 25 * H, H), (U, 1, True))           # U0 solid by the pooled n_eff
        self.assertEqual(s11.cone_status(10 * H - 1, 10 * H - 1, H), (Z, 0, True))
        self.assertEqual(s11.cone_status(30 * H, 90 * H, H, g_valid=False), (Z, 0, True))
        self.assertEqual(s11.cone_status(30 * H, 90 * H, H, cap=True), (P, 2, False))   # 15-30m, H > 20
        self.assertEqual(s11.cone_status(0, 30 * H, H, cap=True), (U, 2, True))
        for c in (s11.CAP_15_30, s11.CAP_CME):
            self.assertEqual(s11.cone_status(30 * H, 90 * H, H, cap=c), (P, 2, False))
            self.assertEqual(s11.cone_status(12 * H, 90 * H, H, cap=c), (P, 2, False))
            self.assertEqual(s11.cone_status(0, 30 * H, H, cap=c), (U, 2, True))

    def test_ex22(self):
        f = s11.fqs_parts(14.0, 14.0, 0.77, 1.0, 1.0)
        self.assertAlmostEqual(f["cs"], 0.7892, delta=5e-5)
        self.assertAlmostEqual(f["qN"], 0.56, places=12)
        self.assertAlmostEqual(f["qCov"], 0.892, delta=5e-4)
        self.assertEqual(round(f["fqs"], 1), 50.0)
        self.assertEqual(s11.fqs_parts(30.0, 0.0, NAN, 1.0, 0.8)["fqs"], 80.0)     # no scored origin: c_s = 0.80
        self.assertTrue(math.isnan(s11.fqs_parts(NAN, 5.0, 0.8, 1.0, 1.0)["fqs"]))
        self.assertEqual(s11.fqs_parts(30.0, 25.0, 0.5, 1.0, 1.0)["qCov"], 0.0)


class TestHoleRules(unittest.TestCase):
    @staticmethod
    def ms(*iso):
        import datetime as dt
        return np.array([int(dt.datetime.fromisoformat(x + "+00:00").timestamp() * 1000) for x in iso], dtype=np.int64)

    def test_dt_and_template(self):
        h = 3_600_000
        # Thu 2025-04-17 (EDT): bars 19:00Z and 20:00Z, the next bar Sun 2025-04-20 22:00Z (Good Friday closed: the
        # Friday session 18:00 ET Thu .. 17:00 ET Fri is unscheduled time, 23 h > 4 h)
        t = self.ms("2025-04-17T19:00", "2025-04-17T20:00", "2025-04-20T22:00", "2025-04-20T23:00")
        self.assertEqual(s11.hole_flags(t, h, None, "dt").tolist(), [False, False, True, False])
        self.assertEqual(s11.hole_flags(t, h, "CME", "none").tolist(), [False] * 4)
        self.assertEqual(s11.hole_flags(t, h, "CME", "template").tolist(), [False, False, True, False])
        self.assertEqual(s11.hole_flags(t, h, "CRYPTO", "template").tolist(), [False, False, True, False])
        # a normal weekend (the Fri 20:00Z bar closes at 17:00 ET, Sun 18:00 ET open): scheduled, no HOLE
        t2 = self.ms("2025-04-25T19:00", "2025-04-25T20:00", "2025-04-27T22:00", "2025-04-27T23:00")
        self.assertEqual(s11.hole_flags(t2, h, "CME", "template").tolist(), [False] * 4)
        self.assertEqual(s11.hole_flags(t2, h, None, "dt").tolist(), [False, False, True, False])
        # the daily 17:00-18:00 ET halt: scheduled (and only 60 min under "dt")
        t2b = self.ms("2025-04-28T19:00", "2025-04-28T20:00", "2025-04-28T22:00")
        self.assertEqual(s11.hole_flags(t2b, h, "CME", "template").tolist(), [False] * 3)
        self.assertEqual(s11.hole_flags(t2b, h, None, "dt").tolist(), [False] * 3)
        # 5 h of unscheduled time inside a session -> HOLE (strict > 240 min); exactly 4 h -> not
        t3 = self.ms("2025-04-29T01:00", "2025-04-29T07:00", "2025-04-29T12:00")
        self.assertEqual(s11.hole_flags(t3, h, "CME", "template").tolist(), [False, True, False])


def brute_rings(C, A, G, HL, EN, k, W):
    """At each bar t, the k-ring contents per tercile (chronological), by replaying every append from scratch."""
    n = len(C)
    out = []
    apps = []
    for t in range(n):
        if EN[t]:
            s = t - k
            if s >= 0 and A[s] == A[s] and A[s] > 0 and G[s] == G[s] and not HL[s + 1:t + 1].any():
                apps.append((int(G[s]), (C[t] - C[s]) / A[s]))
        out.append([[z for g, z in apps if g == gg][-W:] for gg in range(3)])
    return out


class TestEngine(unittest.TestCase):
    def run_synth(self, n=900, H=5, seed=7, hole_at=(), na_terc=30, params=None, engine=None, gap=None):
        C, A, G, HL = synth(n, seed, hole_at, na_terc)
        EN = np.ones(n, dtype=bool) if engine is None else engine
        tau = np.arange(n, dtype=np.int64)
        p = {"warm_bars": 0}
        p.update(params or {})
        cols, state = s11.run_cone(C, A, G, HL, EN, tau, H, 60, p, gap=gap)
        return (C, A, G, HL, EN), cols, state

    def test_engine_vs_brute_force(self):
        H = 5
        en = np.ones(700, dtype=bool)
        en[[100, 101, 333]] = False
        (C, A, G, HL, EN), cols, state = self.run_synth(700, H, hole_at=(50, 51, 400), engine=en)
        W = 33 * H
        br = brute_rings(C, A, G, HL, EN, H, W)
        for t in range(700):
            sizes = [len(br[t][g]) for g in range(3)]
            self.assertEqual([cols["nH0"][t], cols["nH1"][t], cols["nH2"][t]], sizes, t)
            if G[t] == G[t] and sizes[int(G[t])]:
                v = sorted(br[t][int(G[t])])
                for p, c in ((10, "q10H"), (50, "q50H"), (90, "q90H")):
                    self.assertEqual(cols[c][t], s11.hazen(v, p), (t, c))
                self.assertAlmostEqual(cols["M_Hg"][t], float(np.quantile(np.abs(v), 0.5, method="hazen")),
                                       delta=1e-12)
            else:
                self.assertTrue(math.isnan(cols["q10H"][t]))
        # every anchor ring at the end equals the brute force (chronological order included)
        for k in state["anchors"]:
            bk = brute_rings(C, A, G, HL, EN, k, W)[-1]
            for g in range(3):
                self.assertEqual(state["rings"][k][g].chrono(), bk[g], (k, g))

    def test_hole_skip_gap_kept(self):
        H = 5
        n = 300
        gap = np.zeros(n, dtype=bool)
        gap[[120, 121]] = True
        (C, A, G, HL, EN), cols, state = self.run_synth(n, H, hole_at=(150,), na_terc=0, gap=gap)
        sk = state["skips"]
        for k in state["anchors"]:
            self.assertEqual(sk[k]["hole"], k, k)                      # windows (s, t] containing bar 150: t = 150..150+k-1
            self.assertEqual(sk[k]["appended"], n - k - k, k)
        self.assertEqual(cols["integFlag"][[120, 121, 150]].tolist(), [1.0, 1.0, 1.0])
        self.assertAlmostEqual(cols["qData"][124], 1 - 2 / 5, places=12)
        self.assertAlmostEqual(cols["qData"][125], 1 - 1 / 5, places=12)
        self.assertAlmostEqual(cols["qData"][126], 1.0, places=12)

    def test_coverage_ring_against_replay(self):
        H = 5
        n = 2500
        (C, A, G, HL, EN), cols, state = self.run_synth(n, H, hole_at=(700, 1500), na_terc=0)
        S, NCOV = 1, 125
        orig = np.flatnonzero(cols["covOrigin"] == 1)
        # FI-13: origins only in NORMAL / PROVISIONAL, on every tau % S == 0 bar with such a status
        self.assertTrue(np.all(np.isin(cols["coneStatus"][orig], (s11.NORMAL, s11.PROVISIONAL))))
        okst = np.isin(cols["coneStatus"], (s11.NORMAL, s11.PROVISIONAL)) & ~np.isnan(cols["q10H"])
        self.assertTrue(same(cols["covOrigin"], okst.astype(float)))
        scored = []
        disc = 0
        for b in orig:
            if b + H >= n:
                continue
            if HL[b + 1:b + H + 1].any():
                disc += 1
                continue
            z = (C[b + H] - C[b]) / A[b]
            scored.append((b + H, cols["q10H"][b] <= z <= cols["q90H"][b], z < cols["q10H"][b], int(G[b])))
        self.assertEqual(cols["covDiscard"][-1], disc)
        for t in (orig[0] + H - 1, orig[0] + H, 400, 1000, n - 1):
            done = [r for r in scored if r[0] <= t][-NCOV:]
            self.assertEqual(cols["covN"][t], len(done), t)
            self.assertEqual(cols["covIn"][t], sum(r[1] for r in done), t)
            self.assertEqual(cols["covBelowN"][t], sum(r[2] for r in done), t)
            if done:
                self.assertEqual(cols["covHatRaw"][t], sum(r[1] for r in done) / len(done))
                self.assertEqual(cols["covNeff"][t], len(done) * S / H)
                g0 = [r[1] for r in done if r[3] == 0]
                if g0:
                    self.assertEqual(cols["covHat0"][t], sum(g0) / len(g0))
        self.assertEqual(cols["covN"][-1], NCOV)
        self.assertEqual(cols["covNeff"][-1], 25.0)
        self.assertEqual(cols["covHat"][-1], cols["covHatRaw"][-1])                 # n_eff,cov = 25 -> shown
        # FQS from its parts on the last bar
        f = s11.fqs_parts(cols["nEffH"][-1], cols["covNeff"][-1], cols["covHatRaw"][-1], cols["qData"][-1],
                          cols["qReg"][-1])
        self.assertEqual(cols["fqs"][-1], f["fqs"])

    def test_coverage_stride_and_warm(self):
        H = 40                                                             # S = 3
        n = 6000
        C, A, G, HL = synth(n, 11, (), 0, n_terc=1)
        EN = np.ones(n, dtype=bool)
        tau = np.arange(n, dtype=np.int64) + 1                             # tau % 3 == 0 at bars 2, 5, 8, ...
        cols, state = s11.run_cone(C, A, G, HL, EN, tau, H, 60)
        orig = np.flatnonzero(cols["covOrigin"] == 1)
        self.assertTrue(np.all(tau[orig] % 3 == 0))
        self.assertTrue(np.all(orig >= 513))
        self.assertEqual(state["constants"]["N_cov"], 334)
        self.assertLessEqual(cols["covN"].max(), 334)

    def test_em_fallback_and_status_columns(self):
        H = 5
        (C, A, G, HL, EN), cols, state = self.run_synth(400, H, na_terc=30)
        nT = np.where(np.isnan(G), 0, np.choose(np.nan_to_num(G).astype(int), [cols["nH0"], cols["nH1"], cols["nH2"]]))
        model = nT < 10 * H
        emc = 0.42156 * math.sqrt(H)
        self.assertTrue(np.allclose(cols["EM_H"][model], A[model] * emc, rtol=0, atol=1e-12))
        self.assertTrue(np.all(cols["emModel"][model] == 1))
        self.assertTrue(np.allclose(cols["EM_H"][~model], A[~model] * cols["M_Hg"][~model], rtol=0, atol=1e-12))
        self.assertTrue(np.all(cols["coneStatus"][:30] == s11.NONE))
        for t in range(400):
            g_ok = G[t] == G[t]
            pooled = int(cols["nH0"][t] + cols["nH1"][t] + cols["nH2"][t])
            st, sty, em = s11.cone_status(int(nT[t]), pooled, H, g_ok)
            self.assertEqual((cols["coneStatus"][t], cols["coneStyle"][t], bool(cols["emModel"][t])), (st, sty, em), t)
            self.assertEqual(cols["coneStatusRaw"][t], st)
            self.assertEqual(cols["coneCap"][t], 0)
            self.assertEqual(cols["coneText"][t], s11.cone_text(st, 0))
            if st == s11.NONE:
                self.assertEqual(cols["noneWait"][t], max(0, 10 * H - pooled))
            else:
                self.assertTrue(math.isnan(cols["noneWait"][t]))
            if g_ok and nT[t] < 10 * H:
                self.assertEqual(cols["n7Wait"][t], 3 * (10 * H - nT[t]))
            else:
                self.assertTrue(math.isnan(cols["n7Wait"][t]))
        self.assertTrue(np.all(cols["noneWait"][:30] == 10 * H - (cols["nH0"] + cols["nH1"] + cols["nH2"])[:30]))
        u0 = np.flatnonzero(cols["coneStatus"] == s11.U0)
        self.assertGreater(len(u0), 0)
        self.assertTrue(np.all(~np.isnan(cols["bandQ10H"][u0])))
        self.assertTrue(np.all(np.isnan(cols["bandQ10H"][cols["coneStatus"] == s11.NONE])))
        st_ = cols["coneStatus"].astype(int)
        sty = cols["coneStyle"].astype(int)
        raw = cols["coneStatusRaw"].astype(int)
        txt = cols["coneText"].astype(int)
        self.assertTrue(np.all(cols["coneCode"] == st_ + 10 * sty + 100 * txt + 1000 * cols["coneCap"] + 10000 * raw))
        self.assertTrue(np.all(cols["covPack"] == cols["covN"] + 1e3 * cols["covIn"] + 1e6 * cols["covBelowN"]
                               + 1e9 * cols["covAboveN"]))

    def test_cme_cap_columns(self):
        H = 5
        C, A, G, HL = synth(900, 7, (), 30)
        tau = np.arange(900, dtype=np.int64)
        ones = np.ones(900, dtype=bool)
        base, _ = s11.run_cone(C, A, G, HL, ones, tau, H, 60, {"warm_bars": 0})
        # H = 5 is below 40: no cap even for EQIDX
        capd, _ = s11.run_cone(C, A, G, HL, ones, tau, H, 60, {"warm_bars": 0, "asset_class": "EQIDX"})
        self.assertTrue(same(base["coneStatus"], capd["coneStatus"]))
        H = 40
        C, A, G, HL = synth(12000, 11, (), 30)
        tau = np.arange(12000, dtype=np.int64)
        ones = np.ones(12000, dtype=bool)
        free, _ = s11.run_cone(C, A, G, HL, ones, tau, H, 60, {"warm_bars": 0})
        capd, st = s11.run_cone(C, A, G, HL, ones, tau, H, 60, {"warm_bars": 0}, asset_class="EQIDX")
        self.assertEqual(st["cap"], s11.CAP_CME)
        self.assertTrue(np.any(free["coneStatus"] == s11.NORMAL))
        self.assertFalse(np.any(capd["coneStatus"] == s11.NORMAL))
        self.assertTrue(same(free["coneStatus"], capd["coneStatusRaw"]))
        nrm = free["coneStatus"] == s11.NORMAL
        self.assertTrue(np.all(capd["coneStatus"][nrm] == s11.PROVISIONAL))
        self.assertTrue(np.all(capd["coneStyle"][nrm] == 2))
        prov = capd["coneStatus"] == s11.PROVISIONAL
        self.assertTrue(np.all(capd["coneText"][prov] == 3))
        self.assertTrue(np.all(free["coneText"][free["coneStatus"] == s11.PROVISIONAL] == 1))
        self.assertTrue(np.all(capd["coneCap"] == s11.CAP_CME))
        # nothing else changes: quantiles, bands, coverage ring, EM_H
        for c in ("q10H", "q90H", "bandQ10H", "bandQ90H", "EM_H", "covN", "covIn", "covOrigin", "fqs"):
            self.assertTrue(same(free[c], capd[c]), c)
        chk = s11.cap_check({k: capd[k] for k in capd}, H, s11.CAP_CME)
        self.assertTrue(chk["pass"], chk)
        chk0 = s11.cap_check({k: free[k] for k in free}, H, s11.CAP_NONE)
        self.assertTrue(chk0["pass"], chk0)
        # params["asset_class"] overrides the symbol's class; cap_cme False lifts the cap (the VP-D4 one-line lift)
        lifted, st2 = s11.run_cone(C, A, G, HL, ones, tau, H, 60, {"warm_bars": 0, "cap_cme": False},
                                   asset_class="EQIDX")
        self.assertEqual(st2["cap"], s11.CAP_NONE)
        self.assertTrue(same(lifted["coneStatus"], free["coneStatus"]))
        over, st3 = s11.run_cone(C, A, G, HL, ones, tau, H, 60, {"warm_bars": 0, "asset_class": "CRYPTO"},
                                 asset_class="EQIDX")
        self.assertEqual(st3["cap"], s11.CAP_NONE)

    def test_u0_pooled_band(self):
        H = 5
        n = 120
        C, A, _, HL = synth(n, 5)
        G = np.full(n, 0.0)
        G[60:] = 1.0                                                        # tercile 0 fills, then tercile 1 starts
        cols, state = s11.run_cone(C, A, G, HL, np.ones(n, bool), np.arange(n), H, 60, {"warm_bars": 0})
        t = 70                                                              # ring 1 empty-ish, pooled >= 10H
        self.assertEqual(cols["coneStatus"][t], s11.U0)
        b = brute_rings(C, A, G, HL, np.ones(n, bool), H, 33 * H)[t]
        pooled = sorted(b[0] + b[1] + b[2])
        self.assertEqual(cols["bandQ10H"][t], s11.hazen(pooled, 10))
        self.assertEqual(cols["bandQ90H"][t], s11.hazen(pooled, 90))
        self.assertEqual(cols["rangeQ90"][t], C[t] + A[t] * s11.hazen(pooled, 90))
        cols2, _ = s11.run_cone(C, A, G, HL, np.ones(n, bool), np.arange(n), H, 60, {"warm_bars": 0, "u0_band": "na"})
        self.assertTrue(math.isnan(cols2["bandQ10H"][t]))
        # "tercile" = FORECAST §8.3 literal (C + A Q_{H,g_t} in U0 too); every other column is unchanged
        cols3, state3 = s11.run_cone(C, A, G, HL, np.ones(n, bool), np.arange(n), H, 60,
                                     {"warm_bars": 0, "u0_band": "tercile"})
        tq = sorted(b[1])
        self.assertTrue(len(tq) > 0)
        self.assertEqual(cols3["bandQ10H"][t], s11.hazen(tq, 10))
        self.assertEqual(cols3["bandQ10H"][t], cols3["q10H"][t])
        self.assertEqual(cols3["rangeQ90"][t], C[t] + A[t] * s11.hazen(tq, 90))
        for c in ("coneCode", "q10H", "q90H", "EM_H", "covPack", "fqs"):
            self.assertTrue(np.array_equal(cols3[c], cols[c], equal_nan=True), c)
        cone3 = s11.cone_at(state3, t, C[t], A[t], G[t], s11.U0)           # the drawn U0 polygon stays pooled
        self.assertTrue(cone3["pooled"])
        self.assertEqual(json.dumps(cone3, sort_keys=True),
                         json.dumps(s11.cone_at(state, t, C[t], A[t], G[t], s11.U0), sort_keys=True))

    def test_polygon(self):
        H = 5
        (C, A, G, HL, EN), cols, state = self.run_synth(900, H, na_terc=0)
        T = 899
        cone = s11.cone_at(state, T, C[T], A[T], G[T], int(cols["coneStatus"][T]))
        self.assertTrue(cone["drawn"])
        poly = cone["polygon"]
        self.assertEqual(len(poly), 2 * (H + 1))
        self.assertEqual([p["index"] for p in poly], [T + k for k in range(H + 1)] + [T + k for k in range(H, -1, -1)])
        self.assertEqual(poly[0]["price"], C[T])
        self.assertEqual(poly[-1]["price"], C[T])
        # at k = H the cone equals the k = H quantiles of the current tercile (the same ring as q10H/q90H)
        self.assertAlmostEqual(cone["upper"][H], C[T] + A[T] * cols["q90H"][T], delta=1e-9)
        self.assertAlmostEqual(cone["lower"][H], C[T] + A[T] * cols["q10H"][T], delta=1e-9)
        for k in state["anchors"]:
            v = state["rings"][k][int(G[T])].sorted_values()
            self.assertEqual(cone["qhat"]["90"][str(k)], s11.hazen(v, 90))
        none = s11.cone_at(state, T, C[T], A[T], NAN, s11.NONE)
        self.assertFalse(none["drawn"])


@unittest.skipUnless(E1_OK, "E1 research code or scipy not available")
class TestE1Port(unittest.TestCase):
    def test_port_equals_e1_verbatim(self):
        E = s11._import_e1()
        rng = np.random.default_rng(9)
        n = 3000
        z = rng.normal(0, 2, n)
        g = rng.integers(-1, 3, n)                                          # -1 = origin not kept
        for lag, W in ((5, 40), (60, 200), (1, 7)):
            ver = E.rolling_q_group(np.where(g >= 0, z, 0.0), g, lag, W, E.QS)
            port = s11.e1_u3_band(np.where(g >= 0, z, 0.0), g, lag, W, method="linear")
            self.assertTrue(same(np.round(ver, 12), np.round(port, 12)), (lag, W))
            self.assertGreater(int(np.sum(~np.isnan(ver[:, 0]))), 100)

    def test_ring_origins_feed_the_engine_rings(self):
        H = 5
        C, A, G, HL = synth(600, 3, (100, 300), 20)
        EN = np.ones(600, dtype=bool)
        EN[[200, 201]] = False
        cols, _ = s11.run_cone(C, A, G, HL, EN, np.arange(600), H, 60, {"warm_bars": 0})
        z, go = s11.ring_origins(C, A, G, HL, EN, H)
        band = s11.e1_u3_band(z, go, H, 33 * H, method="hazen", min_periods=1, g_target=G)
        for i, c in enumerate(("q10H", "q50H", "q90H")):
            ok = ~np.isnan(cols[c])
            self.assertTrue(same(np.isnan(band[:, i]), ~ok))
            self.assertLess(np.max(np.abs(band[ok, i] - cols[c][ok])), 1e-12)


# =====================================================================================================
# 2. Data lab
# =====================================================================================================
@unittest.skipUnless(has_data("NQ_1h", "ES_5m") and E1_OK, "NQ_1h/ES_5m or the E1 research code not available")
class TestDataLab(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nq_d = rc.load("NQ_1h")
        cls.nq = s11.compute(cls.nq_d, 60, "NQ", a19_window=(len(cls.nq_d) - 3000, len(cls.nq_d)))
        cls.nq_s = s11.summarize(cls.nq_d, cls.nq, e1=True)

    def test_e1_parity_same_rings(self):
        e = self.nq_s["e1_parity"]
        self.assertTrue(e["pass"])
        for v in e["engine_vs_e1port_hazen"].values():
            self.assertGreater(v["compared"], 5000)
            self.assertLessEqual(v["max_abs_diff"], 1e-9)
        self.assertTrue(e["port_validated_against_e1"])
        self.assertGreater(e["e1_verbatim_vs_port_linear"]["666"]["bars_with_value"], 3000)

    def test_es_5m_parity(self):
        d = rc.load("ES_5m", bars=8000)
        out = s11.compute(d, 5, "ES")
        a = out.attrs["s11"]
        cols = {c: out[c].to_numpy() for c in s11.COLUMNS if c != "time"}
        e = s11.e1_parity(a["inputs"], cols, a["H"], a["state"]["constants"]["W_g"])
        self.assertTrue(e["pass"] and e["port_validated_against_e1"])
        self.assertGreater(e["e1_verbatim_vs_port_linear"]["1980"]["bars_with_value"], 1000)

    def test_a19(self):
        a = self.nq_s["a19"]
        self.assertEqual(a["bars"], 3000)
        self.assertEqual(a["mismatches"], 0)
        self.assertTrue(a["mirror_equals_sorted_ring"])
        self.assertEqual(int(np.sum(~np.isnan(self.nq["a19Diff"].to_numpy()))), 3000)

    def test_causal_prefix(self):
        pre = s11.compute(rc.load("NQ_1h", bars=2500), 60, "NQ")
        for c in s11.COLUMNS:
            if c == "a19Diff":
                continue
            self.assertTrue(same(pre[c], self.nq[c].iloc[:2500]), c)

    def test_recorded_numbers(self):
        s = self.nq_s
        self.assertEqual(s["rows"], 6271)
        self.assertEqual(s["input"]["sha256"][:16], "d32fe8a350e78e97")
        self.assertEqual(s["hole"]["bars"], 5)
        cf = s["coverage_full"]["all"]
        self.assertEqual(cf["n"], 3750)
        self.assertAlmostEqual(cf["coverage"], 0.736267, places=6)        # outside 0.80 +- 3 pp: reported
        self.assertFalse(s["coverage_full"]["within_3pp_of_0.80"])
        # NQ 1h at H = 60 carries the CME cap (ARCH §6.3): NORMAL never shows; the n_eff class reaches it at 4212
        self.assertEqual(s["status_timeline"]["first_bar"], {"U0": 1172, "PROVISIONAL": 1594, "NORMAL": None,
                                                             "pooled_10H": 1172})
        self.assertEqual(s["status_timeline"]["first_bar_raw"], {"U0": 1172, "PROVISIONAL": 1594, "NORMAL": 4212})
        self.assertEqual(s["first_valid_bar"]["terc"], 513)
        self.assertEqual(s["last_bar_cone"]["status"], "PROVISIONAL")
        self.assertEqual(s["asset_class"], "EQIDX")
        self.assertEqual(s["cap"]["code"], s11.CAP_CME)
        self.assertEqual(s["cap"]["text"], "range provisional beyond 40 bars on CME 5m-1h (E17)")
        self.assertTrue(s["cap_check"]["pass"], s["cap_check"])
        self.assertEqual(s["coverage_full"]["neff_ge_25"]["n"], 993)
        cw = s["e1_parity"]["coverage_by_window"]
        self.assertAlmostEqual(cw["W=1980 hazen min_periods=600"]["coverage"], 0.736267, places=6)
        self.assertAlmostEqual(cw["W=666 linear min_periods=666"]["coverage"], 0.7473, delta=5e-5)

    def test_card_caps_and_timelines(self):
        """The S11 card's status and caps bullets on the reference side (the numbers the usage card records)."""
        # NQ 1h at H = 20: no cap; status bars vs ARCH §9.2 (U0 at g0 + H + 10H - 1; ~1,120 / ~2,020)
        d = rc.load("NQ_1h")
        o = s11.compute(d, 60, "NQ", {"H": 20})
        sm = s11.summarize(d, o)
        self.assertEqual(sm["cap"]["code"], s11.CAP_NONE)
        self.assertTrue(sm["cap_check"]["pass"])
        tl = sm["status_timeline"]
        self.assertEqual(tl["first_bar"]["U0"], 513 + 20 + 200 - 1)                    # exact: one origin per bar
        self.assertEqual(tl["predicted_bar"], {"U0": 732, "PROVISIONAL": 1120, "NORMAL": 2020})
        # recorded: the low-volatility tercile took ~78 % of the first origins, so PROVISIONAL / NORMAL came early
        self.assertEqual(tl["first_bar"], {"U0": 732, "PROVISIONAL": 790, "NORMAL": 1231, "pooled_10H": 732})
        self.assertEqual(tl["tercile_ring_fill_bar"]["0"], {"10H": 790, "25H": 1227, "full_33H": 1617})
        self.assertAlmostEqual(sm["coverage_full"]["all"]["coverage"], 0.780067, places=6)   # within 3 pp of 0.80
        # ES 5m: H = 60 capped (PROVISIONAL with the CME text at every n_eff >= 10); H = 20 reaches NORMAL at 25
        e = rc.load("ES_5m", bars=8000)
        for H, cap in ((60, s11.CAP_CME), (20, s11.CAP_NONE)):
            o = s11.compute(e, 5, "ES", {"H": H})
            c = s11.cap_check({k: o[k].to_numpy() for k in s11.COLUMNS if k != "time"}, H, cap)
            self.assertEqual(int(o["coneCap"].iloc[-1]), cap)
            self.assertTrue(c["pass"], (H, c))
            self.assertGreater(c["bars_neff_ge_25"], 0, H)
        # BTC 1h at H = 60: no cap, NORMAL reached
        if has_data("BTC_1h"):
            b = rc.load("BTC_1h", bars=8000)
            o = s11.compute(b, 60, "BTC", {"H": 60})
            c = s11.cap_check({k: o[k].to_numpy() for k in s11.COLUMNS if k != "time"}, 60, s11.CAP_NONE)
            self.assertTrue(c["pass"] and c["first_normal_bar"] is not None, c)
        # a 15m chart at H = 40: the 15m text (code 2), also on a CME root where both caps apply
        if has_data("NQ_15m"):
            q = rc.load("NQ_15m", bars=8000)
            o = s11.compute(q, 15, "NQ", {"H": 40})
            self.assertTrue(np.all(o["coneCap"] == s11.CAP_15_30))
            prov = o["coneStatus"] == s11.PROVISIONAL
            self.assertTrue(prov.any())
            self.assertTrue(np.all(o["coneText"][prov] == 2))
            self.assertFalse(np.any(o["coneStatus"] == s11.NORMAL))

    def test_cli_outputs_poly_and_e1_checks(self):
        tmp = tempfile.mkdtemp(prefix="ref_s11_cli_")
        try:
            out = os.path.join(tmp, "nq.csv.gz")
            self.assertEqual(s11.main(["--data", "NQ_1h", "--bars", "2500", "--out", out, "--quiet"]), 0)
            df, meta = rc.read_outputs(out)
            self.assertEqual(list(df.columns), s11.COLUMNS)
            self.assertEqual(meta["step"], "S11")
            self.assertEqual(meta["H"], 60)
            self.assertEqual(meta["warmup"], s11.WARMUP_BARS)
            summ = _load_json(os.path.join(tmp, "nq.summary.json"))
            # a synthetic PineTS run built from the reference itself
            d = rc.load("NQ_1h", bars=2500)
            run = {"meta": {"data_sha256": summ["input"]["sha256"]}, "times": d["time"].astype(int).tolist(),
                   "plots": {s11.Q_TITLES[0]: df["q10H"].tolist(), s11.Q_TITLES[1]: df["q50H"].tolist(),
                             s11.Q_TITLES[2]: df["q90H"].tolist(), "terc [L2]": df["terc"].tolist()},
                   "drawings": {"polylines": []}}
            lbc = summ["last_bar_cone"]
            if lbc.get("drawn"):
                run["drawings"]["polylines"] = [{"closed": True, "points": lbc["polygon"], "_deleted": False}]
            js = os.path.join(tmp, "run.json")
            _dump_json(rc._jsonable(run), js)
            self.assertEqual(s11.main(["e1-check", "--pinets", js, "--data", "NQ_1h", "--bars", "2500"]), 0)
            self.assertEqual(s11.main(["poly-check", "--pinets", js, "--summary",
                                       os.path.join(tmp, "nq.summary.json")]), 0)
            run["plots"][s11.Q_TITLES[2]][2400] = (run["plots"][s11.Q_TITLES[2]][2400] or 0) + 1e-6
            if run["drawings"]["polylines"]:
                run["drawings"]["polylines"][0]["points"][3]["price"] += 1e-3
            _dump_json(rc._jsonable(run), js)
            self.assertEqual(s11.main(["e1-check", "--pinets", js, "--data", "NQ_1h", "--bars", "2500"]), 1)
            if lbc.get("drawn"):
                self.assertEqual(s11.main(["poly-check", "--pinets", js, "--summary",
                                           os.path.join(tmp, "nq.summary.json")]), 1)
            self.assertEqual(s11.main(["e1-check", "--pinets", js, "--data", "NQ_1h", "--bars", "2500",
                                       "--terc-title", "nope"]), 2)
            run["meta"]["data_sha256"] = "x"
            _dump_json(rc._jsonable(run), js)
            self.assertEqual(s11.main(["poly-check", "--pinets", js, "--summary",
                                       os.path.join(tmp, "nq.summary.json")]), 2)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


# =====================================================================================================
# 3. PineTS twin
# =====================================================================================================
# PineTS rounds ta.* outputs to 10 decimals (A here). On BTC 1h 2012 (A ~ 0.002-0.05 USD) that moves z by ~1e-8
# relative, past the 1e-9 rule on the quantile columns only; the reference with A rounded the same way is exact.
PINETS_ROUNDING_COLS = {"q10H", "q50H", "q90H", "bandQ10H", "bandQ50H", "bandQ90H", "rangeQ10", "rangeQ90", "M_Hg",
                        "EM_H"}


def run_probe(tmp: str, data_id: str, tf: str, symbol: str, bars=None):
    js = os.path.join(tmp, f"{data_id}.json")
    cmd = [NODE, rc.RUN_PINETS, "--script", PROBE, "--data", rc.data_path(data_id), "--tf", tf, "--symbol", symbol,
           "--out", js, "--quiet", "--drawings"]
    if bars:
        cmd += ["--bars", str(bars)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    if r.returncode != 0:
        raise RuntimeError(f"run_pinets.mjs failed: {r.stderr}")
    d = rc.load(data_id, bars=bars)
    out = s11.compute(d, s11.s6.tf_minutes(tf), symbol, {"hole_rule": "dt"})
    ref = os.path.join(tmp, f"ref_{data_id}.csv.gz")
    rc.write_outputs(out, ref, {"input": d.attrs["input"], "warmup": dict(s11.WARMUP_BARS)})
    summ = os.path.join(tmp, f"ref_{data_id}.summary.json")
    _dump_json(rc._jsonable(s11.summarize(d, out)), summ)
    return js, ref, summ, d


@unittest.skipUnless(HARNESS_OK and has_data("NQ_1h", "ES_5m", "BTC_1h"), "node, the harness or data not available")
class TestPineTSProbe(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="ref_s11_probe_")
        cls.runs = {"NQ_1h": run_probe(cls.tmp, "NQ_1h", "60", "NQ"),
                    "ES_5m": run_probe(cls.tmp, "ES_5m", "5", "ES", bars=8000),
                    "BTC_1h": run_probe(cls.tmp, "BTC_1h", "60", "BTC", bars=8000)}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_probe_equals_reference_every_column(self):
        for name in ("NQ_1h", "ES_5m"):
            js, ref, _, _ = self.runs[name]
            plots = _load_json(js)["plots"]
            res = cp.compare(js, ref, [(t, t) for t in plots], exact=[c for c in s11.EXACT_COLUMNS if c in plots])
            self.assertTrue(res.ok, name + "\n" + res.text())
            self.assertGreaterEqual(len(res.columns), 41)

    def test_btc_2012_pinets_atr_rounding(self):
        js, ref, _, d = self.runs["BTC_1h"]
        plots = _load_json(js)["plots"]
        exact = [c for c in s11.EXACT_COLUMNS if c in plots]
        res = cp.compare(js, ref, [(t, t) for t in plots], exact=exact)
        bad = {c.column for c in res.columns if not c.ok}
        self.assertTrue(bad and bad <= PINETS_ROUNDING_COLS, bad)
        for c in res.columns:
            if c.column in bad:
                self.assertEqual(c.na_mismatch, 0)
                self.assertLess(c.max_rel, 5e-8)
        out = s11.compute(d, 60, "BTC", {"hole_rule": "dt", "atr_round": 10})
        ref10 = os.path.join(self.tmp, "ref_BTC_1h_atr10.csv.gz")
        rc.write_outputs(out, ref10, {"input": d.attrs["input"], "warmup": dict(s11.WARMUP_BARS)})
        res10 = cp.compare(js, ref10, [(t, t) for t in plots], exact=exact)
        self.assertTrue(res10.ok, res10.text())

    def test_probe_polygon(self):
        for name, (js, _, summ, _) in self.runs.items():
            r = s11.poly_check(_load_json(js), _load_json(summ))
            self.assertTrue(r["pass"], (name, r))

    @unittest.skipUnless(E1_OK, "E1 research code not available")
    def test_e1_check_on_probe(self):
        for name, (js, _, _, d) in self.runs.items():
            tf = 60 if name.endswith("1h") else 5
            r = s11.e1_check(_load_json(js), d, tf, name.split("_")[0], q_titles=("q10H", "q50H", "q90H"),
                             terc_title="terc", hole_title="holeBar",
                             params={"atr_round": 10} if name == "BTC_1h" else None)
            self.assertTrue(r["pass"], (name, r))
            self.assertGreater(r["columns"]["q10H"]["compared"], 5000)


if __name__ == "__main__":
    unittest.main()
