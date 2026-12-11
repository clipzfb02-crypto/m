#!/usr/bin/env python3
"""Tests for refcommon.py and compare_pinets.py (stdlib unittest; the Phase 5 venv has no pytest).

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase5/ref/tests/test_refcommon.py [-v]

1. Hand-computed fixtures for tr, atr, rma, sma, highest, lowest, percentrank and the na/comparison helpers.
2. The loader on synthetic files with every quirk run_pinets.mjs handles (BOM, CRLF, spaces, epoch seconds, empty
   cells, duplicates, unsorted rows, JavaScript Number() forms, ISO times, JSON files) and the --bars/--skip
   selection; then the same files through the harness's own code (tests/fixtures/dump_bars.mjs; needs node).
3. write_outputs/read_outputs: exact float round trip, deterministic bytes, sidecar fields.
4. compare_pinets on a synthetic PineTS JSON: a match, a value mismatch, an na mismatch, alignment, warm-up,
   tolerance floor, exact columns, provenance checks, the CLI exit codes and the Markdown report.
5. Integration (needs node + the data lab file NQ_1h): tests/fixtures/ta_probe.pine run by run_pinets.mjs; every
   documented ta.* plot equals refcommon within the §1.2 tolerance, and each docs-vs-PineTS divergence appears
   exactly where the docstrings say (and vanishes under the PineTS-rule alternative).
Groups 2b and 5 are skipped, with a reason, when node, the harness or the data file is missing.
"""
from __future__ import annotations

import gzip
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
import refcommon as rc  # noqa: E402

NAN = float("nan")
NODE = shutil.which("node")
DUMP = os.path.join(HERE, "fixtures", "dump_bars.mjs")
PROBE = os.path.join(HERE, "fixtures", "ta_probe.pine")
NQ1H = os.path.join(rc.DATA_DIR, "NQ_1h.csv.gz")
HARNESS_OK = NODE is not None and os.path.isfile(rc.RUN_PINETS) and os.path.isdir(
    os.path.join(os.path.dirname(rc.RUN_PINETS), "node_modules", "pinets"))


