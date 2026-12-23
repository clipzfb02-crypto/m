#!/usr/bin/env bash
# long_case.sh: one variant of suite.json on synthetic scenarios, on the runner's own path (memory, plumbing and parity of the variant).
#   bash apex/APEX_TESTS/phase6/shard/long_case.sh VARIANT [--list]     start detached (or only list the tasks); VARIANT: default, V-MAXOBJ, ...
#   bash apex/APEX_TESTS/phase6/shard/long_case.sh VARIANT --wait       block until the result, print it
# LONG_SCEN: S46 (the default: 20,000 bars, the longest synthetic scenario), "S01 S05 ...", or all (every synthetic scenario but S46).
# Synthetic data only (--dry-run). A scratch copy of suite.json holds these scenarios, with the inputs of the named variant; suite.json
# itself is not touched. The heap limit and the memory guard are the runner's, as in the real run. No result here is a Phase 6 result.
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; ROOT="$(cd "$HERE/../../../.." && pwd)"; cd "$ROOT"
V="${1:?default or a variant id}"; MODE="${2:-}"; SC="${LONG_SCEN:-S46}"; W="${LONG_OUT:-$HOME/longcase}/$V$([ "$SC" = S46 ] || echo -sweep)"; mkdir -p "$W"; P6=apex/APEX_TESTS/phase6
[ -d "$ROOT/.apexvenv-node" ] && export PATH="$ROOT/.apexvenv-node/node_modules/node-linux-x64/bin:$PATH"
PY="${LONG_PY:-$ROOT/.apexvenv/bin/python}"
if [ "$MODE" = --wait ]; then until [ -f "$W/END" ] || ! kill -0 "$(cat "$W/pid" 2>/dev/null)" 2>/dev/null; do sleep 15; done; sleep 1
  cat "$W/END" 2>/dev/null || { echo "FAILED long case $V: stopped without a result (container restart?)"; exit 1; }; exit 0; fi
suite() { python3 -I - $P6/runner/suite.json "$W/suite.json" "$V" "$SC" <<'P'
import json, sys
s = json.load(open(sys.argv[1], encoding="utf-8")); st = s["stress"]; v = sys.argv[3]
if v != "default":
    g = next(x for x in st["variants"] if x["id"] == v)
    st["default"] = dict(st["default"], pine=g["pine"], sutr=g["sutr"], extra_layers=g.get("extra_layers", False))
st["variants"] = []
m = json.load(open("apex/validation/stress/out/manifest.json", encoding="utf-8"))["scenarios"] if sys.argv[4] == "all" else []
s["dry_run"]["synthetic_stress"] = [x["id"].split("_")[0] for x in m if "_synth" in x["id"] or "_tick_" in x["id"] if not x["id"].startswith("S46_")] or sys.argv[4].split()
json.dump(s, open(sys.argv[2], "w", encoding="utf-8"), indent=1, ensure_ascii=False)
P
}
run() { "$PY" -I $P6/runner/p6_run.py --pine apex/APEX_ULTIMATE.pine --suite "$W/suite.json" --dry-run --only S4.1-RUNS,VP-C4 --out "$W/out" --runid long "$@"; }
if [ "$MODE" = --list ]; then suite && run --list; exit $?; fi
if [ "$MODE" != --fg ]; then rm -f "$W/END"; setsid nohup bash "$0" "$V" --fg > "$W/log" 2>&1 < /dev/null & echo $! > "$W/pid"; echo "started $V, pid $(cat "$W/pid")"; exit 0; fi
{ "$PY" -V > /dev/null 2>&1 || true; bash "$HERE/bootstrap.sh" --for run > "$W/boot.log" 2>&1; } || { echo "FAILED long case $V: $(tail -1 "$W/boot.log")" > "$W/END"; exit 1; }
suite || { echo "FAILED long case $V: suite" > "$W/END"; exit 1; }
J=1; [ "$SC" = S46 ] || J=4
run --jobs $J --resume > "$W/run.log" 2>&1; rc=$?
"$PY" -I - "$W/out/runner/long" "$V" "$rc" "$SC" > "$W/END.t" <<'P'
import glob, json, os, sys
d, v, rc, sc = sys.argv[1:5]
t = [x for x in json.load(open(d + "/RESULTS.json", encoding="utf-8"))["tests"] if x["id"].startswith(("stress/", "plugin/", "X-PAR", "R-151", "S4.1-RUNS", "VP-C4", "RT60", "VP-0a/missing"))]
print(f"LONG CASE {v}: runner exit {rc} (4 = dry run finished)")
one = sc == "S46"
if not one:                                    # many scenarios: the counts, then only what is not DONE or PASS
    from collections import Counter
    print("- tasks:", dict(Counter(x["status"] for x in t)), "; slowest", max((round((x.get("seconds") or 0) / 60, 1), x["id"]) for x in t))
    t = [x for x in t if x["status"] not in ("DONE", "PASS")]
for x in t:
    print(f"- {x['id']}: {x['status']}; {round((x.get('seconds') or 0) / 60, 1)} min; peak {x.get('peak_rss_gb')} GB; {' '.join(str(x.get('reason') or '').split())[:300]}")
for p in sorted(glob.glob(d + "/**/*.json", recursive=True)):
    if "parity" in os.path.basename(p).lower() or os.sep + "plugins" + os.sep in p:
        try:
            q = json.load(open(p, encoding="utf-8"))
        except ValueError:
            continue
        ok = 0
        for r in (q.get("runs") or []) if isinstance(q, dict) else []:
            if "tally" not in r:
                continue
            bad = [z["id"] for z in r.get("series") or [] if z.get("verdict") in ("FAIL", "NOT RUN")]
            dr, al = r.get("drawings") or {}, r.get("alerts") or {}
            fine = not bad and "FAIL" not in (dr.get("verdict"), al.get("verdict")) and not (r.get("vp_r7") or {}).get("tally", {}).get("FAIL")
            ok += fine
            if one or not fine:
                print(f"- {os.path.basename(p)} {r.get('label') or r.get('scenario')}: tally {r.get('tally')}; VP-R7 {(r.get('vp_r7') or {}).get('tally')}; alerts {al.get('verdict')}; drawings {dr.get('verdict')} {json.dumps(dr.get('sample'), ensure_ascii=False)[:700] if dr.get('verdict') == 'FAIL' else ''}; FAIL or NOT RUN {bad[:20]}")
        if not one and q.get("runs") and any("tally" in r for r in q["runs"]):
            print(f"- {os.path.basename(p)}: {ok} of {len(q['runs'])} scenarios without a FAIL or NOT RUN")
P
H=60; case "$V" in V-H5) H=5 ;; V-H20) H=20 ;; V-H120) H=120 ;; esac     # DEV-102 d: has a C4 or C5 FAIL its named cause?
for t in apex apex_py; do "$PY" -I $P6/tools/explain_c4c5.py --results "$W/out/runner/long/stress_results" --tag $t --h $H 2>&1 | tail -30 | sed 's/^/- /' >> "$W/END.t"; done
[ -s "$W/END.t" ] || echo "FAILED long case $V: no RESULTS.json, runner exit $rc, $(tail -1 "$W/run.log" | cut -c1-300)" > "$W/END.t"
mv "$W/END.t" "$W/END"
