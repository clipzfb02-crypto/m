#!/usr/bin/env python3
"""Unit tests of parity.py's mechanical R-14 comparison of alert texts (OFFLINE_TOOLCHAIN §5 R-14; stdlib unittest,
synthetic values only). Every control that changes anything but the printed decimals must read FAIL.

Run: python3 -I apex/APEX_TESTS/phase6/parity/tests/test_parity_r14.py
"""
import copy
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import parity as PA  # noqa: E402

N = 6
TIMES = [1_700_000_000_000 + 3_600_000 * i for i in range(N)]
PAIRS = [(i, i, i) for i in range(N)]
TAIL = " · not a trade signal"


def l8(px, side="BSL", name="PDH", date="2026-01-05", d="1.2"):
    return f"APEX DOL {'▲' if side == 'BSL' else '▼'} new target · NQ1! 1h · {side} {px} · {name} formed {date} · {d} ATR [L2]" + TAIL


def l15(bot, top):
    return f"APEX ▲ new iFVG · NQ1! 1h · {bot}–{top} · gap formed 2026-01-05 · closed through [L3]" + TAIL


L14 = "APEX data quality warning · NQ1! 1h · no volume data [L1]" + TAIL


def ev(bar, msg, prices=None):
    e = {"type": "alert", "bar": bar, "message": msg}
    return e if prices is None else dict(e, prices=prices)


# SUT-R's text with its prices, and what PineTS prints for the same bar
R_AL = [ev(1, l8("20005.25"), [[20005.25]]),
        ev(2, l8("20005.50", "SSL", "BULL FVG") + "\n" + L14 + "\n" + l15("20012.00", "20013.75"), [[20005.5], [], [20012.0, 20013.75]]),
        ev(3, L14, [[]]),
        ev(4, l8("19999.75"), [[19999.75]])]
P_AL = [ev(1, l8("20005.3")), ev(2, l8("20005.5", "SSL", "BULL FVG") + "\n" + L14 + "\n" + l15("20012.0", "20013.8")),
        ev(3, L14), ev(4, l8("19999.8"))]


def compare(p=None, r=None, tick=0.25, p_tick=None, meta=None, kind="pinets"):
    P = PA.Side("SUT-P", N, times=TIMES, alerts=copy.deepcopy(P_AL if p is None else p), kind=kind,
                meta=dict({"pinets": "0.13.1", "mintick": tick if p_tick is None else p_tick}, **(meta or {})))
    R = PA.Side("SUT-R", N, times=TIMES, alerts=copy.deepcopy(R_AL if r is None else r), records={"mintick": [tick] * N},
                kind="sutr-engine")
    return PA.compare_alerts(P, R, PAIRS)


class TestRule(unittest.TestCase):
    def test_decimals_of_the_pinets_source(self):
        for tick, d in ((0.25, 1), (0.1, 1), (0.01, 2), (0.05, 2), (0.00001, 5), (1.0, 0), (5.0, 0), (0.03125, 2), (0.0, 2)):
            self.assertEqual(PA.r14_decimals(tick), d, tick)

    def test_quarter_ticks(self):
        for v, want in ((7.0, "7.0"), (7.25, "7.3"), (7.5, "7.5"), (7.75, "7.8"), (9.75, "9.8"), (99.75, "99.8"),
                        (-37.25, "−37.3"), (0.0, "0.0")):
            m, why = PA.r14_message(l8(f"{v:.2f}".replace("-", "−")), [[v]], 0.25, 1)
            self.assertEqual((m, why), (l8(want), ""))

    def test_one_to_one(self):
        for tick in (0.25, 0.1, 0.01, 0.05, 0.03125, 0.00001, 1.0, 5.0):
            self.assertTrue(PA.r14_one_to_one(tick, PA.r14_decimals(tick)), tick)
        for tick, d in ((0.25, 0), (0.005, 2), (0.03125, 1), (0.5, 0)):
            self.assertFalse(PA.r14_one_to_one(tick, d), (tick, d))


