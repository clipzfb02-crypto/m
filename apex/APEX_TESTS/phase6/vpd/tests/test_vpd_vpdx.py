"""Known-answer tests for the vpd families on SUT-R's vpd export (ref/sutr_vpdx.py): VP-D2, VP-D3, VP-D6, VP-D7,
VP-D12, §3.7 O5 and the O6 CRPS. Synthetic data only (DATA_TOUCH: no file under apex/validation/data is read); the
SUT-R case runs the engine on the synthetic walk of ref/tests/test_r67_export.
Run: <venv python> -I apex/APEX_TESTS/phase6/vpd/tests/test_vpd_vpdx.py -v"""
from __future__ import annotations

import json
import math
import os
import sys
import tempfile
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
VPD = os.path.normpath(os.path.join(HERE, ".."))
ROOT = os.path.normpath(os.path.join(VPD, "..", "..", "..", ".."))
REF6 = os.path.join(ROOT, "apex", "APEX_TESTS", "phase6", "ref")
REF5 = os.path.join(ROOT, "apex", "APEX_TESTS", "phase5", "ref")
sys.path.insert(0, VPD)

import vpd as V            # noqa: E402

B = 60


def run(d, name=None):
    r = V.run_from_dict(json.loads(json.dumps(d)))       # through JSON, as a dump file is read
    if name:
        r.name = name
    return r


