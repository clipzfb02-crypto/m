"""PineTS 0.13.1's storage of numbers, and M17's Draw Score value eta* evaluated through it (VALIDATION_PLAN DEV-80).

Read from the package source, not fitted to any observed difference (node_modules/pinets/dist, pinets.min.cjs):

- `Context.precision(e, i = 10)`: |e| * 1e10 < 2^53 ? Math.round(e * 1e10) / 1e10 : e. A number of magnitude below
  900,719.93 is kept on a grid of 1e-10; a larger one is kept as it is.
- It is applied by `Context.set` (a `:=`), by `Context.initVar` (a `var` declaration), to the value every user function
  returns (the transpiler emits `return $.precision(...)`) and to the value of the ta.* functions used here (ta.tr,
  ta.atr, ta.rma; their recursion state stays unrounded).
- It is also applied to every number that array.set, array.push, array.fill and array.new_float write into an array (DEV-93).
- It is not applied by `Context.init` (a plain declaration), by math.*, by a field assignment, or by plot().
- A comparison operator (<, <=, >, >=, ==, !=) becomes math.__lt ... math.__neq (MainTransformer.ts, COMPARISON_METHODS): two numbers less
  than 1e-10 apart (strictly: Math.abs(a - b) < 1e-10) are equal, any other two compare as doubles. The array functions have a helper of
  their own with <= 1e-10 (pineValuesEqual). A for or while header keeps the native operator (integers only) (DEV-98).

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


def store_array(a):
    """store() on every element."""
    import numpy as np
    a = np.asarray(a, dtype=float)
    with np.errstate(invalid="ignore", over="ignore"):
        v = a * SCALE
        f = np.floor(v)
        return np.where(np.abs(v) < LIMIT, (f + (v - f >= 0.5)) / SCALE, a)


def m02_series(high, low, close, tr, atr14, atr200) -> Dict[str, object]:
    """M02's series as the script holds them: ta.tr, ta.atr(14), ta.atr(200) and ta.rma(ta.tr, 100) return stored numbers (their own
    recursion does not round, and ta.rma reads the stored TR); lvr and uBl are plain declarations of the stored ones."""
    import numpy as np
    if not all(np.isfinite(np.asarray(x, dtype=float)).all() for x in (high, low, close)):
        raise ValueError("a bar without prices: PineTS's own handling of na inputs is not emulated")
    out = {"tr": store_array(tr), "atr14": store_array(atr14), "atr200": store_array(atr200)}
    a100, s, a = np.full(len(out["tr"]), math.nan), 0.0, math.nan
    for i, t in enumerate(out["tr"]):
        if i < 100:
            s += t
            a = s / 100 if i == 99 else math.nan
        else:
            a = t * (1 / 100) + a * (1 - 1 / 100)
        a100[i] = store(a)
    ok = (out["atr14"] > 0) & (a100 > 0)
    x, y = np.where(ok, out["atr14"], 1.0), np.where(ok, a100, 1.0)
    out.update(atr100=a100, lvr=np.where(ok, np.log(x / y), math.nan), uBl=np.where(ok, np.sqrt(x * y), math.nan))
    return out


@contextlib.contextmanager
def stored_run():
    """SUT-R with PineTS's storage at every place where PineTS 0.13.1 rounds a number on the way to the rows of DEV-93 and DEV-97. The
    list of places comes from the package source and the script, and DEV-97 holds it with the places left out and why. A place
    that is missing here can only make a row FAIL: the re-run must give the script's value. Nothing else of SUT-R changes."""
    import numpy as np
    import sutr_calibration as cal
    import sutr_foundation as fnd
    import sutr_forecast as fc
    import sutr_ranking as rank
    import sutr_types as ty
    s3, s10, s11, s12 = fnd.S3, rank.S10, fc.S11, cal.S12
    clip = tuple(cal.P_DISP_CLAMP)

    class Sums(np.ndarray):                                    # array.set(j, get(j) +/- v) of M21's ring, acc and Q
        def __iadd__(self, v):
            self[...] = store_array(np.asarray(self) + np.asarray(v))
            return self

        def __isub__(self, v):
            self[...] = store_array(np.asarray(self) - np.asarray(v))
            return self

    class Block(cal.CalBlock):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            self.row = np.asarray(self.row).view(Sums)

    put = [(s3, "m02_series"), (s10, "f_pPrior"), (s10, "f_eta"), (cal, "_clamp"), (rank, "_clamp"), (cal, "CalBlock"),
           (cal, "_add_record"), (cal, "_remove_block"), (s12, "oe50_shifts"), (s12, "group_variance"), (s12, "deff_of"),
           (s12, "u_cs"), (s11, "quantile_sorted"), (s11, "median_abs_hazen"), (ty.QBuf, "push")]
    old = {(o, n): getattr(o, n) for o, n in put}

    def m02(high, low, close, *a, **k):                        # ta.tr, ta.atr, ta.rma return
        r = old[s3, "m02_series"](high, low, close, *a, **k)
        return {**{x: r[x] for x in r}, **m02_series(high, low, close, r["tr"], r["atr14"], r["atr200"])}

    def prior(d, lvr, research, h, *a, **k):                   # f_dt, f_etaLin, f_erfcLog, f_erfc, f_phi, f_p0, f_pPrior return
        return np.array([p_prior(float(v), float(lvr), bool(research), int(h), s10) for v in np.atleast_1d(np.asarray(d, dtype=float))])

    def eta(d, lvr, research, h, *a, **k):                     # f_logitDs returns; the Draw Score ring takes it
        return np.array([eta_star(float(v), float(lvr), bool(research), int(h), s10) for v in np.atleast_1d(np.asarray(d, dtype=float))])

    def clamp(f):                                              # f_pDisp returns
        return lambda x, lo, hi: store(f(x, lo, hi)) if (lo, hi) == clip else f(x, lo, hi)

    def add_record(st, *a, **k):                               # f_calAdd
        if not isinstance(st.acc, Sums):
            st.acc, st.Q = np.asarray(st.acc).view(Sums), np.asarray(st.Q).view(Sums)
        return old[cal, "_add_record"](st, *a, **k)

    def remove_block(st, blk):                                 # f_calDrop: bTerm holds the stored products
        if blk.terms is not None:
            blk.terms = store_array(blk.terms)
        return old[cal, "_remove_block"](st, blk)

    def shifts(n, k, e, *a, **kw):                             # f_calUpdate's raw.set, f_calPav's push
        raw = [store((float(b) - float(c)) / (s12.M_OE + float(m))) for m, b, c in zip(n, k, e)]
        pool = []
        for v, w in zip(raw, (s12.M_OE + float(m) for m in n)):
            pool.append((store(v), w, 1))
            while len(pool) > 1 and pool[-2][0] < pool[-1][0]:
                (v1, w1, c1), (v2, w2, c2) = pool[-2:]
                pool[-2:] = [(store((v1 * w1 + v2 * w2) / (w1 + w2)), w1 + w2, c1 + c2)]
        return np.array(raw), np.array([v for v, _, c in pool for _ in range(c)])

    def returns(key):                                          # f_calVar, f_calDeff, f_calU, f_hazen(3), f_medAbs return
        return lambda *a, **k: store(float(old[key](*a, **k)))

    new = {"m02_series": m02, "f_pPrior": prior, "f_eta": eta, "CalBlock": Block, "_add_record": add_record,
           "_remove_block": remove_block, "oe50_shifts": shifts, "push": lambda q, x: old[ty.QBuf, "push"](q, store(float(x)))}
    for o, n in put:
        setattr(o, n, clamp(old[o, n]) if n == "_clamp" else new.get(n) or returns((o, n)))
    try:
        yield
    finally:
        for o, n in put:
            setattr(o, n, old[o, n])