def same(a, b) -> bool:
    """Element-wise equality with NaN == NaN, exact (bitwise up to -0.0 == 0.0)."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    return a.shape == b.shape and bool(np.all((a == b) | (np.isnan(a) & np.isnan(b))))


def close(a, b, tol=1e-15) -> bool:
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    ok = (np.isnan(a) & np.isnan(b)) | (np.abs(a - b) <= tol * np.maximum(1.0, np.abs(b)))
    return a.shape == b.shape and bool(np.all(ok))


# ===================================================================================================== 1
class TestHandComputed(unittest.TestCase):
    # bars (high, low, close); bar 4 gaps down below bar 3's close
    H = [10, 12, 11.5, 13, 10]
    L = [8, 9, 10.5, 12.5, 9]
    C = [9, 11, 11, 13, 9.5]

    def test_tr(self):
        # bar1 max(3, |12-9|, |9-9|) = 3; bar2 max(1, .5, .5) = 1; bar3 max(.5, |13-11|, |12.5-11|) = 2;
        # bar4 max(1, |10-13|, |9-13|) = 4 (gap); bar0: handle_na -> high - low = 2, else na
        self.assertTrue(same(rc.tr(self.H, self.L, self.C, handle_na=True), [2, 3, 1, 2, 4]))
        self.assertTrue(same(rc.tr(self.H, self.L, self.C), [NAN, 3, 1, 2, 4]))
        # na high -> na (math.max propagates na); na previous close mid-series -> high - low with handle_na
        # (bar 1: 6 - 1 = 5; bar 2: max(1, |5 - 2|, |4 - 2|) = 3)
        self.assertTrue(same(rc.tr([10, NAN, 5], [8, 1, 4], [9, 2, 4.5], handle_na=True), [2, NAN, 3]))
        self.assertTrue(same(rc.tr([10, 6, 5], [8, 1, 4], [NAN, 2, 4.5], handle_na=True), [2, 5, 3]))
        self.assertTrue(same(rc.tr([10, 6, 5], [8, 1, 4], [NAN, 2, 4.5]), [NAN, NAN, 3]))

    def test_rma_exact_fractions(self):
        # seed = SMA of the first 3 = 2; then x/3 + 2/3 * prev: 8/3, 31/9, 116/27
        got = rc.rma([1, 2, 3, 4, 5, 6], 3)
        want = [NAN, NAN, 2, float(Fraction(8, 3)), float(Fraction(31, 9)), float(Fraction(116, 27))]
        self.assertTrue(close(got, want), got)

    def test_rma_na_rules(self):
        # leading na: the seed is the mean of the first `length` NON-NA values
        self.assertTrue(same(rc.rma([NAN, NAN, 1, 2, 3, 4], 2), [NAN, NAN, NAN, 1.5, 2.25, 3.125]))
        # na before the seed completes: skipped, the count continues
        self.assertTrue(same(rc.rma([1, NAN, 3, 5], 2), [NAN, NAN, 2, 3.5]))
        # na after the seed: state unchanged; output na (default) or the previous value (E4's 'hold')
        self.assertTrue(same(rc.rma([1, 2, NAN, 3], 2), [NAN, 1.5, NAN, 2.25]))
        self.assertTrue(same(rc.rma([1, 2, NAN, 3], 2, na_bar="hold"), [NAN, 1.5, 1.5, 2.25]))
        self.assertTrue(same(rc.rma([5.0], 1), [5.0]))
        with self.assertRaises(ValueError):
            rc.rma([1, 2], 0)

    def test_atr(self):
        tr = [2, 3, 1, 2, 4]
        # length 2: seed (2+3)/2 = 2.5; .5*1 + .5*2.5 = 1.75; .5*2 + .5*1.75 = 1.875; .5*4 + .5*1.875 = 2.9375
        self.assertTrue(same(rc.atr(self.H, self.L, self.C, 2), [NAN, 2.5, 1.75, 1.875, 2.9375]))
        # length 3: seed (2+3+1)/3 = 2; 2/3 + 4/3 = 2; 4/3 + 4/3 = 8/3
        self.assertTrue(close(rc.atr(self.H, self.L, self.C, 3), [NAN, NAN, 2, 2, float(Fraction(8, 3))]))
        self.assertTrue(same(rc.atr(self.H, self.L, self.C, 2), rc.rma(tr, 2)))
        # MATHEMATICS F-02: first valid ATR14 at bar 13, ATR100 at bar 99
        rng = np.random.default_rng(7)
        c = 100 + np.cumsum(rng.normal(size=300))
        h, l = c + rng.uniform(0, 1, 300), c - rng.uniform(0, 1, 300)
        a14, a100 = rc.atr(h, l, c, 14), rc.rma(rc.tr(h, l, c, True), 100)
        self.assertEqual(int(np.flatnonzero(~np.isnan(a14))[0]), 13)
        self.assertEqual(int(np.flatnonzero(~np.isnan(a100))[0]), 99)

    def test_sma(self):
        self.assertTrue(same(rc.sma([1, 2, 3, 4], 2), [NAN, 1.5, 2.5, 3.5]))
        # na bar: 'hold' keeps the unchanged window's mean (default), 'na' gives na
        self.assertTrue(same(rc.sma([1, 2, NAN, 4], 2), [NAN, 1.5, 1.5, 3]))
        self.assertTrue(same(rc.sma([1, 2, NAN, 4], 2, na_bar="na"), [NAN, 1.5, NAN, 3]))
        # the window is the last `length` NON-NA values; na until `length` of them exist
        self.assertTrue(same(rc.sma([NAN, 1, NAN, 3, 5], 2), [NAN, NAN, NAN, 2, 4]))

    def test_highest_lowest(self):
        x = [1, 5, 3, 4, 2]
        # the current bar is in the window; na before bar_index length - 1
        self.assertTrue(same(rc.highest(x, 3), [NAN, NAN, 5, 5, 4]))
        self.assertTrue(same(rc.lowest(x, 3), [NAN, NAN, 1, 3, 2]))
        self.assertTrue(same(rc.highest(x, 1), x))
        y = [9, NAN, 1, NAN, 2]
        # default 'nonna': the last 2 non-na values (bar 3: {9, 1}; bar 4: {1, 2})
        self.assertTrue(same(rc.highest(y, 2), [NAN, 9, 9, 9, 2]))
        self.assertTrue(same(rc.lowest(y, 2), [NAN, 9, 1, 1, 1]))
        # 'bars': the last 2 bars, na skipped
        self.assertTrue(same(rc.highest(y, 2, window="bars"), [NAN, 9, 1, 1, 2]))
        self.assertTrue(same(rc.lowest(y, 2, window="bars"), [NAN, 9, 1, 1, 2]))
        # no non-na value yet -> na
        self.assertTrue(same(rc.highest([NAN, NAN, NAN, 5], 2), [NAN, NAN, NAN, 5]))
        self.assertTrue(same(rc.highest([NAN, NAN, NAN, 5], 2, window="bars"), [NAN, NAN, NAN, 5]))

    def test_percentrank(self):
        x = [1, 3, 2, 5, 4, 4, 0]
        # bar3: {1,3,2} <= 5 -> 3/3; bar4: {3,2,5} <= 4 -> 2/3; bar5: {2,5,4} <= 4 -> 2/3 (ties count); bar6: 0/3
        want = [NAN, NAN, NAN, 100.0, 200 / 3, 200 / 3, 0.0]
        self.assertTrue(same(rc.percentrank(x, 3), want))
        self.assertTrue(same(rc.percentrank([2, 2, 2, 2], 3), [NAN, NAN, NAN, 100.0]))
        # 100*k/L in one rounding: k = 7 of L = 100 gives exactly 7.0; (k/L)*100 gives 7.000000000000001
        z = np.r_[np.arange(100.0), 6.0]
        self.assertEqual(rc.percentrank(z, 100)[-1], 7.0)
        self.assertNotEqual((7 / 100) * 100, 7.0)
        z = np.r_[np.arange(500.0), 74.0]                    # Hys-B's 15 threshold at length 500: k = 75
        self.assertEqual(rc.percentrank(z, 500)[-1], 15.0)
        # chunking does not change values
        rng = np.random.default_rng(1)
        r = rng.normal(size=2000)
        self.assertTrue(same(rc.percentrank(r, 50), rc.percentrank(r, 50, chunk=37)))

    def test_percentrank_na_rules(self):
        y = [1, NAN, 2, 3, 4]
        # docs: any na among the current or previous `length` values -> na
        self.assertTrue(same(rc.percentrank(y, 2), [NAN, NAN, NAN, NAN, 100.0]))
        # PineTS 0.13.1: na compares false (not counted), still divided by length
        self.assertTrue(same(rc.percentrank(y, 2, na_rule="pinets"), [NAN, NAN, 50.0, 50.0, 100.0]))
        self.assertTrue(same(rc.percentrank([1, 2, NAN], 2), [NAN, NAN, NAN]))
        self.assertTrue(same(rc.percentrank([1, 2, NAN], 2, na_rule="pinets"), [NAN, NAN, 0.0]))
        # optional nine-digit comparison: 1 + 4e-10 rounds to 1, so it counts as <= 1
        w = [1.0000000004, 1.0]
        self.assertTrue(same(rc.percentrank(w, 1), [NAN, 0.0]))
        self.assertTrue(same(rc.percentrank(w, 1, round9_compare=True), [NAN, 100.0]))

    def test_na_helpers(self):
        self.assertTrue(same(rc.nz([NAN, 2.0], 5), [5, 2]))
        self.assertTrue(same(rc.nz([NAN, 2.0]), [0, 2]))
        self.assertTrue(same(rc.fixnan([NAN, 1, NAN, NAN, 3, NAN]), [NAN, 1, 1, 1, 3, 3]))
        self.assertTrue(same(rc.shift([1, 2, 3], 1), [NAN, 1, 2]))
        self.assertTrue(same(rc.shift([1, 2, 3], 0), [1, 2, 3]))
        self.assertTrue(same(rc.shift([1, 2, 3], 5), [NAN, NAN, NAN]))
        self.assertTrue(same(rc.pine_max([1, NAN, 3], [2, 2, 2]), [2, NAN, 3]))
        self.assertTrue(same(rc.pine_min([1, NAN, 3], [2, 2, 2], 0.5), [0.5, NAN, 0.5]))
        self.assertTrue(list(rc.na([1, NAN])) == [False, True])

    def test_cmp9(self):
        self.assertFalse(0.1 + 0.2 == 0.3)
        self.assertTrue(rc.cmp9([0.1 + 0.2], "==", [0.3])[0])
        self.assertFalse(rc.cmp9([1.0000000004], ">", [1.0])[0])
        self.assertTrue(rc.cmp9([1.000000001], ">", [1.0])[0])
        # na compares false, for != as well
        self.assertEqual(list(rc.cmp9([NAN, 1.0, 1.0], "!=", [1.0, NAN, 2.0])), [False, False, True])
        big = 1e10 + 0.123456789123
        self.assertEqual(float(rc.round9(big)), big)


# ===================================================================================================== 2
QUIRKS_CSV = (
    "﻿Time , Open,High,Low,Close,Volume\r\n"
    "1742576400000, 1.5 ,2,1,1.75,10\r\n"            # spaces around a number
    "1742572800,3,4,2,3.5,\r\n"                      # epoch SECONDS; empty volume -> NaN
    "1742580000000,5,6,4,5.5,20\r\n"
    "1742580000000,7,8,6,7.5,30\r\n"                 # duplicate time: the last row wins
    "1742583600000,,9,8,8.5,40\r\n"                  # empty open -> Number('') = 0
    "1742587200000,9,10,8,abc,50\r\n"                # close not finite -> row dropped
    "1742590800000,1e1,0x10,Infinity,10.25,  \r\n"   # exponent, hex, Infinity, blank volume -> NaN
    "1742594400000,1_0,inf,nan,11,60\r\n"            # Python-only forms -> NaN in JavaScript
    "1742598000000,12,13,11,12.5\r\n"                # missing volume field -> NaN
    "1742569200000,0.1,0.2,0.05,0.15,5\r\n"          # out of order (earliest)
    "\r\n\r\n")
QUIRKS_WANT = [  # sorted by time, duplicate resolved, 'abc' row dropped
    (1742569200000, 0.1, 0.2, 0.05, 0.15, 5),
    (1742572800000, 3, 4, 2, 3.5, NAN),
    (1742576400000, 1.5, 2, 1, 1.75, 10),
    (1742580000000, 7, 8, 6, 7.5, 30),
    (1742583600000, 0, 9, 8, 8.5, 40),
    (1742590800000, 10, 16, math.inf, 10.25, NAN),
    (1742594400000, NAN, NAN, NAN, 11, 60),
    (1742598000000, 12, 13, 11, 12.5, NAN),
]
ISO_CSV = (
    "datetime,open,high,low,close,volume\n"
    "2025-03-21 17:00:00,1,2,0.5,1.5,1\n"          # no zone: ' ' -> 'T' + 'Z'
    "2025-03-21T18:00:00Z,2,3,1.5,2.5,2\n"
    "2025-03-21T20:00:00+01:00,3,4,2.5,3.5,3\n"    # = 19:00Z
    "2025-03-21T20:00:00.250Z,4,5,3.5,4.5,4\n"
    "2025-03-22,5,6,4.5,5.5,5\n"                   # date only -> midnight UTC
    "2025-03-21T24:00:00Z,6,7,5.5,6.5,6\n"         # = 2025-03-22T00:00Z: duplicate, this later row wins
    "2025-03-21T17:00:60Z,7,8,6.5,7.5,7\n"         # invalid second -> NaN -> dropped
    "2025-03-21T21:00:00-0530,8,9,7.5,8.5,8\n")    # = 2025-03-22T02:30Z
ISO_WANT_T = [1742576400000, 1742580000000, 1742583600000, 1742587200250, 1742601600000, 1742610600000]
ISO_WANT_OPEN = [1, 2, 3, 4, 6, 8]
JSON_ROWS = [
    {"openTime": 1742576400000, "open": "1.5", "high": 2, "low": None, "close": 1.75, "volume": ""},
    {"openTime": "1742580000000", "open": 3, "high": 4, "low": 2, "close": 3.5},
    {"open": 1, "high": 1, "low": 1, "close": 1},                                   # no openTime -> dropped
    {"openTime": 1742583600000, "open": True, "high": " 7 ", "low": "0x10", "close": "8", "volume": None},
]
JSON_WANT = [(1742576400000, 1.5, 2, 0, 1.75, NAN), (1742580000000, 3, 4, 2, 3.5, NAN),
             (1742583600000, 1, 7, 16, 8, NAN)]
SELECTIONS = [(None, None), (5, None), (None, 2), (6, 2), (0, None), (None, 0), (-2, None), (None, -3), (7, 7)]


def _rows(df):
    return [tuple(r) for r in df[["time", "open", "high", "low", "close", "volume"]].itertuples(index=False)]


class TestLoader(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="refcommon_test_")
        cls.quirks = os.path.join(cls.tmp, "quirks.csv")
        with open(cls.quirks, "w", newline="") as f:
            f.write(QUIRKS_CSV)
        cls.quirks_gz = os.path.join(cls.tmp, "quirks.csv.gz")
        with gzip.open(cls.quirks_gz, "wt", newline="") as f:
            f.write(QUIRKS_CSV)
        cls.iso = os.path.join(cls.tmp, "iso.csv")
        with open(cls.iso, "w") as f:
            f.write(ISO_CSV)
        cls.js = os.path.join(cls.tmp, "rows.json")
        with open(cls.js, "w") as f:
            json.dump(JSON_ROWS, f)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def assertRows(self, got, want):
        self.assertEqual(len(got), len(want), (got, want))
        for g, w in zip(got, want):
            self.assertTrue(same(g, w), (g, w))

    def test_quirks(self):
        for p in (self.quirks, self.quirks_gz):
            df = rc.load(p)
            self.assertRows(_rows(df), QUIRKS_WANT)
            self.assertEqual(df["time"].dtype, np.int64)
            self.assertEqual(list(df.columns), ["time", "open", "high", "low", "close", "volume"])
            inp = df.attrs["input"]
            self.assertEqual((inp["dropped_nonfinite"], inp["dropped_duplicate_times"], inp["rows_in_file"]), (1, 1, 8))
            self.assertEqual(inp["sha256"], rc.sha256_file(p))

    def test_selection(self):
        # --bars is an END index into the file; --skip drops leading rows; both follow Array.slice
        full = _rows(rc.load(self.quirks))
        for bars, skip in SELECTIONS:
            b = bars or 0
            end = min(b, len(full)) if b else len(full)
            want = full[(skip or 0):end]
            if not want:
                with self.assertRaises(ValueError):
                    rc.load(self.quirks, bars=bars, skip=skip)
                continue
            df = rc.load(self.quirks, bars=bars, skip=skip)
            self.assertRows(_rows(df), want)
            self.assertEqual(df.index[0], 0)
        df = rc.load(self.quirks, bars=6, skip=2)
        self.assertEqual((df.attrs["input"]["first_index"], df.attrs["input"]["rows"]), (2, 4))

    def test_iso_and_json(self):
        df = rc.load(self.iso)
        self.assertEqual(list(df["time"]), ISO_WANT_T)
        self.assertEqual(list(df["open"]), ISO_WANT_OPEN)
        self.assertRows(_rows(rc.load(self.js)), JSON_WANT)

    def test_unmirrored_forms_raise(self):
        p = os.path.join(self.tmp, "bad.csv")
        for cell in ("2023-02-29T00:00:00Z", "21/03/2025 17:00", "+002025-03-21T17:00:00Z"):
            with open(p, "w") as f:
                f.write(f"time,open,high,low,close,volume\n{cell},1,1,1,1,1\n")
            with self.assertRaises(ValueError, msg=cell):
                rc.load(p)
        with self.assertRaises(NotImplementedError):
            rc.load(self.iso, csv_tz="America/New_York")

    def test_js_number(self):
        cases = {"": 0.0, "  ": 0.0, " 12.5 ": 12.5, "1e3": 1000.0, "1.": 1.0, ".5": 0.5, "-0x10": NAN, "0x1A": 26.0,
                 "0b101": 5.0, "0o17": 15.0, "Infinity": math.inf, "-Infinity": -math.inf, "inf": NAN, "nan": NAN,
                 "1_0": NAN, ".": NAN, "1e": NAN, "０": NAN, "\t7\n": 7.0, "+.5e-3": 0.0005}
        for s, want in cases.items():
            self.assertTrue(same([rc.js_number(s)], [want]), (s, rc.js_number(s), want))
        self.assertTrue(math.isnan(rc.js_number(None)))

    @unittest.skipUnless(os.path.isfile(NQ1H), "data lab file NQ_1h.csv.gz not built")
    def test_data_lab_id_and_apexdata(self):
        a = rc.load("NQ_1h", bars=900, skip=150, verify_apexdata=True)
        b = rc.load(("NQ", "1h"), bars=900, skip=150)
        c = rc.load(NQ1H, bars=900, skip=150)
        self.assertTrue(a.equals(b) and a.equals(c))
        self.assertEqual(len(a), 750)
        self.assertEqual(a.attrs["input"]["path"], "apex/validation/data/NQ_1h.csv.gz")


@unittest.skipUnless(HARNESS_OK, "node or apex/validation/pine/node_modules/pinets not available")
class TestLoaderVsHarness(unittest.TestCase):
    """refcommon.load() against run_pinets.mjs's own loadCandles() + buildSeries() (tests/fixtures/dump_bars.mjs)."""

    @classmethod
    def setUpClass(cls):
        TestLoader.setUpClass.__func__(cls)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def node_rows(self, path, bars, skip):
        r = subprocess.run([NODE, DUMP, path, "60", "" if bars is None else str(bars), "" if skip is None else str(skip)],
                           capture_output=True, text=True, timeout=120)
        if r.returncode != 0:
            return None
        d = json.loads(r.stdout)
        if not d["rows"]:
            return []
        dec = lambda v: float(v) if isinstance(v, str) else v  # noqa: E731
        return [tuple(dec(v) for v in row) for row in d["rows"]]

    def check(self, path, selections):
        for bars, skip in selections:
            want = self.node_rows(path, bars, skip)
            if not want:
                with self.assertRaises(ValueError):
                    rc.load(path, bars=bars, skip=skip)
                continue
            got = _rows(rc.load(path, bars=bars, skip=skip))
            self.assertEqual(len(got), len(want), (path, bars, skip))
            for g, w in zip(got, want):
                self.assertTrue(same(g, w), (path, bars, skip, g, w))

    def test_synthetic_files(self):
        for p in (self.quirks, self.quirks_gz, self.iso, self.js):
            self.check(p, SELECTIONS)

    @unittest.skipUnless(os.path.isfile(NQ1H), "data lab file NQ_1h.csv.gz not built")
    def test_data_lab_file(self):
        self.check(NQ1H, [(None, None), (900, 150), (8000, None), (None, 6000)])


