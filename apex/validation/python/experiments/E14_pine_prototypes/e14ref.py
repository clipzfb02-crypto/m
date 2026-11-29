"""e14ref.py: independent Python references for the E14 Pine prototypes P2-P5.

Written from PREREG.md, not from the Pine code. Each function returns per-bar arrays named like the prototype's plots, so
e14compare.py can compare them bar by bar with a PineTS run.

    python e14ref.py p2|p3|p4|p5 PINETS_RUN.json [--inputs JSON]   prints the parity report and writes out/<p>_parity.json
"""
import bisect
import collections
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SP = os.environ.get("SP", "/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad")
NQ60 = os.path.join(SP, "brief/study/amt_data/cme/NQ/NQ_1h_20250321_20260415.csv")


def load_csv(path):
    rows = [l.strip().split(",") for l in open(path).read().strip().split("\n")[1:]]
    a = np.array([[float(x) for x in r[1:5]] for r in rows])
    return {"t": [r[0] for r in rows], "O": a[:, 0], "H": a[:, 1], "L": a[:, 2], "C": a[:, 3]}


# ------------------------------------------------------------------------------------------------ common indicators
def atr(H, L, C, n=14):
    """TradingView ta.atr: RMA of the true range, seeded by the SMA of the first n TRs; TR of bar 0 = H - L."""
    N = len(C); tr = np.empty(N)
    tr[0] = H[0] - L[0]
    for i in range(1, N):
        tr[i] = max(H[i] - L[i], abs(H[i] - C[i - 1]), abs(L[i] - C[i - 1]))
    out = np.full(N, np.nan)
    if N >= n:
        out[n - 1] = tr[:n].mean()
        for i in range(n, N):
            out[i] = (out[i - 1] * (n - 1) + tr[i]) / n
    return out


def percentrank_guarded(x, length=500, atr_len=14):
    """ta.percentrank (% of the previous `length` values <= current), valid only for bar_index >= length + atr_len - 1
    (PREREG Addendum A), when the whole window is free of na."""
    N = len(x); out = np.full(N, np.nan)
    for t in range(length + atr_len - 1, N):
        w = x[t - length:t]
        out[t] = 100.0 * np.count_nonzero(w <= x[t]) / length
    return out


def ema(x, n):
    """TradingView ta.ema: alpha = 2/(n+1), seeded with the SMA of the first n values."""
    N = len(x); out = np.full(N, np.nan); a = 2.0 / (n + 1)
    if N >= n:
        out[n - 1] = x[:n].mean()
        for i in range(n, N):
            out[i] = a * x[i] + (1 - a) * out[i - 1]
    return out


def hazen(sorted_vals, p):
    n = len(sorted_vals)
    if n == 0:
        return np.nan
    k = p * n / 100.0 - 0.5
    if k <= 0:
        return sorted_vals[0]
    if k >= n - 1:
        return sorted_vals[n - 1]
    i = math.floor(k); f = k - i
    return sorted_vals[i] if f == 0 else sorted_vals[i] * (1 - f) + sorted_vals[i + 1] * f