class TestProbesD2D3O5(unittest.TestCase):
    """Calibrated coin-walk probes: p_prior is the exact reach probability, so CITL ~ 0 and slope ~ 1; p_disp =
    p_prior + 0.08 is worse in log loss (VP-D3 delta > 0) and has CITL ~ -0.08."""

    @classmethod
    def setUpClass(cls):
        cls.r = run(V.synthetic_dump(4000, 20, 3, "coin", vpdx=True, disp_shift=0.08), "coin")
        cls.flags = []
        cls.d2 = V.family_vp_d2([cls.r], B, 1, 20, 0, cls.flags)
        cls.d3 = V.family_vp_d3([cls.r], B, 1)
        cls.f37 = []
        cls.o5 = V.section37_o5([cls.r], B, 1, 20, 0, cls.f37)

    def test_rows_and_label_check(self):
        o = V.probe_obs(self.r)
        c = o["counts"]
        self.assertEqual(c["rows"], 2 * (4000 - 20 - 13))
        self.assertEqual(c["hole"], c["rows"] // 97)
        self.assertEqual(c["kept"], c["rows"] - c["hole"] - c["late"])
        self.assertEqual(o["label_check"]["mismatches"], 0)               # y = strict trade-through on the walk
        self.assertEqual(o["label_check"]["checked"], c["kept"])

    def test_d2_calibrated(self):
        row = self.d2["datasets"][0]
        self.assertEqual(row["status"], V.REPORTED)
        ov = row["overall"]
        self.assertLess(abs(ov["citl"]["est"]), 0.015)
        lo, hi = ov["citl"]["ci"]
        self.assertTrue(lo <= 0.0 <= hi, (lo, hi))
        self.assertLess(abs(ov["slope"]["est"] - 1.0), 0.08)
        labs = [c["cell"] for c in row["by_distance"]]
        self.assertEqual(labs, list(V.DIST_LABELS))                       # d = m - 0.5 in 0.5..7.5: all 4 buckets
        self.assertEqual(sum(c["n"] for c in row["by_distance"]), row["overall"]["n"])
        self.assertEqual(sum(c["n"] for c in row["by_session"]), row["overall"]["n"])
        self.assertIn("none_cell_1h", row)                                # tf 60: the V-9 hour split
        self.assertEqual(len(row["none_cell_1h"]["by_utc_hour"]), 24)
        self.assertEqual(row["by_prior_cell"][0]["cell"], "NONE (p0)")   # synthetic priorCell is NONE throughout
        self.assertEqual(self.flags, [])                                  # no RESEARCH-cell probes: no E3 B.7 flag

    def test_d3_shift_hurts(self):
        row = self.d3["datasets"][0]
        x = row["delta_disp_minus_prior"]
        self.assertGreater(x["est"], 0.0)
        self.assertGreater(x["ci"][0], 0.0)
        self.assertGreater(len(row["by_bucket"]), 3)
        self.assertAlmostEqual(row["log_loss_disp"] - row["log_loss_prior"], x["est"], places=12)

    def test_o5(self):
        row = self.o5["datasets"][0]
        self.assertLess(abs(row["K3 p_prior"]["citl"]["est"]), 0.015)
        self.assertLess(abs(row["p_disp (OE50 output)"]["citl"]["est"] + 0.08), 0.02)
        self.assertIn("citl", row["p_disp, K4 on at issue"])              # k4On from bar 1500
        self.assertEqual(len(self.f37), 2)

    def test_research_cell_flag(self):
        d = V.synthetic_dump(3000, 20, 4, "coin", vpdx=True)
        d["records"]["priorCell"] = [V.PRIOR_RESEARCH] * 3000
        flags = []
        res = V.family_vp_d2([run(d)], B, 1, 10, 0, flags)
        self.assertIn("research_cell_vs_E3_B7", res["datasets"][0])
        self.assertEqual(len(flags), 1)
        self.assertEqual(flags[0]["band"], [-0.043, 0.043])

    def test_d11_rows_apart(self):
        start = V.D11_CUT_MS - 1500 * 3600000
        r = run(V.synthetic_dump(2500, 20, 5, "coin", vpdx=True, start_ms=start))
        row = V.family_vp_d2([r], B, 1, 10, 0, [])["datasets"][0]
        o = V.probe_obs(r)
        self.assertEqual(row["overall"]["n"], int((~o["d11"]).sum()))
        self.assertEqual(row["d11"]["n"], int(o["d11"].sum()))


class TestPack(unittest.TestCase):
    def test_a_packed_run_gives_the_same_report(self):
        """main() packs each dump to hold all of them in memory (2026-12-23): no number may change by it."""
        d = [V.synthetic_dump(2600, 20, k, kind, vpdx=True) for k, kind in ((2, "coin"), (3, "gauss"))]
        for x in d:
            x["records"]["r67TUp"] = [None, [1, 2.0, 3, None, 0, 5.5, 1]] * (len(x["records"]["engine"]) // 2)
        rep = [V.analyse([p(run(x, f"r{i}")) for i, x in enumerate(d)], B=B, seed=1, n_sim=20, slope_boot=5)
               for p in (lambda r: r, lambda r: r.pack())]
        a, b = (json.dumps(r, sort_keys=True, default=str) for r in rep)
        self.assertEqual(a, b)
        r = run(d[0]).pack()
        self.assertTrue(r.has("r67TUp"))
        self.assertTrue(all(v is None or isinstance(v, np.ndarray) for v in r.raw.values()))


class TestLifeD6(unittest.TestCase):
    def test_planted_episodes(self):
        r = run(V.synthetic_dump(2000, 20, 1, "coin", vpdx=True))
        flags = []
        res = V.family_vp_d6([r], B, 1, flags)
        row = res["datasets"][0]
        exp = dict(V.SYN_LIFE)
        exp["reclaimedK1"] += 1                      # the zone-kind watch episode counts; zone-kind pool rows do not
        N = sum(exp.values())
        self.assertEqual(row["episodes"], N)
        for k in ("rejected", "reclaimedK1", "reclaimedK2", "failedBreakout", "acceptedHeld", "gap", "pending7b",
                  "invalidated"):
            self.assertEqual(row["counts"][k], exp[k], k)
        self.assertEqual(row["counts"]["accepted"], exp["failedBreakout"] + exp["acceptedHeld"])
        self.assertAlmostEqual(row["shares"]["rejected"]["pct"], 100.0 * 50 / N, places=9)
        self.assertAlmostEqual(row["shares"]["reclaimedAll"]["pct"], 100.0 * (15 + 6 + 13) / N, places=9)
        self.assertEqual(row["E6_tf"], "1h")
        self.assertEqual(row["shares"]["rejected"]["e6_tf"], 50.9)
        self.assertEqual(row["shares"]["rejected"]["e6_band_pct"], [48.5, 50.9])
        self.assertEqual(len(flags), len(V.E6_FLAG_KEYS))


class TestSessionsD7(unittest.TestCase):
    def test_clean_and_planted(self):
        d0 = V.synthetic_dump(3000, 20, 2, "gauss", vpdx=True)
        res = V.family_vp_d7([run(d0)])
        row = res["datasets"][0]
        s = row["sessions"]
        self.assertEqual(res["status"], V.REPORTED)
        self.assertEqual(row["k"], 2)
        self.assertAlmostEqual(row["share_bars_before_r7From"], 0.5)
        self.assertEqual(s["exact_nonaligned_before_r7From"], 0)
        self.assertEqual(s["errors_in_coverage"], 0)
        self.assertEqual(s["verified_in_coverage"], s["in_coverage"])     # R7 rows shipped from r7From
        self.assertGreater(s["in_coverage"], 50)
        self.assertEqual(s["aligned"], s["nonaligned"])
        # R-154: a window that opens before the first engine bar is complete and is checked; only one that opens before
        # the first bar is apart
        self.assertEqual(row["partial_first_instances"]["n"], 0)
        tm = run(d0).time
        eng0 = int(tm[np.flatnonzero(run(d0).engine_mask())[0]])
        tab = d0["vpdx"]["tables"]
        rows = tab["sessions"]["rows"]
        self.assertTrue(any(tm[0] <= x[2] < eng0 for x in rows))
        x = rows[0]
        d2 = dict(d0, vpdx=dict(d0["vpdx"], tables=dict(tab, sessions=dict(tab["sessions"], rows=[
            (x[0], x[1], int(tm[0]) - 1800000, x[3], *x[4:])] + list(rows[1:])))))
        row2 = V.family_vp_d7([run(d2)])["datasets"][0]
        self.assertEqual((row2["partial_first_instances"]["n"], row2["sessions"]["levels"]), (1, s["levels"] - 1))
        self.assertEqual(s["exact_aligned_before_r7From"], s["exact_before_r7From"])
        d1 = V.synthetic_dump(3000, 20, 2, "gauss", vpdx=True, sess_defects=True)
        res = V.family_vp_d7([run(d1)])
        s = res["datasets"][0]["sessions"]
        self.assertTrue(res["status"].startswith(V.FAIL), res["status"])
        self.assertEqual(s["exact_nonaligned_before_r7From"], 1)
        self.assertEqual(s["errors_in_coverage"], 1)
        self.assertEqual(s["exact_errors_anywhere"], 1)
        rep = V.analyse([run(d1)], B=20, seed=1, n_sim=5, slope_boot=0)
        self.assertEqual(rep["families"]["VP-D-other"]["status"], V.FAIL)

    def test_reference_by_hand(self):
        d = V.synthetic_dump(300, 20, 2, "gauss", vpdx=True, r7_bar=0)
        r = run(d)
        tm, c = r.time, r.ohlc["close"]
        S = int(tm[30]) + 1800000                    # opens half-way through bar 30, ends at bar 33's open
        E = int(tm[33])
        ref = V.session_reference(r, S, E)
        self.assertFalse(ref["aligned"])
        self.assertTrue(ref["verifiable"])
        self.assertEqual(ref["high"], max(c[30], c[31], c[32]))       # intrabar of bar 30 (high = close) + bars 31-32
        d["vpdx"]["tables"].pop("ltf")
        self.assertFalse(V.session_reference(run(d), S, E)["verifiable"])


class TestRaceD12(unittest.TestCase):
    def test_race_formula_against_phase5(self):
        sys.path.insert(0, REF5)
        try:
            import ref_s10_prior as R
        finally:
            sys.path.remove(REF5)
        rng = np.random.default_rng(5)
        a, b = rng.uniform(0.05, 6, 60), rng.uniform(0.05, 6, 60)
        for H in (1, 7, 20, 120):
            for s in (0.3, 0.625, 1.1):
                g = V.race_pi_grid(a, b, H, np.array([s]))[:, 0]
                ref = np.array([R.race_pi(x, y, H, s) for x, y in zip(a, b)])
                self.assertLess(float(np.max(np.abs(g - ref))), 1e-12)
        self.assertEqual(V.race_pi_grid([0.0], [1.0], 20, [0.625])[0, 0], 1.0)
        self.assertEqual(V.race_pi_grid([1.0], [0.0], 20, [0.625])[0, 0], 0.0)

    def test_o2a_labels_by_hand(self):
        hi = np.array([10, 10, 10, 13, 10, 10, 10, 10, 13, 10], float)
        lo = np.array([10, 10, 10, 10, 10, 7, 10, 10, 7, 10], float)
        #           t=0: up at bar 3 first; t=3: down at bar 5; t=5: both on bar 8 (tie); t=8: censored (H = 4)
        t = np.array([0, 3, 5, 8, 0])
        U = np.array([12, 12, 12, 12, 20], float)
        D = np.array([8, 8, 8, 8, 0], float)
        code, rb = V.o2a_labels(hi, lo, t, U, D, 4)
        self.assertEqual(code[0], 0)
        self.assertEqual(rb[0], 3)
        self.assertEqual(code[1], 1)
        self.assertEqual(rb[1], 5)
        self.assertEqual(code[2], 3)
        self.assertTrue(np.isnan(code[3]))
        self.assertEqual(code[4], 2)                 # neither within H: resolved at t + H
        self.assertEqual(rb[4], 4)
        hi[3] = 12.0                                 # equality is not a trade-through: neither within H
        self.assertEqual(V.o2a_labels(hi, lo, t[:1], U[:1], D[:1], 4)[0][0], 2)

    def test_cr2_recovers_sigma(self):
        rng = np.random.default_rng(11)
        N, H = 3000, 20
        a, b = rng.uniform(0.5, 4, N), rng.uniform(0.5, 4, N)
        sig = V.CR2_GRID * V.SIGMA1
        PU, PD = V.race_pi_grid(a, b, H, sig), V.race_pi_grid(b, a, H, sig)
        gt = int(np.flatnonzero(V.CR2_GRID == 1.3)[0])
        u = rng.random(N)
        cls = np.where(u < PU[:, gt], 0, np.where(u < PU[:, gt] + PD[:, gt], 1, 2)).astype(float)
        t = np.arange(N)
        gi = V.cr2_prequential(PU, PD, cls, t, t, np.ones(N, bool))
        self.assertTrue(np.all(gi[:V.CR2_MIN_RACES] == -1))             # races resolved strictly before t
        self.assertTrue(np.all(gi[V.CR2_MIN_RACES:] >= 0))
        self.assertLess(abs(V.CR2_GRID[gi[-1]] - 1.3), 0.08)
        # the fit at t uses only races with rbar < t: shifting every resolution past the last origin leaves none
        self.assertTrue(np.all(V.cr2_prequential(PU, PD, cls, t, t + N, np.ones(N, bool)) == -1))

    def test_family_on_synthetic_dump(self):
        r = run(V.synthetic_dump(2600, 20, 2, "coin", vpdx=True))
        res = V.family_vp_d12([r], B, 1, 10, 0)
        row = res["datasets"][0]
        self.assertEqual(res["status"], V.REPORTED)
        self.assertLess(row["formula_check"]["max_abs_diff_up"], 1e-12)
        n = row["up_first"] + row["down_first"] + row["neither"] + row["ties_same_bar"] + row["censored"]
        self.assertEqual(n, row["races"])
        self.assertEqual(row["ties_same_bar"], 0)    # a +-1 walk on closes cannot cross both targets on one bar
        self.assertIn("P_up F-34(sigma_t)", row["CR-2 arm"])
        self.assertGreater(row["CR-2 arm"]["sigma_t"]["mean"], 0.625)   # a +-1 walk has sd 1 per bar (> 0.625)


class TestCRPS(unittest.TestCase):
    def test_crps_formula(self):
        rng = np.random.default_rng(2)
        x = np.sort(rng.normal(0, 1, 40))
        for y in (-2.0, 0.1, 3.0):
            grid = np.linspace(-12, 12, 240001)
            F = np.searchsorted(x, grid, side="right") / x.size
            num = float(np.sum((F - (grid >= y)) ** 2) * (grid[1] - grid[0]))
            self.assertAlmostEqual(V.crps_sample(x, y), num, places=3)
        pair = np.mean(np.abs(x[:, None] - x[None, :]))
        self.assertAlmostEqual(V.crps_sample(x, 0.3), float(np.mean(np.abs(x - 0.3)) - 0.5 * pair), places=12)

    def test_gaussian_walk(self):
        """Ring of N(0, H) increments scored at N(0, H) outcomes: E[CRPS] = sqrt(H / pi) (Gaussian forecast at its
        own distribution); the replayed rings reproduce nH and q10H/q90H exactly."""
        d = V.synthetic_dump(4000, 20, 2, "gauss", cone_from_ring=True, vpdx=True)
        r = run(d)
        _, orig = V.family_vp_d4([r], [])
        res = V.section37_crps([r], orig, B, 1)
        row = res["datasets"][0]
        self.assertEqual(row["status"], V.REPORTED)
        ck = row["replay_check"]
        self.assertEqual((ck["size_mismatch_bars"], ck["quantile_mismatch_bars"]), (0, 0))
        self.assertGreater(ck["quantile_bars_checked"], 1000)
        allc = [c for c in row["cells"] if c["tercile"] == "all"][0]
        self.assertLess(abs(allc["crps_tercile_ring"]["est"] / math.sqrt(20 / math.pi) - 1.0), 0.12)
        # an analytic band the rings do not hold: the replay check refuses the CRPS
        r2 = run(V.synthetic_dump(4000, 20, 2, "gauss", vpdx=True))
        _, o2 = V.family_vp_d4([r2], [])
        self.assertTrue(V.section37_crps([r2], o2, B, 1)["status"].startswith(V.NC))


class TestPlumbing(unittest.TestCase):
    def test_without_export_not_computable(self):
        rep = V.analyse([run(V.synthetic_dump(2600, 20, 1, "coin"))], B=20, seed=1, n_sim=5, slope_boot=0)
        for k in ("VP-D2", "VP-D3", "VP-D6", "VP-D7", "VP-D12"):
            self.assertTrue(rep[k]["status"].startswith(V.NC), k)
            self.assertIn("vpd export", rep[k]["status"])
        self.assertTrue(rep["S3.7"]["o5"]["status"].startswith(V.NC))
        self.assertTrue(rep["S3.7"]["o6"]["crps"]["status"].startswith(V.NC))

    def test_all_families_compute_and_audit(self):
        d = V.synthetic_dump(3000, 20, 2, "gauss", cone_from_ring=True, vpdx=True)
        dd = json.loads(json.dumps(d))
        dd["meta"]["inputs"] = {"levelLearner": "Off"}
        rep = V.analyse([run(d, "a"), run(dd, "b")], B=20, seed=1, n_sim=5, slope_boot=0)
        for k in ("VP-D2", "VP-D3", "VP-D6", "VP-D7", "VP-D12"):
            self.assertEqual(rep[k]["status"], V.REPORTED, (k, rep[k]["status"]))
        self.assertEqual(rep["S3.7"]["o5"]["status"], V.REPORTED)
        self.assertEqual(rep["S3.7"]["o6"]["crps"]["status"], V.REPORTED)
        self.assertEqual(rep["S3.7"]["status"], V.REPORTED, rep["S3.7"]["status"])
        self.assertEqual(rep["families"]["S3.7-FORECAST"]["status"], V.PASS)
        self.assertEqual(rep["families"]["VP-D-other"]["status"], V.PASS)
        self.assertEqual(rep["S5"]["status"], V.PASS, rep["S5"]["issues"][:3])
        md = V.markdown(rep, {"utc": "x", "command": "x", "vp": {}, "scripts": {}, "python": "x", "numpy": "x",
                              "scipy": "x", "B": 20, "seed": 1, "runs": []})
        for h in ("## VP-D2", "## VP-D3", "## VP-D6", "## VP-D7", "## VP-D12", "## §3.7 O5", "## §3.7 O6 CRPS"):
            self.assertIn(h, md)

    def test_dump_file_and_stream_dir(self):
        import gzip
        import pickle
        d = V.synthetic_dump(1500, 20, 1, "coin", vpdx=True)
        with tempfile.TemporaryDirectory() as td:
            fp = os.path.join(td, "r.json.gz")
            with gzip.open(fp, "wt") as fh:
                json.dump(d, fh)
            r = V.load_run(fp)
            self.assertIsNotNone(r.vpdx)
            self.assertEqual(r.header()["m17_prior_cell"], "arch")
            # the stream-dir layout of run_plain --stream-dir --vpdx on
            sd = os.path.join(td, "s")
            os.makedirs(sd)
            man = {"fields": [], "sutr_version": "synthetic", "chunk": 700}
            for i, (k, v) in enumerate(d["records"].items()):
                fn = f"f{i}.pkl"
                with open(os.path.join(sd, fn), "wb") as fh:
                    pickle.dump(v[:700], fh)
                    pickle.dump(v[700:], fh)
                man["fields"].append({"name": k, "file": fn, "n": len(v)})
            with open(os.path.join(sd, "manifest.json"), "w") as fh:
                json.dump(man, fh)
            with open(os.path.join(sd, "meta.json"), "w") as fh:
                json.dump(d["meta"], fh)
            with gzip.open(os.path.join(sd, "ohlc.json.gz"), "wt") as fh:
                json.dump(d["ohlc"], fh)
            vx = d["vpdx"]
            vm = {"meta": vx["meta"], "chunk": 700, "bars": {}, "tables": {}}
            for k, v in vx["bars"].items():
                with open(os.path.join(sd, f"vpdx_bar_{k}.pkl"), "wb") as fh:
                    pickle.dump(v[:700], fh)
                    pickle.dump(v[700:], fh)
                vm["bars"][k] = {"file": f"vpdx_bar_{k}.pkl", "n": len(v)}
            for k, t in vx["tables"].items():
                if k == "ltf":
                    vm["tables"][k] = {"fields": t["fields"], "rows": t["rows"], "n": len(t["rows"])}
                    continue
                with open(os.path.join(sd, f"vpdx_tab_{k}.pkl"), "wb") as fh:
                    pickle.dump([tuple(x) for x in t["rows"]], fh)
                vm["tables"][k] = {"fields": t["fields"], "file": f"vpdx_tab_{k}.pkl", "n": len(t["rows"])}
            with open(os.path.join(sd, "vpdx.json"), "w") as fh:
                json.dump(vm, fh)
            s = V.load_run(sd)
            self.assertEqual(s.kind, "stream-dir")
            self.assertIsNotNone(s.ohlc)
            self.assertEqual(s.meta.get("m17_prior_cell"), "arch")
            for name in ("probes", "life", "sessions"):
                a, b = r.vx_table(name), s.vx_table(name)
                for f in a:
                    np.testing.assert_array_equal(a[f], b[f])
            ra = V.family_vp_d2([r], 20, 1, 5, 0, [])["datasets"][0]["overall"]
            rb = V.family_vp_d2([s], 20, 1, 5, 0, [])["datasets"][0]["overall"]
            self.assertEqual(ra["citl"]["est"], rb["citl"]["est"])


@unittest.skipUnless(os.path.isfile(os.path.join(REF6, "sutr_vpdx.py")), "SUT-R vpd export not present")
class TestSUTRExport(unittest.TestCase):
    """SUT-R with the export on the synthetic walk of ref/tests/test_r67_export (BTC 1h, H = 20, 1,600 bars): every
    family that read NOT COMPUTABLE now computes; the probe labels, the race triple, the replayed rings and the
    lifecycle shares agree with the engine's own values."""

    @classmethod
    def setUpClass(cls):
        paths = (REF6, os.path.join(REF6, "tests"), REF5)
        for p in paths:
            sys.path.insert(0, p)
        try:
            import sutr_engine as E
            import sutr_lifecycle as L
            import sutr_vpdx as VX
            from test_r67_export import walk
            import run_plain as RP
        finally:
            for p in paths:
                sys.path.remove(p)
        c = walk(1600, seed=3)
        ctx = E.build_context(c, {"symbol": "BTC", "tf": "60", "m06_event_log": True}, True, {"horizon": "20"},
                              E.Registry(None, None))
        eng = VX.VpdxEngine(ctx)
        out = eng.run()
        cls.shares = L.lifecycle_shares(eng.es.m06.eventLog)
        cls.counts = out["vpdx"]["meta"]["counts"]
        with tempfile.TemporaryDirectory() as td:
            fp = os.path.join(td, "r.json.gz")
            RP.write_dump(out, c, 0, fp)
            cls.r = V.load_run(fp)
        cls.rep = V.analyse([cls.r], B=30, seed=1, n_sim=10, slope_boot=0)

    def test_families_compute(self):
        rep = self.rep
        for k in ("VP-D2", "VP-D3", "VP-D6", "VP-D7", "VP-D12"):
            self.assertEqual(rep[k]["status"], V.REPORTED, (k, rep[k]["status"]))
        self.assertEqual(rep["S3.7"]["o5"]["status"], V.REPORTED)
        self.assertEqual(rep["S3.7"]["o6"]["crps"]["status"], V.REPORTED)
        self.assertEqual(rep["S5"]["status"], V.PASS, rep["S5"]["issues"][:3])
        self.assertEqual(self.r.meta.get("m17_prior_cell"), "arch")
        self.assertEqual(V._prior_arm(self.r), "arch")

    def test_engine_agreement(self):
        d2 = self.rep["VP-D2"]["datasets"][0]
        self.assertEqual(d2["probes"]["rows"], self.counts["probeRows"])
        self.assertEqual(d2["probes"]["rows"] + d2["probes"]["pending_at_end"], d2["probes"]["issued"])
        self.assertEqual(d2["label_check"]["mismatches"], 0)
        d12 = self.rep["VP-D12"]["datasets"][0]
        self.assertEqual(d12["races"], self.counts["ftBars"])
        self.assertLess(d12["formula_check"]["max_abs_diff_up"], 1e-12)
        self.assertLess(d12["formula_check"]["max_abs_diff_dn"], 1e-12)
        ck = self.rep["S3.7"]["o6"]["crps"]["datasets"][0]["replay_check"]
        self.assertEqual((ck["size_mismatch_bars"], ck["quantile_mismatch_bars"]), (0, 0))
        self.assertGreater(ck["quantile_bars_checked"], 0)
        d6 = self.rep["VP-D6"]["datasets"][0]
        self.assertEqual(d6["episodes"], self.shares["n"])
        for k in V.E6_KEYS:
            self.assertEqual(d6["counts"][k], self.shares["counts"][k], k)
            self.assertAlmostEqual(d6["shares"][k]["pct"], self.shares["pct"][k], places=9)
        d7 = self.rep["VP-D7"]["datasets"][0]
        self.assertEqual(d7["k"], 2)
        self.assertIsNone(d7["r7From"])                                   # no lower-TF data shipped
        self.assertEqual(d7["sessions"]["exact_nonaligned_before_r7From"], 0)
        self.assertEqual(d7["sessions"]["exact_errors_anywhere"], 0)
        self.assertEqual(d7["period_levels"]["errors"], 0)



@unittest.skipUnless(os.path.isfile(os.path.join(REF6, "sutr_vpdx.py")), "SUT-R vpd export not present")
class TestSUTRSessionsWithR7(unittest.TestCase):
    """VP-D7 end to end on SUT-R's own M12 with R7 intrabars shipped (verifier addition): a synthetic 30m walk is
    aggregated to a 1h chart (NQ template, k = 2) and its second half is shipped as the R7 30m series. Known answers:
    r7From is the open time of chart bar N/2 (the first bar holding an intrabar); every session level from r7From on is
    EXACT and equals the bar/intrabar reference; before r7From no straddled window is EXACT (NY AM 09:30 and NY PM end
    on :30, so half the sessions are straddled); a planted defect in one shipped intrabar of a covered straddled window
    is caught as exactly one error and VP-D7 FAILs. Synthetic data only."""

    N = 1200                                       # chart bars (1h); 2N 30m bars

    @classmethod
    def setUpClass(cls):
        paths = (REF6, os.path.join(REF6, "tests"), REF5)
        for p in paths:
            sys.path.insert(0, p)
        try:
            import sutr_engine as E
            import sutr_vpdx as VX
            import run_plain as RP
        finally:
            for p in paths:
                sys.path.remove(p)
        h1, m30 = 3_600_000, 1_800_000
        rng = np.random.default_rng(9)
        n2 = 2 * cls.N
        t0 = 1_700_000_000_000 - (1_700_000_000_000 % 86_400_000) + 3 * h1
        c = 30_000 + np.cumsum(rng.normal(0, 30.0, n2))
        o = np.r_[30_000.0, c[:-1]]
        hi = np.maximum(o, c) + rng.uniform(0, 20, n2)
        lo = np.minimum(o, c) - rng.uniform(0, 20, n2)
        q = lambda x: float(np.round(x * 100) / 100)          # noqa: E731
        r30 = [{"openTime": t0 + i * m30, "closeTime": t0 + (i + 1) * m30, "open": q(o[i]), "high": q(hi[i]),
                "low": q(lo[i]), "close": q(c[i]), "volume": 1.0} for i in range(n2)]
        c1h = [{"openTime": a["openTime"], "closeTime": b["closeTime"], "open": a["open"],
                "high": max(a["high"], b["high"]), "low": min(a["low"], b["low"]), "close": b["close"], "volume": 2.0}
               for a, b in zip(r30[0::2], r30[1::2])]
        cls.c1h = c1h
        with tempfile.TemporaryDirectory() as td:
            lj = os.path.join(td, "lower30.json")
            with open(lj, "w") as fh:
                json.dump(r30[cls.N:], fh)                    # intrabars from chart bar N/2 on
            sc = {"symbol": "NQ", "tf": "60", "lower": [{"tf": "30", "json": lj}]}
            out = VX.run_with_export(c1h, sc, True)
            plain = E.run(c1h, sc, True)
            cls.digest_equal = RP.digest(out) == RP.digest(plain)
            cls.d = RP.write_dump(out, c1h, 0, None)
        cls.r = run(cls.d)
        cls.res = V.family_vp_d7([cls.r])

    def test_additive_with_r7(self):
        self.assertTrue(self.digest_equal)                    # the export changes no record with R7 data shipped

    def test_coverage_known_answers(self):
        row = self.res["datasets"][0]
        self.assertEqual(self.res["status"], V.REPORTED, self.res["status"])
        self.assertEqual((row["k"], row["ltfMin"], row["intrabars_shipped"]), (2, 30, True))
        self.assertEqual(row["r7From"], self.c1h[self.N // 2]["openTime"])
        self.assertAlmostEqual(row["share_bars_before_r7From"], 0.5)
        s = row["sessions"]
        self.assertGreater(s["in_coverage"], 40)
        self.assertGreater(s["before_coverage"], 40)
        self.assertEqual(s["verified_in_coverage"], s["in_coverage"])
        self.assertEqual((s["errors_in_coverage"], s["approx_in_coverage"], s["unverifiable_in_coverage"]), (0, 0, 0))
        self.assertEqual((s["exact_nonaligned_before_r7From"], s["exact_errors_anywhere"]), (0, 0))
        self.assertGreater(s["nonaligned"], 0)
        # before r7From every straddled window is APPROX and every aligned one EXACT (open interpretation 24)
        self.assertEqual(s["exact_before_r7From"], s["exact_aligned_before_r7From"])
        self.assertEqual(s["approx"], s["before_coverage"] - s["exact_before_r7From"])
        self.assertEqual(row["period_levels"]["errors"], 0)

    def test_planted_intrabar_defect(self):
        d = json.loads(json.dumps(self.d))
        r = run(d)
        t = r.vx_table("sessions")
        sm = r.vx_meta()["sessions"]
        tf_ms = 3_600_000
        pick = None
        for i in range(t["src"].size):
            S = int(t["startT"][i])
            if int(t["src"][i]) in V.SESSION_SRCS and S >= sm["r7From"] and S % tf_ms:   # straddled, covered
                pick = S
                break
        self.assertIsNotNone(pick)
        F = d["vpdx"]["tables"]["ltf"]["fields"]
        rows = d["vpdx"]["tables"]["ltf"]["rows"]
        j = [k for k, x in enumerate(rows) if x[F.index("time")] == pick]
        self.assertEqual(len(j), 1)
        rows[j[0]][F.index("high")] += 1000.0          # the reference now differs from the engine's level
        res = V.family_vp_d7([run(d)])
        s = res["datasets"][0]["sessions"]
        self.assertTrue(res["status"].startswith(V.FAIL), res["status"])
        self.assertEqual((s["errors_in_coverage"], s["exact_errors_anywhere"]), (1, 1))

if __name__ == "__main__":
    unittest.main()
