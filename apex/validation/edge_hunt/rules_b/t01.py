"""t01 NA-NQ-VWAP, coder b. Noise area with band and average-price exit, Nasdaq 100 (secondary: S&P 500)."""
import os

from b_common import NOISE_NEIGHBOURS, Sessions, el, one_market_result

META = el.meta("t01")
BASE = {"key": "NAS100", "lookback": 14, "band": 1.0, "step": 30}
NEIGHBOURS = dict(NOISE_NEIGHBOURS)
SECONDARY = {"SPX500": {"key": "SPX500"}}


def run(P=None, end=None):
    q = {**BASE, **(P or {})}
    res = one_market_result(Sessions(q["key"], end), q["lookback"], q["band"], q["step"], True)
    if not P:
        v = true_vwap(end=end)
        if v is not None:
            res.extras["true_vwap"] = v
    return res


def true_vwap(P=None, end=None):
    """The same rule with the volume weighted price, on the futures file. The file comes only with the locked data, so
    this returns None on the open data. Report only. The file is back-adjusted by adding points, so its percent
    moves are too small or too large (data rule 1); 'plain' is the same run with the plain average on the same file,
    for a like for like comparison."""
    if not os.path.exists(os.path.join(el.data_dir(), "NQFUT.parquet")):
        return None
    q = {**BASE, **(P or {})}
    a = (q["lookback"], q["band"], q["step"], True, "NQ")
    return {"vwap": one_market_result(Sessions("NQFUT", end, volume=True), *a),
            "plain": one_market_result(Sessions("NQFUT", end), *a)}
