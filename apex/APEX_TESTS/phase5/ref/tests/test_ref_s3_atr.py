#!/usr/bin/env python3
"""Tests for ref_s3_atr.py (stdlib unittest; the Phase 5 venv has no pytest).

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase5/ref/tests/test_ref_s3_atr.py [-v]

1. Hand-computed fixtures: the ATR family seeds and updates (exact rationals on short lengths), the default
   warm-up bars (A 13, Ā 99, ATR200 199, atrE 13 by ARCH §20.2 R-53), the atrE rules, lvr/u guards, GAP
   strictness and its na and nine-digit rules, integInH windows, tau and timeframe parsing, warm, dataOK, dtMin,
   the PineTS rounding emulation (against node's Math.round when node exists), F-05 asset class / TF group, the
   harness symbol presets (node), and the shared refcommon.git_info porcelain parsing (dirty_ref_paths).
2. Data lab (needs NQ_1h / ES_5m): causality (a prefix run equals the full run's prefix), agreement with the
   research code (E3 e3lib, E4 e4lib, E14 e14ref) within 1e-12 relative from bar 100, the E5 R10.2 roll bars
   (gaps equal E5's quoted values; which ones the 4·ATR rule flags), and the CLI outputs and sidecar.
3. PineTS (needs node + the harness): tests/fixtures/s3_probe.pine, an ARCH-written Pine twin, equals the
   reference on every column (NQ 1h, --bars 900 --skip 150), and on BTC 1h 2012 (--bars 3000) the documented
   PineTS storage-rounding divergence of lvr appears against `lvr` and vanishes against `lvr_p10`.
Groups 2-3 are skipped, with a reason, when a data file, node or the harness is missing.
"""
from __future__ import annotations

import importlib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.dirname(HERE)
sys.path.insert(0, REF)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import compare_pinets as cp  # noqa: E402
import ref_s3_atr as s3  # noqa: E402
import refcommon as rc  # noqa: E402

NAN = float("nan")
NODE = shutil.which("node")
PROBE = os.path.join(HERE, "fixtures", "s3_probe.pine")
EXP = os.path.join(rc.REPO, "apex", "validation", "python", "experiments")
HARNESS_OK = NODE is not None and os.path.isfile(rc.RUN_PINETS) and os.path.isdir(
    os.path.join(os.path.dirname(rc.RUN_PINETS), "node_modules", "pinets"))


def has_data(*ids: str) -> bool:
    return all(os.path.isfile(os.path.join(rc.DATA_DIR, f"{i}.csv.gz")) for i in ids)


def same(a, b) -> bool:
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    return a.shape == b.shape and bool(np.all((a == b) | (np.isnan(a) & np.isnan(b))))


def close(a, b, tol=1e-15) -> bool:
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    ok = (np.isnan(a) & np.isnan(b)) | (np.abs(a - b) <= tol * np.maximum(1.0, np.abs(b)))
    return a.shape == b.shape and bool(np.all(ok))


def rma_fraction(x, n):
    """Wilder RMA in exact rationals: SMA seed of the first n values, then s + (x - s)/n."""
    out, s = [], None
    for i, v in enumerate(x):
        if i < n - 1:
            out.append(None)
            continue
        if i == n - 1:
            s = sum(Fraction(u) for u in x[:n]) / n
        else:
            s = s + (Fraction(v) - s) / n
        out.append(s)
    return out


