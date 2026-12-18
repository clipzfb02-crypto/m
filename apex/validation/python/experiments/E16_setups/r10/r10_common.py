"""R10 red-team verification of E16_setups: shared paths and helpers (independent of e16analysis / e16stats)."""
import os
import sys

import numpy as np

CODE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(CODE, "out")
R10OUT = os.path.join(OUT, "r10")
os.makedirs(R10OUT, exist_ok=True)
sys.path.insert(0, CODE)
sys.path.insert(0, os.path.dirname(os.path.dirname(CODE)))   # apex/validation/python (apexstats)
import apexstats as AS  # noqa: E402

FAMS = {"5m": ["NQL_5m", "ES_5m", "NQ_5m", "YM_5m", "RTY_5m", "CL_5m"],
        "15m": ["NQL_15m", "ES_15m", "NQ_15m", "YM_15m", "RTY_15m", "CL_15m"],
        "1h": ["NQL_1h", "ES_1h", "YM_1h", "RTY_1h", "CL_1h", "BTC_1h"]}
SET = ["TC_PULLBACK", "TC_BREAKOUT", "TC_RETEST", "TC_MOMENTUM", "RV_SWEEP", "RV_FAILBO", "RV_EXHAUST", "RV_CHOCH",
       "RV_DIVERG", "RG_REJECT", "RG_VWAP", "RG_VAROT", "RG_FAILEXT", "EX_COMPRESS", "EX_VOLEXP", "EX_ORB", "EX_STRUCT",
       "LQ_APPROACH", "LQ_POST_CONT", "LQ_POST_REV"]
BAS = ["B_TREND", "B_MOM", "B_MR", "B_PDHL"]
VARS = [f"k{k}_{tg}_{H}" for k in (0, 1, 2) for tg in ("S", "R2") for H in (24, 12)]
V0 = "k0_S_24"


def sboot(x, dates, B=2000, block=5, seed=1):
    """Day-level STATIONARY bootstrap (Politis-Romano, mean block 5 trading days; apexstats indices) of a per-event
    mean, clustered by date. A different resampler, seed and B from E16's circular block bootstrap.
    Returns n, mean, lo, hi, P*(mean <= 0)."""
    x = np.asarray(x, float)
    ok = np.isfinite(x)
    x = x[ok]
    dates = np.asarray(dates)[ok]
    if len(x) < 2:
        return len(x), np.nan, np.nan, np.nan, np.nan
    u, inv = np.unique(dates, return_inverse=True)
    s = np.bincount(inv, x, len(u))
    c = np.bincount(inv, minlength=len(u)).astype(float)
    idx = AS.stationary_bootstrap_indices(len(u), block, B, np.random.default_rng(seed))
    res = s[idx].sum(1) / c[idx].sum(1)
    lo, hi = np.percentile(res, [2.5, 97.5])
    return len(x), float(x.mean()), float(lo), float(hi), float((np.sum(res <= 0) + 1) / (B + 1))
