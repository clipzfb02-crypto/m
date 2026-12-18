#!/usr/bin/env python3
"""Tests for ref_s4_htf_levels.py (stdlib unittest; the Phase 5 venv has no pytest).

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase5/ref/tests/test_ref_s4_htf_levels.py [-v]

1. Hand-computed fixtures: timeframe strings, sessions, the CME trading date (Sunday 17:00 CT -> Monday, DST weeks),
   the session open (localTimeToUTC), PineTS's UTC grid (W Monday, year restart, M, intraday), civil-date maths,
   the mergeGroup NaN rule, findSecContextIdx (lookahead on/off, gaps), the new-period rules, and a two-session
   synthetic chart whose PDH/PDL/PWH and flags are written out by hand.
2. ARCH §16.1 validity rule on synthetic D and W charts: equal TF -> the chart's own high[1]/low[1]; below -> off.
3. An independent second implementation on the data-lab files (pandas groupby on E3's day key, ET + 6 h, and
   Monday week; UTC day/week/month for BTC): every PDH/PDL/PWH/PWL/PMH/PML equals "the previous period's high/low"
   on every bar of NQ 1h, ES 5m, GC 1h and BTC 1h; the flags fire exactly on the first bar of every period from
   the data's third period on, one bar after E3's `avail` (DOL AI-18).
4. Properties: prefix invariance (--bars N equals the full run on bars < N), --skip uses the history (equals the
   full run from bar K, except the chart-side [1] on bar 0), the H-9 run-end clamp in grid mode, the CLI sidecar.
5. Integration (needs node + the PineTS harness): tests/fixtures/s4_htf_probe.pine (an independent probe written
   from ARCH §16.1, not APEX_ULTIMATE.pine) run by run_pinets.mjs on NQ 1h, ES 5m and BTC 1h selections and
   compared exactly with compare_pinets; the three spellings of the new-period test agree in PineTS.
Groups 3-5 skip, with a reason, when a data file, node or the harness is missing.
"""
from __future__ import annotations

import contextlib
import io
import json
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
import ref_s4_htf_levels as s4  # noqa: E402
import refcommon as rc  # noqa: E402

NAN = float("nan")
NODE = shutil.which("node")
PROBE = os.path.join(HERE, "fixtures", "s4_htf_probe.pine")
HARNESS_OK = NODE is not None and os.path.isfile(rc.RUN_PINETS) and os.path.isdir(
    os.path.join(os.path.dirname(rc.RUN_PINETS), "node_modules", "pinets"))
H = 3_600_000
DAY = 86_400_000


def path(sym_tf: str) -> str:
    return os.path.join(rc.DATA_DIR, sym_tf + ".csv.gz")


