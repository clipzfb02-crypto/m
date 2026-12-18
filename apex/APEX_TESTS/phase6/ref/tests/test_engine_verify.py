"""tests/test_engine_verify: regression tests from the independent verification of the SUT-R integration.

One PLAIN run on the first 1,000 bars of NQ 1h with the last bar unconfirmed (the engine does not run on it, so every
PERSIST field must carry bar 998's value), checked against values recomputed here from ARCH / MATH by an
independent route (no sutr_* or Phase 5 function computes them):
  * `driftFired` is the M21 drift-audit LATCH (MATH F-51, ref_s12 drift_step "latched readout"), asked for as a
    PERSIST field (notes/calibration.md ECR-5). It was recorded as EVENT, so it read 0 on every non-engine bar while
    the latch was on (warm-up, data gaps, the unconfirmed real-time bar). Every ECR-5 field is PERSIST.
  * ARCH §15 rule 3 / MATH F-26: a new HTF period is a change of the request's own time[1]; the first roll after the
    data start takes time[1] from na to a value and is not new (NQ 1h bar 142, the first month roll; bar 625, the
    second, is new).
  * MATH F-01/F-02 (TR, Wilder RMA seeded with the SMA) and F-23 (session windows by bar open in the home zone).
Preparation only: no pre-registered statistic (VALIDATION_PLAN §1.1), no marker, tag, alert or outcome count.

    $SP/apexvenv/bin/python -I apex/APEX_TESTS/phase6/ref/tests/test_engine_verify.py
"""
import datetime as dt
import math
import os
import sys
import unittest
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.dirname(HERE)
P5 = os.path.normpath(os.path.join(REF, "..", "..", "phase5", "ref"))
for p in (P5, REF, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import refcommon as rc  # noqa: E402
import sutr_engine as E  # noqa: E402

BARS = 1000


def _have(name):
    try:
        rc.data_path(name)
        return True
    except (FileNotFoundError, OSError, ValueError):
        return False


def _wilder(x, n):
    """MATH F-02: Wilder RMA (alpha 1/n) seeded with the SMA of the first n values; na before."""
    out = [math.nan] * len(x)
    if len(x) < n:
        return out
    acc = sum(x[:n]) / n
    out[n - 1] = acc
    for i in range(n, len(x)):
        acc = (acc * (n - 1) + x[i]) / n
        out[i] = acc
    return out


#: MATH F-23 session windows (bit, zone, start minute, end minute) by bar open in the home zone
SESS = ((0, "Asia/Tokyo", 540, 780), (1, "Europe/London", 420, 600), (2, "America/New_York", 570, 720),
        (3, "America/New_York", 810, 960))


def _sess_mask(ms):
    m = 0
    for bit, tz, s, e in SESS:
        loc = dt.datetime.fromtimestamp(ms / 1000.0, tz=dt.timezone.utc).astimezone(ZoneInfo(tz))
        if s <= loc.hour * 60 + loc.minute < e:
            m |= 1 << bit
    return m


@unittest.skipUnless(_have("NQ_1h"), "data lab NQ_1h not present")
class TestVerifiedIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df = rc.load("NQ_1h").iloc[:BARS].reset_index(drop=True)
        cls.out = E.run(cls.df, {"symbol": "NQ", "tf": "60"}, False)
        cls.rec = cls.out["records"]

    def test_drift_latch_is_persist_and_carried(self):
        f = next(r for r in E.RECORD_FIELDS if r.name == "driftFired")
        self.assertEqual(f.kind, E.PERSIST)
        rec = self.rec
        self.assertEqual(rec["engine"][-1], 0)                       # the unconfirmed last bar runs no engine step
        self.assertEqual(rec["driftFired"][-2], 1)                   # the latch is on at bar 998 (first on at 935)
        self.assertEqual(rec["driftFired"][-1], 1)                   # ... and carried, not reset to the EVENT default
        on = [i for i, v in enumerate(rec["driftFired"]) if v]
        self.assertTrue(on and all(rec["driftFired"][i] for i in range(on[0], BARS)))   # never cleared here

    def test_every_ecr5_field_is_persist(self):
        ecr5 = [r for r in E.RECORD_FIELDS if "ECR-5" in r.src]
        self.assertEqual(len(ecr5), 16)                              # calN..gateBits, driftFired, oeShift1-7
        self.assertEqual([r.name for r in ecr5 if r.kind != E.PERSIST], [])

    def test_first_period_roll_is_not_new(self):
        nm = self.rec["newMask"]
        self.assertEqual(nm[142] & 1, 1)                             # 2025-03-31 18:00 ET: a new CME trading day
        self.assertEqual(nm[142] & 4, 0)                             # first month roll: time[1] na -> value
        self.assertEqual(nm[625] & 4, 4)                             # 2025-04-30 18:00 ET: the second one is new

    def test_atr_and_sessions_recomputed(self):
        h, l, c = (self.df[k].tolist() for k in ("high", "low", "close"))
        tr = [h[0] - l[0]] + [max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1])) for i in range(1, BARS)]
        for name, n in (("atr14", 14), ("atr100", 100)):
            want = _wilder(tr, n)
            got = self.rec[name]
            for i in range(BARS):
                if math.isnan(want[i]):
                    self.assertTrue(math.isnan(got[i]), (name, i))
                else:
                    self.assertAlmostEqual(got[i], want[i], delta=1e-9 * max(1.0, abs(want[i])), msg=(name, i))
        eng = self.rec["engine"]
        t = self.df["time"].tolist()
        bad = [i for i in range(BARS) if eng[i] and self.rec["sessIn"][i] != _sess_mask(int(t[i]))]
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
