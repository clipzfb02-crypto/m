"""parity_controls.py: negative controls for the bar-by-bar parity comparator (it must report mismatches when the
reference is deliberately computed with a different parameter). Prints mismatch counts; writes out/parity_controls.json."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e14ref as R
d = R.load_csv(R.NQ60)
cases = [
    ("p2 with c = 30 instead of 33", "out/p2_nq60_default.json", lambda: R.ref_p2(d, c=30)),
    ("p3 with m = 40 instead of 50", "out/p3_nq60.json", lambda: R.ref_p3(d, m=40)),
    ("p4 with dwell = 9 instead of 10", "out/p4_nq60.json", lambda: R.ref_p4(d, dwell=9)),
    ("p5 BALANCED run vs FAST reference", "out/p5_nq60.json", lambda: R.ref_p5(d, mode="FAST")),
]
res = {}
for name, run, f in cases:
    rep = R.compare(f(), json.load(open(run)))
    bad = {k: v["mismatches"] for k, v in rep.items() if v.get("mismatches")}
    res[name] = {"series_with_mismatches": len(bad), "total_mismatches": sum(bad.values()), "detected": sum(bad.values()) > 0}
    print("%-40s detected=%s  mismatching series %d, mismatches %d" % (name, res[name]["detected"], len(bad), sum(bad.values())))
json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "parity_controls.json"), "w"), indent=1)
