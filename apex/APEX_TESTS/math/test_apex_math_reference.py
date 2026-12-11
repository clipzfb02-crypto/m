#!/usr/bin/env python3
"""Tests for ARCH §20.2 R-40 in apex_math_reference.py (MATH F-48): B_max = ceil(W_cal / W_blk) + 3 with
W_blk >= ceil(W_cal / 250), so the block ring never needs more than 253 blocks.

Run: python -I apex/APEX_TESTS/math/test_apex_math_reference.py   (unittest; about 3 s, the last test re-runs
apex_math_reference.py and compares it with the committed apex_math_examples.out.txt)."""
import math
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import apex_math_reference as M  # noqa: E402

H_ALL = M.H_CUSTOM + M.H_GRID
TFS = {'1m': 1440, '5m': 288, '15m': 96, '1h': 24, '4h': 6, '1D': 1}   # bars per day; 1D = 1 (EX-21 tfs_in)
W_CAL_INPUTS = (5_000, 10_000, 20_000)


def bare_w_blk(H, bpd, wc):
    """F-48's formula without the R-40 floor: max(2H, min(max(4H, B_d), W_cal/25))."""
    return max(2 * H, min(max(4 * H, bpd), wc / 25))


class TestR40(unittest.TestCase):
    def test_floor(self):
        # W_blk = max(the formula, ceil(W_cal / 250)) for every H, TF and W_cal input.
        for wc in W_CAL_INPUTS + (None,):
            for H in H_ALL:
                for bpd in TFS.values():
                    w_cal = M.W_cal(H) if wc is None else wc
                    w = M.W_blk(H, bpd, wc)
                    self.assertGreaterEqual(w, math.ceil(w_cal / 250), (H, bpd, w_cal))
                    self.assertEqual(w, max(bare_w_blk(H, bpd, w_cal), math.ceil(w_cal / 250)), (H, bpd, w_cal))
                    self.assertEqual(M.W_blk(H, bpd, wc, floor=False), bare_w_blk(H, bpd, w_cal))

    def test_slack_three(self):
        # B_max = ceil(W_cal / W_blk) + 3.
        for wc in W_CAL_INPUTS + (None,):
            for H in H_ALL:
                for bpd in TFS.values():
                    w_cal = M.W_cal(H) if wc is None else wc
                    self.assertEqual(M.B_max(H, bpd, wc), math.ceil(w_cal / M.W_blk(H, bpd, wc)) + 3, (H, bpd, w_cal))

    def test_bound_253(self):
        # The floor caps ceil(W_cal / W_blk) at 250, so B_max <= 253 for any W_cal input, H and TF.
        worst = 0
        for wc in list(W_CAL_INPUTS) + list(range(1_000, 60_001, 997)):
            for H in list(range(1, 241)) + H_ALL:
                for bpd in list(TFS.values()) + [2, 3, 12, 48, 390, 1380]:
                    b = M.B_max(H, bpd, wc)
                    self.assertLessEqual(b, 253, (wc, H, bpd))
                    worst = max(worst, b)
        self.assertEqual(worst, 253)   # reached, e.g. H = 5 on 4h / 1D at W_cal 20,000

    def test_known_values(self):
        self.assertEqual(M.W_blk(60, 24), 240)                     # NQ 1h, H = 60: W_cal 10,000
        self.assertEqual(M.B_max(60, 24), 45)                      # ceil(10,000/240) + 3 = 42 + 3
        self.assertEqual(M.W_blk(60, 288), 288)                    # 5m: B_d = 288 bars per day
        self.assertEqual(M.B_max(60, 288), math.ceil(10_000 / 288) + 3)
        self.assertEqual(M.B_max(60, 288), 38)
        self.assertEqual(M.W_blk(5, 1, 20_000, floor=False), 20)  # 1D, H = 5, W_cal input 20,000: formula 20
        self.assertEqual(M.W_blk(5, 1, 20_000), 80)                # floored at ceil(20,000/250)
        self.assertEqual(M.B_max(5, 1, 20_000), 253)
        self.assertEqual(M.B_max(10, 6), 253)                      # EX-21 worst overall: H = 10 on 4h
        self.assertEqual(M.B_max(20, 6), 128)                      # EX-21 worst on the H grid

    def test_pre_r40_print(self):
        # floor=False, slack=2 keeps the pre-R-40 numbers that MATH AI-3 and VALIDATION_PLAN AI-V1 cite.
        self.assertEqual(M.B_max(5, 1, 20_000, floor=False, slack=2), 1_002)
        for H in H_ALL:
            for bpd in TFS.values():
                w_cal = M.W_cal(H)
                self.assertEqual(M.B_max(H, bpd, floor=False, slack=2),
                                 math.ceil(w_cal / bare_w_blk(H, bpd, w_cal)) + 2)

    def test_examples_reproduce(self):
        out = subprocess.run([sys.executable, "-I", os.path.join(HERE, "apex_math_reference.py")],
                             capture_output=True, text=True, timeout=300, check=True).stdout
        with open(os.path.join(HERE, "apex_math_examples.out.txt")) as f:
            self.assertEqual(out, f.read())


if __name__ == "__main__":
    unittest.main(verbosity=2)