# ------------------------------------------------------------------------------------------------ P2
def ref_p2(d, h_list=(10, 30, 60), c=33, pooled=False):
    H, L, C = d["H"], d["L"], d["C"]; N = len(C)
    a = atr(H, L, C, 14)
    pr = percentrank_guarded(a / C, 500, 14)
    g = np.full(N, -1, dtype=int)                     # -1 = na
    for t in range(N):
        if pooled:
            g[t] = 0
        elif np.isfinite(pr[t]):
            g[t] = 0 if pr[t] < 100.0 / 3 else (1 if pr[t] < 200.0 / 3 else 2)
    out = {"tercile": [None if v < 0 else int(v) for v in g]}
    for j, h in enumerate(h_list):
        tag = "h%d" % (j + 1)
        W = c * h
        rings = [collections.deque() for _ in range(3)]
        sorts = [[] for _ in range(3)]
        q10 = [None] * N; q50 = [None] * N; q90 = [None] * N; nn = [0] * N; gate = [0] * N; ins = [0] * N; tot = [0] * N
        inside = total = 0
        for t in range(N):
            if t >= h and np.isfinite(a[t - h]) and a[t - h] > 0 and g[t - h] >= 0:
                z = (C[t] - C[t - h]) / a[t - h]
                go = g[t - h]
                if gate[t - h] >= 1 and q10[t - h] is not None and q90[t - h] is not None:
                    total += 1
                    inside += 1 if (q10[t - h] <= z <= q90[t - h]) else 0
                r, s = rings[go], sorts[go]
                if len(r) == W:
                    old = r.popleft()
                    del s[bisect.bisect_left(s, old)]
                r.append(z)
                bisect.insort_left(s, z)
            if g[t] >= 0:
                s = sorts[g[t]]
                nn[t] = len(s)
                if len(s):
                    q10[t], q50[t], q90[t] = hazen(s, 10), hazen(s, 50), hazen(s, 90)
                ne = len(s) / h
                gate[t] = 2 if ne >= 25 else (1 if ne >= 10 else 0)
            ins[t] = inside; tot[t] = total
        out.update({tag + " q10": q10, tag + " q50": q50, tag + " q90": q90, tag + " n": nn, tag + " gate": gate,
                    tag + " inside": ins, tag + " total": tot})
    out["h3 q10"], out["h3 q50"], out["h3 q90"] = out.pop("h3 q10"), out.pop("h3 q50"), out.pop("h3 q90")
    return out


# ------------------------------------------------------------------------------------------------ comparison
def compare(ref, pine, tol=1e-9, skip=()):
    rep = {}
    for k, rv in ref.items():
        if k in skip:
            continue
        pv = pine["plots"].get(k)
        if pv is None:
            rep[k] = {"error": "missing in PineTS run"}; continue
        bad = 0; first = None
        for i, (x, y) in enumerate(zip(rv, pv)):
            xna = x is None or (isinstance(x, float) and not math.isfinite(x))
            yna = y is None
            ok = (xna and yna) or (not xna and not yna and abs(float(x) - float(y)) <= tol * max(1.0, abs(float(x)), abs(float(y))))
            if not ok:
                bad += 1
                if first is None:
                    first = {"bar": i, "time": pine["times"][i], "ref": None if xna else float(x), "pinets": y}
        rep[k] = {"compared": len(rv), "mismatches": bad, "first": first}
    return rep


def main():
    which, run_json = sys.argv[1], sys.argv[2]
    inputs = {}
    if "--inputs" in sys.argv:
        inputs = json.loads(sys.argv[sys.argv.index("--inputs") + 1])
    pine = json.load(open(run_json))
    d = load_csv(NQ60)
    assert len(d["C"]) == len(pine["times"]), "bar count differs between the CSV and the PineTS run"
    if which == "p2":
        ref = ref_p2(d, pooled=inputs.get("pooled", False))
    elif which == "p3":
        ref = ref_p3(d, H=inputs.get("H", 20))
    elif which == "p4":
        ref = ref_p4(d)
    elif which == "p5":
        ref = ref_p5(d, mode=inputs.get("mode", "BALANCED"))
    else:
        raise SystemExit("unknown prototype " + which)
    rep = compare(ref, pine)
    total_bad = sum(v.get("mismatches", 1) for v in rep.values())
    for k, v in rep.items():
        print("  %-22s %s" % (k, v.get("error") or ("%d/%d mismatches%s" % (v["mismatches"], v["compared"], "" if not v["first"] else " first " + json.dumps(v["first"])))))
    verdict = "PASS" if total_bad == 0 and all("error" not in v for v in rep.values()) else "FAIL"
    print("%s parity vs %s: %s (%d series)" % (which.upper(), os.path.basename(run_json), verdict, len(rep)))
    json.dump({"run": run_json, "inputs": inputs, "series": rep, "verdict": verdict}, open(os.path.join(HERE, "out", "%s_parity%s.json" % (which, inputs.get("tag", ""))), "w"), indent=1)


if __name__ == "__main__":
    main()
