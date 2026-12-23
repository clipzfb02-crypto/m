#!/usr/bin/env python3
"""DEV-98: the re-run with both named engine differences. Synthetic numbers only; the planted faults on a full run are in both_controls.py."""
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import parity as M  # noqa: E402

N, FLAT = 12, 6
ATR = [0.5] * FLAT + [5e-8] * (N - FLAT)
STATE = {"id": "vState", "module": "M09", "kind": "state", "r": "vState", "p": "v"}
FLOAT = {"id": "emH", "module": "M19", "kind": "float", "r": "emH", "p": "f"}


class TestBoth(unittest.TestCase):
    def row(self, e, bar, both=True, raw=None, atr=ATR, value=2.0):
        """One differing bar; the re-run gives SUT-P's value there when `both` is true."""
        base = [1.0] * N
        other = [value if i == bar else 1.0 for i in range(N)]
        P = M.Side("P", N, plots={e["p"]: other}, kind="pinets", meta={"pinets": "0.13.1"})
        R = M.Side("R", N, records={e["r"]: base, "atr14": atr})
        b = M.Side("B", N, records={e["r"]: other if both else base})
        r = M.Side("RAW", N, records={e["r"]: other if raw else base})
        return M._series_row(P, R, e, None, [(i, i, i) for i in range(N)], r, M.Residuals(), {}, None, None, M.Both(P, R, None, None, b))

    def test_limited_row(self):
        self.assertTrue(M.limited(STATE))
        x = self.row(STATE, 8)
        self.assertEqual((x["verdict"], x["classes"], x["explained"]), (M.P98, {M.C98: 1}, [[8, 8, 2.0, 1.0]]))
        x = self.row(STATE, FLAT)                                    # the first bar with 0 <= ATR14 < 1e-7 counts
        self.assertEqual(x["verdict"], M.P98)
        x = self.row(STATE, FLAT - 1)                                # one bar earlier: FAIL, and named for a ruling
        self.assertEqual((x["verdict"], x["storage_half_needed"]), (M.FAIL, 1))
        self.assertNotIn("explained", x)
        x = self.row(STATE, 3, both=False, raw=True)                 # DEV-51 as before
        self.assertEqual((x["verdict"], x["classes"]), (M.PASS, {M.C9: 1}))
        self.assertEqual(self.row(STATE, 8, both=False, raw=True)["verdict"], M.FAIL)      # from there on only both together

    def test_float_row(self):
        self.assertFalse(M.limited(FLOAT))
        for bar in (3, 8):
            x = self.row(FLOAT, bar)
            self.assertEqual((x["verdict"], x["classes"]), (M.P98, {M.C98: 1}))
            self.assertEqual(self.row(FLOAT, bar, both=False, raw=True)["verdict"], M.FAIL)    # the comparison half alone explains no float

    def test_flat_bar_rule(self):
        for atr, on in (([0.5] * N, False), ([1e-7] * N, False), ([0.0] * N, True), ([math.nan] * N, False), ([9.9e-8] * N, True)):
            self.assertEqual(self.row(STATE, 8, atr=atr)["verdict"], M.P98 if on else M.FAIL, atr[0])
        later = [5e-8 if i == 4 else 0.5 for i in range(N)]          # from the first such bar to the end of the run
        self.assertEqual(self.row(STATE, 8, atr=later)["verdict"], M.P98)

    def test_no_rule_without_the_source(self):
        for kind, version in (("pinets", "0.13.2"), ("sutr-engine", "0.13.1")):
            P, R = M.Side("P", 1, plots={}, kind=kind, meta={"pinets": version}), M.Side("R", 1, records={"atr14": [0.0]})
            b = M.Both(P, R, [{}], {})
            self.assertIsNone(b.side())
            self.assertIn("PineTS version", b.why)

    def test_alerts(self):
        a = lambda b, t: {"type": "alert", "message": t, "bar": b}                                                       # noqa: E731
        P = M.Side("P", N, alerts=[a(8, "x")], kind="pinets")
        R = M.Side("R", N, alerts=[], records={"atr14": ATR})
        pairs = [(i, i, i) for i in range(N)]
        for bar, want in ((8, M.P98), (3, M.FAIL)):
            P = M.Side("P", N, alerts=[a(bar, "x")], kind="pinets")
            x = M.compare_alerts(P, R, pairs, both=M.Both(P, R, None, None, M.Side("B", N, alerts=[a(bar, "x")])))
            self.assertEqual(x["verdict"], want, x)
        self.assertNotIn("explained", x)

    def test_alerts_with_a_price(self):
        """DEV-103: the re-run's line takes the R-14 form before it is compared with SUT-P's print; one wrong character still shows."""
        line = lambda px: f"APEX DOL ▲ target reached · NQ1! 1h · BSL {px} · PDH formed 2026-02-09 · traded through [L3] · not a trade signal"      # noqa: E731
        a = lambda b, px, v=None: dict({"type": "alert", "message": line(px), "bar": b}, **({} if v is None else {"prices": [[v]]}))              # noqa: E731
        pairs = [(i, i, i) for i in range(N)]

        def run(p, re_run, bar=8, version="0.13.1", tick=0.25, both=True):
            P = M.Side("P", N, alerts=[a(bar, p)], kind="pinets", meta={"pinets": version, "mintick": 0.25})
            R = M.Side("R", N, alerts=[], records={"atr14": ATR, "mintick": [tick] * N})
            B = M.Side("B", N, alerts=re_run)
            return M.compare_alerts(P, R, pairs, both=M.Both(P, R, None, None, B)) if both else M.compare_alerts(P, R, pairs, raw=B)
        good = [a(8, "17357.00", 17357.0)]
        self.assertEqual(run("17357.0", good)["verdict"], M.P98)
        self.assertEqual(run("17357.8", [a(8, "17357.75", 17357.75)])["verdict"], M.P98)
        self.assertEqual(run("17357.0", [a(3, "17357.00", 17357.0)], bar=3, both=False)["verdict"], M.PASS)      # DEV-51's re-run, named as before
        for name, x in {"another price": run("17357.3", good), "the re-run is silent": run("17357.0", []), "another bar": run("17357.0", [a(9, "17357.00", 17357.0)]),
                        "no recorded price": run("17357.0", [a(8, "17357.00")]), "a price that is not the printed one": run("17357.0", [a(8, "17357.00", 17357.25)]),
                        "another version": run("17357.0", good, version="0.13.2"), "another tick": run("17357.0", good, tick=0.5),
                        "before the flat bars": run("17357.0", [a(3, "17357.00", 17357.0)], bar=3)}.items():
            self.assertEqual((x["verdict"], x["classes"]), (M.FAIL, {"unclassified": 1}), name)

    def test_every_line_is_listed(self):
        self.assertEqual(M.runs_of([[3, 1, 2], [4, 1, 2], [5, 1, 3], [7, 1, 3]]), [[3, 4, 1, 2], [5, 5, 1, 3], [7, 7, 1, 3]])
        rep = {"dataset": "S", "series": [{"id": "vState", "explained": [[3, 4, 1, 2]]}, {"id": "volPct", "explained": [[3, 3, 9, 8], [5, 6, 9, 7]]}],
               "alerts": {"explained": [[8, 8, "a|b", None]]}, "drawings": {}}
        md = "\n".join(M.explained_md(M.explained([rep]), full=False))
        for s in ("| S | vState | 3-4 | 1 | 2 |", "| S | alerts | 8 | a/b | na |", "volPct 3 bars", "TradingView differ", "was not tested"):
            self.assertIn(s, md)
        self.assertIn("| S | volPct | 5-6 | 9 | 7 |", "\n".join(M.explained_md(M.explained([rep]))))
        self.assertEqual(M.explained_md([]), [])

    def test_a_listed_count_is_no_target_state_alert_or_gate(self):
        for i in ("tgtUp", "tgtDn", "vState", "alertMask", "alertKey", "gateBits.a", "gateBits.f", "engine", "coneStatus", "lifeEvUp", "terc", "dolSide", "leadSide"):
            self.assertNotIn(i, M.COUNTS)


