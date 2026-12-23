"""Unit tests of sutr_sessions.py (SUT-R M12 Session Engine, M14 Intermarket & Events). stdlib unittest; `python -I`.

Hand-computed fixtures cite the ARCH / MATH section they check. The cross-checks compare the provider with the Phase 5
reference ref_s6_sessions (session instances, sessIn, slots, THIN_WINDOW, break offsets, event codes) on real windows;
every compared value must be bit-identical.

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_sutr_sessions.py
"""
import os
import sys
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.normpath(os.path.join(HERE, ".."))
P5 = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
for p in (REF, P5):
    if p not in sys.path:
        sys.path.insert(0, p)

import datetime as dt  # noqa: E402
from zoneinfo import ZoneInfo  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import ref_s6_sessions as s6  # noqa: E402
import refcommon as rc  # noqa: E402
import sutr_engine as E  # noqa: E402
import sutr_sessions as SS  # noqa: E402
import sutr_types as T  # noqa: E402
import sutr_vpdx  # noqa: E402

MIN = 60_000
HOUR = 3_600_000
NY = ZoneInfo("America/New_York")
LDN = ZoneInfo("Europe/London")
UTC = dt.timezone.utc


def ms(y, mo, d, hh=0, mm=0, tz=UTC):
    return int(dt.datetime(y, mo, d, hh, mm, tzinfo=tz).timestamp() * 1000)


def frame(times, highs=None, lows=None):
    n = len(times)
    highs = np.full(n, 101.0) if highs is None else np.asarray(highs, float)
    lows = np.full(n, 99.0) if lows is None else np.asarray(lows, float)
    c = (highs + lows) / 2
    return pd.DataFrame({"time": np.asarray(times, np.int64), "open": c, "high": highs, "low": lows, "close": c,
                         "volume": np.ones(n)})


def ctx_of(df, sym="NQ", tf="60", inputs=None, scenario=None, confirmed=True):
    sc = {"symbol": sym, "tf": tf, **(scenario or {})}
    return E.build_context(df, sc, confirmed, inputs, E.Registry())


def run_m12(ctx, m13=None):
    """series_m12 + step_m12 on every engine bar (confirmed and dataOK when a dataOK series exists)."""
    S = SS.series_m12(ctx)
    ctx.series.update(S)
    es = T.EngineState()
    es.m12 = SS.init_m12(ctx)
    run = np.asarray(ctx.confirmed, dtype=bool)          # the engine bars (sutr_engine: confirmed, dataOK, start gate)
    for k in ("dataOK", "afterStart"):
        if k in ctx.series:
            run = run & (np.asarray(ctx.series[k], dtype=float) > 0)
    outs = {}
    for i in range(ctx.n):
        if not run[i]:
            continue
        bo = T.BarOutputs(i=i)
        bo.m13 = None if m13 is None else m13.get(i)
        outs[i] = SS.step_m12(ctx, es, T.BarView(ctx, i), bo)
    return S, outs, es.m12


def run_m14(ctx, text, H=None):
    ctx.inputs.eventList = text
    if H is not None:
        ctx.H = H
    es = T.EngineState()
    es.m14 = SS.init_m14(ctx)
    return [SS.step_m14(ctx, es, T.BarView(ctx, i), T.BarOutputs(i=i)) for i in range(ctx.n)], es.m14


def levels(outs, src=None):
    return [(i, lv) for i, o in sorted(outs.items()) for lv in o.levels if src is None or lv.src == src]