def ms(s: str) -> int:
    return int(pd.Timestamp(s, tz="UTC").value // 1_000_000)


def same(a, b) -> bool:
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    return a.shape == b.shape and bool(np.all((a == b) | (np.isnan(a) & np.isnan(b))))


def chart_frame(times, highs, lows) -> pd.DataFrame:
    h = np.asarray(highs, dtype=float)
    lo = np.asarray(lows, dtype=float)
    return pd.DataFrame({"time": np.asarray(times, dtype=np.int64), "open": (h + lo) / 2, "high": h, "low": lo,
                         "close": (h + lo) / 2, "volume": np.ones(len(h))})


# =====================================================================================================
# 1. Hand-computed fixtures
# =====================================================================================================
class TestTimeframes(unittest.TestCase):
    def test_norm_and_seconds(self):
        self.assertEqual([s4.norm_tf(x) for x in ("60", "1h", "5m", "1D", "D", "1W", "2W", "M", "240", "4h", "15S")],
                         ["60", "60", "5", "D", "D", "W", "2W", "M", "240", "240", "15S"])
        self.assertEqual(s4.tf_seconds("M"), 2592000)          # harness (pinets TIMEFRAME_SECONDS)
        self.assertEqual(s4.tf_in_seconds("M"), 2628003)       # Pine timeframe.in_seconds (docs)
        self.assertEqual(s4.tf_in_seconds("240"), 14400)
        self.assertTrue(s4.is_calendar_tf("W") and s4.is_calendar_tf("3D") and not s4.is_calendar_tf("D"))
        self.assertEqual([s4.tf_relation(t, "60") for t in ("D", "60", "15")], ["above", "equal", "below"])
        self.assertEqual(s4.tf_relation("D", "W"), "below")
        self.assertEqual(s4.infer_symbol_tf("apex/validation/data/ES_5m.csv.gz"), ("ES", "5"))
        self.assertEqual(s4.infer_symbol_tf("BTC_1h"), ("BTC", "60"))

    def test_parse_session(self):
        s = s4.parse_session("1700-1600")
        self.assertEqual((s.start, s.end, s.overnight, s.start_str), (1020, 960, True, "17:00"))
        self.assertFalse(s4.parse_session("0930-1600:23456").overnight)
        self.assertIsNone(s4.parse_session("24x7"))
        self.assertTrue(s4.parse_session("1700-1700").overnight)


class TestSessionClock(unittest.TestCase):
    clk = s4.SessionClock("America/Chicago", "1700-1600")

    def test_trading_date(self):
        cases = {
            "2025-03-23T22:00Z": "2025-03-24",   # Sunday 17:00 CDT -> Monday
            "2025-03-23T21:59Z": "2025-03-23",   # 16:59 CDT stays
            "2025-03-24T20:00Z": "2025-03-24",   # Monday 15:00 CDT
            "2025-03-24T21:00Z": "2025-03-24",   # 16:00 CDT (maintenance hour) stays on Monday
            "2025-11-02T23:00Z": "2025-11-03",   # Sunday 17:00 CST (after the fall-back)
            "2025-11-02T22:00Z": "2025-11-02",   # Sunday 16:00 CST
            "2025-03-09T22:00Z": "2025-03-10",   # spring-forward Sunday, 17:00 CDT
            "2025-03-09T21:00Z": "2025-03-09",   # 16:00 CDT
        }
        got = self.clk.trading_date(np.array([ms(k) for k in cases]))
        self.assertEqual(list(got), [ms(v) for v in cases.values()])

    def test_session_open(self):
        got = self.clk.session_open(np.array([ms("2025-03-24T15:00Z"), ms("2025-11-04T15:00Z"), ms("2025-03-10T03:00Z")]))
        self.assertEqual(list(got), [ms("2025-03-23T22:00Z"), ms("2025-11-03T23:00Z"), ms("2025-03-09T22:00Z")])
        self.assertEqual(s4.local_time_to_utc(2026, 1, 15, 18, 0, "America/New_York"), ms("2026-01-15T23:00Z"))

    def test_gc_clock(self):
        g = s4.SessionClock("America/New_York", "1800-1700")
        self.assertEqual(list(g.trading_date(np.array([ms("2026-01-11T23:00Z"), ms("2026-01-11T22:00Z")]))),
                         [ms("2026-01-12"), ms("2026-01-11")])


class TestGridAndCivil(unittest.TestCase):
    def test_civil_round_trip(self):
        days = np.arange(-800_000, 800_000, 997)
        y, m, d = s4._civil_from_days(days)
        self.assertTrue(np.array_equal(s4._days_from_civil(y, m, d), days))
        for k in (0, 10957, 20000, 20454):
            dt = pd.Timestamp(k * DAY, unit="ms")
            yy, mm, dd = (int(v) for v in s4._civil_from_days(np.int64(k)))
            self.assertEqual((yy, mm, dd), (dt.year, dt.month, dt.day))
        self.assertEqual(int(s4._days_from_civil(2025, 13, 1)), int(s4._days_from_civil(2026, 1, 1)))  # Date.UTC overflow

    def test_grid_starts_and_ends(self):
        t = np.array([ms("2025-01-01T05:00Z"), ms("2025-03-19T13:30Z"), ms("2024-12-31T23:00Z")])
        self.assertEqual(list(s4.timeframe_bar_start(t, "W")),
                         [ms("2024-12-30"), ms("2025-03-17"), ms("2024-12-30")])
        self.assertEqual(list(s4.timeframe_bar_end(np.array([ms("2024-12-30")]), "W")), [ms("2025-01-06")])
        self.assertEqual(list(s4.timeframe_bar_start(t, "M")), [ms("2025-01-01"), ms("2025-03-01"), ms("2024-12-01")])
        self.assertEqual(list(s4.timeframe_bar_end(np.array([ms("2024-12-01")]), "M")), [ms("2025-01-01")])
        self.assertEqual(list(s4.timeframe_bar_start(t, "D")), [ms("2025-01-01"), ms("2025-03-19"), ms("2024-12-31")])
        self.assertEqual(list(s4.timeframe_bar_start(t, "240")),
                         [ms("2025-01-01T04:00Z"), ms("2025-03-19T12:00Z"), ms("2024-12-31T20:00Z")])
        self.assertEqual(list(s4.timeframe_bar_end(np.array([ms("2024-12-31T20:00Z")]), "240")), [ms("2025-01-01")])
        # 2W restarts at the first Monday of the year (2024: Jan 1; 2025: Jan 6)
        self.assertEqual(list(s4.timeframe_bar_start(np.array([ms("2025-01-14T00:00Z")]), "2W")), [ms("2025-01-06")])

    def test_merge_nan_rule(self):
        sub = s4.Bars(np.arange(4, dtype=np.int64), np.arange(1, 5, dtype=np.int64), np.ones(4),
                      np.array([NAN, 5.0, 7.0, 2.0]), np.array([1.0, NAN, 0.5, NAN]), np.ones(4),
                      np.array([1.0, NAN, 2.0, NAN]))
        out = s4._merge(sub, np.array([0, 2]), "session")
        self.assertTrue(same(out.high, [NAN, 7.0]))           # a NaN first high stays NaN (JavaScript `>`)
        self.assertTrue(same(out.low, [1.0, 0.5]))            # a later NaN low never wins
        self.assertTrue(same(out.volume, [1.0, 2.0]))         # session: sum of finite volumes
        self.assertTrue(same(s4._merge(sub, np.array([0, 2]), "pinets").volume, [NAN, NAN]))


class TestRequest(unittest.TestCase):
    def test_find_sec_context_idx(self):
        o = np.array([0, 10, 30]); c = np.array([10, 20, 40])
        mo = np.array([0, 5, 10, 19, 20, 25, 30, 45]); mc = mo + 5
        self.assertEqual(list(s4.find_sec_context_idx(mo, mc, o, c, True)), [0, 0, 1, 1, -1, -1, 2, -1])
        # lookahead_off: complete only when the chart bar closes at or after the HTF close
        self.assertEqual(list(s4.find_sec_context_idx(mo, mc, o, c, False)), [-1, 0, 0, 1, -1, -1, 1, -1])
        self.assertEqual(list(s4.find_sec_context_idx(mo, mc, o[:0], c[:0], True)), [-1] * 8)

    def test_new_period_rules(self):
        t = np.array([NAN, NAN, 5.0, 5.0, 7.0, NAN, 7.0, 8.0])
        self.assertEqual(list(s4.new_period(t, "docs").astype(int)), [0, 0, 0, 0, 1, 0, 0, 1])
        self.assertEqual(list(s4.new_period(t, "first").astype(int)), [0, 0, 1, 0, 1, 0, 1, 1])
        self.assertEqual(list(s4.new_period(t, "js").astype(int)), [1, 1, 1, 0, 1, 1, 1, 1])

    def test_two_sessions_by_hand(self):
        # NQ-like 1h bars: Fri 2025-03-21 12:00-15:00 CDT (trading date Fri), Sun 17:00 CDT -> Mon, Mon 17:00 -> Tue
        times = [ms("2025-03-21T17:00Z") + k * H for k in range(4)] + \
                [ms("2025-03-23T22:00Z") + k * H for k in range(23)] + [ms("2025-03-24T22:00Z") + k * H for k in range(3)]
        highs = [10, 12, 11, 9] + [20 + (k == 5) * 5 for k in range(23)] + [30, 31, 32]
        lows = [5, 6, 4, 7] + [15 - (k == 7) * 3 for k in range(23)] + [28, 29, 27]
        df = chart_frame(times, highs, lows)
        out, summ = s4.htf_levels(df, "60", s4.symbol_info("NQ"), extra_tfs=[])
        self.assertTrue(same(out.pdH, [NAN] * 4 + [12.0] * 23 + [25.0] * 3))
        self.assertTrue(same(out.pdL, [NAN] * 4 + [4.0] * 23 + [12.0] * 3))
        self.assertTrue(same(out.pdT, [NAN] * 4 + [float(times[0])] * 23 + [float(times[4])] * 3))
        self.assertEqual(list(np.nonzero(out.newD.to_numpy())[0]), [27])        # na -> value at bar 4 is not new
        self.assertTrue(same(out.pwH, [NAN] * 4 + [12.0] * 26))                   # Fri week, then Mon week
        self.assertEqual(int(out.newW.sum()), 0)
        self.assertTrue(same(out.pmH, [NAN] * 30))                                # one month only
        self.assertEqual((summ["tfs"]["D"]["htf_bars"], summ["tfs"]["W"]["htf_bars"]), (3, 2))
        self.assertTrue((out.pdOK == 1).all() and (out.idxD.to_numpy()[:5] == [0, 0, 0, 0, 1]).all())


# =====================================================================================================
# 2. ARCH §16.1 validity rule
# =====================================================================================================
class TestValidityRule(unittest.TestCase):
    def test_daily_and_weekly_chart(self):
        # daily bars opening 17:00 CDT (trading date = next calendar day), 3 weeks
        t0 = ms("2025-06-01T22:00Z")                              # Sunday 17:00 CDT -> Mon 2025-06-02
        days = [t0 + k * DAY for k in range(19) if (k % 7) < 5]
        rng = np.random.default_rng(3)
        hi = 100 + rng.integers(0, 20, len(days)).astype(float)
        lo = hi - 10
        df = chart_frame(days, hi, lo)
        out, summ = s4.htf_levels(df, "D", s4.symbol_info("ES"), extra_tfs=["240"])
        self.assertEqual(summ["tfs"]["D"]["relation"], "equal")
        self.assertTrue(same(out.pdH, rc.shift(hi)) and same(out.pdL, rc.shift(lo)))   # the chart's own [1]
        self.assertTrue(same(out.pdT, rc.shift(np.asarray(days, dtype=float))))
        self.assertEqual(int(out.newD.sum()), len(days) - 2)
        self.assertEqual(summ["tfs"]["240"]["relation"], "below")
        self.assertTrue(np.isnan(out.h1_240).all() and (out.ok_240 == 0).all() and (out.new_240 == 0).all())
        # the weekly level from the D bars: week 2 shows week 1's high
        w1 = hi[:5].max()
        self.assertTrue(same(out.pwH.to_numpy()[5:10], [w1] * 5))
        # weekly chart: D below (off), M above
        wdf = chart_frame(days[::5], hi[::5], lo[::5])
        wout, wsum = s4.htf_levels(wdf, "W", s4.symbol_info("ES"), extra_tfs=[])
        self.assertEqual((wsum["tfs"]["D"]["relation"], wsum["tfs"]["W"]["relation"], wsum["tfs"]["M"]["relation"]),
                         ("below", "equal", "above"))
        self.assertTrue(np.isnan(wout.pdH).all() and (wout.pdOK == 0).all())
        self.assertEqual(wsum["missing_timeframes"], ["D", "M"])   # no native series below W can build D (harness)


# =====================================================================================================
# 3. Independent second implementation on the data-lab files (E3 day/week keys; DOL AI-18)
# =====================================================================================================
def prev_period_levels(df: pd.DataFrame, cme: bool):
    """pandas groupby, written independently of the module: E3's Globex day (ET wall clock + 6 h, floor to the day;
    e3lib._finish) and Monday week for CME; UTC day / Monday week for 24x7 (e3lib BTC rule); month of that day."""
    t = pd.to_datetime(df["time"], unit="ms", utc=True)
    if cme:
        g = t.dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta(hours=6)
    else:
        g = t.dt.tz_localize(None)
    day = g.dt.floor("D")
    keys = {"D": day, "W": day - pd.to_timedelta(day.dt.day_of_week, unit="D"),
            "M": day.dt.year * 12 + day.dt.month}
    res = {}
    for k, key in keys.items():
        grp = pd.factorize(key)[0]
        assert np.all(np.diff(grp) >= 0)
        hi = df["high"].groupby(grp).max().to_numpy()
        lo = df["low"].groupby(grp).min().to_numpy()
        first_t = df["time"].groupby(grp).first().to_numpy().astype(float)
        p = grp - 1
        ok = p >= 0
        res[k] = {"grp": grp, "H": np.where(ok, hi[np.maximum(p, 0)], np.nan),
                  "L": np.where(ok, lo[np.maximum(p, 0)], np.nan), "T": np.where(ok, first_t[np.maximum(p, 0)], np.nan)}
    return res


class TestIndependentDataLab(unittest.TestCase):
    CASES = [("NQ_1h", "NQ", True), ("ES_5m", "ES", True), ("GC_1h", "GC", True), ("BTC_1h", "BTC", False)]

    def check(self, sym_tf, sym, cme):
        if not os.path.isfile(path(sym_tf)):
            self.skipTest(f"{sym_tf} not built")
        out, summ, df = s4.compute(sym_tf, symbol=sym)
        exp = prev_period_levels(df, cme)                # GC (18:00 New York) and CME (17:00 Chicago) = E3's key
        for k, p in (("D", "pd"), ("W", "pw"), ("M", "pm")):
            self.assertTrue(same(out[p + "H"], exp[k]["H"]), f"{sym_tf} {k} high")
            self.assertTrue(same(out[p + "L"], exp[k]["L"]), f"{sym_tf} {k} low")
            if cme:   # session mode: time[1] = the first sub-bar's open (grid mode stamps 00:00 UTC instead)
                self.assertTrue(same(out[p + "T"], exp[k]["T"]), f"{sym_tf} {k} time")
            grp = exp[k]["grp"]
            first_of_group = np.r_[False, grp[1:] != grp[:-1]]
            want_new = first_of_group & (grp >= 2)          # the data's 2nd period starts with time[1] na -> value
            flag = {"D": "newD", "W": "newW", "M": "newM"}[k]
            self.assertTrue(np.array_equal(out[flag].to_numpy().astype(bool), want_new), f"{sym_tf} {flag}")
            # DOL AI-18: E3's avail (the last bar of the period) still shows the period before; the next bar shows it
            last = np.nonzero(np.r_[grp[1:] != grp[:-1], False])[0]
            last = last[grp[last] >= 1]
            self.assertTrue(same(out[p + "H"].to_numpy()[last + 1], exp[k]["H"][last + 1]))
            self.assertFalse(np.any(out[p + "T"].to_numpy()[last] == out[p + "T"].to_numpy()[last + 1]))
        self.assertEqual(summ["missing_timeframes"], [])
        return out, summ

    def test_nq_1h(self):
        out, summ = self.check("NQ_1h", "NQ", True)
        self.assertEqual((summ["rows"], summ["tfs"]["D"]["htf_bars"], summ["tfs"]["W"]["htf_bars"]), (6271, 277, 57))

    def test_es_5m(self):
        self.check("ES_5m", "ES", True)

    def test_gc_1h(self):
        self.check("GC_1h", "GC", True)

    def test_btc_1h(self):
        out, summ = self.check("BTC_1h", "BTC", False)
        self.assertEqual(summ["agg"], "grid")
        # grid D bars are stamped at 00:00 UTC
        t = out["pdT"].dropna().to_numpy()
        self.assertTrue(np.all(t % DAY == 0))


# =====================================================================================================
# 4. Properties
# =====================================================================================================
@unittest.skipUnless(os.path.isfile(path("NQ_1h")) and os.path.isfile(path("BTC_1h")), "data lab files not built")
class TestProperties(unittest.TestCase):
    def test_prefix_invariance(self):
        full, _, _ = s4.compute("NQ_1h")
        for n in (1000, 2345, 4000):                     # cuts inside a day, a week and a month
            part, summ, _ = s4.compute("NQ_1h", bars=n)
            self.assertEqual(len(part), n)
            for c in part.columns:
                self.assertTrue(same(part[c], full[c].iloc[:n]), f"--bars {n} column {c}")
        bfull, _, _ = s4.compute("BTC_1h", skip=120000)
        bpart, bsum, _ = s4.compute("BTC_1h", bars=125017, skip=120000)
        for c in bpart.columns:
            self.assertTrue(same(bpart[c], bfull[c].iloc[:len(bpart)]), f"BTC --bars column {c}")
        self.assertTrue(bsum["tfs"]["D"]["last_bar_clamped"])   # H-9: the partial UTC day closes at the last bar

    def test_skip_uses_history(self):
        full, _, _ = s4.compute("NQ_1h")
        k = 1234
        part, summ, df = s4.compute("NQ_1h", skip=k)
        self.assertEqual(df.attrs["input"]["skip"], k)
        self.assertEqual(summ["history_rows"], 6271)
        for c in part.columns:
            a, b = part[c].to_numpy(), full[c].iloc[k:].to_numpy()
            if c.startswith("new"):
                self.assertEqual(a[0], 0)                # chart bar 0 has no previous chart bar
                a, b = a[1:], b[1:]
            self.assertTrue(same(a, b), c)              # levels, times and HTF indices come from the same history
        self.assertFalse(np.isnan(part["pdH"].iat[0]))   # defined from bar 0 thanks to the history

    def test_cli_and_sidecar(self):
        tmp = tempfile.mkdtemp(prefix="s4ref_test_")
        try:
            outp = os.path.join(tmp, "r.csv.gz")
            rcode = s4.main(["--data", "NQ_1h", "--bars", "800", "--skip", "100", "--out", outp, "--quiet",
                             "--dump-htf"])
            self.assertEqual(rcode, 0)
            df, meta = rc.read_outputs(outp)
            self.assertEqual(len(df), 700)
            self.assertEqual(meta["reference"], "ref_s4_htf_levels")
            self.assertEqual(meta["inputs"][0]["skip"], 100)
            self.assertEqual(meta["inputs"][0]["sha256"], rc.sha256_file(path("NQ_1h")))
            self.assertIn("pdH", meta["exact_columns"])
            self.assertEqual(meta["summary"]["agg"], "session")
            self.assertTrue(os.path.isfile(outp.replace(".csv.gz", ".htf_D.csv.gz")))
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                s4.main(["--data", "NQ_1h", "--params", '{"bogus": 1}', "--quiet", "--out", outp])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


# =====================================================================================================
# 5. PineTS integration (independent probe)
# =====================================================================================================
MAP = [("pdH", "pdH"), ("pdL", "pdL"), ("pdT", "pdT"), ("newD", "newD"), ("newD_raw", "newD"), ("newD_chg", "newD"),
       ("pwH", "pwH"), ("pwL", "pwL"), ("pwT", "pwT"), ("newW", "newW"), ("newW_raw", "newW"),
       ("pmH", "pmH"), ("pmL", "pmL"), ("pmT", "pmT"), ("newM", "newM"), ("newM_raw", "newM"),
       ("h1_240", "h1_240"), ("l1_240", "l1_240"), ("t1_240", "t1_240"), ("new_240", "new_240"),
       ("new_240_raw", "new_240"), ("new_240_chg", "new_240"),
       ("h1_60", "h1_60"), ("l1_60", "l1_60"), ("t1_60", "t1_60"), ("new_60", "new_60")]


@unittest.skipUnless(HARNESS_OK, "node or apex/validation/pine/node_modules/pinets not available")
class TestPineTSIntegration(unittest.TestCase):
    RUNS = [("NQ_1h", "60", "NQ", None, 2200, 300), ("ES_5m", "5", "ES", None, 5000, 700),
            ("BTC_1h", "60", "BTC", None, None, 128500), ("NQ_1h", "60", "NQ", "grid", 1500, None)]

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="s4ref_pinets_")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def run_one(self, sym_tf, tf, sym, agg, bars, skip):
        if not os.path.isfile(path(sym_tf)):
            self.skipTest(f"{sym_tf} not built")
        tag = f"{sym_tf}_{agg}_{bars}_{skip}"
        js = os.path.join(self.tmp, tag + ".json")
        cmd = [NODE, rc.RUN_PINETS, "--script", PROBE, "--data", path(sym_tf), "--tf", tf, "--symbol", sym,
               "--out", js, "--quiet"]
        if agg:
            cmd += ["--agg", agg]
        if bars:
            cmd += ["--bars", str(bars)]
        if skip:
            cmd += ["--skip", str(skip)]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(js) as f:
            meta = json.load(f)["meta"]
        self.assertEqual((meta["missing_timeframes"], meta["unknown_tickers"]), ([], []))
        out, summ, df = s4.compute(sym_tf, tf, sym, bars, skip, agg=agg, extra_tfs=["240", "60"])
        refp = os.path.join(self.tmp, tag + ".csv.gz")
        rc.write_outputs(out, refp, {"input": df.attrs["input"], "reference": "s4 probe integration test"})
        res = cp.compare(js, refp, MAP, exact=[c for _, c in MAP], warmup=0)
        self.assertTrue(res.ok, res.text())
        self.assertEqual(sum(c.compared for c in res.columns), len(MAP) * len(out))
        return summ

    def test_nq_session_skip(self):
        s = self.run_one(*self.RUNS[0])
        self.assertEqual(s["agg"], "session")

    def test_es_5m_session(self):
        self.run_one(*self.RUNS[1])

    def test_btc_grid_history(self):
        s = self.run_one(*self.RUNS[2])
        self.assertEqual(s["agg"], "grid")

    def test_nq_forced_grid(self):
        self.run_one(*self.RUNS[3])