# ===================================================================================================== 3
class TestWriteOutputs(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="refcommon_test_")
        self.inp = {"path": "synthetic", "sha256": "ab" * 32, "bars": None, "skip": 0}

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def frame(self):
        rng = np.random.default_rng(3)
        n = 500
        x = rng.normal(size=n) * 10.0 ** rng.integers(-300, 300, n)
        x[:5] = [NAN, -0.0, 5e-324, 1.7976931348623157e308, 0.1 + 0.2]
        return pd.DataFrame({"time": 1_700_000_000_000 + 3_600_000 * np.arange(n, dtype=np.int64), "x": x,
                             "flag": rng.integers(0, 2, n).astype(bool), "k": rng.integers(-5, 5, n)})

    def test_round_trip_exact_and_deterministic(self):
        df = self.frame()
        p = os.path.join(self.tmp, "ref_x.csv.gz")
        side = rc.write_outputs(df, p, {"input": self.inp, "params": {"length": np.int64(14)}, "warmup": {"x": 3}},
                                argv=["my_ref.py", "--sym", "NQ"])
        back, meta = rc.read_outputs(p)
        self.assertTrue(same(back["x"], df["x"]))
        self.assertTrue(np.array_equal(np.signbit(back["x"].to_numpy()[1:2]), [True]))      # -0.0 kept
        self.assertEqual(list(back["flag"]), list(df["flag"].astype(int)))
        self.assertEqual(list(back["k"]), list(df["k"]))
        self.assertEqual(back["time"].dtype, np.int64)
        h1 = rc.sha256_file(p)
        rc.write_outputs(df, p, {"input": self.inp})
        self.assertEqual(rc.sha256_file(p), h1)                                             # gzip mtime 0
        for k in ("schema", "output", "inputs", "command", "git", "env", "refcommon_sha256", "created_utc"):
            self.assertIn(k, meta)
        self.assertEqual(meta["output"]["sha256"], h1)
        self.assertEqual(meta["inputs"][0]["sha256"], "ab" * 32)
        self.assertEqual(meta["params"], {"length": 14})
        self.assertEqual(meta["output"]["dtypes"]["flag"], "bool")
        self.assertEqual(meta["command"]["argv"], ["my_ref.py", "--sym", "NQ"])
        self.assertEqual(side["warmup"], {"x": 3})
        for k in ("python", "numpy", "pandas"):
            self.assertTrue(meta["env"][k])
        self.assertTrue(meta["git"]["head"])
        self.assertEqual(rc.sidecar_path(p), os.path.join(self.tmp, "ref_x.meta.json"))

    def test_errors(self):
        df = self.frame()
        p = os.path.join(self.tmp, "ref_y.csv.gz")
        with self.assertRaises(ValueError):
            rc.write_outputs(df, p, {})                                   # no input record
        with self.assertRaises(ValueError):
            rc.write_outputs(df.iloc[::-1], p, {"input": self.inp})       # time not increasing
        with self.assertRaises(ValueError):
            rc.write_outputs(df, os.path.join(self.tmp, "x.parquet"), {"input": self.inp})
        with self.assertRaises(ValueError):
            rc.write_outputs(df, p, {"input": self.inp, "git": "x"})      # reserved key
        d2 = df.copy()
        d2.attrs["input"] = self.inp                                     # taken from attrs when meta has none
        self.assertEqual(rc.write_outputs(d2, p)["inputs"][0]["path"], "synthetic")


