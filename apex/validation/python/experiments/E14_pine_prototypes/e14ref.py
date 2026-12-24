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


# ------------------------------------------------------------------------------------------------ P3
EDGES = [0.3, 0.75, 1.25, 1.75, 2.5, 3.5, 5.0, 6.0]
Z = 1.96


def bucket(d):
    if d is None or not math.isfinite(d) or d < EDGES[0] or d >= EDGES[-1]:
        return -1
    for i in range(7):
        if d < EDGES[i + 1]:
            return i
    return -1


def phi_as(x):
    """Abramowitz & Stegun 26.2.17, the same approximation as the Pine prototype."""
    ax = abs(x); t = 1.0 / (1.0 + 0.2316419 * ax)
    pdf = 0.3989422804014327 * math.exp(-0.5 * ax * ax)
    poly = t * (0.319381530 + t * (-0.356563782 + t * (1.781477937 + t * (-1.821255978 + t * 1.330274429))))
    up = 1.0 - pdf * poly
    return up if x >= 0 else 1.0 - up


def prior(d, h):
    return min(1.0, max(0.0, 2.0 * phi_as(-d / (0.625 * math.sqrt(h)))))


def wilson_hw(k, n):
    return Z * math.sqrt(k * (n - k) / n + Z * Z / 4.0) / (n + Z * Z) if n > 0 else None


def ref_p3(d, H=20, L=50, m=50, n_min=150, w_max=0.10, d_min=500):
    Hh, Ll, C = d["H"], d["L"], d["C"]; N = len(C)
    a = atr(Hh, Ll, C, 14)
    up = np.full(N, np.nan); dn = np.full(N, np.nan)
    for t in range(L, N):                                  # highest(high, L)[1]: bars t-L .. t-1
        up[t] = Hh[t - L:t].max(); dn[t] = Ll[t - L:t].min()
    pend = []                                              # [level, side, issued, bucket, p0]
    nB = [0] * 7; kB = [0] * 7; eB = [0.0] * 7
    seen = set(); distinct = 0; pmax = 0
    out = {k: [None] * N for k in ["n%d" % b for b in range(7)] + ["k%d" % b for b in range(7)] + ["e%d" % b for b in range(7)] +
           ["target bucket", "target d", "target p0", "target p_hat", "target wilson hw", "gate open", "distinct issue bars", "pending", "pending max"]}
    for t in range(N):
        ok = math.isfinite(a[t]) and a[t] > 0
        dUp = (up[t] - C[t]) / a[t] if ok and math.isfinite(up[t]) else None
        dDn = (C[t] - dn[t]) / a[t] if ok and math.isfinite(dn[t]) else None
        bU, bD = bucket(dUp), bucket(dDn)
        # 1) resolve, newest first (the same order as the Pine loop, so the float sums agree)
        for i in range(len(pend) - 1, -1, -1):
            lvl, side, iss, b, p0 = pend[i]
            hit = Hh[t] >= lvl if side == 1 else Ll[t] <= lvl
            if hit or t >= iss + H:
                nB[b] += 1; kB[b] += 1 if hit else 0; eB[b] += p0
                if iss not in seen:
                    seen.add(iss); distinct += 1
                del pend[i]
        seen.discard(t - H)
        # 2) issue
        if bU >= 0:
            pend.append([up[t], 1, t, bU, prior(dUp, H)])
        if bD >= 0:
            pend.append([dn[t], -1, t, bD, prior(dDn, H)])
        pmax = max(pmax, len(pend))
        # current target
        upFirst = bU >= 0 and (bD < 0 or dUp <= dDn)
        tB = bU if upFirst else bD
        tD = dUp if upFirst else (dDn if bD >= 0 else None)
        for b in range(7):
            out["n%d" % b][t] = nB[b]; out["k%d" % b][t] = kB[b]; out["e%d" % b][t] = eB[b]
        out["target bucket"][t] = tB
        out["distinct issue bars"][t] = distinct; out["pending"][t] = len(pend); out["pending max"][t] = pmax
        g = 0
        if tB >= 0:
            p0 = prior(tD, H); n_ = nB[tB]; k_ = kB[tB]; e_ = eB[tB]
            hw = wilson_hw(k_, n_)
            out["target d"][t] = tD; out["target p0"][t] = p0
            out["target p_hat"][t] = min(1.0, max(0.0, p0 + (k_ - e_) / (m + n_)))
            out["target wilson hw"][t] = hw
            g = 1 if (n_ >= n_min and hw is not None and hw <= w_max and distinct >= d_min) else 0
        out["gate open"][t] = g
    return out


# ------------------------------------------------------------------------------------------------ P4
def ref_p4(d, pr_len=500, atr_len=14, c_in=15, c_out=35, e_in=85, e_out=65, dwell=10, raw_lo=20, raw_hi=80):
    """State and raw state from E4's own classify() (imported, not re-implemented); the dwell counter and the switch
    count are re-derived here from the PREREG text because classify() does not return them."""
    sys.path.insert(0, os.path.join(HERE, "..", "E4_regime_calibration"))
    from e4lib import classify
    H, L, C = d["H"], d["L"], d["C"]; N = len(C)
    a = atr(H, L, C, atr_len)
    p = percentrank_guarded(a, pr_len, atr_len)
    st = classify(p, c_in, c_out, e_in, e_out, dwell, raw=False)
    raw = classify(p, raw_lo, raw_lo, raw_hi, raw_hi, 0, raw=True)
    # counter and switches, PREREG P4 text (independent of classify's internals)
    dw = [0] * N; sw = [0] * N; cur_dw = 0; n_sw = 0; prev = -1
    for t in range(N):
        if np.isfinite(p[t]):
            if prev == -1:
                cur_dw = 0
            elif st[t] != prev:
                cur_dw = 0; n_sw += 1
            else:
                cur_dw += 1
        dw[t] = cur_dw; sw[t] = n_sw; prev = st[t]
    return {"P4 pr": [None if not np.isfinite(v) else float(v) for v in p], "P4 state": [int(v) for v in st],
            "P4 raw": [int(v) for v in raw], "P4 dwell": dw, "P4 switches": sw}


# ------------------------------------------------------------------------------------------------ P5
def ref_p5(d, mode="BALANCED"):
    thr_n, thr_s, K = (0.5, 1.5, 1) if mode == "FAST" else (1.0, 2.0, 3)
    H, L, C = d["H"], d["L"], d["C"]; N = len(C)
    e = ema(C, 20); a = atr(H, L, C, 14)
    out = {k: [None] * N for k in ["P5 score", "P5 raw", "P5 run", "P5 state", "P5 changed", "P5 transitions"]}
    r_prev = None; run = 0; P = 0; ntr = 0
    for t in range(N):
        s = (C[t] - e[t]) / a[t] if (np.isfinite(e[t]) and np.isfinite(a[t]) and a[t] > 0) else None
        if s is None:
            r = 0
        else:
            r = 2 if s >= thr_s else (1 if s >= thr_n else (-2 if s <= -thr_s else (-1 if s <= -thr_n else 0)))
        run = 1 if (r_prev is None or r != r_prev) else run + 1
        r_prev = r
        chg = 0
        if run >= K and r != P:
            P = r; chg = 1; ntr += 1
        out["P5 score"][t] = s; out["P5 raw"][t] = r; out["P5 run"][t] = run; out["P5 state"][t] = P
        out["P5 changed"][t] = chg; out["P5 transitions"][t] = ntr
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