# =====================================================================================================================
# M12
# =====================================================================================================================
class TestTemplate(unittest.TestCase):
    """ARCH §17.5 group 5 template input; R-30 map; R-14 trading-day rule names; RHO_TPL keys (ARCH §10.4)."""

    def tpl(self, sym, **inp):
        ctx = ctx_of(frame([ms(2024, 7, 10, 14)]), sym, "60", inp or None)
        st = SS.init_m12(ctx)
        return st.tpl, st.tdTpl, st.rhoKey

    def test_auto(self):
        self.assertEqual(self.tpl("NQ"), ("CME", "CME", "cme"))
        self.assertEqual(self.tpl("BTC"), ("CRYPTO", "CRYPTO", "crypto"))

    def test_explicit(self):
        self.assertEqual(self.tpl("NQ", sessTemplate="FX"), ("FX", "FX", "fx"))
        self.assertEqual(self.tpl("NQ", sessTemplate="equity"), ("EQUITY", "EQUITY", "equity_rth"))
        self.assertEqual(self.tpl("BTC", sessTemplate="CME"), ("CME", "CME", "cme"))
        ctx = ctx_of(frame([ms(2024, 7, 10, 14)]))
        ctx.inputs.sessTemplate = "LSE"                      # not an ARCH §17.5 option
        with self.assertRaises(ValueError):
            SS.template_of(ctx)

    def test_no_template(self):
        # a futures symbol without a CME/CBOT/COMEX/NYMEX prefix has no template (R-30): slots, breaks na; tdIdx = UTC
        df = frame([ms(2024, 7, 10, 14), ms(2024, 7, 10, 15)])
        ctx = ctx_of(df, "NQ", "60", scenario={"symbol_info": {"prefix": "EUREX"}})
        S, outs, st = run_m12(ctx)
        self.assertEqual((st.tpl, st.tdTpl, st.rhoKey), (None, None, "none"))
        o = outs[0]
        self.assertIsNone(o.slotIdx)
        self.assertIsNone(o.brkN)
        self.assertEqual(o.brkK, [])
        self.assertEqual(o.tdIdx, ms(2024, 7, 10) // 86_400_000)
        self.assertIsNone(o.tdTpl)
        self.assertEqual(o.rhoTpl, 1.0)


class TestMembershipSlotsThin(unittest.TestCase):
    """sessIn (MATH F-23, home-zone windows by the bar's OPEN), bucket (AI-M6), slotIdx (F-17, R-28), THIN (F-24)."""

    def one(self, t, sym="NQ", tf="60", **inp):
        ctx = ctx_of(frame([t]), sym, tf, inp or None)
        S, outs, _ = run_m12(ctx)
        return outs[0]

    def test_sess_in_july(self):
        # 2024-07-10 (JST, BST, EDT): Asia 00:00-04:00 UTC, London 06:00-09:00 UTC, NY AM 13:30-16:00, PM 17:30-20:00
        cases = [((0, 0), 1, T.SB_ASIA), ((6, 0), 2, T.SB_LONDON), ((13, 0), 0, T.SB_OTHER), ((14, 0), 4, T.SB_NY),
                 ((17, 0), 0, T.SB_OTHER), ((18, 0), 8, T.SB_NY), ((10, 0), 0, T.SB_OTHER)]
        for (hh, mm), mask, bucket in cases:
            o = self.one(ms(2024, 7, 10, hh, mm))
            self.assertEqual((o.inSessMask, o.sessBucket), (mask, bucket), f"{hh}:{mm:02d} UTC")

    def test_sess_in_dst(self):
        # MATH F-23 home-zone windows are DST-correct: 13:30 UTC is NY AM in July (09:30 EDT), not in January (08:30
        # EST); 14:30 UTC is NY AM in January
        self.assertEqual(self.one(ms(2024, 7, 10, 13, 30), tf="30").inSessMask, 4)
        self.assertEqual(self.one(ms(2024, 1, 10, 13, 30), tf="30").inSessMask, 0)
        self.assertEqual(self.one(ms(2024, 1, 10, 14, 30), tf="30").inSessMask, 4)
        # London 07:00 local: 06:00 UTC in July (BST), 07:00 UTC in January (GMT)
        self.assertEqual(self.one(ms(2024, 1, 10, 6, 0)).inSessMask, 0)
        self.assertEqual(self.one(ms(2024, 1, 10, 7, 0)).inSessMask, 2)

    def test_slot_index(self):
        self.assertEqual(self.one(ms(2024, 7, 10, 14)).slotIdx, 10)                 # 10:00 EDT, 60-min slots on 1h
        self.assertEqual(self.one(ms(2024, 7, 10, 14, 5), tf="5").slotIdx, 20)      # 10:05 EDT // 30
        self.assertEqual(self.one(ms(2024, 11, 6, 14)).slotIdx, 9)                  # 09:00 EST
        self.assertIsNone(self.one(ms(2024, 7, 10, 12), tf="240").slotIdx)          # na above 1h (R-28)
        self.assertEqual(self.one(ms(2024, 7, 10, 14), sym="BTC").slotIdx, 14)      # crypto keeps its UTC template

    def test_thin_window(self):
        self.assertTrue(self.one(ms(2024, 7, 10, 20)).thinWin)                      # 16:00 EDT
        self.assertFalse(self.one(ms(2024, 7, 10, 22)).thinWin)                     # 18:00 EDT
        self.assertTrue(self.one(ms(2024, 11, 6, 21)).thinWin)                      # 16:00 EST
        self.assertFalse(self.one(ms(2024, 11, 6, 20)).thinWin)                     # 15:00 EST
        self.assertFalse(self.one(ms(2024, 7, 10, 20), sym="BTC").thinWin)          # CME only


class TestSessionLevels(unittest.TestCase):
    """Session H/L instances (MATH F-23; ARCH §15 rule 6: final on the first bar with time_close >= E; E8 B.2 APPROX
    / R7; R-30 empty instances; AI-M1 = R-154: every confirmed valid bar)."""

    def nyam_fixture(self):
        # 1h bars 10:00 .. 20:00 UTC on 2024-07-10 (EDT): NY AM [13:30, 16:00) UTC, NY PM [17:30, 20:00) UTC
        t = [ms(2024, 7, 10, 10 + k) for k in range(11)]
        hi = [100.0 + k for k in range(11)]
        lo = [50.0 - k for k in range(11)]
        hi[3], lo[3] = 500.0, 1.0           # the 13:00 bar straddles S; its open is outside [S, E)
        return t, hi, lo

    def test_approx_straddle(self):
        t, hi, lo = self.nyam_fixture()
        S, outs, st = run_m12(ctx_of(frame(t, hi, lo)))
        am = levels(outs, T.SRC_NYAM)
        self.assertEqual(len(am), 1)
        i, lv = am[0]
        self.assertEqual(i, 5)                                            # 15:00 bar, time_close 16:00 = E
        self.assertEqual((lv.high, lv.low, lv.exact), (105.0, 45.0, False))
        self.assertEqual((lv.startT, lv.endT, lv.tfSec), (ms(2024, 7, 10, 13, 30), ms(2024, 7, 10, 16), 9000))
        pm = levels(outs, T.SRC_NYPM)
        self.assertEqual([(i, lv.high, lv.low, lv.exact) for i, lv in pm], [(9, 109.0, 41.0, False)])
        self.assertEqual(st.counts["approx"], 2)

    def print_run(self, hi, lo, ib=None):
        """(hiBar, loBar, high, low) of NY AM [13:30, 16:00) UTC; 1h bars from 10:00, so bar 3 opens at 13:00. ib: the
        (high, low) of single 30m intrabars, the others equal their bar."""
        t, _, _ = self.nyam_fixture()
        ctx = ctx_of(frame(t, hi, lo))
        if ib is not None:
            rows = [{"openTime": t0 + h * 30 * MIN, "closeTime": t0 + (h + 1) * 30 * MIN, "high": hi[k], "low": lo[k]}
                    for k, t0 in enumerate(t) for h in (0, 1)]
            for j, (h, lw) in ib.items():
                rows[j].update(high=h, low=lw)
            ctx.lower = lambda tf: rows if tf == "30" else None
        lv = levels(run_m12(ctx)[1], T.SRC_NYAM)[0][1]
        return lv.hiBar, lv.loBar, lv.high, lv.low

    def test_print_bar_r165(self):
        # R-165 (a): the bar that printed the price, also when it opened before S (bar 3 opens 13:00, S = 13:30)
        hi, lo = [100.0] * 11, [50.0] * 11
        hi[3], lo[3] = 200.0, 20.0
        self.assertEqual(self.print_run(hi, lo, {6: (100.0, 50.0), 7: (200.0, 20.0)}), (3, 3, 200.0, 20.0))
        # only its 13:00 intrabar printed them: outside [S, E), so the session's prices come from bars 5 and 4
        hi[5], lo[4] = 150.0, 40.0
        self.assertEqual(self.print_run(hi, lo, {6: (200.0, 20.0), 7: (100.0, 50.0)}), (5, 4, 150.0, 40.0))
        # a tie: the first printing bar, here bar 3's 13:30 intrabar against bars 5 and 4
        self.assertEqual(self.print_run(hi, lo, {6: (200.0, 20.0), 7: (150.0, 40.0)}), (3, 3, 150.0, 40.0))
        hi[4] = 150.0
        self.assertEqual(self.print_run(hi, lo, {6: (200.0, 20.0), 7: (100.0, 50.0)}), (4, 4, 150.0, 40.0))
        # without intrabars bar 3 opens outside the window and gives nothing (APPROX)
        self.assertEqual(self.print_run(hi, lo), (4, 4, 150.0, 40.0))

    def test_print_bar_that_straddles_the_end(self):
        # bar 2 (12:00-13:00) straddles E = 12:30: only its 12:00 intrabar counts
        t = [ms(2024, 7, 10, 10 + k) for k in range(3)]
        fr = frame(t, [5.0, 5.0, 9.0], [1.0, 1.0, 0.0])
        r = types.SimpleNamespace(S=t[0], E=t[2] + 30 * MIN, first_bar=0, last_bar=2, high=7.0, low=1.0)
        ib = pd.DataFrame({"time": [t[2], t[2] + 30 * MIN], "high": [7.0, 9.0], "low": [2.0, 0.0]})
        self.assertEqual(SS.print_bars(fr, r, 60, ib), (2, 0))

    def test_r7_intrabars(self):
        # R7 (ARCH §16.1): ltfTf = gcd(30, 60) = 30; the 13:00 bar contributes only its 13:30 intrabar
        t, hi, lo = self.nyam_fixture()
        ctx = ctx_of(frame(t, hi, lo))
        rows = []
        for k, t0 in enumerate(t):
            for h in (0, 1):
                rows.append({"openTime": t0 + h * 30 * MIN, "closeTime": t0 + (h + 1) * 30 * MIN,
                             "high": hi[k], "low": lo[k]})
        rows[2 * 3 + 1].update(high=600.0, low=2.0)      # 13:30-14:00 intrabar
        rows[2 * 3].update(high=500.0, low=1.0)          # 13:00-13:30 intrabar (outside the window)
        ctx.lower = lambda tf: rows if tf == "30" else None
        self.assertEqual(SS.ltf_minutes(60), 30)
        S, outs, st = run_m12(ctx)
        am = levels(outs, T.SRC_NYAM)
        self.assertEqual([(i, lv.high, lv.low, lv.exact) for i, lv in am], [(5, 600.0, 2.0, True)])
        pm = levels(outs, T.SRC_NYPM)
        self.assertEqual([(i, lv.high, lv.low, lv.exact) for i, lv in pm], [(9, 109.0, 41.0, True)])
        self.assertEqual(st.counts["approx"], 0)

    def r112_run(self, n, first_rows=2, fine=False, start=None):
        """n 1h bars; every bar's true high sits in its first half hour, so a straddled 09:30 / 13:30 New York bar shows
        which source was used. first_rows = the intrabars of bar 0. Returns series_m12, bar times, highs, half-hour
        highs and the instances {bar: (session, high, exact)}."""
        t0 = start if start is not None else ms(2018, 1, 1)
        t = t0 + np.arange(n, dtype=np.int64) * 60 * MIN
        hi = 1000.0 + np.arange(n) % 97
        half = hi - 10.0
        ctx = ctx_of(frame(list(t), list(hi), [500.0] * n))
        k = 6 if fine else 1                                            # 5m rows, six to a 30m intrabar
        rows = []
        for i in range(n):
            for h in range(0 if i else 2 - first_rows, 2):
                for m in range(k):
                    rows.append({"openTime": int(t[i]) + (h * 30 + m * 5) * MIN, "high": half[i] if h else hi[i],
                                 "low": 500.0})
        ctx.lower = lambda tf: rows if tf == ("5" if fine else "30") else None
        S = SS.series_m12(ctx)
        fin = {}
        for key in ("nyam", "nypm"):
            for b in np.flatnonzero(~np.isnan(S[f"m12_finH_{key}"])):
                fin[int(b), key] = (float(S[f"m12_finH_{key}"][b]), S[f"m12_finX_{key}"][b] >= s6.METHOD_LTF)
        return S, t, hi, half, fin

    def check_r112(self, S, t, hi, half, fin, first):
        """`first` = the first covered chart bar: r7From names it, and the marks and values agree with it."""
        self.assertTrue(np.all(np.isnan(S["m12_r7From"][:first])))
        self.assertTrue(np.all(S["m12_r7From"][first:] == float(t[first])))
        ny, seen = ZoneInfo("America/New_York"), set()
        for (b, key), (h, exact) in fin.items():
            e = 12 if key == "nyam" else 16
            open_ = 9 if key == "nyam" else 13
            s = b - (e - 1 - open_)                                      # the straddled bar; b closes at the end
            self.assertEqual(dt.datetime.fromtimestamp(t[b] / 1000, ny).hour, e - 1)
            if s < 0:
                continue
            self.assertEqual(exact, s >= first, (b, key))                # covered straddled bar <=> EXACT
            want = max([half[s]] * int(exact) + list(hi[s + 1:b + 1]))        # uncovered: its open is before the start
            self.assertEqual(h, want, (b, key))
            seen.add("after" if s >= first else "before" if b < first else "across")
        return seen

    def test_r112_cap_before_across_after(self):
        # the first covered bar is 50,000 bars before the end; it is placed inside NY AM, after its straddled bar
        n = 50_061
        start = ms(2024, 7, 10, 14) - 61 * 60 * MIN                      # bar 61 opens 10:00 New York (EDT)
        S, t, hi, half, fin = self.r112_run(n, start=start)
        self.assertEqual(self.check_r112(S, t, hi, half, fin, 61), {"before", "across", "after"})

    def test_r112_counts(self):
        for n, rows0, first in ((50_000, 2, 0), (50_001, 1, 1), (50_001, 2, 1)):     # 100,000; 100,001; 100,002 rows
            start = ms(2024, 7, 10, 13)                                  # bar 0 is the straddled 09:00 New York bar
            S, t, hi, half, fin = self.r112_run(n, rows0, start=start)
            seen = self.check_r112(S, t, hi, half, fin, first)
            self.assertEqual(seen, {"after"} if first == 0 else {"across", "after"}, (n, rows0))

    def test_r112_partly_covered_bar(self):
        # the oldest row dropped is the 09:00 half of bar 0: the 09:30 half is the whole in-session part, so no change
        S, t, hi, half, fin = self.r112_run(50_000, 2, start=ms(2024, 7, 10, 13))
        old = SS.R7_MAX_INTRABARS
        try:
            SS.R7_MAX_INTRABARS = 99_999                                 # the 09:00 half goes, the 09:30 half stays
            S2, t, hi, half, fin2 = self.r112_run(50_000, 2, start=ms(2024, 7, 10, 13))
        finally:
            SS.R7_MAX_INTRABARS = old
        self.assertEqual(fin, fin2)
        np.testing.assert_array_equal(S["m12_r7From"], S2["m12_r7From"])

    def test_r112_rows_counted_after_aggregation_and_up_to_the_last_bar(self):
        old = SS.R7_MAX_INTRABARS
        try:
            SS.R7_MAX_INTRABARS = 200                                    # 100 chart bars at 30m = 1,200 rows of 5m
            start = ms(2024, 7, 10, 14) - 61 * 60 * MIN
            S, t, hi, half, fin = self.r112_run(161, fine=True, start=start)
            self.check_r112(S, t, hi, half, fin, 61)
            ctx = ctx_of(frame(list(t), list(hi), [500.0] * 161))
            late = [{"openTime": int(x) + h * 30 * MIN, "high": 1.0, "low": 0.5} for x in
                    list(t) + [int(t[-1]) + (j + 1) * 60 * MIN for j in range(50)] for h in (0, 1)]
            ctx.lower = lambda tf: late if tf == "30" else None          # rows after the last chart bar do not count
            self.assertEqual(SS.series_m12(ctx)["m12_r7From"][-1], float(t[61]))
            cov = sutr_vpdx.r7_coverage(ctx)                             # the VP-D export reads the same cut
            self.assertEqual((cov["r7From"], len(cov["_ltf"])), (int(t[61]), 200))
        finally:
            SS.R7_MAX_INTRABARS = old

    def test_ltf_from_finer_series(self):
        # a 5m series aggregated to 30m buckets (ref_s6.aggregate_ltf) when no 30m series is shipped
        t, hi, lo = self.nyam_fixture()
        ctx = ctx_of(frame(t, hi, lo))
        rows = [{"openTime": t0 + m * 5 * MIN, "high": hi[k], "low": lo[k]}
                for k, t0 in enumerate(t) for m in range(12)]
        ctx.lower = lambda tf: rows if tf == "5" else None
        S, outs, _ = run_m12(ctx)
        self.assertEqual([lv.exact for _, lv in levels(outs)], [True, True])

    def test_grid_exact_on_5m(self):
        # 5m: every boundary lies on the grid, no bar straddles (method 2 GRID, exact)
        t = [ms(2024, 7, 10, 13) + k * 5 * MIN for k in range(48)]        # 13:00 .. 16:55 UTC
        hi = [100.0 + k for k in range(48)]
        S, outs, _ = run_m12(ctx_of(frame(t, hi, [50.0] * 48), tf="5"))
        am = levels(outs, T.SRC_NYAM)
        # members 13:30 .. 15:55 (k = 6 .. 35); final on the 15:55 bar (time_close 16:00)
        self.assertEqual([(i, lv.high, lv.exact) for i, lv in am], [(35, 135.0, True)])
        self.assertEqual(float(S["m12_finX_nyam"][35]), float(s6.METHOD_GRID))

    def test_r76_finalisation_by_feed_close(self):
        """R-76 / R-79: the finalisation bar is the first engine bar whose time_close (the feed's closeTime) is >= E.
        The 15:00 UTC bar closing at 15:59 (a truncated feed close) does not finalise NY AM (E = 16:00); the 16:00
        bar does. Without a closeTime column time_close = time + tf (bar 5, as test_approx_straddle)."""
        t, hi, lo = self.nyam_fixture()
        df = frame(t, hi, lo)
        df["closeTime"] = df["time"] + HOUR
        df.loc[5, "closeTime"] = int(df.loc[5, "time"]) + HOUR - MIN
        S, outs, _ = run_m12(ctx_of(df))
        self.assertEqual([i for i, _ in levels(outs, T.SRC_NYAM)], [6])
        self.assertEqual(float(S["m12_finMoved"][0]), 1.0)
        S, outs, _ = run_m12(ctx_of(frame(t, hi, lo)))
        self.assertEqual([i for i, _ in levels(outs, T.SRC_NYAM)], [5])
        self.assertEqual(float(S["m12_finMoved"][0]), 0.0)

    def test_r83_ltf_grid(self):
        """R-83 = R-29: grid 15 while OR15 is on, 30 while a :30 boundary is in use, else 60; gcd with the chart TF."""
        on30 = s6.SESSIONS
        whole = [sd for sd in s6.SESSIONS if not (sd.start % 60 or sd.end % 60)]
        self.assertEqual([SS.ltf_minutes(tf) for tf in (60, 240, 45, 5, 20)], [30, 30, 15, 5, 10])
        self.assertEqual([SS.ltf_minutes(tf, whole) for tf in (60, 240, 45, 90)], [60, 60, 15, 30])
        self.assertEqual([SS.ltf_minutes(tf, on30, or15=True) for tf in (60, 240, 30, 10)], [15, 15, 15, 5])
        self.assertEqual(SS.ltf_minutes(60, (), or15=False), 60)

    def test_bars_that_are_not_engine_bars_feed_the_tracker(self):
        # R-154: a valid bar with dataOK = 0, or before the start gate (R-78), counts in the high and low. A level that
        # finalises on such a bar is not delivered (step_m12 does not run there).
        t, hi, lo = self.nyam_fixture()
        base = [(i, lv.high, lv.low) for i, lv in levels(run_m12(ctx_of(frame(t, hi, lo)))[1], T.SRC_NYAM)]
        self.assertEqual(len(base), 1)
        fin = base[0][0]
        for name in ("dataOK", "afterStart"):
            for off, want in ((range(fin), base), ([fin], [])):
                ctx = ctx_of(frame(t, hi, lo))
                ok = np.ones(ctx.n)
                ok[list(off)] = 0.0
                ctx.series[name] = ok
                S, outs, _ = run_m12(ctx)
                self.assertEqual([(i, lv.high, lv.low) for i, lv in levels(outs, T.SRC_NYAM)], want, (name, off))
                self.assertEqual(S["m12_finH_nyam"][fin], base[0][1])      # the finalisation itself does not move

    def test_fixture_tracker_before_engine(self):
        # parity/fixtures/r79_tracker_before_engine.csv (20 bars, NQ 5m from 14:50 New York; engine bars from 13 on).
        # By hand from R-154: NY PM (13:30-16:00) ends with bar 13; the high of bars 0-13 is bar 11's 20,233.50 and the
        # low bar 10's 20,178.25. Bar 13 is the first engine bar, so the level enters there and is the target on bar 14.
        # The rule before R-154 gave 20,217.25 (bar 13 alone).
        import csv
        with open(os.path.join(HERE, "..", "..", "parity", "fixtures", "r79_tracker_before_engine.csv")) as f:
            rows = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(f)]
        for r in rows:
            r["openTime"], r["closeTime"] = int(r["time"]), int(r["time"]) + 300_000
        self.assertEqual((len(rows), max(r["high"] for r in rows[:14]), min(r["low"] for r in rows[:14])),
                         (20, 20233.5, 20178.25))
        for mode in ("BALANCED", "FAST"):
            out = E.run(rows, {"symbol": "NQ", "tf": "5"}, inputs={"mode": mode})
            p = out["plots"]
            self.assertEqual(p["Target ▲ price [L1]"][14], 20233.5, mode)
            self.assertEqual(p["DOL side −1/0/+1 [K2·L4]"][14], 1)

    def test_invalid_bar_is_skipped(self):
        # R-154: a bar with an na in OHLC contributes nothing; the level finalises on the next valid bar
        t, hi, lo = self.nyam_fixture()
        ctx = ctx_of(frame(t, hi, lo))
        ctx.close = np.where(np.arange(ctx.n) == 5, np.nan, np.asarray(ctx.close, float))
        ctx.series["dataOK"] = (np.arange(ctx.n) != 5).astype(float)
        S, outs, _ = run_m12(ctx)
        am = levels(outs, T.SRC_NYAM)
        self.assertEqual([(i, lv.high, lv.low) for i, lv in am], [(6, 104.0, 46.0)])
        self.assertNotIn(5, outs)

    def test_unconfirmed_last_bar(self):
        t, hi, lo = self.nyam_fixture()
        ctx = ctx_of(frame(t[:10], hi[:10], lo[:10]), confirmed=False)    # the 19:00 bar is still forming
        S, outs, _ = run_m12(ctx)
        self.assertEqual(levels(outs, T.SRC_NYPM), [])
        self.assertTrue(np.isnan(S["m12_finH_nypm"]).all())

    def test_empty_instance_is_skipped(self):
        # R-30: on 4h, NY AM and NY PM are straddled by bars whose opens lie outside the windows: no value, no level
        S, outs, st = run_m12(ctx_of(frame([ms(2024, 7, 10, 12), ms(2024, 7, 10, 16)]), tf="240"))
        self.assertEqual(levels(outs), [])
        self.assertEqual(st.counts["levels"], 0)

    def test_two_instances_one_bar(self):
        # R-30: after a data hole the Wednesday and the Thursday NY AM instances both finalise on the Thursday 15:00
        # bar (its time_close 16:00 UTC is past Wednesday's E and equal to Thursday's); the earlier window first
        t = [ms(2024, 7, 10, 13), ms(2024, 7, 10, 14), ms(2024, 7, 11, 15)]
        S, outs, _ = run_m12(ctx_of(frame(t, [500.0, 104.0, 120.0], [1.0, 46.0, 30.0])))
        am = levels(outs, T.SRC_NYAM)
        self.assertEqual([(i, lv.high, lv.low, lv.startT) for i, lv in am],
                         [(2, 104.0, 46.0, ms(2024, 7, 10, 13, 30)), (2, 120.0, 30.0, ms(2024, 7, 11, 13, 30))])

    def test_daily_chart_has_no_instance(self):
        t = [ms(2024, 7, 8 + k) for k in range(5)]
        S, outs, _ = run_m12(ctx_of(frame(t), tf="D"))
        self.assertEqual(levels(outs), [])
        self.assertTrue(all(o.slotIdx is None for o in outs.values()))

    def test_long_intraday_chart(self):
        t = [ms(2024, 7, 10, 0), ms(2024, 7, 10, 8)]
        S, outs, _ = run_m12(ctx_of(frame(t), tf="480"))          # sessions OFF by default above 1h (R-11)
        self.assertEqual(levels(outs), [])
        ctx = ctx_of(frame(t), tf="480", inputs={"sources": {"sessions": True}})
        with self.assertRaises(NotImplementedError):
            SS.series_m12(ctx)

    def test_not_implemented_inputs(self):
        with self.assertRaises(NotImplementedError):
            SS.series_m12(ctx_of(frame([ms(2024, 7, 10, 14)]), inputs={"customSession": True}))
        ctx = ctx_of(frame([ms(2024, 7, 10, 14)]), inputs={"sources": {"or": True}})
        ctx.series.update(SS.series_m12(ctx))
        es = T.EngineState()
        es.m12 = SS.init_m12(ctx)
        with self.assertRaises(NotImplementedError):
            SS.step_m12(ctx, es, T.BarView(ctx, 0), T.BarOutputs(i=0))
        with self.assertRaises(TypeError):
            SS.step_m12(ctx, T.EngineState(), T.BarView(ctx, 0), T.BarOutputs(i=0))

    def test_seconds_chart(self):
        ctx = ctx_of(frame([ms(2024, 7, 10, 14), ms(2024, 7, 10, 14) + 30_000]), tf="30S")
        with self.assertRaises(NotImplementedError):
            SS.series_m12(ctx)


