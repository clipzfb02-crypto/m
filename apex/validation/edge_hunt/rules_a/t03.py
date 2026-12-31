"""Test 3, NA-INTL: the rule of test 1 on six non-US indices, equal weight (PLAN.md section 4). Coder a."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import na_core_a as na
from na_core_a import el

META = el.meta("t03")
BASE = {"keys": na.INTL, "lookback": 14, "band": 1.0, "step": 30, "vwap": "mean"}
NEIGHBOURS = {**na.neighbours(), **{f"only_{k}": {"keys": [k]} for k in na.INTL}}
SECONDARY = {}


def run(P=None, end=None):
    return na.run_na({**BASE, **(P or {})}, end, use_vwap=True)


def placebo(rng, base):
    return na.placebo_na(rng, base)