NEAR = 1e-10


def near_cmp(a, op: str, b) -> bool:
    """PineTS 0.13.1's math.__lt, __le, __gt, __ge, __eq, __neq on two numbers; na compares false."""
    a, b = float(a), float(b)
    if a != a or b != b:
        return False
    if abs(a - b) < NEAR:
        return op in ("<=", ">=", "==")
    return {"<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b, "==": False, "!=": True}[op]


@contextlib.contextmanager
def compare_run():
    """SUT-R's "raw" mode with PineTS's comparison helpers in its comparison functions. Only the raw mode changes. The few comparisons
    that a module writes out itself stay plain doubles, as in RAW_COMPARE; a pair of numbers less than 1e-10 apart there can only make a
    row FAIL."""
    import sys
    import numpy as np
    import sutr_calibration as cal
    import sutr_forecast as fc
    import sutr_foundation as fnd
    import sutr_htf as htf
    import sutr_liquidity as liq
    import sutr_ranking as rank
    import sutr_risk as risk
    import sutr_signal as sig
    import sutr_structure as st
    import sutr_volatility as vol

    def four(old):                                             # f(a, op, b, mode)
        def f(a, op, b, mode=getattr(old, "__defaults__", None) and old.__defaults__[-1]):
            return near_cmp(a, op, b) if mode == "raw" and a is not None and b is not None else old(a, op, b, mode)
        return f

    def arrays(a, op, b):                                      # sutr_htf._cmp_raw
        x, y = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
        with np.errstate(invalid="ignore"):
            r = {">": np.greater, ">=": np.greater_equal, "<": np.less, "<=": np.less_equal}[op](x, y)
            r = np.where(np.abs(x - y) < NEAR, op in ("<=", ">="), r)
        return r & ~np.isnan(x) & ~np.isnan(y)
    new = {f: four(f) for f in (cal._c9, fnd._cmp, liq._cmp, rank._cmp, risk._cmp, st._cmp, sig.pine_cmp)}
    new[htf._cmp_raw] = arrays
    new[fc._pos] = lambda x, mode, _o=fc._pos: near_cmp(x, ">", 0.0) if mode == "raw" else _o(x, mode)
    for f, op in ((fc._le, "<="), (fc._lt, "<")):
        new[f] = lambda a, b, mode, _o=f, _p=op: near_cmp(a, _p, b) if mode == "raw" else _o(a, b, mode)
    new[vol._gt] = lambda a, b, tv9, _o=vol._gt: _o(a, b, tv9) if tv9 else near_cmp(a, ">", b)
    new[vol._le] = lambda a, b, tv9, _o=vol._le: _o(a, b, tv9) if tv9 else near_cmp(a, "<=", b)
    put = [(m, n, f) for k, m in list(sys.modules.items()) if k.startswith("sutr_") for n, f in list(vars(m).items()) if callable(f) and type(f).__name__ == "function" and f in new]
    for m, n, f in put:
        setattr(m, n, new[f])
    try:
        yield
    finally:
        for m, n, f in put:
            setattr(m, n, f)


@contextlib.contextmanager
def m09_run():
    """M09's four places: the slot ring (array.set), the slot mean and dsRatio (:=), and the value ta.rma returns (its state stays unrounded).
    A place more than DEV-97 lists, for the rows that the volatility percentile feeds."""
    import sutr_volatility as vol
    read, update, step = vol.SlotTable.read, vol.SlotTable.update, vol.WilderRma.step

    def r(self, slot):
        n, m = read(self, slot)
        return n, store(m) if self.stat == "mean" else m

    def u(self, slot, key, x):
        k = self.commits
        update(self, slot, key, x)
        if self.commits != k and self.stat == "mean":
            for ring in self.rings.values():                   # the ring that took the value; the others hold stored numbers already
                ring[-1] = store(ring[-1])
    vol.SlotTable.read, vol.SlotTable.update, vol.WilderRma.step = r, u, lambda self, v: store(step(self, store(v)))
    try:
        yield
    finally:
        vol.SlotTable.read, vol.SlotTable.update, vol.WilderRma.step = read, update, step


@contextlib.contextmanager
def engine_run():
    """DEV-98: both named engine differences of PineTS 0.13.1, for a SUT-R run with RAW_COMPARE."""
    with stored_run(), m09_run(), compare_run():
        yield