# =====================================================================================================
# 6. Verifier additions (independent verification, 2026-12-06)
# =====================================================================================================
def session_bucket_levels(df: pd.DataFrame, tz: str, start_h: int, minutes: int):
    """Intraday HTF buckets written by the verifier from the harness rule (OFFLINE_TOOLCHAIN --agg session): the
    trading date is the local date of (local wall clock + (24 - start_h) h); buckets of `minutes` are anchored at the
    session open = the local start_h:00 of the day before the trading date. Returns (H, L, T) of the previous bucket
    and the docs-rule flag, per bar."""
    t = df["time"].to_numpy(np.int64)
    local = pd.to_datetime(t, unit="ms", utc=True).tz_convert(tz).tz_localize(None)
    td = (local + pd.to_timedelta(24 - start_h, unit="h")).normalize()
    so = (td - pd.Timedelta(days=1) + pd.Timedelta(hours=start_h)).tz_localize(tz).tz_convert("UTC")
    so_ms = so.tz_convert(None).to_numpy().astype("datetime64[ms]").astype(np.int64)
    step = minutes * 60_000
    key = so_ms + (t - so_ms) // step * step
    grp = np.r_[0, np.cumsum(key[1:] != key[:-1])]
    hi = df["high"].groupby(grp).max().to_numpy()
    lo = df["low"].groupby(grp).min().to_numpy()
    ft = df["time"].groupby(grp).first().to_numpy().astype(float)
    p = grp - 1
    ok = p >= 0
    q = np.maximum(p, 0)
    T = np.where(ok, ft[q], np.nan)
    prev = np.r_[np.nan, T[:-1]]
    new = ~np.isnan(T) & ~np.isnan(prev) & (T != prev)
    return np.where(ok, hi[q], np.nan), np.where(ok, lo[q], np.nan), T, new


