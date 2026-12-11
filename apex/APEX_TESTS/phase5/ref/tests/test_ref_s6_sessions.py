#!/usr/bin/env python3
"""Tests for ref_s6_sessions.py (stdlib unittest; the Phase 5 venv has no pytest).

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase5/ref/tests/test_ref_s6_sessions.py [-v]

1. Hand-computed fixtures (no data files): timestamp(tz, ...) across the US and UK switches (March and
   October/November), the London/Asia windows in ET in mismatch weeks, synthetic 1h charts for the four session
   cases (grid exact, straddled start with and without R7 intrabars, straddled end, data hole after the end,
   empty instance), the 30/60-minute slot index, THIN_WINDOW, the CME break calendar, trading time, k_j with the
   (t, t + H] edge, a break in progress at the bar's close (in the plan with k = 0: ARCH §20.2 R-26), HOLE net of
   the scheduled breaks (R-25), the CME-prefix template rule, the type -> template map (R-30), the bar-level gap
   check (including the "predicts nothing" loophole), the event parser (R-30: spaces, case, over-cap), the rejected-lines
   fixture (m = 2, no window), the MATH EX-26 window example and the evInH / evList edges.
2. The three-event fixture (tests/fixtures/s6_events3.txt): its expected bars were derived BY HAND
   (s6_events3.expected.json) and must equal the reference on every bar of ES 5m and NQ 1h.
3. Data-lab checks: every EXACT session H/L equals the E8 1-minute truth (NQ 1h with R7 = NQ 5m, ES 5m), the CME
   calendar matches the observed > 30-minute gaps on >= 99% of unlisted NQ 1h days, the London and Asia windows
   move in ET in the March and November DST weeks, the CME session open sits on the 30-minute UTC grid (so the
   harness's session-anchored 30m intrabars equal aggregate_ltf), prefix invariance and the --skip warm-up, the
   NQ 5m / NQ 1h boundary fixture (the bar closing at 17:00 ET has k = 0) and the EUREX symbol (no template).
4. CLI: the sidecar, and --check-pinets on a synthetic run_pinets.mjs JSON (PASS, FAIL, cannot check).
5. Integration (needs node + the PineTS harness; ~50 s): tests/fixtures/s6_probe.pine (an independent probe written
   from ARCH/MATH, not APEX_ULTIMATE.pine) run by run_pinets.mjs on NQ 1h (--lower NQ_5m@5, the event fixture via
   --inputs) and ES 5m --bars 8000, compared exactly with compare_pinets (sessIn, slotIdx, thinWin, the event
   columns) and with the reference's NY AM sessFinH/L/Code (R7 and APPROX).
Groups 2-5 skip, with a reason, when a data file, node or the harness is missing.
"""
from __future__ import annotations

import contextlib
import datetime as dt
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
import ref_s6_sessions as s6  # noqa: E402
import refcommon as rc  # noqa: E402

NAN = float("nan")
MIN = 60_000
HOUR = 3_600_000
FIX = os.path.join(HERE, "fixtures")
ET = "America/New_York"
NODE = shutil.which("node")
PROBE = os.path.join(FIX, "s6_probe.pine")
HARNESS_OK = NODE is not None and os.path.isfile(rc.RUN_PINETS) and os.path.isdir(
    os.path.join(os.path.dirname(rc.RUN_PINETS), "node_modules", "pinets"))


def utc(y, mo, d, h=0, mi=0):
    return int(dt.datetime(y, mo, d, h, mi, tzinfo=dt.timezone.utc).timestamp() * 1000)


