#!/usr/bin/env python3
"""summarize_vp0.py: condense the VP-0c and VP-0d control reports into vp0_summary.json and Markdown tables.

VP-0c reads apex/validation/pine/out/vp0c/selftest_<DS>.json (repaint_test.mjs --self-test --with-live).
VP-0d reads apex/validation/stress/out/results/selftest_{clean,planted}/summary.json (selftest.py).
Both inputs are git-ignored; this script and its JSON output are the committed record. Standard library only.

Usage: python3 -I apex/APEX_TESTS/phase6/vp0/summarize_vp0.py [--out PATH]
"""
import argparse
import hashlib
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
PINE_OUT = os.path.join(ROOT, "apex", "validation", "pine", "out", "vp0c")
STRESS = os.path.join(ROOT, "apex", "validation", "stress")
DATASETS = ["NQ_1h", "GC_1h", "ES_5m", "BTC_1h"]          # pre-registered VP-0c list
# supplementary (not pre-registered): ES 1h with real 5-minute sub-bar ticks, the T7 / VP-R4 real-tick path
SUPPLEMENTARY = {"ES_1h_ticks5m": ("supp_selftest_ES_1h_ticks5m.json", "supp_ES_1h_ticks5m")}
CONTROL_PLOTS = ["safeHTF", "lastPH", "leakHTF", "offHTF", "winDep", "backHi", "cumUp"]


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def read_time(name):
    p = os.path.join(PINE_OUT, name + ".time")
    if not os.path.exists(p):
        return None
    d = {}
    for line in open(p):
        parts = line.split()
        if parts[0] == "start":
            d["start_utc"] = parts[1]
        elif parts[0] == "end":
            d["end_utc"] = parts[1]
            for kv in parts[2:]:
                k, v = kv.split("=")
                d[k] = int(v)
    return d


def vp0c(runs):
    out = {}
    for ds, (fname, tname) in runs.items():
        p = os.path.join(PINE_OUT, fname)
        if not os.path.exists(p):
            out[ds] = {"status": "NOT RUN", "report": None}
            continue
        rep = json.load(open(p))
        r = rep["results"][0]
        checks = r["checks"]
        pre, st, lv = r["prefix"], r["start"], r.get("live") or {}
        m = rep["meta"]
        out[ds] = {
            "status": "PASS" if rep["pass"] and len(checks) == 12 and all(c["ok"] for c in checks) else "FAIL",
            "assertions_ok": sum(c["ok"] for c in checks), "assertions": len(checks),
            "failed": [c["name"] for c in checks if not c["ok"]],
            "data": m["data"], "data_sha256": m["data_sha256"], "bars": m["bars"], "chart_tf": m["chart_tf"],
            "symbol": m["symbol"], "aggregation": m["aggregation"], "pinets": m["pinets"], "node": m["node"],
            "harness_sha256": m["script_sha256"], "started": m["started"], "finished": m["finished"],
            "report_sha256": sha(p), "wall": read_time(tname),
            "prefix_cuts": [x["prefix"] for x in pre["runs"]],
            "prefix_cut_times": [x["last_bar_time"] for x in pre["runs"]],
            "prefix_mismatches": {s: [x["signals"][s].get("mismatches") for x in pre["runs"]] for s in CONTROL_PLOTS},
            "start_agree_pct": {s: [x["signals"][s].get("agree_pct") for x in st["runs"]] for s in CONTROL_PLOTS},
            "start_bars_to_converge": {s: [x["signals"][s].get("bars_to_converge") for x in st["runs"]] for s in CONTROL_PLOTS},
            "live": {
                "window_first_bar": lv.get("window_first_bar"), "hist_bars": lv.get("hist_bars"),
                "live_bars": lv.get("live_bars"), "tick_source": lv.get("tick_source"),
                "confirmed_mismatches": {s: lv["signals"][s]["confirmed_mismatches"] for s in CONTROL_PLOTS} if lv else None,
                "provisional_churn": {s: lv["signals"][s]["provisional_ticks_differing_from_final"] for s in CONTROL_PLOTS} if lv else None,
                "provisional_ticks": lv["signals"]["safeHTF"]["provisional_ticks"] if lv else None,
            },
        }
    return out


