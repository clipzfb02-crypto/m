#!/usr/bin/env python3
"""Tests of ref_s16_alerts (BUILD_PLAN S16, M24 DOL alerts).

Groups:
  1 formatting (format.mintick without separators, U+2212, ATR to 1 decimal, NY dates);
  2 data-quality subsystems: dqCode packing, the worst-subsystem rule, the words and counters, raw-flag states;
  3 scope rules: R1 at 9 / 10 / 11 engine bars, R2 on 2 / 3 of the previous 4 (no class on 4 of 5), held events of
    classes 9-15 never sent late, class independence, non-engine bars;
  4 each class: 8 (OFF by default, key change at an unchanged price, reset, deferral, a target no longer shown is
    not announced, brute-force cross-check of X-DOL (a)-(c)), 9 (destinations 7/8/12, not 11, the t-1 side, no
    class 8 dependence), 10-12 (rank for 10 only, both sides), 13 (R-85 window, the 1h 14:45 fixture, once per
    event, tier B ignored), 14 (EMPTY list once, current list never, re-degrade, WARMING->DEGRADED, no
    DEGRADED->BLOCKED, price/feed never), 15;
  5 R-111 non-standard chart gating; messages (the class 8 worked example exactly, the string scan and planted
    faults, the dq suffix, bundle order and toggles); check_records; the CLI; the verifier fixes of the scan (no
    "edge" at all, provisional messages scanned, one bundled alert() per bar, alert frequencies, alertcondition
    placeholders);
  6 real data: DEV-58's simulator numbers on the S10 T5 probe runs (skipped when the run files are absent);
  7 the S16 alert rulings ARCH §20.2 R-122…R-141 (2026-12-18): exact templates and planted template faults, class 14
    words, the class 15 key (formT), STALE at the bar's open time, INT-01 event lines, <tf> labels, the provisional
    text, the eight alertcondition messages and titles, R-124's bundle order, the probe preset s16 with
    --require-pass (parity verdict), Pine R2 windows and mask bits off engine bars.
Run: $SP/apexvenv/bin/python -I -m unittest discover -s apex/APEX_TESTS/phase5/ref/tests -p 'test_ref_s16*'
"""
from __future__ import annotations

import contextlib
import csv
import io
import json
import os
import random
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.dirname(HERE)
sys.path.insert(0, REF)

import ref_s16_alerts as A  # noqa: E402

OUT = os.path.abspath(os.path.join(REF, "..", "out"))
NQ_PROBE = os.path.join(OUT, "S10P_NQ60.json")
ES_PROBE = os.path.join(OUT, "S10P_ES5F.json")
M5 = 5 * 60000
T0 = A.T0
CLEAN = {"ev_state": "OK"}      # bar_index >= 513 and a current list: every subsystem OK


def row(n, side=None, kt=None, price=101.0, **kw):
    r = {"time": T0 + n * M5, "bar_index": 600 + n, **CLEAN}
    if side:
        r.update(A._tgt(side, kt, price))
    r.update(kw)
    return r


def sim(rows, **params):
    return A.simulate(rows, params)


def fired(res, cls):
    return [b["n"] for b in res["bars"] if b.get("engine", True) and cls in b.get("flags", [])]


def held(res, cls):
    return [b["n"] for b in res["bars"] if b.get("engine", True) and cls in b.get("held", [])]


# ----------------------------------------------------------------------------------------------------------- group 1
class TestFormatting(unittest.TestCase):
    def test_mintick_price(self):
        self.assertEqual(A.fmt_price(6853.5, 0.25), "6853.50")
        self.assertEqual(A.fmt_price(21402.25, 0.25), "21402.25")
        self.assertEqual(A.fmt_price(1234567.5, 0.25), "1234567.50")          # no thousands separator
        self.assertEqual(A.fmt_price(100.13, 0.25), "100.25")                 # rounded to the mintick
        self.assertEqual(A.fmt_price(100.125, 0.25), "100.25")                # tie: up
        self.assertEqual(A.fmt_price(1.005, 0.01), "1.01")
        self.assertEqual(A.fmt_price(6853.5, 1), "6854")
        self.assertEqual(A.fmt_price(1.09375, 0.03125), "1.09375")
        self.assertEqual(A.fmt_price(-12.5, 0.25), "\u221212.50")             # U+2212
        self.assertEqual(A.fmt_price(-0.1, 0.25), "0.00")                     # no minus zero
        self.assertNotIn(",", A.fmt_price(98765432.0, 0.01))

    def test_one_decimal_and_dates(self):
        self.assertEqual(A.fmt_1dp(1.75), "1.8")
        self.assertEqual(A.fmt_1dp(1.25), "1.3")
        self.assertEqual(A.fmt_1dp(-0.04), "0.0")
        self.assertEqual(A.fmt_1dp(-2.35), "\u22122.4")
        self.assertEqual(A.ny_date(1768989600000, "NONE"), "2026-01-21")      # 10:00 UTC = 05:00 NY
        self.assertEqual(A.ny_date(1768964400000, "NONE"), "2026-01-20")      # 03:00 UTC = 22:00 NY the day before
        self.assertEqual(A.ny_clock(1769024700000), "14:45")
        self.assertEqual((A.tf_label(5), A.tf_label(60), A.tf_label(240), A.tf_label(1440)), ("5m", "1h", "4h", "1D"))


    def test_formed_date_is_the_trading_date(self):
        """R-169: +6 h on CME, +7 h on FX, no shift on the other templates; class 13's clock is not shifted."""
        t = 1768946400000                                                     # Tue 2026-01-20 17:00 NY (22:00 UTC)
        h = 3600000
        for ms, cme, fx, plain in ((t - h, "2026-01-20", "2026-01-20", "2026-01-20"),      # 16:00
                                   (t - 1, "2026-01-20", "2026-01-20", "2026-01-20"),
                                   (t, "2026-01-20", "2026-01-21", "2026-01-20"),          # 17:00: the FX day opens
                                   (t + h - 1, "2026-01-20", "2026-01-21", "2026-01-20"),
                                   (t + h, "2026-01-21", "2026-01-21", "2026-01-20"),      # 18:00: the CME day opens
                                   (t + 7 * h, "2026-01-21", "2026-01-21", "2026-01-21")): # midnight
            self.assertEqual((A.ny_date(ms, "CME"), A.ny_date(ms, "FX")), (cme, fx), ms)
            for tpl in ("CRYPTO", "EQUITY", "NONE"):
                self.assertEqual(A.ny_date(ms, tpl), plain, (ms, tpl))
        self.assertEqual([A.ny_date(t + d * h, "CRYPTO") for d in (2, 1.999)], ["2026-01-21", "2026-01-20"])   # the UTC day
        # July (New York summer time): Sun 2026-07-05 18:00 NY = 22:00 UTC is Monday's session
        self.assertEqual([A.ny_date(1783288800000, x) for x in ("CME", "FX", "NONE")],
                         ["2026-07-06", "2026-07-06", "2026-07-05"])
        with self.assertRaises(KeyError):
            A.ny_date(t, "cme")                                               # never a silent "no shift"
        # through the messages: the level's date and class 15's gap date
        lv = {"target": {"side": 1, "price": 1.0, "name": "PDH", "formt": t + h, "dist": None, "key": (0, 4, t + h)}}
        gap = {"side": 1, "obj": {"bot": 1.0, "top": 2.0, "formt": t + h}}
        for tpl, d in (("CME", "2026-01-21"), ("FX", "2026-01-21"), ("CRYPTO", "2026-01-20")):
            p = {**A.DEFAULT_PARAMS, "sess_tpl": tpl}
            self.assertIn("PDH formed " + d + " [", A.message(8, lv, p, None))
            self.assertIn("gap formed " + d + " ·", A.message(15, gap, p, None))
            self.assertIn("at 2026-01-20 18:00 NY", A.message(13, {"event": {"t": t + h}}, p, None))
        with self.assertRaises(ValueError):
            A.simulate([row(0)], {"symbol": "EURUSD"})                        # another symbol needs its template
        with self.assertRaises(ValueError):
            A.simulate([row(0)], {"sess_tpl": "LSE"})