def read_text(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def have(*ids):
    try:
        return all(os.path.exists(rc.data_path(i)) for i in ids)
    except Exception:  # noqa: BLE001
        return False


def chart(times, highs=None, lows=None):
    t = np.asarray(times, dtype=np.int64)
    h = np.arange(len(t), dtype=float) + 100.0 if highs is None else np.asarray(highs, float)
    lo = h - 10.0 if lows is None else np.asarray(lows, float)
    return pd.DataFrame({"time": t, "high": h, "low": lo})


def et_hours(t_ms):
    loc = pd.to_datetime(np.asarray(t_ms, np.int64), unit="ms", utc=True).tz_convert(ET)
    return sorted(set(loc.hour * 60 + loc.minute))


def cme_week_1h(y=2026, mo=2, sun=8):
    """Hourly CME bars (EST weeks: ET = UTC - 5) from Sunday 18:00 ET to Friday 16:00 ET (last bar), Mon-Thu
    17:00-18:00 ET halts removed."""
    out = []
    t = utc(y, mo, sun, 23)                       # Sunday 18:00 EST
    end = utc(y, mo, sun + 5, 21)                 # Friday 16:00 EST bar
    while t <= end:
        et_h = (t // HOUR - 5) % 24
        if et_h != 17:
            out.append(t)
        t += HOUR
    return np.array(out, dtype=np.int64)


# ---------------------------------------------------------------------------------------------------------------
# 1. Hand-computed fixtures
# ---------------------------------------------------------------------------------------------------------------
class TestTimeZones(unittest.TestCase):
    def test_timestamp_ny_dst(self):
        self.assertEqual(s6.local_to_utc_ms(ET, 2026, 3, 6, 9, 30), utc(2026, 3, 6, 14, 30))    # EST
        self.assertEqual(s6.local_to_utc_ms(ET, 2026, 3, 9, 9, 30), utc(2026, 3, 9, 13, 30))    # EDT (switch 03-08)
        self.assertEqual(s6.local_to_utc_ms(ET, 2025, 10, 31, 9, 30), utc(2025, 10, 31, 13, 30))  # EDT
        self.assertEqual(s6.local_to_utc_ms(ET, 2025, 11, 3, 9, 30), utc(2025, 11, 3, 14, 30))  # EST (switch 11-02)

    def test_timestamp_london_tokyo(self):
        L = "Europe/London"
        self.assertEqual(s6.local_to_utc_ms(L, 2026, 3, 27, 7, 0), utc(2026, 3, 27, 7))         # GMT
        self.assertEqual(s6.local_to_utc_ms(L, 2026, 3, 30, 7, 0), utc(2026, 3, 30, 6))         # BST (switch 03-29)
        self.assertEqual(s6.local_to_utc_ms(L, 2025, 10, 24, 7, 0), utc(2025, 10, 24, 6))       # BST
        self.assertEqual(s6.local_to_utc_ms(L, 2025, 10, 27, 7, 0), utc(2025, 10, 27, 7))       # GMT (switch 10-26)
        for d in (dt.date(2025, 7, 1), dt.date(2026, 1, 15)):                                    # Tokyo: no DST
            self.assertEqual(s6.local_to_utc_ms("Asia/Tokyo", d.year, d.month, d.day, 9, 0),
                             utc(d.year, d.month, d.day, 0))

    def test_pinets_rule_agrees_on_every_used_local_time(self):
        """PineTS's naive-instant offset differs from zoneinfo only inside switch hours: never at a session
        boundary, a CME halt/weekend time or 08:30/10:00/14:00, on any day of 2025-2026."""
        times = {ET: [(9, 30), (12, 0), (13, 30), (16, 0), (17, 0), (18, 0), (8, 30), (10, 0), (14, 0)],
                 "Europe/London": [(7, 0), (10, 0)], "Asia/Tokyo": [(9, 0), (13, 0)]}
        d = dt.date(2025, 1, 1)
        while d <= dt.date(2026, 12, 31):
            for tz, hm in times.items():
                for h, m in hm:
                    self.assertEqual(s6.local_to_utc_ms(tz, d.year, d.month, d.day, h, m, "zoneinfo"),
                                     s6.local_to_utc_ms(tz, d.year, d.month, d.day, h, m, "pinets"), (tz, d, h, m))
            d += dt.timedelta(days=1)

    def test_london_and_asia_in_et_across_switches(self):
        lon, asia = s6.SESSIONS[1], s6.SESSIONS[0]
        cases = [  # (bar time, London S in ET hour, Asia S in ET hour of the previous ET evening)
            (utc(2026, 3, 6, 12), 2, 19),    # before both switches: EST / GMT
            (utc(2026, 3, 12, 12), 3, 20),   # mismatch week: EDT / GMT
            (utc(2026, 3, 31, 12), 2, 20),   # aligned: EDT / BST
            (utc(2025, 10, 29, 12), 3, 20),  # autumn mismatch: EDT / GMT
            (utc(2025, 11, 4, 12), 2, 19),   # aligned: EST / GMT
        ]
        for t, lon_h, asia_h in cases:
            _, S, E = s6.session_bounds_for_bars(np.array([t]), lon)
            self.assertEqual(et_hours(S), [lon_h * 60], pd.Timestamp(t, unit="ms"))
            self.assertEqual(int(E[0] - S[0]), 3 * HOUR)
            # the Asia instance of the Tokyo date of t + 9 h ... take a bar 1 h after Tokyo 09:00
            tt = s6.local_to_utc_ms("Asia/Tokyo", *pd.Timestamp(t, unit="ms").date().timetuple()[:3], 10, 0)
            _, S, E = s6.session_bounds_for_bars(np.array([tt]), asia)
            self.assertEqual(et_hours(S), [asia_h * 60])
            self.assertEqual(int(E[0] - S[0]), 4 * HOUR)


class TestSessionLevels(unittest.TestCase):
    """NY AM 09:30-12:00 ET on Tuesday 2026-02-10 (EST): S = 14:30 UTC, E = 17:00 UTC."""
    S, E = utc(2026, 2, 10, 14, 30), utc(2026, 2, 10, 17)

    def nyam(self, df, tf=60, **kw):
        res, inst = s6.session_levels(df, tf, (s6.SESSIONS[2],), **kw)
        return res, inst

    def test_straddled_start_approx_then_r7(self):
        times = [utc(2026, 2, 10, h) for h in (13, 14, 15, 16, 17, 18)]
        highs = [100, 150, 110, 120, 200, 90]
        lows = [90, 80, 100, 105, 95, 85]
        df = chart(times, highs, lows)
        res, inst = self.nyam(df)
        # no intrabars: A1 = bars opening in [14:30, 17:00) = 15:00, 16:00 -> H 120, L 100; APPROX; final at 16:00
        self.assertEqual(inst.method.tolist(), [s6.METHOD_APPROX])
        self.assertEqual(res.sessFinCode.tolist()[3], 30.0)
        self.assertEqual((res.sessFinH[3], res.sessFinL[3]), (120.0, 100.0))
        self.assertTrue(np.isnan(res.sessFinHx[3]) and np.isnan(res.sessFinLx[3]))
        self.assertEqual(res.sessFinEA[3], 30.0)
        self.assertEqual(int(res.sessFinCode.notna().sum()), 1)
        self.assertTrue(np.isnan(res.sessH_nyam[2]) and res.sessH_nyam[3] == 120.0 and res.sessH_nyam[5] == 120.0)
        self.assertEqual(res.sessIn.tolist(), [0, 0, 4, 4, 0, 0])
        # R7 30m intrabars of the straddling 14:00 bar: 14:00 (h 150, l 80) is before S, 14:30 (h 130, l 99) inside
        ib = pd.DataFrame({"time": [utc(2026, 2, 10, 14), utc(2026, 2, 10, 14, 30)], "high": [150.0, 130.0],
                           "low": [80.0, 99.0]})
        res, inst = self.nyam(df, intrabars=ib)
        self.assertEqual(inst.method.tolist(), [s6.METHOD_LTF])
        self.assertEqual((res.sessFinHx[3], res.sessFinLx[3], res.sessFinCode[3], res.sessFinEA[3]),
                         (130.0, 99.0, 31.0, 31.0))
        self.assertEqual(int(inst.fin_lag_min[0]), 0)

    def test_grid_exact_london(self):
        # London 07:00-10:00 GMT = 07:00-10:00 UTC on 2026-02-10: hourly UTC bars are on the grid
        times = [utc(2026, 2, 10, h) for h in range(5, 12)]
        df = chart(times)
        res, inst = s6.session_levels(df, 60, (s6.SESSIONS[1],))
        self.assertEqual(inst.method.tolist(), [s6.METHOD_GRID])
        f = int(np.flatnonzero(res.sessFinCode.notna())[0])
        self.assertEqual(times[f], utc(2026, 2, 10, 9))            # the 09:00 bar closes at E = 10:00
        self.assertEqual((res.sessFinHx[f], res.sessFinLx[f]), (104.0, 92.0))  # bars 07, 08, 09 -> h 102..104
        self.assertEqual(res.sessFinCode[f], 22.0)

    def test_straddled_end_and_finalisation_bar(self):
        # 1h bars on :30 -> 14:30 15:30 16:30 (straddles E = 17:00) 17:30
        times = [utc(2026, 2, 10, 14, 30), utc(2026, 2, 10, 15, 30), utc(2026, 2, 10, 16, 30), utc(2026, 2, 10, 17, 30)]
        df = chart(times, [100, 110, 300, 400], [90, 95, 50, 40])
        res, inst = self.nyam(df)
        self.assertEqual(inst.method.tolist(), [s6.METHOD_APPROX])
        self.assertEqual(res.sessFinCode.tolist()[2], 30.0)        # final at the bar CONTAINING E (16:30-17:30)
        self.assertEqual(int(inst.fin_lag_min[0]), 30)
        self.assertEqual((res.sessFinH[2], res.sessFinL[2]), (300.0, 50.0))  # A1 keeps the whole 16:30 bar
        ib = pd.DataFrame({"time": [utc(2026, 2, 10, 16, 30), utc(2026, 2, 10, 17)], "high": [120.0, 300.0],
                           "low": [93.0, 50.0]})
        res, inst = self.nyam(df, intrabars=ib)
        self.assertEqual((res.sessFinHx[2], res.sessFinLx[2], res.sessFinCode[2]), (120.0, 90.0, 31.0))

    def test_hole_after_end_and_empty_instance(self):
        # data hole: bars 15:00 then 20:00 -> final at the first bar with time_close >= E (20:00), value from 15:00
        times = [utc(2026, 2, 10, 15), utc(2026, 2, 10, 20)]
        res, inst = self.nyam(chart(times, [111, 5], [101, 1]))
        self.assertTrue(np.isnan(res.sessFinCode[0]))
        self.assertEqual(res.sessFinCode[1], 32.0)                     # no bar straddles S or E: grid exact
        self.assertEqual((res.sessFinH[1], res.sessFinL[1]), (111.0, 101.0))
        self.assertEqual(int(inst.fin_lag_min[0]), 240)
        self.assertEqual(int(inst.method[0]), s6.METHOD_GRID)
        # empty: only the straddling 14:00 bar (no A1 member, no intrabars), then the next day
        times = [utc(2026, 2, 10, 13), utc(2026, 2, 10, 14), utc(2026, 2, 11, 1)]
        res, inst = self.nyam(chart(times))
        self.assertTrue(bool(inst.no_value[0]))
        self.assertEqual(int(res.sessFinCode.notna().sum()), 0)       # "skip": nothing finalises
        res, _ = self.nyam(chart(times), empty_instances="na")
        self.assertEqual(res.sessFinCode.tolist()[2], 30.0)
        self.assertTrue(np.isnan(res.sessFinH[2]))

    def test_grid_rule_switch(self):
        times = [utc(2026, 2, 10, h) for h in (13, 14, 15, 16)]
        _, inst = s6.session_levels(chart(times), 60, (s6.SESSIONS[2],), exact_rule="grid")
        self.assertEqual(inst.method.tolist(), [s6.METHOD_APPROX])   # 14:30 is not on the hourly grid either

    def test_long_tf_guard(self):
        with self.assertRaises(NotImplementedError):
            s6.session_levels(chart([utc(2026, 2, 10)]), 480)


class TestSlotsThin(unittest.TestCase):
    def test_slot_index(self):
        t5 = np.array([utc(2026, 2, 10, 14, 35), utc(2026, 3, 10, 13, 35), utc(2026, 2, 10, 4, 59)])
        self.assertEqual(s6.slot_index(t5, 5, "CME").tolist(), [19.0, 19.0, 47.0])  # 09:35 ET twice; 23:59 ET
        self.assertEqual(s6.slot_index(np.array([utc(2026, 2, 10, 15)]), 60, "CME").tolist(), [10.0])
        self.assertEqual(s6.slot_index(np.array([utc(2026, 2, 10, 15)]), 60, "CRYPTO").tolist(), [15.0])
        self.assertTrue(np.isnan(s6.slot_index(np.array([utc(2026, 2, 10, 15)]), 240, "CME")[0]))
        self.assertTrue(np.isnan(s6.slot_index(np.array([utc(2026, 2, 10, 15)]), 60, None)[0]))

    def test_thin_window(self):
        t = np.array([utc(2026, 2, 10, 20, 55), utc(2026, 2, 10, 21), utc(2026, 2, 10, 22, 55), utc(2026, 2, 10, 23),
                      utc(2026, 3, 10, 20)])                    # 15:55 16:00 17:55 18:00 EST; 16:00 EDT
        self.assertEqual(s6.thin_window(t, "CME").tolist(), [0, 1, 1, 0, 1])
        self.assertEqual(s6.thin_window(t, "CRYPTO").tolist(), [0] * 5)


class TestBreaks(unittest.TestCase):
    def test_cme_calendar_week(self):
        cal = s6.break_calendar("CME", utc(2026, 2, 9), utc(2026, 2, 15, 12))
        want = [(utc(2026, 2, d, 22), utc(2026, 2, d, 23), s6.BRK_HALT) for d in (9, 10, 11, 12)]
        want.append((utc(2026, 2, 13, 22), utc(2026, 2, 15, 23), s6.BRK_WEEKEND))
        got = [tuple(int(x) for x in r) for r in cal[["bs", "be", "type"]].itertuples(index=False)]
        self.assertEqual(got[-5:], want)
        self.assertEqual(len(s6.break_calendar("CRYPTO", utc(2026, 2, 9), utc(2026, 2, 15))), 0)
        fx = s6.break_calendar("FX", utc(2026, 2, 9), utc(2026, 2, 16))
        self.assertEqual([(int(r.bs), int(r.be)) for r in fx.itertuples()], [(utc(2026, 2, 13, 22), utc(2026, 2, 15, 22))])
        eq = s6.break_calendar("EQUITY", utc(2026, 2, 12), utc(2026, 2, 14))
        self.assertIn((utc(2026, 2, 12, 21), utc(2026, 2, 13, 14, 30), s6.BRK_OVERNIGHT),
                      [tuple(int(x) for x in r) for r in eq[["bs", "be", "type"]].itertuples(index=False)])

    def test_trading_time(self):
        bs = np.array([10, 30], dtype=np.int64)
        be = np.array([20, 50], dtype=np.int64)
        x = np.array([5, 10, 15, 20, 25, 30, 40, 50, 60], dtype=np.int64)
        self.assertEqual(s6.trading_time(x, bs, be).tolist(), [5, 10, 10, 10, 15, 20, 20, 20, 30])

    def test_offsets_on_a_cme_week(self):
        t = cme_week_1h()
        r = s6.break_offsets(t, 60, 60, "CME")
        loc = pd.to_datetime(t, unit="ms", utc=True).tz_convert(ET)

        def at(day, hour):
            return int(np.flatnonzero((loc.day == day) & (loc.hour == hour))[0])
        i = at(9, 16)                                   # Monday 16:00 ET: closes at the halt
        self.assertEqual((r["brkK1"][i], r["brkT1"][i]), (0.0, 1.0))
        self.assertEqual(r["brkK1"][at(9, 15)], 1.0)
        j = at(9, 18)                                   # Monday 18:00 ET (after the halt): Tue 22 h, Wed 45 h
        self.assertEqual((r["brkK1"][j], r["brkK2"][j], r["brkN"][j]), (22.0, 45.0, 2.0))
        self.assertTrue(np.isnan(r["brkK3"][j]))      # Thu halt at 68 > H - 1
        self.assertEqual(r["brkT"][j], 110.0)
        k = at(12, 18)                                  # Thursday 18:00 ET: Fri weekend (22), Mon halt (22 + 23)
        self.assertEqual((r["brkK1"][k], r["brkT1"][k], r["brkK2"][k], r["brkT2"][k]), (22.0, 2.0, 45.0, 1.0))
        f = at(13, 16)                                  # Friday 16:00 ET: the weekend right after
        self.assertEqual((r["brkK1"][f], r["brkT1"][f]), (0.0, 2.0))
        # (t, t + H] edge: k = H - 1 is in, k = H is out
        self.assertEqual(s6.break_offsets(t, 60, 23, "CME")["brkK1"][j], 22.0)
        self.assertTrue(np.isnan(s6.break_offsets(t, 60, 22, "CME")["brkK1"][j]))
        self.assertEqual(s6.break_offsets(t, 60, 22, "CME")["brkN"][j], 0.0)
        # MATH F-24 literal (calendar) k: equal for the first break, later breaks over-counted by the halt hour
        c = s6.break_offsets(t, 60, 60, "CME", k_rule="calendar")
        self.assertEqual((c["brkK1"][j], c["brkK2"][j]), (22.0, 46.0))
        self.assertEqual(s6.break_offsets(t, 60, 60, "CRYPTO")["brkN"].tolist(), [0.0] * len(t))
        self.assertTrue(np.isnan(s6.break_offsets(t, 60, 60, None)["brkN"]).all())

    def test_break_in_progress_is_in_the_plan(self):
        """ARCH §20.2 R-26 (MATH F-24, REG SES-04): a break belongs to the plan iff B_e >= the decision bar's
        time_close and B_s < the horizon end, so a break in progress at the close has k = 0. A print inside Tuesday's
        halt (17:00 ET bar, closes 18:00 = B_e) has that halt at k = 0, then Wednesday's at 23 (Tue 18:00 .. Wed
        17:00). ahead_rule "start" (the pre-ruling B_s >= time_close) skips it: Wednesday's at 23, Thursday's at 46."""
        t = np.sort(np.concatenate([cme_week_1h(), [utc(2026, 2, 10, 22)]]))
        i = int(np.flatnonzero(t == utc(2026, 2, 10, 22))[0])
        r = s6.break_offsets(t, 60, 60, "CME")
        self.assertEqual((r["brkK1"][i], r["brkT1"][i], r["brkK2"][i], r["brkT2"][i]), (0.0, 1.0, 23.0, 1.0))
        self.assertEqual((r["brkK1"][i - 1], r["brkT1"][i - 1]), (0.0, 1.0))   # the 16:00 bar: k = 0 (inclusive)
        st = s6.break_offsets(t, 60, 60, "CME", ahead_rule="start")
        self.assertEqual((st["brkK1"][i], st["brkK2"][i]), (23.0, 46.0))
        with self.assertRaises(ValueError):
            s6.break_offsets(t, 60, 60, "CME", ahead_rule="x")

    def test_bar_straddling_a_break_start(self):
        """R-26's cases: a CME 4h bar 14:00-18:00 ET (EST: 19:00-23:00 UTC) whose close falls at the halt's end, and
        the 15:30 bar of a 1h RTH equity chart (closes 16:30, inside the overnight break): the break in progress has
        k = 0 (N = 1); the pre-ruling "start" rule skipped it."""
        t4 = np.array([utc(2026, 2, 10, 15), utc(2026, 2, 10, 19), utc(2026, 2, 10, 23)], dtype=np.int64)
        r = s6.break_offsets(t4, 240, 20, "CME")
        self.assertEqual((r["brkK1"][1], r["brkT1"][1]), (0.0, 1.0))          # Tue halt 17:00-18:00, in progress
        self.assertEqual((r["brkK1"][0], r["brkK2"][1]), (1.0, 6.0))          # 10:00 bar closes 14:00; Wed halt 23 h
        self.assertEqual(s6.break_offsets(t4, 240, 20, "CME", ahead_rule="start")["brkK1"][1], 6.0)
        te = np.array([utc(2026, 2, 10, 19, 30), utc(2026, 2, 10, 20, 30), utc(2026, 2, 11, 14, 30)], dtype=np.int64)
        q = s6.break_offsets(te, 60, 20, "EQUITY")
        self.assertEqual((q["brkK1"][1], q["brkT1"][1]), (0.0, 3.0))          # 15:30 bar: Tue overnight, k = 0
        self.assertEqual((q["brkK1"][0], q["brkK2"][1]), (1.0, 7.0))          # 14:30 bar; Wed overnight 6.5 h on
        self.assertEqual(s6.break_offsets(te, 60, 20, "EQUITY", ahead_rule="start")["brkK1"][1], 7.0)

    def test_hole_net_of_scheduled_breaks(self):
        """ARCH §20.2 R-25 / MATH F-06 / REG DQ-02: HOLE iff the gap minus its overlap with the template's breaks
        > 4 h (strict). A CME week has none (halts and the weekend are scheduled); an unpredicted 5 h gap is one,
        exactly 4 h net is not; with no template (and on crypto) the weekend > 4 h gap is a HOLE."""
        t = cme_week_1h()
        self.assertEqual(int(s6.hole_flags(t, 60, "CME").sum()), 0)
        wk = np.concatenate([t, [utc(2026, 2, 15, 23)]])                       # Fri 16:00 bar .. Sun 18:00 bar
        h = s6.hole_flags(wk, 60, "CME")
        self.assertEqual((int(h.sum()), int(s6.hole_flags(wk, 60, None)[-1])), (0, 1))
        self.assertEqual(int(s6.hole_flags(wk, 60, "CRYPTO")[-1]), 1)
        self.assertEqual(int(s6.hole_flags(wk, 60, "CME", rule="dt").sum()), 1)
        loc = pd.to_datetime(t, unit="ms", utc=True).tz_convert(ET)
        # Wed 12:00-16:00 bars missing: gap 12:00 -> 17:00 (the halt starts) + halt + 18:00: 5 h net of the halt
        t5 = t[~((loc.day == 11) & (loc.hour >= 12) & (loc.hour <= 16))]
        h5 = s6.hole_flags(t5, 60, "CME")
        self.assertEqual(int(h5.sum()), 1)
        self.assertEqual(int(t5[np.flatnonzero(h5)[0]]), utc(2026, 2, 11, 23))   # the Wed 18:00 reopen bar
        t4 = t[~((loc.day == 11) & (loc.hour >= 13) & (loc.hour <= 16))]         # 4 h net: not a HOLE
        self.assertEqual(int(s6.hole_flags(t4, 60, "CME").sum()), 0)
        self.assertEqual(int(s6.hole_flags(t4, 60, None).sum()), 1)              # 5 h calendar gap, no template
        self.assertEqual(s6.hole_flags(t[:1], 60, "CME").tolist(), [0])
        with self.assertRaises(ValueError):
            s6.hole_flags(t, 60, "CME", rule="x")

    def test_template_needs_cme_prefix(self):
        """ARCH §17.5 / A-42, MATH F-24, BUILD_PLAN S6: futures get the CME template only on a CME, CBOT, COMEX or
        NYMEX prefix (verifier fix: the default was the pre-R10 type-only rule)."""
        eurex = json.loads(read_text(os.path.join(rc.REPO, "apex", "validation", "python", "experiments",
                                                  "E12_tradeability", "r10", "r10c_sym_eurex.json")))
        self.assertIsNone(s6.template_for(eurex))
        self.assertEqual(s6.template_for(eurex, cme_requires_prefix=False), "CME")
        for sym in ("NQ", "ES", "YM", "GC", "CL"):
            self.assertEqual(s6.template_for(s6.symbol_info(sym)), "CME", sym)
        self.assertEqual(s6.template_for(s6.symbol_info("BTC")), "CRYPTO")
        self.assertEqual(s6.template_for(s6.symbol_info("EURUSD")), "FX")
        # ARCH §20.2 R-30 type map: stock, fund, dr, index -> EQUITY; any other type -> none
        for ty, want in (("stock", "EQUITY"), ("fund", "EQUITY"), ("dr", "EQUITY"), ("index", "EQUITY"),
                         ("forex", "FX"), ("crypto", "CRYPTO"), ("spot", None), ("cfd", None), ("economic", None)):
            self.assertEqual(s6.template_for({"type": ty, "prefix": "X"}), want, ty)

    def test_gap_check_bars(self):
        t = cme_week_1h()
        k1 = s6.break_offsets(t, 60, 60, "CME")["brkK1"]
        g = s6.gap_check_bars(t, 60, k1, "CME")
        self.assertTrue(g["pass"])
        self.assertEqual((g["days_listed"], g["share_all_days"]), (0, 1.0))
        self.assertEqual(g["bars_both"], 4)            # Mon-Thu halts (the Friday bar is the last bar)
        # an early close on Wednesday (bars 13:00-16:00 ET missing) and a print inside Tuesday's halt
        loc = pd.to_datetime(t, unit="ms", utc=True).tz_convert(ET)
        keep = ~((loc.day == 11) & (loc.hour >= 13) & (loc.hour <= 16))
        t2 = np.sort(np.concatenate([t[keep], [utc(2026, 2, 10, 22)]]))
        k2 = s6.break_offsets(t2, 60, 60, "CME")["brkK1"]
        g = s6.gap_check_bars(t2, 60, k2, "CME")
        self.assertEqual(g["listed_days"], ["2026-02-11"])
        self.assertEqual(g["failing_unlisted_days"], ["2026-02-10"])
        # the 16:00 bar predicts the halt, and so does the 17:00 print inside it (R-26: the halt in progress has
        # k = 0); neither is followed by a gap, so both are unobserved breaks and the day fails
        self.assertEqual(len(g["unobserved_breaks"]), 2)
        self.assertFalse(g["pass"])
        k2s = s6.break_offsets(t2, 60, 60, "CME", ahead_rule="start")["brkK1"]
        self.assertEqual(len(s6.gap_check_bars(t2, 60, k2s, "CME")["unobserved_breaks"]), 1)
        # a series that predicts nothing cannot excuse every gap day when the reference's listed days are given
        none = np.full(len(t), np.nan)
        self.assertTrue(s6.gap_check_bars(t, 60, none, "CME")["pass"])            # self-listed: the loophole
        self.assertFalse(s6.gap_check_bars(t, 60, none, "CME", listed_days=[])["pass"])


class TestEvents(unittest.TestCase):
    def test_parser(self):
        text = ("2026-01-28 14:00 A-FOMC\n  2026-02-11 08:30 a  \r\n\n2026-02-30 08:30 A\n2026-02-11 24:00 B\n"
                "2026-02-11 08:30 F\nnot an event\n2026-02-11 8:30 A\n2026-03-11 10:00   B\n"
                "2026-03-12   09:00  a-fomc\n2026-03-13\t10:00 B")
        ev, rep = s6.parse_events(text)
        self.assertEqual(ev, [(utc(2026, 1, 28, 19), "A-FOMC"), (utc(2026, 2, 11, 13, 30), "A"),
                              (utc(2026, 3, 11, 14), "B"), (utc(2026, 3, 12, 13), "A-FOMC")])  # R-30: spaces, case
        self.assertEqual([r["why"] for r in rep["rejected"]], ["date", "time", "tier", "format", "format", "format"])
        ev, _ = s6.parse_events(text, accept_f_alias=True)
        self.assertIn((utc(2026, 2, 11, 13, 30), "A-FOMC"), ev)
        # R-30: valid lines beyond 200 are rejected and counted ("over the 200 cap"); "drop" = the first version
        over = "\n".join(f"2026-01-{1 + i % 28:02d} 10:00 B" for i in range(205)) + "\nbad line"
        ev, rep = s6.parse_events(over)
        self.assertEqual((len(ev), rep["valid"], rep["dropped_over_cap"]), (200, 205, 5))
        self.assertEqual([r["why"] for r in rep["rejected"]], ["cap"] * 5 + ["format"])
        ev, rep = s6.parse_events(over, over_cap="drop")
        self.assertEqual((len(ev), rep["dropped_over_cap"], len(rep["rejected"])), (200, 5, 1))
        with self.assertRaises(ValueError):
            s6.parse_events(over, over_cap="x")
        self.assertEqual(s6.parse_events("")[0], [])

    def test_ex26(self):
        """MATH F-25 EX-26: 5m bars, FOMC 14:00."""
        e = [(s6.local_to_utc_ms(ET, 2026, 1, 28, 14, 0), "A-FOMC")]
        a = np.array([s6.local_to_utc_ms(ET, 2026, 1, 28, h, m) for h, m in
                      ((13, 55), (14, 0), (14, 15), (15, 55), (16, 0), (13, 50), (14, 10))])
        self.assertEqual(s6.event_codes(a, a + 5 * MIN, e).tolist(), [2, 2, 1, 1, 0, 0, 2])
        b = [(s6.local_to_utc_ms(ET, 2026, 1, 28, 14, 0), "B")]     # B: [13:58, 14:15), MARGINAL only
        self.assertEqual(s6.event_codes(a, a + 5 * MIN, b).tolist(), [1, 1, 0, 0, 0, 0, 1])

    def test_rejected_lines_apply_no_window(self):
        """BUILD_PLAN S6: a fixture with one malformed line and one unknown tier letter (E12's "F") reports m = 2
        rejected and applies no window for either (tests/fixtures/s6_events_bad.txt)."""
        txt = read_text(os.path.join(FIX, "s6_events_bad.txt"))
        ev, rep = s6.parse_events(txt)
        self.assertEqual((len(ev), [r["why"] for r in rep["rejected"]]), (1, ["format", "tier"]))
        t = np.arange(utc(2026, 2, 11, 6), utc(2026, 2, 14), 5 * MIN, dtype=np.int64)
        one = s6.event_state(t, 5, 60, s6.parse_events("2026-02-11 08:30 A")[0])
        got = s6.event_state(t, 5, 60, ev)
        for c in ("evDecision", "evEntry1", "evEntry2", "evInH", "ev", "evList"):
            np.testing.assert_array_equal(got[c], one[c], err_msg=c)
        late = t >= utc(2026, 2, 12)                     # every bar near the two rejected lines' times
        self.assertEqual(int(got["ev"][late].sum()), 0)

    def test_inh_and_list_edges(self):
        e = s6.local_to_utc_ms(ET, 2026, 1, 28, 14, 0)
        t = np.array([e - 5 * MIN, e - 6 * MIN, e - 305 * MIN, e - 306 * MIN, e, e + 5 * MIN], dtype=np.int64)
        st = s6.event_state(t, 5, 60, [(e, "A")])
        self.assertEqual(st["evInH"].tolist(), [0, 1, 1, 0, 0, 0])     # e in (time_close, time_close + 60 * 5 min]
        self.assertEqual(st["evList"].tolist(), [0, 0, 0, 0, 0, 2])    # STALE once every event < the bar's open
        self.assertEqual(st["ev"][0], 1000 * 2 + 100 * 2 + 10 * 2)       # e - 5 min: decision and both entries POOR
        self.assertEqual(s6.event_state(t, 5, 60, [])["evList"].tolist(), [1] * 6)


# ---------------------------------------------------------------------------------------------------------------
# 2. The three-event fixture
# ---------------------------------------------------------------------------------------------------------------
class TestThreeEventFixture(unittest.TestCase):
    def check(self, data, tf):
        ex = json.loads(read_text(os.path.join(FIX, "s6_events3.expected.json")))
        txt = read_text(os.path.join(FIX, ex["events_file"]))
        out, summ, _, _ = s6.compute(data, events_text=txt)
        self.assertEqual(summ["H"], ex["H"])
        self.assertEqual(summ["events"]["parse"]["kept"], 3)
        loc = pd.to_datetime(out.time.to_numpy(np.int64), unit="ms", utc=True).tz_convert(ET).tz_localize(None)
        for col, ranges in ex["tf"][tf].items():
            want = np.zeros(len(out), dtype=np.int64)
            for a, b, code in ranges:
                want[(loc >= pd.Timestamp(a)) & (loc < pd.Timestamp(b))] = code
            self.assertGreater(int((want > 0).sum()), 0, col)
            np.testing.assert_array_equal(out[col].to_numpy(np.int64), want, err_msg=f"{data} {col}")
        stale = np.where(loc > pd.Timestamp(ex["stale_after"]), 2, 0)
        np.testing.assert_array_equal(out.evList.to_numpy(np.int64), stale)
        packed = 1000 * out.evDecision + 100 * out.evEntry1 + 10 * out.evEntry2 + out.evInH
        np.testing.assert_array_equal(out.ev.to_numpy(), packed.to_numpy())

    @unittest.skipUnless(have("ES_5m"), "ES_5m data missing")
    def test_es_5m(self):
        self.check("ES_5m", "5")

    @unittest.skipUnless(have("NQ_1h"), "NQ_1h data missing")
    def test_nq_1h(self):
        self.check("NQ_1h", "60")


# ---------------------------------------------------------------------------------------------------------------
# 3. Data-lab checks
# ---------------------------------------------------------------------------------------------------------------
class TestDataLab(unittest.TestCase):
    @unittest.skipUnless(have("NQ_1h", "NQ_5m", "NQ_1m"), "NQ data missing")
    def test_nq_1h_exact_equals_e8_truth(self):
        _, summ, _, inst = s6.compute("NQ_1h", ltf="NQ_5m", truth="NQ_1m")
        tr = summ["truth"]["per_session"]
        n = 0
        for k, cell in tr.items():
            self.assertEqual(cell["exact"]["equal"], cell["exact"]["n"], (k, cell["exact"]["differ"]))
            n += cell["exact"]["n"]
        self.assertGreaterEqual(n, 240)
        self.assertGreater(tr["nyam"]["r7"]["n"], 50)                  # NY sessions exact only through R7
        self.assertEqual(summ["sessions"]["asia"]["approx"] + summ["sessions"]["london"]["approx"], 0)

    @unittest.skipUnless(have("ES_5m", "ES_1m"), "ES data missing")
    def test_es_5m_exact_equals_e8_truth(self):
        _, summ, _, _ = s6.compute("ES_5m", truth="ES_1m")
        for k, cell in summ["truth"]["per_session"].items():
            self.assertEqual(cell["exact"]["equal"], cell["exact"]["n"], k)
            self.assertGreaterEqual(cell["grid"]["n"], 55, k)        # 5m divides every boundary: all on the grid
            self.assertEqual(cell["approx"]["n"], 0)

    @unittest.skipUnless(have("NQ_1h"), "NQ_1h data missing")
    def test_nq_1h_gap_acceptance(self):
        out, summ, _, _ = s6.compute("NQ_1h")
        b = summ["gap_check"]["bar_check"]
        self.assertTrue(b["pass"], b["failing_unlisted_days"])
        self.assertGreaterEqual(b["share_unlisted_days"], 0.99)
        for d in ("2025-07-04", "2025-11-27", "2025-12-24", "2026-01-19"):   # US holidays / early closes
            self.assertIn(d, b["listed_days"])
        self.assertEqual(b["failing_unlisted_days"], ["2026-03-18"])           # a 1-volume print inside the halt

    @unittest.skipUnless(have("NQ_5m", "NQ_1h"), "NQ data missing")
    def test_boundary_fixture_nq(self):
        """BUILD_PLAN S6 boundary fixture: every bar that closes at 17:00 ET (NQ 5m 16:55, NQ 1h 16:00) has that
        day's halt with k = 0, and the Friday bar has the weekend."""
        for data, hh, mm, n_min in (("NQ_5m", 16, 55, 55), ("NQ_1h", 16, 0, 250)):
            out, _, _, _ = s6.compute(data)
            loc = pd.to_datetime(out.time.to_numpy(np.int64), unit="ms", utc=True).tz_convert(ET)
            m = (loc.hour == hh) & (loc.minute == mm)
            fri = loc.day_of_week == 4
            self.assertGreaterEqual(int(m.sum()), n_min, data)
            np.testing.assert_array_equal(out.brkK1.to_numpy(float)[m], 0.0, err_msg=data)
            np.testing.assert_array_equal(out.brkT1.to_numpy(float)[m], np.where(fri[m], 2.0, 1.0), err_msg=data)

    @unittest.skipUnless(have("NQ_1h"), "NQ_1h data missing")
    def test_non_cme_futures_symbol(self):
        """BUILD_PLAN S6: --symbol-info r10c_sym_eurex.json gets no CME template: no halt, thin multiplier off, gap
        risk INCOMPLETE (brk* na); the sessions do not depend on the template."""
        eurex = os.path.join(rc.REPO, "apex", "validation", "python", "experiments", "E12_tradeability", "r10",
                             "r10c_sym_eurex.json")
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "e.csv.gz")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(s6.main(["--data", "NQ_1h", "--bars", "1500", "--symbol-info", eurex, "--out", path,
                                          "--quiet"]), 0)
            e = pd.read_csv(path)
            summ = json.loads(read_text(os.path.join(td, "e.summary.json")))
        self.assertIsNone(summ["template"])
        self.assertEqual(summ["syminfo_prefix"], "EUREX")
        for c in ("brkN", "brkK1", "brkK2", "brkK3", "brkT"):
            self.assertTrue(e[c].isna().all(), c)
        self.assertEqual(int(e.thinWin.sum()), 0)
        cme, _, _, _ = s6.compute("NQ_1h", bars=1500)
        self.assertGreater(int(cme.thinWin.sum()), 0)
        self.assertGreater(int((cme.brkK1 == 0).sum()), 0)
        np.testing.assert_array_equal(e.sessIn.to_numpy(), cme.sessIn.to_numpy())

    @unittest.skipUnless(have("NQ_1h"), "NQ_1h data missing")
    def test_dst_weeks_nq_1h(self):
        out, _, _, _ = s6.compute("NQ_1h")
        loc = pd.to_datetime(out.time.to_numpy(np.int64), unit="ms", utc=True).tz_convert(ET)
        lon = (out.sessIn.to_numpy() >> 1) & 1
        asia = out.sessIn.to_numpy() & 1
        weeks = {  # ET date range -> London member ET hours, Asia member ET hours
            ("2025-03-24", "2025-03-28"): ([3, 4, 5], [20, 21, 22, 23]),       # mismatch: EDT / GMT
            ("2025-03-31", "2025-04-04"): ([2, 3, 4], [20, 21, 22, 23]),       # aligned
            ("2025-10-27", "2025-10-31"): ([3, 4, 5], [20, 21, 22, 23]),       # mismatch: EDT / GMT
            ("2025-11-03", "2025-11-07"): ([2, 3, 4], [19, 20, 21, 22]),       # EST / GMT
            ("2026-03-09", "2026-03-13"): ([3, 4, 5], [20, 21, 22, 23]),
            ("2026-03-30", "2026-04-03"): ([2, 3, 4], [20, 21, 22, 23]),
        }
        for (a, b), (lh, ah) in weeks.items():
            m = (loc.strftime("%Y-%m-%d") >= a) & (loc.strftime("%Y-%m-%d") <= b)
            self.assertEqual(sorted(set(loc.hour[m & (lon == 1)])), lh, (a, "London"))
            self.assertEqual(sorted(set(loc.hour[m & (asia == 1)])), ah, (a, "Asia"))

    @unittest.skipUnless(have("ES_5m"), "ES_5m data missing")
    def test_dst_week_es_5m_and_prefix_skip(self):
        out, summ, _, _ = s6.compute("ES_5m")
        loc = pd.to_datetime(out.time.to_numpy(np.int64), unit="ms", utc=True).tz_convert(ET)
        nyam = (out.sessIn.to_numpy() >> 2) & 1
        for day in ("2026-03-06", "2026-03-09", "2026-03-30"):
            m = (loc.strftime("%Y-%m-%d") == day) & (nyam == 1)
            mins = loc.hour[m] * 60 + loc.minute[m]
            self.assertEqual((int(mins.min()), int(mins.max())), (570, 715), day)   # 09:30 .. 11:55 ET
        lon = (out.sessIn.to_numpy() >> 1) & 1
        m = (loc.strftime("%Y-%m-%d") == "2026-03-10") & (lon == 1)
        self.assertEqual((int(loc.hour[m].min()), int(loc.hour[m].max())), (3, 5))      # mismatch week
        # prefix invariance (every output is causal)
        pre, _, _, _ = s6.compute("ES_5m", bars=3000)
        for c in s6.EXACT_COLUMNS:
            np.testing.assert_array_equal(pre[c].to_numpy(float), out[c].to_numpy(float)[:3000], err_msg=c)
        # --skip: the per-bar outputs equal the full run from the warm-up on (held levels excepted)
        sk, ssum, _, _ = s6.compute("ES_5m", skip=5000)
        w = ssum["sessions_warmup_bars"]
        self.assertGreater(w, 0)
        cols = [c for c in s6.EXACT_COLUMNS if not c.startswith(("sessH_", "sessL_", "sessX_"))]
        for c in cols:
            np.testing.assert_array_equal(sk[c].to_numpy(float)[w:], out[c].to_numpy(float)[5000 + w:], err_msg=c)

    @unittest.skipUnless(have("NQ_5m"), "NQ_5m data missing")
    def test_cme_session_open_on_30m_grid(self):
        """run_pinets aggregates the R7 30m intrabars from 5m anchored at the CME session open (17:00
        America/Chicago); it is a whole UTC hour on every date, so the anchored buckets equal aggregate_ltf's."""
        low = rc.load("NQ_5m")
        days = pd.to_datetime(low.time, unit="ms", utc=True).dt.tz_convert("America/Chicago").dt.date.unique()
        for d in days:
            self.assertEqual(s6.local_to_utc_ms("America/Chicago", d.year, d.month, d.day, 17, 0) % (30 * MIN), 0)
        ib = s6.aggregate_ltf(low, 30, 5)   # one bucket per 30-minute UTC grid cell; time = its first sub-bar
        t = low.time.to_numpy(np.int64)
        self.assertEqual(len(ib), len(np.unique(t // (30 * MIN))))
        self.assertTrue((ib.time.to_numpy(np.int64) // (30 * MIN) == np.unique(t // (30 * MIN))).all())


# ---------------------------------------------------------------------------------------------------------------
# 4. CLI
# ---------------------------------------------------------------------------------------------------------------
@unittest.skipUnless(have("NQ_1h"), "NQ_1h data missing")
class TestCli(unittest.TestCase):
    def test_cli_and_check_pinets(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "r.csv.gz")
            with contextlib.redirect_stdout(io.StringIO()):
                rcode = s6.main(["--data", "NQ_1h", "--bars", "2000", "--events",
                                 os.path.join(FIX, "s6_events3.txt"), "--out", path, "--quiet"])
            self.assertEqual(rcode, 0)
            meta = json.loads(read_text(os.path.join(td, "r.meta.json")))
            self.assertEqual(meta["output"]["rows"], 2000)
            self.assertIn("evInH", meta["exact_columns"])
            self.assertIn("evRejected", meta["exact_columns"])
            self.assertEqual(len(meta["inputs"]), 2)                    # chart + event list
            ref = pd.read_csv(path)
            self.assertEqual((ref.evParsed.unique().tolist(), ref.evRejected.unique().tolist()), ([3], [0]))
            summ = json.loads(read_text(os.path.join(td, "r.summary.json")))
            self.assertTrue(summ["gap_check"]["bar_check"]["pass"])

            def pj(k1, sha=meta["inputs"][0]["sha256"]):
                p = os.path.join(td, "p.json")
                with open(p, "w") as fh:
                    json.dump({"meta": {"data_sha256": sha}, "times": ref.time.tolist(),
                               "plots": {"brkK1": [None if np.isnan(x) else x for x in k1]}}, fh)
                return p
            args = ["--data", "NQ_1h", "--bars", "2000", "--out", os.path.join(td, "r2.csv.gz"), "--quiet"]
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(s6.main(args + ["--check-pinets", pj(ref.brkK1.to_numpy(float))]), 0)
                self.assertEqual(s6.main(args + ["--check-pinets", pj(np.full(len(ref), np.nan))]), 1)
                self.assertEqual(s6.main(args + ["--check-pinets", pj(ref.brkK1.to_numpy(float), "0" * 64)]), 2)


# ---------------------------------------------------------------------------------------------------------------
# 5. Integration with PineTS (independent probe)
# ---------------------------------------------------------------------------------------------------------------
@unittest.skipUnless(HARNESS_OK, "node or apex/validation/pine/node_modules/pinets not available")
class TestPinetsProbe(unittest.TestCase):
    RUNS = (  # data, tf, symbol, extra run_pinets args, reference kwargs
        ("NQ_1h", "60", "NQ", ["--lower", "NQ_5m.csv.gz@5"], {"ltf": "NQ_5m"}),
        ("ES_5m", "5", "ES", ["--bars", "8000"], {"bars": 8000}),
    )

    def run_one(self, data, tf, sym, extra, kw):
        if not have(data, *([kw["ltf"]] if "ltf" in kw else [])):
            self.skipTest(f"{data} data missing")
        with tempfile.TemporaryDirectory() as td:
            inputs = os.path.join(td, "in.json")
            with open(inputs, "w") as fh:
                json.dump({"evText": read_text(os.path.join(FIX, "s6_events3.txt"))}, fh)
            out = os.path.join(td, "p.json")
            extra = [os.path.join(rc.DATA_DIR, x) if x.endswith("@5") else x for x in extra]
            cmd = [NODE, rc.RUN_PINETS, "--script", PROBE, "--data", rc.data_path(data), "--tf", tf, "--symbol", sym,
                   "--agg", "session", "--inputs", inputs, "--out", out, "--quiet"] + extra
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
            self.assertEqual(r.returncode, 0, r.stderr[-2000:])
            ref, summ, chart, _ = s6.compute(data, events_text=read_text(os.path.join(FIX, "s6_events3.txt")), **kw)
            refp = os.path.join(td, "r.csv.gz")
            rc.write_outputs(ref, refp, {"input": chart.attrs["input"]})
            cols = ["sessIn", "slotIdx", "thinWin", "evDecision", "evEntry1", "evEntry2", "evInH", "evList"]
            res = cp.compare(out, refp, [(c, c) for c in cols], exact=cols, warmup=0)
            self.assertTrue(res.ok, res.text())
            with open(out) as fh:
                js = json.load(fh)
            self.assertEqual(js["times"], ref.time.tolist())
            code = ref.sessFinCode.to_numpy(float)
            ny = np.isfinite(code) & (np.floor(code / 10) == 3)
            w = summ["sessions_warmup_bars"]
            for pt, col in (("nyamFinH", "sessFinH"), ("nyamFinL", "sessFinL"), ("nyamFinCode", "sessFinCode")):
                p = np.array([NAN if v is None else v for v in js["plots"][pt]], dtype=float)[w:]
                q = np.where(ny, ref[col].to_numpy(float), NAN)[w:]
                np.testing.assert_array_equal(p, q, err_msg=f"{data} {pt}")
            return summ

    def test_nq_1h_r7_and_events(self):
        s = self.run_one(*self.RUNS[0])
        self.assertGreater(s["sessions"]["nyam"]["r7"], 50)

    def test_es_5m_g4_window(self):
        self.run_one(*self.RUNS[1])


if __name__ == "__main__":
    unittest.main()
