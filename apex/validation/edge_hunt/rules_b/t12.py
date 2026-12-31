"""Test 12, RSI2-NQ (coder b)."""
from common_b import el, no_params, rsi_dip, run_w

META = el.meta("t12")


def run(P=None, end=None):
    no_params(P)
    return run_w("etf_QQQ", "NAS100", "NQ", lambda f: rsi_dip(f.c, f.c, 250), 250,
                 lambda m, final: rsi_dip(m.c, m.c if final else m.p, 250), end)