class TestVerifierAdditions(unittest.TestCase):
    """The card's flag check is at 240 and D; groups 3 and 5 cover D/W/M independently, this adds 240 (and 60 on ES)."""

    def test_intraday_buckets_independent(self):
        cases = [("NQ_1h", "America/Chicago", 17, ["240"]), ("ES_5m", "America/Chicago", 17, ["240", "60"]),
                 ("GC_1h", "America/New_York", 18, ["240"])]
        for sym_tf, tz, start_h, tfs in cases:
            if not os.path.isfile(path(sym_tf)):
                continue
            out, _, df = s4.compute(sym_tf)
            for tf in tfs:
                H, L, T, new = session_bucket_levels(df, tz, start_h, int(tf))
                for col, want in ((f"h1_{tf}", H), (f"l1_{tf}", L), (f"t1_{tf}", T), (f"new_{tf}", new)):
                    self.assertTrue(same(out[col], want), f"{sym_tf} {col}")
        # hand values, NQ 1h: bar 4 (Sunday 2025-03-23 17:00 CDT) shows the Friday 18:00-21:00 UTC bucket (bars 1-3),
        # and the first PDH is the partial Friday's high/low, not flagged (na -> value)
        if os.path.isfile(path("NQ_1h")):
            out, _, _ = s4.compute("NQ_1h")
            self.assertEqual((out.h1_240[4], out.l1_240[4], out.new_240[4]), (19977.5, 19812.75, 1))
            self.assertEqual((out.pdH[4], out.pdL[4], out.newD[4], out.newD[27], out.pdH[27]),
                             (19977.5, 19801.25, 0, 1, 20409.5))

    def test_equal_decided_in_seconds(self):
        # a chart TF spelled '1440' is EQUAL to 'D' (timeframe.in_seconds), so the level is the chart's own [1]
        days = [ms("2025-06-01T22:00Z") + k * DAY for k in range(10)]
        hi = np.arange(100.0, 110.0)
        out, summ = s4.htf_levels(chart_frame(days, hi, hi - 5), "1440", s4.symbol_info("ES"), extra_tfs=[])
        self.assertEqual(summ["tfs"]["D"]["relation"], "equal")
        self.assertTrue(same(out.pdH, rc.shift(hi)) and same(out.pdL, rc.shift(hi - 5)))
        self.assertEqual(int(out.newD.sum()), len(days) - 2)

    @unittest.skipUnless(os.path.isfile(path("NQ_1h")), "data lab files not built")
    def test_dump_htf_recorded_in_sidecar(self):
        tmp = tempfile.mkdtemp(prefix="s4ref_dump_")
        try:
            outp = os.path.join(tmp, "r.csv.gz")
            self.assertEqual(s4.main(["--data", "NQ_1h", "--bars", "300", "--out", outp, "--quiet", "--dump-htf"]), 0)
            _, meta = rc.read_outputs(outp)
            self.assertEqual(sorted(meta["htf_dumps"]), sorted(["D", "W", "M", "240"]))
            for p in meta["htf_dumps"].values():
                self.assertTrue(os.path.isfile(p), p)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    @unittest.skipUnless(HARNESS_OK and os.path.isfile(path("NQ_1h")), "node, PineTS or NQ_1h not available")
    def test_verifier_probe_and_planted_defects(self):
        probe = os.path.join(HERE, "fixtures", "s4_verifier_probe.pine")
        tmp = tempfile.mkdtemp(prefix="s4ref_vprobe_")
        try:
            js = os.path.join(tmp, "v.json")
            cmd = [NODE, rc.RUN_PINETS, "--script", probe, "--data", path("NQ_1h"), "--tf", "60", "--symbol", "NQ",
                   "--bars", "1500", "--out", js, "--quiet"]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
            self.assertEqual(r.returncode, 0, r.stderr)
            out, _, df = s4.compute("NQ_1h", bars=1500)
            refp = os.path.join(tmp, "v.csv.gz")
            rc.write_outputs(out, refp, {"input": df.attrs["input"], "reference": "s4 verifier probe test"})
            card = [("PDH [L1]", "pdH"), ("PDL [L1]", "pdL"), ("PWH [L1]", "pwH"), ("PWL [L1]", "pwL"),
                    ("PMH [L1]", "pmH"), ("PML [L1]", "pmL"), ("new D [L1]", "newD"), ("new W [L1]", "newW"),
                    ("new M [L1]", "newM"), ("new STF [L1]", "new_240"), ("pdT [L1]", "pdT"),
                    ("t STF [L1]", "t1_240"), ("h4", "h1_240"), ("l4", "l1_240")]
            res = cp.compare(js, refp, card, exact=[c for _, c in card], warmup=0)
            self.assertTrue(res.ok, res.text())
            # planted defects from the card (section 4 "usual causes"): an nz'd time[1] flag fires once more (the
            # first bar of the data's second D period), and a var copy refreshed on newD is na through that period
            neg = cp.compare(js, refp, [("NEG newD nz", "newD"), ("NEG pdH var", "pdH")], exact=["newD", "pdH"],
                             warmup=0)
            cols = {c.plot: c for c in neg.columns}
            first = int(np.argmax(~np.isnan(out.pdH.to_numpy())))
            first_new = int(np.argmax(out.newD.to_numpy() == 1))
            self.assertEqual((cols["NEG newD nz"].value_mismatch, cols["NEG newD nz"].first_bad_bar), (1, first))
            self.assertEqual(cols["NEG pdH var"].na_pine_only, first_new - first)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