class TestPeriodLevels(unittest.TestCase):
    """PD/PW/PM levels read from M13 (ARCH §3.1 row 12 'PD/PW/PM via M13'; R-11 pdT)."""

    def test_pd_from_m13(self):
        t = [ms(2024, 7, 10, 22), ms(2024, 7, 10, 23)]
        m13 = {0: T.M13Out(newD=True, pdValid=True, pdH=110.0, pdL=90.0, pdT=ms(2024, 7, 9, 22),
                           newW=True, pwValid=True, pwH=120.0, pwL=80.0, pwT=None),
               1: T.M13Out(newD=False, pdValid=True, pdH=110.0, pdL=90.0, pdT=ms(2024, 7, 9, 22))}
        S, outs, st = run_m12(ctx_of(frame(t)), m13)
        pd_ = levels(outs, T.SRC_PD)
        self.assertEqual(len(pd_), 1)
        i, lv = pd_[0]
        self.assertEqual((i, lv.high, lv.low, lv.startT, lv.endT, lv.exact, lv.tfSec),
                         (0, 110.0, 90.0, ms(2024, 7, 9, 22), t[0], True, 86400))
        self.assertEqual(levels(outs, T.SRC_PW), [])          # no window start (pwT None): not delivered
        self.assertEqual(st.counts["pdLevels"], 1)


