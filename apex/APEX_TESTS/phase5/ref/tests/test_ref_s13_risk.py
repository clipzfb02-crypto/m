#!/usr/bin/env python3
"""Tests for ref_s13_risk.py (stdlib unittest; the Phase 5 venv has no pytest).

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase5/ref/tests/test_ref_s13_risk.py [-v]

1. Survival and ratios against the documents: every unit assert (BUILD_PLAN S13 N(24) = 0.07 +- 0.02, MATH EX-06..
   EX-10), f_raceH == ref_s10_prior.race_pi on a grid, the odd-n form, symmetry, monotonicity, the one-barrier limit,
   k <= 0 -> N = 1, na handling.
2. Costs: the symbol presets equal run_pinets.mjs (node import), EX-08, the 8 ARCH BASE totals (both preset forms),
   thin only on CME symbols (BTC 12.5 bp in 16:00-18:00 ET; a EUREX future gets no thin and no CME template), the
   type rule for presets (stock root CL INCOMPLETE, class OTHER), Manual futures vs percent fee (EURUSD), bad
   pointvalue / unknown root INCOMPLETE.
3. Breaks and events: BALANCED = FAST shifted by one bar with one more bar of horizon; the 16:55 ET (5m) and 16:00 ET
   (1h) bars carry that day's halt with k = 0 and N = 1, and so does a CME 4h bar whose close falls at the end of the
   halt it straddles (ARCH §20.2 R-26); crypto has no breaks; an unknown template gives CRR', CRR'_fix, gapR and
   L_real na and INCOMPLETE N2 rung 11 (R-42; no_template "crr" keeps the withdrawn CRR' = CRR); EX-26 event windows
   and the S6 event fixture block the decision and entry bars exactly; event_flags agrees with
   ref_s6_sessions.event_state.
4. Ladder: every rung on synthetic inputs, worst reason first, tradeBits, sizing fixed, the three no_target rules,
   cost INCOMPLETE (rrG and gapR still computed), non-engine bars na.
5. Pool streams: pick_nearest (skip inside 0.5, none beyond 8, target range), the pivot stream's take rule, causality.
6. Data lab: compute() on NQ 5m / BTC 1h / EURUSD 1h / stock-CL 1h / ES 4h (R-26 breaks in progress), the CLI.
7. check() on synthetic exports from compute(): a perfect export passes; a missing plot cannot be checked; seeded
   faults fail (thin on BTC, the exclusive 16:55 boundary, drag = -CRR', an unweighted break sum, a stop inside 0.5
   ATR, a wrong ladder order); band-edge ties are excluded and counted; the survival term is required on every
   engine bar where its inputs exist (R-43 D7; surv_rule "ladder" keeps the withdrawn survNeed allowance).
8. PineTS (needs node + the harness): tests/fixtures/s13_probe.pine, an ARCH-written Pine twin, passes `check` and
   its pools and breaks equal compute(pools = "extremes"); a negative control (thin multiplier on every symbol)
   fails on BTC; on a EUREX future (no template, Manual costs) the twin passes (R-42) and a twin with the withdrawn
   CRR' = CRR reading fails, matching only no_template "crr".
Groups 6-8 are skipped, with a reason, when a data file, node or the harness is missing.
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

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import compare_pinets as cp  # noqa: E402
import ref_s10_prior as s10  # noqa: E402
import ref_s13_risk as r  # noqa: E402
import ref_s6_sessions as s6  # noqa: E402
import refcommon as rc  # noqa: E402

NAN = float("nan")
NODE = shutil.which("node")
PROBE = os.path.join(HERE, "fixtures", "s13_probe.pine")
EVENTS3 = os.path.join(HERE, "fixtures", "s6_events3.txt")
HARNESS_OK = NODE is not None and os.path.isfile(rc.RUN_PINETS) and os.path.isdir(
    os.path.join(os.path.dirname(rc.RUN_PINETS), "node_modules", "pinets"))
R10 = os.path.join(rc.REPO, "apex", "validation", "python", "experiments", "E12_tradeability", "r10")
STOCK_CL = os.path.join(R10, "r10c_sym_stock_cl.json")
EUREX = os.path.join(R10, "r10c_sym_eurex.json")


def has_data(*ids):
    try:
        return all(os.path.isfile(rc.data_path(i)) for i in ids)
    except Exception:  # noqa: BLE001
        return False


def same(a, b, tol=0.0):
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    both = np.isnan(a) & np.isnan(b)
    with np.errstate(invalid="ignore"):
        return bool(np.all(both | (np.abs(a - b) <= tol)))


def ny(y, mo, d, hh, mm):
    return s6.local_to_utc_ms("America/New_York", y, mo, d, hh, mm)


# =====================================================================================================
# 1. Survival and ratios
# =====================================================================================================
class TestSurvival(unittest.TestCase):
    def test_unit_asserts_all_pass(self):
        res = r.unit_asserts()
        bad = [x for x in res if not x["ok"]]
        self.assertEqual(bad, [])
        self.assertGreaterEqual(len(res), 40)

    def test_card_assert(self):
        n = float(r.survival_vec(2.0, 2.0, 24.0)[0])
        self.assertTrue(0.05 <= n <= 0.09)
        self.assertAlmostEqual(n, 0.0707, delta=5e-5)

    def test_race_equals_s10_on_grid(self):
        for a in (0.3, 1.0, 1.8, 3.3, 6.0):
            for b in (0.5, 2.1, 5.03, 8.0):
                for k in (1, 2, 5, 15, 24, 60, 121):
                    self.assertAlmostEqual(float(r.race_pi_vec(a, b, k)[0]), s10.race_pi(a, b, k), places=14,
                                           msg=(a, b, k))
                    self.assertAlmostEqual(float(r.survival_vec(a, b, k)[0]), s10.survival(a, b, k), places=15)

    def test_odd_form_symmetry_monotone(self):
        for a, b in ((1.0, 2.0), (2.0, 2.0), (0.6, 7.5)):
            prev = 1.0
            for k in (0, 1, 2, 4, 8, 16, 32, 64):
                n = float(r.survival_vec(a, b, k)[0])
                self.assertLessEqual(n, prev + 1e-15)
                prev = n
                self.assertAlmostEqual(n, float(r.survival_vec(b, a, k)[0]), places=12)
                if k > 0:
                    self.assertAlmostEqual(n, r.survival_oddn(a, b, k), places=6)

    def test_edges(self):
        self.assertEqual(float(r.survival_vec(2.0, 2.0, 0.0)[0]), 1.0)
        self.assertEqual(float(r.survival_vec(2.0, 2.0, -1.0)[0]), 1.0)
        self.assertTrue(np.isnan(r.survival_vec(NAN, 2.0, 5.0)[0]))
        self.assertTrue(np.isnan(r.survival_vec(2.0, 2.0, NAN)[0]))
        self.assertEqual(float(r.race_pi_vec(0.0, 1.0, 5.0)[0]), 1.0)
        self.assertEqual(float(r.race_pi_vec(1.0, 0.0, 5.0)[0]), 0.0)
        v = r.survival_vec(np.array([1.0, 2.0]), np.array([2.0, 2.0]), np.array([0.0, 24.0]))
        self.assertEqual(v[0], 1.0)

    def test_one_barrier_limit(self):
        # a -> infinity: two-barrier N approaches 2 Phi(b/(sigma sqrt k)) - 1
        for b, k in ((1.0, 5.0), (2.0, 24.0), (4.0, 60.0)):
            lim = float(r.survival_limit(b, k, phi="exact")[0])
            two = float(r.survival_vec(60.0, b, k)[0])
            self.assertAlmostEqual(lim, two, places=6)
            self.assertAlmostEqual(lim, math.erf(b / (r.SIGMA1 * math.sqrt(k)) / math.sqrt(2)), places=12)
        self.assertEqual(float(r.survival_limit(2.0, 0.0)[0]), 1.0)

    def test_ratio_identities(self):
        C, T, I, A, c = 100.0, 103.0, 98.0, 1.0, 0.05
        S, D = C - I, T - C
        crr = c / S
        be = (1 + crr) / (1 + D / S)
        rrn = (D - c) / (S + c)
        self.assertAlmostEqual(be, 1 / (1 + rrn), places=14)
        self.assertAlmostEqual(be, (S + c) / (D + S), places=14)


# =====================================================================================================
# 2. Costs
# =====================================================================================================
class TestCosts(unittest.TestCase):
    @unittest.skipUnless(NODE and os.path.isfile(rc.RUN_PINETS), "node or the harness not available")
    def test_presets_equal_harness(self):
        js = ("import(process.argv[1]).then(m => console.log(JSON.stringify(m.SYMBOL_PRESETS)))")
        out = subprocess.run([NODE, "--input-type=module", "-e", js, "file://" + rc.RUN_PINETS], capture_output=True,
                             text=True, timeout=120)
        if out.returncode != 0:
            js = "import(process.argv[2]).then(m => console.log(JSON.stringify(m.SYMBOL_PRESETS)))"
            out = subprocess.run([NODE, "-e", js, "x", "file://" + rc.RUN_PINETS], capture_output=True, text=True,
                                 timeout=120)
        self.assertEqual(out.returncode, 0, out.stderr)
        line = [ln for ln in out.stdout.splitlines() if ln.startswith("{")][-1]
        P = json.loads(line)
        self.assertEqual(set(P), set(r.SYMBOL_PRESETS))
        for k, v in r.SYMBOL_PRESETS.items():
            for f in ("prefix", "root", "tickerid", "type", "timezone", "session", "mintick", "pointvalue"):
                self.assertEqual(P[k][f], v[f], (k, f))

    def test_load_symbol_info_rules(self):
        self.assertEqual(r.load_symbol_info()["root"], "NQ")                     # default NQ
        st = r.load_symbol_info(None, STOCK_CL)
        self.assertEqual((st["type"], st["root"], st["mintick"]), ("stock", "CL", 0.01))
        ov = r.load_symbol_info("ES", {"pointvalue": 0})
        self.assertEqual(ov["pointvalue"], 0)

    def test_arch_table_and_ex08(self):
        for root, v in r.ARCH_BASE_TICKS.items():
            info = r.load_symbol_info(root)
            for form in ("components", "rounded"):
                _, tk = r.cost_price(r.cost_model(info, {"preset_form": form}), [1.0], [0])
                self.assertAlmostEqual(float(tk[0]), v, delta=0.006 if form == "components" else 1e-12)
        _, tk = r.cost_price(r.cost_model(r.load_symbol_info("ES"), {}), [1.0], [0])
        self.assertAlmostEqual(float(tk[0]), 2.4608, places=12)

    def test_thin_only_cme(self):
        t = np.array([ny(2026, 1, 13, 15, 0), ny(2026, 1, 13, 16, 0), ny(2026, 1, 13, 17, 55), ny(2026, 1, 13, 18, 0)])
        self.assertEqual(s6.thin_window(t, "CME").tolist(), [0, 1, 1, 0])
        es = r.load_symbol_info("ES")
        m = r.cost_model(es, {})
        self.assertTrue(m.thin_on)
        _, tk = r.cost_price(m, np.ones(4), s6.thin_window(t, "CME"), 1.5)
        self.assertAlmostEqual(tk[1], 2.0 * 1.5 + 2 * 2.88 / 12.5, places=12)
        btc = r.load_symbol_info("BTC")
        mb = r.cost_model(btc, {})
        self.assertFalse(mb.thin_on)
        c, _ = r.cost_price(mb, np.full(4, 50000.0), np.ones(4), 1.5)
        self.assertTrue(np.allclose(c / 50000.0 * 1e4, 12.5, rtol=0, atol=1e-12))
        eu = r.load_symbol_info(None, EUREX)
        self.assertFalse(r.is_cme_future(eu))
        self.assertIsNone(r.template_of(eu))
        self.assertEqual(r.template_of(es), "CME")
        self.assertEqual(r.cost_model(eu, {}).state, r.COST_INCOMPLETE)           # FDAX: no preset
        mm = r.cost_model(eu, {"cost_source": "manual"})
        self.assertEqual(mm.state, r.COST_MANUAL)
        self.assertFalse(mm.thin_on)

    def test_type_rule_and_manual(self):
        st = r.load_symbol_info(None, STOCK_CL)
        self.assertEqual(r.cost_model(st, {}).state, r.COST_INCOMPLETE)
        self.assertEqual(r.asset_class(st), "OTHER")
        self.assertEqual(r.asset_class(r.load_symbol_info("CL")), "ENERGY")
        self.assertEqual(r.asset_class(r.load_symbol_info("BTC")), "CRYPTO")
        self.assertEqual(r.asset_class(r.load_symbol_info("GC")), "METALS")
        eur = r.load_symbol_info("EURUSD")
        self.assertEqual(r.cost_model(eur, {}).state, r.COST_INCOMPLETE)
        man = r.cost_model(eur, {"cost_source": "manual", "manual": {"pct": 0.002}})
        c, _ = r.cost_price(man, [1.1], [1])
        self.assertAlmostEqual(float(c[0]), 2 * 1e-5 + 2 * 0.002 / 100 * 1.1, places=15)
        self.assertLess(float(c[0]) / 1.1, 1e-3)                                   # not E12's 5.76 price units
        e12_bad = 2 * 2.88 / (1e-5 * 1) * 1e-5                                     # cash fee / TV on FX
        self.assertGreater(e12_bad, 5.0)
        rt = r.cost_model(eur, {"cost_source": "manual", "manual": {"pct": 0.002}, "manual_pct_rule": "round_trip"})
        c2, _ = r.cost_price(rt, [1.1], [0])
        self.assertAlmostEqual(float(c2[0]), 2e-5 + 0.002 / 100 * 1.1, places=15)
        fut = r.cost_model(r.load_symbol_info("NQ"), {"cost_source": "manual", "manual": {"spread": 2, "slip": 1,
                                                                                         "fee": 5, "pct": 9}})
        _, tk = r.cost_price(fut, [20000.0], [0])
        self.assertAlmostEqual(float(tk[0]), 2 + 2 + 2 * 5 / 5.0, places=12)          # pct ignored on futures

    def test_incomplete_cases(self):
        for over in ({"pointvalue": 0}, {"pointvalue": None}, {"root": "MYM"}, {"mintick": 0}):
            info = r.load_symbol_info("ES", over)
            self.assertEqual(r.cost_model(info, {}).state, r.COST_INCOMPLETE, over)
        c, tk = r.cost_price(r.cost_model(r.load_symbol_info("EURUSD"), {}), [1.0, 2.0], [0, 0])
        self.assertTrue(np.all(np.isnan(c)) and np.all(np.isnan(tk)))

    def test_scenarios(self):
        nq = r.load_symbol_info("NQ")
        vals = [float(r.cost_price(r.cost_model(nq, {"scenario": s}), [1.0], [0])[1][0]) for s in r.SCENARIOS]
        self.assertAlmostEqual(vals[0], 1.152, places=12)
        self.assertAlmostEqual(vals[1], 3.652, places=12)
        self.assertAlmostEqual(vals[2], 3.0 + 3.0 + 1.152, places=12)
        btc = r.load_symbol_info("BTC")
        bps = [float(r.cost_price(r.cost_model(btc, {"scenario": s}), [1e4], [0])[0][0]) for s in r.SCENARIOS]
        self.assertEqual([round(b, 9) for b in bps], [10.0, 12.5, 17.0])

    def test_manual_scenario_d2(self):
        """D2 (verifier 2026-12-06): Manual costs ignore the scenario by default; "apply" follows E12 C3 / the E12
        R10 sketch on the entered spread and slippage and never changes the fee term."""
        nq, eur = r.load_symbol_info("NQ"), r.load_symbol_info("EURUSD")
        man = {"spread": 2.0, "slip": 1.0, "fee": 5.0, "pct": 0.01}
        fee_t = 2 * 5.0 / 5.0                                                 # 2F/TV on NQ (TV = 0.25 * 20)
        want = {"LOW": fee_t, "BASE": 2 + 2 + fee_t, "STRESS": 2 * 2 + 3.0 + fee_t}
        for s in r.SCENARIOS:
            ign = r.cost_model(nq, {"cost_source": "manual", "manual": man, "scenario": s})
            app = r.cost_model(nq, {"cost_source": "manual", "manual": man, "scenario": s, "manual_scenario": "apply"})
            self.assertAlmostEqual(float(r.cost_price(ign, [2e4], [0])[1][0]), want["BASE"], places=12)
            self.assertAlmostEqual(float(r.cost_price(app, [2e4], [0])[1][0]), want[s], places=12)
            # thin multiplier on the scenario's spread/slippage only (CME future)
            self.assertAlmostEqual(float(r.cost_price(app, [2e4], [1])[1][0]), (want[s] - fee_t) * 1.5 + fee_t,
                                   places=12)
            fx = r.cost_model(eur, {"cost_source": "manual", "manual": man, "scenario": s, "manual_scenario": "apply"})
            c, _ = r.cost_price(fx, [1.1], [1])                               # FX: no thin, percent fee unchanged
            self.assertAlmostEqual(float(c[0]), (want[s] - fee_t) * 1e-5 + 2 * 0.01 / 100 * 1.1, places=15)
        for bad in ({"manual_scenario": "yes"}, {"manual_pct_rule": "per side"}, {"preset_form": "round"},
                    {"pools": "pivot"}, {"cost_source": "auto"}):
            with self.assertRaises(ValueError, msg=str(bad)):
                r.cost_model(nq, bad)


# =====================================================================================================
# 3. Breaks and events
# =====================================================================================================
class TestBreaksEvents(unittest.TestCase):
    def test_balanced_is_fast_shifted(self):
        t = np.arange(ny(2026, 1, 12, 9, 0), ny(2026, 1, 17, 0, 0), 5 * 60_000, dtype=np.int64)
        for H in (12, 60):
            f = r.breaks_for_plan(t, 5, H, "CME", "FAST")
            f1 = s6.break_offsets(t, 5, H + 1, "CME")
            b = r.breaks_for_plan(t, 5, H, "CME", "BALANCED")
            self.assertTrue(same(f["brkK1"], s6.break_offsets(t, 5, H, "CME")["brkK1"]))
            self.assertTrue(same(b["brkK1"], np.where(np.isnan(f1["brkK1"]), NAN, np.maximum(0, f1["brkK1"] - 1))))
            self.assertTrue(np.all(np.nan_to_num(b["brkN"]) >= np.nan_to_num(f["brkN"])))

    def test_halt_boundary_bars(self):
        # 5m: the 16:55 ET bar closes at 17:00 = halt start -> k = 0, N = 1 (both modes); 1h: the 16:00 bar
        for tf, hh, mm in ((5, 16, 55), (60, 16, 0)):
            t = np.array([ny(2026, 1, 14, hh, mm)], dtype=np.int64)
            for mode in ("FAST", "BALANCED"):
                b = r.breaks_for_plan(t, tf, 60, "CME", mode)
                self.assertEqual((b["brkK1"][0], b["brkT1"][0]), (0.0, 1.0), (tf, mode))
            info = r.load_symbol_info("NQ")
            C = 20000.0
            core = r.risk_core(t, [C], [10.0], [True], info, tf, {"H": 60}, {"Up": [C + 20], "Dn": [C - 20]},
                               {"Up": [C - 20], "Dn": [C + 20]}, [1000.0], [])
            self.assertEqual(core["N1Up"][0], 1.0)
            self.assertGreaterEqual(core["gapRUp"][0], 0.02)
            self.assertAlmostEqual(core["crrPUp"][0], core["crrUp"][0] + core["gapRUp"][0], places=15)
        # the bar before (16:50 5m): FAST k = 1 (N < 1), BALANCED k = 0 (entry t+2 is after the halt)
        t = np.array([ny(2026, 1, 14, 16, 50)], dtype=np.int64)
        self.assertEqual(r.breaks_for_plan(t, 5, 60, "CME", "FAST")["brkK1"][0], 1.0)
        self.assertEqual(r.breaks_for_plan(t, 5, 60, "CME", "BALANCED")["brkK1"][0], 0.0)

    def test_crypto_and_unknown_template(self):
        t = np.arange(ny(2026, 1, 12, 0, 0), ny(2026, 1, 13, 0, 0), 3_600_000, dtype=np.int64)
        n = len(t)
        C = np.full(n, 100.0)
        args = dict(tgt={"Up": C + 2, "Dn": C - 2}, stop={"Up": C - 2, "Dn": C + 2})
        btc = r.load_symbol_info("BTC")
        core = r.risk_core(t, C, np.ones(n), np.ones(n, bool), btc, 60, {}, args["tgt"], args["stop"], 50.0, [])
        self.assertTrue(np.all(core["gapRUp"] == 0.0))
        self.assertTrue(same(core["crrPUp"], core["crrUp"]))
        eu = r.load_symbol_info(None, EUREX)
        core = r.risk_core(t, C, np.ones(n), np.ones(n, bool), eu, 60, {"cost_source": "manual"}, args["tgt"],
                           args["stop"], 50.0, [])
        # ARCH §20.2 R-42: CRR', CRR'_fix, gap_R (and L_real = 1 + CRR') na; INCOMPLETE N2 (rung 11); CRR a readout
        for nm in ("gapRUp", "crrPUp", "crrPfixUp", "lRealUp", "gapRDn", "crrPDn"):
            self.assertTrue(np.all(np.isnan(core[nm])), nm)
        self.assertTrue(np.all(np.isfinite(core["crrUp"])) and np.all(np.isfinite(core["rrGUp"])))
        self.assertTrue(np.all(core["tradeStateUp"] == r.ST_INCOMPLETE) and np.all(core["tradeReasonUp"] == 2))
        self.assertTrue(np.all(core["tradeRungUp"] == 11) and np.all(core["tradeCodeDn"] == 2))
        self.assertTrue(np.all(core["survNeedUp"] == 0))
        self.assertTrue(np.all(core["gapKnown"] == 0))
        self.assertTrue(np.all(core["thin"] == 0))
        self.assertEqual(r.RUNGS[11], (r.ST_INCOMPLETE, 2, "gap risk unknown: no session template"))
        # no_template "crr": the withdrawn first reading (D5 before R-42): CRR' = CRR, gapR na, no rung 11
        old = r.risk_core(t, C, np.ones(n), np.ones(n, bool), eu, 60, {"cost_source": "manual", "no_template": "crr"},
                          args["tgt"], args["stop"], 50.0, [])
        self.assertTrue(np.all(np.isnan(old["gapRUp"])))
        self.assertTrue(same(old["crrPUp"], old["crrUp"]))
        self.assertTrue(same(old["lRealUp"], 1.0 + old["crrUp"]))
        self.assertTrue(np.all(old["tradeRungUp"] != 11))
        with self.assertRaises(ValueError):
            r._params({"no_template": "zero"})

    def test_break_in_progress_at_close(self):
        """ARCH §20.2 R-26 (via ref_s6_sessions ahead_rule "end"): a CME 4h bar 14:00-18:00 ET closes at the end of
        the halt it straddles; that halt is this plan's break with k = 0 and N = 1 in both modes (the pre-ruling
        B_s >= time_close reading skipped it and took the next day's halt)."""
        t = np.array([ny(2026, 2, 10, 14, 0), ny(2026, 2, 13, 14, 0)], dtype=np.int64)    # Tue, Fri
        for mode in ("FAST", "BALANCED"):
            b = r.breaks_for_plan(t, 240, 60, "CME", mode)
            self.assertEqual((b["brkK1"][0], b["brkT1"][0]), (0.0, float(s6.BRK_HALT)), mode)
            self.assertEqual((b["brkK1"][1], b["brkT1"][1]), (0.0, float(s6.BRK_WEEKEND)), mode)
        self.assertEqual(s6.break_offsets(t, 240, 60, "CME", ahead_rule="start")["brkK1"][0], 6.0)
        C = np.array([20000.0, 20000.0])
        core = r.risk_core(t, C, [10.0, 10.0], [True, True], r.load_symbol_info("NQ"), 240, {"H": 60},
                           {"Up": C + 20, "Dn": C - 20}, {"Up": C - 20, "Dn": C + 20}, [1000.0, 1000.0], [])
        self.assertEqual(core["N1Up"].tolist(), [1.0, 1.0])
        self.assertGreaterEqual(core["gapRUp"][0], 0.02)
        self.assertGreaterEqual(core["gapRUp"][1], 0.225)

    def test_ex26_windows(self):
        ev = [(ny(2026, 1, 28, 14, 0), "A-FOMC")]
        t = np.array([ny(2026, 1, 28, h, m) for h, m in ((13, 55), (14, 0), (14, 15), (15, 55), (16, 0))],
                     dtype=np.int64)
        # decision-bar codes only (entry bar = next bar): compare with S6 per interval
        st = s6.event_codes(t, t + 300_000, ev)
        self.assertEqual(st.tolist(), [2, 2, 1, 1, 0])

    def test_event_fixture_blocks_decision_and_entry_bars(self):
        with open(EVENTS3) as f:
            events, rep = s6.parse_events(f.read())
        self.assertEqual(rep["kept"], 3)
        e_fomc = ny(2026, 1, 28, 14, 0)
        t = np.arange(e_fomc - 30 * 60_000, e_fomc + 180 * 60_000, 5 * 60_000, dtype=np.int64)
        fl = r.event_flags(t, 5, 60, events)
        loc = {int((x - e_fomc) // 60_000): i for i, x in enumerate(t)}
        # POOR part [13:55, 14:15): decision bar overlapping it, or entry bar (t+1) overlapping it
        self.assertFalse(fl["aPoor"][loc[-15]])                  # 13:45 bar: entry 13:50-13:55 (window starts 13:55)
        self.assertTrue(fl["aPoor"][loc[-10]])                   # 13:50: entry bar 13:55 is in the POOR part
        self.assertTrue(fl["aPoor"][loc[10]])                    # 14:10: decision bar in the POOR part
        self.assertFalse(fl["aPoor"][loc[15]])                   # 14:15: past the POOR part
        self.assertTrue(fl["aRest"][loc[15]])                    # ... but inside the 120-min A-FOMC window
        self.assertTrue(fl["aRest"][loc[115]])                   # 15:55 decision bar
        self.assertFalse(fl["aRest"][loc[120]] or fl["aPoor"][loc[120]])  # 16:00 clear
        self.assertTrue(fl["inH"][loc[-15]])                     # event inside (time_close, time_close + H dt]
        # ladder: POOR (N4) on the blocked bars, MARGINAL (N4) on the remainder, N14 for the event in the horizon
        n = len(t)
        C = np.full(n, 5000.0)
        core = r.risk_core(t, C, np.full(n, 10.0), np.ones(n, bool), r.load_symbol_info("ES"), 5, {},
                           {"Up": C + 20, "Dn": C - 20}, {"Up": C - 40, "Dn": C + 40}, 1e6, events)
        self.assertEqual((core["tradeStateUp"][loc[-10]], core["tradeReasonUp"][loc[-10]]), (r.ST_POOR, 4))
        self.assertEqual((core["tradeStateUp"][loc[15]], core["tradeReasonUp"][loc[15]]), (r.ST_MARGINAL, 4))
        self.assertEqual((core["tradeStateUp"][loc[-15]], core["tradeRungUp"][loc[-15]]), (r.ST_MARGINAL, 9))
        self.assertEqual(core["tradeStateUp"][loc[120]], r.ST_OK)
        # tier B: MARGINAL on its window only
        e_b = ny(2026, 3, 11, 10, 0)
        tb = np.arange(e_b - 20 * 60_000, e_b + 30 * 60_000, 5 * 60_000, dtype=np.int64)
        fb = r.event_flags(tb, 5, 60, events)
        self.assertFalse(fb["aPoor"].any())
        lb = {int((x - e_b) // 60_000): i for i, x in enumerate(tb)}
        self.assertFalse(fb["bWin"][lb[-15]])                    # 09:45: entry 09:50-09:55, window from 09:58
        self.assertTrue(fb["bWin"][lb[-10]])                     # 09:50: entry 09:55-10:00 overlaps [09:58, 10:15)
        self.assertTrue(fb["bWin"][lb[10]])
        self.assertFalse(fb["bWin"][lb[15]])

    @unittest.skipUnless(has_data("NQ_5m"), "data lab files not available")
    def test_event_flags_match_s6(self):
        with open(EVENTS3) as f:
            events, _ = s6.parse_events(f.read())
        df = rc.load("NQ_5m")
        t = df["time"].to_numpy(np.int64)
        fl = r.event_flags(t, 5, 60, events)
        ours = np.maximum(np.where(fl["aPoor"], 2, 0), np.where(fl["aRest"] | fl["bWin"], 1, 0))
        theirs = np.maximum(fl["evDecision"], fl["evEntry1"])
        self.assertTrue(np.array_equal(ours, theirs))
        self.assertTrue(np.array_equal(fl["inH"].astype(int), fl["evInH"]))
        self.assertGreater(int(fl["aPoor"].sum()), 0)


# =====================================================================================================
# 4. Ladder
# =====================================================================================================
def one(info, C, A, T, I, emh=1e9, params=None, t=None, events=(), tf=60, eng=True):
    t = np.array([t if t is not None else ny(2026, 1, 14, 10, 0)], dtype=np.int64)
    core = r.risk_core(t, [C], [A], [eng], info, tf, params or {}, {"Up": [T], "Dn": [NAN]}, {"Up": [I], "Dn": [NAN]},
                       [emh], list(events))
    return {k: (v[0] if hasattr(v, "__len__") and not isinstance(v, dict) else v) for k, v in core.items()}


class TestLadder(unittest.TestCase):
    ES = r.load_symbol_info("ES")

    def test_rungs(self):
        es = self.ES
        c_es = 2.4608 * 0.25
        ok = one(es, 5000.0, 10.0, 5020.0, 5000.0 - c_es / 0.02, tf=5)                # CRR = 0.02, no break
        self.assertEqual((ok["tradeStateUp"], ok["tradeReasonUp"], ok["tradeRungUp"]), (r.ST_OK, 0, 0))
        self.assertAlmostEqual(ok["crrUp"], 0.02, places=12)
        mg = one(es, 5000.0, 10.0, 5020.0, 5000.0 - c_es / 0.07, tf=5)
        self.assertEqual((mg["tradeStateUp"], mg["tradeReasonUp"], mg["tradeRungUp"]), (r.ST_MARGINAL, 14, 6))
        pr = one(es, 5000.0, 10.0, 5020.0, 5000.0 - c_es / 0.12, tf=5)
        self.assertEqual((pr["tradeStateUp"], pr["tradeReasonUp"], pr["tradeRungUp"]), (r.ST_POOR, 13, 3))
        ns = one(es, 5000.0, 10.0, 5020.0, NAN)
        self.assertEqual((ns["tradeStateUp"], ns["tradeReasonUp"]), (r.ST_INCOMPLETE, 12))
        nt = one(es, 5000.0, 10.0, NAN, 4990.0)
        self.assertEqual((nt["tradeStateUp"], nt["tradeReasonUp"], nt["tradeRungUp"]), (r.ST_INCOMPLETE, 9, 5))
        self.assertTrue(np.isnan(nt["gapRUp"]) and np.isnan(nt["crrPUp"]) and not np.isnan(nt["crrUp"]))
        cm = one(es, 5000.0, 10.0, 5020.0, 5000.0 - c_es / 0.02, emh=c_es / 0.2, tf=5)
        self.assertEqual((cm["tradeStateUp"], cm["tradeReasonUp"], cm["tradeRungUp"]), (r.ST_MARGINAL, 8, 10))
        nc = one(r.load_symbol_info("EURUSD"), 1.1, 0.002, 1.104, 1.098)
        self.assertEqual((nc["tradeStateUp"], nc["tradeReasonUp"]), (r.ST_INCOMPLETE, 2))
        self.assertTrue(np.isnan(nc["crrUp"]) and np.isnan(nc["cPx"]))
        self.assertFalse(np.isnan(nc["rrGUp"]) or np.isnan(nc["gapRUp"]))         # cost-free values remain
        # worst first: no cost beats no stop; POOR beats MARGINAL CMR; bits record all
        both = one(r.load_symbol_info("EURUSD"), 1.1, 0.002, 1.104, NAN)
        self.assertEqual(both["tradeRungUp"], 1)
        self.assertEqual(int(both["tradeBitsUp"]) & 0b1001, 0b1001)
        pc = one(es, 5000.0, 10.0, 5020.0, 5000.0 - c_es / 0.12, emh=c_es / 0.2, tf=5)
        self.assertEqual(pc["tradeRungUp"], 3)
        self.assertEqual(int(pc["tradeBitsUp"]), (1 << 2) | (1 << 9))
        self.assertEqual(pc["tradeCodeUp"], 100 * r.ST_POOR + 13)
        # R-42 rung 11 (no session template) sits directly after rung 1: cost unknown wins, then the template, then
        # every later rung (here no stop); bit 10 records it
        eu = r.load_symbol_info(None, EUREX)
        nt = one(eu, 18000.0, 30.0, 18060.0, NAN, params={"cost_source": "manual"})
        self.assertEqual((nt["tradeStateUp"], nt["tradeReasonUp"], nt["tradeRungUp"]), (r.ST_INCOMPLETE, 2, 11))
        self.assertEqual(int(nt["tradeBitsUp"]), (1 << 10) | (1 << 3))
        nc = one(eu, 18000.0, 30.0, 18060.0, 17940.0)                                  # preset: no FDAX preset
        self.assertEqual((nc["tradeRungUp"], int(nc["tradeBitsUp"])), (1, 1 | (1 << 10)))

    def test_sizing_fixed(self):
        es = self.ES
        c = 2.4608 * 0.25
        # CRR = 0.02 (OK under risk sizing) but CRR'_fix = c/(1.9 A) = 0.6152/(1.9*3) = 0.108 (POOR)
        x = one(es, 5000.0, 3.0, 5005.0, 5000.0 - c / 0.02, params={"sizing": "fixed"}, tf=5)
        self.assertAlmostEqual(x["crrPfixUp"], c / (1.9 * 3.0), places=12)
        self.assertEqual(x["tradeRungUp"], 3)
        y = one(es, 5000.0, 3.0, 5005.0, 5000.0 - c / 0.02, tf=5)
        self.assertEqual(y["tradeStateUp"], r.ST_OK)

    def test_no_target_rules(self):
        es = self.ES
        t = ny(2026, 1, 14, 16, 0)                                                  # 1h bar before the halt (k = 0)
        lim = one(es, 5000.0, 10.0, NAN, 4980.0, t=t, params={"no_target": "limit"})
        self.assertEqual(lim["N1Up"], 1.0)                                            # k = 0
        self.assertAlmostEqual(lim["N2Up"], float(r.survival_limit(2.0, lim["k2Up"])[0]), places=15)
        self.assertGreaterEqual(lim["gapRUp"], 0.02)
        self.assertNotEqual(lim["tradeRungUp"], 5)
        self.assertTrue(np.isnan(lim["rrGUp"]))
        crr = one(es, 5000.0, 10.0, NAN, 4980.0, t=t, params={"no_target": "crr"})
        self.assertEqual(crr["gapRUp"], 0.0)
        self.assertAlmostEqual(crr["crrPUp"], crr["crrUp"], places=15)
        na_ = one(es, 5000.0, 10.0, NAN, 4980.0, t=t)
        self.assertEqual(na_["tradeRungUp"], 5)

    def test_weekend_poor_example(self):
        # ARCH §11.2: a weekend six bars after a Friday entry adds ~0.139 R (POOR on its own), a = b = 2
        es = self.ES
        t = ny(2026, 1, 16, 10, 0)                                                    # Friday 10:00 ET, 1h
        c = 2.4608 * 0.25
        x = one(es, 5000.0, 10.0, 5020.0, 4980.0, t=t, params={"mode": "FAST"})
        self.assertEqual((x["k1Up"], x["brkT1"]), (6.0, 2.0))
        self.assertAlmostEqual(x["N1Up"] * 0.225, 0.139, delta=5e-4)
        rest = x["gapRUp"] - x["N1Up"] * 0.225                                        # Monday's halt, k = 29
        self.assertAlmostEqual(rest, float(r.survival_vec(2.0, 2.0, x["k2Up"])[0]) * 0.02, places=12)
        self.assertAlmostEqual(x["crrUp"], c / 20.0, places=12)
        self.assertEqual(x["tradeStateUp"], r.ST_POOR)
        self.assertAlmostEqual(x["dragUp"], -x["crrUp"], places=15)                   # drag = -CRR, not -CRR'
        self.assertAlmostEqual(x["lRealUp"], 1 + x["crrPUp"], places=14)
        b = one(es, 5000.0, 10.0, 5020.0, 4980.0, t=t)                                # BALANCED: k = 5
        self.assertEqual(b["k1Up"], 5.0)

    def test_non_engine_na(self):
        x = one(self.ES, 5000.0, NAN, 5020.0, 4980.0, eng=False)
        for k in ("cPx", "crrUp", "crrPUp", "tradeStateUp", "tradeCodeUp", "unitN24"):
            self.assertTrue(np.isnan(x[k]), k)

    def test_n_cut(self):
        es = self.ES
        t = ny(2026, 1, 13, 10, 0)                                                    # 1h, halt 6 bars ahead
        x = one(es, 5000.0, 10.0, 5005.0, 4995.0, t=t, params={"mode": "FAST"})       # a = b = 0.5: N(7) tiny
        self.assertLess(x["N1Up"], 0.005)
        self.assertEqual(x["gapRUp"], 0.0)
        self.assertEqual(x["nTermsUp"], 0)


# =====================================================================================================
# 5. Pool streams
# =====================================================================================================
class TestPools(unittest.TestCase):
    def test_pick_nearest(self):
        lv = np.array([99.8, 99.0, 97.0, 90.0, 101.0, 103.0, 112.0])
        stop, skip = r.pick_nearest(100.0, 1.0, lv, -1, 0.5, 8.0, True)
        self.assertEqual((stop, skip), (99.0, 1))                                    # 99.8 inside 0.5 ATR skipped
        stop, skip = r.pick_nearest(100.0, 1.0, np.array([99.9, 91.0]), -1, 0.5, 8.0, True)
        self.assertTrue(np.isnan(stop) and skip == 1)                                 # next one beyond 8 ATR: none
        tgt, _ = r.pick_nearest(100.0, 1.0, lv, +1, 0.25, 6.0, False)
        self.assertEqual(tgt, 101.0)
        tgt, _ = r.pick_nearest(100.0, 1.0, np.array([100.1, 107.0]), +1, 0.25, 6.0, False)
        self.assertTrue(np.isnan(tgt))
        stop, _ = r.pick_nearest(100.0, 1.0, np.array([92.0]), -1, 0.5, 8.0, True)
        self.assertEqual(stop, 92.0)                                                  # b = 8 inclusive

    def test_pivot_take_rule(self):
        h = np.array([10, 11, 12, 15, 12, 11, 10, 11, 12, 13, 14, 16, 13, 12], dtype=float)
        l = h - 1.0
        c = h - 0.5
        A = np.full(len(h), 1.0)
        p = r._params({})
        o = r.pools_pivots(h, l, c, A, p)
        # the pivot high 15 (bar 3) is confirmed at bar 6 and taken at bar 11 (high 16 > 15)
        self.assertEqual(o["poolsHi"][6], 1)
        self.assertEqual(o["poolsHi"][10], 1)
        self.assertEqual(o["poolsHi"][11], 0)

    @unittest.skipUnless(has_data("ES_5m"), "data lab files not available")
    def test_causality(self):
        df = rc.load("ES_5m", bars=1500)
        info = r.load_symbol_info("ES")
        prm = {"em_source": "fallback", "e12": False}
        full = r.compute(df, 5, info, prm, symbol="ES")
        part = r.compute(rc.load("ES_5m", bars=1000), 5, info, prm, symbol="ES")
        for col in ("tgtUp", "stopDn", "crrUp", "crrPDn", "tradeCodeUp", "gapRDn"):
            self.assertTrue(same(full[col].to_numpy()[:1000], part[col].to_numpy()), col)


# =====================================================================================================
# 6. Data lab
# =====================================================================================================
@unittest.skipUnless(has_data("NQ_5m", "BTC_1h", "EURUSD_1H_1h", "CL_1h"), "data lab files not available")
class TestDataLab(unittest.TestCase):
    def test_nq_5m(self):
        df = rc.load("NQ_5m", bars=3000)
        info = r.load_symbol_info("NQ")
        out = r.compute(df, 5, info, {"em_source": "fallback"}, symbol="NQ")
        s = r.summarize(df, out, info, 5)
        self.assertEqual(s["cost"]["ticks_nonthin"], [3.652])
        self.assertEqual(s["cost"]["ticks_thin"], [4.902])
        hb = s["halt_boundary_bars"]
        self.assertGreater(hb["bars"], 0)
        self.assertEqual(hb["k1_eq_0_halt"], hb["bars"])
        self.assertEqual(hb["N1_eq_1_Up"], hb["N1_computed_Up"])
        self.assertEqual(hb["N1_eq_1_Dn"], hb["N1_computed_Dn"])
        self.assertIsNotNone(s["e12_replication"])
        eng = out["engine"].to_numpy() == 1
        self.assertTrue(np.all(out["tradeStateUp"].to_numpy()[eng] >= 0))

    def test_btc_every_bar_12_5_bp(self):
        df = rc.load("BTC_1h", bars=3000)
        out = r.compute(df, 60, r.load_symbol_info("BTC"), {"em_source": "fallback", "e12": False}, symbol="BTC")
        eng = out["engine"].to_numpy() == 1
        bp = (out["cPx"] / out["close"] * 1e4).to_numpy()[eng]
        self.assertTrue(np.allclose(bp, 12.5, rtol=0, atol=1e-9))
        f = s6.local_fields(out["time"].to_numpy(np.int64), "America/New_York")
        self.assertGreater(int(np.sum(eng & (f["hour"] >= 16) & (f["hour"] < 18))), 100)
        self.assertTrue(np.all(out["thin"].to_numpy() == 0))
        self.assertTrue(np.all(out["gapRUp"].to_numpy()[eng & ~np.isnan(out["gapRUp"].to_numpy())] == 0.0))

    def test_eurusd_incomplete_and_manual(self):
        df = rc.load("EURUSD_1H_1h", bars=2000)
        info = r.load_symbol_info("EURUSD")
        out = r.compute(df, 60, info, {"em_source": "fallback", "e12": False}, symbol="EURUSD")
        eng = out["engine"].to_numpy() == 1
        self.assertTrue(np.all(out["tradeStateUp"].to_numpy()[eng] == r.ST_INCOMPLETE))
        self.assertTrue(np.all(out["tradeReasonUp"].to_numpy()[eng] == 2))
        man = r.compute(df, 60, info, {"em_source": "fallback", "e12": False, "cost_source": "manual",
                                       "manual": {"pct": 0.002}}, symbol="EURUSD")
        frac = (man["cPx"] / man["close"]).to_numpy()[eng]
        self.assertTrue(np.all(frac < 1e-4))
        self.assertTrue(np.all(man["costState"].to_numpy()[eng] == r.COST_MANUAL))

    @unittest.skipUnless(has_data("ES_4h"), "ES_4h not available")
    def test_es_4h_break_in_progress(self):
        """ARCH §20.2 R-26 on real bars (BUILD_PLAN S13 bullet "a CME 4h bar whose close falls inside the halt counts
        that halt with N = 1"): every Mon-Thu 14:00 ET ES 4h bar (closing at the 18:00 reopen) carries that halt, and
        every Friday one the weekend, with k = 0 and N = 1."""
        df = rc.load("ES_4h")
        info = r.load_symbol_info("ES")
        out = r.compute(df, 240, info, {"em_source": "fallback", "e12": False}, symbol="ES")
        s = r.summarize(df, out, info, 240)
        rec = s["break_in_progress_bars"]
        self.assertGreater(rec["bars"], 200)
        self.assertEqual(rec["k1_eq_0_break"], rec["bars"])
        for side in ("Up", "Dn"):
            self.assertGreater(rec[f"N1_computed_{side}"], 0)
            self.assertEqual(rec[f"N1_eq_1_{side}"], rec[f"N1_computed_{side}"])

    def test_stock_cl(self):
        df = rc.load("CL_1h", bars=1500)
        info = r.load_symbol_info(None, STOCK_CL)
        out = r.compute(df, 60, info, {"em_source": "fallback", "e12": False})
        s = r.summarize(df, out, info, 60)
        self.assertEqual(s["asset_class"], "OTHER")
        self.assertEqual(s["cost"]["state"], "INCOMPLETE")
        self.assertEqual(s["template"], "EQUITY")

    def test_cli(self):
        tmp = tempfile.mkdtemp(prefix="ref_s13_cli_")
        try:
            dst = os.path.join(tmp, "o.csv.gz")
            sj = os.path.join(tmp, "s.json")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = r.main(["--data", "NQ_5m", "--bars", "800", "--params", '{"em_source": "fallback"}',
                               "--out", dst, "--summary", sj])
            self.assertEqual(code, 0)
            o, meta = rc.read_outputs(dst)
            self.assertEqual(len(o), 800)
            self.assertEqual(meta["reference"], "ref_s13_risk")
            with open(sj) as f:
                self.assertEqual(json.load(f)["rows"], 800)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(r.main(["unit"]), 0)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


# =====================================================================================================
# 7. check() on synthetic exports
# =====================================================================================================
EXPORT_COLS = ["tgtUp", "tgtDn", "stopUp", "stopDn", "atr14", "cPx", "costState", "cmrH", "crrUp", "crrDn", "crrPUp",
               "crrPDn", "gapRUp", "gapRDn", "rrGUp", "rrGDn", "rrNUp", "rrNDn", "beUp", "beDn", "dragUp", "dragDn",
               "tradeCodeUp", "tradeCodeDn", "unitN24"]


def write_export(path, df, out, tf, tickerid, overrides=None, drop=(), emh=True):
    plots = {}
    eng = out["engine"].to_numpy() == 1
    for nm in EXPORT_COLS + (["EM_H"] if emh else []):
        if nm in drop:
            continue
        src = "emH" if nm == "EM_H" else nm
        col = np.asarray((overrides or {}).get(nm, out[src].to_numpy(dtype=float)), dtype=float)
        if nm.startswith(("tgt", "stop")):
            col = np.where(eng, col, np.nan)
        plots[f"PARITY S13 {nm}"] = [None if v != v else float(v) for v in col]
    inp = df.attrs["input"]
    meta = {"data": inp["path"], "data_sha256": inp["sha256"], "skip": inp.get("skip") or 0, "bars": len(df),
            "chart_tf": tf, "symbol": tickerid}
    with open(path, "w") as f:
        json.dump({"meta": meta, "times": [int(x) for x in out["time"]], "plots": plots}, f)
    return path


@unittest.skipUnless(has_data("NQ_5m", "BTC_1h"), "data lab files not available")
class TestCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="ref_s13_check_")
        cls.df = rc.load("NQ_5m", bars=2500)
        cls.info = r.load_symbol_info("NQ")
        cls.out = r.compute(cls.df, 5, cls.info, {"em_source": "fallback", "e12": False}, symbol="NQ")
        cls.btc = rc.load("BTC_1h", bars=1500)
        cls.bout = r.compute(cls.btc, 60, r.load_symbol_info("BTC"), {"em_source": "fallback", "e12": False},
                             symbol="BTC")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def run_check(self, name, overrides=None, drop=(), params=None, btc=False):
        df, out, tk, tf = (self.btc, self.bout, "BINANCE:BTCUSDT", "60") if btc else (self.df, self.out,
                                                                                      "CME_MINI:NQ1!", "5")
        path = write_export(os.path.join(self.tmp, name + ".json"), df, out, tf, tk, overrides, drop)
        return r.check(path, params=params, ref_out=os.path.join(self.tmp, "ref_" + name + ".csv.gz"))

    def test_perfect_passes(self):
        res = self.run_check("perfect")
        self.assertEqual(res.code, 0, "\n".join(res.lines))
        # the at-stop report (BUILD_PLAN S13 POOR-share bullet; verifier 2026-12-06) equals a direct count
        o = self.out
        eng = o["engine"].to_numpy() == 1
        for side in ("Up", "Dn"):
            at = eng & ~np.isnan(o["stop" + side].to_numpy(dtype=float))
            crr = o["crr" + side].to_numpy(dtype=float)
            st = o["tradeState" + side].to_numpy(dtype=float)
            self.assertAlmostEqual(res.summary[f"stop_share_{side}"], round(at.sum() / eng.sum(), 6), places=12)
            self.assertAlmostEqual(res.summary[f"P_crr_ge_0.10_at_stop_{side}"],
                                   round(np.sum(at & (crr >= 0.10)) / at.sum(), 6), places=12)
            self.assertAlmostEqual(res.summary[f"POOR_share_at_stop_{side}"],
                                   round(np.sum(at & (st == r.ST_POOR)) / at.sum(), 6), places=12)
        self.assertTrue(any("P(CRR >= 0.10 | stop)" in s for s in res.lines))
        res = self.run_check("perfect_btc", btc=True)
        self.assertEqual(res.code, 0, "\n".join(res.lines))

    def test_layer_tag_titles(self):
        path = write_export(os.path.join(self.tmp, "tagged.json"), self.df, self.out, "5", "CME_MINI:NQ1!")
        with open(path) as f:
            d = json.load(f)
        d["plots"] = {k + " [L2]": v for k, v in d["plots"].items()}
        with open(path, "w") as f:
            json.dump(d, f)
        res = r.check(path, ref_out=os.path.join(self.tmp, "ref_tagged.csv.gz"))
        self.assertEqual(res.code, 0, "\n".join(res.lines))
        found = r.load_export(path)[1]
        self.assertEqual(found["crrUp"], "PARITY S13 crrUp [L2]")
        self.assertEqual(found["EM_H"], "PARITY S13 EM_H [L2]")
        # per-side CMR plots are compared with the side-free CMR
        d["plots"]["PARITY S13 cmrUp"] = d["plots"]["PARITY S13 cmrH [L2]"]
        d["plots"]["PARITY S13 cmrDn"] = [None if v is None else v * 1.01 for v in d["plots"]["PARITY S13 cmrH [L2]"]]
        with open(path, "w") as f:
            json.dump(d, f)
        res = r.check(path, ref_out=os.path.join(self.tmp, "ref_tagged2.csv.gz"))
        self.assertEqual(res.code, 1)
        self.assertEqual(res.summary["columns"]["cmrUp"]["value_mismatch"], 0)
        self.assertGreater(res.summary["columns"]["cmrDn"]["value_mismatch"], 0)

    def test_survival_na_contract(self):
        """ARCH §20.2 R-43 D7 (usage card section 2.5 / 4): the survival term is computed on every engine bar where its
        inputs exist, so a script na CRR' / gapR / CRR'_fix / L_real where the reference has a value is a mismatch,
        also on the tier-A POOR bars the ladder does not need it for. surv_rule "ladder" keeps the withdrawn
        allowance (na accepted on the ladder's survNeed = 0 bars; verifier 2026-12-06)."""
        prm = {"em_source": "fallback", "e12": False, "events": EVENTS3}      # the FOMC 2026-01-28 is in the span
        o = r.compute(self.df, 5, self.info, prm, symbol="NQ")
        lad = r.compute(self.df, 5, self.info, dict(prm, surv_rule="ladder"), symbol="NQ")
        need = lad["survNeedUp"].to_numpy() == 1
        eng = o["engine"].to_numpy() == 1
        has_v = ~np.isnan(o["crrPUp"].to_numpy(dtype=float))
        lazy = ~need & eng & has_v
        self.assertGreater(int(np.sum(lazy)), 0)                               # tier-A POOR bars carry values
        self.assertTrue(np.all(o["survNeedUp"].to_numpy()[lazy] == 1))         # every_bar: required there
        gap_v = ~np.isnan(o["gapRUp"].to_numpy(dtype=float))
        self.assertTrue(np.array_equal(o["survNeedUp"].to_numpy() == 1, gap_v & eng))
        cols = ("crrPUp", "gapRUp", "crrPfixUp", "lRealUp")

        def chk(name, ov, params=None):
            path = write_export(os.path.join(self.tmp, name + ".json"), self.df, o, "5", "CME_MINI:NQ1!", ov)
            return r.check(path, params=dict({"events": EVENTS3}, **(params or {})),
                           ref_out=os.path.join(self.tmp, "ref_" + name + ".csv.gz"))

        lazy_ov = {nm: np.where(~need, np.nan, o[nm].to_numpy(dtype=float)) for nm in cols}
        res = chk("surv_na_lazy", lazy_ov)
        self.assertEqual(res.code, 1)
        self.assertEqual(res.summary["columns"]["crrPUp"]["na_mismatch"], int(np.sum(lazy)))
        res = chk("surv_na_ladder", lazy_ov, {"surv_rule": "ladder"})
        self.assertEqual(res.code, 0, "\n".join(res.lines))
        self.assertEqual(res.summary["columns"]["crrPUp"]["na_mismatch"], 0)
        idx = np.flatnonzero(need & eng)[::7]
        ov1 = {nm: o[nm].to_numpy(dtype=float).copy() for nm in cols}
        for v in ov1.values():
            v[idx] = np.nan
        for rule in ("every_bar", "ladder"):
            res = chk("surv_na_bad_" + rule, ov1, {"surv_rule": rule})
            self.assertEqual(res.code, 1)
            self.assertEqual(res.summary["columns"]["crrPUp"]["na_mismatch"], len(idx))

    def test_missing_plot(self):
        res = self.run_check("missing", drop=("stopUp",))
        self.assertEqual(res.code, 2)
        res = self.run_check("missing2", drop=("tradeCodeUp",))
        self.assertEqual(res.code, 2)

    def test_fault_thin_everywhere_btc(self):
        o = self.bout
        f = s6.local_fields(o["time"].to_numpy(np.int64), "America/New_York")
        th = (f["hour"] >= 16) & (f["hour"] < 18)
        bad = np.where(th, o["cPx"].to_numpy() * 13.75 / 12.5, o["cPx"].to_numpy())
        res = self.run_check("thin_btc", overrides={"cPx": bad}, btc=True)
        self.assertEqual(res.code, 1)
        self.assertGreater(res.summary["columns"]["cPx"]["value_mismatch"], 0)

    def test_fault_exclusive_boundary(self):
        # E12's sketch: the halt starting at the decision bar's close is not this plan's break
        o = self.out
        k1 = o["brkK1"].to_numpy()
        t1 = o["brkT1"].to_numpy()
        hit = (k1 == 0) & (t1 == 1) & ~np.isnan(o["gapRUp"].to_numpy())
        self.assertGreater(int(hit.sum()), 0)
        gap = np.where(hit, o["gapRUp"].to_numpy() - 0.02, o["gapRUp"].to_numpy())
        res = self.run_check("excl", overrides={"gapRUp": gap, "crrPUp": o["crrUp"].to_numpy() + gap})
        self.assertEqual(res.code, 1)
        self.assertGreater(res.summary["columns"]["gapRUp"]["value_mismatch"], 0)

    def test_fault_drag_crrp(self):
        res = self.run_check("drag", overrides={"dragUp": -self.out["crrPUp"].to_numpy()})
        self.assertEqual(res.code, 1)

    def test_fault_unweighted_break_sum(self):
        o = self.out
        unw = np.zeros(len(o))
        for j in (1, 2, 3):
            ty = o[f"brkT{j}"].to_numpy()
            unw += np.where(np.isnan(ty), 0.0, np.select([ty == 1, ty == 2, ty == 3], [0.02, 0.225, 0.33], 0.0))
        gap = np.where(np.isnan(o["gapRDn"].to_numpy()), np.nan, unw)
        res = self.run_check("unweighted", overrides={"gapRDn": gap, "crrPDn": o["crrDn"].to_numpy() + gap})
        self.assertEqual(res.code, 1)

    def test_fault_stop_inside_half_atr(self):
        o = self.out
        st = o["stopUp"].to_numpy().copy()
        i = int(np.flatnonzero(~np.isnan(st) & (o["engine"].to_numpy() == 1))[50])
        st[i] = o["close"].to_numpy()[i] - 0.3 * o["atr14"].to_numpy()[i]
        res = self.run_check("stop03", overrides={"stopUp": st})
        self.assertEqual(res.code, 1)
        self.assertFalse(res.summary["gates"]["stop_geometry"])

    def test_fault_ladder_order(self):
        # a script that tests "no stop" before "no cost model" is caught on EURUSD-like bars; here: report MARGINAL
        # instead of POOR where CRR' >= 0.10
        o = self.out
        code = o["tradeCodeUp"].to_numpy().copy()
        poor = code == 100 * r.ST_POOR + 13
        self.assertGreater(int(poor.sum()), 0)
        code[poor] = 100 * r.ST_MARGINAL + 14
        res = self.run_check("ladder", overrides={"tradeCodeUp": code})
        self.assertEqual(res.code, 1)

    def test_fault_unit(self):
        res = self.run_check("unit", overrides={"unitN24": np.full(len(self.out), 0.0812)})
        self.assertEqual(res.code, 1)

    def test_edge_ties_excluded(self):
        # a code flip on a bar whose gate sits within 1e-9 of 0.05 is not a failure
        o = self.out.copy()
        bb = 20 * o["cPx"].to_numpy() / o["atr14"].to_numpy()
        cand = np.flatnonzero((o["tradeStateUp"].to_numpy() == r.ST_OK) & (o["brkN"].to_numpy() == 0) &
                              (bb > 0.6) & (bb < 7.0))
        self.assertGreater(len(cand), 0)
        i = int(cand[len(cand) // 2])
        crr = o["crrUp"].to_numpy().copy()
        stop = o["stopUp"].to_numpy().copy()
        C = o["close"].to_numpy()[i]
        cpx = o["cPx"].to_numpy()[i]
        stop[i] = C - cpx / 0.05                                # CRR = 0.05 up to rounding
        gap = o["gapRUp"].to_numpy()[i]
        if np.isnan(gap) or gap != 0.0:
            self.skipTest("bar has breaks")
        crr[i] = cpx / (C - stop[i])
        code = o["tradeCodeUp"].to_numpy().copy()
        code[i] = 100 * r.ST_MARGINAL + 14 if crr[i] < 0.05 else 100 * r.ST_OK
        S, D = C - stop[i], abs(o["tgtUp"].to_numpy()[i] - C)
        crrp = o["crrPUp"].to_numpy().copy()
        crrp[i] = crr[i]
        ov = {"stopUp": stop, "crrUp": crr, "crrPUp": crrp, "dragUp": -crr, "tradeCodeUp": code}
        for nm, val in (("rrGUp", D / S), ("rrNUp", (D - cpx) / (S + cpx)), ("beUp", (1 + crr[i]) / (1 + D / S))):
            arr = o[nm].to_numpy().copy()
            arr[i] = val
            ov[nm] = arr
        res = self.run_check("edge", overrides=ov)
        self.assertEqual(res.code, 0, "\n".join(res.lines))
        self.assertIn(i, res.summary["edge_ties"]["Up"]["bars"])


# =====================================================================================================
# 8. PineTS twin
# =====================================================================================================
def run_twin(tmp, data_id, tf, symbol, bars, inputs=None, script=PROBE, tag="", symbol_info=None):
    js = os.path.join(tmp, f"{data_id}_{bars}{tag}.json")
    cmd = [NODE, rc.RUN_PINETS, "--script", script, "--data", rc.data_path(data_id), "--tf", tf,
           "--bars", str(bars), "--out", js, "--quiet"]
    cmd += ["--symbol-info", symbol_info] if symbol_info else ["--symbol", symbol]
    if inputs:
        cmd += ["--inputs", json.dumps(inputs)]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    if res.returncode != 0:
        raise RuntimeError(f"run_pinets.mjs failed: {res.stderr}")
    return js


@unittest.skipUnless(HARNESS_OK and has_data("NQ_5m", "BTC_1h"), "node, the harness or data not available")
class TestPineTSTwin(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="ref_s13_twin_")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_nq_5m_twin(self):
        js = run_twin(self.tmp, "NQ_5m", "5", "NQ", 1200)
        res = r.check(js, ref_out=os.path.join(self.tmp, "chk_nq.csv.gz"))
        self.assertEqual(res.code, 0, "\n".join(res.lines))
        df = rc.load("NQ_5m", bars=1200)
        out = r.compute(df, 5, r.load_symbol_info("NQ"), {"pools": "extremes", "em_source": "fallback", "e12": False},
                        symbol="NQ")
        ref = os.path.join(self.tmp, "cmp_nq.csv.gz")
        eng = out["engine"].to_numpy() == 1
        o2 = out.copy()
        for c in ("tgtUp", "tgtDn", "stopUp", "stopDn"):
            o2[c] = np.where(eng, o2[c].to_numpy(dtype=float), np.nan)
        rc.write_outputs(o2, ref, {"input": df.attrs["input"], "warmup": {}})
        m = [(f"PARITY S13 {c}", c) for c in ("tgtUp", "tgtDn", "stopUp", "stopDn", "brkK1", "brkT1", "brkN")]
        cmpres = cp.compare(js, ref, m, exact=[c for _, c in m], warmup=0)
        self.assertTrue(cmpres.ok, cmpres.text())

    def test_btc_twin_and_thin_control(self):
        js = run_twin(self.tmp, "BTC_1h", "60", "BTC", 1000)
        res = r.check(js, ref_out=os.path.join(self.tmp, "chk_btc.csv.gz"))
        self.assertEqual(res.code, 0, "\n".join(res.lines))
        with open(PROBE) as f:
            src = f.read()
        a = 'bool thin = thinOn and tpl == "CME" and etMin >= 960 and etMin < 1080'
        self.assertEqual(src.count(a), 1)
        bad = os.path.join(self.tmp, "thin_all.pine")
        with open(bad, "w") as f:
            f.write(src.replace(a, "bool thin = etMin >= 960 and etMin < 1080").replace(
                "cPx := close * bpRT / 1e4", "cPx := close * bpRT * m / 1e4"))
        js2 = run_twin(self.tmp, "BTC_1h", "60", "BTC", 1000, script=bad, tag="_thin")
        res2 = r.check(js2, ref_out=os.path.join(self.tmp, "chk_btc_thin.csv.gz"))
        self.assertEqual(res2.code, 1)
        self.assertGreater(res2.summary["columns"]["cPx"]["value_mismatch"], 0)

    @unittest.skipUnless(has_data("ES_1h") and os.path.isfile(EUREX), "ES_1h or the EUREX fixture not available")
    def test_eurex_no_template_twin(self):
        """ARCH §20.2 R-42 end to end (BUILD_PLAN S13 bullet "the EUREX fixture yields INCOMPLETE 'gap risk unknown'
        with CRR' na"): the twin on a EUREX future with Manual costs passes `check`; a twin with the withdrawn
        reading (CRR' = CRR, no template rung) fails it and matches only `no_template` "crr"."""
        inp = {"iSrc": "Manual"}
        prm = {"cost_source": "manual"}
        js = run_twin(self.tmp, "ES_1h", "60", None, 800, inputs=inp, tag="_eurex", symbol_info=EUREX)
        res = r.check(js, symbol_info=EUREX, params=prm, ref_out=os.path.join(self.tmp, "chk_eurex.csv.gz"))
        self.assertEqual(res.code, 0, "\n".join(res.lines))
        self.assertIsNone(res.summary["template"])
        self.assertEqual(res.summary["state_share_Up"]["INCOMPLETE"], 1.0)
        run, found = r.load_export(js)
        eng = ~np.isnan(r._col(run, found["cPx"]))
        self.assertTrue(np.all(r._col(run, found["tradeCodeUp"])[eng] == 2))
        self.assertTrue(np.all(np.isnan(r._col(run, found["crrPUp"]))))
        with open(PROBE) as f:
            src = f.read()
        swaps = [("float crrP = gapKnown ? crr + gap : na", "float crrP = gapKnown ? crr + gap : crr"),
                 ("float crrPfix = gapKnown ? (cPx + S * gap) / (1.9 * atr14) : na",
                  "float crrPfix = (cPx + S * (gapKnown ? gap : 0.0)) / (1.9 * atr14)"),
                 ("float lReal = gapKnown ? 1.0 + crr + gap : na", "float lReal = 1.0 + crr + (gapKnown ? gap : 0.0)"),
                 ("bool c11 = not gapKnown", "bool c11 = false")]
        for a, _ in swaps:
            self.assertEqual(src.count(a), 1, a)
        for a, b in swaps:
            src = src.replace(a, b)
        bad = os.path.join(self.tmp, "d5_old.pine")
        with open(bad, "w") as f:
            f.write(src)
        js2 = run_twin(self.tmp, "ES_1h", "60", None, 800, inputs=inp, script=bad, tag="_eurex_old", symbol_info=EUREX)
        res2 = r.check(js2, symbol_info=EUREX, params=prm, ref_out=os.path.join(self.tmp, "chk_eurex_old.csv.gz"))
        self.assertEqual(res2.code, 1)
        self.assertGreater(res2.summary["columns"]["crrPUp"]["na_mismatch"], 0)
        res3 = r.check(js2, symbol_info=EUREX, params=dict(prm, no_template="crr"),
                       ref_out=os.path.join(self.tmp, "chk_eurex_old_crr.csv.gz"))
        self.assertEqual(res3.code, 0, "\n".join(res3.lines))


if __name__ == "__main__":
    unittest.main()