class TestCompare(unittest.TestCase):
    def test_both_counts_and_the_label(self):
        a = compare()
        self.assertEqual((a["n_common"], a["n_equal_r14"], a["n_p_only"], a["n_p_only_r14"], a["n_r_only_r14"]), (1, 4, 3, 0, 0))
        self.assertEqual((a["verdict"], a["r14"]["mintick"], a["r14"]["decimals"]), ("PASS under R-14", 0.25, 1))

    def test_equal_as_printed_is_a_plain_pass(self):
        a = compare(p=[{k: v for k, v in x.items() if k != "prices"} for x in R_AL])
        self.assertEqual((a["n_common"], a["n_equal_r14"], a["verdict"]), (4, 4, PA.PASS))

    def fails(self, p=None, r=None, left=1, **kw):
        a = compare(p, r, **kw)
        self.assertEqual(a["verdict"], PA.FAIL)
        self.assertEqual(a["n_p_only_r14"] + a["n_r_only_r14"], left)
        return a

    def planted(self, i, old, new):
        p = copy.deepcopy(P_AL)
        self.assertIn(old, p[i]["message"])
        p[i]["message"] = p[i]["message"].replace(old, new)
        self.fails(p=p, left=2)

    def test_controls_in_the_text(self):
        for i, old, new in ((0, "20005.3", "20005.5"), (0, "20005.3", "20005.0"),              # one tick off
                            (1, "20013.8", "20014.0"), (1, "20012.0", "20011.8"),
                            (0, "20005.3", "20005.2"), (0, "20005.3", "20005.30"),             # not the rule's digits
                            (0, "PDH", "PWH"), (0, "2026-01-05", "2026-01-06"),                # name, date
                            (0, "BSL", "SSL"), (0, "▲", "▼"), (0, "new target", "target reached"),     # side, word
                            (0, "1.2 ATR", "1.3 ATR"), (1, "no volume data", "event risk unknown"),
                            (1, "20012.0–20013.8", "20013.8–20012.0")):
            with self.subTest(new=new):
                self.planted(i, old, new)

    def test_missing_and_extra_lines(self):
        self.fails(p=P_AL[:-1])
        self.fails(r=R_AL[:-1])
        self.fails(p=P_AL + [P_AL[0]])                                       # the same line twice on one side
        self.fails(r=R_AL + [R_AL[0]])
        self.planted(1, "\n" + L14, "")                                      # inside a bundle
        self.fails(p=[dict(P_AL[0], bar=2)] + P_AL[1:], left=2)              # another bar

    def test_price_off_the_grid(self):
        r = [ev(1, l8("20005.25"), [[20005.3]])] + R_AL[1:]                  # the twin rounded an off-grid price to print it
        self.assertEqual(self.fails(r=r, left=2)["r14"]["refused"]["a price off the tick grid"], 1)
        r = [ev(1, l8("20005.25"), [[20005.5]])] + R_AL[1:]                  # the text is not the recorded price
        self.assertEqual(self.fails(r=r, left=2)["r14"]["refused"]["the printed price is not the recorded one"], 1)

    def test_no_recorded_prices_no_rule(self):
        self.fails(r=[{k: v for k, v in x.items() if k != "prices"} for x in R_AL], left=6)

    def test_rule_not_used(self):
        # quarter ticks printed to whole numbers (the format of a tick of 1) are not one-to-one
        self.assertIn("not one-to-one", self.fails(tick=0.25, p_tick=1.0, left=6)["r14"]["why_not"])
        self.assertIn("no single mintick", self.fails(p_tick=0.0, left=6)["r14"]["why_not"])
        self.assertIn("different ticks", self.fails(p_tick=0.5, left=6)["r14"]["why_not"])
        self.assertIn("PineTS", self.fails(meta={"pinets": "0.14.0"}, left=6)["r14"]["why_not"])
        self.assertIn("PineTS", self.fails(kind="sutr-engine", left=6)["r14"]["why_not"])

    def test_residuals_entry_cannot_excuse_an_alert(self):
        for s in ("alerts", "al*", "*"):
            with self.assertRaises(PA.ParityError):
                PA.Residuals({"named": [{"series": s, "bars": "all", "register": "R-14"}]})
        PA.Residuals({"named": [{"series": "calS", "bars": [1], "register": "R-14"}]})

    def test_never_a_plain_pass(self):
        self.assertEqual(PA.verdict_of([PA.PASS, PA.P14]), PA.P14)
        self.assertEqual(PA.verdict_of([PA.PASS, PA.P14, PA.FAIL]), PA.FAIL)
        self.assertEqual(PA.verdict_of([PA.P14, PA.NOT_RUN]), PA.INCOMPLETE)
        self.assertEqual(PA.exit_code({"X-PAR": PA.P14}), 3)


if __name__ == "__main__":
    unittest.main()