# ----------------------------------------------------------------------------------------------------------- group 2
class TestDataQuality(unittest.TestCase):
    def test_pack_round_trip_and_feed_slot(self):
        st = [0, 3, 2, 1, 1, 1]
        code = A.encode_dq(st)
        self.assertEqual(code, 3 * 4 + 2 * 16 + 1 * 64 + 1 * 256)
        self.assertEqual(A.decode_dq(code), [0, 3, 2, 1, 1, 0])               # feed slot is always 0

    def test_worst_rule(self):
        W = A.worst_subsystem
        self.assertEqual(W([0] * 6), (-1, A.OK))
        self.assertEqual(W([0, 0, 0, 1, 0, 0]), (3, A.DEGRADED))
        self.assertEqual(W([0, 0, 0, 1, 1, 0]), (4, A.DEGRADED))              # DEGRADED: highest j wins
        self.assertEqual(W([0, 3, 0, 0, 3, 0]), (1, A.WARMING))               # WARMING: lowest j
        self.assertEqual(W([0, 3, 0, 1, 1, 0]), (1, A.WARMING))               # WARMING > DEGRADED
        self.assertEqual(W([0, 3, 2, 1, 3, 0]), (2, A.BLOCKED))               # BLOCKED > WARMING
        self.assertEqual(W([0, 0, 0, 1, 0, 1]), (3, A.DEGRADED))              # the suffix never reads the feed
        self.assertEqual(W([0, 0, 0, 1, 0, 1], include_feed=True), (5, A.DEGRADED))

    def test_words_and_counters(self):
        w = A.dq_words
        self.assertIsNone(w(-1, A.OK))
        self.assertEqual(w(1, A.WARMING, bar_index=412), "○ warming 412/513 [L1]")
        self.assertEqual(w(1, A.WARMING, bar_index=412, counter_base=1), "○ warming 413/513 [L1]")
        self.assertEqual(w(1, A.WARMING, bar_index=900, slot_min=3), "○ volatility slots 3/5 sessions [L1]")
        self.assertEqual(w(1, A.WARMING, bar_index=900, slot_min=5), "○ volatility warming [L1]")
        self.assertEqual(w(1, A.WARMING, bar_index=900, slot_min=None), "○ volatility warming [L1]")
        self.assertEqual(w(1, A.WARMING, bar_index=100, slot_min=3), "○ warming 100/513 [L1]")   # warm binds first
        self.assertEqual(w(2, A.BLOCKED), "● non-standard chart: DOL off [L1]")                 # R-111
        self.assertEqual(w(3, A.DEGRADED), "◐ event risk unknown [L1]")
        self.assertEqual(w(4, A.DEGRADED), "◐ volume unavailable [L1]")
        self.assertEqual(w(4, A.WARMING, bar_index=50), "○ volume warming 50/99 [L1]")
        self.assertTrue(w(0, A.DEGRADED).startswith("UNSPECIFIED"))

    def test_states_from_raw_flags(self):
        S = lambda **r: A.dq_states_from_row(r, {})
        self.assertEqual(S(bar_index=600, ev_state="OK"), [0] * 6)
        self.assertEqual(S(bar_index=100, ev_state="OK")[1], A.WARMING)       # bar < 513
        self.assertEqual(S(bar_index=600, ev_state="OK", vstate=-1)[1], A.WARMING)
        self.assertEqual(S(bar_index=600, ev_state="OK", vstate=1)[1], A.OK)
        self.assertEqual(S(bar_index=600)[3], A.DEGRADED)                     # default EMPTY list
        self.assertEqual(S(bar_index=600, ev_state="STALE")[3], A.DEGRADED)
        self.assertEqual(S(bar_index=50, ev_state="OK")[4], A.WARMING)        # bar < 99
        self.assertEqual(S(bar_index=99, ev_state="OK")[4], A.OK)
        self.assertEqual(S(bar_index=600, ev_state="OK", wfeed=0.0)[4], A.DEGRADED)
        self.assertEqual(S(bar_index=600, ev_state="OK", volume=None)[4], A.DEGRADED)
        self.assertEqual(S(bar_index=600, ev_state="OK", novol=True)[4], A.DEGRADED)
        self.assertEqual(S(bar_index=50, ev_state="OK", novol=True)[4], A.DEGRADED)    # unavailable beats warming
        self.assertEqual(S(bar_index=600, ev_state="OK", std_chart=False)[2], A.BLOCKED)
        ev = [{"t": T0 + 3600000, "tier": "A"}]
        D = lambda r, **pp: A.dq_states_from_row({"bar_index": 600, **r}, {"events": ev, **pp})[3]
        self.assertEqual(D({"time": T0}), A.OK)
        # R-131: STALE iff the last event is before the bar's OPEN time (built S6 rule `evT.last() < time`)
        self.assertEqual(D({"time": T0 + 3600000 - 1800000}), A.OK)          # event inside the bar: still OK
        self.assertEqual(D({"time": T0 + 3600000}), A.OK)                    # event at the open: not before it
        self.assertEqual(D({"time": T0 + 3600000 + 1}), A.DEGRADED)          # every event before the open: STALE
        self.assertEqual(D({"time_close": T0 + 3600000 + 1800000}, tf_minutes=60), A.OK)    # open from close - tf
        self.assertEqual(D({"time_close": T0 + 7200000 + 1}, tf_minutes=60), A.DEGRADED)
        self.assertEqual(A.dq_states_from_row({"bar_index": 600, "dq_code": 64}, {})[3], A.DEGRADED)


# ----------------------------------------------------------------------------------------------------------- group 3
def ifvg(n, key, side=1):
    s = "up" if side == 1 else "dn"
    # R-132: the class 15 key is the inverted FVG's formT, so each test key gets its own formT
    return row(n, **{f"ifvg_{s}": 1, f"ifvg_kind_{s}": 7, f"ifvg_keytk_{s}": key, f"ifvg_formt_{s}": T0 - key * M5,
                     f"ifvg_top_{s}": 101.0, f"ifvg_bot_{s}": 100.0})


class TestScopeRules(unittest.TestCase):
    def test_r1_repeat_spacing_9_10_11(self):
        for gap, expect in ((9, False), (10, False), (11, True)):
            rows = [ifvg(0, 5)] + [row(n) for n in range(1, gap)] + [ifvg(gap, 5)]
            res = sim(rows)
            self.assertEqual(fired(res, 15), [0, gap] if expect else [0], gap)
            self.assertEqual(held(res, 15), [] if expect else [gap], gap)

    def test_r1_is_per_side_and_class(self):
        rows = [ifvg(0, 5, 1), ifvg(1, 5, -1)]                                # same key, other side: a new key
        self.assertEqual(fired(sim(rows), 15), [0, 1])

    def test_r2_windows_3_4_5_of_5(self):
        rows = [ifvg(n, 100 + n) for n in range(30)]                          # a new key every bar
        res = sim(rows)
        f = set(fired(res, 15))
        self.assertEqual(sorted(f)[:6], [0, 1, 2, 5, 6, 7])                   # FFFHH FFFHH ...
        self.assertEqual(held(res, 15)[:4], [3, 4, 8, 9])
        for s in range(0, 26):
            self.assertLessEqual(sum(1 for m in range(s, s + 5) if m in f), 3, s)    # never 4 of 5
        self.assertTrue(A.check_records(A.fire_records(res["bars"]))["pass"])

    def test_r2_two_of_four_allows(self):
        rows = [ifvg(0, 1), ifvg(1, 2), row(2), row(3), ifvg(4, 3)]           # 2 of the previous 4 fired: allowed
        self.assertEqual(fired(sim(rows), 15), [0, 1, 4])
        rows = [ifvg(0, 1), ifvg(1, 2), ifvg(2, 3), row(3), ifvg(4, 4)]       # 3 of the previous 4: held
        res = sim(rows)
        self.assertEqual(fired(res, 15), [0, 1, 2])
        self.assertEqual(held(res, 15), [4])

    def test_held_event_not_sent_later(self):
        rows = [ifvg(n, 10 + n) for n in range(4)] + [row(4), row(5), row(6)]
        res = sim(rows)
        self.assertEqual(held(res, 15), [3])
        keys = [f["key"] for b in res["bars"] for f in b.get("fires", []) if f["cls"] == 15]
        self.assertNotIn("ft:%d" % (T0 - 13 * M5), keys)                     # key 13 never fires
        self.assertEqual(res["rates"]["classes"]["15"]["held_events"], 1)
        b3 = [b for b in res["bars"] if b.get("n") == 3][0]
        self.assertEqual(b3["held_mask"], 1 << (15 - 8))

    def test_r2_counts_a_bar_once_and_classes_are_independent(self):
        def both(n, k):
            r = ifvg(n, k, 1)
            r.update({k2: v for k2, v in ifvg(n, k, -1).items() if "_dn" in k2})
            r.update(sel_to_up=9, sel_kind_up=1, sel_keytk_up=900 + n, sel_formt_up=T0)
            return r
        res = sim([both(n, n) for n in range(4)])
        self.assertEqual(fired(res, 15), [0, 1, 2])                           # 2 fires per bar count as 1 bar
        self.assertEqual(sum(len([f for f in b["fires"] if f["cls"] == 15]) for b in res["bars"]), 6)
        self.assertEqual(fired(res, 11), [0, 1, 2])                           # its own R2 history
        self.assertEqual(held(res, 11), [3])

    def test_non_engine_bars_do_not_count(self):
        rows = [ifvg(0, 5)] + [row(n, engine=0) for n in range(1, 6)] + [row(n) for n in range(6, 16)] + [ifvg(16, 5)]
        res = sim(rows)
        # engine bars: row 0 is n 0; rows 6..15 are n 1..10; row 16 is n 11 -> R1 allows (11 > 10)
        self.assertEqual(fired(res, 15), [0, 11])
        self.assertTrue(all("n" not in b for b in res["bars"][1:6]))
        rows[16 - 1] = row(15, engine=0)                                      # now row 16 is engine bar 10: held
        self.assertEqual(fired(sim(rows), 15), [0])