def vp0d():
    res = {}
    for tag in ("selftest_clean", "selftest_planted"):
        p = os.path.join(STRESS, "out", "results", tag, "summary.json")
        if not os.path.exists(p):
            return {"status": "NOT RUN"}
        S = json.load(open(p))
        res[tag] = {
            "summary_sha256": sha(p),
            "per_scenario": {sid: {k: v.get("status") for k, v in r.items() if isinstance(v, dict) and "status" in v}
                             for sid, r in S["results"].items()},
            "C8_scale": {"status": S["C8_scale"]["status"],
                         "pairs": [(x["pair"], x["alert_jaccard"], x["side_agreement"]) for x in S["C8_scale"].get("pairs", [])]},
        }
    log = os.path.join(STRESS, "out", "vp0d_selftest.log")
    lines = open(log).read().splitlines() if os.path.exists(log) else []
    det = [l for l in lines if l.startswith("DETECTED") or l.startswith("MISSED")]
    res["planted_detected"] = sum(l.startswith("DETECTED") for l in det)
    res["planted_total"] = len(det)
    res["selftest_lines"] = lines
    ok_line = any(l.strip() == "SELFTEST PASS" for l in lines)
    res["status"] = "PASS" if ok_line and res["planted_detected"] == res["planted_total"] == 13 else "FAIL"
    return res


def md(c):
    rows = ["| Dataset | Bars | Agg | Assertions | Prefix leakHTF (6 cuts) | Prefix offHTF | Prefix winDep | Prefix backHi | Prefix safeHTF / lastPH | Start cumUp % (250/500) | Start safeHTF % | Live confirmed mismatches safe / lastPH / off / leak (of 24) | Wall |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for ds, r in c.items():
        if r["status"] == "NOT RUN":
            rows.append(f"| {ds} | | | NOT RUN | | | | | | | | | |")
            continue
        pm, sa, lc = r["prefix_mismatches"], r["start_agree_pct"], r["live"]["confirmed_mismatches"] or {}
        rows.append(
            f"| {ds} | {r['bars']:,} | {r['aggregation']} | **{r['assertions_ok']}/{r['assertions']}** | "
            f"{', '.join(map(str, pm['leakHTF']))} | {', '.join(map(str, pm['offHTF']))} | {', '.join(map(str, pm['winDep']))} | "
            f"{', '.join(map(str, pm['backHi']))} | {sum(pm['safeHTF'])} / {sum(pm['lastPH'])} | "
            f"{' / '.join(map(str, sa['cumUp']))} | {' / '.join(map(str, sa['safeHTF']))} | "
            f"{lc.get('safeHTF')} / {lc.get('lastPH')} / {lc.get('offHTF')} / {lc.get('leakHTF')} | "
            f"{(r['wall'] or {}).get('wall_s', '?')} s |")
    return "\n".join(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "vp0_summary.json"))
    a = ap.parse_args()
    c = vp0c({ds: (f"selftest_{ds}.json", ds) for ds in DATASETS})
    sp = vp0c(SUPPLEMENTARY)
    d = vp0d()
    summ = {"VP-0c": {"status": "PASS" if all(r["status"] == "PASS" for r in c.values()) else "FAIL", "datasets": c},
            "VP-0c_supplementary": sp, "VP-0d": d}
    with open(a.out, "w") as f:
        json.dump(summ, f, indent=1)
    print(md(c))
    print()
    print(md(sp))
    print()
    print("VP-0c:", summ["VP-0c"]["status"], {k: v["status"] for k, v in c.items()})
    print("VP-0d:", d.get("status"), f"{d.get('planted_detected')}/{d.get('planted_total')} planted defects detected")


if __name__ == "__main__":
    main()