class TestBreaks(unittest.TestCase):
    """Scheduled breaks (ARCH §11.2; MATH F-24; R-26 ahead rule 'end'; R-27 trading-time k; R-66 k <= H - 1)."""

    def brk(self, t, tf="60", H=60, sym="NQ"):
        ctx = ctx_of(frame([t]), sym, tf)
        ctx.H = H
        S, outs, _ = run_m12(ctx)
        o = outs[0]
        return o.brkN, o.brkK, o.brkType

    def test_wednesday_noon(self):
        # Wed 12:00 EDT (time_close 13:00): Wed halt k = 4, Thu halt 4 + 23, Fri close 27 + 23; Mon halt 73 > 59
        self.assertEqual(self.brk(ms(2024, 7, 10, 12, tz=NY)),
                         (3, [4, 27, 50], ["daily_halt", "daily_halt", "weekend_holiday"]))

    def test_halt_at_close_is_k0(self):
        # E12 defect class: a bar whose time_close is 17:00 ET belongs to the halt with k = 0 (1h and 5m)
        self.assertEqual(self.brk(ms(2024, 7, 10, 16, tz=NY)), (3, [0, 23, 46], ["daily_halt", "daily_halt",
                                                                               "weekend_holiday"]))
        n, k, ty = self.brk(ms(2024, 7, 10, 16, 55, tz=NY), tf="5")
        self.assertEqual((k[0], ty[0]), (0, "daily_halt"))
        self.assertEqual(self.brk(ms(2024, 7, 10, 15, tz=NY))[1][0], 1)

    def test_friday_weekend(self):
        # Fri 16:00 ET: weekend k = 0; Mon halt = 23 trading hours after the Sunday 18:00 reopen; Tue 46; Wed 69 > 59
        self.assertEqual(self.brk(ms(2024, 7, 12, 16, tz=NY)),
                         (3, [0, 23, 46], ["weekend_holiday", "daily_halt", "daily_halt"]))

    def test_dst_halt(self):
        # 17:00 ET is 21:00 UTC in July and 22:00 UTC in November (2024-11-06 Wednesday)
        self.assertEqual(self.brk(ms(2024, 7, 10, 20))[1][0], 0)
        self.assertEqual(self.brk(ms(2024, 11, 6, 21))[1][0], 0)
        self.assertEqual(self.brk(ms(2024, 11, 6, 20))[1][0], 1)

    def test_r66_horizon_bound(self):
        self.assertEqual(self.brk(ms(2024, 7, 10, 12, tz=NY), H=5), (1, [4], ["daily_halt"]))   # k = 4 <= H - 1
        self.assertEqual(self.brk(ms(2024, 7, 10, 11, tz=NY), H=5), (0, [], []))                # k = 5 > H - 1

    def test_crypto_has_no_break(self):
        self.assertEqual(self.brk(ms(2024, 7, 10, 12), sym="BTC"), (0, [], []))

    def test_more_than_three_breaks(self):
        # AI-M4: brkK keeps the first three; brkN counts all (4h chart, H = 60 bars = 240 h ahead)
        n, k, ty = self.brk(ms(2024, 7, 8, 8, tz=NY), tf="240")
        self.assertGreater(n, 3)
        self.assertEqual(len(k), 3)
        self.assertEqual(k, sorted(k))


