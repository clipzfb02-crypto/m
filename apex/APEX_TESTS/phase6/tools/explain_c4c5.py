#!/usr/bin/env python3
"""Two causes of FAILs in the stress checks that VALIDATION_PLAN DEV-102 d (with DEV-103) names before the real run: does a FAIL have one of them?

  $PY -I explain_c4c5.py --results <run>/stress_results --tag apex [--manifest .../out/manifest.json] [--h 60]

check_stress.py is not changed and its FAIL stays a FAIL. This tool only says whether the FAIL has the cause named in DEV-102:

  C4 d  "target beyond 50 ATR": the check's ATR is a 14-bar mean, one tick after 14 bars without a range. Named cause: on every
        flagged bar that mean is below half of the script's ATR (Wilder), and |target - close| <= 6.6 of the script's ATR,
        the band in which a shown target is kept (ARCH R-142).
  C5    "projection out of bounds": the check lets the 80% range leave the last 500 bars' range by 10 ATR at most. Named
        cause: every flagged end is what an 80% range must show (MATH F-19, F-37, F-38):
        of the last 33 H completed H-bar moves (in the script's ATR) that began in the same volatility third, 10% went that
        far or farther. The count is made here from the candles and the script's ATR; the bound is the quantile rule's own
        (m >= 0.1 n - 0.5), nothing is fitted. With fewer than 10 H moves in the third, all thirds count (status U0).
        A drawing out of bounds (DEV-103) has a named cause only in two forms: a point of the drawn 80% range itself, whose
        ends at x0 + H are the last bar's two exported range values and which lies between the close and one of them (the
        end then has to pass the count above); or a line, box or label exactly at a high or low that a candle of the file
        printed (an old level, older than the 500 bars that the check looks at).

Exit 0: every C4 or C5 FAIL of the tag has its named cause. 1: one has not (a finding). 2: nothing to read.
"""
import argparse
import bisect
import gzip
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STRESS = os.path.normpath(os.path.join(HERE, "..", "..", "..", "validation", "stress"))
sys.path.insert(0, STRESS)
import check_stress as C  # noqa: E402

ATR = ("t5 atr14", "_p ATR14")
TARGET = ("t5 T price", "_p dol price")
LO, HI = "Range q10 at H [L2]", "Range q90 at H [L2]"
KEEP, EPS = 6.6, 1e-6


def pick(P, names):
    return next((P[n] for n in names if n in P), None)


def c4(v, P, c, tick):
    if v.get("a_integrity") or v.get("b_wrong_side") or v.get("c_touched_still_active"):
        return False, "another clause of C4 fails too"
    a, A, T = C.atr14_series(c, tick), pick(P, ATR), pick(P, TARGET)
    if A is None or T is None:
        return False, "the run does not carry the script's ATR or the target"
    bad, far, n = [], 0.0, 0
    for i, r in enumerate(c):
        t, s = C.num(T[i]), C.num(A[i])
        if t is None or abs(t - r["close"]) <= 50 * a[i]:
            continue
        n += 1
        if s is None or a[i] >= s / 2 or abs(t - r["close"]) > KEEP * s + 1e-6:
            bad.append(i)
        else:
            far = max(far, abs(t - r["close"]) / s)
    if n != v.get("d_beyond_50atr"):
        return False, f"{n} bars recomputed, the check has {v.get('d_beyond_50atr')}"
    return (not bad and n > 0), f"{n} bars beyond 50 of the check's ATR; at most {far:.2f} of the script's ATR; without the cause: {C.runs_text(bad)}"


def drawn(v, P, D, c, tick, h):
    """DEV-103: (no drawing out of bounds is without a named cause, text)."""
    a = C.atr14_series(c, tick)[-1]
    lo, hi, last = min(r["low"] for r in c[-500:]) - 10 * a, max(r["high"] for r in c[-500:]) + 10 * a, len(c) - 1
    ends, C0 = [C.num((P.get(k) or [None])[-1]) for k in (LO, HI)], c[-1]["close"]
    at = lambda y, z: abs(y - z) <= 1e-9 * max(abs(y), abs(z))                                                  # noqa: E731
    printed = sorted({x for r in c for x in (r["high"], r["low"])})
    cone, level, bad = 0, 0, []
    ys = [(o, "line", o.get(k)) for o in D.get("lines") or [] for k in ("y1", "y2")] + [(o, "box", o.get(k)) for o in D.get("boxes") or [] for k in ("top", "bottom")]
    ys += [(o, "label", o.get("y")) for o in D.get("labels") or [] if o.get("yloc") in (None, "pr", "price")]
    ys += [(o, "polyline", q.get("price")) for o in D.get("polylines") or [] for q in o.get("points") or []]
    for o, kind, y in ys:
        y = C.num(y)
        if y is None or lo <= y <= hi:
            continue
        if kind == "polyline":
            e = [C.num(q.get("price")) for q in o["points"] if q.get("index") == last + h]
            is_cone = None not in ends and len(e) == 2 and at(max(e), ends[1]) and at(min(e), ends[0])
            if is_cone and (min(C0, ends[0]) <= y <= max(C0, ends[1]) or at(y, ends[0]) or at(y, ends[1])):
                cone += 1
                continue
        elif any(at(y, z) for z in printed[max(0, bisect.bisect_left(printed, y) - 1): bisect.bisect_left(printed, y) + 1]):
            level += 1
            continue
        bad.append(f"{kind} y={y}")
    if cone + level + len(bad) != (v.get("out_of_bounds") or 0):
        return False, f"{cone + level + len(bad)} drawn values recomputed, the check has {v.get('out_of_bounds')}"
    return not bad, f"drawn: {cone} points of the drawn range, {level} at a printed high or low, without a cause: {bad[:3]}"


