#!/usr/bin/env python3
"""Unit tests of check_stress.c3_alerts on APEX's bundled alert() message (one call, one line per class event).
Hand-written alerts only. Run: python3 -I test_c3_alerts.py"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_stress as C  # noqa: E402

NS = "not a trade signal"
LV = "NQ1! 5m · BSL 101.25 · PDH formed 2026-01-20"
SFX = " · ◐ event risk unknown [L1]"
L = {
    8: f"APEX DOL ▲ new target · {LV} · 1.8 ATR [L2] · {NS}",
    9: f"APEX DOL ▲ target reached · {LV} · traded through [L3] · {NS}",
    10: f"APEX ▲ liquidity sweep · {LV} · traded above and closed back below [L3] · {NS}",
    11: f"APEX ▲ reclaim · {LV} · closed back below after closing above [L3] · {NS}",
    12: f"APEX ▲ accepted beyond · {LV} · 3 closes above [L3] · {NS}",
    13: f"APEX tier-A event ahead · NQ1! 5m · tier A at 2026-01-21 14:45 NY [L1] · {NS}",
    14: f"APEX data quality warning · NQ1! 5m · no volume data [L1] · {NS}",
    15: f"APEX ▲ new iFVG · NQ1! 5m · 100.00–101.00 · gap formed 2026-01-20 · closed through [L3] · {NS}",
    16: f"PROVISIONAL APEX DOL ▲ target zone entered · {LV} · bar not closed · live · provisional [L1] · {NS}"}


def alert(bar, *lines, id="alert"):
    return {"type": "alert", "id": id, "title": None, "message": "\n".join(lines), "bar": bar}


def c3(alerts, con=None):
    return C.c3_alerts({"full": {"alerts": alerts}}, con)


class TestBundle(unittest.TestCase):
    def test_every_class_text_is_known(self):
        self.assertEqual([C.apex_line_class(x + s)[0].split()[0] for x in L.values() for s in ("", SFX)],
                         [str(c) for c in L for _ in "ab"])

    def test_different_classes_on_consecutive_bars_pass(self):
        r = c3([alert(100 + k, L[8 + k] + SFX) for k in range(6)])      # six bars running, a new class each time
        self.assertEqual((r["status"], r["storm_alerts"], r["unparsed_lines"]), ("PASS", [], 0))
        self.assertEqual(len(r["alert_class_events"]), 6)

    def test_planted_repeating_class_fails(self):
        for c, x in L.items():
            for bars in ((100, 101, 102, 103), (100, 101, 103, 104)):   # 4 of 5, inside bundles that change
                r = c3([alert(b, x) for b in bars] + [alert(102, L[9 if c == 8 else 8])] * (102 not in bars))
                self.assertEqual(r["status"], "FAIL", (c, bars))
                self.assertEqual([s["alert"].split()[1] for s in r["storm_alerts"]], [str(c)])

    def test_repeating_class_hidden_behind_another_first_line_fails(self):
        r = c3([alert(100 + k, L[9 + k], L[14]) for k in range(4)])
        self.assertEqual((r["status"], [s["alert"] for s in r["storm_alerts"]]), ("FAIL", ["alert:class 14 data quality warning"]))

    def test_the_limit_is_four_of_five(self):
        self.assertEqual(c3([alert(b, L[14]) for b in (100, 101, 102, 105, 106, 107)])["status"], "PASS")   # as before

    def test_both_sides_count_as_one_class(self):
        dn = L[10].replace("▲", "▼")
        self.assertEqual(c3([alert(100, L[10], dn)])["status"], "PASS")                       # one event per side and bar
        self.assertEqual(c3([alert(100 + k, L[10] if k % 2 else dn) for k in range(4)])["status"], "FAIL")

    def test_twice_on_one_bar_fails(self):
        self.assertEqual(c3([alert(100, L[14], L[14])])["same_bar_duplicates"], 1)            # in one message
        self.assertEqual(c3([alert(100, L[10], L[10].replace("101.25", "102.00"))])["status"], "FAIL")   # same side
        self.assertEqual(c3([alert(100, L[14], L[14].replace("no volume data", "no current event list"))])["status"], "PASS")
        r = c3([alert(100, L[10]), alert(100, L[14])])                                        # the call itself, twice
        self.assertEqual((r["status"], r["same_bar_examples"]), ("FAIL", ["alert:alert bar 100 x2"]))
        self.assertEqual(c3([alert(100, L[10]), alert(100, L[10], id="b")])["status"], "FAIL")

    def test_unknown_text_fails(self):
        for bad in ("APEX ▲ new thing · NQ1! 5m · x · " + NS, "", "hello", L[9].replace(" · " + NS, ""),
                    L[9].replace("▲", "x"), " " + L[9]):
            r = c3([alert(50, L[8]), alert(100, L[9], bad)])
            self.assertEqual((r["status"], r["unparsed_lines"]), ("FAIL", 1), bad)
            self.assertIn("no known class", C.reason("C3_alerts", r))
        self.assertEqual(c3([alert(100, "hello")], {"name": "APEX ULTIMATE"})["status"], "FAIL")   # no APEX word at all

    def test_alertconditions_and_other_scripts_as_before(self):
        cond = [{"type": "alertcondition", "id": "c14", "title": "t", "message": L[14], "bar": 100 + k} for k in range(4)]
        self.assertEqual(c3(cond)["storm_alerts"][0]["alert"], "alertcondition:c14")
        plain = [alert(100 + k, f"text {k}") for k in range(4)]
        r = c3(plain, {"name": "DOL Engine v2"})
        self.assertEqual((r["status"], r["storm_alerts"][0]["alert"], r["alert_class_events"]), ("FAIL", "alert:alert", None))
        self.assertEqual(c3([alert(1, "Sweep: PDH @ 101.25"), alert(9, "Sweep: PDH @ 101.25")])["level_realerts_within_10"], 1)


if __name__ == "__main__":
    unittest.main()