class TestTradingDay(unittest.TestCase):
    """tdIdx / tdTpl (ARCH §20.2 R-14; AI-M5 = the AI-K27 reading)."""

    def td(self, times, sym="NQ", **inp):
        S, outs, _ = run_m12(ctx_of(frame(times), sym, "60", inp or None))
        return [outs[i].tdIdx for i in range(len(times))], outs[0].tdTpl

    def test_cme_roll(self):
        t = [ms(2024, 7, 10, 16, tz=NY), ms(2024, 7, 10, 18, tz=NY), ms(2024, 7, 12, 16, tz=NY),
             ms(2024, 7, 14, 18, tz=NY)]
        idx, tpl = self.td(t)
        self.assertEqual(tpl, "CME")
        self.assertEqual(idx[1] - idx[0], 1)          # the 18:00 ET reopen starts Thursday's trading day
        self.assertEqual(idx[3] - idx[2], 1)          # Sunday 18:00 ET is Monday's, one trading day after Friday
        self.assertEqual(idx[2] - idx[0], 2)

    def test_instant_at_roll(self):
        # the index itself: the roll instant opens the new trading day. A LEVEL's day is tdIdx(confT - 1 ms), the
        # ending day (ARCH §20.2 R-84; sutr_ranking.fresh, tested in test_ranking)
        roll = ms(2024, 7, 10, 18, tz=NY)
        self.assertEqual(T.trading_day_index(roll, "CME") - T.trading_day_index(roll - 1, "CME"), 1)
        fx = ms(2024, 7, 10, 17, tz=NY)
        self.assertEqual(T.trading_day_index(fx, "FX") - T.trading_day_index(fx - 1, "FX"), 1)

    def test_fx_and_crypto(self):
        idx, tpl = self.td([ms(2024, 7, 10, 16, tz=NY), ms(2024, 7, 10, 17, tz=NY)], sessTemplate="FX")
        self.assertEqual((tpl, idx[1] - idx[0]), ("FX", 1))
        idx, tpl = self.td([ms(2024, 7, 13, 23), ms(2024, 7, 14, 0)], sym="BTC")
        self.assertEqual((tpl, idx[1] - idx[0]), ("CRYPTO", 1))   # crypto counts every UTC date


