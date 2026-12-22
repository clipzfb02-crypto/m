"""PineTS 0.13.1's storage of numbers, and M17's Draw Score value eta* evaluated through it (VALIDATION_PLAN DEV-80).

Read from the package source, not fitted to any observed difference (node_modules/pinets/dist, pinets.min.cjs):

- `Context.precision(e, i = 10)`: |e| * 1e10 < 2^53 ? Math.round(e * 1e10) / 1e10 : e. A number of magnitude below
  900,719.93 is kept on a grid of 1e-10; a larger one is kept as it is.
- It is applied by `Context.set` (a `:=`), by `Context.initVar` (a `var` declaration), to the value every user function
  returns (the transpiler emits `return $.precision(...)`) and to the value of the ta.* functions used here (ta.tr,
  ta.atr, ta.rma; their recursion state stays unrounded).
- It is also applied to every number that array.set, array.push, array.fill and array.new_float write into an array (DEV-93).
- It is not applied by `Context.init` (a plain declaration), by math.*, by a field assignment, or by plot().

So eta* of a PineTS run is a composition of the frozen formula (MATH F-28, F-29, F-33; ARCH §20.2 R-18) with roundings at
known places. `eta_star` evaluates that composition. The coefficients come from phase5/ref/ref_s10_prior.py.
"""
from __future__ import annotations

import contextlib
import math
from typing import Dict, List, Optional, Sequence

VERSIONS = ("0.13.1",)         # the versions whose source was read; another version keeps the plain formula
SCALE = 10 ** 10
LIMIT = 2 ** 53


def store(x: float) -> float:
    """Context.precision(x) (Math.round: half towards +infinity)."""
    if math.isnan(x) or math.isinf(x):
        return x
    v = x * SCALE
    if abs(v) >= LIMIT:
        return x
    f = math.floor(v)
    return (f + 1 if v - f >= 0.5 else f) / SCALE


def _erfc(x: float, c: Sequence[float]) -> float:
    z = abs(x)
    t = 1.0 / (1.0 + 0.5 * z)
    p = c[9]
    for k in range(8, 0, -1):
        p = c[k] + t * p
    r = t * math.exp(store(-z * z + c[0] + t * p))              # f_erfcLog returns
    return store(r if x >= 0 else 2.0 - r)                       # f_erfc returns


def p_prior(d: float, lvr: float, research: bool, h: int, s10) -> float:
    """f_pPrior(d, lvr, cell, row) as PineTS 0.13.1 computes it; `s10` = ref_s10_prior (coefficients)."""
    if math.isnan(d):
        return math.nan
    dt = store(min(max(d, s10.D_LO), s10.D_HI))                  # f_dt returns
    if research:
        a, b1, b2, bl = s10.RESEARCH
        x = math.log(dt)
        p = store(1.0 / (1.0 + math.exp(-store(a + b1 * x + b2 * x * x + bl * lvr))))
    else:
        phi = store(0.5 * _erfc(dt / (s10.SIGMA1 * math.sqrt(h)) / math.sqrt(2.0), s10.ERFC_NR_COEF))
        p = store(2.0 * phi)
    return p


def eta_star(d: float, lvr: float, research: bool, h: int, s10) -> float:
    """f_logitDs(f_pPrior(...)) as PineTS 0.13.1 computes it."""
    p = p_prior(d, lvr, research, h, s10)
    if math.isnan(p):
        return math.nan
    q = min(max(p, s10.LOGIT_EPS), 1.0 - s10.LOGIT_EPS)
    return store(math.log(q / (1.0 - q)))


def lvr_series(high: Sequence[float], low: Sequence[float], close: Sequence[float], start: int = 0) -> List[float]:
    """ln(ta.atr(14) / ta.rma(ta.tr(true), 100)) per bar of a run whose first bar is `start`; na (NaN) until both exist."""
    n = len(high)
    out = [math.nan] * n
    s14 = s100 = 0.0
    a14 = a100 = math.nan
    for i in range(start, n):
        k = i - start
        hi, lo = float(high[i]), float(low[i])
        tr = hi - lo if k == 0 else max(hi - lo, abs(hi - float(close[i - 1])), abs(lo - float(close[i - 1])))
        if k < 14:
            s14 += tr
            a14 = s14 / 14 if k == 13 else math.nan
        else:
            a14 = (a14 * 13 + tr) / 14
        tb = store(tr)
        if k < 100:
            s100 += tb
            a100 = s100 / 100 if k == 99 else math.nan
        else:
            p = 1 / 100
            a100 = tb * p + a100 * (1 - p)
        x, y = store(a14), store(a100)
        if x > 0 and y > 0:
            out[i] = math.log(x / y)
    return out


@contextlib.contextmanager
def stored_calibration(lvr_of: Optional[Dict[float, float]] = None):
    """SUT-R with PineTS's storage at every place where the script stores a number on the way to M21's sums and to the Draw Score
    ring (DEV-93): ta.atr returns atr14; f_pPrior, f_logitDs and f_pDisp return; f_calUpdate writes the raw shifts into an array and f_calPav the pooled
    ones. Nothing else of SUT-R changes. `lvr_of`: SUT-R's lvr -> the script's (lvr_series), needed in the RESEARCH cell."""
    import numpy as np
    import sutr_calibration as cal
    import sutr_foundation as fnd
    import sutr_ranking as rank
    s10, s12, lv = rank.S10, cal.S12, lvr_of or {}
    old = fnd.M02Out, s10.f_pPrior, cal._clamp, s12.oe50_shifts, s10.f_eta
    clip = tuple(cal.P_DISP_CLAMP)

    def m02(**k):
        return old[0](**dict(k, atr14=store(k["atr14"])))

    def prior(d, lvr, research, h, *a, **k):
        res = bool(research)
        x = lv[float(lvr)] if res else 0.0                                 # a bar without the script's lvr is an error, not a guess
        return np.array([p_prior(float(v), x, res, int(h), s10) for v in np.atleast_1d(np.asarray(d, dtype=float))])

    def eta(d, lvr, research, h, *a, **k):
        res = bool(research)
        x = lv[float(lvr)] if res else 0.0
        return np.array([eta_star(float(v), x, res, int(h), s10) for v in np.atleast_1d(np.asarray(d, dtype=float))])

    def clamp(x, lo, hi):
        y = old[2](x, lo, hi)
        return store(y) if (lo, hi) == clip else y

    def shifts(n, k, e, *a, **kw):
        raw = [store((float(b) - float(c)) / (s12.M_OE + float(m))) for m, b, c in zip(n, k, e)]
        pool = []
        for v, w in zip(raw, (s12.M_OE + float(m) for m in n)):
            pool.append((store(v), w, 1))
            while len(pool) > 1 and pool[-2][0] < pool[-1][0]:
                (v1, w1, c1), (v2, w2, c2) = pool[-2:]
                pool[-2:] = [(store((v1 * w1 + v2 * w2) / (w1 + w2)), w1 + w2, c1 + c2)]
        return np.array(raw), np.array([v for v, _, c in pool for _ in range(c)])
    fnd.M02Out, s10.f_pPrior, cal._clamp, s12.oe50_shifts, s10.f_eta = m02, prior, clamp, shifts, eta
    try:
        yield
    finally:
        fnd.M02Out, s10.f_pPrior, cal._clamp, s12.oe50_shifts, s10.f_eta = old
