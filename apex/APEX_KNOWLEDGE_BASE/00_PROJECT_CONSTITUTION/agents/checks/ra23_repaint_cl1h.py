#!/usr/bin/env python3
"""RA2/RA3 (agent 10, independent audit): start-point and prefix tests of the S11 pine on CL 1h, summarised.

CL 1h is not a Phase 5 gate file (the gates use NQ 1h and ES 5m; the S11 review's prefix check used NQ 1h and GC 1h),
so these runs say how the build behaves on a file no gate has tuned against. Under ARCH R-103 a pair on a file no gate
names is NOT APPLICABLE for R-67's tail and cap: these runs are descriptive, never a pass.

The runs themselves (PineTS 0.13.1 through the repo harness, on a byte-identical COPY of apex/APEX_ULTIMATE.pine in a
scratch directory; run from apex/validation/pine/):

  RA2  node repaint_test.mjs --script <copy> --data ../data/CL_1h.csv.gz --tf 60 --symbol CL --mode start \
         --skips 1000 --tail 1000 --signals "DOL Price,Swept DOL Price,DOL Dist ATR [L2]" --out ra2_start_CL1h.json
  RA2b node repaint_test.mjs --script <copy> --data ../data/CL_1h.csv.gz --tf 60 --symbol CL --mode start \
         --skips 1000,2000 --tail 1000 --min-agree 0.98 --converge-within 120 --tol 1e-6 \
         --signals "DOL Price,Swept DOL Price,DOL Dist ATR [L2],Target ▲ price [L1],Target ▼ price [L1],\
Draw Score ▲ [K2·L4],Draw Score ▼ [K2·L4],Range q10 at H [L2],Range q90 at H [L2]" --out ra2b_start_CL1h.json
  RA3  node repaint_test.mjs --script <copy> --data ../data/CL_1h.csv.gz --tf 60 --symbol CL --mode prefix \
         --bars 2500 --ncuts 6 --cut-span 500 --alerts --out ra3_prefix_CL1h.json
       (repaint_test.mjs does not read --bars: its full run used all 4,520 bars, as the JSON meta records, and the six
       prefixes 4,020-4,444 are its default cuts over the last 500 bars.)

  RA3L the same prefix test with R7's intrabars, as the gates' G5 supplies them (added after the RA2/RA3 runs were
       found to have no lower-timeframe file: the 30-minute request was served empty, which the gates' G4 fails):
       node repaint_test.mjs --script <copy> --data ../data/CL_1h.csv.gz --tf 60 --symbol CL \
         --lower ../data/CL_5m.csv.gz@5 --mode prefix --ncuts 6 --cut-span 500 --alerts --out ra3L_prefix_CL1h.json
       (CL_5m covers 2026-01-20 onward, so every prefix cut has intrabars over its last ~1,400 bars.)

This script only reads the four JSON outputs (copied next to it) and the data file, and prints a summary, including
the ATR14 (Wilder RMA, as ta.atr) at the bars it quotes, so that price differences can be read in ATR.

Run from the repository root:
  python3 -I apex/APEX_KNOWLEDGE_BASE/00_PROJECT_CONSTITUTION/agents/checks/ra23_repaint_cl1h.py
"""
import csv
import gzip
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
DATA = ROOT / "apex/validation/data/CL_1h.csv.gz"


def load_cl():
    with gzip.open(DATA, "rt") as f:
        rows = list(csv.reader(f))
    idx = {k: i for i, k in enumerate(rows[0])}
    hi = [float(r[idx["high"]]) for r in rows[1:]]
    lo = [float(r[idx["low"]]) for r in rows[1:]]
    cl = [float(r[idx["close"]]) for r in rows[1:]]
    tr = [hi[0] - lo[0]] + [max(hi[i], cl[i - 1]) - min(lo[i], cl[i - 1]) for i in range(1, len(hi))]
    a = sum(tr[:14]) / 14
    atr = [None] * 13 + [a]
    for i in range(14, len(tr)):
        a = (a * 13 + tr[i]) / 14
        atr.append(a)
    return cl, atr