# ===================================================================================================== 4
T0 = 1_742_576_400_000
HOUR = 3_600_000


def synthetic_pinets(n=8, data_sha="cd" * 32, skip=0):
    times = [T0 + i * HOUR for i in range(n)]
    a = [None, None] + [100.0 + i for i in range(2, n)]                  # na warm-up of 2 bars
    b = [float(i % 3) for i in range(n)]                                  # a state 0/1/2
    small = [1e-4 + 1e-12 * i for i in range(n)]
    return {"meta": {"script": "probe.pine", "script_sha256": "ee" * 32, "data": "x.csv.gz", "data_sha256": data_sha,
                     "bars": n, "skip": skip, "pinets": "0.13.1", "node": "v22", "aggregation": "session",
                     "display_offsets": False},
            "times": times, "plots": {"A plot": a, "State = b": b, "small": small, "flag": [i == 3 for i in range(n)]},
            "offsets": {}}


def synthetic_ref(n=8):
    return pd.DataFrame({"time": [T0 + i * HOUR for i in range(n)],
                         "a": [NAN, NAN] + [100.0 + i + 3e-8 for i in range(2, n)],   # 3e-8 / 107 = 2.8e-10 rel
                         "b": [i % 3 for i in range(n)],
                         "small": [1e-4 + 1e-12 * i + 5e-11 for i in range(n)],       # PineTS-like 5e-11 abs error
                         "flag": [i == 3 for i in range(n)]})


