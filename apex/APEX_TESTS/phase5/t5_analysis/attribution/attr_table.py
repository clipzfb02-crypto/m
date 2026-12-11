#!/usr/bin/env python3
"""Evaluate T-ATTR variants on every probed run pair and write one compact JSON + a text table.

usage: attr_table.py RUNS_DIR OUT.json
RUNS_DIR holds {TAG}_s0.json, {TAG}_s250.json, {TAG}_s1000.json for TAG in ES5, NQ60, GC5, BTC60 (run_probe.sh).
"""
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from attr_rule import evaluate  # noqa: E402

VARIANTS = {
    "proposed: W199, key tgt+near, lag 1, tenure": dict(W=199, K=0, key="probe tgtFormT,probe nearF", lag_price=1,
                                                         tenure=True),
    "alt: W199, key tgt only, lag 0, K2, no tenure": dict(W=199, K=2, key="probe tgtFormT", lag_price=0, tenure=False),
    "alt: W13 (engine warm-up only), key tgt+near, lag 1, tenure": dict(W=13, K=0, key="probe tgtFormT,probe nearF",
                                                                        lag_price=1, tenure=True),
}
SIGS = ("DOL Price", "Swept DOL Price", "DOL Dist ATR [L2]")


def main():
    d, out = sys.argv[1], {}
    for tag in ("ES5", "NQ60", "GC5", "BTC60"):
        f = os.path.join(d, f"{tag}_s0.json")
        if not os.path.exists(f):
            continue
        full = json.load(open(f))
        for s in (250, 1000):
            later = json.load(open(os.path.join(d, f"{tag}_s{s}.json")))
            for vn, kw in VARIANTS.items():
                r = evaluate(full, later, s, **kw)
                out.setdefault(vn, {})[f"{tag} s{s}"] = {
                    sig: {k: r["signals"][sig].get(k) for k in ("all", "attributed", "attributed_postW",
                                                                 "attributed_postW_pct", "attributed_by_cause",
                                                                 "unattributed", "unattributed_bars",
                                                                 "tail_agree_pct", "pass", "atr_only")}
                    for sig in SIGS}
    json.dump(out, open(sys.argv[2], "w"), indent=1)
    for vn, runs in out.items():
        print(f"## {vn}")
        print("run | signal | all n / btc | attributed n (post-W n, %, longest) | causes | unattributed n / btc | tail % | verdict")
        for rk, sigs in runs.items():
            for sig, v in sigs.items():
                c = v["attributed_by_cause"] or ""
                print(f"{rk} | {sig} | {v['all']['n']} / {v['all']['bars_to_converge']} | {v['attributed']['n']} "
                      f"({v['attributed_postW']['n']}, {v['attributed_postW_pct']}, {v['attributed_postW']['longest']}) | "
                      f"{c} | {v['unattributed']['n']} / {v['unattributed']['bars_to_converge']} | {v['tail_agree_pct']} | "
                      f"{'PASS' if v['pass'] else 'FAIL'}")


if __name__ == "__main__":
    main()
