#!/usr/bin/env python3
"""e13_baseline_analysis.py: root-cause breakdowns for the DOL v2 "before" picture (E13). Reads the raw PineTS
results and summary of a tag; prints the tables used in apex/research/experiments/E13_stress_suite.md.
Exploratory (not a pre-registered check): it only explains failures the pre-registered checks already found.

Usage: python3 e13_baseline_analysis.py [--tag baseline_v2] [--control-tag baseline_v2_calc20k]
"""
import argparse
import json
import os
import re
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
LEVEL_RE = re.compile(r"^(?P<kind>[^:]+):.*?@\s*(?P<px>-?[0-9][0-9.,]*)")


def same(a, b):
    if a is None and b is None:
        return True
    if a is None or b is None or isinstance(a, str) or isinstance(b, str):
        return a == b
    return abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="baseline_v2")
    ap.add_argument("--control-tag", default="baseline_v2_calc20k")
    a = ap.parse_args()
    rdir = os.path.join(HERE, "out", "results", a.tag)
    man = json.load(open(os.path.join(HERE, "out", "manifest.json")))
    summ = json.load(open(os.path.join(rdir, "summary.json")))["results"]

    print("## Re-announcements of the same level within 10 bars (C3b), by cause")
    print("| Scenario | new-target alerts | re-announced, same object (A->B->A) | re-announced, another object at the same price | sweep re-alerts | 'PoT 0%' announcements |")
    print("|---|---:|---:|---:|---:|---:|")
    tot = defaultdict(int)
    for sc in man["scenarios"]:
        p = os.path.join(rdir, sc["id"] + ".json")
        if not os.path.exists(p):
            continue
        r = json.load(open(p))
        if not r.get("full", {}).get("ok"):
            continue
        F = r["full"]
        ids = F["plots"].get("_p id")
        lev = defaultdict(list)
        for al in F["alerts"]:
            if al["type"] != "alert":
                continue
            m = LEVEL_RE.match(al["message"])
            if m:
                lev[(m.group("kind").strip(), m.group("px"))].append(al["bar"])
        same_o = other_o = sweep = 0
        for (k, px), bars in lev.items():
            bars = sorted(bars)
            for x, y in zip(bars, bars[1:]):
                if 1 <= y - x <= 10:
                    if "new target" in k:
                        if ids and ids[x] is not None and ids[x] == ids[y]:
                            same_o += 1
                        else:
                            other_o += 1
                    else:
                        sweep += 1
        nt = sum(1 for al in F["alerts"] if al["type"] == "alert" and "new target" in al["message"])
        p0 = sum(1 for al in F["alerts"] if al["type"] == "alert" and "new target" in al["message"] and "PoT 0%" in al["message"])
        for k, v in (("nt", nt), ("same", same_o), ("other", other_o), ("sweep", sweep), ("p0", p0)):
            tot[k] += v
        print(f"| {sc['id']} | {nt} | {same_o} | {other_o} | {sweep} | {p0} |")
    print(f"| **total** | {tot['nt']} | {tot['same']} | {tot['other']} | {tot['sweep']} | {tot['p0']} |")

    print("\n## Alert storms (C3c): (type,id) firing on >= 4 of 5 consecutive bars, alert() calls only")
    st = defaultdict(lambda: [0, 0])
    for sid, chk in summ.items():
        for s in chk.get("C3_alerts", {}).get("storm_alerts", []) or []:
            if s["alert"].startswith("alert:"):
                key = re.sub(r"[:@].*", "", s["sample"]).strip()
                st[key][0] += 1
                st[key][1] += s["windows"]
    print("| Alert | scenarios with a storm | storm windows (total) |")
    print("|---|---:|---:|")
    for k, (ns, nw) in sorted(st.items(), key=lambda kv: -kv[1][1]):
        print(f"| {k} | {ns} | {nw} |")

    print("\n## Repaint (C6) on series longer than the 5,000-bar calculation window, and the calcBars=20000 control")
    print("| Scenario | tag | bars (full/prefix) | compared from bar | differing bars | DOL Price diffs | target-id diffs in the last 1000 prefix bars | Ledger diffs |")
    print("|---|---|---|---:|---:|---:|---:|---:|")
    for tag in (a.tag, a.control_tag):
        d = os.path.join(HERE, "out", "results", tag)
        if not os.path.isdir(d):
            continue
        for sc in man["scenarios"]:
            p = os.path.join(d, sc["id"] + ".json")
            if not os.path.exists(p):
                continue
            r = json.load(open(p))
            if not (r.get("prefix") or {}).get("ok"):
                continue
            N, nb = len(r["full"]["times"]), r["prefix"]["bars"]
            W = 20000 if tag == a.control_tag else 5000
            if tag == a.tag and N <= W:
                continue
            s0 = max(0, N - 1 - W)
            F, P = r["full"]["plots"], r["prefix"]["plots"]
            def nd(p, lo=s0):
                return sum(1 for i in range(lo, nb) if not same(F[p][i], P[p][i]))
            anyd = sum(1 for i in range(s0, nb) if any(not same(F[p][i], P[p][i]) for p in ("DOL Price", "DOL Score", "Draw Direction D", "Ledger Hit %", "_p id", "_p side")))
            print(f"| {sc['id']} | {tag} | {N}/{nb} | {s0} | {anyd} | {nd('DOL Price')} | {nd('_p id', max(s0, nb - 1000))} | {nd('Ledger Hit %')} |")

    print("\n## Target coverage and run time")
    print("| Scenario | bars | target coverage after warm-up | ms | bars/s | final drawings |")
    print("|---|---:|---:|---:|---:|---|")
    for sid, chk in summ.items():
        c2 = chk.get("C2_defined", {})
        pf = chk.get("C9_perf", {})
        print(f"| {sid} | {next(s['n_bars'] for s in man['scenarios'] if s['id'] == sid)} | {c2.get('target_coverage_after_warmup', '')} | {pf.get('ms', '')} | {pf.get('bars_per_s', '')} | {pf.get('drawings', '')} |")


if __name__ == "__main__":
    main()