# =====================================================================================================================
# M14
# =====================================================================================================================
class TestEventParsing(unittest.TestCase):
    """The event list (ARCH §11.3; BUILD_PLAN S6; R-30)."""

    def ctx(self):
        return ctx_of(frame([ms(2024, 7, 31, 14, tz=NY)]), "ES", "5")

    def test_malformed_lines(self):
        text = ("  2024-07-31   14:00   a-fomc  \n\n2024-07-31 14:00 C\n2024-02-30 10:00 A\n2024-07-31 24:00 A\n"
                "2024-07-31\t14:00 A\nnot an event\n2024-07-31 14:00 B")
        outs, st = run_m14(self.ctx(), text)
        self.assertEqual((outs[0].evParsed, outs[0].evRejected), (2, 5))
        self.assertEqual(sorted(r["why"] for r in st.rejected), ["date", "format", "format", "tier", "time"])
        self.assertEqual([k for _, k in st.events], [int(T.EventTier.A_FOMC), int(T.EventTier.B)])

    def test_over_cap(self):
        text = "\n".join(f"2024-07-{1 + d % 28:02d} {d % 24:02d}:00 B" for d in range(201))
        outs, st = run_m14(self.ctx(), text)
        self.assertEqual((outs[0].evParsed, outs[0].evRejected), (200, 1))
        self.assertEqual(st.rejected[0]["why"], "cap")

    def test_empty_and_invalid_only(self):
        for text in ("", "   \n\n", "junk\n2024-07-31 14:00 X"):
            outs, _ = run_m14(self.ctx(), text)
            self.assertEqual(outs[0].listState, int(T.EventListState.EMPTY), repr(text))
            self.assertFalse(outs[0].evMarginal or outs[0].evPoor)

    def test_ref_symbol(self):
        ctx = ctx_of(frame([ms(2024, 7, 31, 14)]), "ES", "5", {"refSymbol": True})
        with self.assertRaises(NotImplementedError):
            SS.init_m14(ctx)


