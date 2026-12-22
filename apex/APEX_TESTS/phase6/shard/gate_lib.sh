# gate_lib.sh: the Phase 5 step-20 gate's pre-runs, with step_gate.sh's commands and keys (the text of the closeout chain's
# pre.sh, with the paths as variables). Sourced by gate_worker.sh; gate_import.py computes the same key.
GATE_S="${GATE_S:-/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad}"     # the run files name this path
P5=apex/APEX_TESTS/phase5; VP=apex/validation/pine; DATA=apex/validation/data
P=$P5/probes/S20_t5_probe.pine; MSD=$GATE_S/t5_ms_S20; DSD=$GATE_S/s20_ds
sha() { sha256sum "$1" | awk '{print $1}'; }
args() { case "$1" in NQ60) echo "--data $DATA/NQ_1h.csv.gz --tf 60 --symbol NQ --agg session --lower $DATA/NQ_5m.csv.gz@5" ;; *) echo "--data $DATA/ES_5m.csv.gz --tf 5 --symbol ES" ;; esac; }
one() { # dir variant dataset skip
  local d=$1 v=$2 ds=$3 s=$4 da sk dsh=() a key o; da=$(args $ds); sk=$([ $s -gt 0 ] && echo "--skip $s"); o=$d/runs/${v}_${ds}_s$s
  [ -n "${GATE_TEST_BARS:-}" ] && da="$da --bars $GATE_TEST_BARS"
  for a in $da; do [ -f "${a%@*}" ] && dsh+=("$(sha "${a%@*}")"); done
  key=$(printf '%s\n' "$(sha $d/$v.pine)" "$(sha $P)" "$(sha $VP/run_pinets.mjs)" "$da $sk" "${dsh[@]}" | sha256sum | awk '{print $1}')
  [ -f $o.json ] && [ "$(cat $o.key 2>/dev/null)" = "$key" ] && grep -q '^OK PineTS' $o.log && return 0
  rm -f $o.json $o.key
  NODE_OPTIONS=--max-old-space-size=11000 /usr/bin/env node $VP/run_pinets.mjs --script $d/$v.pine --append $P $da $sk --out $o.json > $o.log 2>&1 && echo $key > $o.key
  echo "$(date -u +%T) $v $ds $s exit $? $(grep -h '^OK PineTS' $o.log | cut -c1-60)"; }
gate_build() { # the test-time copies
  mkdir -p $MSD/runs $DSD/runs
  $PY $P5/t5/t5_hooks.py --base apex/APEX_ULTIMATE.pine --out $MSD/hooked.pine &&
  $PY $P5/t5/mk_controls.py --base $MSD/hooked.pine --out $MSD --controls PC-1,PC-3,PC-5,PC-HD5,PC-HD7,PC-HD8,D1,D2,PC-HOLD1 &&
  $PY $P5/t5/mk_controls.py --base $MSD/hooked.pine --out $DSD --controls PC-DS1,PC-DS2,PC-DS3,PC-DS4,PC-DS5,PC-DS6; }
list() { $PY -c 'import json, sys
for d,sk in ((sys.argv[1],{"NQ60":[0,250,1000,1009],"ES5":[0,250,1000,1009]}),(sys.argv[2],{"NQ60":[0,250],"ES5F":[0,1000,1009]})):
    m = json.load(open(d+"/manifest.json"))
    for v, c in sorted(m["variants"].items(), key=lambda x:(not x[0].startswith("unmod"),x[0])):
        if d==sys.argv[2] and v.startswith("unmod"): continue
        for ds in c["datasets"]:
            for s in sk[ds]: print(d, v, ds, s)' $MSD $DSD; }
