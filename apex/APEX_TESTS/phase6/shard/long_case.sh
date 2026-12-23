#!/usr/bin/env bash
# long_case.sh: does the longest synthetic scenario (S46, 20,000 bars) fit in a helper machine's memory on the runner's own path?
#   bash apex/APEX_TESTS/phase6/shard/long_case.sh default|V-MAXOBJ [--list]     start detached (or only list the tasks)
#   bash apex/APEX_TESTS/phase6/shard/long_case.sh default|V-MAXOBJ --wait       block until the result, print it
# Synthetic data only (--dry-run). A scratch copy of suite.json holds S46 alone, with the inputs of the named variant; suite.json
# itself is not touched. The heap limit and the memory guard are the runner's, as in the real run. No result here is a Phase 6 result.
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; ROOT="$(cd "$HERE/../../../.." && pwd)"; cd "$ROOT"
V="${1:?default or V-MAXOBJ}"; MODE="${2:-}"; W="${LONG_OUT:-$HOME/longcase}/$V"; mkdir -p "$W"; P6=apex/APEX_TESTS/phase6
[ -d "$ROOT/.apexvenv-node" ] && export PATH="$ROOT/.apexvenv-node/node_modules/node-linux-x64/bin:$PATH"
PY="${LONG_PY:-$ROOT/.apexvenv/bin/python}"
if [ "$MODE" = --wait ]; then until [ -f "$W/END" ] || ! kill -0 "$(cat "$W/pid" 2>/dev/null)" 2>/dev/null; do sleep 15; done; sleep 1
  cat "$W/END" 2>/dev/null || { echo "FAILED long case $V: stopped without a result (container restart?)"; exit 1; }; exit 0; fi
suite() { python3 -I - $P6/runner/suite.json "$W/suite.json" "$V" <<'P'
import json, sys
s = json.load(open(sys.argv[1], encoding="utf-8")); st = s["stress"]; v = sys.argv[3]
if v != "default":
    g = next(x for x in st["variants"] if x["id"] == v)
    st["default"] = dict(st["default"], pine=g["pine"], sutr=g["sutr"])
st["variants"] = []
s["dry_run"]["synthetic_stress"] = ["S46"]
json.dump(s, open(sys.argv[2], "w", encoding="utf-8"), indent=1, ensure_ascii=False)
P
}
run() { "$PY" -I $P6/runner/p6_run.py --pine apex/APEX_ULTIMATE.pine --suite "$W/suite.json" --dry-run --only S4.1-RUNS,VP-C4 --out "$W/out" --runid long "$@"; }
if [ "$MODE" = --list ]; then suite && run --list; exit $?; fi
if [ "$MODE" != --fg ]; then rm -f "$W/END"; setsid nohup bash "$0" "$V" --fg > "$W/log" 2>&1 < /dev/null & echo $! > "$W/pid"; echo "started $V, pid $(cat "$W/pid")"; exit 0; fi
{ "$PY" -V > /dev/null 2>&1 || true; bash "$HERE/bootstrap.sh" --for run > "$W/boot.log" 2>&1; } || { echo "FAILED long case $V: $(tail -1 "$W/boot.log")" > "$W/END"; exit 1; }
suite || { echo "FAILED long case $V: suite" > "$W/END"; exit 1; }
run --jobs 1 --resume > "$W/run.log" 2>&1; rc=$?
"$PY" -I - "$W/out/runner/long" "$V" "$rc" > "$W/END.t" <<'P'
import glob, json, os, sys
d, v, rc = sys.argv[1:4]
t = [x for x in json.load(open(d + "/RESULTS.json", encoding="utf-8"))["tests"] if x["id"].startswith(("stress/", "plugin/", "X-PAR", "R-151"))]
print(f"LONG CASE {v}: runner exit {rc} (4 = dry run finished)")
for x in t:
    print(f"- {x['id']}: {x['status']}; {round((x.get('seconds') or 0) / 60, 1)} min; peak {x.get('peak_rss_gb')} GB; {' '.join(str(x.get('reason') or '').split())[:300]}")
for p in sorted(glob.glob(d + "/**/*.json", recursive=True)):
    if "parity" in os.path.basename(p).lower() or os.sep + "plugins" + os.sep in p:
        try:
            q = json.load(open(p, encoding="utf-8"))
        except ValueError:
            continue
        for r in (q.get("runs") or []) if isinstance(q, dict) else []:
            if "S46" in json.dumps({k: r.get(k) for k in ("id", "run", "scenario")}):
                print(f"- {os.path.basename(p)}: tally {r.get('tally')}; VP-R7 {(r.get('vp_r7') or {}).get('tally')}; alerts {(r.get('alerts') or {}).get('verdict')}; drawings {(r.get('drawings') or {}).get('verdict')}; FAIL {[z['id'] for z in r.get('series') or [] if z.get('verdict') == 'FAIL'][:20]}")
P
[ -s "$W/END.t" ] || echo "FAILED long case $V: no RESULTS.json, runner exit $rc, $(tail -1 "$W/run.log" | cut -c1-300)" > "$W/END.t"
mv "$W/END.t" "$W/END"
