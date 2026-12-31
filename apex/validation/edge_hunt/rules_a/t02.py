"""Test 2, NA-NQ-BASE: noise area, hold to the opposite band, Nasdaq 100 (PLAN.md section 4). Coder a."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import na_core_a as na
from na_core_a import el

META = el.meta("t02")
BASE = {"keys": ["NAS100"], "lookback": 14, "band": 1.0, "step": 30, "vwap": None}
NEIGHBOURS = na.neighbours()
SECONDARY = {"SPX500": {"keys": ["SPX500"]}}


def run(P=None, end=None):
    return na.run_na({**BASE, **(P or {})}, end, use_vwap=False)


def placebo(rng, base):
    return na.placebo_na(rng, base)
