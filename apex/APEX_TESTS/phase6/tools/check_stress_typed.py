#!/usr/bin/env python3
"""check_stress.py with type-appropriate bounds in clause (b) of C2 (VALIDATION_PLAN DEV-79).

validation/stress/check_stress.py is used unchanged for everything else: this file only replaces its `c2_defined`.
Clause (b) there rejects "Inf or |v| > 1e12". A millisecond time (about 1.8e12) and a packed identity (up to 2^53) are
above that bound by nature. The contract names them, title by title, in three lists; every other plot keeps the 1e12 bound.

  time_fields       a time in ms: finite, an integer, not after the close of its own bar, not earlier than the first chart
                    bar minus 31 days (a day, week or month bucket may open before the file starts)
  id_fields         f_calKey: (keyTk*16 + kind)*4e7 + floor(formT/60000): finite, an integer, |v| < 2^53 (above that two
                    keys can share one number), a kind the engine has, its time inside the time bound, |price| <= 1e12
  quote_id_fields   f_t5sq: ((src*16 + kind)*64 + st)*1e9 + round(price/mintick): finite, an integer, 0 <= v < 2^53 (below
                    zero only for a negative price), src, kind and st the engine has

Where a run also exports the parts of an identity ("t5 T hid" next to "t5 T kind / keyTk / formT"), the identity must be
the pack of its parts on every bar. Na is no violation here, as in clause (b). Same command line as check_stress.py.
"""
from __future__ import annotations

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STRESS = os.path.normpath(os.path.join(HERE, "..", "..", "..", "validation", "stress"))
sys.path.insert(0, STRESS)
import check_stress as C  # noqa: E402

LEAD_MS = 31 * 86_400_000
MAX_SAFE = 2 ** 53
MIN_MS = 60_000
KEY_T = 40_000_000                                  # f_calKey's minute field
KINDS = frozenset((0, 1, 2, 3, 4, 5, 8, 9, 10))     # KD_BSL ... KD_GAP
N_SRC, N_ST = 14, 15                                # SRC_SWING ... SRC_IMB; ST_NONE ... ST_EXPIRED
PX = 10 ** 9                                        # f_t5sq's price field
_plain_c2 = C.c2_defined


def _bad_int(v):
    """None for a usable integer, else the reason."""
    if isinstance(v, (str, bool)) or not isinstance(v, (int, float)) or not math.isfinite(v):
        return "not a finite number"
    if v != int(v):
        return "not an integer"
    return None


def bar_ms(times):
    d = [b - a for a, b in zip(times, times[1:]) if b > a]
    return min(d) if d else 0


def why_time(v, first, close):
    r = _bad_int(v)
    if r:
        return r
    if v > close:
        return "after its bar's close"
    return "before the data" if v < first - LEAD_MS else None


def why_id(v, first, close, tick):
    r = _bad_int(v)
    if r:
        return r
    if abs(v) >= MAX_SAFE:
        return "|v| >= 2^53"
    rest, minute = divmod(int(v), KEY_T)
    key, kind = divmod(rest, 16)
    if kind not in KINDS:
        return f"kind {kind}"
    r = why_time(minute * MIN_MS, first - MIN_MS, close)         # the pack floors to the minute
    if r:
        return "its time is " + r
    return "|price| > 1e12" if tick and abs(key * tick) > 1e12 else None


def why_quote(v, neg):
    r = _bad_int(v)
    if r:
        return r
    if abs(v) >= MAX_SAFE:
        return "|v| >= 2^53"
    head, px = divmod(int(v) + (PX // 2 if neg else 0), PX)      # a negative price needs the centred digit
    if head < 0:
        return "below zero"
    rest, st = divmod(head, 64)
    src, kind = divmod(rest, 16)
    if st >= N_ST or kind not in KINDS or src >= N_SRC:
        return f"src {src} kind {kind} st {st}"
    return None


def _parts_id(P, title):
    b = title[:-len(" hid")] if title.endswith(" hid") else None
    c = [P.get(f"{b} {k}") for k in ("keyTk", "kind", "formT")] if b else [None]
    if any(x is None for x in c):
        return None

    def f(i):
        v = [C.num(x[i]) for x in c]
        return None if None in v else (v[0] * 16 + v[1]) * KEY_T + math.floor(v[2] / MIN_MS)
    return f


def _parts_quote(P, title, tick):
    b = title[:-len(" q")] if title.endswith(" q") else None
    c = [P.get(f"{b} {k}") for k in ("src", "kind", "st", "price")] if b and tick else [None]
    if any(x is None for x in c):
        return None

    def f(i):
        v = [C.num(x[i]) for x in c]
        return None if None in v else ((v[0] * 16 + v[1]) * 64 + v[2]) * PX + math.floor(v[3] / tick + 0.5)
    return f


def c2_defined(res, sc, con):
    out = _plain_c2(res, sc, con)
    P, T = res["full"]["plots"], res["full"]["times"]
    typed = [(k, t) for k in ("time_fields", "id_fields", "quote_id_fields") for t in con.get(k) or []]
    names = [t for _, t in typed]
    if len(names) != len(set(names)):
        raise ValueError("the contract gives a plot two types")
    if not typed or not T:
        return out
    tick = C.num(res.get("mintick")) or C.num(sc.get("tick"))
    tf, first = bar_ms(T), T[0]
    neg = any(C.num(v) is not None and C.num(v) < 0 for t in P if t.endswith(" price") for v in P[t])
    n = 0
    for kind, t in typed:
        if t not in P:
            continue
        n += 1
        out["violations"].pop(f"b:{t}", None)
        parts = _parts_id(P, t) if kind == "id_fields" else _parts_quote(P, t, tick) if kind == "quote_id_fields" else None
        bad = {}
        for i, v in enumerate(P[t]):
            if v is None or (isinstance(v, float) and math.isnan(v)):
                if parts and parts(i) is not None:
                    bad.setdefault("na beside its parts", []).append(i)
                continue
            close = T[i] + tf
            r = (why_time(v, first, close) if kind == "time_fields" else
                 why_id(v, first, close, tick) if kind == "id_fields" else why_quote(v, neg))
            if not r and parts and parts(i) != v:
                r = "not the pack of its parts"
            if r:
                bad.setdefault(r, []).append(i)
        if bad:
            out["violations"][f"b:{t}"] = f"typed ({kind}): " + "; ".join(f"{len(ix)} bars {r}: {C.runs_text(ix)}" for r, ix in bad.items())
    out["typed_checked"] = n
    out["status"] = C.FAIL if out["violations"] else C.PASS
    return out


C.c2_defined = c2_defined

if __name__ == "__main__":
    C.main()