class TestCompare(unittest.TestCase):
    def test_near(self):
        ps = M._store()
        for a, op, b, want in ((1.0, "<", 1.0 + 9e-11, False), (1.0, "<=", 1.0 - 9e-11, True), (1.0, "==", 1.0 + 9e-11, True), (1.0, "!=", 1.0 + 9e-11, False),
                               (1.0, "<", 1.0 + 1.1e-10, True), (1.0, "==", 1.0 + 1.1e-10, False), (math.nan, "!=", 1.0, False), (2.0, ">", 1.0, True),
                               (1e-10, "==", 0.0, False), (1e-10, ">", 0.0, True), (9.9e-11, ">", 0.0, False)):      # a PineTS run of 2026-12-23 gives the same
            self.assertIs(ps.near_cmp(a, op, b), want, (a, op, b))

    def test_everything_is_put_back(self):
        ps = M._store()
        import sutr_risk
        import sutr_volatility as vol
        old = (sutr_risk._cmp, vol._gt, vol.SlotTable.read, vol.WilderRma.step)
        with ps.engine_run():
            self.assertIsNot(sutr_risk._cmp, old[0])
            self.assertFalse(vol._gt(1.0 + 5e-11, 1.0, False))
            self.assertEqual(vol._gt(1.0 + 5e-9, 1.0, True), old[1](1.0 + 5e-9, 1.0, True))      # the nine-digit mode is untouched
        self.assertEqual((sutr_risk._cmp, vol._gt, vol.SlotTable.read, vol.WilderRma.step), old)


if __name__ == "__main__":
    unittest.main()