class TestEventWindows(unittest.TestCase):
    """EX-26 (MATH): FOMC 14:00 ET on 5m; ARCH §11.3 POOR / MARGINAL split; R-47; evInH; aheadA30 (AI-E3)."""

    @classmethod
    def setUpClass(cls):
        t0 = ms(2024, 7, 31, 13, 0, tz=NY)
        cls.t = [t0 + k * 5 * MIN for k in range(48)]          # 13:00 .. 16:55 ET
        cls.ctx = ctx_of(frame(cls.t), "ES", "5")
        cls.outs, cls.st = run_m14(cls.ctx, "2024-07-31 14:00 A-FOMC", H=6)

    def at(self, hh, mm):
        return self.outs[self.t.index(ms(2024, 7, 31, hh, mm, tz=NY))]

    def test_window_edges(self):
        o = self.at(13, 45)                       # t+2 = [13:55, 14:00): POOR
        self.assertEqual((o.tierDecision, o.tierEntry1, o.tierEntry2), (0, 0, 3))
        self.assertEqual((o.evPoor, o.evPoorEntry2), (False, True))
        o = self.at(13, 40)                       # t+2 = [13:50, 13:55): ends at e - pre, outside
        self.assertEqual((o.tierEntry2, o.evPoorEntry2), (0, False))
        o = self.at(13, 50)                       # t+1 = [13:55, 14:00): POOR
        self.assertEqual((o.tierEntry1, o.evPoor), (3, True))

    def test_ex26(self):
        o = self.at(14, 5)                        # decision POOR, t+1 [14:10, 14:15) POOR, t+2 [14:15, 14:20) MARGINAL
        self.assertEqual((o.evPoor, o.evPoorEntry2, o.tierEntry2, o.evEntry2), (True, False, 3, s6.EV_MARGINAL))
        o = self.at(14, 15)                       # [14:15, 14:20) is MARGINAL (EX-26), not POOR
        self.assertEqual((o.evPoor, o.tierARemainder, o.evMarginal, o.evDecision), (False, True, True, 1))
        o = self.at(14, 10)
        self.assertEqual((o.evPoor, o.tierARemainder), (True, True))

    def test_window_end(self):
        o = self.at(15, 50)                       # t+2 = [16:00, 16:05) starts at e + post: outside
        self.assertEqual((o.tierDecision, o.tierEntry1, o.tierEntry2), (3, 3, 0))
        o = self.at(16, 0)
        self.assertEqual((o.tierDecision, o.evMarginal, o.evPoor), (0, False, False))

    def test_ev_in_h(self):
        # H = 6 bars of 5m: e in (time_close, time_close + 30 min]
        self.assertTrue(self.at(13, 25).evInH)    # time_close 13:30, e = 13:30 + 30 min
        self.assertFalse(self.at(13, 20).evInH)
        self.assertFalse(self.at(13, 55).evInH)   # e == time_close: not in (t, t + H]
        self.assertTrue(self.at(13, 25).evMarginal)

    def test_ahead_a30(self):
        fired = [i for i, o in enumerate(self.outs) if o.aheadA30]
        self.assertEqual(fired, [self.t.index(ms(2024, 7, 31, 13, 25, tz=NY))])   # e - time_close = 30 min

    def test_list_state(self):
        self.assertEqual(self.at(14, 0).listState, int(T.EventListState.OK))       # e == open: not past
        self.assertEqual(self.at(14, 5).listState, int(T.EventListState.STALE))


class TestThreeEvents(unittest.TestCase):
    """Tier precedence (A-FOMC > A > B), the tier-B MARGINAL clause and alert 13 on a 1h chart."""

    @classmethod
    def setUpClass(cls):
        cls.t = [ms(2024, 7, 30, 0, tz=NY) + k * HOUR for k in range(96)]
        cls.ctx = ctx_of(frame(cls.t), "NQ", "60")
        text = "2024-08-02 08:30 A\n2024-08-02 08:40 B\n2024-08-01 10:00 B\n2024-07-31 14:00 A-FOMC\n2024-07-30 14:45 A"
        cls.outs, cls.st = run_m14(cls.ctx, text, H=3)

    def at(self, d, hh):
        return self.outs[self.t.index(ms(2024, 7, d, hh, tz=NY) if d > 3 else ms(2024, 8, d, hh, tz=NY))]

    def test_tier_a(self):
        o = self.at(2, 7)                         # t+1 [08:00, 09:00) holds the POOR part [08:25, 08:45)
        self.assertEqual((o.tierDecision, o.tierEntry1, o.tierEntry2, o.evPoor, o.evPoorEntry2),
                         (0, 2, 2, True, False))
        o = self.at(2, 8)                         # A (POOR) and B on the decision bar: tier 2; t+1 holds A's remainder
        self.assertEqual((o.tierDecision, o.evPoor, o.tierARemainder), (2, True, True))

    def test_tier_b(self):
        o = self.at(1, 9)                         # B 10:00: window [09:58, 10:15) overlaps [09:00, 10:00)
        self.assertEqual((o.tierDecision, o.evPoor, o.evMarginal, o.tierARemainder), (1, False, True, False))
        o = self.at(1, 10)
        self.assertEqual(o.tierDecision, 1)

    def test_ahead_a30(self):
        fired = sorted(self.t[i] for i, o in enumerate(self.outs) if o.aheadA30)
        # R-85: 0 <= e - time_close <= max(30 min, 60 min) on a 1h chart, once per event: A 14:45 (07-30) at
        # time_close 14:00; A-FOMC 14:00 (07-31) at time_close 13:00 (e - time_close = 60 min); A 08:30 (08-02) at
        # time_close 08:00. The tier-B events never fire.
        self.assertEqual(fired, [ms(2024, 7, 30, 13, tz=NY), ms(2024, 7, 31, 12, tz=NY), ms(2024, 8, 2, 7, tz=NY)])

    def test_r85_tier_b_flag_and_n4(self):
        """R-85: evTierB per interval and the N4 window export (name, tier, signed minutes to time_close)."""
        o = self.at(1, 9)                         # B 10:00 window [09:58, 10:15) on the decision bar [09:00, 10:00)
        self.assertEqual((o.evTierB, o.evTierBEntry2, o.n4Name, o.n4Min), (True, False, "", None))
        o = self.at(1, 8)                         # ... only on t + 1 [09:00, 10:00); t + 2 [10:00, 11:00) as well
        self.assertEqual((o.evTierB, o.evTierBEntry2), (True, True))
        o = self.at(2, 8)                         # A 08:30 on the decision bar; time_close 09:00 -> +30 min
        self.assertEqual((o.n4Name, o.n4Tier, o.n4Min), ("08:30 ET", int(T.EventTier.A), 30))
        o = self.at(2, 7)                         # A 08:30 on t + 1 only; time_close 08:00 -> -30 min
        self.assertEqual((o.n4Name, o.n4Min), ("08:30 ET", -30))
        o = self.at(31, 14)                       # A-FOMC 14:00 decision bar [14:00, 15:00): close 15:00 -> +60 min
        self.assertEqual((o.n4Name, o.n4Tier, o.n4Min), ("FOMC", int(T.EventTier.A_FOMC), 60))
        o = self.at(31, 16)                       # window [13:55, 16:00) ends at the bar's open: no N4 window
        self.assertEqual((o.n4Name, o.n4Min), ("", None))


