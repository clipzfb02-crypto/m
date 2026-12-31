"""Test 12, RSI2-NQ: two-day RSI dip above the 200-day average, QQQ."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acommon as ac
from acommon import el

META = el.meta("t12")
NEIGHBOURS = dict(ac.RSI_NEIGHBOURS)
SECONDARY = {k: {"key": "etf_" + k} for k in ("IWM", "EFA", "EEM")}


def run(P=None, end=None):
    return ac.run_rsi(P, end, "etf_QQQ", "NQ", "NAS100")


def placebo(rng, base):
    return el.placebo_shift(base, rng)
