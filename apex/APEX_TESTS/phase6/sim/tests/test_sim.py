"""Unit tests of the P6-P1 / P6-P1b simulator (apex/APEX_TESTS/phase6/sim).

Run: $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/sim/tests/test_sim.py -v
"""
import json
import math
import os
import sys
import tempfile
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SIM = os.path.normpath(os.path.join(HERE, ".."))
if SIM not in sys.path:
    sys.path.insert(0, SIM)

import p6p1_sim as S  # noqa: E402
import patterns as PT  # noqa: E402

_TAB = {}


def tab(H):
    if H not in _TAB:
        _TAB[H] = S.truth_mc(H, 20000)
    return _TAB[H]


class TestStream(unittest.TestCase):
    def test_increment_moments(self):
        """Close increments: mean 0, sd 0.625 A per bar, within the level; excess kurtosis ~ 0 per level."""
        st = S.gen_stream(11, 40000)
        dC = np.diff(st.close)
        z = dC / st.A[1:]
        self.assertLess(abs(z.mean()), 4 * 0.625 / math.sqrt(len(z)))
        self.assertAlmostEqual(z.std(), 0.625, delta=0.01)
        k = ((z - z.mean()) ** 4).mean() / z.var() ** 2 - 3
        self.assertLess(abs(k), 0.15)
        for g in range(3):
            m = st.g[1:] == g
            self.assertAlmostEqual(dC[m].std(), 0.625 * S.LEVELS[g], delta=0.03 * S.LEVELS[g])

    def test_markov_persistence_and_terciles(self):
        st = S.gen_stream(12, 60000)
        sw = np.mean(st.g[1:] != st.g[:-1])
        self.assertAlmostEqual(sw, S.P_SWITCH, delta=0.0015)
        share = np.bincount(st.g, minlength=3) / len(st.g)
        self.assertTrue(np.all(share > 0.2), share)            # all three terciles exist

    def test_bridge_hl_bounds(self):
        st = S.gen_stream(13, 5000)
        self.assertTrue(np.all(st.high >= np.maximum(st.open, st.close) - 1e-12))
        self.assertTrue(np.all(st.low <= np.minimum(st.open, st.close) + 1e-12))
        rng = np.random.default_rng(1)
        dC, sub = S.bridge_bars(np.full(1000, 2.0), rng)
        self.assertEqual(sub.shape, (1000, S.NSUB))
        np.testing.assert_allclose(sub[:, -1], dC, atol=1e-12)    # pinned at the close
        # bridge range: E[high - low] for Brownian motion over one bar with 12 points is below the continuous
        # 2 sqrt(2/pi) sd ~ 1.596 sd and above |dC|
        rngd = (np.maximum(0, sub.max(1)) - np.minimum(0, sub.min(1))).mean() / 2.0
        self.assertTrue(0.8 < rngd < 1.6, rngd)

    def test_session_clock(self):
        h = np.arange(24)
        sb = S.session_bucket(h)
        self.assertEqual(list(np.bincount(sb, minlength=4)), [6, 5, 10, 3])
        st = S.gen_stream(1, 48)
        self.assertEqual(st.sess[0], 0)
        self.assertEqual(st.sess[11], 2)

    def test_determinism(self):
        a, b = S.gen_stream(5, 500), S.gen_stream(5, 500)
        np.testing.assert_array_equal(a.close, b.close)
        self.assertFalse(np.array_equal(a.close, S.gen_stream(6, 500).close))