# ----------------------------------------------------------------------------------------------------------- group 4
class TestClass8(unittest.TestCase):
    def test_default_off_flag_still_set(self):
        rows = [row(0, -1, 27414, 6853.5)]
        res = sim(rows)
        self.assertEqual(fired(res, 8), [0])                                  # the alertcondition's flag
        self.assertIsNone(res["bars"][0]["bundle"])                           # not in the bundle (default OFF)
        self.assertEqual(res["rates"]["classes"]["8"]["in_bundle_bars"], 0)
        res = sim(rows, toggles={8: True})
        self.assertEqual(res["bars"][0]["bundle"], res["bars"][0]["fires"][0]["text"])
        self.assertFalse(A.DEFAULT_TOGGLES[8])
        self.assertTrue(A.DEFAULT_TOGGLES[9])
        self.assertFalse(any(A.DEFAULT_TOGGLES[c] for c in (10, 11, 12, 13, 14, 15)))

    def test_key_change_at_unchanged_price_and_side_change(self):
        rows = [row(0, 1, 10, 101.0), row(1, 1, 10, 101.0), row(2, 1, 11, 101.0), row(3, -1, 11, 101.0),
                row(4, -1, 11, 101.0)]
        res = sim(rows)
        self.assertEqual(fired(res, 8), [0, 2, 3])
        rows[2] = row(2, 1, 10, 101.0, t_formt=1768989600000 + 3600000)       # formT alone changes the key
        self.assertEqual(fired(sim(rows), 8), [0, 2, 3])

    def test_reset_on_no_target_then_r1(self):
        for gap in (9, 10, 11):
            rows = [row(0, 1, 10)] + [row(n) for n in range(1, gap)] + [row(n, 1, 10) for n in range(gap, 16)]
            res = sim(rows)
            self.assertEqual(fired(res, 8), [0, 11], gap)                     # announced at 11 (deferred if gap < 11)
            self.assertEqual(res["rates"]["classes"]["8"]["deferred"], 0 if gap == 11 else 1)
            self.assertEqual(held(res, 8), list(range(gap, 11)))

    def test_deferral_by_r2_and_not_shown_not_announced(self):
        keys = [1, 2, 3, 4, 4, 4]
        res = sim([row(n, 1, k) for n, k in enumerate(keys)])
        self.assertEqual(fired(res, 8), [0, 1, 2, 5])                         # key 4 held at 3 and 4, announced at 5
        self.assertEqual(held(res, 8), [3, 4])
        self.assertEqual(res["rates"]["classes"]["8"]["deferred"], 1)
        self.assertEqual(res["bars"][5]["ann8"], "1|1:4:1768989600000")
        keys = [1, 2, 3, 4, 5, 6]
        res = sim([row(n, 1, k) for n, k in enumerate(keys)])
        self.assertEqual(fired(res, 8), [0, 1, 2, 5])                         # 4 and 5 are never announced
        r8 = res["rates"]["classes"]["8"]
        self.assertEqual((r8["deferred"], r8["never_announced"]), (0, 2))

    def test_return_to_recent_key_waits_for_r1(self):
        keys = [1, 2, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
        res = sim([row(n, 1, k) for n, k in enumerate(keys)])
        self.assertEqual(fired(res, 8), [0, 1, 11])
        self.assertEqual(res["rates"]["classes"]["8"]["longest_unannounced_run"], 9)

    def test_bruteforce_cross_check(self):
        for seed in range(6):
            rng = random.Random(seed)
            shown, rows = [], []
            cur = (1, 1)
            for n in range(3000):
                u = rng.random()
                if u < 0.03:
                    s = None
                else:
                    if u < 0.45:
                        cur = (rng.choice((1, -1)), rng.randrange(6))
                    s = cur
                shown.append(None if s is None else (s[0], (1, s[1], 1768989600000)))
                rows.append(row(n, *(s if s else (None, None))))
            got = [8 in b["flags"] for b in sim(rows)["bars"]]
            self.assertEqual(got, A.class8_bruteforce(shown), seed)


def reach_rows(seq):
    """seq of (side, kt, dest-of-the-previous-target-or-None)."""
    rows = []
    for n, (side, kt, dest) in enumerate(seq):
        r = row(n, side, kt, 100.0 + kt)
        if dest is not None:
            ps = seq[n - 1][0]
            r["to_up" if ps == 1 else "to_dn"] = dest
        rows.append(r)
    return rows


class TestClass9(unittest.TestCase):
    def test_destinations(self):
        for dest, expect in ((8, True), (7, True), (12, True), (11, False), (0, False), (9, False), (10, False)):
            res = sim(reach_rows([(1, 1, None), (1, 2, dest)]))
            self.assertEqual(fired(res, 9), [1] if expect else [], dest)
        res = sim(reach_rows([(1, 1, None), (1, 2, 12)]))
        self.assertIn(" · traded through [L3] · ", res["bars"][1]["fires"][1]["text"])
        self.assertIn("BSL 101.00", res["bars"][1]["fires"][1]["text"])       # the t-1 target is named

    def test_reach_words_by_kind(self):
        """R-153: a zone (kinds 2-5) is entered, a point level is traded through; the retired midpoint text fails."""
        for kind, words in ((0, "traded through"), (1, "traded through"), (2, "zone entered"), (5, "zone entered"),
                            (8, "traded through"), (10, "traded through")):
            rows = reach_rows([(1, 1, None), (1, 2, 8)])
            rows[0]["t_kind"] = kind
            f = sim(rows)["bars"][1]["fires"][1]
            self.assertIn(f" · {words} [L3] · ", f["text"], kind)
            self.assertEqual(A.check_message(f["text"], 9, expected_suffix=sim(rows)["bars"][1]["suffix"]), [], f["text"])
            self.assertIn(f"target {words} · ", A.provisional_message(
                {"side": 1, "price": 1.0, "name": "x", "formt": 0, "key": (kind, 4, 0)}, A.DEFAULT_PARAMS))
            old = f["text"].replace(words + " [L3]", "filled to its midpoint [L3]")
            self.assertTrue(A.check_message(old, 9, expected_suffix=sim(rows)["bars"][1]["suffix"]), old)

    def test_reads_the_side_shown_at_t_minus_1(self):
        rows = reach_rows([(1, 1, None), (-1, 2, None)])
        rows[1]["to_up"] = 8
        res = sim(rows)
        self.assertEqual(fired(res, 9), [1])
        self.assertEqual(res["bars"][1]["fires"][-1]["side"], 1)
        rows[1].pop("to_up")
        rows[1]["to_dn"] = 8                                                  # the t side's destination: ignored
        self.assertEqual(fired(sim(rows), 9), [])
        rows[1].pop("to_dn")
        rows[1]["best_to"] = 7                                                # fallback field
        self.assertEqual(fired(sim(rows), 9), [1])

    def test_needs_a_previous_target(self):
        rows = [row(0), row(1, 1, 2, to_up=8, to_dn=8)]
        self.assertEqual(fired(sim(rows), 9), [])

    def test_independent_of_class8(self):
        rows = [row(n, 1, k, 100.0 + k) for n, k in enumerate([1, 2, 3, 4])]  # key 4 is held by R2 (not announced)
        rows.append(row(4, 1, 5, 105.0, to_up=8))
        res = sim(rows)
        self.assertNotIn(3, fired(res, 8))
        self.assertEqual(held(res, 8), [3, 4])
        self.assertEqual(fired(res, 9), [4])
        self.assertIn("BSL 104.00", res["bars"][4]["fires"][-1]["text"])       # the unannounced t-1 target

    def test_r2_holds_and_drops(self):
        res = sim(reach_rows([(1, 1, None), (1, 2, 8), (1, 3, 8), (1, 4, 8), (1, 5, 8), (1, 6, None)]))
        self.assertEqual(fired(res, 9), [1, 2, 3])
        self.assertEqual(held(res, 9), [4])
        self.assertEqual(res["bars"][4]["held_mask"] & (1 << 1), 2)


def sel(n, s, dest, rank=None, kt=50, **kw):
    r = row(n, **kw)
    r.update({f"sel_to_{s}": dest, f"sel_kind_{s}": 2, f"sel_keytk_{s}": kt, f"sel_formt_{s}": 1768900000000,
              f"sel_price_{s}": 125.0, f"sel_name_{s}": "PDH"})
    if rank is not None:
        r[f"sel_rank_{s}"] = rank
    return r


class TestClass10to12(unittest.TestCase):
    def test_triggers(self):
        self.assertEqual(fired(sim([sel(0, "up", 8, 1)]), 10), [0])
        self.assertEqual(fired(sim([sel(0, "up", 8, 0)]), 10), [])            # unranked at t-1
        self.assertEqual(fired(sim([sel(0, "up", 8)]), 10), [])
        self.assertEqual(fired(sim([sel(0, "dn", 9)]), 11), [0])              # no rank needed
        self.assertEqual(fired(sim([sel(0, "dn", 10)]), 12), [0])
        for d in (6, 7, 11, 12, 13):
            res = sim([sel(0, "up", d, 1)])
            self.assertEqual(sum(len(fired(res, c)) for c in (10, 11, 12)), 0, d)

    def test_both_sides_and_order(self):
        r = sel(0, "dn", 8, 1)
        r.update({k: v for k, v in sel(0, "up", 8, 1).items() if k.endswith("_up")})
        res = sim([r], toggles={10: True})
        f = [x for x in res["bars"][0]["fires"] if x["cls"] == 10]
        self.assertEqual([x["side"] for x in f], [1, -1])                     # ▲ before ▼
        self.assertEqual(res["bars"][0]["bundle"].split("\n")[0][:16], "APEX ▲ liquidity")
        self.assertIn("SSL 125.00", f[1]["text"])

    def test_independent_of_shown_dol(self):
        res = sim([sel(0, "up", 9)])                                          # no shown target at all
        self.assertEqual(fired(res, 11), [0])
        self.assertEqual(fired(res, 8), [])


class TestClass13(unittest.TestCase):
    def test_1h_fixture(self):
        rows, params = A.scenario("class13_1h")
        res = A.simulate(rows, params)
        b = [x for x in res["bars"] if 13 in x.get("flags", [])]
        self.assertEqual(len(b), 1)
        self.assertEqual(A.ny_clock(b[0]["time"] + 3600000), "14:00")        # the bar closing 14:00
        self.assertEqual(b[0]["bundle"], "APEX tier-A event ahead · MNQ1! 1h · tier A at 2026-01-21 14:45 NY [L1] · "
                                         "not a trade signal")              # R-122 (no event name: REG INT-01)

    def _ev_rows(self, tf_min, evs, n=40, nonengine=()):
        tf = tf_min * 60000
        rows = [{"time": T0 + i * tf, "bar_index": 600 + i, "ev_state": "OK"} for i in range(n)]
        for i in nonengine:
            rows[i]["engine"] = 0
        return A.simulate(rows, {"tf_minutes": tf_min, "events": evs})

    def test_window_5m_first_engine_bar_once(self):
        e = T0 + 12 * M5                                                      # 07:00 NY
        res = self._ev_rows(5, [{"t": e, "tier": "A"}])
        # first bar with 0 <= e - time_close <= 30 min: close = e - 30 min, open = e - 35 min = bar 5
        self.assertEqual([b["i"] for b in res["bars"] if 13 in b.get("flags", [])], [5])
        res = self._ev_rows(5, [{"t": e, "tier": "A"}], nonengine=(5,))
        self.assertEqual([b["i"] for b in res["bars"] if 13 in b.get("flags", [])], [6])
        res = self._ev_rows(5, [{"t": e, "tier": "B"}])
        self.assertEqual(fired(res, 13), [])
        res = self._ev_rows(5, [{"t": e, "tier": "A-FOMC"}])
        self.assertEqual(len(fired(res, 13)), 1)

    def test_window_bounds(self):
        tf = 240
        for off, expect in ((0, True), (tf * 60000, True), (tf * 60000 + 1, False), (-1, False)):
            # one bar only: time_close = T0 + 4h; event at time_close + off
            rows = [{"time": T0, "bar_index": 600, "ev_state": "OK"}]
            res = A.simulate(rows, {"tf_minutes": tf, "events": [{"t": T0 + tf * 60000 + off, "tier": "A"}]})
            self.assertEqual(fired(res, 13), [0] if expect else [], off)
        rows = [{"time": T0, "bar_index": 600, "ev_state": "OK"}]             # 5m: window 30 min, not 5
        res = A.simulate(rows, {"tf_minutes": 5, "events": [{"t": T0 + M5 + 30 * 60000, "tier": "A"}]})
        self.assertEqual(fired(res, 13), [0])

    def test_held_event_dropped(self):
        evs = [{"t": T0 + 12 * M5 + k * M5, "tier": "A", "name": f"e{k}"} for k in range(4)]
        res = self._ev_rows(5, evs)
        self.assertEqual([b["i"] for b in res["bars"] if 13 in b.get("flags", [])], [5, 6, 7])
        self.assertEqual([b["i"] for b in res["bars"] if 13 in b.get("held", [])], [8])
        txt = " ".join(f["text"] for b in res["bars"] for f in b.get("fires", []))
        self.assertIn("at 2026-01-20 07:10 NY", txt)                          # e2 fired
        self.assertNotIn("at 2026-01-20 07:15 NY", txt)                       # e3 held on its first bar: used up


class TestClass14(unittest.TestCase):
    def test_empty_list_once(self):
        rows, params = A.scenario("class14_empty")
        res = A.simulate(rows, params)
        self.assertEqual(fired(res, 14), [0])
        f = [x for x in res["bars"][0]["fires"] if x["cls"] == 14][0]
        self.assertEqual(f["key"], f"j:3:{T0}")
        self.assertTrue(f["text"].endswith(" · ◐ event risk unknown [L1]"))

    def test_current_list_never_and_volume_redegrade(self):
        rows = [row(n) for n in range(20)]
        self.assertEqual(fired(sim(rows), 14), [])
        rows, params = A.scenario("class14_volume")
        res = A.simulate(rows, params)
        self.assertEqual(fired(res, 14), [2, 7])                              # drop, recover, drop again
        self.assertTrue(all(f["text"].endswith("◐ volume unavailable [L1]") for b in res["bars"]
                            for f in b.get("fires", []) if f["cls"] == 14))

    def test_transitions_by_dq_code(self):
        def run(codes):
            return fired(sim([row(n, dq_code=c) for n, c in enumerate(codes)]), 14)
        D, B, W = A.DEGRADED, A.BLOCKED, A.WARMING
        j1 = lambda s: s * 4
        self.assertEqual(run([j1(W), j1(D)]), [1])                            # WARMING -> DEGRADED
        self.assertEqual(run([j1(D), j1(B)]), [0])                            # OK(before) -> D fires; D -> B does not
        self.assertEqual(run([0, j1(B)]), [1])                                # OK -> BLOCKED
        self.assertEqual(run([j1(W), j1(W)]), [])                             # WARMING is not a warning
        self.assertEqual(run([0, 1, 2, 0]), [])                               # price never raises it
        self.assertEqual(run([0, 1024]), [])                                  # feed slot (j = 5) is ignored
        self.assertEqual(run([0, 64 + 256]), [1])                             # two subsystems in one bar: one bar
        res = sim([row(0, dq_code=0), row(1, dq_code=64 + 256)])
        self.assertEqual(sorted(f["key"] for f in res["bars"][1]["fires"]), [f"j:3:{T0 + M5}", f"j:4:{T0 + M5}"])

    def test_first_engine_bar_counts_ok_before(self):
        self.assertEqual(fired(sim([row(0, dq_code=3 * 4)]), 14), [])         # WARMING at the first bar
        self.assertEqual(fired(sim([row(0, dq_code=2 * 16)]), 14), [0])       # BLOCKED at the first bar

    def test_dq_code_path_equals_raw_path(self):
        rows, params = A.scenario("warmup")
        raw = A.simulate(rows, params)
        coded = A.simulate([{**r, "dq_code": b["dq_code"]} for r, b in zip(rows, raw["bars"])], params)
        self.assertEqual([b["flags"] for b in raw["bars"]], [b["flags"] for b in coded["bars"]])
        self.assertEqual([b["suffix"] for b in raw["bars"]], [b["suffix"] for b in coded["bars"]])
        self.assertEqual(raw["bars"][0]["suffix"], "○ warming 0/513 [L1]")
        self.assertEqual(fired(raw, 14), [0])                                 # events (EMPTY) at bar 0


class TestClass15(unittest.TestCase):
    def test_new_ifvg(self):
        res = sim([ifvg(0, 9)], toggles={15: True})
        self.assertEqual(fired(res, 15), [0])
        self.assertIn("100.00–101.00", res["bars"][0]["bundle"])


# ----------------------------------------------------------------------------------------------------------- group 5
class TestNonStandardChart(unittest.TestCase):
    def test_gating(self):
        rows, params = A.scenario("nonstd")
        res = A.simulate(rows, params)
        for c in (8, 9, 10, 11, 12, 15):
            self.assertEqual(fired(res, c), [], c)
        self.assertEqual(fired(res, 14), [0])                                 # chart type BLOCKED from the start
        self.assertTrue(all(b["suffix"] == A.WORDS_CHART for b in res["bars"]))
        self.assertTrue(res["bars"][0]["bundle"].endswith(" · ● non-standard chart: DOL off [L1]"))
        evs = [{"t": rows[1]["time"] + M5 + 10 * 60000, "tier": "A"}]
        res = A.simulate(rows, {**params, "events": evs})
        self.assertEqual(len(fired(res, 13)), 1)                              # class 13 keeps its rule
        rows2 = [{**r, "std_chart": True} for r in rows]
        self.assertEqual(fired(A.simulate(rows2, params), 8), [0, 3])         # standard: class 8 fires


class TestMessages(unittest.TestCase):
    EXAMPLE = ("APEX DOL ▼ new target · MNQ1! 5m · SSL 6853.50 · NY PM low formed 2026-01-21 · 1.8 ATR [L2] · "
               "not a trade signal")

    def test_class8_worked_example(self):
        rows, params = A.scenario("class8_example")
        res = A.simulate(rows, params)
        self.assertEqual(res["bars"][0]["bundle"], self.EXAMPLE)
        res = A.simulate([{k: v for k, v in rows[0].items() if k != "ev_state"}], params)
        self.assertEqual(res["bars"][0]["bundle"], self.EXAMPLE + " · ◐ event risk unknown [L1]")

    def test_every_generated_message_passes_the_scan(self):
        rows, params = A.stress_rows(n=6000, seed=3)
        res = A.simulate(rows, params)
        n = 0
        for b in res["bars"]:
            for f in b.get("fires", []):
                n += 1
                self.assertEqual(A.check_message(f["text"], f["cls"], expected_suffix=b["suffix"]), [], f["text"])
        self.assertGreater(n, 500)
        for name in A.list_scenarios()[:-1]:
            r2, p2 = A.scenario(name)
            for b in A.simulate(r2, p2)["bars"]:
                for f in b.get("fires", []):
                    self.assertEqual(A.check_message(f["text"], f["cls"], expected_suffix=b["suffix"]), [], f["text"])

    def test_planted_faults(self):
        ok = self.EXAMPLE
        self.assertEqual(A.check_message(ok, 8, expected_suffix=None), [])
        bad = {
            "APEX DOL ▼ new target · MNQ1! 5m · SSL 6,853.50 · NY PM low formed 2026-01-21 · 1.8 ATR [L2] · not a trade signal": "','",
            ok.replace("not a trade signal", "an edge"): "not a trade signal",
            ok + " · edge": "'edge'",
            ok + " · BUY": "BUY",
            ok + " · win rate": "win rate",
            ok + " · 64%": "'%'",
            ok.replace(" [L2]", ""): "type tag",
            ok.replace(" formed 2026-01-21", ""): "formation date",
            ok.replace("SSL 6853.50", "SSL -6853.50"): "ASCII",
            ok + " · ◐ no new candle: market closed or data late [L1]": "feed",
            "MNQ1! APEX DOL ▼ new target · not a trade signal [L2] formed 2026-01-21": "start",
            "APEX DOL ▼ MNQ1! 5m · new target · not a trade signal [L2] formed 2026-01-21": "first segment",
            ok + " · strong": "strong",
            ok + " · smart money": "L5",
        }
        for msg, why in bad.items():
            probs = A.check_message(msg, 8)
            self.assertTrue(any(why.strip("'") in p for p in probs), (msg, probs))
        # verifier fix V1: no "edge" at all in a message (card L715 "finds no "edge""; R-106 item 6 "never "edge"
        # wording"); lint_apex.sh's negations govern source strings, not messages
        for neg in (" · not an edge", " · no edge", " · no measured edge", " · zero-edge", " · range edges"):
            self.assertTrue(any("edge" in p for p in A.check_message(ok + neg, 8)), neg)
        self.assertEqual(A.check_message(ok.replace("NY PM low", "hedge ledger low"), 8), [])   # not the word
        self.assertTrue(A.check_message(ok, 8, expected_suffix="◐ event risk unknown [L1]"))
        self.assertTrue(A.check_message(ok + " · ◐ event risk unknown [L1]", 8, expected_suffix=None))
        self.assertEqual(A.check_message(ok + " · ◐ event risk unknown [L1]", 8,
                                         expected_suffix="◐ event risk unknown [L1]"), [])
        self.assertEqual(A.check_message(ok.replace("SSL", "BSL").replace("▼", "▲"), 8), [])   # "SSL"/"BSL" pass

    def test_bundle_order_and_toggles(self):
        r = row(1, 1, 2, to_up=8, sel_to_dn=8, sel_rank_dn=1, sel_kind_dn=1, sel_keytk_dn=3, sel_formt_dn=T0,
                sel_price_dn=90.0, ifvg_dn=1, ifvg_top_dn=95.0, ifvg_bot_dn=94.0, dq_code=64)
        rows = [row(0, 1, 1), r]
        evs = [{"t": T0 + 2 * M5 + 30 * 60000, "tier": "A", "name": "NFP"}]   # bar 0 is 35 min out: bar 1 first
        res = A.simulate(rows, {"events": evs, "toggles": {c: True for c in A.CLASSES}})
        b = res["bars"][1]
        self.assertEqual(b["flags"], [8, 9, 10, 13, 14, 15])
        self.assertEqual(b["mask"], 1 + 2 + 4 + 32 + 64 + 128)
        heads = [l.split(" · ")[0] for l in b["bundle"].split("\n")]
        self.assertEqual(heads, ["APEX DOL ▲ new target", "APEX DOL ▲ target reached", "APEX ▼ liquidity sweep",
                                 "APEX tier-A event ahead", "APEX data quality warning", "APEX ▼ new iFVG"])
        res = A.simulate(rows, {"events": evs})                               # defaults: class 9 only
        self.assertEqual([l.split(" · ")[0] for l in res["bars"][1]["bundle"].split("\n")], ["APEX DOL ▲ target reached"])
        res = A.simulate(rows, {"events": evs, "toggles": {9: False}})
        self.assertIsNone(res["bars"][1]["bundle"])
        self.assertEqual(res["bars"][1]["flags"], [8, 9, 10, 13, 14, 15])    # flags do not read the toggles


class TestRecordsAndCLI(unittest.TestCase):
    def test_check_records(self):
        ok = A.check_records([(0, 9, 1, "k"), (11, 9, 1, "k")])
        self.assertTrue(ok["pass"])
        bad = A.check_records([(0, 9, 1, "k"), (10, 9, 1, "k")])
        self.assertEqual(len(bad["refires"]), 1)
        bad = A.check_records([(n, 10, 1, f"k{n}") for n in (0, 1, 2, 4)])
        self.assertEqual(bad["windows_4of5"], [{"cls": 10, "start": 0}])
        self.assertTrue(A.check_records([(n, 10, 1, f"k{n}") for n in (0, 1, 2, 5)])["pass"])

    def test_scan_harness_with_dq(self):
        rows, params = A.stress_rows(n=1500, seed=5)
        # an EMPTY event list (events DEGRADED) and bar_index == row index (volatility and volume warming at the
        # start), so the suffix and its counters vary; the fake harness indexes its plots by bar_index
        rows = [{**{k: v for k, v in r.items() if k != "ev_state"}, "bar_index": i} for i, r in enumerate(rows)]
        res = A.simulate(rows, params)
        fake = {"plots": {"dq": [b.get("dq_code") for b in res["bars"]]}, "times": [r["time"] for r in rows],
                "alerts": [{"type": "alert", "message": b["bundle"], "bar_index": b["i"]}
                           for b in res["bars"] if b.get("bundle")]}
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "h.json")
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(fake, fh)
            out = A.scan_harness(path, dq_title="dq")
            self.assertTrue(out["dq_checked"])
            self.assertGreater(out["messages"], 50)
            self.assertEqual(out["failing"], 0, out["examples"][:2])
            self.assertTrue(any("○ warming" in a["message"] for a in fake["alerts"]))
            fake["alerts"][0]["message"] = fake["alerts"][0]["message"].replace("[L1]", "[L2]")   # planted
            fake["alerts"].append({"type": "alert", "message": "APEX DOL ▲ new target · not a trade signal [L2]",
                                   "bar_index": 700})
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(fake, fh)
            out = A.scan_harness(path, dq_title="dq")
            self.assertGreaterEqual(out["failing"], 2)
        self.assertEqual(A.classify_message("APEX DOL ▼ target reached · x"), 9)
        self.assertEqual(A.classify_message("APEX DOL ▼ new target · x"), 8)
        self.assertIsNone(A.classify_message("APEX something · x"))

    def test_compare_masks_exact_and_literal(self):
        rows, params = A.stress_rows(n=3000, seed=11)
        res = A.simulate(rows, params)
        pm = [b.get("mask", 0) for b in res["bars"]]
        ph = [b.get("held_mask", 0) for b in res["bars"]]
        cmp = A.compare_masks(res, pm, ph)
        self.assertTrue(cmp["pass_exact"] and cmp["pass_literal"], cmp)
        i = next(b["i"] for b in res["bars"] if 9 in b.get("flags", []))
        pm2 = list(pm)
        pm2[i] &= ~(1 << 1)                                                   # planted: a missing class 9 event
        cmp = A.compare_masks(res, pm2, ph)
        self.assertEqual((cmp["9"]["exact_mismatches"], cmp["9"]["literal_mismatches"]), (1, 1))
        ph2 = list(ph)
        ph2[i] |= 1 << 1                                                      # ... flagged held: literal passes
        self.assertEqual(A.compare_masks(res, pm2, ph2)["9"]["literal_mismatches"], 0)
        j = next(b["i"] for b in res["bars"] if b.get("engine", True) and not (b["cand_mask"] >> 2) & 1)
        ph3 = list(ph)
        ph3[j] |= 1 << 2                                                      # held without a class 10 candidate
        self.assertEqual(A.compare_masks(res, pm, ph3)["10"]["held_without_candidate"], 1)
        k = next(b["i"] for b in res["bars"] if not b.get("engine", True))
        pm4 = list(pm)
        pm4[k] = 2                                                            # a fire on a non-engine row
        self.assertEqual(A.compare_masks(res, pm4, ph)["9"]["fires_on_non_engine_rows"], 1)

    def test_unknown_keys_and_neng_engine_flag(self):
        rows = [sel(n, "dn", 9) for n in range(3)]
        for r in rows:
            for f in ("sel_kind_dn", "sel_keytk_dn", "sel_formt_dn"):
                r.pop(f)
        res = sim(rows)
        self.assertEqual(fired(res, 11), [0, 1, 2])                           # no key: R1 cannot hold
        self.assertEqual(res["rates"]["classes"]["11"]["unknown_keys"], 3)
        fake = {"times": [T0 + i * M5 for i in range(5)], "plots": {"nEng": [0, 1, 1, 2, None],
                "t5 T side": [1] * 5, "t5 T kind": [1] * 5, "t5 T keyTk": [3] * 5, "t5 T formT": [T0] * 5}}
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "h.json")
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(fake, fh)
            rows, meta = A.rows_from_harness(path, {"n_eng": "nEng"})
        self.assertEqual([r["engine"] for r in rows], [True, True, False, True, False])

    def test_cli_scenario_and_csv(self):
        py = sys.executable
        script = os.path.join(REF, "ref_s16_alerts.py")
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "o.json")
            p = subprocess.run([py, "-I", script, "run", "--scenario", "class8_example", "--out", out],
                               capture_output=True, text=True, timeout=120)
            self.assertEqual(p.returncode, 0, p.stderr)
            with open(out, encoding="utf-8") as fh:
                d = json.load(fh)
            self.assertEqual(d["bars"][0]["bundle"], TestMessages.EXAMPLE)
            self.assertEqual(d["rates"]["classes"]["8"]["fire_bars"], 1)
            rows, params = A.scenario("class9_reach")
            fields = sorted({k for r in rows for k in r})
            csvp = os.path.join(td, "rows.csv")
            with open(csvp, "w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, fieldnames=fields)
                w.writeheader()
                for r in rows:
                    w.writerow(r)
            p = subprocess.run([py, "-I", script, "run", "--input", csvp, "--all-bars", "--out", out],
                               capture_output=True, text=True, timeout=120)
            self.assertEqual(p.returncode, 0, p.stderr)
            with open(out, encoding="utf-8") as fh:
                d = json.load(fh)
            direct = A.simulate(rows, params)
            self.assertEqual([b["flags"] for b in d["bars"]], [b["flags"] for b in direct["bars"]])
            self.assertEqual(d["meta"]["input"]["sha256"], A.sha256_file(csvp))
            recs = os.path.join(td, "r.json")
            with open(recs, "w") as fh:
                json.dump([[0, 9, 1, "k"], [5, 9, 1, "k"]], fh)
            p = subprocess.run([py, "-I", script, "check-records", "--records", recs], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1)


class TestScanVerifierFixes(unittest.TestCase):
    """Verifier fixes V2-V4 of scan_harness (2026-12-17): provisional messages are scanned, X-ALERT's one bundled
    alert() per bar and the alert frequencies are checked, and alertcondition placeholders name surviving titles."""

    B8 = ("APEX DOL ▼ new target · MNQ1! 5m · SSL 6853.50 · NY PM low formed 2026-01-21 · 1.8 ATR [L2] · "
          "not a trade signal")
    PROV = ("PROVISIONAL APEX DOL ▼ target traded through · MNQ1! 5m · SSL 6853.50 · NY PM low formed 2026-01-21 · "
            "bar not closed · live · provisional [L1] · not a trade signal")                  # R-138

    def _scan(self, alerts):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "h.json")
            with open(path, "w", encoding="utf-8") as fh:
                json.dump({"plots": {}, "times": [], "alerts": alerts}, fh)
            return A.scan_harness(path)

    def _al(self, msg, bi, freq="once_per_bar_close", typ="alert"):
        return {"type": typ, "message": msg, "bar_index": bi, "freq": freq}

    def test_v2_provisional_messages_are_scanned(self):
        ok = self._scan([self._al(self.B8, 1), self._al(self.PROV, 2, "once_per_bar")])
        self.assertTrue(ok["pass"], ok["examples"])
        self.assertEqual((ok["provisional"], ok["messages"]), (1, 2))
        self.assertEqual(A.check_message(self.PROV, None, names_target=True, provisional=True), [])
        for bad_msg, why in ((self.PROV.replace(" · not a trade signal", ""), "not a trade signal"),
                             (self.PROV.replace(" [L1]", ""), "type tag"),
                             (self.PROV.replace(" formed 2026-01-21", ""), "formation date"),
                             (self.PROV + " · not an edge", "edge"),
                             (self.PROV.replace("SSL 6853.50", "SSL 6,853.50"), "','")):
            out = self._scan([self._al(bad_msg, 2, "once_per_bar")])
            self.assertEqual(out["failing"], 1, bad_msg)
            self.assertTrue(any(why.strip("'") in p for p in out["examples"][0]["problems"]), out["examples"])
        out = self._scan([self._al(self.PROV, 2, "once_per_bar_close")])                   # wrong frequency
        self.assertTrue(any("freq" in p for p in out["examples"][0]["problems"]))
        out = self._scan([self._al(self.B8 + "\n" + self.PROV, 2)])                         # inside the bundle
        self.assertTrue(any("PROVISIONAL line inside" in p for e in out["examples"] for p in e["problems"]))
        self.assertTrue(A.check_message("APEX " + self.PROV, None, provisional=True))      # prefix first

    def test_v3_one_bundled_alert_per_bar_and_frequency(self):
        ok = self._scan([self._al(self.B8, 1), self._al(self.PROV, 1, "once_per_bar"), self._al(self.B8, 2)])
        self.assertTrue(ok["pass"], ok["examples"])
        self.assertEqual(ok["max_bundles_per_bar"], 1)
        two = self._scan([self._al(self.B8, 3), self._al(self.B8, 3)])
        self.assertFalse(two["pass"])
        self.assertEqual(two["max_bundles_per_bar"], 2)
        self.assertTrue(any("more than one bundled" in p for e in two["examples"] for p in e["problems"]))
        freq = self._scan([self._al(self.B8, 3, "once_per_bar")])
        self.assertTrue(any("bundled alert() freq" in p for e in freq["examples"] for p in e["problems"]))

    def test_v4_alertcondition_placeholders(self):
        good = A.COND_MESSAGES[8][1]                                          # R-139
        out = self._scan([self._al(good, 1, None, "alertcondition"), self._al(good, 2, None, "alertcondition")])
        self.assertEqual((out["conditions"], out["conditions_failing"]), (1, 0), out["conditions_examples"])
        self.assertTrue(out["pass"])
        self.assertEqual(good, 'APEX DOL new target · {{ticker}} {{interval}} · side {{plot("DOL side −1/0/+1 [K2·L4]")}} '
                               '(1 above, -1 below) · price {{plot("DOL price [L1]")}} [L1] · not a trade signal')
        stale = good.replace("DOL price [L1]", "DOL Price")                                 # a v2 title
        self.assertNotEqual(stale, good)
        # the ASCII minus is allowed in that message's legend only
        for msg in (good + " · -1", A.COND_MESSAGES[9][1] + " (1 above, -1 below)"):
            self.assertTrue(any("ASCII" in p for p in A.check_condition_message(msg)), msg)
        out = self._scan([self._al(stale, 1, None, "alertcondition")])
        self.assertEqual(out["conditions_failing"], 1)
        self.assertFalse(out["pass"])
        self.assertTrue(any("does not survive" in p for p in out["conditions_examples"][0]["problems"]))
        self.assertTrue(any("R-139" in p for p in out["conditions_examples"][0]["problems"]))
        self.assertTrue(A.check_condition_message(good.replace(" · not a trade signal", "")))
        # the CLI exits 1 on a failing condition
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "h.json")
            with open(path, "w", encoding="utf-8") as fh:
                json.dump({"plots": {}, "times": [], "alerts": [self._al(stale, 1, None, "alertcondition")]}, fh)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(A.main(["scan", "--harness", path]), 1)


