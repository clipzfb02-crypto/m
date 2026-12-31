"""Test 14, IBS-ES (coder b)."""
from common_b import el, low_close, no_params, run_w

META = el.meta("t14")


def run(P=None, end=None):
    no_params(P)
    return run_w("etf_SPY", "SPX500", "ES", lambda f: low_close(f.h, f.l, f.c, 0), 1,
                 lambda m, final: low_close(m.hi, m.lo, m.c, 250) if final else low_close(m.hi_p, m.lo_p, m.p, 250), end)