class TestTruth(unittest.TestCase):
    def test_constant_vol_matches_reflection(self):
        """With no switching, P(max > d) over H bars ~ 2 (1 - Phi(d / (0.625 sqrt H))) (reflection, continuous),
        slightly below it for 12 discrete points per bar."""
        tabc = np.zeros(1)
        old = S.P_SWITCH
        t = S.truth_mc(12, 40000, p_switch=0.0)
        from math import erf, sqrt
        for d in (0.5, 1.0, 2.0, 3.0):
            ref = 2 * (1 - 0.5 * (1 + erf(d / (0.625 * sqrt(12)) / sqrt(2))))
            p = float(np.interp(d, S.D_GRID, t[1]))
            self.assertLess(p, ref + 0.01)
            self.assertGreater(p, ref - 0.06)
        # level-free without switching
        np.testing.assert_allclose(t[0], t[2], atol=0.01)
        self.assertEqual(old, S.P_SWITCH)
        del tabc

    def test_monotone_and_levels(self):
        t = tab(12)
        self.assertTrue(np.all(np.diff(t, axis=1) <= 1e-12))
        # low level: a switch can only raise volatility -> higher hit probability than the high level
        self.assertGreater(np.interp(2.0, S.D_GRID, t[0]), np.interp(2.0, S.D_GRID, t[2]))

    def test_truth_file_sha(self):
        with tempfile.TemporaryDirectory() as d:
            t1, h1 = S.load_or_build_truth(d, 12, 2000, log=lambda *a: None)
            t2, h2 = S.load_or_build_truth(d, 12, 2000, log=lambda *a: None)
            self.assertEqual(h1, h2)
            np.testing.assert_array_equal(t1, t2)
            meta = json.load(open(S.truth_path(d, 12, 2000) + ".json"))
            self.assertEqual(meta["label"], "SMOKE")


class TestPatterns(unittest.TestCase):
    def test_counts(self):
        P = PT.PATTERNS
        self.assertEqual(len(P), 1 + 8 + 6 + 8 + 2)
        self.assertEqual(sum(p.decisive for p in P.values()), 2 + 6 + 8)
        self.assertEqual(sorted(p.name for p in P.values() if p.availability),
                         ["calibrated", "uniform_m02", "uniform_p02"])

    def test_delta_for(self):
        p = PT.PATTERNS["tercile1_m10"]
        self.assertEqual(p.delta_for(1, 0, 0), -0.10)
        self.assertEqual(p.delta_for(2, 0, 0), 0.0)
        self.assertEqual(PT.PATTERNS["session3_p10"].delta_for(0, 3, 0), 0.10)
        self.assertEqual(PT.PATTERNS["role1_p10"].delta_for(0, 0, 0), 0.0)
        self.assertEqual(PT.PATTERNS["role1_p10"].delta_for(0, 0, 1), 0.10)
        self.assertEqual(PT.clamp_prior(0.95, 0.10), 0.99)
        self.assertEqual(PT.clamp_prior(0.05, -0.10), 0.01)


class TestStats(unittest.TestCase):
    def test_wilson_wiring(self):
        # VP: 20 of 1,000 has a Wilson interval of [1.3%, 3.1%]
        k, lo, hi = S._wil(20, 1000)
        self.assertAlmostEqual(k, 0.02)
        self.assertAlmostEqual(lo, 0.013, delta=0.0006)
        self.assertAlmostEqual(hi, 0.031, delta=0.0006)

    def test_mcnemar_exact(self):
        self.assertAlmostEqual(S.mcnemar_exact(0, 0), 1.0)
        # b = 8, c = 1: two-sided binomial p = 2 * P(X <= 1 | 9, 0.5) = 2 * 10/512
        self.assertAlmostEqual(S.mcnemar_exact(8, 1), 20 / 512, places=10)
        self.assertAlmostEqual(S.mcnemar_exact(5, 5), 1.0, places=10)

    def test_ece_and_ece0(self):
        p = np.array([0.05, 0.15, 0.15, 0.95])
        y = np.array([0, 1, 0, 1])
        # bins 0: |0-0.05| ; 1: |1-0.3| ; 9: |1-0.95| -> (0.05 + 0.7 + 0.05) / 4
        self.assertAlmostEqual(S.ece_binned(p, y), 0.2)
        rng = np.random.default_rng(3)
        pp = rng.uniform(0.05, 0.95, 4000)
        e0 = S.ece0_median(pp, np.random.default_rng(4), sims=200)
        # noise floor of a calibrated stream ~ sum_k sqrt(2/pi) sqrt(sum p q)/n
        k = np.minimum(np.floor(pp * 10), 9).astype(int)
        fl = sum(math.sqrt(2 / math.pi) * math.sqrt((pp[k == j] * (1 - pp[k == j])).sum()) for j in range(10)) / 4000
        self.assertAlmostEqual(e0, fl, delta=0.25 * fl)
        self.assertEqual(e0, S.ece0_median(pp, np.random.default_rng(4), sims=200))

    def test_control_step(self):
        g = dict(a=True, c=True, c_hold=True, d=True, d_hold=True, f=True, n_g=1000.0, S_g=0.0, V_g=1000.0,
                 n_s=1000.0, S_s=0.0, V_s=1000.0)
        self.assertTrue(S.control_step(g, False, True))
        g2 = dict(g, S_g=-500.0)     # |S|/n = 0.5, u(1000)/1000 ~ 0.11 -> proven bias -> blocks
        self.assertFalse(S.control_step(g2, True, True))
        g3 = dict(g, S_g=-80.0)      # 0.08 - 0.11 < 0.05: bias not PROVEN -> the first ARCH text passes
        self.assertTrue(S.control_step(g3, False, True))
        g4 = dict(g, V_g=float("nan"), S_g=-500.0)   # na variance: not proven (fail-open)
        self.assertTrue(S.control_step(g4, False, True))
        self.assertFalse(S.control_step(dict(g, c=False), False, True))
        self.assertTrue(S.control_step(dict(g, c=False), True, True))   # hysteresis: hold uses c_hold


