"""e14_stats.py: the reported (not pass/fail) statistics for P2 and P3, computed from the PineTS runs.

    python e14_stats.py        writes out/p2_stats.json and out/p3_stats.json and prints a summary

P2: out-of-sample coverage of [q10, q90] per horizon, Wilson 95% CI with the naive n and with n_eff = n / h
    (overlapping h-bar errors), split by the gate in force at the origin bar.
P3: per-bucket touch rate K/n with Wilson 95% CIs (naive n and n_eff = n / H), against the mean prior of the resolved
    probes (E/n) and the prior at the bucket midpoint; the share of bars with the probability gate open.
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
Z = 1.96


def wilson(k, n, z=Z):
    if n <= 0:
        return [None, None, None]
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    hw = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [p, c - hw, c + hw]


def p2():
    d = json.load(open(os.path.join(OUT, "p2_nq60_verify.json"))); P = d["plots"]
    res = {"run": "out/p2_nq60_verify.json", "script_sha256": d["meta"]["script_sha256"], "horizons": {}}
    for tag, h in (("h1", 10), ("h2", 30), ("h3", 60)):
        ins, tot = P[tag + " inside"][-1], P[tag + " total"][-1]
        p, lo, hi = wilson(ins, tot)
        ne = tot / h; k_e = ins / h
        _, lo_e, hi_e = wilson(k_e, ne)
        # coverage by the gate at the origin bar: rebuild per-bar increments
        by_gate = {1: [0, 0], 2: [0, 0]}
        for t in range(1, len(P[tag + " total"])):
            dt = (P[tag + " total"][t] or 0) - (P[tag + " total"][t - 1] or 0)
            if dt:
                g = P[tag + " gate"][t - h]
                by_gate[g][1] += dt
                by_gate[g][0] += (P[tag + " inside"][t] or 0) - (P[tag + " inside"][t - 1] or 0)
        gates = [v for v in P[tag + " gate"] if v is not None]
        bd = [v for v in P[tag + " builtin diff"] if v is not None]
        res["horizons"][tag] = {
            "h": h, "scored": tot, "inside": ins, "coverage": p, "wilson95_naive": [lo, hi], "n_eff": ne, "wilson95_n_eff": [lo_e, hi_e],
            "coverage_by_origin_gate": {str(g): {"n": v[1], "coverage": v[0] / v[1] if v[1] else None, "wilson95": wilson(v[0], v[1])[1:]} for g, v in by_gate.items()},
            "bars_by_gate": {str(g): gates.count(g) for g in (0, 1, 2)},
            "final_buffer_n": P[tag + " n"][-1], "builtin_max_abs_diff": max(bd) if bd else None, "builtin_bars_compared": len(bd),
        }
    return res


EDGES = [0.3, 0.75, 1.25, 1.75, 2.5, 3.5, 5.0, 6.0]


def phi(x):
    return 0.5 * math.erfc(-x / math.sqrt(2))


def p3(H=20):
    d = json.load(open(os.path.join(OUT, "p3_nq60.json"))); P = d["plots"]
    N = len(P["n0"])
    rows = []
    for b in range(7):
        n, k, e = P["n%d" % b][-1], P["k%d" % b][-1], P["e%d" % b][-1]
        mid = 0.5 * (EDGES[b] + EDGES[b + 1])
        p, lo, hi = wilson(k, n)
        _, lo_e, hi_e = wilson(k / H, n / H)
        rows.append({"bucket": b, "d_range_atr": [EDGES[b], EDGES[b + 1]], "n": n, "touched": k, "rate": p, "wilson95_naive": [lo, hi],
                     "n_eff": n / H, "wilson95_n_eff": [lo_e, hi_e], "mean_prior_resolved": e / n if n else None,
                     "prior_at_midpoint": 2 * phi(-mid / (0.625 * math.sqrt(H))), "rate_minus_mean_prior": (p - e / n) if n else None})
    gate = [v for v in P["gate open"] if v is not None]
    tb = [v for v in P["target bucket"] if v is not None]
    # sensitivity: the same gate with the Wilson half-width computed on n_eff = n / H (probes from consecutive bars overlap)
    def hw(k, n):
        return Z * math.sqrt(k * (n - k) / n + Z * Z / 4) / (n + Z * Z) if n > 0 else None
    open_eff = 0
    for t in range(N):
        b = P["target bucket"][t]
        if b is None or b < 0:
            continue
        n, k = P["n%d" % b][t], P["k%d" % b][t]
        h_e = hw(k / H, n / H)
        if n >= 150 and h_e is not None and h_e <= 0.10 and P["distinct issue bars"][t] >= 500:
            open_eff += 1
    sens = {"rule": "Wilson half-width on (K/H, n/H); N_min, W and D_min unchanged", "bars_gate_open_n_eff": open_eff, "share_gate_open_n_eff": open_eff / N}
    return {"gate_sensitivity_n_eff": sens,"run": "out/p3_nq60.json", "script_sha256": d["meta"]["script_sha256"], "H": H, "buckets": rows,
            "bars": N, "bars_gate_open": sum(1 for v in gate if v == 1), "share_gate_open": sum(1 for v in gate if v == 1) / N,
            "bars_with_target": sum(1 for v in tb if v >= 0), "pending_max": P["pending max"][-1], "pending_bound": 2 * (H + 1),
            "distinct_issue_bars": P["distinct issue bars"][-1],
            "first_gate_open_bar": next((i for i, v in enumerate(P["gate open"]) if v == 1), None)}


if __name__ == "__main__":
    a = p2(); json.dump(a, open(os.path.join(OUT, "p2_stats.json"), "w"), indent=1)
    for tag, v in a["horizons"].items():
        print("P2 %s h=%d coverage %.3f [%.3f, %.3f] n=%d | n_eff %.0f CI [%.3f, %.3f] | builtin max |diff| %s over %d bars | by gate %s" % (
            tag, v["h"], v["coverage"], *v["wilson95_naive"], v["scored"], v["n_eff"], *v["wilson95_n_eff"], v["builtin_max_abs_diff"], v["builtin_bars_compared"],
            {g: (x["n"], None if x["coverage"] is None else round(x["coverage"], 3)) for g, x in v["coverage_by_origin_gate"].items()}))
    b = p3(); json.dump(b, open(os.path.join(OUT, "p3_stats.json"), "w"), indent=1)
    for r in b["buckets"]:
        print("P3 bucket %d [%.2f, %.2f) n=%d rate %.3f [%.3f, %.3f] (n_eff %.0f: [%.3f, %.3f]) mean prior %.3f midpoint prior %.3f" % (
            r["bucket"], *r["d_range_atr"], r["n"], r["rate"], *r["wilson95_naive"], r["n_eff"], *r["wilson95_n_eff"], r["mean_prior_resolved"], r["prior_at_midpoint"]))
    print("P3 n_eff gate sensitivity: %s" % json.dumps(b["gate_sensitivity_n_eff"]))
    print("P3 gate open on %d/%d bars (%.1f%%), first at bar %s; pending max %d (bound %d); distinct issue bars %d" % (
        b["bars_gate_open"], b["bars"], 100 * b["share_gate_open"], b["first_gate_open_bar"], b["pending_max"], b["pending_bound"], b["distinct_issue_bars"]))
