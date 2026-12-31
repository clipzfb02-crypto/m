"""t02 NA-NQ-BASE, coder b. Noise area, held to the opposite band or the close (secondary: S&P 500)."""
from b_common import NOISE_NEIGHBOURS, Sessions, el, one_market_result

META = el.meta("t02")
BASE = {"key": "NAS100", "lookback": 14, "band": 1.0, "step": 30}
NEIGHBOURS = dict(NOISE_NEIGHBOURS)
SECONDARY = {"SPX500": {"key": "SPX500"}}


def run(P=None, end=None):
    q = {**BASE, **(P or {})}
    return one_market_result(Sessions(q["key"], end), q["lookback"], q["band"], q["step"], False)