# =====================================================================================================================
# Cross-checks against ref_s6_sessions on real windows
# =====================================================================================================================
KEY = {T.SRC_ASIA: "asia", T.SRC_LDN: "london", T.SRC_NYAM: "nyam", T.SRC_NYPM: "nypm"}


def week_events(t0, t1):
    """A synthetic event list inside [t0, t1]: Tue 10:00 B, Wed 14:00 A-FOMC, Fri 08:30 A (America/New_York)."""
    lines = []
    d = dt.datetime.fromtimestamp(t0 / 1000, NY).date()
    end = dt.datetime.fromtimestamp(t1 / 1000, NY).date()
    while d <= end:
        wd = d.weekday()
        if wd == 1:
            lines.append(f"{d} 10:00 B")
        elif wd == 2:
            lines.append(f"{d} 14:00 A-FOMC")
        elif wd == 4:
            lines.append(f"{d} 08:30 A")
        d += dt.timedelta(days=1)
    return "\n".join(lines)


class TestCrossCheckS6(unittest.TestCase):

    def check(self, sym, tf, ptf, n=2000):
        df = rc.load((sym, tf), bars=n)
        ctx = ctx_of(df, sym, ptf)
        S, outs, st = run_m12(ctx)
        tf_min = ctx.tfSec // 60
        tpl = SS.template_of(ctx)
        t = ctx.time
        res, inst = s6.session_levels(df[["time", "high", "low"]], tf_min)
        np.testing.assert_array_equal(S["m12_sessIn"], res["sessIn"].to_numpy(float))
        fin = [r for r in inst.itertuples() if r.fin_bar >= 0 and not r.no_value]
        want = sorted((int(r.fin_bar), r.session, float(r.high), float(r.low), int(r.method) >= s6.METHOD_LTF,
                       int(r.S), int(r.E)) for r in fin)
        got = sorted((i, KEY[lv.src], lv.high, lv.low, lv.exact, lv.startT, lv.endT) for i, lv in levels(outs))
        self.assertEqual(got, want)
        # the method codes (0 APPROX, 1 R7, 2 GRID) of both finalisation slots
        meth = sorted((j, key, int(S[f"m12_finX{sl}_{key}"][j])) for key in KEY.values() for sl in SS.FIN_SLOTS
                      for j in np.flatnonzero(~np.isnan(S[f"m12_finX{sl}_{key}"])))
        self.assertEqual(meth, sorted((int(r.fin_bar), r.session, int(r.method)) for r in fin))
        np.testing.assert_array_equal(S["m12_slotIdx"], s6.slot_index(t, tf_min, tpl))
        np.testing.assert_array_equal(S["m12_thinWin"], s6.thin_window(t, tpl).astype(float))
        br = s6.break_offsets(t, tf_min, ctx.H, tpl, max_list=3)
        for c in ("brkN", "brkK1", "brkK2", "brkK3", "brkT1", "brkT2", "brkT3"):
            np.testing.assert_array_equal(S["m12_" + c], br[c], err_msg=c)
        # events: decision / t+1 / t+2 codes, evInH and the list state, bit for bit
        text = week_events(int(t[0]), int(t[-1]))
        ev, _ = s6.parse_events(text)
        ref = s6.event_state(t, tf_min, ctx.H, ev)
        o14, _ = run_m14(ctx, text)
        for c in ("evDecision", "evEntry1", "evEntry2"):
            np.testing.assert_array_equal(np.array([getattr(o, c) for o in o14]), ref[c], err_msg=c)
        np.testing.assert_array_equal(np.array([int(o.evInH) for o in o14]), ref["evInH"])
        np.testing.assert_array_equal(np.array([o.listState for o in o14]), ref["evList"])
        return st, len(want)

    def test_nq_1h(self):
        st, k = self.check("NQ", "1h", "60")
        self.assertGreater(k, 300)
        self.assertGreater(st.counts["approx"], 0)

    def test_es_5m(self):
        st, k = self.check("ES", "5m", "5")
        self.assertEqual(st.counts["approx"], 0)

    def test_btc_1h(self):
        self.check("BTC", "1h", "60")

    def test_es_5m_dst(self):
        """US (2026-03-08) and UK (2026-03-29) DST on real ES 5m bars: London levels start 07:00 London, NY AM 09:30
        New York, on both sides of each change (MATH F-23 home-zone windows)."""
        full = rc.load(("ES", "5m"))
        t = full["time"].to_numpy(np.int64)
        a = int(np.searchsorted(t, ms(2026, 3, 2)))
        b = int(np.searchsorted(t, ms(2026, 4, 3)))
        df = full.iloc[a:b].reset_index(drop=True)
        S, outs, _ = run_m12(ctx_of(df, "ES", "5"))
        ldn = [lv.startT for _, lv in levels(outs, T.SRC_LDN)]
        am = [lv.startT for _, lv in levels(outs, T.SRC_NYAM)]
        self.assertEqual({dt.datetime.fromtimestamp(x / 1000, LDN).strftime("%H:%M") for x in ldn}, {"07:00"})
        self.assertEqual({dt.datetime.fromtimestamp(x / 1000, NY).strftime("%H:%M") for x in am}, {"09:30"})
        self.assertEqual({dt.datetime.fromtimestamp(x / 1000, UTC).strftime("%H:%M") for x in ldn}, {"06:00", "07:00"})
        self.assertEqual({dt.datetime.fromtimestamp(x / 1000, UTC).strftime("%H:%M") for x in am}, {"13:30", "14:30"})


if __name__ == "__main__":
    unittest.main(verbosity=1)
