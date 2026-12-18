#!/usr/bin/env python3
"""Tests for ref_s9_vol.py (stdlib unittest; the Phase 5 venv has no pytest).

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase5/ref/tests/test_ref_s9_vol.py [-v]

1. Hand-computed fixtures: the slot table (eager commit of one mean per occurrence, the read as of t-1, the
   dataOK gate, the ring cap, mean/median), the F-17 imputation, the N0 counter, the F-18 machine (first state,
   dwell, every transition, na and engine holds, minimum run 11, equality with e4lib.classify on random input), the
   F-19 cuts, the tercile age and Q_reg, the F-20 shock clock, the F-22 feed table, volume trust and RVOL/THIN,
   the >1h path, params validation and the harness syminfo presets.
2. Data lab (needs NQ_1h / ES_5m): causality (a prefix run equals the full run's prefix), the S9 card's parity
   targets against the research code (the machine equals e4lib.classify with 0 mismatches; E4's table form
   reproduces tod_deseason_atr exactly; ARCH's table filled from bar 0 equals E4 on NQ 1h; tercile vs E1), the warm
   bars, the latch (NQ bar 5816), the start-point prediction, and the CLI outputs and sidecar.
3. PineTS (needs node + the harness): tests/fixtures/s9_probe.pine, an ARCH-written Pine twin, equals the reference
   on every column on NQ 1h (full) and ES 5m (first 8,000 bars), and on BTC 1h 2012 only the named PineTS storage-
   rounding divergence (dsRatio/dsX, relative <= 1e-7) appears.
Groups 2-3 are skipped, with a reason, when a data file, node or the harness is missing.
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
import pandas as pd  # noqa: E402

import compare_pinets as cp  # noqa: E402
import ref_s9_vol as s9  # noqa: E402
import refcommon as rc  # noqa: E402

NAN = float("nan")
NODE = shutil.which("node")
PROBE = os.path.join(HERE, "fixtures", "s9_probe.pine")
HARNESS_OK = NODE is not None and os.path.isfile(rc.RUN_PINETS) and os.path.isdir(
    os.path.join(os.path.dirname(rc.RUN_PINETS), "node_modules", "pinets"))
E4_OK = os.path.isfile(os.path.join(s9.E4_DIR, "e4lib.py"))
HB = s9.HYS_SETS["B"]


def has_data(*ids: str) -> bool:
    return all(os.path.isfile(os.path.join(rc.DATA_DIR, f"{i}.csv.gz")) for i in ids)


def same(a, b) -> bool:
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    return a.shape == b.shape and bool(np.all((a == b) | (np.isnan(a) & np.isnan(b))))


def e4lib():
    return s9._import_research(s9.E4_DIR, "e4lib")


# =====================================================================================================
# 1. Hand-computed fixtures
# =====================================================================================================
class TestSlotTable(unittest.TestCase):
    #          bar 0  1  2  3  4  5  6  7  8
    SLOT = [0, 0, 1, 1, 0, 0, 1, 1, 0]
    OCC = [10, 10, 11, 11, 20, 20, 21, 21, 30]
    X = [1.0, 3.0, 5.0, 7.0, 2.0, 4.0, 6.0, 8.0, 10.0]

    def test_eager_commit_and_read_as_of_t_minus_1(self):
        t = s9.slot_table(self.X, self.SLOT, self.OCC, [True] * 9, sessions=20)
        # slot 0 ring: mean(1,3)=2 pushed at bar 2, mean(2,4)=3 pushed at bar 6; slot 1: 6 at bar 4, 7 at bar 8
        self.assertTrue(same(t["n_read"], [0, 0, 0, 0, 1, 1, 1, 1, 2]))
        self.assertTrue(same(t["s_read"], [NAN, NAN, NAN, NAN, 2, 2, 6, 6, 2.5]))
        self.assertTrue(same(t["n_after"], [0, 0, 0, 0, 1, 1, 1, 1, 2]))     # ring of the bar's own slot
        self.assertEqual((t["commits"], t["same_slot_new_occ"], t["empty_occ"]), (4, 0, 0))
        med = s9.slot_table(self.X, self.SLOT, self.OCC, [True] * 9, stat="median")
        self.assertTrue(same(med["s_read"], [NAN, NAN, NAN, NAN, 2, 2, 6, 6, 2.5]))

    def test_engine_gate(self):
        en = [False] + [True] * 8              # bar 0 is not an engine bar (dataOK false): its value is not stored
        t = s9.slot_table(self.X, self.SLOT, self.OCC, en)
        self.assertTrue(same(t["s_read"][4:6], [3.0, 3.0]))
        self.assertTrue(same(t["n_read"][:4], [0, 0, 0, 0]))       # the read itself does not need the engine

    def test_ring_cap_and_median(self):
        # one slot, a new occurrence every bar: bar t reads the ring BEFORE bar t-1's occurrence is pushed (E-6)
        t = s9.slot_table([1.0, 5.0, 9.0, 0.0, 0.0], [0] * 5, [1, 2, 3, 4, 5], [True] * 5, sessions=2, stat="median")
        self.assertTrue(same(t["n_read"], [0, 0, 1, 2, 2]))
        self.assertTrue(same(t["s_read"], [NAN, NAN, 1.0, 3.0, 7.0]))   # ring [1], [1,5], [5,9] (1 dropped)
        self.assertEqual(t["same_slot_new_occ"], 4)

    def test_na_slot_and_na_value(self):
        t = s9.slot_table([1.0, NAN, 3.0, 4.0], [NAN, 0, 0, 1], [-1, 5, 5, 6], [True] * 4)
        self.assertTrue(same(t["n_read"], [NAN, 0, 0, 0]))
        t2 = s9.slot_table([1.0, NAN, 3.0, 4.0], [0, 0, 1, 0], [5, 5, 6, 7], [True] * 4)
        self.assertTrue(same(t2["s_read"], [NAN, NAN, NAN, 1.0]))   # the na bar does not count in the mean

    def test_current_counts(self):
        t = s9.slot_table(self.X, self.SLOT, self.OCC, [True] * 9, current_window=3, current_cap=5)
        self.assertTrue(same(t["cur_min"], [0, 0, 0, 0, 1, 1, 1, 1, 2]))

    def test_bars_form_is_e4s_table(self):
        t = s9.slot_table_bars(self.X, self.SLOT, [True] * 9, last=3)
        self.assertTrue(same(t["n_read"], [0, 1, 0, 1, 2, 3, 2, 3, 3]))
        self.assertTrue(same(t["s_read"][8], (3.0 + 2.0 + 4.0) / 3))


class TestRatioAndCounter(unittest.TestCase):
    def test_ds_ratio_imputation(self):
        r = s9.ds_ratio([2.0, 2.0, 2.0, 2.0, 2.0], [NAN, 4, 5, 5, 20], [1.0, 1.0, 0.5, 0.0, 4.0])
        self.assertTrue(same(r, [NAN, 1.0, 4.0, 1.0, 0.5]))

    def test_used_slot_min(self):
        # engine=None: the pre-R-32 chart-bar window (params {"warm_bars": "chart"})
        m = s9.used_slot_min([0, 3, 7, 9, 9, 9], window=3, cap=5)
        self.assertTrue(same(m, [0, 0, 0, 3, 5, 5]))
        self.assertTrue(same(s9.used_slot_min([NAN, 6, NAN], window=2), [NAN, 5, 5]))

    def test_used_slot_min_engine_bars(self):
        # ARCH §20.2 R-32: the last `window` ENGINE bars; a non-engine bar holds, na before the first engine bar
        en = [False, True, False, True, True, True, False, True]
        m = s9.used_slot_min([0, 2, 0, 7, 9, 9, 1, 9], window=3, cap=5, engine=en)
        #                      bar 0 1  2  3  4  5  6  7   engine window at 5: bars 1,3,4,5 -> last 3 = 3,4,5
        self.assertTrue(same(m, [NAN, 2, 2, 2, 2, 5, 5, 5]))
        # the chart-bar window sees the non-engine bar 6's read (1) and the bar-2 read (0)
        self.assertTrue(same(s9.used_slot_min([0, 2, 0, 7, 9, 9, 1, 9], window=3, cap=5),
                             [0, 0, 0, 0, 0, 5, 1, 1]))
        self.assertTrue(same(s9.used_slot_min([NAN, NAN], engine=[True, True]), [NAN, NAN]))

    def test_slot_minutes(self):
        self.assertEqual([s9.slot_minutes(m) for m in (1, 5, 15, 30, 60, 120, 240, 1440)],
                         [30, 30, 30, 30, 60, None, None, None])


class TestHysB(unittest.TestCase):
    PI = [NAN, 50, 10, 10, 10, 50, 90, 90, 40, 70, 60, NAN, 60]
    D2 = dict(HB, dwell=2)

    def test_hand_sequence_dwell_2(self):
        st, dw = s9.hys_classify(self.PI, None, **self.D2)
        self.assertEqual(st.tolist(), [-1, 1, 1, 1, 0, 0, 0, 2, 2, 2, 1, 1, 1])
        self.assertTrue(same(dw, [NAN, 0, 1, 2, 0, 1, 2, 0, 1, 2, 0, 0, 1]))

    def test_engine_false_holds(self):
        en = [True] * 13
        en[4] = False
        st, dw = s9.hys_classify(self.PI, en, **self.D2)
        self.assertEqual(st.tolist(), [-1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 1, 1, 1])
        self.assertTrue(same(dw, [NAN, 0, 1, 2, 2, 3, 0, 1, 2, 3, 0, 0, 1]))

    def test_first_state_and_every_transition(self):
        D0 = dict(HB, dwell=0)
        first = [s9.hys_classify([v], None, **D0)[0][0] for v in (15.0, 15.01, 84.99, 85.0)]
        self.assertEqual(first, [0, 1, 1, 2])
        cases = {  # (start pi, next pi) -> next state, dwell 0
            (10, 35.0): 0, (10, 35.01): 1, (10, 85): 2,              # C: exit above 35, jump to E at 85
            (90, 65.0): 2, (90, 64.99): 1, (90, 15): 0,              # E: exit below 65, jump to C at 15
            (50, 15): 0, (50, 85): 2, (50, 84.9): 1,                 # N
        }
        for (a, b), want in cases.items():
            self.assertEqual(s9.hys_classify([a, b], None, **D0)[0][1], want, (a, b))

    def test_min_run_11_and_equals_e4lib(self):
        rng = np.random.default_rng(9)
        p = np.clip(np.cumsum(rng.normal(0, 12, 6000)) % 200, 0, 100)
        p = np.where(p > 100, 200 - p, p)
        p[rng.random(6000) < 0.03] = np.nan
        st, _ = s9.hys_classify(p, None, **HB)
        rs = s9.run_stats(st)
        self.assertGreaterEqual(rs["min_run"], 11)
        if E4_OK:
            c = e4lib().classify(p, HB["lo_in"], HB["lo_out"], HB["hi_in"], HB["hi_out"], int(HB["dwell"]), False)
            self.assertEqual(int((c != st).sum()), 0)
            ha = s9.HYS_SETS["A"]
            ca = e4lib().classify(p, ha["lo_in"], ha["lo_out"], ha["hi_in"], ha["hi_out"], int(ha["dwell"]), False)
            self.assertEqual(int((ca != s9.hys_classify(p, None, **ha)[0]).sum()), 0)


class TestTercileShock(unittest.TestCase):
    def test_tercile_cuts(self):
        g = s9.tercile([0, 33.32, 33.33, 66.66, 66.67, 100, NAN])
        self.assertTrue(same(g, [0, 0, 1, 1, 2, 2, NAN]))

    def test_tercile_age_and_qreg(self):
        a = s9.tercile_age([NAN, 0, 0, 1, 1, 1, NAN, 1])
        self.assertTrue(same(a, [NAN, 0, 1, 0, 1, 2, NAN, 0]))
        self.assertTrue(same(s9.q_reg([NAN, 0, 9, 10, 11], H=60), [0.8, 0.8, 0.8, 1.0, 1.0]))
        self.assertTrue(same(s9.q_reg([3, 4], H=20), [0.8, 1.0]))      # ceil(20/6) = 4

    def test_shock_clock(self):
        tr = np.ones(26)
        tr[20] = 3.0
        atr = np.r_[np.full(13, NAN), np.ones(13)]
        r = s9.shock_clock(tr, atr, np.ones(26, bool), mult=3.0, H=8)
        self.assertTrue(np.isnan(r["shock"][:14]).all() and r["shock"][14] == 0)      # A[1] valid from bar 14
        self.assertEqual(np.flatnonzero(r["shock"] == 1).tolist(), [20])                # >= (3.0 >= 3 * 1)
        self.assertTrue(np.isnan(r["shockAge"][:20]).all())
        self.assertEqual(r["shockAge"][20:23].tolist(), [0, 1, 2])
        self.assertTrue(same(r["shockWin"][12:23], [NAN, NAN, 0, 0, 0, 0, 0, 0, 1, 1, 0]))   # ceil(8/4) = 2
        en = np.ones(26, bool)
        en[20] = False
        r2 = s9.shock_clock(tr, atr, en, mult=3.0, H=8)
        self.assertEqual(r2["shock"][20], 1)                       # the flag is a global series
        self.assertTrue(np.isnan(r2["shockAge"]).all())            # the clock counts engine shocks only
        # MATH §0.3: A[1] <= 0 makes the ATR-unit test INVALID (a flat feed: TR >= 3 * 0 would hold on every bar)
        atr0 = atr.copy()
        atr0[13:16] = 0.0
        r3 = s9.shock_clock(tr, atr0, np.ones(26, bool), mult=3.0, H=8)
        self.assertTrue(np.isnan(r3["shock"][14:17]).all() and r3["shock"][17] == 0)
        self.assertTrue(np.isnan(r3["shockWin"][14:17]).all())
        self.assertTrue(np.isnan(r3["shockAge"][:20]).all() and r3["shockAge"][20] == 0)


class TestVolume(unittest.TestCase):
    def test_feed_table(self):
        # MATH F-22 (E10 G1 as corrected by E10 R10): no "cfd" test, "economic"/"fundamental" -> 0, unlisted -> 0.6
        cases = {("futures", "base"): 1.0, ("futures", "tick"): 1.0, ("crypto", "tick"): 0.4, ("forex", "base"): 0.4,
                 ("cfd", "base"): 0.6, ("cfd", "tick"): 0.4, ("index", "base"): 0.0, ("index", "tick"): 0.4,
                 ("economic", "base"): 0.0, ("fundamental", "n/a"): 0.0, ("crypto", "base"): 0.6,
                 ("stock", "base"): 0.6, ("fund", "base"): 0.6, ("dr", "base"): 0.6, ("spot", "base"): 0.6,
                 ("commodity", "base"): 0.6, ("swap", "base"): 0.6, ("spread", "base"): 0.6, ("option", "base"): 0.6,
                 ("bond", "n/a"): 0.6, ("", "n/a"): 0.6}
        for (t, v), want in cases.items():
            self.assertEqual(s9.w_feed(t, v), want, (t, v))

    def test_zero_and_constant_volume(self):
        # pre-R-34 rule ("windows"): the windowed tests alone
        z = s9.volume_trust(np.zeros(120), "futures", rule="windows")
        self.assertTrue((z["wV"][:19] == 1.0).all() and (z["wV"][19:] == 0).all())    # 20 identical from bar 19
        self.assertFalse(z["noVol"][48])
        self.assertTrue(z["noVol"][49:].all())
        c = s9.volume_trust(np.full(150, 5.0), "futures", rule="windows")
        self.assertEqual(int(np.argmax(c["wV"] == 0)), 19)
        self.assertTrue(c["constV"][99:].all())
        n = s9.volume_trust(np.full(60, NAN), "crypto", rule="windows")                # nz(na) = 0
        self.assertTrue((n["wV"][49:] == 0).all())
        # ARCH §20.2 R-34 (default): the same feeds give 0 on every bar
        for v in (np.zeros(120), np.full(150, 5.0), np.full(60, NAN)):
            self.assertTrue((s9.volume_trust(v, "futures")["wV"] == 0).all())
        with self.assertRaises(ValueError):
            s9.volume_trust(np.ones(5), "futures", rule="x")

    def test_r34_bar_99_and_na_volume(self):
        # ARCH §20.2 R-34 / REGISTRY VLM-01: wV = 0 (INSUFFICIENT) until bar 99, when both windows are full, and on
        # any bar whose volume is na; the windows use nz(volume), so the na bar counts as a zero there
        v = 1000.0 + np.arange(200.0)
        v[150] = NAN
        r = s9.volume_trust(v, "futures")
        self.assertTrue((r["wV"][:99] == 0).all() and r["wV"][99] == 1.0)
        self.assertEqual((r["wV"][150], r["wV"][149], r["wV"][151]), (0.0, 1.0, 1.0))
        self.assertEqual(r["zeroShr"][151], 0.01)
        w = s9.volume_trust(v, "futures", rule="windows")
        self.assertTrue((w["wV"] == 1.0).all())                                       # pre-R-34: never 0 here

    def test_zero_heavy(self):
        v = np.arange(1.0, 201.0)
        v[::6] = 0.0
        r = s9.volume_trust(v, "crypto")
        self.assertTrue((r["wV"][:99] == 0).all() and (r["wV"][99:] == 0.3).all())     # R-34: 0 before bar 99
        self.assertTrue(np.isnan(r["zeroShr"][98]) and r["zeroShr"][99] == 0.17)
        w = s9.volume_trust(v, "crypto", rule="windows")
        self.assertTrue((w["wV"][:99] == 0.6).all() and (w["wV"][99:] == 0.3).all())

    def test_rvol(self):
        rv, th = s9.rvol_from_table([10.0, 3.0, 2.9, 5.0, 5.0], [10, 10, 10, 9, 10], [10.0, 10.0, 10.0, 10.0, 0.0])
        self.assertTrue(same(rv, [1.0, 0.3, 0.29, NAN, NAN]))
        self.assertTrue(same(th, [0, 1, 1, NAN, NAN]))


def synthetic(n=900, tf_min=60, seed=3):
    rng = np.random.default_rng(seed)
    t0 = 1_735_000_000_000 - 1_735_000_000_000 % 3_600_000
    t = t0 + np.arange(n, dtype=np.int64) * tf_min * 60_000
    c = 100 + np.cumsum(rng.normal(0, 0.5, n))
    o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) + rng.random(n)
    lo = np.minimum(o, c) - rng.random(n)
    return pd.DataFrame({"time": t, "open": o, "high": h, "low": lo, "close": c, "volume": 1000 + 100 * rng.random(n)})


class TestCompute(unittest.TestCase):
    def test_columns_and_first_bars(self):
        out = s9.compute(synthetic(), 60, "NQ")
        self.assertEqual(list(out.columns), s9.COLUMNS)
        self.assertEqual(int(np.argmax(out["dataOK"].to_numpy() > 0)), 13)
        for k in ("pctDs", "pctRaw", "psi", "terc"):
            self.assertEqual(int(np.argmax(np.isfinite(out[k].to_numpy()))), 513, k)
        self.assertTrue((out["vState"].to_numpy()[:513] == -1).all())
        self.assertTrue(same(out["pi"], out["pctDs"]))
        self.assertEqual(out.attrs["s9"]["H"], 60)

    def test_no_template_at_or_below_one_hour(self):
        # ARCH §20.2 R-28: a <= 1h chart with no session template (here: no symbol, so generic futures without a
        # CME prefix; or a type without a template) has slotIdx na, pi = pctRaw, no slot tables, RVOL and THIN na
        for symbol, params in ((None, None), (None, {"type": "spot"})):
            out = s9.compute(synthetic(), 60, symbol, params)
            self.assertIsNone(out.attrs["s9"]["symbol_meta"]["template"])
            self.assertFalse(out.attrs["s9"]["deseasonalised"])
            for k in ("slotIdx", "slotN", "slotM", "dsRatio", "dsX", "pctDs", "volSlotMin", "volSlotN", "volSlotMed",
                      "rvol", "thinFlag"):
                self.assertTrue(np.isnan(out[k]).all(), k)
            self.assertTrue(same(out["pi"], out["pctRaw"]))
            self.assertEqual(int(np.argmax(out["volWarm"].to_numpy() > 0)), 513)
        # crypto keeps its UTC template
        self.assertTrue(s9.compute(synthetic(), 60, "BTC").attrs["s9"]["deseasonalised"])

    def test_above_one_hour_uses_pct_raw(self):
        out = s9.compute(synthetic(tf_min=240), 240, "NQ")
        self.assertTrue(np.isnan(out["slotIdx"]).all() and np.isnan(out["rvol"]).all())
        self.assertTrue(same(out["pi"], out["pctRaw"]))
        self.assertEqual(int(np.argmax(out["volWarm"].to_numpy() > 0)), 513)

    def test_params_validation(self):
        for bad in ({"no_such": 1}, {"hys": "C"}, {"table_from": "x"}, {"warm_rule": "x"}, {"compare": "x"},
                    {"warm_bars": "x"}, {"wv_rule": "x"}):
            with self.assertRaises((KeyError, ValueError)):
                s9._params(bad)
        with self.assertRaises(ValueError):
            s9.compute(synthetic(), 60, "NQ", {"deseason": "bars", "warm_rule": "current"})

    def test_symbol_meta(self):
        self.assertEqual(s9.symbol_meta("NQ", s9.PARAMS)["template"], "CME")
        self.assertEqual(s9.symbol_meta("BTC", s9.PARAMS)["tz"], "Etc/UTC")
        self.assertEqual(s9.symbol_meta("EURUSD", s9.PARAMS)["volumetype"], "tick")

    @unittest.skipUnless(E4_OK, "E4 research code not available")
    def test_classify_check_on_a_synthetic_run(self):
        rng = np.random.default_rng(5)
        pi = np.clip(50 + np.cumsum(rng.normal(0, 8, 800)), 0, 100)
        vs = np.where(np.arange(800) >= 100, s9.hys_classify(np.where(np.arange(800) >= 100, pi, NAN), **HB)[0], -1)
        run = {"times": list(range(800)), "plots": {"pctDs [L2]": [None] * 50 + pi[50:].tolist(),
                                                    "vState [L2]": vs.astype(float).tolist()}}
        r = s9.classify_check(run)
        self.assertEqual((r["warm_bar"], r["compared"], r["mismatches"]), (100, 700, 0))
        vs2 = vs.copy()
        vs2[400] = (vs2[400] + 1) % 3
        run["plots"]["vState [L2]"] = vs2.astype(float).tolist()
        self.assertEqual(s9.classify_check(run)["mismatches"], 1)
        tmp = tempfile.mkdtemp(prefix="ref_s9_cc_")
        try:
            js = os.path.join(tmp, "run.json")
            with open(js, "w") as f:
                json.dump(run, f)
            self.assertEqual(s9.main(["classify-check", "--pinets", js]), 1)
            self.assertEqual(s9.main(["classify-check", "--pinets", js, "--pi-title", "nope"]), 2)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    @unittest.skipUnless(NODE and os.path.isfile(rc.RUN_PINETS), "node or run_pinets.mjs not available")
    def test_harness_presets(self):
        js = ("import(process.argv[1]).then(m => { const o = {}; for (const [k, v] of Object.entries(m.SYMBOL_PRESETS))"
              " o[k] = {type: v.type, volumetype: v.volumetype}; process.stdout.write(JSON.stringify(o)); })")
        r = subprocess.run([NODE, "-e", js, "file://" + rc.RUN_PINETS], capture_output=True, text=True, timeout=120,
                           cwd=os.path.dirname(rc.RUN_PINETS))
        self.assertEqual(r.returncode, 0, r.stderr)
        for sym, v in json.loads(r.stdout).items():
            m = s9.symbol_meta(sym, s9.PARAMS)
            self.assertEqual((m["type"], m["volumetype"]), (v["type"], v["volumetype"]), sym)


# =====================================================================================================
# 2. Data lab
# =====================================================================================================
@unittest.skipUnless(has_data("NQ_1h", "ES_5m") and E4_OK, "NQ_1h/ES_5m or the E4 research code not available")
class TestDataLab(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nq_d = rc.load("NQ_1h")
        cls.nq = s9.compute(cls.nq_d, 60, "NQ")
        cls.es_d = rc.load("ES_5m")
        cls.es = s9.compute(cls.es_d, 5, "ES")

    def test_causal_prefix(self):
        pre = s9.compute(rc.load("NQ_1h", bars=2000), 60, "NQ")
        for col in s9.COLUMNS:
            self.assertTrue(same(pre[col], self.nq[col].iloc[:2000]), col)

    def test_nq_1h_research_parity(self):
        ag = s9.research_agreement(self.nq_d, self.nq, 60, "NQ")
        self.assertEqual(ag["hysState_vs_classify_same_input"]["mismatches"], 0)
        self.assertEqual(ag["hysRaw_vs_classify_pi"]["mismatches"], 0)
        self.assertEqual(ag["vState_vs_classify_same_input_after_warm"]["mismatches"], 0)
        for k in ("table_from_all", "e4_form_bars_from_bar0"):
            self.assertEqual({c: v["mismatches"] for c, v in ag[k].items()}, {"dsX_vs_e4": 0, "pctDs_vs_e4": 0}, k)
        # ARCH fills the tables from the first dataOK bar (13): E4's own percentile differs until bar 965 only
        self.assertLessEqual(ag["pctDs_vs_e4"]["last_mismatch_bar"], 965)
        self.assertLessEqual(ag["vState_vs_classify_of_e4_pct_after_warm"]["mismatches"], 4)
        t = ag["terc_vs_e1"]
        self.assertGreaterEqual(t["agreement"], 0.99)
        self.assertEqual(t["mismatches"], t["mismatches_rank_rule_only"])    # the rank rule, not the ATR
        self.assertLess(t["atr_e1_vs_pine_max_rel_from_513"], 1e-12)

    def test_es_5m_research_parity(self):
        ag = s9.research_agreement(self.es_d, self.es, 5, "ES")
        self.assertEqual(ag["hysState_vs_classify_same_input"]["mismatches"], 0)
        self.assertEqual(ag["vState_vs_classify_same_input_after_warm"]["mismatches"], 0)
        self.assertEqual({c: v["mismatches"] for c, v in ag["e4_form_bars_from_bar0"].items()},
                         {"dsX_vs_e4": 0, "pctDs_vs_e4": 0})
        # F-17 one mean per session vs E4's per-bar entries: on 5m they differ by definition (ARCH wins)
        self.assertGreater(ag["dsX_vs_e4"]["mismatches"], 10_000)
        self.assertGreaterEqual(ag["terc_vs_e1"]["agreement"], 0.99)

    def test_warm_bars_and_latch(self):
        self.assertEqual(int(np.argmax(self.nq["volWarm"].to_numpy() > 0)), 627)
        self.assertEqual(int(np.argmax(self.es["volWarm"].to_numpy() > 0)), 1892)
        # R-32's engine-bar window equals the pre-R-32 chart-bar window from bar 499 on (every bar >= 13 is an
        # engine bar here); before the first engine bar the engine counter is na
        ch = s9.compute(self.nq_d, 60, "NQ", {"warm_bars": "chart"})
        for col in s9.COLUMNS:
            if col != "volSlotMin":
                self.assertTrue(same(ch[col], self.nq[col]), col)
        self.assertTrue(same(ch["volSlotMin"].iloc[13:], self.nq["volSlotMin"].iloc[13:]))
        self.assertTrue(np.isnan(self.nq["volSlotMin"].iloc[:13]).all() and (ch["volSlotMin"].iloc[:13] == 0).all())
        lapse = np.flatnonzero((self.nq["volWarmNow"].to_numpy() == 0) & (self.nq["volWarm"].to_numpy() > 0))
        self.assertEqual((len(lapse), int(lapse[0])), (455, 5816))     # one imputed bar in the CME halt slot
        self.assertLess(self.nq["slotN"].iat[5816], 5)
        wv = s9.warm_variants(self.nq_d, 60, "NQ")
        self.assertEqual({k: v["warm_bar"] for k, v in wv.items()},
                         {"arch_used_500": 627, "math_b2_used_514": 641, "current_counts_500": 513})

    def test_regime_statistics(self):
        rs = s9.run_stats(self.nq["vState"].to_numpy(), 627)
        self.assertGreaterEqual(rs["min_run"], 11)
        self.assertTrue(10 < rs["switches_per_1000"] < 40)
        for o in (self.nq, self.es):                                    # R-34: 0 (INSUFFICIENT) until bar 99
            self.assertTrue((o["wV"].iloc[:99] == 0).all() and (o["wV"].iloc[99:] == 1.0).all())
        self.assertEqual(int(np.nansum(self.nq["shock"])), 177)

    def test_start_point_prediction(self):
        sp = s9.start_point_report("NQ_1h", 60, "NQ", skips=(1000,), full=self.nq)
        r = sp["runs"][0]
        self.assertEqual(r["agreement_last_tail"], 1.0)
        # the harness's strict T5 count (last disagreeing bar + 1 - skip) exceeds 2H = 120 by design: the later run
        # is in WARMUP for its own 646 bars while the full run is warm (verifier 2026-12-06; card section 1.1)
        self.assertEqual(sp["converge_within"], 120)
        self.assertEqual((r["bars_to_converge"], r["disagreements_in_run_warmup"], r["longest_episode"]), (696, 646, 646))
        self.assertFalse(r["pass_strict"] or r["pass_episode_reading"])
        # ARCH §20.2 R-31: vState and Vol percentile (pi) are history-dependent and gated on the tail agreement only
        self.assertTrue(r["pass_gate"] and r["pi"]["pass_gate"])
        self.assertEqual(r["pi"]["agreement_last_tail"], 1.0)
        self.assertGreater(r["pi"]["bars_to_converge"], sp["converge_within"])

    def test_cli_outputs_and_sidecar(self):
        tmp = tempfile.mkdtemp(prefix="ref_s9_test_")
        try:
            out = os.path.join(tmp, "s9.csv.gz")
            self.assertEqual(s9.main(["--data", "NQ_1h", "--bars", "900", "--skip", "100", "--out", out, "--quiet"]), 0)
            df, meta = rc.read_outputs(out)
            self.assertEqual(list(df.columns), s9.COLUMNS)
            want = s9.compute(rc.load("NQ_1h", bars=900, skip=100), 60, "NQ")
            for col in s9.COLUMNS:
                self.assertTrue(same(df[col], want[col]), col)
            self.assertEqual(meta["inputs"][0]["sha256"], rc.sha256_file(rc.data_path("NQ_1h")))
            self.assertEqual((meta["inputs"][0]["skip"], meta["inputs"][0]["bars"]), (100, 900))
            self.assertEqual(meta["warmup"], s9.WARMUP_BARS)
            self.assertEqual((meta["symbol"], meta["tf_min"], meta["H"]), ("NQ", 60, 60))
            with open(os.path.join(tmp, "s9.summary.json")) as f:
                summ = json.load(f)
            self.assertEqual(summ["rows"], 800)
            self.assertIn("warm_variants", summ)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


# =====================================================================================================
# 3. PineTS
# =====================================================================================================
def run_probe(tmp, data_id, tf, symbol, bars=None, skip=None):
    js = os.path.join(tmp, f"{data_id}.json")
    cmd = [NODE, rc.RUN_PINETS, "--script", PROBE, "--data", rc.data_path(data_id), "--tf", tf, "--symbol", symbol,
           "--out", js, "--quiet"]
    if bars:
        cmd += ["--bars", str(bars)]
    if skip:
        cmd += ["--skip", str(skip)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    if r.returncode != 0:
        raise RuntimeError(f"run_pinets.mjs failed: {r.stderr}")
    d = rc.load(data_id, bars=bars, skip=skip)
    ref = os.path.join(tmp, f"ref_{data_id}.csv.gz")
    rc.write_outputs(s9.compute(d, s9.s6.tf_minutes(tf), symbol), ref,
                     {"input": d.attrs["input"], "warmup": dict(s9.WARMUP_BARS)})
    return js, ref


MAP = [(c, c) for c in s9.COLUMNS if c not in ("time", "volume")]


@unittest.skipUnless(HARNESS_OK and has_data("NQ_1h", "ES_5m", "BTC_1h"), "node, the harness or data not available")
class TestPineTSProbe(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="ref_s9_probe_")
        cls.nq = run_probe(cls.tmp, "NQ_1h", "60", "NQ")
        cls.es = run_probe(cls.tmp, "ES_5m", "5", "ES", bars=8000)
        cls.btc = run_probe(cls.tmp, "BTC_1h", "60", "BTC", bars=8000)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_probe_equals_reference_every_column(self):
        for js, ref in (self.nq, self.es):
            res = cp.compare(js, ref, MAP, exact=s9.EXACT_COLUMNS)
            self.assertTrue(res.ok, res.text())
        # the R-32 engine-bar counter (the probe's O(6) lastSeen form) is na on bars 0-12 and numeric from the first
        # engine bar in both, so it matches from bar 0; the sidecar still compares it from bar 499 so that the
        # pre-R-32 ta.lowest(min(slotN, 5), 500) form (na before 499, equal after it on this data) also passes
        res = cp.compare(self.nq[0], self.nq[1], [("volSlotMin", "volSlotMin")], warmup=0)
        col = res.columns[0]
        self.assertEqual((col.value_mismatch, col.na_mismatch), (0, 0))

    @unittest.skipUnless(E4_OK, "E4 research code not available")
    def test_classify_check_on_the_probe(self):
        for js, _ in (self.nq, self.es, self.btc):
            r = s9.classify_check(js, "pi", "vState")
            self.assertEqual(r["mismatches"], 0, js)
            self.assertGreater(r["compared"], 5000)
            self.assertEqual(r["states_seen"], [-1, 0, 1, 2])

    def test_btc_2012_storage_rounding_divergence(self):
        res = cp.compare(self.btc[0], self.btc[1], MAP, exact=s9.EXACT_COLUMNS)
        bad = {c.column for c in res.columns if not c.ok}
        self.assertEqual(bad, {"dsRatio", "dsX"})                    # PineTS Context.precision on slot means ~0.01
        for c in res.columns:
            if c.column in bad:
                self.assertEqual(c.na_mismatch, 0)
                self.assertLess(c.max_rel, 1e-7)


if __name__ == "__main__":
    unittest.main()