class TestFalseLabelBookkeeping(unittest.TestCase):
    """A hand-built case: a stub M21 whose gate is ON from a given bar; the probes carry known p_true and p_disp,
    so CITL_true per cell is known exactly."""

    def test_hand_built(self):
        import sutr_calibration as C
        import sutr_types as T
        cfg = S.Config(H=12, wcal_input=1200)
        st = S.gen_stream(1, 2000)
        t = tab(12)
        # tercile-only +0.10 in the tercile of the issue bar: CITL_true in that cell = -(0.10 + shift); the shift is
        # OE50's, so check the bookkeeping identity on the real run instead: CITL_end equals the recomputation from
        # the window records.
        rec = []
        orig = C.resolve_m21

        def spy(ctx, es, bar, bo):
            r = orig(ctx, es, bar, bo)
            for x in r.records:
                if x.status == C.STATUS_KEPT:
                    rec.append(x.probe)
            return r
        C.resolve_m21 = spy
        try:
            S.C.resolve_m21 = spy
            pat = PT.PATTERNS["tercile1_p10"]
            r = S.run_stream(cfg, pat, 3, 2000, t, veto=False, control=False)
        finally:
            C.resolve_m21 = orig
            S.C.resolve_m21 = orig
        # re-derive the window: records whose block index is in the final ring (by tau0 // W_blkTau); p_true from the
        # same truth interpolation of (g, d)
        Wb = cfg.hc.W_blkTau
        ctx = S._ctx(st, cfg)
        # the final ring: blocks with a record whose last issue bar is within W_cal of the end, or still open
        blocks = {}
        for p in rec:
            blocks.setdefault(int(p.tau0) // Wb, []).append(p)
        # every record graded: p_true(d, g) - p_disp
        e_all = {k: [S.p_true_of(t, p.g, p.d) - p.pDisp for p in v] for k, v in blocks.items()}
        self.assertGreater(len(rec), 1000)
        self.assertEqual(r.resolved, len(rec))
        # CITL_end of the run must equal the mean over SOME suffix of blocks (the window), exactly
        keys = sorted(e_all)
        found = False
        for j in range(len(keys)):
            vals = [v for k in keys[j:] for v in e_all[k]]
            if abs(np.mean(vals) - r.citl_end[0]) < 1e-12:
                found = True
                break
        self.assertTrue(found, "CITL_true(all) is not the mean over a block suffix")
        # tercile 1 is biased by +0.10 on the prior; p_disp = p_prior + shift, so CITL_true in g1 is about -0.10
        # minus the cell's share of the OE50 correction; the other terciles are about the opposite correction
        self.assertLess(r.citl_end[2], -0.03)
        del ctx

    def test_citl_over_threshold_tie(self):
        """VP: |CITL_true| > 0.05 strictly. 28 records at -0.10 and 28 at 0 sum to -2.8000000000000003 in floating
        point, i.e. a mean 1 ulp past -0.05: not a false label (found by hand-check on session2_p10 seed 5)."""
        s = 0.0
        for v in [-0.1] * 28 + [0.0] * 28:
            s += v
        self.assertGreater(abs(s) / 56, 0.05)            # the float artefact the guard removes
        self.assertFalse(S.citl_over(56, s))
        self.assertTrue(S.citl_over(56, -2.81))
        self.assertTrue(S.citl_over(10, 0.5000001))
        self.assertFalse(S.citl_over(0, 0.0))

    def test_false_label_rule(self):
        """run_stream's rule on a stubbed gate: ON on every resolution bar -> the first bar where any of the
        overall / current tercile / current session |CITL_true| exceeds 0.05 is the first false label."""
        import sutr_calibration as C
        cfg = S.Config(H=12, wcal_input=1200)
        t = tab(12)
        orig = C.resolve_m21

        def forced_on(ctx, es, bar, bo):
            r = orig(ctx, es, bar, bo)
            r.k4On = r.updated or r.k4On
            return r
        S.C.resolve_m21 = forced_on
        try:
            cal = S.run_stream(cfg, PT.PATTERNS["calibrated"], 4, 1200, t, veto=False, control=False)
            bad = S.run_stream(cfg, PT.PATTERNS["uniform_p10"], 4, 1200, t, veto=False, control=False)
            ses = S.run_stream(cfg, PT.PATTERNS["session2_m10"], 4, 1200, t, veto=False, control=False)
        finally:
            S.C.resolve_m21 = orig
        # uniform +0.10 on the prior: p_disp starts 0.10 above the truth -> labelled at the first resolution bar
        self.assertEqual(bad.fl_first, T_first_res(cfg))
        self.assertEqual(bad.fl_by_cell["all"], 1)
        # session-only: the first false label is a session-cell (or overall) one
        self.assertGreaterEqual(ses.fl_first, 0)
        self.assertTrue(ses.fl_by_cell["sess"] or ses.fl_by_cell["all"])
        # calibrated: the truth equals the prior; OE50's early shifts are small; no label at |CITL| > 0.05 overall
        self.assertEqual(cal.on_bars, cal.res_bars)
        if cal.fl_first >= 0:
            self.assertFalse(cal.fl_by_cell["all"])


def T_first_res(cfg):
    import sutr_types as T
    return T.WARMUP_BARS + cfg.H     # first issue on the first warm bar (S_p = 1), resolved H bars later


class TestEngineRun(unittest.TestCase):
    def test_small_run_counts(self):
        cfg = S.Config(H=12, wcal_input=1200)
        r = S.run_stream(cfg, PT.PATTERNS["calibrated"], 1, 900, tab(12))
        import sutr_types as T
        n_issue = 900 - T.WARMUP_BARS
        self.assertEqual(r.issued, 14 * n_issue)                     # full occupancy: 14 probes per issue bar
        self.assertEqual(r.resolved, 14 * (n_issue - cfg.H))
        self.assertEqual(r.res_bars, n_issue - cfg.H)
        self.assertEqual(r.on_bars, 0)                               # clause (a) cannot hold this early
        self.assertEqual(r.W_cal, 1200)                              # R-113: max(1200, 100 * 12)

    def test_r113_effective_window(self):
        self.assertEqual(S.Config(H=60, wcal_input=5000).hc.W_cal, 6000)
        self.assertEqual(S.Config(H=60, wcal_input=10000).hc.W_cal, 10000)
        self.assertEqual(S.Config(H=120, wcal_input=5000).hc.W_cal, 12000)
        self.assertEqual(len(S.w4_configs(60)), 9)
        self.assertEqual(len(S.w4_configs(120)), 6)                  # 5,000 and 10,000 coincide at 12,000

    def test_off_threshold_hook_restores(self):
        old = S.S12.DELTA_OFF
        with S.off_threshold(0.07):
            self.assertEqual(S.S12.DELTA_OFF, 0.07)
        self.assertEqual(S.S12.DELTA_OFF, old)

    def test_occupancy(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "occ.json")
            json.dump({"occupancy": {"1,1": 0.0, "-1,7": 0.5}}, open(p, "w"))
            occ = S.load_occupancy(p)
            self.assertEqual(occ[(1, 1)], 0.0)
            self.assertEqual(occ[(-1, 7)], 0.5)
            r = S.run_stream(S.Config(H=12, wcal_input=1200), PT.PATTERNS["calibrated"], 1, 700, tab(12), occ)
            self.assertLess(r.issued, 13 * (700 - 513) + 1)
            # an unmeasured (NaN) or out-of-range share, or an unknown cell, is refused, never read as 0
            for bad in ({"1,3": float("nan")}, {"1,3": 1.2}, {"-1,0": 0.5}):
                json.dump({"occupancy": bad}, open(p, "w"))
                with self.assertRaises(ValueError):
                    S.load_occupancy(p)


class TestCheckpointResume(unittest.TestCase):
    def test_resume(self):
        with tempfile.TemporaryDirectory() as d:
            argv = ["run", "--out", d, "--H", "12", "--wcal-input", "1200", "--bars", "600", "--seeds", "1-2",
                    "--patterns", "calibrated,uniform_p10", "--jobs", "1", "--truth-paths", "2000"]
            self.assertEqual(S.main(argv), 0)
            ck = os.path.join(d, "streams.jsonl")
            rows1 = S.load_results(ck)
            self.assertEqual(len(rows1), 4)
            # simulate an interruption: drop the last line and tear the previous one
            lines = open(ck).read().splitlines()
            with open(ck, "w") as f:
                f.write("\n".join(lines[:2]) + "\n" + lines[2][:20])
            self.assertEqual(len(S.done_keys(ck)), 2)
            self.assertEqual(S.main(argv), 0)
            rows2 = S.load_results(ck)
            self.assertEqual(len(rows2), 4)
            strip = lambda L: sorted((json.dumps({k: v for k, v in r.items() if k != "secs"}, sort_keys=True)
                                      for r in L))
            self.assertEqual(strip(rows1), strip(rows2))          # deterministic: resumed streams are identical
            # a third call runs nothing
            self.assertEqual(S.main(argv), 0)
            self.assertEqual(len(S.load_results(ck)), 4)

    def test_smoke_guard(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(SystemExit):
                S.main(["run", "--out", d, "--bars", "20000", "--seeds", "1-2", "--estimate-only"])

    def test_full_needs_decisive_truth_and_labels(self):
        """Above SMOKE size: --full with a < 10^6-path truth table stops before building it; the label says
        DECISIVE only with VP's decisive inputs."""
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(SystemExit):
                S.main(["run", "--out", d, "--bars", "20000", "--seeds", "1-2", "--full", "--truth-paths", "200000",
                        "--estimate-only"])
            self.assertFalse(any(f.startswith("truth_") for f in os.listdir(d)))
        self.assertEqual(S.run_label(1000, 20000, 1_000_000, "occ.json"), "DECISIVE")
        self.assertEqual(S.run_label(400, 20000, 1_000_000, "occ.json"), "DECISIVE")
        lab = S.run_label(1000, 20000, 1_000_000, None)
        self.assertTrue(lab.startswith("FULL (not decisive") and "occupancy" in lab)
        self.assertIn("399 < 400", S.run_label(399, 20000, 1_000_000, "o"))
        self.assertIn("10000 < 20,000", S.run_label(1000, 10000, 1_000_000, "o"))

    def test_parallel_equals_serial(self):
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            base = ["--H", "12", "--wcal-input", "1200", "--bars", "560", "--seeds", "1-2", "--patterns",
                    "calibrated,tercile0_p10", "--truth-paths", "2000"]
            S.main(["run", "--out", d1, "--jobs", "1"] + base)
            S.main(["run", "--out", d2, "--jobs", "2"] + base)
            strip = lambda L: sorted((json.dumps({k: v for k, v in r.items() if k != "secs"}, sort_keys=True)
                                      for r in L))
            self.assertEqual(strip(S.load_results(os.path.join(d1, "streams.jsonl"))),
                             strip(S.load_results(os.path.join(d2, "streams.jsonl"))))


class TestAggregation(unittest.TestCase):
    def _row(self, pat, seed, fl, flv, cid="X", veto=-1, bars=2000, avail=(10, 5, 5)):
        return {"key": f"{cid}|{pat}|{seed}", "cid": cid, "pattern": pat, "seed": seed, "bars": bars, "W_cal": 1000,
                "fl_first": fl, "flv_first": flv, "flc_first": -1, "flc_final": False, "fl_final": False,
                "veto_first": veto, "first_on": 1, "avail": {str(bars): list(avail)}}

    def test_p1b_mcnemar_and_verdict(self):
        rows = [self._row("calibrated", s, -1, -1) for s in range(100)]
        rows += [self._row("uniform_p10", s, 5, -1) for s in range(12)]       # veto removes 12 false labels
        rows += [self._row("uniform_p10", s, -1, 7) for s in range(12, 13)]   # adds one
        v = S.p1b_verdict(rows, "X")
        self.assertEqual((v["b_veto_removes_FL"], v["c_veto_adds_FL"]), (12, 1))
        self.assertAlmostEqual(v["mcnemar_p"], S.mcnemar_exact(12, 1))
        self.assertTrue(v["adopt"])
        rows[0]["veto_first"] = 3
        rows[1]["veto_first"] = 3
        rows[2]["veto_first"] = 3                                             # 3% false veto -> not adopted
        self.assertFalse(S.p1b_verdict(rows, "X")["adopt"])

    def test_p1_verdict_and_windows(self):
        rows = [self._row("uniform_p10", s, 1500 if s < 3 else -1, -1) for s in range(100)]
        tab = S.summarize(rows)
        v = S.p1_verdict(tab, "X")
        self.assertFalse(v["pass_FLR"])                                       # 3% > 2% (and incomplete)
        self.assertFalse(v["complete"])
        self.assertEqual(v["worst"][0], "uniform_p10")
        full = [self._row(p.name, s, -1, -1) for p in PT.PATTERNS.values() if p.decisive for s in range(50)]
        self.assertTrue(S.p1_verdict(S.summarize(full), "X")["pass_FLR"])
        full[0]["fl_first"] = 9                                               # 1/50 = 2% -> still a pass (<=)
        self.assertTrue(S.p1_verdict(S.summarize(full), "X")["pass_FLR"])
        full[1]["fl_first"] = 9                                               # 2/50 = 4% -> fail
        self.assertFalse(S.p1_verdict(S.summarize(full), "X")["pass_FLR"])
        w = S.flr_vs_windows(rows, "X")["uniform_p10"]
        self.assertEqual(w, [0.0, 0.03])

    def test_w4_analysis(self):
        rows = []
        for cid, fl_rate, av in (("A", 0.0, (10, 8, 8)), ("B", 0.5, (10, 10, 10))):
            for s in range(1, 41):
                rows.append(self._row("calibrated", s, -1, -1, cid, avail=av))
                for p in PT.PATTERNS.values():
                    if p.decisive:
                        rows.append(self._row(p.name, s, 5 if (s % 2 and fl_rate) else -1, -1, cid))
        w = S.w4_analysis(rows, list(range(1, 33)), list(range(33, 41)))
        self.assertEqual(w["configurations"], 2)
        self.assertEqual(w["chosen"], "A")
        self.assertIsInstance(w["pbo"], float)
        self.assertTrue(w["confirmed"])


if __name__ == "__main__":
    unittest.main()
