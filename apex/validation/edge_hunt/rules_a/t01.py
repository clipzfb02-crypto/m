"""Test 1, NA-NQ-VWAP: noise-area momentum with band and VWAP exit, Nasdaq 100 (PLAN.md section 4). Coder a."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import na_core_a as na
from na_core_a import el

META = el.meta("t01")
BASE = {"keys": ["NAS100"], "lookback": 14, "band": 1.0, "step": 30, "vwap": "mean"}
NEIGHBOURS = na.neighbours()
SECONDARY = {"SPX500": {"keys": ["SPX500"]}}
_TRUE_VWAP = {"keys": ["NQFUT"], "vwap": "volume"}


def _has_futures():
    return os.path.exists(os.path.join(el.data_dir(), "NQFUT.parquet"))


def run(P=None, end=None):
    return na.run_na({**BASE, **(P or {})}, end, use_vwap=True)


def placebo(rng, base):
    return na.placebo_na(rng, base)


def true_vwap_report(end=None):
    """Reported once, after the lock: volume-weighted average price on NQ futures. None while the file is locked.
    Call it apart from SECONDARY: the file starts in the last week of 2022, so it has no open-data run of its own.
    The file is back-adjusted by adding points, so percent moves from it are only approximate (data rule 1)."""
    return run(_TRUE_VWAP, end) if _has_futures() else None