# ----------------------------------------------------------------------------------------------------------- group 6
@unittest.skipUnless(os.path.exists(NQ_PROBE) and os.path.exists(ES_PROBE), "S10 T5 probe runs not on disk")
class TestDev58RealData(unittest.TestCase):
    """VALIDATION_PLAN DEV-58 "Results seen": the simulator numbers on the S10 T5 probe runs (one row per chart bar)."""

    @classmethod
    def setUpClass(cls):
        cls.nq, _ = A.rows_from_harness(NQ_PROBE)
        cls.es, _ = A.rows_from_harness(ES_PROBE)

    def _r8(self, rows, rules, tf):
        r = A.simulate(rows, {"rules": rules, "tf_minutes": tf})["rates"]
        return r["engine_bars"], r["classes"]["8"]

    def test_nq_1h(self):
        n, c = self._r8(self.nq, "R1R2", 60)
        self.assertEqual(n, 6271)
        self.assertEqual((c["fire_bars"], c["windows_4of5"], c["refires_10"]), (1758, 0, 0))
        self.assertEqual(round(c["fire_bars"] / n, 3), 0.280)
        self.assertEqual((c["deferred"], c["never_announced"], c["never_announced_ge3"]), (83, 233, 74))
        for rules, exp in (("none", (2002, 202, 297)), ("R1", (1777, 86, 0)), ("R2", (1961, 0, 278))):
            _, c = self._r8(self.nq, rules, 60)
            self.assertEqual((c["fire_bars"], c["windows_4of5"], c["refires_10"]), exp, rules)

    def test_es_5m(self):
        n, c = self._r8(self.es, "R1R2", 5)
        self.assertEqual(n, 16786)
        self.assertEqual((c["fire_bars"], c["windows_4of5"], c["refires_10"]), (3299, 0, 0))
        self.assertEqual(round(c["fire_bars"] / n, 3), 0.197)
        self.assertEqual((c["deferred"], c["never_announced"], c["never_announced_ge3"]), (215, 258, 97))
        _, c = self._r8(self.es, "none", 5)
        self.assertEqual((c["fire_bars"], c["windows_4of5"], c["refires_10"]), (3613, 89, 525))

    def test_hid_keying_agrees(self):
        rows, _ = A.rows_from_harness(NQ_PROBE, use_hid=True)
        _, c = self._r8(rows, "R1R2", 60)
        self.assertEqual(c["fire_bars"], 1758)