# =====================================================================================================
# 1. Hand-computed fixtures
# =====================================================================================================
class TestM02Fixtures(unittest.TestCase):
    H = [10.0, 12.0, 11.5, 13.0, 12.5, 14.0, 13.5, 15.0]
    L = [9.0, 10.5, 10.0, 11.0, 11.5, 12.0, 12.5, 13.0]
    C = [9.5, 11.75, 11.0, 12.5, 12.0, 13.75, 13.0, 14.5]

    def test_tr_and_short_lengths_exact(self):
        p = {"atr_len": 3, "slow_len": 5, "floor_len": 4}
        s = s3.m02_series(self.H, self.L, self.C, p)
        trx = [1.0] + [max(h - l, abs(h - pc), abs(l - pc)) for h, l, pc in zip(self.H[1:], self.L[1:], self.C[:-1])]
        self.assertTrue(same(s["tr"], trx))                       # F-01: bar 0 = high - low
        for key, n in (("atr14", 3), ("atr100", 5), ("atr200", 4)):
            want = rma_fraction(trx, n)
            for i, w in enumerate(want):
                if w is None:
                    self.assertTrue(math.isnan(s[key][i]), (key, i))
                else:
                    self.assertAlmostEqual(s[key][i], float(w), delta=1e-14, msg=(key, i))
        # atrE (ARCH §20.2 R-53): A while ATR200 is na (bars 0-2 here; A itself is na on bars 0-1), then the larger
        self.assertTrue(same(s["atrE"][:3], s["atr14"][:3]))
        self.assertTrue(np.all(np.isnan(s["atrE"][:2])) and s["atrE"][2] == s["atr14"][2])
        self.assertTrue(same(s["atrE"][3:], np.maximum(s["atr14"][3:], s["atr200"][3:])))
        # lvr, u: na until Ā (bar 4), then ln(A/Ā) and sqrt(A·Ā)
        self.assertTrue(np.all(np.isnan(s["lvr"][:4])) and np.all(np.isnan(s["uBl"][:4])))
        self.assertTrue(close(s["lvr"][4:], np.log(s["atr14"][4:] / s["atr100"][4:])))
        self.assertTrue(close(s["uBl"][4:], np.sqrt(s["atr14"][4:] * s["atr100"][4:])))

    def test_default_first_valid_bars(self):
        rng = np.random.default_rng(7)
        n = 400
        c = 100 + np.cumsum(rng.normal(0, 1, n))
        h = c + rng.uniform(0.1, 2, n)
        l = c - rng.uniform(0.1, 2, n)
        s = s3.m02_series(h, l, c)
        first = {k: int(np.flatnonzero(~np.isnan(v))[0]) for k, v in s.items()}
        self.assertEqual(first, {"tr": 0, "atr14": 13, "atr100": 99, "atr200": 199, "atrE": 13, "lvr": 99,
                                 "uBl": 99})                     # MATH F-02 / F-03 / F-07; atrE: R-53
        self.assertTrue(same(s["atr14"], rc.atr(h, l, c, 14)))   # the shared layer's ta.atr
        self.assertTrue(same(s["atr100"], rc.rma(rc.tr(h, l, c, True), 100)))

    def test_atre_rules(self):
        """ARCH §20.2 R-53 (MATH F-02): atrE = A while ATR200 is na, else math.max(A, ATR200). The pre-ruling
        reading stays available as atrE_rule "strict" (na until ATR200 exists), and REG NRM-04's literal v2 form
        as "v2_nz" (0 instead of na where A is na)."""
        A = np.array([NAN, NAN, 2.0, 3.0, 1.0, 4.0, NAN])
        F = np.array([NAN, NAN, NAN, NAN, 2.0, 2.0, 2.0])
        self.assertTrue(same(s3.atr_e(A, F), [NAN, NAN, 2.0, 3.0, 2.0, 4.0, NAN]))
        self.assertTrue(same(s3.atr_e(A, F, "strict"), [NAN, NAN, NAN, NAN, 2.0, 4.0, NAN]))
        self.assertTrue(same(s3.atr_e(A, F, "v2_nz"), [0.0, 0.0, 2.0, 3.0, 2.0, 4.0, 2.0]))
        with self.assertRaises(ValueError):
            s3.atr_e(A, F, "max")
        with self.assertRaises(ValueError):
            s3._params({"atrE_rule": "max"})
        self.assertEqual(s3.PARAMS["atrE_rule"], "fallback")
        # on a 400-bar series: fallback = A on bars 0-198, = strict from bar 199; v2_nz = fallback from bar 13
        rng = np.random.default_rng(3)
        c = 100 + np.cumsum(rng.normal(0, 1, 400))
        h, l = c + rng.uniform(0.1, 2, 400), c - rng.uniform(0.1, 2, 400)
        e = {r: s3.m02_series(h, l, c, {"atrE_rule": r}) for r in s3.ATRE_RULES}
        a14 = e["fallback"]["atr14"]
        self.assertTrue(same(e["fallback"]["atrE"][:199], a14[:199]))
        self.assertTrue(same(e["fallback"]["atrE"][199:], e["strict"]["atrE"][199:]))
        self.assertTrue(np.all(np.isnan(e["strict"]["atrE"][:199])))
        self.assertTrue(same(e["v2_nz"]["atrE"][13:], e["fallback"]["atrE"][13:]))
        self.assertTrue(np.all(e["v2_nz"]["atrE"][:13] == 0.0))
        # the sidecar warm-up: atrE is compared from bar 100 like A (200 under the pre-ruling rule)
        self.assertEqual(s3.warmup_map()["atrE"], 100)
        self.assertEqual(s3.warmup_map({"atrE_rule": "strict"})["atrE"], 200)
        self.assertEqual(s3.WARMUP["atrE"], 100)

    def test_lvr_guard(self):
        A = np.array([NAN, 0.0, -1.0, 2.0, 2.0, 3e-10, 3e-10])
        B = np.array([1.0, 1.0, 1.0, 0.0, NAN, 1.0, 2e-10])
        lv = s3.lvr_of(A, B)                                     # tv9: 3e-10 > 0 is false after nine-digit rounding
        self.assertTrue(np.all(np.isnan(lv)))
        raw = s3.lvr_of(A, B, compare="raw")
        self.assertTrue(np.all(np.isnan(raw[:5])))
        self.assertAlmostEqual(raw[5], math.log(3e-10))
        self.assertAlmostEqual(raw[6], math.log(1.5))
        self.assertTrue(np.all(np.isnan(s3.u_of(A, B)[:5])))

    def test_gap_bar(self):
        o = np.array([100.0, 104.0, 103.0, 109.0, 100.0, 100.0])
        c = np.array([100.0, 100.0, 104.0, 105.0, 100.0, 100.0])
        A = np.array([1.0, 1.0, 1.0, 1.0, NAN, 1.0])
        # bar 1: |104-100| = 4 = 4·A[1] -> not strict -> False; bar 2: |103-100| = 3 -> False;
        # bar 3: |109-104| = 5 > 4 -> True; bar 4: |100-105| = 5 > 4 -> True; bar 5: A[1] na -> False
        self.assertEqual(s3.gap_bar(o, c, A).tolist(), [False, False, False, True, True, False])
        # bar 0 has no close[1]: False even with a huge open
        self.assertFalse(s3.gap_bar([1e9, 1.0], [1.0, 1.0], [1.0, 1.0])[0])
        # A[1] == 0: any non-zero gap is a GAP, a zero gap is not
        self.assertEqual(s3.gap_bar([5.0, 5.0, 5.5], [5.0, 5.0, 5.0], [0.0, 0.0, 0.0]).tolist(), [False, False, True])
        # nine-digit operator rounding: a gap 3e-10 above 4·A[1] is equal under TradingView's rule, larger raw
        o2 = np.array([0.0, 4.0 + 3e-10])
        c2 = np.array([0.0, 0.0])
        A2 = np.array([1.0, 1.0])
        self.assertFalse(s3.gap_bar(o2, c2, A2, compare="tv9")[1])
        self.assertTrue(s3.gap_bar(o2, c2, A2, compare="raw")[1])

    def test_integ_in_h(self):
        f = np.array([0, 0, 1, 0, 0, 0, 1, 0], dtype=bool)
        self.assertEqual(s3.integ_in_h(f, 1).tolist(), f.tolist())
        self.assertEqual(s3.integ_in_h(f, 3).astype(int).tolist(), [0, 0, 1, 1, 1, 0, 1, 1])
        with self.assertRaises(ValueError):
            s3.integ_in_h(f, 0)

    def test_tf_and_tau(self):
        self.assertEqual(s3.tf_ms_of("60"), 3_600_000)
        self.assertEqual(s3.tf_ms_of(5), 300_000)
        self.assertEqual(s3.tf_ms_of("1h"), 3_600_000)
        self.assertEqual(s3.tf_ms_of("5m"), 300_000)
        self.assertEqual(s3.tf_ms_of("D"), 86_400_000)
        self.assertEqual(s3.tf_ms_of("W"), 604_800_000)
        self.assertEqual(s3.tf_ms_of("M"), 2_628_003_000)      # REF timeframe.in_seconds remark
        self.assertEqual(s3.tf_ms_of("30S"), 30_000)
        with self.assertRaises(ValueError):
            s3.tf_ms_of("1y")
        t = np.array([0, 3_599_999, 3_600_000, 1_764_000_000_000], dtype=np.int64)
        self.assertEqual(s3.tau(t, 3_600_000).tolist(), [0, 0, 1, 490_000])

    def test_warm_dataok_dtmin(self):
        w = s3.warm_flag(600)
        self.assertFalse(w[512])
        self.assertTrue(w[513])
        self.assertEqual(int(w.sum()), 600 - 513)
        o = np.array([1.0, NAN, 1.0, 1.0, 1.0])
        A = np.array([NAN, 1.0, 1.0, 0.0, 1e-12])
        ok = s3.data_ok(o, o * 0 + 1, o * 0 + 1, np.ones(5), np.arange(5) * 60_000, A)
        self.assertEqual(ok.tolist(), [False, False, True, False, False])
        alt = s3.data_ok(o, o * 0 + 1, o * 0 + 1, np.ones(5), np.arange(5) * 60_000, A, require_positive=False)
        self.assertEqual(alt.tolist(), [False, False, True, True, True])
        d = s3.dt_min(np.array([0, 3_600_000, 7_200_000, 180_000_000], dtype=np.int64))
        self.assertTrue(math.isnan(d[0]))
        self.assertEqual(d[1:].tolist(), [60.0, 60.0, 2880.0])

    def test_pinets_p10(self):
        x = np.array([1.23456789012345, -1.23456789012345, 1e6, NAN, 0.0, 2e-11, -2e-11, 6e-11])
        y = s3.pinets_p10(x)
        self.assertEqual(y[0], 1.2345678901)
        self.assertEqual(y[1], -1.2345678901)
        self.assertEqual(y[2], 1e6)                               # |x|·1e10 >= 2^53: unchanged
        self.assertTrue(math.isnan(y[3]))
        self.assertEqual(y[4:7].tolist(), [0.0, 0.0, 0.0])
        self.assertEqual(y[7], 1e-10)

    @unittest.skipUnless(NODE, "node not available")
    def test_pinets_p10_against_javascript(self):
        rng = np.random.default_rng(11)
        x = np.concatenate([rng.normal(0, 1, 300) * 10.0 ** rng.integers(-11, 6, 300),
                            (np.arange(-50, 50) + 0.5) * 1e-10, [123456.78901234565, -0.00000000015]])
        js = ("const xs = JSON.parse(require('fs').readFileSync(0, 'utf8'));"
              "const p = v => (!(Math.abs(v) * 1e10 < 2 ** 53) ? v : Math.round(v * 1e10) / 1e10);"
              "process.stdout.write(JSON.stringify(xs.map(p)));")
        r = subprocess.run([NODE, "-e", js], input=json.dumps(x.tolist()), capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(same(s3.pinets_p10(x), json.loads(r.stdout)))

    def test_asset_class_tf_group_tick_value(self):
        for root in ("ES", "MES", "NQ", "MNQ", "YM", "MYM", "RTY", "M2K"):
            self.assertEqual(s3.asset_class(root, "futures"), "EQIDX")
        self.assertEqual(s3.asset_class("CL", "futures"), "ENERGY")
        self.assertEqual(s3.asset_class("MGC", "futures"), "METALS")
        self.assertEqual(s3.asset_class("BTCUSDT", "crypto"), "CRYPTO")
        self.assertEqual(s3.asset_class("EURUSD", "forex"), "OTHER")
        # MATH F-05 / ARCH §8.2 (ARCH §20.2 R-22): the root sets apply only to futures
        self.assertEqual(s3.asset_class("CL", "stock"), "OTHER")
        self.assertEqual(s3.asset_class("ES", "index"), "OTHER")
        self.assertEqual(s3.tf_group(900), "<=15m")
        self.assertEqual(s3.tf_group(901), ">15m")
        c = s3.symbol_constants("NQ", 3_600_000)
        self.assertEqual((c["tickVal"], c["assetClass"], c["tfGroup"]), (5.0, "EQIDX", ">15m"))
        c = s3.symbol_constants("ES", 300_000)
        self.assertEqual((c["tickVal"], c["assetClass"], c["tfGroup"]), (12.5, "EQIDX", "<=15m"))
        c = s3.symbol_constants("BTC", 3_600_000)
        self.assertEqual((c["tickVal"], c["assetClass"]), (0.01, "CRYPTO"))
        self.assertIsNone(s3.symbol_constants(None, 60_000)["preset"])

    @unittest.skipUnless(HARNESS_OK, "node or the PineTS harness not available")
    def test_presets_match_harness(self):
        js = ("import(process.argv[1]).then(m => { const o = {}; for (const [k, v] of Object.entries(m.SYMBOL_PRESETS))"
              " o[k] = {root: v.root, type: v.type, mintick: v.mintick, pointvalue: v.pointvalue};"
              " process.stdout.write(JSON.stringify(o)); })")
        url = "file://" + rc.RUN_PINETS
        r = subprocess.run([NODE, "-e", js, url], capture_output=True, text=True, timeout=120,
                           cwd=os.path.dirname(rc.RUN_PINETS))
        self.assertEqual(r.returncode, 0, r.stderr)
        harness = json.loads(r.stdout)
        for k, v in s3.PRESETS.items():
            self.assertIn(k, harness)
            self.assertEqual(harness[k], v, k)

    def test_refcommon_git_info_porcelain(self):
        """Shared provenance fix (2026-12-06): `git status --porcelain` lines are "XY PATH" with X a space for an
        unstaged change, so the output must not be stripped before slicing (the S4 verifier saw "pex/...")."""
        self.assertEqual(rc.porcelain_paths(" M apex/a.py\n?? apex/b c.py\nA  apex/d.py\n"),
                         ["apex/a.py", "apex/b c.py", "apex/d.py"])
        self.assertEqual(rc.porcelain_paths(""), [])
        self.assertEqual(rc.porcelain_paths(None), [])
        g = rc.git_info()
        if g["head"] is None:
            self.skipTest("not a git checkout")
        rel = os.path.relpath(REF, rc.REPO).replace(os.sep, "/") + "/"
        for path in g["dirty_ref_paths"]:
            self.assertTrue(path.strip('"').startswith(rel), path)

    def test_params_validation(self):
        with self.assertRaises(ValueError):
            s3.compute(pd.DataFrame({"time": [0], "open": [1.0], "high": [1.0], "low": [1.0], "close": [1.0]}),
                       60_000, {"no_such": 1})
        with self.assertRaises(ValueError):
            s3._params({"gap_compare": "exact"})


# =====================================================================================================
# 2. Data lab
# =====================================================================================================
@unittest.skipUnless(has_data("NQ_1h"), "data lab file NQ_1h.csv.gz not available")
class TestDataLab(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df = rc.load("NQ_1h")
        cls.out = s3.compute(cls.df, 3_600_000)

    def test_causal_prefix(self):
        d = rc.load("NQ_1h", bars=3000)
        o = s3.compute(d, 3_600_000)
        for col in o.columns:
            self.assertTrue(same(o[col].to_numpy(dtype=float), self.out[col].to_numpy(dtype=float)[:3000]), col)

    def test_skip_restarts_the_series(self):
        d = rc.load("NQ_1h", bars=900, skip=150)
        o = s3.compute(d, 3_600_000)
        self.assertEqual(int(np.flatnonzero(~np.isnan(o["atr14"].to_numpy()))[0]), 13)
        self.assertEqual(float(o["tr"].iat[0]), float(d["high"].iat[0] - d["low"].iat[0]))
        self.assertFalse(same(o["atr14"].to_numpy()[200:], self.out["atr14"].to_numpy()[350:900]))

    def test_research_code_agreement(self):
        """E3 e3lib, E4 e4lib and E14 e14ref compute the same A, Ā, lvr within 1e-12 relative from bar 100."""
        h, l, c = (self.df[k].to_numpy() for k in ("high", "low", "close"))
        got = {"atr14": self.out["atr14"].to_numpy(), "atr100": self.out["atr100"].to_numpy(),
               "lvr": self.out["lvr"].to_numpy()}
        checked = 0
        for sub, mod in (("E3_dol_hypotheses", "e3lib"), ("E4_regime_calibration", "e4lib"),
                         ("E14_pine_prototypes", "e14ref")):
            d = os.path.join(EXP, sub)
            if not os.path.isfile(os.path.join(d, mod + ".py")):
                continue
            if mod == "e4lib" and not os.path.isdir(os.path.join(d, "out")):
                continue                                          # e4lib creates out/ at import; never create it here
            sys.path.insert(0, d)
            try:
                m = importlib.import_module(mod)
            finally:
                sys.path.remove(d)
            if mod == "e3lib":
                tr = m.true_range(h, l, c)
                a14, a100 = m.rma(tr, 14), m.rma(tr, 100)
            elif mod == "e4lib":
                a14 = m.atr(h, l, c, 14)
                a100 = m.rma(m.true_range(h, l, c), 100)
            else:
                a14, a100 = m.atr(h, l, c, 14), None
            for key, v in (("atr14", a14), ("atr100", a100)):
                if v is None:
                    continue
                self.assertTrue(close(v[100:], got[key][100:], 1e-12), (mod, key))
                self.assertEqual(int(np.flatnonzero(~np.isnan(v))[0]), int(np.flatnonzero(~np.isnan(got[key]))[0]),
                                 (mod, key, "first valid bar"))
            if a100 is not None:
                self.assertTrue(close(np.log(a14 / a100)[100:], got["lvr"][100:], 1e-12), (mod, "lvr"))
            checked += 1
        self.assertGreaterEqual(checked, 2, "fewer than two research implementations found")

    def test_nq_roll_report(self):
        rep = s3.roll_report(self.df, self.out, "NQ")
        rolls = [r for r in rep if r["kind"] == "roll"]
        self.assertEqual(len(rolls), 4)
        for r in rolls:
            self.assertTrue(r["in_selection"] and r["exact_time"], r)
            self.assertEqual(r["gap"], r["e5_gap_1h"], r)            # E5 §1.3: +236.0, +247.25, +260.75, +164.75
        # the 4·A[1] rule flags only the September switch on NQ 1h (ratios 3.24, 4.43, 2.71, 1.50)
        self.assertEqual([r["gapBar"] for r in rolls], [False, True, False, False])
        self.assertEqual([round(r["ratio_gap_to_atr14_prev"], 2) for r in rolls], [3.24, 4.43, 2.71, 1.5])
        self.assertEqual(int(self.out["gapBar"].sum()), 3)

    @unittest.skipUnless(has_data("ES_5m"), "ES_5m.csv.gz not available")
    def test_es5_roll_in_last_8000(self):
        n = rc.load("ES_5m", bars=1).attrs["input"]["rows_in_file"]
        d = rc.load("ES_5m", skip=n - 8000)
        o = s3.compute(d, 300_000)
        rep = [r for r in s3.roll_report(d, o, "ES") if r.get("in_selection")]
        self.assertEqual([r["listed_time"] for r in rep], ["2026-03-15T22:00:00Z"])
        self.assertEqual(rep[0]["gap"], 34.5)                         # = E5's 1h value: same last trade, same open
        self.assertTrue(rep[0]["gapBar"])

    def test_roll_table(self):
        tmp = tempfile.mkdtemp(prefix="ref_s3_rolls_")
        try:
            ref = os.path.join(tmp, "nq.csv.gz")
            self.assertEqual(s3.main(["--data", "NQ_1h", "--out", ref, "--quiet"]), 0)
            inp = self.df.attrs["input"]
            gap = self.out["gapBar"].astype(int).tolist()
            pj = {"meta": {"data_sha256": inp["sha256"], "skip": 0}, "times": self.out["time"].tolist(),
                  "plots": {"GAP flag [L3]": gap, "ATR14 [L2]": [None if v != v else v for v in self.out["atr14"]]}}
            res = s3.roll_table(pj, ref)
            self.assertTrue(res["ok"])
            self.assertEqual([r["bar"] for r in res["rows"]], [1242, 2613, 4309, 5747])
            self.assertIn("| roll | 2025-09-01T00:00:00Z | 2613 | +247.25 |", res["markdown"])
            bad = dict(pj, plots=dict(pj["plots"], **{"GAP flag [L3]": [1 - g if i == 2613 else g
                                                                         for i, g in enumerate(gap)]}))
            res = s3.roll_table(bad, ref)
            self.assertFalse(res["ok"])
            self.assertEqual([r["agree"] for r in res["rows"]], [True, False, True, True])
            with self.assertRaises(ValueError):
                s3.roll_table(dict(pj, meta={"data_sha256": "x", "skip": 0}), ref)
            with self.assertRaises(ValueError):
                s3.roll_table(pj, ref, gap_title="no such plot")
            pjf = os.path.join(tmp, "p.json")
            with open(pjf, "w") as f:
                json.dump(bad, f)
            self.assertEqual(s3.main(["rolls", "--pinets", pjf, "--ref", ref]), 1)
            with open(pjf, "w") as f:
                json.dump(pj, f)
            self.assertEqual(s3.main(["rolls", "--pinets", pjf, "--ref", ref, "--report", os.path.join(tmp, "r.md")]), 0)
            self.assertTrue(os.path.isfile(os.path.join(tmp, "r.md")))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_cli_outputs_and_sidecar(self):
        tmp = tempfile.mkdtemp(prefix="ref_s3_test_")
        try:
            out = os.path.join(tmp, "s3.csv.gz")
            self.assertEqual(s3.main(["--data", "NQ_1h", "--bars", "900", "--skip", "150", "--out", out, "--quiet"]), 0)
            df, meta = rc.read_outputs(out)
            self.assertEqual(list(df.columns), ["time"] + s3.COLUMNS)
            d = rc.load("NQ_1h", bars=900, skip=150)
            want = s3.compute(d, 3_600_000)
            for col in s3.COLUMNS:
                self.assertTrue(same(df[col].to_numpy(dtype=float), want[col].to_numpy(dtype=float)), col)
            self.assertEqual(meta["inputs"][0]["sha256"], rc.sha256_file(rc.data_path("NQ_1h")))
            self.assertEqual((meta["inputs"][0]["skip"], meta["inputs"][0]["bars"]), (150, 900))
            self.assertEqual(meta["warmup"]["atr14"], 100)
            self.assertEqual(meta["gated_columns"], ["atr14", "atr100", "lvr"])
            self.assertEqual((meta["symbol"], meta["tf_ms"], meta["constants"]["tickVal"]), ("NQ", 3_600_000, 5.0))
            with open(os.path.join(tmp, "s3.summary.json")) as f:
                summ = json.load(f)
            self.assertEqual(summ["rows"], 750)                       # --bars is an END index: rows 150..899
            # --last N == --skip rows - N
            out2 = os.path.join(tmp, "last.csv.gz")
            self.assertEqual(s3.main(["--data", "NQ_1h", "--last", "500", "--out", out2, "--quiet"]), 0)
            _, meta2 = rc.read_outputs(out2)
            self.assertEqual(meta2["inputs"][0]["skip"], meta2["inputs"][0]["rows_in_file"] - 500)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


# =====================================================================================================
# 3. PineTS
# =====================================================================================================
MAP = [("ATR14 [L2]", "atr14"), ("ATR100 [L2]", "atr100"), ("lvr [L2]", "lvr"), ("GAP flag [L3]", "gapBar"),
       ("TR [L2]", "tr"), ("ATR200 [L2]", "atr200"), ("atrE [L2]", "atrE"), ("u [L2]", "uBl"), ("tau [L2]", "tau"),
       ("warm [L2]", "warm"), ("dataOK [L2]", "dataOK"), ("dtMin [L2]", "dtMin")]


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
    rc.write_outputs(s3.compute(d, s3.tf_ms_of(tf)), ref, {"input": d.attrs["input"], "warmup": dict(s3.WARMUP)})
    return js, ref


@unittest.skipUnless(HARNESS_OK and has_data("NQ_1h", "BTC_1h"), "node, the harness or NQ_1h/BTC_1h not available")
class TestPineTSProbe(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="ref_s3_probe_")
        cls.nq = run_probe(cls.tmp, "NQ_1h", "60", "NQ", bars=900, skip=150)
        cls.btc = run_probe(cls.tmp, "BTC_1h", "60", "BTC", bars=3000)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_probe_equals_reference_every_column(self):
        res = cp.compare(self.nq[0], self.nq[1], MAP, exact=s3.EXACT)
        self.assertTrue(res.ok, res.text())
        # the gate as the card states it, and the na pattern from bar 0
        self.assertTrue(cp.compare(self.nq[0], self.nq[1], MAP[:3], warmup=100).ok)
        self.assertTrue(cp.compare(self.nq[0], self.nq[1], MAP[:3], warmup=0).ok)

    def test_btc_2012_storage_rounding_divergence(self):
        res = cp.compare(self.btc[0], self.btc[1], MAP[:3], warmup=100)
        cols = {c.column: c for c in res.columns}
        self.assertTrue(cols["atr14"].ok and cols["atr100"].ok)
        self.assertGreater(cols["lvr"].value_mismatch, 100)          # named PineTS divergence (Context.precision)
        self.assertEqual(cols["lvr"].na_mismatch, 0)
        self.assertLess(cols["lvr"].max_abs, 1e-7)
        alt = cp.compare(self.btc[0], self.btc[1], [("lvr [L2]", "lvr_p10"), ("GAP flag [L3]", "gapBar_p10")],
                         warmup=0, exact=["gapBar_p10"])
        self.assertTrue(alt.ok, alt.text())
        self.assertTrue(cp.compare(self.btc[0], self.btc[1], MAP[3:], exact=s3.EXACT).ok)


if __name__ == "__main__":
    unittest.main()