MAP = [("A plot", "a"), ("State = b", "b"), ("small", "small"), ("flag", "flag")]


class TestCompare(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="refcommon_test_")
        self.inp = {"path": "x.csv.gz", "sha256": "cd" * 32, "bars": None, "skip": 0}

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def files(self, P, R, meta=None):
        pj = os.path.join(self.tmp, "run.json")
        with open(pj, "w") as f:
            json.dump(P, f)
        rp = os.path.join(self.tmp, "ref.csv.gz")
        rc.write_outputs(R, rp, meta or {"input": self.inp})
        return pj, rp

    def cli(self, *args):
        return subprocess.run([sys.executable, "-I", os.path.join(REF, "compare_pinets.py"), *args],
                              capture_output=True, text=True, timeout=120)

    def test_match(self):
        res = cp.compare(synthetic_pinets(), synthetic_ref(), MAP, exact=["b", "flag"], ref_meta={"inputs": [self.inp]})
        self.assertTrue(res.ok, res.text())
        self.assertEqual(res.exit_code, 0)
        c = {x.column: x for x in res.columns}
        self.assertEqual((c["a"].both_na, c["a"].compared, c["a"].matched), (2, 8, 8))
        self.assertLess(c["a"].max_rel, 1e-9)
        pj, rp = self.files(synthetic_pinets(), synthetic_ref())
        r = self.cli("--pinets", pj, "--ref", rp, *sum((["--map", f"{t}={c}"] for t, c in MAP), []), "--exact", "b,flag")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("VERDICT: MATCH", r.stdout)

    def test_value_mismatch(self):
        R = synthetic_ref()
        R.loc[5, "a"] += 1e-6                       # 1e-6 / 105 = 9.5e-9 > 1e-9
        res = cp.compare(synthetic_pinets(), R, MAP, exact=["b"], ref_meta={"inputs": [self.inp]})
        c = {x.column: x for x in res.columns}
        self.assertEqual((c["a"].value_mismatch, c["a"].na_mismatch), (1, 0))
        self.assertEqual(res.exit_code, 1)
        self.assertEqual((res.mismatches[0].bar, res.mismatches[0].kind), (5, "value"))
        # an exact column: a 1e-12 difference counts
        R2 = synthetic_ref()
        R2["b"] = R2["b"].astype(float)
        R2.loc[4, "b"] += 1e-12
        self.assertEqual({x.column: x for x in cp.compare(synthetic_pinets(), R2, MAP, exact=["b"]).columns}["b"].value_mismatch, 1)
        self.assertEqual({x.column: x for x in cp.compare(synthetic_pinets(), R2, MAP).columns}["b"].value_mismatch, 0)
        pj, rp = self.files(synthetic_pinets(), R)
        report = os.path.join(self.tmp, "rep", "report.md")
        r = self.cli("--pinets", pj, "--ref", rp, "--map", "A plot=a", "--report", report)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("bar 5", r.stdout)
        with open(report) as f:
            md = f.read()
        self.assertIn("MISMATCH (1 value, 0 na, 0 alignment)", md)
        self.assertIn("| A plot | a | tol |", md)

    def test_na_mismatch(self):
        P = synthetic_pinets()
        P["plots"]["A plot"][3] = None              # PineTS na where the reference has a value
        R = synthetic_ref()
        R.loc[6, "a"] = NAN                          # reference na where PineTS has a value
        res = cp.compare(P, R, MAP, ref_meta={"inputs": [self.inp]})
        c = {x.column: x for x in res.columns}["a"]
        self.assertEqual((c.value_mismatch, c.na_pine_only, c.na_ref_only), (0, 1, 1))
        self.assertEqual([(m.bar, m.kind) for m in res.mismatches], [(3, "na"), (6, "na")])
        self.assertEqual(res.exit_code, 1)
        pj, rp = self.files(P, R)
        r = self.cli("--pinets", pj, "--ref", rp, "--map", "A plot=a")
        self.assertEqual(r.returncode, 1)
        self.assertIn("MISMATCH (0 value, 2 na, 0 alignment)", r.stdout)
        # the same two bars excluded by --warmup 7 -> match
        self.assertEqual(self.cli("--pinets", pj, "--ref", rp, "--map", "A plot=a", "--warmup", "7").returncode, 0)

    def test_alignment(self):
        R = synthetic_ref().drop(index=4).reset_index(drop=True)
        res = cp.compare(synthetic_pinets(), R, MAP)
        self.assertEqual(res.alignment["pine_bars_missing_in_ref"], 1)
        self.assertEqual(res.exit_code, 1)
        # an extra reference row inside the run, and rows outside it (ignored)
        R2 = synthetic_ref()
        extra = pd.DataFrame({"time": [T0 + 4 * HOUR + 60_000, T0 + 99 * HOUR], "a": [1.0, 1.0], "b": [0, 0],
                              "small": [0.0, 0.0], "flag": [False, False]})
        R2 = pd.concat([R2, extra]).sort_values("time").reset_index(drop=True)
        res2 = cp.compare(synthetic_pinets(), R2, MAP)
        self.assertEqual((res2.alignment["ref_rows_missing_in_pine"], res2.alignment["ref_rows_outside"]), (1, 1))
        self.assertEqual(res2.exit_code, 1)
        # a reference that also covers later bars (a --bars run) is fine
        P = synthetic_pinets(6)
        self.assertEqual(cp.compare(P, synthetic_ref(8), MAP).exit_code, 0)

    def test_tolerance_floor(self):
        # 'small' carries a 5e-11 absolute error: fine under 1e-9 * max(1, |r|), not under a pure relative test
        self.assertEqual(cp.compare(synthetic_pinets(), synthetic_ref(), [("small", "small")]).exit_code, 0)
        res = cp.compare(synthetic_pinets(), synthetic_ref(), [("small", "small")], tol_floor=0.0)
        self.assertEqual(res.columns[0].value_mismatch, 8)

    def test_provenance_and_usage_errors(self):
        pj, rp = self.files(synthetic_pinets(data_sha="ff" * 32), synthetic_ref())
        r = self.cli("--pinets", pj, "--ref", rp, "--map", "A plot=a")
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("data hash differs", r.stdout)
        self.assertEqual(self.cli("--pinets", pj, "--ref", rp, "--map", "A plot=a", "--no-meta-check").returncode, 0)
        pj, rp = self.files(synthetic_pinets(skip=100), synthetic_ref())
        r = self.cli("--pinets", pj, "--ref", rp, "--map", "A plot=a")
        self.assertEqual(r.returncode, 2)
        self.assertIn("skip differs", r.stdout)
        pj, rp = self.files(synthetic_pinets(), synthetic_ref())
        r = self.cli("--pinets", pj, "--ref", rp, "--map", "A plt=a")
        self.assertEqual(r.returncode, 2)
        self.assertIn("close: ['A plot']", r.stdout)
        self.assertEqual(self.cli("--pinets", pj, "--ref", rp, "--map", "A plot=nope").returncode, 2)
        self.assertEqual(self.cli("--pinets", os.path.join(self.tmp, "missing.json"), "--ref", rp, "--map", "a").returncode, 2)
        self.assertEqual(self.cli("--pinets", pj, "--ref", rp).returncode, 2)             # nothing mapped

    def test_parse_map_and_auto_map(self):
        self.assertEqual(cp.parse_map(["State = b=b", "x"]), [("State = b", "b"), ("x", "x")])
        with self.assertRaises(cp.CompareError):
            cp.parse_map(["=b"])
        res = cp.compare(synthetic_pinets(), synthetic_ref(), [], auto_map=True)
        self.assertEqual([c.column for c in res.columns], ["small", "flag"])
        self.assertTrue(res.ok)

    def test_sidecar_warmup(self):
        P = synthetic_pinets()
        P["plots"]["A plot"][3] = None
        pj, rp = self.files(P, synthetic_ref(), {"input": self.inp, "warmup": {"a": 4}})
        r = self.cli("--pinets", pj, "--ref", rp, "--map", "A plot=a")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("warm-up 4", r.stdout)
        self.assertEqual(self.cli("--pinets", pj, "--ref", rp, "--map", "A plot=a", "--warmup", "0").returncode, 1)

    def test_offsets_warning(self):
        P = synthetic_pinets()
        P["offsets"] = {"A plot": -5}
        res = cp.compare(P, synthetic_ref(), MAP)
        self.assertTrue(any("offset -5" in w for w in res.warnings))