def c5(v, P, c, tick, h, D=None):
    if v.get("nonfinite") or v.get("over_cap"):
        return False, "a drawing without a value or over a cap"
    good, also = drawn(v, P, D or {}, c, tick, h)
    if not good:
        return False, also
    a, A, ends = C.atr14_series(c, tick), pick(P, ATR), (P.get(LO), P.get(HI))
    if A is None or None in ends:
        return False, "the run does not carry the range or the script's ATR"
    psi = [C.num(A[i]) / r["close"] if C.num(A[i]) and r["close"] > 0 else None for i, r in enumerate(c)]
    third = []
    for i, x in enumerate(psi):
        w = psi[i - 500: i] if i >= 500 else []
        third.append(None if x is None or not w or None in w else min(2, int(sum(1 for y in w if y <= x) / 5 / 33.33 + 1e-12) if x else 0))
    rings, bad, n, least = ([], [], []), set(), 0, 1.0
    for i, r in enumerate(c):
        if i >= h and third[i - h] is not None:
            q = rings[third[i - h]]
            q.append((r["close"] - c[i - h]["close"]) / C.num(A[i - h]))
            del q[:-33 * h]
        w, s = c[max(0, i - 499): i + 1], C.num(A[i])
        b0, b1 = min(x["low"] for x in w) - 10 * a[i], max(x["high"] for x in w) + 10 * a[i]
        for k, x in enumerate(ends):
            v0 = C.num(x[i])
            if v0 is None or b0 <= v0 <= b1:
                continue
            n += 1
            if not s or third[i] is None:
                bad.add(i)
                continue
            z = (v0 - r["close"]) / s
            q = rings[third[i]] if len(rings[third[i]]) >= 10 * h else [y for g in rings for y in g]
            m = sum(1 for y in q if (y <= z + EPS if k == 0 else y >= z - EPS))
            least = min(least, m / len(q) if q else 0.0)
            if m < 0.1 * len(q) - 0.5 or not q:
                bad.add(i)
    if n != (v.get("projection_out_of_bounds") or 0):
        return False, f"{n} values recomputed, the check has {v.get('projection_out_of_bounds')}"
    if not n:
        return bool(v.get("out_of_bounds")), "no range value out of bounds; " + also
    return not bad, (f"{n} values out of bounds; at least {least:.1%} of the earlier {h}-bar moves of the same kind went that far or farther; "
                                 f"without the cause: {C.runs_text(sorted(bad))}" + ("; " + also if v.get("out_of_bounds") else ""))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--manifest", default=os.path.join(STRESS, "out", "manifest.json"))
    ap.add_argument("--h", type=int, default=60)
    a = ap.parse_args(argv)
    d = os.path.join(a.results, a.tag)
    try:
        with open(os.path.join(d, "summary.json"), encoding="utf-8") as f:
            res = json.load(f)["results"]
        with open(a.manifest, encoding="utf-8") as f:
            sc = {x["id"]: x for x in json.load(f)["scenarios"]}
    except (OSError, KeyError, ValueError) as ex:
        print("nothing to read:", ex)
        return 2
    seen, ok = 0, True
    for sid, chk in res.items():
        names = [k for k in ("C4_target_side", "C5_bounds") if (chk.get(k) or {}).get("status") == C.FAIL]
        if not names:
            continue
        p = os.path.join(d, sid + ".json")
        with (open(p, encoding="utf-8") if os.path.isfile(p) else gzip.open(p + ".gz", "rt", encoding="utf-8")) as f:
            r = json.load(f)
        with open(os.path.join(os.path.dirname(a.manifest), sc[sid]["files"]["json"]), encoding="utf-8") as f:
            c = json.load(f)
        P, tick = r["full"]["plots"], C.num(r.get("mintick")) or C.num(sc[sid].get("tick"))
        for k in names:
            seen += 1
            good, why = c4(chk[k], P, c, tick) if k[1] == "4" else c5(chk[k], P, c, tick, a.h, r["full"].get("drawings"))
            ok &= good
            print(f"{a.tag} {sid} {k}: FAIL, {'the cause named in DEV-102 or DEV-103' if good else 'NOT EXPLAINED'}: {why}")
    print(f"{a.tag}: {seen} FAIL(s) of C4 and C5")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
