"""DEV-66 / DEV-72: the pre-results reading (ii) beside the amended rule (i), and the label "PASS (amended rule only)".

SYNTHETIC record pairs only (the DolPair fixture of test_start_point_dol.py; no market data, no SUT run). The expected
numbers are counted by hand from the planted bars, not read from the tool.

Run: $PY -I apex/APEX_TESTS/phase6/tools/tests/test_start_point_readings.py -v
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

import start_point_check as S  # noqa: E402
import test_start_point_dol as D  # noqa: E402

N, DD, H, TAIL, WCAL = 2600, 1009, 5, 1000, 30


def pair(price_at=(), ds_at=(), k4_at=(), n=N):
    """Equal runs; the later run's target ▲ price differs on the listed earlier-run bars, its Draw Score on others."""
    p = D.DolPair(n=n, d=DD, H=H, tail=TAIL).hold()
    for i in price_at:
        p.la("tgtUp", i, 101.0)
    for i in ds_at:
        p.la("dsUp", i, 7)
    for i in k4_at:
        p.la("k4On", i, 1 - int(p.E["k4On"][i] or 0))
    return p


def chk(p, attributed=(), **kw):
    kw.setdefault("identity", True)
    kw.setdefault("w_cal", WCAL)
    return p.check(target_hook=D.hook_P(set(attributed)), **kw)


class TestPreResultsReading(unittest.TestCase):
    def test_clean_pair_passes_both(self):
        r = chk(pair())
        self.assertEqual((r["verdict"], r["pre_results"]["status"], r["reported"]), ("PASS", "PASS", "PASS"))
        self.assertEqual(S.EXIT[r["reported"]], 0)

    def test_an_attributed_late_disagreement_passes_only_the_amended_rule(self):
        late = [1500, 1501]                                        # before the tail (1600..), far beyond 2·H = 10
        r = chk(pair(late), late)
        self.assertEqual(r["verdict"], "PASS", (r["failed"], r["incomplete"]))
        q = r["pre_results"]
        self.assertEqual((q["status"], q["failed"]), ("FAIL", ["tgtUp"]))
        self.assertEqual(q["series"]["tgtUp"]["bars_to_converge"], 1501 + 1 - DD)
        self.assertEqual(q["series"]["tgtUp"]["tail_mismatches"], 0)
        self.assertEqual(r["reported"], "PASS (amended rule only)")
        self.assertNotIn(S.EXIT[r["reported"]], (0, 1))
        self.assertIn("VERDICT PASS (amended rule only)", S.summary(r))
        self.assertIn("reading (ii)", S.summary(r))

    def test_the_two_h_edge(self):
        for last, want in ((DD + 2 * H - 1, "PASS"), (DD + 2 * H, "FAIL")):
            r = chk(pair([last]), [last])
            self.assertEqual(r["pre_results"]["status"], want, last)

    def test_the_tail_share_edge(self):
        for k, want in ((20, True), (21, False)):                  # 98 % of 1,000 bars
            bars = list(range(N - k, N))
            s = chk(pair(bars), bars)["pre_results"]["series"]["tgtUp"]
            self.assertEqual((s["tail_mismatches"], s["tail_agree_pct"] >= 98.0), (k, want))
            self.assertFalse(s["pass"])                            # they do not vanish within 2·H either

    def test_a_failure_stays_a_failure(self):
        r = chk(pair([1500]), [])
        self.assertEqual((r["verdict"], r["reported"]), ("FAIL", "FAIL"))

    def test_draw_score_is_the_strict_identity(self):
        r = chk(pair(ds_at=[1700]))
        self.assertEqual(r["pre_results"]["failed"], ["dsUp"])
        self.assertEqual(chk(pair(ds_at=[1500]))["pre_results"]["status"], "PASS")     # only the tail counts (W9)

    def test_k4_not_run_is_not_a_pass(self):
        r = chk(pair(), w_cal=600)
        self.assertEqual(r["pre_results"]["k4On"], "NOT RUN")
        self.assertEqual(r["pre_results"]["status"], "NOT RUN")
        self.assertEqual(r["reported"], "INCOMPLETE")
        r = chk(pair(k4_at=[1700]))
        self.assertEqual((r["verdict"], r["pre_results"]["failed"]), ("FAIL", ["k4On"]))

    def test_the_hold_missing_is_not_run(self):
        r = chk(pair(), hold="r142")
        self.assertEqual(r["pre_results"]["status"], "NOT RUN")
        self.assertTrue(any("shown target NOT RUN" in x for x in r["pre_results"]["not_run"]))

    def test_without_identity_there_is_no_second_reading(self):
        self.assertIsNone(chk(pair(), identity=False)["pre_results"])

    def test_file_rows_is_checked_not_trusted(self):
        """The runner passes the plan's N: a full run that does not cover it leaves the DOL side cap unread."""
        q = pair()
        cap = lambda **kw: q.check(whole_file=None, identity=True, w_cal=WCAL, **kw)["outputs"]["dolSide"]["series"]["dolSide"]["cap_status"]  # noqa: E731
        self.assertEqual(cap(file_rows=N), "PASS")
        self.assertEqual(cap(file_rows=N + 1), "NOT APPLICABLE")


if __name__ == "__main__":
    unittest.main(verbosity=1)