# ===================================================================================================== 5
@unittest.skipUnless(HARNESS_OK and os.path.isfile(NQ1H), "node, the PineTS harness or NQ_1h.csv.gz not available")
class TestPineTSIntegration(unittest.TestCase):
    """tests/fixtures/ta_probe.pine (an independent probe, not APEX_ULTIMATE.pine) on NQ 1h, --bars 900 --skip 150."""

    BARS, SKIP = 900, 150

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="refcommon_test_")
        cls.json = os.path.join(cls.tmp, "probe.json")
        r = subprocess.run([NODE, rc.RUN_PINETS, "--script", PROBE, "--data", NQ1H, "--tf", "60", "--symbol", "NQ",
                            "--agg", "session", "--bars", str(cls.BARS), "--skip", str(cls.SKIP), "--out", cls.json,
                            "--quiet"], capture_output=True, text=True, timeout=600)
        if r.returncode != 0:
            raise RuntimeError(f"run_pinets.mjs failed: {r.stderr}")
        df = rc.load("NQ_1h", bars=cls.BARS, skip=cls.SKIP)
        h, l, c = (df[k].to_numpy() for k in ("high", "low", "close"))
        bi = np.arange(len(df), dtype=float)
        xna = np.where(bi % 7 == 3, NAN, c)
        xlead = np.where(bi < 30, NAN, c)
        A = rc.atr(h, l, c, 14)
        Ab = rc.rma(rc.tr(h, l, c, handle_na=True), 100)
        with np.errstate(divide="ignore", invalid="ignore"):
            lvr = np.log(A / Ab)
        cols = {
            "time_f": df["time"].astype(float), "open": df["open"], "high": df["high"], "low": df["low"],
            "close": df["close"], "volume": df["volume"], "bar_index": bi,
            "tr_true": rc.tr(h, l, c, handle_na=True), "tr_var": rc.tr(h, l, c), "atr14": A, "atr100": Ab, "lvr": lvr,
            "rma15": rc.rma(c, 15), "sma20": rc.sma(c, 20), "hh20": rc.highest(h, 20), "ll20": rc.lowest(l, 20),
            "pr_atr50": rc.percentrank(A, 50), "pr_atr50_pinets": rc.percentrank(A, 50, na_rule="pinets"),
            "pr_close7": rc.percentrank(c, 7), "xna": xna,
            "rma_na5": rc.rma(xna, 5), "sma_na5": rc.sma(xna, 5),
            "hh_na5": rc.highest(xna, 5), "hh_na5_bars": rc.highest(xna, 5, window="bars"),
            "ll_na5": rc.lowest(xna, 5), "ll_na5_bars": rc.lowest(xna, 5, window="bars"),
            "pr_na10": rc.percentrank(xna, 10), "pr_na10_pinets": rc.percentrank(xna, 10, na_rule="pinets"),
            "rma_lead10": rc.rma(xlead, 10), "sma_lead10": rc.sma(xlead, 10), "hh_lead10": rc.highest(xlead, 10),
            "pr_lead10": rc.percentrank(xlead, 10), "pr_lead10_pinets": rc.percentrank(xlead, 10, na_rule="pinets"),
        }
        out = pd.DataFrame({"time": df["time"], **{k: np.asarray(v, dtype=float) for k, v in cols.items()}})
        cls.ref = os.path.join(cls.tmp, "ref_probe.csv.gz")
        rc.write_outputs(out, cls.ref, {"input": df.attrs["input"], "reference": "ta_probe integration test"})

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    DOCUMENTED = [("time", "time_f"), ("open", "open"), ("high", "high"), ("low", "low"), ("close", "close"),
                  ("volume", "volume"), ("bar_index", "bar_index"), ("tr_true", "tr_true"), ("atr14", "atr14"),
                  ("atr100", "atr100"), ("lvr", "lvr"), ("rma15", "rma15"), ("sma20", "sma20"), ("hh20", "hh20"),
                  ("ll20", "ll20"), ("hh20_1arg", "hh20"), ("pr_close7", "pr_close7"), ("xna", "xna"),
                  ("rma_na5", "rma_na5"), ("sma_na5", "sma_na5"), ("hh_na5", "hh_na5"), ("ll_na5", "ll_na5"),
                  ("rma_lead10", "rma_lead10"), ("sma_lead10", "sma_lead10"), ("hh_lead10", "hh_lead10")]
    EXACT = "time_f,open,high,low,close,volume,bar_index,hh20,ll20,xna,hh_na5,ll_na5,hh_lead10"

    def test_documented_plots_match_cli(self):
        args = ["--pinets", self.json, "--ref", self.ref, "--exact", self.EXACT]
        for t, c in self.DOCUMENTED:
            args += ["--map", f"{t}={c}"]
        r = subprocess.run([sys.executable, "-I", os.path.join(REF, "compare_pinets.py"), *args],
                           capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("VERDICT: MATCH", r.stdout)

    def col(self, title, column):
        res = cp.compare(self.json, self.ref, [(title, column)])
        self.assertFalse(res.errors, res.errors)
        return res.columns[0]

    def test_documented_divergences(self):
        # ta.tr (variable): docs = ta.tr(false), na on bar 0; PineTS gives high - low there
        c = self.col("tr_var", "tr_var")
        self.assertEqual((c.na_ref_only, c.na_pine_only, c.value_mismatch, c.first_bad_bar), (1, 0, 0, 0))
        # percentrank(ATR14, 50): docs na until bar 63 (ATR na on bars 0-12); PineTS has values from bar 50
        c = self.col("pr_atr50", "pr_atr50")
        self.assertEqual((c.na_ref_only, c.na_pine_only, c.value_mismatch, c.first_bad_bar), (13, 0, 0, 50))
        self.assertTrue(self.col("pr_atr50", "pr_atr50_pinets").ok)
        # leading na of 30 bars: docs na until bar 40; PineTS 0 from bar 10
        c = self.col("pr_lead10", "pr_lead10")
        self.assertEqual((c.na_ref_only, c.value_mismatch, c.first_bad_bar), (30, 0, 10))
        self.assertTrue(self.col("pr_lead10", "pr_lead10_pinets").ok)
        # na every 7th bar: only na-vs-value differences under the docs rule; none under PineTS's
        c = self.col("pr_na10", "pr_na10")
        self.assertGreater(c.na_ref_only, 0)
        self.assertEqual((c.na_pine_only, c.value_mismatch), (0, 0))
        self.assertTrue(self.col("pr_na10", "pr_na10_pinets").ok)
        # highest/lowest with na inside the window: the 'bars' alternative differs from PineTS
        self.assertGreater(self.col("hh_na5", "hh_na5_bars").value_mismatch, 0)
        self.assertGreater(self.col("ll_na5", "ll_na5_bars").value_mismatch, 0)

    def test_atr_parity_like_s3(self):
        # the S3 card's rule: relative error <= 1e-9 after 100 bars on atr14, atr100, lvr
        res = cp.compare(self.json, self.ref, [("atr14", "atr14"), ("atr100", "atr100"), ("lvr", "lvr")], warmup=100)
        self.assertTrue(res.ok, res.text())
        for c in res.columns:
            self.assertLess(c.max_rel, 1e-9)


if __name__ == "__main__":
    unittest.main()