if __name__ == "__main__":
    unittest.main()


# ----------------------------------------------------------------------------------------------------------- group 7
class TestRulingsR122toR141(unittest.TestCase):
    """ARCH §20.2 R-122…R-141 (2026-12-18), the rulings on the usage card's §8 questions."""
    EXAMPLES = {   # R-122's examples, verbatim
        9: "APEX DOL ▲ target reached · MNQ1! 5m · BSL 6901.25 · PDH formed 2026-01-20 · traded through [L3] · "
           "not a trade signal",
        10: "APEX ▼ liquidity sweep · MNQ1! 5m · SSL 6840.00 · ASIA L formed 2026-01-21 · traded below and closed "
            "back above [L3] · not a trade signal",
        13: "APEX tier-A event ahead · MNQ1! 1h · tier A at 2026-01-21 14:45 NY [L1] · not a trade signal",
        14: "APEX data quality warning · MNQ1! 1h · no current event list [L1] · not a trade signal · "
            "◐ event risk unknown [L1]",
        15: "APEX ▲ new iFVG · MNQ1! 5m · 6880.00–6884.50 · gap formed 2026-01-21 · closed through [L3] · "
            "not a trade signal",
    }

    def test_r122_examples_and_class8(self):
        for c, m in self.EXAMPLES.items():
            self.assertEqual(A.check_message(m, c, require_name=True, mintick=0.25), [], m)
            self.assertEqual(A.classify_message(m), c)
        self.assertEqual(A.check_message(TestMessages.EXAMPLE, 8, require_name=True, mintick=0.25), [])
        self.assertEqual(A.check_template(TestMessages.EXAMPLE.replace(" · 1.8 ATR [L2]", " [L1]"), 8), [])

    def test_r122_generated_lines_per_class_and_side(self):
        rows, params = A.stress_rows(n=4000, seed=11)
        res = A.simulate(rows, params)
        seen = set()
        for b in res["bars"]:
            for f in b.get("fires", []):
                self.assertEqual(A.check_template(f["text"], f["cls"], require_name=True, mintick=0.25), [], f["text"])
                seen.add((f["cls"], f["side"]))
        for c in (8, 9, 10, 11, 12, 15):
            self.assertIn((c, 1), seen, c)
            self.assertIn((c, -1), seen, c)
        lines = {(c, s): A.message(c, {"side": s, "obj": {"key": (1, 400, T0), "name": "PDH", "formt": T0}},
                                   {"symbol": "MNQ1!", "sess_tpl": "CME", "tf_minutes": 5, "mintick": 0.25}, None)
                 for c in (10, 11, 12) for s in (1, -1)}
        self.assertIn("BSL 100.00 · PDH formed 2026-01-20 · traded above and closed back below [L3]", lines[(10, 1)])
        self.assertIn("SSL 100.00", lines[(11, -1)])                         # keyTk x mintick without selPx
        self.assertIn("closed back above after closing below [L3]", lines[(11, -1)])
        self.assertIn("3 closes above [L3]", lines[(12, 1)])

    def test_r122_planted_template_faults(self):
        m9, m10, m15 = self.EXAMPLES[9], self.EXAMPLES[10], self.EXAMPLES[15]
        bad = {
            (9, m9.replace("BSL", "SSL")): "R-134",
            (10, m10.replace("traded below and closed back above", "traded above and closed back below")): "detail",
            (10, m10.replace("liquidity sweep", "sweep")): "text",
            (9, m9.replace("6901.25", "6901.3")): "decimals",
            (15, m15.replace("6880.00–6884.50", "6884.50–6880.00")): "top first",
            (9, m9 + " · hello"): "suffix",
            (9, m9.replace("PDH ", "")): "level name",
            (13, self.EXAMPLES[13].replace("tier A at", "CPI at")): "text",
            (14, self.EXAMPLES[14].replace("no current event list", "events DEGRADED")): "text",
        }
        for (c, m), why in bad.items():
            probs = A.check_template(m, c, require_name=True, mintick=0.25)
            self.assertTrue(any(why in p for p in probs), (m, probs))

    def test_r130_class14_words(self):
        rows, params = A.scenario("class14_volume")
        res = A.simulate(rows, params)
        txt = [f["text"] for b in res["bars"] for f in b.get("fires", []) if f["cls"] == 14]
        self.assertTrue(len(txt) == 2 and all(" · no volume data [L1] · not a trade signal" in t for t in txt), txt)
        res = A.simulate(*A.scenario("class14_empty"))
        c14 = lambda r: [f["text"] for f in r["bars"][0]["fires"] if f["cls"] == 14][0]
        self.assertIn("no current event list [L1]", c14(res))
        res = A.simulate(*A.scenario("nonstd"))
        self.assertTrue(c14(res).startswith(
            "APEX data quality warning · MNQ1! 5m · non-standard chart type [L1] · not a trade signal · ●"))

    def test_r132_class15_key_is_formt(self):
        same = [ifvg(0, 5), row(1), {**ifvg(2, 5), "ifvg_keytk_up": 99}]      # same formT, another keyTk: held
        self.assertEqual(fired(sim(same), 15), [0])
        other = [ifvg(0, 5), row(1), ifvg(2, 6)]                              # another formT: fires
        self.assertEqual(fired(sim(other), 15), [0, 2])
        res = sim([row(0, ifvg_up=1, ifvg_top_up=2.0, ifvg_bot_up=1.0)])      # no formT: unknown key, counted
        self.assertEqual(res["rates"]["classes"]["15"]["unknown_keys"], 1)

    def test_int01_event_lines_and_tf_labels(self):
        evs, bad = A.parse_event_lines("2026-01-21 14:45 A; 2026-01-21 15:00 A-FOMC\n2026-01-21 9:00 A\n"
                                       "2026-01-21 16:00 C\n2026-02-30 10:00 B")
        self.assertEqual([e["t"] for e in evs], [1769024700000, 1769025600000])
        self.assertEqual([e["tier"] for e in evs], ["A", "A-FOMC"])
        self.assertEqual(len(bad), 3)                                         # bad clock, bad tier, bad date
        self.assertEqual([A.tf_label(x) for x in (0.5, 1, 5, 60, 120, 1440, 10080)],
                         ["30s", "1m", "5m", "1h", "2h", "1D", "1W"])

    def test_r138_provisional_and_r139_conditions(self):
        t = {"side": -1, "price": 6853.5, "name": "NY PM low", "formt": 1768989600000}
        msg = A.provisional_message(t, {"symbol": "MNQ1!", "sess_tpl": "CME", "tf_minutes": 5, "mintick": 0.25})
        self.assertEqual(msg, TestScanVerifierFixes.PROV)
        self.assertEqual(A.check_message(msg, None, names_target=True, provisional=True, require_name=True), [])
        self.assertTrue(A.check_message(msg + " · ◐ event risk unknown [L1]", None, provisional=True))  # no suffix
        self.assertEqual(sorted(A.COND_MESSAGES), list(A.CLASSES))
        for c, (title, m) in A.COND_MESSAGES.items():
            self.assertEqual(A.check_condition_message(m, title), [], m)
            self.assertNotRegex(m, r"formed \d")                              # R-133: no date
        self.assertTrue(A.check_condition_message(A.COND_MESSAGES[9][1], "APEX alert class 9"))   # wrong title

    def test_r124_bundle_order_in_the_scan(self):
        a8 = TestMessages.EXAMPLE
        b9 = self.EXAMPLES[9]
        up10 = self.EXAMPLES[10].replace("▼", "▲").replace("SSL", "BSL").replace(
            "traded below and closed back above", "traded above and closed back below")
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "h.json")
            for lines, ok in (([a8, b9], True), ([b9, a8], False), ([up10, self.EXAMPLES[10]], True),
                              ([self.EXAMPLES[10], up10], False)):
                with open(path, "w", encoding="utf-8") as fh:
                    json.dump({"plots": {}, "times": [], "alerts": [
                        {"type": "alert", "message": "\n".join(lines), "bar_index": 1}]}, fh)
                out = A.scan_harness(path, mintick=0.25)
                self.assertEqual(out["pass"], ok, out["examples"])
                if not ok:
                    self.assertTrue(any("R-124" in p for e in out["examples"] for p in e["problems"]))

    def test_r129_pine_windows_and_non_engine_bits(self):
        rows = [row(n) for n in range(8)] + [row(8, engine=0)]
        res = sim(rows)
        mask = [128, 128, 0, 128, 128, 0, 0, 0, 0]                           # class 15 on 4 of 5 engine bars
        held = [0] * 8 + [2]                                                  # a held bit on a non-engine row
        cmp_ = A.compare_masks(res, mask, held)
        self.assertEqual(cmp_["15"]["pine_windows_4of5"], 1)                  # n 0..4 holds 4 fire bars
        self.assertEqual(cmp_["9"]["held_on_non_engine_rows"], 1)
        self.assertEqual(cmp_["non_engine_bits"], 1)

    def _fake_s16(self, td, n=900, seed=21, tamper=None):
        rows, params = A.stress_rows(n=n, seed=seed)
        params = {"tf_minutes": 5, "toggles": {c: True for c in A.CLASSES}}   # no events: the probe run has none
        res = A.simulate(rows, params)
        plots = {t: [] for t in A.S16_TITLES}
        for f, t in A.S10_PROBE_MAP.items():
            plots[t] = []
        ne = 0
        for r, b in zip(rows, res["bars"]):
            eng = b.get("engine", True)
            ne += 1 if eng else 0
            for f, t in A.S16_PROBE_MAP.items():
                if f == "engine":
                    v = 1 if eng else 0
                elif f == "n_eng":
                    v = ne
                elif f == "dq_code":
                    v = b.get("dq_code")
                else:
                    v = r.get(f)
                plots[t].append(v)
            plots["s16 alMask"].append(b.get("mask", 0) if eng else 0)
            plots["s16 alHeld"].append(b.get("held_mask", 0) if eng else 0)
            a8 = b.get("ann8") if eng else None
            sd, k = (a8.split("|") if a8 else (None, None))
            kk = k.split(":") if k else [None, None, None]
            for t, v in zip(("s16 ann8 side", "s16 ann8 kind", "s16 ann8 keyTk", "s16 ann8 formT"), [sd] + kk):
                plots[t].append(None if v is None else int(v))
        if tamper:
            tamper(plots, res)
        path = os.path.join(td, "s16.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({"plots": plots, "times": [r["time"] for r in rows],
                       "meta": {"chart_tf": "5", "symbol": "CME_MINI:MNQ1!"}, "alerts": []}, fh)
        return path, res

    def _probe(self, path, *extra):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return A.main(["probe", "--harness", path, "--preset", "s16", "--sess-tpl", "CME", "--toggle", "all", "--require-pass",
                           *extra])

    def test_probe_preset_s16_require_pass(self):
        self.assertEqual(len(A.S16_TITLES), 26)
        with tempfile.TemporaryDirectory() as td:
            path, res = self._fake_s16(td)
            out = os.path.join(td, "o.json")
            self.assertEqual(self._probe(path, "--out", out), 0)
            with open(out, encoding="utf-8") as fh:
                o = json.load(fh)
            self.assertTrue(o["verdict"]["pass"], o["verdict"])
            self.assertEqual(o["compare_ann8"]["mismatches"], 0)
            self.assertGreater(sum(o["rates"]["classes"][str(c)]["fire_bars"] for c in A.CLASSES), 50)
            i = next(b["i"] for b in res["bars"] if b.get("flags"))

            def flip(plots, res, i=i):
                plots["s16 alMask"][i] = 0
            path, _ = self._fake_s16(td, tamper=flip)
            self.assertEqual(self._probe(path, "--out", out), 1)
            with open(out, encoding="utf-8") as fh:
                self.assertTrue(any("pass_exact" in r for r in json.load(fh)["verdict"]["reasons"]))
            j = next(b["i"] for b in res["bars"] if b.get("engine", True) and b["i"] > 0)

            def eng(plots, res, j=j):
                plots["s16 engine"][j] = 0
            path, _ = self._fake_s16(td, tamper=eng)
            self.assertEqual(self._probe(path, "--out", out), 1)
            with open(out, encoding="utf-8") as fh:
                self.assertTrue(any("R-140" in r for r in json.load(fh)["verdict"]["reasons"]))

            def drop(plots, res):
                del plots["s16 slotMin"]
            path, _ = self._fake_s16(td, tamper=drop)
            self.assertEqual(self._probe(path, "--out", out), 1)
            self.assertEqual(self._probe(self._fake_s16(td)[0], "--out", out, "--events", "2026-01-21 25:00 A"), 1)
