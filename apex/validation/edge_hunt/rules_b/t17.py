"""Test 17, TT-ES (coder b)."""
from common_b import el, no_params, run_w, turnaround

META = el.meta("t17")


def run(P=None, end=None):
    no_params(P)
    return run_w("etf_SPY", "SPX500", "ES", lambda f: turnaround(f.dates, f.c, f.c, 1), 1,
                 lambda m, final: turnaround(m.dates, m.c, m.c if final else m.p, 250), end)
