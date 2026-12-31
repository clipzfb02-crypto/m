"""Test 14, IBS-ES: be long from a close near the day's low to the next close, SPY."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acommon as ac
from acommon import el

META = el.meta("t14")
NEIGHBOURS = {f"ibs{int(100 * v):02d}": {"thr": v} for v in (0.10, 0.15, 0.25, 0.30)}
SECONDARY = {k: {"key": "etf_" + k} for k in ("IWM", "EFA", "EEM", "EWJ", "EWG")}


def run(P=None, end=None):
    return ac.run_ibs(P, end, "etf_SPY", "ES", "SPX500")


def placebo(rng, base):
    return el.placebo_shift(base, rng)