def start_summary(path, cl, atr):
    j = json.loads(path.read_text())
    m = j["meta"]
    print(f"{path.name}: script sha256 {m['script_sha256'][:12]}…, data sha256 {m['data_sha256'][:12]}…, "
          f"PineTS {m['pinets']}, node {m['node']}, bars {m['bars']}, lower-timeframe files {lower(m)}")
    r0 = j["results"][0]
    print(f"  rule: min_agree {r0['min_agree']}, converge_within {r0['converge_within']}, tail {r0['tail']}; "
          f"harness verdict {'PASS' if j['pass'] else 'FAIL'} (descriptive only: R-103 NOT APPLICABLE on this file)")
    for run in r0["runs"]:
        s = run["skip"]
        print(f"  later start at bar {s} ({run['start_time']}): compared bars {N(run)}")
        for k, v in run["signals"].items():
            lm = v.get("last_mismatch") or {}
            extra = ""
            b = lm.get("bar")
            priced = "Price" in k or "price" in k or k.startswith("Range q")
            both = isinstance(lm.get("ref"), (int, float)) and isinstance(lm.get("test"), (int, float))
            if priced and both and b is not None and atr[b]:
                extra = f" | at that bar |ref - test| = {abs(lm['ref'] - lm['test']) / atr[b]:.2f} ATR14"
            print(f"    {k:24s} differ on {v['mismatches']:5d} bars ({100 - v['agree_pct']:6.2f}%), last difference "
                  f"{v['bars_to_converge']:5d} bars after the later start, tail(last 1,000) agree {v['tail_agree_pct']}%"
                  f" | last: ref {fmt(lm.get('ref'))} test {fmt(lm.get('test'))}{extra}")
    return j


def lower(m):
    lw = m.get("lower") or []
    return [f"{Path(x['file']).name}@{x['tf']}" for x in lw] if lw else "none (R7's 30-minute request served empty)"


def N(run):
    return next(iter(run["signals"].values()))["compared"]


def fmt(x):
    if x is None:
        return "na"
    if isinstance(x, float):
        return f"{x:.6g}"
    return str(x)


def prefix_summary(path):
    j = json.loads(path.read_text())
    m = j["meta"]
    print(f"{path.name}: script sha256 {m['script_sha256'][:12]}…, data sha256 {m['data_sha256'][:12]}…, "
          f"PineTS {m['pinets']}, bars {m['bars']}, lower-timeframe files {lower(m)}")
    r0 = j["results"][0]
    for run in r0["runs"]:
        sig = run["signals"]
        bad = {k: v["mismatches"] for k, v in sig.items() if v.get("mismatches")}
        al = run.get("alerts") or {}
        print(f"  prefix {run['prefix']} (last bar {run['last_bar_time']}): {'IDENTICAL' if run['pass'] else 'DIFFERS'}; "
              f"{len(sig)} plots compared, {len(bad)} with differences {bad if bad else ''}; alerts: differing keys "
              f"{al.get('differing_keys')}, differing messages {al.get('differing_messages')}")
    print(f"  harness verdict: {'PASS' if j['pass'] else 'FAIL'}")
    return j


def main():
    cl, atr = load_cl()
    print("RA2 / RA2b · start-point (reference starts at bar 0; a later run starts at the skip)")
    for name in ("ra2_start_CL1h.json", "ra2b_start_CL1h.json"):
        p = HERE / name
        if p.exists():
            start_summary(p, cl, atr)
        else:
            print(f"  {name}: missing")
    b = 2424
    print(f"\nDerived (L2): bar {b}, close {cl[b]}, ATR14 {atr[b]:.4f}. Full-history DOL 56.33 lies "
          f"{(cl[b] - 56.33) / atr[b]:.4f} ATR BELOW the close; the skip-2000 run's DOL 58.90 lies "
          f"{(58.90 - cl[b]) / atr[b]:.4f} ATR ABOVE it (the two DOL Dist ATR values logged, 3.5305 and 3.5031).")
    e = len(cl) - 1
    print(f"Last bar {e}: close {cl[e]}, ATR14 {atr[e]:.4f}.")
    print("\nRA3 · prefix (no-repaint: values of confirmed bars must not change when later bars are added)")
    p = HERE / "ra3_prefix_CL1h.json"
    if p.exists():
        prefix_summary(p)
    else:
        print("  ra3_prefix_CL1h.json: missing")
    print("\nRA3L · the same prefix test with R7's intrabars (--lower CL_5m@5, as the gates' G5)")
    p = HERE / "ra3L_prefix_CL1h.json"
    if p.exists():
        prefix_summary(p)
    else:
        print("  ra3L_prefix_CL1h.json: missing")
    return 0


if __name__ == "__main__":
    sys.exit(main())
